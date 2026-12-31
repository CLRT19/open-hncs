# Accuracy

**The question:** if you give HNCS a Hasselblad raw file, how close does it get to the picture Hasselblad makes from it?

**The test:** 48 separate shoots, taken with five Hasselblad models. That is 89 raw files, of which we score
at most three per shoot, 73 in all. For each shoot, the look was
measured again *without* it, and then used to render it. So every score is for photos the look had never seen. A shoot counts
once, however many files it has, because ten portraits of one person in one light are not ten independent tests.

**The score:** CIEDE2000, the standard measure of how different two colours look. 0 is identical, and
a difference of about 1 is just visible when two plain colours sit side by side. We compare flat areas, away from edges,
the corners, and pure white.

| Method | Average difference | Exposure matched only | HNCS is closer by (95% interval) | Shoots won |
|---|---|---|---|---|
| **HNCS, this project** | **0.94** | 2.05 | | |
| X1D II `.cube` LUT | 1.53 | 2.43 | 0.59 (0.52 to 0.66) | 46 of 48 |
| Portrait `.cube` LUT | 2.17 | 3.05 | 1.23 (1.10 to 1.36) | 48 of 48 |
| Original repo | 4.60 | 5.20 | 3.66 (3.30 to 4.04) | 48 of 48 |
| Original repo, hybrid engine | 4.95 | 6.06 | 4.01 (3.42 to 4.64) | 48 of 48 |

### Where the others come from

| Name here | Made by | Exactly what we tested |
|---|---|---|
| X1D II `.cube` LUT | Roger Wang | `Hasselblad_X1DII_sRGB_33.cube`, dated 29 August 2026 |
| Portrait `.cube` LUT | Roger Wang | `Hasselblad_Portrait_33_sRGB.cube`, dated 21 June 2026 |
| Original repo | [songjiun10-collab](https://github.com/songjiun10-collab/Hncs) | version [`513567c`](https://github.com/songjiun10-collab/Hncs/tree/513567c), 7 November 2026: `apply_hncs`, and its hybrid engine |

The author and dates of the LUTs are written inside the files. We found no public page for these two, so we cannot link to them, and we
don't share them here. If you know where they are published, please [tell us](https://github.com/CLRT19/HNCS/issues).

A LUT expects a finished photo, not a raw file. So each LUT got two starting points, a flat one and a contrasty one, and we
counted the better score.

**What "average difference" leaves out.** Before scoring, every method may match exposure, white balance and lens
shading to the photo. Mostly, these belong to the camera, the lens and the moment. But one part is a choice of ours: the CFV 100C and
X2D 100C add the same slight blue to almost every photo, and the X2D II a little yellow. HNCS leaves that tint out and keeps greys grey.
The second column matches exposure only, so it is the stricter number.

## By look and by camera

**The X2D II look averages 0.74 over 29 shoots. The X1D look averages 1.24 over 19 shoots.** The 0.94 above is a mix of the two,
so it depends on how many shoots of each we happened to find.

| Camera | Shoots | Average difference | 95% margin |
|---|---|---|---|
| X2D 100C | 7 | 0.49 | ± 0.11 |
| CFV 100C | 16 | 0.61 | ± 0.08 |
| X1D and X1D II | 19 | 1.24 | ± 0.26 |
| X2D II | 6 | 1.36 | ± 0.46 |

## Can you trust the average?

- **There are enough shoots to rank the methods.** Every interval in the first table stays far away from zero. The average
  itself is known to ± 0.15.
- **It passed a fresh test.** With the look finished, we collected 51 more raw files from 27 new shoots, and scored them before
  using them for anything else. It scored 0.84, against 1.44 for the X1D II LUT and 2.08 for the Portrait LUT, and was closer
  than both on 26 of 27 shoots. The X2D II look scored 0.66 and the X1D look 1.36. Only then did these files join the benchmark
  above, and the look you download today was measured again with them included.
- **The X2D II camera itself is thinly covered,** with six shoots. Most of the X2D II look was measured on the X2D 100C and CFV 100C,
  which render alike. Read its row as a first estimate.
- **All 16 CFV 100C shoots are by one photographer.** Other people's photos may score differently.

## When the X2D II adapts

In eight of our 13 X2D II shoots, the camera seems to have picked a separate tone curve for some or all photos. Those files carry extra values
in the camera's private notes, and their pictures only match if each one gets its own curve. Hasselblad does not document this, so it is our
reading of the files. A fixed look cannot follow it, in Lightroom or anywhere else. HNCS reproduces the fixed rendering found
in the other files, and is not trained on these photos.

On ten such files, from those eight shoots, the average difference is 2.47. The LUTs reach 2.80 and 3.20.

## On the Sony side

Adobe's "Camera Standard" profile imitates Sony's own colour. Run through our code, it matched the JPEGs
inside 26 A7R III raw files to 2.3. That is only a rough check, because Adobe's imitation is not exact either. The
[comparison with Lightroom itself](#does-lightroom-show-the-same-colours) says more.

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

You need [uv](https://docs.astral.sh/uv/getting-started/installation/), Lightroom or the Adobe DNG Converter, and about 20 GB of disk space.

First, download the files marked `manual` in [`samples.csv`](../calibration/samples.csv) with a browser. The `body` column says which
folder they belong in: `data/x1d/`, `data/x2d/`, `data/x2d100c/` or `data/cfv100c/`. Save each one under the name in the `file` column,
because that is how files from the same shoot are kept together. Your own Hasselblad raw files can go there too. Then:

```bash
git clone https://github.com/CLRT19/HNCS && cd HNCS

uv run --extra calibration python -m calibration.prepare --fetch    # download the rest, and pair raws with renderings
uv run --extra calibration python -m calibration.evaluate           # the scores above
uv run --extra calibration python -m calibration.fit                # measure the looks again
uv run --extra calibration python -m calibration.exposure "*.ARW"   # match brightness to your own photos
```

## Does Lightroom show the same colours?

Yes, except in very bright skies. Two photos from a Sony A7R III were exported from Lightroom 10.1 with **HNCS X2D II** and no
other changes, and compared with our own command line version of the same raw files.

- **A flower in daylight: 0.3 on average,** and no part of the photo differs by more than 2. For comparison, the camera's own JPEG
  differs from ours by 2.3.
- **A sunrise: 1.2 on average.** Most of it matches closely, but the brightest orange clouds do not. Lightroom rescues colours that
  are brighter than white and keeps them soft. Our version cuts them off, which turns them yellow.

We tried the softer way too, and kept ours, because it was closer to Hasselblad's own pictures wherever those have very bright
spots. But nearly all of those spots are white skies and windows. We have almost no Hasselblad sunsets to compare with,
so for a sunset, try both and trust your eyes.
