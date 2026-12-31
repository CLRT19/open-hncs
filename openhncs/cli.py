"""Command line: `openhncs install` and `openhncs render`."""

import argparse
import os
import sys

from openhncs.camera import YOUR_PROFILES, OpenHNCSError, camera_name, load_calibration
from openhncs.dcp import write_dcp
from openhncs.look import LOOKS
from openhncs.raw import render, save, shot_details

RAW_EXTENSIONS = (".arw", ".sr2", ".cr2", ".cr3", ".nef", ".raf", ".rw2", ".orf", ".pef", ".dng", ".3fr", ".fff")
FINISHED_EXTENSIONS = (".jpg", ".jpeg", ".tif", ".tiff")


def _parser():
    parser = argparse.ArgumentParser(prog="openhncs", description="Hasselblad colour for your raw files.")
    commands = parser.add_subparsers(dest="command", required=True)

    command = commands.add_parser("install", help="add the looks to Lightroom and Photoshop")
    command.add_argument("camera", help='a raw photo from your camera, or its name: "Sony ILCE-7RM3"')
    command.add_argument("-o", "--output", metavar="FOLDER", default=YOUR_PROFILES,
                         help="where to put the profiles (default: Adobe's folder)")
    command.set_defaults(run=_install)

    command = commands.add_parser("render", help="develop raw photos to JPEG or TIFF",
                                  description="Develop raw photos. DSC1.ARW becomes DSC1-hncs-x2d.jpg. "
                                              "No file is ever replaced: a second version gets -2 at the end.")
    command.add_argument("photos", nargs="+", metavar="photo", help="raw photos, or folders of them")
    command.add_argument("-o", "--output", metavar="FOLDER", help="where to put the results (default: next to each photo)")
    command.add_argument("--look", choices=LOOKS, default="x2d", help="x2d (default) or x1d")
    command.add_argument("--ev", type=float, default=0.0, help="extra exposure in stops")
    command.add_argument("--tiff", action="store_true", help="write 16-bit TIFF instead of JPEG")
    command.add_argument("--half", action="store_true", help="half resolution, much faster")
    command.add_argument("--camera", help='camera name, if the file does not say: "Sony ILCE-7RM3"')
    command.set_defaults(run=_render)
    return parser


def _install(args):
    if not args.output:
        raise OpenHNCSError("Adobe has no apps for this system. Choose a folder with -o.")
    camera = os.path.expanduser(args.camera)
    if os.path.isdir(camera):
        raise OpenHNCSError(f"{camera} is a folder. Choose one raw photo in it.")
    if os.path.isfile(camera):
        camera = camera_name(camera)
    elif os.path.dirname(camera) or camera.lower().endswith(RAW_EXTENSIONS + FINISHED_EXTENSIONS):
        raise OpenHNCSError(f"There is no file {camera}")
    calibration = load_calibration(camera)
    os.makedirs(args.output, exist_ok=True)
    for look in LOOKS.values():
        name = f"{calibration['UniqueCameraModel']} {look.name}.dcp"
        write_dcp(os.path.join(args.output, name), look.profile(calibration))
        print(f"Added {look.name}")
    print()
    if args.output == YOUR_PROFILES:
        print("Lightroom Classic and Photoshop: restart the app. Both looks are now in the profile browser.")
    print(f"Lightroom: choose File > Import Profiles & Presets, and select the new files in\n{args.output}")


def _find_photos(paths):
    """Replace every folder by the raw photos in it."""
    for path in map(os.path.expanduser, paths):
        if not os.path.isdir(path):
            yield path
            continue
        # Names that start with a dot are leftovers of macOS, not photos.
        names = [name for name in sorted(os.listdir(path))
                 if name.lower().endswith(RAW_EXTENSIONS) and not name.startswith(".")]
        if not names:
            raise OpenHNCSError(f"There are no raw photos in {path}")
        yield from (os.path.join(path, name) for name in names)


def _free_path(stem, extension):
    """The first name that is not taken, because the user may have edited the earlier file."""
    path, copy = f"{stem}.{extension}", 1
    while os.path.exists(path):
        copy += 1
        path = f"{stem}-{copy}.{extension}"
    return path


def _render(args):
    if args.output:
        if args.output.lower().endswith(FINISHED_EXTENSIONS):
            raise OpenHNCSError("-o takes a folder, not the name of a photo.")
        os.makedirs(args.output, exist_ok=True)
    failed = 0
    for photo in list(_find_photos(args.photos)):
        try:
            image = render(photo, args.look, args.ev, args.camera, args.half)
        except (OpenHNCSError, OSError) as error:
            failed += 1
            _report(f"{photo}: {getattr(error, 'strerror', None) or error}")
            continue
        folder, name = os.path.split(photo)
        stem = os.path.join(args.output or folder, f"{os.path.splitext(name)[0]}-hncs-{args.look}")
        path = _free_path(stem, "tif" if args.tiff else "jpg")
        try:
            save(image, path, shot_details(photo))
        except OSError:
            raise OpenHNCSError(f"Could not write {path}. Is the drive full, or the folder locked?") from None
        print(path, flush=True)  # at once, so that a stopped run still shows what is done
    return 1 if failed else 0


def _report(problem):
    print(f"openhncs: {problem}", file=sys.stderr)


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # Windows would otherwise stop at a file name it cannot print
    args = _parser().parse_args(argv)
    if args.output:
        args.output = os.path.expanduser(args.output)
    try:
        return args.run(args) or 0
    except (OpenHNCSError, OSError) as error:
        _report(error)
        return 1
    except KeyboardInterrupt:
        _report("stopped")
        return 130
