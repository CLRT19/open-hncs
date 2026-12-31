"""The whole way, from a Sony to a Hasselblad: one scene, photographed with both cameras.

    python -m calibration.same_scene sony.ARW hasselblad.3FR

The Sony raw is developed with OpenHNCS and compared with the picture that Hasselblad stored in its own raw file.
The Hasselblad raw is developed with OpenHNCS and compared too. The gap between the two scores is what changing the
camera costs. Use the same light and the same place for both cameras. Flat scenes work best, because two lenses
never see depth in quite the same way.
"""

import argparse
import io

import cv2
import numpy as np
import rawpy
import torch
from PIL import Image

from calibration.evaluate import KINDS, score
from calibration.fit import Scene, render
from calibration.prepare import BLOCK, BODIES, BRIGHTEST, BRIGHTEST_RAW, LONG_SIDE, WIDEST
from openhncs import LOOKS
from openhncs.camera import camera_name, load_calibration
from openhncs.color import PROPHOTO_TO_XYZ, SRGB_TO_XYZ, calibrate, srgb_decode
from openhncs.raw import decode

FLAT = 0.18  # how much the brightness may vary within one spot, in log units
ALIKE = 0.8  # how well the detail around a spot must agree in the two photos, from -1 to 1
FEWEST_SPOTS = 200
_FROM_PROPHOTO, _FROM_SRGB = (matrix[1].astype(np.float32) for matrix in (PROPHOTO_TO_XYZ, SRGB_TO_XYZ))  # brightness
FOLDERS = {"X1D": "x1d", "X2D II": "x2d", "X2D": "x2d100c", "CFV 100C": "cfv100c"}  # as in prepare.BODIES


def shrink(image):
    scale = LONG_SIDE / max(image.shape)
    return cv2.resize(image, (round(image.shape[1] * scale), round(image.shape[0] * scale)), interpolation=cv2.INTER_AREA)


def body(path):
    """The name of a Hasselblad in prepare.BODIES, or None for another camera."""
    name = camera_name(path)
    return next((folder for part, folder in FOLDERS.items() if "Hasselblad" in name and part in name), None)


def develop(path):
    """The calibrated photo and the raw values, both small."""
    hasselblad = body(path)
    camera = BODIES[hasselblad][0] if hasselblad else camera_name(path)
    native, white_balance = decode(path, half_size=True, upright=False)
    native = shrink(native)
    return calibrate(native, white_balance, load_calibration(camera)), native


def hasselblad_picture(path):
    """The picture inside a Hasselblad raw, in linear light."""
    with rawpy.imread(path) as raw:
        picture = raw.extract_thumb()
    if picture.format == rawpy.ThumbFormat.JPEG:
        pixels = np.array(Image.open(io.BytesIO(picture.data)).convert("RGB"))
    else:
        pixels = picture.data
    return srgb_decode(shrink(pixels) / 255).astype(np.float32)


def detail(light):
    """Local contrast alone, so that two cameras and two exposures look alike."""
    log = np.log(np.maximum(light, 0) + 1e-3)
    log -= cv2.GaussianBlur(log, (0, 0), 20)
    return log / (np.sqrt(cv2.GaussianBlur(log ** 2, (0, 0), 20)) + 1e-2)


def align(photo, reference):
    """The homography that takes places in `reference` to the same places in `photo`."""
    find = cv2.SIFT_create(6000)
    views = [np.uint8(np.clip(detail(image) * 40 + 128, 0, 255)) for image in (photo, reference)]
    (here, a), (there, b) = (find.detectAndCompute(view, None) for view in views)
    pairs = [first for first, second in cv2.BFMatcher().knnMatch(b, a, k=2) if first.distance < 0.75 * second.distance]
    if len(pairs) < 12:
        raise SystemExit("These two photos do not seem to show the same scene.")
    matrix, good = cv2.findHomography(np.float32([there[m.queryIdx].pt for m in pairs]),
                                      np.float32([here[m.trainIdx].pt for m in pairs]), cv2.USAC_MAGSAC, 2.0)
    if matrix is None or good.sum() < 12:
        raise SystemExit("These two photos do not seem to show the same scene.")
    return cv2.findTransformECC(detail(reference), detail(photo), matrix.astype(np.float32), cv2.MOTION_HOMOGRAPHY,
                                (3, 100, 1e-6), None, 5)[1]


def warp(image, matrix, size):
    return cv2.warpPerspective(image, matrix, size, flags=cv2.INTER_AREA | cv2.WARP_INVERSE_MAP, borderValue=(-9,) * 3)


def spots(developed, native, picture):
    """The same flat, unclipped places in a developed photo and in Hasselblad's picture, as a Scene."""
    light, wanted = developed @ _FROM_PROPHOTO, picture @ _FROM_SRGB
    height, width = picture.shape[:2]
    matrix = align(light, wanted)
    y, x = np.mgrid[0:height, 0:width].astype(np.float32)
    place = cv2.perspectiveTransform(np.stack([x, y], -1), matrix)
    middle = np.array([native.shape[1], native.shape[0]]) / 2
    radius = np.linalg.norm(place - middle, axis=-1) / np.linalg.norm(middle)
    developed, native = (warp(image, matrix, (width, height)) for image in (developed, native))
    light = developed @ _FROM_PROPHOTO
    ours, theirs = detail(light), detail(wanted)

    def near(z):
        return cv2.GaussianBlur(z, (0, 0), 8)
    alike = near(ours * theirs) / np.sqrt(near(ours ** 2) * near(theirs ** 2) + 1e-6)
    own = 2 * np.hypot(y - height / 2, x - width / 2) / np.hypot(height, width)
    bad = ((developed.min(-1) < 0) | (native.min(-1) < 0) | (native.max(-1) > BRIGHTEST_RAW) | (picture.max(-1) >= BRIGHTEST)
           | (radius > WIDEST) | (own > WIDEST) | (alike < ALIKE))
    h, w = height // BLOCK, width // BLOCK

    def blocks(z):
        return z[:h * BLOCK, :w * BLOCK].reshape(h, BLOCK, w, BLOCK, -1)
    flat = [blocks(np.log(np.maximum(image, 0) + 1e-3)).std((1, 3))[..., 0] < FLAT
            for image in (light, wanted)]
    usable = ~blocks(bad)[..., 0].any((1, 3)) & flat[0] & flat[1]
    if usable.sum() < FEWEST_SPOTS:
        raise SystemExit(f"Only {usable.sum()} spots can be compared. Choose photos with less depth, or closer framing.")
    source, target, edge = (torch.tensor(blocks(z).mean((1, 3))[usable], dtype=torch.float32)
                            for z in (developed, picture, radius))
    return Scene("", "", "", "", False, source, target, edge[:, 0] ** 2), usable


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("sony", help="the raw photo from the Sony, or any other camera")
    parser.add_argument("hasselblad", help="the raw photo from the Hasselblad, .3FR or .fff, not edited")
    given = parser.parse_args()
    if not body(given.hasselblad):
        parser.error("the second photo must be a raw file from an X or CFV Hasselblad")
    look = LOOKS[BODIES[body(given.hasselblad)][1]]
    table, curve = torch.tensor(look.table), torch.tensor(look.curve)
    picture = hasselblad_picture(given.hasselblad)
    for path in (given.sony, given.hasselblad):
        scene, usable = spots(*develop(path), picture)
        result = score(lambda prophoto: render(table, curve, prophoto), scene)
        print(f"{camera_name(path):32s} {usable.sum():6d} spots  " + "  ".join(f"{kind} {result[kind]:.2f}" for kind in KINDS))


if __name__ == "__main__":
    main()
