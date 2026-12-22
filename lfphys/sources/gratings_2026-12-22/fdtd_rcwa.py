# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The second method for core.optics.gratings: the Bloch-periodic FDTD (core.em.fdtd) on a lamellar glass grating
(period 1, depth 0.4, fill 1/2, n = 1.5 on a substrate of the same glass, air above), s (TM_z, E_z along the grooves)
and p (TE_z, H_z), normal incidence (f = 1.6, 1.9, 1/0.38 per period) and 10 degrees at f = 1/0.38 (the Bloch phase
fixed: f = 1.9 then meets the grating at 13.917 degrees), at several cells per period. Each propagating order's
efficiency from the DFT of the field on a line (in the scattered region for reflection, in the substrate for
transmission), Fourier-transformed along the period, with the grid's exact Poynting flux of a Yee plane wave,
|a|^2 sin(k_x dx) (/eps for TE_z), over the incident wave's. Output: fdtd_rcwa.txt beside this script."""

import argparse
import math
import os
import time

import numpy as np

from lfphys.core.em import fdtd as F
from lfphys.core.optics import gratings as G


def fdtd(res, pol, fs, ky=0.0, n=1.5, depth=0.4, fill=0.5, fwidth=0.4):
    dx = 1.0 / res
    xg, xs = 1.5, 1.5 + depth
    w = F.FDTD((xs + 1.5, 1.0), dx, pol=pol, boundary={"x": "pml", "y": "periodic"}, pml=20,
               bloch=(0.0, ky) if ky else None)
    w.add_source(F.PlaneWave(F.ModulatedGaussian(float(np.mean([min(fs), max(fs)])), fwidth=fwidth),
                             ((0.5, -math.inf), (math.inf, math.inf))))
    glass = F.Medium(eps=n * n)
    w.add_body(F.Box((xg, 0.5 - fill / 2), (xs + 0.01, 0.5 + fill / 2)), glass)
    w.add_body(F.HalfSpace((xs, 0.0), (-1.0, 0.0)), glass)
    comp = "ez" if pol == "tm" else "hz"
    mons = {"R": (w.add_dft(((0.25, 0.0), (0.25, 1.0)), fs, [comp]), 1.0),
            "T": (w.add_dft(((xs + 1.0, 0.0), (xs + 1.0, 1.0)), fs, [comp]), n * n)}
    w.advance(int(40.0 / w.dt))
    Om = 2 / w.dt * np.sin(np.pi * np.asarray(fs) * w.dt)
    Kn0 = np.sqrt(Om ** 2 - (2 / dx * math.sin(ky * dx / 2)) ** 2)
    G2 = 2 * w.incident_intensity(fs) * Om / Kn0
    kx0 = 2 / dx * np.arcsin(Kn0 * dx / 2)
    out = []
    for k in range(len(fs)):
        one = {}
        for side, (mid, eps) in mons.items():
            d = w.dft(mid)
            f_ = np.ravel(d[comp][k])
            y = np.ravel(d["coords"][comp][1])
            ms = np.arange(-(f_.size // 2) + 1, f_.size // 2)
            kym = ky + 2 * np.pi * ms
            a = np.exp(-1j * np.outer(kym, y)) @ f_ / f_.size
            s = np.sqrt(Om[k] ** 2 * eps - (2 / dx * np.sin(kym * dx / 2)) ** 2 + 0j) * dx / 2
            kx = 2 / dx * np.arcsin(s)
            prop = (np.abs(kx.imag) < 1e-9) & (s.real < 1)
            eta = np.abs(a) ** 2 / G2[k] * np.sin(kx.real * dx) / np.sin(kx0[k] * dx) / (eps if pol == "te" else 1.0)
            one[side] = {int(m): float(e) for m, e, p in zip(ms, eta, prop) if p}
        out.append(one)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--res", type=int, nargs="+", default=[40, 80, 160, 320], help="cells per period (normal)")
    ap.add_argument("--res-oblique", type=int, nargs="+", default=[40, 80, 160], help="cells per period (10 deg)")
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "fdtd_rcwa.txt"))
    a = ap.parse_args()
    lines = []
    cases = [("normal", [1.6, 1.9, 1 / 0.38], 0.0, 0.4, a.res),
             ("10 deg at f = 1/0.38", [1.9, 1 / 0.38], 2 * math.pi / 0.38 * math.sin(math.radians(10)), 0.3,
              a.res_oblique)]
    for name, fs, ky, fw, ress in cases:
        for pol in ("tm", "te"):
            ref = []
            for f in fs:
                r = G.solve(G.lamellar(0.4, 0.5, 1.5, 1.0, shift=0.25), 1.0, 1 / f, 1.0, 1.5,
                            math.asin(ky / (2 * math.pi * f)), "s" if pol == "tm" else "p", 40)
                ref.append({s: {int(m): float(v) for m, v, p in zip(r["orders"], r[s], r["prop_" + s.lower()]) if p}
                            for s in "RT"})
            for res in ress:
                t0 = time.time()
                got = fdtd(res, pol, fs, ky, fwidth=fw)
                lines.append(f"{name}, FDTD {pol.upper()}_z ({'s' if pol == 'tm' else 'p'}), {res} cells per period "
                             f"({time.time() - t0:.1f} s)")
                for k, f in enumerate(fs):
                    errs = [(s, m, v, got[k][s][m] - v) for s in "RT" for m, v in ref[k][s].items()]
                    tot = sum(got[k]["R"].values()) + sum(got[k]["T"].values())
                    lines.append(f"  f {f:.4f} (angle {math.degrees(math.asin(ky / (2 * math.pi * f))):.3f} deg): "
                                 f"FDTD sum {tot:.6f}, max |FDTD - RCWA| {max(abs(e[3]) for e in errs):.2e}; "
                                 + " ".join(f"{s}{m} {v:.5f} {d:+.1e}" for s, m, v, d in errs))
                print("\n".join(lines[-1 - len(fs):]), flush=True)
    with open(a.out, "w") as fh:
        fh.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
