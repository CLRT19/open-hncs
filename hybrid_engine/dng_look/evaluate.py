"""Leave-one-scene-out test of the looks against every existing alternative in this project.

    python3 -m hybrid_engine.dng_look.evaluate [--cube other.cube ...]   # writes validation.json

Score: mean CIEDE2000 between our render of a Hasselblad raw and the camera's own render of
that raw, on scenes the look was not fitted on. "+ best exposure" rows let a baseline pick
the exposure (and for .cube files the input tone curve) that suits it best on each scene; our
look gets one free exposure per scene too, so the comparison is about colour and tone shape.
"""
import argparse
import json
import math
import os
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from hybrid_engine.dng_look import dng

REPORT = os.path.join(os.path.dirname(__file__), "validation.json")
OURS = "this look (held-out)"
_data = None


def _pairs():
    global _data
    if _data is None:
        import torch
        from hybrid_engine.dng_look.fit import load_pairs
        torch.set_num_threads(1)
        _data = load_pairs(1000)
    return _data


def _lab(linear):
    import torch
    from hybrid_engine.dng_look.fit import lab
    return lab(torch.tensor(np.asarray(linear, dtype=np.float32))).numpy()


def _score(linear, target_lab):
    from colour.difference import delta_E_CIE2000
    return float(delta_E_CIE2000(_lab(linear), target_lab).mean())


def held_out(group):
    from hybrid_engine.dng_look.fit import fit
    data = _pairs()
    test = next(n for n in data if data[n][2] == group)
    table, curve = (t.numpy() for t in fit(data, [n for n in data if data[n][2] != group])[data[test][3]])
    x, target = data[test][0].numpy(), _lab(data[test][1])

    def at(ev):
        return _score(dng.apply_look(x, table, curve, ev), target)
    coarse = min(np.arange(-2.5, 3, 0.25), key=at)
    return group, {OURS: min(at(ev) for ev in np.arange(coarse - 0.25, coarse + 0.26, 0.05))}


def read_cube(path):
    with open(path, encoding="utf-8") as f:
        rows = [line.split() for line in f if line[:1] in "-0123456789"]
    grid = np.array(rows, dtype=np.float64)
    n = round(len(grid) ** (1 / 3))
    return grid.reshape(n, n, n, 3)  # indexed b, g, r


def baselines(job):
    group, cubes = job
    import cv2
    import rawpy
    from scipy.interpolate import RegularGridInterpolator
    from brands.hasselblad import apply_hncs
    from hybrid_engine.dng_look.prepare import BLOCK, PAIR_DIR, WORK
    from hybrid_engine.main import _load_profile
    from hybrid_engine.pipeline.engine import HybridCameraEngine
    cv2.setNumThreads(1)
    data = _pairs()
    name = next(n for n in data if data[n][2] == group)
    x, y, _, _, where, path = data[name]
    x, target = x.numpy(), _lab(y)
    with np.load(os.path.join(PAIR_DIR, name + ".npz")) as d:
        h, w = d["ok"].shape
    with rawpy.imread(path) as raw:
        image = raw.postprocess(half_size=True, use_camera_wb=True, no_auto_bright=True, output_bps=16,
                                output_color=rawpy.ColorSpace.sRGB, gamma=(1, 1), user_flip=0)
        wb = raw.camera_whitebalance
    scale = WORK / max(image.shape)
    image = cv2.resize(image.astype(np.float32) / 65535, (round(image.shape[1] * scale), round(image.shape[0] * scale)),
                       interpolation=cv2.INTER_AREA)

    def score_image(linear):
        blocks = np.asarray(linear)[:h * BLOCK, :w * BLOCK].reshape(h, BLOCK, w, BLOCK, 3).mean((1, 3))
        return _score(blocks.reshape(-1, 3)[where], target)

    def hncs(ev):  # input as the repo defines it: neutral 8-bit render, BT.709 gamma
        v = np.clip(image * 2.0 ** ev, 0, 1)
        v = np.where(v < 0.018, 4.5 * v, 1.099 * np.maximum(v, 1e-9) ** (1 / 2.222) - 0.099)
        out = apply_hncs((v * 255 + 0.5).astype(np.uint8)[..., ::-1].copy())
        return score_image(dng.srgb_decode(out[..., ::-1] / 255))
    engine = HybridCameraEngine(profile=_load_profile("hasselblad"))

    def hybrid(ev):
        return score_image(np.clip(engine.process((image * 2.0 ** ev).astype(np.float64), camera_whitebalance=wb), 0, 1))
    out = {"apply_hncs, as shipped": hncs(0),
           "apply_hncs + best exposure": min(hncs(ev) for ev in np.arange(-1, 3.1, 0.25)),
           "hybrid_engine, as shipped": hybrid(0),
           "hybrid_engine + best exposure": min(hybrid(ev) for ev in np.arange(-1, 2.1, 0.5))}

    grid = np.linspace(0, 1, 64)
    film = 1 / (1 + np.exp(-6.5 * (grid - 0.42)))  # generic camera S-curve, as the cubes' input would have
    curves = (grid, (film - film[0]) / (film[-1] - film[0]))
    for cube_path in cubes:
        cube = read_cube(cube_path)
        lut = RegularGridInterpolator((np.linspace(0, 1, len(cube)),) * 3, cube)

        def through(ev, curve):
            srgb = dng.apply_tone(np.clip(x * 2.0 ** ev, 0, 1), curve) @ dng.PROPHOTO_TO_SRGB.T
            return _score(dng.srgb_decode(lut(dng.srgb_encode(np.clip(srgb, 0, 1))[:, ::-1])), target)
        label = os.path.splitext(os.path.basename(cube_path))[0] + " + best exposure and curve"
        out[label] = min(through(ev, c) for ev in np.arange(-2.5, 3.1, 0.2) for c in curves)
    return group, out


def summarize(ours, other, n_bootstrap=20000, seed=0):
    """Paired comparison; positive difference = ours is closer to Hasselblad."""
    diff = np.asarray(other, dtype=np.float64) - np.asarray(ours, dtype=np.float64)
    n, wins, losses = len(diff), int((diff > 0).sum()), int((diff < 0).sum())
    boot = diff[np.random.default_rng(seed).integers(0, n, (n_bootstrap, n))].mean(1)
    tail = sum(math.comb(wins + losses, i) for i in range(min(wins, losses) + 1)) / 2.0 ** (wins + losses)
    lo, hi = np.percentile(boot, [2.5, 97.5])
    drop_one = (diff.sum() - diff) / (n - 1)
    return {"diff": float(diff.mean()), "ci": (float(lo), float(hi)), "wins": wins, "losses": losses,
            "sign_p": min(1.0, 2 * tail), "drop_one": (float(drop_one.min()), float(drop_one.max())),
            "inconclusive": bool(lo <= 0 <= hi)}


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--cube", action="append", default=[], help="also score a .cube LUT")
    cubes = parser.parse_args().cube
    data = _pairs()
    groups = sorted({d[2] for d in data.values()})
    scores = {g: {} for g in groups}
    with ProcessPoolExecutor(min(14, max(1, (os.cpu_count() or 2) - 4))) as pool:
        jobs = [pool.submit(held_out, g) for g in groups] + [pool.submit(baselines, (g, cubes)) for g in groups]
        for job in jobs:
            group, result = job.result()
            scores[group].update(result)
    with open(REPORT, "w", encoding="utf-8") as f:
        json.dump({g: {k: round(v, 4) for k, v in s.items()} for g, s in scores.items()}, f, indent=1)
        f.write("\n")
    ours = [scores[g][OURS] for g in groups]
    print(f"{len(groups)} scenes\n{OURS:52s} mean {np.mean(ours):.2f}  median {np.median(ours):.2f}")
    for name in scores[groups[0]]:
        if name != OURS:
            other = [scores[g][name] for g in groups]
            s = summarize(ours, other)
            print(f"{name:52s} mean {np.mean(other):.2f}  ours better by {s['diff']:+.2f} "
                  f"CI [{s['ci'][0]:+.2f}, {s['ci'][1]:+.2f}] wins {s['wins']}/{len(ours)} p={s['sign_p']:.4f}"
                  f" drop-one [{s['drop_one'][0]:+.2f}, {s['drop_one'][1]:+.2f}]"
                  f"{'  INCONCLUSIVE' if s['inconclusive'] else ''}")


if __name__ == "__main__":
    main()
