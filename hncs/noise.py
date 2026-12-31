"""Remove colour noise, the red, green and blue speckle of high ISO files.

Brightness is left alone, so fine detail and natural grain stay. This is also what Lightroom
does by default.
"""

import numpy as np
from scipy.ndimage import uniform_filter

WINDOW = 17  # pixels; wide enough to average out blotches, narrow enough to follow edges


def _smooth(channel):
    """Average flat areas and keep real colour detail, judged by the photo's own noise level."""
    mean = uniform_filter(channel, WINDOW)
    variance = np.maximum(uniform_filter(channel * channel, WINDOW) - mean * mean, 0)
    noise = np.percentile(variance[::8, ::8], 25)  # the flattest quarter of the photo shows only noise
    keep = np.maximum(variance - 2 * noise, 0) / np.maximum(variance, 1e-12)
    return mean + keep * (channel - mean)


def reduce_color_noise(native, white_balance):
    """Clean linear camera RGB. Works on square roots, where noise is about equally strong everywhere."""
    gain = np.asarray(white_balance[:3], dtype=np.float32)
    gain = gain / gain[1]
    r, g, b = np.moveaxis(np.sqrt(native * gain), -1, 0)
    brightness = (r + 2 * g + b) / 4
    red, blue = _smooth(r - g), _smooth(b - g)
    green = brightness - (red + blue) / 4
    clean = np.maximum(np.stack([green + red, green, green + blue], -1), 0) ** 2 / gain

    # Averaging square roots darkens the noisiest channel, which would tint the photo.
    # Give every area back the average colour it had.
    area = (WINDOW, WINDOW, 1)
    return clean * (uniform_filter(native, area) + 1e-6) / (uniform_filter(clean, area) + 1e-6)
