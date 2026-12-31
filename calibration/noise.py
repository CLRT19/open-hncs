"""Add noise to one low-ISO raw per shoot. Compare with the unfiltered original in CIEDE2000 so lost detail
counts too. At real high ISO compare grain and edge contrast with Hasselblad's own preview at matched exposure.
The control blurs all channels equally to match OpenHNCS's median Lab variation in 24 quiet squares.
Use --train to try ideas. Otherwise score the test photos and write calibration/noise.json once."""

import argparse
import json
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np
import rawpy
from colour.difference import delta_E_CIE2000
from scipy.ndimage import gaussian_filter, uniform_filter
from scipy.optimize import brentq, minimize_scalar
from calibration.noise_150 import reduce_color_noise
from calibration.prepare import BODIES, DATA, pair_name, samples
from openhncs import LOOKS, camera, color, raw

RESULTS = Path(__file__).with_suffix(".json")
SHIFTS = {1600: (0, 400), 6400: (400, 0), 12800: (400, 400)}
METHODS = ("off", "1.5.0", "OpenHNCS", "blur")

def crops(image, starts, side):
    return np.stack([image[y:y+side, x:x+side] for y, x in starts])

def average(rgb, k):
    n, side = rgb.shape[:2]
    return rgb.reshape(n, side//k, k, side//k, k, -1).mean((2, 4))

def lab(rgb, k=1):
    rgb = average(rgb, k) if k > 1 else rgb
    xyz = color.srgb_decode(rgb) @ (color.SRGB_TO_XYZ.T / color.SRGB_TO_XYZ.sum(1)).astype(np.float32)
    x, y, z = np.moveaxis(np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116), -1, 0)
    return np.stack([116 * y - 16, 500 * (x - y), 200 * (y - z)], -1)

def add_noise(original, black, white, iso, rng):
    scale = (50_000 * 100 / iso) / (white - black)  # electrons per raw count
    noisy = rng.poisson(np.maximum(original - black, 0) * scale) + rng.normal(0, 2, original.shape)
    return np.clip(np.rint(noisy / scale + black), 0, white).astype(original.dtype)

def add_crops(sensor, filename):
    mosaic = sensor.raw_image_visible  # put noisy copies beside each original in memory, then demosaic once
    rows, cols = ((np.arange(0.5, n) * size / n).astype(int) - 159 for size, n in zip(mosaic.shape, (4, 5)))
    starts = np.array([(y, x) for y in rows for x in cols]) // 2 * 2  # same sensor colour
    original = crops(mosaic, starts, 318)
    black = np.tile(np.array(sensor.black_level_per_channel, np.float32)[sensor.raw_pattern], (159, 159))
    for iso, shift in SHIFTS.items():
        rng = np.random.default_rng([zlib.crc32(filename.encode()), iso])
        noisy = add_noise(original, black, sensor.white_level, iso, rng)
        for (y, x), (a, b), tile in zip(starts, starts + shift, noisy):
            mosaic[a-16:a+334, b-16:b+334] = mosaic[y-16:y+334, x-16:x+334]  # copy the neighbours too
            mosaic[a:a+318, b:b+318] = tile
    return starts

def versions(tiles, wb, develop):
    n, side = tiles.shape[:2]
    joined = tiles.reshape(-1, side, 3)  # estimate noise once across all the crops
    clean = raw.reduce_noise(joined, wb)
    grid = range(54, side - 54 - 23, 32)  # 24-pixel squares inside the border
    places = np.array([(i*side+y, x) for i in range(n) for y in grid for x in grid])
    coarse = np.sqrt(average(crops(joined, places, 24), 6))
    spread, green = coarse.var((1, 2)).sum(1), coarse[..., 1].mean((1, 2))
    spread[(green < 0.03) | (green > 0.95)] = np.inf
    quiet = places[np.argsort(spread)[:24]]
    sample = crops(joined, quiet - 48, 120)
    def scatter(image):
        return float(np.median(np.sqrt(lab(develop(image)).var((1, 2)).sum(1))))
    target = scatter(crops(clean, quiet, 24))
    def difference(width):
        blurred = np.stack([cv2.GaussianBlur(tile, (0, 0), width) for tile in sample])
        return scatter(blurred[:, 48:-48, 48:-48]) - target
    width = (brentq(difference, 0.1, 12, xtol=0.001) if difference(0.1) * difference(12) <= 0 else
             minimize_scalar(lambda w: abs(difference(w)), bounds=(0.1, 12), method="bounded").x)
    methods = joined, reduce_color_noise(joined, wb), clean, cv2.GaussianBlur(joined, (0, 0), width)
    return [a.reshape(tiles.shape)[:, 54:-54, 54:-54] for a in methods]  # discard the borders

def score(clean, pictures, k):
    original = lab(clean, k)
    soft = gaussian_filter(original, 1.5 if k == 1 else 0.6, axes=(1, 2))
    gradient = sum(d ** 2 for d in np.gradient(soft, axis=(1, 2)))
    rough, colour = uniform_filter(gradient.sum(-1), (1, 5, 5)), gradient[..., 1:].sum(-1)
    smooth, detail = rough <= np.quantile(rough, 1/3), colour >= np.quantile(colour, 0.9)
    errors = (np.zeros_like(rough) if np.array_equal(a, clean) else delta_E_CIE2000(lab(a, k), original) for a in pictures)
    return [[e[smooth].mean(), e[detail].mean(), e.mean()] for e in errors]

def against(image, preview, gain, wb, develop):
    h, w = preview.shape[:2]
    k = round(image.shape[1] / w)
    green = np.sqrt(cv2.resize(image[..., 1], None, fx=1/k, fy=1/k, interpolation=cv2.INTER_AREA), dtype=np.float32)
    points = np.mgrid[128:h-192:64, 128:w-192:64].reshape(2, -1).T
    starts = points + (np.array(green.shape) - [h, w]) // 2
    def band(g):
        return cv2.GaussianBlur(g, (0, 0), 1) - cv2.GaussianBlur(g, (0, 0), 4)
    source, templates = band(green), crops(band(np.float32(preview[..., 1])), points, 64)
    shifts = {}  # align the strongest edges, leaving Hasselblad's pixels untouched
    for i in np.argsort(-templates.std((1, 2)))[:64]:
        y, x = starts[i]
        scores = cv2.matchTemplate(source[y-64:y+128, x-64:x+128], templates[i], cv2.TM_CCOEFF_NORMED)
        if scores.max() >= 0.65 and len(shifts) < 24:
            shifts[i] = np.unravel_index(scores.argmax(), scores.shape)
    edges = list(shifts)
    nearest = ((points[:, None] - points[edges]) ** 2).sum(2).argmin(1)
    starts += np.array(list(shifts.values()))[nearest] - 64  # flats follow the nearest edge
    small = average(crops(preview, points, 64).astype(np.float32), 8)
    mean = small.mean((1, 2))
    usable = (mean.min(1) > 5) & (mean.max(1) < 245)
    spread = np.sqrt(small.var((1, 2)).mean(1)) + average(crops(green, starts, 64), 8)[..., 0].std((1, 2))
    bright = mean[:, 1] > np.median(mean[usable, 1])
    flat = [i for half in (bright, ~bright) for i in sorted(np.flatnonzero(usable & half), key=spread.take)[:12]]
    n, take = len(flat), [*flat, *edges]
    target = lab(crops(preview, points[take], 64).astype(np.float32) / 255)
    tiles = crops(image, k*starts[take]-54, k*64+108) / (65535 * gain)
    light = target[:n, ..., 0].mean((1, 2))
    def exposure(native):
        sample = native[:n].reshape(n, 64, k, 64, k, 3)[:, ::5, :, ::5].reshape(n, 13*k, 13*k, 3)
        return brentq(lambda ev: np.median(lab(develop(sample, ev), k)[..., 0].mean((1, 2)) - light), -8, 8, xtol=0.0001)
    def contrast(rgb):
        light = rgb[n:, ..., 0]
        return (gaussian_filter(light, (0, .8, .8)) - gaussian_filter(light, (0, 2.5, 2.5)))[:, 6:-6, 6:-6]
    detail = contrast(target)
    detail[abs(detail) <= max(2, np.percentile(abs(detail), 95))] = 0  # use only strong edges
    y, x = np.mgrid[:64, :64]
    plane = np.stack([np.ones_like(x), y, x], -1).reshape(-1, 3)  # remove a gentle slope in each flat
    def stats(rgb):
        pixels = rgb[:n].reshape(n, -1, 3)
        var = ((pixels - plane @ (np.linalg.pinv(plane) @ pixels)) ** 2).mean(1)
        edge = (detail * contrast(rgb)).sum() / (detail ** 2).sum()
        return [np.median(np.sqrt(var[:, 0])), np.median(np.sqrt(var[:, 1:].sum(1))), edge]
    base = exposure(tiles[:, 54:-54, 54:-54])
    methods = versions(tiles, wb, lambda a: develop(a, base))
    return [stats(target)] + [stats(lab(develop(a, exposure(a)), k)) for a in methods]

def measure(path, iso):
    model, name = BODIES[path.parent.name]
    profile, look = camera.load_calibration(model), LOOKS[name]
    exposure = look.exposure + camera.hidden_exposure(profile["UniqueCameraModel"])
    with rawpy.imread(str(path)) as sensor:
        wb = np.array(sensor.camera_whitebalance[:3])
        gain = (wb / wb.min()).astype(np.float32)
        def develop(tiles, ev=0):
            return raw.develop(tiles.reshape(tiles.shape[1], -1, 3), wb, profile, look, exposure + ev).reshape(tiles.shape)
        starts = add_crops(sensor, path.name) if iso <= 200 else None
        if iso >= 800:
            data = sensor.extract_thumb().data
            preview = cv2.imdecode(np.frombuffer(data, np.uint8), -1)[..., ::-1] if isinstance(data, bytes) else data
            if preview.shape[1] < 2000:
                return
        image = sensor.postprocess(output_color=rawpy.ColorSpace.raw, user_wb=[*gain, gain[1]], gamma=(1, 1),
                                   no_auto_bright=True, adjust_maximum_thr=0, output_bps=16, user_flip=0)
    if iso >= 800:
        return against(image, preview, gain, wb, develop)
    scores = []
    for shift in [(0, 0), *SHIFTS.values()]:
        tiles = crops(image, starts + shift, 318) / (65535 * gain)
        pictures = [develop(a) for a in versions(tiles, wb, develop)]
        if not scores:
            clean = pictures[0]
        scores.append(np.hstack([score(clean, pictures, k) for k in (1, round(image.shape[1]/1670))]))
    return scores

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--train", action="store_true")
    parser.add_argument("--again", action="store_true")
    args = parser.parse_args()
    if not args.train and RESULTS.exists() and not args.again:
        raise SystemExit("Already run. Use --train to try ideas or add --again.")
    low, high = {}, {}
    with ThreadPoolExecutor(4) as pool:
        for row in samples():
            path = Path(DATA, row["body"], row["file"])
            if row["split"] == ("train" if args.train else "test") and path.is_file():
                iso = int(raw.shot_details(path).get_ifd(0x8769)[34855])
                group = row["group"] or pair_name(row)
                if iso <= 200 and group not in low:
                    low[group] = pool.submit(measure, path, iso)
                if iso >= 800 and not row["note"]:
                    high[f"{path.name} ISO {iso}"] = pool.submit(measure, path, iso)
    shoots = np.stack([job.result() for job in low.values()])
    added = {iso: dict(zip(METHODS, row)) for iso, row in zip([100, *SHIFTS], shoots.mean(0).round(4).tolist())}
    real = {file: dict(zip(["Hasselblad", *METHODS], np.round(f.result(), 4).tolist())) for file, f in high.items() if f.result()}
    print(f"{len(low)} shoots, full then web, smooth / colour detail / all. Real ISO, brightness / colour / edge contrast.")
    for label, row in {**added, **real}.items():
        print(label, row)
    if not args.train:
        report = {"added noise": added, "against Hasselblad": real, "shoots": dict(zip(low, shoots.round(4).tolist()))}
        RESULTS.write_text(json.dumps(report, indent=1, allow_nan=False) + "\n")

if __name__ == "__main__":
    main()
