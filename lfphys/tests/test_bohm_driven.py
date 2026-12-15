# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Bohm guidance with a vector potential that changes in time (lfphys.theories.interpretations.bohm, RB1 design
R01-E3): v = (hbar grad S - q A(r, t))/m with A at every Runge-Kutta stage's own time.

* closed form: in a spatially uniform A(t) (a uniform electric field) a free Gaussian's trajectories are the free ones
  moved by -(q/m) int A dt; A frozen at each interval's start errs at first order in the interval, A left out by the
  whole displacement; a driven operator's ``H`` (the drive frozen at one time) is refused;
* the same with a sudden switch inside a guidance interval: no Runge-Kutta sub-step straddles the switch, so the
  trajectories converge as for a switch on an interval's boundary (review R-E1, E1-3: before, 2.7-3.4e-5 at every dt);
* equivariance with r01's tube in a post whose flux rises to a whole quantum while the packet passes: the ensemble
  follows |psi|^2 within its sampling error, and the guidance without A does not;
* a constant profile gives today's static guidance bit for bit.
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from lfphys.codes import code_of
from lfphys.core.quantum import schrodinger_nd as S
from lfphys.theories.interpretations import bohm

E0 = 2 * math.pi**2
K0 = 2 * math.pi


def test_trajectories_in_a_uniform_vector_potential_are_the_free_ones_moved():
    """psi(x, t) = phase x psi_free(x + (q/m) I(t), t), I = int_0^t a dt' for A = a(t) e_x, a = 1.5 sin 3t: every
    trajectory is the free one (``gaussian_trajectory``) moved by -(q/m) I(t) (q = m = hbar = 1). The run's own wave
    carries the midpoint rule's error in I (dt^2: its density 5.4e-6 of the peak off the closed form at dt = 0.005),
    and the trajectories follow it: measured 4.6e-6 at dt = 0.01, 1.06e-6 at 0.005. A frozen at each interval's
    start (a static Hamiltonian with the A of ``D.at(t0)``): 4.3e-3, 2.1e-3 (first order); A left out: off by about
    I(T) = 0.995. The driven operator's own ``H`` (A at its present time) is refused for an interval."""
    g = S.Grid((192, 192), 0.15)
    c, k, s = (-3.0, 0.5), (4.0, -1.0), (0.9, 1.1)
    psi0 = g.gaussian(c, k, s)
    Ux = S.VectorPotential(lambda i, *Z: np.full(np.broadcast(*Z).shape, 1.0 if i == 0 else 0.0))
    amp, om, T = 1.5, 3.0, 1.0
    D = S.DrivenHamiltonian(S.Hamiltonian(g), A_terms=[(Ux, S.sinusoid(amp, om))])
    X0 = np.random.default_rng(3).normal(c, s, (200, 2))
    ref = bohm.gaussian_trajectory(X0, T, c, k, s)
    ref[:, 0] -= amp * (1 - math.cos(om * T)) / om
    err = {}
    for dt in (0.01, 0.005):
        op = S.SplitOperator(D, dt, force_cpu=True, why="test")
        psi = psi0.copy()
        X = {m: X0.copy() for m in ("driven", "start", "none")}
        for _ in range(int(round(T / (2 * dt)))):
            t0 = op.t
            a = psi
            b = op.step(a, 1)
            cc = op.step(b, 1)
            X["driven"], _ = bohm.advance_ensemble(g, (a, b, cc), X["driven"], 2 * dt, D, t0=t0)
            X["start"], _ = bohm.advance_ensemble(g, (a, b, cc), X["start"], 2 * dt, S.Hamiltonian(g, A=D.at(t0).A))
            X["none"], _ = bohm.advance_ensemble(g, (a, b, cc), X["none"], 2 * dt, None)
            psi = cc
        err[dt] = {m: float(np.max(np.linalg.norm(X[m] - ref, axis=1))) for m in X}
    assert err[0.005]["driven"] < 3e-6 and 3.0 < err[0.01]["driven"] / err[0.005]["driven"] < 5.0, err
    assert err[0.005]["start"] > 1e-3 and 1.6 < err[0.01]["start"] / err[0.005]["start"] < 2.4, err
    assert err[0.005]["none"] > 0.5, err
    # the velocity at points and one time
    P = X0[:20]
    v, _ = bohm.velocity_nd(g, psi0, P, D, t=0.4)
    v0, _ = bohm.velocity_nd(g, psi0, P)
    assert np.max(np.abs(v - v0 - np.array([-amp * math.sin(om * 0.4), 0.0]))) < 1e-14
    with pytest.raises(ValueError):
        bohm.velocity_nd(g, psi0, P, D)
    with pytest.raises(ValueError) as e:   # A frozen at the operator's time for the whole interval
        bohm.advance_ensemble(g, (psi0, psi0, psi0), P, 2 * dt, op.H, t0=0.0)
    assert code_of(e.value) == "quantum.frozen_drive"
    assert bohm.advance_ensemble(g, (psi0, psi0, psi0), P, 0.01, S.DrivenHamiltonian(
        S.Hamiltonian(g), A_terms=[(Ux, S.constant(0.5))]).at(0.3))[0].shape == P.shape  # constant: H at any t


def test_a_sudden_switch_inside_a_guidance_interval_converges_as_on_a_boundary():
    """A uniform A = 1.5 switch(t_s) e_x on a free Gaussian: every trajectory is the free one moved by -(q/m) 1.5
    (T - t_s); the split operator is exact here (the knot splits its step). With t_s on a boundary of the guidance
    intervals (2 dt), at 0.37 of one, and on its middle snapshot, measured max errors over 200 particles at dt = 0.01,
    0.005: 1.2e-6, 8.1e-8; 2.2e-6, 3.1e-7; 6.5e-6, 1.4e-6 (before review R-E1's E1-3, the sub-steps straddled the
    switch: 2.0e-6, 5.5e-7; 3.0e-5, 2.8e-5; 3.4e-5, 2.9e-5, not falling with dt). Inside an interval the remainder is
    the wave's quadratic interpolation in time across the kink of psi at t_s (second order)."""
    g = S.Grid((192, 192), 0.15)
    c, k, s = (-3.0, 0.5), (4.0, -1.0), (0.9, 1.1)
    psi0 = g.gaussian(c, k, s)
    Ux = S.VectorPotential(lambda i, *Z: np.full(np.broadcast(*Z).shape, 1.0 if i == 0 else 0.0))
    amp, T = 1.5, 1.0
    X0 = np.random.default_rng(3).normal(c, s, (200, 2))
    free = bohm.gaussian_trajectory(X0, T, c, k, s)
    err = {}
    for dt in (0.01, 0.005):
        h = 2 * dt
        npair = int(round(T / h))
        for frac in (0.0, 0.37, 0.5):
            ts = (npair // 2 + frac) * h
            D = S.DrivenHamiltonian(S.Hamiltonian(g), A_terms=[(Ux, S.switch(ts, 0.0, amp))])
            op = S.SplitOperator(D, dt, force_cpu=True, why="test")
            psi, X = psi0.copy(), X0.copy()
            for _ in range(npair):
                t0 = op.t
                a = psi
                b = op.step(a, 1)
                cc = op.step(b, 1)
                X, _ = bohm.advance_ensemble(g, (a, b, cc), X, h, D, t0=t0)
                psi = cc
            ref = free.copy()
            ref[:, 0] -= amp * (T - ts)
            err[dt, frac] = float(np.max(np.linalg.norm(X - ref, axis=1)))
    assert err[0.005, 0.0] < 3e-7 and err[0.005, 0.37] < 1e-6 and err[0.005, 0.5] < 4e-6, err
    assert all(err[0.01, f] / err[0.005, f] > 3.0 for f in (0.0, 0.37, 0.5)), err


def test_equivariance_with_a_flux_quantum_switched_on_during_the_flight():
    """r01's tube in a post (radius 1, 4 E0); its flux rises linearly from 0 to one quantum over t in [0.5, 1.1] while
    the packet (sigma 1, from z = -6) meets the post. Starts drawn from |psi0|^2 in mirror pairs (x, z), (-x, z), so
    that the sample's left-right imbalance, which the post amplifies, does not enter. At t = 1.6 the ensemble's
    marginals follow |psi|^2 (Kolmogorov-Smirnov below the 99.9 % value 1.95/sqrt(N); measured 0.013, 0.021 against
    0.056) and its mean x the wave's, -0.291 (measured -0.276); the guidance without A ends at -0.140 (the flux's
    re-routing lost)."""
    g = S.Grid((160, 160), 0.2)
    X, Y = g.mesh()
    V = 4 * E0 * 0.5 * (1 + np.tanh((1.0 - np.sqrt(X**2 + Y**2)) / 0.2))
    A1 = S.flux_tube(2 * math.pi, (0.0, 0.0), 0.25)
    c, s = (0.0, -6.0), (1.0, 1.0)
    T = 1.6
    npair = int(round(T / (2 * 0.1 / E0)))
    dt = T / (2 * npair)
    N = 1200
    half = np.random.default_rng(11).normal(c, s, (N // 2, 2))
    X0 = np.concatenate([half, half * np.array([-1.0, 1.0])])
    D = S.DrivenHamiltonian(S.Hamiltonian(g, V=V), A_terms=[(A1, S.ramp(0.5, 0.6, 0.0, 1.0))])
    op = S.SplitOperator(D, dt, force_cpu=True, why="test")
    psi = g.gaussian(c, (0.0, K0), s)
    Xd, Xn = X0.copy(), X0.copy()
    for _ in range(npair):
        t0 = op.t
        a = psi
        b = op.step(a, 1)
        cc = op.step(b, 1)
        Xd, _ = bohm.advance_ensemble(g, (a, b, cc), Xd, 2 * dt, D, t0=t0)
        Xn, _ = bohm.advance_ensemble(g, (a, b, cc), Xn, 2 * dt, None)
        psi = cc
    rho = g.density(psi)
    for axis in (0, 1):
        marg = rho.sum(axis=1 - axis)
        F = np.cumsum(marg) / marg.sum()
        emp = np.searchsorted(np.sort(Xd[:, axis]), g.axes[axis] + 0.5 * g.d[axis], side="right") / N
        assert np.max(np.abs(emp - F)) < 1.95 / math.sqrt(N), axis
    mx = g.mean_x(psi)[0]
    assert abs(Xd[:, 0].mean() - mx) < 0.05 and abs(Xn[:, 0].mean() - mx) > 0.1, (mx, Xd[:, 0].mean(), Xn[:, 0].mean())


def test_a_constant_profile_gives_todays_guidance_bit_for_bit():
    """Half a flux quantum held constant in a driven Hamiltonian guides exactly as today's static tube."""
    g = S.Grid((128, 128), 0.2)
    X, Y = g.mesh()
    V = 4 * E0 * 0.5 * (1 + np.tanh((1.0 - np.sqrt(X**2 + Y**2)) / 0.2))
    A1 = S.flux_tube(2 * math.pi, (0.0, 0.0), 0.25)
    H = S.Hamiltonian(g, V=V, A=S.flux_tube(math.pi, (0.0, 0.0), 0.25))
    D = S.DrivenHamiltonian(S.Hamiltonian(g, V=V), A_terms=[(A1, S.constant(0.5))])
    c = (0.0, -6.0)
    psi = g.gaussian(c, (0.0, K0), (1.0, 1.0)) * np.exp(1j * 0.5 * A1.gauge(g, c))
    X0 = np.random.default_rng(5).normal(c, 1.0, (100, 2))
    dt = 0.1 / E0
    ops = (S.SplitOperator(H, dt, force_cpu=True), S.SplitOperator(D, dt, force_cpu=True))
    out = []
    for op, HH in zip(ops, (H, D)):
        p, Xs = psi.copy(), X0.copy()
        for _ in range(30):
            t0 = op.t
            a = p
            b = op.step(a, 1)
            cc = op.step(b, 1)
            Xs, _ = bohm.advance_ensemble(g, (a, b, cc), Xs, 2 * dt, HH, t0=t0)
            p = cc
        out.append(Xs)
    assert np.array_equal(out[0], out[1])
    assert np.array_equal(bohm.velocity_nd(g, psi, X0, H)[0], bohm.velocity_nd(g, psi, X0, D, t=0.3)[0])
