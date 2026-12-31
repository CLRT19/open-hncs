"""OpenHNCS 1.5.0 (a6f9cda), kept only for the noise comparison. The same filter without threading."""

import numpy as np
from scipy.ndimage import uniform_filter


def reduce_color_noise(native, white_balance):
    gain = np.asarray(white_balance[:3], np.float32) / np.float32(white_balance[1])
    r, g, b = np.moveaxis(np.sqrt(native * gain), -1, 0)

    def statistics(channel):
        mean = uniform_filter(channel, 17)
        return mean, np.maximum(uniform_filter(channel ** 2, 17) - mean ** 2, 0)

    def smooth(channel):
        # 1.5.0 estimated noise in strips, then filtered across their boundaries.
        strips = [statistics(channel[y:y + 128])[1][::8, ::8] for y in range(0, len(native), 128)]
        quiet = np.vstack(strips)[native[::8, ::8, 1] < 0.99]
        noise = np.percentile(quiet, 15) if quiet.size else 0
        mean, variance = statistics(channel)
        keep = np.maximum(variance - 2 * noise, 0) / np.maximum(variance, 1e-12)
        return mean + keep * (channel - mean)

    red, blue = smooth(r - g), smooth(b - g)
    green = (r + 2 * g + b) / 4 - (red + blue) / 4
    clean = np.maximum(np.stack([green + red, green, green + blue], -1), 0) ** 2 / gain
    area = (17, 17, 1)
    return clean * (uniform_filter(native, area) + 1e-6) / (uniform_filter(clean, area) + 1e-6)
