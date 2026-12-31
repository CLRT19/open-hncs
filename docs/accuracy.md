# Accuracy

**The question:** if you give HNCS a Hasselblad raw file, how close does it get to the picture Hasselblad makes from it?

**The test:** 38 raw files from 21 separate shoots. For each shoot, the look was measured again *without* it,
and then used to render it. So every score is for photos the look had never seen. A shoot counts once,
however many files it has, because ten portraits of one person in one light are not ten independent tests.

**The score:** CIEDE2000, the standard measure of how different two colours look. 0 is identical, and
about 1 is the smallest difference an eye can notice.

| Method | Average difference | Exposure matched only | HNCS is closer by (95% interval) | Shoots won |
|---|---|---|---|---|
| **HNCS, this project** | **1.19** | 2.25 | | |
| X1D II `.cube` LUT | 1.65 | 2.54 | 0.45 (0.34 to 0.56) | 20 of 21 |
| Portrait `.cube` LUT | 2.28 | 3.14 | 1.08 (0.85 to 1.30) | 20 of 21 |
| Original repo | 4.49 | 5.09 | 3.30 (2.85 to 3.83) | 21 of 21 |
| Original repo, hybrid engine | 5.25 | 6.50 | 4.05 (3.00 to 5.19) | 21 of 21 |

The two LUTs are by other authors and are not part of this repository. "Original repo" is the project this one grew from.

**What "average difference" leaves out.** Before scoring, every method may match exposure, white balance and lens
shading to the photo. These belong to the camera, the lens and the moment, not to the look. For example, all
our X2D 100C portraits show the same small shift towards blue, and the X2D II files do not. The second
column matches exposure only, so it is the stricter number.

## By camera

| Camera | Shoots | Average difference | 95% margin |
|---|---|---|---|
| X1D and X1D II | 12 | 1.22 | ± 0.35 |
| X2D II | 6 | 1.41 | ± 0.52 |
| X2D 100C | 3 | 0.65 | ± 0.28 |

## Is that enough photos?

Enough to rank the methods: every interval in the first table stays well away from zero. For the average itself, 21 shoots give a
margin of ± 0.26. Halving that would take about 85 shoots. The X2D rows rest on few shoots, so read them as a first estimate.

## When the X2D II adapts

The X2D II can pick a separate tone curve for each photo, and it stores the values it picked in the file. A fixed look cannot
follow that, in Lightroom or anywhere else. HNCS reproduces the camera's standard rendering, and is not trained on these photos.

On ten such files, from eight shoots, the average difference is 2.50. The LUTs reach 2.80 and 3.20.

## On the Sony side

Adobe's "Camera Standard" profile imitates Sony's own colour. Run through our code, it matched the JPEGs
inside 26 A7R III raw files to 2.3. So our colour maths does what Adobe's does on this camera.

## What we don't know yet

- **Sony and Hasselblad have not been compared on the same scene.** The look was tested on Hasselblad
  files and the calibration on Sony files. The link between them rests on Adobe's measurements.
- **Some choices were made using these same shoots,** such as how smooth the look should be. That makes 1.19 slightly optimistic.
- **Very saturated colours are the weakest spot.** Stage lights and pure colour patches score around 2.
- **Hasselblad adapts to the light source.** We use one look for all light.

**You can help.** If you can photograph one scene, ideally with a ColorChecker, on both a Sony A7R III and a
Hasselblad in the same light, please [open an issue](https://github.com/CLRT19/HNCS/issues). It is the single most useful thing for this project.
Raw files from any Hasselblad help too.

## What we learned about the sample files

These traps would have spoiled the look without anyone noticing:

- **Nine of 13 published "official" JPEGs were made in Photoshop or Lightroom.** They show Adobe's colour.
  We use the preview inside each raw file instead.
- **Seven official raw files carry creative edits**, from added contrast to extra vibrance. They are detected and skipped.
- **The X2D II has two ways of rendering,** described above. An earlier version of this look mixed them, and was further off on X2D photos.
- **The X1D and the X2D generation render differently.** Mixing them gives a look that matches neither as well, so there are two.
  The X2D 100C and the X2D II share one.

## Measure it yourself

You need Lightroom or the Adobe DNG Converter, and about 9 GB of disk space.

```bash
git clone https://github.com/CLRT19/HNCS && cd HNCS
pip install -e ".[calibration]"

python -m calibration.prepare --fetch      # download the samples and pair them up
python -m calibration.evaluate             # the scores above
python -m calibration.fit                  # measure the looks again
python -m calibration.exposure "*.ARW"     # match brightness to your own photos
```

First, download the files marked `manual` in [`samples.csv`](../calibration/samples.csv) with a browser. The `body` column
says which folder they belong in: `data/x1d/`, `data/x2d/` or `data/x2d100c/`. Your own Hasselblad raw files can go there too.

The scores for the original repo come from commit `ced5b38`, the last one that contains its code.
