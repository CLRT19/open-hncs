<h1 align="center">HNCS</h1>

<p align="center"><b>Hasselblad colour. From your Sony.</b></p>

<br>

<img src="docs/images/hero.jpg" alt="City skyline at golden hour, taken with a Sony A7R III and rendered with HNCS">

<p align="center"><sub>Taken with a Sony A7R III. Rendered with HNCS. No editing.</sub></p>

<br>

People love Hasselblad cameras for their colour: it looks right the moment you open the photo.
Hasselblad calls this the *Hasselblad Natural Colour Solution*, or HNCS.

This project recreates it for the Sony A7R III. You give it a raw photo. You get Hasselblad colour.

<br>

## See the difference

<p align="center">
  <img src="docs/images/anemones-sony.jpg" width="49%" alt="White flowers, Sony colour: the grass is yellow-green">
  <img src="docs/images/anemones-hncs.jpg" width="49%" alt="The same flowers, HNCS colour: clean greens and soft petals">
</p>
<p align="center">
  <img src="docs/images/magnolias-sony.jpg" width="49%" alt="Magnolias, Sony colour: a purple cast in the shadows">
  <img src="docs/images/magnolias-hncs.jpg" width="49%" alt="The same magnolias, HNCS colour: neutral shadows">
</p>

<p align="center"><sub>Left: the Sony's own JPEG. Right: the same photo with HNCS.</sub></p>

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

New to this? The [step-by-step guide](docs/guide.md) explains every click.

<br>

## How close is it?

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/accuracy-dark.svg">
  <img src="docs/images/accuracy-light.svg" alt="Average colour difference from Hasselblad: this project 0.9, X1D II LUT 1.5, Portrait LUT 2.2, original HNCS repo 4.6">
</picture>

We rendered Hasselblad raw photos from 48 different shoots, and compared each one with Hasselblad's own version of it.
Every shoot was one the look had never seen. A difference of 1 is about the smallest an eye can notice.

It is closest to the X2D 100C and CFV 100C, at 0.5 to 0.6. The X1D cameras are at 1.2. The X2D II is at 1.4, from only six shoots so far.

This compares colour and contrast. Exposure, white balance and lens shading were matched first, for every method alike.

[See how it was measured](docs/accuracy.md)

<br>

## Good to know

- **It is very close, not identical.** Nobody has yet photographed the same scene with both cameras
  for us, so the last step from Hasselblad to Sony relies on Adobe's measurements of each camera.
- **The profiles are new.** They follow Adobe's format and pass our tests, but nobody has tried them inside
  Lightroom or Photoshop yet. If something looks off, [tell us](https://github.com/CLRT19/HNCS/issues).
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
Built on ideas from <a href="https://github.com/songjiun10-collab/Hncs">songjiun10-collab/Hncs</a>, with sample photos shared by kmichels. <a href="LICENSE">MIT licence</a>.<br>
Not affiliated with Hasselblad, Sony or Adobe. Their names belong to them.
</sub></p>
