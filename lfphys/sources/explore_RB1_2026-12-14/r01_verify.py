# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""RB1 design, step D-R01 (2026-12-14): checks of the time-dependent flux scheme (r01_tdab.TimeDependentFlux) on a
small problem: a Gaussian packet (sigma 1.5 lambda, k0 = 2 pi along z) runs round a hard post (radius 1.2 lambda,
height 4 E0) that holds a flux tube (radius 0.3 lambda) at the origin, so that the wave meets only the vector potential, while the flux is ramped from 0 to s1 = 0.5 quanta over t in [1, 2.2] (the packet, sigma 1.5 lambda from z = -10, passes the tube at t ~ 1.6).

(1) Time-step convergence of the split operator with the gauge phases at the step's midpoint (expected: 2nd order).
(2) A second, independent method: the exponential midpoint rule with each sub-step's exp(-i H(t_mid) dt) by the
    engine's Chebyshev expansion (spectral (p - qA)^2, no gauge phases), at two sub-steps; difference to (1).
(3) Gauge invariance: the same run with A' = A + g(t) grad Lambda and the potential energy -q g'(t) Lambda
    (Lambda a Gaussian bump of 4 rad (width 4 lambda) round z = -1 on the packet's path, g = sin 2t); the result times exp(-i q g Lambda)
    against (1) (the difference is the scheme's error, O(dt^2), not a gauge dependence).
(5) The same two routes with a static flux of 0.5 quanta (the packet with its gauge factor): their difference is the
    engine's existing one for a tube in a post, which the time dependence must not exceed.
(4) The sudden switch: a switch at a step boundary in TimeDependentFlux against the engine's own live change
    (SplitOperator.rebuild with the new tube), bit for bit.

Usage (Docker): python -I r01_verify.py
"""
import argparse
import math
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import os as _os  # noqa: E402
import sys as _sys  # noqa: E402
_REPO = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..")  # lfphys/sources/<this>/
for _p in ("lfphys", "visualizations", _os.path.join("visualizations", "server")):  # the engine, read-only
    _p = _os.path.normpath(_os.path.join(_REPO, _p))
    if _p not in _sys.path:
        _sys.path.append(_p)
from lfphys.core.quantum import schrodinger_nd as S  # noqa: E402
import r01_tdab as R  # noqa: E402

E0 = 0.5 * (2 * math.pi) ** 2


def setup(h=0.2, half=20.0):
    n = int(round(2 * half / h))
    g = S.Grid((n, n), h, center=(0.0, 0.0))
    A1 = S.flux_tube(2 * math.pi, (0.0, 0.0), 0.3)
    X, Z = g.mesh()
    V = 4 * E0 * 0.5 * (1 + np.tanh((1.2 - np.sqrt(X ** 2 + Z ** 2)) / 0.2))  # a hard post round the tube (r < 1.2)
    H = S.Hamiltonian(g, V=V, A=A1, q=1.0)
    psi0 = g.gaussian((0.0, -10.0), (0.0, 2 * math.pi), (1.5, 1.5))
    return g, A1, H, psi0


def ramp(t):
    return 0.5 * min(1.0, max(0.0, (t - 1.0) / 1.2))


def split_run(H, psi0, dt, T, gauge=None, s=ramp):
    dt = T / max(1, int(round(T / dt)))  # an exact number of steps to T
    prop = R.TimeDependentFlux(H, dt, s, gauge)
    n = int(round(T / dt))
    return prop.step(psi0.copy(), n), prop.t


def cheb_run(g, A1, V, psi0, nsub, T, s=ramp):
    dt = T / nsub
    psi = psi0.copy()
    for k in range(nsub):
        tm = (k + 0.5) * dt
        Hs = S.Hamiltonian(g, V=V, A=S.flux_tube(2 * math.pi * s(tm) / 1.0, (0.0, 0.0), 0.3) if s(tm) else None, q=1.0)
        psi = S.chebyshev(Hs, psi, dt, tol=1e-14)
    return psi


def diff(g, a, b):
    return math.sqrt(g.norm(a - b))


def main():
    argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()
    T = 3.0
    g, A1, H, psi0 = setup()
    print(f"grid {g.shape}, h = {g.d[0]}, T = {T}, flux ramp 0 -> 0.5 quanta over t in [1, 2.2] (passage at ~1.6), tube R = 0.3")
    t0 = time.time()
    res = {}
    for e in (0.2, 0.1, 0.05, 0.025, 0.0125):
        dt = e / E0
        res[e], tend = split_run(H, psi0, dt, T)
    print("(1) split operator, E0 dt and the L2 distance to the next finer run (norm of the difference):")
    es = sorted(res, reverse=True)
    prev = None
    for a, b in zip(es[:-1], es[1:]):
        d = diff(g, res[a], res[b])
        rate = "" if prev is None else f"  ratio {prev / d:.2f}"
        print(f"    E0 dt = {a:<7} vs {b:<7}: {d:.3e}{rate}")
        prev = d
    ref = res[0.0125]
    print(f"    norm {g.norm(ref):.15f}; cpu {time.time() - t0:.1f} s")
    t1 = time.time()
    c1 = cheb_run(g, A1, H.V, psi0, 200, T)
    c2 = cheb_run(g, A1, H.V, psi0, 400, T)
    print(f"(2) Chebyshev exponential midpoint (sub-steps T/200, T/400): their difference {diff(g, c1, c2):.3e}; "
          f"split (E0 dt = 0.0125) against Cheb T/400: {diff(g, ref, c2):.3e}; against the Richardson value "
          f"(4 c2 - c1)/3: {diff(g, ref, (4 * c2 - c1) / 3):.3e}  (cpu {time.time() - t1:.1f} s)")
    # (3) gauge
    Lam, chiL = R.gauge_term(g, 4.0, (0.0, -1.0), 4.0)
    for e in (0.1, 0.05, 0.025):
        dt = e / E0
        gauge = (Lam, chiL, lambda t: math.sin(2 * t), lambda t: 2 * math.cos(2 * t))
        psig, tend = split_run(H, psi0 * np.exp(1j * math.sin(0.0) * Lam), dt, T, gauge)
        back = psig * np.exp(-1j * math.sin(2 * tend) * Lam)
        print(f"(3) gauge A + sin(2t) grad Lambda, V = -2 cos(2t) Lambda: E0 dt = {e}: |psi' e^(-i g Lambda) - psi| = "
              f"{diff(g, back, res[e]):.3e}; densities max diff {np.max(np.abs(np.abs(psig)**2 - np.abs(res[e])**2)):.3e}"
              f" (peak {np.max(np.abs(res[e])**2):.3e})")
    # (4) sudden switch: TimeDependentFlux vs the engine's rebuild at the same step boundary
    dt = 0.1 / E0
    nsw = 150
    tsw = nsw * dt

    def sw(t):
        return 0.5 if t >= tsw - 1e-12 else 0.0
    a, _ = split_run(H, psi0, dt, 300 * dt, s=sw)
    H0 = S.Hamiltonian(g, V=H.V, q=1.0)
    p = S.SplitOperator(H0, dt, force_cpu=True)
    b = p.step(psi0.copy(), nsw)
    p.rebuild(A=S.flux_tube(np.pi, (0.0, 0.0), 0.3))
    b = p.step(b, 150)
    A5 = S.flux_tube(np.pi, (0.0, 0.0), 0.3)
    p5 = psi0 * np.exp(1j * A5.gauge(g, (0.0, -10.0)))
    H5 = S.Hamiltonian(g, V=H.V, A=A5, q=1.0)
    b5 = S.chebyshev(H5, p5, T, tol=1e-14)
    n5 = int(round(T / (0.0125 / E0)))
    c5 = S.SplitOperator(H5, T / n5, force_cpu=True).step(p5.copy(), n5)
    print(f"(5) static 0.5 quanta: split (E0 dt = 0.0125) against Chebyshev (one expansion to T): {diff(g, c5, b5):.3e}")
    print(f"(4) sudden switch to 0.5 quanta at step {nsw}: TimeDependentFlux vs SplitOperator.rebuild: max |diff| "
          f"{np.max(np.abs(a - b)):.3e}")


if __name__ == "__main__":
    main()
