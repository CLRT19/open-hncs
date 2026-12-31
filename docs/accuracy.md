# Accuracy

**The question:** if you give HNCS a Hasselblad raw file, how close does it get to the picture Hasselblad makes from it?

**The test:** 45 separate shoots, taken with five Hasselblad models. That is 89 raw files, of which we score
at most three per shoot. For each shoot, the look was
measured again *without* it, and then used to render it. So every score is for photos the look had never seen. A shoot counts
once, however many files it has, because ten portraits of one person in one light are not ten independent tests. Everything
a photographer took on one day counts as one shoot.

**The score:** CIEDE2000, the standard measure of how different two colours look. 0 is identical, and
a difference of about 1 is just visible when two plain colours sit side by side. We compare flat areas, away from edges,
the corners, and pure white.

This is **HNCS X2D II**, on the 27 shoots with today's 100-megapixel Hasselblads:

| Method | Average difference | Exposure matched only | HNCS is closer by (95% interval) | Shoots won |
|---|---|---|---|---|
| **HNCS, this project** | **0.72** | 1.68 | | |
| Lightroom profile by ThomasHMD | 0.86 | 2.00 | 0.14 (0.08 to 0.20) | 23 of 27 |
| Sony A7C II profile by baoraven | 1.26 | 2.45 | 0.55 (0.45 to 0.64) | 27 of 27 |
| Original repo | 4.46 | 5.00 | 3.74 (3.28 to 4.19) | 27 of 27 |

### Where the others come from

| Made by | What it is | The version we tested | Licence |
|---|---|---|---|
| [ThomasHMD](https://github.com/ThomasHMD/hncs-lightroom-profile) | a Lightroom profile for raw files from the X2D II and X2D 100C, measured against Phocus | `f3e9f7f`, 1 December 2026 | MIT |
| [baoraven](https://github.com/baoraven/LUT_EXPLORE_A7C2) | a Lightroom profile for the Sony A7C II, imitating the Hasselblad colour of a phone | `9b24f4c`, 25 November 2026 | MIT |
| [songjiun10-collab](https://github.com/songjiun10-collab/Hncs) | the original repo, which this project grew from | `513567c`, 7 November 2026 | MIT |

All of them got the same photos, the same spots, and the same freedom to match exposure. ThomasHMD's profile brings its own measurement of the
two cameras, and we used it. **If you own an X2D II, it is as good as ours:** on the four shoots with that camera it averages 1.47,
and HNCS 1.54.

Some people work on the same idea in a way that this test cannot judge fairly, because it starts from another app, another camera or video:
[C1_HNCS](https://github.com/swalke16/C1_HNCS) for Capture One,
[HNCS-Lightroom](https://github.com/fishvivfish/HNCS-Lightroom) for the Sony A7R V,
[V-Log-Alchemy](https://github.com/shenmintao/V-Log-Alchemy) for Panasonic video,
[LUT-Replica-Lab](https://github.com/TIMESTICKING/LUT-Replica-Lab) for Nikon JPEGs, and
[FujiRaw-3FR](https://github.com/HippsZhou/FujiRaw-3FR) and [hblad2dng](https://github.com/natemartinsf/hblad2dng), which convert raw files.

**What "average difference" leaves out.** Before scoring, every method may match exposure, white balance and lens
shading to the photo. Mostly, these belong to the camera, the lens and the moment. But one part is a choice of ours: the CFV 100C and
X2D 100C add the same slight blue to almost every photo, and the X2D II a little yellow. HNCS leaves that tint out and keeps greys grey.
The second column matches exposure only, so it is the stricter number.

## By look and by camera

**The X2D II look averages 0.72 over 27 shoots. The X1D look averages 1.27 over 18 shoots.** Over all 45 shoots that is 0.94.

| Camera | Shoots | Average difference | 95% margin |
|---|---|---|---|
| X2D 100C | 7 | 0.49 | ± 0.14 |
| CFV 100C | 16 | 0.61 | ± 0.09 |
| X1D and X1D II | 18 | 1.27 | ± 0.28 |
| X2D II | 4 | 1.54 | ± 1.06 |

## Does a lower number still matter?

Hardly. Hasselblad does not agree with itself more closely than this.

[Thomas Hammoudi](https://github.com/ThomasHMD/hncs-lightroom-profile/tree/main/data) measured 170 of their own X2D II photos and published the
numbers under CC BY 4.0. We never used them to make the look, so they are a second, independent test.

| | Photos | Difference from Phocus |
|---|---|---|
| HNCS X2D II | 170 | 1.09 |
| HNCS X2D II, on the photos below | 33 | 1.67 |
| Hasselblad's own JPEG, straight from the camera | 33 | 1.40 |

Phocus is Hasselblad's own software. So two official Hasselblad versions of one photo are 1.4 apart, and HNCS is not much further from
Phocus than that. Going from 0.7 to 0.6 would be a nicer number, but nobody would see it.

If only exposure is matched, the camera's JPEG is at 1.60 on these 33 photos and HNCS at 3.56. The rest is a small tint, and the darker corners
that Hasselblad corrects for each lens.

## Can you trust the average?

- **There are enough shoots to rank the methods.** Every interval in the first table stays away from zero. The average
  over all shoots is known to ± 0.17.
- **It passed a fresh test.** With the look finished, we collected 51 more raw files from 27 new shoots, and scored them before
  using them for anything else. It scored 0.84: the X2D II look 0.66 and the X1D look 1.36. Only then did these files join the benchmark
  above, and the look you download today was measured again with them included. This test matters because the strength of the smoothing was
  chosen on the first shoots.
- **The X2D II camera itself is thinly covered,** with four shoots. Most of the X2D II look was measured on the X2D 100C and CFV 100C,
  which render alike. The second test above, with 170 photos from an X2D II, is the better guide.
- **All 16 CFV 100C shoots are by one photographer.** Other people's photos may score differently.

## When the X2D II adapts

In four of our seven X2D II shoots, the camera seems to have picked a separate tone curve for each photo. Those files carry extra values
in the camera's private notes, and their pictures only match if each one gets its own curve. Hasselblad does not document this, so it is our
reading of the files. A fixed look cannot follow it, in Lightroom or anywhere else. HNCS reproduces the fixed rendering found
in the other files, and is not trained on these photos.

On ten such files, from those four shoots, the average difference is 2.40.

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
uv run --extra calibration python -m calibration.evaluate           # the scores of HNCS
uv run --extra calibration python -m calibration.others             # the scores of the other projects
uv run --extra calibration python -m calibration.second_test        # the 170 photos; needs no raw files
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
