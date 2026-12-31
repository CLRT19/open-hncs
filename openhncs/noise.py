"""Reduce grain and colour blotches in linear camera RGB, before applying the look."""

from concurrent.futures import ThreadPoolExecutor

import numpy as np
from scipy.fft import irfft2, rfft2
from scipy.ndimage import correlate1d, laplace, maximum_filter, uniform_filter

# Band variances, finest first. Demosaicing spreads colour noise furthest.
_LIGHT = (1.12, 0.17, 0.04, 0.01, 0.0025)
_COLOR = (0.8, 0.3, 0.13, 0.04, 0.01)
_GRAIN = (0.18, 0.2, 0.6, 1, 1)  # grain retained in flat areas
_CLEAN = 0.007
_ROWS = 768
_BORDER = 192  # enough for five reductions, local measurements and enlargement
_MARGIN = 48  # two overlapping transforms and a quarter-scale correction
_THREADS = 3


def _noise(native):
    """Measure fine grain in quiet places. Shot variance grows with the signal."""
    size = min(16, *native.shape[:2])

    def spots(n):
        return np.linspace(0, n - size, min(48, n // size), dtype=int)[:, None] + np.arange(size)

    rows, cols = map(spots, native.shape[:2])
    blocks = native[rows[:, None, :, None], cols[None, :, None, :]].reshape(-1, size, size, 3)
    usable = (blocks.max((1, 2, 3)) < 0.99) & (blocks[..., 1].mean((1, 2)) > 0.0005)
    if not usable.any():
        return 0, 0
    red, green, blue = np.moveaxis(blocks[usable], -1, 0)

    def mean(a):
        return a.mean((1, 2), keepdims=True)

    def fine(a):
        return a - uniform_filter(a, (1, 3, 3))

    light = (red + 2 * green + blue) / 4
    signal, grain = mean(light), fine(light)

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
    kernel = (0.125, 0.375, 0.375, 0.125)
    rows = correlate1d(a, kernel, axis=0)[1::2]
    return correlate1d(rows, kernel, axis=1)[:, 1::2]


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
    """A faint edge may stand out more clearly in the next coarser image."""
    def mean(a):
        return uniform_filter(a, 5)

    average = mean(light)
    scale = light / np.maximum(average, 1e-10)
    color = mean((red - mean(red) * scale) ** 2 + (blue - mean(blue) * scale) ** 2)
    edge = mean((light - average) ** 2) + 0.5 * color
    level = 0.1 * noise * average + 1e-14
    return edge / (edge + level), color / (color + 2 * level)


def _spectral(light, noise, pilot=None):
    """Resolve directions in a large window, then localise them in a smaller one."""
    n = 24 if pilot is None else 12
    step = n // 3
    # With three overlaps the squared Hann windows sum to 9/8 on each axis.
    hann = np.sin(np.pi * (np.arange(n) + 0.5) / n) ** 2
    window = (np.outer(hann, hann) * (8 / 9)).astype(np.float32)
    freq2 = np.fft.fftfreq(n)[:, None] ** 2 + np.fft.rfftfreq(n) ** 2
    # Natural image power falls faster with frequency than demosaiced noise.
    spectrum = 1.4 / (1 + (freq2 / 0.2) ** 2)
    penalty = 2 + np.minimum(24 * freq2, 2) if pilot is None else 0.03 + freq2
    variance = (noise * np.sum(window ** 2) * spectrum * penalty).astype(np.float32)

    pad = n - step
    border = [(pad, pad + (-m) % step) for m in light.shape]

    def frames(a):
        padded = np.pad(a, border, mode="symmetric")
        return np.lib.stride_tricks.sliding_window_view(padded, (n, n))[::step, ::step]

    def transform(batch):
        dc = batch.mean(axis=(-1, -2), keepdims=True)
        return rfft2((batch - dc) * window), dc

    source = frames(light)
    reference = frames(pilot) if pilot is not None else None
    rows, cols = source.shape[:2]
    out = np.zeros(((rows + 2) * step, (cols + 2) * step), np.float32)
    blocks = out.reshape(rows + 2, step, cols + 2, step).swapaxes(1, 2)

    # Work in strips to bound memory despite the ninefold overlap.
    for i in range(0, rows, 16):
        band = slice(i, i + 16)
        f, dc = transform(source[band])
        g = f if reference is None else transform(reference[band])[0]
        power = g.real ** 2 + g.imag ** 2
        floor = dc * variance + 1e-14
        if pilot is None:
            f *= np.maximum(1 - floor / (power + 1e-14), 0)
        else:
            f *= power / (power + floor)  # keep phase from the original
        patch = (irfft2(f, overwrite_x=True) + dc * window) * window
        parts = patch.reshape(len(patch), cols, 3, step, 3, step)
        for j in range(3):
            for k in range(3):
                blocks[i+j:i+j+len(patch), k:k+cols] += parts[:, :, j, :, k, :]
    return out[pad:pad+light.shape[0], pad:pad+light.shape[1]]


def _clean(y, r, b, noise, i=0, region=None):
    """Reconstruct successively finer bands over the denoised low frequencies."""
    if i == len(_LIGHT):
        return y, r, b

    small = tuple(_half(a) for a in (y, r, b))
    clean = _clean(*small, noise, i + 1)
    if region is not None:
        # Only the coarse pyramid needs the full tile border.
        half = tuple(slice(s.start // 2, s.stop // 2) for s in region)
        small = tuple(a[half] for a in small)
        clean = tuple(a[half] for a in clean)
        y, r, b = (a[region] for a in (y, r, b))

    def enlarge(a):
        return _double(a)[:y.shape[0], :y.shape[1]]

    def mean(a):
        return uniform_filter(a, 7 if i < 2 else 5)

    base, red, blue = map(enlarge, clean)
    low = enlarge(small[0])
    dy = y - low
    low = np.maximum(low, 1e-10)
    dr = r - y * (enlarge(small[1]) / low)
    db = b - y * (enlarge(small[2]) / low)

    signal = mean(y)
    grain = noise[0] * _LIGHT[i] * signal + 1e-14
    blotches = noise[1] * _COLOR[i] * (signal + noise[0])
    residual = dy * dy
    power = mean(residual)
    chroma = dr * dr + db * db
    detail = _keep(power, grain)
    if i < 2:
        edges, hues = _edges(*clean, noise[0])
        detail = np.maximum(detail, enlarge(edges))
        hue = 0.5 * enlarge(hues)

    if i == 0:
        # One sample above four times the local RMS can create false colour.
        spike = np.maximum(maximum_filter(residual, 7) / 16 - power, 0)
        # Average magnitudes before squaring to limit the influence of outliers.
        color = _keep(mean(np.sqrt(chroma)) ** 2, (1 - hue) * blotches + spike / 8)
        fine = _spectral(y, noise[0], _spectral(y, noise[0]))
        # Correct only low frequencies to retain texture shared by both scales.
        delta = clean[0] - _half(fine)
        fine += enlarge(_double(_half(delta))[:delta.shape[0], :delta.shape[1]])
        # Reject weak spectral peaks in flats and shadows. Keep some fine grain.
        detail = np.clip(2 * detail - 0.3, 0, detail)
        detail *= np.minimum(base / (8 * noise[0]), 1)
        texture = -0.25 * laplace(y)  # difference from the four neighbours
        wanted = base + detail * (fine - base) + (1 - detail) * _GRAIN[i] * texture
        wanted += color ** 2 * (y - wanted)
    else:
        color = _keep(mean(chroma), blotches, 2 if i == len(_COLOR) - 1 else 1)
        if i == 1:
            color = np.maximum(color, hue)
        wanted = base + np.maximum(detail, _GRAIN[i]) * dy
    wanted = np.maximum(wanted, 0)

    # Fade the colour slope on the dark side of an edge.
    guide = (wanted - base) * np.minimum(4 * y / low, 1)

    def restore(channel, coarse, change):
        ratio = np.clip(coarse / np.maximum(base, 1e-10), 0, 4)
        slope = uniform_filter(mean(change * dy) / (power + grain), 3)
        guided = slope * guide
        if i == 0:  # strong colour alone can identify a thin line
            change = change + color * (channel - ratio * y - change)
        return ratio * wanted + guided + color * (change - guided)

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

    # Align tiles to every pyramid level and both transform strides.
    rows = _ROWS + (-_ROWS) % (2 ** len(_LIGHT))

    def tile(origin):
        y, x = origin
        top, left = (max(p - _BORDER, 0) for p in (y, x))
        patch = native[top:y + rows + _BORDER, left:x + rows + _BORDER]
        r, g, b = np.moveaxis(patch, -1, 0)
        offsets = y - top, x - left
        region = tuple(slice(max(v - _MARGIN, 0), v + rows + _MARGIN) for v in offsets)
        light, red, blue = _clean((r + 2 * g + b) / 4, r, b, noise, region=region)
        target = np.s_[y:y + rows, x:x + rows]
        out = result[target]
        row, col = (min(v, _MARGIN) for v in offsets)
        area = np.s_[row:row + len(out), col:col + out.shape[1]]
        out[..., 0], out[..., 2] = red[area], blue[area]
        out[..., 1] = 2 * light[area] - (red[area] + blue[area]) / 2
        np.clip(out, 0, limit, out=out)
        np.copyto(out, limit, where=native[target] >= limit)

    tiles = ((y, x) for y in range(0, height, rows) for x in range(0, width, rows))
    with ThreadPoolExecutor(_THREADS) as pool:
        list(pool.map(tile, tiles))
    return result
