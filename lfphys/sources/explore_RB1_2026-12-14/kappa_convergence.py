# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""RB1 design, step D-R03: the numerical floor of Sorkin's kappa, and the sets of runs of the design (closures and
walls W1, the scaling with a/lambda A, the tunnelling window T1: a table each). Runs ``kappa_tdse`` for a set of variants of one
geometry (grid step, time step, window, absorbing layers, run length, far-field line, screen distance), each with
all eight closures, then compares every variant with the reference (the finest) on fixed screen points (x a whole
number of lambda: a sample of every grid used) and fixed far-field angles:

  e_P      the error of ONE run's pattern: max |P_ABC - P_ABC(ref)| / P_ABC(ref)(centre) on |x| <= x_cmp
  e_kappa  the error of kappa: max |kappa - kappa(ref)| on the same points (kappa is already normalised)

If the eight runs' discretisation errors did not cancel in eps, e_kappa would be of the order of e_P (times a few);
if they cancel, e_kappa ~ e_P |kappa| (a relative error of kappa). Resumable: a variant whose .json exists is not
run again.

Usage: python kappa_convergence.py --set S1 --run      (heavy: under the host's lock)
       python kappa_convergence.py --set S1 --report   (reads the saved runs, writes runs/conv_<set>.txt)
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kappa_tdse as K  # noqa: E402

SETS = {
    # Bach et al. 2013's plate ratios (a : d : w = 62 : 272 : 100 nm) at a = 1 lambda
    "S1": dict(base=dict(a=1.0, d=4.4, w=1.6, V0=2.5, Ww=0.0, edge=0.5, L=8.0, sx=5.0, sz=2.0, X=24.0, t_max=30.0,
                         tol=1e-7, energies=[1.0]),
               variants={
                   "h7": dict(h=1 / 7), "h8": dict(h=1 / 8), "h10": dict(h=1 / 10), "h12": dict(h=1 / 12),
                   "h16": dict(h=1 / 16),
                   "dt0.2": dict(h=1 / 8, dtE=0.2), "dt0.05": dict(h=1 / 8, dtE=0.05),
                   "dt0.025": dict(h=1 / 8, dtE=0.025),
                   "X32": dict(h=1 / 8, X=32.0), "absw10": dict(h=1 / 8, abs_w=10.0),
                   "absW1": dict(h=1 / 8, abs_W=1.0), "absW4": dict(h=1 / 8, abs_W=4.0),
                   "tol1e-9": dict(h=1 / 8, tol=1e-9), "zf4": dict(h=1 / 8, zf_gap=4.0),
               },
               ref="h16", x_cmp=6.0),
    # how a slit is closed, and what the wall is (S1's geometry and grid h = 1/8)
    "W1": dict(kind="table", base=dict(a=1.0, d=4.4, w=1.6, V0=2.5, Ww=0.0, edge=0.5, L=8.0, sx=5.0, sz=2.0, X=24.0,
                                       t_max=40.0, tol=1e-9, energies=[1.0], h=1 / 8),
               variants={
                   "plug": dict(),
                   "absplug": dict(closure="plugvw", plug_V=0.0, plug_W=2.0),
                   "front1": dict(closure="front", mask_gap=1.0, mask_t=1.0, mask_over=0.5),
                   "front3": dict(closure="front", mask_gap=3.0, mask_t=1.0, mask_over=0.5),
                   "back1": dict(closure="back", mask_gap=1.0, mask_t=1.0, mask_over=0.5),
                   # the far-field line must lie beyond a mask behind the plate (back1's line at w/2 + 1.5 runs
                   # through its mask, w/2 + 1 ... w/2 + 2: its far field is not valid, its near field is)
                   "back1_zf4": dict(closure="back", mask_gap=1.0, mask_t=1.0, mask_over=0.5, zf_gap=4.0),
                   "black": dict(V0=0.0, Ww=2.0),
                   "black_reflplug": dict(V0=0.0, Ww=2.0, closure="plugvw", plug_V=2.5, plug_W=0.0),
                   "V5": dict(V0=5.0),
                   "thin0.5": dict(w=0.5),
               }),
    # the tunnelling window: slits A, C (1 lambda) at -+2 lambda, B a window of lowered height in a light sheet
    # (1/e^2 radius 0.5 lambda, height 6 E0); open_V_B = 0 is the ordinary triple slit
    "T1": dict(kind="table", base=dict(a=1.0, d=2.0, w=0.5, V0=6.0, Ww=0.0, edge=0.4, L=6.0, sx=3.0, sz=2.0, X=17.0,
                                       t_max=40.0, tol=1e-9, energies=[0.8, 1.0, 1.25], h=1 / 10, profile="gauss"),
               variants={f"VB{v:g}": dict(open_V_B=v) for v in (0.0, 0.6, 1.0, 1.5, 2.0, 3.0)}),
}
# the scaling of kappa with a / lambda at Bach et al.'s ratios (d = 4.4 a, w = 1.6 a), a short packet (far field at
# five energies), and a thin wall (w = 0.5 lambda) for comparison with the thin-slit estimate
SETS["A"] = dict(kind="table", base=dict(V0=2.5, Ww=0.0, edge=0.5, sz=0.6, t_max=60.0, tol=1e-9, h=1 / 8,
                                         energies=[0.7, 0.85, 1.0, 1.15, 1.3]), variants={})
for _a in (0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 4.0):
    _d = 4.4 * _a
    SETS["A"]["variants"][f"a{_a:g}"] = dict(a=_a, d=_d, w=1.6 * _a, sx=1.2 * _d, X=_d + _a + 14.0, L=max(8.0, 2 * _d))
# a = 3 lambda with t_max = 60 failed the leftover check (pass 1 unsettled; the runs ring in the slit channels' near-
# cutoff modes, e-fold time ~2.2 at a = 2: norm_trace.py, D-R03b): rerun with a cap of 160 (pass 1 still stops each
# closure at norm < tol, so the cap costs nothing when it is not reached). a = 4 lambda is not rerun (D-R03b: its
# estimated end time ~225, ~1.7 CPU-hours per kappa; the old t_max = 60 run stays in runs/old_A_tmax60/).
SETS["A"]["variants"]["a3"]["t_max"] = 160.0
del SETS["A"]["variants"]["a4"]
# (the thin-wall series w = 0.5 lambda was dropped before it ran: W1/thin0.5 showed that a wall of 0.5 lambda at
# V0 = 2.5 E0 with 0.5-lambda edges is transparent, c_0/c_A = 1.3: not a thin slit; a thin opaque wall needs a higher
# V0, i.e. a finer grid)


def params(setname, var):
    s = SETS[setname]
    p = K.defaults()
    p.update(s["base"])
    p.update(s["variants"][var])
    return p


def run(setname, outdir, jobs, only=None):
    os.makedirs(outdir, exist_ok=True)
    for var in SETS[setname]["variants"]:
        if only and var not in only:
            continue
        stem = os.path.join(outdir, f"{setname}_{var}")
        if os.path.exists(stem + ".json"):
            continue
        p = params(setname, var)
        res, comb = K.compute(p, jobs)
        s = K.summary(p, res, comb)
        np.savez_compressed(stem + ".npz", x=comb["x"], thetas=comb["thetas"],
                            **{f"near_{c}": comb["near"][c] for c in K.CONFIGS},
                            **{f"farA{E:g}_{c}": comb["far"][E]["A"][c] for E in comb["far"] for c in K.CONFIGS},
                            **{f"F{E:g}_{c}": comb["F"][E][c] for E in comb["F"] for c in K.CONFIGS}, zf=comb["zf"])
        with open(stem + ".json", "w") as f:
            json.dump(s, f, indent=1)
        print(var, json.dumps({k: v for k, v in s.items() if k != "params"}), flush=True)


def load(stem, E=1.0):
    z = np.load(stem + ".npz")
    s = json.load(open(stem + ".json"))
    x = z["x"]
    near = {c: z[f"near_{c}"] for c in K.CONFIGS}
    # the far field recomputed from the saved lines with the taper (``kappa_tdse.far_field``), not the run's own
    p = s["params"]
    k = K.K0 * math.sqrt(E)
    A = {c: K.far_field(z[f"F{E:g}_{c}"], x, k, z["thetas"], p["X"] - p["abs_w"], p.get("taper", 4.0))
         for c in K.CONFIGS}
    return s, x, near, z["thetas"], A


def connected(A):
    """Moebius inversion over the closures: c_T with A_S = sum_{T subset S} c_T."""
    c = {"0": A["0"]}
    for s1 in "ABC":
        c[s1] = A[s1] - A["0"]
    for pair in ("AB", "BC", "AC"):
        c[pair] = A[pair] - c[pair[0]] - c[pair[1]] - c["0"]
    c["ABC"] = A["ABC"] - sum(c[q] for q in ("0", "A", "B", "C", "AB", "BC", "AC"))
    return c


def table_report(setname, outdir):
    S = SETS[setname]
    out = [f"set {setname}: base {json.dumps(S['base'])}", ""]
    hdr = (f"{'variant':15s} {'grid':>11s} {'steps':>6s} {'s/run':>6s} {'k_near(0)':>10s} {'max|kn|':>9s} "
           f"{'left/k2':>8s} {'E/E0':>5s} {'a/lam_E':>7s} {'k_far(0)':>10s} {'max|kf|30':>9s} {'pair/eps':>8s} {'c0/cA':>8s} "
           f"{'cB/cA':>8s} {'|cAC|/|cA|':>10s} {'k_Sinha':>8s}")
    out.append(hdr)
    for var in S["variants"]:
        stem = os.path.join(outdir, f"{setname}_{var}")
        if not os.path.exists(stem + ".json"):
            continue
        s = json.load(open(stem + ".json"))
        p = s["params"]
        for ie, E in enumerate(p["energies"]):
            s_, x, near, th, A = load(stem, E)
            i0 = int(np.argmin(np.abs(x)))
            kn, _ = kappa_of(near, i0)
            core = np.abs(x) <= p["d"] + p["a"]
            j0 = int(np.argmin(np.abs(th)))
            Pf = {c: np.abs(A[c]) ** 2 for c in K.CONFIGS}
            kf, eps = kappa_of(Pf, j0)
            m30 = np.abs(th) <= math.radians(30)
            c = connected(A)
            pair = 2 * np.real(np.conj(c["A"]) * c["BC"] + np.conj(c["B"]) * c["AC"] + np.conj(c["C"]) * c["AB"])
            lam_E = 1.0 / math.sqrt(E)
            ks = 0.03 * lam_E ** 1.5 / (math.sqrt(p["d"]) * p["a"])
            lo = s.get("leftover", {})
            worst = max((v["ratio_to_kappa2"] for v in lo.values()), default=float("nan"))
            lead = (f"{var:15s} {str(s['grid']):>11s} {s['steps']:6d} {np.mean(s['seconds_per_run']):6.0f} "
                    f"{kn[i0]:10.3e} {np.max(np.abs(kn[core])):9.2e} {worst:8.1e}") if ie == 0 else " " * 75
            out.append(f"{lead} {E:5.2f} {p['a'] / lam_E:7.2f} {kf[j0]:10.3e} {np.max(np.abs(kf[m30])):9.2e} "
                       f"{pair[j0] / eps[j0] if eps[j0] else float('nan'):8.3f} {abs(c['0'][j0] / c['A'][j0]):8.1e} "
                       f"{abs(c['B'][j0] / c['A'][j0]):8.2e} {abs(c['AC'][j0] / c['A'][j0]):10.2e} {ks:8.1e}")
    out += ["", "k_near(0): kappa at the screen's centre (energy-integrated flux); k_far: the far field at energy E "
            "(kappa normalised by the triple pattern's centre at that E); pair/eps: the share of eps(0) in the looped-pair "
            "terms 2 Re(c_A* c_BC + c_B* c_AC + c_C* c_AB) (c: the connected amplitudes, Moebius inversion over the "
            "closures); left/k2: the largest leftover norm of the eight runs at the common end time over "
            "kappa_scale^2 (the check: <= 1e-2); c0/cA: the closed plate's amplitude (through the wall) over slit A's; cB/cA: the middle "
            "aperture's direct amplitude over A's; k_Sinha: 0.03 lam^1.5/(d^0.5 a) (thin slit, Fraunhofer)."]
    txt = "\n".join(out)
    with open(os.path.join(outdir, f"table_{setname}.txt"), "w") as f:
        f.write(txt + "\n")
    print(txt)


def kappa_of(P, i0):
    eps = sum(K.SIGN[c] * P[c] for c in K.CONFIGS)
    return eps / P["ABC"][i0], eps


def report(setname, outdir):
    S = SETS[setname]
    xc = S["x_cmp"]
    pts = np.arange(-xc, xc + 0.5, 1.0)
    th_cmp = np.radians(np.arange(-30, 31, 1.0))
    rows, data = [], {}
    for var in S["variants"]:
        stem = os.path.join(outdir, f"{setname}_{var}")
        if not os.path.exists(stem + ".json"):
            continue
        s, x, near, th, A = load(stem)
        idx = [int(np.argmin(np.abs(x - q))) for q in pts]
        assert np.allclose(x[idx], pts, atol=1e-9), var
        i0 = int(np.argmin(np.abs(x)))
        kn, _ = kappa_of(near, i0)
        Pf = {c: np.abs(A[c]) ** 2 for c in K.CONFIGS}
        j0 = int(np.argmin(np.abs(th)))
        kf, _ = kappa_of(Pf, j0)
        jj = [int(np.argmin(np.abs(th - q))) for q in th_cmp]
        data[var] = dict(s=s, Pn=near["ABC"][idx] / near["ABC"][i0], kn=kn[idx], Pf=Pf["ABC"][jj] / Pf["ABC"][j0],
                         kf=kf[jj], A={c: A[c][jj] for c in K.CONFIGS})
    ref = data.get(S["ref"])
    out = [f"set {setname}: base {json.dumps(S['base'])}", f"reference variant: {S['ref']}; near-field points x = "
           f"{pts[0]:g}..{pts[-1]:g} lambda (step 1), far-field angles -30..30 deg (step 1)", ""]
    hdr = (f"{'variant':9s} {'grid':>11s} {'steps':>6s} {'s/run':>6s} {'kappa_n(0)':>11s} {'max|kn|':>9s} "
           f"{'kappa_f(0)':>11s} {'max|kf|':>9s} {'e_P near':>9s} {'e_k near':>9s} {'e_P far':>9s} {'e_k far':>9s}")
    out.append(hdr)
    for var, d in data.items():
        s = d["s"]
        if ref is not None and var != S["ref"]:
            ePn = np.max(np.abs(d["Pn"] - ref["Pn"]))
            ekn = np.max(np.abs(d["kn"] - ref["kn"]))
            ePf = np.max(np.abs(d["Pf"] - ref["Pf"]))
            ekf = np.max(np.abs(d["kf"] - ref["kf"]))
            errs = f"{ePn:9.2e} {ekn:9.2e} {ePf:9.2e} {ekf:9.2e}"
        else:
            errs = f"{'(ref)':>9s} {'':9s} {'':9s} {'':9s}"
        out.append(f"{var:9s} {str(s['grid']):>11s} {s['steps']:6d} {np.mean(s['seconds_per_run']):6.0f} "
                   f"{d['kn'][len(pts) // 2]:11.4e} {np.max(np.abs(d['kn'])):9.2e} {d['kf'][len(th_cmp) // 2]:11.4e} "
                   f"{np.max(np.abs(d['kf'])):9.2e} {errs}")
    out.append("")
    out.append("e_P: one run's (ABC) pattern error, units of its central value; e_k: kappa's absolute error. A floor "
               "that does not cancel shows as e_k ~ e_P; a relative error as e_k ~ e_P * max|kappa|.")
    if ref is not None:
        # the connected amplitudes (Moebius inversion over the closures), far field, reference variant
        A = ref["A"]
        c = {"0": A["0"]}
        for s1 in "ABC":
            c[s1] = A[s1] - A["0"]
        for pair in ("AB", "BC", "AC"):
            c[pair] = A[pair] - c[pair[0]] - c[pair[1]] - c["0"]
        c["ABC"] = A["ABC"] - sum(c[q] for q in ("0", "A", "B", "C", "AB", "BC", "AC"))
        j = len(th_cmp) // 2
        n0 = abs(A["ABC"][j])
        out.append("")
        out.append(f"connected far-field amplitudes at theta = 0 (reference), units of |A_ABC(0)|:")
        for key in ("0", "A", "B", "C", "AB", "BC", "AC", "ABC"):
            out.append(f"  c_{key:3s} = {abs(c[key][j]) / n0:10.3e}")
        P = {q: np.abs(A[q]) ** 2 for q in K.CONFIGS}
        eps = sum(K.SIGN[q] * P[q] for q in K.CONFIGS)
        pair_terms = 2 * np.real(np.conj(c["A"]) * c["BC"] + np.conj(c["B"]) * c["AC"] + np.conj(c["C"]) * c["AB"])
        out.append(f"  eps(0)/|A_ABC(0)|^2 = {eps[j] / n0**2:.4e}; 2 Re sum c_j* c_kl = {pair_terms[j] / n0**2:.4e} "
                   f"(the looped-pair term); rest {(eps[j] - pair_terms[j]) / n0**2:.2e}")
    txt = "\n".join(out)
    with open(os.path.join(outdir, f"conv_{setname}.txt"), "w") as f:
        f.write(txt + "\n")
    print(txt)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--set", default="S1", choices=sorted(SETS), help="S1 (convergence), W1 (closures and walls), "
                    "A (kappa against a/lambda), T1 (the tunnelling window)")
    ap.add_argument("--run", action="store_true")
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--only", nargs="*", default=None)
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--outdir", default="runs", help="output folder (default: runs/ in the working directory)")
    a = ap.parse_args()
    if a.run:
        run(a.set, a.outdir, a.jobs, a.only)
    if a.report:
        if SETS[a.set].get("kind") == "table":
            table_report(a.set, a.outdir)
        else:
            report(a.set, a.outdir)


if __name__ == "__main__":
    main()
