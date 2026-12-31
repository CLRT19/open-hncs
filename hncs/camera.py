"""Find out which camera took a raw file, and load Adobe's calibration for it.

Adobe measured how each camera sees colour and installs the result with Lightroom, Camera Raw
and the free DNG Converter. We read it from there; none of it is part of this project.
"""

import os
import re
import struct
import sys

from hncs.dcp import read_dcp, read_tags

PROFILE_FOLDERS = [
    "/Applications/Adobe Lightroom.app/Contents/Resources/CameraProfiles",
    "/Applications/Adobe Lightroom CC/Adobe Lightroom.app/Contents/Resources/CameraProfiles",
    "/Applications/Adobe Lightroom Classic/Adobe Lightroom Classic.app/Contents/Resources/CameraProfiles",
    "/Library/Application Support/Adobe/CameraRaw/CameraProfiles",
    os.path.join(os.environ.get("PROGRAMDATA", r"C:\ProgramData"), "Adobe", "CameraRaw", "CameraProfiles"),
]
# Where Lightroom Classic and Photoshop look for profiles that you add yourself.
YOUR_PROFILES = {
    "darwin": os.path.expanduser("~/Library/Application Support/Adobe/CameraRaw/CameraProfiles"),
    "win32": os.path.join(os.environ.get("APPDATA", ""), "Adobe", "CameraRaw", "CameraProfiles"),
}.get(sys.platform)
SUFFIX = " Adobe Standard.dcp"
_MAKE, _MODEL, _SENSOR_DATA = 271, 272, 330
_REQUIRED = ("ColorMatrix1", "ColorMatrix2", "ForwardMatrix1", "ForwardMatrix2")


class HNCSError(Exception):
    """Something the user can solve. The message says how."""


def camera_name(raw_path):
    """Read "Make Model" from a raw file that is based on TIFF, such as ARW, NEF, CR2 or DNG."""
    with open(raw_path, "rb") as file:
        data = file.read(1 << 20)
    if data.startswith(b"\xff\xd8"):
        raise HNCSError("This is a JPEG. Choose the raw photo, a file ending in .ARW on a Sony.")
    try:
        _, tags = read_tags(data)
        return f"{tags[_MAKE].split()[0]} {tags[_MODEL]}"
    except (ValueError, KeyError, IndexError, AttributeError, struct.error):
        raise HNCSError("This does not look like a raw photo. If it is one, name the camera: hncs install "
                        '"Fujifilm X-T5", or hncs render --camera "Fujifilm X-T5".') from None


def sensor_tags(raw_path):
    """What a raw file says about its sensor data, as {tag number: value}. Empty if it says nothing."""
    try:
        with open(raw_path, "rb") as file:
            data = file.read(1 << 20)
        return read_tags(data, int(read_tags(data)[1][_SENSOR_DATA][0]))[1]
    except (ValueError, KeyError, IndexError, struct.error):
        return {}


def _key(name):
    """Compare names loosely, and accept makers that repeat their name ("Canon Canon EOS R5")."""
    words = re.sub(r"[^a-z0-9+]+", " ", name.lower()).split()
    return tuple(words[1:] if words[:1] == words[1:2] else words)


def load_calibration(camera, folders=None):
    """Load Adobe's profile for a camera name such as "Sony ILCE-7RM3"."""
    wanted = _key(camera)
    installed = False
    for folder in folders or PROFILE_FOLDERS:
        folder = os.path.join(folder, "Adobe Standard")
        if not os.path.isdir(folder):
            continue
        installed = True
        for name in os.listdir(folder):
            if name.endswith(SUFFIX) and _key(name[:-len(SUFFIX)]) == wanted:
                profile = read_dcp(os.path.join(folder, name))
                if any(len(profile.get(tag, ())) != 9 for tag in _REQUIRED):
                    raise HNCSError(f"Adobe's calibration for the {camera} is too old to use here.")
                return profile
    if installed:
        raise HNCSError(f'Adobe has no calibration for "{camera}". Check the name, or update Lightroom.')
    raise HNCSError("Adobe's camera calibration is not installed. "
                      "Install Lightroom, Photoshop, or the free Adobe DNG Converter.")
