# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""EX4 step E-Cell: the Energizer E91 cell model fitted to Energizer's published curves, and checked against those it
was not fitted to. Input: the JSON of ``ecell_digitise.py``. Output (stdout): every step's numbers and residuals, the
checks, and the data literal of ``lfphys.theories.models.cell.E91``'s fitted part.

1. Bulletin fig. 1 (dual pulse, 5 mA then 505 mA for 100.03 ms): v = base − ΔI·(R0 + Σ_k R_k(1 − e^(−t/τ_k))) during
   the pulse and the branches' relaxation after it, two RC branches, least squares on both phases (sampled every
   0.25 ms from 1.4 ms after each edge: the logger's sampling does not resolve the edge itself). Second method: the
   same fit to the pulse alone predicts the recovery; and a hold-out (fit with 14 ms of the recovery, predict the rest).
2. The E91's magnitude: fig. 2 («the total effective resistance of a fresh Energizer E91») at 21 °C over fig. 1's
   r(100 ms): every fast resistance scaled by it; f(T) = fig. 2 / fig. 2(21 °C).
3. g(Q): handbook fig. 10's «1 Sec Ri» (median per hour, made non-decreasing) over its start, against the charge drawn
   (50 mA plus the 500 mA 1 s pulses every 12 minutes; the 10 mA phase's length is not printed and is neglected).
4. E(Q) (a monotone table), the slow branch R3(Q) (log table) and C3: least squares on handbook figs. 10 (50 mA),
   12 (100 mA), 5 (250 mA at 20 °C) and 14 (capacity to 0.9 V continuous and 10 s on / 90 s off at 250, 500,
   1000 mA), with the fast branches at their steady state (all phases ≥ 10 s ≫ τ2); and fig. 10's first pulse on the
   fresh cell (t = 0: the last 10 mA sample before the pulse and the 500 mA sample at its end, 1 s; R-E4a C1: the
   fit's first interval of E(Q) had been held only by fig. 12's first point, and E(0) came out 17–35 mV above these
   samples), the fast branches' step response in closed form (the 10 mA phase's length is not printed: taken as
   steady, which moves the 10 mA value by at most 0.01 A · R2 = 0.7 mV), the slow branch at rest (0.5 A for 1 s
   charges it by 0.04 mV); and a knot of E(Q) at 0.02 A·h, where figs. 10 and 12 have their first points after the
   start (without it the first interval, 0–0.05 A·h, misses those points by up to 44 mV); ``--as-e-cell`` repeats
   E-Cell's fit (no first pulse, no 0.02 A·h knot) and reproduces its literal. 4b: the slow branch's activation
   energy (Arrhenius) fitted to fig. 5 at 0 and −20 °C, the other parameters held.
5. Checks (not fitted): the E91 data sheet's hours to 0.8 V and 1.2 V at 10–1000 mA, mAh to 0.8 V at 10–2000 mA,
   capacity bars; the industry standard tests (resistive and current loads, intermittent); handbook fig. 13; fig. 11
   against fig. 2.

Usage (Docker; the engine's Pchip from the repository): python ecell_fit.py ecell_digitise.json > ecell_fit.txt
(about five minutes on four cores; ``--json PATH`` also writes the literal and the checks as JSON); the whole chain from
the downloads: ``ecell_run.sh``.
"""
import argparse
import json
import math
import sys

import numpy as np
from scipy.optimize import least_squares

from pathlib import Path  # noqa: E402

for _p in (Path(__file__).resolve().parents[2], Path("/lf/lfphys")):   # in lfphys/sources/explore_EX4_…/, or Docker
    if (_p / "lfphys" / "__init__.py").exists():
        sys.path.insert(0, str(_p))
        break
from lfphys.theories.models.circuit_devices import Pchip  # noqa: E402

DQ = 0.001   # Ah: the grid of the simulator's tables


# ------------------------------------------------------------------------------------------------------------- model
class Model:
    """E(Q), R_fast(Q) = RF0·g(Q), R3(Q) sampled on a fine grid of the charge with the engine's Pchip."""

    def __init__(self, QE, E, gQ, g, RF0, QS, lR3, C3, Qmax=3.2):
        self.Qg = np.arange(0.0, Qmax, DQ)
        self.Eg = np.asarray(Pchip(QE, E, extrapolate="linear")(self.Qg), float)
        self.Gg = np.asarray(Pchip(gQ, g, extrapolate="hold")(self.Qg), float) * RF0
        self.Rg = 10.0 ** np.asarray(Pchip(QS, lR3, extrapolate="hold")(self.Qg), float)
        self.C3 = C3
        self.n = len(self.Qg) - 1

    def at(self, Qa):
        x = Qa / DQ
        k = min(int(x), self.n - 1)
        w = x - k
        return ((1 - w) * self.Eg[k] + w * self.Eg[k + 1], (1 - w) * self.Gg[k] + w * self.Gg[k + 1],
                (1 - w) * self.Rg[k] + w * self.Rg[k + 1])


def run(m, kind, val, cutoff, fT=1.0, on_s=None, off_s=0.0, per_day_s=None, hstep=600.0, t_max_h=400.0,
        record=False, fS=None):
    """A discharge at a constant current ("I", A) or resistance ("R", Ω): continuous (on_s None, sub-steps of hstep),
    or on_s on / off_s off, with per_day_s of on-time per day and the rest of the 24 h at rest. The slow branch is
    updated exactly over each sub-step with its parameters frozen at the sub-step's middle (a linear ODE: an
    exponential; second order in the sub-step), the voltage from E and R_fast at the sub-step's end, the fast branches
    at their steady state; fT scales the fast resistances, fS (default fT) the slow one, whose capacitance scales as
    1/fS (its time constant held). The loaded voltage is taken at the end of each on step (the industry tests' CCV). Returns
    the on-time (h) at the cutoff (interpolated) and, with record, (on_h, V)."""
    fS = fT if fS is None else fS
    v, Q, on, day_on, last = 0.0, 0.0, 0.0, 0.0, None
    C = m.C3 / fS               # the slow branch's time constant independent of the temperature (stated)
    ts, vs = [], []
    if record and kind == "I":          # the start: the fast branches at their steady state, the slow one at rest
        E0, Rf0, _ = m.at(0.0)
        ts.append(0.0)
        vs.append(E0 - val * Rf0 * fT)
    step = hstep if on_s is None else on_s
    n = max(1, int(math.ceil(step / hstep)))
    h = step / n
    while on < t_max_h:
        for _ in range(n):
            # the parameters at the sub-step's middle (second order in the sub-step), the voltage at its end
            Ip = val if kind == "I" else (last[1] / val if last is not None else m.at(Q / 3600.0)[0] / val)
            E, Rf, R3 = m.at((Q + 0.5 * Ip * h) / 3600.0)
            Rf, R3 = Rf * fT, R3 * fS
            if kind == "I":
                I = val
                v = I * R3 + (v - I * R3) * math.exp(-h / (R3 * C))
            else:
                Rs = val + Rf
                k = 1.0 / Rs + 1.0 / R3
                vinf = (E / Rs) / k
                v = vinf + (v - vinf) * math.exp(-h * k / C)
                I = (E - v) / Rs
            Q += I * h
            on += h / 3600.0
            E1, Rf1, _ = m.at(Q / 3600.0)
            V = E1 - I * Rf1 * fT - v
            if kind == "R":
                V = (E1 - v) * val / (val + Rf1 * fT)
                I = V / val
            if record:
                ts.append(on)
                vs.append(V)
            if V < cutoff:
                tc = on if last is None else last[0] + (on - last[0]) * (last[1] - cutoff) / (last[1] - V)
                return tc, (np.array(ts), np.array(vs))
            last = (on, V)
        if on_s is None:
            continue
        tau = m.at(Q / 3600.0)[2] * fS * C
        day_on += on_s
        if per_day_s is not None and day_on >= per_day_s - 1e-9:
            rest = 86400.0 - day_on / on_s * (on_s + off_s) + off_s
            v *= math.exp(-max(rest, off_s) / tau)
            day_on = 0.0
        elif off_s > 0:
            v *= math.exp(-off_s / tau)
    return float("nan"), (np.array(ts), np.array(vs))


# ------------------------------------------------------------------------------------------------------------- steps
def fit_fig1(D):
    d = D["bulletin_fig1"]
    t = np.array(d["t_ms"]) * 1e-3
    V = np.array(d["V"])
    o = np.argsort(t, kind="stable")
    t, V = t[o], V[o]
    t_on, t_off, dI = 11.750e-3, 111.781e-3, 0.5
    base = float(np.median(V[t < t_on - 1e-4]))
    g = lambda a, b: (lambda x: (x, np.interp(x, t, V)))(np.arange(a, b, 0.25e-3))  # noqa: E731
    gp, vp = g(t_on + 1.4e-3, t_off - 0.2e-3)
    gr, vr = g(t_off + 1.4e-3, t.max())

    def model(p, tt):
        R0, R1, t1, R2, t2 = p
        s, r, Tp = tt - t_on, tt - t_off, t_off - t_on
        pul = R0 + R1 * (1 - np.exp(-s / t1)) + R2 * (1 - np.exp(-s / t2))
        rec = R1 * (1 - np.exp(-Tp / t1)) * np.exp(-r / t1) + R2 * (1 - np.exp(-Tp / t2)) * np.exp(-r / t2)
        return base - dI * np.where(tt < t_off, pul, rec)

    lo, hi = [0, 0, 1e-4, 0, 1e-3], [1, 2, 1.0, 2, 100]
    gg, vv = np.concatenate([gp, gr]), np.concatenate([vp, vr])
    res = least_squares(lambda p: model(p, gg) - vv, [0.12, 0.05, 5e-3, 0.05, 0.05], bounds=(lo, hi))
    p = res.x
    r = res.fun
    sig = np.sqrt(np.diag(np.linalg.inv(res.jac.T @ res.jac) * np.mean(r ** 2)))
    rms_p, rms_r = np.sqrt(np.mean(r[:len(gp)] ** 2)), np.sqrt(np.mean(r[len(gp):] ** 2))
    print("1. fig. 1: base %.5f V; R0 %.5f ± %.5f Ω, R1 %.5f ± %.5f Ω, τ1 %.3f ± %.3f ms, R2 %.4f ± %.4f Ω, "
          "τ2 %.1f ± %.1f ms" % (base, p[0], sig[0], p[1], sig[1], p[2] * 1e3, sig[2] * 1e3, p[3], sig[3],
                                 p[4] * 1e3, sig[4] * 1e3))
    print("   residual: pulse rms %.3f mV, recovery rms %.3f mV, max %.3f mV (n %d; the drawing's pixel steps "
          "1.7–1.9 mV)" % (1e3 * rms_p, 1e3 * rms_r, 1e3 * np.abs(r).max(), len(r)))
    r100 = p[0] + p[1] * (1 - math.exp(-0.1 / p[2])) + p[3] * (1 - math.exp(-0.1 / p[4]))
    print("   r(100 ms) %.5f Ω (the text: 0.107 V / 0.5 A = 0.214 Ω)" % r100)
    rp = least_squares(lambda q: model(q, gp) - vp, p, bounds=(lo, hi))
    rr = model(rp.x, gr) - vr
    print("   second method: fitted to the pulse alone %s, it predicts the recovery to rms %.3f mV, max %.3f mV"
          % (np.round(rp.x, 5).tolist(), 1e3 * np.sqrt(np.mean(rr ** 2)), 1e3 * np.abs(rr).max()))
    cut = gr < t_off + 14e-3
    rh = least_squares(lambda q: model(q, np.concatenate([gp, gr[cut]])) - np.concatenate([vp, vr[cut]]), p,
                       bounds=(lo, hi))
    rx = model(rh.x, gr[~cut]) - vr[~cut]
    print("   hold-out: fitted with 14 ms of the recovery %s, the last 14 ms predicted to rms %.3f mV, max %.3f mV"
          % (np.round(rh.x, 5).tolist(), 1e3 * np.sqrt(np.mean(rx ** 2)), 1e3 * np.abs(rx).max()))
    return {"R0": p[0], "R1": p[1], "tau1": p[2], "R2": p[3], "tau2": p[4], "sigma": sig.tolist(),
            "rms_V": float(np.sqrt(np.mean(r ** 2))), "max_V": float(np.abs(r).max()), "r100": r100}


def fig2_table(D):
    T, R = np.array(D["bulletin_fig2"]["T_C"]), np.array(D["bulletin_fig2"]["R"])
    u, iu = np.unique(T.round(1), return_index=True)
    Tu, Ru = u, R[iu]
    # the drawing's polyline has repeated vertices along its pixel steps: keep one point per 2.5 °C band
    keep = [0]
    for k in range(1, len(Tu)):
        if Tu[k] - Tu[keep[-1]] >= 2.4 or k == len(Tu) - 1:
            keep.append(k)
    Tk, Rk = Tu[keep], Ru[keep]
    Rk = np.minimum.accumulate(Rk)           # non-increasing with temperature (the curve is; pixel steps aside)
    return Tk, Rk


def g_table(D):
    I10 = 0.050 + 0.450 / 720.0
    ri = D["handbook_fig10"]["Ri_1s"]
    tR, RR = np.array(ri["t_h"]), np.array(ri["R"])
    q, r = [], []
    for a in np.arange(0.0, 54.0, 3.0):
        s = (tR >= a) & (tR < a + 3)
        if s.sum():
            q.append(I10 * (a + 1.5))
            r.append(float(np.median(RR[s])))
    s0 = (tR < 1.0)
    r0 = float(np.median(RR[s0]))
    q, r = np.array([0.0] + q), np.maximum.accumulate(np.array([r0] + r))
    return q, r / r0, r0, I10


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("data")
    ap.add_argument("--max-nfev", type=int, default=200)
    ap.add_argument("--restarts", type=int, default=1)
    ap.add_argument("--e-smooth", type=float, default=0.3)
    ap.add_argument("--as-e-cell", action="store_true",
                    help="E-Cell's fit of 2026-12-07: fig. 10's first pulse not fitted, no E(Q) knot at 0.02 A·h")
    ap.add_argument("--json", default="", help="also write the literal and the checks to this JSON file")
    a = ap.parse_args(argv)
    D = json.load(open(a.data))

    f1 = fit_fig1(D)
    Tk, Rk = fig2_table(D)
    fig2 = lambda T: float(Pchip(Tk, Rk, extrapolate="hold")(T))  # noqa: E731
    scale = fig2(21.0) / f1["r100"]
    fast = {k: f1[k] * (scale if k.startswith("R") else 1.0) for k in ("R0", "R1", "tau1", "R2", "tau2")}
    RF0 = fast["R0"] + fast["R1"] + fast["R2"]
    print("2. fig. 2 (E91, fresh): %.4f Ω at 21 °C; scale %.4f; R0 %.4f, R1 %.4f, R2 %.4f Ω; steady sum %.4f Ω; "
          "1 s value %.4f Ω" % (fig2(21.0), scale, fast["R0"], fast["R1"], fast["R2"], RF0,
                                fast["R0"] + fast["R1"] * (1 - math.exp(-1 / fast["tau1"]))
                                + fast["R2"] * (1 - math.exp(-1 / fast["tau2"]))))
    print("   fig. 2 table (°C, Ω):", [(round(float(t), 1), round(float(r), 4)) for t, r in zip(Tk, Rk)])
    gQ, gg, r0, I10 = g_table(D)
    print("3. fig. 10 «1 Sec Ri» at the start %.4f Ω (fig. 2's E91 at 21 °C, 100 ms: %.4f Ω); g(Q) (Ah, ×):" % (
        r0, fig2(21.0)), [(round(float(q), 3), round(float(x), 3)) for q, x in zip(gQ, gg)])

    # ---- 4. the discharges
    v50 = D["handbook_fig10"]["V50"]
    t50, V50 = np.array(v50["t_h"]), np.array(v50["V"])
    _, ix = np.unique(np.round(t50 / 0.25), return_index=True)   # one point per 0.25 h (the line away from the
    t50, V50 = t50[ix], V50[ix]                                   # pulses' dips: from 0.37 h on)
    f12 = D["handbook_fig12"]
    t100, V100 = np.array(f12["t_h"]), np.array(f12["V"])
    _, ix = np.unique(np.round(t100 / 0.25), return_index=True)
    t100, V100 = t100[ix], V100[ix]
    t100, V100 = np.maximum(t100, 1e-3), V100
    f5 = D["handbook_fig5"]["20"]
    t250, V250 = np.array(f5["t_h"])[1:], np.array(f5["V"])[1:]
    f14 = D["handbook_fig14"]
    # fig. 10's first pulse (a fresh cell at t = 0): the polyline's samples in drawing order; the 10 mA level just
    # before the pulse's drop, the 500 mA level at its end (1 s)
    fpV = np.array(D["handbook_fig10"]["first_pulse"]["V"])
    k_drop = int(np.argmax(fpV[1:] < fpV[:-1] - 0.03)) + 1
    V10_0, V500_1s = float(fpV[k_drop - 1]), float(fpV[k_drop:].min())
    f_ = fast
    r1s = f_["R0"] + f_["R1"] * (1 - math.exp(-1.0 / f_["tau1"])) + f_["R2"] * (1 - math.exp(-1.0 / f_["tau2"]))
    print("4a. fig. 10's first pulse (fresh, t = 0): 10 mA %.4f V, 500 mA at 1 s %.4f V (levels step by 6.3 mV); "
          "(ΔV/ΔI %.4f Ω; the model's r(1 s) %.4f Ω)%s" % (V10_0, V500_1s, (V10_0 - V500_1s) / 0.49, r1s,
                                                      " — not fitted (--as-e-cell)" if a.as_e_cell else ""))
    curves = [("50 mA, fig. 10", I10, t50, V50, 1.0), ("100 mA, fig. 12", 0.100, t100, V100, 1.0),
              ("250 mA at 20 °C, fig. 5", 0.250, t250, V250, fig2(20.0) / fig2(21.0))]
    QE = np.array([0.0, 0.05, 0.15, 0.3, 0.5, 0.8, 1.1, 1.4, 1.7, 2.0, 2.25, 2.45, 2.6, 2.75])
    if not a.as_e_cell:
        QE = np.concatenate([[0.0, 0.02], QE[1:]])
    nfree = 1 if a.as_e_cell else 2      # the intervals of E(Q) free of the smoothness term (the fresh cell's fall)
    QS = np.array([0.0, 0.75, 1.5, 2.0, 2.4, 2.75])
    nE, nS = len(QE), len(QS)

    def _E_of(p):
        return p[0] - np.concatenate([[0.0], np.cumsum(p[1:nE])])

    def build(p):
        E = _E_of(p)
        return Model(QE, E, gQ, gg, RF0, QS, p[nE:nE + nS], 10.0 ** p[nE + nS]), E

    def resid(p, detail=False):
        m, _ = build(p)
        out, info = [], {}
        E0 = float(_E_of(p)[0])
        fpm = np.array([E0 - 0.01 * RF0, E0 - 0.01 * RF0 - 0.49 * r1s]) - np.array([V10_0, V500_1s])
        info["fig. 10 first pulse (10 mA, 500 mA at 1 s)"] = fpm
        if not a.as_e_cell:
            out.append(fpm / np.sqrt(2.0))
        for name, I, tq, Vq, fT in curves:
            _, (ts, vs) = run(m, "I", I, 0.5, fT, hstep=600.0, record=True, t_max_h=1.15 * tq.max())
            Vm = np.interp(tq, ts, vs, right=0.5)
            out.append((Vm - Vq) / np.sqrt(len(tq)))
            info[name] = Vm - Vq
        for k, I in enumerate((0.25, 0.5, 1.0)):
            for kind, data in (("continuous", f14["continuous_mAh"][k]), ("10 % duty", f14["duty10_mAh"][k])):
                tc, _ = run(m, "I", I, 0.9, 1.0, on_s=None if kind == "continuous" else 10.0,
                            off_s=0.0 if kind == "continuous" else 90.0, hstep=120.0)
                cap = tc * I * 1000.0 if np.isfinite(tc) else 5000.0
                out.append(np.array([0.2 * (cap / data - 1.0)]))
                info[f"fig. 14, {I * 1000:.0f} mA {kind}"] = (cap, data)
        out.append(0.05 * np.diff(p[nE:nE + nS], 2))
        # E(Q) smooth: its slope's changes per knot weighted (a staircase E would put infinite chemical capacitance on
        # its flats)
        # (from the second interval on: a fresh cell's first 0.05 A·h fall is steep and left free)
        sl = np.diff(_E_of(p)) / np.diff(QE)
        out.append(a.e_smooth * np.diff(sl[nfree:]) * np.diff(QE)[nfree + 1:])
        return (np.concatenate(out), info) if detail else np.concatenate(out)

    E_init = np.interp(QE, [0, 0.05, 0.3, 1, 2, 2.5, 2.75], [1.62, 1.50, 1.44, 1.37, 1.27, 1.10, 1.0])
    p0 = np.concatenate([[E_init[0]], np.maximum(-np.diff(E_init), 1e-3), np.full(nS, -0.1), [4.0]])
    lo = np.concatenate([[1.4], np.zeros(nE - 1), np.full(nS, -3.0), [1.0]])
    hi = np.concatenate([[1.75], np.full(nE - 1, 0.6), np.full(nS, 1.5), [7.0]])
    res = least_squares(resid, p0, bounds=(lo, hi), x_scale="jac", max_nfev=a.max_nfev, diff_step=1e-3,
                        xtol=1e-12, ftol=1e-12)
    for _ in range(a.restarts):          # the cost is only piecewise smooth (sub-steps, cut-offs): restart from the result
        res = least_squares(resid, np.clip(res.x, lo, hi), bounds=(lo, hi), x_scale="jac", max_nfev=a.max_nfev,
                            diff_step=1e-3, xtol=1e-12, ftol=1e-12)
    p = res.x
    r, info = resid(p, True)
    m, E = build(p)
    C3 = 10.0 ** p[nE + nS]
    R3 = 10.0 ** p[nE:nE + nS]
    print("4. discharge fit: status %d, nfev %d, cost %.6g" % (res.status, res.nfev, res.cost))
    print("   E(Q) (Ah, V):", [(float(q), round(float(e), 4)) for q, e in zip(QE, E)])
    print("   R3(Q) (Ah, Ω, 21 °C):", [(float(q), round(float(x), 4)) for q, x in zip(QS, R3)],
          "C3 %.5g F, τ3 at Q = 0: %.3f h" % (C3, R3[0] * C3 / 3600.0))
    resid_out = {}
    for k, v in info.items():
        if isinstance(v, np.ndarray):
            resid_out[k] = (float(np.sqrt(np.mean(v ** 2))), float(np.abs(v).max()))
            print("   %s: rms %.1f mV, max %.1f mV (n %d)" % (k, 1e3 * resid_out[k][0], 1e3 * resid_out[k][1], len(v)))
        else:
            resid_out[k] = (float(v[0]), float(v[1]))
            print("   %s: model %.0f mAh, data %.0f mAh (%+.1f %%)" % (k, v[0], v[1], 100 * (v[0] / v[1] - 1)))
    # the published curves' mutual consistency: the apparent steady resistances between rates
    print("   the curves' apparent resistances between rates (the fast part R_fast(Q) removed):")
    for Q in (0.25, 0.5, 1.0, 1.5):
        Vx = [float(np.interp(Q / I, tq, Vq)) for _, I, tq, Vq, _ in curves]
        Rf = RF0 * float(Pchip(gQ, gg, extrapolate="hold")(Q))
        U = [Vx[k] + c[1] * Rf * c[4] for k, c in enumerate(curves)]
        print("     Q %.2f Ah: U50 %.4f, U100 %.4f, U250 %.4f V; (U50 − U100)/0.05 %.3f Ω, (U100 − U250)/0.15 %.3f Ω"
              % (Q, U[0], U[1], U[2], (U[0] - U[1]) / (curves[1][1] - curves[0][1]), (U[1] - U[2]) / 0.15))
    # the end of the data: the 50 mA curve's 0.8 V (its last point) and half of it
    tend = float(t50[-1])
    Q_end = I10 * tend
    print("   fig. 10's last point at %.2f h: %.4f V; Q_end %.4f Ah (the 50 mA capacity to %.3f V); half %.4f Ah"
          % (tend, V50[-1], Q_end, V50[-1], Q_end / 2))

    # ---- 4b. the slow branch's temperature: Arrhenius, R3 ∝ exp(Ea/R_g (1/T − 1/T_ref)), Ea fitted to fig. 5 at 0
    # and −20 °C (the fast resistances follow fig. 2; the curves' data points are the times at 1.5, 1.4, … 0.8 V)
    Rg, Tref = 8.314462618, 294.15

    def arr(T_C, Ea):
        return math.exp(Ea / Rg * (1.0 / (T_C + 273.15) - 1.0 / Tref))

    def cold_resid(q):
        out = []
        for Tn in ("0", "-20"):
            f5c = D["handbook_fig5"][Tn]
            tq, Vq = np.array(f5c["t_h"])[1:], np.array(f5c["V"])[1:]
            _, (ts, vs) = run(m, "I", 0.25, 0.3, fig2(float(Tn)) / fig2(21.0), hstep=30.0, record=True,
                              t_max_h=1.2 * tq.max(), fS=arr(float(Tn), q[0] * 1e3))
            out.append(np.interp(tq, ts, vs, right=0.3) - Vq)
        return np.concatenate(out)

    best = min(((float(np.sum(cold_resid([e]) ** 2)), e) for e in np.arange(0.0, 120.0, 2.5)))
    rc = least_squares(cold_resid, [best[1]], bounds=([0.0], [200.0]), diff_step=1e-3)
    Ea = float(rc.x[0]) * 1e3
    rr = cold_resid(rc.x)
    n0 = len(D["handbook_fig5"]["0"]["t_h"]) - 1
    print("4b. slow branch Arrhenius: Ea %.1f kJ/mol (factor at 0 °C %.3f, at −20 °C %.3f; fig. 2's fast factor %.3f, "
          "%.3f); fig. 5 at 0 °C rms %.1f mV, at −20 °C rms %.1f mV" % (Ea / 1e3, arr(0.0, Ea), arr(-20.0, Ea),
          fig2(0.0) / fig2(21.0), fig2(-20.0) / fig2(21.0), 1e3 * np.sqrt(np.mean(rr[:n0] ** 2)),
          1e3 * np.sqrt(np.mean(rr[n0:] ** 2))))
    resid_out["fig. 5, 250 mA at 0 °C (Ea fit)"] = (float(np.sqrt(np.mean(rr[:n0] ** 2))), float(np.abs(rr[:n0]).max()))
    resid_out["fig. 5, 250 mA at -20 °C (Ea fit)"] = (float(np.sqrt(np.mean(rr[n0:] ** 2))), float(np.abs(rr[n0:]).max()))

    # ---- 5. checks
    print("5. checks (not fitted)")
    rows = []

    def rec(name, model, data, unit):
        rows.append((name, model, data))
        print("   %-56s model %9.3f  data %9.3f %-3s (%+.1f %%)" % (name, model, data, unit, 100 * (model / data - 1)))

    for vc in ("0.8", "1.2"):
        h = D["ds_cc_hours"][vc]
        for I, hd in zip(h["I_mA"], h["h"]):
            tc, _ = run(m, "I", I / 1000.0, float(vc), hstep=min(600.0, 3600.0 * hd / 100))
            rec(f"E91 sheet: {I:6.1f} mA, hours to {vc} V", tc, hd, "h")
    for I, cd in zip(D["ds_cc_mAh"]["I_mA"], D["ds_cc_mAh"]["mAh"]):
        tc, _ = run(m, "I", I / 1000.0, 0.8, hstep=min(600.0, 3600.0 * cd / I / 100))
        rec(f"E91 sheet: {I:6.1f} mA, mAh to 0.8 V", tc * I, cd, "mAh")
    for key, lab in (("ds_capacity_bars", "E91 sheet bars"), ("handbook_fig13", "handbook fig. 13")):
        for I, cd in zip(D[key]["I_mA"], D[key]["mAh"]):
            tc, _ = run(m, "I", I / 1000.0, 0.8, hstep=300.0)
            rec(f"{lab}: {I} mA, mAh to 0.8 V", tc * I, cd, "mAh")
    tests = D["ds_tests"]
    sched = {"REMOTE 24 ohm 15 s/min 8 h/day": ("R", 24.0, 15.0, 45.0, 8 * 15 * 60.0, "h"),
             "RADIO/CLOCK 43 ohm 4 h/day": ("R", 43.0, 4 * 3600.0, 0.0, 4 * 3600.0, "h"),
             "TOY 3.9 ohm 1 h/day": ("R", 3.9, 3600.0, 0.0, 3600.0, "h"),
             "GROOM 750 mA 2 min/h 8 h/day": ("I", 0.75, 120.0, 3480.0, 8 * 120.0, "h"),
             "CD/GAMES 250 mA 1 h/day": ("I", 0.25, 3600.0, 0.0, 3600.0, "h"),
             "DIGITAL AUDIO 100 mA 1 h/day": ("I", 0.10, 3600.0, 0.0, 3600.0, "h"),
             "PHOTOFLASH 1 A 10 s/min 1 h/day": ("I", 1.0, 10.0, 50.0, 600.0, "min")}
    for name, (kind, val, on_s, off_s, pday, unit) in sched.items():
        sv, Vd = np.array(tests[name]["service"]), np.array(tests[name]["V"])
        for vc in (1.2, 1.0, 0.8):
            c = vc - 0.003
            tc, _ = run(m, kind, val, c, on_s=on_s, off_s=off_s, per_day_s=pday, hstep=600.0)
            rec(f"{name}, to {c:.3f} V", tc * (60.0 if unit == "min" else 1.0),
                float(np.interp(c, Vd[::-1], sv[::-1])), unit)
    for Tn in ("20", "0", "-20"):
        f5 = D["handbook_fig5"][Tn]
        fT = fig2(float(Tn)) / fig2(21.0)
        for vc, td in zip(f5["V"][1:], f5["t_h"][1:]):
            tc, _ = run(m, "I", 0.25, vc, fT, hstep=30.0, fS=arr(float(Tn), Ea))
            rec(f"fig. 5 (fitted: Ea at 0, −20 °C), 250 mA at {Tn} °C, to {vc:.2f} V", tc, td, "h")
    for T_, R_ in zip(D["handbook_fig11"]["T_C"], D["handbook_fig11"]["R"]):
        rec(f"fig. 2 (the model) against fig. 11 at {T_:.1f} °C", fig2(T_), R_, "Ω")

    # ---- the literal for cell.py
    lit = {"fig1_fit": {k: round(float(f1[k]), 6) for k in ("R0", "R1", "tau1", "R2", "tau2")},
           "fast": {k: round(float(fast[k]), 6) for k in fast},
           "R_T": ([round(float(t), 2) for t in Tk], [round(float(x), 5) for x in Rk]),
           "g": ([round(float(q), 4) for q in gQ], [round(float(x), 5) for x in gg]),
           "E": ([float(q) for q in QE], [round(float(e), 5) for e in E]),
           "slow": [{"Q": [float(q) for q in QS], "R": [round(float(x), 5) for x in R3], "C": round(float(C3), 1),
                     "Ea": round(Ea, 1)}],
           "Q_end": round(Q_end, 4),
           "residuals": {"fig1_rms_V": round(f1["rms_V"], 6), "fig1_max_V": round(f1["max_V"], 6),
                         **{k: [round(x, 6) for x in v] for k, v in resid_out.items()}}}
    print("LITERAL " + json.dumps(lit, ensure_ascii=False))
    if a.json:
        json.dump({"literal": lit, "checks": rows}, open(a.json, "w"), indent=1)


if __name__ == "__main__":
    sys.exit(main())
