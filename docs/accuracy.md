# Accuracy

**In short:** on Hasselblad raw files by photographers that nobody learned from, HNCS came closer to Hasselblad's own picture than the
three other projects we could test, for all five photographers. Five people are few, so this is promising and not proof. The last step, from a Hasselblad to a Sony,
has only been calculated and never photographed. [You can help with that](contribute.md).

**The question:** if you give HNCS a Hasselblad raw file, how close does it get to the picture Hasselblad makes from it?

**The test:** 73 photos from 27 shoots, by 8 photographers. None of these photos taught HNCS or, as far as we know, any other project here.
The look you download is exactly the one that was tested. A shoot counts once, however many photos it has, because ten portraits of one person in one light are not ten independent tests.

**The score:** CIEDE2000, the standard measure of how different two colours look. 0 is identical, and
a difference of about 1 is just visible when two plain colours sit side by side. We compare flat areas. Edges, the corners, and
spots where a colour is at its limit are left out.

Curious about the science? [This page](science.md) explains it.

## The result

### By people nobody learned from

This is the fairest comparison we have, and we wrote down before the test that it decides: 21 photos from seven shoots, by five photographers. They used
today's 100-megapixel Hasselblads, and no photo of theirs taught any of the four projects, as far as we know.

| | Average difference | Exposure matched only | HNCS is closer by (95% interval) | Shoots won |
|---|---|---|---|---|
| **HNCS, this project** | **1.26** | 1.85 | | |
| Lightroom profile by ThomasHMD | 1.46 | 2.05 | 0.21 (0.12 to 0.30) | 7 of 7 |
| Sony A7C II profile by baoraven | 1.69 | 2.24 | 0.44 (0.13 to 0.75) | 7 of 7 |
| Lightroom look by fishvivfish | 2.10 | 2.53 | 0.84 (−0.20 to 1.89) | 7 of 7 |
| *For comparison:* | | | | |
| HNCS without its colour table, only its tone curve | 1.61 | 2.08 | 0.36 (0.05 to 0.67) | 7 of 7 |
| Adobe Standard, rendered by us | 1.49 | 2.05 | 0.23 (−0.50 to 0.97) | 4 of 7 |
| No look at all, only Adobe's calibration | 2.77 | 3.30 | 1.51 (0.22 to 2.80) | 7 of 7 |

The first two columns are equally important. In the first, every method may match exposure, white balance and lens shading to each photo.
In the second, only exposure ([why](#what-average-difference-leaves-out)). If an interval contains zero, another set of photos could turn the order around.

HNCS was the closest of the four projects on all seven shoots, and on six of the seven with only exposure matched. Please read it with care:

- **Five people are few.** Even if two methods were equally good, one of them would win all five by luck 1 time in 16.
- **Four of the five used the X2D 100C.** HNCS learned from that camera, and ThomasHMD's profile was never measured on it. The other
  three shoots are by one person, whose X2D II seems to have picked [its own tone curves](#when-the-x2d-ii-adapts). On those three, Adobe Standard is
  closer than HNCS: 2.09 against 2.31.
- **It was not a first look.** We had scored all of these photos with earlier versions of HNCS. [More about that](#can-you-trust-it).
- **The newest version is not closer here than the one before.** Version 1.5.0 had 1.26 too. What improved in 1.6.0 is [the noise](how-we-made-it.md#why-is-it-adding-noise), and
  very strong colours no longer get darker when their light gets stronger.

### Photos that ThomasHMD kept aside

Thomas Hammoudi, who is ThomasHMD, measured 170 of their own X2D II photos and shared the numbers. 128 of them taught their profile, and now teach HNCS too. The other 42, from 13 shoots,
were kept aside for testing, so they are in our test as well:

| | Average difference | Exposure matched only |
|---|---|---|
| **HNCS, this project** | **1.14** | 2.28 |
| Lightroom profile by ThomasHMD | 0.97 | 2.02 |
| Sony A7C II profile by baoraven | 1.27 | 1.97 |
| Lightroom look by fishvivfish | 1.74 | 2.95 |
| HNCS without its colour table | 1.21 | 2.23 |
| Adobe Standard, rendered by us | 1.51 | 2.52 |

**ThomasHMD's profile is closer here,** on 10 of the 13 shoots. It was made for exactly this camera and this photographer, while HNCS has to fit seven sources and four cameras with one look.
Nearly all of these photos come from the same shoots as photos that taught the two projects, so they say little about anyone else's photos. That is why they stand apart. If you own an X2D II, try ThomasHMD's profile too.

### All of today's cameras together

63 photos by 6 photographers, from 20 shoots, for **HNCS X2D II**. One person took 13 of the 20 shoots, so the count by photographer tells more here:

| | Average difference | Exposure matched only | The worst 5% of spots differ by more than | Spots that differ by more than 2 |
|---|---|---|---|---|
| **HNCS, this project** | **1.18** | 2.13 | 2.3 | 14% |
| Lightroom profile by ThomasHMD | 1.15 | 2.03 | 2.2 | 14% |
| Sony A7C II profile by baoraven | 1.42 | 2.06 | 2.8 | 20% |
| Lightroom look by fishvivfish | 1.87 | 2.80 | 3.6 | 31% |
| HNCS without its colour table | 1.35 | 2.18 | 2.7 | 18% |
| Adobe Standard, rendered by us | 1.50 | 2.36 | 2.8 | 22% |
| No look at all | 2.66 | 3.46 | 5.1 | 50% |

| HNCS compared with | Closer by, per shoot (95% interval) | Shoots won | Closer by, per photographer (95% interval) | Photographers won |
|---|---|---|---|---|
| Lightroom profile by ThomasHMD | −0.04 (−0.31 to 0.24) | 10 of 20 | 0.15 (−0.04 to 0.33) | 5 of 6 |
| Sony A7C II profile by baoraven | 0.24 (0.00 to 0.47) | 17 of 20 | 0.42 (0.08 to 0.75) | 6 of 6 |
| Lightroom look by fishvivfish | 0.69 (0.34 to 1.03) | 20 of 20 | 0.99 (0.16 to 1.82) | 6 of 6 |
| HNCS without its colour table | 0.17 (−0.05 to 0.38) | 15 of 20 | 0.35 (0.04 to 0.66) | 6 of 6 |
| Adobe Standard | 0.32 (0.05 to 0.59) | 14 of 20 | 0.41 (−0.04 to 0.85) | 5 of 6 |

A minus sign means that HNCS is farther away. Taken together, **we cannot tell HNCS and ThomasHMD's profile apart.**

### Photographer by photographer

| Photographer | Camera | Shoots | Photos | HNCS | ThomasHMD | baoraven | fishvivfish |
|---|---|---|---|---|---|---|---|
| Thomas Hammoudi | X2D II | 13 | 42 | 1.14 | 0.97 | 1.27 | 1.74 |
| songjiun10-collab | X2D II, own tone curve | 3 | 9 | 2.31 | 2.53 | 2.66 | 2.61 |
| Artist with Cameras | X2D 100C | 1 | 1 | 0.53 | 0.76 | 0.98 | 1.95 |
| Daria Koso | X2D 100C | 1 | 8 | 0.57 | 0.78 | 1.44 | 2.59 |
| Luis de Sandoval | X2D 100C | 1 | 1 | 0.48 | 0.81 | 1.15 | 2.03 |
| psalm19pix | X2D 100C, the Milky Way | 1 | 2 | 0.27 | 0.33 | 0.30 | 0.30 |

**HNCS X1D,** the look of the older cameras, averages 1.39 over 7 shoots by three photographers. baoraven's profile averages 1.66 there, the tone curve
alone 1.68, Adobe Standard 2.34, and fishvivfish's look 2.60. Three photographers are too few to call a winner. ThomasHMD's profile does not support these cameras.

### The project we started from

HNCS grew from [songjiun10-collab/Hncs](https://github.com/songjiun10-collab/Hncs). That project works on raw files only, so it can't be scored on the photos
that we have only as measurements. Of the 14 shoots with raw files, we have complete scores for 12. On the same 12 shoots, by five photographers:

| | All 12 | The 6 with today's cameras | The 6 with the X1D | All 12, exposure matched only |
|---|---|---|---|---|
| **HNCS, this project** | **1.41** | 1.37 | 1.45 | 2.47 |
| The original repo | 4.66 | 3.92 | 5.40 | 5.32 |

HNCS is closer on all 12, and three of them are photos by the author of the original. We measured the original once, with an earlier version of our test that picked slightly different spots.

## Which colours are off?

The same 20 shoots with today's cameras, sorted by the colour that Hasselblad gave each spot. Here every spot counts the same:

| Colours like | HNCS | ThomasHMD | baoraven | fishvivfish | Adobe Standard | How HNCS differs from Hasselblad | Shoots | Photographers |
|---|---|---|---|---|---|---|---|---|
| Greys | 0.9 | 1.0 | 1.1 | 1.6 | 1.1 | hardly | 19 | 6 |
| Skin, also sand and wood | 1.5 | 1.6 | 1.9 | 2.7 | 2.1 | hardly | 17 | 5 |
| Blue sky | 2.1 | 2.1 | 2.2 | 3.6 | 2.3 | lighter, a little paler | 10 | 5 |
| Leaves and grass | 1.7 | 1.6 | 1.9 | 2.8 | 2.1 | paler | 9 | 4 |
| Very saturated colours | 1.7 | 1.3 | 3.0 | 3.8 | 2.5 | a little richer | 8 | 3 |
| Highlights | 1.7 | 1.7 | 2.1 | 3.2 | 2.3 | lighter | 15 | 5 |
| Shadows | 1.0 | 0.9 | 1.2 | 1.4 | 1.4 | a little paler | 17 | 6 |

**Blue skies, greens and very saturated colours are where HNCS has the most to learn.** ThomasHMD's profile is closer in greens and saturated colours. The rows with three or four photographers
are leads, not conclusions.

## Noise

A photo taken in little light is full of noise, and a good developer takes it out without taking the details too. The command line version of HNCS does this itself.
In Lightroom, Lightroom does it.

**With noise that we added.** We took 13 clean test photos, one per shoot, added the noise of a higher ISO, and measured how far the result is from the clean original.
Lost details count as well, so blurring doesn't help:

| At full size | ISO 1600 | ISO 6400 | ISO 12800 | ISO 6400, small, as on a website |
|---|---|---|---|---|
| Noise left in | 4.65 | 8.99 | 12.16 | 4.62 |
| HNCS 1.5.0 | 2.41 | 4.17 | 6.10 | 2.65 |
| **HNCS now** | **1.80** | **2.33** | **3.24** | **1.51** |
| A plain blur, as strong as HNCS in smooth areas | 3.07 | 3.46 | 4.31 | 2.68 |

A photo without noise comes out unchanged: 0.00. Version 1.5.0 changed it by 1.01.

**With real noise.** Only three of our test photos have a high ISO and a large enough picture by Hasselblad. We compared how much noise is left:

| | Grain: Hasselblad | HNCS now | HNCS 1.5.0 | Colour noise: Hasselblad | HNCS now | HNCS 1.5.0 |
|---|---|---|---|---|---|---|
| X2D II, ISO 3200 | 0.17 | 0.23 | 0.64 | 0.08 | 0.37 | 1.46 |
| Milky Way, ISO 800 | 0.23 | 0.17 | 0.31 | 0.57 | 0.22 | 0.49 |
| Milky Way, ISO 1600 | 0.35 | 0.21 | 0.50 | 0.83 | 0.20 | 0.76 |

So HNCS is about as clean as Hasselblad now, sometimes a little less and sometimes more. Edges keep at least 95% of Hasselblad's contrast.
Three photos from two shoots are few, and we assumed the same added noise for every camera. An earlier version of this measurement, with an earlier filter, had been run on these photos once before.

## From Hasselblad to Sony

Everything above starts from a Hasselblad raw file. You will start from a Sony one. HNCS first removes the differences between
the two cameras, with Adobe's measurements of each. How much is lost in that step? Nobody has photographed one scene with both
cameras for us yet, so we calculated it.

**The calculation:** a real X2D II photo of a ColorChecker, a chart with 24 painted patches. The Sony's half is computed from
the [measured sensitivity](science.md#two-cameras-two-sets-of-eyes) of the A7R III's sensor. Both go through HNCS, and we compare the 18 coloured patches.

| | Best guess | Lowest and highest of all 96 guesses |
|---|---|---|
| **Sony and Hasselblad, both with HNCS** | 1.4 | 1.2 to 5.6 |
| Sony with HNCS, and Hasselblad's own picture | 1.4 | 1.2 to 5.6 |
| Hasselblad with HNCS, and Hasselblad's own picture | 0.4 | |

The last two rows flatter HNCS, because this very photo is one of those that taught the look.

**Read the range, not the best guess.** We do not know which lamp lit the chart, and this matters most: with the best guess for everything else, the lamp alone moves the first row
from 1.2 to 3.0. The highest numbers come from using one exposure for the whole chart.
The coloured patches in the real photo are brighter than the calculation expects, and we cannot explain that yet.

So a change of camera probably costs about as much as the look itself is off, and possibly a lot more. In the best guess, light skin, sky and leaves come out within 1.2 of Hasselblad's picture.
Purple is off by more than 3. Paint is not skin or leaves, so only a real pair of photos can settle this.

A second check: Adobe's "Camera Standard" profile imitates Sony's own colour. Run through our code, it matched the JPEGs
inside 26 A7R III raw files to 2.3. That is only rough, because Adobe's imitation is not exact either. The
[comparison with Lightroom itself](#does-lightroom-show-the-same-colours) says more.

## How the others were tested

| Made by | What it is | The version we tested | Licence |
|---|---|---|---|
| [ThomasHMD](https://github.com/ThomasHMD/hncs-lightroom-profile) | a Lightroom profile for the X2D II, measured against Phocus. The author offers the same profile for the X2D 100C, without having tested it | `f3e9f7f`, 1 December 2026 | MIT |
| [baoraven](https://github.com/baoraven/LUT_EXPLORE_A7C2) | a Lightroom profile for the Sony A7C II. Its colours were read from the software of a phone with Hasselblad colour | `9b24f4c`, 25 November 2026 | MIT for the scripts; the profile is for personal study only |
| [fishvivfish](https://github.com/fishvivfish/HNCS-Lightroom) | Lightroom looks for the Sony A7R V and A7C II, and one for daylight that fits every camera. We tested that one. Its colours come from an analysis of Phocus, Hasselblad's own software | `38fbbfc`, 26 August 2026 | Apache 2.0 |
| [songjiun10-collab](https://github.com/songjiun10-collab/Hncs) | the original repo, which this project grew from | `513567c`, 7 November 2026 | MIT |

All of them got the same photos, the same spots, and the same freedom to match exposure.

baoraven's profile is for a Sony, so we took its colour table and tone curve and put them on top of Adobe's calibration of the Hasselblads.
That shows how close its colours are to these cameras, not how good it is on a Sony. We applied every profile with our own code, which
[matches Lightroom](#does-lightroom-show-the-same-colours) except in very bright skies. ThomasHMD fine-tuned their profile to Lightroom's own engine,
so in Lightroom it may do a little better than here. baoraven's file leaves the black point to Lightroom, and we did not darken anything, which is the kinder choice.

fishvivfish's look is made for light of 5550 K, and it follows Adobe Standard. Its documents leave open where Adobe's tone curve goes, and an optional film curve can be added.
We tried the possible readings on training photos, and used the one that was best for them. So this too shows how close the colours are to these cameras, not how good the look is on a Sony A7R V or A7C II.

As a check, an AI agent wrote the same calculation again from Adobe's published code, before it looked at ours. It found no error that would change a score.

Some people work on the same idea in a way that this test cannot judge fairly, because it starts from another app, another camera or video:
[C1_HNCS](https://github.com/swalke16/C1_HNCS) for Capture One,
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
- **How much of the photo a colour covers.** The average counts rare colours more than their area. If every spot counts the same, HNCS is at 1.12 instead of 1.18.

## Does a lower number still matter?

Not much. Hasselblad makes two official versions of a photo: the JPEG from the camera, and the one from Phocus, its own software. For eight of our test photos,
all measured by [Thomas Hammoudi](https://github.com/ThomasHMD/hncs-lightroom-profile/tree/main/data) and published under CC BY 4.0, we have both. They are 1.5 apart themselves:

| On these 8 photos | Difference from Phocus | Difference from the camera's JPEG |
|---|---|---|
| The camera's JPEG | 1.53 | |
| HNCS X2D II | 2.09 | 2.30 |
| Lightroom profile by ThomasHMD | 1.95 | 2.35 |
| Sony A7C II profile by baoraven | 2.18 | 2.64 |
| Lightroom look by fishvivfish | 2.77 | 2.85 |

If only exposure is matched, the camera's JPEG is 1.63 from Phocus and HNCS 3.79. The rest is the tint, and the darker corners
that Hasselblad corrects for each lens.

## Can you trust it?

Within limits. How the photos were divided, and how to repeat all of this, is on [the science page](science.md#how-we-keep-ourselves-honest).

- **We had seen these photos before.** All of them had been scored with earlier versions of HNCS, and 16 of the 42 that ThomasHMD kept aside once helped us check ideas.
  For version 1.6.0, every choice was made on training photos. The look, the rules and the list of photos were
  [published](https://github.com/CLRT19/HNCS/tree/benchmark-1.6-frozen) before the test ran, once.
- **There are few photographers.** Shoots by one person are alike, so the intervals count people and not shoots. With so few people, they can still be a little too narrow.
- **No ordinary X2D II photos by a neutral photographer are in the test.** This is the camera most readers will ask about, and the gap we most want to close.
- **Three shoots have a tone curve of their own** ([below](#when-the-x2d-ii-adapts)), and one, of the Milky Way, is nearly black, which is easy for everybody.
- **No CFV 100C is in the test.** All our photos from that camera are by one person, and they were needed for training.
- **Most answers come from the picture inside the raw file.** Only Thomas Hammoudi's photos are compared with Phocus.
- **Older versions of this page had other numbers.** Up to 1.5.0, the test held 111 of Hammoudi's photos, and most of them had taught ThomasHMD's profile. It scored 0.82 there, and HNCS 1.03.
  A photo that taught any project no longer counts as a test.

## When the X2D II adapts

In four of our seven X2D II shoots with raw files, the camera seems to have picked a separate tone curve for each photo. Those files carry extra values
in the camera's private notes, and their pictures only match if each one gets its own curve. Hasselblad does not document this, so it is our
reading of the files. A fixed look cannot follow it, in Lightroom or anywhere else. HNCS reproduces the fixed rendering found
in the other files, and is not trained on these photos.

They do count in the test. On its three shoots of this kind, the average difference is 2.31.

## What we don't know yet

- **Sony and Hasselblad have not been photographed side by side.** This is the most useful thing anyone can add. [Here is how](contribute.md).
- **Skin.** The table above counts skin-like colours, not faces.
- **Hasselblad adapts to the light source.** We use one look for all light.
- **How it looks to people.** Nobody has compared the pictures without knowing which is which.

## Does Lightroom show the same colours?

Yes, except in very bright skies. This was measured with an earlier version of the look. The current one works the same way, but has not been compared with Lightroom yet. Two photos from a Sony A7R III were exported from Lightroom 10.1 with **HNCS X2D II** and no
other changes, and compared with our own command line version of the same raw files.

- **A flower in daylight: 0.3 on average,** and no part of the photo differs by more than 2. For comparison, the camera's own JPEG
  differs from ours by 2.3.
- **A sunrise: 1.2 on average.** Most of it matches closely, but the brightest orange clouds do not. Lightroom rescues colours that
  are brighter than white and keeps them soft. Our version cuts them off, which turns them yellow.

We tried the softer way too, and kept ours, because it was closer to Hasselblad's own pictures wherever those have very bright
spots. But nearly all of those spots are white skies and windows. We have almost no Hasselblad sunsets to compare with,
so for a sunset, try both and trust your eyes.
