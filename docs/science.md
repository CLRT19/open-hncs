# The science

This page explains how OpenHNCS works and how we measured it, for anyone who is curious. You don't need any of it to use OpenHNCS. For that, [the guide](guide.md) is enough.

## What we are trying to copy

Hasselblad calls its way of handling colour the Hasselblad Natural Colour Solution. Its engineers [decided to build it in 2004](https://www.hasselblad.com/learn/hasselblad-natural-colour-solution/),
because they didn't want photographers to have to choose a different colour profile for every kind of subject. Hasselblad says it has three parts: a look-up table, a film curve, and
some processing that adapts to the light. It hasn't published how these work in detail, and we haven't taken its software apart to find out.

We can still learn a lot from the outside, because a Hasselblad raw file contains two things. One is what the sensor recorded, and the other is a finished picture that the camera or Hasselblad's software
made from it. If you compare the two for enough photos, you can work out how one turns into the other. That is the basic idea behind OpenHNCS.

## Why two cameras see different colours

There is one complication. What we learn this way is how Hasselblad treats the data from its own sensor, and your camera has a different one.

A pixel adds up all the light that reaches it, but it is more sensitive to some wavelengths than to others:

```
red = sum over all wavelengths:
  light × surface × sensitivity
```

Green and blue pixels work the same way, each with their own sensitivity. This is what the three look like for the Sony A7R III:

![The sensitivity of the blue, green and red pixels of the Sony A7R III to each wavelength](images/science-sensor.svg)

Our eyes have three such curves too, but with different shapes. The dashed lines show how close you can get to them by mixing the curves of the sensor:

![The three curves of the human eye, and the closest a mix of the sensor's curves can get to them](images/science-eye.svg)

If the match were perfect, three numbers for each camera colour would be enough to turn what the camera records into what you see. This is known as the
[Luther condition](https://www.mdpi.com/1424-8220/20/15/4275), and [no camera meets it exactly](https://www.gujinwei.org/research/camspec/camspec.pdf). The A7R III gets fairly close, with 0.93 on
a scale from 0 to 1 (the Vora value).

The part that is missing causes an odd effect called metamerism. Two fabrics that look the same to you can look different to a camera, or the other way around, and the same thing happens between two cameras.
So no calibration could make every Sony photo identical to a Hasselblad photo of the same scene. The best anyone can do is to get most surfaces right in most kinds of light.

## Step 1: remove the camera's own colour

Adobe has measured nearly every camera under two lights, warm lamplight and daylight, and the results come with its software. For each photo we mix the two, depending on the white balance:

```
warm share = (1/T − 1/6500)
           / (1/2850 − 1/6500)

neutral = matrix × white balance
        × camera colour
```

Here, T is the colour temperature of the light in kelvin.

A matrix can't correct everything, so Adobe also provides a small table of extra corrections, which we apply next. The result is stored in ProPhoto RGB, a very wide colour space. Nothing has been done
to make the photo look nice yet, but photos from the two cameras are now almost comparable. The small difference that remains is the one described above.

All of this follows the published [DNG standard](https://helpx.adobe.com/camera-raw/using/digital-negative.html), so that Lightroom and our own program give the same colours.

## Step 2: add the Hasselblad look

The look consists of a table and a curve, because those are the two things a Lightroom profile can store.

The table covers 72 hues × 16 saturations × 16 levels of brightness. Each of its 18,432 entries says how far to turn the hue, and how much to change the saturation and the brightness. Colours in between
are blended from the eight nearest entries. The changes are smaller than you might expect: among the colours that a screen can show, nine out of ten entries of OpenHNCS X2D II turn the hue
by −5.4 to +4.7 degrees, and change saturation by a factor of 0.84 to 1.18. Greys stay grey, because they have no saturation to change.

![A colour wheel, with lines that show where the table of OpenHNCS X2D II moves each colour](images/science-table.svg)

The curve sets the contrast.

![The tone curves of OpenHNCS X2D II and OpenHNCS X1D](images/science-curve.svg)

You could apply the curve to red, green and blue separately, but then colours shift. Oranges, for example, turn yellow as they get brighter. We use the method from
Adobe's [sample code](https://android.googlesource.com/platform/external/dng_sdk/+/refs/heads/main/source/dng_reference.cpp) instead. Only the largest and the smallest of the three values go through the curve,
and the one in the middle keeps its relative place between them:

```
place = (middle − smallest)
      / (largest − smallest)

largest  → curve(largest)
smallest → curve(smallest)
middle   → same place in between
```

In terms of the DNG standard, this doesn't change the hue at all. You may still see a slight shift, because no simple formula describes hue quite the way people see it.

As an example, here is the green of a leaf after step 1, with its brightness already set:

| | Red | Green | Blue |
|---|---|---|---|
| Neutral colour, in ProPhoto RGB | 0.0600 | 0.0900 | 0.0300 |
| After the table: hue 90° → 95°, saturation 0.67 → 0.61 | 0.0565 | 0.0874 | 0.0338 |
| After the curve | 0.0599 | 0.1056 | 0.0263 |
| **For your screen, in sRGB** | **54** | **96** | **31** |
| Without the table it would be | 62 | 97 | 22 |

With the table, the leaf ends up a little calmer and less yellow than without it. The whole look is made of small changes like this one.

## Noise

Light reaches the sensor as single photons, and they arrive a little irregularly, like raindrops on a roof. When there are only a few of them you start to notice, which is why photos taken in low light look grainy.
Developing the photo makes this more visible. Adding contrast also makes the grain stronger, and correcting the camera's colours means subtracting one noisy channel from another.

If you use Lightroom, it takes care of the noise. If you use the command line version, OpenHNCS cleans up the raw photo before it adds the look:

1. It uses the quietest small squares of the photo to find out how strong the noise is. If there is hardly any, it leaves the photo alone.
2. It splits the photo into five levels of detail, from single pixels to patches that are 16 pixels wide. Grain is mostly in the finest level, and blotches of colour are in the coarser ones.
3. On each level it keeps the differences that are clearly larger than the noise, because those are most likely real details, and reduces the rest. On the finest level it also looks at directions, in small windows that overlap.
   A hair or a thread is strong in one direction, while grain is about the same in all of them, so even a line that is fainter than the grain can stay. A little of the finest grain is always left, since skin and skies look like plastic without it.
4. Brightness is much less noisy than colour. Where the two change together, the colour follows the edge in the brightness, so that it doesn't bleed across it.

<p align="center">
  <img src="images/noise-holly-camera.jpg" width="32%" alt="Holly berries at full size, the camera's JPEG: a little grain">
  <img src="images/noise-holly-before.jpg" width="32%" alt="Holly berries at full size, OpenHNCS 1.5.0: coloured grain everywhere">
  <img src="images/noise-holly-now.jpg" width="32%" alt="Holly berries at full size, OpenHNCS 1.7.0: smooth, with the edges intact">
</p>
<p align="center"><sub>First the camera's JPEG, then OpenHNCS 1.5.0 and OpenHNCS 1.7.0. This is a small part of a photo taken at ISO 3200, shown at full size.</sub></p>

You can find the measurements [on the accuracy page](accuracy.md#noise), and the story of how we got there [in How we made it](how-we-made-it.md#why-is-it-adding-noise).

## How we measured the look

First we pair each raw file with Hasselblad's picture of it. We shrink both to 1,080 pixels, line them up, and average blocks of 6 × 6 pixels. We only use blocks where the colour is even, because at an edge
the slightest misalignment looks like a wrong colour. We also leave out the corners, and everything at the limit of what the sensor or the picture can hold.

Some differences between the two have nothing to do with the look. One may be a little brighter or have a slightly different white balance, or Hasselblad may have corrected the dark corners of a lens. To deal with
that, each photo gets five numbers of its own that absorb these differences. Otherwise they would end up in the look.

Then we fit the look. During this step it has four parts: it mixes red, green and blue, applies a small table and a curve, and then mixes the colours once more. A program adjusts all four together in small steps,
and tries to make this sum as small as possible:

```
  average colour difference
+ penalty for being uneven
+ penalty for doing too much
+ penalty for two different looks
```

Every photographer has the same weight, and so does each of their shoots. Without that, the look would mostly follow whoever shared the most photos. The last penalty keeps our two looks similar,
so that each one can lean on the other where it has little data of its own.

Without the penalties, the table could simply memorise the photos, including their noise. They make it
prefer [smooth changes](https://www.cs.jhu.edu/~raman/Publications_files/Lattice.Regression.TIP.2012.pdf), and leave colours alone where there isn't much evidence for a change. The code is
in [`fit.py`](../calibration/fit.py). It takes about 350 steps with [Adam](https://arxiv.org/abs/1412.6980) in PyTorch, which is done in a few minutes.

When the fit is finished, we combine the four parts into the large table and the curve described above, so that they fit into a Lightroom profile. On photos, this scores the same. At this point we also make colours that are too bright
for a screen a little paler. If they were simply cut off, a blue lamp could get darker when its light gets stronger.

To find out whether an idea really helps, we leave out one photographer, fit the look again, and score it on that person's photos. We repeat this for every photographer, and only keep the idea if it helps there.

## How we score it

We use CIEDE2000, the [international standard](https://cie.co.at/publications/colorimetry-part-6-ciede2000-colour-difference-formula-1) for small colour differences. To give you a feeling for the numbers:
in [a study with 175 people](https://repo.lib.semmelweis.hu/handle/123456789/4362?show=full), half of them could see a difference of 0.8 between two dental ceramics side by side. In photographs,
people [notice less](https://www.cambridge.org/core/journals/visual-neuroscience/article/visual-sensitivity-to-color-errors-in-images-of-natural-scenes/D5109E53ECB9C49C90C45B7C5CD92513).

Ten photos from one afternoon tell you nearly the same thing ten times, so each shoot counts once, no matter how many photos it has. We work out the uncertainty from how much
the photographers differ from each other. This [gives wider but more realistic intervals](https://arxiv.org/abs/2205.03285).

We also check how easily a result could be luck. If OpenHNCS and another project were equally good, each photographer's result could just as well have gone the other way. So we go
through [every combination of that](https://www.econometricsociety.org/publications/econometrica/2017/05/01/randomization-tests-under-approximate-symmetry-assumption) and count how often the lead is at least as large
as the one we found. With five photographers there are only 32 combinations, so even if OpenHNCS wins for all five, that number is 2 in 32, or about 0.06. More photos by the same people wouldn't change this,
which is why we keep asking for more photographers.

## Training photos and test photos

| | Photos | Shoots | Sources | Used for |
|---|---|---|---|---|
| Training | 195 | 52 | 7 | teaching the look and trying ideas |
| Test | 73 | 27 | 8 | the published scores, and nothing else |

Once you use a test to choose between ideas, [it is no longer a real test](https://arxiv.org/abs/1506.02629). So we never try ideas on the test photos, and the test program refuses to run if the look has learned from any of them.
All the photos are listed in [`samples.csv`](../calibration/samples.csv), and the rules are at the top of [`benchmark.py`](../calibration/benchmark.py). For version 1.6.0, we published the look, the photos and
the rules [before we ran the test](https://github.com/CLRT19/open-hncs/tree/benchmark-1.6-frozen).

If a photo has taught any of the projects we compare, it counts as a training photo for us too. Thomas Hammoudi shared measurements of 170 photos, and 128 of them taught Hammoudi's own profile, which we
call ThomasHMD in the results. Those 128 now teach OpenHNCS as well, and the 42 that were set aside are in our test. That treats both projects the same way, but it also makes the test easy for both of them,
because 39 of the 42 come from the same shoots as photos they learned from. For that reason we always show the result for these 42 separately.

The result that matters most is the one on the other 31 test photos. They come from seven people and archives. None of their photos taught OpenHNCS or, as far as we know, any other project here.

You should also know that we divided the photos differently before version 1.6.0. Back then, 85 of today's training photos were in the test, and 16 of the 42 had helped us check ideas. We had also seen earlier results
for most of today's test photos. New photos by new people would make a better test, and [you can help us with that](contribute.md).

If you want to try something similar yourself, these are the things that nearly caught us out:

- Of the 13 "official" sample JPEGs we looked at, 9 had been made with Photoshop or Lightroom, so they show Adobe's colours. We use the picture inside each raw file instead.
- Ten raw files contained creative edits, such as added contrast or vibrance. Our program detects them and skips those files.
- The X2D II has two ways of making a picture, and often seems to [pick a tone curve for a single photo](accuracy.md#when-the-x2d-ii-adapts). An earlier version of OpenHNCS mixed the two, and was further off on X2D photos.
- The X1D and the newer cameras render colours differently, and one look for all of them doesn't fit either group well. That is why there are two. The X2D 100C, the CFV 100C and the X2D II share one.

## What we are not sure about

- We have calculated the step from Sony to Hasselblad, but we haven't been able to test it with real photos. We worked out what the A7R III would record of a colour chart, and compared that with a real Hasselblad photo of the chart.
  [The result](accuracy.md#from-hasselblad-to-sony) depends a lot on the lamp, which we don't know. A real pair of photos would tell us much more. [Do you have one?](contribute.md)
- Hasselblad adapts its colours to the light source, and we use one look for all light.
- An average can hide a large error in one kind of colour. The accuracy page therefore also shows the worst spots and [a table by colour](accuracy.md#which-colours-are-off).
- Nobody has compared the pictures without knowing which is which, so we can't tell you how people would judge them.

## Measure it yourself

You need [uv](https://docs.astral.sh/uv/getting-started/installation/), Lightroom or the Adobe DNG Converter, and about 20 GB of disk space.

Start by downloading the files marked `manual` in [`samples.csv`](../calibration/samples.csv) with a browser. The `body` column tells you which
folder each one belongs in: `data/x1d/`, `data/x2d/`, `data/x2d100c/` or `data/cfv100c/`. Please save them under the names in the `file` column,
because the program uses those to keep files from the same shoot together. If you want to add your own Hasselblad raw files, give each one a row in that list.

To check our numbers, with the look exactly as people download it:

```bash
git clone https://github.com/CLRT19/open-hncs && cd open-hncs

# Download the rest, and pair raws with renderings
uv run --extra calibration python -m calibration.prepare --fetch
# The test: the scores on the accuracy page
uv run --extra calibration python -m calibration.benchmark --again
# A closer look: yardsticks, worst spots, colours
uv run --extra calibration python -m calibration.details
# The calculation for the Sony
uv run --extra calibration python -m calibration.sony
# The noise
uv run --extra calibration python -m calibration.noise --again
```

To make a look of your own, which replaces the one in your copy:

```bash
# Measure the looks again
uv run --extra calibration python -m calibration.fit
# Try an idea: scores on photographers that the look has not seen
uv run --extra calibration python -m calibration.evaluate
# Match brightness to your own photos
uv run --extra calibration python -m calibration.exposure "*.ARW"
```

### Compare two cameras

If you have photographed one scene with a Sony and a Hasselblad, this command develops both with OpenHNCS and compares each one with Hasselblad's own picture.
The gap between the two scores is what the change of camera costs:

```bash
uv run --extra calibration python -m calibration.same_scene sony.ARW hasselblad.3FR
```

## Sources and thanks

- The sensitivity of the A7R III was measured with Weta Digital's "lightsaber" system and is published in [rawtoaces-data](https://github.com/AcademySoftwareFoundation/rawtoaces-data) (Apache 2.0).
- Thomas Hammoudi published [measurements of 170 of their own photos](https://github.com/ThomasHMD/hncs-lightroom-profile/tree/main/data) (CC BY 4.0). They make up most of what taught the look, and most of the test.
- Konrad Michels wrote about [what a Lightroom profile can and can't copy from Phocus](https://blog.tonalphoto.com/lightroom-camera-profile-phocus-color/), a careful look at the same question.
- The colours of the ColorChecker come from [BabelColor](https://babelcolor.com/colorchecker-2.htm) and [X-Rite](https://www.xrite.com/service-support/new_color_specifications_for_colorchecker_sg_and_classic_charts), by way of the [colour](https://github.com/colour-science/colour) package.
- Our formula for CIEDE2000 follows [Sharma, Wu and Dalal, 2005](https://hajim.rochester.edu/ece/sites/gsharma/papers/CIEDE2000CRNAFeb05.pdf).
- OpenHNCS grew out of [songjiun10-collab/Hncs](https://github.com/songjiun10-collab/Hncs).
