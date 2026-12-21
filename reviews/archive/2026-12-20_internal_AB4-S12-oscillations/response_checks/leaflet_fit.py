# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review R-S12, S-2 (processing PA3): what LD's own measuring example says of the initial tension of 352 07 and 352 08.

LD Physics Leaflets P1.2.1.1 «Expansion of a helical spring», Table 1 (as read, the lengths L(n) in cm of the spring
with n weights of 50 g; «∅ = 15 mm» is 352 08, «∅ = 20 mm» 352 07, g = 9.81 m/s² as the leaflet). A uniform coil of
mass m_s with an initial tension F₀ < m_s g, hung by its top, stretches under its own weight; with the end load W > F₀
the stretch beyond the unloaded hanging length is s = (W − c)/k with c = F₀²/(2 m_s g) (and c = F₀ − m_s g/2 when
F₀ ≥ m_s g). The fit of L(n ≥ 1) = a + W/k gives c = k (L(0) − a); its error from the fit's residuals (each length a
single reading). The bound on F₀ is √(2 m_s g c_max) with c_max = c + 2σ.

Usage: python3 leaflet_fit.py [--masses <m_s 352 07 in kg> <m_s 352 08 in kg>] [--out FILE]
"""
import argparse
import json
import math

import numpy as np

TABLE1 = {"352_07": [9.7, 14.3, 18.8, 23.5, 27.9, 32.6], "352_08": [8.8, 10.9, 13.0, 14.9, 17.1, 19.1, 21.0, 23.2]}
G = 9.81


def fit(L):
    L = np.asarray(L, float) / 100.0
    n = np.arange(L.size)
    W = 0.05 * G * n
    A = np.vstack([np.ones(L.size - 1), W[1:]]).T
    coef, res, _, _ = np.linalg.lstsq(A, L[1:], rcond=None)
    a, inv_k = coef
    r = L[1:] - A @ coef
    sd = math.sqrt(float(r @ r) / (L.size - 3))
    cov = sd * sd * np.linalg.inv(A.T @ A)
    k = 1.0 / inv_k
    c = k * (L[0] - a)
    sc = k * math.sqrt(cov[0, 0] + sd * sd)
    return {"k_N_per_m": k, "residual_sd_mm": 1e3 * sd, "c_N": c, "sigma_c_N": sc, "c_max_N": max(c, 0.0) + 2 * sc}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--masses", nargs=2, type=float, default=[0.0273, 0.0203])
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    out = {}
    for sid, ms in zip(TABLE1, a.masses):
        f = fit(TABLE1[sid])
        f["m_s_kg"] = ms
        f["F0_max_N"] = math.sqrt(2 * ms * G * f["c_max_N"])
        out[sid] = f
    js = json.dumps(out, indent=1)
    print(js)
    if a.out:
        open(a.out, "w").write(js + "\n")


if __name__ == "__main__":
    main()
