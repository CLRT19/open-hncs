# Accuracy

**The question:** if you give HNCS a Hasselblad raw file, how close does it get to the picture Hasselblad makes from it?

**The test:** 89 raw files from 48 separate shoots, taken with five Hasselblad models. For each shoot, the look was
measured again *without* it, and then used to render it. So every score is for photos the look had never seen. A shoot counts
once, however many files it has, because ten portraits of one person in one light are not ten independent tests.

**The score:** CIEDE2000, the standard measure of how different two colours look. 0 is identical, and
about 1 is the smallest difference an eye can notice.

| Method | Average difference | Exposure matched only | HNCS is closer by (95% interval) | Shoots won |
|---|---|---|---|---|
| **HNCS, this project** | **0.94** | 2.05 | | |
| X1D II `.cube` LUT | 1.53 | 2.43 | 0.59 (0.52 to 0.66) | 46 of 48 |
| Portrait `.cube` LUT | 2.17 | 3.05 | 1.23 (1.10 to 1.36) | 48 of 48 |
| Original repo | 4.60 | 5.20 | 3.66 (3.30 to 4.04) | 48 of 48 |
| Original repo, hybrid engine | 4.95 | 6.06 | 4.01 (3.42 to 4.64) | 48 of 48 |

The two LUTs are by other authors and are not part of this repository. "Original repo" is the project this one grew from.

**What "average difference" leaves out.** Before scoring, every method may match exposure, white balance and lens
shading to the photo. These belong to the camera, the lens and the moment, not to the look. For example, the CFV 100C and
X2D 100C add the same slight blue to almost every photo, while the X2D II adds a little yellow. HNCS keeps greys grey instead.
The second column matches exposure only, so it is the stricter number.

## By camera

| Camera | Shoots | Average difference | 95% margin |
|---|---|---|---|
| X2D 100C | 7 | 0.49 | ± 0.11 |
| CFV 100C | 16 | 0.61 | ± 0.08 |
| X1D and X1D II | 19 | 1.24 | ± 0.26 |
| X2D II | 6 | 1.36 | ± 0.46 |

## Can you trust the average?

- **There are enough shoots to rank the methods.** Every interval in the first table stays far away from zero. The average
  itself is known to ± 0.15.
- **It passed a fresh test.** After every choice was made, we collected 51 more raw files from 27 new shoots, and scored them once.
  The look had never seen them, and nothing was adjusted afterwards. It scored 0.84, against 1.44 for the X1D II LUT and
  2.08 for the Portrait LUT, and was closer than both on 26 of 27 shoots. These files were then added to the benchmark above.
- **The X2D II row is still thin.** Read it as a first estimate.

## When the X2D II adapts

The X2D II can pick a separate tone curve for each photo, and it stores the values it picked in the file. A fixed look cannot
follow that, in Lightroom or anywhere else. HNCS reproduces the camera's standard rendering, and is not trained on these photos.

On ten such files, from eight shoots, the average difference is 2.47. The LUTs reach 2.80 and 3.20.

## On the Sony side

Adobe's "Camera Standard" profile imitates Sony's own colour. Run through our code, it matched the JPEGs
inside 26 A7R III raw files to 2.3. So our colour maths does what Adobe's does on this camera.

## What we don't know yet

- **Sony and Hasselblad have not been compared on the same scene.** The look was tested on Hasselblad
  files and the calibration on Sony files. The link between them rests on Adobe's measurements.
- **Very saturated colours are the weakest spot.** Stage lights and pure colour patches score around 2.
- **Hasselblad adapts to the light source.** We use one look for all light.

**You can help.** If you can photograph one scene, ideally with a ColorChecker, on both a Sony A7R III and a
Hasselblad in the same light, please [open an issue](https://github.com/CLRT19/HNCS/issues). It is the single most useful thing for this project.
Raw files from any Hasselblad help too.

## What we learned about the sample files

These traps would have spoiled the look without anyone noticing:

- **Nine of 13 published "official" JPEGs were made in Photoshop or Lightroom.** They show Adobe's colour.
  We use the preview inside each raw file instead.
- **Ten raw files carry creative edits**, from added contrast to extra vibrance. They are detected and skipped.
- **The X2D II has two ways of rendering,** described above. An earlier version of this look mixed them, and was further off on X2D photos.
- **The X1D and the X2D generation render differently.** Mixing them gives a look that matches neither as well, so there are two.
  The X2D 100C, the CFV 100C and the X2D II share one.

## Measure it yourself

You need Lightroom or the Adobe DNG Converter, and about 20 GB of disk space.

```bash
git clone https://github.com/CLRT19/HNCS && cd HNCS
pip install -e ".[calibration]"

python -m calibration.prepare --fetch      # download the samples and pair them up
python -m calibration.evaluate             # the scores above
python -m calibration.fit                  # measure the looks again
python -m calibration.exposure "*.ARW"     # match brightness to your own photos
```

First, download the files marked `manual` in [`samples.csv`](../calibration/samples.csv) with a browser. The `body` column
says which folder they belong in: `data/x1d/`, `data/x2d/`, `data/x2d100c/` or `data/cfv100c/`. Your own Hasselblad raw files can go there too.

The scores for the original repo come from commit `ced5b38`, the last one that contains its code.
