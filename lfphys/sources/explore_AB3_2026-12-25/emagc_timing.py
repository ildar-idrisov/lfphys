# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""CPU time of E-MAG-C on S29's points: the states and forces of two bars, a whole picture of "Magnets" (two states, the
force, a map every 4 mm, 1500 filings, 27 lines), the filings of "Field pictures", the needle's 288 + 256 runs. CPU seconds of
the process, all its threads."""
import argparse
import math
import time

import numpy as np

from emagc_magnets import SIZE, bar, equilibrate, pole_to_pole, pull
from emagc_needle import N50, N100, PIVOT, SITES, bench
from lfphys.core.em import magnetic_field as mf
from lfphys.theories.models import iron_filings as fi
from lfphys.theories.models import magnetic_needle as nd


def cpu(f, n=3):
    """The least of n runs' CPU time (s), and the last result."""
    best = math.inf
    for _ in range(n):
        t = time.process_time()
        r = f()
        best = min(best, time.process_time() - t)
    return best, r


def pole_seeds(field, x, z, n):
    """n places across the pole's width (y) at the height z, equal fluxes between them in the bar's middle plane."""
    y = np.linspace(-0.5 * SIZE[1] + 1e-4, 0.5 * SIZE[1] - 1e-4, 201)
    b = np.abs(field.B(np.stack([x + 0 * y, y, z + 0 * y], -1))[:, 2])
    c = np.concatenate([[0], np.cumsum(0.5 * (b[1:] + b[:-1]) * np.diff(y))])
    y = np.interp((np.arange(n) + 0.5) / n * c[-1], c, y)
    return np.stack([x + 0 * y, y, z + 0 * y], -1)


def picture(p):
    f = mf.Field(p)
    y, z = np.meshgrid(np.arange(-0.060, 0.0601, 0.004), np.arange(-0.120, 0.1201, 0.004))
    card = 0.006
    f.B(np.stack([0 * y + card, y, z], -1), "nan")
    fi.settle(f, 1500, 30, size=(0.12, 0.24), centre=(card, 0, 0), axes=((0, 1, 0), (0, 0, 1)))
    ends = [b.centre[2] + s * 0.03005 for b in p for s in (-1, 1)]
    seeds = np.concatenate([pole_seeds(f, 0.0, v, 7) for v in ends])[:27]
    out = np.sign(f.B(seeds)[:, 2]) != np.sign(np.repeat([s for _ in p for s in (-1, 1)], 7)[:27])
    n = 0
    for sense in (False, True):
        s = seeds[out == sense]
        if len(s):
            n += sum(len(q.X) for q in mf.field_line(f, s, 0.3, both=sense, tol=1e-5, max_turn=0.3))
    return n


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    for cells in ((4, 8, 48), (6, 12, 72)):
        t1, (a,) = cpu(lambda: equilibrate(bar("alnico5_cast", cells=cells)))
        t2, p = cpu(lambda: pole_to_pole(a, a, 0.01, -1))
        t3, _ = cpu(lambda: pull(p[1], p[0]))
        t4, _ = cpu(lambda: picture(p), 1)
        print(f"cells {cells}: a bar {t1:.3f} s, two pole to pole {t2:.3f}, their force {t3:.3f}, the picture {t4:.2f}; "
              f"a point after 1 mm {2 * t2 + t3 + t4:.2f} s")
    a, = equilibrate(bar("alnico5_cast"))
    t, _ = cpu(lambda: equilibrate([a, a.at((0.02, 0.013, 0.05), axis=(0.3, 0.2, 0.9))]), 1)
    print(f"two bars askew, no mirror plane (3072 cells one by one): {t:.1f} s")
    w = mf.Filament([(0, 0, -0.5), (0, 0, 0.5)], 20.0, radius=0.002)
    for taps in (0, 30, 100):
        t, _ = cpu(lambda: fi.settle(w, 1500, taps))
        print(f"1500 filings round a wire, {taps} taps: {1e3 * t:.1f} ms")
    grid = [(p, side * d, turn, I, N) for p in SITES for side, turn in ((1, 0), (-1, 0), (1, 92)) for d in (0.02, 0.03, 0.05, 0.1)
            for I in (-5, -3, -1, 1, 3, 5) for N in (N50, N100)]
    T = [cpu(lambda: nd.swing(N, bench(I, h, p, turn=math.radians(turn)), 0.0, PIVOT).at(np.arange(0, 120, 0.05)), 1)[0] for p, h, turn, I, N in grid]
    print(f"Explore's needle, {len(T)} runs of 120 s with 2400 places each: {sum(T):.1f} s, the longest {max(T):.2f} s")
    grid = [(s, d, I, N) for s in ("aside", "beside", "under", "across") for d in (0.02, 0.03, 0.05, 0.1) for I in (-5, -3, -2, -1, 1, 2, 3, 5) for N in (N50, N100)]
    T = [cpu(lambda: nd.swing(N, bench(I, d, leads="aside" if s == "across" else s, turn=math.radians(92) if s == "across" else 0.0), 0.0, PIVOT), 1)[0] for s, d, I, N in grid]
    print(f"lab 1's needle, {len(T)} runs: {sum(T):.1f} s, the longest {max(T):.2f} s")
