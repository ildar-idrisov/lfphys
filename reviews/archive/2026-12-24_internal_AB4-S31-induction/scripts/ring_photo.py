# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""R-W31: Lenz's rings with the geometry the seller's own photograph shows (one strip, its ends curled into the rings under
the bar: 160 mm overall, the rings' centres (160 - 55)/2 = 52.5 mm from the needle, the strip 17 x 1 mm), against the world's
(arm 107.5 mm, bar 10 x 2 mm). No lfphys import (indep.py's flux). usage: ring_photo.py --out ring_photo.json"""
import argparse, json, math
import numpy as np
from scipy.integrate import solve_ivp
from scipy.interpolate import RectBivariateSpline
import indep as I
ap = argparse.ArgumentParser(description=__doc__); ap.add_argument("--out", required=True); a = ap.parse_args()
ar, wd, wl = 0.027, 0.017, 0.001
R = 2 * math.pi * ar / (34.5e6 * wd * wl); L = I.ring_L(ar, wd, wl); rho = 2700.0
mr = rho * 2 * math.pi * ar * wd * wl
def inertia(arm, straight, w, t):
    mb = rho * straight * w * t
    return mb * (straight ** 2 + w ** 2) / 12 + 2 * mr * (ar ** 2 / 2 + wd ** 2 / 12 + arm ** 2)
cases = {"world": (0.1075, inertia(0.1075, 0.16, 0.010, 0.002)), "photo": (0.0525, inertia(0.0525, 0.105, 0.017, 0.001)),
         "skale_15cm": (0.075, inertia(0.075, 0.15, 0.017, 0.001))}
out = {}
for nm, (arm, J) in cases.items():
    al = np.linspace(-0.6, 1.5, 64); ys = np.linspace(-0.156, 0.006, 55)
    n = 36; th = 2 * np.pi * (np.arange(n) + 0.5) / n; xz, wz = I.gl(5); Phi = np.zeros((len(al), len(ys)))
    for ia, A in enumerate(al):
        er = np.array([math.cos(A), math.sin(A), 0]); nn = np.array([-math.sin(A), math.cos(A), 0]); ez = np.array([0, 0, 1.0])
        P = np.array([arm * er + ar * (np.cos(th)[:, None] * ez + np.sin(th)[:, None] * er) + wd / 2 * x * nn for x in xz])
        D = np.array([ar * (-np.sin(th)[:, None] * ez + np.cos(th)[:, None] * er) * 2 * np.pi / n for _ in xz])
        for iy, y in enumerate(ys):
            Q, q, s = I.axial_charges(0.015, 0.030, (arm, y, 0), (0, 1, 0), 5, 10)
            Phi[ia, iy] = (I.flux(Q, q, s, P, D).sum(-1) * wz / 2).sum()
    S = RectBivariateSpline(al, ys, Phi, s=0); o = out[nm] = {"arm_mm": 1e3 * arm, "I_gcm2": 1e7 * J}
    for mv in ("in", "out"):
        for v in (0.2, 1.0):
            y0, sg = (-0.15, 1) if mv == "in" else (0.0, -1); T1 = 0.15 / v
            def rhs(t, y, moving):
                ym = y0 + sg * v * min(t, T1); vm = sg * v if moving else 0.0
                pa = float(S(y[0], ym, dx=1)[0, 0]); py = float(S(y[0], ym, dy=1)[0, 0])
                return [y[1], y[2] * pa / J, (-pa * y[1] - py * vm - R * y[2]) / L]
            e = lambda t, y, m: min(y[0] + 0.35, 1.49 - y[0]); e.terminal = True
            r1 = solve_ivp(rhs, (0, T1), [0, 0, 0], args=(True,), rtol=1e-8, atol=1e-12, max_step=1e-3, method="LSODA", events=e)
            r2 = solve_ivp(rhs, (T1, T1 + 10), r1.y[:, -1], args=(False,), rtol=1e-8, atol=1e-12, max_step=1e-2, method="LSODA", events=e) if r1.t[-1] >= T1 - 1e-12 else None
            t = np.concatenate([r1.t, r2.t]) if r2 is not None else r1.t; al_ = np.concatenate([r1.y[0], r2.y[0]]) if r2 is not None else r1.y[0]; w_ = np.concatenate([r1.y[1], r2.y[1]]) if r2 is not None else r1.y[1]
            o[f"{mv}_{v}"] = {"alpha_hand_stop_deg": math.degrees(r1.y[0, -1]), "alpha_+2s_deg": math.degrees(np.interp(T1 + 2, t, al_)), "omega_+2s": float(np.interp(T1 + 2, t, w_)), "alpha_+10s_or_end_deg": math.degrees(al_[-1]), "omega_end": float(w_[-1]), "t_end": float(t[-1])}
json.dump(out, open(a.out, "w"), indent=1); print(json.dumps(out, indent=1))
