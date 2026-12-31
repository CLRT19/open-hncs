"""DNG camera-profile colour maths in numpy, plus reading/writing full .dcp files.

    camera RGB --ForwardMatrix + HueSatMap--> linear ProPhoto   (per camera: "calibrate")
               --exposure, LookTable, ToneCurve--> rendered RGB (the look:   "apply_look")

Because calibrate() puts every camera in the same space, a look learned from Hasselblad
raws can be applied to a Sony raw. core/dcp_export.py only writes matrices; a look also
needs the table and curve tags handled here.
"""
import struct

import numpy as np

PROPHOTO_TO_XYZ = np.array([[0.7976749, 0.1351917, 0.0313534],
                            [0.2880402, 0.7118741, 0.0000857],
                            [0.0, 0.0, 0.8252100]])
SRGB_TO_XYZ = np.array([[0.4360747, 0.3850649, 0.1430804],
                        [0.2225045, 0.7168786, 0.0606169],
                        [0.0139322, 0.0971045, 0.7141733]])  # both D50-adapted
XYZ_TO_PROPHOTO = np.linalg.inv(PROPHOTO_TO_XYZ)
PROPHOTO_TO_SRGB = np.linalg.inv(SRGB_TO_XYZ) @ PROPHOTO_TO_XYZ

DCP_MAGIC = 0x4352
ASCII, SHORT, LONG, SRATIONAL, FLOAT = 2, 3, 4, 10, 11
TAGS = {  # name: (tag id, TIFF type written)
    "UniqueCameraModel": (50708, ASCII), "ColorMatrix1": (50721, SRATIONAL),
    "ColorMatrix2": (50722, SRATIONAL), "CalibrationIlluminant1": (50778, SHORT),
    "CalibrationIlluminant2": (50779, SHORT), "ProfileName": (50936, ASCII),
    "HueSatMapDims": (50937, LONG), "HueSatMapData1": (50938, FLOAT),
    "HueSatMapData2": (50939, FLOAT), "ToneCurve": (50940, FLOAT),
    "EmbedPolicy": (50941, LONG), "Copyright": (50942, ASCII),
    "ForwardMatrix1": (50964, SRATIONAL), "ForwardMatrix2": (50965, SRATIONAL),
    "LookTableDims": (50981, LONG), "LookTableData": (50982, FLOAT),
    "LookTableEncoding": (51108, LONG), "BaselineExposureOffset": (51109, SRATIONAL),
    "DefaultBlackRender": (51110, LONG),
}
_NAMES = {tag: name for name, (tag, _) in TAGS.items()}
_SIZES = {1: 1, 2: 1, 3: 2, 4: 4, 5: 8, 7: 1, 9: 4, 10: 8, 11: 4, 12: 8}
_DTYPES = {3: "u2", 4: "u4", 9: "i4", 11: "f4", 12: "f8"}


def read_dcp(path):
    """{tag name: str or 1-D array} for the tags in TAGS; unknown tags are ignored."""
    with open(path, "rb") as f:
        data = f.read()
    end = "<" if data[:2] == b"II" else ">"
    magic, ifd = struct.unpack_from(end + "HI", data, 2)
    if data[:2] not in (b"II", b"MM") or magic != DCP_MAGIC:
        raise ValueError(f"not a DCP file: {path}")
    out = {}
    for i in range(struct.unpack_from(end + "H", data, ifd)[0]):
        pos = ifd + 2 + 12 * i
        tag, typ, count = struct.unpack_from(end + "HHI", data, pos)
        size = _SIZES.get(typ, 1) * count
        start = pos + 8 if size <= 4 else struct.unpack_from(end + "I", data, pos + 8)[0]
        raw, name = data[start:start + size], _NAMES.get(tag)
        if name is None:
            continue
        if typ in (1, ASCII):
            out[name] = raw.split(b"\0")[0].decode("utf-8", "replace")
        elif typ in (5, SRATIONAL):
            pair = np.frombuffer(raw, end + ("u4" if typ == 5 else "i4")).reshape(-1, 2)
            out[name] = pair[:, 0] / pair[:, 1]
        else:
            out[name] = np.frombuffer(raw, end + _DTYPES[typ])
    return out


def write_dcp(path, values):
    """Write {tag name: value} as a little-endian DCP."""
    entries = []
    for name, value in values.items():
        tag, typ = TAGS[name]
        if typ == ASCII:
            payload = value.encode("ascii") + b"\0"
            count = len(payload)
        else:
            arr = np.atleast_1d(np.asarray(value, dtype=np.float64)).reshape(-1)
            count = len(arr)
            if typ == SRATIONAL:
                num = np.round(arr * 1_000_000).astype("<i4")
                payload = np.stack([num, np.full(count, 1_000_000, "<i4")], 1).tobytes()
            else:
                payload = arr.astype("<" + _DTYPES[typ]).tobytes()
        entries.append((tag, typ, count, payload))
    entries.sort()
    offset, body, ifd = 8 + 2 + 12 * len(entries) + 4, b"", struct.pack("<H", len(entries))
    for tag, typ, count, payload in entries:
        if len(payload) <= 4:
            field = payload.ljust(4, b"\0")
        else:
            field = struct.pack("<I", offset + len(body))
            body += payload + b"\0" * (len(payload) % 2)
        ifd += struct.pack("<HHI", tag, typ, count) + field
    with open(path, "wb") as f:
        f.write(struct.pack("<2sHI", b"II", DCP_MAGIC, 8) + ifd + struct.pack("<I", 0) + body)


def srgb_encode(x):
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.maximum(x, 1e-9) ** (1 / 2.4) - 0.055)


def srgb_decode(e):
    return np.where(e <= 0.04045, e / 12.92, ((np.maximum(e, 0) + 0.055) / 1.055) ** 2.4)


def rgb_to_hsv(x):
    """Hue in sextants [0, 6), as the DNG spec defines it."""
    v, m = x.max(-1), x.min(-1)
    d = v - m
    safe = np.maximum(d, 1e-12)
    r, g, b = x[..., 0], x[..., 1], x[..., 2]
    h = np.where(v == r, (g - b) / safe, np.where(v == g, 2 + (b - r) / safe, 4 + (r - g) / safe))
    return np.where(d <= 0, 0, h) % 6, np.where(v > 0, d / np.maximum(v, 1e-12), 0), v


def hsv_to_rgb(h, s, v):
    k = (np.stack([np.full_like(h, 5), np.full_like(h, 3), np.full_like(h, 1)], -1) + h[..., None]) % 6
    return v[..., None] * (1 - s[..., None] * np.clip(np.minimum(k, 4 - k), 0, 1))


def apply_hsv_table(rgb, table):
    """table[H, S, V, (hue shift deg, sat scale, val scale)]; V axis is sRGB-encoded."""
    nh, ns, nv = table.shape[:3]
    h, s, v = rgb_to_hsv(rgb)
    a = h / 6 * nh
    i = np.floor(a).astype(np.intp)
    fa, i = a - i, i % nh
    b = np.clip(s, 0, 1) * (ns - 1)
    j = np.minimum(b.astype(np.intp), ns - 2)
    fb = b - j
    if nv > 1:
        c = srgb_encode(np.clip(v, 0, 1)) * (nv - 1)
        k = np.minimum(c.astype(np.intp), nv - 2)
        v_nodes = ((k, 1 - (c - k)), (k + 1, c - k))
    else:
        v_nodes = ((0, 1.0),)
    delta = 0
    for ii, wa in ((i, 1 - fa), ((i + 1) % nh, fa)):
        for jj, wb in ((j, 1 - fb), (j + 1, fb)):
            for kk, wc in v_nodes:
                delta = delta + (wa * wb * wc)[..., None] * table[ii, jj, kk]
    # Limit value here, not per channel afterwards: clipping channels would shift the hue.
    return hsv_to_rgb((h + delta[..., 0] / 60) % 6, np.clip(s * delta[..., 1], 0, 1),
                      np.clip(v * delta[..., 2], 0, 1))


def apply_tone(rgb, curve):
    """Hue-preserving tone curve: map max and min, keep the middle channel's position.
    `curve` holds sRGB-encoded outputs at evenly spaced sRGB-encoded inputs."""
    grid = np.linspace(0, 1, len(curve))

    def f(x):
        return srgb_decode(np.interp(srgb_encode(x), grid, curve)).astype(rgb.dtype)
    hi, lo = rgb.max(-1), rgb.min(-1)
    f_lo, f_hi = f(lo), f(hi)
    pos = (rgb - lo[..., None]) / np.maximum(hi - lo, 1e-9)[..., None]
    return f_lo[..., None] + pos * (f_hi - f_lo)[..., None]


def _cct(x, y):
    n = (x - 0.3320) / (0.1858 - y)  # McCamy
    return 449 * n ** 3 + 3525 * n ** 2 + 6823.3 * n + 5520.33


def illuminant1_weight(profile, neutral, t1=2850.0, t2=6500.0):
    """DNG dual-illuminant interpolation: weight of illuminant 1 (Standard A) and scene CCT."""
    c1, c2 = (profile[k].reshape(3, 3) for k in ("ColorMatrix1", "ColorMatrix2"))
    xy = np.array([0.3457, 0.3585])
    for _ in range(40):
        cct = _cct(*xy)
        g = float(np.clip((1 / cct - 1 / t2) / (1 / t1 - 1 / t2), 0, 1))
        xyz = np.linalg.solve(g * c1 + (1 - g) * c2, neutral)
        new = xyz[:2] / xyz.sum()
        if np.abs(new - xy).max() < 1e-7:
            break
        xy = (xy + new) / 2
    return g, cct


def calibrate(native, wb, profile):
    """Linear camera RGB (1.0 = sensor clip) -> linear ProPhoto, neutral on the grey axis."""
    neutral = 1 / np.asarray(wb[:3], dtype=np.float64)
    neutral /= neutral.max()
    g, cct = illuminant1_weight(profile, neutral)

    def blend(a, b):
        return g * profile[a] + (1 - g) * profile[b]
    to_pp = XYZ_TO_PROPHOTO @ blend("ForwardMatrix1", "ForwardMatrix2").reshape(3, 3)
    pp = np.clip(native / neutral.astype(native.dtype), 0, 1) @ to_pp.T.astype(native.dtype)
    pp = np.maximum(pp, 0)
    if "HueSatMapData1" in profile:
        nh, ns, nv = (int(d) for d in profile["HueSatMapDims"])
        table = blend("HueSatMapData1", "HueSatMapData2").reshape(nv, nh, ns, 3)
        pp = apply_hsv_table(pp, table.transpose(1, 2, 0, 3).astype(native.dtype))
    return pp.astype(native.dtype), cct


def apply_look(prophoto, table, curve, ev=0.0):
    """Linear ProPhoto -> rendered linear sRGB in [0, 1]."""
    x = np.clip(prophoto * np.float32(2.0 ** ev), 0, 1)
    x = apply_hsv_table(x, table.astype(prophoto.dtype))
    return np.clip(apply_tone(x, curve) @ PROPHOTO_TO_SRGB.T.astype(prophoto.dtype), 0, 1)
