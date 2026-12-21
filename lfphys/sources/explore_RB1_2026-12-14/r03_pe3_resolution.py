# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""RB1 R03, step P-E3 (review R-E3, finding E3-2): the far field's numerical resolution of set S1 with smooth faces,
contribution by contribution, over the energies and angles R03's world shows, and the threshold it implies.

kappa_far(theta, E) = eps(theta) / P_ABC(0) per energy (Sawant et al.'s normalisation, as the world), P_S = |A_S|^2,
A_S(theta) = ``line_spectrum.far_field`` of line 0 (w/2 + 1.5) with a raised-cosine taper of 4 wavelengths anchored at
the span's ends (the world's TAPER). Each contribution is the largest |d kappa_far| between two families (or two
read-outs of one family) over a band of energies and theta = 0 (the world's kappa_far(0, E)) or |theta| <= 30 (its
largest |kappa_far|), 45, 60 degrees:

  time step     E0 dt = 0.2, 0.1, 0.05, 0.025, 0.0125 (D20 .. D0125, ``r03_pe3_runs.py``): the order from the ratio of
                successive differences, the error of each step against the finest (+ the finest's own, by Richardson)
  span          X40's line read with spans +-18, 22, 26, 30 against +-34 (one run: the window and its layers fixed);
                F3's X32 against G0 (span 26 against 18 with the window); line 1 (w/2 + 4) against line 0
  taper         taper 2, 3, 6, 8 against 4, on D10 and on X40's +-34 line
  faces         G1w (the low face moved by lambda/8) against D10; F3's G1..G4 against G0
  grid          H16w (h = 1/16) against D10; F3's H10, H12, H16 against G0
  x layers, run length, packet start   F3's XW1, XW4, T15 against G0; F3's B7 against B5 (the packet taken back 7
                against 5 wavelengths: a start clear of the plate, as the world's)

Bands: E/E0 0.85..1.15 and 0.8..1.2 (the world's axis and curve for a long packet, sigma_z >= 1.5), 0.7..1.3 and
0.65..1.35 (a short packet's), 0.6..1.4; F3's runs hold 0.8..1.2 only. S1's packet is long (sigma_z = 2): at
0.6..0.7 and 1.3..1.4 its spectrum is in the tails (|F_E| < 10^-2 of the peak), so the outer bands are pessimistic for
S1 and indicative for a short packet.

Usage: python r03_pe3_resolution.py --mine <runs of r03_pe3_runs.py> [--f3 <F3's runs>] [--re3 <R-E3's runs>]
"""
from __future__ import annotations

import argparse
import json
import math
import os

import numpy as np

K0 = 2 * math.pi
CONFIGS = ["ABC", "AB", "BC", "AC", "A", "B", "C", "0"]
SIGN = {"ABC": 1, "AB": -1, "BC": -1, "AC": -1, "A": 1, "B": 1, "C": 1, "0": -1}
TH = np.arange(-60.0, 60.5, 1.0)
BANDS = [(0.85, 1.15), (0.8, 1.2), (0.7, 1.3), (0.65, 1.35), (0.6, 1.4)]
ANGLES = (0.0, 30.0, 45.0, 60.0)


def load(d, name):
    if d is None or not os.path.exists(os.path.join(d, name + ".npz")):
        return None
    return np.load(os.path.join(d, name + ".npz")), json.load(open(os.path.join(d, name + ".json")))


def kappa_far(run, line=0, span=None, taper=4.0):
    """{E/E0 (rounded): kappa_far over TH} of a stored family; ``span``: the half-length of the line read (None: the
    recorded span, the free width)."""
    from lfphys.core.quantum import line_spectrum as LS
    z, meta = run
    p = meta["params"]
    x = z["x"]
    half = float(x[-1]) if span is None else float(span)
    sel = np.abs(x) <= half + 1e-9
    xs = x[sel]
    w = LS.raised_cosine(xs, xs[0], xs[-1], taper)
    th = np.radians(np.concatenate([[0.0], TH]))
    out = {}
    for i, e in enumerate(z["energies"]):
        k = K0 * math.sqrt(e)
        P = {c: np.abs(LS.far_field(z[f"F{line}_{c}"][i][sel], xs, k, th, w)) ** 2 for c in CONFIGS}
        eps = sum(SIGN[c] * P[c] for c in CONFIGS)
        out[round(float(e), 6)] = eps[1:] / P["ABC"][0]
    del p
    return out


def diff_table(a, b):
    """{band: {angle: max |a - b|}} over the energies both hold (None where a band holds none)."""
    common = sorted(set(a) & set(b))
    E = np.array(common)
    D = np.array([a[e] - b[e] for e in common])
    out = {}
    for lo, hi in BANDS:
        m = (E >= lo - 1e-9) & (E <= hi + 1e-9)
        full = m.any() and E.min() <= lo + 1e-9 and E.max() >= hi - 1e-9
        out[(lo, hi)] = {t: (float(np.max(np.abs(D[np.ix_(m, np.abs(TH) <= t + 1e-9)]))) if full else None)
                         for t in ANGLES}
    return out


def row(label, tab):
    cells = []
    for b in BANDS:
        for t in ANGLES:
            v = tab[b][t]
            cells.append("    -    " if v is None else f"{v:9.1e}")
    return f"   {label:34s}" + " ".join(cells)


def header():
    h1 = "   " + " " * 34 + " ".join(f"{f'E {lo:g}-{hi:g}':^39s}" for lo, hi in BANDS)
    h2 = "   " + f"{'|theta| <=':34s}" + " ".join(f"{t:9.0f}" for _ in BANDS for t in ANGLES)
    return h1 + "\n" + h2


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mine", required=True)
    ap.add_argument("--f3", default=None)
    ap.add_argument("--re3", default=None)
    a = ap.parse_args()
    cache = {}
    T = {}  # the contributions' tables, for the budget

    def kf(d, name, **kw):
        key = (d, name, tuple(sorted(kw.items())))
        if key not in cache:
            r = load(d, name)
            cache[key] = None if r is None else kappa_far(r, **kw)
        return cache[key]

    runs = {n: load(a.mine, n) for n in ("D20", "D10", "D05", "D025", "D0125", "X40", "G1w", "H16w")}
    print("families (r03_pe3_runs.py): name, E0 dt, h, X, t_end, steps, seconds per closure run (4 processes on 4 "
          "CPUs), leftover")
    for n, r in runs.items():
        if r is None:
            print(f"   {n}: not available")
            continue
        m = r[1]
        rs = m["runs"]
        print(f"   {n:6s} dt {m['params']['dtE']:<7g} h {m['params']['h']:<7g} X {m['params']['X']:<5g} t_end "
              f"{m['t_end']:.4f} steps {rs['ABC']['steps']:6d}  {sum(v['seconds'] for v in rs.values()) / 8:7.1f} s  "
              f"norm left <= {max(v['norm_left'] for v in rs.values()):.1e}")
    base = kf(a.mine, "D10")
    g0 = kf(a.f3, "G0")
    if base is not None and g0 is not None:
        common = sorted(set(base) & set(g0))
        same = max(float(np.max(np.abs(base[e] - g0[e]))) for e in common)
        print(f"(0) D10 reproduces F3's G0 on their {len(common)} common energies: max |d kappa_far| = {same:.1e}")
    print("\n(1) the time step: kappa_far(dt) - kappa_far(dt/2), the order, the error of each step")
    print(header())
    steps = [("D20", 0.2), ("D10", 0.1), ("D05", 0.05), ("D025", 0.025), ("D0125", 0.0125)]
    have = [(n, dt) for n, dt in steps if kf(a.mine, n) is not None]
    for (n1, d1), (n2, d2) in zip(have, have[1:]):
        print(row(f"dt {d1:g} - {d2:g}", diff_table(kf(a.mine, n1), kf(a.mine, n2))))
    if len(have) >= 3:
        print("   order p from the least-squares ratio of successive differences (E 0.8-1.2, |theta| <= 60):")
        for (n1, _), (n2, _), (n3, _) in zip(have, have[1:], have[2:]):
            k1, k2, k3 = kf(a.mine, n1), kf(a.mine, n2), kf(a.mine, n3)
            E = [e for e in sorted(k1) if 0.8 - 1e-9 <= e <= 1.2 + 1e-9]
            u = np.concatenate([k1[e] - k2[e] for e in E])
            v = np.concatenate([k2[e] - k3[e] for e in E])
            ratio = float(u @ v / (v @ v))
            print(f"     {n1}/{n2}/{n3}: ratio {ratio:.3f} -> p = {math.log2(ratio):.3f}")
        fine = have[-1][0]
        n_prev = have[-2][0]
        kfine, kprev = kf(a.mine, fine), kf(a.mine, n_prev)
        # the finest step's own error by Richardson with p = 2 (Strang), added to each step's difference from it
        rich = {e: kfine[e] + (kfine[e] - kprev[e]) / 3.0 for e in kfine}
        print(f"   the error of each step against the Richardson limit from {n_prev}, {fine} (p = 2):")
        for n, dt in have:
            T[f"dt{dt:g}"] = diff_table(kf(a.mine, n), rich)
            print(row(f"error at E0 dt = {dt:g}", T[f"dt{dt:g}"]))
    r05 = kf(a.re3, "s4_dt05")
    d05 = kf(a.mine, "D05")
    if r05 is not None and d05 is not None:
        common = sorted(set(r05) & set(d05))
        print(f"   (R-E3's s4_dt05 against D05 on {len(common)} common energies: max |d| = "
              f"{max(float(np.max(np.abs(r05[e] - d05[e]))) for e in common):.1e})")

    print("\n(2) the line's span and taper")
    print(header())
    x40 = runs["X40"]
    if x40 is not None and base is not None:
        ref = kf(a.mine, "X40", span=34.0)
        for sp in (18.0, 22.0, 26.0, 30.0):
            T[f"span{sp:g}"] = diff_table(kf(a.mine, "X40", span=sp), ref)
            print(row(f"X40: span {sp:g} - 34", T[f"span{sp:g}"]))
        print(row("X40 span 18 - D10 (window 40 vs 24)", diff_table(kf(a.mine, "X40", span=18.0), base)))
        T["taper34"] = diff_table(kf(a.mine, "X40", span=34.0, taper=8.0), ref)
        print(row("X40 span 34: taper 8 - 4", T["taper34"]))
        print(row("X40 span 34: line 1 - line 0", diff_table(kf(a.mine, "X40", span=34.0, line=1), ref)))
    if base is not None:
        for tp in (2.0, 3.0, 6.0, 8.0):
            print(row(f"D10: taper {tp:g} - 4", diff_table(kf(a.mine, "D10", taper=tp), base)))
        print(row("D10: line 1 - line 0", diff_table(kf(a.mine, "D10", line=1), base)))
    if g0 is not None and kf(a.f3, "X32") is not None:
        print(row("F3 X32 - G0 (span 26 vs 18)", diff_table(kf(a.f3, "X32"), g0)))

    print("\n(3) the faces, the grid, the x layers, the run length, the packet's start")
    print(header())
    if runs["G1w"] is not None and base is not None:
        T["G1w"] = diff_table(kf(a.mine, "G1w"), base)
        print(row("G1w - D10 (low face + lambda/8)", T["G1w"]))
    if runs["H16w"] is not None and base is not None:
        T["H16w"] = diff_table(kf(a.mine, "H16w"), base)
        print(row("H16w - D10 (h 1/16 vs 1/8)", T["H16w"]))
    for n, what in (("G1", "low face +l/8"), ("G2", "low face +l/4"), ("G3", "high face +l/8"),
                    ("G4", "high face +l/4"), ("H10", "h 1/10"), ("H12", "h 1/12"), ("H16", "h 1/16"),
                    ("XW1", "x layers 1 E0"), ("XW4", "x layers 4 E0"), ("T15", "run 1.5 x"), ("Z2", "z layers 2 E0"),
                    ("Z10", "z layers 10 l"), ("P6", "z layers power 6")):
        r = kf(a.f3, n)
        if r is not None and g0 is not None:
            T[n] = diff_table(r, g0)
            print(row(f"F3 {n} - G0 ({what})", T[n]))
    b5, b7 = kf(a.f3, "B5"), kf(a.f3, "B7")
    if b5 is not None and b7 is not None:
        T["start"] = diff_table(b7, b5)
        print(row("F3 B7 - B5 (start 7 vs 5 l back)", T["start"]))


    # (5) the budget: the sum of the contributions (an upper bound: they are not assumed to cancel)
    parts = {"line": ["span18", "span30", "taper34"], "grid": ["H10", "H12", "H16", "H16w"],
             "faces": ["G1", "G2", "G3", "G4", "G1w"], "run length": ["T15"], "x layers": ["XW1", "XW4"],
             "start": ["start"]}
    if all(f"dt{d:g}" in T for d in (0.1, 0.05, 0.025)) and "span18" in T:
        print("\n(5) the budget per band and angle: the time step's error (Richardson) + the line's truncation (span "
              "18 against 34, + the reference's own: span 30 against 34 and taper 8 against 4 at span 34) + the grid "
              "(the largest of h 1/10, 1/12, 1/16 against 1/8) + the faces (the largest of the moves by lambda/8, "
              "lambda/4) + "
              "the run length (1.5 x) + the x layers + the packet's start; '-' where a band lacks a term's runs (F3's "
              "hold 0.8..1.2 only), the sum then over the terms present")
        print(header())

        def term(names, b, t):
            if names == ["span18", "span30", "taper34"]:
                v = [T[n][b][t] for n in names if n in T]
                return None if any(x is None for x in v) else sum(v)
            v = [T[n][b][t] for n in names if n in T and T[n][b][t] is not None]
            return max(v) if v else None

        rows = {}
        for name, names in parts.items():
            rows[name] = {b: {t: term(names, b, t) for t in ANGLES} for b in BANDS}
            print(row(name, rows[name]))
        for d in (0.1, 0.05, 0.025):
            tot = {b: {t: (None if T[f"dt{d:g}"][b][t] is None else T[f"dt{d:g}"][b][t]
                           + sum(rows[n][b][t] or 0.0 for n in parts)) for t in ANGLES} for b in BANDS}
            print(row(f"total at E0 dt = {d:g}", tot))
            print(row(f"  x 10 (a threshold)", {b: {t: (None if v is None else 10 * v) for t, v in tot[b].items()}
                                              for b in BANDS}))
    if base is not None:
        print("\n(4) D10's own max |kappa_far| in the same bands (for scale)")
        zero = {e: np.zeros_like(v) for e, v in base.items()}
        print(header())
        print(row("max |kappa_far| (D10)", diff_table(base, zero)))
        E = np.array(sorted(base))
        K = np.array([base[e] for e in E])
        for lo, hi in ((0.85, 1.15), (0.8, 1.2)):
            m = (E >= lo - 1e-9) & (E <= hi + 1e-9)
            t = np.abs(TH) <= 30.0 + 1e-9
            sub = np.abs(K[np.ix_(m, t)])
            print(f"   E {lo}-{hi}, |theta| <= 30: points with |kappa_far| below 1e-5 / 3e-5 / 1e-4: "
                  f"{(sub < 1e-5).mean():.3f} / {(sub < 3e-5).mean():.3f} / {(sub < 1e-4).mean():.3f} of {sub.size}")


if __name__ == "__main__":
    main()
