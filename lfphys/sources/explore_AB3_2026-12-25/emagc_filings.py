# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S29's filings by theories.models.iron_filings: the thresholds, a hop, the order round a wire after taps, how far the
picture reaches and what that hangs on, the Earth's field alone, a coil, and what a bar magnet does that the rods leave out."""
import argparse
import math

import numpy as np
from scipy.integrate import solve_ivp

from lfphys.core.em import magnetic_field as mf
from lfphys.theories.models import iron_filings as fi
from lfphys.theories.models.permanent_magnet import BarMagnet, MagnetMaterial, equilibrate


def order(B, taps, n=20000, seed=1, **kw):
    """The mean of cos 2θ of n rods in an even field B (T) in the card's plane."""
    return float(np.mean(fi.settle(mf.Uniform((B, 0, 0)), n, taps, seed=seed, **kw).order))


def reach(I, taps=30, **kw):
    """The distance (m) from a long wire with the current I (A) at which the order after ``taps`` falls to 1/2."""
    lo, hi = 1e-3, 1.0
    for _ in range(16):
        r = math.sqrt(lo * hi)
        lo, hi = (r, hi) if order(2e-7 * I / r, taps, 5000, **kw) > 0.5 else (lo, r)
    return math.sqrt(lo * hi)


def on_magnets(n=4000):
    """Which rods of a card 3 mm above the bars' faces (6 mm above their middle plane) would stand up or slide, for the magnets
    of the bench "Magnets": the school's bar alone and in pairs, the card 18 x 12 cm along and across the bars."""
    size, w = (0.006, 0.015, 0.060), 0.015
    across, along = ((0.0, 1.0, 0.0), (0.0, 0.0, 1.0)), ((0.0, 0.0, 1.0), (0.0, 1.0, 0.0))
    print("a card 3 mm above the bars' faces, 4000 rods, 30 taps: how many would stand up / slide / either; the farthest of them from the nearest bar, mm")
    print("                                          18 cm along the bars               12 cm along the bars")
    for name, nm in (("alnico5_cast", "AlNiCo"), ("ferrite_y30", "ferrite"), ("ndfeb_n42", "NdFeB")):
        a, = equilibrate(BarMagnet(size, MagnetMaterial.named(name)))
        sets = [("one bar", [a])]
        for g in (0.001, 0.005, 0.020, 0.100):
            for what, d, e, u in (("N to S", 0.06, 2, 1), ("N to N", 0.06, 2, -1), ("side by side, alike", w, 1, 1), ("side by side, opposite", w, 1, -1)):
                c = 0.5 * (d + g) * np.eye(3)[e]
                sets.append((f"{what}, {1e3 * g:.0f} mm", equilibrate([a.at(-c), a.at(c, axis=(0, 0, u))])))
        for what, bars in sets:
            out = []
            for axes in (along, across):
                f = mf.Field(bars)
                s = fi.settle(f, n, 30, centre=(0.006, 0, 0), axes=axes)
                slides = fi.drag(f, s.X, axes=axes) > 1
                off = np.min([np.linalg.norm(np.maximum(np.abs(s.X - b.centre)[:, 1:] - 0.5 * np.array(size)[1:], 0), axis=1) for b in bars], axis=0)
                either = s.stands | slides
                out.append(f"{np.mean(s.stands):5.0%} {np.mean(slides):5.0%} {np.mean(either):5.0%}  {1e3 * np.max(off[either]):3.0f}")
            print(f"  {nm + ', ' + what:39s}" + "         ".join(out))


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    f = fi.Filing()
    print("the least field that turns a rod without a tap, mT (length; aspect 3 4 8, mu 0.2 0.3 0.5 each)")
    for L in (0.5e-3, 1e-3, 2e-3):
        print(f"  {1e3 * L:.1f} mm: " + "  ".join(" ".join(f"{1e3 * fi.Filing(L, q, mu).threshold():.2f}" for mu in (0.2, 0.3, 0.5)) for q in (3, 4, 8)))
    print(f"  N of 4 : 1: {f.Na:.5f} + 2 x {f.Nb:.5f}; saturation (2.15 T) at B = {2.15 * f.Na:.3f} T; stands up above {1e3 * f.threshold() / math.sqrt(f.mu):.2f} mT")
    w = float(f.rate(0.4e-3))
    r = solve_ivp(lambda t, y: (y[1], -0.5 * w * w * math.sin(2 * y[0])), (0, 0.02), (1.2, 0.0), method="DOP853", rtol=1e-13, atol=1e-13)
    print(f"  a hop of 20 ms from 1.2 rad at 0.4 mT: {f.hop(1.2, 0.4e-3, 0.02):.10f}, DOP853 {r.y[0, -1]:.10f} rad")

    print("the order <cos 2 theta> round a long wire, 20 000 rods, at 3 5 10 20 30 50 mm")
    for I in (5, 10, 20):
        for taps in (0, 10, 30, 100):
            print(f"  {I:2d} A, {taps:3d} taps: " + " ".join(f"{order(2e-4 * I / d, taps):5.2f}" for d in (3, 5, 10, 20, 30, 50)))
    print(f"  the Earth's field alone (Moscow), 100 taps: {order(16.646e-6, 100):.3f}; the scatter of 1500 rods {1 / math.sqrt(3000):.3f}")
    print("the distance (mm) at which it is 1/2 after 30 taps, 5 / 10 / 20 A")
    for name, kw in (("1 mm, 4 : 1, mu 0.3, hop 20 ms", {}), ("0.5 mm, 3 : 1", {"filing": fi.Filing(0.5e-3, 3)}), ("2 mm, 8 : 1", {"filing": fi.Filing(2e-3, 8)}),
                     ("mu 0.2", {"filing": fi.Filing(mu=0.2)}), ("mu 0.5", {"filing": fi.Filing(mu=0.5)}),
                     ("hop 10 ms", {"hop": 0.010}), ("hop 40 ms", {"hop": 0.040}), ("spin 10 rad/s", {"spin": 10.0}), ("spin 20 rad/s", {"spin": 20.0}),
                     ("spin 50 rad/s", {"spin": 50.0})):
        print(f"  {name:32s} " + " / ".join(f"{1e3 * reach(I, **kw):.1f}" for I in (5, 10, 20)))

    print("LD's coil 516 242 (30 turns, 80 mm) 15 cm long at 20 A, 30 taps, a 5 mm square of 400 rods")
    from lfphys.core.em.induction import Winding                                     # noqa: E402
    coil = mf.Coil(Winding("circle", 0.040, 0.0, 0.150, 30), 20.0)
    for name, x, z in (("centre", 0, 0), ("end, on the axis", 0, 0.075), ("5 cm beyond the end", 0, 0.125), ("outside, r 6 cm, middle", 0.06, 0), ("outside, r 6 cm, end", 0.06, 0.075)):
        s = fi.settle(coil, 400, 30, size=(0.005, 0.005), centre=(x, 0, z), axes=((1, 0, 0), (0, 0, 1)))
        print(f"  {name:26s} {1e3 * np.linalg.norm(coil.B((x, 0, z))):.3f} mT, order {np.mean(s.order):.2f}")

    print("a rigid bar of J 0.9 T, 60 x 15 x 6 mm: the gradient's pull along the card over friction, the card in the bar's middle plane")
    bar = mf.Magnet(mf.Cuboid((0.006, 0.015, 0.060), 0.9))
    axes = ((0.0, 1.0, 0.0), (0.0, 0.0, 1.0))
    d = np.array([0.01, 0.02, 0.03, 0.05, 0.08])
    print("  before the pole, 1 2 3 5 8 cm: " + " ".join(f"{v:.2f}" for v in fi.drag(bar, np.stack([0 * d, 0 * d, 0.03 + d], -1), axes=axes)))
    print("  abreast of the middle        : " + " ".join(f"{v:.2f}" for v in fi.drag(bar, np.stack([0 * d, 0.0075 + d, 0 * d], -1), axes=axes)))
    on_magnets()
