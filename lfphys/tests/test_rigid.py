# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""``core.mechanics.rigid`` (AB4 E-RIG, design ``explore_AB4_2026-12-19_design.md`` §4.1, §4.3): every function against
a closed form or a second method, with tolerances well above round-off and below what a changed sign, a factor 2 or a
unit would give.

Pivot: the friction circle of a line contact against the contact's geometry, of a run-in bearing against the
quadrature of its cosine pressure. Lever: the band of an arm against x* ± τ_f/(W₂ cos θ), a pull's band by its
residuals, an off-centre bar's balance; the swing of a stable lever against 4K(m)/ω₀, the turning angles under a
threshold torque against the energy equation, the ledger. Pulleys: the fixed pulley's tension ratio with vertical and
horizontal ropes against the closed forms (linear and quadratic), the movable pulley's pull, the block and tackle's
energy ledger against its force balance, the design's (L) numbers; the Atwood machine against its linear system.
Incline: the steady pulls by the force balance, the design's efficiencies; a release against ½at²; the stick–slip
cycle's period, forces and mean against the closed form; the ledger; a slack thread.

After review R-RIG (2026-12-23): the fitted pin's π/2 by quadrature (S-3); an unstable lever turning over without stops
and an end stop's impact against the energy equation (S-1); the default start on planes where the block slides by
itself, swept (E-1); a slanted movable pulley against a simultaneous solve of its balance with the general sheave
(S-8a); a drag at an angle above the board against its closed form and its ledger, and a pull that lifts the block
(S-8b); the steady pulls' guards (N-6); one assertion for each of the review's surviving mutants (S-7)."""

import itertools
import math

import numpy as np
import pytest
from scipy import integrate, optimize, special

from lfphys.codes import code_of
from lfphys.core.mechanics import rigid as R

G = 9.81


# ------------------------------------------------------------------------------------------------------------------
# the pivot
def test_friction_circle_line_contact_against_the_contact_geometry():
    """A pin of radius r loaded by W touches its hole where the reaction makes the friction angle with the normal:
    the contact sits at the angle phi from the bottom and the reaction's moment about the centre is W r sin(phi)."""
    for mu in (0.1, 0.2, 0.5):
        r, W = 0.002, 3.0
        phi = math.atan(mu)
        contact = r * np.array([math.sin(phi), -math.cos(phi)])   # the contact point
        F = np.array([0.0, W])                                   # the vertical reaction through it
        moment = abs(contact[0] * F[1] - contact[1] * F[0])
        p = R.Pivot(r, R.Friction(mu, 0.5 * mu))
        assert p.limit(W, False) == pytest.approx(moment, rel=1e-13)
        assert p.limit(W, True) == pytest.approx(W * r * math.sin(math.atan(0.5 * mu)), rel=1e-13)
        assert p.limit(-W, False) == p.limit(W, False)
    assert R.Pivot(0.002, R.Friction(0.2), threshold=1e-3).limit(2.0, False) == pytest.approx(
        1e-3 + 2.0 * 0.002 * 0.2 / math.sqrt(1.04), rel=1e-14)


def test_friction_circle_worn_bearing_by_quadrature():
    """A run-in bearing: pressure p0 cos(theta) over the lower half circle; the moment of the friction mu p over the
    magnitude of the whole reaction (normal and friction), both integrated numerically."""
    for mu in (0.15, 0.3, 0.6):
        r = 0.003
        th = np.linspace(-math.pi / 2, math.pi / 2, 20001)
        p = np.cos(th)
        n = np.stack([np.sin(th), -np.cos(th)])          # outward normal at the contact, the lower half
        t = np.stack([np.cos(th), np.sin(th)])           # tangent
        Fx = integrate.simpson(p * (-n[0]) + mu * p * t[0], x=th)
        Fy = integrate.simpson(p * (-n[1]) + mu * p * t[1], x=th)
        M = integrate.simpson(mu * p * r, x=th)
        rho = M / math.hypot(Fx, Fy)
        assert R.Pivot(r, R.Friction(mu), contact="worn").rho(False) == pytest.approx(rho, rel=1e-9)
        assert R.Pivot(r, R.Friction(mu), contact="worn").rho(False) > R.Pivot(r, R.Friction(mu)).rho(False)


# ------------------------------------------------------------------------------------------------------------------
# the lever
def _lever(W1=1.0, W2=1.0, x1=-0.1, mu=0.2, r=0.002, tau0=0.0, bar_mass=0.05, com=(0.0, 0.0)):
    x2 = -x1 * W1 / W2
    return R.Lever(R.Bar(bar_mass, 0.5, com), R.Pivot(r, R.Friction(mu, 0.5 * mu), threshold=tau0),
                   [R.Weight(x1, W1 / G), R.Weight(x2, W2 / G)], g=G)


@pytest.mark.parametrize("W1,W2,tau0,theta", [(1.0, 1.0, 0.0, 0.0), (2.0, 1.0, 0.0, 0.0), (1.0, 0.5, 2e-3, 0.0),
                                              (1.0, 1.0, 0.0, 0.3)])
def test_lever_band_of_an_arm_closed_form(W1, W2, tau0, theta):
    lev = _lever(W1, W2, tau0=tau0)
    Wtot = W1 + W2 + 0.05 * G
    rho = 0.002 * 0.2 / math.sqrt(1.04)
    b = lev.band(1, theta=theta)
    half = (tau0 + rho * Wtot) / (W2 * math.cos(theta))
    assert b["balance"] == pytest.approx(0.1 * W1 / W2, rel=1e-12)
    assert b["hi"] - b["balance"] == pytest.approx(half, rel=1e-9)
    assert b["balance"] - b["lo"] == pytest.approx(half, rel=1e-9)
    # inside the band it holds, just outside it turns
    assert lev.with_load(1, x=b["hi"] - 1e-6).at_rest(theta)["holds"]
    assert not lev.with_load(1, x=b["hi"] + 1e-6).at_rest(theta)["holds"]


def test_design_L_lever_band_reproduced_and_corrected():
    """§4.3 (L): «±1.00 mm» and «±1.40 mm» used mu r N; the pin's friction circle r mu / sqrt(1 + mu^2) gives
    0.981 and 1.373 mm (−1.9 %)."""
    for W1, W2, design in ((1.0, 1.0, 1.00e-3), (2.0, 1.0, 1.40e-3)):
        lev = R.Lever(R.Bar(0.5 / G, 0.5), R.Pivot(0.002, R.Friction(0.2)),
                      [R.Weight(-0.1, W1 / G), R.Weight(0.1 * W1 / W2, W2 / G)], g=G)
        b = lev.band(1)
        half = 0.5 * (b["hi"] - b["lo"])
        assert half == pytest.approx(design / math.sqrt(1.04), rel=1e-9)
        assert half / design - 1 == pytest.approx(-0.01942, abs=1e-5)


def test_lever_off_centre_bar_and_pull_at_an_angle():
    """A bar whose centre of mass is 5 cm to the right: the balancing arm of the left load; a dynamometer pulling at
    30° from the vertical on the right: its frictionless force W x1 / (x cos 30°) and its band's residuals."""
    m_b = 0.1
    lev = R.Lever(R.Bar(m_b, 0.6, (0.05, 0.0)), R.Pivot(), [R.Weight(-0.1, 0.2), R.Weight(0.2, 0.1)], g=G)
    b = lev.band(0)
    assert b["balance"] == pytest.approx(-(0.1 * 0.2 + m_b * 0.05) / 0.2, rel=1e-12)
    assert b["lo"] == pytest.approx(b["balance"], abs=1e-12) and b["hi"] == pytest.approx(b["balance"], abs=1e-12)
    piv = R.Pivot(0.002, R.Friction(0.3))
    lev = R.Lever(R.Bar(0.05, 0.6), piv, [R.Weight(-0.15, 0.2), R.Pull(-0.1, 1.0, direction=30.0)], g=G)
    b = lev.band(1, "force")
    F0 = 0.2 * G * 0.15 / (0.1 * math.cos(math.radians(30.0)))
    assert b["balance"] == pytest.approx(F0, rel=1e-12)
    for F in (b["lo"], b["hi"]):
        lv = lev.with_load(1, force=F)
        assert abs(lv.torque(0.0)) == pytest.approx(piv.limit(np.hypot(*lv.reaction(0.0)), False), rel=1e-9)
    assert b["lo"] < F0 < b["hi"]
    # the reaction balances the forces at rest
    lv = lev.with_load(1, force=F0)
    assert np.allclose(lv.reaction(0.0) + lv.external(), 0.0, atol=1e-15)


def test_lever_reaction_and_a_pull_off_the_axis():
    """The pivot's reaction R = M a_cm - F_ext with a_cm = alpha z x r_c - omega^2 r_c (here by hand); a horizontal pull
    on a point 5 cm below the pivot: its moment -y F = 0.05 F balances a weight m g 0.1 at F = 2 m g."""
    M = 0.3
    lev = R.Lever(R.Bar(M, 0.5, (0.1, 0.0)), R.Pivot(), [], g=G)
    assert lev.reaction(0.0, 2.0, 0.0) == pytest.approx([-M * 0.4, M * G], rel=1e-15)
    assert lev.reaction(0.0, 0.0, 3.0) == pytest.approx([0.0, M * 0.3 + M * G], rel=1e-15)
    th = 0.4
    rc = 0.1 * np.array([math.cos(th), math.sin(th)])
    a_cm = 1.5 * np.array([-rc[1], rc[0]]) - 4.0 * rc
    assert lev.reaction(th, 2.0, 1.5) == pytest.approx(M * a_cm + [0.0, M * G], rel=1e-14)
    lev = R.Lever(R.Bar(0.0, 0.5), R.Pivot(), [R.Weight(0.1, 0.05), R.Pull(0.0, 1.0, direction=90.0, y=-0.05)], g=G)
    assert lev.band(1, "force")["balance"] == pytest.approx(2 * 0.05 * G, rel=1e-12)
    assert lev.torque(0.3) == pytest.approx(-0.05 * G * 0.1 * math.cos(0.3) + 0.05 * math.cos(0.3) * 1.0,
                                            rel=1e-14)


def test_lever_swing_against_the_elliptic_period():
    """A frictionless bar with its centre 2 cm below the pivot: a physical pendulum, T = 4 K(m) / omega_0."""
    bar = R.Bar(0.3, 0.8, (0.0, -0.02))
    lev = R.Lever(bar, R.Pivot(), [R.Weight(0.2, 0.05, -0.01)], g=G)
    M = 0.35
    # the centre of mass of bar and weight in the bar's frame
    c = np.array([0.05 * 0.2, 0.3 * -0.02 + 0.05 * -0.01]) / M
    d = float(np.hypot(*c))
    beta = math.atan2(c[0], -c[1])               # the rest angle: the centre straight below the pivot
    I = 0.3 * 0.8 ** 2 / 12 + 0.3 * 0.02 ** 2 + 0.05 * (0.2 ** 2 + 0.01 ** 2)
    assert lev.inertia == pytest.approx(I, rel=1e-14)
    th_rest = -beta
    assert lev.torque(th_rest) == pytest.approx(0.0, abs=1e-15)
    amp = 0.4
    run = lev.release(th_rest + amp, 12.0)
    turns = [t for k, t, _ in run.events if k == "turn"]
    w0 = math.sqrt(M * G * d / I)
    T = 4.0 * special.ellipk(math.sin(amp / 2) ** 2) / w0
    assert np.diff(turns[::2])[:3] == pytest.approx([T] * 3, rel=1e-8)
    assert turns[0] == pytest.approx(T / 2, rel=1e-8)
    assert abs(run.ledger(10.0)["balance"]) < 1e-10 * M * G * d


def test_lever_turning_angles_under_a_threshold_torque():
    """A threshold torque tau_0 alone: each half swing from rest at theta_a to rest at theta_b obeys V(theta_a) -
    V(theta_b) = tau_0 |theta_a - theta_b| (solved here by Brent's method); it ends at rest inside the static band."""
    M, d, tau0 = 0.2, 0.01, 2e-3
    lev = R.Lever(R.Bar(M, 1.0, (0.0, -d)), R.Pivot(threshold=tau0), [], g=G)

    def V(th):
        return -M * G * d * math.cos(th)
    run = lev.release(0.6, 60.0)
    stops = [0.6] + [th for k, _, th in run.events if k in ("turn", "rest")]
    for a, b in zip(stops[:-1], stops[1:]):
        if a == b:
            continue
        lo, hi = (-a, a - 1e-9) if a > 0 else (a + 1e-9, -a)
        expect = optimize.brentq(lambda x: V(a) - V(x) - tau0 * abs(a - x), lo, hi, xtol=1e-15)
        assert b == pytest.approx(expect, abs=1e-9)
    assert run.rest is not None and abs(M * G * d * math.sin(run.rest)) <= tau0
    assert len([1 for k, _, _ in run.events if k == "turn"]) >= 2
    assert abs(run.ledger(60.0)["balance"]) < 1e-9 * M * G * d


@pytest.mark.parametrize("L,th0,mu,tau0", [(1.0, 0.6, 0.0, 1e-4), (0.5, 0.05, 0.05, 1e-4), (0.5, 0.6, 0.05, 1e-4),
                                           (1.0, 2.0, 0.0, 1e-4)])
def test_the_lever_ledger_holds_over_many_turns(L, th0, mu, tau0):
    """The release's energy ledger over a minute of swings, at the set-ups where |omega| in the heat's rate (a kink at
    every turn, inside the solver's last step) left 4e-9 to 7.9e-7 of the starting potential energy."""
    M, d = 0.2, 0.01
    lev = R.Lever(R.Bar(M, L, (0.0, -d)), R.Pivot(0.002, R.Friction(mu), threshold=tau0), [], g=G)
    run = lev.release(th0, 60.0)
    assert abs(run.ledger(60.0)["balance"]) < 1e-9 * M * G * d * (1.0 - math.cos(th0))


def test_lever_with_pin_friction_ledger_and_neutral_rest():
    """A balanced (neutral) bar given a push stops where its pin's friction has taken its kinetic energy: the heat
    equals 1/2 I w0^2; the pin's reaction includes the centripetal and tangential accelerations."""
    lev = R.Lever(R.Bar(0.3, 1.0), R.Pivot(0.005, R.Friction(0.3, 0.25)), [R.Weight(-0.2, 0.1),
                                                                          R.Weight(0.2, 0.1)], g=G)
    run = lev.release(0.0, 20.0, omega0=0.5, stops=(-1.0, 1.0))
    assert run.rest is not None
    led = run.ledger(20.0)
    assert led["heat"] == pytest.approx(0.5 * lev.inertia * 0.25, rel=1e-9)
    # with the pin's friction alone, at w ~ 0 the reaction is the weight: the decay rate there
    rho = 0.005 * 0.25 / math.sqrt(1 + 0.0625)
    a, _ = lev._alpha(0.3, 1e-12, 1.0)
    assert a == pytest.approx(-rho * 0.5 * G / lev.inertia, rel=1e-6)


# ------------------------------------------------------------------------------------------------------------------
# pulleys
def test_fixed_pulley_vertical_ropes_closed_form():
    """(T_out - T_in) R = tau_0 + rho (T_in + T_out + m g): T_out = (T_in (R + rho) + tau_0 + rho m g) / (R - rho);
    lowering: T_out = (T_in (R - rho) - tau_0 - rho m g) / (R + rho)."""
    Rr, m, tau0 = 0.025, 0.03, 1e-4
    sh = R.Sheave(Rr, m, R.Pivot(0.002, R.Friction(0.4, 0.3), threshold=tau0))
    tk = R.Tackle(fixed=[sh], g=G)
    for moving, mu in ((True, 0.3), (False, 0.4)):
        rho = 0.002 * mu / math.sqrt(1 + mu * mu)
        W = 0.3 * G
        up = (W * (Rr + rho) + tau0 + rho * m * G) / (Rr - rho)
        dn = (W * (Rr - rho) - tau0 - rho * m * G) / (Rr + rho)
        assert tk.pull(0.3, moving=moving)["F"] == pytest.approx(up, rel=1e-13)
        assert tk.pull(0.3, sense=-1, moving=moving)["F"] == pytest.approx(dn, rel=1e-13)
    b = tk.band(0.3)
    assert b["lower"] < b["lowering"] < 0.3 * G < b["lifting"] < b["upper"]


def test_fixed_pulley_horizontal_pull_quadratic():
    """The rope turned through 90°: |A| = sqrt(T_out^2 + (T_in + m g)^2); the squared moment balance is a quadratic
    in T_out."""
    Rr, m, tau0 = 0.05, 0.04, 2e-4
    rho = 0.002 * 0.3 / math.sqrt(1.09)
    sh = R.Sheave(Rr, m, R.Pivot(0.002, R.Friction(0.3), threshold=tau0))
    tk = R.Tackle(fixed=[sh], pull_angle=90.0, g=G)
    Tin = 0.2 * G
    c, b = Rr * Tin + tau0, Tin + m * G
    A, B, C = Rr ** 2 - rho ** 2, -2 * Rr * c, c * c - rho ** 2 * b * b
    T = (-B + math.sqrt(B * B - 4 * A * C)) / (2 * A)
    assert tk.pull(0.2)["F"] == pytest.approx(T, rel=1e-13)
    assert tk.pull(0.2)["bearing"][0] == pytest.approx(math.hypot(T, b), rel=1e-13)


def test_movable_pulley_closed_form_and_design_L():
    """Movable pulley (dead end above, pull up): T0 + T1 = (m_L + m_p) g, T1 - T0 = (tau_0 + rho m_L g) / R (the axle
    carries the load only). Design (L): 100 g on a 50 g pulley 0.7358 N, 66.7 %; 500 g on 20 g 96.2 %."""
    for load, mp, F, eta in ((0.1, 0.05, 0.7358, 0.667), (0.1, 0.02, 0.5886, 0.833), (0.5, 0.02, 2.5506, 0.962),
                             (0.2, 0.05, 1.2263, 0.800)):
        p = R.Tackle(moving=[R.Sheave(0.025, mp)], g=G).pull(load)
        assert round(p["F"], 4) == F and round(p["efficiency"], 3) == eta
        assert p["ideal"] == pytest.approx(load * G / 2, rel=1e-15)
    Rr, rho_piv = 0.025, R.Pivot(0.002, R.Friction(0.2), threshold=3e-5)
    tk = R.Tackle(moving=[R.Sheave(Rr, 0.05, rho_piv)], block_mass=0.01, g=G)
    p = tk.pull(0.1)
    Wt = (0.1 + 0.05 + 0.01) * G
    diff = (3e-5 + rho_piv.rho(True) * (0.1 + 0.01) * G) / Rr
    assert p["F"] == pytest.approx((Wt + diff) / 2, rel=1e-13)
    assert p["tensions"][0] == pytest.approx((Wt - diff) / 2, rel=1e-13)


@pytest.mark.parametrize("n", [1, 2, 3])
def test_block_and_tackle_energy_ledger_matches_the_force_balance(n):
    """n + n sheaves: the hand's work n2 F h equals the useful work, the block's potential energy and the heat of
    every axle with its rope travel (j + 1) h: a second method for the chain of tensions."""
    sh = lambda Rr: R.Sheave(Rr, 0.02, R.Pivot(0.002, R.Friction(0.35, 0.3), threshold=5e-5))  # noqa: E731
    tk = R.Tackle(moving=[sh(0.02 + 0.005 * i) for i in range(n)], fixed=[sh(0.03 + 0.005 * i) for i in range(n)],
                  block_mass=0.015, pull_angle=20.0, g=G)
    led = tk.lift_ledger(0.4, 0.1)
    assert abs(led["balance"]) < 1e-12 * led["hand"]
    p = tk.pull(0.4)
    assert p["n"] == 2 * n and p["ideal"] == pytest.approx(0.4 * G / (2 * n), rel=1e-15)
    assert sum(p["tensions"][:2 * n]) == pytest.approx((0.4 + 0.015 + 0.02 * n) * G, rel=1e-13)
    # frictionless, massless: the ideal pull exactly
    tk0 = R.Tackle(moving=[R.Sheave(0.02)] * n, fixed=[R.Sheave(0.03)] * n, g=G)
    assert tk0.pull(0.4)["F"] == pytest.approx(0.4 * G / (2 * n), rel=1e-14)
    assert tk0.lift_ledger(0.4, 0.1)["efficiency"] == pytest.approx(1.0, rel=1e-14)


def test_tackle_refusals():
    with pytest.raises(ValueError) as e:
        R.Tackle(moving=[R.Sheave(0.025)], fixed=[R.Sheave(0.025)], max_load=5.0, g=G).pull(0.6)
    assert code_of(e.value) == "rigid.max_load"
    tk = R.Tackle(fixed=[R.Sheave(0.025, 0.01, R.Pivot(threshold=0.01))], g=G)
    with pytest.raises(ValueError) as e:
        tk.pull(0.01, sense=-1)
    assert code_of(e.value) == "rigid.slack"
    assert tk.band(0.01)["lower"] == 0.0
    with pytest.raises(ValueError) as e:
        R.Tackle(moving=[R.Sheave(0.025)], fixed=[R.Sheave(0.025)] * 3)
    assert code_of(e.value) == "rigid.bad_input"
    with pytest.raises(ValueError):
        R.Sheave(0.001, 0.0, R.Pivot(0.002, R.Friction(1.0)))


def test_atwood_against_its_linear_system():
    """m1 a = m1 g - T1, m2 a = T2 - m2 g, (T1 - T2) R - (tau_0 + rho (T1 + T2 + m_p g)) = I a / R, solved by numpy;
    frictionless: a = (m1 - m2) g / (m1 + m2 + I / R^2); the fall's ledger."""
    Rr, mp, tau0 = 0.025, 0.05, 1e-4
    piv = R.Pivot(0.002, R.Friction(0.4, 0.3), threshold=tau0)
    sh = R.Sheave(Rr, mp, piv)
    I = 0.5 * mp * Rr ** 2
    m1, m2 = 0.2, 0.15
    rho = piv.rho(True)
    A = np.array([[m1, 1, 0], [m2, 0, -1], [I / Rr, -(Rr - rho), Rr + rho]])
    rhs = np.array([m1 * G, -m2 * G, -(tau0 + rho * mp * G)])
    a, T1, T2 = np.linalg.solve(A, rhs)
    mo = R.Atwood(m1, m2, sh, g=G).motion()
    assert mo["starts"] and mo["a"] == pytest.approx(a, rel=1e-12)
    assert mo["T_heavy"] == pytest.approx(T1, rel=1e-12) and mo["T_light"] == pytest.approx(T2, rel=1e-12)
    # swapped masses: the same motion of the other side
    mo2 = R.Atwood(m2, m1, sh, g=G).motion()
    assert mo2["heavy"] == "m2" and mo2["a"] == pytest.approx(a, rel=1e-12)
    # frictionless
    a0 = R.Atwood(m1, m2, R.Sheave(Rr, mp), g=G).motion()["a"]
    assert a0 == pytest.approx((m1 - m2) * G / (m1 + m2 + I / Rr ** 2), rel=1e-13)
    f = R.Atwood(m1, m2, sh, g=G).fall(0.5)
    assert f["t"] == pytest.approx(math.sqrt(1.0 / a), rel=1e-12)
    assert abs(f["balance"]) < 1e-13 * f["released"]
    # does not start: the static band holds the nearly equal masses
    assert not R.Atwood(0.1505, 0.15, sh, g=G).motion()["starts"]


# ------------------------------------------------------------------------------------------------------------------
# the incline
def test_incline_steady_pulls_by_the_force_balance_and_design_efficiencies():
    blk = R.Block(0.2, R.Friction(0.4, 0.3))
    for a in (10.0, 30.0):
        inc = R.Incline(a, G)
        for beta in (0.0, 20.0):
            p = inc.steady_pull(blk, beta)
            al, b = math.radians(a), math.radians(beta)
            W = 0.2 * G
            for key, mu, s in (("start", 0.4, 1), ("drag", 0.3, 1)):
                F = p[key]
                N = W * math.cos(al) - F * math.sin(b)
                assert F * math.cos(b) - W * math.sin(al) - s * mu * N == pytest.approx(0.0, abs=1e-14)
            assert p["efficiency"] == pytest.approx(W * math.sin(al) / (p["drag"] * math.cos(b)), rel=1e-14)
            assert p["efficiency_start"] < p["efficiency"]
        hold = inc.steady_pull(blk)["hold"]
        assert hold == (0.0 if a == 10.0 else pytest.approx(0.2 * G * (math.sin(al) - 0.4 * math.cos(al)), rel=1e-14))
    # the design's (L): sin a / (sin a + mu cos a)
    for mu, a, eta in ((0.25, 10, 0.414), (0.25, 45, 0.800), (0.35, 10, 0.335), (0.35, 45, 0.741),
                       (0.25, 20, 0.593), (0.35, 30, 0.623)):
        assert round(R.Incline(a, G).steady_pull(R.Block(0.1, R.Friction(mu)))["efficiency"], 3) == eta
    p = R.Incline(45.0, G).steady_pull(R.Block(0.1, R.Friction(0.4, 0.3)))
    assert p["hold"] == pytest.approx(0.1 * G * (math.sin(math.pi / 4) - 0.4 * math.cos(math.pi / 4)), rel=1e-14)
    assert p["lower"] == pytest.approx(0.1 * G * (math.sin(math.pi / 4) - 0.3 * math.cos(math.pi / 4)), rel=1e-14)


def test_release_on_an_incline_and_a_cart():
    """No spring: on 40° with mu 0.4/0.3 the block slides down, x = -a t^2 / 2, a = g (sin - mu_k cos); on 20° it
    stays; a cart with C_rr and its wheels' equivalent mass: a = m g (sin - C cos) / (m + m_eq)."""
    inc = R.Incline(40.0, G)
    sl = inc.drag(R.Block(0.1, R.Friction(0.4, 0.3)), 0.0, 0.0, 1.0)
    a = G * (math.sin(math.radians(40)) - 0.3 * math.cos(math.radians(40)))
    assert sl.at(0.7)[0] == pytest.approx(-0.5 * a * 0.49, rel=1e-9)
    assert sl.at(0.7)[1] == pytest.approx(-a * 0.7, rel=1e-9)
    assert abs(sl.ledger(1.0)["balance"]) < 1e-9 * 0.1 * G * 1.0
    st = R.Incline(20.0, G).drag(R.Block(0.1, R.Friction(0.4, 0.3)), 0.0, 0.0, 1.0)
    assert st.at(1.0)[0] == 0.0 and st.phases[0][2] == "stick"
    cart = R.Block(0.495, R.Friction(0.004), inertia_extra=0.005)
    sl = R.Incline(5.0, G).drag(cart, 0.0, 0.0, 2.0)
    s, c = math.sin(math.radians(5)), math.cos(math.radians(5))
    a = 0.495 * G * (s - 0.004 * c) / 0.5
    assert sl.at(2.0)[0] == pytest.approx(-0.5 * a * 4.0, rel=1e-9)


@pytest.mark.parametrize("angle,mm", [(0.0, 0.0), (20.0, 0.0), (20.0, 0.008)])
def test_stick_slip_against_the_closed_form(angle, mm):
    """A block of 0.1 kg (mu 0.4/0.3) pulled through 50 N/m at 5 cm/s: the period, the stick and slip durations, the
    force at the slip's start and end, and the mean force over whole cycles against ``stick_slip_cycle``; the moving
    parts ride with the block (their weight along the plane, not on the normal force)."""
    inc = R.Incline(angle, G)
    blk = R.Block(0.1, R.Friction(0.4, 0.3))
    sl = inc.drag(blk, 50.0, 0.05, 2.5, moving_mass=mm)
    N = 0.1 * G * math.cos(math.radians(angle))
    Wt = (0.1 + mm) * G * math.sin(math.radians(angle))
    cyc = R.stick_slip_cycle(0.1 + mm, 50.0, 0.05, N, 0.4, 0.3, Wt)
    slips = [t for k, t in sl.events if k == "slip"]
    sticks = [t for k, t in sl.events if k == "stick"]
    assert len(slips) >= 5
    assert np.diff(slips)[1:] == pytest.approx([cyc["period"]] * (len(slips) - 2), rel=1e-8)
    assert sticks[1] - slips[1] == pytest.approx(cyc["slip"], rel=1e-8)
    assert slips[2] - sticks[1] == pytest.approx(cyc["stick"], rel=1e-8)
    assert sl.spring_force(slips[2]) == pytest.approx(cyc["F_start"], rel=1e-9)
    assert sl.spring_force(sticks[2]) == pytest.approx(cyc["F_end"], rel=1e-8)
    # the peak and the trough inside a slip (a fine search of the dense output)
    ts = np.linspace(slips[2], sticks[2], 4001)
    F = np.array([sl.spring_force(t) for t in ts])
    i, j = int(np.argmax(F)), int(np.argmin(F))
    peak = -optimize.minimize_scalar(lambda t: -sl.spring_force(t), bounds=(ts[max(i - 1, 0)], ts[i + 1]),
                                     method="bounded", options={"xatol": 1e-12}).fun
    trough = optimize.minimize_scalar(sl.spring_force, bounds=(ts[j - 1], ts[min(j + 1, 4000)]), method="bounded",
                                      options={"xatol": 1e-12}).fun
    assert peak == pytest.approx(cyc["F_peak"], rel=1e-9) and trough == pytest.approx(cyc["F_trough"], rel=1e-9)
    assert cyc["F_peak"] > cyc["F_start"]
    assert sl.mean_force(slips[1], slips[4]) == pytest.approx(cyc["F_mean"], rel=1e-8)
    assert cyc["F_mean"] == pytest.approx(Wt + 0.3 * N, rel=1e-15)
    led = sl.ledger(2.5)
    assert abs(led["balance"]) < 1e-9 * led["hand"]
    # the first slip starts when the spring reaches W_t + mu_s N
    assert slips[0] == pytest.approx((Wt + 0.4 * N) / 50.0 / 0.05, rel=1e-12)


@pytest.mark.parametrize("mu", [(0.4, 0.3), (0.28, 0.17), (0.05, 0.01)])
@pytest.mark.parametrize("beta", [0.0, 20.0])
def test_the_ledger_holds_at_the_default_tolerance_in_every_regime(mu, beta):
    """The energy ledger at the default rtol over stick-slip with a taut and with a slackening thread, at four slopes,
    three stiffnesses and two speeds: within 2e-10 of its largest term (2.1e-11 the largest of 864 runs, 2026-12-24).
    With |v| and k u^+ in the equations the kinks at a segment's end cost the last step its order: up to 1.9e-6, more or
    less by round-off, so that one run passed on one processor and failed on another."""
    for angle, k, V in itertools.product((0.0, 5.0, 20.0, 47.0), (20.0, 50.0, 400.0), (0.05, 0.3)):
        sl = R.Incline(angle, G).drag(R.Block(0.1, R.Friction(*mu)), k, V, 2.5, moving_mass=0.008, pull_angle=beta)
        led = sl.ledger(min(2.5, sl.t_last))
        big = max(abs(led[q]) for q in ("hand", "spring", "kinetic", "potential", "heat"))
        assert abs(led["balance"]) < 2e-10 * big, (angle, k, V, led["balance"] / big)
        assert len(sl.segments) < 400        # a segment that starts on u = 0 does not end there again


@pytest.mark.parametrize("angle,mu,k,V", [(20.0, (0.3, 0.299), 50.0, 0.05), (20.0, (0.3, 0.299), 400.0, 0.05),
                                          (33.0, (0.3, 0.299), 2000.0, 0.02), (12.0, (0.28, 0.27), 400.0, 0.05)])
def test_no_stop_of_the_block_is_missed(angle, mu, k, V):
    """A hand faster than omega Delta: v dips below zero for less than a solver's step once a cycle, and the block stops
    there; every cycle of the closed form is found, at its period."""
    N, Wt = 0.1 * G * math.cos(math.radians(angle)), 0.1 * G * math.sin(math.radians(angle))
    cyc = R.stick_slip_cycle(0.1, k, V, N, *mu, Wt)
    assert cyc["F_trough"] > 0.0             # the thread stays taut
    sl = R.Incline(angle, G).drag(R.Block(0.1, R.Friction(*mu)), k, V, 2.5)
    slips = [t for q, t in sl.events if q == "slip"]
    assert len(slips) == int((2.5 - slips[0]) / cyc["period"] + 1e-6) + 1
    assert np.diff(slips) == pytest.approx([cyc["period"]] * (len(slips) - 1), rel=1e-6)


def test_a_thread_slack_for_less_than_a_step_is_seen():
    """The hand's speed just above the one at which the closed form's trough reaches 0: the thread is slack for a sliver
    of each slip, found every time (the slip is split at u = 0)."""
    N, k = 0.1 * G, 50.0
    trough = lambda V: R.stick_slip_cycle(0.1, k, V, N, 0.4, 0.3, 0.0)["F_trough"]
    V0 = optimize.brentq(trough, 0.01, 1.0, xtol=1e-14)
    for eps in (1e-3, 1e-4, 1e-5, 1e-6):
        for V, split in ((V0 * (1 - eps), 1), (V0 * (1 + eps), 3)):
            sl = R.Incline(0.0, G).drag(R.Block(0.1, R.Friction(0.4, 0.3)), k, V, 2.5)
            whole = [p for p in sl.phases if p[1] < 2.5]
            n = len([1 for q, _ in sl.events if q == "stick"])
            assert n >= 5 and len([p for p in whole if p[2] == "slip"]) == split * n, (eps, split)


def test_a_block_lifted_for_less_than_a_step_is_seen():
    """A slanted pull whose peak just lifts the block: the hand's speed V* at which the lift appears, by bisection; just
    below it the least normal force is just above 0 (a lift shorter than a step, not seen, would leave it below)."""
    inc, blk = R.Incline(0.0, G), R.Block(0.1, R.Friction(0.4, 0.3))

    def run(V):
        sl = inc.drag(blk, 50.0, V, 1.0, pull_angle=60.0)
        return sl, any(q == "lift" for q, _ in sl.events)

    a, b = 0.05, 1.0
    assert not run(a)[1] and run(b)[1]
    for _ in range(40):
        c = 0.5 * (a + b)
        a, b = (a, c) if run(c)[1] else (c, b)
    sl = run(a)[0]
    ts = np.linspace(0.0, sl.t_last, 4001)
    Ns = [sl.normal(t) for t in ts]
    i = int(np.argmin(Ns))
    low = optimize.minimize_scalar(sl.normal, bounds=(ts[i - 1], ts[min(i + 1, 4000)]), method="bounded",
                                   options={"xatol": 1e-12}).fun
    assert abs(low) < 1e-9 * 0.1 * G


@pytest.mark.parametrize("angle,mu,k,V,kw,events", [
    (60.0, (0.2, 0.02), 400.0, 0.85, {"rtol": 1e-3, "moving_mass": 0.03}, "slip stick slip stick slip stick slip"),
    (20.0, (0.05, 0.0499), 400.0, 0.0836950861227004, {"pull_angle": 45.0}, "slip stick " * 7 + "slip"),
    (40.0, (0.3, 0.2), 50.0, 0.05, {"extension0": -0.01}, "slip turn turn stick slip stick slip stick"),
    (20.0, (0.4, 0.3), 50.0, 0.3, {"rtol": 1e-3}, None)])
def test_the_events_do_not_depend_on_the_tolerance(angle, mu, k, V, kw, events):
    """A step no longer than 1/omega on a taut thread, no leap over a slack arc, and the first of two ends inside a
    step: the events of the run at rtol 1e-13, their times within 1e-4 (1e-2 where only the count is known)."""
    inc, blk = R.Incline(angle, G), R.Block(0.1, R.Friction(*mu))
    a, b = inc.drag(blk, k, V, 1.0, **kw), inc.drag(blk, k, V, 1.0, **{**kw, "rtol": 1e-13})
    assert [q for q, _ in a.events] == [q for q, _ in b.events] and len(a.events) >= 2
    assert events is None or [q for q, _ in a.events] == events.split()
    assert [t for _, t in a.events] == pytest.approx([t for _, t in b.events], rel=1e-4 if events else 1e-2)


def _frictionless_pull(angle, k, V, t):
    """A block of 0.1 kg without friction, pulled from its rest on the spring: x = V t - (V/omega) sin(omega t)."""
    w = math.sqrt(k / 0.1)
    return V * t - V / w * math.sin(w * t), V * (1.0 - math.cos(w * t))


def test_a_block_without_friction_only_touches_rest():
    """mu = 0: v = V (1 - cos omega t) touches 0 once a cycle and never turns; the run reaches its end on the closed
    form (review of 2026-12-24, F1: a round-off v < 0 was taken for a stop, and the run stood still there)."""
    for angle, k, V in itertools.product((5.0, 20.0, 45.0), (20.0, 50.0, 400.0), (0.02, 0.05, 0.3)):
        for fr in (R.Friction(), R.Friction(0.2, 0.2)):
            sl = R.Incline(angle, G).drag(R.Block(0.1, fr), k, V, 5.0)
            assert sl.t_last == 5.0 and len(sl.segments) < 1000, (angle, k, V)
            led = sl.ledger(5.0)
            assert abs(led["balance"]) < 1e-9 * max(abs(led["hand"]), led["spring"], abs(led["potential"]))
            if fr.mu_s == 0.0 and V * math.sqrt(k * 0.1) < 0.1 * G * math.sin(math.radians(angle)):   # taut
                x, v = _frictionless_pull(angle, k, V, 5.0)
                assert sl.at(5.0)[0] == pytest.approx(x, abs=1e-7 * V) and sl.at(5.0)[1] == pytest.approx(v, abs=1e-6 * V)
    # started a little short of its rest, and on a level board with the thread slack
    for u in (1e-6, 1e-4, 1e-2):
        assert R.Incline(20.0, G).drag(R.Block(0.1), 50.0, 0.05, 2.0, extension0=0.1 * G * math.sin(
            math.radians(20.0)) / 50.0 * (1.0 - u)).t_last == 2.0
    sl = R.Incline(0.0, G).drag(R.Block(0.1), 50.0, 0.05, 2.0, extension0=-0.01)
    half = math.pi / math.sqrt(50.0 / 0.1)      # taut from 0.2 s for half a period, then free at 2 V
    assert sl.at(0.2)[0] == 0.0 and sl.at(2.0)[0] == pytest.approx(0.05 * half + 0.1 * (1.8 - half), abs=1e-9)


@pytest.mark.parametrize("V", [0.0, 1e-3])
def test_an_end_beside_the_stop_is_seen(V):
    """A resting (or slow) hand: the spring's least extension and its greatest pull lie at the block's stop itself. A
    thread slack only just before the stop is seen (the ledger holds, u keeps its sign in a segment), and so is a lift
    just before it (review of 2026-12-24, F2, F3)."""
    inc, blk = R.Incline(30.0, G), R.Block(0.1, R.Friction(0.4, 0.3))
    n = 0
    for u0 in np.linspace(0.0290, 0.0310, 81):
        sl = inc.drag(blk, 50.0, V, 0.6, extension0=float(u0))
        led = sl.ledger(0.6)
        assert abs(led["balance"]) < 2e-10 * max(abs(led[q]) for q in ("spring", "kinetic", "potential", "heat"))
        for t0, t1, kind, _ in sl.phases:
            us = [sl.extension(t) for t in np.linspace(t0, t1, 41)[1:-1]]
            assert max(us) <= 1e-12 or min(us) >= -1e-12, (u0, t0, t1)
            n += kind == "slip" and max(us) < 0.0
    assert n >= 5
    inc, blk = R.Incline(56.614, G), R.Block(0.1, R.Friction(0.237, 0.187))
    seen = {True: 0, False: 0}
    for u0 in np.linspace(0.0064, 0.0070, 61):
        sl = inc.drag(blk, 50.0, V, 0.45, pull_angle=23.3, extension0=float(u0))
        seen[any(q == "lift" for q, _ in sl.events)] += 1
        assert min(sl.normal(t) for t in np.linspace(0.0, sl.t_last, 1501)) > -1e-9, u0
    assert min(seen.values()) >= 5


def test_a_long_run_of_short_stops_costs_in_proportion():
    """The integration of a slip does not run on past the stop found inside a step: the solver's steps kept in the run's
    segments grow with t_end, not with its square."""
    n = [sum(p.t.size for _, _, kind, _, p in R.Incline(20.0, G).drag(
        R.Block(0.1, R.Friction(0.3, 0.299)), 50.0, 0.05, T).segments if kind == "slip") for T in (4.0, 16.0)]
    assert n[1] < 6 * n[0]


def test_heavy_moving_parts_lift_the_block_as_it_starts():
    """Moving parts heavier than the block, pulled down the slope with it by their thread at 13° above a steep board:
    their inertia m_i a cos(beta) sin(beta) exceeds the block's weight on the board from the start."""
    inc, blk = R.Incline(88.955, G), R.Block(2.5657)
    sl = inc.drag(blk, 59.3136, 3.3e-5, 1.0, moving_mass=2.6485, moving_weight=0.0, pull_angle=13.0622, extension0=-0.0051)
    cb, sb = math.cos(math.radians(13.0622)), math.sin(math.radians(13.0622))
    a = 2.5657 * G * inc.sin / (2.5657 + 2.6485 * cb * cb)
    assert 2.5657 * G * inc.cos - 2.6485 * a * cb * sb < 0.0
    assert sl.events == [("slip", 0.0), ("lift", 0.0)] and sl.t_last == 0.0
    light = inc.drag(blk, 59.3136, 3.3e-5, 0.1, moving_mass=0.1, moving_weight=0.0, pull_angle=1.0, extension0=-0.0051)
    assert light.t_last == 0.1


def test_no_consistent_slide_is_refused():
    """A heavy moving mass, a steep pull and mu_k sin(beta) > cos(beta): the inertia along the plane would be negative."""
    with pytest.raises(ValueError, match="too heavy") as e:
        R.Incline(74.55, G).drag(R.Block(0.1, R.Friction(0.565)), 50.0, 0.05, 1.0, moving_mass=3.88, moving_weight=0.0,
                                 pull_angle=81.9, extension0=0.0)
    assert code_of(e.value) == "rigid.bad_input"


def test_stick_slip_closed_form_numbers():
    """Delta = (mu_s - mu_k) N / k; the slip (pi + 2 atan(V / (omega Delta))) / omega, the stick 2 Delta / V."""
    c = R.stick_slip_cycle(0.1, 50.0, 0.05, 0.981, 0.4, 0.3)
    D = 0.1 * 0.981 / 50
    w = math.sqrt(500.0)
    assert c["stick"] == pytest.approx(2 * D / 0.05, rel=1e-15)
    assert c["slip"] == pytest.approx((math.pi + 2 * math.atan(0.05 / (w * D))) / w, rel=1e-15)
    assert c["F_start"] - c["F_end"] == pytest.approx(2 * 0.1 * 0.981, rel=1e-14)
    assert c["F_peak"] - c["F_trough"] == pytest.approx(2 * 50 * math.hypot(D, 0.05 / w), rel=1e-14)
    assert c["F_peak"] + c["F_trough"] == pytest.approx(2 * 0.3 * 0.981, rel=1e-14)
    # the slow pull: the slip tends to a full period of the spring, 2 pi / omega
    assert R.stick_slip_cycle(0.1, 50.0, 1e-9, 0.981, 0.4, 0.3)["slip"] == pytest.approx(math.pi / w, rel=1e-7)


def test_slack_thread_when_mu_k_below_half_mu_s():
    """2 mu_k < mu_s: the spring's force would have to fall below zero at the slip's end; the thread goes slack
    (force 0), the block coasts to rest; the ledger holds."""
    sl = R.Incline(0.0, G).drag(R.Block(0.1, R.Friction(0.6, 0.2)), 50.0, 0.05, 1.5)
    cyc = R.stick_slip_cycle(0.1, 50.0, 0.05, 0.981, 0.6, 0.2)
    assert not cyc["taut"]
    ts = np.linspace(0.0, 1.5, 3001)
    F = np.array([sl.spring_force(t) for t in ts])
    assert F.min() == 0.0 and 0.6 * 0.981 < F.max() <= cyc["F_peak"] * (1 + 1e-9)
    slips = [t for k, t in sl.events if k == "slip"]
    sticks = [t for k, t in sl.events if k == "stick"]
    assert len(slips) >= 3 and len(sticks) >= 2
    assert sl.spring_force(sticks[0]) == 0.0          # it stops with the thread slack
    assert np.diff(slips)[1] == pytest.approx(np.diff(slips)[0], rel=1e-8)
    assert abs(sl.ledger(1.5)["balance"]) < 1e-9 * sl.ledger(1.5)["hand"]


def test_rigid_refusals():
    for fn in (lambda: R.Friction(0.2, 0.3), lambda: R.Incline(90.0), lambda: R.Block(0.0),
               lambda: R.Bar(-1.0, 1.0), lambda: R.Pivot(contact="tight"),
               lambda: R.stick_slip_cycle(0.1, 50.0, 0.05, 1.0, 0.3, 0.3)):
        with pytest.raises(ValueError) as e:
            fn()
        assert code_of(e.value) == "rigid.bad_input"
    # N-6: a pull that would lift the block gives None for that key only
    p = R.Incline(10.0).steady_pull(R.Block(0.1, R.Friction(0.5)), 85.0)
    assert p["start"] is None and p["drag"] is None and p["hold"] == 0.0 and p["normal"] is None
    assert math.isnan(p["efficiency"])
    with pytest.raises(ValueError) as e:
        R.Incline(10.0).steady_pull(R.Block(0.1, R.Friction(0.5)), 90.0)
    assert code_of(e.value) == "rigid.bad_input"
    with pytest.raises(ValueError) as e:
        R.Incline(10.0).drag(R.Block(0.1, R.Friction(0.5)), 40.0, 0.05, 1.0, pull_angle=90.0)
    assert code_of(e.value) == "rigid.bad_input"



# ------------------------------------------------------------------------------------------------------------------
# after review R-RIG
def test_friction_circle_fitted_pin_by_quadrature():
    """S-3: a fitted pin, uniform pressure over the lower half circle: rho = (pi/2) r mu / sqrt(1 + mu^2), above the
    run-in bearing's 4/pi; the three contacts are idealisations (none bounds the others' real pins)."""
    for mu in (0.15, 0.3, 0.6):
        r = 0.003
        th = np.linspace(-math.pi / 2, math.pi / 2, 20001)
        p = np.ones_like(th)
        n = np.stack([np.sin(th), -np.cos(th)])
        t = np.stack([np.cos(th), np.sin(th)])
        Fx = integrate.simpson(p * (-n[0]) + mu * p * t[0], x=th)
        Fy = integrate.simpson(p * (-n[1]) + mu * p * t[1], x=th)
        M = integrate.simpson(mu * p * r, x=th)
        fitted = R.Pivot(r, R.Friction(mu), contact="fitted")
        assert fitted.rho(False) == pytest.approx(M / math.hypot(Fx, Fy), rel=1e-9)
        assert fitted.rho(False) / R.Pivot(r, R.Friction(mu)).rho(False) == pytest.approx(math.pi / 2, rel=1e-14)
        assert fitted.rho(False) > R.Pivot(r, R.Friction(mu), contact="worn").rho(False)
    # §4.3's lever band (1 N + 1 N + the bar's 0.5 N, pin 2 mm, mu 0.2): 0.981 (line), 1.249 (run-in), 1.540 mm (fitted)
    halves = []
    for contact in ("line", "worn", "fitted"):
        lev = R.Lever(R.Bar(0.5 / G, 0.5), R.Pivot(0.002, R.Friction(0.2), contact=contact),
                      [R.Weight(-0.1, 1.0 / G), R.Weight(0.1, 1.0 / G)], g=G)
        b = lev.band(1)
        halves.append(0.5 * (b["hi"] - b["lo"]))
    assert halves == pytest.approx([1e-3 / math.sqrt(1.04) * f for f in (1.0, 4 / math.pi, math.pi / 2)], rel=1e-9)
    assert [round(1e3 * h, 3) for h in halves] == [0.981, 1.249, 1.540]


def test_unstable_lever_turns_over_without_stops_and_a_stop_takes_the_kinetic_energy():
    """S-1: LD 342 60's «unstable equilibrium» (weights hung above the centre line) released near the top: with no
    stops given the bar swings through pi (over to the stable side and back), the ledger holds; with stops, the bar
    meets one, its kinetic energy is the impact's, and for a frictionless pin it equals the potential energy released,
    E_p(theta0) - E_p(stop) (the energy equation, a second method)."""
    lev = R.Lever(R.Bar(0.2, 1.04, (0.0, 0.0)), R.Pivot(threshold=0.002),
                  [R.Weight(-0.2, 0.1, 0.03), R.Weight(0.2, 0.1, 0.03)], g=G)
    run = lev.release(0.05, 20.0)
    assert not [e for e in run.events if e[0] == "stop"] and run.impact is None
    assert max(th for k, _, th in run.events if k == "turn") > math.pi
    assert abs(run.ledger(20.0)["balance"]) < 1e-9 * 0.2 * G * 0.03
    free = R.Lever(R.Bar(0.2, 1.04), R.Pivot(), [R.Weight(-0.2, 0.1, 0.03), R.Weight(0.2, 0.1, 0.03)], g=G)
    run = free.release(0.05, 20.0, stops=(-0.5, 0.5))
    assert [e[0] for e in run.events] == ["stop"] and run.events[0][2] == pytest.approx(0.5, abs=1e-12)
    t_stop, E_i = run.impact
    assert E_i == pytest.approx(free.potential(0.05) - free.potential(0.5), rel=1e-9)
    led = run.ledger(t_stop + 1.0)
    assert led["impact"] == E_i and led["E_k"] == 0.0 and abs(led["balance"]) < 1e-11 * E_i
    assert run.ledger(t_stop)["impact"] == 0.0 and abs(run.ledger(t_stop)["balance"]) < 1e-9 * E_i


@pytest.mark.parametrize("mu_s,mu_k", [(0.4, 0.3), (0.29, 0.22)])
def test_default_start_rests_on_planes_where_the_block_slides_by_itself(mu_s, mu_k):
    """E-1: on a plane steeper than atan(mu_s) the default start holds the block by the least extension; at t = 0
    nothing happens, the block rests until the hand has added 2 mu_s N to the spring (t = 2 mu_s N / (k V)) and then
    slides up; the ledger with the spring's initial energy holds (the review's sweep found 409 of 1884 runs sliding down
    at t = 0 by one unit in the last place)."""
    n = 0
    for ang in np.arange(max(22.0, math.degrees(math.atan(mu_s)) + 0.3), 80.0, 1.37):
        inc = R.Incline(float(ang), 9.80665)
        for m in (0.05, 0.11, 0.333):
            for k in (10.0, 40.0):
                blk = R.Block(m, R.Friction(mu_s, mu_k))
                N = m * 9.80665 * inc.cos
                t_slip = 2 * mu_s * N / (k * 0.05)
                sl = inc.drag(blk, k, 0.05, 1.05 * t_slip, moving_mass=0.0067)
                n += 1
                assert sl.u0 > 0.0
                assert sl.events[0][0] == "slip" and sl.events[0][1] == pytest.approx(t_slip, rel=1e-9)
                assert sl.at(0.5 * t_slip)[0] == 0.0 and sl.at(1.05 * t_slip)[0] > 0.0
                assert abs(sl.ledger(1.05 * t_slip)["balance"]) < 1e-9 * (0.5 * k * sl.u0 ** 2 + sl.ledger(
                    1.05 * t_slip)["hand"])
    assert n > 100
    # an extension given at the band's edge, computed by the caller: also at rest
    inc = R.Incline(40.13, 9.80665)
    blk = R.Block(0.333, R.Friction(0.4, 0.3))
    u_edge = (0.333 * 9.80665 * (inc.sin - 0.4 * inc.cos)) / 10.0
    sl = inc.drag(blk, 10.0, 0.0, 0.5, extension0=u_edge)
    assert sl.events == [] and sl.at(0.5)[0] == 0.0


def test_lever_force_band_clipped_at_zero():
    """S-7 (M09): a pull whose band would reach below zero (a nearly balanced lever) starts at 0: the lever also holds
    with no pull."""
    lev = R.Lever(R.Bar(0.05, 0.6), R.Pivot(0.002, R.Friction(0.3)),
                  [R.Weight(-0.1, 0.1005), R.Weight(0.1, 0.1), R.Pull(-0.2, 0.5, 0.0)], g=G)
    b = lev.band(2, "force")
    assert b["balance"] == pytest.approx(0.0005 * G * 0.1 / 0.2, rel=1e-9)
    assert b["lo"] == 0.0 and b["hi"] > b["balance"]
    assert lev.with_load(2, force=0.0).at_rest()["holds"]


def test_atwood_between_the_kinetic_and_the_static_threshold_does_not_start():
    """S-7 (M19): the heavier mass at which the machine starts, (m_h - m_l) g R = tau_0 + rho (m_h + m_l + m_p) g by
    hand, with mu_s; between the mu_k and the mu_s thresholds it stays at rest."""
    Rr, mp, tau0 = 0.025, 0.05, 1e-4
    piv = R.Pivot(0.002, R.Friction(0.4, 0.2), threshold=tau0)
    sh = R.Sheave(Rr, mp, piv)
    ml = 0.15

    def threshold(mu):
        rho = 0.002 * mu / math.sqrt(1 + mu * mu)
        return (ml * (Rr + rho) + tau0 / G + rho * mp) / (Rr - rho)
    hs, hk = threshold(0.4), threshold(0.2)
    assert hk < hs
    assert not R.Atwood(0.5 * (hs + hk), ml, sh, g=G).motion()["starts"]
    assert not R.Atwood(hs * (1 - 1e-9), ml, sh, g=G).motion()["starts"]
    assert R.Atwood(hs * (1 + 1e-9), ml, sh, g=G).motion()["starts"]


def test_steady_pull_normal_and_guards():
    """S-7 (M23): the normal force while dragged is W cos(alpha) - F sin(beta); N-6: the hold is None where no pull
    along beta holds a block that slides by itself (cos beta <= mu_s sin beta; the formula alone would give 0, «it
    stays by itself»). A pull F = W (sin a ± mu cos a) / (cos b ± mu sin b) leaves N = W cos(a + b) / (cos b ± mu sin
    b), so every nonzero pull lifts the block exactly when a + b > 90° (and such a hold needs a + b > 90°): there the
    hold is still 0 where the block holds by itself (the case the earlier all-or-nothing refusal lost)."""
    inc = R.Incline(30.0, G)
    blk = R.Block(0.2, R.Friction(0.4, 0.3))
    p = inc.steady_pull(blk, 20.0)
    assert p["normal"] == pytest.approx(0.2 * G * inc.cos - p["drag"] * math.sin(math.radians(20.0)), rel=1e-14)
    assert p["normal"] < 0.2 * G * inc.cos
    steep = R.Incline(60.0, G)
    beta = math.degrees(math.atan(1 / 0.4)) + 1.0          # cos beta < mu_s sin beta
    q = steep.steady_pull(blk, beta)
    assert q["hold"] is None and q["start"] is None and q["lower"] is None
    for a_, b_ in ((20.0, 30.0), (40.0, 45.0), (60.0, 25.0)):
        r = R.Incline(a_, G).steady_pull(blk, b_)
        for key, mu, sg in (("start", 0.4, 1), ("drag", 0.3, 1), ("hold", 0.4, -1), ("lower", 0.3, -1)):
            if r[key]:
                N = 0.2 * G * math.cos(math.radians(a_)) - r[key] * math.sin(math.radians(b_))
                c = math.cos(math.radians(b_)) + sg * mu * math.sin(math.radians(b_))
                assert N == pytest.approx(0.2 * G * math.cos(math.radians(a_ + b_)) / c, rel=1e-12)
    # where the block holds by itself, hold is 0 at any angle (the earlier code could give a positive pull here)
    assert R.Incline(10.0, G).steady_pull(blk, beta)["hold"] == 0.0


def test_stick_after_a_slip_ending_between_the_kinetic_and_the_static_limit():
    """S-7 (M27): mu_s > 3 mu_k on 30°: each slip ends with the net force (2 mu_k - mu_s) N, between mu_k N and mu_s N
    in magnitude, so the block sticks (static friction holds it) and never turns; the period as the closed form."""
    inc = R.Incline(30.0, G)
    blk = R.Block(0.1, R.Friction(0.6, 0.15))
    sl = inc.drag(blk, 50.0, 0.02, 6.0)
    N = 0.1 * G * inc.cos
    Wt = 0.1 * G * inc.sin
    cyc = R.stick_slip_cycle(0.1, 50.0, 0.02, N, 0.6, 0.15, Wt)
    assert cyc["taut"] and 0.15 * N < abs(cyc["F_end"] - Wt) < 0.6 * N
    kinds = [k for k, _ in sl.events]
    assert "turn" not in kinds and kinds.count("stick") >= 3
    slips = [t for k, t in sl.events if k == "slip"]
    assert np.diff(slips)[1:] == pytest.approx([cyc["period"]] * (len(slips) - 2), rel=1e-8)
    assert cyc["advance"] == pytest.approx(0.02 * cyc["period"], rel=1e-15)


def test_slanted_movable_pulley_against_the_general_sheave():
    """S-8 (a): a single movable pulley whose free end is pulled at phi from the vertical: the closed form against a
    simultaneous solve (fsolve) of the block's horizontal and vertical balance with ``Sheave.tension_out`` in the
    segments' own directions; frictionless and massless F = W / (2 cos phi), both segments at phi; the lab's F cos phi
    rule therefore holds only without friction and the pulley's weight."""
    for mp, mu, tau0, phi, sense, moving in ((0.05, 0.3, 0.0, 30.0, 1, True), (0.02, 0.4, 2e-4, 45.0, 1, False),
                                             (0.05, 0.3, 1e-4, 20.0, -1, True), (0.03, 0.25, 0.0, 60.0, -1, False)):
        sh = R.Sheave(0.025, mp, R.Pivot(0.002, R.Friction(mu, 0.8 * mu), threshold=tau0))
        tk = R.Tackle(moving=[sh], block_mass=0.01, pull_angle=phi, g=G)
        p = tk.pull(0.1, sense=sense, moving=moving)
        Wtot = (0.1 + 0.01 + mp) * G
        e1 = np.array([math.sin(math.radians(phi)), math.cos(math.radians(phi))])

        def res(z):
            T0, ph0 = z
            e0 = np.array([-math.sin(ph0), math.cos(ph0)])
            T1 = sh.tension_out(T0, e0, e1, sense=sense, moving=moving, g=G)
            return [T0 * e0[0] + T1 * e1[0], T0 * e0[1] + T1 * e1[1] - Wtot]
        T0, ph0 = optimize.fsolve(res, [Wtot / 2, math.radians(phi)], xtol=1e-12)
        assert p["tensions"][0] == pytest.approx(T0, rel=1e-10)
        assert p["dead_end_angle"] == pytest.approx(math.degrees(ph0), rel=1e-9)
        assert p["bearing"][0] == pytest.approx((0.1 + 0.01) * G, rel=1e-12)
        assert (p["F"] > p["tensions"][0]) == (sense > 0)
    p = R.Tackle(moving=[R.Sheave(0.025)], pull_angle=40.0, g=G).pull(0.2)
    assert p["F"] == pytest.approx(0.2 * G / (2 * math.cos(math.radians(40.0))), rel=1e-13)
    assert p["dead_end_angle"] == pytest.approx(40.0, rel=1e-12) and p["ideal"] == pytest.approx(p["F"], rel=1e-13)
    # at phi = 0 the slanted form is the vertical one
    sh = R.Sheave(0.025, 0.05, R.Pivot(0.002, R.Friction(0.3)))
    assert R.Tackle(moving=[sh], pull_angle=1e-9, g=G).pull(0.1)["F"] == pytest.approx(
        R.Tackle(moving=[sh], g=G).pull(0.1)["F"], rel=1e-12)
    # S-7 (M36): a block and tackle (2 movable, 1 fixed) cannot take a slanted pull from its movable block
    with pytest.raises(ValueError) as e:
        R.Tackle(moving=[sh, sh], fixed=[sh], pull_angle=20.0)
    assert code_of(e.value) == "rigid.bad_input"
    with pytest.raises(ValueError) as e:
        R.Tackle(moving=[sh], pull_angle=95.0)
    assert code_of(e.value) == "rigid.bad_input"
    with pytest.raises(ValueError) as e:
        R.Tackle(moving=[sh], pull_angle=30.0, g=G).lift_ledger(0.1, 0.1)
    assert code_of(e.value) == "rigid.bad_input"


@pytest.mark.parametrize("alpha,beta,mi,mw", [(10.0, 25.0, 0.008, 0.009), (0.0, 30.0, 0.0, 0.0),
                                              (35.0, 15.0, 0.0067, 0.0077)])
def test_drag_at_an_angle_above_the_board_against_its_closed_form(alpha, beta, mi, mw):
    """S-8 (b): the spring at beta above the board, the hand moving along the board at V. Written here from the
    force balance: the slip starts at the thread's T_up = m g (sin a + mu_s cos a) / (cos b + mu_s sin b) (the steady
    pull's «start»), the spring then carrying T_up + m_w g sin(a + b); sliding, the spring's force q swings about
    q_k = m g (sin a + mu_k cos a) / c_k + m_w g sin(a + b) with omega^2 = k cos b c_k / (m + m_i cos b c_k), c_k = cos b +
    mu_k sin b, the extension's rate V cos b: the slip (pi + 2 atan(k V cos b / (omega dq))) / omega, the stick 2 dq /
    (k V cos b), dq = q_up - q_k. The ledger (whose kinetic mass m + m_i cos^2 b and heat mu_k N_real |v| are not the
    equation's) holds."""
    m, k, V, ms, mk, g = 0.11, 40.0, 0.05, 0.4, 0.3, G
    inc = R.Incline(alpha, g)
    sl = inc.drag(R.Block(m, R.Friction(ms, mk)), k, V, 2.5, moving_mass=mi, moving_weight=mw, pull_angle=beta)
    a, b = math.radians(alpha), math.radians(beta)
    cs, ck = math.cos(b) + ms * math.sin(b), math.cos(b) + mk * math.sin(b)
    Pw = mw * g * math.sin(a + b)
    T_up = m * g * (math.sin(a) + ms * math.cos(a)) / cs
    assert T_up == pytest.approx(inc.steady_pull(R.Block(m, R.Friction(ms, mk)), beta)["start"], rel=1e-14)
    q_up = T_up + Pw
    q_k = m * g * (math.sin(a) + mk * math.cos(a)) / ck + Pw
    w = math.sqrt(k * math.cos(b) * ck / (m + mi * math.cos(b) * ck))
    vc = V * math.cos(b)
    dq = q_up - q_k
    period = (math.pi + 2 * math.atan(k * vc / (w * dq))) / w + 2 * dq / (k * vc)
    slips = [t for kk, t in sl.events if kk == "slip"]
    sticks = [t for kk, t in sl.events if kk == "stick"]
    # the default start: the least spring force that holds it (0 where it holds by itself)
    T_lo = m * g * (math.sin(a) - ms * math.cos(a)) / (math.cos(b) - ms * math.sin(b))
    q0 = T_lo + Pw if math.tan(a) > ms else 0.0
    assert k * sl.u0 == pytest.approx(q0, rel=1e-12, abs=1e-300)
    assert slips[0] == pytest.approx((q_up - q0) / (k * vc), rel=1e-12)
    assert sl.spring_force(slips[1]) == pytest.approx(q_up, rel=1e-9)
    assert sl.spring_force(sticks[1]) == pytest.approx(2 * q_k - q_up, rel=1e-8)
    assert np.diff(slips)[1:] == pytest.approx([period] * (len(slips) - 2), rel=1e-8)
    assert sl.normal(slips[1]) == pytest.approx(m * g * math.cos(a) - T_up * math.sin(b), rel=1e-9)
    led = sl.ledger(2.5)
    assert abs(led["balance"]) < 1e-9 * led["hand"]
    if beta and mi:
        # the same set-up along the board differs (the angle is not ignored)
        sl0 = inc.drag(R.Block(m, R.Friction(ms, mk)), k, V, 1.0, moving_mass=mi, moving_weight=mw)
        assert sl0.events[0][1] != pytest.approx(slips[0], rel=1e-3)


def test_a_slanted_pull_that_lifts_the_block():
    """S-8 (b): with alpha + beta >= 90° the normal force vanishes before the static limit is reached (N at the limit is
    m g cos(alpha + beta) / (cos beta + mu_s sin beta)): the run ends with «lift» at N = 0, at the spring's force
    (m g cos(alpha) + P_w sin(beta)) / sin(beta); just below 90° the slip's overshoot lifts it during the slip."""
    m, k, V, g = 0.1, 40.0, 0.05, G
    inc = R.Incline(30.0, g)
    sl = inc.drag(R.Block(m, R.Friction(0.6, 0.4)), k, V, 2.0, pull_angle=70.0)
    q_lift = m * g * inc.cos / math.sin(math.radians(70.0))
    assert sl.events == [("lift", pytest.approx(q_lift / (k * V * math.cos(math.radians(70.0))), rel=1e-12))]
    sl = R.Incline(20.0, g).drag(R.Block(m, R.Friction(0.6, 0.4)), k, 0.3, 2.0, pull_angle=68.0)
    kinds = [kk for kk, _ in sl.events]
    assert kinds[0] == "slip" and kinds[-1] == "lift"
    assert sl.normal(sl.events[-1][1]) == pytest.approx(0.0, abs=1e-9 * m * g)
    # a spring stretched at the start so far that it already lifts the block: «lift» at t = 0, nothing moves
    sl = R.Incline(0.0, g).drag(R.Block(0.02, R.Friction(0.4, 0.3)), k, V, 1.0, pull_angle=60.0, extension0=0.01)
    assert 40.0 * 0.01 * math.sin(math.radians(60.0)) > 0.02 * g
    assert sl.events == [("lift", 0.0)] and sl.segments == [] and list(sl.at(0.5)) == [0.0, 0.0, 0.0, 0.0]
