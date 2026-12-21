# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""RB1 R03, step F3: every table of the far-field floor investigation, from the saved runs of
``r03_floor_bench.py`` (runs/<name>.npz, .json; run data, not kept in the repository; the commands that made them are
in each run's .json "params" and in ``r03_floor_runs.txt``). One change at a time against a reference run:

  1  the prototype's window (h8 reproduces D-R03's S1/h8) and a fixed window over h (zwin -25..17)
  2  the window's ends moved at h = 1/8: the low end, the high end
  3  window length at fixed absorber faces (W) against the faces at a fixed window (F)
  4  the differences of 2-3 as functions of energy: their period in k gives the path length of the returning wave
  5  smooth faces (power 4, 8 lambda, 4 E0): the faces moved (G), and the decision rule's set (h, z and x layers,
     window, run length)
  6  the far field's own options on the reference run: the line's position, span and taper, the outgoing part
  7  the packet's start (its overlap with the plate and the low layer; its waist)
  8  kappa_far(0, E) over the band for the reference runs (old and smooth faces)
  9  kappa(x, L) at one energy from the stored lines: what the padded angular spectrum's wrap does to kappa

Usage: python r03_floor_summary.py [--runs runs]
"""
from __future__ import annotations

import argparse
import math
import os
import sys

import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
import r03_floor_bench as B  # noqa: E402

TH = np.arange(-30.0, 30.5, 1.0)


class Table:
    def __init__(self, outdir):
        self.outdir = outdir
        self.cache = {}

    def kf(self, name, **kw):
        key = (name, tuple(sorted(kw.items())))
        if key not in self.cache:
            z, meta = B.load(name, self.outdir)
            self.cache[key] = (z, meta, B.kappa_far(z, meta, kw.get("line", 0), None, TH, kw.get("taper"),
                                                    kw.get("use_outgoing", False), kw.get("span")))
        return self.cache[key]

    def compare(self, title, ref, runs, band=(0.9, 1.1), **kw):
        zr, mr, kr = self.kf(ref, **kw)
        Es = zr["energies"]
        iE0 = int(np.argmin(np.abs(Es - 1.0)))
        j0 = int(np.argmin(np.abs(TH)))
        m = (Es >= band[0] - 1e-9) & (Es <= band[1] + 1e-9)
        print(f"\n## {title}\nreference {ref}; d = kappa_far(run) - kappa_far(reference); max |d| over |theta| <= 30 "
              f"deg, E {band[0]:g}..{band[1]:g} E0")
        print(f"{'run':10s} {'z ends':>17s} {'kappa_near(0)':>14s} {'kappa_far(0,E0)':>16s} {'max|kf| E0':>11s} "
              f"{'d(0,E0)':>10s} {'max|d|':>9s}")
        for name in [ref] + list(runs):
            z, meta, k = self.kf(name, **kw)
            kn = B.kappa_near(z, meta, [0.0])[0]
            d = k - kr
            print(f"{name:10s} {meta['z0']:8.3f}{meta['z1']:9.3f} {kn: .7e} {k[iE0, j0]: .5e} "
                  f"{np.max(np.abs(k[iE0])):11.4e} {d[iE0, j0]: .2e} {np.max(np.abs(d[m])):9.2e}")

    def options(self, title, ref, variants, band=(0.9, 1.1)):
        zr, _, kr = self.kf(ref)
        Es = zr["energies"]
        iE0 = int(np.argmin(np.abs(Es - 1.0)))
        j0 = int(np.argmin(np.abs(TH)))
        m = (Es >= band[0] - 1e-9) & (Es <= band[1] + 1e-9)
        print(f"\n## {title}\nreference {ref} (line 0, span = the window's X - abs_w, taper 4, no outgoing split)")
        for label, name, kw in variants:
            _, _, k = self.kf(name, **kw)
            d = k - kr
            print(f"  {label:46s} d(0,E0) {d[iE0, j0]: .2e}   max|d| {np.max(np.abs(d[m])):.2e}")


def path_lengths(T, ref, runs):
    zr, mr, kr = T.kf(ref)
    Es = zr["energies"]
    k = B.K0 * np.sqrt(Es)
    ku = np.linspace(k[0], k[-1], k.size)
    print(f"\n## 4  the differences at theta = 0 as functions of k = k0 sqrt(E): the dominant path length 2 pi / "
          f"(period in k) (resolution ~ 2 pi / (k range) = {2 * math.pi / (k[-1] - k[0]):.1f} lambda), reference {ref}")
    for name in runs:
        _, _, kk = T.kf(name)
        d = np.interp(ku, k, kk[:, int(np.argmin(np.abs(TH)))] - kr[:, int(np.argmin(np.abs(TH)))])
        d = (d - d.mean()) * np.hanning(d.size)
        S = np.abs(np.fft.rfft(d, 16 * d.size))
        L = 2 * math.pi * np.fft.rfftfreq(16 * d.size, ku[1] - ku[0])
        j = int(np.argmax(S[1:])) + 1
        print(f"  {name:8s} path length {L[j]:5.1f} lambda   rms d {np.sqrt(np.mean(d ** 2)):.2e}")


def near_from_lines(T, name, L=8.0, xs=6.0):
    """kappa(x, L) at one energy from the stored lines (C3's distance route) against the zero padding of the angular
    spectrum: the padded sum is periodic, and its wrap of the plate's near-grazing waves is a distortion common to the
    eight closures that still reaches kappa (it acts most on the strongly closure-dependent grazing part)."""
    from lfphys.core.quantum import line_spectrum as LS
    z, meta = B.load(name, T.outdir)
    x = z["x"]
    w = LS.raised_cosine(x, x[0], x[-1], 4.0)
    m = np.abs(x) <= xs
    i0 = int(np.argmin(np.abs(x)))
    Es = z["energies"]
    pads = (4, 16, 64, 256, 512)
    print(f"\n## 9  kappa(x, L = {L:g}) at one energy from the stored lines of {name} (line 0, taper 4): each pad "
          f"against pad 512, max |d kappa| over |x| <= {xs:g}")
    print(f"  {'E/E0':>5s} {'max|kappa|':>10s} " + " ".join(f"{'pad ' + str(q):>9s}" for q in pads[:-1]))
    for i in range(0, Es.size, 20):
        k = B.K0 * math.sqrt(Es[i])
        kap = {}
        for pad in pads:
            P = {c: LS.line_flux(z[f"F0_{c}"][i] * w, x[1] - x[0], k, L - float(z["zf"][0]), pad) for c in B.CONFIGS}
            kap[pad] = sum(B.SIGN[c] * P[c] for c in B.CONFIGS) / P["ABC"][i0]
        ref = kap[pads[-1]]
        print(f"  {Es[i]:5.3f} {np.max(np.abs(ref)[m]):10.3e} "
              + " ".join(f"{np.max(np.abs(kap[q] - ref)[m]):9.2e}" for q in pads[:-1]))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--runs", default="runs")
    a = ap.parse_args()
    T = Table(a.runs)
    print("S1 (d = 4.4, w = 1.6, a = 1 lambda, wall 2.5 E0, edges 0.5, L = 8, sigma_z = 2, sigma_x = 5), plugs; "
          "far field from the line 1.5 lambda behind the exit face spanning |x| <= X - abs_w with a raised-cosine "
          "taper of 4 lambda; energies 0.8..1.2 E0 (81)")
    T.compare("1a  the prototype's window rule (h8 = D-R03's S1/h8) against the fixed window", "fw_h16",
              ["h8", "fw_h7", "fw_h8", "fw_h10", "fw_h12"])
    T.compare("2  window ends moved (fixed window -25..17 at h = 1/8; quadratic layers 6 / 7 lambda, 2 E0)", "fw_h8",
              ["e_lo1", "e_lo2", "e_hi1", "e_hi2"])
    T.compare("3  window length at fixed faces (-19, 10) [W] and faces moved at a fixed window [F]", "W1",
              ["W2", "W3", "e_hi1", "F1", "F2"])
    path_lengths(T, "fw_h8", ["e_lo1", "e_lo2", "e_hi1", "e_hi2", "fw_h16", "h8"])
    T.compare("5a  smooth faces (power 4, 8 lambda, 4 E0; window -27.5..18.5, faces -19, 10): the faces moved",
              "G0", ["G1", "G2", "G3", "G4"])
    T.compare("5b  smooth faces: the decision rule's set (one change each against G0)", "G0",
              ["H10", "H12", "H16", "Z2", "Z10", "P6", "XW1", "XW4", "X32", "T15"])
    T.options("6  the far field's own options", "G0", [
        ("line z_f = 4.8 (gap 4)", "G0", {"line": 1}),
        ("outgoing part (F and dF)", "G0", {"use_outgoing": True}),
        ("line z_f = 4.8, outgoing part", "G0", {"line": 1, "use_outgoing": True}),
        ("taper 2", "G0", {"taper": 2.0}), ("taper 8", "G0", {"taper": 8.0}),
        ("span |x| <= 14", "G0", {"span": 14.0}), ("span |x| <= 10", "G0", {"span": 10.0}),
        ("run X32, span 18 (G0's line)", "X32", {"span": 18.0}), ("run X32, span 26 (its own)", "X32", {})])
    T.compare("7  the packet's start (smooth faces): -1, +1 lambda; far from the plate and the low face (SF)", "G0",
              ["Sm1", "Sp1", "SF1", "SF2", "SF3", "SF4"])
    T.compare("7b  far starts among themselves (the waist moves with the start)", "SF3", ["SF1", "SF2", "SF4"])
    T.compare("7c  one waist (at G0's start, -10.8), the packet taken back 5 / 7 lambda by its exact free evolution "
              "(B5, B7) or started at its waist (B0); window -38.5..18.5, faces -30, 10", "B5", ["B7", "B0", "G0"])
    near_from_lines(T, "G0")
    print("\n## 8  kappa_far(0, E): the old faces (fw_h8, h8) and the smooth ones (G0)")
    cols = [T.kf(n)[2][:, int(np.argmin(np.abs(TH)))] for n in ("h8", "fw_h8", "G0")]
    Es = T.kf("G0")[0]["energies"]
    print(f"{'E/E0':>6s} {'h8':>11s} {'fw_h8':>11s} {'G0':>11s}")
    for i in range(0, Es.size, 4):
        print(f"{Es[i]:6.3f} " + " ".join(f"{c[i]: .4e}" for c in cols))


if __name__ == "__main__":
    main()
