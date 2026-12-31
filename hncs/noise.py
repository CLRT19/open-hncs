"""Remove colour noise, the red, green and blue speckle of high ISO files.

Brightness is left alone, so fine detail and natural grain stay. This is also what Lightroom
does by default.
"""

from concurrent.futures import ThreadPoolExecutor

import numpy as np
from scipy.ndimage import uniform_filter

WINDOW = 17  # pixels; wide enough to average out blotches, narrow enough to follow edges
_ROWS = 128  # work through the photo in strips, to save memory
_THREADS = 4


def _color(native, gain):
    """Brightness, red minus green and blue minus green, all as square roots.

    On square roots, noise is about equally strong in dark and bright areas."""
    r, g, b = np.moveaxis(np.sqrt(native * gain), -1, 0)
    return (r + 2 * g + b) / 4, r - g, b - g


def _statistics(channel):
    mean = uniform_filter(channel, WINDOW)
    return mean, np.maximum(uniform_filter(channel * channel, WINDOW) - mean * mean, 0)


def _smooth(channel, noise):
    """Average flat areas and keep real colour detail, judged by the photo's own noise level."""
    mean, variance = _statistics(channel)
    keep = np.maximum(variance - 2 * noise, 0) / np.maximum(variance, 1e-12)
    return mean + keep * (channel - mean)


def _clean(native, gain, noise):
    brightness, red, blue = _color(native, gain)
    red, blue = _smooth(red, noise[0]), _smooth(blue, noise[1])
    green = brightness - (red + blue) / 4
    clean = np.maximum(np.stack([green + red, green, green + blue], -1), 0) ** 2 / gain

    # Averaging square roots darkens the noisiest channel, which would tint the photo.
    # Give every area back the average colour it had.
    area = (WINDOW, WINDOW, 1)
    return clean * (uniform_filter(native, area) + 1e-6) / (uniform_filter(clean, area) + 1e-6)


def reduce_color_noise(native, white_balance):
    """Return a cleaned copy of linear camera RGB."""
    gain = np.asarray(white_balance[:3], dtype=np.float32)
    gain = gain / gain[1]
    tops = range(0, len(native), _ROWS)

    def variances(top):
        strip = native[top:top + _ROWS]
        usable = strip[::8, ::8, 1] < 0.99  # blown out areas have no noise left to measure
        return np.stack([_statistics(channel)[1][::8, ::8][usable] for channel in _color(strip, gain)[1:]])

    def strip(top):
        start = max(top - 2 * WINDOW, 0)  # look beyond the strip, so that no seams appear
        cleaned = _clean(native[start:top + _ROWS + 2 * WINDOW], gain, noise)
        return cleaned[top - start:top - start + _ROWS]

    with ThreadPoolExecutor(_THREADS) as pool:
        # The flattest parts of the photo show only noise.
        found = np.concatenate(list(pool.map(variances, tops)), 1)
        noise = np.percentile(found, 15, axis=1) if found.size else (0, 0)
        return np.concatenate(list(pool.map(strip, tops)))
