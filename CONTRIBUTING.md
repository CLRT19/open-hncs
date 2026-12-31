# Contributing

OpenHNCS has one goal: the picture a Hasselblad would have made, from a Sony raw file. Everything that brings it closer is welcome.

## Without writing code

- **Photos.** One scene from a Sony and a Hasselblad is what we need most. [How to take and send it](docs/contribute.md) · [中文](docs/contribute-zh.md)
- **Your eyes.** Tell us which colour looks wrong, and on which photo. [Report it](https://github.com/CLRT19/open-hncs/issues/new?template=problem.yml)
- **Other cameras and apps.** Only the A7R III has been tested closely, and only on Macs. Tell us what works.
- **Ideas,** also about how we measure. [Write one down](https://github.com/CLRT19/open-hncs/issues/new?template=idea.yml)

## With code

```bash
git clone https://github.com/CLRT19/open-hncs && cd open-hncs
uv run --extra calibration python -m unittest discover -s tests -t .
```

The tests need no photos and take a few seconds. [How it works](docs/how-it-works.md) has a map of the code, and [the science page](docs/science.md) explains
the maths and how to repeat every measurement.

**A change to the colour** needs numbers. Run `python -m calibration.evaluate` before and after, and put both results in the pull request. It uses only
training photos, and scores each photographer with a look that never saw them. Run it as often as you like. Please don't run the test to choose between ideas: a test that helps to choose is no longer a test.

**To compare another project,** add it to [`calibration/others.py`](calibration/others.py) with its author, link, version and licence. We publish the result also when it beats ours.

**Never add** raw files, `.dcp` files, anything from Adobe, other people's LUTs, or a photo without its photographer's permission.

Keep it small. The part that people install has five dependencies, and no change should be bigger than its reason.
By contributing you agree that your work is shared under the [MIT licence](LICENSE).
