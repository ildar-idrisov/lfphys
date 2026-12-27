# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""M5: a solved map as a source. (a) two pairs of Magnadur slabs without iron: the map of core.em.magnetostatics on grids of 3, 1.5, 0.75 mm
against the closed form of the cuboids, linear and cubic; (b) with the yoke: each grid against one twice as fine; (c) the growth of the cells
away from the parts; (d) with the yoke, 1.5 against 0.75 mm by region of the gap, for two slabs a side and for the motor's one."""
import argparse, math, sys, time
from pathlib import Path
import numpy as np
from lfphys.core.em import magnetic_field as mf
_A = argparse.ArgumentParser(description=__doc__)
_A.add_argument("--design", default=str(Path(__file__).parent), help="the folder with the designs' prototypes (s30_common.py)")
_A = _A.parse_args()
sys.path.insert(0, _A.design)
import s30_common as S
half = .15
y_ = np.linspace(-half, half, 601); L = np.stack([0 * y_, y_, 0 * y_], -1)
rng = np.random.default_rng(1); V = rng.uniform(-1, 1, (4000, 3)) * [.008, .025, .010]
k = mf.Cuboid((.040, .025, .012), .20)
exact = mf.Field([mf.Magnet(k, (s * .019, 0, 0), (1, 0, 0), side=(0, 1, 0)) for s in (1, -1)])
wire = mf.Filament([[0, -half, 0], [0, half, 0]], 1.0)
sym = {"x": "normal", "y": "tangential"}
def maps(iron, h):
    t = time.time(); y = S.Yoke(h=h, iron=iron); box = ((0, 0, -.03), (y.gap / 2, .25, .03))
    return {m: mf.FieldMap.from_solution(y.sol, *box, sym, method=m) for m in ("linear", "cubic")}, y.grid.n_nodes, time.time() - t
def cmp(name, A, B, B0):
    d = lambda P: np.linalg.norm(A.B(P) - B.B(P), axis=1)
    I = lambda F: -1e3 * mf.force_on_current(wire, F, rtol=1e-6).F[2]
    print(f"  {name:44s} on the wire's line {np.max(d(L)) / B0:.2e}; in the middle of the gap (+-8, 25, 10 mm) largest {np.max(d(V)) / B0:.2e}, rms {math.sqrt(np.mean(d(V) ** 2)) / B0:.2e}; int B dy {I(A):.4f} / {I(B):.4f}", flush=True)
B0 = exact.B((0, 0, 0))[0]
print("(a) without iron, against the closed form")
for h in (.003, .0015, .00075):
    M, n, t = maps(False, h)
    for m in M: cmp(f"h {1e3 * h} mm ({n} nodes, {t:.0f} s) {m}", M[m], exact, B0)
print("(b) the yoke, a grid against the next")
last = None
for h in (.003, .0015, .00075):
    M, n, t = maps(True, h)
    if last:
        for m in M: cmp(f"{1e3 * h0} against {1e3 * h} mm ({n} nodes, {t:.0f} s) {m}", last[m], M[m], M[m].B((0, 0, 0))[0])
    last, h0 = M, h
print("(c) the cells' growth away from the parts (the design's 1.3): without iron against the closed form, the yoke's integral")
for h, g, box_ in ((.0015, 1.3, .35), (.0015, 1.15, .35), (.0015, 1.15, .5), (.001, 1.15, .5), (.001, 1.1, .5)):
    out = []
    for iron in (False, True):
        y = S.Yoke(h=h, iron=iron, growth=g, box=box_)
        M = {m: mf.FieldMap.from_solution(y.sol, (0, 0, -.03), (y.gap / 2, .25, .03), sym, method=m) for m in ("linear", "cubic")}
        I = {m: -1e3 * mf.force_on_current(wire, M[m], rtol=1e-6).F[2] for m in M}
        if not iron: out.append(", ".join(f"{m} line {np.max(np.linalg.norm(M[m].B(L) - exact.B(L), axis=1)) / B0:.2e} int {I[m] / 1.55541 - 1:+.2e}" for m in M))
        else: out.append("yoke: B0 %.2f mT, " % (1e3 * M["cubic"].B((0, 0, 0))[0]) + ", ".join(f"{m} int {I[m]:.4f}" for m in M))
    print(f"  h {1e3 * h} mm, growth {g}, box {box_} ({y.grid.n_nodes} nodes): " + "; ".join(out), flush=True)
print("(d) the yoke, 1.5 against 0.75 mm cells, by the distance from the magnets' faces: |dB|/B0 in the whole gap (|y| < 45, |z| < 20 mm)")
rng = np.random.default_rng(3)
for n in (2, 1):
    y = [S.Yoke(h=h, n=n) for h in (.0015, .00075)]; g = y[0].gap
    M = [{m: mf.FieldMap.from_solution(q.sol, (0, 0, -.03), (g / 2, .25, .03), sym, method=m) for m in ("linear", "cubic")} for q in y]; del y
    X = rng.uniform(-1, 1, (40000, 3)) * [g / 2 - .0008, .045, .02]; to = g / 2 - np.abs(X[:, 0])
    # the long sides of the design's motor coil, 27 x 41 mm, which turn at a radius of 13.5 mm
    t, u = rng.uniform(0, 2 * np.pi, 20000), rng.uniform(-1, 1, 20000); C = np.stack([.0135 * np.cos(t), .0205 * u, .0135 * np.sin(t)], -1)
    for m in ("linear", "cubic"):
        B0 = M[1][m].B((0, 0, 0))[0]; dev = lambda P: np.linalg.norm(M[0][m].B(P) - M[1][m].B(P), axis=1) / B0
        say = lambda d: f"{np.max(d):.2e} (rms {math.sqrt(np.mean(d ** 2)):.2e})"
        d = dev(X)
        print(f"  {n} a side, gap {1e3 * g:.0f} mm, B0 {1e3 * B0:.2f} mT, {m}: all {say(d)}; " +
              "; ".join(f"{1e3 * a:g}-{1e3 * b:g} mm off {say(d[(to >= a) & (to < b)])}" for a, b in ((.0008, .002), (.002, .004), (.004, .006), (.006, .05)) if np.any((to >= a) & (to < b))) +
              (f"; the coil's long sides {say(dev(C))}" if n == 1 else ""), flush=True)
