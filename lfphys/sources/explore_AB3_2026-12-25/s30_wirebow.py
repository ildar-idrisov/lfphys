# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S30 design: bench A's wire clamped at both ends: it warms, lengthens and is pushed by the Ampere force and its own weight.
A geometrically nonlinear beam between rigid clamps (EI w'''' - N w'' = q, N = EA (<w'^2>/2 - alpha <dT>), Hermite elements, q =
I B(y, w) - weight from the solved map), its bow and what the balance then reads against a straight wire. Checks: the bow of a
buckled beam without a load in closed form; the small deflection of a cold beam under its weight."""
from __future__ import annotations

import argparse
import math

import numpy as np
from scipy.interpolate import RectBivariateSpline
from scipy.optimize import brentq

from s30_common import Yoke
from s30_force import CU, G0, wire_heat

E, ALPHA, KTH = 1.2e11, 16.8e-6, 390.0          # soft copper: Young's modulus Pa, expansion 1/K, conductivity W/m K (ASSUMED handbook values)


class Beam:
    """A round copper wire of diameter d (m) clamped at both ends, length L, n Hermite elements."""

    def __init__(self, d, L, n=80):
        self.d, self.L, self.n = d, L, n
        self.EI, self.EA = E * math.pi * d ** 4 / 64, E * math.pi * d * d / 4
        h = self.h = L / n
        kb = np.array([[12, 6*h, -12, 6*h], [6*h, 4*h*h, -6*h, 2*h*h], [-12, -6*h, 12, -6*h], [6*h, 2*h*h, -6*h, 4*h*h]]) / h ** 3
        kg = np.array([[36, 3*h, -36, 3*h], [3*h, 4*h*h, -3*h, -h*h], [-36, -3*h, 36, -3*h], [3*h, -h*h, -3*h, 4*h*h]]) / (30 * h)
        N = 2 * n + 2
        self.Kb, self.Kg = np.zeros((N, N)), np.zeros((N, N))
        for e in range(n):
            i = slice(2 * e, 2 * e + 4); self.Kb[i, i] += kb; self.Kg[i, i] += kg
        self.f = slice(2, N - 2)
        self.x = np.linspace(-L / 2, L / 2, n + 1)
        g, w = np.polynomial.legendre.leggauss(4); s = 0.5 * (g + 1)
        self.sh = np.stack([1 - 3*s**2 + 2*s**3, h * (s - 2*s**2 + s**3), 3*s**2 - 2*s**3, h * (s**3 - s**2)], 1)
        self.gx = self.x[:-1, None] + h * s; self.gw = np.tile(0.5 * h * w, (n, 1))

    def w_at(self, u):
        return np.stack([u[2 * e:2 * e + 4] for e in range(self.n)]) @ self.sh.T

    def solve(self, q_of, strain, u0=None):
        """q_of(x, w) N/m upwards, strain = the free thermal strain; returns (nodal u, N the tension)."""
        u = np.zeros(2 * self.n + 2) if u0 is None else u0.copy()
        K, G = self.EI * self.Kb[self.f, self.f], self.Kg[self.f, self.f]
        from scipy.linalg import eigh
        Pc = eigh(K, G, eigvals_only=True, subset_by_index=[0, 0])[0]      # the lowest buckling load
        for it in range(400):
            q = q_of(self.gx, self.w_at(u)); F = np.zeros(2 * self.n + 2)
            for e in range(self.n):
                F[2 * e:2 * e + 4] += (q[e] * self.gw[e]) @ self.sh

            def go(N):
                v = np.zeros_like(u); v[self.f] = np.linalg.solve(K + N * G, F[self.f]); return v
            g = lambda N: self.EA * (0.5 * (v := go(N)) @ self.Kg @ v / self.L - strain) - N
            lo = -Pc * (1 - 1e-9)
            N = brentq(g, lo, self.EA * 0.01, xtol=1e-9 * self.EA * 1e-6)
            un = go(N); err = np.max(np.abs(un[::2] - u[::2])); u = 0.5 * (un + u) if it else un
            if err < 1e-8:
                break
        return u, N


def dT_mean(I, d, L):
    """(the long wire's rise, its mean over L with both ends held at the room's temperature: a fin's (1 - tanh x/x))."""
    T = wire_heat(I, d) if I else 0.0
    if not T:
        return 0.0, 0.0
    q = I * I * CU["rho20"] * (1 + CU["alpha20"] * T) / (math.pi * d * d / 4)
    m = math.sqrt(q / T / (KTH * math.pi * d * d / 4)); x = m * L / 2
    return T, T * (1 - math.tanh(x) / x)


if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    b = Beam(.376e-3, .2)
    eps = 1.0e-3; u, N = b.solve(lambda x, w: 0 * x + 1e-6, eps)
    ec = math.pi ** 2 * b.d ** 2 / (4 * b.L ** 2); print("(1) check, a free strain of 1e-3 without a load (0.376 mm, 20 cm): bow %.4f mm, closed form 2L/pi sqrt(strain - critical) %.4f mm" % (
        1e3 * u[::2].max(), 1e3 * 2 * b.L / math.pi * math.sqrt(eps - ec)))
    b = Beam(1.63e-3, .2); g = CU["density"] * math.pi * b.d ** 2 / 4 * G0; u, N = b.solve(lambda x, w: 0 * x - g, 0.0)
    print("    a cold 1.63 mm wire under its weight: %.3f um, closed form q L^4/384 EI %.3f um" % (-1e6 * u[::2].min(), 1e6 * g * b.L ** 4 / 384 / b.EI))
    y = Yoke(n=2, my=.040, mz=.025, h=.0015)
    ys, zs = np.linspace(0, .16, 161), np.linspace(-.030, .030, 121)
    P = np.stack(np.broadcast_arrays(0.0, ys[:, None], zs[None]), -1); M = RectBivariateSpline(ys, zs, y.B(P)[..., 0], kx=3, ky=3)
    for d, spans in ((.376e-3, (.10, .15, .20, .30)), (1.63e-3, (.10, .20, .30))):
        for L in spans:
            b = Beam(d, L); wt = CU["density"] * math.pi * d * d / 4 * G0
            B = lambda x, w: M.ev(np.abs(x), np.clip(w, -.030, .030))
            S0 = float(np.sum(b.gw * B(b.gx, 0 * b.gx)))
            print(f"(2) wire {d*1e3:.2f} mm, {L*100:.0f} cm between rigid clamps, no slack: I (A), the wire's rise (K, long wire | mean with cold ends), the bow at the middle (mm, + up) and the reading against a straight wire (%), force on the wire up | down")
            up = dn = None; ru, rd = [], []
            for I in range(0, 7):
                Tl, Tm = dT_mean(I, d, L)
                up, _ = b.solve(lambda x, w: I * B(x, w) - wt, ALPHA * Tm, None)
                dn, _ = b.solve(lambda x, w: -I * B(x, w) - wt, ALPHA * Tm, None)
                f = [float(np.sum(b.gw * B(b.gx, b.w_at(u)))) / S0 for u in (up, dn)]; m = [1e3 * u[::2][b.n // 2] for u in (up, dn)]
                ru.append(f[0]); rd.append(f[1])
                if I:
                    print(f"     {I} A: {Tl:5.1f} | {Tm:5.1f} K; {m[0]:+.3f} mm {100*(f[0]-1):+.2f} % | {m[1]:+.3f} mm {100*(f[1]-1):+.2f} %", flush=True)
                else:
                    print(f"     0 A: sags {m[0]:+.3f} mm")
            i = np.arange(1, 7); r = .5 * (np.array(ru[1:]) + np.array(rd[1:]))
            print("     the slope through the origin over 1-6 A against the straight wire's: up %+.1f %%, both directions averaged %+.1f %%; over 1-3 A %+.1f, %+.1f %%" % tuple(100 * (np.sum(j * j * q) / np.sum(j * j) - 1) for j, q in (
                (i, np.array(ru[1:])), (i, r), (i[:3], np.array(ru[1:4])), (i[:3], r[:3]))))
