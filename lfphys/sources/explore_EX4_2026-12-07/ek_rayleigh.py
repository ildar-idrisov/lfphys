# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""EX4 step E-K, review R-E4a K1: the fitted core's small-amplitude behaviour before and after the Rayleigh region.

(a) The drawn initial curve's Rayleigh constants: B = µ_i H + ν H² by least squares on its points at 10–50 A/m (and
other ranges), 1σ from the digitisation's resolution (3.4 A/m and 0.0042 T, the slope there ≈ 2e-3 T per A/m);
µ = B/H against H, linear up to about 50 A/m. (b) The model's constants (``rayleigh_constants``) and the loss per
symmetric cycle about the demagnetised state, W(Ĥ), against (4/3)νĤ³, the hysteresis Q = 2πW/ΔW (W = B̂Ĥ/2) and B̂,
for the free grid alone (the fit before K1) and for the adopted fit. Usage (Docker, the engine on PYTHONPATH):
python ek_rayleigh.py > ek_rayleigh.txt"""
import argparse

import numpy as np

from lfphys.theories.models import iron_core as ic

MU0 = ic.MU0


def drawn():
    d = np.asarray(ic.LD_LOOP["initial"])
    B, H = d[:, 0], d[:, 1]
    sig = np.hypot(ic.LD_LOOP_RESOLUTION["B"], 2e-3 * ic.LD_LOOP_RESOLUTION["H"])
    print("== (a) the drawn initial curve (LD_LOOP['initial'])")
    for lo, hi in ((9, 50), (9, 40), (9, 60), (9, 80)):
        s = (H > lo) & (H <= hi)
        X = np.stack([H[s], H[s] ** 2], 1)
        c = np.linalg.lstsq(X, B[s], rcond=None)[0]
        sd = np.sqrt(np.diag(np.linalg.inv(X.T @ X))) * sig
        r = B[s] - X @ c
        print(f"H {lo + 1}–{hi} A/m ({int(s.sum())} points): µ_i {c[0] / MU0:.0f} ± {sd[0] / MU0:.0f} µ0, ν {c[1]:.3e} ± "
              f"{sd[1]:.1e} T·m²/A², rms {np.sqrt(np.mean(r ** 2)):.4f} T")
    print("µ = B/H of the drawn points (µ0 units): " + ", ".join(f"{h:.0f}: {b / (MU0 * h):.0f}" for b, h in zip(B, H)
                                                                    if 9 < h <= 80))


def model(label, m):
    rc = ic.rayleigh_constants(m)
    kpos = np.sort(m.kappa[m.kappa > 0])
    print(f"\n== (b) {label}: cells {m.K}; the smallest pinning fields {np.round(kpos[:4], 3).tolist()} A/m; µ_i "
          f"{rc['mu_i'] / MU0:.1f} µ0, ν (at 1 A/m) {rc['nu']:.4e} T·m²/A²")
    print(" Ĥ (A/m)   B̂ (T)    W (J/m³)    (4/3)νĤ³    ratio    Q = πB̂Ĥ/W")
    for h in (0.25, 0.5, 1.0, 2.0, 3.0, 5.0, 7.0, 10.0, 15.0, 20.0, 30.0, 40.0, 50.0, 60.0, 100.0):
        W = m.cycle_loss(-h, h)
        Bh = float(m.branch("initial", np.array([h]), 1.0)[0])
        R = 4.0 / 3.0 * rc["nu"] * h ** 3
        q = f"{np.pi * Bh * h / W:9.1f}" if W > 0 else "      inf"
        print(f"{h:7.2f}  {Bh:8.5f}  {W:10.4e}  {R:10.4e}  {W / R:7.3f}  {q}")
    H = np.geomspace(0.5, 40.0, 3000)
    r = np.array([m.cycle_loss(-h, h) for h in H]) / (4.0 / 3.0 * rc["nu"] * H ** 3) - 1.0
    print(f"W/((4/3)νĤ³) − 1 over 0.5–40 A/m (3000 points): {r.min():+.4f} … {r.max():+.4f}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.parse_args()
    drawn()
    model("the free grid alone (the fit before review K1)", ic.fit_cells(rayleigh=None)["model"])
    model("the adopted fit (LD_CELLS)", ic.ld_material())
