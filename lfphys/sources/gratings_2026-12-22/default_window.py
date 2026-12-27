# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The default window of ``core.optics.gratings.solve`` (orders=None, widened on its own estimate; step E-FIX) against
explicit wide windows, and the default before it (every propagating order and 20 more), over 131 gratings, wavelengths
and polarisations: S38's aluminium lines, sinusoidal and lamellar reliefs in N-BK7 at 100, 300 and 600 lines/mm;
dielectric and silicon lamellar gratings; Granet's gold-like grating; aluminium gratings on aluminium and on glass.
Chosen gratings, with four fills: how the default does on others is in default_window_random.txt (review AB3-E-FIX F-1).
For each: the orders and the largest error of an efficiency of the old default, the orders, the estimate and the error
of the new one, the ratio error / estimate, the ratio of the CPU times, «same» where the two are equal bit for bit.
Then the published benchmarks by the new default. About half an hour on two cores.
Output: default_window.txt beside this script (run in Docker: python sources/gratings_2026-12-22/default_window.py)."""

import argparse
import math
import os
import time

import numpy as np

from lfphys.core.optics import gratings as G, materials as Mt

DEG = math.pi / 180
GOLD = np.sqrt(-44.9757 + 2.9524j)
PERIODS = (("100/mm", 10.0), ("300/mm", 10.0 / 3), ("600/mm", 10.0 / 6))


def cases():
    """(name, layers, period, wavelength, n_in, n_out, theta, pol, the reference's outermost order)."""
    n0 = Mt.index("schott_n_bk7", 632.8).real
    h_sin, h_lam = 1.841 * 0.6328 / (math.pi * (n0 - 1)), 0.6328 / (2 * (n0 - 1))
    for name, d in PERIODS:
        for lam in (400, 450, 500, 550, 600, 632.8, 650, 700):
            lay = G.lamellar(0.1, 0.5, Mt.index("al_rakic", lam), 1.0, shift=0.25)
            for pol in "ps":
                yield f"Al lines {name} {lam} nm", lay, d, lam / 1000, 1.0, Mt.index("schott_n_bk7", lam), 0.0, pol, 400
    for name, d in PERIODS:
        for lam in (400, 550, 632.8, 650, 700):
            ng = Mt.index("schott_n_bk7", lam)
            for prof, lay, ref in (("sinusoid", G.sinusoidal(h_sin, ng, 1.0, 32), 120),
                                   ("steps", G.lamellar(h_lam, 0.5, ng, 1.0, shift=0.25), 300)):
                for pol in "ps":
                    yield f"{prof} {name} {lam} nm", lay, d, lam / 1000, 1.0, ng, 0.0, pol, ref
    for pol in "ps":
        yield "glass lamellar", G.lamellar(0.6, 0.5, 1.5, 1.0), 1.0, 0.6, 1.0, 1.5, 0.2, pol, 300
        yield "silicon lamellar", G.lamellar(0.5, 0.37, 3.5, 1.0), 1.0, 1.55, 1.0, 1.45, 0.1, pol, 300
    n = 0.22 + 6.71j
    yield "Granet (n 0.22 + 6.71i)", G.lamellar(1.0, 0.5, n, 1.0), 1.0, 1.0, 1.0, n, 30 * DEG, "p", 500
    for pol, ref in (("s", 400), ("p", 500)):
        yield "Granet", G.lamellar(1.0, 0.5, GOLD, 1.0), 1.0, 1.0, 1.0, GOLD, 30 * DEG, pol, ref
    for lam in (0.5, 0.8):
        nal = Mt.index("al_rakic", lam * 1000)
        for f in (0.3, 0.62):
            for pol in "ps":
                yield f"Al on Al, fill {f}, {lam} um", G.lamellar(0.2, f, nal, 1.0), 1.0, lam, 1.0, nal, 0.3, pol, 500
                yield (f"Al on glass, fill {f}, {lam} um", G.lamellar(0.15, f, nal, 1.0, shift=0.1), 0.7, lam, 1.0, 1.5,
                       0.2, pol, 500)


def farthest(a, b):
    return max(abs(G.order(a, m, side) - G.order(b, m, side))
               for m in range(a["window"][0], a["window"][1] + 1) for side in "RT")


def timed(f):
    best, r = math.inf, None
    for _ in range(3):
        t0 = time.process_time()
        r = f()
        best = min(best, time.process_time() - t0)
        if best > 1.0:
            break
    return r, best


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "default_window.txt"))
    a = ap.parse_args()
    lines = []

    def p(s=""):
        print(s, flush=True)
        lines.append(s)

    p(f"tolerance {G.TOLERANCE:g}, first window +{G.MARGIN}, looking back {G.LOOK_BACK}, cap {G.MAX_ORDERS}")
    p(f"{'grating':34s} pol | {'old N':>5} {'error':>7} | {'new N':>5} {'estimate':>8} {'error':>7} err/est  CPU")
    worst, tot, n = {}, [0.0, 0.0], 0
    for name, lay, d, lam, nin, nout, th, pol, M in cases():
        args = (lay, d, lam, nin, nout, th, pol)
        ref = G.solve(*args, orders=M)
        first = G.solve(*args, tol=1e9)["window"]  # every tolerance met: the first window, the default before
        old, to = timed(lambda: G.solve(*args, orders=first))
        new, tn = timed(lambda: G.solve(*args))
        eo, en, q = farthest(old, ref), farthest(new, ref), new["truncation"]
        same = new["window"] == first and all(np.array_equal(new[k], old[k]) for k in ("R", "T", "r", "t"))
        p(f"{name:34s} {pol}   | {old['orders'].size:5d} {eo:7.1e} | {new['orders'].size:5d} {q:8.1e} {en:7.1e} "
          f"{en / q:7.2f} {tn / to:5.1f}{'  same' if same else ''}{'' if new['converged'] else '  NOT CONVERGED'}")
        for key, x in ((f"error, old, {pol}", eo), (f"error, new, {pol}", en), ("error/estimate", en / q),
                       ("error/estimate where the error is above 1e-4", en / q if en > 1e-4 else 0.0)):
            worst[key] = max(worst.get(key, 0.0), x)
        n += 1
        if same:
            tot[0] += to
            tot[1] += tn
    p(f"{n} cases; the largest: " + "; ".join(f"{k} {v:.2g}" for k, v in worst.items()))
    p(f"CPU of the cases whose first window is enough: {tot[1] / tot[0]:.2f} times that of one solve")
    p("\nthe published benchmarks by the default window")

    def rods(k):
        out = []
        for j in range(k):
            w = 0.3 * math.sqrt(1 - (2 * (-0.2 + 0.4 * (j + 0.5) / k) / 0.4) ** 2) / 0.8
            out.append(G.Layer(0.4 / k, 1.0, ((0.5 - w, 0.5 + w, 1.4),)))
        return out

    nal = 4.2 + 21.5j
    gold = (G.lamellar(1.0, 0.5, GOLD, 1.0), 1.0, 1.0, 1.0, GOLD, 30 * DEG)
    marks = [("Granet, p: R0", gold + ("p",), (0, "R"), 0.8484781),
             ("Granet, s: R-1", gold + ("s",), (-1, "R"), 0.7342789)]
    marks += [(f"elliptic rods, 160 slices, {pol}: T0", (rods(160), 0.8, 0.6, 1.0, 1.0, 20 * DEG, pol), (0, "T"), v)
              for pol, v in (("s", 0.2070), ("p", 0.8187))]
    marks += [(f"Al sinusoid, {k} slices, {pol}: R-1",
               (G.sinusoidal(0.1, nal, 1.0, k), 0.4, 0.3, 1.0, nal, 10 * DEG, pol), (-1, "R"), v)
              for k, pol, v in ((160, "s", 0.5204), (10, "p", 0.4320), (20, "p", 0.4320), (40, "p", 0.4320))]
    for name, args, (m, side), v in marks:
        t0 = time.process_time()
        r = G.solve(*args)
        x = G.order(r, m, side)
        p(f"{name:38s} {x:.5f}, published {v:.5f} ({x - v:+.1e}); {r['orders'].size} orders, estimate "
          f"{r['truncation']:.1e}, converged {r['converged']}, {time.process_time() - t0:.1f} s CPU")
    with open(a.out, "w") as f:
        f.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
