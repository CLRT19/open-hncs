# HNCS

One goal: given a raw photo from a Sony A7R III, produce the image a Hasselblad would have made. Everything here serves that.

- `hncs/` is what people install. Keep it small: no torch, no OpenCV.
- `calibration/` measured the looks. `data/` holds raw files and is never committed.
- `docs/` and `README.md` are for photographers, not programmers. Short sentences, no jargon. Only `docs/science.md` may go into the technical details.
- `docs/` is also the website, https://clrt19.com/HNCS/. GitHub builds it with Jekyll on every push to main. `index.html` is the home page.

```bash
pip install -e ".[calibration]"
python -m unittest discover -s tests -t .
python -m calibration.evaluate     # try an idea: scores on training and validation photos
python -m calibration.benchmark    # publish a new look: scores on the test photos, once
python -m calibration.details      # then the worst spots, the colours and the yardsticks
python -m calibration.sony         # then the calculated step from Hasselblad to Sony
python -m calibration.chart && python -m calibration.figures    # then draw the pictures again
```

## Rules

- **Measure before changing colour.** A new look must score better in `calibration.evaluate`, compared per shoot with `compare()`.
- **The test is only for publishing.** `calibration/samples.csv` marks every photo as train, validation or test. Never fit, tune or choose with a test photo, and never move a photo into or out of the test. Every published score comes from the test, and from exactly the look that people download.
- **Train only on unedited Hasselblad renderings.** Published JPEGs are often Adobe's colour. See `docs/accuracy.md`.
- **One shoot is one test.** Raws of one photographer's day share a `group` in `calibration/samples.csv` and stay in one part.
- **Follow the DNG standard.** `hncs/color.py` must render like Adobe does, or the profile and the command line drift apart.
- **Published numbers follow from the `.json` files in `calibration/`.** Tests check this.
- **Never fit on Thomas Hammoudi's photos.** They are for validation and test only, so the test has a photographer the look never learned from.
- **Say where a competitor comes from:** author, link, version, licence. If it is made for another camera, score only its colours and say so. Say so when it wins, too.
- **Raise `__version__` with every change to `hncs/`.** `uvx` keeps serving the old copy until the number changes.
- **Never commit** raw files, `.dcp` files, Adobe's data, other people's LUTs, or photos without permission from the photographer.
- **Credit every photo** in `docs/photos.md`, and next to it in the README if it is not ours. Save it without metadata: raws hold the GPS location.
- **Say what is unproven.** No test has compared the Sony and a Hasselblad on the same scene yet.
