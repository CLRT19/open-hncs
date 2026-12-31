"""Remove the noise of high ISO files: speckle, colour blotches, and some of the grain.

Hasselblad does this too. On one of their ISO 6400 photos, this brings our noise close to
the noise in their own picture. The photo itself says how noisy it is, so a clean one is
hardly touched.
"""

from concurrent.futures import ThreadPoolExecutor

import numpy as np
from scipy.ndimage import uniform_filter

# Areas to average, in pixels. Blotches are up to 60 pixels wide, so quiet places need a wide one.
NARROW, WINDOW, WIDE = 9, 13, 61
CLEAN, NOISY = 0.003, 0.013  # noise in brightness where the strong part begins, and where it is complete
GRAIN = 0.69  # the most grain to remove; without any, skies look like plastic

_BLOCK, _BLOCKS = 16, 80  # measure the noise in up to 80 x 80 small blocks
_ROWS = 192  # work through the photo in strips, to save memory
_REACH = WIDE // 2 + WINDOW // 2
_THREADS = 4


def _brightness(rgb):
    return (rgb[..., 0] + 2 * rgb[..., 1] + rgb[..., 2]) / 4


def _color(rgb):
    """Red minus green and blue minus green, as square roots.

    On square roots, noise is about equally strong in dark and bright areas."""
    r, g, b = np.moveaxis(np.sqrt(rgb), -1, 0)
    return r - g, b - g


def _statistics(channel, window):
    mean = uniform_filter(channel, window)
    return mean, np.maximum(uniform_filter(channel * channel, window) - mean * mean, 0)


def measure_noise(balanced):
    """The variance of brightness and of both colours, where the photo shows nothing but noise."""
    height, width = balanced.shape[:2]
    size = min(_BLOCK, height, width)
    rows, columns = (np.linspace(0, side - size, min(_BLOCKS, side // size), dtype=int)[:, None] + np.arange(size)
                     for side in (height, width))
    blocks = balanced[rows[:, None, :, None], columns[None, :, None, :]].reshape(-1, size, size, 3)
    brightest = blocks.max((1, 2, 3))
    usable = (brightest < 0.98) & (blocks[..., 1].mean((1, 2)) > 0.001)  # blown out or black areas show no noise
    if not usable.any():
        usable = brightest < 0.99
    if not usable.any():
        return np.zeros(3, np.float32)
    channels = _brightness(np.sqrt(blocks)), *_color(blocks)
    return np.array([np.percentile(channel.var((1, 2))[usable], 18) for channel in channels], np.float32)


def _lines(channel, mean):
    """How far a short line through each pixel differs from its surroundings, in four directions.

    A thin branch covers too few pixels to stand out in a square window."""
    change = channel - mean
    padded = np.pad(change, 2, mode="edge")
    falling = change + padded[1:-3, 1:-3] + padded[3:-1, 3:-1] + padded[:-4, :-4] + padded[4:, 4:]
    rising = change + padded[1:-3, 3:-1] + padded[3:-1, 1:-3] + padded[4:, :-4] + padded[:-4, 4:]
    straight = [np.abs(uniform_filter(channel, shape) - mean) for shape in ((1, 7), (7, 1))]
    return np.maximum.reduce([*straight, np.abs(falling) / 5, np.abs(rising) / 5])


def _clean(rgb, noise):
    strength = np.clip((np.sqrt(noise[0]) - CLEAN) / (NOISY - CLEAN), 0, 1)

    # Real colour differences are stronger than the noise, nearby or across a wide area.
    detail = trend = 0
    for channel, level in zip(_color(rgb), np.maximum(noise[1:], 1e-12)):
        mean, variance = _statistics(channel, WINDOW)
        detail = np.maximum(detail, np.maximum(variance, 0.32 * _lines(channel, mean) ** 2) / level)
        if strength > 0:
            trend = np.maximum(trend, _statistics(mean, WIDE)[1] / level)
    keep = np.maximum(1 - (3.15 / np.maximum(detail, 1e-6)) ** 3, 0)[..., None]

    # Where brightness varies no more than its noise, there is only grain.
    brightness = _brightness(rgb)
    mean, variance = _statistics(brightness, WINDOW)
    flat = np.minimum(1.45 * 4 * noise[0] * mean / np.maximum(variance, 1e-12), 1)

    # Average the colour, as widely as the photo allows, and give it the brightness of each pixel.
    color = uniform_filter(rgb, (NARROW, NARROW, 1))
    if strength > 0:
        quiet = strength * np.clip(2 - 6 * trend, 0, 1) * np.minimum(2 * flat, 1)
        color += quiet[..., None] * (uniform_filter(rgb, (WIDE, WIDE, 1)) - color)
    wanted = brightness + GRAIN * strength * flat ** 2 * (mean - brightness)
    smooth = color * (wanted / np.maximum(_brightness(color), 1e-10))[..., None]
    return smooth + keep * (rgb - smooth)


def reduce_noise(native, white_balance):
    """Return a cleaned copy of linear camera RGB."""
    gain = np.asarray(white_balance[:3], dtype=np.float32)
    gain = gain / gain[1]
    noise = measure_noise(native * gain)
    clean = np.empty_like(native)

    def strip(top):
        start = max(top - _REACH, 0)  # look beyond the strip, so that no seams appear
        cleaned = _clean(native[start:top + _ROWS + _REACH] * gain, noise) / gain
        clean[top:top + _ROWS] = cleaned[top - start:top - start + _ROWS]

    with ThreadPoolExecutor(_THREADS) as pool:
        list(pool.map(strip, range(0, len(native), _ROWS)))
    return clean
