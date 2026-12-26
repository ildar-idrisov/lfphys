# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The pull of the gapped U-core with hysteresis (S29, AB3 design). The magnetic circuit keeps the iron's state for every gap; the
3-D solution gives only a factor for the fringe and the leakage. (1) The 3-D pull (poles' edges refined; for paper edges of 1 mm only)
on the rising curve from 0.1 to 2.5 A and its ratio to the circuit's B^2 A/mu0. (2) A second method for the states that the rising
curve does not contain, the current falling and off: the descending branch of the fitted model as the iron's local law
in 3-D. B = f(H) on that branch crosses zero at -H_c, so in X = H + H_c it is an ordinary curve g(X) = f(X - H_c), g(0) = 0,
and sheets of current H_c per metre along the frame supply the difference (as for a permanent magnet). (3) The flux linkage of
the coil on the engine's own grid against refined edges. (4) The factor k. LD's loop gives B against N I/l with a path length l that is
not printed; the circuit with l = 0.48 m returns the drawn loop, while a 3-D frame with the same curve is shorter (flux cuts the
corners). That is a matter of the curve's calibration, not of the gap, so k compares the 3-D pull with a circuit of the frame's own path.
The outputs: s29_gap_factor_1.txt ... _4.txt (--part 1 ... 4; part 1 takes 40 minutes)."""
import argparse
import math
import re
import time
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

from lfphys.core.em import magnetostatics as ms
from lfphys.theories.models import iron_core as ic
from s29_electromagnet import A, LE, circuit, stress
from s29_gap_grid import problem

MU0 = ms.MU0
N = 500
#: the frame's own path in unsaturated iron: the centre line less 0.441 of a limb's width at each corner (the resistance of a square
#: bend is 0.559 squares, the centre line counts one); iron_core's docstring has «about 0.41 m» from the 3-D solver
LF = LE - 4 * 0.441 * 0.04
#: gap, the spacing at the poles' edges, across the gap (m)
GRID = {0.1e-3: (1e-3, 0.05e-3), 0.5e-3: (0.5e-3, 0.25e-3), 1e-3: (0.5e-3, 0.25e-3), 2e-3: (1e-3, 0.5e-3), 5e-3: (2.5e-3, 1.25e-3)}


class Descending:
    """The descending branch from the peak field H_m of the energy-based model's cells, written in X = H + H_c (isotropic: B along
    X). A cell stands at h = min(H + kappa, max(H_m - kappa, 0)): it keeps the peak's state until the field has fallen by 2 kappa,
    then follows H + kappa. ``scale``: all fields of the curve times this number (see ``main``, part 2)."""
    linear = False

    def __init__(self, m, Hm, scale=1.0):
        self.k, self.a, self.Js = (np.asarray(v, float).ravel() for v in (m.kappa, m.a, m.Js))
        self.k, self.a = scale * self.k, scale * self.a
        self.top = np.maximum(scale * Hm - self.k, 0.0)
        self.Hc = -brentq(lambda H: float(self._B(np.array(H))[0]), -1000.0, 0.0, xtol=1e-12)
        self.title = "descending branch"
        self.w0 = self._w(np.zeros(()))

    def _B(self, H):
        """B and dB/dH at the fields H (the Langevin function is odd: the engine's own takes arguments >= 0)."""
        h = np.minimum(H[..., None] + self.k, self.top)
        L, dL = ms._langevin(np.abs(h) / self.a)[:2]
        return MU0 * H + np.sum(self.Js * np.sign(h) * L, -1), MU0 + np.sum(np.where(H[..., None] + self.k < self.top, self.Js * dL / self.a, 0.0), -1)

    def _w(self, X):
        H = X - self.Hc
        h = np.minimum(H[..., None] + self.k, self.top)
        L, _, G, _ = ms._langevin(np.abs(h) / self.a)
        return 0.5 * MU0 * H * H + np.sum(self.Js * (self.a * G + np.sign(h) * L * (H[..., None] + self.k - h)), -1)

    def eval(self, X):
        X = np.asarray(X, float)
        B, d = self._B(X - self.Hc)
        d0 = float(self._B(np.array(-self.Hc))[1])
        small = X < 1e-6
        return np.where(small, d0 * X, B), np.where(small, d0, B / np.where(small, 1.0, X)), np.where(small, d0, d), np.where(small, 0.5 * d0 * X * X, self._w(X) - self.w0)


def remanent(gap, law, n=8):
    """The 3-D problem of the core after the current is off, every place on the descending branch ``law``. The source H_c t (t along the
    frame, turning on the corners' diagonals) is a stack of n windings across each limb, each as long as its slab: a flux path
    that cuts a corner has a shorter length and a smaller coercive drop with it."""
    g = (ic.ld_field_problem([ic.ld_winding("562_14", "left")], h=.005) if gap == 0 else problem(gap, 0.005)).grid
    W, H, l, zc = .15, .13, .04, .02
    T, src = H + gap + l, []
    for i in range(n):
        d = l * (i + .5) / n                                         # the slab's distance from the frame's outer side
        for ax, c, span, sg in ((1, d, (d, H), 1), (1, d, (H + gap, T - d), 1), (0, T - d, (d, W - d), 1),
                                (1, W - d, (H + gap, T - d), -1), (1, W - d, (d, H), -1), (0, d, (d, W - d), -1)):
            src.append((ms.Winding(ax, (c, zc), span, (l / 2 / n, .02), 0.0, span[1] - span[0], shape="rect"), sg * law.Hc))
    bc = {f: "dirichlet" for f in ("x-", "x+", "y-", "y+", "z-", "z+")}
    bc["z-"] = "neumann"
    w = ic.ld_winding("562_14", "left")                              # the coil, the last current
    coil = ms.Winding(1, (l / 2, zc), tuple(w["span"]), (w["p"], w["p"]), w["t"], w["turns"], shape="wound")
    pr = ms.Magnetostatics(g, iron=[(q, law) for q in ms.u_core(W, H, l, l, True, gap)], sources=[w for w, _ in src] + [coil], boundary=bc, symmetry=2.0)
    return pr, [q for _, q in src]


def flux(s, y):
    """The mean of the two limbs' fluxes at the height y over the limb's section (T)."""
    g, B = s.grid, s.cell_B()
    j = int(np.argmin(np.abs(g.yc - y)))
    f = B[:, j, :, 1] * np.outer(g.dx, g.dz) * s.prob.symmetry
    z = g.zc < .04
    return sum(abs(float(f[(g.xc > lo) & (g.xc < hi)][:, z].sum())) for lo, hi in ((0, .04), (.11, .15))) / (2 * A)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--part", type=int, default=0, help="1, 2, 3 or 4 alone; 0: all")
    ap.add_argument("--verbose", action="store_true", help="the solver's steps in part 2")
    a = ap.parse_args()
    path = np.concatenate([np.linspace(0, 2.5, 101), np.linspace(2.5, 0, 101)[1:]])
    if a.part in (0, 1):
        print("(1) the 3-D pull on the rising curve (N) and k = 3-D over the circuit's B^2 A/mu0; B: the circuit's in the gap", flush=True)
        for gap in (5e-3, 2e-3, 1e-3, 0.5e-3, 0.1e-3):
            t = time.process_time()
            c = circuit(N * path, gap)
            row, phi = [], None
            p = problem(gap, 0.005, *GRID[gap])
            for I in (0.1, 0.25, 0.5, 1.0, 2.5):
                s = p.solve([I], phi0=phi)
                phi = s.phi
                F, b = stress(s, .13 + gap / 2), c[int(round(I / .025))][1]
                row.append(f"{I:g} A: {b:.4f} T {F:.4g} N k {F * MU0 / (b * b * A):.3f}")
            print(f"  gap {1e3 * gap:g} mm (edges {1e3 * GRID[gap][0]:g} mm, {p.grid.n_nodes} nodes, {time.process_time() - t:.0f} s): " + "; ".join(row), flush=True)
    if a.part in (0, 2):
        print(f"(2) does k hold where the current falls or is off? The 3-D core on its descending branch and on the rising curve, the same 5 mm grid. "
              "B: the limbs' mean flux over A in mid-limb and at the poles; k_f = the pull over B_pole^2 A/mu0", flush=True)
        law = Descending(ic.ld_material(), circuit(N * path, 0.0, le=LF)[:, 0].max())
        pr, cur = remanent(0.0, law)
        s = pr.solve(cur + [0.0])
        print(f"  the source's own error, closed core with the current off: 3-D {flux(s, .085):.4f} T, the curve's remanence {float(law.eval(np.array(law.Hc))[0]):.4f} T: "
              "so B below is read off the solution, not compared with the circuit where no current flows", flush=True)
        for gap in (2e-3, 1e-3, 0.5e-3, 0.1e-3):
            c = circuit(N * path, gap, le=LF)
            law = Descending(ic.ld_material(), c[:, 0].max())
            pr, cur = remanent(gap, law)
            up, phi = problem(gap, 0.005), None
            row = []
            for I in (0.0, 0.25, 1.0):
                H, b = c[int(round((5.0 - I) / .025))]
                x = float(law.eval(np.array(H + law.Hc))[0])
                assert abs(x - b) < 2e-3 * max(b, .01), (I, x, b)     # the circuit's state lies on the branch
                s = pr.solve(cur + [I], verbose=a.verbose, phi0=phi)
                phi = s.phi
                bu = flux(s, .085)
                Iu = float(np.interp(bu, c[:101, 1], path[:101]))
                q = []
                for t in (s, up.solve([Iu])):
                    F, m, e = stress(t, .13 + gap / 2), flux(t, .085), flux(t, .1275)
                    q.append(f"{F:.4g} N, B {m:.4f} / {e:.4f} T ({e / m:.3f}), k_f {F * MU0 / (e * e * A):.3f}")
                row.append(f"falling, {I:g} A: {q[0]}; rising, {Iu:.3f} A: {q[1]}")
            print(f"  gap {1e3 * gap:g} mm (H_c {law.Hc:.1f} A/m): " + "\n      ".join(row), flush=True)
    if a.part in (0, 3):
        print("(3) the coil's flux linkage at 1 A, mWb-turns, on the engine's grid and with the poles' edges refined", flush=True)
        w = ic.ld_winding("562_14", "left")
        for gap in (0.5e-3, 1e-3):
            r = [("h 5 mm", ic.ld_field_problem([w], h=.005, gap=gap)), ("h 2.5 mm (the default)", ic.ld_field_problem([w], h=.0025, gap=gap)),
                 (f"edges {1e3 * GRID[gap][0]:g} mm", problem(gap, .005, *GRID[gap]))]
            q = [(n, 1e3 * p.solve([1.0]).psi[0]) for n, p in r]
            print(f"  gap {1e3 * gap:g} mm: " + "; ".join(f"{n} {v:.2f} ({100 * (v / q[-1][1] - 1):+.1f} %)" for n, v in q), flush=True)
    if a.part in (0, 4):
        print(f"(4) part 1's pulls over B^2 A/mu0 of the circuit whose path is the frame's own, {1e3 * LF:.0f} mm: k of the fringe and the leakage alone", flush=True)
        for q in (Path(__file__).parent / "s29_gap_factor_1.txt").read_text().splitlines():
            m = re.match(r"  gap ([\d.]+) mm", q)
            if m:
                gap = float(m[1]) * 1e-3
                c = circuit(N * path[:101], gap, le=LF)[:, 1]
                c0 = circuit(N * path[:101], gap)[:, 1]
                print(f"  gap {m[1]} mm: " + "; ".join(f"{I} A: {c[int(round(float(I) / .025))]:.4f} T, k {float(F) * MU0 / (c[int(round(float(I) / .025))] ** 2 * A):.3f}"
                                                      for I, F in re.findall(r"([\d.]+) A: [\d.]+ T ([\d.e+]+) N", q))
                      + "\n      the screen's pull, k times that of the circuit of 480 mm, N (over the 3-D pull): "
                      + "; ".join(f"{float(F) * (c0[j] / c[j]) ** 2:.4g} ({(c0[j] / c[j]) ** 2:.3f})" for F, j in ((F, int(round(float(I) / .025)))
                                  for I, F in re.findall(r"([\d.]+) A: [\d.]+ T ([\d.e+]+) N", q))), flush=True)


if __name__ == "__main__":
    main()
