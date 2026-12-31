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
_MAKE, _MODEL = 271, 272
_REQUIRED = ("ColorMatrix1", "ColorMatrix2", "ForwardMatrix1", "ForwardMatrix2")


class CameraError(Exception):
    """The camera is unknown or has no usable calibration. The message says what to do."""


def camera_name(raw_path):
    """Read "Make Model" from a raw file that is based on TIFF, such as ARW, NEF, CR2 or DNG."""
    try:
        with open(raw_path, "rb") as file:
            _, tags = read_tags(file.read(1 << 20))
        return f"{tags[_MAKE].split()[0]} {tags[_MODEL]}"
    except (ValueError, KeyError, IndexError, AttributeError, struct.error):
        raise CameraError(f"Cannot tell which camera took {os.path.basename(raw_path)}. If it is a raw file, name the "
                          'camera: hncs install "Sony ILCE-7RM3", or hncs render --camera "Sony ILCE-7RM3".') from None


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
                    raise CameraError(f"Adobe's calibration for the {camera} is too old to use here.")
                return profile
    if installed:
        raise CameraError(f'Adobe has no calibration for "{camera}". Check the name, or update Lightroom.')
    raise CameraError("Adobe's camera calibration is not installed. "
                      "Install Lightroom, Photoshop, or the free Adobe DNG Converter.")
