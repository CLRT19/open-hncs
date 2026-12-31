# Accuracy

**In short:** on raw files from today's Hasselblads, HNCS comes about as close to Hasselblad's own picture as the two best other
projects we know of. We cannot tell the three apart. The last step, from a Hasselblad to a Sony, has only been calculated and never
photographed. [You can help with that](contribute.md).

**The question:** if you give HNCS a Hasselblad raw file, how close does it get to the picture Hasselblad makes from it?

**The test:** 142 photos from 25 shoots, by 8 photographers. HNCS learned from other photos: by four other photographers, from Hasselblad's
own samples, and from the RawDB archive. As far as we know, nobody whose photos taught the look is in the test. The look you download
is exactly the one that was tested. A shoot counts once, however many photos it has, because ten portraits of one person in one light are not ten independent tests.

**The score:** CIEDE2000, the standard measure of how different two colours look. 0 is identical, and
a difference of about 1 is just visible when two plain colours sit side by side. We compare flat areas. Edges, the corners, and
spots where a colour is at its limit are left out.

Curious about the science? [This page](science.md) explains it.

## The result

These are all 18 test shoots with today's 100-megapixel Hasselblads, 132 photos by 6 photographers, for **HNCS X2D II**. Eleven of the shoots
are ThomasHMD's own photos, and [most of these taught their profile](#photos-that-taught-thomashmds-profile). So this table is kind to it:

| | Average difference | Exposure matched only | The worst 5% of spots differ by more than | Spots that differ by more than 2 |
|---|---|---|---|---|
| **HNCS, this project** | **1.12** | 2.07 | 2.1 | 11% |
| Lightroom profile by ThomasHMD | 1.07 | 1.97 | 2.0 | 11% |
| Sony A7C II profile by baoraven | 1.27 | 1.96 | 2.4 | 14% |
| *For comparison:* | | | | |
| HNCS without its colour table, only its tone curve | 1.20 | 2.15 | 2.2 | 13% |
| Adobe Standard, rendered by us | 1.44 | 2.36 | 2.6 | 18% |
| No look at all, only Adobe's calibration | 2.71 | 3.50 | 4.8 | 55% |

The first two columns are equally important. In the first, every method may match exposure, white balance and lens shading to each photo.
In the second, only exposure ([why](#what-average-difference-leaves-out)).

Is HNCS really closer than the others, or was it luck?

| HNCS compared with | Closer by, per shoot (95% interval) | Shoots won | Closer by, per photographer (95% interval) | Photographers won |
|---|---|---|---|---|
| Lightroom profile by ThomasHMD | −0.04 (−0.36 to 0.27) | 7 of 18 | 0.13 (−0.07 to 0.33) | 5 of 6 |
| Sony A7C II profile by baoraven | 0.15 (−0.20 to 0.51) | 12 of 18 | 0.38 (0.04 to 0.73) | 5 of 6 |
| Only the tone curve of HNCS | 0.09 (−0.23 to 0.40) | 10 of 18 | 0.30 (−0.01 to 0.62) | 5 of 6 |
| Adobe Standard | 0.32 (0.03 to 0.61) | 15 of 18 | 0.40 (−0.02 to 0.83) | 5 of 6 |

A minus sign means that HNCS is farther away. If an interval contains zero, another set of photos could turn the order around.
Counting shoots was our rule from the start. We added the count by photographer later, because one person took 11 of the 18 shoots.

**So we cannot tell the three projects apart.** That does not prove that they are equal. It means that six photographers are too few to see
a small difference.

### Photos that taught none of the three

This is the fairest comparison we have. Before the first run, we wrote down that these shoots decide who is closer, HNCS or ThomasHMD. They are
21 photos from seven shoots, by five photographers that, as far as we know, none of the three projects learned from:

| | Average difference | Exposure matched only | HNCS is closer by (95% interval) | Shoots won |
|---|---|---|---|---|
| **HNCS, this project** | **1.26** | 1.84 | | |
| Lightroom profile by ThomasHMD | 1.46 | 2.05 | 0.21 (0.10 to 0.31) | 7 of 7 |
| Sony A7C II profile by baoraven | 1.69 | 2.24 | 0.44 (0.16 to 0.71) | 7 of 7 |
| HNCS without its colour table | 1.60 | 2.08 | 0.34 (0.08 to 0.61) | 7 of 7 |
| Adobe Standard, rendered by us | 1.49 | 2.05 | 0.23 (−0.47 to 0.93) | 4 of 7 |

HNCS was the closest of the three projects for all five photographers. This is promising, but it is not proof:

- **Five people are few.** Even if two methods were equally good, one of them would win all five by luck 1 time in 16.
- **Four of the five used the X2D 100C.** HNCS learned from that camera, and ThomasHMD's profile was never measured on it. The other
  three shoots are by one person, whose X2D II seems to have picked [its own tone curves](#when-the-x2d-ii-adapts). On those three, Adobe Standard is
  closer than HNCS: 2.09 against 2.29.
- **We already knew some of the scores.** For four of the seven shoots we had seen how the other two projects did before we decided to look at these
  shoots separately.
- **It is less clear with only exposure matched.** With only exposure matched, HNCS is the closest of the three on six of the seven, and both intervals reach zero.

### Photos that taught ThomasHMD's profile

The other 11 shoots, 111 photos, are by Thomas Hammoudi, who is ThomasHMD, taken with an X2D II.
Their profile was [fitted on 128 of their 170 photos](https://github.com/ThomasHMD/hncs-lightroom-profile#how-it-was-made). They don't say which, but at least 69 of our 111 must be among them,
and the others are often from the same day. That is a head start, and no other project can catch up with it here. It is closer than HNCS on all 11:

| | Average difference | Exposure matched only |
|---|---|---|
| **HNCS, this project** | **1.03** | 2.22 |
| Lightroom profile by ThomasHMD | 0.82 | 1.92 |
| Sony A7C II profile by baoraven | 1.00 | 1.79 |
| HNCS without its colour table | 0.95 | 2.19 |

The head start does not explain everything. baoraven's profile never saw these photos, and it is level with HNCS.
Our colour table does not help here either: the tone curve alone is slightly closer. They are compared with Phocus,
Hasselblad's own software, and all other photos with the picture stored in the raw file. We don't know yet whether
that is the reason.

### Photographer by photographer

| Photographer | Camera | Shoots | Photos | HNCS | ThomasHMD | baoraven |
|---|---|---|---|---|---|---|
| Thomas Hammoudi | X2D II | 11 | 111 | 1.03 | 0.82 | 1.00 |
| songjiun10-collab | X2D II, own tone curve | 3 | 9 | 2.29 | 2.53 | 2.66 |
| Artist with Cameras | X2D 100C | 1 | 1 | 0.54 | 0.76 | 0.98 |
| Daria Koso | X2D 100C | 1 | 8 | 0.67 | 0.78 | 1.44 |
| Luis de Sandoval | X2D 100C | 1 | 1 | 0.45 | 0.81 | 1.15 |
| psalm19pix | X2D 100C, the Milky Way | 1 | 2 | 0.26 | 0.33 | 0.30 |

**HNCS X1D,** the look of the older cameras, averages 1.42 over 7 shoots by three photographers. baoraven's profile averages 1.66 there, the tone curve
alone 1.68, and Adobe Standard 2.34. Three photographers are too few to call a winner. ThomasHMD's profile does not support these cameras.

### The project we started from

HNCS grew from [songjiun10-collab/Hncs](https://github.com/songjiun10-collab/Hncs). That project works on raw files only, so it can't be scored on the photos
that we have only as measurements. Of the 14 shoots with raw files, we have complete scores for 12. On the same 12 shoots, by five photographers:

| | All 12 | The 6 with today's cameras | The 6 with the X1D | All 12, exposure matched only |
|---|---|---|---|---|
| **HNCS, this project** | **1.40** | 1.36 | 1.45 | 2.47 |
| The original repo | 4.66 | 3.92 | 5.40 | 5.32 |

HNCS is closer on all 12, and three of them are photos by the author of the original. The original was scored one day earlier, with an earlier version of our test that picked slightly different spots.

## Which colours are off?

The same 18 shoots, sorted by the colour that Hasselblad gave each spot. Here every spot counts the same:

| Colours like | HNCS | ThomasHMD | baoraven | Adobe Standard | How HNCS differs from Hasselblad | Shoots | Photographers |
|---|---|---|---|---|---|---|---|
| Greys | 1.1 | 1.1 | 1.2 | 1.4 | hardly | 18 | 6 |
| Skin, also sand and wood | 1.6 | 1.6 | 1.9 | 2.2 | hardly | 14 | 5 |
| Blue sky | 1.6 | 1.6 | 1.8 | 2.1 | a little lighter | 11 | 5 |
| Leaves and grass | 1.5 | 1.3 | 1.6 | 2.0 | paler | 12 | 4 |
| Very saturated colours | 1.8 | 1.4 | 2.9 | 2.6 | paler | 6 | 3 |
| Highlights | 1.8 | 1.6 | 2.0 | 2.5 | lighter | 15 | 5 |
| Shadows | 1.0 | 0.9 | 1.0 | 1.2 | a little paler | 16 | 6 |

**Greens and very saturated colours are where HNCS has the most to learn.** ThomasHMD's profile is closer there. The rows with three or four photographers
are leads, not conclusions. We fixed these groups before the test, but widened the one for skin after a look at the validation photos.

## From Hasselblad to Sony

Everything above starts from a Hasselblad raw file. You will start from a Sony one. HNCS first removes the differences between
the two cameras, with Adobe's measurements of each. How much is lost in that step? Nobody has photographed one scene with both
cameras for us yet, so we calculated it.

**The calculation:** a real X2D II photo of a ColorChecker, a chart with 24 painted patches. The Sony's half is computed from
the [measured sensitivity](science.md#two-cameras-two-sets-of-eyes) of the A7R III's sensor. Both go through HNCS, and we compare the 18 coloured patches.

| | Best guess | Lowest and highest of all 96 guesses |
|---|---|---|
| **Sony and Hasselblad, both with HNCS** | 1.4 | 1.2 to 5.7 |
| Sony with HNCS, and Hasselblad's own picture | 1.8 | 1.3 to 5.7 |
| Hasselblad with HNCS, and Hasselblad's own picture | 1.1 | |

**Read the range, not the best guess.** We do not know which lamp lit the chart, and this matters most: with the best guess for everything else, the lamp alone moves the first row
from 1.2 to 3.0. The highest numbers come from using one exposure for the whole chart.
The coloured patches in the real photo are brighter than the calculation expects, and we cannot explain that yet.

So a change of camera probably costs about as much as the look itself is off, and possibly a lot more. In the best guess, light skin, sky and leaves come out within 1.2 of Hasselblad's picture.
Purple, cyan and turquoise are off by more than 3. Paint is not skin or leaves, so only a real pair of photos can settle this.

A second check: Adobe's "Camera Standard" profile imitates Sony's own colour. Run through our code, it matched the JPEGs
inside 26 A7R III raw files to 2.3. That is only rough, because Adobe's imitation is not exact either. The
[comparison with Lightroom itself](#does-lightroom-show-the-same-colours) says more.

## How the others were tested

| Made by | What it is | The version we tested | Licence |
|---|---|---|---|
| [ThomasHMD](https://github.com/ThomasHMD/hncs-lightroom-profile) | a Lightroom profile for the X2D II, measured against Phocus. The author offers the same profile for the X2D 100C, without having tested it | `f3e9f7f`, 1 December 2026 | MIT |
| [baoraven](https://github.com/baoraven/LUT_EXPLORE_A7C2) | a Lightroom profile for the Sony A7C II. Its colours were read from the software of a phone with Hasselblad colour | `9b24f4c`, 25 November 2026 | MIT for the scripts; the profile is for personal study only |
| [songjiun10-collab](https://github.com/songjiun10-collab/Hncs) | the original repo, which this project grew from | `513567c`, 7 November 2026 | MIT |

All of them got the same photos, the same spots, and the same freedom to match exposure. 

baoraven's profile is for a Sony, so we took its colour table and tone curve and put them on top of Adobe's calibration of the Hasselblads.
That shows how close its colours are to these cameras, not how good it is on a Sony. We applied every profile with our own code, which
[matches Lightroom](#does-lightroom-show-the-same-colours) except in very bright skies. ThomasHMD fine-tuned their profile to Lightroom's own engine,
so in Lightroom it may do a little better than here. baoraven's file leaves the black point to Lightroom, and we did not darken anything, which is the kinder choice.
As a check, an AI agent wrote the same calculation again from Adobe's published code, before it looked at ours. It found no error that would change a score.

Some people work on the same idea in a way that this test cannot judge fairly, because it starts from another app, another camera or video:
[C1_HNCS](https://github.com/swalke16/C1_HNCS) for Capture One,
[HNCS-Lightroom](https://github.com/fishvivfish/HNCS-Lightroom) for the Sony A7R V,
[V-Log-Alchemy](https://github.com/shenmintao/V-Log-Alchemy) for Panasonic video,
[LUT-Replica-Lab](https://github.com/TIMESTICKING/LUT-Replica-Lab) for Nikon JPEGs, and
[FujiRaw-3FR](https://github.com/HippsZhou/FujiRaw-3FR) and [hblad2dng](https://github.com/natemartinsf/hblad2dng), which convert raw files.

## What "average difference" leaves out

- **Tints.** Before scoring, every method may match exposure, white balance and lens
  shading to the photo. Mostly, these belong to the camera, the lens and the moment. But one part is a choice of ours: Phocus gives X2D II photos
  a slightly warm tint, and the X2D 100C and CFV 100C add a slightly blue one. HNCS leaves such tints out and keeps greys grey.
  The second column matches exposure only, so it shows them.
- **Brightness.** It is matched in both columns, so neither says whether HNCS is as bright as Hasselblad.
- **One wrong colour.** A mistake in one kind of colour hardly moves an average. That is why there is [a table by colour](#which-colours-are-off).
- **How much of the photo a colour covers.** The average counts rare colours more than their area. If every spot counts the same, HNCS is at 1.05 instead of 1.12.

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

## Can you trust it?

Within limits. How the photos were divided, and how to repeat all of this, is on [the science page](science.md#how-we-keep-ourselves-honest).

- **We had seen these photos before.** Every one of these shoots had been scored with an earlier version of HNCS before we made this split,
  and earlier versions had learned from many of them. The look you download now was trained without them, and no setting was changed after the test.
- **There are few photographers.** Shoots by one person are alike, so the intervals count people and not shoots. With one person behind 11 of 18 shoots,
  the intervals per shoot are still a little too narrow.
- **11 of the 18 shoots are by one person,** Thomas Hammoudi, and compared with Phocus. The validation photos are by the same person. All others are compared with the picture that the camera or Phocus stored
  in the raw file, which is also what HNCS learned from. We do not know the dates of those 11 shoots, so we split them by gaps in the file numbers.
- **No ordinary X2D II photos by a neutral photographer are in the test.** This is the camera most readers will ask about, and the gap we most want to close.
- **Three shoots have a tone curve of their own** ([below](#when-the-x2d-ii-adapts)), and one, of the Milky Way, is nearly black, which is easy for everybody.
- **No CFV 100C is in the test.** All our photos from that camera are by one person, and they were needed for training.
- **We looked twice.** The comparison with the tone curve and Adobe Standard, the worst spots, the table by colour, and the calculation for the Sony came later. Their rules were
  [published](https://github.com/CLRT19/HNCS/tree/closer-look-frozen) before they ran, and the look was not changed.
- **An earlier version of this page said 0.7.** That was a different and easier test: more than half of its shoots were by one photographer whose other photos had
  taught the look.

## When the X2D II adapts

In four of our seven X2D II shoots with raw files, the camera seems to have picked a separate tone curve for each photo. Those files carry extra values
in the camera's private notes, and their pictures only match if each one gets its own curve. Hasselblad does not document this, so it is our
reading of the files. A fixed look cannot follow it, in Lightroom or anywhere else. HNCS reproduces the fixed rendering found
in the other files, and is not trained on these photos.

They do count in the test. On its three shoots of this kind, the average difference is 2.29.

## What we don't know yet

- **Sony and Hasselblad have not been photographed side by side.** This is the most useful thing anyone can add. [Here is how](contribute.md).
- **Skin.** The table above counts skin-like colours, not faces.
- **Hasselblad adapts to the light source.** We use one look for all light.
- **How it looks to people.** Nobody has compared the pictures without knowing which is which.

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
