# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""``core.mechanics.oscillators`` (AB4 E-OSC, design ``explore_AB4_2026-12-19_design.md`` §2.1 «Tests»): every
function against a closed form or a second method, with tolerances well above round-off.

Pendulum: the period against 2K(m)/pi from 5° to 170° (a rod above 90°); the conical pendulum's rate, radius and
tension (for a point-like bob in vacuum T = 2 pi sqrt(h/g), m g L/h); the vertical angular momentum of a spherical
swing; the buoyancy and the added mass against the vacuum swing rescaled in time; the drag's carried work against the
energy lost and against the power's quadrature; the tension at the bottom; a slack thread refused. Spring: x tan x =
m_s/M against a chain of 200 and 400 masses with Richardson; the m_s/3 rule's error; the motion from a pulled start
against the chains' Richardson in time; the initial tension's static stretch; the maker's max. load and closed coils
refused; the driven steady state by harmonic balance against the time integration, the support's power against the
dampers'."""

import math

import numpy as np
import pytest

from lfphys.codes import code_of
from lfphys.core import elliptic
from lfphys.core.mechanics import Medium
from lfphys.core.mechanics import oscillators as O
from lfphys.core.mechanics.earth_frame import normal_gravity

G = normal_gravity(55.75)
STEEL = O.Bob.sphere(0.0254, 7850.0, "steel")
WATER = Medium(rho=998.2, added_mass=0.5, mu=1.0016e-3, name="water")


def _cd_sphere(re):  # Morrison's curve, written here independently of theories (the core is tested alone)
    a = re / 2.63e5
    return 24.0 / re + 2.6 * (re / 5.0) / (1.0 + (re / 5.0) ** 1.52) + 0.411 * a ** 0.06 / (1.0 + a ** 8.0) \
        + 0.25 * (re / 1e6) / (1.0 + re / 1e6)


def _cd_cyl(re):  # Sucker & Brauer as printed by Martin (2002)
    re = np.asarray(re, float)
    return 6.8 * re ** -0.89 + 1.96 * re ** -0.5 + 1.18 - 1.0 / (2500.0 / re + re / 1100.0)


# ---------------------------------------------------------------------------------------------------------------------
# the pendulum
# ---------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("deg", [5.0, 20.0, 45.0, 90.0, 120.0, 170.0])
def test_period_against_the_elliptic_integral(deg):
    sus = O.Suspension.rod(0.004, 0.0) if deg > 90 else O.Suspension.thread()
    p = O.Pendulum(STEEL, 1.0, g=G, suspension=sus)
    T = p.period(deg)
    s = p.release(deg, 4.2 * T)
    for kind in ("zero", "high"):
        per = s.periods(kind)
        assert per["n"] >= 3 and per["mean"] == pytest.approx(T, rel=2e-9), (kind, per["mean"] / T - 1)
    # the closed form itself: K(m) as the series 1 + th^2/16 + 11 th^4/3072 at small amplitude
    th = math.radians(5.0)
    assert p.period(5.0) / p.T0 == pytest.approx(1 + th ** 2 / 16 + 11 * th ** 4 / 3072, rel=1e-9)
    assert s.energy_balance() < 1e-8
    # the turning points alternate sides at the amplitude
    a = s.amplitudes()
    assert np.allclose(a["theta"], deg, atol=1e-6)
    ang = [r["angle"] for r in s.events["high"]]
    assert all(x * y < 0 for x, y in zip(ang[:-1], ang[1:]))


def test_the_bob_and_the_point_pendulum():
    """I = m (l^2 + 2 r^2/5): T0 = 2 pi sqrt(l/g) sqrt(1 + 2 r^2/(5 l^2)), +32.3 ppm for a 25.4 mm bob at 1 m."""
    p = O.Pendulum(STEEL, 1.0, latitude=55.75)
    assert p.g == G and O.SpringOscillator(O.Spring(10.0), 0.1, latitude=35.17).g == normal_gravity(35.17)
    assert p.T0 / p.T_simple - 1 == pytest.approx(32.26e-6, abs=0.01e-6)
    assert p.T_simple == pytest.approx(2.005483, abs=1e-6)  # the design's T0 at 55.75 N


def test_conical_pendulum_closed_forms():
    """A small light bob in vacuum: T = 2 pi sqrt(h/g), tension m g L/h; the engine's own conical motion stays on its
    circle (radius and tension constant) and its laps take the closed-form period."""
    tiny = O.Bob(1e-5, 0.0674)
    for L, r in ((0.5, 0.20), (1.0, 0.6)):
        p = O.Pendulum(tiny, L, g=G)
        th = math.degrees(math.asin(r / L))
        h = math.sqrt(L * L - r * r)
        assert p.conical_period(th) == pytest.approx(2 * math.pi * math.sqrt(h / G), rel=1e-10)
        assert p.conical_tension(th) == pytest.approx(0.0674 * G * L / h, rel=1e-10)
    p = O.Pendulum(STEEL, 0.5, g=G)
    th = math.degrees(math.asin(0.4))
    s = p.conical(radius=0.20, t_end=10.5 * p.conical_period(th))
    lp = s.periods("lap")
    assert lp["n"] == 10 and lp["mean"] == pytest.approx(p.conical_period(th), rel=1e-10)
    assert not s.events["high"] and not s.events["low"] and len(s.events["zero"]) == 21   # a level circle
    st = s.state(np.linspace(0.0, s.t_end, 400))
    rad = np.hypot(st["r"][:, 0], st["r"][:, 1])
    assert np.max(np.abs(rad - 0.20)) < 1e-9 and np.max(np.abs(st["tension"] / p.conical_tension(th) - 1)) < 1e-9
    # the design's numbers (C): r = 0.20 m, L = 0.5 m, steel: T 1.35761 s and tension 0.7214 N for a point bob; the
    # bob's own inertia makes the period longer by sqrt(1 + 2 r_b^2 / 5 L^2) - 1 = 129 ppm
    assert 2 * math.pi * math.sqrt(math.sqrt(0.25 - 0.04) / G) == pytest.approx(1.35761, abs=1e-5)
    assert p.conical_period(th) / 1.357609 - 1 == pytest.approx(math.sqrt(1 + 0.4 * 0.0127 ** 2 / 0.25) - 1, abs=2e-6)


def test_spherical_swing_keeps_its_vertical_angular_momentum():
    p = O.Pendulum(STEEL, 0.8, g=G)
    # an elliptic swing: released at 40° with a sideways push
    u0 = np.array([math.sin(math.radians(40.0)), 0.0, -math.cos(math.radians(40.0))])
    v0 = np.array([0.0, 0.7, 0.0])
    s = p.run(u0, v0, 12.0)
    st = s.state(np.linspace(0.0, 12.0, 300))
    assert np.max(np.abs(st["w"][:, 2] - st["w"][0, 2])) < 1e-9 * abs(st["w"][0, 2])
    assert s.energy_balance() < 1e-8 and not s.planar and len(s.events["lap"]) >= 3


def test_buoyancy_and_added_mass_rescale_the_vacuum_swing():
    """Without drag, I_eff theta'' = -G sin theta: the swing in a fluid is the vacuum swing with time scaled by
    sqrt((I_eff / G) / (I / G_vac)) (exact). Steel in air +115 ppm, wood (700 kg/m^3) +1292 ppm (design (P));
    in water the same law holds for a dense bob."""
    air = Medium.air(20.0)
    for rho_b, ppm in ((7850.0, 115.0), (700.0, 1292.0)):
        bob = O.Bob.sphere(0.0254, rho_b)
        vac = O.Pendulum(bob, 1.0, g=G)
        med = O.Pendulum(bob, 1.0, g=G, medium=air)
        f = med.T0 / vac.T0
        mf = air.rho * bob.volume
        I = bob.mass * (1.0 + 0.4 * bob.radius ** 2)
        assert f == pytest.approx(math.sqrt((I + 0.5 * mf) / I * bob.mass / (bob.mass - mf)), rel=1e-14)
        point = math.sqrt((bob.mass + 0.5 * mf) / (bob.mass - mf))   # the design's form, without 2r^2/5: 3e-8
        assert f == pytest.approx(point, rel=1e-7)
        assert (f - 1) * 1e6 == pytest.approx(ppm, abs=1.0)
    for medium in (air, WATER):
        vac = O.Pendulum(STEEL, 1.0, g=G)
        med = O.Pendulum(STEEL, 1.0, g=G, medium=medium)
        f = med.T0 / vac.T0
        sv = vac.release(30.0, 6.0)
        sm = med.release(30.0, 6.0 * f)
        t = np.linspace(0.0, 6.0, 50)
        assert np.max(np.abs(sm.state(t * f)["angle"] - sv.state(t)["angle"])) < 1e-7
        assert sm.energy_balance() < 1e-8
        led = sm.ledger()
        assert led["W_buoyancy"] != 0.0 and abs(led["residual"]) < 1e-9 * led["E0"]


def test_drag_work_against_the_energy_lost():
    """The bob's drag (Morrison's curve) and a 0.3 mm thread's (Sucker & Brauer): the carried work equals the energy
    lost (the ledger) and the quadrature of the power along the run; the thread nearly doubles the damping (design
    §2.2: 9.02° after 100 periods from 10° with the bob alone)."""
    air = Medium.air(20.0)
    p0 = O.Pendulum(STEEL, 1.0, g=G, medium=air, bob_cd=_cd_sphere)
    p1 = O.Pendulum(STEEL, 1.0, g=G, medium=air, bob_cd=_cd_sphere, line_cd=_cd_cyl,
                    suspension=O.Suspension.thread(0.3e-3))
    s0 = p0.release(10.0, 20.5 * p0.T0)
    s1 = p1.release(10.0, 20.5 * p1.T0)
    for s in (s0, s1):
        assert s.energy_balance() < 2e-8
        led = s.ledger()
        assert led["E0"] - led["E"] == pytest.approx(led["lost_bob_drag"] + led["lost_line_drag"]
                                                     - led["W_buoyancy"] - led["W_added_mass"], rel=1e-7)
        # the power's quadrature on a fine grid against the carried work
        t = np.linspace(0.0, s.t_end, 40001)
        om = s.state(t)["omega"]
        pw = np.array([p0._kb * _cd_sphere(s.p.l * o * STEEL.diameter / s.p.nu) * o ** 3 if o > 0 else 0.0
                       for o in om])
        assert np.trapezoid(pw, t) == pytest.approx(led["lost_bob_drag"], rel=1e-6)
    a0, a1 = s0.amplitudes()["theta"], s1.amplitudes()["theta"]
    # the design's own script (an independent implementation of the bob's drag): 9.894° after 10 periods
    assert a0[19] == pytest.approx(9.894, abs=2e-3)
    print("amplitude after 10 periods: bob", a0[19], "bob + thread", a1[19])
    assert s1.ledger()["lost_line_drag"] > 0.8 * s1.ledger()["lost_bob_drag"]
    sh = s1.drag_share_outside("line", (0.1, 1e5))
    assert sh["share"] < 1e-4 and sh["re_range_met"][1] < 15
    hb = s1.history_bound(1000)
    assert hb["W_bound"] >= abs(hb["W_basset"]) > 0


def test_the_tension_and_a_slack_thread():
    p = O.Pendulum(STEEL, 1.0, g=G)
    th0 = 60.0
    s = p.release(th0, 1.2 * p.period(th0))
    m = STEEL.mass
    w2 = 2 * p.G * (1 - math.cos(math.radians(th0))) / p.I_eff
    for rec in s.events["zero"]:
        assert rec["tension"] == pytest.approx(m * p.l * w2 + m * G, rel=1e-9)
    for rec in s.events["high"]:
        assert rec["tension"] == pytest.approx(m * G * math.cos(math.radians(th0)), rel=1e-8)
    with pytest.raises(ValueError) as e:
        p.release(100.0, 1.0)
    assert code_of(e.value) == "oscillator.slack" and e.value.data["t"] == 0.0
    # pushed up from the bottom too weakly to loop: the thread goes slack above the horizontal
    with pytest.raises(ValueError) as e:
        p.release(0.0, 3.0, speed=-math.sqrt(4.0 * G * 1.0))
    assert code_of(e.value) == "oscillator.slack" and 90.0 < e.value.data["theta"] < 180.0
    # a rod carries the same start over the top
    r = O.Pendulum(STEEL, 1.0, g=G, suspension=O.Suspension.rod(0.004, 0.0))
    s = r.release(0.0, 3.0, speed=-math.sqrt(4.2 * G * 1.0))
    assert len(s.events["top"]) >= 1


def test_corrections_stated_as_bands():
    d = O.double_pendulum_correction(1.0, 0.0254, G)
    assert abs(d["ratio_minus_1"]) < 1e-6 and d["tilt"] == pytest.approx(1.0, abs=0.01)
    st = O.stokes_sphere(0.0254, 2 * math.pi / 2.0, 1.2041, 1.8132e-5)
    assert 1.0 < st["added_mass_fraction"] < 1.1 and st["layer"] == pytest.approx(3.1e-3, rel=0.05)
    big = O.stokes_sphere(1.0, 1e6, 1000.0, 1e-3)
    assert big["added_mass_fraction"] == pytest.approx(0.5, abs=1e-4)


@pytest.mark.parametrize("rho_b", [7850.0, 2500.0])
def test_the_tension_in_a_fluid_against_the_bob_s_own_equation(rho_b):
    """Review R-AB4a S-4 (mutants E1, E2): in water the added mass and the buoyancy enter the tension, T = (m + C_A m_f)
    l w^2 + (m - m_f) g cos(theta) (steel: 1.9 % and 9.9 % of it at the bottom of a 40° swing; glass 5.3 % and 45 %):
    at the bottom, with w^2 from the energy with I + I_A, and at the turning points, all written here independently."""
    bob = O.Bob.sphere(0.0254, rho_b)
    l, th0 = 0.8, 40.0
    p = O.Pendulum(bob, l, g=G, medium=WATER)
    s = p.release(th0, 1.3 * p.period(th0))
    m, mf = bob.mass, WATER.rho * math.pi * 0.0254 ** 3 / 6.0
    I = m * (l * l + 0.4 * 0.0127 ** 2) + 0.5 * mf * l * l
    w2 = 2.0 * (m - mf) * G * l * (1.0 - math.cos(math.radians(th0))) / I
    assert len(s.events["zero"]) >= 2 and len(s.events["high"]) >= 2
    for rec in s.events["zero"]:
        assert rec["omega"] ** 2 == pytest.approx(w2, rel=1e-9)
        assert rec["tension"] == pytest.approx((m + 0.5 * mf) * l * w2 + (m - mf) * G, rel=1e-9)
    for rec in s.events["high"]:
        assert rec["tension"] == pytest.approx((m - mf) * G * math.cos(math.radians(th0)), rel=1e-8)


def test_the_conical_pendulum_in_a_fluid():
    """S-4 (mutant E9): in water the conical rate is phi'^2 = G / ((I + I_A) cos theta) with I_A = C_A m_f l^2 (I alone
    would be 6 % off for steel), the tension (m + C_A m_f) l phi'^2 sin^2 theta + (m - m_f) g cos theta, both written here
    independently; the engine's conical start keeps its circle and its laps take 2 pi / phi'."""
    l, th = 0.5, 30.0
    p = O.Pendulum(STEEL, l, g=G, medium=WATER)
    m, mf = STEEL.mass, WATER.rho * math.pi * 0.0254 ** 3 / 6.0
    c, sn = math.cos(math.radians(th)), math.sin(math.radians(th))
    rate = math.sqrt((m - mf) * G * l / ((m * (l * l + 0.4 * 0.0127 ** 2) + 0.5 * mf * l * l) * c))
    assert p.conical_rate(th) == pytest.approx(rate, rel=1e-13)
    assert p.conical_period(th) == pytest.approx(2 * math.pi / rate, rel=1e-13)
    tension = (m + 0.5 * mf) * l * rate ** 2 * sn ** 2 + (m - mf) * G * c
    assert p.conical_tension(th) == pytest.approx(tension, rel=1e-13)
    s = p.conical(th, t_end=5.5 * 2 * math.pi / rate)
    lp = s.periods("lap")
    assert lp["n"] == 5 and lp["mean"] == pytest.approx(2 * math.pi / rate, rel=1e-10)
    st = s.state(np.linspace(0.0, s.t_end, 300))
    assert np.max(np.abs(np.hypot(st["r"][:, 0], st["r"][:, 1]) - l * sn)) < 1e-9 * l
    assert np.max(np.abs(st["tension"] / tension - 1)) < 1e-9


def test_the_history_bound_s_kernel_constant():
    """S-4 (mutant E10): Basset's force on a sphere of radius a is -K int_0^t a(s) / sqrt(t - s) ds with K = 6 a^2
    sqrt(pi rho mu) (the history before t = 0 steady); the integral is exact for a constant acceleration A: 2 A sqrt(t);
    the swing's force and bound are K times the integral of its own acceleration and of its magnitude."""
    from lfphys.core.mechanics.drag import basset_integral
    air = Medium.air(20.0)
    p = O.Pendulum(STEEL, 1.0, g=G, medium=air, bob_cd=_cd_sphere)
    s = p.release(10.0, 2.0 * p.T0)
    hb = s.history_bound(400)
    K = 6.0 * 0.0127 ** 2 * math.sqrt(math.pi * air.rho * air.mu)
    assert hb["K"] == pytest.approx(K, rel=1e-14)
    t = np.linspace(0.0, s.t_end, 401)
    assert np.allclose(basset_integral(t, np.full(t.size, 3.0)), 2 * 3.0 * np.sqrt(t), rtol=1e-12, atol=1e-14)
    acc = s.acceleration(t)
    assert np.allclose(hb["F"], -K * basset_integral(t, acc), rtol=1e-12, atol=1e-16)
    assert np.allclose(hb["B"], K * basset_integral(t, np.linalg.norm(acc, axis=1)), rtol=1e-12, atol=1e-16)
    assert hb["W_bound"] >= abs(hb["W_basset"]) > 0


def test_stokes_s_oscillating_sphere_against_lamb():
    """S-4 (mutant E12): Lamb (1916) Art. 356 eq. (26), X = -(4/3) pi rho a^3 (1/2 + 9/(4 beta a)) dU/dt - 3 pi rho a^3
    sigma (1/(beta a) + 1/(beta^2 a^2)) U, beta^2 = sigma / (2 nu), written here; its friction is 6 pi mu a (1 + beta a),
    so that it tends to Stokes's steady 6 pi mu a as sigma -> 0."""
    for d, om, rho, mu in ((0.0254, math.pi, 1.2041, 1.8132e-5), (0.01, 30.0, 998.2, 1.0016e-3),
                           (0.001, 1e-6, 998.2, 1.0016e-3)):
        a = 0.5 * d
        beta = math.sqrt(om * rho / (2.0 * mu))
        st = O.stokes_sphere(d, om, rho, mu)
        assert st["friction"] == pytest.approx(3 * math.pi * rho * a ** 3 * om * (1 / (beta * a) + 1 / (beta * a) ** 2),
                                               rel=1e-13)
        assert st["friction"] == pytest.approx(6 * math.pi * mu * a * (1 + beta * a), rel=1e-13)
        assert st["added_mass_fraction"] == pytest.approx(0.5 + 9 / (4 * beta * a), rel=1e-14)
        assert st["beta_a"] == pytest.approx(beta * a, rel=1e-14) and st["layer"] == pytest.approx(1 / beta, rel=1e-14)
    assert st["beta_a"] < 1e-3 and st["friction"] / (6 * math.pi * 1.0016e-3 * 0.0005) == pytest.approx(1.0, abs=1e-3)


def test_a_release_with_a_speed_towards_the_vertical():
    """S-4 (mutant E18): ``release(theta0, speed=v)`` starts the bob towards the vertical: the angle falls at once, and
    the swing is the one ``run`` gives with that velocity written out here."""
    p = O.Pendulum(STEEL, 1.0, g=G)
    s = p.release(30.0, 1.0, speed=0.5)
    assert s.state(1e-3)["theta"] < 30.0
    th = math.radians(30.0)
    r = p.run([math.sin(th), 0.0, -math.cos(th)], [-0.5 * math.cos(th), 0.0, -0.5 * math.sin(th)], 1.0)
    t = np.linspace(0.0, 1.0, 11)
    assert np.max(np.abs(s.state(t)["angle"] - r.state(t)["angle"])) < 1e-9
    # its amplitude from the energy: G (cos theta_max - cos theta0) = -I w0^2 / 2
    s = p.release(30.0, 1.2 * p.period(40.0), speed=0.5)
    cmax = math.cos(th) - 0.5 * p.I_eff * (0.5 / 1.0) ** 2 / p.G
    assert s.amplitudes()["theta"][0] == pytest.approx(math.degrees(math.acos(cmax)), abs=1e-6)


@pytest.mark.parametrize("theta0", [10.0, 45.0])
def test_the_stated_energy_balance_over_100_periods_with_drag(theta0):
    """Review R-AB4a N-2: ``validity`` states the energy balance within 2·10⁻⁸ of E₀ over 100 periods with drag at the
    default tolerance (the steel ball at 1 m with its own and a 0.3 mm thread's drag: the review measured 9.7·10⁻⁹ from
    10° and 1.07·10⁻⁸ from 45°)."""
    air = Medium.air(20.0)
    p = O.Pendulum(STEEL, 1.0, g=G, medium=air, bob_cd=_cd_sphere, line_cd=_cd_cyl,
                   suspension=O.Suspension.thread(0.3e-3))
    s = p.release(theta0, 100 * p.period(theta0))
    assert s.energy_balance(4001) < 2e-8


def test_the_static_pull():
    """Review R-AB4a N-3: the pull holding the pendulum at rest at theta (a dynamometer at the bob): on a massless thread
    (m - m_f) g tan(theta) held level with the tension (m - m_f) g / cos(theta), (m - m_f) g sin(theta) across the thread
    with (m - m_f) g cos(theta); a rod's own weight in the moment balance about the pivot; refusals."""
    for medium in (None, Medium.air(20.0), WATER):
        p = O.Pendulum(STEEL, 0.5, g=G, medium=medium)
        W = (STEEL.mass - (medium.rho if medium else 0.0) * math.pi * 0.0254 ** 3 / 6.0) * G
        for th in (5.0, 23.578, 60.0):
            x = math.radians(th)
            lv = p.static_pull(th)
            assert lv["F"] == pytest.approx(W * math.tan(x), rel=1e-13)
            assert lv["tension"] == pytest.approx(W / math.cos(x), rel=1e-13)
            ac = p.static_pull(th, angle_deg=th)
            assert ac["F"] == pytest.approx(W * math.sin(x), rel=1e-13)
            assert ac["tension"] == pytest.approx(W * math.cos(x), rel=1e-13)
    L = 0.5 - 0.0127
    rod = O.Pendulum(STEEL, 0.5, g=G, suspension=O.Suspension.rod(0.004, 0.02))
    Grod = STEEL.mass * G * 0.5 + 0.02 * G * L / 2
    assert rod.static_pull(30.0)["F"] == pytest.approx(Grod * math.tan(math.radians(30.0)) / 0.5, rel=1e-13)
    up = rod.static_pull(120.0, angle_deg=120.0)                         # above the horizontal: the rod pushes
    assert up["F"] == pytest.approx(Grod * math.sin(math.radians(120.0)) / 0.5, rel=1e-13)
    assert up["tension"] == pytest.approx(STEEL.mass * G * math.cos(math.radians(120.0)), rel=1e-13)
    assert rod.static_pull(30.0, angle_deg=95.0)["tension"] < 0            # a rod may push
    p = O.Pendulum(STEEL, 0.5, g=G)
    with pytest.raises(ValueError) as e:
        p.static_pull(30.0, angle_deg=95.0)                                 # pulled steeply up: the thread slackens
    assert code_of(e.value) == "oscillator.slack" and e.value.data["F"] < 0 and e.value.data["theta"] == 30.0
    for bad in (lambda: p.static_pull(30.0, angle_deg=-70.0), lambda: p.static_pull(120.0),
                lambda: p.static_pull(180.0)):
        with pytest.raises(ValueError) as e:
            bad()
        assert code_of(e.value) == "oscillator.bad_input"


def test_pendulum_refusals():
    for bad in (lambda: O.Pendulum(STEEL, 0.01), lambda: O.Pendulum(STEEL, 1.0, g=0.0),
                lambda: O.Pendulum(STEEL, 1.0, bob_cd=_cd_sphere),
                lambda: O.Pendulum(STEEL, 1.0, medium=WATER, line_cd=_cd_cyl),
                lambda: O.Pendulum(O.Bob.sphere(0.03, 500.0), 1.0, medium=WATER),
                lambda: O.Bob(0.0, 1.0)):
        with pytest.raises(ValueError) as e:
            bad()
        assert code_of(e.value) == "oscillator.bad_input"


# ---------------------------------------------------------------------------------------------------------------------
# the spring
# ---------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("ratio", [0.05, 0.1, 0.5, 1.0, 2.0])
def test_x_tan_x_against_the_chain_with_richardson(ratio):
    o = O.SpringOscillator(O.Spring(10.0, mass=0.1 * ratio), 0.1, modes=3)
    assert o.x[0] * math.tan(o.x[0]) == pytest.approx(ratio, rel=1e-13)
    w200, w400 = (o.chain(N).frequencies(2) for N in (200, 400))
    rich = (4 * w400 - w200) / 3
    assert np.max(np.abs(rich / o.omega[:2] - 1)) < 5e-9
    assert abs(w400[0] / o.omega[0] - 1) > 1e-9          # the chain alone has not converged: Richardson matters


def test_the_third_of_the_mass_rule():
    """The design (S): T_exact / T(m_s/3) - 1 = 1.05e-4 at m_s/m = 0.1 and 6.616e-3 at m_s = m."""
    for ratio, err in ((0.1, 1.050e-4), (1.0, 6.616e-3)):
        o = O.SpringOscillator(O.Spring(10.0, mass=0.1 * ratio), 0.1)
        assert o.period / o.period_rule - 1 == pytest.approx(err, rel=2e-3)
    o = O.SpringOscillator(O.Spring(10.0, mass=0.0), 0.1)
    assert o.period == pytest.approx(2 * math.pi * math.sqrt(0.01), rel=1e-14)


def test_a_pulled_start_against_the_chains_in_time():
    o = O.SpringOscillator(O.Spring(10.0, mass=0.01), 0.1, g=G, modes=40)
    r = o.run(1.0, displacement=-0.02)
    t = np.array([0.1, 0.37, 0.61, 1.0])
    z1 = o.chain(100).run(1.0, displacement=-0.02, rtol=1e-10)["z"](t)
    z2 = o.chain(200).run(1.0, displacement=-0.02, rtol=1e-10)["z"](t)
    zr = (4 * z2 - z1) / 3
    assert np.max(np.abs(r.state(t)["z"] - zr)) < 1e-7 * 0.02
    assert np.max(np.abs(r.state(t)["z"] - z2)) > 1e-7 * 0.02     # Richardson matters
    assert r.state(0.0)["z"] == pytest.approx(-0.02, abs=5e-9 * 0.02)   # 40 modes: 1.1e-9 of the start
    assert r.energy_balance() < 1e-8


def test_static_stretch_and_the_initial_tension():
    """A close-wound spring F = F0 + k x (the design's estimate F0 = 0.20 N, k = 10 N/m): k = m g / x from one load
    is 68.8 % high at 50 g, 25.6 % at 100 g; the slope over two loads and the period give k."""
    g = 9.81
    sp = O.Spring(10.0, mass=0.0, initial_tension=0.20)
    for m, err in ((0.05, 0.688), (0.1, 0.256), (0.5, 0.043)):
        x = O.SpringOscillator(sp, m, g=g).static_stretch
        assert m * g / x / 10.0 - 1 == pytest.approx(err, abs=1e-3)
    x1, x2 = (O.SpringOscillator(sp, m, g=g).static_stretch for m in (0.1, 0.2))
    assert 0.1 * g / (x2 - x1) == pytest.approx(10.0, rel=1e-12)
    o = O.SpringOscillator(sp, 0.1, g=g)
    assert 4 * math.pi ** 2 * 0.1 / o.period ** 2 == pytest.approx(10.0, rel=1e-12)
    # with its own mass: the coil's weight stretches it as half of it hung at the end
    o = O.SpringOscillator(O.Spring(10.0, mass=0.02), 0.1, g=g)
    assert o.static_stretch == pytest.approx((0.1 * g + 0.01 * g) / 10.0, rel=1e-14)
    # a partly closed coil (F0 between the end's and the top's tension)
    o = O.SpringOscillator(O.Spring(10.0, mass=0.05, initial_tension=0.30), 0.02, g=g)
    a, b = 0.02 * g - 0.30, 0.07 * g - 0.30
    assert o.static_stretch == pytest.approx(0.5 * b * b / (b - a) / 10.0, rel=1e-14)


def test_spring_refusals():
    ld = O.Spring(3.0, mass=0.0, max_load=2.0, name="352 10")
    with pytest.raises(ValueError) as e:
        O.SpringOscillator(ld, 0.25, g=G)
    assert code_of(e.value) == "oscillator.max_load" and e.value.data["when"] == "static"
    o = O.SpringOscillator(ld, 0.2, g=G)
    with pytest.raises(ValueError) as e:
        o.run(2.0, displacement=-0.05)              # 1.96 N + 0.15 N at the lowest point
    assert code_of(e.value) == "oscillator.max_load" and e.value.data["when"] == "dynamic"
    O.SpringOscillator(ld, 0.2, g=G, check_load=False).run(2.0, displacement=-0.05)
    o = O.SpringOscillator(O.Spring(10.0, mass=0.01, initial_tension=0.2), 0.1, g=G)
    with pytest.raises(ValueError) as e:
        o.run(2.0, displacement=-0.09)              # the end rises above the closed length's tension
    assert code_of(e.value) == "oscillator.coils_closed" and e.value.data["t"] > 0
    o = O.SpringOscillator(O.Spring(10.0, initial_tension=2.0), 0.1, g=G)
    with pytest.raises(ValueError) as e:
        o.run(1.0, displacement=-0.01)
    assert code_of(e.value) == "oscillator.coils_closed"
    o = O.SpringOscillator(O.Spring(10.0), 0.1, g=G)
    with pytest.raises(ValueError) as e:
        o.harmonic_balance(math.sqrt(10.0 / 0.1), 0.001)
    assert code_of(e.value) == "oscillator.no_steady_state"


def _first_crossing(f, t, sign):
    """The first time f crosses zero in the direction ``sign`` (+1: upwards), from samples on the grid t refined by
    Brent's method."""
    from scipy import optimize
    v = np.array([f(x) for x in t])
    i = next(k for k in range(1, t.size) if sign * v[k - 1] < 0 <= sign * v[k])
    return optimize.brentq(f, t[i - 1], t[i], xtol=1e-14, rtol=1e-15)


def test_the_refusal_times_are_the_first_crossings():
    """Review R-AB4a S-4 (mutants E13, E14): a run is refused at the first moment its end force reaches the maker's max.
    load and at the first moment a coil's tension falls to the initial tension. Found here independently: the same motion
    run without the check (the max. load and the initial tension do not enter the motion about the static state), its
    forces sampled every 0.5 ms along the coil (201 points) and the first crossing refined by Brent's method."""
    ld = O.Spring(3.0, mass=0.0, max_load=2.0)
    with pytest.raises(ValueError) as e:            # a blow downwards from rest: 1.96 N + up to 0.23 N
        O.SpringOscillator(ld, 0.2, g=G).run(2.0, velocity=-0.3)
    assert code_of(e.value) == "oscillator.max_load" and e.value.data["when"] == "dynamic"
    free = O.SpringOscillator(ld, 0.2, g=G, check_load=False).run(2.0, velocity=-0.3)
    t = np.linspace(0.0, 2.0, 4001)
    t_load = _first_crossing(lambda x: float(free.state(x)["tension_end"]) - 2.0, t, +1)
    assert 0.0 < t_load < 0.3 and e.value.data["t"] == pytest.approx(t_load, abs=1e-8)
    sp = dict(k=10.0, mass=0.01)
    o = O.SpringOscillator(O.Spring(**sp, initial_tension=0.2), 0.1, g=G, modes=12)
    with pytest.raises(ValueError) as e:            # pulled down 9 cm and let go: the end rises, the coil slackens
        o.run(2.0, displacement=-0.09)
    assert code_of(e.value) == "oscillator.coils_closed"
    o0 = O.SpringOscillator(O.Spring(**sp), 0.1, g=G, modes=12)
    run0 = o0.run(2.0, displacement=-0.09)
    s = np.linspace(0.0, 1.0, 201)
    Fs = o0.static_tension(s)

    def lowest(x):
        return float(np.min(Fs + 10.0 * (run0.state(x)["q"] @ o0.dphi(s)))) - 0.2
    t_closed = _first_crossing(lowest, t, -1)
    assert 0.0 < t_closed < 1.0 and e.value.data["t"] == pytest.approx(t_closed, abs=1e-8)


def test_harmonic_balance_against_the_time_integration():
    """A 10 cm disc in air (C_d 1.17) on 10 N/m + 100 g, the support driven at the resonance's peak: harmonic balance
    against DOP853 to the steady state (within 1e-5 of the peak; measured 2.5e-7), the support's power against the
    disc's; with the coil's own mass and a disc in water (strong damping, Q ~ 7) within 1e-3 (measured 1.8e-4)."""
    air = Medium.air(20.0)
    disc = O.Disc(0.10, 1.17, air, re_range=(1e4, math.inf))
    o = O.SpringOscillator(O.Spring(10.0), 0.1, g=G, dampers=(disc,), modes=1)
    w0 = math.sqrt(10.0 / o.M)
    ws = np.linspace(0.98 * w0, 1.02 * w0, 401)
    X = np.array([o.harmonic_balance(w, 2e-4)["X"] for w in ws])
    i = int(np.argmax(X))
    ss = o.steady_state(O.Eccentric(2e-4, ws[i]), settle=60)
    assert ss["X"] / X[i] - 1 == pytest.approx(0.0, abs=1e-5) and ss["settling"] < 1e-7
    assert ss["P_support"] == pytest.approx(-ss["P_drag"], rel=1e-6)
    assert ss["lag"] == pytest.approx(o.harmonic_balance(ws[i], 2e-4)["lag"], abs=1e-3)
    assert ss["run"].energy_balance(201) < 1e-7
    # a quadratic damper: the peak over the drive falls as the drive grows (X ~ sqrt(Y) at resonance)
    r1 = o.harmonic_balance(w0, 1e-4)["ratio"]
    r4 = o.harmonic_balance(w0, 4e-4)["ratio"]
    assert r1 / r4 == pytest.approx(2.0, rel=0.01)
    # the continuum's harmonic balance (a coil of 50 g, 6 modes), at its peak and below it (measured 1.5e-7, 9e-7)
    oc = O.SpringOscillator(O.Spring(10.0, mass=0.05), 0.1, g=G, dampers=(disc,), modes=6)
    wc = float(oc.omega[0])
    wsc = np.linspace(0.99 * wc, 1.01 * wc, 801)
    wpk = wsc[int(np.argmax([oc.harmonic_balance(w, 2e-4)["X"] for w in wsc]))]
    for w, n in ((wpk, 60), (0.7 * wc, 30)):
        ss = oc.steady_state(O.Eccentric(2e-4, w), settle=n)
        assert ss["X"] / oc.harmonic_balance(w, 2e-4)["X"] - 1 == pytest.approx(0.0, abs=1e-5)
    dw = O.Disc(0.05, 1.17, WATER, thickness=0.001, re_range=(1e4, math.inf))
    ow = O.SpringOscillator(O.Spring(10.0, mass=0.01), 0.1, g=G, dampers=(dw,), modes=4)
    assert ow.M == pytest.approx(0.1 + 8.0 / 3.0 * 998.2 * 0.025 ** 3, rel=1e-14)
    hb = ow.harmonic_balance(ow.omega[0], 0.005)
    ss = ow.steady_state(O.Eccentric(0.005, ow.omega[0]), settle=40)
    assert ss["X"] / hb["X"] - 1 == pytest.approx(0.0, abs=1e-3)
    assert ss["P_support"] == pytest.approx(-ss["P_drag"], rel=1e-5)
    sh = ss["run"].damper_share_outside()["disc"]
    assert 0.0 < sh["share"] < 1.0 and sh["re_max"] > 1e4


# --- review R-S12 (AB4 PA3): the coil's wire and mass, the static profile, open coils, a quadratic drag's loss --------
@pytest.mark.parametrize("k,D,L", [(10.0, 0.02, 0.12), (25.0, 0.015, 0.084), (3.0, 0.03, 0.15)])
def test_a_close_wound_coil_from_its_print(k, D, L):
    """``helical_coil`` of a close-wound coil: its wire, mean diameter and turns give back k = G d⁴/(8 D³ N) and the
    closed length N d; the mass is the wire's ρ (π d²/4) π D N; a longer closed length needs a thicker wire."""
    c = O.helical_coil(k, D, closed_length=L)
    d, Dm, N = c["wire"], c["mean_diameter"], c["turns"]
    assert O.STEEL_SHEAR_MODULUS * d ** 4 / (8 * Dm ** 3 * N) == pytest.approx(k, rel=1e-12)
    assert N * d == pytest.approx(L, rel=1e-12) and Dm + d == pytest.approx(D, rel=1e-15)
    assert c["mass"] == pytest.approx(O.STEEL_DENSITY * math.pi * d * d / 4 * math.pi * Dm * N, rel=1e-12)
    assert O.helical_coil(k, D, closed_length=1.1 * L)["wire"] > d
    # the closed forms: d⁵ = 8 k D³ L / G at the converged D; the mass grows with the closed length as L^1.2 (D fixed)
    assert d ** 5 == pytest.approx(8 * k * Dm ** 3 * L / O.STEEL_SHEAR_MODULUS, rel=1e-12)


def test_an_open_coil_from_its_turns_and_the_numbers_of_ld_s_springs():
    c = O.helical_coil(3.0, 0.03, turns=40)
    d, Dm = c["wire"], c["mean_diameter"]
    assert O.STEEL_SHEAR_MODULUS * d ** 4 / (8 * Dm ** 3 * 40) == pytest.approx(3.0, rel=1e-12)
    # independent arithmetic (review R-S12's script: G 79.3 GPa, a 12 cm closed coil of 352 07 weighs 42.7 g with a
    # 0.965 mm wire; at 80 GPa the wire is (79.3/80)^(1/5) of it)
    c7 = O.helical_coil(10.0, 0.02, closed_length=0.12, shear_modulus=79.3e9)
    assert 1e3 * c7["wire"] == pytest.approx(0.96458, abs=2e-4) and 1e3 * c7["mass"] == pytest.approx(42.68, abs=0.05)
    assert 1e3 * c["wire"] == pytest.approx(0.742, abs=2e-3) and 10.0 < 1e3 * c["mass"] < 15.0
    for bad in ({}, {"closed_length": 0.1, "turns": 10}, {"closed_length": -1.0}, {"turns": 0.0}):
        with pytest.raises(ValueError) as e:
            O.helical_coil(10.0, 0.02, **bad)
        assert code_of(e.value) == "oscillator.bad_input"


@pytest.mark.parametrize("ms,F0,m", [(0.03, 0.0, 0.05), (0.03, 0.2, 0.05), (0.05, 0.3, 0.02), (0.0, 0.1, 0.05)])
def test_the_static_profile_and_the_self_stretch(ms, F0, m):
    """``static_profile`` against the quadrature of (F(σ) − F₀)⁺/k (the coils closed where F ≤ F₀ add nothing), at s = 1
    the static stretch; ``Spring.self_stretch`` (no end load) against the same quadrature with W' = 0."""
    from scipy import integrate
    sp = O.Spring(10.0, mass=ms, initial_tension=F0)
    o = O.SpringOscillator(sp, m, g=G)
    for s in (0.0, 0.3, 0.77, 1.0):
        ref, _ = integrate.quad(lambda x: max(float(o.static_tension(x)) - F0, 0.0) / 10.0, 0.0, s, epsabs=1e-15,
                                epsrel=1e-12, limit=200)
        assert float(o.static_profile(s)) == pytest.approx(ref, rel=1e-10, abs=1e-15)
    assert float(o.static_profile(1.0)) == pytest.approx(o.static_stretch, rel=1e-12, abs=1e-15)
    ref, _ = integrate.quad(lambda x: max(ms * G * (1 - x) - F0, 0.0) / 10.0, 0.0, 1.0, epsabs=1e-15, epsrel=1e-12)
    assert sp.self_stretch(G) == pytest.approx(ref, rel=1e-10, abs=1e-15)
    if F0 == 0.0 and ms > 0:
        assert sp.self_stretch(G) == pytest.approx(ms * G / 20.0, rel=1e-14)
        # with F₀ = 0 the stretch from the unloaded hanging length is W'/k exactly: a line through the origin
        assert o.static_stretch - sp.self_stretch(G) == pytest.approx(m * G / 10.0, rel=1e-12)


def test_an_open_coil_refuses_a_zero_tension():
    with pytest.raises(ValueError) as e:
        O.Spring(10.0, initial_tension=0.1, wound="open")
    assert code_of(e.value) == "oscillator.bad_input"
    with pytest.raises(ValueError) as e:
        O.Spring(10.0, wound="loose")
    assert code_of(e.value) == "oscillator.bad_input"
    sp = O.Spring(10.0, mass=0.01, wound="open")
    o = O.SpringOscillator(sp, 0.05, g=G)
    # pulled down by more than its static stretch on the way back up the tension falls to zero: refused, with the time
    with pytest.raises(ValueError) as e:
        o.run(2.0, displacement=-1.2 * o.static_stretch)
    assert code_of(e.value) == "oscillator.spring_slack" and 0 < e.value.data["t"] < o.period
    # the same close-wound with F₀ = 0: its coils close there (the other code), at the same time
    oc = O.SpringOscillator(O.Spring(10.0, mass=0.01), 0.05, g=G)
    with pytest.raises(ValueError) as e2:
        oc.run(2.0, displacement=-1.2 * o.static_stretch)
    assert code_of(e2.value) == "oscillator.coils_closed" and e2.value.data["t"] == pytest.approx(e.value.data["t"])
    # a start beyond the zero tension
    with pytest.raises(ValueError) as e:
        o.run(1.0, displacement=+1.5 * o.static_stretch)
    assert code_of(e.value) == "oscillator.spring_slack" and e.value.data["t"] == 0.0


def test_a_quadratic_drag_s_loss_per_period():
    """(16/3)·c·X/M against the quadrature of c|v|³ over a period of X sin ωt, over M ω² X²/2."""
    c, X, M, w = 0.0046, 0.02, 0.1, 9.3
    t = np.linspace(0.0, 2 * math.pi / w, 200001)
    v = X * w * np.cos(w * t)
    ref = np.trapezoid(c * np.abs(v) ** 3, t) / (0.5 * M * w * w * X * X)
    assert O.quadratic_damping_loss(c, X, M) == pytest.approx(ref, rel=1e-8)
    with pytest.raises(ValueError):
        O.quadratic_damping_loss(c, X, 0.0)
