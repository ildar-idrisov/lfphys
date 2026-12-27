# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S29's needle by theories.models.magnetic_needle: the numbers of the design's §5.0, §5.1, §5.3 part 1 (Oersted's
experiment, the wire across, the pivot, the swing) and the whole grids of Explore (288 points) and of lab part 1 (256): the
longest rest and the smallest margin of a decision at a stop."""
import argparse
import math

import numpy as np
from scipy.special import ellipk

from lfphys.core.em import magnetic_field as mf
from lfphys.core.em.geomagnetic import earth_field
from lfphys.theories.models import magnetic_needle as nd

DEG = 180 / math.pi
SITES = {"Moscow": (55.75, 37.62), "Nicosia": (35.17, 33.36)}
H = {k: earth_field(*v, 150.0, 2026.0)["H"] for k, v in SITES.items()}
PIVOT = nd.Pivot.holding(math.radians(1.3), H["Moscow"])
N50, N100 = nd.Needle(0.050), nd.Needle(0.100)


def bench(I, h, place="Moscow", leads="aside", turn=0.0, length=0.40):
    """The Earth's horizontal field and LD's rod (0.40 m, 4 mm) at the height h over the needle, turned by ``turn`` from the
    meridian, I towards the north, its return ``leads``: none, aside (0.5 m east), beside (1 cm), under (55 mm below)."""
    e = np.array([math.sin(turn), math.cos(turn), 0.0])
    o = np.array([math.cos(turn), -math.sin(turn), 0.0])
    a, b = [0, 0, h] - 0.5 * length * e, [0, 0, h] + 0.5 * length * e
    d = {"none": None, "aside": 0.5 * o, "beside": 0.01 * o, "under": np.array([0, 0, -0.055 - h])}[leads]
    path = [a, b] if d is None else [a, b, b + d, a + d]
    return mf.Field([mf.Uniform((0, H[place], 0)), mf.Filament(path, I, closed=d is not None, radius=0.002)])


def pair(a):
    return f"{a.lo * DEG:.1f}..{a.hi * DEG:.1f}" + ("" if a.stable else " (unstable)")


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    one = nd.torque(N50, mf.Uniform((0, H["Moscow"], 0)))
    print(f"horizontal field: Moscow {H['Moscow'] * 1e6:.3f}, Nicosia {H['Nicosia'] * 1e6:.3f} uT; the pivot {PIVOT.torque_per_moment * 1e6:.4f} uT, "
          f"dead band {PIVOT.dead_band(H['Moscow']) * DEG:.2f} / {PIVOT.dead_band(H['Nicosia']) * DEG:.2f} deg")
    w = nd.swing(N50, one, math.radians(60), duration=60.0, rtol=1e-12)
    T0 = N50.period(H["Moscow"])
    print(f"free swing at 60 deg: period {(w.turns[9][0] - w.turns[7][0]):.6f} s, (2/pi) K T0 {2 / math.pi * ellipk(0.25) * T0:.6f} s")

    print("\ndeflection (deg), current to the north, wire over the needle")
    for place in SITES:
        for N in (N50, N100):
            print(f"  {place}, {1e3 * N.length:.0f} mm; I = 1 2 3 5 10 20 A")
            for d in (0.015, 0.02, 0.03, 0.05, 0.1):
                print(f"    {1e3 * d:4.0f} mm: " + " ".join(f"{nd.tapped(N, bench(I, d, place)) * DEG:7.2f}" for I in (1, 2, 3, 5, 10, 20)))
    print("  H tan(phi) over mu0 I/(2 pi d), Moscow, 5 A, 50 mm needle, d = 2, 3, 5, 10 cm: " + " ".join(
        f"{H['Moscow'] * abs(math.tan(nd.tapped(N50, bench(5, d)))) / (2e-7 * 5 / d):.3f}" for d in (0.02, 0.03, 0.05, 0.1)))
    for N in (N50, N100):
        print(f"  H tan(phi) over the wire's B at the pivot, {1e3 * N.length:.0f} mm, 3 cm, 1 2 3 5 A: " + " ".join(
            f"{H['Moscow'] * abs(math.tan(nd.tapped(N, bench(I, 0.03)))) / abs(bench(I, 0.03).B((0, 0, 0))[0]):.3f}" for I in (1, 2, 3, 5)))
    print("  leads, 3 A, 3 cm, Moscow: " + ", ".join(f"{s} {nd.tapped(N50, bench(3, 0.03, leads=s)) * DEG:.2f}" for s in ("none", "aside", "under", "beside"))
          + f"; a wire of 200 m {nd.tapped(N50, bench(3, 0.03, leads='none', length=200.0)) * DEG:.2f}; under the needle, north {nd.tapped(N50, bench(3, -0.03)) * DEG:.2f}, "
          f"over, south {nd.tapped(N50, bench(-3, 0.03)) * DEG:.2f}")
    print("  a battery and lamps, 0.25 0.5 0.75 A: " + "; ".join(f"{p} {1e3 * d:.0f} mm " + " ".join(
        f"{-nd.tapped(N50, bench(I, d, p)) * DEG:.1f}" for I in (0.25, 0.5, 0.75)) for p in SITES for d in (0.01, 0.02)))

    print("\nbands of rest at 3 A, 3 cm")
    for name, dead in (("sharp", 0.2), ("5-6 swings", 1.3), ("worn", 5.0)):
        q = nd.Pivot.holding(math.radians(dead), H["Moscow"])
        r = nd.swing(N50, one, math.radians(30), q)
        print(f"  {name:10s} " + ", ".join(f"{p} {next(pair(r) for r in nd.rests(N50, bench(-3, 0.03, p), q) if r.stable)}" for p in SITES)
              + f"; from 30 deg {0.5 * (len(r.turns)):.1f} swings, {r.rest_time:.1f} s to rest at {r.rest * DEG:+.2f}")

    print("\nthe wire across the meridian (exactly), 3 cm, 50 mm needle")
    for place in SITES:
        for I in (3, -3, 5, -5):
            f = bench(I, 0.03, place, turn=math.pi / 2)
            print(f"  {place} {I:+d} A to the east: " + ", ".join(f"{e.angle * DEG:.1f}{'s' if e.stable else 'u'}" for e in nd.deflections(N50, f))
                  + f"; stiffness at north {-1e6 * nd.torque(N50, f).slope(0.0):.2f} uT/rad; rests " + ", ".join(pair(r) for r in nd.rests(N50, f, PIVOT)))
        a, b = 1.0, 20.0                                      # the current at which north stops being stable
        for _ in range(60):
            c = 0.5 * (a + b)
            a, b = (c, b) if nd.torque(N50, bench(-c, 0.03, place, turn=math.pi / 2)).slope(0.0) < 0 else (a, c)
        print(f"  {place}: north stops being stable at {a:.3f} A (a point needle under an endless wire {2 * math.pi * 0.03 * H[place] / mf.MU0:.3f})")
    print("  pushed past: " + ", ".join(f"{I} A {next(r.hi for r in nd.rests(N50, bench(-I, 0.03, turn=math.pi / 2), PIVOT) if r.hi > 0) * DEG:.1f}" for I in (3.34, 3.5, 4, 5, 10))
          + "; 3 A " + ", ".join(pair(r) for r in nd.rests(N50, bench(-3, 0.03, turn=math.pi / 2), PIVOT)))
    print("  laid 0, 1, 2, 5 deg off, current to the west: at rest from north / tapped from north")
    for I in (1, 2, 3, 4, 5):
        row = []
        for off in (0, 1, 2, 5):
            f = bench(-I, 0.03, turn=math.radians(90 + off))
            row.append(f"{nd.swing(N50, f, 0.0, PIVOT, duration=300.0).rest * DEG:+.1f} / {nd.tapped(N50, f) * DEG:+.1f}")
        print(f"    {I} A: " + "; ".join(row))
    print("    to the east, 2 deg off, tapped: " + ", ".join(f"{I} A {nd.tapped(N50, bench(I, 0.03, turn=math.radians(92))) * DEG:+.1f}" for I in (1, 2, 3, 5)))

    print("\nin time: 3 A at t = 0, 3 cm")
    for place in SITES:
        r = nd.swing(N50, bench(3, 0.03, place), 0.0, PIVOT)
        print(f"  {place}: rest {r.rest * DEG:.2f} deg after {r.rest_time:.2f} s; turns " + ", ".join(f"{t:.2f} s {a * DEG:.1f}" for t, a in r.turns[:5]) + f"; margin {r.margin:.1e}")

    print("\nthe grids (120 s): the longest rest, the smallest margins")
    lab = [(p, s, d, I, N) for p in ("Moscow",) for s in ("aside", "beside", "under", "across") for d in (0.02, 0.03, 0.05, 0.1)
           for I in (-5, -3, -2, -1, 1, 2, 3, 5) for N in (N50, N100)]
    explore = [(p, s, d, I, N) for p in SITES for s in ("over", "below", "across") for d in (0.02, 0.03, 0.05, 0.1)
               for I in (-5, -3, -1, 1, 3, 5) for N in (N50, N100)]
    for name, grid in (("Explore", explore), ("lab part 1", lab)):
        out = []
        for p, s, d, I, N in grid:
            f = bench(I, -d if s == "below" else d, p, s if s in ("beside", "under") else "aside", math.radians(92) if s == "across" else 0.0)
            r = nd.swing(N, f, 0.0, PIVOT)
            out.append((r.rest_time, r.margin, f"{p} {s} {1e3 * d:.0f} mm {I:+d} A {1e3 * N.length:.0f} mm", r))
        late = [o for o in out if o[0] is None]
        slow = max((o for o in out if o[0] is not None), key=lambda o: o[0])
        print(f"  {name}, {len(out)} points: not at rest after 120 s {len(late)}; the longest {slow[0]:.1f} s ({slow[2]})")
        for o in sorted(out, key=lambda o: o[1])[:4]:
            print(f"    margin {o[1]:.1e}: {o[2]}, rest {o[3].rest * DEG:.2f} deg after {o[3].rest_time:.2f} s")
