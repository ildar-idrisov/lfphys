# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""RB1 design, step D-R01 (2026-12-14): the fringe shift of the time-dependent Aharonov-Bohm runs (r01_tdab.py)
against the published predictions.

For each run: the fringe phase near the axis (r12's windowed Fourier component at the fringe frequency) minus that of
the run without flux, as a fraction F of the static shift 2 pi s1 (F = 1: the full static AB shift, 0: none), and the
visibility relative to the run without flux; the same per arrival-time bin at the screen. Predictions, each turned
into F for the run's flux history s(t):

* LI (the line integral q int A(r(t), t) . v dt along the two unperturbed classical paths; first order; the form of
  Rai Choudhury & Mahajan 2019, Eq. 22): F = int s(t)/s1 (-df/dt) dt, f the fraction of the paths' winding round
  the tube still to come when the particle is at a point of its path (paths along x = -+d/2 up to the slits, then
  straight to the screen's axis point, travelled at the mean speed); the time-integrated value from the arrival bins
  of the run without flux;
* SV/MS (Singleton & Vagenas 2013; Macdougall & Singleton 2014): only the flux static before any change: F = 0 for
  a flux switched on after the emission;
* J (Jing et al. 2017): the instantaneous flux at detection: F = s(t_arr)/s1;
* W (Wakamatsu 2024, Eq. 124): the flux averaged over the transit from emission (t = 0) to detection;
* G (Gao 2025, Eq. 21; Wakamatsu 2026, Eq. 93): the flux when the paths begin: F = s(0)/s1.

Usage (Docker): python -I r01_analyse.py <run dir> [--ref none]
"""
import argparse
import cmath
import glob
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "visualizations"))  # the repository's visualizations/
import os as _os  # noqa: E402
import sys as _sys  # noqa: E402
_REPO = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..")  # lfphys/sources/<this>/
for _p in ("lfphys", "visualizations", _os.path.join("visualizations", "server")):  # the engine, read-only
    _p = _os.path.normpath(_os.path.join(_REPO, _p))
    if _p not in _sys.path:
        _sys.path.append(_p)
from r12_double_slit_2d.engine import apparatus as AP  # noqa: E402


def f_wind(z, d, L):
    """Fraction of the two paths' winding (2 pi in total) still to come at z (along the path)."""
    z = np.asarray(z, float)
    up = 0.5 - np.arctan(2 * z / d) / np.pi
    x1 = 0.5 * d * np.clip(1 - z / L, 0, None)
    down = (0.5 * np.pi - np.arctan2(z, x1)) / np.pi
    return np.where(z <= 0, up, np.where(z < L, down, 0.0))


def history(a):
    case, s1, ts, tau = a["case"], a["s1"], a["ts"], a["tau"]
    if case == "static":
        return lambda t: np.ones_like(t)
    if case == "none":
        return lambda t: np.zeros_like(t)
    if case == "switch":
        return lambda t: (t >= ts).astype(float)
    if case == "off":
        return lambda t: (t < ts).astype(float)
    if case == "ramp":
        return lambda t: np.clip((t - ts) / tau, 0, 1)
    raise ValueError(case)


def predict_LI(a, t_arr, v, zL):
    """F along the path arriving at the screen's axis at t_arr: int s(t) (-df/dt) dt. The particle moves at v along
    the path (x = d/2 up to the slits, then the straight line to (0, zL)); at time t it is the arc length
    v (t_arr - t) before the end; f from its azimuth about the tube. (The first version measured the distance along z
    instead of along the slanted second leg, which mistimed the parts behind the slits by (d/2)^2/2L: 0.27 lambda at
    d = 8, 1.07 lambda at d = 16 [error in earlier, found by the d = 16 family].)"""
    sfun = history(a)
    d, L = a["d"], zL
    c = math.sqrt(1 + (0.5 * d / L) ** 2)           # arc length per unit z on the second leg
    S_tot = L * c
    t = np.linspace(t_arr - (S_tot + 400 * d) / v, t_arr, 200001)
    arc = S_tot - v * (t_arr - t)                   # arc length from the slit's centre (negative upstream)
    z = np.where(arc <= 0, arc, arc / c)
    x1 = np.where(arc <= 0, 0.5 * d, 0.5 * d * np.clip(1 - z / L, 0, None))
    f = np.where(z < L, (0.5 * np.pi - np.arctan2(z, x1)) / np.pi, 0.0)
    s = sfun(t)
    # F = sum s(t) (f(t) - f(t + dt)), plus s at the start times the winding already done before it (1 - f[0])
    return float(s[0] * (1.0 - f[0]) + np.sum(0.5 * (s[1:] + s[:-1]) * (f[:-1] - f[1:])))


def predictions(a, t_arr):
    s = history(a)
    sv = float(s(np.array([0.0]))[0]) if a["case"] in ("static", "off") else 0.0
    J = float(s(np.array([t_arr]))[0])
    tt = np.linspace(0, t_arr, 4001)
    W = float(np.trapezoid(s(tt), tt) / t_arr) if t_arr > 0 else 0.0
    G = float(s(np.array([0.0]))[0])
    return {"SV": sv, "J": J, "W": W, "G": G}


def load(d):
    runs = {}
    for p in sorted(glob.glob(os.path.join(d, "*.json"))):
        runs[os.path.basename(p)[:-5]] = json.load(open(p))
    return runs


def phase_of(x, P, period):
    V, ph = AP.fringes(np.asarray(x), np.asarray(P), period)
    return V, ph


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("rundir")
    ap.add_argument("--ref", default="none")
    ap.add_argument("--min_weight", type=float, default=0.01, help="bins with less of the near-axis flux are skipped")
    ap.add_argument("--bins", action="store_true", help="print the arrival-time-resolved table of each run")
    a = ap.parse_args()
    runs = load(a.rundir)
    ref = runs[a.ref]
    x = np.array(ref["x"])
    period = ref["period"]
    Pref = np.array(ref["P_near"])
    V0, ph0 = phase_of(x, Pref, period)
    Jref = np.array(ref["Jt"])
    wb = Jref[:, np.abs(x) <= 2 * period].sum(axis=1)
    wb = np.clip(wb, 0, None)
    wb = wb / wb.sum()
    tb = (np.arange(len(wb)) + 0.5) * ref["bin"]
    ph0b = np.array([phase_of(x, Jref[i], period)[1] if wb[i] > 1e-4 else np.nan for i in range(len(wb))])
    print(f"reference run '{a.ref}': grid {ref['grid']} h={ref['h']:.4g} dt={ref['dt']:.4g}; visibility {V0:.5f}, "
          f"phase {ph0:+.6f}; t_pass {ref['t_pass']:.3f}, d/v = {ref['args']['d'] / ref['v0']:.3f}, "
          f"sigma_z/v = {ref['args']['sigma_z'] / ref['v0']:.3f}; mean arrival {np.sum(wb * tb):.3f}")
    print("F = (fringe phase - reference) / (2 pi s1); visibility relative to the reference; predictions LI (line "
          "integral along the paths, time-integrated over the reference's arrivals), SV/MS, J, W, G (see --help)")
    hdr = f"{'run':>22} {'ts-tp':>7} {'F_run':>9} {'V/V0':>7} | {'LI':>8} {'|LI|':>6} {'SV':>5} {'J':>6} {'W':>6} {'G':>5}"
    print(hdr)
    for name, r in runs.items():
        if name == a.ref:
            continue
        ar = r["args"]
        s1 = ar["s1"] if ar["case"] != "none" else 1.0
        V, ph = phase_of(x, r["P_near"], period)
        F = math.remainder(ph - ph0, 2 * math.pi) / (2 * math.pi * s1)
        # predictions averaged over the arrival-time distribution (complex average for LI: the fringes' mixture)
        acc = 0j
        pr = {"SV": 0.0, "J": 0.0, "W": 0.0, "G": 0.0}
        for i in range(len(wb)):
            if wb[i] < 1e-5:
                continue
            Fl = predict_LI(ar, tb[i], r["v0"], r["zL"])
            acc += wb[i] * cmath.exp(2j * math.pi * s1 * Fl)
            pp = predictions(ar, tb[i])
            for k in pr:
                pr[k] += wb[i] * pp[k]
        FLI = cmath.phase(acc) / (2 * math.pi * s1)
        print(f"{name:>22} {ar['ts'] - r['t_pass']:+7.3f} {F:+9.5f} {V / V0:7.4f} | {FLI:+8.5f} {abs(acc):6.4f} "
              f"{pr['SV']:5.2f} {pr['J']:6.3f} {pr['W']:6.3f} {pr['G']:5.2f}")
        if a.bins:
            Jt = np.array(r["Jt"])
            for i in range(len(wb)):
                if wb[i] < a.min_weight:
                    continue
                Vb, phb = phase_of(x, Jt[i], period)
                Fb = math.remainder(phb - ph0b[i], 2 * math.pi) / (2 * math.pi * s1)
                Fl = predict_LI(ar, tb[i], r["v0"], r["zL"])
                pp = predictions(ar, tb[i])
                print(f"{'':>22}   t_arr {tb[i]:6.2f} w {wb[i]:.3f}  F {Fb:+8.4f}  LI {Fl:+8.4f}  J {pp['J']:.2f}  "
                      f"W {pp['W']:.3f}")


if __name__ == "__main__":
    main()
