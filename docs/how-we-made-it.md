# How we made it

I really like Hasselblad's colours, but a Hasselblad is too expensive for me. What I do have is a Sony A7R III. At the end of December 2026
I started to wonder how close I could get with the camera I already own.

This page is about how that went, including the parts that went wrong. If you'd rather read about the maths, that is on [the science page](science.md).

## Starting over

On GitHub I found [a project by songjiun10-collab](https://github.com/songjiun10-collab/Hncs) that tried to recreate the look of several camera makers.
I made a copy of it and began to change things. It soon turned out that I only cared about one of those looks, so we removed the rest and rewrote the code around a single question:
if a Hasselblad had taken this photo, what would it look like?

<p align="center">
  <img src="images/story-look-raw.jpg" width="49%" alt="A yellow chrysanthemum, a little dark and flat">
  <img src="images/story-look.jpg" width="49%" alt="The same chrysanthemum, brighter and with deeper colours">
</p>
<p align="center"><sub>The same raw file from my Sony, first with plain colours and then with OpenHNCS.</sub></p>

At first we simply called it HNCS, which is Hasselblad's own name for its colours. We changed that to OpenHNCS, so that nobody mistakes it for an official product.

When I say "we", I mean myself ([CLRT19](https://github.com/CLRT19)) and two AI agents, Claude and Codex. They wrote most of the code and ran the measurements, and they often checked each other's work.
I chose the direction, looked at the pictures, and complained when something looked wrong.

## Finding photos we could trust

To learn a look, you need photos where you have both the raw file and the picture Hasselblad made from it. We thought that would be easy, because there are official-looking sample
pictures all over the web, often right next to their raw files. But when we checked how they had been made, 9 of the 13 we looked at turned out to come from Photoshop or Lightroom.
The author of that first project had already noticed this too. If we had used them, we would have learned Adobe's colours and called them Hasselblad's.

<p align="center"><img src="images/story-samples.svg" width="600" alt="13 dots: 9 sample pictures were saved by Photoshop or Lightroom, 4 were not"></p>
<p align="center"><sub>The 13 sample pictures, by the software named inside each file.</sub></p>

Luckily, a Hasselblad raw file also contains a small finished picture, made by the camera or by Hasselblad's own software. So we collected raw files from open archives and from photographers
who share theirs, and compared each one with the picture inside it.

<p align="center"><img src="images/story-colours.svg" width="600" alt="32 squares of every hue, each with a duller left half and a stronger right half"></p>
<p align="center"><sub>Colours from the photos we learned from. The left half of each square is what the raw file contains, and the right half is the same spot in Hasselblad's picture.</sub></p>

## A score that was too good

Our first test gave an average difference of 0.7, where 1 is roughly the smallest difference you can see. We were happy with that until we looked at which photos were in the test.
More than half of the shoots were by one photographer, and we had used other photos by the same person to build the look. It was a bit like an exam with questions from your own homework.

So we split the photos into two groups, one to learn from and one that is only for testing. The score got worse, but now we could believe it.

Later we found the same problem in another place. We compare OpenHNCS with a few other projects, and one of them, by ThomasHMD, had learned from 128 photos that its author shares online.
Many of those photos were in our test, which gave that project a head start. Since then we have a rule: if a photo has taught any of the projects we compare, it can't be in the test. OpenHNCS now learns from
those 128 photos too. Of ThomasHMD's photos, we only test on the 42 that they had set aside themselves.

<p align="center"><img src="images/story-test.svg" width="600" alt="Dots for the shoots in our first test and in the test today"></p>
<p align="center"><sub>Each dot is one shoot with a newer Hasselblad.</sub></p>

## "Why is it adding noise?"

That is what I asked when I opened one of my own sunrises at full size. The JPEG from the camera looked smooth, and ours had coloured blotches all over the sky.

It turned out that OpenHNCS wasn't adding anything. The noise is in the raw file, and a camera quietly removes most of it before it shows you a picture. Our version only removed
the finest colour noise. It left the larger blotches and all of the grain, so you could suddenly see what is normally hidden.

<p align="center">
  <img src="images/noise-moon-camera.jpg" width="32%" alt="The crescent moon at full size, the camera's JPEG: a little grain">
  <img src="images/noise-moon-before.jpg" width="32%" alt="The crescent moon at full size, OpenHNCS 1.5.0: coloured grain everywhere">
  <img src="images/noise-moon-now.jpg" width="32%" alt="The crescent moon at full size, OpenHNCS 1.7.0: smooth, with the edges intact">
</p>
<p align="center">
  <img src="images/noise-trees-camera.jpg" width="32%" alt="Bare trees in front of an orange sky, at full size, the camera's JPEG: a little grain">
  <img src="images/noise-trees-before.jpg" width="32%" alt="Bare trees in front of an orange sky, at full size, OpenHNCS 1.5.0: coloured grain everywhere">
  <img src="images/noise-trees-now.jpg" width="32%" alt="Bare trees in front of an orange sky, at full size, OpenHNCS 1.7.0: smooth, with the edges intact">
</p>
<p align="center"><sub>The camera's JPEG, OpenHNCS 1.5.0, and OpenHNCS 1.7.0. Two small parts of our sunrise at full size, taken at ISO 8000.</sub></p>

We tried two ways to fix it. One was a small neural network, trained on clean photos with noise added to them. The other was a more traditional filter that looks at the photo at five different sizes
and uses the brightness, which is less noisy than the colour, to find the real edges.

The traditional filter won. On five other photos, with the noise of ISO 6400 added, it ended up 1.9 away from the clean original, against 2.0 for the neural network and 3.7 for our old version.
It was also about four times faster than the network, which had two more problems: it stopped working with some unusual white balances, and some of the photos it had learned from had no clear licence. The new filter also leaves clean photos exactly as they are.

After that release I looked at my photos again, and it still felt like we were losing some detail. We were. We had judged the filter by its average error, and faint texture hardly counts in an average.
So we measured how much of it is left, on seven photos that we had kept aside for this. With the noise of ISO 1600, it was only 71%. The filter in version 1.7 keeps 80% of the faint texture, and 96% of the stronger detail instead of 88%, without leaving more noise.

<p align="center">
  <img src="images/story-detail-before.jpg" width="49%" alt="Thin branches in front of an orange sky, a little blurred">
  <img src="images/story-detail-now.jpg" width="49%" alt="The same branches, with clearer twigs">
</p>
<p align="center"><sub>The trees again, enlarged twice: version 1.6 and version 1.7.</sub></p>

We also tried one that kept even more. Its scores were the best, but when we enlarged one of my photos, there was a woven pattern in all the smooth areas. We dropped it, and now we check for that too.

<p align="center">
  <img src="images/story-pattern-dropped.jpg" width="49%" alt="A blurred green and grey background with fine stripes all over it">
  <img src="images/story-pattern-now.jpg" width="49%" alt="The same background without the stripes">
</p>
<p align="center"><sub>A blurred background, enlarged four times and with three times the contrast: the filter we dropped, and the one we kept.</sub></p>

## A blue lamp that got darker

We also found a strange bug in the look itself. If you turn up a blue lamp, it should look brighter. In version 1.5.0, a very strong blue could get slightly darker instead.

A blue like that is more intense than a screen can show, so part of it gets cut off, and the look was handling that badly. Our first fix made the colours paler, and then some yellows suddenly jumped. The second one
only makes a colour as pale as its brightness requires. There is still a small drop if you measure it, of up to 4 of the 255 brightness steps a screen has. That is about half as much as before.

<p align="center"><img src="images/story-blue.svg" width="600" alt="Two lines: in version 1.5.0 the brightness falls near the end, now it keeps rising"></p>
<p align="center"><sub>How bright the blue that was worst in version 1.5.0 looks on a screen while its light is turned up.</sub></p>

## Things we tried and dropped

Hasselblad's own pictures often have a slight tint, and we thought about copying it. But it is different for each Hasselblad model, so on your photos it would just look like a colour cast.

We also tried to save very bright colours the way Lightroom does, which looks softer in a sunset. When we compared the results with real Hasselblad pictures, though, that version was further away.

And we spent a while trying to correct the remaining difference between a Sony and a Hasselblad with calculations alone. The answer kept changing with the kind of light, so we stopped. We need real photos for that.

I should also say that version 1.6.0 is cleaner than 1.5.0, but on photos by people it had never seen, both get the same score. So its colours aren't any closer to Hasselblad's there.

## What we need next

What I'd most like to have is one scene in daylight, photographed with both a Hasselblad and a Sony. We have looked for one and haven't found any, and it would tell us more than all the photos we have now.
If you own both cameras, or know someone who does, [please have a look at this page](contribute.md).

And thank you to everyone who shares their raw files. This project wouldn't exist without them. [Here is the full list of photos](../calibration/samples.csv) and where each one comes from.
