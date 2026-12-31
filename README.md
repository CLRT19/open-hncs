<h1 align="center">HNCS</h1>

<p align="center"><b>Hasselblad colour. From your Sony.</b></p>

<p align="center">
  <a href="#get-started">Get started</a> &nbsp;·&nbsp;
  <a href="#gallery">Gallery</a> &nbsp;·&nbsp;
  <a href="docs/guide.md">Guide</a>
</p>

<br>

<img src="docs/images/holly.jpg" alt="Holly branch with red berries in fresh snow, taken with a Sony A7R III and rendered with HNCS">

<p align="center"><sub>Taken with a Sony A7R III. Rendered with HNCS. No editing.</sub></p>

<br>

People love Hasselblad cameras for their colour: it looks right the moment you open the photo.
Hasselblad calls this the *Hasselblad Natural Colour Solution*, or HNCS.

This project recreates it for the Sony A7R III. You give it a raw photo. You get Hasselblad colour.

<br>

## See the difference

Left: the camera's own JPEG. Right: the same photo with HNCS.

<p align="center">
  <img src="docs/images/chrysanthemum-sony.jpg" width="49%" alt="Yellow chrysanthemum, Sony colour: the inner petals turn orange">
  <img src="docs/images/chrysanthemum-hncs.jpg" width="49%" alt="The same flower, HNCS colour: clean yellow all the way in">
</p>
<p align="center">
  <img src="docs/images/sunrise-sony.jpg" width="49%" alt="Crescent moon at sunrise, Sony colour: a heavy red-orange horizon">
  <img src="docs/images/sunrise-hncs.jpg" width="49%" alt="The same sunrise, HNCS colour: a softer orange that fades gently into the sky">
</p>
<p align="center">
  <img src="docs/images/holly-sony.jpg" width="49%" alt="Holly berries in snow, Sony colour: yellow-green leaves">
  <img src="docs/images/holly-hncs.jpg" width="49%" alt="The same holly, HNCS colour: calmer green leaves and deeper red berries">
</p>

<br>

## Gallery

More photos, shown the same way: camera on the left, HNCS on the right.

<p align="center">
  <img src="docs/images/mountain-lake-sony.jpg" width="49%" alt="Golden light on bare mountains above a still lake, as the camera made it">
  <img src="docs/images/mountain-lake-hncs.jpg" width="49%" alt="The same photo with HNCS">
</p>
<p align="center"><sub>Mountain lake. Photo by <a href="https://discuss.pixls.us/t/had-to-share-this-because/46888">AdamFromCanada</a>, <a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>.</sub></p>

<p align="center">
  <img src="docs/images/iguazu-falls-sony.jpg" width="49%" alt="Wide waterfalls framed by green jungle, as the camera made it">
  <img src="docs/images/iguazu-falls-hncs.jpg" width="49%" alt="The same photo with HNCS">
</p>
<p align="center"><sub>Iguazú Falls. Photo by <a href="https://discuss.pixls.us/t/playraw-cataratas-de-iguazu/39527">micharambou</a>, <a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>.</sub></p>

<p align="center">
  <img src="docs/images/lake-district-sony.jpg" width="49%" alt="Stone barn with a mossy roof, green hills and a lake behind it, as the camera made it">
  <img src="docs/images/lake-district-hncs.jpg" width="49%" alt="The same photo with HNCS">
</p>
<p align="center"><sub>Lake District. Photo by <a href="https://discuss.pixls.us/t/lakeland-landscape-in-dry-summer/60058">Pberg</a>, <a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>.</sub></p>

<p align="center">
  <img src="docs/images/misty-mountains-sony.jpg" width="49%" alt="Dark forested ridges in morning mist, as the camera made it">
  <img src="docs/images/misty-mountains-hncs.jpg" width="49%" alt="The same photo with HNCS">
</p>
<p align="center"><sub>Misty mountains. Photo by <a href="https://discuss.pixls.us/t/good-damn-morning/63477">AdamFromCanada</a>, <a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>.</sub></p>

<p align="center">
  <img src="docs/images/irish-waterfall-sony.jpg" width="49%" alt="Waterfall and rapids in a dark green forest, as the camera made it">
  <img src="docs/images/irish-waterfall-hncs.jpg" width="49%" alt="The same photo with HNCS">
</p>
<p align="center"><sub>Waterfall in Ireland. Photo by <a href="https://discuss.pixls.us/t/waterfall-edit-on-a-cloudy-day/55822">FinDale</a>, <a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a>.</sub></p>

<p align="center">
  <img src="docs/images/fern-sony.jpg" width="49%" alt="Bright green fern growing out of dark rock, as the camera made it">
  <img src="docs/images/fern-hncs.jpg" width="49%" alt="The same photo with HNCS">
</p>
<p align="center"><sub>Fern. Photo by <a href="https://discuss.pixls.us/t/fern-focus-bracketed/57350">bestman8</a>, <a href="https://creativecommons.org/publicdomain/zero/1.0/">CC0</a>.</sub></p>

<p align="center">
  <img src="docs/images/holly-snowfall-sony.jpg" width="49%" alt="Holly leaves and red berries in falling snow, as the camera made it">
  <img src="docs/images/holly-snowfall-hncs.jpg" width="49%" alt="The same photo with HNCS">
</p>
<p align="center"><sub>Holly in falling snow. Photo by <a href="https://github.com/CLRT19">CLRT19</a>.</sub></p>

Every HNCS photo was only developed and cropped, never edited. They come from six Sony cameras.
HNCS works with most models, but only the A7R III has been tested closely. [Cameras, settings and credits](docs/photos.md)

<br>

## Get started

You need a raw photo from your camera, a file ending in `.ARW`. Install these two free tools first:
[uv](https://docs.astral.sh/uv/getting-started/installation/), which runs this project, and the
[Adobe DNG Converter](https://helpx.adobe.com/camera-raw/using/adobe-dng-converter.html), unless you already have Lightroom or Photoshop.

### Lightroom and Photoshop

Run this once, with any raw photo from your camera:

```bash
uvx --from https://github.com/CLRT19/HNCS/archive/refs/heads/main.zip hncs install photo.ARW
```

Restart the app and open a raw photo. Choose **HNCS X2D II** from the profiles. That's it, for every photo from now on.

In the cloud version of Lightroom, also choose **File > Import Profiles & Presets** once. The [guide](docs/guide.md#lightroom-and-photoshop) shows how.

### Pixelmator Pro, Apple Photos, and other apps

Let HNCS develop the photo, then open the result in your app:

```bash
uvx --from https://github.com/CLRT19/HNCS/archive/refs/heads/main.zip hncs render --tiff photo.ARW
```

You get a 16-bit TIFF, with plenty of room for more editing. Leave out `--tiff` for a JPEG that is ready to share.

### Or let your AI agent do it

This repo is also a skill for Claude Code, Codex, Antigravity, and other agents. Add it once, with [Node.js](https://nodejs.org) installed:

```bash
npx skills add CLRT19/HNCS --global
```

Then just ask: *"Give the raw photos in my Iceland folder Hasselblad colours."* [More about agents](docs/guide.md#let-an-ai-agent-do-it)

New to this? The [step-by-step guide](docs/guide.md) explains every click.

<br>

## How close is it?

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/accuracy-dark.svg">
  <img src="docs/images/accuracy-light.svg" alt="Average colour difference from Hasselblad: HNCS, this project, 0.9; X1D II LUT by Roger Wang 1.5; Portrait LUT by Roger Wang 2.2; original HNCS repo by songjiun10-collab 4.6">
</picture>

We rendered Hasselblad raw photos from 48 different shoots, and compared each one with Hasselblad's own version of it.
Every shoot was one the look had never seen. A difference of 1 is about the smallest an eye can notice.

It is closest to the X2D 100C and CFV 100C, at 0.5 to 0.6. The X1D cameras are at 1.2. The X2D II is at 1.4, from only six shoots so far.

This compares colour and contrast. Exposure, white balance and lens shading were matched first, for every method alike.

**Where the others come from.** Both LUTs are by Roger Wang. The original HNCS repo is
[songjiun10-collab/Hncs](https://github.com/songjiun10-collab/Hncs), the project this one grew from.
[Exact files and versions](docs/accuracy.md#where-the-others-come-from)

[See how it was measured](docs/accuracy.md)

<br>

## Good to know

- **It is very close, not identical.** Nobody has yet photographed the same scene with both cameras
  for us, so the last step from Hasselblad to Sony relies on Adobe's measurements of each camera.
- **The profiles are new.** In Lightroom they [match our own renderer](docs/accuracy.md#does-lightroom-show-the-same-colours), except in
  very bright skies, on the two photos tested so far. Nobody has tried Lightroom Classic or Photoshop yet. If something looks off, [tell us](https://github.com/CLRT19/HNCS/issues).
- **It changes colour and contrast.** Your lens and sensor stay what they are.
- **Please don't share the profile files.** They include Adobe's calibration of your camera.

<br>

---

<p align="center">
  <a href="docs/guide.md">Guide</a> &nbsp;·&nbsp;
  <a href="docs/how-it-works.md">How it works</a> &nbsp;·&nbsp;
  <a href="docs/accuracy.md">Accuracy</a>
</p>

<p align="center"><sub>
Built on ideas from <a href="https://github.com/songjiun10-collab/Hncs">songjiun10-collab/Hncs</a>, with sample photos shared by kmichels. <a href="LICENSE">MIT licence</a> for the code.<br>
The photos belong to <a href="docs/photos.md">their photographers</a>.<br>
Not affiliated with Hasselblad, Sony or Adobe. Their names belong to them.
</sub></p>
