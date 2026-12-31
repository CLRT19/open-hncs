# How it works

If you photograph the same flower with two different cameras, you get two different colours. There are two reasons for that, and OpenHNCS deals with them one after the other.

```
Sony raw ──▶ 1. remove the camera ──▶ 2. add the look ──▶ Hasselblad colour
```

## 1. Remove the camera

Every sensor sees colour in its own way. Adobe has measured this for each camera, and the results are installed along with Lightroom. OpenHNCS reads them from your computer,
and with their help, a raw photo from a Sony and one from a Hasselblad end up in nearly the same neutral colours. None of Adobe's data is in this repository.

## 2. Add the look

What remains is a matter of taste: how deep a blue sky gets, how skin looks, or how highlights fade to white. This is what people mean when they talk about Hasselblad's colours, and it is what this project measures.

That is possible because a Hasselblad raw file also contains a finished picture made by Hasselblad. By comparing what the sensor saw with that picture, for many photos, we can work out the look. We store it in two parts:

- A colour table, which covers 72 hues, 16 levels of saturation and 16 levels of brightness. For each combination, it says how far to shift the hue, and how much to change saturation and brightness.
- A tone curve, which sets the contrast. We apply it in a way that keeps the hue.

The colours change less than you might think. OpenHNCS X2D II makes leaves and grass a little calmer and less yellow, and moves browns slightly towards red, while blue skies, lemons and light skin stay almost where they are.
OpenHNCS X1D makes most colours a little richer, by up to about a tenth, and blue skies a little darker. The rest of the character comes from the tone curve.

A Lightroom profile has room for both parts, so nothing gets lost there. We apply them the way Adobe's published standard and sample code describe. [The science page](science.md) has the details.

## Keeping it natural

Greys always stay grey, because the look never tints a neutral colour. Similar colours are treated in a similar way, so that skies and skin don't show bands. And the whole photo gets the same treatment, without any local boosts, so there are no halos.

If you use the command line version, it also does two things that Lightroom would otherwise do for you. It [removes noise](science.md#noise) from photos taken at a high ISO, after measuring how noisy each photo is, and leaves clean photos alone.
It also removes the thin red and blue fringes that a lens can leave along edges, using the correction that Sony cameras store in every raw file. It doesn't sharpen, and it doesn't correct distortion or dark corners.

## In the code

| File | What it does |
|---|---|
| [`openhncs/color.py`](../openhncs/color.py) | the colour maths, steps 1 and 2 |
| [`openhncs/look.py`](../openhncs/look.py) | the two looks, and how they become a Lightroom profile |
| [`openhncs/camera.py`](../openhncs/camera.py) | finds Adobe's data for your camera |
| [`openhncs/dcp.py`](../openhncs/dcp.py) | reads and writes Lightroom's profile format |
| [`openhncs/raw.py`](../openhncs/raw.py), [`openhncs/lens.py`](../openhncs/lens.py), [`openhncs/noise.py`](../openhncs/noise.py) | develop a raw file without Lightroom |
| [`calibration/`](../calibration) | how the looks were measured ([more](science.md)) |
