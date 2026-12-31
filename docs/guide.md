# Step-by-step guide

This guide takes you from a Sony raw photo to a finished one with Hasselblad's colours. You don't need any experience with Terminal. The first time, it takes about ten minutes.

- [Before you start](#before-you-start)
- [Lightroom and Photoshop](#lightroom-and-photoshop)
- [Pixelmator Pro, Apple Photos, and other apps](#pixelmator-pro-apple-photos-and-other-apps)
- [Let an AI agent do it](#let-an-ai-agent-do-it)
- [Which look should I pick?](#which-look-should-i-pick)
- [Getting a newer version](#getting-a-newer-version)
- [If something goes wrong](#if-something-goes-wrong)

## Before you start

**Shoot raw.** A raw photo contains everything the sensor saw. In a JPEG, Sony's colours are already baked in, so OpenHNCS can't use it.
Set the file format on your camera to **RAW** or **RAW & JPEG**. The raw files end in `.ARW`.

**Install Adobe's camera data.** OpenHNCS needs to know how your camera sees colour, and it gets that from Adobe's measurements.
If you have Lightroom or Photoshop, they are already on your computer. If not, install the free
[Adobe DNG Converter](https://helpx.adobe.com/camera-raw/using/adobe-dng-converter.html). You never have to open it.

**Install uv.** This is a small free program that downloads and runs OpenHNCS for you.

1. Open the **Terminal** app. On a Mac, press <kbd>⌘</kbd> <kbd>Space</kbd>, type `Terminal`, and press <kbd>Return</kbd>.
2. Paste this line and press <kbd>Return</kbd>:

   ```bash
   curl -LsSf https://astral.sh/uv/install.sh | sh
   ```

3. Close the Terminal window and open a new one.

On Windows, open the PowerShell app and follow [uv's own instructions](https://docs.astral.sh/uv/getting-started/installation/). We have only tested OpenHNCS on a Mac so far.

## Lightroom and Photoshop

You only have to do this once. After that, you can pick OpenHNCS from the list of profiles for any raw photo.

1. In Terminal, type or paste this, **with a space at the end**, but don't press Return yet:

   ```bash
   uvx --from https://github.com/CLRT19/open-hncs/archive/refs/heads/main.zip openhncs install 
   ```

2. Drag any `.ARW` photo from Finder into the Terminal window. This fills in where the photo is. Now press <kbd>Return</kbd>.
3. Continue with your app:

**Lightroom Classic.** Restart it. Open a raw photo in the **Develop** module, open the Profile Browser, and
look for a group called **Profiles**. Pick **OpenHNCS X2D II**.
*To use it on every new photo,* save a preset that contains only this profile. Then go to **Preferences > Presets**
and choose that preset as the default for raw files.

**Photoshop.** Restart it and open a raw photo. It opens in Camera Raw first. Open the profile browser there and pick
**OpenHNCS X2D II**, then continue to Photoshop as usual.

**Lightroom** (the version that keeps your photos in the cloud). This one needs an extra step. Choose
**File > Import Profiles & Presets**. Press <kbd>⌘</kbd> <kbd>⇧</kbd> <kbd>G</kbd>, paste the folder below, and select the two files that start with your
camera's name. Sony calls the A7R III `ILCE-7RM3`.

```
~/Library/Application Support/Adobe/CameraRaw/CameraProfiles
```

On Windows, paste this one into the address bar of the window instead:

```
%APPDATA%\Adobe\CameraRaw\CameraProfiles
```

Then open a raw photo, open the profile list at the top of the **Edit** panel, and pick **OpenHNCS X2D II**.

So far we have only tried the cloud version ourselves. If a step looks different in Lightroom Classic or Photoshop, please
[tell us](https://github.com/CLRT19/open-hncs/issues).

## Pixelmator Pro, Apple Photos, and other apps

These apps develop raw photos in their own way and with their own colours. That's why OpenHNCS develops the photo first,
and you open the finished picture in your app.

1. In Terminal, type or paste this, **with a space at the end**:

   ```bash
   uvx --from https://github.com/CLRT19/open-hncs/archive/refs/heads/main.zip openhncs render --tiff 
   ```

2. Drag one or more `.ARW` photos, or a whole folder, into the Terminal window and press <kbd>Return</kbd>.
3. Each finished photo appears next to the original, with `-hncs-x2d.tif` at the end of its name.
   Your raw files are never changed, and no finished photo is ever replaced: a second version gets `-2` at the end.
4. Open the TIFF in Pixelmator Pro, or drag it into Photos. It has 16 bits per colour, so you can keep editing it.
   You can't recover detail in areas that are already pure white. If the sky is very bright, add `--ev -0.7` and brighten the photo in your app.

If you only want to share the photo, leave out `--tiff` and you get a JPEG. That's also a good idea for a whole trip,
because each TIFF takes up about 250 MB.

You can add any of these to the end of the line:

| Add | To get |
|---|---|
| `--look x1d` | the other look |
| `--ev 0.5` | a brighter photo (`--ev -0.5` for darker) |
| `-o ~/Desktop` | the results in another folder |

## Let an AI agent do it

If you use Claude Code, Codex, Antigravity, or another agent that can run commands on your computer, you don't have to
type any of the above. OpenHNCS comes with a *skill*: a [short page of instructions](../skills/openhncs/SKILL.md) that teaches the agent how to use it.

1. Install the skill once. This needs [Node.js](https://nodejs.org), version 22 or newer. When it asks, choose the agents you use.

   ```bash
   npx skills add CLRT19/open-hncs --global
   ```

2. Start a new conversation with your agent and ask in your own words:

   > Give the raw photos in my Iceland folder Hasselblad colours, and put the JPEGs in a new folder.

The agent may ask for permission to download OpenHNCS the first time. Your raw files are never changed.

If you don't have Node.js, you can ask the agent itself: *"Install the skill from https://github.com/CLRT19/open-hncs/tree/main/skills/openhncs."*

We tried it with Claude Code, Codex and Antigravity. The skill follows the open [Agent Skills](https://agentskills.io) format, so others that support it should work too.

## Which look should I pick?

Hasselblad's colours have changed a little over the years, so there are two looks. They are quite similar. If you're not sure, use X2D II.

| Look | Modelled on | Character |
|---|---|---|
| **OpenHNCS X2D II** | today's Hasselblad: the X2D II, X2D 100C and CFV 100C | calm and natural |
| **OpenHNCS X1D** | the X1D and X1D II | slightly richer colour |

## Getting a newer version

OpenHNCS looks for the newest version each time you run it. If you want to update the profiles in Lightroom or Photoshop, run the install step again
and restart the app.

## If something goes wrong

**"command not found: uvx"** Close the Terminal window and open a new one. If that doesn't help, install uv again.

**"Adobe's camera calibration is not installed"** Install Lightroom or the Adobe DNG Converter, then try again.

**The profiles don't show up.** Restart the app first. They only appear for raw photos from the camera they were made for,
not for JPEGs. In Lightroom Classic, right-click a group in the Profile Browser, choose **Manage Profiles**, and tick **Profiles**.

**Lightroom has no permission to open your photo.** This can happen with photos on an external drive. Copy the photo to your Mac
first, or allow Lightroom under **System Settings > Privacy & Security > Files and Folders**.

**"Part of this raw photo is missing"** The file was not copied completely. Copy it from the memory card again.

**The installation fails on an older Mac with an Intel processor.** Add `--python 3.13` right after `uvx`.

**I have a different camera.** OpenHNCS works out which camera took your photo, and it should work with most cameras that Adobe supports.
That includes the A7C II, A7 IV, A7R V, A7CR and a6700. We have only tested the Sony A7R III closely.

If you are still stuck, [open an issue](https://github.com/CLRT19/open-hncs/issues) and paste what Terminal said.
