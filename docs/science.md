# The science

This page is for the curious. It explains how HNCS was made, with the maths, the evidence, and the weak spots.
If you only want to use it, you need none of this. [The guide](guide.md) is all you need.

## What are we copying?

Hasselblad calls its colour the Hasselblad Natural Colour Solution. Its engineers [decided to build it in 2004](https://www.hasselblad.com/learn/hasselblad-natural-colour-solution/),
so that photographers would no longer have to choose a different colour profile for every kind of subject. Hasselblad describes three parts: a look-up table, a film curve, and processing that adapts to
the light. How they work inside is not public, and we have not taken Hasselblad's software apart.

We don't need to. A Hasselblad raw file contains two things:

- **the question:** what the sensor recorded, and
- **the answer:** a finished picture, made by the camera or by Hasselblad's software.

With enough pairs of question and answer, you can work out the rule between them. That is all HNCS does.

## Two cameras, two sets of eyes

There is a catch. The rule we learn belongs to Hasselblad's sensor, and your camera has another one.

A sensor pixel adds up all the light that reaches it, weighted by how sensitive it is to each wavelength:

```
red = sum over all wavelengths:
  light × surface × sensitivity
```

Green and blue work the same way, each with a sensitivity of its own. These are the three of the Sony A7R III:

![The sensitivity of the blue, green and red pixels of the Sony A7R III to each wavelength](images/science-sensor.svg)

Your eye has three curves too, but other ones. The dashed lines are the closest that any mix of the sensor's curves can get to them:

![The three curves of the human eye, and the closest a mix of the sensor's curves can get to them](images/science-eye.svg)

If the sensor's curves were an exact mix of the eye's curves, three numbers per camera colour would be enough to turn what it records into what you see. This is called the
[Luther condition](https://www.mdpi.com/1424-8220/20/15/4275), and [no camera meets it exactly](https://www.gujinwei.org/research/camspec/camspec.pdf). The A7R III comes close: 0.93 on a scale
where 1 is perfect and 0 is hopeless (the Vora value).

That small gap has a strange effect. Two fabrics can look the same to you and different to the camera, or the other way around. This is called **metamerism**. Two cameras also disagree with each other in the same way.
**So no calibration can make every Sony photo equal to the Hasselblad photo of the same scene.** It can only make them agree for most surfaces, in most light.

## Step 1: remove the camera

Adobe has measured nearly every camera under two lights, warm lamplight and daylight, and ships the result with its software. For each photo we blend the two, depending on its white balance:

```
warm share = (1/T − 1/6500)
           / (1/2850 − 1/6500)

neutral = matrix × white balance
        × camera colour
```

T is the colour temperature of the light in kelvin.

Then comes a small table of corrections, also Adobe's, for what a matrix cannot do. The result is in a very wide colour space, ProPhoto RGB, with no taste added. Photos from both cameras now
speak nearly the same language. Nearly, because of the gap above.

This is the published [DNG standard](https://helpx.adobe.com/camera-raw/using/digital-negative.html). We follow it to the letter, so that Lightroom and our own program give the same colours.

## Step 2: add the look

The look has two parts, the same two that a Lightroom profile can hold.

**A table.** It lists 72 hues × 16 saturations × 16 levels of brightness. Each of the 18,432 entries says how far to turn the hue, and by how much to multiply saturation and brightness.
Colours in between are blended from the nearest eight. Among the colours that a screen can show, nine of ten entries of HNCS X2D II turn the hue by −5.4 to +4.7 degrees, and change
saturation by a factor of 0.84 to 1.18.
Greys have no saturation to change, so they stay grey.

![A colour wheel, with lines that show where the table of HNCS X2D II moves each colour](images/science-table.svg)

**A curve.** It sets contrast.

![The tone curves of HNCS X2D II and HNCS X1D](images/science-curve.svg)

The simple way is to apply it to red, green and blue separately, but this shifts colours: oranges turn yellow as they get brighter.
Adobe's [sample code](https://android.googlesource.com/platform/external/dng_sdk/+/refs/heads/main/source/dng_reference.cpp) has a better way, and we use it. Only the largest and the smallest of the three go through the curve. The one in the middle keeps its relative place between them:

```
place = (middle − smallest)
      / (largest − smallest)

largest  → curve(largest)
smallest → curve(smallest)
middle   → same place in between
```

This keeps the hue exactly, in the sense of the DNG standard. To the eye it still moves a little, because no simple formula describes hue the way people see it.

**Follow one colour.** Take the green of a leaf, after step 1 and with its brightness set:

| | Red | Green | Blue |
|---|---|---|---|
| Neutral colour, in ProPhoto RGB | 0.0600 | 0.0900 | 0.0300 |
| After the table: hue 90° → 95°, saturation 0.67 → 0.61 | 0.0565 | 0.0874 | 0.0338 |
| After the curve | 0.0599 | 0.1056 | 0.0263 |
| **For your screen, in sRGB** | **54** | **96** | **31** |
| Without the table it would be | 62 | 97 | 22 |

The table makes the leaf a little calmer and less yellow. That is the whole trick: many small moves like this one, for all colours at once.

## Noise

Light arrives as single photons, a little irregularly, like raindrops on a roof. The fewer there are, the more uneven the picture. That is why photos taken in little light are grainy.
Adding the look makes it worse: contrast makes grain stronger, and removing the camera's own colour means subtracting one noisy channel from another.

So the command line version cleans the raw photo first. In Lightroom, Lightroom does this.

1. **Measure.** The quietest small squares of the photo show how strong its noise is. If there is next to none, the photo is not touched.
2. **Split the photo into five sizes,** from single pixels to patches 16 pixels wide. Grain lives in the smallest, colour blotches in the larger ones.
3. **Keep what stands out.** At every size, a difference that is clearly larger than the noise is a detail and stays. The rest is made smaller. A quarter of the finest grain always stays, because skin and sky look like plastic without it.
4. **Let brightness guide colour.** The brightness of a photo is much cleaner than its colour. Where the two change together, the colour follows the edge in the brightness, so it doesn't run over it.

<p align="center">
  <img src="images/noise-holly-camera.jpg" width="32%" alt="Holly berries at full size, the camera's JPEG: a little grain">
  <img src="images/noise-holly-before.jpg" width="32%" alt="Holly berries at full size, HNCS 1.5.0: coloured grain everywhere">
  <img src="images/noise-holly-now.jpg" width="32%" alt="Holly berries at full size, HNCS 1.6.0: smooth, with the edges intact">
</p>
<p align="center"><sub>The camera's JPEG, HNCS 1.5.0, and HNCS 1.6.0. A small part of a photo at full size, taken at ISO 3200.</sub></p>

[The results](accuracy.md#noise) are on the accuracy page, and [the story behind it](how-we-made-it.md#why-is-it-adding-noise), with a neural network that lost, is in How we made it.

## How the look was measured

**1. Pair.** We shrink each raw and Hasselblad's picture of it to 1,080 pixels, align them, and average blocks of 6 × 6 pixels. We keep only flat blocks, because at an edge a tiny misalignment
looks like a wrong colour. The corners, and everything at the limit of the sensor or the picture, are left out.

**2. Give every photo some freedom.** Some differences say nothing about the look: how bright the photo was made, a slightly different white balance, dark corners that Hasselblad corrected.
Each photo gets five numbers of its own to absorb them. Without these, they would leak into the look.

**3. Fit.** While it learns, the look has four parts: it mixes red, green and blue, applies a small table and a curve, and mixes once more. All of them are adjusted together, step by step,
until the result is as close as possible to Hasselblad's pictures:

```
  average colour difference
+ penalty for being uneven
+ penalty for doing too much
+ penalty for two different looks
```

Every photographer counts the same, and so does every shoot of theirs. Otherwise the look would mostly learn from the one person who shared the most. The last penalty ties the two looks together,
so that each leans on the other where it has little data.

The penalties matter. Without them, a table could learn the photos by heart, noise included. They make it
prefer [smooth changes](https://www.cs.jhu.edu/~raman/Publications_files/Lattice.Regression.TIP.2012.pdf) and stay close to doing nothing where there is little evidence. The code is in [`fit.py`](../calibration/fit.py): about 350 steps
with [Adam](https://arxiv.org/abs/1412.6980), in PyTorch, in a few minutes.

**4. Turn it into one table.** The four parts are then worked out once for every entry of the large table above. On photos, this scores the same as the four parts, and it fits into a Lightroom profile.
Colours too bright for a screen are made a little paler here. If they were only cut off, a blue lamp would get darker when its light gets stronger.

**5. Check on people it has not seen.** We leave out one photographer, fit again, and score the photos of the person who was left out. This is repeated for every photographer. An idea stays only if it helps there.

## How we keep score

**The unit** is CIEDE2000, the [international standard](https://cie.co.at/publications/colorimetry-part-6-ciede2000-colour-difference-formula-1) for small colour differences. How small is small? In [a study with 175 people](https://repo.lib.semmelweis.hu/handle/123456789/4362?show=full),
half of them could see a difference of 0.8 between two dental ceramics side by side. In photographs, people [notice less](https://www.cambridge.org/core/journals/visual-neuroscience/article/visual-sensitivity-to-color-errors-in-images-of-natural-scenes/D5109E53ECB9C49C90C45B7C5CD92513).

**Shoots and people, not photos.** Ten photos of one afternoon are nearly the same experiment ten times. So a shoot counts once, and the uncertainty is worked out from how much
the photographers differ, which [gives wider and more honest intervals](https://arxiv.org/abs/2205.03285).

**Chance, counted exactly.** If HNCS were no better than another project, each photographer could just as well have come out the other way around. We try [every combination of flips](https://www.econometricsociety.org/publications/econometrica/2017/05/01/randomization-tests-under-approximate-symmetry-assumption)
and count how often the lead is at least as large as the real one. With five photographers there are 32 combinations, so even a clean sweep has a chance of 2 in 32, or 0.06. That is why we ask for more photographers and not for more photos.

## How we keep ourselves honest

| | Photos | Shoots | Sources | Used for |
|---|---|---|---|---|
| Training | 195 | 52 | 7 | teaching the look, and trying ideas |
| Test | 73 | 27 | 8 | the published scores, and nothing else |

A test that helps you choose [is no longer a test](https://arxiv.org/abs/1506.02629). So the test photos are never used to try an idea, and the program refuses to run if the look has learned from one of them.
The list is in [`samples.csv`](../calibration/samples.csv), and the rules stand at the top of [`benchmark.py`](../calibration/benchmark.py). For version 1.6.0, we published the look, the photos and the rules [before the test ran](https://github.com/CLRT19/HNCS/tree/benchmark-1.6-frozen).

**A photo that taught any project in the comparison is a training photo, for us too.** Thomas Hammoudi shared measurements of 170 photos. 128 of them taught Hammoudi's own profile, ThomasHMD, which we compare with.
So the same 128 now teach HNCS, and the 42 that were kept aside are in the test. That is fair between the two projects, but it is an easy test for both, because 39 of the 42 come from
the same shoots as photos that taught them. This is why these 42 are always shown apart.

**The other 31 test photos decide.** They come from seven people and archives whose photos taught neither HNCS nor, as far as we know, any other project here.

Two things a careful reader should know. Up to version 1.5.0, the division was different: 85 of the photos that teach the look today were in the test then, and 16 of the 42 helped us check ideas.
And we have seen earlier results on most of today's test photos. A test on new photos, by new people, would be better. [You can help with that](contribute.md).

These traps would have spoiled the look without anyone noticing:

- **Nine of 13 published "official" JPEGs were made in Photoshop or Lightroom.** They show Adobe's colour.
  We use the picture inside each raw file instead.
- **Ten raw files carry creative edits,** from added contrast to extra vibrance. They are detected and skipped.
- **The X2D II has two ways of rendering.** Often it seems to [pick a tone curve for a single photo](accuracy.md#when-the-x2d-ii-adapts). An earlier version of this look mixed the two, and was further off on X2D photos.
- **The X1D and the X2D generation render differently.** Mixing them gives a look that matches neither as well, so there are two.
  The X2D 100C, the CFV 100C and the X2D II share one.

## Where it is weak

- **The bridge from Sony to Hasselblad is calculated, not photographed.** We computed what the A7R III would record of a colour chart from its measured sensitivity, and compared it with a real Hasselblad photo
  of that chart. [The result](accuracy.md#from-hasselblad-to-sony) depends heavily on the lamp, which we don't know. One real pair of photos is worth more than all of this. [Do you have one?](contribute.md)
- **One look for all light.** Hasselblad adapts to the light source.
- **An average hides things.** That is why the accuracy page also shows the worst spots and [a table by colour](accuracy.md#which-colours-are-off).
- **Numbers are not eyes.** Nobody has compared the pictures without knowing which is which.

## Measure it yourself

You need [uv](https://docs.astral.sh/uv/getting-started/installation/), Lightroom or the Adobe DNG Converter, and about 20 GB of disk space.

First, download the files marked `manual` in [`samples.csv`](../calibration/samples.csv) with a browser. The `body` column says which
folder they belong in: `data/x1d/`, `data/x2d/`, `data/x2d100c/` or `data/cfv100c/`. Save each one under the name in the `file` column,
because that is how files from the same shoot are kept together. To use your own Hasselblad
raw files as well, give each one a row in that list.

**Check our numbers.** This uses the look exactly as people download it:

```bash
git clone https://github.com/CLRT19/HNCS && cd HNCS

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

**Make a look of your own.** This replaces the look in your copy:

```bash
# Measure the looks again
uv run --extra calibration python -m calibration.fit
# Try an idea: scores on photographers that the look has not seen
uv run --extra calibration python -m calibration.evaluate
# Match brightness to your own photos
uv run --extra calibration python -m calibration.exposure "*.ARW"
```

### Compare two cameras

If you have one scene from a Sony and a Hasselblad, this develops both with HNCS and compares each one with Hasselblad's own picture.
The gap between the two scores is what a change of camera costs:

```bash
uv run --extra calibration python -m calibration.same_scene sony.ARW hasselblad.3FR
```

## Standing on shoulders

- **The A7R III's sensitivity** was measured with Weta Digital's "lightsaber" system, and is published in [rawtoaces-data](https://github.com/AcademySoftwareFoundation/rawtoaces-data) (Apache 2.0).
- **Thomas Hammoudi** published [measurements of 170 of their own photos](https://github.com/ThomasHMD/hncs-lightroom-profile/tree/main/data) (CC BY 4.0). They are the larger part of what taught the look, and of the test.
- **Konrad Michels** wrote about [what a Lightroom profile can and cannot copy from Phocus](https://blog.tonalphoto.com/lightroom-camera-profile-phocus-color/), a careful look at the same question.
- **The paints of the ColorChecker** come from [BabelColor](https://babelcolor.com/colorchecker-2.htm) and [X-Rite](https://www.xrite.com/service-support/new_color_specifications_for_colorchecker_sg_and_classic_charts), by way of the [colour](https://github.com/colour-science/colour) package.
- **The formula for CIEDE2000** follows [Sharma, Wu and Dalal, 2005](https://hajim.rochester.edu/ece/sites/gsharma/papers/CIEDE2000CRNAFeb05.pdf).
- **The project this one grew from** is [songjiun10-collab/Hncs](https://github.com/songjiun10-collab/Hncs).
