# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""u45's inverter by a second solver: the reference of its harmonics (STATUS V61 (cl), 2026-12-28).

The same device laws as the world's bench (``u45_power_electronics.engine.inverter.Bench``: the CFD7's channel at the
prescribed gate, its body diode behind its series resistance, its C_oss as a charge), but nothing of
``lfphys.theories.approx.circuits`` in its equations or its integration (the bus's and the midpoints' voltages at −5 ms
are the engine's DC state; starting the midpoints 200 or 400 V away changes the THD of 0–20 ms by 2·10⁻⁴ of itself): the five
charges and fluxes of the circuit (the bus, the midpoints a and c, the filter's capacitor and inductor) by the L-stable
SDIRK method of order 4 of Hairer and Wanner (five stages, γ = 1/4, embedded order 3; the engine's is TR-BDF2, order 2),
each stage by Newton's method with the exact Jacobian down to 10⁻³ of the step's tolerance, the steps landing on every
gate edge and every 8 µs sample. It prints the amplitudes of
the 50 Hz harmonics 1, 3 and 5 and the total harmonic distortion to the 40th, of the 2500 samples of 0–20 ms, as the
world reads them. The run's convergence is shown by two tolerances.

Run (from the repository's root, in the container; about five minutes a point at 10⁻⁶):

    PYTHONPATH=visualizations:visualizations/server:lfphys python3 \\
        lfphys/sources/explore_u45_inverter_2026-12-28/inverter_reference.py unipolar 300 --rtol 1e-6"""

import argparse
import math
import time
from bisect import bisect_right

import numpy as np

GAM = 0.25
C = (0.25, 0.75, 0.55, 0.5, 1.0)
A = ((0.25,), (0.5, 0.25), (17 / 50, -1 / 25, 0.25), (371 / 1360, -137 / 2720, 15 / 544, 0.25),
     (25 / 24, -49 / 48, 125 / 16, -85 / 12, 0.25))
B_HAT = (59 / 48, -17 / 96, 225 / 32, -85 / 12, 0.0)


class Table:
    """A monotone cubic Hermite table of the engine (``circuit_devices.Pchip``, held beyond its ends)."""

    def __init__(self, p):
        assert p.extrapolate == "hold"
        self.x, self.y, self.d = (list(map(float, v)) for v in (p.x, p.y, p.d))

    def __call__(self, q):
        x, y, d = self.x, self.y, self.d
        if q <= x[0]:
            return y[0]
        if q >= x[-1]:
            return y[-1]
        i = bisect_right(x, q) - 1
        h = x[i + 1] - x[i]
        t = (q - x[i]) / h
        s = 1.0 - t
        return ((1 + 2 * t) * s * s * y[i] + t * s * s * h * d[i] + t * t * (3 - 2 * t) * y[i + 1]
                + t * t * (t - 1) * h * d[i + 1])


class Inverter:
    """The bench's data as plain numbers and its equations q(y)' = F(t, y), y = (v_bus, v_a, v_c, u, i_L)."""

    def __init__(self, mod, dead, m_a, f_sw):
        from u45_power_electronics.engine import inverter as INV
        b = INV.Bench(mod, m_a, dead, f_sw)
        m = b.ms["A"]
        d = next(e for e in b.c.elements if e.name == "QA.bd").device
        assert d.model.CJO == 0.0 and d.model.TT == 0.0 and math.isinf(d.model.BV)
        self.vb0, self.rb, self.cb = INV.V_IN, INV.R_BUS, INV.C_BUS
        self.lf, self.cf, self.rl = INV.L_F, INV.C_F, INV.R_LOAD
        self.rs, self.nvt, self.i_s, self.goff = d.rs, d.nvt, d.IS, float(m.G_off)
        self.isat, self.g = Table(m._isat), Table(m._G)
        self.cv, self.cc, self.ca, self.cq = (list(map(float, v)) for v in (m.coss.v, m.coss.c, m.coss.a, m.coss.Q))
        self.gates = [(list(map(float, b.gates[q].t)), list(b.gates[q].on), list(map(float, b.gates[q].v0)))
                      for q in "ABCD"]
        w = b.gates["A"]
        self.vg, self.ton, self.toff = w.V, w.ton, w.toff
        self.t0, self.t1 = INV.T_START, INV.T_OUT
        self.corners = b.corners(self.t0, self.t1)
        x, n = b.initial(), b.c.node
        self.y0 = [float(v) for v in (x[n("bus")], x[n("a")], x[n("c")], x[n("o")] - x[n("c")], x[n("LF.i")])]
        self.k = [0] * 4

    def charge(self, v):
        """Q(v) and C(v) of the CFD7's output capacitance (log-linear pieces, constant beyond the ends)."""
        if v <= 0.0:
            return self.cc[0] * v, self.cc[0]
        if v >= self.cv[-1]:
            return self.cq[-1] + self.cc[-1] * (v - self.cv[-1]), self.cc[-1]
        i = bisect_right(self.cv, v) - 1
        a, s, c0 = self.ca[i], v - self.cv[i], self.cc[i]
        q = c0 * (s + a * s * s / 2) if abs(a * s) < 1e-8 else c0 * math.expm1(a * s) / a
        return self.cq[i] + q, c0 * math.exp(a * s)

    def diode(self, v):
        """The body diode's current and conductance at v across the junction and R_S: w + R_S I_S (e^(w/nV_t) − 1) = v
        by Newton from the right (the left side is convex)."""
        rs, nvt, i_s = self.rs, self.nvt, self.i_s
        w = min(v, nvt * math.log1p(v / (rs * i_s))) if v > 0.0 else v
        for _ in range(200):
            e = math.exp(w / nvt)
            s = (w + rs * i_s * (e - 1.0) - v) / (1.0 + rs * i_s * e / nvt)
            w -= s
            if abs(s) <= 1e-15 * (1.0 + abs(w)):
                break
        gj = i_s * math.exp(w / nvt) / nvt
        return i_s * math.expm1(w / nvt), gj / (1.0 + rs * gj)

    def switch(self, q, v, t):
        """The current from drain to source of switch q (its channel less its body diode) and its conductance."""
        (ts, on, v0), k = self.gates[q], self.k[q]
        if k < 0:
            vg = 0.0
        else:
            dt = t - ts[k]
            vg = self.vg - (self.vg - v0[k]) * math.exp(-dt / self.ton) if on[k] else v0[k] * math.exp(-dt / self.toff)
        isat = self.isat(vg)
        if isat <= 1e-15:
            i, g = self.goff * v, self.goff
        else:
            gon = self.g(vg)
            th = math.tanh(v * gon / isat)
            i, g = isat * th + self.goff * v, gon * (1.0 - th * th) + self.goff
        ib, gb = self.diode(-v)
        return i - ib, g + gb

    def system(self, t, y):
        """q(y), F(t, y), ∂q/∂y, ∂F/∂y."""
        vb, va, vc, u, il = y
        v = (vb - va, va, vb - vc, vc)
        i, g = zip(*(self.switch(q, v[q], t) for q in range(4)))
        qq, c = zip(*(self.charge(x) for x in v))
        q = [self.cb * vb + qq[0] + qq[2], qq[1] - qq[0], qq[3] - qq[2], self.cf * u, self.lf * il]
        F = [(self.vb0 - vb) / self.rb - i[0] - i[2], i[0] - i[1] - il, i[2] - i[3] + il, il - u / self.rl, va - vc - u]
        M = [[self.cb + c[0] + c[2], -c[0], -c[2], 0.0, 0.0], [-c[0], c[0] + c[1], 0.0, 0.0, 0.0],
             [-c[2], 0.0, c[2] + c[3], 0.0, 0.0], [0.0, 0.0, 0.0, self.cf, 0.0], [0.0, 0.0, 0.0, 0.0, self.lf]]
        J = [[-1 / self.rb - g[0] - g[2], g[0], g[2], 0.0, 0.0], [g[0], -g[0] - g[1], 0.0, 0.0, -1.0],
             [g[2], 0.0, -g[2] - g[3], 0.0, 1.0], [0.0, 0.0, 0.0, -1 / self.rl, 1.0], [0.0, 1.0, -1.0, -1.0, 0.0]]
        return q, F, M, J


def solve5(M, r):
    """Gauss's elimination with partial pivoting on rows scaled to 1 (5 × 5 lists)."""
    a = []
    for row, b in zip(M, r):
        s = max(map(abs, row))
        a.append([x / s for x in row] + [b / s])
    for k in range(5):
        p = max(range(k, 5), key=lambda i: abs(a[i][k]))
        a[k], a[p] = a[p], a[k]
        rk = a[k]
        for i in range(k + 1, 5):
            f = a[i][k] / rk[k]
            if f != 0.0:
                ri = a[i]
                for j in range(k, 6):
                    ri[j] -= f * rk[j]
    x = [0.0] * 5
    for k in range(4, -1, -1):
        x[k] = (a[k][5] - sum(a[k][j] * x[j] for j in range(k + 1, 5))) / a[k][k]
    return x


def run(inv: Inverter, rtol: float) -> tuple[np.ndarray, dict]:
    """The filter's voltage at the 2500 samples k·8 µs, and the counts of steps."""
    weight = (1.0, 1.0, 1.0, 1.0, 0.1)                       # the absolute tolerances over rtol: 1 V, 0.1 A
    samples = {k * 8e-6 for k in range(2500)}
    stops = sorted(set(inv.corners) | samples | {inv.t1})
    corners = set(inv.corners)
    t, y, h, out = inv.t0, list(inv.y0), 1e-12, {}
    n = {"steps": 0, "rejected": 0, "newton": 0}
    R5 = range(5)
    for te in stops:
        if te - t >= 1e-14:
            mid = 0.5 * (t + te)
            inv.k = [bisect_right(g[0], mid) - 1 for g in inv.gates]
            while t < te:
                hh, land = (te - t, True) if h >= te - t else (0.5 * (te - t), False) if 2 * h > te - t else (h, False)
                q0 = inv.system(t, y)[0]
                Y, F, ok = list(y), [], True
                for i in R5:
                    b = [q0[k] + hh * sum(A[i][j] * F[j][k] for j in range(i)) for k in R5]
                    ts = t + C[i] * hh
                    for _ in range(40):
                        n["newton"] += 1
                        q, f, M, J = inv.system(ts, Y)
                        D = [[M[k][j] - hh * GAM * J[k][j] for j in R5] for k in R5]
                        dy = solve5(D, [b[k] + hh * GAM * f[k] - q[k] for k in R5])
                        Y = [a_ + d for a_, d in zip(Y, dy)]
                        big = max(abs(d) / (1e-3 * rtol * (abs(v) + w) + 1e-13 * abs(v)) for d, v, w in zip(dy, Y, weight))
                        if not big < 1e300:
                            ok = False
                            break
                        if big <= 1.0:
                            break
                    else:
                        ok = False
                    if not ok:
                        break
                    q, f, M, J = inv.system(ts, Y)
                    F.append([(q[k] - b[k]) / (hh * GAM) for k in R5])
                if not ok:
                    n["rejected"] += 1
                    h = 0.25 * hh
                    if h < 1e-22:
                        raise RuntimeError(f"no step from t = {t:.12g} s")
                    continue
                D = [[M[k][j] - hh * GAM * J[k][j] for j in R5] for k in R5]
                est = solve5(D, [hh * sum((A[4][j] - B_HAT[j]) * F[j][k] for j in R5) for k in R5])
                e = max(abs(s) / (rtol * (max(abs(a_), abs(b_)) + w)) for s, a_, b_, w in zip(est, Y, y, weight))
                fac = min(5.0, max(0.2, 0.9 * e ** -0.25)) if e > 0 else 5.0
                if e > 1.0:
                    n["rejected"] += 1
                    h = hh * fac
                    continue
                n["steps"] += 1
                t, y = (te if land else t + hh), Y
                h = max(hh * fac, 0.999 * h) if land else hh * fac
            if te in corners:
                h = min(h, 1e-10)
        if te in samples:
            out[te] = y[3]
    return np.array([out[k * 8e-6] for k in range(2500)]), n


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("modulation", choices=("bipolar", "unipolar"))
    ap.add_argument("dead_ns", type=float, help="the dead time (ns); the atlas has 0, 100, 300, 1000")
    ap.add_argument("--rtol", type=float, default=1e-6)
    ap.add_argument("--m-a", type=float, default=0.9, help="the modulation index (the atlas: 0.9)")
    a = ap.parse_args()
    t0 = time.time()
    v, n = run(Inverter(a.modulation, a.dead_ns * 1e-9, a.m_a, 1e4), a.rtol)
    Y = np.abs(np.fft.rfft(v)) / v.size * 2.0
    print(f"{a.modulation} {a.dead_ns:g} ns, rtol {a.rtol:g}: V1 {Y[1]:.5f} V, V3 {Y[3]:.5f} V, V5 {Y[5]:.5f} V, THD "
          f"{100 * math.sqrt(float(np.sum(Y[2:41] ** 2))) / Y[1]:.5f} %   ({n['steps']} steps, {n['rejected']} rejected, "
          f"{n['newton']} Newton iterations, {time.time() - t0:.0f} s)", flush=True)


if __name__ == "__main__":
    main()
