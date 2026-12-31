# HNCS

One goal: given a raw photo from a Sony A7R III, produce the image a Hasselblad would have made. Everything here serves that.

- `hncs/` is what people install. Keep it small: no torch, no OpenCV.
- `calibration/` measured the looks. `data/` holds raw files and is never committed.
- `docs/` and `README.md` are for photographers, not programmers. Short sentences, no jargon.

```bash
pip install -e ".[calibration]"
python -m unittest discover -s tests -t .
python -m calibration.evaluate
```

## Rules

- **Measure before changing colour.** A new look must score better on held-out scenes, compared per scene with `calibration.evaluate.compare`.
- **Train only on unedited Hasselblad renderings.** Published JPEGs are often Adobe's colour. See `docs/accuracy.md`.
- **One shoot is one test.** Raws from the same session share a `group` in `calibration/samples.csv` and are held out together.
- **Follow the DNG standard.** `hncs/color.py` must render like Adobe does, or the profile and the command line drift apart.
- **Published numbers follow from `calibration/scores.json`.** Tests check this.
- **Raise `__version__` with every change to `hncs/`.** `uvx` keeps serving the old copy until the number changes.
- **Never commit** raw files, `.dcp` files, Adobe's data, other people's LUTs, or photos without permission from the photographer.
- **Credit every photo** in `docs/photos.md`, and next to it in the README if it is not ours. Save it without metadata: raws hold the GPS location.
- **Say what is unproven.** No test has compared the Sony and a Hasselblad on the same scene yet.
