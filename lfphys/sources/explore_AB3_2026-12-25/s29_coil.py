# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The field of a wire, of loops and of a coil read by a Hall probe (AB3 design, S29): the engine's closed forms against LD's
measured tables (leaflets P3.3.4.1 and P3.3.4.2), then the bench: LD's coil 516 242 (30 turns, 80 mm, 8 ... 42 cm long) and the
axial B-sensor S 524 0382 (+-2 % of the reading and 0.5 % of the range), the right and the wrong ways of the lab."""
import argparse
import math

import numpy as np

from emag import MU0, Path, loop, segment_B, solenoid, turns

WIRE_I = [(0, 0.0), (2, .13), (4, .27), (6, .40), (8, .51), (10, .64), (12, .76), (14, .91), (16, 1.025), (18, 1.15), (20, 1.28)]
WIRE_S = [(0, 1.28), (1, .97), (2, .77), (3, .64), (4, .55), (5, .48), (6, .43), (7, .395), (8, .35), (9, .33), (10, .31), (15, .21),
          (20, .17), (25, .14), (30, .11), (40, .085)]
LOOP = {0.02: [(-10, .005), (-7.5, .015), (-5, .035), (-4, .06), (-3, .11), (-2.5, .14), (-2, .21), (-1.5, .33), (-1, .45), (-.5, .58),
               (0, .64), (.5, .58), (1, .46), (1.5, .32), (2, .22), (2.5, .15), (3, .1), (4, .05), (5, .035), (7.5, .01), (10, .005)],
        0.04: [(-10, .015), (-9, .02), (-8, .03), (-7, .04), (-6, .05), (-5, .08), (-4, .11), (-3, .16), (-2, .23), (-1, .29), (0, .32),
               (1, .3), (2, .24), (3, .17), (4, .11), (5, .08), (6, .05), (7, .04), (8, .025), (9, .02), (10, .015)],
        0.06: [(-9, .04), (-7.5, .06), (-6, .08), (-4.5, .11), (-3, .15), (-1.5, .19), (0, .21), (1.5, .19), (3, .15), (4.5, .11),
               (6, .07), (7.5, .05), (9, .03)]}
COIL_I = [(2, .52), (4, 1.02), (6, 1.52), (8, 1.96), (10, 2.48), (12, 2.94), (14, 3.46), (16, 3.96), (18, 4.49), (20, 4.98)]
COIL_L = [(8, 6.70), (10, 6.09), (15, 4.98), (20, 3.97), (25, 3.11), (30, 2.62), (35, 2.32), (40, 2.05)]


def coil(L, I, N=30, R=0.04):
    return turns(R, (np.arange(N) - (N - 1) / 2) * L / N, I)


def stat(name, m, c):
    m, c = np.array(m), np.array(c)
    d = m - c
    print(f"  {name:46s} measured - computed: mean {d.mean():+.4f}, rms {math.sqrt(np.mean(d * d)):.4f}, largest {d[np.argmax(abs(d))]:+.4f} mT; "
          f"the best scale {np.sum(m * c) / np.sum(c * c):.4f}")


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    print("(1) LD's measured tables against the closed forms (mT)")
    B = lambda r, I: 1e3 * segment_B([0, 0, -.2], [0, 0, .2], np.array([[r, 0, 0.0]]), I)[0, 1]
    stat("straight wire, B(I) at r = 3 mm", [b for _, b in WIRE_I], [B(3e-3, i) for i, _ in WIRE_I])
    stat("straight wire, B(s) at 20 A, r = s + 3 mm", [b for _, b in WIRE_S], [B((s + 3) * 1e-3, 20) for s, _ in WIRE_S])
    print("    s, mm: " + " ".join(f"{s}:{b:g}/{B((s + 3) * 1e-3, 20):.3f}" for s, b in WIRE_S))
    for R, t in LOOP.items():
        stat(f"loop 2R = {2e3 * R:.0f} mm, B(x) at 20 A (x in cm)", [b for _, b in t],
             [1e3 * loop(R, 20.0).B(np.array([0, 0, 1e-2 * x]))[2] for x, _ in t])
    zero = np.zeros(3)
    stat("coil 30 turns, 15 cm, B(I)", [b for _, b in COIL_I], [1e3 * coil(.15, i).B(zero)[2] for i, _ in COIL_I])
    stat("coil 30 turns, 20 A, B(L)", [b for _, b in COIL_L], [1e3 * coil(1e-2 * L, 20.).B(zero)[2] for L, _ in COIL_L])
    print("    L, cm: measured / 30 loops / sheet / mu0 N I/L: ")
    for L, b in COIL_L:
        c = 1e3 * coil(1e-2 * L, 20.).B(zero)[2]
        s = 1e3 * solenoid(.04, 1e-2 * L, 30, 20.).B(zero)[2]
        i = 1e3 * MU0 * 30 * 20 / (1e-2 * L)
        print(f"      {L:3d}: {b:.2f} / {c:.3f} / {s:.3f} / {i:.3f}   measured over computed {b / c:.3f}, over the long-coil formula {b / i:.3f}")
    A = np.array([[1e3 * MU0 * 30 * 20 / math.hypot(1e-2 * L, 2 * R0) for L, _ in COIL_L] for R0 in np.linspace(.03, .06, 301)])
    m = np.array([b for _, b in COIL_L])
    k = (A @ m) / np.sum(A * A, 1)
    e = np.sum((m - k[:, None] * A) ** 2, 1)
    i = int(np.argmin(e))
    print(f"    a free scale and radius: scale {k[i]:.3f}, R {1e3 * np.linspace(.03, .06, 301)[i]:.1f} mm, rms {math.sqrt(e[i] / 8):.3f} mT")

    print("\n(2) is a coil of loops a helix? 15 cm, 20 A: a helical polyline (200 chords a turn) with its return along the axis' side")
    n = 30 * 200
    p = np.linspace(-15, 15, n + 1)
    H = np.stack([.04 * np.cos(2 * math.pi * p), .04 * np.sin(2 * math.pi * p), p * .15 / 30], -1)
    P = np.vstack([H, [[.5, 0, .075], [.5, 0, -.075]]])
    b = Path(P, 20., closed=True).B(zero)
    c = coil(.15, 20.).B(zero)
    print(f"  centre: helix B_z {1e3 * b[2]:.4f} mT (loops {1e3 * c[2]:.4f}), across {1e3 * math.hypot(b[0], b[1]):.4f} mT")

    print("\n(3) the bench: B(x) along the axis at 10 A (sustained limit), mT")
    for L in (.10, .20, .40):
        x = np.array([0, .02, .04, .05, .08, .10, .12, .15, .20, .25, .30])
        b = 1e3 * coil(L, 10.).B(np.stack([0 * x, 0 * x, x], -1))[:, 2]
        print(f"  L {1e2 * L:.0f} cm: " + "  ".join(f"{1e2 * a:.0f} cm {v:.3f}" for a, v in zip(x, b)) + f"   end/centre {1e3 * coil(L, 10.).B(np.array([0, 0, L / 2]))[2] / b[0]:.4f}")
    print("  range +-10 mT: 0.05 mT + 2 %; +-30 mT: 0.15 mT + 2 %; the Earth's horizontal field 0.017 ... 0.030 mT")

    print("\n(4) mu0 from the lab: slope of B against I (0, 2 ... 10 A), read as B = mu0 (N/L) I, over the true mu0")
    I = np.arange(0, 11, 2.0)
    for nm, f in (("true field of the 30 loops", lambda b, i: b), ("probe turned 10 deg", lambda b, i: b * math.cos(math.radians(10))),
                  ("probe turned 30 deg", lambda b, i: b * math.cos(math.radians(30))), ("a tangential sensor in the axis", lambda b, i: 0 * b),
                  ("no zeroing: offset 0.3 mT, line through 0", lambda b, i: b + .3e-3)):
        row = []
        for L in (.10, .15, .20, .40):
            b = f(np.array([coil(L, i).B(zero)[2] for i in I]), I)
            s0 = np.sum(b * I) / np.sum(I * I) * L / 30 / MU0
            s1 = np.polyfit(I, b, 1)[0] * L / 30 / MU0
            row.append(f"L {1e2 * L:.0f} cm {s0:.3f} ({s1:.3f})")
        print(f"  {nm:44s} through 0 (with intercept): " + "  ".join(row))
    for d in (.01, .02, .04):
        b = coil(.10, 10.).B(np.array([0, 0, d]))[2] / coil(.10, 10.).B(zero)[2]
        r = coil(.10, 10.).B(np.array([d * .75, 0, 0]))[2] / coil(.10, 10.).B(zero)[2]
        print(f"  L 10 cm: probe {1e3 * d:.0f} mm off the centre along the axis {b:.4f}; {.75e3 * d:.1f} mm aside {r:.4f}")
    print("\n(5) the sensor's size: mean of B over 1 x 1 x 3 mm (assumption) against the point, at the coil's end (steepest): "
          f"{np.mean([coil(.10, 10.).B(np.array([0, 0, .05 + z]))[2] for z in np.linspace(-1.5e-3, 1.5e-3, 31)]) / coil(.10, 10.).B(np.array([0, 0, .05]))[2] - 1:+.1e}")


if __name__ == "__main__":
    main()
