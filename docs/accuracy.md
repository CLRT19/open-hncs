# Accuracy

**The question:** if you give HNCS a Hasselblad raw file, how close does it get to the picture Hasselblad makes from it?

**The test:** 20 scenes, 10 from the X1D generation and 10 from the X2D II. For each one, the look was
measured again *without* that scene, and then used to render it. So every score is for a photo the look had never seen.

**The score:** CIEDE2000, the standard measure of how different two colours look. 0 is identical, and
about 1 is the smallest difference an eye can notice.

| Method | Average difference | HNCS is closer by (95% interval) | Scenes won |
|---|---|---|---|
| **HNCS, this project** | **2.52** | | |
| X1D II `.cube` LUT, tuned | 3.12 | 0.60 (0.28 to 0.95) | 17 of 20 |
| Portrait `.cube` LUT, tuned | 3.65 | 1.14 (0.67 to 1.57) | 18 of 20 |
| Original repo, tuned | 4.93 | 2.41 (1.86 to 3.02) | 20 of 20 |
| Original repo, hybrid engine, tuned | 5.99 | 3.48 (2.36 to 4.64) | 18 of 20 |
| Original repo, hybrid engine | 7.31 | 4.79 (3.58 to 5.98) | 19 of 20 |
| Original repo | 8.92 | 6.40 (4.71 to 8.22) | 20 of 20 |

*Tuned* means the method could pick its best exposure for every scene. HNCS may do that too, so those
rows compare colour and contrast only. The two LUTs are by other authors and are not part of this
repository. "Original repo" is the project this one grew from.

## On the Sony side

Adobe's "Camera Standard" profile imitates Sony's own colour. Run through our code, it matched the JPEGs
inside 26 A7R III raw files to 2.3. So our colour maths does what Adobe's does on this camera.

## What we don't know yet

- **Sony and Hasselblad have not been compared on the same scene.** The look was tested on Hasselblad
  files and the calibration on Sony files. The link between them rests on Adobe's measurements.
- **20 scenes is a small set.** Most of the X2D II ones are in daylight.
- **Hasselblad adapts to the light source.** We use one look for all light.
- **The strength of the smoothing** was chosen using scenes from this same set, which makes 2.52 slightly optimistic.

**You can help.** If you can photograph one scene, ideally with a ColorChecker, on both a Sony A7R III and a
Hasselblad in the same light, please [open an issue](https://github.com/CLRT19/HNCS/issues). It is the single most useful thing for this project.

## What we learned about the sample files

These traps would have spoiled the look without anyone noticing:

- **Nine of 13 published "official" JPEGs were made in Photoshop or Lightroom.** They show Adobe's colour.
  We use the preview inside each raw file instead.
- **Seven official raw files carry creative edits**, from added contrast to extra vibrance. They are detected and skipped.
- **The X1D and the X2D II render differently.** Mixing them gives a look that matches neither, so there are two.

## Measure it yourself

You need Lightroom or the Adobe DNG Converter, and about 5 GB of disk space.

```bash
git clone https://github.com/CLRT19/HNCS && cd HNCS
pip install -e ".[calibration]"

python -m calibration.prepare --fetch      # download the samples and pair them up
python -m calibration.evaluate             # the scores above
python -m calibration.fit                  # measure the looks again
python -m calibration.exposure "*.ARW"     # match brightness to your own photos
```

Files marked `manual` in [`samples.csv`](../calibration/samples.csv) need a browser. Save them in `data/x2d/`.
To add your own Hasselblad raw files, put them in `data/x1d/` or `data/x2d/`.

The scores for the original repo come from commit `ced5b38`, the last one that contains its code.
