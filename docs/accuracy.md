# Accuracy

How close does OpenHNCS get to a real Hasselblad? To find out, we gave it raw files from Hasselblad cameras, and compared the results with the pictures Hasselblad makes from the same files.

It gets quite close. On photos by people whose work none of the projects had learned from, OpenHNCS was closer to Hasselblad than the three other projects we could test, for all five photographers. Five people aren't many, though,
so we wouldn't call that proof. And the step from a Hasselblad to a Sony is something we could only calculate so far, because we haven't found real photos to test it with. [You can help us with that](contribute.md).

## How we tested

The test uses 73 photos from 27 shoots, by 8 photographers. Neither OpenHNCS nor, as far as we know, any other project here learned from these photos, and we tested exactly the look that you download.
Each shoot counts once, however many photos it has, because ten portraits of one person in the same light aren't ten independent tests.

The score is CIEDE2000, the standard measure of how different two colours look. A score of 0 means identical, and at about 1 you can just see a difference when two plain colours sit side by side. We compare areas of even colour, and leave out
edges, corners, and spots where a colour is at its limit. [The science page](science.md) explains this in more detail.

## The results

### Photos by people nobody learned from

This is the fairest comparison we have, and we decided before the test that it would be the one that counts. It has 21 photos from seven shoots, by five photographers, all taken with
today's 100-megapixel Hasselblads. As far as we know, no photo of theirs taught any of the four projects.

| | Average difference | Exposure matched only | OpenHNCS is closer by (95% interval) | Shoots won |
|---|---|---|---|---|
| **OpenHNCS, this project** | **1.26** | 1.85 | | |
| Lightroom profile by ThomasHMD | 1.46 | 2.05 | 0.21 (0.12 to 0.30) | 7 of 7 |
| Sony A7C II profile by baoraven | 1.69 | 2.24 | 0.44 (0.13 to 0.75) | 7 of 7 |
| Lightroom look by fishvivfish | 2.10 | 2.53 | 0.84 (−0.20 to 1.89) | 7 of 7 |
| *For comparison:* | | | | |
| OpenHNCS without its colour table, only its tone curve | 1.61 | 2.08 | 0.36 (0.05 to 0.67) | 7 of 7 |
| Adobe Standard, rendered by us | 1.49 | 2.05 | 0.23 (−0.50 to 0.97) | 4 of 7 |
| No look at all, only Adobe's calibration | 2.77 | 3.30 | 1.51 (0.22 to 2.80) | 7 of 7 |

The first two columns are equally important. For the first one, every project may match the exposure, white balance and lens shading of each photo. For the second one, only the exposure ([here is why](#what-the-average-leaves-out)).
If an interval contains zero, another set of photos could turn the order around.

OpenHNCS was the closest of the four projects on all seven shoots, and on six of the seven with only exposure matched. There are a few reasons not to read too much into this:

- Only five photographers took part. Even if two methods were equally good, one of them would win for all five by luck 1 time in 16.
- Four of the five used the X2D 100C. OpenHNCS learned from that camera, while ThomasHMD's profile was never measured on it. The other three shoots are by one person, whose X2D II seems to have
  picked [its own tone curves](#when-the-x2d-ii-adapts). On those three, Adobe Standard is closer than OpenHNCS: 2.09 against 2.31.
- We had already scored all of these photos with earlier versions of OpenHNCS ([more about that](#can-you-trust-these-numbers)).
- Version 1.5.0 also scored 1.26, so the colours didn't get any closer in 1.6.0. What did get better is [the noise](how-we-made-it.md#why-is-it-adding-noise), and very strong colours lose only about half as much brightness as before when their light gets stronger.

### Photos that ThomasHMD set aside

Thomas Hammoudi, who goes by ThomasHMD, measured 170 of their own X2D II photos and shared the numbers. 128 of them taught their profile, and now teach OpenHNCS too. The other 42, from 13 shoots,
were set aside for testing, and we use them for testing as well:

| | Average difference | Exposure matched only |
|---|---|---|
| **OpenHNCS, this project** | **1.14** | 2.28 |
| Lightroom profile by ThomasHMD | 0.97 | 2.02 |
| Sony A7C II profile by baoraven | 1.27 | 1.97 |
| Lightroom look by fishvivfish | 1.74 | 2.95 |
| OpenHNCS without its colour table | 1.21 | 2.23 |
| Adobe Standard, rendered by us | 1.51 | 2.52 |

ThomasHMD's profile is closer here, on 10 of the 13 shoots. It was made for exactly this camera and this photographer, while OpenHNCS has to fit seven sources and four cameras with one look.
Nearly all of these photos come from the same shoots as photos that taught the two projects, so they don't say much about anyone else's photos, and we show them separately. But if you own an X2D II, do try ThomasHMD's profile too.

### All of today's cameras together

If we put both groups together, we have 63 photos by 6 photographers, from 20 shoots, all developed with OpenHNCS X2D II:

| | Average difference | Exposure matched only | The worst 5% of spots differ by more than | Spots that differ by more than 2 |
|---|---|---|---|---|
| **OpenHNCS, this project** | **1.18** | 2.13 | 2.3 | 14% |
| Lightroom profile by ThomasHMD | 1.15 | 2.03 | 2.2 | 14% |
| Sony A7C II profile by baoraven | 1.42 | 2.06 | 2.8 | 20% |
| Lightroom look by fishvivfish | 1.87 | 2.80 | 3.6 | 31% |
| OpenHNCS without its colour table | 1.35 | 2.18 | 2.7 | 18% |
| Adobe Standard, rendered by us | 1.50 | 2.36 | 2.8 | 22% |
| No look at all | 2.66 | 3.46 | 5.1 | 50% |

One person took 13 of the 20 shoots, so in the next table the columns by photographer tell you more. A minus sign means that OpenHNCS is further away.

| OpenHNCS compared with | Closer by, per shoot (95% interval) | Shoots won | Closer by, per photographer (95% interval) | Photographers won |
|---|---|---|---|---|
| Lightroom profile by ThomasHMD | −0.04 (−0.31 to 0.24) | 10 of 20 | 0.15 (−0.04 to 0.33) | 5 of 6 |
| Sony A7C II profile by baoraven | 0.24 (0.00 to 0.47) | 17 of 20 | 0.42 (0.08 to 0.75) | 6 of 6 |
| Lightroom look by fishvivfish | 0.69 (0.34 to 1.03) | 20 of 20 | 0.99 (0.16 to 1.82) | 6 of 6 |
| OpenHNCS without its colour table | 0.17 (−0.05 to 0.38) | 15 of 20 | 0.35 (0.04 to 0.66) | 6 of 6 |
| Adobe Standard | 0.32 (0.05 to 0.59) | 14 of 20 | 0.41 (−0.04 to 0.85) | 5 of 6 |

With all photos together, we cannot tell OpenHNCS and ThomasHMD's profile apart.

### Photographer by photographer

| Photographer | Camera | Shoots | Photos | OpenHNCS | ThomasHMD | baoraven | fishvivfish |
|---|---|---|---|---|---|---|---|
| Thomas Hammoudi | X2D II | 13 | 42 | 1.14 | 0.97 | 1.27 | 1.74 |
| songjiun10-collab | X2D II, own tone curve | 3 | 9 | 2.31 | 2.53 | 2.66 | 2.61 |
| Artist with Cameras | X2D 100C | 1 | 1 | 0.53 | 0.76 | 0.98 | 1.95 |
| Daria Koso | X2D 100C | 1 | 8 | 0.57 | 0.78 | 1.44 | 2.59 |
| Luis de Sandoval | X2D 100C | 1 | 1 | 0.48 | 0.81 | 1.15 | 2.03 |
| psalm19pix | X2D 100C, the Milky Way | 1 | 2 | 0.27 | 0.33 | 0.30 | 0.30 |

There is a second look, OpenHNCS X1D, for the colours of the older cameras. OpenHNCS X1D averages 1.39 over 7 shoots by three photographers. baoraven's profile averages 1.66 there, the tone curve
alone 1.68, Adobe Standard 2.34, and fishvivfish's look 2.60. Three photographers are too few to call a winner. ThomasHMD's profile doesn't support these cameras.

### The project we started from

OpenHNCS grew out of [songjiun10-collab/Hncs](https://github.com/songjiun10-collab/Hncs). That project only works with raw files, so we can't score it on the photos that we only have as measurements.
There are 14 shoots with raw files, and we have complete scores for 12 of them. On the same 12 shoots, by five photographers, this is the result:

| | All 12 | The 6 with today's cameras | The 6 with the X1D | All 12, exposure matched only |
|---|---|---|---|---|
| **OpenHNCS, this project** | **1.41** | 1.37 | 1.45 | 2.47 |
| The original repo | 4.66 | 3.92 | 5.40 | 5.32 |

OpenHNCS is closer on all 12, and three of them are photos by the author of the original. We measured the original only once, with an earlier version of our test that picked slightly different spots.

## Which colours are off?

These are the same 20 shoots with today's cameras, sorted by the colour that Hasselblad gave each spot. In this table every spot counts the same.

| Colours like | OpenHNCS | ThomasHMD | baoraven | fishvivfish | Adobe Standard | How OpenHNCS differs from Hasselblad | Shoots | Photographers |
|---|---|---|---|---|---|---|---|---|
| Greys | 0.9 | 1.0 | 1.1 | 1.6 | 1.1 | hardly | 19 | 6 |
| Skin, also sand and wood | 1.5 | 1.6 | 1.9 | 2.7 | 2.1 | hardly | 17 | 5 |
| Blue sky | 2.1 | 2.1 | 2.2 | 3.6 | 2.3 | lighter, a little paler | 10 | 5 |
| Leaves and grass | 1.7 | 1.6 | 1.9 | 2.8 | 2.1 | paler | 9 | 4 |
| Very saturated colours | 1.7 | 1.3 | 3.0 | 3.8 | 2.5 | a little richer | 8 | 3 |
| Highlights | 1.7 | 1.7 | 2.1 | 3.2 | 2.3 | lighter | 15 | 5 |
| Shadows | 1.0 | 0.9 | 1.2 | 1.4 | 1.4 | a little paler | 17 | 6 |

OpenHNCS has the most to improve in blue skies, greens and very saturated colours, and ThomasHMD's profile is closer in the last two. Some rows are based on only three or four photographers, so please take those as hints.

## Noise

Photos taken in low light are noisy, and a good raw developer removes the noise without removing the details. The command line version of OpenHNCS does this itself. Lightroom removes the noise by itself.

For the first test we took 13 clean test photos, one per shoot, and added the noise of a higher ISO. Then we measured how far the result is from the clean original. Lost details count as errors too, so just blurring the photo doesn't help.

| At full size | ISO 1600 | ISO 6400 | ISO 12800 | ISO 6400, small, as on a website |
|---|---|---|---|---|
| Noise left in | 4.65 | 8.99 | 12.16 | 4.62 |
| OpenHNCS 1.5.0 | 2.41 | 4.17 | 6.10 | 2.65 |
| **OpenHNCS now** | **1.77** | **2.28** | **3.19** | **1.51** |
| A plain blur, as strong as OpenHNCS in smooth areas | 3.17 | 3.49 | 4.31 | 2.70 |

Version 1.6 was at 2.33 for ISO 6400. The newer filter in 1.7 mostly keeps more faint texture, which hardly shows in an average over the whole photo. [How we made it](how-we-made-it.md#why-is-it-adding-noise) tells you more about that.

A photo without noise comes out unchanged: 0.00. Version 1.5.0 changed it by 1.01.

The second test uses real noise. Only three of our test photos have a high ISO and also contain a large enough picture by Hasselblad. This is how much noise is left in them:

| | Grain: Hasselblad | OpenHNCS now | OpenHNCS 1.5.0 | Colour noise: Hasselblad | OpenHNCS now | OpenHNCS 1.5.0 |
|---|---|---|---|---|---|---|
| X2D II, ISO 3200 | 0.17 | 0.20 | 0.64 | 0.08 | 0.40 | 1.46 |
| Milky Way, ISO 800 | 0.23 | 0.16 | 0.31 | 0.57 | 0.20 | 0.49 |
| Milky Way, ISO 1600 | 0.35 | 0.19 | 0.50 | 0.83 | 0.18 | 0.76 |

OpenHNCS is now about as clean as Hasselblad, sometimes a little less and sometimes a little more, and edges keep at least 95% of the contrast they have in Hasselblad's picture. Please keep in mind that these are only three photos from two shoots,
that we assumed the same added noise for every camera, and that we had already measured these photos twice before, with earlier filters.

## From Hasselblad to Sony

All the numbers above are for raw files from a Hasselblad, but yours will come from a Sony. OpenHNCS first removes the differences between the two cameras, using Adobe's measurements of each. We'd like to know how much gets lost
in that step, but we haven't found a scene that was photographed with both cameras, so we had to calculate it.

For the Hasselblad, we used a real X2D II photo of a ColorChecker, which is a chart with 24 painted patches. For the Sony, we calculated what the A7R III would have recorded, using
the [measured sensitivity](science.md#why-two-cameras-see-different-colours) of its sensor. Then we developed both with OpenHNCS and compared the 18 coloured patches.

| | Best guess | Lowest and highest of all 96 guesses |
|---|---|---|
| **Sony and Hasselblad, both with OpenHNCS** | 1.4 | 1.2 to 5.6 |
| Sony with OpenHNCS, and Hasselblad's own picture | 1.4 | 1.2 to 5.6 |
| Hasselblad with OpenHNCS, and Hasselblad's own picture | 0.4 | |

The last two rows look better than they should, because the look had learned from this very photo.

The range is more important here than the best guess. We don't know which lamp lit the chart, and that matters most: with the best guess for everything else, the lamp alone moves the first row
from 1.2 to 3.0. The highest numbers come from using one exposure for the whole chart. The coloured patches in the real photo are also brighter than the calculation expects, and we can't explain that yet.

So changing the camera probably adds about as much error as the look itself, and possibly a lot more. In the best guess, light skin, sky and leaves come out within 1.2 of Hasselblad's picture, while
purple is off by more than 3. But paint isn't skin or leaves, so we need a real pair of photos to settle this.

We also did a rough second check. Adobe's "Camera Standard" profile imitates Sony's own colour, and when we applied it with our code, it matched the JPEGs inside 26 A7R III raw files to 2.3. Adobe's imitation isn't exact either,
so the [comparison with Lightroom itself](#does-lightroom-show-the-same-colours) tells you more.

## How we tested the other projects

| Made by | What it is | The version we tested | Licence |
|---|---|---|---|
| [ThomasHMD](https://github.com/ThomasHMD/hncs-lightroom-profile) | a Lightroom profile for the X2D II, measured against Phocus. The author offers the same profile for the X2D 100C, without having tested it | `f3e9f7f`, 1 December 2026 | MIT |
| [baoraven](https://github.com/baoraven/LUT_EXPLORE_A7C2) | a Lightroom profile for the Sony A7C II. Its colours were read from the software of a phone with Hasselblad colour | `9b24f4c`, 25 November 2026 | MIT for the scripts; the profile is for personal study only |
| [fishvivfish](https://github.com/fishvivfish/HNCS-Lightroom) | Lightroom looks for the Sony A7R V and A7C II, and one for daylight that fits every camera. We tested that one. Its colours come from an analysis of Phocus, Hasselblad's own software | `38fbbfc`, 26 August 2026 | Apache 2.0 |
| [songjiun10-collab](https://github.com/songjiun10-collab/Hncs) | the original repo, which this project grew from | `513567c`, 7 November 2026 | MIT |

All of them got the same photos, the same spots, and the same freedom to match the exposure.

baoraven's profile is made for a Sony, so we took its colour table and tone curve and put them on top of Adobe's calibration of the Hasselblads. That tells you how close its colours are to these cameras, but not how good it is on a Sony.
We applied every profile with our own code, which [matches Lightroom](#does-lightroom-show-the-same-colours) except in very bright skies. ThomasHMD fine-tuned their profile for Lightroom's own engine,
so it may do a little better there than here. baoraven's file leaves the black point to Lightroom. We didn't darken anything, which is the kinder choice.

fishvivfish's look is made for light of 5550 K, and it is applied after Adobe Standard. Its documentation doesn't say where Adobe's tone curve goes, and there is also an optional film curve.
We tried the possible readings on training photos and used the one that was best for it. Here, too, the result shows how close the colours are to these cameras, and not how good the look is on a Sony A7R V or A7C II.

To check our own work, we had an AI agent write the same calculation again from Adobe's published code, before it looked at ours. It found no error that would change a score.

Some other people are working on the same idea, but we couldn't compare their projects fairly, because they start from another app, another camera or video:
[C1_HNCS](https://github.com/swalke16/C1_HNCS) for Capture One,
[V-Log-Alchemy](https://github.com/shenmintao/V-Log-Alchemy) for Panasonic video,
[LUT-Replica-Lab](https://github.com/TIMESTICKING/LUT-Replica-Lab) for Nikon JPEGs, and
[FujiRaw-3FR](https://github.com/HippsZhou/FujiRaw-3FR) and [hblad2dng](https://github.com/natemartinsf/hblad2dng), which convert raw files.

## What the average leaves out

Before scoring, every project may match the exposure, white balance and lens shading of the photo. Most of that depends on the camera, the lens and the moment, but one part is a choice we made. Phocus gives X2D II photos
a slightly warm tint, and the X2D 100C and CFV 100C add a slightly blue one. OpenHNCS leaves these tints out and keeps greys grey. The second column only matches exposure, so there the tints do count.

Brightness is matched in both columns, so neither of them tells you whether OpenHNCS is as bright as Hasselblad.

A mistake in one kind of colour hardly changes an average, which is why there is also [a table by colour](#which-colours-are-off). And the average gives rare colours more weight than the area they cover.
If every spot counts the same, OpenHNCS is at 1.12 instead of 1.18.

## Does a lower number still matter?

Not much, we think. Hasselblad itself makes two official versions of a photo: the JPEG from the camera, and the one from Phocus, its own software. For eight of our test photos we have both, measured
by [Thomas Hammoudi](https://github.com/ThomasHMD/hncs-lightroom-profile/tree/main/data) and published under CC BY 4.0, and even those two are 1.5 apart:

| On these 8 photos | Difference from Phocus | Difference from the camera's JPEG |
|---|---|---|
| The camera's JPEG | 1.53 | |
| OpenHNCS X2D II | 2.09 | 2.30 |
| Lightroom profile by ThomasHMD | 1.95 | 2.35 |
| Sony A7C II profile by baoraven | 2.18 | 2.64 |
| Lightroom look by fishvivfish | 2.77 | 2.85 |

If only exposure is matched, the camera's JPEG is 1.63 from Phocus and OpenHNCS 3.79. The rest is the tint, and the dark corners that Hasselblad corrects for each lens.

## Can you trust these numbers?

We think so, within limits. [The science page](science.md#training-photos-and-test-photos) explains how we divided the photos and how you can repeat all of this. These are the weak points we know about:

- We had seen these photos before. All of them had been scored with earlier versions of OpenHNCS, and 16 of the 42 that ThomasHMD set aside once helped us check ideas. For version 1.6.0, we made every choice on training photos,
  [published](https://github.com/CLRT19/open-hncs/tree/benchmark-1.6-frozen) the look, the rules and the list of photos, and then ran the test once.
- There are few photographers. Shoots by one person are alike, so our intervals count people and not shoots. With so few people, they can still be a little too narrow.
- There are no ordinary X2D II photos by a neutral photographer in the test. That's the camera most people will ask about, so it's the gap we'd most like to close.
- Three shoots have a tone curve of their own ([see below](#when-the-x2d-ii-adapts)), and one, of the Milky Way, is nearly black, which is easy for every project.
- There is no CFV 100C in the test. All our photos from that camera are by one person, and we needed them for training.
- Only Thomas Hammoudi's photos are compared with Phocus. All the others are compared with the picture inside the raw file.
- Older versions of this page had other numbers. Up to 1.5.0, the test held 111 of Hammoudi's photos, and most of them had taught ThomasHMD's profile. It scored 0.82 there, and OpenHNCS 1.03. We no longer test on photos that have taught any of the projects.

## When the X2D II adapts

In four of our seven X2D II shoots with raw files, the camera seems to have picked a separate tone curve for each photo. Those files carry extra values
in the camera's private notes, and their pictures only match if each one gets its own curve. Hasselblad doesn't document this, so it is our own reading of the files. A fixed look can't follow it, in Lightroom or anywhere else.
OpenHNCS copies the normal rendering from the other files, and doesn't learn from these photos.

They do count in the test, though. On its three shoots of this kind, the average difference is 2.31.

## What we don't know yet

- We don't know how a Sony and a Hasselblad compare on the same scene. This is the most useful thing anyone could add, and [here is how](contribute.md).
- We don't know how well OpenHNCS does on faces. The table above counts skin-like colours, which isn't the same thing.
- Hasselblad adapts to the light source, and we use one look for all light. We don't know how much that matters.
- Nobody has compared the pictures without knowing which is which, so we don't know what people would say.

## Does Lightroom show the same colours?

Yes, except in very bright skies. We measured this with an earlier version of the look. The current one works the same way, but we haven't compared it with Lightroom yet. We exported two photos from a Sony A7R III from Lightroom 10.1 with
OpenHNCS X2D II and no other changes, and compared them with our own command line version of the same raw files.

For a flower in daylight, the difference is 0.3 on average, and no part of the photo differs by more than 2. The camera's own JPEG, for comparison, differs from ours by 2.3. For a sunrise it is 1.2 on average. Most of that photo matches closely,
but the brightest orange clouds don't. Lightroom rescues colours that are brighter than white and keeps them soft, while our version cuts them off, which turns them yellow.

We tried the softer way too, but kept ours, because it was closer to Hasselblad's own pictures wherever those have very bright spots. Nearly all of those spots are white skies and windows, though, and we have
almost no Hasselblad sunsets to compare with. For a sunset, it's worth trying both and keeping the one you like better.
