"""Find out which camera took a raw file, and load Adobe's calibration for it.

Adobe measured how each camera sees colour and installs the result with Lightroom, Camera Raw
and the free DNG Converter. We read it from there; none of it is part of this project.
"""

import glob
import os
import re
import struct
import sys
from statistics import mode

from openhncs.dcp import read_dcp, read_tags

PROFILE_FOLDERS = [
    "/Applications/Adobe Lightroom.app/Contents/Resources/CameraProfiles",
    "/Applications/Adobe Lightroom CC/Adobe Lightroom.app/Contents/Resources/CameraProfiles",
    "/Applications/Adobe Lightroom Classic/Adobe Lightroom Classic.app/Contents/Resources/CameraProfiles",
    "/Library/Application Support/Adobe/CameraRaw/CameraProfiles",
    os.path.join(os.environ.get("PROGRAMDATA", r"C:\ProgramData"), "Adobe", "CameraRaw", "CameraProfiles"),
    *glob.glob(os.path.join(os.environ.get("PROGRAMFILES", r"C:\Program Files"), "Adobe", "*", "Resources", "CameraProfiles")),
]
# Where Lightroom Classic and Photoshop look for profiles that you add yourself.
YOUR_PROFILES = {
    "darwin": os.path.expanduser("~/Library/Application Support/Adobe/CameraRaw/CameraProfiles"),
    "win32": os.path.join(os.environ.get("APPDATA", ""), "Adobe", "CameraRaw", "CameraProfiles"),
}.get(sys.platform)
SUFFIX = " Adobe Standard.dcp"
_MAKE, _MODEL, _SENSOR_DATA = 271, 272, 330
_REQUIRED = ("ColorMatrix1", "ColorMatrix2", "ForwardMatrix1", "ForwardMatrix2")


class OpenHNCSError(Exception):
    """Something the user can solve. The message says how."""


def camera_name(raw_path):
    """Read "Make Model" from a raw file that is based on TIFF, such as ARW, NEF, CR2 or DNG."""
    with open(raw_path, "rb") as file:
        data = file.read(1 << 20)
    if data.startswith(b"\xff\xd8"):
        raise OpenHNCSError("This is a JPEG. Choose the raw photo, a file ending in .ARW on a Sony.")
    try:
        _, tags = read_tags(data)
        return f"{tags[_MAKE].split()[0]} {tags[_MODEL]}"
    except (ValueError, KeyError, IndexError, AttributeError, struct.error):
        raise OpenHNCSError("This does not look like a raw photo. If it is one, name the camera: openhncs install "
                        '"Fujifilm X-T5", or openhncs render --camera "Fujifilm X-T5".') from None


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


# Hasselblads write the name of the camera into a raw file, but Adobe calls them by their sensor and filter.
_SENSORS = {_key(camera): _key(sensor) for camera, sensor in (
    ("Hasselblad X1D", "Hasselblad X1D-50"),
    ("Hasselblad X1D-50c", "Hasselblad X1D-50"),
    ("Hasselblad X1D II 50C", "Hasselblad X1D-50"),
    ("Hasselblad X1DM2-50c", "Hasselblad X1D-50"),
    ("Hasselblad X2D 100C", "Hasselblad 100-20-Coated6"),
    ("Hasselblad CFV 100C/907X", "Hasselblad 100-20-Coated6"),
    ("Hasselblad X2D II 100C", "Hasselblad 100-22-Coated6"),
)}


def load_calibration(camera, folders=None):
    """Load Adobe's profile for a camera name such as "Sony ILCE-7RM3"."""
    wanted = _SENSORS.get(_key(camera), _key(camera))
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
                    raise OpenHNCSError(f"Adobe's calibration for the {camera} is too old to use here.")
                return profile
    if installed:
        raise OpenHNCSError(f'Adobe has no calibration for "{camera}". Check the name, or update Lightroom.')
    raise OpenHNCSError("Adobe's camera calibration is not installed. "
                      "Install Lightroom, Photoshop, or the free Adobe DNG Converter.")


def hidden_exposure(camera, folders=None):
    """The stops of exposure Lightroom adds to every raw photo from this camera, without showing it.

    Adobe's profiles that imitate the camera's own colour take this exposure back, and so reveal it."""
    for folder in folders or PROFILE_FOLDERS:
        profiles = glob.glob(os.path.join(glob.escape(os.path.join(folder, "Camera", camera)), "*.dcp"))
        offsets = [float(read_dcp(path).get("BaselineExposureOffset", [0.0])[0]) for path in sorted(profiles)]
        if offsets:
            return round(-mode(offsets), 2)
    return 0.0
