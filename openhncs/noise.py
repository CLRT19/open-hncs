"""Reduce grain and colour blotches in linear camera RGB, before applying the look."""

from concurrent.futures import ThreadPoolExecutor

import numpy as np
from scipy.ndimage import correlate1d, uniform_filter

# Variance thresholds for the differences between successive sizes, finest first.
# Demosaicing spreads colour noise much further than brightness noise.
_LIGHT = (1.12, 0.17, 0.04, 0.01, 0.0025)
_COLOR = (2.5, 0.5, 0.16, 0.045, 0.012)
_GRAIN = (0.23, 0.25, 0.65, 1, 1)  # keep some of the original grain
_CLEAN = 0.007
_ROWS = 768
_BORDER = 192  # enough for five reductions, local measurements and enlargement
_THREADS = 3


def _brightness(red, green, blue):
    return (red + 2 * green + blue) / 4


def _noise(native):
    """Measure fine grain in quiet places. Shot variance grows with the signal."""
    height, width = native.shape[:2]
    size = min(16, height, width)

    def spots(n):
        return np.linspace(0, n - size, min(48, n // size), dtype=int)[:, None] + np.arange(size)

    blocks = native[spots(height)[:, None, :, None], spots(width)[None, :, None, :]].reshape(-1, size, size, 3)
    usable = (blocks.max((1, 2, 3)) < 0.99) & (blocks[..., 1].mean((1, 2)) > 0.0005)
    if not usable.any():
        return 0, 0
    red, green, blue = np.moveaxis(blocks[usable], -1, 0)

    def mean(a):
        return a.mean((1, 2), keepdims=True)

    def fine(a):
        return a - uniform_filter(a, (1, 3, 3))

    light = _brightness(red, green, blue)
    signal = mean(light)
    grain = fine(light)

    def color(channel):
        return fine(channel) - grain * (mean(channel) / signal)

    y = np.float32(np.percentile(mean(grain ** 2) / signal, 15))
    c = np.float32(np.percentile(mean(color(red) ** 2 + color(blue) ** 2) / signal, 15))
    # Texture raises brightness variance more than colour variance. Lens correction
    # can do the reverse, moving the red and blue samples away from the green.
    noise = min(2.35 * y, 22 * c * c / max(y, 1e-12))
    return noise, min(1.5 * noise, 0.6 * noise + 1.8 * c)


def _half(a):
    """Low pass [1, 3, 3, 1] / 8 in both directions, then take every other sample."""
    if a.shape[0] % 2 or a.shape[1] % 2:
        a = np.pad(a, ((0, a.shape[0] % 2), (0, a.shape[1] % 2)), mode="edge")
    kernel = (0.25, 0.5, 0.25)
    rows = correlate1d(a, kernel, 0)
    columns = correlate1d((rows[::2] + rows[1::2]) / 2, kernel, 1)
    return (columns[:, ::2] + columns[:, 1::2]) / 2


def _double(a):
    """Linear interpolation between centres of pairs of pixels."""
    for _ in range(2):
        out = np.empty((2 * len(a), a.shape[1]), a.dtype)
        out[::2] = out[1::2] = a
        step = (a[1:] - a[:-1]) / 4
        out[1:-1:2] += step
        out[2::2] -= step
        a = out.T
    return a


def _keep(power, noise, exponent=2):
    """Leave differences that stand out from the local noise."""
    return uniform_filter(1 - np.minimum(noise / np.maximum(power, 1e-14), 1) ** exponent, 3)


def _edges(light, red, blue, noise):
    """Look for edges in the cleaned quarter-size image. Even faint ones can guide the next size."""
    def mean(a):
        return uniform_filter(a, 5)

    average = mean(light)
    scale = light / np.maximum(average, 1e-10)
    color = mean((red - mean(red) * scale) ** 2 + (blue - mean(blue) * scale) ** 2)
    edge = mean((light - average) ** 2) + 0.5 * color
    level = 0.1 * noise * average + 1e-14
    return edge / (edge + level), color / (color + 2 * level)


def _clean(y, r, b, noise, i=0):
    """Clean a smaller copy first. Add back the detail that was lost in the reduction."""
    if i == len(_LIGHT):
        return y, r, b

    def enlarge(a):
        return _double(a)[:y.shape[0], :y.shape[1]]

    small = tuple(_half(a) for a in (y, r, b))
    clean = _clean(*small, noise, i + 1)
    base, red, blue = map(enlarge, clean)
    low = enlarge(small[0])
    dy = y - low
    low = np.maximum(low, 1e-10)
    dr = r - y * (enlarge(small[1]) / low)
    db = b - y * (enlarge(small[2]) / low)

    def mean(a):
        return uniform_filter(a, 7 if i < 2 else 5)

    signal = mean(y)
    grain = noise[0] * _LIGHT[i] * signal + 1e-14
    blotches = noise[1] * _COLOR[i] * signal
    power = mean(dy * dy)
    detail = _keep(power, grain)
    color = _keep(mean(dr * dr + db * db), blotches, 3 if i == 0 else 2)
    if i == 1:
        edges, hues = _edges(*clean, noise[0])
        detail = np.maximum(detail, enlarge(edges))
        color = np.maximum(color, 0.65 * enlarge(hues))

    wanted = np.maximum(base + np.maximum(detail, _GRAIN[i]) * dy, 0)
    if i == 0:  # a thin coloured line can have the same brightness as its surroundings
        wanted += color * (y - wanted)

    # On the dark side of an edge the slope must fade to zero with the signal.
    guide = dy * detail * np.minimum(4 * y / low, 1)

    def restore(channel, coarse, change):
        # Extend the coarse colour along brightness edges. Where the two change
        # together, a local slope follows the edge even if the hue changes too.
        ratio = np.clip(coarse / np.maximum(base, 1e-10), 0, 4)
        slope = uniform_filter(mean(change * dy) / (power + 2 * grain), 3)
        guided = slope * guide
        return ratio * wanted + guided + color * (channel - ratio * y - guided)

    return wanted, restore(r, red, dr), restore(b, blue, db)


def reduce_noise(native, white_balance):
    """Return a cleaned copy. Work in sensor units, before white balance amplifies the noise."""
    noise = _noise(native)
    if noise[0] < _CLEAN ** 2:
        return native.copy()
    height, width = native.shape[:2]
    result = np.empty_like(native)
    wb = np.asarray(white_balance[:3], dtype=np.float32)
    limit = wb.min() / wb

    def tile(origin):
        y, x = origin
        # Align every reduction with the full frame, even for a partial tile.
        step = 2 ** len(_LIGHT)
        top, left = (max(p - _BORDER, 0) // step * step for p in (y, x))
        patch = native[top:y + _ROWS + _BORDER, left:x + _ROWS + _BORDER]
        r, g, b = np.moveaxis(patch, -1, 0)
        light, red, blue = _clean(_brightness(r, g, b), r, b, noise)
        out = result[y:y + _ROWS, x:x + _ROWS]
        area = np.s_[y - top:y - top + len(out), x - left:x - left + out.shape[1]]
        out[..., 0], out[..., 2] = red[area], blue[area]
        out[..., 1] = 2 * light[area] - (red[area] + blue[area]) / 2
        np.clip(out, 0, limit, out=out)

    tiles = ((y, x) for y in range(0, height, _ROWS) for x in range(0, width, _ROWS))
    with ThreadPoolExecutor(_THREADS) as pool:
        list(pool.map(tile, tiles))
    return result
