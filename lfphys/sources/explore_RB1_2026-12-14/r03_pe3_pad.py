# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""RB1 R03, step P-E3 (review R-E3, findings E3-5 and E3-10 (e)): the zero padding of the angular spectrum for kappa at
a distance from a line, on the family D10 of ``r03_pe3_runs.py`` (F3's G0 over E 0.6..1.4 E0: S1, smooth faces,
E0 dt = 0.1; line 0 at w/2 + 1.5, line 1 at w/2 + 4 with its order-16 normal derivative).

  (1) the distance route at one energy against a line recorded there: line 0 (raised-cosine taper 4, as the world)
      propagated 2.5 wavelengths to line 1 by ``line_spectrum.line_flux`` against line 1's own stationary flux
      Im(F* dF) (hbar = m = 1); kappa(x) = eps(x) / j_ABC(0), max |d kappa| over |x| <= 6; per pad, and the same with
      Matsushima & Shimobaba's band limit (the propagating components whose sideways travel |q| dz / k_z exceeds half
      the padded period m dx dropped);
  (2) kappa at R03's screen L = 8 (5.75 wavelengths beyond line 0) by the distance route at pads 1 (periodic), 2 (the
      old default), 4, 16, 64 (the new default ``line_spectrum.PAD``) and 256 against pad 1024, max |d kappa| over
      |x| <= 6 and over the world's core |x| <= d + a = 5.4, with max |kappa| there; and with the band limit at
      pads 2..256 against the same reference (pad 1024 without it).

Usage: python r03_pe3_pad.py --runs <folder holding D10.npz, D10.json>
"""
from __future__ import annotations

import argparse
import json
import math
import os

import numpy as np

K0 = 2 * math.pi
CONFIGS = ["ABC", "AB", "BC", "AC", "A", "B", "C", "0"]
SIGN = {"ABC": 1, "AB": -1, "BC": -1, "AC": -1, "A": 1, "B": 1, "C": 1, "0": -1}


def flux_band_limited(F, dx, k, dz, pad):
    """The stationary flux at dz from line values F by this script's own angular spectrum, with the band limit."""
    from lfphys.core.quantum import line_spectrum as LS
    n = F.size
    m = n if pad == 1 else LS.fast_size(int(math.ceil(pad * n)))
    buf = np.zeros(m, complex)
    buf[:n] = F
    A = np.fft.fft(buf)
    q = 2 * math.pi * np.fft.fftfreq(m, dx)
    kz = np.sqrt((k * k - q * q).astype(complex))
    kz = np.where(kz.imag < 0, -kz, kz)
    prop = np.abs(q) < k
    keep = ~prop | (np.abs(q) * dz <= 0.5 * m * dx * np.abs(kz))
    B = np.where(keep, A * np.exp(1j * kz * dz), 0.0)
    psi = np.fft.ifft(B)[:n]
    d = np.fft.ifft(1j * kz * B)[:n]
    return np.imag(np.conj(psi) * d)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--runs", required=True, help="the folder of r03_pe3_runs.py's run data")
    ap.add_argument("--name", default="D10")
    a = ap.parse_args()
    from lfphys.core.quantum import line_spectrum as LS
    z = np.load(os.path.join(a.runs, a.name + ".npz"))
    meta = json.load(open(os.path.join(a.runs, a.name + ".json")))
    p = meta["params"]
    x = z["x"]
    dx = float(x[1] - x[0])
    w = LS.raised_cosine(x, x[0], x[-1], 4.0)
    i0 = int(np.argmin(np.abs(x)))
    m6, core = np.abs(x) <= 6.0, np.abs(x) <= p["d"] + p["a"] + 1e-9
    Es = z["energies"]
    zf = z["zf"]
    print(f"run {a.name}: E0 dt {p['dtE']}, h {p['h']}, window X {p['X']}, line 0 z = {zf[0]:.3f}, line 1 z = "
          f"{zf[1]:.3f}, span |x| <= {x[-1]:.3f}, {Es.size} energies {Es[0]:.3f}..{Es[-1]:.3f} E0")
    # a check of this script's propagation against the module's (no band limit: pad 1 keeps everything)
    k = K0 * math.sqrt(Es[80])
    dev = np.max(np.abs(flux_band_limited(z["F0_ABC"][80] * w, dx, k, 0.0, 1)
                        - LS.line_flux(z["F0_ABC"][80] * w, dx, k, 0.0, 1)))
    print(f"(check) this script's flux at dz = 0, pad 1, against line_spectrum.line_flux: {dev:.1e}")
    pads = (2, 4, 16, 64, 256)
    dzl = float(zf[1] - zf[0])
    print(f"(1) line 0 propagated {dzl:.3f} to line 1 against line 1's own flux: max |d kappa| over |x| <= 6")
    print("   E/E0   max|kappa|  " + "  ".join(f"pad {q:<5d}" for q in pads) + "   | band-limited: "
          + "  ".join(f"pad {q:<5d}" for q in pads))
    for i in range(0, Es.size, 10):
        k = K0 * math.sqrt(Es[i])
        jd = {c: np.imag(np.conj(z[f"F1_{c}"][i]) * z[f"dF1_{c}"][i]) for c in CONFIGS}
        kd = sum(SIGN[c] * jd[c] for c in CONFIGS) / jd["ABC"][i0]
        row, rowb = [], []
        for q in pads:
            for fn, out in ((lambda F: LS.line_flux(F, dx, k, dzl, q), row),
                            (lambda F: flux_band_limited(F, dx, k, dzl, q), rowb)):
                jp = {c: fn(z[f"F0_{c}"][i] * w) for c in CONFIGS}
                kp = sum(SIGN[c] * jp[c] for c in CONFIGS) / jp["ABC"][i0]
                out.append(float(np.max(np.abs(kp - kd)[m6])))
        print(f"   {Es[i]:5.3f}  {np.max(np.abs(kd)[m6]):.3e}  " + "  ".join(f"{v:9.2e}" for v in row) + "   |      "
              + "        ".join(f"{v:.2e}" for v in rowb))
    L = float(p["L"])
    pads2 = (1, 2, 4, 16, 64, 256)
    print(f"(2) kappa at the screen L = {L:g} (dz = {L - zf[0]:.3f} from line 0) by the distance route against pad "
          "1024: "
          "max |d kappa| over |x| <= 6 / over the core |x| <= d + a")
    print("   E/E0   max|kappa|(6)  " + "  ".join(f"pad {q:<11d}" for q in pads2))
    worst = {q: 0.0 for q in pads2}
    rel = {q: 0.0 for q in pads2}
    worst_mid = {q: 0.0 for q in pads2}  # over 0.8..1.2 E0 (the band of a long packet's far-field curve)
    for i in range(0, Es.size, 5):
        k = K0 * math.sqrt(Es[i])
        kq = {}
        for q in pads2 + (1024,):
            jp = {c: LS.line_flux(z[f"F0_{c}"][i] * w, dx, k, L - float(zf[0]), q) for c in CONFIGS}
            kq[q] = sum(SIGN[c] * jp[c] for c in CONFIGS) / jp["ABC"][i0]
        km = float(np.max(np.abs(kq[1024])[m6]))
        cells = []
        for q in pads2:
            e6 = float(np.max(np.abs(kq[q] - kq[1024])[m6]))
            ec = float(np.max(np.abs(kq[q] - kq[1024])[core]))
            worst[q] = max(worst[q], e6)
            rel[q] = max(rel[q], e6 / km)
            if 0.8 - 1e-9 <= Es[i] <= 1.2 + 1e-9:
                worst_mid[q] = max(worst_mid[q], e6)
            cells.append(f"{e6:.2e}/{ec:.2e}")
        if i % 10 == 0:
            print(f"   {Es[i]:5.3f}  {km:.3e}      " + "  ".join(cells))
    print("   over every fifth energy: the largest |d kappa| (|x| <= 6) and its share of max|kappa|: "
          + ", ".join(f"pad {q}: {worst[q]:.1e} ({rel[q]:.1e})" for q in pads2))
    print("   the same over 0.8..1.2 E0 only: " + ", ".join(f"pad {q}: {worst_mid[q]:.1e}" for q in pads2))
    print("   with the band limit (against pad 1024 without it), the largest |d kappa| over every fifth energy (all / "
          "0.8..1.2 E0): ", end="")
    bl = {q: 0.0 for q in pads2[1:]}
    bl_mid = {q: 0.0 for q in pads2[1:]}
    for i in range(0, Es.size, 5):
        k = K0 * math.sqrt(Es[i])
        jr = {c: LS.line_flux(z[f"F0_{c}"][i] * w, dx, k, L - float(zf[0]), 1024) for c in CONFIGS}
        kr = sum(SIGN[c] * jr[c] for c in CONFIGS) / jr["ABC"][i0]
        for q in bl:
            jb = {c: flux_band_limited(z[f"F0_{c}"][i] * w, dx, k, L - float(zf[0]), q) for c in CONFIGS}
            kb = sum(SIGN[c] * jb[c] for c in CONFIGS) / jb["ABC"][i0]
            bl[q] = max(bl[q], float(np.max(np.abs(kb - kr)[m6])))
            if 0.8 - 1e-9 <= Es[i] <= 1.2 + 1e-9:
                bl_mid[q] = max(bl_mid[q], float(np.max(np.abs(kb - kr)[m6])))
    print(", ".join(f"pad {q}: {v:.1e} / {bl_mid[q]:.1e}" for q, v in bl.items()))


if __name__ == "__main__":
    main()
