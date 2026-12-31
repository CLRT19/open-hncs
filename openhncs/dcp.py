"""Read and write DNG camera profiles (.dcp), the files Lightroom and Camera Raw load.

A .dcp is a TIFF file without an image and with its own magic number.
"""

import struct

import numpy as np

DCP_MAGIC = 0x4352
_ASCII, _SHORT, _LONG, _SRATIONAL, _FLOAT = 2, 3, 4, 10, 11

TAGS = {  # name: (tag number, type to write)
    "UniqueCameraModel": (50708, _ASCII),
    "ColorMatrix1": (50721, _SRATIONAL),
    "ColorMatrix2": (50722, _SRATIONAL),
    "CalibrationIlluminant1": (50778, _SHORT),
    "CalibrationIlluminant2": (50779, _SHORT),
    "ProfileCalibrationSignature": (50932, _ASCII),
    "ProfileName": (50936, _ASCII),
    "HueSatMapDims": (50937, _LONG),
    "HueSatMapData1": (50938, _FLOAT),
    "HueSatMapData2": (50939, _FLOAT),
    "ToneCurve": (50940, _FLOAT),
    "EmbedPolicy": (50941, _LONG),
    "Copyright": (50942, _ASCII),
    "ForwardMatrix1": (50964, _SRATIONAL),
    "ForwardMatrix2": (50965, _SRATIONAL),
    "LookTableDims": (50981, _LONG),
    "LookTableData": (50982, _FLOAT),
    "LookTableEncoding": (51108, _LONG),
    "BaselineExposureOffset": (51109, _SRATIONAL),
    "DefaultBlackRender": (51110, _LONG),
}
_NAMES = {number: name for name, (number, _) in TAGS.items()}
_SIZES = {1: 1, 2: 1, 3: 2, 4: 4, 5: 8, 7: 1, 8: 2, 9: 4, 10: 8, 11: 4, 12: 8}
_DTYPES = {1: "u1", 3: "u2", 4: "u4", 7: "u1", 8: "i2", 9: "i4", 11: "f4", 12: "f8"}


def read_tags(data, directory=None):
    """Return (magic number, {tag number: value}) for one directory of TIFF-like bytes.

    The directory is given by its position in the file. The default is the first one."""
    order = {b"II": "<", b"MM": ">"}.get(data[:2])
    if order is None:
        raise ValueError("not a TIFF-like file")
    magic, first = struct.unpack_from(order + "HI", data, 2)
    directory = first if directory is None else directory
    count, = struct.unpack_from(order + "H", data, directory)
    tags = {}
    for entry in range(directory + 2, directory + 2 + 12 * count, 12):
        number, kind, length = struct.unpack_from(order + "HHI", data, entry)
        if kind not in _SIZES:
            continue
        size = _SIZES[kind] * length
        start = entry + 8 if size <= 4 else struct.unpack_from(order + "I", data, entry + 8)[0]
        raw = data[start:start + size]
        if len(raw) < size:
            continue
        if kind == _ASCII:
            tags[number] = raw.split(b"\0")[0].decode("utf-8", "replace")
        elif kind in (5, _SRATIONAL):
            pairs = np.frombuffer(raw, order + ("u4" if kind == 5 else "i4")).reshape(-1, 2)
            tags[number] = pairs[:, 0] / np.where(pairs[:, 1] == 0, 1, pairs[:, 1])
        else:
            tags[number] = np.frombuffer(raw, order + _DTYPES[kind])
    return magic, tags


def read_dcp(path):
    """Read a profile as {tag name: text or array}. Tags this project does not use are dropped."""
    with open(path, "rb") as file:
        magic, tags = read_tags(file.read())
    if magic != DCP_MAGIC:
        raise ValueError(f"not a camera profile: {path}")
    return {_NAMES[number]: value for number, value in tags.items() if number in _NAMES}


def _encode(kind, value):
    """Return (number of values, bytes)."""
    if kind == _ASCII:
        data = value.encode("ascii") + b"\0"
        return len(data), data
    values = np.atleast_1d(np.asarray(value, dtype=np.float64)).ravel()
    if kind == _SRATIONAL:
        pairs = np.full((len(values), 2), 1_000_000, "<i4")
        pairs[:, 0] = np.round(values * 1_000_000)
        return len(values), pairs.tobytes()
    return len(values), values.astype("<" + _DTYPES[kind]).tobytes()


def write_dcp(path, profile):
    """Write {tag name: value} as a profile. TIFF requires tags in ascending order."""
    entries = sorted((*TAGS[name], *_encode(TAGS[name][1], value)) for name, value in profile.items())
    directory = struct.pack("<H", len(entries))
    payload = b""
    payload_start = 8 + 2 + 12 * len(entries) + 4
    for number, kind, count, data in entries:
        if len(data) <= 4:
            field = data.ljust(4, b"\0")
        else:
            field = struct.pack("<I", payload_start + len(payload))
            payload += data + b"\0" * (len(data) % 2)
        directory += struct.pack("<HHI", number, kind, count) + field
    header = struct.pack("<2sHI", b"II", DCP_MAGIC, 8)
    with open(path, "wb") as file:
        file.write(header + directory + struct.pack("<I", 0) + payload)
