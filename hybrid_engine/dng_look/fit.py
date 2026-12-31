"""Fit the two Hasselblad looks (X1D and X2D II generation) with torch.

    python3 -m hybrid_engine.dng_look.fit        # rewrites looks.npz from the prepared pairs

Each look is a hue/sat/value table plus a tone curve, i.e. exactly what a DCP can hold. The
table is a handful of global terms plus a smoothed local residual, and the generations are
tied together by a penalty, so each borrows strength from the other where data is thin.
"""
import glob
import os
import zlib

import numpy as np
import torch

from hybrid_engine.dng_look import dng, prepare

GENERATIONS = ("x1d", "x2d")
NH, NS, NV, NT = 24, 7, 7, 28
SMOOTH, RIDGE, CURVE_SMOOTH, TIE, CURVE_TIE = 1.0, 0.1, 0.05, 1.0, 0.3
_P2S = torch.tensor(dng.PROPHOTO_TO_SRGB, dtype=torch.float32)
_S2X = torch.tensor(dng.SRGB_TO_XYZ, dtype=torch.float32)


def lab(linear_srgb):
    t = (linear_srgb @ _S2X.T) / _S2X.sum(1)
    f = torch.where(t > 0.008856, t.clamp_min(1e-6) ** (1 / 3), 7.787 * t + 16 / 116)
    return torch.stack([116 * f[:, 1] - 16, 500 * (f[:, 0] - f[:, 1]), 200 * (f[:, 1] - f[:, 2])], 1)


def _de94(a, b):
    d, c_b = a - b, b[:, 1:].norm(dim=1)
    d_c = torch.sqrt((a[:, 1:] ** 2).sum(1) + 1e-6) - c_b
    d_h2 = (d[:, 1] ** 2 + d[:, 2] ** 2 - d_c ** 2).clamp_min(0)
    return torch.sqrt(d[:, 0] ** 2 + (d_c / (1 + 0.045 * c_b)) ** 2 + d_h2 / (1 + 0.015 * c_b) ** 2 + 1e-4)


def _encode(x):
    return torch.where(x <= 0.0031308, 12.92 * x, 1.055 * x.clamp_min(1e-9) ** (1 / 2.4) - 0.055)


class Look:
    def __init__(self):
        self.local = torch.zeros(NH, NS, NV, 3, requires_grad=True)
        self.globals = torch.zeros(6, requires_grad=True)
        self.steps = torch.zeros(NT, requires_grad=True)
        self.params = [self.local, self.globals, self.steps]

    def table(self):
        s, v = torch.linspace(0, 1, NS)[None, :, None], torch.linspace(0, 1, NV)[None, None] - 0.5
        g, t = self.globals, self.local
        keep_neutral = (torch.arange(NS) > 0).float()[None, :, None]
        sat = torch.exp(t[..., 1] + g[0] + g[1] * (s - 0.5) + g[2] * v)
        val = torch.exp((t[..., 2] + g[3] * s + g[4] * s * v + g[5] * s * s) * keep_neutral)
        return torch.stack([t[..., 0] * 20, sat, val], -1)

    def curve(self):  # positive steps: monotone by construction
        y = torch.cat([torch.zeros(1), torch.cumsum(torch.exp(self.steps[1:]), 0)])
        return y / y[-1]

    def penalty(self):
        t = torch.cat([self.local, self.local[:2]], 0)
        rough = sum((torch.diff(t if d == 0 else self.local, 2, dim=d) ** 2).sum() for d in range(3))
        return (SMOOTH * rough + RIDGE * (self.local ** 2).sum() + 0.02 * (self.globals ** 2).sum()
                + CURVE_SMOOTH * (torch.diff(self.steps[1:], 2) ** 2).sum())


def render(table, curve, x, ev):
    """Torch twin of dng.apply_look() (tests check they agree)."""
    x = (x * 2 ** ev[:, None]).clamp(0, 1)
    v, lo = x.max(1)[0], x.min(1)[0]
    d = v - lo
    safe = d.clamp_min(1e-9)
    r, g, b = x.T
    h = torch.where(v == r, (g - b) / safe, torch.where(v == g, 2 + (b - r) / safe, 4 + (r - g) / safe)) % 6
    h, s = torch.where(d <= 1e-9, torch.zeros_like(h), h), d / v.clamp_min(1e-9)
    axes = []
    for pos, n, wrap in ((h / 6 * NH, NH, True), (s.clamp(0, 1) * (NS - 1), NS, False),
                         (_encode(v) * (NV - 1), NV, False)):
        i = pos.floor().long()
        i = i % n if wrap else i.clamp(0, n - 2)
        f = pos - pos.floor() if wrap else pos - i
        axes.append(((i, 1 - f), ((i + 1) % n, f)))
    delta = 0
    for i, a in axes[0]:
        for j, b_ in axes[1]:
            for k, c in axes[2]:
                delta = delta + (a * b_ * c)[:, None] * table[i, j, k]
    h, s, v = (h + delta[:, 0] / 60) % 6, (s * delta[:, 1]).clamp(0, 1), (v * delta[:, 2]).clamp(0, 1)
    k = torch.stack([(5 + h) % 6, (3 + h) % 6, (1 + h) % 6], 1)
    rgb = v[:, None] * (1 - s[:, None] * torch.minimum(k, 4 - k).clamp(0, 1))

    def tone(u):
        pos = _encode(u) * (NT - 1)
        i = pos.floor().long().clamp(0, NT - 2)
        e = curve[i] * (1 - pos + i) + curve[i + 1] * (pos - i)
        return torch.where(e <= 0.04045, e / 12.92, ((e + 0.055) / 1.055) ** 2.4)[:, None]
    hi, lo = rgb.max(1)[0], rgb.min(1)[0]
    pos = (rgb - lo[:, None]) / (hi - lo).clamp_min(1e-9)[:, None]
    return ((tone(lo) + pos * (tone(hi) - tone(lo))) @ _P2S.T).clamp(0, 1)


def load_pairs(per_scene):
    """{name: (x, y, scene group, generation, sample indices, raw path)}, rare colours favoured."""
    data = {}
    for path in sorted(glob.glob(os.path.join(prepare.PAIR_DIR, "*.npz"))):
        name = os.path.basename(path)[:-4]
        with np.load(path) as d:
            x, y, ok = d["x"], d["y"], d["ok"]
            generation, raw = str(d["generation"]), str(d["path"])
        x, y, where = x[ok].astype(np.float32), y[ok].astype(np.float32), np.flatnonzero(ok)
        cells = np.round(lab(torch.tensor(y)).numpy() / [8, 6, 6]).astype(int)
        _, inverse, count = np.unique(cells, axis=0, return_inverse=True, return_counts=True)
        weight = count[inverse.ravel()] ** -0.5
        pick = np.random.default_rng(zlib.crc32(name.encode())).choice(
            len(x), min(per_scene, len(x)), replace=False, p=weight / weight.sum())
        group = "X2DII_chart" if name.startswith("X2DII_B_313") else name  # one chart, shot as a burst
        data[name] = (torch.tensor(x[pick]), torch.tensor(y[pick]), group, generation, where[pick], raw)
    return data


def fit(data, names, steps=160):
    looks, batches = {g: Look() for g in GENERATIONS}, {}
    for gen in GENERATIONS:
        mine = [n for n in names if data[n][3] == gen]
        groups = [data[n][2] for n in mine]
        size = [len(data[n][0]) for n in mine]
        weight = torch.cat([torch.full((k,), 1 / k / groups.count(data[n][2])) for n, k in zip(mine, size)])
        batches[gen] = (torch.cat([data[n][0] for n in mine]), lab(torch.cat([data[n][1] for n in mine])),
                        torch.repeat_interleave(torch.arange(len(mine)), torch.tensor(size)),
                        weight / weight.sum(), torch.zeros(len(mine), requires_grad=True))
    optimizer = torch.optim.Adam([{"params": [p for g in GENERATIONS for p in looks[g].params], "lr": 0.03},
                                  {"params": [batches[g][4] for g in GENERATIONS], "lr": 0.05}])
    schedule = torch.optim.lr_scheduler.OneCycleLR(optimizer, [0.06, 0.08], total_steps=steps)
    a, b = looks.values()
    for _ in range(steps):
        optimizer.zero_grad()
        loss = (TIE * (((a.local - b.local) ** 2).sum() + ((a.globals - b.globals) ** 2).sum())
                + CURVE_TIE * ((a.steps[1:] - b.steps[1:]) ** 2).sum()) / 50
        for gen in GENERATIONS:
            x, y, scene, weight, ev = batches[gen]  # ev: one free exposure per scene
            out = render(looks[gen].table(), looks[gen].curve(), x, ev[scene])
            loss = loss + (weight * _de94(lab(out), y)).sum() + looks[gen].penalty() / 50 + 0.02 * (ev ** 2).mean()
        loss.backward()
        optimizer.step()
        schedule.step()
    return {g: (looks[g].table().detach(), looks[g].curve().detach()) for g in GENERATIONS}


def main():
    data = load_pairs(2500)
    looks = fit(data, list(data), steps=350)
    out = os.path.join(os.path.dirname(__file__), "looks.npz")
    np.savez_compressed(out, **{f"{g}_{part}": looks[g][i].numpy() for g in GENERATIONS
                                for i, part in enumerate(("table", "curve"))})
    print(f"{out}: fitted on {len(data)} raws, {len({d[2] for d in data.values()})} scenes")


if __name__ == "__main__":
    main()
