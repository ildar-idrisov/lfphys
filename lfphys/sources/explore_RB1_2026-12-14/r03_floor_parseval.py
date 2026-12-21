# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""RB1 R03, step F3: C3's second route (Parseval), with what limits it. One closure of set S1 (``r03_floor_bench``,
the prototype's geometry; default the open plate ABC) run to the common end (C4's rule for a family of one), recording

  D   the time-integrated flux through the screen z = L (the run's own: trapezoid over the steps, the finite
      difference of order 16 across the plane, as the prototype and the bench);
  E   the line spectrum on the screen plane itself (values and the same order-16 normal derivative), summed over the
      energies: sum_E w_E / (2 pi) Im(F_E^* dF_E) -- Parseval in time alone (it equals D exactly for an energy
      integral over a whole period 2 pi / dt; here the band 0.45..1.65 E0 by the trapezoid rule);
  P   the line spectrum on z_f = w/2 + 1.5 propagated to L by the exact angular spectrum (``line_spectrum.parseval_
      flux``): C3's route.

E - D isolates the energy quadrature and the run's time window; P - E isolates the propagation (what the line's span
and taper leave out, a wave returning from beyond the line, the derivative's discretisation). Printed in units of the
pattern's peak on |x| <= 8, and the totals over |x| <= 8. Variants by the options (window X, taper, line gap, energy
grid, outgoing part).

Usage: python r03_floor_parseval.py [--X 24] [--nE 241] [--tapers 0 2 4 8] [--pads 4] [--gap 1.5] [--h 0.125]
       [--src-shift 0] [--sx 5] [--free]
       [--zwin -27.5 18.5 --faces -19 10 --abs-wz 8 --abs-wh 8 --abs-Wz 4 --abs-pz 4]   (the z layers as the bench's)
"""
from __future__ import annotations

import argparse
import math
import os
import sys
import time

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
import r03_floor_bench as B  # noqa: E402  (adds the engine to sys.path)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="ABC")
    ap.add_argument("--h", type=float, default=1 / 8)
    ap.add_argument("--X", type=float, default=24.0)
    ap.add_argument("--nE", type=int, default=241)
    ap.add_argument("--Emin", type=float, default=0.45)
    ap.add_argument("--Emax", type=float, default=1.65)
    ap.add_argument("--gap", type=float, default=1.5, help="the line's distance behind the plate's exit face")
    ap.add_argument("--tapers", type=float, nargs="+", default=[0.0, 2.0, 4.0, 8.0])
    ap.add_argument("--tol", type=float, default=1e-9)
    ap.add_argument("--zwin", type=float, nargs=2, default=None, help="as r03_floor_bench")
    ap.add_argument("--faces", type=float, nargs=2, default=None, help="as r03_floor_bench")
    ap.add_argument("--abs-wh", type=float, default=None)
    ap.add_argument("--abs-wz", type=float, default=None)
    ap.add_argument("--abs-Wz", type=float, default=None)
    ap.add_argument("--abs-pz", type=int, default=2)
    ap.add_argument("--abs-px", type=int, default=2)
    ap.add_argument("--abs-w", type=float, default=6.0, help="the x layers' width (the line spans |x| <= X - abs_w)")
    ap.add_argument("--abs-W", type=float, default=2.0, help="the x layers' height (units of E0)")
    ap.add_argument("--src-shift", type=float, default=0.0, help="the packet's start moved along z (as the bench)")
    ap.add_argument("--sx", type=float, default=5.0, help="the packet's sigma_x")
    ap.add_argument("--pads", type=float, nargs="+", default=[4.0], help="zero padding of the angular spectrum")
    ap.add_argument("--free", action="store_true", help="no plate (V = 0): a free packet")
    a = ap.parse_args()
    from lfphys.core.quantum import line_spectrum as LS
    from lfphys.core.quantum import run_family as RF
    Es = np.linspace(a.Emin, a.Emax, a.nE)
    p = B.params(h=a.h, X=a.X, energies=list(Es), tol=a.tol, zwin=a.zwin, faces=a.faces, abs_wh=a.abs_wh,
                 abs_wz=a.abs_wz, abs_Wz=a.abs_Wz, abs_pz=a.abs_pz, abs_px=a.abs_px, abs_w=a.abs_w, abs_W=a.abs_W,
                 src_shift=a.src_shift, sx=a.sx)
    p["zf_gaps"] = [a.gap, p["L"] - 0.5 * p["w"]]          # the line, and the screen plane itself
    t0 = time.time()
    if a.free:  # the same bench without the plate (only the absorbing layers): a free packet
        _pot = B.potentials
        B.potentials = lambda q, g, c: (np.zeros(g.shape), _pot(q, g, c)[1])
    run, recs, g = B.member(p, a.config)
    res = RF.common_end([run], tol=p["tol"], t_max=p["t_max"], factor=p["t_factor"], chunk=200)
    line, scr = recs
    x = line.x
    xg = g.axes[0]
    iL = int(np.argmin(np.abs(g.axes[1] - p["L"])))
    assert abs(scr.z - g.axes[1][iL]) < 1e-12
    D = run.flux[0][np.isin(xg, x)]
    w = LS.energy_weights(scr.energies)
    E_route = sum(w[i] / (2 * math.pi) * np.imag(np.conj(scr.F[i]) * scr.dF[i]) for i in range(Es.size))
    m = np.abs(x) <= 8.0
    pk = float(np.max(D[m]))
    dx = line.dx
    dE = (Es[1] - Es[0])
    T = res["t_end"]
    print(f"config {a.config}, h = {a.h:g}, window X = {a.X:g}, z window {g.axes[1][0]:.3f}..{g.axes[1][-1]:.3f}, "
          f"z layers: faces {a.faces}, power {a.abs_pz}, widths {a.abs_wz} / {a.abs_wh}, height {a.abs_Wz} E0 (None: "
          f"the prototype's); x layers: power {a.abs_px}, width {a.abs_w:g}, height {a.abs_W:g} E0; line z_f = "
          f"{line.z:.3f} (gap {a.gap:g}), screen L = {scr.z:.3f}, span |x| <= {x[-1]:.3f}")
    z_src = B.build(p)[1]
    amp = math.exp(-((line.z - z_src) ** 2) / (4 * p["sz"] ** 2))
    print(f"packet start z = {z_src:.3f} (sigma_z {p['sz']:g}): its amplitude on the line at t = 0 is {amp:.1e} of its "
          f"peak (the record starts there)")
    print(f"energies {Es[0]:g}..{Es[-1]:g} E0, {Es.size} (dE = {dE:.4g} E0; 2 pi / T = {2 * math.pi / T / B.E0:.4g} E0"
          f" for the record's T = {T:.3f}); leftover norm {res['runs'][0]['leftover']:.2e}; {time.time() - t0:.0f} s")
    print(f"pattern peak on |x| <= 8: {pk:.6e}; totals on |x| <= 8: D {np.sum(D[m]) * dx:.9e}  "
          f"E {np.sum(E_route[m]) * dx:.9e}")
    print(f"E - D (energy quadrature, time window): max {np.max(np.abs(E_route - D)[m]) / pk:.2e} of the peak")
    print(f"{'pad':>4s} {'taper':>6s} {'outgoing':>8s} {'max|P-E|/peak':>14s} {'max|P-D|/peak':>14s} "
          f"{'(P-D) total/D total':>20s}")
    for pad in a.pads:
        for tp in a.tapers:
            for og in (False, True):
                P = LS.parseval_flux(line, scr.z - line.z, taper=tp, pad=pad, use_outgoing=og)
                print(f"{pad:4g} {tp:6.1f} {str(og):>8s} {np.max(np.abs(P - E_route)[m]) / pk:14.2e} "
                      f"{np.max(np.abs(P - D)[m]) / pk:14.2e} {(np.sum(P[m]) - np.sum(D[m])) / np.sum(D[m]):20.2e}")
    P = LS.parseval_flux(line, scr.z - line.z, taper=a.tapers[-1], pad=a.pads[0])
    for q in (0.0, 2.0, 4.375, 6.0, 8.0):
        i = int(np.argmin(np.abs(x - q)))
        print(f"  x = {x[i]:6.3f}: D {D[i] / pk:.8f}  E {E_route[i] / pk:.8f}  P(taper {a.tapers[-1]:g}, pad "
              f"{a.pads[0]:g}) {P[i] / pk:.8f}")


if __name__ == "__main__":
    main()
