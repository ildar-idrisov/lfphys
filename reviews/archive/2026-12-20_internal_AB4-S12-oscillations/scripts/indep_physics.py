# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review R-S12: S12's README and caption numbers recomputed independently of the engine and of the world.

Nothing of ``lfphys`` or of ``s12_oscillations`` is imported. Own formulas and own integrators:

* gravity: Somigliana's closed form with the WGS 84 constants;
* air at 20 °C, 101 325 Pa: the ideal gas with R = 287.053 J/(kg K), Sutherland's viscosity (1.458e-6, 110.4 K);
  water at 20 °C: 998.21 kg/m³, 1.0016 mPa s;
* the pendulum: θ'' from the moment of inertia m(l² + 2r²/5) + C_A ρ V l² about the pivot, the gravity less the
  buoyancy, the bob's drag ½ρC_D(Re)A|v|v with Morrison's sphere curve, the thread's drag ∫ ½ρC_D(Re_s) d (sθ')|sθ'| s ds
  over the thread from the pivot to the knot with Sucker & Brauer's cylinder correlation (64 Gauss–Legendre nodes);
  a fixed-step classical RK4 (dt = T/2000), zero crossings by cubic Hermite interpolation; the energy ledger;
  the closed form 2K(m)/π by the arithmetic–geometric mean;
* the spring: the fundamental of a uniform coil with an end mass from x tan x = m_s/M (bisection), and a lumped chain
  of N equal masses as a second model;
* the driven spring: a lumped chain of N = 40 masses (the coil), the end mass with the disc's added mass, the
  support moved by Y cos ωt, the disc's quadratic drag on its absolute velocity; harmonic balance by the describing
  function c_eq = (8/3π) ½ρC_D A ω X on the chain's linear system (a fixed point in X), the peak and the half-power
  frequencies by golden-section search and bisection; the time integration by fixed-step RK4 from rest (the Watch
  runs) and from the harmonic-balance state (the steady states, the power balance).

Usage: python3 indep_physics.py [--part pendulum|ways|spring|resonance|watch|thread_mass|cd_band|all] [--out FILE]
"""

from __future__ import annotations

import argparse
import json
import math
import sys

import numpy as np

# --- constants -------------------------------------------------------------------------------------------------------
GE, KS, E2 = 9.7803253359, 0.00193185265241, 0.00669437999013   # WGS 84 (NIMA TR8350.2, eq. 4-1)


def g_wgs84(lat_deg):
    s2 = math.sin(math.radians(lat_deg)) ** 2
    return GE * (1 + KS * s2) / math.sqrt(1 - E2 * s2)


T_AIR = 293.15
RHO_AIR = 101325.0 / (287.053 * T_AIR)
MU_AIR = 1.458e-6 * T_AIR ** 1.5 / (T_AIR + 110.4)
RHO_W, MU_W = 998.21, 1.0016e-3


def cd_sphere(re):   # Morrison (2013/2016) standard drag curve
    re = np.maximum(np.asarray(re, float), 1e-300)
    a = re / 2.63e5
    return 24 / re + 2.6 * (re / 5) / (1 + (re / 5) ** 1.52) + 0.411 * a ** -7.94 / (1 + a ** -8) + \
        0.25 * (re / 1e6) / (1 + re / 1e6)


def cd_cyl(re):      # Sucker & Brauer (1975), as in the VDI Heat Atlas
    re = np.maximum(np.asarray(re, float), 1e-300)
    return 1.18 + 6.8 * re ** -0.89 + 1.96 * re ** -0.5 - 0.0004 * re / (1 + 3.64e-7 * re * re)


def agm(a, b):
    for _ in range(60):
        a, b = 0.5 * (a + b), math.sqrt(a * b)
    return a


def two_k_over_pi(theta0_deg):   # 2K(m)/π, m = sin²(θ0/2): K = π / (2 AGM(1, √(1−m)))
    m = math.sin(math.radians(theta0_deg) / 2) ** 2
    return 1.0 / agm(1.0, math.sqrt(1 - m))


# --- the pendulum ----------------------------------------------------------------------------------------------------
class Pend:
    def __init__(self, d, rho_b=None, mass=None, L=1.0, lat=55.75, thread_d=0.3e-3, drag=True, ca=0.5):
        self.r = d / 2
        V = 4 / 3 * math.pi * self.r ** 3
        self.m = mass if mass is not None else rho_b * V
        self.l = L + self.r
        self.L = L
        self.g = g_wgs84(lat)
        self.mf = RHO_AIR * V
        self.ma = ca * RHO_AIR * V
        self.I = self.m * (self.l ** 2 + 0.4 * self.r ** 2) + self.ma * self.l ** 2
        self.G = (self.m - self.mf) * self.g * self.l
        self.A = math.pi * self.r ** 2
        self.d = d
        self.td = thread_d
        self.drag = drag
        x, w = np.polynomial.legendre.leggauss(64)
        self.s = 0.5 * L * (x + 1)
        self.ws = 0.5 * L * w
        self.T0 = 2 * math.pi * math.sqrt(self.I / self.G)
        self.T_simple = 2 * math.pi * math.sqrt(self.l / self.g)

    def torques(self, w):
        if not self.drag:
            return 0.0, 0.0
        v = self.l * w
        re = abs(v) * self.d * RHO_AIR / MU_AIR
        Fb = -0.5 * RHO_AIR * cd_sphere(re) * self.A * abs(v) * v if v != 0 else 0.0
        tb = self.l * Fb
        vs = self.s * w
        res = np.abs(vs) * self.td * RHO_AIR / MU_AIR
        if w == 0:
            return tb, 0.0
        ft = -0.5 * RHO_AIR * cd_cyl(res) * self.td * np.abs(vs) * vs
        tt = float(np.sum(self.ws * self.s * ft))
        return tb, tt

    def rhs(self, y):
        th, w = y[0], y[1]
        tb, tt = self.torques(w)
        return np.array([w, (-self.G * math.sin(th) + tb + tt) / self.I, -tb * w, -tt * w])

    def run(self, theta0_deg, t_end, n_per=2000):
        dt = self.T0 / n_per
        n = int(math.ceil(t_end / dt))
        dt = t_end / n
        y = np.array([math.radians(theta0_deg), 0.0, 0.0, 0.0])   # θ, ω, lost to the bob, lost to the thread
        ts = np.empty(n + 1)
        Y = np.empty((n + 1, 4))
        F = np.empty((n + 1, 4))
        ts[0], Y[0] = 0.0, y
        F[0] = self.rhs(y)
        for i in range(n):
            k1 = F[i]
            k2 = self.rhs(y + 0.5 * dt * k1)
            k3 = self.rhs(y + 0.5 * dt * k2)
            k4 = self.rhs(y + dt * k3)
            y = y + dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
            ts[i + 1], Y[i + 1] = (i + 1) * dt, y
            F[i + 1] = self.rhs(y)
        return Swing(self, ts, Y, F)


class Swing:
    def __init__(self, P, ts, Y, F):
        self.P, self.ts, self.Y, self.F = P, ts, Y, F
        th, w = Y[:, 0], Y[:, 1]
        dt = ts[1] - ts[0]
        self.cross, self.turn = [], []
        for i in np.flatnonzero(np.sign(th[:-1]) != np.sign(th[1:])):
            if th[i] == 0 and i == 0:
                continue
            self.cross.append(self._root(i, dt, 0))
        for i in np.flatnonzero((w[:-1] != 0) & (np.sign(w[:-1]) != np.sign(w[1:]))):
            tr = self._root(i, dt, 1)
            self.turn.append((tr, math.degrees(abs(self._hermite(i, dt, tr - ts[i], 0)))))
        self.cross = np.array(self.cross)

    def _hermite(self, i, dt, u, comp):
        y0, y1 = self.Y[i, comp], self.Y[i + 1, comp]
        f0, f1 = self.F[i, comp], self.F[i + 1, comp]
        s = u / dt
        h00, h10, h01, h11 = 2 * s ** 3 - 3 * s ** 2 + 1, s ** 3 - 2 * s ** 2 + s, -2 * s ** 3 + 3 * s ** 2, s ** 3 - s ** 2
        return h00 * y0 + h10 * dt * f0 + h01 * y1 + h11 * dt * f1

    def _root(self, i, dt, comp):
        a, b = 0.0, dt
        fa = self._hermite(i, dt, a, comp)
        for _ in range(80):
            m = 0.5 * (a + b)
            fm = self._hermite(i, dt, m, comp)
            if (fm > 0) == (fa > 0):
                a, fa = m, fm
            else:
                b = m
        return self.ts[i] + 0.5 * (a + b)

    def gate(self, t):
        c = self.cross
        m = int(np.searchsorted(c, t + 1e-12, side="right"))
        n = (m - 1) // 2 if m >= 1 else 0
        if n < 1:
            return 0, None, None
        return n, float(c[2 * n] - c[2 * n - 2]), float((c[2 * n] - c[0]) / n)

    def amp(self, t):
        a = [x for tt, x in self.turn if tt <= t + 1e-12]
        return a[-1] if a else None

    def ledger(self, t):
        i = int(round(t / (self.ts[1] - self.ts[0])))
        th, w, lb, lt = self.Y[i]
        P = self.P
        E = 0.5 * P.I * w * w + P.G * (1 - math.cos(th))
        E0 = P.G * (1 - math.cos(self.Y[0, 0]))
        return {"E": E, "E0": E0, "lost_bob": lb, "lost_thread": lt, "residual": (E + lb + lt - E0) / E0}


def part_pendulum(out):
    res = {}
    # the decay recording: steel and wood at 30°, 1 m to the knot, Moscow, 90 s
    steel = Pend(0.0254, 7850.0)
    wood = Pend(0.0254, 700.0)
    ss, sw = steel.run(30.0, 90.0), wood.run(30.0, 90.0)
    led = ss.ledger(90.0)
    res["decay"] = {"m_steel_g": 1e3 * steel.m, "m_wood_g": 1e3 * wood.m, "ratio": steel.m / wood.m,
                    "T1_steel": ss.cross[2] - ss.cross[0], "T1_wood": sw.cross[2] - sw.cross[0],
                    "T_simple": steel.T_simple, "amp90_steel": ss.amp(90.0), "amp90_wood": sw.amp(90.0),
                    "T_last_wood_90": sw.gate(90.0)[1], "thread_share_steel_90": led["lost_thread"] /
                    (led["lost_thread"] + led["lost_bob"]), "energy_residual_steel": max(
                        abs(ss.ledger(t)["residual"]) for t in np.linspace(1, 90, 90))}
    # the amplitudes recording: steel from 5°, 45°, 90°, 30 s
    amps = {}
    for a in (5.0, 45.0, 90.0):
        s = steel.run(a, 30.0)
        amps[str(a)] = {"first_period_over_T0_pct": 100 * ((s.cross[2] - s.cross[0]) / steel.T0 - 1),
                        "closed_2K_pct": 100 * (two_k_over_pi(a) - 1)}
    res["amplitudes"] = amps
    # the wooden bob's halving (way 7): periods (gate) until the amplitude is half the release's
    halv = {}
    for a in (30.0, 5.0):
        for name, P in (("wood", wood), ("steel", steel)):
            s = P.run(a, 300.0 if name == "wood" else 200.0)
            half = [tt for tt, x in s.turn if x <= a / 2]
            if half:
                th = half[0]
                n = int(np.searchsorted(s.cross, th)) / 2
                halv[f"{name}_{a:g}"] = {"t_half_s": th, "periods": th / P.T0, "gate_half_periods": n}
            else:
                halv[f"{name}_{a:g}"] = {"t_half_s": None, "amp_end": s.turn[-1][1]}
    res["halving"] = halv
    # the corrections to 2π√(l/g) at 1 m (way 0): the bob's size, the air
    for name, P in (("steel", steel), ("wood", wood)):
        vac = Pend(0.0254, 7850.0 if name == "steel" else 700.0, drag=False)
        vac.mf = vac.ma = 0.0
        vac.I = vac.m * (vac.l ** 2 + 0.4 * vac.r ** 2)
        vac.G = vac.m * vac.g * vac.l
        vac.T0 = 2 * math.pi * math.sqrt(vac.I / vac.G)
        res[f"ppm_{name}"] = {"size": 1e6 * (vac.T0 / vac.T_simple - 1), "air": 1e6 * (P.T0 / vac.T0 - 1)}
    out["pendulum"] = res


def part_thread_mass(out):
    """The thread's own mass, which the world leaves out (a massless thread): a uniform thread of linear density λ from
    the pivot to the knot adds λL³/3 to the moment of inertia and λgL²/2 to the gravity's moment; the small-swing
    period's change for the steel and the wooden bob on 1 m, against the buoyancy and the air carried along (way 7)."""
    res = {}
    for name, rho_b in (("steel", 7850.0), ("wood", 700.0)):
        P = Pend(0.0254, rho_b, drag=False)
        for mat, rho_t in (("nylon", 1140.0), ("cotton", 1540.0)):
            for dt in (0.2e-3, 0.3e-3, 0.5e-3):
                lam = rho_t * math.pi * dt * dt / 4
                I = P.I + lam * P.L ** 3 / 3
                G = P.G + lam * P.g * P.L ** 2 / 2
                res[f"{name}_{mat}_{1e3 * dt:g}mm"] = {"thread_g": 1e3 * lam * P.L,
                                                       "period_ppm": 1e6 * (math.sqrt(I / G) / math.sqrt(P.I / P.G) - 1)}
    out["thread_mass"] = res


def part_ways(out, real_angles=None):
    """Lab part 1 and 2 as the instruments read them (the gate's 12th period read to 1 ms, the calipers 0.1 mm), at the
    mark's angle or at the build's own real angles (``real_angles``: {key: angle})."""
    real_angles = real_angles or {}
    g = g_wgs84(55.75)
    res = {}

    def gate12(P, a):
        s = P.run(a, 2 * 13 * P.T0 * two_k_over_pi(a) + 1.0)
        return s, s.gate(s.cross[24] + 1e-9)[1]

    def rd(x, q):
        return q * round(x / q)
    for key, (bob, rho, a) in {"steel5": ("steel", 7850.0, 5.0), "steel30": ("steel", 7850.0, 30.0),
                                "wood5": ("wood", 700.0, 5.0)}.items():
        ang = real_angles.get(key, a)
        P = Pend(0.0254, rho)
        s, T12 = gate12(P, ang)
        T = rd(T12, 0.001)
        d = rd(25.4, 0.1)
        r = {"angle": ang, "T12": T12, "T_read": T}
        for to, f in (("knot", 0.0), ("centre", 0.5), ("bottom", 1.0)):
            r[f"g_{to}_pct"] = 100 * (4 * math.pi ** 2 * (1.0 + f * d / 1000) / T ** 2 / g - 1)
            r[f"g_{to}_pct_unread"] = 100 * (4 * math.pi ** 2 * (1.0 + f * d / 1000) / T12 ** 2 / g - 1)
        # counting the release as «one», stopping at «ten»: nine periods over ten
        t9 = s.turn[17][0]          # the ninth return to the release side (turning points: T/2, T, 3T/2, …)
        r["count_pct"] = 100 * (4 * math.pi ** 2 * (1.0 + d / 2000) / (t9 / 10) ** 2 / g - 1)
        res[key] = r
    res["wood_over_steel_T12_ppm"] = 1e6 * (res["wood5"]["T12"] / res["steel5"]["T12"] - 1)
    res["period_30_over_5_pct"] = 100 * (res["steel30"]["T12"] / res["steel5"]["T12"] - 1)
    res["closed_30_over_5_pct"] = 100 * (two_k_over_pi(30) / two_k_over_pi(5) - 1)
    # lab part 2: T² against l over 0.25–2 m in each place, the steel ball from 5° (mark), gate read to 1 ms
    gs = {}
    for place, lat in (("moscow", 55.75), ("nicosia", 35.17)):
        ls, T2 = [], []
        for L in (0.25, 0.5, 0.75, 1.0, 1.5, 2.0):
            P = Pend(0.0254, 7850.0, L=L, lat=lat)
            _s, T12 = gate12(P, real_angles.get(f"g_{place}_{L:g}", 5.0))
            ls.append(L + 0.0127)
            T2.append(rd(T12, 0.001) ** 2)
        slope = np.polyfit(ls, T2, 1)[0]
        slope0 = float(np.dot(ls, T2) / np.dot(ls, ls))
        gs[place] = {"g_true": g_wgs84(lat), "g_line": 4 * math.pi ** 2 / slope, "g_line0": 4 * math.pi ** 2 / slope0}
    gs["moscow_over_nicosia_true_pct"] = 100 * (g_wgs84(55.75) / g_wgs84(35.17) - 1)
    gs["moscow_over_nicosia_line_pct"] = 100 * (gs["moscow"]["g_line"] / gs["nicosia"]["g_line"] - 1)
    res["places"] = gs
    out["ways"] = res


# --- the spring ------------------------------------------------------------------------------------------------------
def x_tan_x(mu):
    a, b = 1e-12, math.pi / 2 - 1e-12
    for _ in range(200):
        m = 0.5 * (a + b)
        if m * math.tan(m) < mu:
            a = m
        else:
            b = m
    return 0.5 * (a + b)


def spring_period(k, ms, M):
    x = x_tan_x(ms / M)
    return 2 * math.pi / (x * math.sqrt(k / ms))


def coil_mass_from_print(k, length, d_out, G=79.3e9, rho=7850.0, closed=True):
    """A close-wound steel coil with the printed k, length (taken as the wound length) and outer diameter: the wire
    diameter d from k = G d⁴/(8 D³ N), N = length/d, D = d_out − d (solved by fixed point), and its mass."""
    d = 1e-3
    for _ in range(200):
        D = d_out - d
        d = (8 * k * D ** 3 * length / G) ** 0.2
    D = d_out - d
    N = length / d
    m = rho * N * math.pi * D * math.pi * d * d / 4
    return {"wire_mm": 1e3 * d, "turns": N, "mass_g": 1e3 * m}


def part_spring(out):
    g = g_wgs84(55.75)
    res = {}
    k, ms, F0 = 10.0, 0.010, 0.20
    for m in (0.05, 0.1):
        x = (m * g + 0.5 * ms * g - F0) / k       # the stretch from the closed hanging coil, every coil open
        T = spring_period(k, ms, m)
        res[f"352_07_{int(1e3 * m)}g"] = {
            "x_static_m": x, "F_over_x_pct": 100 * (m * g / x / k - 1), "T": T,
            "k_no_ms_pct": 100 * (4 * math.pi ** 2 * m / T ** 2 / k - 1),
            "k_ms3_pct": 100 * (4 * math.pi ** 2 * (m + ms / 3) / T ** 2 / k - 1)}
    res["coil_mass_if_close_wound"] = {sid: coil_mass_from_print(kk, L, D) for sid, (kk, L, D) in
                                       {"352_10": (3.0, 0.15, 0.03), "352_07": (10.0, 0.12, 0.02),
                                        "352_08": (25.0, 0.12, 0.015)}.items()}
    # way 9 at the coil masses above: k = 4π²m/T² at 50 g on 352 07
    for msx in (0.005, 0.010, 0.030, res["coil_mass_if_close_wound"]["352_07"]["mass_g"] / 1e3):
        T = spring_period(k, msx, 0.05)
        res.setdefault("way9_at_ms", {})[f"{1e3 * msx:.1f}g"] = 100 * (4 * math.pi ** 2 * 0.05 / T ** 2 / k - 1)
    out["spring"] = res


# --- the driven spring: a lumped chain --------------------------------------------------------------------------------
class Chain:
    """N equal masses m_s/N joined by N springs of N·k (the first spring from the support); the last mass carries the
    end mass M (+ the disc's added mass in the fluid) and the disc's drag c|V|V on its absolute velocity."""

    def __init__(self, k=10.0, ms=0.010, M=0.100, medium="water", N=40, cd=1.17):
        self.N, self.k, self.ms = N, k, ms
        d = 0.05 if medium == "water" else 0.10
        rho = RHO_W if medium == "water" else RHO_AIR
        self.ma = 8 / 3 * rho * (d / 2) ** 3
        self.c = 0.5 * rho * cd * math.pi * d * d / 4
        mi = np.full(N, ms / N)
        mi[-1] += M + self.ma
        self.mi = mi
        self.kk = N * k
        Kmat = np.zeros((N, N))
        for i in range(N):
            Kmat[i, i] += self.kk
            if i + 1 < N:
                Kmat[i, i] += self.kk
                Kmat[i, i + 1] -= self.kk
                Kmat[i + 1, i] -= self.kk
        self.K = Kmat
        w2 = np.linalg.eigvals(np.linalg.solve(np.diag(mi), Kmat)).real
        self.f0 = math.sqrt(min(w2)) / (2 * math.pi)

    def hb(self, f, Y):
        """The first harmonic of the absolute displacements u (complex) at y = Y e^{iωt}: (K − ω²M + iω C) u = k_N Y e_1."""
        w = 2 * math.pi * f
        b = np.zeros(self.N, complex)
        b[0] = self.kk * Y
        A0 = self.K - w * w * np.diag(self.mi) + 0j

        def resp(X):
            A = A0.copy()
            A[-1, -1] += 1j * w * 8 / (3 * math.pi) * self.c * w * X
            return np.linalg.solve(A, b)
        lo, hi = 1e-12, 1.0          # |u_end|(X) − X decreases in X: bisection on a log scale
        for _ in range(200):
            m = math.sqrt(lo * hi)
            if abs(resp(m)[-1]) > m:
                lo = m
            else:
                hi = m
            if hi / lo - 1 < 1e-13:
                break
        X = math.sqrt(lo * hi)
        u = resp(X)
        lag = (-np.angle(u[-1])) % (2 * math.pi)
        return X, lag, u

    def peak(self, Y):
        lo, hi = 0.8 * self.f0, 1.1 * self.f0
        fs = np.linspace(lo, hi, 601)
        Xs = [self.hb(f, Y)[0] for f in fs]
        i = int(np.argmax(Xs))
        a, b = fs[max(i - 1, 0)], fs[min(i + 1, len(fs) - 1)]
        gr = (math.sqrt(5) - 1) / 2
        for _ in range(80):
            c1, c2 = b - gr * (b - a), a + gr * (b - a)
            if self.hb(c1, Y)[0] > self.hb(c2, Y)[0]:
                b = c2
            else:
                a = c1
        fp = 0.5 * (a + b)
        Xp = self.hb(fp, Y)[0]
        lvl = Xp / math.sqrt(2)

        def bis(x0, x1):
            f0v = self.hb(x0, Y)[0] - lvl
            for _ in range(80):
                m = 0.5 * (x0 + x1)
                fm = self.hb(m, Y)[0] - lvl
                if (fm > 0) == (f0v > 0):
                    x0, f0v = m, fm
                else:
                    x1 = m
            return 0.5 * (x0 + x1)
        flo = bis(0.5 * self.f0, fp)
        fhi = bis(fp, 1.5 * self.f0)
        return {"f0": self.f0, "f_peak": fp, "X_peak_mm": 1e3 * Xp, "Q": fp / (fhi - flo), "f_lo": flo, "f_hi": fhi,
                "KC_peak": 2 * math.pi * Xp / (0.05 if self.c > 1e-2 else 0.10)}

    def rhs(self, t, s, Y, w):
        N = self.N
        u, v = s[:N], s[N:2 * N]
        y = Y * math.cos(w * t)
        yd = -Y * w * math.sin(w * t)
        F = -self.K @ u
        F[0] += self.kk * y
        Fd = -self.c * abs(v[-1]) * v[-1]
        F[-1] += Fd
        Ptop = self.kk * (y - u[0]) * yd           # the support's power: the top spring's tension times ẏ (upward +)
        return np.concatenate([v, F / self.mi, [-Fd * v[-1], Ptop]])

    def integrate(self, Y, f, t_end, start=None, dt=2e-4):
        N = self.N
        w = 2 * math.pi * f
        s = np.zeros(2 * N + 2) if start is None else np.concatenate([start, [0.0, 0.0]])
        n = int(math.ceil(t_end / dt))
        dt = t_end / n
        ts = np.arange(n + 1) * dt
        zs = np.empty(n + 1)
        zs[0] = s[N - 1]
        Es = np.empty((n + 1, 2))
        Es[0] = s[-2:]
        for i in range(n):
            t = ts[i]
            k1 = self.rhs(t, s, Y, w)
            k2 = self.rhs(t + dt / 2, s + dt / 2 * k1, Y, w)
            k3 = self.rhs(t + dt / 2, s + dt / 2 * k2, Y, w)
            k4 = self.rhs(t + dt, s + dt * k3, Y, w)
            s = s + dt / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
            zs[i + 1] = s[N - 1]
            Es[i + 1] = s[-2:]
        return ts, zs, Es


def part_resonance(out, quick=False):
    res = {}
    for medium, drives in (("air", (0.05, 0.1, 0.2, 0.5)), ("water", (0.05, 2.0, 5.0, 10.0))):
        ch = Chain(medium=medium)
        res[f"{medium}_f0"] = ch.f0
        g = g_wgs84(55.75)
        disc_v = math.pi * (0.05 if medium == "water" else 0.10) ** 2 / 4 * 1e-3
        Wp = 0.1 * g - (RHO_W if medium == "water" else RHO_AIR) * disc_v * g
        res[f"{medium}_X_close_mm"] = {"F0_0.20": 1e3 * (Wp - 0.20) / 10.0, "F0_0": 1e3 * Wp / 10.0}
        for Y in drives:
            pk = ch.peak(Y * 1e-3)
            res[f"{medium}_{Y:g}mm"] = pk
    # the steady state by time integration from the HB state at the peak and off it, with the power balance
    ss = {}
    for medium, Y, fr in (("water", 5.0, 1.0), ("water", 5.0, 0.7), ("air", 0.1, 1.0), ("air", 0.1, 0.9)):
        ch = Chain(medium=medium)
        pk = ch.peak(Y * 1e-3)
        f = pk["f_peak"] * fr
        X, lag, u = ch.hb(f, Y * 1e-3)
        w = 2 * math.pi * f
        start = np.concatenate([u.real, (1j * w * u).real])
        nper = 10 if quick else 40
        Tp = 1 / f
        ts, zs, Es = ch.integrate(Y * 1e-3, f, (nper + 1) * Tp, start=start)
        m = ts >= nper * Tp - 1e-12
        tt, zz = ts[m], zs[m]
        c1 = 2 * np.trapezoid(zz * np.cos(w * tt), tt) / Tp
        s1 = 2 * np.trapezoid(zz * np.sin(w * tt), tt) / Tp
        A1 = math.hypot(c1, s1)
        i0, i1 = int(np.flatnonzero(m)[0]), len(ts) - 1
        Pd = (Es[i1, 0] - Es[i0, 0]) / Tp
        Ps = (Es[i1, 1] - Es[i0, 1]) / Tp
        ss[f"{medium}_{Y:g}mm_{fr:g}fpeak"] = {"f": f, "X_hb_mm": 1e3 * X, "X_td_mm": 1e3 * A1, "lag_deg": math.degrees(lag),
                                              "P_support_mW": 1e3 * Ps, "P_drag_mW": 1e3 * Pd,
                                              "rel_to_Pdrag": abs(Ps - Pd) / abs(Pd),
                                              "rel_to_swing": abs(Ps - Pd) / (0.5 * 10.0 * Y * 1e-3 * max(X, Y * 1e-3) * w)}
    res["steady"] = ss
    out["resonance"] = res


def part_cd_band(out):
    """The resonance's numbers with the disc's C_D scaled as Keulegan & Carpenter's plates in oscillating flow (1958,
    Table 4, runs 42–51, 55, 56: C_d 5.5–11.6 at U_mT/D 1.7–6.1 against a flat plate's steady ≈ 2.0, a factor 2.8–5.8;
    the ends used here 2.8 and 5.7), applied to the
    disc's steady 1.17 (a proxy: 2-D plates, not discs); the added mass kept at Lamb's value."""
    res = {}
    for medium, Y in (("air", 0.1), ("water", 2.0), ("water", 5.0), ("water", 10.0)):
        for fac in (1.0, 2.8, 5.7):
            pk = Chain(medium=medium, cd=1.17 * fac).peak(Y * 1e-3)
            res[f"{medium}_{Y:g}mm_cd_x{fac:g}"] = {"X_peak_mm": pk["X_peak_mm"], "Q": pk["Q"], "f_peak": pk["f_peak"]}
    out["cd_band"] = res


def part_watch(out):
    """The Watch 'resonance' runs: water, 5 mm, from rest at 0.80, 1.30, 2.00 Hz, 12 s: the swing over the last period."""
    ch = Chain(medium="water")
    res = {}
    for f in (0.8, 1.3, 2.0):
        # at rest before the motor starts: the eccentric at its top (y(0) = +Y), the coil and the mass at their static
        # state below the raised support (every point raised by Y); the absolute displacements u from the static state
        # with the support at its mean
        ts, zs, _ = ch.integrate(5e-3, f, 12.0, start=np.concatenate([np.full(ch.N, 5e-3), np.zeros(ch.N)]))
        m = ts >= 12.0 - 1 / f - 1e-12
        X, lag, _u = ch.hb(f, 5e-3)
        res[f"{f:.2f}"] = {"swing_12s_mm": 0.5 * 1e3 * (zs[m].max() - zs[m].min()), "X_hb_mm": 1e3 * X,
                           "lag_hb_deg": math.degrees(lag)}
    out["watch_resonance"] = res


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--part", default="all", choices=["pendulum", "ways", "spring", "resonance", "watch", "thread_mass", "cd_band", "all"])
    ap.add_argument("--out", default=None, help="write the JSON here (default: stdout)")
    ap.add_argument("--angles", default=None, help="a JSON file of the build's real release angles for part 'ways'")
    ap.add_argument("--quick", action="store_true", help="fewer settling periods (a smoke run)")
    a = ap.parse_args(argv)
    out = {"constants": {"g_moscow": g_wgs84(55.75), "g_nicosia": g_wgs84(35.17), "rho_air": RHO_AIR, "mu_air": MU_AIR}}
    parts = ["pendulum", "ways", "spring", "resonance", "watch", "thread_mass", "cd_band"] if a.part == "all" else [a.part]
    angles = json.load(open(a.angles)) if a.angles else None
    for p in parts:
        if p == "pendulum":
            part_pendulum(out)
        elif p == "ways":
            part_ways(out, angles)
        elif p == "spring":
            part_spring(out)
        elif p == "resonance":
            part_resonance(out, a.quick)
        elif p == "watch":
            part_watch(out)
        elif p == "thread_mass":
            part_thread_mass(out)
        elif p == "cd_band":
            part_cd_band(out)
    txt = json.dumps(out, indent=1, default=float)
    if a.out:
        with open(a.out, "w") as fh:
            fh.write(txt + "\n")
    else:
        sys.stdout.write(txt + "\n")


if __name__ == "__main__":
    main()
