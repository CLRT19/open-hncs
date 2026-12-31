# How we made it

It began with a Sony A7R III and a wish: Hasselblad's colour, without the price of a Hasselblad. This is the story of how HNCS was made,
including the parts that went wrong. [The science page](science.md) explains the maths. This page tells what happened.

## Do one thing

The project started as a copy of [another one](https://github.com/songjiun10-collab/Hncs), which tried to recreate the colour of several camera makers.
We kept the idea and started the code again, with one question: what would a Hasselblad have made of this photo?

Everything that did not help to answer it was taken out.

## Find the right answers

To copy a look, you need photos where you know both sides: what the sensor saw, and what Hasselblad made of it.
At first, that seemed easy. There are "official" sample pictures on the web, next to their raw files.

Then we looked inside them. **Nine of 13 had been made in Photoshop or Lightroom.** They would have taught us Adobe's colour.

The honest answer was hidden in the raw files. Each one holds a finished picture, made by the camera or by Hasselblad's own software. So we collected raw files,
from photographers who share them and from open archives, and compared the two sides, spot by spot.

## The number that was too good

Our first score was 0.7, on a scale where 1 is just visible. We were proud of it, and it was misleading.

More than half of the photos in that test were by one photographer, whose other photos had taught the look. That is like an exam
with questions from your homework. So we divided all photos into two piles: one to learn from, and one to be tested on, which nobody may touch.
The score got worse, and for the first time it meant something.

## Whose homework?

There was a second trap. We compare HNCS with other projects, and one of them, by ThomasHMD, had learned from 128 photos that its author shares with everyone.
Many of those photos were in our test. That was unfair to us, and it said nothing about new photos.

The rule we use now is simple: **a photo that taught any project in the comparison is a training photo, for everyone.** We rebuilt ThomasHMD's own division from their published program,
photo by photo. Their 128 now teach HNCS too, and the 42 they kept aside are in our test.

## "Why is it adding noise?"

This question came from looking at our own sunrise at full size. The camera's own JPEG was smooth. Ours had coloured blotches in the sky.

HNCS did not add the noise. It is in every raw file, and more so when there is little light. A camera removes most of it before it shows you a picture.
Our filter only took out the finest colour noise, and left the larger blotches and all of the grain.

<p align="center">
  <img src="images/noise-moon-camera.jpg" width="32%" alt="The crescent moon at full size, the camera's JPEG: a little grain">
  <img src="images/noise-moon-before.jpg" width="32%" alt="The crescent moon at full size, HNCS 1.5.0: coloured grain everywhere">
  <img src="images/noise-moon-now.jpg" width="32%" alt="The crescent moon at full size, HNCS 1.6.0: smooth, with the edges intact">
</p>
<p align="center">
  <img src="images/noise-trees-camera.jpg" width="32%" alt="Bare trees in front of an orange sky, at full size, the camera's JPEG: a little grain">
  <img src="images/noise-trees-before.jpg" width="32%" alt="Bare trees in front of an orange sky, at full size, HNCS 1.5.0: coloured grain everywhere">
  <img src="images/noise-trees-now.jpg" width="32%" alt="Bare trees in front of an orange sky, at full size, HNCS 1.6.0: smooth, with the edges intact">
</p>
<p align="center"><sub>The camera's JPEG, HNCS 1.5.0, and HNCS 1.6.0. Two small parts of our sunrise at full size, taken at ISO 8000.</sub></p>

So we built two new filters, and let them compete.

- **A classic one.** It looks at the photo at five sizes, from single pixels to large blotches. The brightness of the photo, which is cleaner than its colour, shows it where the real edges are.
- **A small neural network,** trained on clean photos to which we had added noise.

On five other photos with the noise of ISO 6400, the old filter was 3.7 away from the clean original, the network 2.0, and the classic filter 1.9.
The network also took four times as long, stopped working with some unusual white balances, and had learned from photos without a clear licence. **So the simple one stayed.**
It leaves clean photos exactly as they are.

## The lamp that got darker

A blue lamp should look brighter when you turn it up. In version 1.5.0, very strong blues could do the opposite: with more light, they got a little darker.

The reason was the edge of the screen. Such a blue is stronger than any screen can show, so part of it was cut off, and the look tried to make up for that in the wrong place.
Our first repair made the colours paler, and suddenly yellows jumped. The second one makes a colour paler only as far as its brightness allows. A strong colour can still lose up to 3 of the 255 steps a screen has, half as much as before.

## What did not work

- **Copying the tint.** Hasselblad's own versions often have a slight tint. It differs from camera to camera, so copying it would only add a colour cast to your photos.
- **Rescuing very bright colours, as Lightroom does.** It looks softer in a sunset, but in our comparison it was further from Hasselblad's own pictures.
- **Correcting the step from Sony to Hasselblad by calculation.** The answer changes with the lamp in the photo. Only a real pair of photos can settle it.
- **A lower number.** Version 1.6.0 learned from many more photos and is cleaner. But on photos by people it had never seen, its colours are exactly as close as before.

## Who made it

One photographer, [CLRT19](https://github.com/CLRT19), who decided what is good enough, and AI agents, Claude and Codex, which wrote most of the code, ran the measurements, and checked each other's work.
And the people who share their raw files. [All of them are listed here](../calibration/samples.csv).

## What comes next

The biggest gap is a photo that nobody has taken yet: the same scene, in the same daylight, with a Hasselblad and a Sony. One such pair would tell us more than all the photos we have.
[Can you help?](contribute.md)
