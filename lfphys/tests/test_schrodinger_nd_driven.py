# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""lfphys.core.quantum.schrodinger_nd with potentials that change in time (RB1 design §4 C1, and C2's current with
A(t)): every check against a closed form, the static engine itself or a second, independent route.

* the time profiles in closed form (a ramp of zero duration is the switch);
* the static limit: constant profiles reproduce today's static flux and potential bit for bit (with absorbers, spin);
* a switch on a step boundary equals ``SplitOperator.rebuild`` there bit for bit; a knot inside a step splits it, which
  equals the static operators composed over the two parts (a flux's and a potential's, scalar and spinor, with the
  absorbed record); short ramps converge to the switch at first order in their length;
* a saved operator state is checked against the operator's frame (grid, dt, kind of wave, record), not its schedule: a
  run branched from another's state equals the uninterrupted run; ``rebuild(drive=...)`` checks its argument;
* second order in dt with a ramped flux and a pulsed potential (r01's tube in a post); against the exponential midpoint
  rule by the Chebyshev expansion (spectral (p - qA)^2, no gauge phases) at second order in dt, the wave off the
  window's faces (STATUS V57 (b));
* closed forms: a uniform A(t) moves a free packet as a whole by -(q/m) int A dt (the induced field E = -dA/dt); a
  uniform V(t) changes only the phase;
* gauge invariance: A + g(t) grad(Lambda) with -q g'(t) Lambda in V gives the same physics, to the scheme's dt^2;
* norm + absorbed = 1 with a drive;
* C2: the current with A of its own time carries through a line exactly the probability that arrives beyond it, while
  the canonical current or one with a static A miss it by percents; a static drive's current is today's.
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from lfphys.codes import code_of
from lfphys.core.quantum import schrodinger_nd as S

E0 = 2 * math.pi**2  # hbar^2 k0^2 / 2m at k0 = 2 pi (lambda = 1, hbar = m = q = 1)
K0 = 2 * math.pi


def _cpu(H, dt, **kw):
    return S.SplitOperator(H, dt, force_cpu=True, why="test", **kw)


def _dist(g, a, b):
    return math.sqrt(g.norm(a - b))


def _post(n=160, z0=-8.0):
    """r01's tube in a post, reduced (as test_schrodinger_nd._ab_post): a hard post (radius 1, 4 E0, edges 0.2) at the
    origin holding a flux tube of radius 0.25 (one flux quantum per unit of the profile), a packet (sigma 1,
    k0 = 2 pi along z) from (0, z0), an n x n grid at lambda/5, and a smooth bump beside the post for a potential that
    changes in time."""
    g = S.Grid((n, n), 0.2)
    X, Y = g.mesh()
    V = 4 * E0 * 0.5 * (1 + np.tanh((1.0 - np.sqrt(X**2 + Y**2)) / 0.2))
    A1 = S.flux_tube(2 * math.pi, (0.0, 0.0), 0.25)
    psi0 = g.gaussian((0.0, z0), (0.0, K0), (1.0, 1.0))
    bump = np.broadcast_to(np.exp(-((X - 1.5) ** 2 + (Y + 1.0) ** 2)), g.shape)
    return g, V, A1, psi0, bump


def _run(D, psi0, T, e0dt, **kw):
    n = int(round(T * E0 / e0dt))
    op = _cpu(D, T / n, **kw)
    return op.step(np.array(psi0, complex), n), op


# --- the profiles -----------------------------------------------------------------------------------------------------
def test_time_profiles_in_closed_form():
    sw = S.switch(1.0, 0.2, 0.7)
    assert sw(0.999) == 0.2 and sw(1.0) == 0.7 and sw.knots == sw.breaks == (1.0,)
    assert (sw.before, sw.late) == (0.2, 0.7)
    rp = S.ramp(1.0, 2.0, 0.1, 0.3)
    assert rp(0.5) == 0.1 and rp(3.0) == 0.3 and rp(9.0) == 0.3 and abs(rp(1.5) - 0.15) < 1e-15
    assert rp.knots == (1.0, 3.0) and rp.breaks == () and rp.varies(1.0, 3.0) and not rp.varies(3.0, 5.0)
    s2 = S.sin2_rise(1.0, 2.0)
    assert abs(s2(2.0) - 0.5) < 1e-15 and abs(s2(1.5) - math.sin(math.pi / 8) ** 2) < 1e-15
    t = np.linspace(-1, 3, 401)
    assert np.array_equal(S.ramp(1.0, 0.0, 0.2, 0.7)(t), sw(t)) and S.ramp(1.0, 0.0).breaks == (1.0,)
    pr, ps = S.pulse(1.0, 0.5, 2.0), S.pulse(1.0, 0.5, 2.0, "sin2")
    assert pr(1.0) == 2.0 and pr(1.5) == 0.0 and pr.breaks == (1.0, 1.5) and ps.breaks == ()
    assert abs(ps(1.25) - 2.0) < 1e-15 and ps(0.9) == ps(1.6) == 0.0
    sn = S.sinusoid(0.5, 3.0, 0.4, 0.1)
    assert abs(sn(0.7) - (0.1 + 0.5 * math.sin(2.1 + 0.4))) < 1e-15 and sn.knots == () and sn.before == sn.late == 0.1
    son = S.sinusoid(0.5, 3.0, 0.0, 0.1, t_on=2.0)
    assert son(1.9) == 0.1 and son(2.0) == 0.1 and son.breaks == () and S.sinusoid(1, 1, 1, 0, t_on=2).breaks == (2.0,)
    comb = sw + 2 * rp - 0.5
    assert abs(comb(2.0) - (0.7 + 0.4 - 0.5)) < 1e-15 and comb.knots == (1.0, 3.0) and comb.breaks == (1.0,)
    assert abs(comb.before - (0.2 + 0.2 - 0.5)) < 1e-15 and abs(comb.late - (0.7 + 0.6 - 0.5)) < 1e-15
    assert isinstance(comb(0.0), float) and comb(t).shape == t.shape
    with pytest.raises(ValueError) as e:
        S.ramp(0.0, -1.0)
    assert code_of(e.value) == "quantum.bad_profile"


# --- the static limit, the switch, the knots --------------------------------------------------------------------------
def test_constant_profiles_reproduce_the_static_engine_bit_for_bit():
    """A driven term with a constant profile is today's static Hamiltonian: the same arrays, the same operations (the
    flux's gauge phases built once, the potential's factors once), with absorbers and their record, and for a spinor."""
    g, V, A1, psi0, bump = _post(128, -6.0)
    W = S.absorbing_layer(g, 1, "high", 3.0, 20.0)
    dt = 0.05 / E0
    st = _cpu(S.Hamiltonian(g, V=V + bump, W=W, A=A1), dt, track_absorbed=True)
    D = S.DrivenHamiltonian(S.Hamiltonian(g, V=V, W=W), A_terms=[(A1, S.constant(1.0))],
                            V_terms=[(bump, S.constant(1.0))])
    dr = _cpu(D, dt, track_absorbed=True)
    a, b = st.step(psi0.copy(), 60), dr.step(psi0.copy(), 60)
    assert np.array_equal(a, b) and np.array_equal(st.acc, dr.acc)
    assert dr.recomputed == {"G": 1, "P": 1, "split": 0} and abs(dr.t - 60 * dt) < 1e-15
    assert np.array_equal(st.flux(a, 1, 100, 8), dr.flux(b, 1, 100, 8))  # the current now: the static one
    # a spinor with a static coupling b and a constant potential term
    b3 = np.zeros((3,) + g.shape)
    b3[0] = 0.3 * bump
    sp = np.stack([psi0, 0.5 * psi0]) / math.sqrt(1.25)
    st = _cpu(S.Hamiltonian(g, V=V + bump, A=A1, b=b3), dt)
    dr = _cpu(S.DrivenHamiltonian(S.Hamiltonian(g, V=V, A=A1, b=b3), V_terms=[(bump, S.constant(1.0))]), dt)
    assert np.array_equal(st.step(sp.copy(), 30), dr.step(sp.copy(), 30))


def test_a_switch_on_a_step_boundary_equals_rebuild_bit_for_bit():
    """A flux switched from 0 to half a quantum, and a potential switched on, each at the start of step 40: the run
    equals the static operator rebuilt between steps 40 and 41 (RB1 C1; the prototype's 4.6e-15 came from its gauge
    phases at zero flux, which the driven operator replaces by the free kinetic factor as the static one has it)."""
    g, V, A1, psi0, bump = _post(128, -6.0)
    dt = 0.05 / E0
    ns = 40
    D = S.DrivenHamiltonian(S.Hamiltonian(g, V=V), A_terms=[(A1, S.switch(ns * dt, 0.0, 0.5))],
                            V_terms=[(bump, S.switch(ns * dt))])
    op = _cpu(D, dt)
    a = op.step(psi0.copy(), 80)
    ref = _cpu(S.Hamiltonian(g, V=V), dt)
    b = ref.step(psi0.copy(), ns)
    ref.rebuild(A=S.flux_tube(math.pi, (0.0, 0.0), 0.25), V=V + bump)
    b = ref.step(b, 80 - ns)
    assert np.array_equal(a, b)
    assert op.recomputed == {"G": 2, "P": 2, "split": 0}  # before the switch and after: a constant stretch is free


def test_a_knot_inside_a_step_splits_the_step():
    """A switch at 0.3 of step 41: that step is two Strang steps, of 0.3 dt before the switch and 0.7 dt after it,
    equal bit for bit to static operators of those lengths composed; so the switch acts at its exact time."""
    g, V, A1, psi0, _ = _post(128, -6.0)
    dt = 0.05 / E0
    ns = 40
    ts = (ns + 0.3) * dt
    op = _cpu(S.DrivenHamiltonian(S.Hamiltonian(g, V=V), A_terms=[(A1, S.switch(ts, 0.0, 0.5))]), dt)
    a = op.step(psi0.copy(), 80)
    assert op.recomputed["split"] == 1
    H0, Hs = S.Hamiltonian(g, V=V), S.Hamiltonian(g, V=V, A=S.flux_tube(math.pi, (0.0, 0.0), 0.25))
    b = _cpu(H0, dt).step(psi0.copy(), ns)
    b = _cpu(H0, ts - ns * dt).step(b, 1)
    b = _cpu(Hs, (ns + 1) * dt - ts).step(b, 1)
    b = _cpu(Hs, dt).step(b, 80 - ns - 1)
    assert np.array_equal(a, b)


def test_a_potential_pulse_inside_steps_splits_them():
    """A rectangular pulse of a potential bump with its ends at 0.3 of step 11 and 0.8 of step 26, absorbers and their
    record on, scalar and spinor (a static coupling b): the wave equals static operators of the seven pieces' lengths
    composed bit for bit, the absorbed record to its summation order (review R-E1, E1-11 (a): measured 6.2e-25 against
    a largest entry of 1.5e-9, 4e-16 of it)."""
    g = S.Grid((96, 96), 0.2)
    X, Y = g.mesh()
    bump = np.broadcast_to(E0 * np.exp(-((X - 1.0) ** 2 + (Y + 0.5) ** 2)), g.shape)
    W = S.absorbing_layer(g, 1, "high", 3.0, 20.0)
    psi0 = g.gaussian((0.0, -4.0), (0.0, K0), (1.0, 1.0))
    dt = 0.05 / E0
    t1, t2 = 10.3 * dt, 25.8 * dt
    for spinor in (False, True):
        b3, p0 = None, psi0
        if spinor:
            b3 = np.zeros((3,) + g.shape)
            b3[2] = 0.2 * np.exp(-(X**2 + Y**2))
            p0 = np.stack([psi0, 0.6 * psi0]) / math.sqrt(1.36)
        op = _cpu(S.DrivenHamiltonian(S.Hamiltonian(g, W=W, b=b3), V_terms=[(bump, S.pulse(t1, t2 - t1, 1.0))]), dt,
                  track_absorbed=True)
        a = op.step(p0.copy(), 40)
        assert op.recomputed["split"] == 2
        H0, H1 = S.Hamiltonian(g, W=W, b=b3), S.Hamiltonian(g, V=bump, W=W, b=b3)
        b, acc = p0.copy(), 0.0
        for H, h, n in ((H0, dt, 10), (H0, t1 - 10 * dt, 1), (H1, 11 * dt - t1, 1), (H1, dt, 14),
                        (H1, t2 - 25 * dt, 1), (H0, 26 * dt - t2, 1), (H0, dt, 14)):
            o = _cpu(H, h, track_absorbed=True)
            b = o.step(b, n)
            acc = acc + o.acc
        assert np.array_equal(a, b), spinor
        assert np.max(np.abs(op.acc - acc)) < 1e-12 * np.max(acc) and np.max(acc) > 1e-10, spinor


def test_a_saved_state_is_checked_against_the_frame_and_a_run_can_branch():
    """``state``/``set_state`` (review R-E1, E1-8): a state continues bit for bit; one of another grid, dt, kind of wave
    or absorbed record is refused (``quantum.state_mismatch``). The schedule is not part of the check: a switched run
    branched from the no-flux run's state before its switch equals the switched run made in one go (R01's world
    branches its family so). ``rebuild(drive=...)`` refuses a static Hamiltonian and a drive on another grid with
    their own messages (E1-9)."""
    g, V, A1, psi0, _ = _post(96, -5.0)
    W = S.absorbing_layer(g, 1, "high", 3.0, 20.0)
    dt = 0.05 / E0

    def drive(p, grid=g):
        return S.DrivenHamiltonian(S.Hamiltonian(grid, V=V if grid is g else None, W=W if grid is g else None),
                                   A_terms=[(A1, p)])
    sw = S.switch(23.4 * dt, 0.0, 0.5)
    whole = _cpu(drive(sw), dt, track_absorbed=True)
    ref = whole.step(psi0.copy(), 50)
    base = _cpu(drive(S.constant(0.0)), dt, track_absorbed=True)
    mid = base.step(psi0.copy(), 20)
    branch = _cpu(drive(sw), dt, track_absorbed=True)
    branch.set_state(base.state())
    out = branch.step(mid, 30)
    assert np.array_equal(out, ref) and np.array_equal(branch.acc, whole.acc) and branch.t == whole.t
    st = base.state()
    for other, keys in ((_cpu(drive(sw), 2 * dt, track_absorbed=True), ["dt"]),
                        (_cpu(drive(sw), dt), ["track"]),
                        (_cpu(drive(sw, S.Grid((96, 96), 0.25)), dt, track_absorbed=True), ["d"]),
                        (_cpu(S.Hamiltonian(g, W=W, b=np.zeros((3,) + g.shape)), dt, track_absorbed=True),
                         ["spinor"])):
        with pytest.raises(ValueError) as e:
            other.set_state(st)
        assert code_of(e.value) == "quantum.state_mismatch" and e.value.data["keys"] == keys
    with pytest.raises(ValueError, match="takes a DrivenHamiltonian"):
        branch.rebuild(drive=S.Hamiltonian(g, V=V))
    with pytest.raises(ValueError, match="another grid"):
        branch.rebuild(drive=drive(sw, S.Grid((96, 96), 0.25)))
    branch.rebuild(drive=drive(S.constant(0.25), S.Grid((96, 96), 0.2)))  # an equal grid, another object: accepted


def test_short_ramps_converge_to_the_switch():
    """The instantaneous switch is the exact limit of a ramp: duration 0 gives it bit for bit, and a ramp of duration
    tau inside a step (split at both its ends) departs from it by O(tau) (measured ratios 4.00 per quarter of tau)."""
    g, V, A1, psi0, _ = _post(128, -6.0)
    dt = 0.05 / E0
    ts = 40.37 * dt

    def run(p):
        return _cpu(S.DrivenHamiltonian(S.Hamiltonian(g, V=V), A_terms=[(A1, p)]), dt).step(psi0.copy(), 60)
    sw = run(S.switch(ts, 0.0, 0.5))
    assert np.array_equal(run(S.ramp(ts, 0.0, 0.0, 0.5)), sw)
    d = [_dist(g, run(S.ramp(ts, tau, 0.0, 0.5)), sw) for tau in (0.4 * dt, 0.1 * dt, 0.025 * dt)]
    assert all(3.6 < a / b < 4.4 for a, b in zip(d, d[1:])), d


# --- convergence, the second route, closed forms ----------------------------------------------------------------------
def test_a_ramped_flux_and_a_pulsed_potential_converge_at_second_order():
    """r01's tube in a post with the flux ramped from 0 to half a quantum during the passage and a sin^2 pulse of a
    potential beside it: successive differences fall by 4 per halving of dt (measured 4.00, 4.01; the prototype's
    r01_verify gave 4.02, 4.00, 4.01)."""
    g, V, A1, psi0, bump = _post()
    D = S.DrivenHamiltonian(S.Hamiltonian(g, V=V), A_terms=[(A1, S.ramp(0.9, 0.6, 0.0, 0.5))],
                            V_terms=[(E0 * bump, S.pulse(0.8, 0.8, 1.0, "sin2"))])
    res = [_run(D, psi0, 1.8, e)[0] for e in (0.08, 0.04, 0.02, 0.01)]
    d = [_dist(g, a, b) for a, b in zip(res, res[1:])]          # measured 4.17e-4, 1.04e-4, 2.60e-5
    assert all(3.6 < a / b < 4.4 for a, b in zip(d, d[1:])), d
    assert abs(g.norm(res[-1]) - 1) < 1e-11


def test_the_split_operator_agrees_with_the_chebyshev_midpoint_route_at_second_order():
    """The second route: the exponential midpoint rule, each factor exp(-i H(t_mid) tau) by the Chebyshev expansion of
    (p - qA)^2/2m + V by spectral derivatives (no gauge phases), Richardson-extrapolated from sub-steps 0.02 and 0.01
    (their difference 4.3e-4). A tube of radius 0.5 (2.5 grid steps: the two operators' A agree to 7.5e-7, STATUS V57
    (b)) ramped from 0 to half a quantum while the packet passes through its field, and a sin^2 pulse of a potential,
    the wave off the window's faces (5e-12 of it beyond |14| at the end). The split operator converges to it at
    second order (measured 2.48e-4, 6.18e-5, 1.54e-5: ratios 4.02, 4.01)."""
    g = S.Grid((160, 160), 0.2)
    X, Y = g.mesh()
    A1 = S.flux_tube(2 * math.pi, (0.0, 0.0), 0.5)
    bump = np.broadcast_to(E0 * np.exp(-((X + 1.0) ** 2 + (Y - 0.5) ** 2)), g.shape)
    psi0 = g.gaussian((0.0, -5.0), (0.0, K0), (1.0, 1.0))
    D = S.DrivenHamiltonian(S.Hamiltonian(g), A_terms=[(A1, S.ramp(0.5, 0.6, 0.0, 0.5))],
                            V_terms=[(bump, S.pulse(0.4, 0.8, 1.0, "sin2"))])
    T = 1.6
    c1 = S.chebyshev_midpoint(D, psi0, 0.0, T, 0.02, tol=1e-12)
    c2 = S.chebyshev_midpoint(D, psi0, 0.0, T, 0.01, tol=1e-12)
    ref = (4 * c2 - c1) / 3
    Xf, Yf = g.mesh(sparse=False)
    assert g.norm(np.where((np.abs(Xf) > 14) | (np.abs(Yf) > 14), ref, 0)) < 1e-10  # off the faces
    e = [_dist(g, _run(D, psi0, T, x)[0], ref) for x in (0.16, 0.08, 0.04)]
    assert all(3.6 < a / b < 4.4 for a, b in zip(e, e[1:])) and e[-1] < 3e-5, e
    # a static Hamiltonian: one expansion
    H = D.at(0.0)
    assert np.array_equal(S.chebyshev_midpoint(H, psi0, 0.0, 0.1, 0.01), S.chebyshev(H, psi0, 0.1))


def test_a_uniform_vector_potential_moves_a_free_packet_as_a_whole():
    """A spatially uniform A(t) = a(t) e_x (a uniform electric field E = -a'(t)): psi(x, t) = phase x
    psi_free(x + (q/m) int_0^t a dt', t) exactly. A linear ramp's integral is exact at the steps' midpoints (the step
    with the ramp's ends split there), so the density equals the shifted free packet to round-off (measured 2.3e-13 of
    the peak); a uniform V(t) (an amount u(t) of the constant 1) changes only the phase, by -int u dt (3e-15)."""
    g = S.Grid((192, 192), 0.15)  # +-14.4: in +-9.6 the packet's periodic images alone differ by 2e-7 (measured)
    c, k, sg = (-3.0, 0.5), (4.0, -1.0), (0.9, 1.1)
    psi0 = g.gaussian(c, k, sg)
    one = np.ones(g.shape)
    Ux = S.VectorPotential(lambda i, *Z: np.full(np.broadcast(*Z).shape, 1.0 if i == 0 else 0.0))
    a1, t0, tau, T = 2.0, 0.21, 0.5, 1.0                         # the ramp's ends inside steps (dt = 1/395)
    D = S.DrivenHamiltonian(S.Hamiltonian(g), A_terms=[(Ux, S.ramp(t0, tau, 0.0, a1))],
                            V_terms=[(one, S.ramp(0.0, 0.4, 0.0, 3.0))])  # its ends on step boundaries
    out, op = _run(D, psi0, T, 0.05)
    assert op.recomputed["split"] == 2
    I = a1 * (0.5 * tau + (T - t0 - tau))                         # int_0^T a dt
    ref = g.free_gaussian(T, (c[0] - I, c[1]), k, sg)
    dens = np.abs(out) ** 2
    assert np.max(np.abs(dens - np.abs(ref) ** 2)) < 1e-10 * np.max(dens)
    # the potential's part: a phase only (same run without it)
    D0 = S.DrivenHamiltonian(S.Hamiltonian(g), A_terms=[(Ux, S.ramp(t0, tau, 0.0, a1))])
    out0, _ = _run(D0, psi0, T, 0.05)
    phase = -3.0 * (0.5 * 0.4 + (T - 0.4))                         # -int u dt
    assert np.max(np.abs(out - out0 * np.exp(1j * phase))) < 1e-12


def test_a_time_dependent_gauge_term_changes_nothing_but_the_phase():
    """Gauge invariance (RB1 C1): A' = A + g(t) grad(Lambda), V' = V - q g'(t) Lambda (Lambda a Gaussian bump of 4 rad
    on the packet's path, g = sin 2t), with the ramped flux in the post: psi' exp(-i q g(T) Lambda) equals psi to the
    scheme's own error, which falls as dt^2 (measured 1.84e-5, 4.61e-6, 1.15e-6; r01_verify's 1.9e-5 ... 1.2e-6)."""
    g, V, A1, psi0, _ = _post()
    X, Y = g.mesh()
    amp, ell, zc = 4.0, 4.0, -1.0
    Lam = np.broadcast_to(amp * np.exp(-(X**2 + (Y - zc) ** 2) / ell**2), g.shape)

    def grad_lam(i, X, Z):
        L = amp * np.exp(-(X**2 + (Z - zc) ** 2) / ell**2)
        return L * (-2 * X / ell**2) if i == 0 else L * (-2 * (Z - zc) / ell**2)
    ramp = S.ramp(0.9, 0.6, 0.0, 0.5)
    base = S.Hamiltonian(g, V=V)
    D = S.DrivenHamiltonian(base, A_terms=[(A1, ramp)])
    Dg = S.DrivenHamiltonian(base, A_terms=[(A1, ramp), (S.VectorPotential(grad_lam), S.sinusoid(1.0, 2.0))],
                             V_terms=[(Lam, S.sinusoid(-2.0, 2.0, 0.5 * math.pi))])  # -q g'(t) Lambda, q = 1
    T = 1.8
    d = []
    for e in (0.1, 0.05, 0.025):
        a, _ = _run(D, psi0, T, e)
        b, _ = _run(Dg, psi0, T, e)
        d.append(_dist(g, b * np.exp(-1j * math.sin(2 * T) * Lam), a))
    assert all(3.6 < x / y < 4.4 for x, y in zip(d, d[1:])) and d[-1] < 3e-6, d
    assert _dist(g, b, a) > 0.3  # the gauge term itself is not small


def test_norm_plus_absorbed_is_one_with_a_drive():
    g, V, A1, psi0, bump = _post(128, -6.0)
    W = S.absorbing_layer(g, 1, "high", 4.0, 2 * E0) + S.absorbing_layer(g, 1, "low", 4.0, 2 * E0)
    D = S.DrivenHamiltonian(S.Hamiltonian(g, V=V, W=W), A_terms=[(A1, S.sinusoid(0.5, 6.0, 0.0, 0.25, t_on=0.3))],
                            V_terms=[(E0 * bump, S.pulse(0.37, 0.5, 1.0))])
    out, op = _run(D, psi0, 3.0, 0.05, track_absorbed=True)
    assert op.recomputed["split"] >= 2 and op.absorbed().sum() > 0.5
    assert abs(op.norm(out) + op.absorbed().sum() - 1) < 1e-12


# --- C2: the current with A of its own time ---------------------------------------------------------------------------
def test_the_current_with_A_of_its_time_carries_the_probability_through_a_line():
    """A tube at (-3.5, 0) whose flux rises from 0 to one quantum while a packet crosses the line z = 2 beside it (A_z
    there ~0.2 of the packet's k0); absorbing layers on every face (10 wavelengths behind the line), run until the window
    is empty (norm < 1e-7, at t = 5.7). The current j = Re(psi^dag (p - qA(t)) psi)/m through the line
    (``SplitOperator.flux`` at each step's time; order 32 in z; the trapezoid rule in time) equals the probability
    absorbed behind it to 3.6e-8 (8.7e-7 was absorbed before the line, never having crossed it), while the canonical
    current (no A) misses it by 2.1e-2 and the current with the final, static A by 1.4e-2."""
    g = S.Grid((160, 160), 0.2)
    W = S.absorbing_layer(g, 1, "high", 10.0, 2 * E0) + S.absorbing_layer(g, 1, "low", 3.0, 2 * E0) + \
        S.absorbing_layer(g, 0, "low", 3.0, 2 * E0) + S.absorbing_layer(g, 0, "high", 3.0, 2 * E0)
    A1 = S.flux_tube(2 * math.pi, (-3.5, 0.0), 0.5)
    prof = S.ramp(0.6, 0.6, 0.0, 1.0)
    op = _cpu(S.DrivenHamiltonian(S.Hamiltonian(g, W=W), A_terms=[(A1, prof)]), 0.02 / E0, track_absorbed=True)
    iL = int(np.argmin(np.abs(g.axes[1] - 2.0)))
    Az = A1.arrays(g)[1][:, iL]
    psi = op.put(g.gaussian((0.0, -4.0), (0.0, K0), (1.0, 1.0)))
    J = op.flux(psi, 1, iL, 32)
    rho = np.abs(psi[:, iL]) ** 2
    tot = np.zeros(3)
    prev = np.array([J.sum(), (J + prof(0.0) * Az * rho).sum(), (J + (prof(0.0) - 1.0) * Az * rho).sum()])
    while op.norm(psi) > 1e-7 and op.t < 6.0:
        psi = op.step(psi, 1)
        J = op.flux(psi, 1, iL, 32)
        rho = np.abs(psi[:, iL]) ** 2
        now = np.array([J.sum(), (J + prof(op.t) * Az * rho).sum(), (J + (prof(op.t) - 1.0) * Az * rho).sum()])
        tot += 0.5 * (prev + now) * op.dt * g.d[0]
        prev = now
    beyond = op.absorbed()[:, iL + 1:].sum()
    assert op.norm(psi) < 1e-7 and beyond > 0.9999
    assert abs(tot[0] - beyond) < 1e-6, tot - beyond
    assert abs(tot[1] - beyond) > 1e-2 and abs(tot[2] - beyond) > 1e-2, tot - beyond


def test_a_static_drive_gives_todays_current_and_a_drive_needs_its_time():
    g, V, A1, psi0, _ = _post(128, -6.0)
    H = S.Hamiltonian(g, V=V, A=A1)
    D = S.DrivenHamiltonian(S.Hamiltonian(g, V=V), A_terms=[(A1, S.constant(1.0))])
    psi = psi0 * np.exp(1j * A1.gauge(g, (0.0, -6.0)))
    assert np.array_equal(g.current(psi, H), g.current(psi, D, t=0.7))
    assert np.array_equal(g.flux(psi, 1, 70, H), g.flux(psi, 1, 70, D, t=0.7))
    assert np.array_equal(S.plane_flux(g, psi, 0, 60, H, 16), S.plane_flux(g, psi, 0, 60, D, 16, t=3.0))
    assert g.energy(psi, H) == g.energy(psi, D, t=0.0)
    with pytest.raises(ValueError):
        g.current(psi, D)
    # with the flux switched on at t = 1: the current at t = 0.5 has no A, at t = 1 the whole tube's (right-continuous)
    Ds = S.DrivenHamiltonian(S.Hamiltonian(g, V=V), A_terms=[(A1, S.switch(1.0))])
    assert np.array_equal(g.current(psi, Ds, t=0.5), g.current(psi))
    assert np.array_equal(g.current(psi, Ds, t=1.0), g.current(psi, H))
