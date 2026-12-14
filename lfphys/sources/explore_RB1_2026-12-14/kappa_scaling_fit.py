# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""RB1 design, steps D-R03 / D-R03b: is Sorkin's kappa of a thick plate a power law in the slit width a/lambda? Reads
the run set A (``kappa_convergence.py --set A``: Bach et al.'s ratios d = 4.4 a, w = 1.6 a, a reflecting wall
V0 = 2.5 E0 with 0.5-lambda edges, a = 0.5 ... 3 lambda; each run's far field at five energies E/E0 = 0.7 ... 1.3, so
a / lambda_E = a sqrt(E/E0) and d / lambda_E = 4.4 a / lambda_E).

Only runs that passed the leftover check (``leftover_ok``) are used; the others are listed and left out.

Per point: the largest far-field |kappa| over |theta| <= 30 deg (``kmax``) and |kappa(0)|. Printed:
  1. the points, with the thin-slit Fraunhofer estimate of Sinha, Vijay & Sinha (2015), 0.03 lam^1.5 / (d^0.5 a)
     = 0.03 / sqrt(4.4) (a/lam)^-1.5 here, and the distance of a/lam_E to the nearest cutoff of a symmetric mode of the
     slit channel, a/lam = n/2 with n odd (hard-wall value; the soft edges shift it);
  2. the least-squares power law log10 kmax = c + p log10(a/lam) with the ordinary standard error of p (which assumes
     independent Gaussian residuals: the five energies of one run share one geometry, so it is too small) and the
     leave-one-run-out jackknife error of p (the honest one); the residuals; the rms residual of the fit and of the
     two fixed exponents p = 0 (flat) and p = -1.5 (Sinha);
  3. monotonicity: the sign changes of kmax along a/lam, and Spearman's rank correlation with a permutation p-value;
  4. a hypothesis check: are points within 0.15 of an odd-mode cutoff larger (mean log10 kmax difference, one-sided
     permutation p-value)?
  5. the near field (energy-integrated flux; one value per run: max |kappa_near| over the slits' span) against a;
  6. the fit's extrapolation to real plates, printed as what it is: a hypothesis over three to four decades, with the
     spread from the jackknife range of p and twice the rms residual.

Usage: python kappa_scaling_fit.py [--runs DIR] [--floor 2e-5] [--seed 1]
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kappa_convergence as KC  # noqa: E402
import kappa_tdse as K  # noqa: E402

REAL = [("e- 600 eV, Bach 2013", 1240.0), ("n, Zeilinger 1988", 1.2e4), ("He*, Carnal 1991", 1e4),
        ("C60, Nairz 2003", 1.2e4), ("PcH2, Cotter 2017", 2.29e4)]
D_OVER_A = 4.4


def sinha(al):
    return 0.03 / math.sqrt(D_OVER_A * al) / al


def cutoff_dist(al):
    """Signed distance of a/lam to the nearest symmetric-mode cutoff n/2, n odd (positive: above the cutoff)."""
    n = 2 * round((2 * al - 1) / 2) + 1
    n = max(n, 1)
    return al - n / 2.0


def points(runs):
    good, bad = [], []
    for var in KC.SETS["A"]["variants"]:
        stem = os.path.join(runs, f"A_{var}")
        if not os.path.exists(stem + ".json"):
            continue
        s = json.load(open(stem + ".json"))
        p = s["params"]
        ok = bool(s.get("leftover_ok"))
        for E in p["energies"]:
            s_, x, near, th, A = KC.load(stem, E)
            Pf = {c: np.abs(A[c]) ** 2 for c in K.CONFIGS}
            j0 = int(np.argmin(np.abs(th)))
            kf, _ = KC.kappa_of(Pf, j0)
            m = np.abs(th) <= math.radians(30)
            row = dict(al=p["a"] * math.sqrt(E), kmax=float(np.max(np.abs(kf[m]))), k0=abs(float(kf[j0])), var=var,
                       E=E, a=p["a"], kn=s["kappa_near_maxabs_core"], t_end=s.get("t_end"),
                       spr=float(np.mean(s["seconds_per_run"])))
            (good if ok else bad).append(row)
    return sorted(good, key=lambda r: r["al"]), sorted(bad, key=lambda r: r["al"])


def lsq(X, Y):
    A = np.vstack([np.ones_like(X), X]).T
    coef, *_ = np.linalg.lstsq(A, Y, rcond=None)
    r = Y - A @ coef
    dof = max(1, len(X) - 2)
    cov = float(np.sum(r * r)) / dof * np.linalg.inv(A.T @ A)
    return coef, math.sqrt(cov[1, 1]), r


def rank(v):
    o = np.argsort(v, kind="mergesort")
    r = np.empty(len(v))
    r[o] = np.arange(len(v))
    return r


def spearman(x, y):
    return float(np.corrcoef(rank(x), rank(y))[0, 1])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--runs", default="runs", help="folder of the set A runs (default: runs/ in the working directory)")
    ap.add_argument("--floor", type=float, default=2e-5, help="far-field floor (S1): points below 10x are not fitted")
    ap.add_argument("--seed", type=int, default=1, help="seed of the permutation tests")
    ap.add_argument("--nperm", type=int, default=20000)
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    pts, bad = points(a.runs)
    runs = sorted({q["var"] for q in pts}, key=lambda v: float(v[1:]))
    print(f"set A, thick wall w = 1.6 a, d = 4.4 a: {len(pts)} valid points from {len(runs)} runs ({', '.join(runs)}); "
          f"left out (leftover check failed): {sorted({q['var'] for q in bad}) or 'none'}")
    print(f"{'a/lam':>6s} {'d/lam':>6s} {'max|k_far|':>10s} {'|k_far(0)|':>10s} {'Sinha':>8s} {'meas/Sinha':>10s} "
          f"{'to cutoff':>9s} {'run':>5s} {'E/E0':>5s}")
    for q in pts:
        print(f"{q['al']:6.3f} {D_OVER_A * q['al']:6.2f} {q['kmax']:10.3e} {q['k0']:10.3e} {sinha(q['al']):8.1e} "
              f"{q['kmax'] / sinha(q['al']):10.3f} {cutoff_dist(q['al']):+9.3f} {q['var']:>5s} {q['E']:5.2f}")
    use = [q for q in pts if q["kmax"] > 10 * a.floor]
    X = np.log10([q["al"] for q in use])
    Y = np.log10([q["kmax"] for q in use])
    coef, se, r = lsq(X, Y)
    # leave-one-run-out jackknife (the five energies of a run are not independent)
    groups = sorted({q["var"] for q in use})
    pj = []
    for gv in groups:
        m = np.array([q["var"] != gv for q in use])
        if len(set(X[m])) >= 3:
            pj.append(lsq(X[m], Y[m])[0][1])
    pj = np.array(pj)
    g = len(pj)
    se_j = math.sqrt((g - 1) / g * float(np.sum((pj - pj.mean()) ** 2))) if g >= 2 else float("nan")
    print(f"\npower law over a/lam = {min(q['al'] for q in use):.2f} ... {max(q['al'] for q in use):.2f} "
          f"({math.log10(max(q['al'] for q in use) / min(q['al'] for q in use)):.2f} decades, {len(use)} points "
          f"above 10x the floor {a.floor:g}):")
    print(f"  log10 max|k_far| = {coef[0]:.3f} + p log10(a/lam), p = {coef[1]:.3f}; OLS s.e. {se:.3f} (too small: "
          f"points not independent); leave-one-run-out jackknife s.e. {se_j:.3f}; jackknife p range "
          f"{pj.min():.3f} ... {pj.max():.3f}")
    print("  residuals (decades): " + " ".join(f"{q['al']:.2f}:{v:+.2f}" for q, v in zip(use, r)))
    rms = math.sqrt(float(np.mean(r * r)))
    print(f"  rms residual {rms:.2f} decades, max {float(np.max(np.abs(r))):.2f}")
    for pf, name in ((0.0, "flat, p = 0"), (-1.5, "Sinha's p = -1.5")):
        c0 = float(np.mean(Y - pf * X))
        rr = Y - c0 - pf * X
        print(f"  fixed {name:16s}: best level 10^{c0:.2f}, rms residual {math.sqrt(float(np.mean(rr * rr))):.2f} decades")
    # per run: the largest over its five energies (one number per geometry)
    print("  per run (largest of its energies): " + " ".join(
        f"a{q['a']:g}:{max(v['kmax'] for v in pts if v['var'] == q['var']):.1e}" for q in pts if q["E"] == 1.0))
    # monotonicity
    km = np.array([q["kmax"] for q in pts])
    d = np.sign(np.diff(km))
    print(f"\nmonotonicity: {int(np.sum(d[1:] != d[:-1]))} sign changes of the successive differences in {len(km) - 1} steps "
          f"(a monotone law has 0)")
    rho = spearman(np.array([q["al"] for q in pts]), km)
    perm = np.array([spearman(np.array([q["al"] for q in pts]), rng.permutation(km)) for _ in range(a.nperm)])
    print(f"Spearman rank correlation of max|k_far| with a/lam: {rho:+.3f}; two-sided permutation p = "
          f"{float(np.mean(np.abs(perm) >= abs(rho))):.3f} ({a.nperm} permutations)")
    # the odd-mode cutoff hypothesis
    near = np.array([abs(cutoff_dist(q["al"])) <= 0.15 for q in pts])
    L = np.log10(km)
    diff = float(L[near].mean() - L[~near].mean())
    pd = np.array([(lambda m: L[m].mean() - L[~m].mean())(rng.permutation(near)) for _ in range(a.nperm)])
    print(f"odd-mode cutoff hypothesis: {int(near.sum())} points within 0.15 of a/lam = n/2 (n odd), mean log10 "
          f"max|k_far| higher by {diff:+.2f} decades than the other {int((~near).sum())}; one-sided permutation p = "
          f"{float(np.mean(pd >= diff)):.3f} (a hypothesis test on one geometry series, one wall, one grid)")
    # the same on the power-law fit's residuals (removes the trend: the n = 1 cutoff points are also the smallest a)
    nu = np.array([abs(cutoff_dist(q["al"])) <= 0.15 for q in use])
    dr = float(r[nu].mean() - r[~nu].mean())
    pr = np.array([(lambda m: r[m].mean() - r[~m].mean())(rng.permutation(nu)) for _ in range(a.nperm)])
    print(f"  on the fit's residuals (trend removed): higher by {dr:+.2f} decades, one-sided permutation p = "
          f"{float(np.mean(pr >= dr)):.3f}; the window 0.15 was chosen after seeing the data (post hoc)")
    top = sorted(pts, key=lambda q: -q["kmax"])[:8]
    print("  the eight largest: " + " ".join(f"{q['al']:.2f}({cutoff_dist(q['al']):+.2f}):{q['kmax']:.1e}" for q in top))
    # near field, one value per run
    runs_v = [q for q in pts if q["E"] == 1.0]
    if len(runs_v) >= 3:
        Xn = np.log10([q["a"] for q in runs_v])
        Yn = np.log10([q["kn"] for q in runs_v])
        cn, sen, rn = lsq(Xn, Yn)
        print(f"\nnear field (energy-integrated flux at L = max(8, 2d): the Fresnel number differs between runs), max "
              f"|kappa_near| over the slits' span: " + " ".join(f"a{q['a']:g}:{q['kn']:.1e}" for q in runs_v))
        print(f"  power law p = {cn[1]:.2f} (OLS s.e. {sen:.2f}, {len(runs_v)} runs), residuals "
              + " ".join(f"{v:+.2f}" for v in rn) + " decades")
    # cost
    print("\ncost per kappa (8 runs, 4 CPUs): " + " ".join(
        f"a{q['a']:g}: t_end {q['t_end']:.0f}, {q['spr']:.0f} s/run, {8 * q['spr'] / 60:.0f} CPU-min" for q in runs_v))
    # extrapolation
    lo, hi = pj.min(), pj.max()
    print("\nextrapolation to real plates: A HYPOTHESIS over 3-4 decades beyond the data, not a result. The spread "
          "uses the jackknife range of p and +-2 rms residuals; the ratios d/a, w/a, the wall and the edges of the other "
          "species differ from Bach's and from these runs:")
    xm = float(np.mean(X))
    for name, al in REAL:
        lx = math.log10(al)
        def at(pp):  # the line through the data's centroid with slope pp
            return float(np.mean(Y)) + pp * (lx - xm)
        vals = [at(lo), at(hi), at(coef[1])]
        print(f"  {name:22s} a/lam = {al:8.3g}: fit {10 ** vals[2]:.0e}, range {10 ** (min(vals) - 2 * rms):.0e} ... "
              f"{10 ** (max(vals) + 2 * rms):.0e}  (Sinha's thin-slit estimate {sinha(al):.0e})")


if __name__ == "__main__":
    main()
