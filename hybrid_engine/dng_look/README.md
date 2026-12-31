# dng_look: Hasselblad colour on a Sony A7R III

Renders A7R III raw files with a look measured from Hasselblad raws, as a Lightroom camera
profile or from the command line.

```bash
python3 -m tools.cli.hncs_sony dcp out_dir                  # two .dcp profiles for Lightroom
python3 -m tools.cli.hncs_sony render DSC0001.ARW out.jpg   # or --look x1d, --ev 0.3, --half
```

In Lightroom: File > Import Profiles & Presets, pick the `.dcp` files, then choose
**HNCS X2D II** or **HNCS X1D** in the profile browser of an A7R III raw.

## How it works

1. **Calibrate.** Camera RGB becomes linear ProPhoto using Adobe's measured profile for that
   body (matrices + HueSatMap). Adobe ships one for the A7R III and for the Hasselblads, so
   both cameras land in the same colour space.
2. **Look.** A hue/saturation/value table and a tone curve, learned in that space by comparing
   Hasselblad raws with the render Hasselblad itself embedded in each file.

`apply_hncs()` changes only the L channel, on an 8-bit image. This changes hue and chroma too,
works on linear raw data, uses no CLAHE, and fits in a standard camera profile.

## Result

Mean CIEDE2000 against Hasselblad's own render, on scenes left out of the fit (24 scenes: 14
X1D / X1D II, 10 X2D II). Lower is closer. Per-scene numbers: `validation.json`.

| Method | Mean | This look is closer by (95% CI) | Scenes won |
|---|---|---|---|
| **This look, held-out** | **2.48** | | |
| X1DII `.cube`, best exposure and curve | 3.09 | 0.60 (0.33 to 0.89) | 20/24 |
| Portrait `.cube`, best exposure and curve | 3.56 | 1.08 (0.70 to 1.45) | 22/24 |
| `apply_hncs`, best exposure | 5.03 | 2.54 (2.04 to 3.09) | 24/24 |
| `hybrid_engine`, best exposure | 6.64 | 4.16 (2.95 to 5.44) | 21/24 |
| `hybrid_engine`, as shipped | 8.09 | 5.61 (4.24 to 7.02) | 22/24 |
| `apply_hncs`, as shipped | 9.76 | 7.28 (5.57 to 9.10) | 24/24 |

"Best exposure" lets the baseline choose its exposure per scene, as this look also may. The
two `.cube` files are third-party and not in this repository. The tie strength between the two
generations was chosen from four settings on these same scenes, so 2.48 is slightly optimistic;
the worst of the four scored 2.63.

On the Sony side, running Adobe's own "Camera Standard" profile through `dng.py` reproduces the
JPEG embedded in 26 A7R III raws at dE00 2.3, so the pipeline behaves like Adobe's on this body.

## Findings worth keeping

- **Nine of the 13 published "official" JPEGs are Photoshop/Lightroom renders.** They show
  Adobe's colour. The embedded previews do not have this problem.
- **The `dcraw v9.26` tag is added by LibRaw** when it extracts a preview. It is not in the raw
  file and does not mean the file was processed.
- **Three `.fff` files carry a hand-drawn Phocus curve** and are skipped automatically.
- **X1D and X2D II render differently.** One pooled look scored 2.80 / 2.88 on the two groups;
  fitting them separately scored 2.49 / 2.38. Hence two looks.

## Limits

- **No same-scene test between the two cameras.** The look is validated on Hasselblad raws and
  the calibration on Sony raws, but nobody has shot one scene with both. A ColorChecker frame
  from an A7R III and an X2D under the same light would close this gap.
- 24 scenes is a small set. X2D II coverage is mostly daylight.
- HNCS adapts to white balance; this uses one look for all light.
- Colour and tone only: not lens rendering, sensor size, 16-bit files or local contrast.

## Reproduce

Needs Lightroom or Camera Raw installed (for Adobe's calibration profiles).

```bash
python3 -m hybrid_engine.dng_look.prepare --fetch     # official raws, ~1.5 GB
python3 -m hybrid_engine.dng_look.evaluate            # add --cube file.cube to score a LUT
python3 -m hybrid_engine.dng_look.fit                 # rewrites looks.npz
python3 -m hybrid_engine.dng_look.match_sony "photos/*.ARW"
```

X2D II raws come from the Google Drive links in `datasets/hasselblad/contributed/*/manifest.csv`;
put them in that set's `raw/` folder.
