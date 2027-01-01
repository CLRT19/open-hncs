# Help with one photo

[中文版](contribute-zh.md)

We learned Hasselblad's colours from Hasselblad's own files, but we don't know yet how well they carry over to a Sony. To find out, we need the same scene photographed with both cameras. We have looked for such a pair online and haven't found one.

If you own both, or have a friend with the other one, you could help us a lot. It takes about ten minutes.

## What we need

- One raw file from a Sony (`.ARW`). An A7R III is best, because that's the camera we test with, but any other Sony helps too.
- One raw file from a Hasselblad (`.3FR`), copied straight from the memory card. It can be an X2D II 100C, X2D 100C, CFV 100C or X1D. Please don't open and save it in Phocus first. Besides the raw data, this file also holds a finished picture that the camera made in Hasselblad's colours, so it's all we need.
- If you also have a JPEG of the same photo from Phocus, exported with the default settings, please send it along. It looks slightly different from the camera's own picture, and with both we can compare against each of them. It's fine if you don't have one.

## How to take them

1. Choose something flat and colourful in daylight, such as a poster, a painted wall, books on a shelf, or fruit on a table. Flat is best because two lenses never see depth in quite the same way.
   If you have a ColorChecker or another colour chart, please put it in the middle, large and evenly lit. A chart in daylight is the most useful photo of all, because we can check every patch.
2. Look for steady light. Open shade or an overcast sky works best. Please avoid lamps, mixed light, and moments when clouds are passing the sun.
3. Use a tripod if you have one. Put the second camera where the first one was and frame the scene in about the same way. It doesn't have to be exact.
4. Set both cameras to their lowest ISO, daylight white balance and an aperture around f/8, and make sure that nothing in the picture is pure white.
5. Take the two photos within a few minutes of each other.

If you have more time, these would help the most, in this order: a face in soft light, green leaves, a blue sky, and the same scene again under a warm lamp.

## How to send them

Put the files in any cloud folder and [open an issue](https://github.com/CLRT19/open-hncs/issues/new?template=camera-pair.yml) with the link. The form has three short questions. If you don't have a GitHub account, just reply to the post where you found us.

Before you send anything, please remember that a raw file can contain the place where it was taken and the serial number of your camera, and that anybody can open a public link. So choose a scene you don't mind sharing, and ask the people in it first.

## What happens to your photos

We measure them and publish the numbers, whatever they show. You decide whether we mention your name. We never pass on the raw files, and they don't become part of the project. We only show a picture if you say that's fine, and then always with your name. The photos stay yours.

We count one pair from one person as one test. The first pair will tell us if something is badly wrong. With about ten pairs from different people, we would know how good OpenHNCS really is.

## Only have a Hasselblad?

That helps too, and more than you might think. We test OpenHNCS on photos by only eight people, and only two of them used an X2D II. Every new photographer makes the test fairer for all the projects in it.

Three to ten different scenes would be ideal, as `.3FR` files straight from the card. The more they differ, the better: people, plants, skies, evening light, high ISO. If you have JPEGs of them from Phocus, exported with the default settings, please send those too. We would only use them for testing. OpenHNCS won't learn from them,
and we'll do what we can to keep other projects from learning from them too.

You can [send them the same way](https://github.com/CLRT19/open-hncs/issues/new?template=camera-pair.yml). Just write that they are from a Hasselblad only.

## Only have a Sony?

Try OpenHNCS on your own photos and tell us what looks wrong. We are most interested in skin and strong greens. You can [show us the photo](https://github.com/CLRT19/open-hncs/issues/new?template=problem.yml), or just the part that bothers you.

## Measure it yourself

If you are comfortable with a terminal, there is [a command](science.md#compare-two-cameras) that compares the two files for you, and nothing leaves your computer.
