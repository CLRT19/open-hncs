"""Step 2: fit one look per Hasselblad generation.

    python -m calibration.fit    # rewrites hncs/looks.npz

A look is a hue/saturation/value table plus a tone curve, exactly what a camera profile can
hold. The table is a few global terms plus smooth local corrections. A penalty ties the two
generations together, so each leans on the other where it has little data.

Sample files also differ in ways that say nothing about the look: exposure, small white balance
offsets, and lens shading that Hasselblad corrects. Every scene gets its own "conditions" to
absorb these. Without them they leak into the look and make it worse on new photos.
"""

import glob
import os
import zlib
from dataclasses import dataclass

import numpy as np
import torch

import hncs
from calibration.prepare import PAIRS
from hncs.color import PROPHOTO_TO_SRGB, SRGB_TO_XYZ
from hncs.look import LOOKS

HUES, SATURATIONS, VALUES, CURVE_STEPS = 24, 7, 7, 28

# Penalty strengths, chosen on held-out scenes.
SMOOTH_TABLE, SMALL_TABLE, SMALL_GLOBALS, SMOOTH_CURVE = 1.0, 0.1, 0.02, 0.05
TIE_TABLES, TIE_CURVES = 1.0, 0.3
PENALTY_SCALE, SMALL_CONDITIONS = 1 / 50, 0.02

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


def load_scenes(samples):
    """Load up to `samples` spots per raw, picking rare colours more often than common ones."""
    scenes = []
    for path in sorted(glob.glob(os.path.join(PAIRS, "*.npz"))):
        name = os.path.basename(path)[:-4]
        with np.load(path) as pair:
            usable = pair["ok"]
            body, look, group = (str(pair[key]) for key in ("body", "look", "group"))
            adaptive = bool(pair["adaptive"])
            source, target = pair["x"][usable].astype(np.float32), pair["y"][usable].astype(np.float32)
            native, white_balance = pair["native"][usable], pair["white_balance"]
        half = np.array(usable.shape) / 2
        edge = (((np.argwhere(usable) + 0.5 - half) ** 2).sum(1) / (half ** 2).sum()).astype(np.float32)
        cells = np.round(lab(torch.tensor(target)).numpy() / [8, 6, 6]).astype(int)
        _, cell, count = np.unique(cells, axis=0, return_inverse=True, return_counts=True)
        weight = count[cell.ravel()] ** -0.5
        pick = np.random.default_rng(zlib.crc32(name.encode())).choice(
            len(source), min(samples, len(source)), replace=False, p=weight / weight.sum())
        parts = (torch.tensor(part[pick]) for part in (source, target, edge))
        scenes.append(Scene(name, body, look, group, adaptive, *parts, native[pick], white_balance))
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


# --- Differentiable rendering, the twin of hncs.color.apply_look() -------------------------------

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


def apply_tone(prophoto, curve):
    """Hue-preserving tone curve, then conversion to linear sRGB."""
    def tone(x):
        (i, a), (j, b) = _nodes(encode(x) * (len(curve) - 1), len(curve))
        return decode(curve[i] * a + curve[j] * b)[:, None]

    high, low = prophoto.max(1)[0], prophoto.min(1)[0]
    position = (prophoto - low[:, None]) / (high - low).clamp_min(1e-9)[:, None]
    toned = tone(low) + position * (tone(high) - tone(low))
    return (toned @ _TO_SRGB.T).clamp(0, 1)


def render(table, curve, prophoto, encoded=True):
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
    rgb = value[:, None] * (1 - saturation[:, None] * torch.minimum(k, 4 - k).clamp(0, 1))

    return apply_tone(rgb, curve)


# --- The model -----------------------------------------------------------------------------------

class LookModel:
    def __init__(self):
        self.local = torch.zeros(HUES, SATURATIONS, VALUES, 3, requires_grad=True)
        self.globals = torch.zeros(6, requires_grad=True)
        self.steps = torch.zeros(CURVE_STEPS, requires_grad=True)

    @property
    def parameters(self):
        return [self.local, self.globals, self.steps]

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

    def penalty(self):
        around = torch.cat([self.local, self.local[:2]])  # hue wraps around
        roughness = ((torch.diff(around, 2, dim=0) ** 2).sum()
                     + (torch.diff(self.local, 2, dim=1) ** 2).sum()
                     + (torch.diff(self.local, 2, dim=2) ** 2).sum())
        return (SMOOTH_TABLE * roughness
                + SMALL_TABLE * (self.local ** 2).sum()
                + SMALL_GLOBALS * (self.globals ** 2).sum()
                + SMOOTH_CURVE * (torch.diff(self.steps[1:], 2) ** 2).sum())


def _tie(a, b):
    tables = ((a.local - b.local) ** 2).sum() + ((a.globals - b.globals) ** 2).sum()
    return TIE_TABLES * tables + TIE_CURVES * ((a.steps[1:] - b.steps[1:]) ** 2).sum()


class _Batch:
    """All scenes of one look. Every group counts equally, however many raws or spots it has."""

    def __init__(self, scenes):
        groups = [scene.group for scene in scenes]
        weight = torch.cat([torch.full((len(scene.source),), 1 / len(scene.source) / groups.count(scene.group))
                            for scene in scenes])
        self.weight = weight / weight.sum()
        self.source = torch.cat([scene.source for scene in scenes])
        self.target = lab(torch.cat([scene.target for scene in scenes]))
        self.edge = torch.cat([scene.edge for scene in scenes])
        self.scene = torch.repeat_interleave(torch.arange(len(scenes)),
                                             torch.tensor([len(scene.source) for scene in scenes]))
        self.conditions = torch.zeros(len(scenes), CONDITIONS, requires_grad=True)

    def loss(self, model):
        source = apply_conditions(self.source, self.edge, self.conditions[self.scene])
        rendered = render(model.table(), model.curve(), source)
        return ((self.weight * delta_e_94(lab(rendered), self.target)).sum()
                + SMALL_CONDITIONS * (self.conditions ** 2).mean())


def fit(scenes, steps=160):
    """Return {look: (table, curve)}."""
    scenes = [scene for scene in scenes if not scene.adaptive]
    missing = [look for look in LOOKS if look not in {scene.look for scene in scenes}]
    if missing:
        raise SystemExit(f"No raw files for {', '.join(missing)}. See docs/accuracy.md for where to get them.")
    models = {look: LookModel() for look in LOOKS}
    batches = {look: _Batch([scene for scene in scenes if scene.look == look]) for look in LOOKS}
    optimizer = torch.optim.Adam([
        {"params": [p for model in models.values() for p in model.parameters], "lr": 0.03},
        {"params": [batch.conditions for batch in batches.values()], "lr": 0.05},
    ])
    schedule = torch.optim.lr_scheduler.OneCycleLR(optimizer, [0.06, 0.08], total_steps=steps)
    for _ in range(steps):
        optimizer.zero_grad()
        loss = PENALTY_SCALE * _tie(*models.values())
        for look, model in models.items():
            loss = loss + batches[look].loss(model) + PENALTY_SCALE * model.penalty()
        loss.backward()
        optimizer.step()
        schedule.step()
    return {look: (model.table().detach().numpy(), model.curve().detach().numpy())
            for look, model in models.items()}


def main():
    scenes = [scene for scene in load_scenes(samples=2500) if not scene.adaptive]
    looks = fit(scenes, steps=350)
    path = os.path.join(os.path.dirname(hncs.__file__), "looks.npz")
    np.savez_compressed(path, **{f"{look}_{part}": value for look, parts in looks.items()
                                 for part, value in zip(("table", "curve"), parts)})
    print(f"Fitted on {len(scenes)} raws from {len({scene.group for scene in scenes})} shoots: {path}")


if __name__ == "__main__":
    main()
