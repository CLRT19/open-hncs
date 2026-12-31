"""Command line: `hncs install` and `hncs render`."""

import argparse
import os
import sys

import rawpy

from hncs.camera import YOUR_PROFILES, CameraError, camera_name, load_calibration
from hncs.dcp import write_dcp
from hncs.look import LOOKS
from hncs.raw import render, save, shot_details


RAW_EXTENSIONS = (".arw", ".cr2", ".cr3", ".nef", ".raf", ".rw2", ".orf", ".dng", ".3fr", ".fff", ".jpg", ".jpeg")


def _parser():
    parser = argparse.ArgumentParser(prog="hncs", description="Hasselblad colour for your raw files.")
    commands = parser.add_subparsers(dest="command", required=True)

    command = commands.add_parser("install", help="add the looks to Lightroom and Photoshop")
    command.add_argument("camera", help='a raw file from your camera, or its name: "Sony ILCE-7RM3"')
    command.add_argument("-o", "--output", default=YOUR_PROFILES, help="folder to write to (default: Adobe's)")
    command.set_defaults(run=_install)

    command = commands.add_parser("render", help="develop raw files to JPEG or TIFF")
    command.add_argument("raws", nargs="+", metavar="raw")
    command.add_argument("-o", "--output", help="folder to write to (default: next to each raw)")
    command.add_argument("--look", choices=LOOKS, default="x2d", help="x2d (default) or x1d")
    command.add_argument("--ev", type=float, default=0.0, help="extra exposure in stops")
    command.add_argument("--tiff", action="store_true", help="write 16-bit TIFF instead of JPEG")
    command.add_argument("--half", action="store_true", help="half resolution, much faster")
    command.add_argument("--camera", help="camera name, if the file does not say")
    command.set_defaults(run=_render)
    return parser


def _install(args):
    if not args.output:
        raise CameraError("Adobe has no apps for this system. Choose a folder with -o.")
    camera = os.path.expanduser(args.camera)
    if os.path.isfile(camera):
        camera = camera_name(camera)
    elif os.path.dirname(camera) or os.path.splitext(camera)[1].lower() in RAW_EXTENSIONS:
        raise CameraError(f"There is no file {camera}")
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


def _render(args):
    if args.output:
        os.makedirs(args.output, exist_ok=True)
    extension = "tif" if args.tiff else "jpg"
    written, failed = set(), 0
    for raw in args.raws:
        raw = os.path.expanduser(raw)
        folder, name = os.path.split(raw)
        stem = path = os.path.join(args.output or folder, f"{os.path.splitext(name)[0]}-hncs-{args.look}")
        copy = 1
        while path in written:  # two folders can hold photos with the same name
            copy += 1
            path = f"{stem}-{copy}"
        try:
            save(render(raw, args.look, args.ev, args.camera, args.half), f"{path}.{extension}", shot_details(raw))
        except rawpy.LibRawError:
            failed += _report(f"{raw} is damaged, or not a raw file")
        except (CameraError, OSError) as error:
            failed += _report(error)
        else:
            written.add(path)
            print(f"{path}.{extension}")
    return 1 if failed else 0


def _report(problem):
    print(f"hncs: {problem}", file=sys.stderr)
    return 1


def main(argv=None):
    args = _parser().parse_args(argv)
    if args.output:
        args.output = os.path.expanduser(args.output)
    try:
        return args.run(args) or 0
    except (CameraError, OSError) as error:
        return _report(error)
