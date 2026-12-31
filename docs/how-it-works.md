# How it works

Two cameras photograph the same flower and produce two different colours. There are two reasons,
and HNCS handles them one at a time.

```
Sony raw ──▶ 1. remove the camera ──▶ 2. add the look ──▶ Hasselblad colour
```

## 1. Remove the camera

Every sensor sees colour in its own way. Adobe has measured this for each camera, and installs the
result with Lightroom. With that data, a raw photo from a Sony and one from a Hasselblad end up in
nearly the same neutral colours. HNCS reads it from your computer. None of it is in this repository.

## 2. Add the look

What remains is taste: how deep a blue sky gets, how skin glows, how highlights fade to white. This
is what people mean by Hasselblad colour, and it is what this project measures.

A Hasselblad raw file also contains a preview, rendered by Hasselblad. So each file holds both
the question (what the sensor saw) and the answer (what Hasselblad made of it). Comparing the two,
over many photos, reveals the look. It is stored in two parts:

- **A colour table.** For 72 hues, 16 levels of saturation and 16 levels of brightness, it says how far
  to shift the hue, and how much to change saturation and brightness.
- **A tone curve.** It sets contrast. It is applied in a way that keeps the hue.

What does it do to colours? Less than you might think. **HNCS X2D II** makes leaves and grass a little calmer and less yellow, and turns browns
slightly towards red. Blue skies, lemons and light skin stay almost where they are. **HNCS X1D** makes most colours a little richer, by up to about a tenth,
and blue skies a little darker. The rest of the character comes from the tone curve.

Lightroom's profile format has room for both parts, so nothing has to be left out. HNCS applies them the way
Adobe's published standard and sample code describe. [The science page](science.md) has the details.

## Three rules that keep it natural

- **Greys stay grey.** The look never tints a neutral colour.
- **Smooth everywhere.** Neighbouring colours are treated alike, so skies and skin don't show bands.
- **One treatment for the whole photo.** Nothing is boosted locally, so there are no halos.

The command line version also does two things that Lightroom does by itself:

- **It removes noise from high ISO photos.** It measures the noise in each photo first, and leaves clean ones alone ([how](science.md#noise)).
- **It removes the thin red and blue fringes that a lens can leave along edges.** Sony cameras note the right correction for
  the lens in every raw file.

It does not sharpen, and does not correct lens distortion or dark corners.

## In the code

| File | What it does |
|---|---|
| [`hncs/color.py`](../hncs/color.py) | the colour maths, steps 1 and 2 |
| [`hncs/look.py`](../hncs/look.py) | the two looks, and how they become a Lightroom profile |
| [`hncs/camera.py`](../hncs/camera.py) | finds Adobe's data for your camera |
| [`hncs/dcp.py`](../hncs/dcp.py) | reads and writes Lightroom's profile format |
| [`hncs/raw.py`](../hncs/raw.py), [`hncs/lens.py`](../hncs/lens.py), [`hncs/noise.py`](../hncs/noise.py) | develop a raw file without Lightroom |
| [`calibration/`](../calibration) | how the looks were measured ([more](science.md)) |
