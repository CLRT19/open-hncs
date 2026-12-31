"""Remove the red and blue fringes that lenses leave on edges, mostly near the corners.

A lens draws red and blue at slightly different sizes than green. Sony cameras know by how much
for the lens in use, and note it in every raw file. This resizes red and blue to match green.
"""

import struct
from concurrent.futures import ThreadPoolExecutor

import numpy as np
from scipy.ndimage import map_coordinates

from hncs.dcp import read_tags

_SUB_DIRECTORY, _FRINGES = 0x14A, 0x7035
_UNIT = 2.0 ** -21  # Sony stores the difference in size in these steps
_ROWS = 256  # work through the photo in strips, to save memory
_MARGIN = 32  # rows to read beyond each strip; red and blue move by up to about 10
_THREADS = 4


def fringe_table(raw_path):
    """Sony's note about the lens, or None if the file has none."""
    try:
        with open(raw_path, "rb") as file:
            data = file.read(1 << 20)
        return read_tags(data, int(read_tags(data)[1][_SUB_DIRECTORY][0]))[1].get(_FRINGES)
    except (ValueError, KeyError, IndexError, struct.error):
        return None  # another make of camera


def remove_fringes(native, table):
    """Return linear camera RGB with red and blue lined up with green.

    The table starts with how many numbers follow: half of them for red, then half for blue, from
    the centre of the photo to its corners. All are zero if the camera does not know the lens."""
    steps = 0 if table is None else int(table[0]) // 2
    if steps < 2 or len(table) < 1 + 2 * steps or not np.any(table[1:]):
        return native
    height, width = native.shape[:2]
    corner = np.hypot(height, width) / 2
    distances = (np.arange(steps) + 0.5) / (steps - 1) * corner
    across = np.arange(width) - (width - 1) / 2

    def strip(top):
        rows = np.arange(top, min(top + _ROWS, height))
        first = max(top - _MARGIN, 0)
        source = native[first:rows[-1] + 1 + _MARGIN]
        down = (rows - (height - 1) / 2)[:, None]
        distance = np.hypot(down, across)
        result = native[top:top + _ROWS].copy()
        for channel, sizes in ((0, table[1:1 + steps]), (2, table[1 + steps:1 + 2 * steps])):
            stretch = np.interp(distance, distances, sizes * _UNIT)
            spots = [rows[:, None] - first + down * stretch, np.arange(width) + across * stretch]
            moved = map_coordinates(source[..., channel], spots, order=3, mode="nearest")
            result[..., channel] = np.maximum(moved, 0)
        return result

    with ThreadPoolExecutor(_THREADS) as pool:
        return np.concatenate(list(pool.map(strip, range(0, height, _ROWS))))
