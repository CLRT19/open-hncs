# Accuracy

**The question:** if you give HNCS a Hasselblad raw file, how close does it get to the picture Hasselblad makes from it?

**The test:** 142 photos from 25 shoots, by 8 photographers. HNCS learned from other photos: by four other photographers, from Hasselblad's
own samples, and from the RawDB archive. As far as we know, nobody whose photos taught the look is in the test. The look you download
is exactly the one that was tested. A shoot counts once, however many photos it has, because ten portraits of one person in one light are not ten independent tests.

**The score:** CIEDE2000, the standard measure of how different two colours look. 0 is identical, and
a difference of about 1 is just visible when two plain colours sit side by side. We compare flat areas, away from edges,
the corners, and pure white.

## The result

These are all 18 test shoots with today's 100-megapixel Hasselblads, by 6 photographers, for **HNCS X2D II**:

| | Average difference | Exposure matched only | HNCS is closer by (95% interval) | Shoots won |
|---|---|---|---|---|
| **HNCS, this project** | **1.12** | 2.07 | | |
| Lightroom profile by ThomasHMD | 1.07 | 1.97 | −0.04 (−0.36 to 0.27) | 7 of 18 |
| Sony A7C II profile by baoraven | 1.27 | 1.96 | 0.15 (−0.20 to 0.51) | 12 of 18 |

**On all of them together, the three are level.** The intervals contain zero, so another set of photos could turn the order around.
A minus sign means that HNCS is farther away.

There are two very different halves in this average. Seven of the shoots are by five photographers that, as far as we know, none of the three
projects learned from. **There, HNCS is the closest on every single shoot:**

| | Average difference | Exposure matched only | HNCS is closer by (95% interval) | Shoots won |
|---|---|---|---|---|
| **HNCS, this project** | **1.26** | 1.84 | | |
| Lightroom profile by ThomasHMD | 1.46 | 2.05 | 0.21 (0.10 to 0.31) | 7 of 7 |
| Sony A7C II profile by baoraven | 1.69 | 2.24 | 0.44 (0.16 to 0.71) | 7 of 7 |

With only exposure matched, HNCS is the closest on six of the seven, and both intervals reach zero, so there the three are level. Four of these
shoots are from the X2D 100C. HNCS learned from that camera, and ThomasHMD's profile was never measured on it. The other three are from an
X2D II that seems to have picked [its own tone curves](#when-the-x2d-ii-adapts).

The other 11 shoots are by Thomas Hammoudi, who is ThomasHMD, taken with an X2D II. Their profile was made from their own photos, many of
these among them, so it has a head start here. It is closer than HNCS on all 11. baoraven's had no such start, and it is as close as HNCS,
or closer if only exposure is matched:

| | Average difference | Exposure matched only |
|---|---|---|
| **HNCS, this project** | **1.03** | 2.22 |
| Lightroom profile by ThomasHMD | 0.82 | 1.92 |
| Sony A7C II profile by baoraven | 1.00 | 1.79 |

Photographer by photographer:

| Photographer | Camera | Shoots | Photos | HNCS | ThomasHMD | baoraven |
|---|---|---|---|---|---|---|
| Thomas Hammoudi | X2D II | 11 | 111 | 1.03 | 0.82 | 1.00 |
| songjiun10-collab | X2D II, own tone curve | 3 | 9 | 2.29 | 2.53 | 2.66 |
| Artist with Cameras | X2D 100C | 1 | 1 | 0.54 | 0.76 | 0.98 |
| Daria Koso | X2D 100C | 1 | 8 | 0.67 | 0.78 | 1.44 |
| Luis de Sandoval | X2D 100C | 1 | 1 | 0.45 | 0.81 | 1.15 |
| psalm19pix | X2D 100C, the Milky Way | 1 | 2 | 0.26 | 0.33 | 0.30 |

**HNCS X1D,** the look of the older cameras, averages 1.42 over 7 shoots by three photographers. baoraven's profile averages 1.66 there, which is
too close to call. ThomasHMD's profile does not support these cameras.

**The original repo** needs raw files. We have complete scores for 12 of the 14 shoots that have them. On the six with today's cameras it averages 3.92, and HNCS 1.36.
On the six with the X1D it averages 5.40, and HNCS 1.45. HNCS is closer on all 12.

### Where the others come from

| Made by | What it is | The version we tested | Licence |
|---|---|---|---|
| [ThomasHMD](https://github.com/ThomasHMD/hncs-lightroom-profile) | a Lightroom profile for the X2D II, measured against Phocus. The author offers the same profile for the X2D 100C, without having tested it | `f3e9f7f`, 1 December 2026 | MIT |
| [baoraven](https://github.com/baoraven/LUT_EXPLORE_A7C2) | a Lightroom profile for the Sony A7C II. Its colours were read from the software of a phone with Hasselblad colour | `9b24f4c`, 25 November 2026 | MIT for the scripts; the profile is for personal study only |
| [songjiun10-collab](https://github.com/songjiun10-collab/Hncs) | the original repo, which this project grew from | `513567c`, 7 November 2026 | MIT |

All of them got the same photos, the same spots, and the same freedom to match exposure. The original repo was scored with an earlier
version of our test.

baoraven's profile is for a Sony, so we took its colour table and tone curve and put them on top of Adobe's calibration of the Hasselblads.
That shows how close its colours are to these cameras, not how good it is on a Sony. We applied every profile with our own code, which
[matches Lightroom](#does-lightroom-show-the-same-colours) except in very bright skies.

Some people work on the same idea in a way that this test cannot judge fairly, because it starts from another app, another camera or video:
[C1_HNCS](https://github.com/swalke16/C1_HNCS) for Capture One,
[HNCS-Lightroom](https://github.com/fishvivfish/HNCS-Lightroom) for the Sony A7R V,
[V-Log-Alchemy](https://github.com/shenmintao/V-Log-Alchemy) for Panasonic video,
[LUT-Replica-Lab](https://github.com/TIMESTICKING/LUT-Replica-Lab) for Nikon JPEGs, and
[FujiRaw-3FR](https://github.com/HippsZhou/FujiRaw-3FR) and [hblad2dng](https://github.com/natemartinsf/hblad2dng), which convert raw files.

### What "average difference" leaves out

Before scoring, every method may match exposure, white balance and lens
shading to the photo. Mostly, these belong to the camera, the lens and the moment. But one part is a choice of ours: Phocus gives X2D II photos
a slightly warm tint, and the X2D 100C and CFV 100C add a slightly blue one. HNCS leaves such tints out and keeps greys grey.
The second column matches exposure only, so it is the stricter number.

## Does a lower number still matter?

Not much. Where we could check, two official Hasselblad versions of the same photo were 1.4 apart themselves. HNCS is a little farther
from each of them.

[Thomas Hammoudi](https://github.com/ThomasHMD/hncs-lightroom-profile/tree/main/data) measured 170 of their own X2D II photos and published the
numbers under CC BY 4.0. For 33 of them, nearly all from one series, there are two official versions: the JPEG from the camera, and the one from
Phocus, Hasselblad's own software.

| On these 33 photos | Difference from Phocus | Difference from the camera's JPEG |
|---|---|---|
| The camera's JPEG | 1.43 | |
| HNCS X2D II | 1.76 | 1.88 |
| Lightroom profile by ThomasHMD | 1.58 | 1.91 |
| Sony A7C II profile by baoraven | 1.81 | 2.23 |

If only exposure is matched, the camera's JPEG is 1.56 from Phocus and HNCS 3.58. The rest is the tint, and the darker corners
that Hasselblad corrects for each lens.

We also checked how much room is left, on the training and validation photos. A look that is fitted on the very photos it is scored on
gets only about 0.1 closer. So a single look cannot do much better on average.

## How the photos were divided

| | Photos | Shoots | Photographers | Used for |
|---|---|---|---|---|
| Training | 67 | 34 | 6 | measuring the look |
| Validation | 59 | 10 | 1 | checking an idea before it is used |
| Test | 142 | 25 | 8 | the comparison above, and nothing else |

The list is in [`samples.csv`](../calibration/samples.csv). The rules were [published](https://github.com/CLRT19/HNCS/tree/benchmark-frozen) before the first run, and are written at the
top of [`benchmark.py`](../calibration/benchmark.py). The program refuses to run if the look has seen a test photo.

**Can you trust it?** Within limits:

- **We had seen these photos before.** Every one of these shoots had been scored with an earlier version of HNCS before we made this split,
  and earlier versions had learned from many of them. The look you download now was trained without them, and no setting was changed after the test.
- **There are few photographers.** Shoots by one person are alike, so the intervals count people and not shoots. With six people, they are wide.
- **11 of the 18 shoots are by one person,** Thomas Hammoudi, and compared with Phocus. The validation photos are by the same person. All others are compared with the picture that the camera or Phocus stored
  in the raw file, which is also what HNCS learned from. We do not know the dates of those 11 shoots, so we split them by gaps in the file numbers.
- **Three shoots have a tone curve of their own** ([below](#when-the-x2d-ii-adapts)), and one, of the Milky Way, is nearly black, which is easy for everybody.
- **No CFV 100C is in the test.** All our photos from that camera are by one person, and they were needed for training.
- **An earlier version of this page said 0.7.** That was a different and easier test: more than half of its shoots were by one photographer whose other photos had
  taught the look.

## When the X2D II adapts

In four of our seven X2D II shoots with raw files, the camera seems to have picked a separate tone curve for each photo. Those files carry extra values
in the camera's private notes, and their pictures only match if each one gets its own curve. Hasselblad does not document this, so it is our
reading of the files. A fixed look cannot follow it, in Lightroom or anywhere else. HNCS reproduces the fixed rendering found
in the other files, and is not trained on these photos.

They do count in the test. On its three shoots of this kind, the average difference is 2.29.

## On the Sony side

Adobe's "Camera Standard" profile imitates Sony's own colour. Run through our code, it matched the JPEGs
inside 26 A7R III raw files to 2.3. That is only a rough check, because Adobe's imitation is not exact either. The
[comparison with Lightroom itself](#does-lightroom-show-the-same-colours) says more.

## What we don't know yet

- **Sony and Hasselblad have not been compared on the same scene.** The look was tested on Hasselblad
  files and the calibration on Sony files. The link between them rests on Adobe's measurements.
- **Very saturated colours are the weakest spot.**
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
because that is how files from the same shoot are kept together. To use your own Hasselblad
raw files as well, give each one a row in that list. Then:

```bash
git clone https://github.com/CLRT19/HNCS && cd HNCS

uv run --extra calibration python -m calibration.prepare --fetch    # download the rest, and pair raws with renderings
uv run --extra calibration python -m calibration.fit                # measure the looks again
uv run --extra calibration python -m calibration.evaluate           # try an idea: scores on training and validation photos
uv run --extra calibration python -m calibration.benchmark --again  # the test: the scores on this page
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
