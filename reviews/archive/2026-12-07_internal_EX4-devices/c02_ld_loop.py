# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""C02 (review R-E4a): LD's loop (instruction sheet 562 11, «Hysteresis curve of the U core with yoke») digitised a
second, independent way — from a 1200 dpi raster of the page (poppler's pdftoppm), not from the vector outlines — and
compared with ``iron_core.LD_LOOP`` and with the fitted model ``LD_CELLS``.

Method: the axes are the longest dark row and column; the ticks (every 100 A/m and 0.1 T) give the scales by least
squares; each branch's centre line per pixel row is the middle of its dark run, tracked from a seed row (the nearest
run within 40 px), the axes' bands masked. Rows with |B| ≤ 0.85 T only (above, the branches run nearly horizontally
and merge in a row's runs).

Inputs: the raster ``ldfig-1.pgm`` made by run.sh: pdftoppm -r 1200 -gray -x 700 -y 8950 -W 4250 -H 3330
56211e.pdf ldfig  (the sheet as downloaded, sha256 600bc0739b6de815…).
Run: ./drun.sh c02 python /lf/reviews/2026-12-07_internal_EX4-devices/c02_ld_loop.py --pgm /src/ldfig-1.pgm
"""
import argparse

import numpy as np

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--pgm", required=True, help="the 1200 dpi grey raster of the figure (binary PGM)")
args = ap.parse_args()

from lfphys.theories.models import iron_core as ic  # noqa: E402


def read_pgm(path):
    with open(path, "rb") as f:
        data = f.read()
    parts, pos = [], 0
    while len(parts) < 4:
        while data[pos:pos + 1].isspace():
            pos += 1
        if data[pos:pos + 1] == b"#":
            pos = data.index(b"\n", pos) + 1
            continue
        end = pos
        while not data[end:end + 1].isspace():
            end += 1
        parts.append(data[pos:end])
        pos = end
    pos += 1
    w, h = int(parts[1]), int(parts[2])
    return np.frombuffer(data[pos:pos + w * h], np.uint8).reshape(h, w)


img = read_pgm(args.pgm)
dark = img < 128
H_, W_ = dark.shape


def longest_run(v):
    best = cur = 0
    for b in v:
        cur = cur + 1 if b else 0
        best = max(best, cur)
    return best


row_len = np.array([longest_run(r) for r in dark])
col_len = np.array([longest_run(c) for c in dark.T])


def axis_band(lengths, size):
    """The band of long dark runs nearest the raster's middle (the figure's frame lines are long too)."""
    idx = np.nonzero(lengths >= 0.5 * lengths.max())[0]
    groups, cur = [], [idx[0]]
    for i in idx[1:]:
        if i - cur[-1] <= 1:
            cur.append(i)
        else:
            groups.append(cur)
            cur = [i]
    groups.append(cur)
    return np.array(min(groups, key=lambda g: abs(np.mean(g) - size / 2)))


ax_rows = axis_band(row_len, H_)
ax_cols = axis_band(col_len, W_)
y0 = ax_rows.mean()
x0 = ax_cols.mean()
half_r, half_c = (ax_rows.max() - ax_rows.min() + 1) / 2, (ax_cols.max() - ax_cols.min() + 1) / 2
print(f"raster {W_}×{H_}; H axis at row {y0:.1f} (±{half_r:.1f}), B axis at column {x0:.1f} (±{half_c:.1f})")


def clusters(idx):
    out, cur = [], [idx[0]]
    for i in idx[1:]:
        if i - cur[-1] <= 2:
            cur.append(i)
        else:
            out.append(np.mean(cur))
            cur = [i]
    out.append(np.mean(cur))
    return np.array(out)


# ticks: dark pixels just off the axis (8–20 px beyond its band), both sides, in columns (H) / rows (B)
off = int(half_r) + 8
band = dark[int(y0) - off - 12:int(y0) - off, :].any(axis=0) & dark[int(y0) + off:int(y0) + off + 12, :].any(axis=0)
tx = clusters(np.nonzero(band)[0])
tx = tx[np.abs(tx - x0) > 3 * half_c]
off = int(half_c) + 8
bandB = dark[:, int(x0) - off - 12:int(x0) - off].any(axis=1) & dark[:, int(x0) + off:int(x0) + off + 12].any(axis=1)
ty = clusters(np.nonzero(bandB)[0])
ty = ty[np.abs(ty - y0) > 3 * half_r]
sx = np.median(np.diff(np.sort(tx)))
sy = np.median(np.diff(np.sort(ty)))
kx = np.round((tx - x0) / sx)
ky = np.round((ty - y0) / sy)
px_per_100 = float(np.sum(kx * (tx - x0)) / np.sum(kx * kx))
px_per_01 = float(np.sum(ky * (ty - y0)) / np.sum(ky * ky))
for _ in range(3):     # drop marks that are not ticks (the labels' strokes), refit
    okx = np.abs((tx - x0) - kx * px_per_100) < 5
    oky = np.abs((ty - y0) - ky * px_per_01) < 5
    tx, kx, ty, ky = tx[okx], kx[okx], ty[oky], ky[oky]
    px_per_100 = float(np.sum(kx * (tx - x0)) / np.sum(kx * kx))
    px_per_01 = float(np.sum(ky * (ty - y0)) / np.sum(ky * ky))
rx = (tx - x0) - kx * px_per_100
ry = (ty - y0) - ky * px_per_01
print(f"H ticks {len(tx)} (k {int(kx.min())}…{int(kx.max())}): {px_per_100:.3f} px per 100 A/m, residual max "
      f"{np.max(np.abs(rx)):.2f} px; B ticks {len(ty)} (k {int(ky.min())}…{int(ky.max())}): {px_per_01:.3f} px per "
      f"0.1 T, residual max {np.max(np.abs(ry)):.2f} px")


def H_of(x):
    return (x - x0) / px_per_100 * 100.0


def B_of(y):
    return -(y - y0) / px_per_01 * 0.1


def row_of(B):
    return y0 - B / 0.1 * px_per_01


mask = dark.copy()
mask[int(y0 - half_r - 2):int(y0 + half_r + 3), :] = False
mask[:, int(x0 - half_c - 2):int(x0 + half_c + 3)] = False
lim = int(10.0 * px_per_100)           # the plotting area: |H| ≤ 1000 A/m (the frame and the outer labels outside)
mask[:, :max(0, int(x0) - lim)] = False
mask[:, int(x0) + lim:] = False


def runs(row):
    r = mask[row]
    d = np.diff(np.concatenate([[0], r.astype(int), [0]]))
    s, e = np.nonzero(d == 1)[0], np.nonzero(d == -1)[0]
    return [(a, b) for a, b in zip(s, e) if b - a >= 3]


def track(B_seed, x_seed, B_end):
    y_a, y_b = int(round(row_of(B_seed))), int(round(row_of(B_end)))
    step = 1 if y_b > y_a else -1
    pts, x = [], x_seed
    for y in range(y_a, y_b, step):
        rr = runs(y)
        if not rr:
            continue
        c = np.array([(a + b - 1) / 2 for a, b in rr])
        k = int(np.argmin(np.abs(c - x)))
        if abs(c[k] - x) > 40:
            continue
        w = rr[k][1] - rr[k][0]
        if w > 60:                     # a merged or flat run: not a centre line
            continue
        x = c[k]
        pts.append((B_of(y), H_of(x)))
    return np.array(pts)


def seed(B, which):
    rr = runs(int(round(row_of(B))))
    c = sorted((a + b - 1) / 2 for a, b in rr)
    # the labels («0,5», «B/T») lie left of the B axis: the curves are the rightmost runs
    return c[0] if which == "left" else (c[-1] if which == "right" else c[-2])


branches = {
    "descending": np.vstack([track(-0.85, seed(-0.85, "left"), 0.85)]),
    "ascending": np.vstack([track(-0.85, seed(-0.85, "right"), 0.85)]),
    "initial": track(0.6, seed(0.6, "middle"), 0.02),
}
for nm in branches:
    b = branches[nm]
    branches[nm] = b[np.argsort(b[:, 0])]


def at(b, B):
    return float(np.interp(B, b[:, 0], b[:, 1]))


def drawn(name):
    p = np.asarray(ic.LD_LOOP[name], float)
    return p[np.argsort(p[:, 0])]


print("\n== this digitisation against LD_LOOP (H at the same B; rows with |B| ≤ 0.85 T, or 0.03–0.6 T on the initial "
      "curve)")
for nm, (lo, hi) in (("descending", (-0.85, 0.85)), ("ascending", (-0.85, 0.85)), ("initial", (0.03, 0.6))):
    p = drawn(nm)
    sel = (p[:, 0] >= lo) & (p[:, 0] <= hi) & (np.abs(p[:, 0]) > 0.012)
    mine = np.array([at(branches[nm], B) for B in p[sel, 0]])
    d = mine - p[sel, 1]
    print(f"{nm:10s}: {sel.sum():3d} points, H difference mean {d.mean():+.2f}, rms {np.sqrt(np.mean(d * d)):.2f}, "
          f"max {np.max(np.abs(d)):.2f} A/m (resolution stated 3.4 A/m)")

print("\n== coercivity, remanence, µr at 120 A/m")
for nm in ("descending", "ascending"):
    b = branches[nm]
    near = (np.abs(b[:, 0]) > 0.005) & (np.abs(b[:, 0]) < 0.05)        # outside the H axis's masked band
    c = np.polyfit(b[near, 0], b[near, 1], 2)
    nearH = (np.abs(b[:, 1]) > 6) & (np.abs(b[:, 1]) < 25)             # outside the B axis's masked band
    cb = np.polyfit(b[nearH, 1], b[nearH, 0], 2)
    print(f"{nm:10s}: Hc {c[-1]:+.1f} A/m, Br {cb[-1]:+.4f} T (quadratic through the rows beside the axes)")
bi = branches["initial"]
B120 = float(np.interp(120.0, bi[:, 1], bi[:, 0]))
print(f"initial curve: B({120} A/m) = {B120:.4f} T, µr = {B120 / (ic.MU0 * 120):.0f} (code: drawn 2539, sheet "
      f"«approx. 2200»)")
mu = bi[:, 0] / (ic.MU0 * bi[:, 1])
ok = bi[:, 1] > 30
k = int(np.argmax(np.where(ok, mu, 0)))
print(f"largest µr on the digitised initial curve: {mu[k]:.0f} at {bi[k, 1]:.1f} A/m (code: 2577 at 106.5 A/m)")

print("\n== the fitted model (LD_CELLS) against this digitisation, |B| ≤ 0.85 T")
m = ic.ld_material()
Hm = ic.LD_LOOP_HM
for nm in ("descending", "ascending", "initial"):
    b = branches[nm]
    Bm = m.branch(nm, b[:, 1], Hm)
    d = Bm - b[:, 0]
    print(f"{nm:10s}: {len(b)} rows, B residual rms {np.sqrt(np.mean(d * d)):.4f} T, max {np.max(np.abs(d)):.4f} T "
          f"(code's LD_FIT on LD_LOOP: rms 0.0052/0.0054/0.0126)")

print("\n== loop area between B = −0.85 and +0.85 T (∮H dB over that band), this digitisation vs LD_LOOP vs model")
Bg = np.linspace(-0.85, 0.85, 3401)
mine = np.trapezoid(np.interp(Bg, branches["ascending"][:, 0], branches["ascending"][:, 1])
                    - np.interp(Bg, branches["descending"][:, 0], branches["descending"][:, 1]), Bg)
pa, pd = drawn("ascending"), drawn("descending")
theirs = np.trapezoid(np.interp(Bg, pa[:, 0], pa[:, 1]) - np.interp(Bg, pd[:, 0], pd[:, 1]), Bg)
Hg = np.linspace(-Hm, Hm, 40001)
Ba, Bd = m.branch("ascending", Hg, Hm), m.branch("descending", Hg, Hm)
model = np.trapezoid(np.interp(Bg, Ba, Hg) - np.interp(Bg, Bd, Hg), Bg)
print(f"raster {mine:.1f} J/m3, LD_LOOP {theirs:.1f} J/m3, model {model:.1f} J/m3")
