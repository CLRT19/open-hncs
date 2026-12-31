"""The colour maths of a DNG camera profile, in numpy.

    camera RGB  --calibrate()-->  linear ProPhoto  --apply_look()-->  linear sRGB

calibrate() removes the camera: every sensor lands in the same colour space.
apply_look() adds the rendering: a hue/saturation/value table, then a tone curve.
"""

import numpy as np

# Both matrices are relative to D50, the white point DNG profiles work in.
PROPHOTO_TO_XYZ = np.array([
    [0.7976749, 0.1351917, 0.0313534],
    [0.2880402, 0.7118741, 0.0000857],
    [0.0000000, 0.0000000, 0.8252100],
])
SRGB_TO_XYZ = np.array([
    [0.4360747, 0.3850649, 0.1430804],
    [0.2225045, 0.7168786, 0.0606169],
    [0.0139322, 0.0971045, 0.7141733],
])
XYZ_TO_PROPHOTO = np.linalg.inv(PROPHOTO_TO_XYZ)
PROPHOTO_TO_SRGB = np.linalg.inv(SRGB_TO_XYZ) @ PROPHOTO_TO_XYZ

# Colour temperatures of the two light sources a profile is measured under: Standard A and D65.
WARM_K, COOL_K = 2850.0, 6500.0


def srgb_encode(linear):
    curve = 1.055 * np.maximum(linear, 1e-9) ** (1 / 2.4) - 0.055
    return np.where(linear <= 0.0031308, 12.92 * linear, curve)


def srgb_decode(encoded):
    curve = ((np.maximum(encoded, 0) + 0.055) / 1.055) ** 2.4
    return np.where(encoded <= 0.04045, encoded / 12.92, curve)


def rgb_to_hsv(rgb):
    """Hue runs from 0 to 6, one unit per 60 degrees, as in the DNG specification."""
    value, low = rgb.max(-1), rgb.min(-1)
    chroma = value - low
    safe = np.maximum(chroma, 1e-12)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    hue = np.where(value == r, (g - b) / safe,
                   np.where(value == g, 2 + (b - r) / safe, 4 + (r - g) / safe))
    saturation = np.where(value > 0, chroma / np.maximum(value, 1e-12), 0)
    return np.where(chroma <= 0, 0, hue) % 6, saturation, value


def hsv_to_rgb(hue, saturation, value):
    offsets = np.stack([np.full_like(hue, 5), np.full_like(hue, 3), np.full_like(hue, 1)], -1)
    k = (offsets + hue[..., None]) % 6
    return value[..., None] * (1 - saturation[..., None] * np.clip(np.minimum(k, 4 - k), 0, 1))


def apply_hsv_table(rgb, table, encoded=True):
    """Adjust colours with table[hue, saturation, value] = (hue shift in degrees, saturation
    scale, value scale), interpolating between entries.

    `encoded` is the DNG "encoding" tag: whether the value axis is sRGB-encoded or linear.
    As in the standard, a table with a single value step is always linear."""
    hues, saturations, values = table.shape[:3]
    h, s, v = rgb_to_hsv(rgb)

    pos = h / 6 * hues
    i = np.floor(pos).astype(np.intp)
    f = pos - i
    hue_nodes = ((i % hues, 1 - f), ((i + 1) % hues, f))  # hue wraps around

    pos = np.clip(s, 0, 1) * (saturations - 1)
    i = np.minimum(pos.astype(np.intp), saturations - 2)
    saturation_nodes = ((i, 1 - (pos - i)), (i + 1, pos - i))

    encoded = encoded and values > 1
    if encoded:
        v = srgb_encode(np.clip(v, 0, 1))
    value_nodes = ((0, 1.0),)
    if values > 1:
        pos = np.clip(v, 0, 1) * (values - 1)
        i = np.minimum(pos.astype(np.intp), values - 2)
        value_nodes = ((i, 1 - (pos - i)), (i + 1, pos - i))

    change = 0
    for i, a in hue_nodes:
        for j, b in saturation_nodes:
            for k, c in value_nodes:
                change = change + (a * b * c)[..., None] * table[i, j, k]

    # Limit the value here. Clipping each channel afterwards would shift the hue.
    v = np.clip(v * change[..., 2], 0, 1)
    return hsv_to_rgb((h + change[..., 0] / 60) % 6,
                      np.clip(s * change[..., 1], 0, 1),
                      srgb_decode(v) if encoded else v)


def apply_tone_curve(rgb, curve):
    """Apply a curve to the largest and smallest channel and keep the middle one in proportion,
    which preserves hue. `curve` samples sRGB-encoded output at even steps of encoded input."""
    steps = np.linspace(0, 1, len(curve))

    def tone(x):
        return srgb_decode(np.interp(srgb_encode(x), steps, curve)).astype(rgb.dtype)

    high, low = rgb.max(-1), rgb.min(-1)
    position = (rgb - low[..., None]) / np.maximum(high - low, 1e-9)[..., None]
    toned_low, toned_high = tone(low), tone(high)
    return toned_low[..., None] + position * (toned_high - toned_low)[..., None]


def _color_temperature(x, y):
    n = (x - 0.3320) / (0.1858 - y)  # McCamy's approximation
    return 449 * n ** 3 + 3525 * n ** 2 + 6823.3 * n + 5520.33


def warm_weight(profile, neutral):
    """How far the scene light leans towards the profile's warm calibration, from 0 to 1.

    The answer depends on the matrix that depends on the answer, hence the iteration."""
    warm, cool = (profile[name].reshape(3, 3) for name in ("ColorMatrix1", "ColorMatrix2"))
    xy = np.array([0.3457, 0.3585])
    for _ in range(40):
        kelvin = _color_temperature(*xy)
        weight = float(np.clip((1 / kelvin - 1 / COOL_K) / (1 / WARM_K - 1 / COOL_K), 0, 1))
        xyz = np.linalg.solve(weight * warm + (1 - weight) * cool, neutral)
        found = xyz[:2] / xyz.sum()
        if np.abs(found - xy).max() < 1e-7:
            break
        xy = (xy + found) / 2
    return weight


def calibrate(native, white_balance, profile):
    """Turn linear camera RGB, where 1.0 is sensor clipping, into linear ProPhoto RGB."""
    neutral = 1 / np.asarray(white_balance[:3], dtype=np.float64)
    neutral /= neutral.max()
    weight = warm_weight(profile, neutral)

    def blend(name):
        warm = profile[name + "1"]
        return weight * warm + (1 - weight) * profile.get(name + "2", warm)

    matrix = (XYZ_TO_PROPHOTO @ blend("ForwardMatrix").reshape(3, 3)).astype(native.dtype)
    balanced = np.clip(native / neutral.astype(native.dtype), 0, 1)
    rgb = np.maximum(balanced @ matrix.T, 0)
    if "HueSatMapData1" in profile:
        hues, saturations, values = (int(n) for n in profile["HueSatMapDims"])
        table = blend("HueSatMapData").reshape(values, hues, saturations, 3)
        rgb = apply_hsv_table(rgb, table.transpose(1, 2, 0, 3).astype(native.dtype), encoded=False)
    return rgb.astype(native.dtype)


def apply_look(prophoto, table, curve, ev=0.0):
    """Render linear ProPhoto RGB with a look. Returns linear sRGB between 0 and 1."""
    exposed = np.clip(prophoto * np.float32(2.0 ** ev), 0, 1)
    adjusted = apply_hsv_table(exposed, table.astype(prophoto.dtype))
    toned = apply_tone_curve(adjusted, curve)
    return np.clip(toned @ PROPHOTO_TO_SRGB.T.astype(prophoto.dtype), 0, 1)
