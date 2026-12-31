---
name: openhncs
description: Give Sony raw photos (.ARW) Hasselblad colour, also called HNCS or Hasselblad Natural Colour Solution. Use when someone wants to develop raw photos with a Hasselblad look, one or a whole folder, or wants the Hasselblad profiles in Lightroom or Photoshop.
---

# OpenHNCS

Develops raw photos with Hasselblad's colour and contrast. The raw files are only read, never changed.

## Before the first photo

- **uv** runs the tool. If `uvx --version` fails, ask before installing it: https://docs.astral.sh/uv/getting-started/installation/
- **Adobe's camera data** must be on the computer. It comes with Lightroom, Photoshop, or the free
  [Adobe DNG Converter](https://helpx.adobe.com/camera-raw/using/adobe-dng-converter.html). If it is missing, the tool says so.
  The user has to install it. Do not download the data from anywhere else.
- The first run downloads the tool. In a sandbox, ask for permission to use the internet and to write to uv's cache in the home folder.

## Develop photos

```bash
uvx --from https://github.com/CLRT19/open-hncs/archive/refs/heads/main.zip openhncs render -o OUTPUT_FOLDER PHOTO_OR_FOLDER [MORE ...]
```

It prints the path of each finished photo, `PHOTO-hncs-x2d.jpg`, as soon as it is done. A full-size photo takes about 5 seconds and 4 GB of memory,
so run one command at a time. A folder means the raw photos directly inside it. Nothing is ever replaced: a second version gets `-2` at the end.

| Option | Use it when |
|---|---|
| `--tiff` | the photo will be edited further, for example in Pixelmator Pro (16 bits, about 250 MB each) |
| `--look x1d` | the user asks for the older, slightly richer X1D look. The default, `x2d`, is today's Hasselblad |
| `--ev 0.5` | a photo is too dark (`--ev -0.5` if it is too bright) |
| `--half` | a quick preview is enough |

For a whole folder:

1. Count the raw files and tell the user how many there are, and where the results will go. Use a new folder unless they chose one.
2. Develop one photo first and look at it. Then do the rest. For a long run, use the background or a generous time limit. If it stops,
   continue with the photos that have no result yet.
3. Look at the results. Develop photos that came out too dark or too bright again with `--ev`, and tell the user which ones. Change
   nothing else: the point of this look is that it needs no editing.
4. Report how many worked. The exit code is 1 if any failed, and a line that starts with `openhncs:` names each one and says why.

## Add the look to Lightroom or Photoshop

```bash
uvx --from https://github.com/CLRT19/open-hncs/archive/refs/heads/main.zip openhncs install PHOTO.ARW
```

Any raw photo from the user's camera will do. Then the user restarts the app and picks **OpenHNCS X2D II** in the profile browser. The cloud
version of Lightroom also needs **File > Import Profiles & Presets** once. Pixelmator Pro and Apple Photos cannot use these
profiles: develop a TIFF instead. Never share or upload the `.dcp` files. They contain Adobe's data.

## Be honest about the result

- It works from raw files only. A JPEG already has Sony's colour in it.
- Only the Sony A7R III was tested closely. Other cameras that Adobe supports work, but brightness may be a little off.
- It is a close recreation, not Hasselblad's own software, and not affiliated with them.
- Finished photos keep the camera, lens and date, but not the location.
