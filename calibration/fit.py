"""Step 2: fit one look per Hasselblad generation.

    python -m calibration.fit    # rewrites openhncs/looks.npz and calibration/trained_on.json

Only the training photos in samples.csv are used. The test photos are for calibration/benchmark.py alone.

While it is fitted, a look works like Hasselblad's own steps might: a hue/saturation/value table, then a tone
curve on red, green and blue apart, in a colour space that is fitted too. The table is a few global terms plus
smooth local corrections. A penalty ties the two generations together, so each leans on the other where it has
little data. In the end, bake() turns all of it into one finer table plus the curve, which a camera profile can hold.
Baking costs nothing on average: on photographers the look never saw, both score the same.

Every photographer counts the same, however many photos they took. Otherwise the look becomes one person's.

Sample files also differ in ways that say nothing about the look: exposure, small white balance
offsets, and lens shading that Hasselblad corrects. Every scene gets its own "conditions" to
absorb these. Without them they leak into the look and make it worse on new photos.
"""

import hashlib
import json
import os
import zlib
from collections import Counter
from dataclasses import dataclass

import numpy as np
import torch

import openhncs
from calibration import prepare
from calibration.prepare import PAIRS
from openhncs.color import PROPHOTO_TO_SRGB, SRGB_TO_XYZ, hsv_to_rgb, rgb_to_hsv, srgb_decode, srgb_encode
from openhncs.look import LOOKS

HUES, SATURATIONS, VALUES, CURVE_STEPS = 24, 7, 7, 28
BAKED = 72, 16, 16  # the table that people download

# Penalty strengths, chosen on held-out scenes.
SMOOTH_TABLE, SMALL_TABLE, SMALL_GLOBALS, SMOOTH_CURVE = 1.0, 0.1, 0.02, 0.05
SMALL_MIXES = 0.5
TIE_TABLES, TIE_CURVES, TIE_MIXES = 1.0, 0.3, 20
PENALTY_SCALE, SMALL_CONDITIONS = 1 / 50, 0.02

TRAINED_ON = os.path.join(os.path.dirname(__file__), "trained_on.json")
FEWEST_SPOTS = 200  # a photo with fewer says little
CONDITIONS = 5  # exposure, red, blue, shading, shading near the corners; all in stops

_TO_SRGB = torch.tensor(PROPHOTO_TO_SRGB, dtype=torch.float32)
_TO_XYZ = torch.tensor(SRGB_TO_XYZ, dtype=torch.float32)


@dataclass
class Scene:
    name: str
    body: str  # the camera
    look: str  # the look it teaches
    group: str  # raws from the same shoot share a group, and are held out together
    adaptive: bool  # the camera chose a tone curve for this photo alone; see prepare.py
    source: torch.Tensor  # calibrated raw, linear ProPhoto
    target: torch.Tensor  # Hasselblad's rendering of the same spots, linear sRGB
    edge: torch.Tensor  # squared distance from the centre: 0 in the middle, 1 in the corners
    native: np.ndarray = None  # the raw before calibration, for methods that bring their own
    white_balance: np.ndarray = None
    jpeg: torch.Tensor = None  # the camera's own picture, where the target is from Phocus
    photographer: str = ""


def load_scenes(samples, split="train"):
    """Load up to `samples` spots per photo, picking rare colours more often than common ones.

    samples.csv alone decides which photos these are. Anything else in the folder is ignored."""
    scenes = []
    for row in prepare.samples():
        name = prepare.pair_name(row)
        path = os.path.join(PAIRS, name + ".npz")
        if row["split"] != split or row["note"] or not os.path.exists(path):  # a note says why it can't be used
            continue
        with np.load(path) as pair:
            if len(pair["x"]) < FEWEST_SPOTS:
                continue
            adaptive = bool(pair["adaptive"])
            source, target, edge = (pair[key].astype(np.float32) for key in ("x", "y", "edge"))
            native, white_balance = pair["native"], pair["white_balance"]
            jpeg = torch.tensor(pair["jpeg"].astype(np.float32)) if "jpeg" in pair else None
        cells = np.round(lab(torch.tensor(target)).numpy() / [8, 6, 6]).astype(int)
        _, cell, count = np.unique(cells, axis=0, return_inverse=True, return_counts=True)
        weight = count[cell.ravel()] ** -0.5
        pick = np.random.default_rng(zlib.crc32(name.encode())).choice(
            len(source), min(samples, len(source)), replace=False, p=weight / weight.sum())
        parts = (torch.tensor(part[pick]) for part in (source, target, edge))
        body = row["body"]
        scenes.append(Scene(name, body, prepare.BODIES[body][1], row["group"] or name, adaptive, *parts, native[pick],
                            white_balance, None if jpeg is None else jpeg[pick], row["source"]))
    return scenes


# --- Colour difference -------------------------------------------------------------------------

def lab(linear_srgb):
    xyz = (linear_srgb @ _TO_XYZ.T) / _TO_XYZ.sum(1)
    f = torch.where(xyz > 0.008856, xyz.clamp_min(1e-6) ** (1 / 3), 7.787 * xyz + 16 / 116)
    return torch.stack([116 * f[:, 1] - 16, 500 * (f[:, 0] - f[:, 1]), 200 * (f[:, 1] - f[:, 2])], 1)


def delta_e_94(found, wanted):
    """CIE94: close to CIEDE2000, which does the judging, but with well-behaved gradients."""
    lightness = found[:, 0] - wanted[:, 0]
    wanted_chroma = wanted[:, 1:].norm(dim=1)
    chroma = torch.sqrt((found[:, 1:] ** 2).sum(1) + 1e-6) - wanted_chroma
    hue_squared = (((found[:, 1:] - wanted[:, 1:]) ** 2).sum(1) - chroma ** 2).clamp_min(0)
    return torch.sqrt(lightness ** 2 + (chroma / (1 + 0.045 * wanted_chroma)) ** 2
                      + hue_squared / (1 + 0.015 * wanted_chroma) ** 2 + 1e-4)


# --- Differentiable rendering, the twin of openhncs.color.apply_look() -------------------------------

def encode(x):
    return torch.where(x <= 0.0031308, 12.92 * x, 1.055 * x.clamp_min(1e-9) ** (1 / 2.4) - 0.055)


def decode(x):
    return torch.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)


def _nodes(position, size, wrap=False):
    """The two table entries around a position, with their weights."""
    low = position.floor().long()
    if wrap:
        fraction = position - low
        return ((low % size, 1 - fraction), ((low + 1) % size, fraction))
    low = low.clamp(0, size - 2)
    return ((low, 1 - (position - low)), (low + 1, position - low))


def apply_conditions(prophoto, edge, conditions):
    """conditions: one row per spot, or a single row for all of them."""
    exposure, red, blue, shading, corners = conditions.unbind(-1)
    stops = exposure + shading * edge + corners * edge ** 2
    return prophoto * 2 ** torch.stack([stops + red, stops, stops + blue], 1)


def _tone(x, curve):
    (i, a), (j, b) = _nodes(encode(x) * (len(curve) - 1), len(curve))
    return decode(curve[i] * a + curve[j] * b)


def apply_tone(prophoto, curve):
    """Hue-preserving tone curve, then conversion to linear sRGB."""
    high, low = prophoto.max(1)[0], prophoto.min(1)[0]
    position = (prophoto - low[:, None]) / (high - low).clamp_min(1e-9)[:, None]
    dark, bright = _tone(low, curve)[:, None], _tone(high, curve)[:, None]
    return ((dark + position * (bright - dark)) @ _TO_SRGB.T).clamp(0, 1)


def render(table, curve, prophoto, encoded=True):
    """What openhncs.color.apply_look() does."""
    return apply_tone(apply_table(table, prophoto, encoded), curve)


def apply_table(table, prophoto, encoded=True):
    """encoded: whether the table looks up and changes brightness on an sRGB scale, as ours do."""
    hues, saturations, values = table.shape[:3]
    to_table, from_table = (encode, decode) if encoded else (lambda x: x, lambda x: x)
    rgb = prophoto.clamp(0, 1)
    value, low = rgb.max(1)[0], rgb.min(1)[0]
    chroma = value - low
    safe = chroma.clamp_min(1e-9)
    r, g, b = rgb.T
    hue = torch.where(value == r, (g - b) / safe,
                      torch.where(value == g, 2 + (b - r) / safe, 4 + (r - g) / safe)) % 6
    hue = torch.where(chroma <= 1e-9, torch.zeros_like(hue), hue)
    saturation = chroma / value.clamp_min(1e-9)

    change = 0
    for i, a in _nodes(hue / 6 * hues, hues, wrap=True):
        for j, b in _nodes(saturation.clamp(0, 1) * (saturations - 1), saturations):
            for k, c in _nodes(to_table(value) * (values - 1), values):
                change = change + (a * b * c)[:, None] * table[i, j, k]
    hue = (hue + change[:, 0] / 60) % 6
    saturation = (saturation * change[:, 1]).clamp(0, 1)
    value = from_table((to_table(value) * change[:, 2]).clamp(0, 1))
    k = torch.stack([(5 + hue) % 6, (3 + hue) % 6, (1 + hue) % 6], 1)
    return value[:, None] * (1 - saturation[:, None] * torch.minimum(k, 4 - k).clamp(0, 1))


def _mix(prophoto, change):
    """Mix red, green and blue. Every row adds up to 1, so greys stay grey."""
    return prophoto @ (torch.eye(3) + change - torch.diag_embed(change.sum(1))).T


# --- The model -----------------------------------------------------------------------------------

class LookModel:
    def __init__(self):
        self.local = torch.zeros(HUES, SATURATIONS, VALUES, 3, requires_grad=True)
        self.globals = torch.zeros(6, requires_grad=True)
        self.steps = torch.zeros(CURVE_STEPS, requires_grad=True)
        self.before = torch.zeros(3, 3, requires_grad=True)  # into the colour space of the tone curve
        self.after = torch.zeros(3, 3, requires_grad=True)  # and out of it

    def table(self):
        s = torch.linspace(0, 1, SATURATIONS)[None, :, None]
        v = torch.linspace(0, 1, VALUES)[None, None] - 0.5
        g, local = self.globals, self.local
        hue_shift = local[..., 0] * 20
        saturation = torch.exp(local[..., 1] + g[0] + g[1] * (s - 0.5) + g[2] * v)
        value = local[..., 2] + g[3] * s + g[4] * s * v + g[5] * s * s
        not_grey = (torch.arange(SATURATIONS) > 0).float()[None, :, None]  # greys keep their brightness
        return torch.stack([hue_shift, saturation, torch.exp(value * not_grey)], -1)

    def curve(self):
        """Every step is positive, so the curve can never turn back on itself."""
        rising = torch.cat([torch.zeros(1), torch.cumsum(torch.exp(self.steps[1:]), 0)])
        return rising / rising[-1]

    def __call__(self, prophoto):
        """Linear sRGB. Colours that a screen cannot show are below 0 or above 1."""
        rgb = _mix(apply_table(self.table(), prophoto), self.before).clamp(1e-7, 1)
        return _mix(_tone(rgb.ravel(), self.curve()).reshape(-1, 3), self.after) @ _TO_SRGB.T

    def penalty(self):
        around = torch.cat([self.local, self.local[:2]])  # hue wraps around
        roughness = ((torch.diff(around, 2, dim=0) ** 2).sum()
                     + (torch.diff(self.local, 2, dim=1) ** 2).sum()
                     + (torch.diff(self.local, 2, dim=2) ** 2).sum())
        return (SMOOTH_TABLE * roughness
                + SMALL_TABLE * (self.local ** 2).sum()
                + SMALL_GLOBALS * (self.globals ** 2).sum()
                + SMALL_MIXES * ((self.before ** 2).sum() + (self.after ** 2).sum())
                + SMOOTH_CURVE * (torch.diff(self.steps[1:], 2) ** 2).sum())


def _tie(a, b):
    tables = ((a.local - b.local) ** 2).sum() + ((a.globals - b.globals) ** 2).sum()
    mixes = ((a.before - b.before) ** 2).sum() + ((a.after - b.after) ** 2).sum()
    return (TIE_TABLES * tables + TIE_CURVES * ((a.steps[1:] - b.steps[1:]) ** 2).sum()
            + TIE_MIXES * mixes)


def _fit_screen(rgb):
    """Make linear sRGB paler where it is too bright for a screen.

    If the brightest channel is only cut off, a blue lamp gets darker when its light gets stronger.
    Dark colours like blue need this most. Bright ones like yellow would jump to white."""
    rgb = np.maximum(rgb, 0)
    brightness = (rgb @ SRGB_TO_XYZ[1])[:, None]
    most = rgb.max(1, keepdims=True)
    fits = np.where(most > 1, np.clip((1 - brightness) / np.maximum(most - brightness, 1e-9), 0, 1), 1)
    paler = (1 - fits) * np.clip(1 - brightness, 0, 1)
    return brightness + (rgb - brightness) * (1 - paler)


def bake(model):
    """One table and curve that do what the model does, ready for openhncs.color.apply_look().

    For every colour in the table, take the model's result and undo the curve."""
    hues, saturations, values = BAKED
    curve = model.curve().detach().numpy().astype(np.float64)
    steps = np.linspace(0, 1, len(curve))
    hue, saturation, value = (axis.ravel() for axis in np.meshgrid(
        np.arange(hues) / hues * 6,
        np.maximum(np.linspace(0, 1, saturations), 0.03),  # the first and last entries need some colour and light
        np.maximum(np.linspace(0, 1, values), 0.5 / (values - 1)), indexing="ij"))
    colors = hsv_to_rgb(hue, saturation, srgb_decode(value))
    with torch.no_grad():
        wanted = model(torch.tensor(colors, dtype=torch.float32)).numpy().astype(np.float64)
    wanted = np.clip(_fit_screen(wanted) @ np.linalg.inv(PROPHOTO_TO_SRGB).T, 0, 1)

    high, low = wanted.max(1, keepdims=True), wanted.min(1, keepdims=True)
    position = (wanted - low) / np.maximum(high - low, 1e-9)
    dark, bright = (srgb_decode(np.interp(srgb_encode(x), curve, steps)) for x in (low, high))
    new_hue, new_saturation, new_value = rgb_to_hsv(dark + position * (bright - dark))
    table = np.stack([((new_hue - hue + 3) % 6 - 3) * 60, new_saturation / saturation,
                      srgb_encode(new_value) / value], -1).reshape(*BAKED, 3)
    table[:, 0, :, 2] = 1  # greys keep their brightness
    return table.astype(np.float32), curve.astype(np.float32)


class _Batch:
    """All scenes of one look. Every photographer counts the same, and so does every shoot of theirs."""

    def __init__(self, scenes):
        photos = Counter(scene.group for scene in scenes)
        shoots = Counter(person for person, _ in {(scene.photographer, scene.group) for scene in scenes})
        weight = torch.cat([torch.full((len(scene.source),), 1 / len(scene.source) / photos[scene.group]
                                       / shoots[scene.photographer]) for scene in scenes])
        self.weight = weight / weight.sum()
        self.source = torch.cat([scene.source for scene in scenes])
        self.target = lab(torch.cat([scene.target for scene in scenes]))
        self.edge = torch.cat([scene.edge for scene in scenes])
        self.scene = torch.repeat_interleave(torch.arange(len(scenes)),
                                             torch.tensor([len(scene.source) for scene in scenes]))
        self.conditions = torch.zeros(len(scenes), CONDITIONS, requires_grad=True)

    def loss(self, model):
        source = apply_conditions(self.source, self.edge, self.conditions[self.scene])
        rendered = model(source).clamp(0, 1)
        return ((self.weight * delta_e_94(lab(rendered), self.target)).sum()
                + SMALL_CONDITIONS * (self.conditions ** 2).mean())


def fit(scenes, steps=160):
    """Return {look: (table, curve)}."""
    scenes = [scene for scene in scenes if not scene.adaptive]
    missing = [look for look in LOOKS if look not in {scene.look for scene in scenes}]
    if missing:
        raise SystemExit(f"No raw files for {', '.join(missing)}. See docs/science.md for where to get them.")
    models = {look: LookModel() for look in LOOKS}
    batches = {look: _Batch([scene for scene in scenes if scene.look == look]) for look in LOOKS}
    optimizer = torch.optim.Adam([
        {"params": [p for model in models.values() for p in (model.local, model.globals, model.steps)], "lr": 0.03},
        {"params": [p for model in models.values() for p in (model.before, model.after)], "lr": 0.01},
        {"params": [batch.conditions for batch in batches.values()], "lr": 0.05},
    ])
    schedule = torch.optim.lr_scheduler.OneCycleLR(optimizer, [0.06, 0.02, 0.08], total_steps=steps)
    for _ in range(steps):
        optimizer.zero_grad()
        loss = PENALTY_SCALE * _tie(*models.values())
        for look, model in models.items():
            loss = loss + batches[look].loss(model) + PENALTY_SCALE * model.penalty()
        loss.backward()
        optimizer.step()
        schedule.step()
    return {look: bake(model) for look, model in models.items()}


def fingerprint():
    """Identifies the looks that people download."""
    parts = [np.asarray(part, np.float32).tobytes() for look in LOOKS.values() for part in (look.table, look.curve)]
    return hashlib.sha256(b"".join(parts)).hexdigest()[:16]


def main():
    scenes = [scene for scene in load_scenes(samples=2500) if not scene.adaptive]
    looks = fit(scenes, steps=350)
    path = os.path.join(os.path.dirname(openhncs.__file__), "looks.npz")
    np.savez_compressed(path, **{f"{look}_{part}": value for look, parts in looks.items()
                                 for part, value in zip(("table", "curve"), parts)})
    with open(TRAINED_ON, "w", encoding="utf-8") as file:
        json.dump({"looks": fingerprint(), "photos": [scene.name for scene in scenes]}, file, indent=1)
        file.write("\n")
    print(f"Fitted on {len(scenes)} photos from {len({scene.group for scene in scenes})} shoots: {path}")


if __name__ == "__main__":
    main()
