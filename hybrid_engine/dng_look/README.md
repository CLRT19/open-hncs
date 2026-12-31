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

Mean CIEDE2000 against Hasselblad's own render, on scenes left out of the fit (20 scenes: 10
X1D / X1D II, 10 X2D II). Lower is closer. Per-scene numbers: `validation.json`.

| Method | Mean | This look is closer by (95% CI) | Scenes won |
|---|---|---|---|
| **This look, held-out** | **2.52** | | |
| X1DII `.cube`, best exposure and curve | 3.12 | 0.60 (0.28 to 0.95) | 17/20 |
| Portrait `.cube`, best exposure and curve | 3.65 | 1.14 (0.67 to 1.57) | 18/20 |
| `apply_hncs`, best exposure | 4.93 | 2.41 (1.86 to 3.02) | 20/20 |
| `hybrid_engine`, best exposure | 5.99 | 3.48 (2.36 to 4.64) | 18/20 |
| `hybrid_engine`, as shipped | 7.31 | 4.79 (3.58 to 5.98) | 19/20 |
| `apply_hncs`, as shipped | 8.92 | 6.40 (4.71 to 8.22) | 20/20 |

"Best exposure" lets the baseline choose its exposure per scene, as this look also may. The two
`.cube` files are third-party and not in this repository.

On the Sony side, running Adobe's own "Camera Standard" profile through `dng.py` reproduces the
JPEG embedded in 26 A7R III raws at dE00 2.3, so the pipeline behaves like Adobe's on this body.

## Findings worth keeping

- **Nine of the 13 published "official" JPEGs are Photoshop/Lightroom renders.** They show
  Adobe's colour. The embedded previews do not have this problem.
- **The `dcraw v9.26` tag is added by LibRaw** when it extracts a preview. It is not in the raw
  file and does not mean the file was processed.
- **Seven `.fff` files were saved with creative Phocus edits** (curves, contrast, or Vibrancy of
  11 to 35 on the XCD 120 samples) and are skipped automatically.
- **X1D and X2D II render differently**, also after white balance is freed per scene. Hence two looks.

## Limits

- **No same-scene test between the two cameras.** The look is validated on Hasselblad raws and
  the calibration on Sony raws, but nobody has shot one scene with both. A ColorChecker frame
  from an A7R III and an X2D under the same light would close this gap.
- 20 scenes is a small set. X2D II coverage is mostly daylight.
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
