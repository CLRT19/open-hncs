# OpenHNCS

One goal: given a raw photo from a Sony A7R III, produce the image a Hasselblad would have made. Everything here serves that.

- `openhncs/` is what people install. Keep it small: no torch, no OpenCV.
- `calibration/` measured the looks. `data/` holds raw files and is never committed.
- `docs/` and `README.md` are for photographers, not programmers. Short sentences, no jargon. Only `docs/science.md` may go into the technical details.
- `docs/` is also the website, https://clrt19.com/open-hncs/. GitHub builds it with Jekyll on every push to main. `index.html` is the home page.

```bash
pip install -e ".[calibration]"
python -m unittest discover -s tests -t .
python -m calibration.evaluate     # try an idea: scores on photographers the look has not seen
python -m calibration.benchmark    # publish a new look: scores on the test photos, once
python -m calibration.details      # then the worst spots, the colours and the yardsticks
python -m calibration.sony         # then the calculated step from Hasselblad to Sony
python -m calibration.noise        # then the noise. With --train it tries an idea on training photos
python -m calibration.chart && python -m calibration.figures    # then draw the pictures again
```

## Rules

- **Measure before changing colour.** A new look must score better in `calibration.evaluate`, for most of the photographers, compared with `compare()`.
- **The test is only for publishing.** `calibration/samples.csv` marks every photo as train or test. Never fit, tune or choose with a test photo. Every published score comes from the test, and from exactly the look that people download.
- **Train only on unedited Hasselblad renderings.** Published JPEGs are often Adobe's colour. See `docs/accuracy.md`.
- **One shoot is one test.** Raws of one photographer's day share a `group` in `calibration/samples.csv` and stay in one part.
- **Closest to Hasselblad first, Lightroom second.** The command line may do what a profile cannot. The part a profile can hold follows the DNG standard, so both give the same colours.
- **Noise counts.** A colour that is right on average is still wrong if it is speckled. Look at a high ISO photo at full size before publishing.
- **Published numbers follow from the `.json` files in `calibration/`.** Tests check this.
- **A photo that taught a rival is a training photo.** We learn from it too, and never score on it. ThomasHMD's profile learned from 128 of Thomas Hammoudi's 170 photos. The other 42 are test photos, shown as a group of their own.
- **Say where a competitor comes from:** author, link, version, licence. If it is made for another camera, score only its colours and say so. Say so when it wins, too.
- **Raise `__version__` with every change to `openhncs/`.** `uvx` keeps serving the old copy until the number changes.
- **Never commit** raw files, `.dcp` files, Adobe's data, other people's LUTs, or photos without permission from the photographer.
- **Credit every photo** in `docs/photos.md`, and next to it in the README if it is not ours. Save it without metadata: raws hold the GPS location.
- **Say what is unproven.** No test has compared the Sony and a Hasselblad on the same scene yet.
