# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""AB3 E-LOR: the path of a charge in static fields (core.em.charge_orbit) against the matrix exponential in proper
time, closed forms, the canonical angular momentum in a pair of coils and the energy in an electric field; the numbers
of the design's §6.5 (3B's tube 1000904 in its coils 1000906); events and refusals."""
import math

import numpy as np
import pytest
from scipy import constants as sc
from scipy.special import ellipe, ellipk

from lfphys.codes import data_of
from lfphys.core import spin_transport as ST
from lfphys.core.em import charge_orbit as CO
from lfphys.core.em.induction import loop_A

E, M, C, MU0 = sc.e, sc.m_e, sc.c, sc.mu_0
Q = -E
EM = E / M


def uniform(*v):
    v = np.array(v, float)
    return lambda r: np.broadcast_to(v, np.shape(r)).copy()


class Pair:
    """Two coils of 124 turns in series (3B 1000906: 311 and 287 mm across, 23.3 mm wide, 150 mm apart), the axis z:
    4 × 4 Gauss points of circular filaments per section (complete elliptic integrals), written here as the reference
    field of the tests. ``signs``: the current's sense in the two coils."""

    def __init__(self, N=124, R=0.1495, s=0.150, dr=0.012, dz=0.0233, signs=(1, 1)):
        x, w = np.polynomial.legendre.leggauss(4)
        q = [(R + 0.5 * dr * a, sg * s / 2 + 0.5 * dz * b, 0.25 * wa * wb * N * si)
             for a, wa in zip(x, w) for b, wb in zip(x, w) for sg, si in zip((1, -1), signs)]
        self.R, self.z, self.w = (np.array(v) for v in zip(*q))

    def B(self, I):
        def f(r):
            r = np.asarray(r, float)
            rho = np.hypot(r[..., 0], r[..., 1])[..., None]
            z = r[..., 2][..., None] - self.z
            R = self.R
            D, d = (R + rho) ** 2 + z * z, (R - rho) ** 2 + z * z
            m = 4 * R * rho / D
            K, Ee = ellipk(m), ellipe(m)
            pre = MU0 * I / (2 * math.pi * np.sqrt(D))
            bz = (pre * (K + (R * R - rho * rho - z * z) / d * Ee) * self.w).sum(-1)
            safe = np.where(rho > 1e-9, rho, 1.0)
            br = (np.where(rho > 1e-9, pre * z / safe * (-K + (R * R + rho * rho + z * z) / d * Ee), 0.0)
                  * self.w).sum(-1)
            n = np.where(rho[..., 0] > 1e-9, rho[..., 0], 1.0)
            return np.stack([br * r[..., 0] / n, br * r[..., 1] / n, bz], axis=-1)
        return f

    def A_phi(self, rho, z, I):
        return I * (loop_A(self.R, np.asarray(rho)[..., None], np.asarray(z)[..., None] - self.z) * self.w).sum(-1)


GUN = (0.0, -0.060, 0.0)                      # the anode's opening (assumed in the design: 60 mm below the centre)
ABOVE = CO.Plane((0, 0, 0), (1, 0, 0), direction=-1, name="above")
BULB = CO.Sphere((0, 0, 0), 0.080, direction=1, name="bulb")


def _raises(code, f, *a, **kw):
    with pytest.raises(ValueError) as e:
        f(*a, **kw)
    assert e.value.code == code
    return e.value


# --- the start -------------------------------------------------------------------------------------------------------

def test_the_starting_speed_from_the_voltage():
    """γ − 1 = eU/mc²: 300 V, 10 kV and 5 MV; the classical limit; the direction's length does not matter."""
    for U, gm in ((300.0, 1.0 + 300 / 510998.95069), (1e4, 1.0 + 1e4 / 510998.95069), (5e6, 1.0 + 5e6 / 510998.95069)):
        u = CO.kinetic_start(Q, M, U, (0, 0, 7.0))
        assert u[0] == u[1] == 0.0 and u[2] > 0
        assert CO.gamma(u) == pytest.approx(gm, rel=1e-9)
        v = CO.velocity(u)[2]
        assert v == pytest.approx(C * math.sqrt(1 - gm ** -2), rel=1e-9)
    u = CO.kinetic_start(sc.e, sc.m_p, 1e-3, (1, 0, 0))[0]        # no cancellation at tiny k
    assert u == pytest.approx(math.sqrt(2 * sc.e * 1e-3 / sc.m_p), rel=1e-11)
    assert np.linalg.norm(CO.velocity(CO.kinetic_start(Q, M, 300.0, (1, 0, 0)))) == pytest.approx(1.027e7, rel=1e-3)


# --- uniform fields ---------------------------------------------------------------------------------------------------

def test_a_uniform_magnetic_field_against_the_closed_form_and_the_matrix_exponential():
    """300 V in 1.2 mT: the diameter 2mu/(eB) (0.0973593 m) and the period, after half and one turn (1e-9); the place
    at eleven times against ``charge_motion`` (1e-9 of the diameter); an electron starting along +x in B along +z
    turns towards +y."""
    B = 1.2e-3
    u0 = CO.kinetic_start(Q, M, 300.0, (1, 0, 0))
    R, period = CO.gyration(Q, M, np.linalg.norm(u0), B)
    assert 2 * R == pytest.approx(0.0973592923693, rel=1e-9)
    assert period == pytest.approx(2 * math.pi * M * CO.gamma(u0) / (E * B), rel=1e-14)
    o = CO.trace(Q, M, (0, 0, 0), u0, uniform(0, 0, B), t_end=1.25 * period, events=[ABOVE], rtol=1e-12)
    top, = o.named("above")
    assert top.r[1] == pytest.approx(2 * R, rel=1e-9)
    assert top.t == pytest.approx(period / 2, rel=1e-9)
    r, u = o.at(period)
    assert np.linalg.norm(r) < 2e-9 * R and np.allclose(u, u0, rtol=0, atol=1e-8 * np.linalg.norm(u0))
    tau = np.linspace(0, 1.2 * period, 11) / CO.gamma(u0)
    U4, X4 = ST.charge_motion(-EM, [0, 0, 0], [0, 0, B], [CO.gamma(u0) * C, *u0], tau, c=C)
    r, u = o.at(X4[:, 0] / C)
    assert np.max(np.abs(r - X4[:, 1:])) < 1e-9 * 2 * R
    assert np.max(np.abs(u - U4[:, 1:])) < 1e-8 * np.linalg.norm(u0)
    # a positive charge turns the other way
    o = CO.trace(E, M, (0, 0, 0), u0, uniform(0, 0, B), t_end=0.6 * period, events=[ABOVE])
    assert o.named("above")[0].r[1] == pytest.approx(-2 * R, rel=1e-8)


@pytest.mark.parametrize("U,B,Ef", [(300.0, (0.0, 0.0, 1.2e-3), (0.0, 4.0e3, 0.0)),
                                    (1.0e4, (1.0e-3, -2.0e-3, 3.0e-3), (2.0e4, 1.0e4, -3.0e4)),
                                    (2.0e6, (0.0, 0.05, 0.02), (3.0e6, -1.0e6, 2.0e6))])
def test_crossed_and_oblique_fields_against_the_matrix_exponential(U, B, Ef):
    """E and B together, from 300 V to 2 MV (γ = 4.9): positions and u against the exact motion in proper time."""
    u0 = CO.kinetic_start(Q, M, U, (1.0, 0.3, 0.2))
    _, T1 = CO.gyration(Q, M, 1.0, np.linalg.norm(B))
    tau = np.linspace(0.0, 2.0 * T1, 9)
    U4, X4 = ST.charge_motion(-EM, Ef, B, [CO.gamma(u0) * C, *u0], tau, c=C)
    t = X4[:, 0] / C
    o = CO.trace(Q, M, (0, 0, 0), u0, uniform(*B), uniform(*Ef), t_end=t[-1] * (1 + 1e-12), rtol=1e-12)
    r, u = o.at(t)
    size = np.max(np.linalg.norm(X4[:, 1:], axis=1))
    assert np.max(np.abs(r - X4[:, 1:])) < 2e-9 * size
    assert np.max(np.abs(u - U4[:, 1:])) < 2e-9 * np.max(np.linalg.norm(U4[:, 1:], axis=1))


def test_the_velocity_filter_and_the_energy_in_an_electric_field():
    """E = −v × B lets the charge through straight; in E alone γmc² + qφ is constant (φ of a quadrupole, so E is not
    uniform), and a charge at rest between plates falls qU."""
    B = 1.0e-3
    u0 = CO.kinetic_start(Q, M, 250.0, (1, 0, 0))
    v = CO.velocity(u0)[0]
    o = CO.trace(Q, M, (0, 0, 0), u0, uniform(0, 0, B), uniform(0, v * B, 0), t_end=0.1 / v)   # −v x̂ × B ẑ = +vB ŷ
    r, _ = o.at(0.1 / v * (1 - 1e-12))
    assert r[0] == pytest.approx(0.1, rel=1e-9) and abs(r[1]) < 1e-10
    k = 4.0e5                                                                                   # φ = k(x² − y²)/2, V/m²

    def quad(r):
        r = np.asarray(r, float)
        return np.stack([-k * r[..., 0], k * r[..., 1], 0 * r[..., 0]], axis=-1)

    o = CO.trace(Q, M, (0.01, 0.02, 0), CO.kinetic_start(Q, M, 100.0, (0.2, -1, 0.1)), None, quad, t_end=6e-9)
    W = (CO.gamma(o.u) - 1) * M * C * C + Q * k * (o.r[:, 0] ** 2 - o.r[:, 1] ** 2) / 2
    kin = (CO.gamma(o.u) - 1) * M * C * C
    assert np.ptp(kin) > 0.3 * kin[0]                  # the field does work
    assert np.ptp(W) < 1e-6 * kin[0]
    # from rest through 2 kV over 5 mm: the speed of kinetic_start
    o = CO.trace(Q, M, (0, 0, 0), (0, 0, 0), None, uniform(-4e5, 0, 0), t_end=1e-8,
                 events=[CO.Plane((0.005, 0, 0), (1, 0, 0), terminal=True, name="anode")])
    assert o.stopped == "anode"
    assert o.u[-1, 0] == pytest.approx(CO.kinetic_start(Q, M, 2000.0, (1, 0, 0))[0], rel=1e-9)
    assert o.t[-1] == pytest.approx(o.u[-1, 0] / (EM * 4e5), rel=1e-9)               # du/dt is constant


# --- the coils' field -------------------------------------------------------------------------------------------------

def _diameter(U, I, pair, start=(1, 0, 0), rtol=1e-11, laps=0.7, **kw):
    B = pair.B(I)
    u0 = CO.kinetic_start(Q, M, U, start)
    _, Tc = CO.gyration(Q, M, np.linalg.norm(u0), abs(B(np.zeros(3))[2]))
    return CO.trace(Q, M, GUN, u0, B, t_end=laps * Tc, events=[ABOVE], rtol=rtol, **kw)


def test_the_force_does_no_work_and_the_canonical_angular_momentum_is_kept_in_the_coils():
    """One and a quarter turns 10 mm off the middle plane with a tilted gun, so that B_ρ acts: |u| to 1e-8 and
    x p_y − y p_x + qρA_φ to 1e-8 of its size (A_φ from ``core.em.induction``, another formula than the field's)."""
    P, I = Pair(), 1.58
    B = P.B(I)
    # the field is the curl of that A_φ (central differences): the two sides of the check are consistent
    rho, z, h = 0.05, 0.02, 1e-5
    bz = ((rho + h) * P.A_phi(rho + h, z, I) - (rho - h) * P.A_phi(rho - h, z, I)) / (2 * h * rho)
    br = -(P.A_phi(rho, z + h, I) - P.A_phi(rho, z - h, I)) / (2 * h)
    assert np.allclose(B(np.array([rho, 0, z])), [br, 0, bz], rtol=0, atol=2e-7 * abs(bz))
    u0 = CO.kinetic_start(Q, M, 300.0, (1, 0.1, 0.15))
    o = CO.trace(Q, M, (0, -0.06, 0.010), u0, B, t_end=3.8e-8)
    t = np.linspace(0, o.t[-1], 300)
    r, u = o.at(t)
    s = np.linalg.norm(u, axis=1)
    assert np.ptp(s) < 1e-8 * s[0]
    rho = np.hypot(r[:, 0], r[:, 1])
    mech, pot = M * (r[:, 0] * u[:, 1] - r[:, 1] * u[:, 0]), Q * rho * P.A_phi(rho, r[:, 2], I)
    assert np.ptp(mech) > 0.1 * np.max(np.abs(mech))
    assert np.ptp(mech + pot) < 1e-8 * np.max(np.abs(mech))
    assert np.ptp(u[:, 2]) > 0.01 * s[0]                                             # B_ρ did act


def test_the_fine_beam_tube_of_the_design():
    """S30 §6.5: the coils' 0.7442 mT/A; the currents of the 6, 8 and 10 cm marks at 300, 250 and 200 V (±1 on the
    last printed digit); 1.80 A: 71.5 / 80.0 / 87.6 mm and 26.9 ns whatever the voltage."""
    P = Pair()
    assert P.B(1.0)(np.zeros(3))[2] == pytest.approx(0.7442e-3, abs=1e-7)
    for U, r, I in ((300, 0.03, 2.6266), (250, 0.03, 2.3977), (200, 0.03, 2.1445), (300, 0.04, 1.9709),
                    (200, 0.04, 1.6092), (300, 0.05, 1.5801), (250, 0.05, 1.4424), (200, 0.05, 1.2901)):
        top = _diameter(U, I, P, rtol=1e-9).named("above")[0]
        assert top.r[1] - GUN[1] == pytest.approx(2 * r, abs=2 * r * 1e-4)           # 1e-4 A of 1.3–2.6 A
        assert abs(top.r[2]) < 1e-12
    turn = []
    for U, d in ((200, 71.5), (250, 80.0), (300, 87.6)):
        o = _diameter(U, 1.80, P, rtol=1e-9)
        top = o.named("above")[0]
        assert 1e3 * (top.r[1] - GUN[1]) == pytest.approx(d, abs=0.06)
        turn.append(2e9 * top.t)
    assert turn == pytest.approx([26.88, 26.89, 26.91], abs=0.006)


def test_what_the_beam_does_when_it_is_wired_wrongly():
    """The bulb (radius 80 mm) met: no current; the current reversed (down); one coil reversed (out of the plane);
    the gun turned by 5°: a helix, the diameter read 0.45 % short, 24.3 mm of pitch."""
    P = Pair()
    I = 1.5801
    u0 = CO.kinetic_start(Q, M, 300.0, (1, 0, 0))

    def hit(B):
        o = CO.trace(Q, M, GUN, u0, B, t_end=6e-8, events=[BULB], rtol=1e-10)
        assert o.stopped == "bulb" and np.linalg.norm(o.r[-1]) == pytest.approx(0.080, abs=1e-12)
        return 1e3 * o.r[-1]

    assert hit(None) == pytest.approx([1e3 * math.sqrt(0.08 ** 2 - 0.06 ** 2), -60.0, 0.0], abs=1e-6)
    assert hit(P.B(-I)) == pytest.approx([33.5, -72.7, 0.0], abs=0.06)
    assert hit(Pair(signs=(1, -1)).B(I)) == pytest.approx([51.6, -60.7, -7.5], abs=0.06)
    t = math.radians(5)
    o = _diameter(300.0, I, P, start=(math.cos(t), 0, math.sin(t)), laps=1.1)
    top = o.named("above")[0]
    assert 1e3 * (top.r[1] - GUN[1]) == pytest.approx(99.55, abs=0.02)
    assert 1e3 * o.at(2 * top.t)[0][2] == pytest.approx(24.3, abs=0.06)


def test_a_field_growing_across_the_path():
    """B_z = g y (Maxwell's equations hold on the plane z = 0 only: B_y = g z is added): on z = 0 du_x/dt =
    (q/m) v_y g y integrates to u_x − u_x0 = (q/m) g (y² − y₀²)/2, whatever the path."""
    g = 0.05

    def B(r):
        r = np.asarray(r, float)
        return np.stack([0 * r[..., 0], g * r[..., 2], g * r[..., 1]], axis=-1)

    u0 = CO.kinetic_start(Q, M, 300.0, (0.4, 1, 0))
    o = CO.trace(Q, M, (0, -0.01, 0), u0, B, t_end=2e-8)
    want = -EM * g * (o.r[:, 1] ** 2 - 1e-4) / 2
    assert np.ptp(want) > 0.5 * np.linalg.norm(u0)
    assert np.max(np.abs(o.u[:, 0] - u0[0] - want)) < 1e-8 * np.linalg.norm(u0)


# --- events -----------------------------------------------------------------------------------------------------------

def test_events_are_found_in_order_with_their_sense_and_grazing_passes_too():
    """A circle through planes at known heights: both crossings with their senses and times; a plane that the circle
    enters by 1e-6 of its radius (both crossings within one step's samples); one it misses by as much."""
    B = 1.2e-3
    u0 = CO.kinetic_start(Q, M, 300.0, (1, 0, 0))
    R, period = CO.gyration(Q, M, np.linalg.norm(u0), B)
    h = 0.8 * R                                   # y = R(1 − cos φ) = h at cos φ = 0.2
    lo, hi = CO.Plane((0, h, 0), (0, 2, 0), name="low"), CO.Plane((0, 2 * R * (1 - 5e-7), 0), (0, 1, 0), name="high")
    miss = CO.Plane((0, 2 * R * (1 + 5e-7), 0), (0, 1, 0), name="miss")
    o = CO.trace(Q, M, (0, 0, 0), u0, uniform(0, 0, B), t_end=0.99 * period, events=[hi, miss, lo], rtol=1e-12)
    phi = math.acos(0.2)
    assert [e.name for e in o.events] == ["low", "high", "high", "low"]
    assert [e.sense for e in o.events] == [1, 1, -1, -1]
    assert o.events[0].t == pytest.approx(phi / (2 * math.pi) * period, rel=1e-9)
    assert o.events[3].t == pytest.approx((1 - phi / (2 * math.pi)) * period, rel=1e-9)
    dphi = 2 * math.acos(1 - 1e-6)
    assert o.events[2].t - o.events[1].t == pytest.approx(dphi / (2 * math.pi) * period, rel=1e-3)
    assert o.stopped is None and o.t[-1] == 0.99 * period
    # a direction selects; a terminal surface ends the run there, later crossings are not reported
    down = CO.Plane((0, h, 0), (0, 1, 0), direction=-1, terminal=True, name="down")
    late = CO.Plane((0, 0.9 * h, 0), (0, 1, 0), direction=-1, name="late")
    o = CO.trace(Q, M, (0, 0, 0), u0, uniform(0, 0, B), t_end=2 * period, events=[late, down], max_step=period)
    assert [e.name for e in o.events] == ["down"] and o.stopped == "down"
    assert o.r[-1, 1] == pytest.approx(h, rel=1e-9) and o.t[-1] == o.events[0].t
    _raises("charge_orbit.bad_input", o.at, 1.01 * o.t[-1])


def test_a_chord_shorter_than_the_samples_is_found_and_a_start_on_a_surface_is_not_a_crossing():
    """A straight path of 1 m past a ball of 0.5 mm that it cuts along 0.8 mm, a third of the distance between two samples
    of the dense output: found wherever the ball stands. A path that starts on a plane, to round-off, and leaves it to
    either side does not cross it."""
    v = np.array([1e7, 0.0, 0.0])
    u = v / math.sqrt(1.0 - (1e7 / C) ** 2)
    for x in 0.5 + 0.5e-3 * np.arange(12):
        o = CO.trace(Q, M, (0, 0, 0), u, None, t_end=1e-7, events=[CO.Sphere((x, 3e-4, 0), 5e-4, name="ball")])
        assert o.stopped == "ball" and o.r[-1, 0] == pytest.approx(x - 4e-4, abs=1e-12)
    rng = np.random.default_rng(3)
    for _ in range(40):
        n, p, r = rng.normal(size=3), rng.normal(size=3), rng.normal(size=3)
        r = r - ((r - p) @ n) / (n @ n) * n
        for s in (1, -1):
            o = CO.trace(Q, M, r, CO.kinetic_start(Q, M, 300.0, s * n), None, t_end=1e-8, events=[CO.Plane(p, n, name="p")])
            assert o.events == [] and o.stopped is None


def test_a_winding_stops_the_path_and_cannot_be_started_in():
    """The signed distance of the ring; a beam that runs into it from the bore stops at its inner radius."""
    W = CO.Winding((0, 0, 0.075), (0, 0, 3.0), 0.1435, 0.1555, 0.0233, name="coil")
    for r, d in (((0.1495, 0, 0.075), -0.006), ((0, 0.1435 - 0.01, 0.075), 0.01), ((0.1495, 0, 0.075 + 0.01165 + 0.02), 0.02),
                 ((0.1495, 0, 0.075 + 0.01165 - 0.001), -0.001)):
        assert W.distance(np.array(r)) == pytest.approx(d, abs=1e-12)
    e = _raises("charge_orbit.start_inside", CO.trace, Q, M, (0.1495, 0, 0.075), (1e7, 0, 0), None, t_end=1e-8, events=[W])
    assert data_of(e)["name"] == "coil"
    # refused before the field is asked inside the coil; and with a gyroradius of 6 mm on a path of 1 m, 1e-10 m inside it
    _raises("charge_orbit.start_inside", CO.trace, Q, M, (0.1495, 0, 0.075), (1e7, 0, 0), lambda r: np.full(np.shape(r), np.nan),
            t_end=1e-8, events=[W])
    _raises("charge_orbit.start_inside", CO.trace, Q, M, (0.1435 + 1e-10, 0, 0.075), (1e7, 0, 0), uniform(0, 0, 0.01),
            t_end=1e-7, events=[W])
    o = CO.trace(Q, M, (0, 0, 0.07), (1e7, 0, 0), None, t_end=1e-7, events=[W])
    assert o.stopped == "coil" and o.r[-1, 0] == pytest.approx(0.1435, abs=1e-11)


def test_a_start_on_a_solid_body_s_surface_and_on_the_bulb_s_wall():
    """A start on a coil's surface, to round-off and on either side of it (1e-12 and 1e-15 m inside, on it, as much
    outside), is refused when the path goes into the coil and runs when it goes away: into the bore to the other side, or
    off the flat face. A start on a terminal sphere's wall ends at once going out and crosses the bulb going in; a sphere
    that is not terminal is not crossed by leaving it (review R-ELOR S-5)."""
    W = CO.Winding((0, 0, 0.075), (0, 0, 1), 0.1435, 0.1555, 0.0233, name="coil")
    v = 1e7
    for d in (1e-12, 1e-15, 0.0, -1e-15, -1e-12):
        for r, out in (((0.1435 + d, 0, 0.075), (-1, 0, 0)), ((0.1555 - d, 0, 0.075), (1, 0, 0)),
                       ((0.1495, 0, 0.075 + 0.01165 - d), (0, 0, 1)), ((0, 0.1495, 0.075 - 0.01165 + d), (0, 0, -1))):
            u = v * np.array(out, float)
            e = _raises("charge_orbit.start_inside", CO.trace, Q, M, r, -u, None, t_end=1e-7, events=[W])
            assert data_of(e)["name"] == "coil"
            o = CO.trace(Q, M, r, u, None, t_end=1e-8, events=[W])
            assert o.stopped is None and o.events == []
    o = CO.trace(Q, M, (0.1435, 0, 0.075), (-v, 0, 0), None, t_end=1e-7, events=[W])
    assert o.stopped == "coil" and o.r[-1, 0] == pytest.approx(-0.1435, abs=1e-11) and len(o.events) == 1
    for d in (-1e-13, 0.0, 1e-13):
        o = CO.trace(Q, M, (0, 0, 0.080 + d), (0, 0, v), uniform(1e-3, 0, 0), t_end=1e-7, events=[BULB])
        assert o.stopped == "bulb" and o.t[-1] == 0.0 and [(e.t, e.sense) for e in o.events] == [(0.0, 1)]
        assert np.array_equal(o.r[-1], [0, 0, 0.080 + d]) and np.array_equal(o.at(0.0)[0], o.r[-1])
        o = CO.trace(Q, M, (0, 0, 0.080 + d), (0, 0, -v), None, t_end=1e-7, events=[BULB])
        assert o.stopped == "bulb" and o.r[-1, 2] == pytest.approx(-0.080, abs=1e-11) and len(o.events) == 1
    ball = CO.Sphere((0, 0, 0), 1e-3, name="ball")                               # left and met again within the first step
    o = CO.trace(Q, M, (0, 0, 1e-3), (0, 0, -v), None, t_end=1e-7, events=[ball], max_step=1e-7)
    assert o.stopped == "ball" and o.t.size == 2 and o.r[-1, 2] == pytest.approx(-1e-3, abs=1e-11)
    rim = CO.Sphere((0, 0, 0), 0.080, direction=-1, name="rim")                  # one that stops what enters
    o = CO.trace(Q, M, (0, 0, 0.080), (0, 0, -v), None, t_end=1e-7, events=[rim])
    assert o.stopped == "rim" and o.t[-1] == 0.0 and o.events[0].sense == -1
    skin = CO.Sphere((0, 0, 0), 0.080, terminal=False, name="skin")
    o = CO.trace(Q, M, (0, 0, 0.080), (0, 0, v), None, t_end=1e-8, events=[skin])
    assert o.events == [] and o.stopped is None


def test_a_surface_just_ahead_of_the_start_stops_the_path_and_one_the_path_stays_in_does_not():
    """A plane ahead by 1e-6 and 1e-7 of the path is met (a start is on a surface to 1e-9 of the path's scale only); a
    circle that runs in the plane does not cross it."""
    v = np.array([1e7, 0.0, 0.0])
    for x in (1e-6, 1e-7):                          # of a path of 1 m
        o = CO.trace(Q, M, (0, 0, 0), v, None, t_end=1e-7, events=[CO.Plane((x, 0, 0), (1, 0, 0), terminal=True, name="p")])
        assert o.stopped == "p" and o.r[-1, 0] == pytest.approx(x, rel=1e-8)
    o = CO.trace(Q, M, (0, 0, 0), v, uniform(0, 0, 1e-3), t_end=1e-7, events=[CO.Plane((0, 0, 0), (0, 0, 1), terminal=True)])
    assert o.stopped is None and o.events == []


def test_the_first_of_two_terminal_surfaces_in_one_step_and_the_largest_step():
    """Two planes met within one step, in either order of the list: the path ends at the nearer one. ``max_step`` and its
    default ``t_end``/50 bound every step."""
    assert CO.Plane((0, 0, 1), (0, 0, -5)).distance(np.array([7.0, 0, 3])) == pytest.approx(-2.0, rel=1e-15)      # m
    v = np.array([1e7, 0.0, 0.0])
    near, far = (CO.Plane((x, 0, 0), (2, 0, 0), terminal=True, name=n) for x, n in ((0.5, "near"), (0.6, "far")))
    for ev in ([near, far], [far, near]):
        o = CO.trace(Q, M, (0, 0, 0), v, None, t_end=1e-7, events=ev, max_step=1e-7)
        assert o.stopped == "near" and [e.name for e in o.events] == ["near"] and np.max(np.diff(o.t)) > 0.2e-7
    for h in (None, 1e-9, 3e-8):
        o = CO.trace(Q, M, (0, 0, 0), v, uniform(0, 0, 1e-5), t_end=1e-7, max_step=h)
        assert np.max(np.diff(o.t)) == pytest.approx(h or 2e-9, rel=1e-9)


# --- refusals ---------------------------------------------------------------------------------------------------------

def test_refusals():
    u0 = CO.kinetic_start(Q, M, 300.0, (1, 0, 0))
    for U in (0.0, -5.0, float("nan")):
        _raises("charge_orbit.bad_input", CO.kinetic_start, Q, M, U, (1, 0, 0))
    _raises("charge_orbit.bad_input", CO.kinetic_start, 0.0, M, 300.0, (1, 0, 0))
    _raises("charge_orbit.bad_input", CO.kinetic_start, Q, 0.0, 300.0, (1, 0, 0))
    _raises("charge_orbit.bad_input", CO.kinetic_start, Q, M, 300.0, (0, 0, 0))
    _raises("charge_orbit.bad_input", CO.trace, Q, M, (0, 0), u0, None, t_end=1e-8)
    _raises("charge_orbit.bad_input", CO.trace, Q, M, (0, 0, 0), u0, None, t_end=0.0)
    _raises("charge_orbit.bad_input", CO.trace, Q, M, (0, 0, 0), u0, None, t_end=1e-8, rtol=1.0)
    _raises("charge_orbit.bad_input", CO.trace, Q, M, (0, 0, 0), u0, None, t_end=1e-8, rtol=0.9e-13)
    for h in (0.0, -1e-9, float("nan")):
        _raises("charge_orbit.bad_input", CO.trace, Q, M, (0, 0, 0), u0, None, t_end=1e-8, max_step=h)
    for d in (2, 0.5, None):
        _raises("charge_orbit.bad_input", CO.Plane, (0, 0, 0), (0, 0, 1), direction=d)
        _raises("charge_orbit.bad_input", CO.Sphere, (0, 0, 0), 0.1, direction=d)
        _raises("charge_orbit.bad_input", CO.Winding, (0, 0, 0), (0, 0, 1), 0.1, 0.2, 0.01, direction=d)
    _raises("charge_orbit.bad_input", CO.Sphere, (0, 0, 0), 0.0)
    _raises("charge_orbit.bad_input", CO.Plane, (0, 0, 0), (0, 0, 0))
    _raises("charge_orbit.bad_input", CO.Winding, (0, 0, 0), (0, 0, 1), 0.2, 0.1, 0.01)
    _raises("charge_orbit.bad_input", CO.gyration, Q, M, 1e7, 0.0)

    def hole(r):
        return np.where(np.asarray(r)[..., :1] > 0.01, np.nan, 1e-3) * np.ones(3)

    e = _raises("charge_orbit.field", CO.trace, Q, M, (0, 0, 0), u0, hole, t_end=1e-8)
    assert data_of(e)["x"] > 0.01
    _raises("charge_orbit.field", CO.trace, Q, M, (0, 0, 0), u0, lambda r: 1e-3, t_end=1e-8)
    e = _raises("charge_orbit.max_steps", CO.trace, Q, M, (0, 0, 0), u0, uniform(0, 0, 1e-3), t_end=1e-7, max_steps=10)
    assert data_of(e)["n"] == 10 and 0 < data_of(e)["t"] < 1e-7
