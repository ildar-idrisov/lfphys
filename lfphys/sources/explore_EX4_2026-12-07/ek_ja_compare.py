# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""EX4 step E-K: the classic Jiles–Atherton equations fitted to LD's U-core loop beside the energy-based model.

The classic model (the form with the reversible coefficient c and the mean field α, and the non-negativity switch on
the irreversible change that the literature added against negative susceptibilities):
    M_an = M_s L(H_e/a), H_e = H + αM, dM_irr/dH_e = δ_M (M_an − M_irr)/(δ k), M = c M_an + (1 − c) M_irr,
    dM/dH = χ/(1 − αχ), χ = (1 − c) dM_irr/dH_e + c dM_an/dH_e, δ = sign(dH), δ_M = 1 if δ(M_an − M_irr) > 0 else 0.
Integrated in H by RK4 (step 1 A/m); fitted (M_s, a, k, c, α) by least squares on B at the digitised points (the
major loop after five cycles and the initial curve). Then: (1) an asymmetric minor loop repeated 20 times on the
descending branch, its drift per cycle; (2) the same with the energy-based model (closes after one cycle);
(3) negative dM/dH anywhere on those paths. Output on stdout.

Usage (Docker, the engine on PYTHONPATH): python ek_ja_compare.py [--step 1.0]; output ek_ja_compare.txt. The
evidence for the model choice in theories/models/iron_core.py (review R-E4a K2; fitted to the stored LD_LOOP).
"""
import argparse
import numpy as np
from scipy.optimize import least_squares
from lfphys.theories.models import iron_core as ic

MU0 = ic.MU0


def L(x):
    return ic.langevin(x)[0], ic.langevin(x)[1]


def run(p, path, M0=0.0, Mirr0=0.0, step=1.0, track=False):
    Ms, a, k, c, al = p
    M, Mi = M0, Mirr0
    Hs, Bs, neg = [], [], 0
    for H0, H1 in zip(path[:-1], path[1:]):
        n = max(1, int(np.ceil(abs(H1 - H0) / step)))
        dH = (H1 - H0) / n
        d = 1.0 if dH > 0 else -1.0
        H = H0

        def f(H, M, Mi):
            He = H + al * M
            x = He / a
            l, dl = ic._langevin1(x)[:2]
            Man = Ms * l
            dMan = Ms * dl / a
            dM_M = (Man - Mi) if d * (Man - Mi) > 0 else 0.0
            dMi = dM_M / (d * k)
            chi = (1 - c) * dMi + c * dMan
            dM = chi / (1 - al * chi)
            return dM, dMi * (1 + al * dM)        # dM_irr/dH = dM_irr/dH_e · dH_e/dH
        for _ in range(n):
            k1 = f(H, M, Mi)
            k2 = f(H + dH / 2, M + dH / 2 * k1[0], Mi + dH / 2 * k1[1])
            k3 = f(H + dH / 2, M + dH / 2 * k2[0], Mi + dH / 2 * k2[1])
            k4 = f(H + dH, M + dH * k3[0], Mi + dH * k3[1])
            M += dH / 6 * (k1[0] + 2 * k2[0] + 2 * k3[0] + k4[0])
            Mi += dH / 6 * (k1[1] + 2 * k2[1] + 2 * k3[1] + k4[1])
            H += dH
            if track:
                if k1[0] < 0:
                    neg += 1
                Hs.append(H)
                Bs.append(MU0 * (H + M))
    return M, Mi, np.array(Hs), np.array(Bs), neg


def residuals(lp, step):
    p = np.exp(lp)
    p[3] = 1 / (1 + np.exp(-lp[3]))
    Hm = ic.LD_LOOP_HM
    out = []
    _, _, Hi, Bi, _ = run(p, [0.0, Hm], step=step, track=True)
    M, Mi = 0.0, 0.0
    M, Mi, _, _, _ = run(p, [0.0, Hm, -Hm, Hm, -Hm, Hm], step=step)
    M2, Mi2, Hd, Bd, _ = run(p, [Hm, -Hm], M, Mi, step=step, track=True)
    _, _, Ha, Ba, _ = run(p, [-Hm, Hm], M2, Mi2, step=step, track=True)
    for name, Hg, Bg in (("initial", Hi, Bi), ("descending", Hd[::-1], Bd[::-1]), ("ascending", Ha, Ba)):
        d = np.asarray(ic.LD_LOOP[name])
        sel = np.abs(d[:, 1]) <= Hm
        out.append(np.interp(d[sel, 1], Hg, Bg) - d[sel, 0])
    return np.concatenate(out) / ic.LD_LOOP_RESOLUTION["B"]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--step", type=float, default=1.0, help="the RK4 step in H (A/m)")
    args = ap.parse_args()
    x0 = np.log([1.3e6, 60.0, 80.0, 0.3, 1e-4])
    x0[3] = np.log(0.3 / 0.7)
    best = least_squares(residuals, x0, args=(args.step,), x_scale=1.0, diff_step=1e-4, max_nfev=400)
    p = np.exp(best.x)
    p[3] = 1 / (1 + np.exp(-best.x[3]))
    r = best.fun * ic.LD_LOOP_RESOLUTION["B"]
    print(f"JA fit: Ms {p[0]:.6g} A/m (J_s {MU0 * p[0]:.4f} T), a {p[1]:.4g} A/m, k {p[2]:.4g} A/m, c {p[3]:.4g}, "
          f"alpha {p[4]:.4g}; residual rms {np.sqrt(np.mean(r ** 2)):.4f} T, max {np.max(np.abs(r)):.4f} T, "
          f"weighted (B only) rms {np.sqrt(np.mean(best.fun ** 2)):.3f}")
    Hm = ic.LD_LOOP_HM
    M, Mi, _, _, _ = run(p, [0.0, Hm, -Hm, Hm, -Hm, Hm], step=args.step)
    # an asymmetric minor loop on the descending branch: down to 200, then 200 → −100 → 200 twenty times
    M, Mi, _, _, _ = run(p, [Hm, 200.0], M, Mi, step=args.step)
    Bt = [MU0 * (200.0 + M)]
    neg = 0
    for _ in range(20):
        M, Mi, _, _, n = run(p, [200.0, -100.0, 200.0], M, Mi, step=args.step, track=True)
        neg += n
        Bt.append(MU0 * (200.0 + M))
    Bt = np.array(Bt)
    print("JA minor loop 200 → −100 → 200 A/m: B at the turning point per cycle (T):", np.round(Bt, 5).tolist())
    print(f"  drift: first cycle {Bt[1] - Bt[0]:+.5f} T, last {Bt[-1] - Bt[-2]:+.6f} T, total {Bt[-1] - Bt[0]:+.5f} T;"
          f" steps with dM/dH < 0 on these paths: {neg}")
    m = ic.ld_material()
    h = m.branch_state("descending", Hm)
    _, h = m.sweep([Hm, 200.0], h)
    Be = [float(m.B_of_H(200.0, h)[0])]
    for _ in range(20):
        _, h = m.sweep([200.0, -100.0, 200.0], h)
        Be.append(float(m.B_of_H(200.0, h)[0]))
    Be = np.array(Be)
    print("energy-based model, same path: B at the turning point per cycle (T):", np.round(Be, 5).tolist())
    print(f"  drift: first cycle {Be[1] - Be[0]:+.6f} T, then {np.max(np.abs(np.diff(Be[1:]))):.1e} T")


if __name__ == "__main__":
    main()
