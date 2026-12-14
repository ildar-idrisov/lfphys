# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""RB1 design, step D-R01 (2026-12-14): the time-dependent Aharonov-Bohm flux in r12's double slit, computed.

A prototype of the engine extension the design proposes (not engine code): the split operator of
``lfphys.core.quantum.schrodinger_nd`` with the flux of r12's tube made a function of time, Phi(t) = s(t) Phi_0
(Phi_0 = h/q), in the tube's own (Coulomb) gauge with no scalar potential, so that E = -dA/dt outside the tube is the
induced field of a thin solenoid (quasistatic: no retardation, no radiation). The gauge phases of the kinetic step
are taken at the step's midpoint (Strang for a time-dependent H: second order). Optionally a single-valued gauge
term chi(r, t) = g(t) Lambda(r) is added (A' = A + grad chi, potential energy -q dchi/dt), as a check of gauge
invariance: the screen's pattern must not change.

The geometry, the plate, the absorbers and the packet are r12's (``r12_double_slit_2d.engine.apparatus``), units
lambda = hbar = m = 1, q = +1 (k0 = 2 pi, v0 = 2 pi). Outputs (JSON): the time-integrated pattern P(x) at the
screen's face z = L (the flux of the probability current through it), the arrival-time-resolved current J(x, t) in
bins near the axis, the fringe phase and visibility (r12's windowed Fourier component), the norm, the CPU time.

Usage (Docker, image lfphys-viz):  python -I r01_tdab.py --case switch --ts 0.0 --s1 0.5 --out run.json
"""
from __future__ import annotations

import argparse
import json
import math
import time

import numpy as np

import os as _os  # noqa: E402
import sys as _sys  # noqa: E402
_REPO = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "..", "..", "..")  # lfphys/sources/<this>/
for _p in ("lfphys", "visualizations", _os.path.join("visualizations", "server")):  # the engine, read-only
    _p = _os.path.normpath(_os.path.join(_REPO, _p))
    if _p not in _sys.path:
        _sys.path.append(_p)
from lfphys.core.quantum import schrodinger_nd as S
from r12_double_slit_2d.engine import apparatus as AP

FLUX_ORDER = 32


def flux_history(case: str, s1: float, ts: float, tau: float):
    """s(t) in flux quanta: 'static' s1 always; 'switch' 0 -> s1 at ts; 'ramp' linear 0 -> s1 over [ts, ts + tau];
    'off' s1 -> 0 at ts (a sudden switch-off)."""
    if case == "static":
        return lambda t: s1
    if case == "none":
        return lambda t: 0.0
    if case == "switch":
        return lambda t: s1 if t >= ts else 0.0
    if case == "off":
        return lambda t: 0.0 if t >= ts else s1
    if case == "ramp":
        return lambda t: s1 * min(1.0, max(0.0, (t - ts) / tau))
    raise ValueError(case)


class TimeDependentFlux(S.SplitOperator):
    """S.SplitOperator with H built for one flux quantum; each step rescales the kinetic step's gauge phases to
    s(t + dt/2) and, with a gauge term, the potential factors to V - q g'(t) Lambda at t and t + dt."""

    def __init__(self, H, dt, s_of_t, gauge=None):
        super().__init__(H, dt, track_absorbed=False, force_cpu=True)
        self.s_of_t = s_of_t
        self.chi1 = [np.asarray(c) for c in H.chi()]
        self.t = 0.0
        self.gauge = gauge  # (Lambda, [chi of grad Lambda per axis], g, gdot)
        g = H.grid
        self.V0 = np.zeros(g.shape) if H.V is None else np.asarray(H.V, float)
        self.damp = 1.0 if H.W is None else np.exp(-np.asarray(H.W, float) * dt / (2 * g.hbar))
        self._last = None

    def _G(self, t):
        s = self.s_of_t(t)
        out = [s * c for c in self.chi1]
        if self.gauge is not None:
            Lam, chiL, gf, gd = self.gauge
            out = [o + gf(t) * c for o, c in zip(out, chiL)]
        return [np.exp(-1j * self.H.q * o / self.H.grid.hbar) for o in out]

    def _P(self, t):
        tau = self.dt / (2 * self.H.grid.hbar)
        V = self.V0
        if self.gauge is not None:
            Lam, chiL, gf, gd = self.gauge
            V = V - self.H.q * gd(t) * Lam
        return np.exp(-1j * V * tau) * self.damp

    def step(self, psi, n: int = 1):
        for _ in range(int(n)):
            t, dt = self.t, self.dt
            if self.gauge is not None:
                self.P = self._P(t)
            psi = self._pot(psi)
            key = (self.s_of_t(t + 0.5 * dt), None if self.gauge is None else self.gauge[2](t + 0.5 * dt))
            if key != self._last:
                self.G = self._G(t + 0.5 * dt)
                self._last = key
            psi = self._kin(psi)
            if self.gauge is not None:
                self.P = self._P(t + dt)
            psi = self._pot(psi)
            self.t = t + dt
        return psi


def gauge_term(g: S.Grid, amp: float, centre, ell: float):
    """Lambda = amp exp(-|r - c|^2 / ell^2) (single valued) and the line integrals of grad Lambda along each axis."""
    cx, cz = centre

    def lam(X, Z):
        return amp * np.exp(-((X - cx) ** 2 + (Z - cz) ** 2) / ell ** 2)

    def fn(i, X, Z):
        L = lam(X, Z)
        return L * (-2 * (X - cx) / ell ** 2) if i == 0 else L * (-2 * (Z - cz) / ell ** 2)
    vp = S.VectorPotential(fn)
    X, Z = g.mesh(sparse=False)
    return lam(X, Z), vp.line_integrals(g)


def run(args) -> dict:
    t0 = time.process_time()
    w0 = time.time()
    geo = AP.Geometry(args.a, args.d, args.w, args.L, args.sigma_x, args.sigma_z, args.h, edge=args.edge)
    g = geo.grid()
    W = geo.absorbers(g)
    V = args.V0 * AP.E0 * geo.plate(g)
    R = min(geo.w, 0.5 * (geo.d - geo.a)) / 6.0
    A1 = S.flux_tube(2 * math.pi, (0.0, 0.0), R, axes=(0, 1))   # one flux quantum h/q (q = 1, hbar = 1)
    H = S.Hamiltonian(g, V=V, W=W, A=A1, q=1.0)
    dt = args.dt_e0 / AP.E0
    s_of_t = flux_history(args.case, args.s1, args.ts, args.tau)
    gauge = None
    if args.gauge_amp:
        Lam, chiL = gauge_term(g, args.gauge_amp, (0.0, args.gauge_zc), args.gauge_ell)
        om = args.gauge_omega
        gauge = (Lam, chiL, lambda t: math.sin(om * t), lambda t: om * math.cos(om * t))
    prop = TimeDependentFlux(H, dt, s_of_t, gauge)
    centre = (0.0, geo.z_src)
    psi = g.gaussian(centre, (0.0, AP.K0), (geo.sx, geo.sz))
    s0 = s_of_t(0.0)
    if s0:  # the packet prepared in the flux present at t = 0: its kinetic momentum is hbar k0 along z
        psi = psi * np.exp(1j * s0 * A1.gauge(g, centre))
    if gauge is not None:
        psi = psi * np.exp(1j * gauge[2](0.0) * gauge[0])
    iL = int(np.argmin(np.abs(g.axes[1] - geo.L)))
    zL = float(g.axes[1][iL])
    xs = g.axes[0]
    Az = A1.arrays(g)[1][:, iL]
    dLz = None if gauge is None else np.gradient(gauge[0], g.d[1], axis=1)[:, iL]
    near = np.abs(xs) <= args.x_keep
    P = np.zeros(g.shape[0])
    nb = int(math.ceil(args.t_max / args.bin))
    Jt = np.zeros((nb, int(near.sum())))
    t_pass = -geo.z_src / AP.V0_SPEED          # the packet's centre at z = 0 (free flight)
    t = 0.0
    nsteps = 0
    norm_hist = []
    while t < args.t_max:
        psi = prop.step(psi)
        nsteps += 1
        t = prop.t
        pc, dpsi = S.plane_values(g, psi, 1, iL, FLUX_ORDER)
        rho = np.sum(pc.real ** 2 + pc.imag ** 2, axis=0)
        j = np.imag(np.sum(np.conj(pc) * dpsi, axis=0)) - s_of_t(t) * Az * rho
        if gauge is not None:  # the gauge term's A_z = g(t) dLambda/dz at the face (tiny there: Lambda is local)
            j = j - gauge[2](t) * dLz * rho
        P += j * dt
        b = int(t / args.bin)
        if b < nb:
            Jt[b] += j[near] * dt
        if nsteps % 200 == 0:
            nrm = float(np.sum(np.abs(psi) ** 2) * g.dV)
            norm_hist.append((round(t, 4), nrm))
            if nrm < args.end_norm and t > t_pass + (geo.L + 4 * geo.sz) / AP.V0_SPEED:
                break
    period = (geo.L - 0.5 * geo.w) / geo.d
    Pn = P / max(np.trapezoid(P[near], xs[near]), 1e-300)
    V_, phi = AP.fringes(xs, Pn, period)
    out = {
        "args": vars(args), "grid": list(g.shape), "points": int(g.size), "h": float(g.d[0]), "dt": dt,
        "steps": nsteps, "t_end": t, "t_pass": t_pass, "v0": AP.V0_SPEED, "period": period, "zL": zL,
        "tube_radius": R, "visibility": V_, "phase": phi, "screen_total": float(np.sum(P) * g.d[0]),
        "norm_hist": norm_hist, "cpu_s": time.process_time() - t0, "wall_s": time.time() - w0,
        "x": xs[near].tolist(), "P_near": P[near].tolist(), "bin": args.bin, "Jt": Jt.tolist(),
    }
    if args.full_pattern:
        out["x_all"] = xs.tolist()
        out["P_all"] = P.tolist()
    return out


def parser():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--case", default="static", choices=["static", "none", "switch", "off", "ramp"])
    p.add_argument("--s1", type=float, default=0.5, help="flux after the switch, in flux quanta h/q")
    p.add_argument("--ts", type=float, default=0.0, help="switch (or ramp start) time, units m lambda^2/hbar")
    p.add_argument("--tau", type=float, default=1.0, help="ramp duration")
    p.add_argument("--a", type=float, default=2.0)
    p.add_argument("--d", type=float, default=8.0)
    p.add_argument("--w", type=float, default=2.0)
    p.add_argument("--V0", type=float, default=4.0)
    p.add_argument("--L", type=float, default=30.0)
    p.add_argument("--sigma_x", type=float, default=8.0)
    p.add_argument("--sigma_z", type=float, default=5.0)
    p.add_argument("--edge", type=float, default=0.2)
    p.add_argument("--h", type=float, default=0.2, help="grid step (lambda)")
    p.add_argument("--dt_e0", type=float, default=0.1, help="E0 dt (rad)")
    p.add_argument("--t_max", type=float, default=30.0)
    p.add_argument("--end_norm", type=float, default=1e-4)
    p.add_argument("--bin", type=float, default=0.1, help="arrival-time bin")
    p.add_argument("--x_keep", type=float, default=12.0, help="half-width kept for the time-resolved current")
    p.add_argument("--gauge_amp", type=float, default=0.0, help="amplitude of the single-valued gauge term (rad)")
    p.add_argument("--gauge_zc", type=float, default=8.0)
    p.add_argument("--gauge_ell", type=float, default=8.0)
    p.add_argument("--gauge_omega", type=float, default=2.0)
    p.add_argument("--full_pattern", action="store_true")
    p.add_argument("--out", default="")
    return p


def main():
    args = parser().parse_args()
    res = run(args)
    s = json.dumps(res)
    if args.out:
        with open(args.out, "w") as f:
            f.write(s)
    print(json.dumps({k: res[k] for k in ("grid", "steps", "t_end", "t_pass", "visibility", "phase", "screen_total",
                                          "cpu_s", "wall_s")}))


if __name__ == "__main__":
    main()
