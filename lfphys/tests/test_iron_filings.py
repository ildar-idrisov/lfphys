# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""lfphys.theories.models.iron_filings (AB3 S29, E-MAG-C) against second methods: the demagnetising factors' integral, the
pendulum's equation integrated step by step, the balance of torques, the pull of a wire's gradient in closed form."""

import math

import numpy as np
import pytest
from scipy.integrate import quad, solve_ivp

from lfphys.codes import code_of
from lfphys.core.em import magnetic_field as mf
from lfphys.theories.models import iron_filings as fi

MU0, G = fi.MU0, 9.80665
F = fi.Filing()


def even(B, direction=0.3):
    return mf.Uniform((B * math.cos(direction), B * math.sin(direction), 0.0))


# --------------------------------------------------------------------------------------------------------------- one rod

@pytest.mark.parametrize("q", [1.0, 1.0004, 1.0006, 1.5, 4.0, 8.0, 50.0])
def test_the_demagnetising_factors(q):
    """N_a = (ab²/2)∫₀^∞ ds/((s + a²)^{3/2}(s + b²)); a sphere 1/3; the sum 1."""
    Na, Nb = fi.demagnetising_factors(q)
    a, b = 1.0, 1.0 / q
    want = quad(lambda t: 0.5 * a * b * b * 2 * t / ((t * t + a * a) ** 1.5 * (t * t + b * b)), 0, np.inf, epsabs=1e-13, epsrel=1e-12, limit=400)[0]
    assert Na == pytest.approx(want, abs=1e-9) and Na + 2 * Nb == pytest.approx(1.0, abs=1e-15)


def _energy(f, B, theta):
    """The energy (J) of the induced moment of a rod at the angle theta from the field B: −(V B²/2µ₀)(cos²/N_a + sin²/N_b)."""
    return -f.volume * B * B / (2 * MU0) * (math.cos(theta) ** 2 / f.Na + math.sin(theta) ** 2 / f.Nb)


@pytest.mark.parametrize("f", [F, fi.Filing(2e-3, 8, 0.5), fi.Filing(0.5e-3, 3, 0.2, 7000.0)])
def test_the_threshold_balances_the_friction(f):
    """At 45° the slope of the energy is the friction's torque µ m g l/4 of a weight spread evenly along the rod."""
    B, d = f.threshold(), 1e-5
    push = (_energy(f, B, math.pi / 4 + d) - _energy(f, B, math.pi / 4 - d)) / (2 * d)
    m = f.density * math.pi / 6 * f.length * (f.length / f.aspect) ** 2
    friction = 2 * quad(lambda s: f.mu * m * G / f.length * s, 0, f.length / 2)[0]
    assert push == pytest.approx(friction, rel=1e-6)
    # and a rod stands up where the field lifts its half against its weight: V(1/N_a − 1/N_b)B∥B⊥/µ₀ = mg l/2
    b = f.threshold() / math.sqrt(f.mu)
    assert not f.stands(b * 0.9999, b) and f.stands(b * 1.0001, -b) and not f.stands(10 * b, 0.0)
    assert f.volume / MU0 * (1 / f.Na - 1 / f.Nb) * b * b == pytest.approx(m * G * f.length / 2, rel=1e-9)


def _flown(f, theta, B, t, v):
    """The free rod's motion from its energy and its moment of inertia m(a² + b²)/5, step by step."""
    m = f.density * f.volume
    inertia = m * ((f.length / 2) ** 2 + (f.length / 2 / f.aspect) ** 2) / 5
    k = f.volume * B * B / (2 * MU0) * (1 / f.Na - 1 / f.Nb) / inertia
    r = solve_ivp(lambda _, y: (y[1], -k * math.sin(2 * y[0])), (0, t), (theta, v), method="DOP853", rtol=1e-12, atol=1e-13)
    return r.y[0, -1]


def test_a_hop_is_a_pendulum():
    """Jacobi's functions against the equation of motion: small and large swings, a whole turn over, spun either way."""
    rng = np.random.default_rng(2)
    n = 0
    for f in (F, fi.Filing(2e-3, 8)):
        for _ in range(60):
            th, B = rng.uniform(-1.57, 1.57), 10 ** rng.uniform(-5, -2)
            v = rng.choice([0.0, 1.0]) * rng.normal() * 10 ** rng.uniform(0, 3)
            x = _flown(f, th, B, 0.02, v)
            n += abs(x) > math.pi
            d = f.hop(th, B, 0.02, v) - x
            assert abs(math.sin(d)) < 1e-6 and -math.pi / 2 < f.hop(th, B, 0.02, v) <= math.pi / 2
    assert n > 5
    assert F.hop(0.4, 0.0, 0.02, 100.0) == pytest.approx(0.4 + 2.0 - math.pi, abs=1e-12)                   # no field: it turns evenly
    assert F.hop(0.4, 0.0, 0.02) == pytest.approx(0.4, abs=1e-14) and F.hop(0.0, 1e-3, 0.02) == 0.0
    assert abs(F.hop(math.pi / 2, 1e-3, 0.02)) == pytest.approx(math.pi / 2, abs=1e-6)                    # across the field: a balance
    w = float(F.rate(5e-4))
    assert F.hop(1e-3, 5e-4, 0.5 * math.pi / w) == pytest.approx(0, abs=1e-8)                             # a quarter period
    for tiny in (1e-3, 1e-5, 1e-6):                                            # nearly across: it lingers, then falls
        for v in (0.0, 1e-3):
            assert abs(math.sin(F.hop(math.pi / 2 - tiny, 5e-3, 0.02, v) - _flown(F, math.pi / 2 - tiny, 5e-3, 0.02, v))) < 1e-5
    many = F.hop(np.pi / 2 - np.geomspace(1e-16, 1, 400), 0.5, 0.02)           # fast and nearly across: no value is lost
    assert np.all(np.abs(many) <= math.pi / 2)
    x = np.array([0.1, 0.2])
    assert F.hop(x, 5e-4, 0.01).shape == (2,)


def test_sliding_on_the_card():
    b = F.threshold()
    x = np.linspace(-1.57, 1.57, 315)
    assert np.array_equal(F.slide(x, 0.999 * b), x) and np.array_equal(F.slide(x, 0.0), x)
    y = F.slide(x, 2 * b)
    e = 0.5 * math.asin(0.25)
    held = np.abs(np.sin(2 * x)) <= 0.25
    assert np.array_equal(y[held], x[held]) and np.all(np.abs(y[~held]) == pytest.approx(e)) and np.all(np.sign(y) == np.sign(x))
    assert np.sum(~held) > 200
    assert np.all(fi.Filing(mu=0.0).slide(x[np.abs(x) > 0.01], 1e-6) == pytest.approx(0, abs=1e-12))


# --------------------------------------------------------------------------------------------------------------- the card

def test_the_throw_is_the_seeds():
    """The stream is numpy's PCG64, raw: the same on every machine; rod i stays rod i."""
    assert fi._fractions([1, 0], 3).tolist() == [0.5118216247002567, 0.9504636963259354, 0.1441596127196338]
    assert not np.any(np.isin(fi._fractions([1, 1], 3000), fi._fractions([1, 0], 3000)))                  # the spins are another stream
    u = fi._fractions([7, 0], 1500).reshape(500, 3)                            # x, y and the angle of every rod
    none = mf.Uniform((0, 0, 0))
    lie = fi.settle(none, 500, seed=7, size=(0.2, 0.1))
    assert lie.X[:, :2] == pytest.approx((u[:, :2] - 0.5) * [0.2, 0.1], abs=1e-15) and lie.angle == pytest.approx(math.pi * (u[:, 2] - 0.5), abs=1e-12)
    hole = mf.Field([none, mf.Filament([(0.02, 0, -1), (0.02, 0, 1)], 0.0, radius=0.02)])               # a rod keeps its own angle if others are
    s = fi.settle(hole, 300, seed=7, size=(0.2, 0.1))                          # thrown anew: with a post through the card
    kept = np.hypot(lie.X[:, 0] - 0.02, lie.X[:, 1]) > 0.02
    assert 10 < np.sum(~kept[:300]) and np.array_equal(s.X, lie.X[kept][:300]) and np.array_equal(s.angle, lie.angle[kept][:300])
    a = fi.settle(even(1e-6), 500, seed=7)
    b = fi.settle(even(5e-3), 1000, 20, spin=5.0, seed=7)
    assert np.array_equal(a.X, b.X[:500])
    assert np.array_equal(b.angle, fi.settle(even(5e-3), 1000, 20, spin=5.0, seed=7).angle)
    c = fi.settle(even(1e-6), 500, seed=8)
    assert not np.any(a.X[:, 0] == c.X[:, 0])
    assert np.all(np.abs(a.X) <= [0.09, 0.06, 0.0]) and np.min(a.X[:, 0]) < -0.08 and np.max(a.X[:, 1]) > 0.05
    big = fi.settle(even(1e-6), 20000, seed=3)
    assert abs(np.mean(big.order)) < 0.02 and abs(np.mean(big.X[:, 0])) < 2e-3
    assert np.std(big.angle) == pytest.approx(math.pi / math.sqrt(12), rel=0.02)


def test_taps_turn_the_rods_along_the_field():
    b = F.threshold()
    weak = [fi.settle(even(0.1 * b), 3000, k) for k in (0, 10, 40, 160)]
    o = [np.mean(s.order) for s in weak]
    assert abs(o[0]) < 0.04 and o[0] + 0.1 < o[1] < o[2] - 0.05 and o[2] < o[3] and o[3] > 0.99
    assert np.all(weak[3].field_angle == pytest.approx(0.3)) and np.median(np.abs(weak[3].angle - 0.3)) < 0.05
    strong = fi.settle(even(3 * b), 3000)                                      # no tap: up to the edge |sin 2θ| = 1/9 only
    th = strong.angle - 0.3
    assert np.max(np.abs(np.sin(2 * th))) == pytest.approx(1 / 9, rel=1e-6)
    spun = fi.settle(even(0.1 * b), 3000, 40, spin=100.0)
    assert np.mean(spun.order) < 0.5 * o[2]                                    # a spin at every tap spoils it


def test_a_tap_is_a_hop_and_a_slide():
    B, d = 4e-4, 0.3
    s0, s2 = fi.settle(even(B, d), 200, 0, hop=0.013), fi.settle(even(B, d), 200, 2, hop=0.013)
    start = 0.5 * np.arctan2(np.sin(2 * (s0.angle - d)), np.cos(2 * (s0.angle - d)))
    th = F.slide(F.hop(F.slide(F.hop(start, B, 0.013), B), B, 0.013), B)
    assert np.sin(s2.angle - d - th) == pytest.approx(np.zeros(200), abs=1e-12)
    none = fi.settle(mf.Uniform((0, 0, 0)), 4000, 1, hop=0.001, spin=50.0)     # without a field: the turns themselves
    turn = none.angle - fi.settle(mf.Uniform((0, 0, 0)), 4000).angle
    turn = 0.5 * np.angle(np.exp(2j * turn))
    assert np.std(turn) == pytest.approx(0.05, rel=0.05) and abs(np.mean(turn)) < 0.004
    r = fi._fractions([1, 1], 2 * 4 * 4000).reshape(4, 2, 4000)                # a normal number for every rod and tap (Box, Muller)
    normal = np.sum(np.sqrt(-2 * np.log(r[:, 0])) * np.cos(2 * math.pi * r[:, 1]), 0)
    four = fi.settle(mf.Uniform((0, 0, 0)), 4000, 4, hop=0.001, spin=50.0).angle - fi.settle(mf.Uniform((0, 0, 0)), 4000).angle
    assert np.sin(four - 0.05 * normal) == pytest.approx(np.zeros(4000), abs=1e-9)
    assert np.std(normal) == pytest.approx(2.0, rel=0.03)                      # four taps, each its own: twice, not four times
    assert np.array_equal(fi.settle(even(B), 200, 3).angle, fi.settle(even(B), 200, 3, hop=0.020, spin=0.0).angle)
    assert not np.array_equal(fi.settle(even(B), 200, 3).angle, fi.settle(even(B), 200, 3, hop=0.030).angle)


def test_the_card_of_a_wire():
    """A wire up through the card: circles; no rod in it; the card turned and moved; the direction of the current does not
    show."""
    w = lambda I: mf.Filament([(0.5, 0.2, -1.0), (0.5, 0.2, 1.0)], I, radius=0.004)                  # noqa: E731
    kw = dict(n=800, taps=60, size=(0.05, 0.04), centre=(0.5, 0.2, 0.0), axes=((0, 1, 0), (-1, 0, 0)))
    s = fi.settle(w(20.0), **kw)
    d = s.X - [0.5, 0.2, 0.0]
    r = np.hypot(d[:, 0], d[:, 1])
    assert np.min(r) > 0.004 and np.all(np.abs(d) <= [0.02, 0.025, 0]) and np.max(np.abs(d[:, 1])) > 0.023
    e = np.cos(s.angle)[:, None] * [0, 1, 0] + np.sin(s.angle)[:, None] * [-1, 0, 0]
    assert np.mean(np.abs(np.sum(e * d, 1)) / r) < 0.1                          # across the radius
    assert np.array_equal(s.order > 0.9, fi.settle(w(-20.0), **kw).order > 0.9)
    assert np.linalg.norm(s.B, axis=1) == pytest.approx(MU0 * 20 / (2 * math.pi * r), rel=1e-3)


def test_how_far_the_picture_reaches():
    """The design's §5.0 (AB3 S29): the order after 30 taps is 1/2 at 43 mm from a wire with 20 A, at 22 mm with half the
    hop; ∝ I, as nothing but B/B₀ and the hop decides below the threshold."""
    for hop, r in ((0.020, 0.0432), (0.010, 0.0216)):
        assert np.mean(fi.settle(even(MU0 * 20 / (2 * math.pi * r)), 20000, 30, hop).order) == pytest.approx(0.5, abs=0.03)
    assert 1e3 * fi.Filing().threshold() == pytest.approx(1.143, abs=0.002)


def test_what_the_rods_leave_out():
    """The pull of a wire's gradient along the card, V k²/(µ₀N_a r³) towards the wire, over the friction; and a field that
    lifts."""
    I, r = 50.0, np.array([0.003, 0.01])
    f = mf.Filament([(0, 0, -100.0), (0, 0, 100.0)], I)
    k = MU0 * I / (2 * math.pi)
    want = k * k / (MU0 * F.Na * r ** 3) / (F.mu * F.density * G)
    X = np.stack([r * 0.6, r * 0.8, 0 * r], -1)
    assert fi.drag(f, X) == pytest.approx(want, rel=1e-5)
    m = mf.Magnet(mf.Cuboid((0.02, 0.02, 0.02), 1.3), (0, 0, 0.0115))          # 1.5 mm above the card's middle
    assert fi.drag(m, (0.004, 0, 0)) == np.inf
    slick = fi.Filing(mu=0.0)                                                  # nothing holds it: it goes where it is pulled at all
    assert fi.drag(even(1e-3), np.zeros((2, 3)), slick).tolist() == [0.0, 0.0] and np.all(np.isinf(fi.drag(f, X, slick)))
    assert fi.drag(even(1e-3), (0, 0, 0)) == 0.0


def test_a_card_on_top_of_a_magnet():
    """Over a magnet the field leaves the card: which rods would stand up is told by its part across the card, how hard one is
    pulled by F = (m·∇)B, m = (V/µ₀)(B∥/N_a + B⊥/N_b); a card along the bar, its axes not the laboratory's."""
    bar = mf.Magnet(mf.Cuboid((0.006, 0.015, 0.06), 0.4))
    e = np.array([(0.0, 1.0, 0.0), (0.0, 0.0, 1.0)])
    s = fi.settle(bar, 800, 0, centre=(0.006, 0, 0), size=(0.06, 0.12), axes=e)
    across, along = s.B[:, 0], np.hypot(s.B[:, 1], s.B[:, 2])
    raised = F.volume / MU0 * (1 / F.Na - 1 / F.Nb) * along * np.abs(across) > F.density * F.volume * G * F.length / 2
    assert np.array_equal(s.stands, raised) and 0.1 < np.mean(raised) < 0.6
    assert np.mean(s.stands != F.stands(along, np.abs(s.B[:, 2]))) > 0.05       # (and not by a part in its plane)
    X = s.X[::20]
    B, h = bar.B(X), 1e-4
    m = F.volume / MU0 * (B * [0, 1, 1] / F.Na + B * [1, 0, 0] / F.Nb)
    grad = np.stack([(8 * (bar.B(X + h * v) - bar.B(X - h * v)) - bar.B(X + 2 * h * v) + bar.B(X - 2 * h * v)) / (12 * h) for v in np.eye(3)], 1)
    force = np.einsum("nj,nji->ni", m, grad)                                   # m_j ∂_j B_i
    held = F.mu * (F.density * F.volume * G - force[:, 0])
    want = np.where(held > 0, np.hypot(force[:, 1], force[:, 2]) / held, np.inf)
    assert np.sum(np.isfinite(want)) > 30 and fi.drag(bar, X, axes=e) == pytest.approx(want, rel=2e-3)


# --------------------------------------------------------------------------------------------------------------- refusals

def test_refusals():
    u = even(1e-3)
    for f in (lambda: fi.Filing(aspect=1.0), lambda: fi.Filing(aspect=0.5), lambda: fi.Filing(mu=-0.1), lambda: fi.demagnetising_factors(0.9),
              lambda: fi.settle(u, 0), lambda: fi.settle(u, 2.5), lambda: fi.settle(u, 10, -1), lambda: fi.settle(u, 10, seed=0.5), lambda: fi.settle(u, 10, seed=-1),
              lambda: fi.settle(u, 10, hop=-1), lambda: fi.settle(u, 10, spin=-1), lambda: fi.settle(u, 10, size=(0, 1)), lambda: fi.settle(u, 10, size=1),
              lambda: fi.settle(u, 10, axes=((1, 0, 0), (1, 0, 0))), lambda: fi.settle(u, 10, axes=(1, 2)), lambda: fi.settle(u, 10, filing=3),
              lambda: fi.settle(u, 10, g=-1), lambda: fi.drag(u, (0, 0, 0), g=-1), lambda: F.threshold(-1.0), lambda: F.slide(0.3, 1e-3, -1.0), lambda: F.stands(1.0, 1.0, -1.0)):
        with pytest.raises(ValueError) as e:
            f()
        assert code_of(e.value) == "filings.bad_input"
    for f in (lambda: fi.Filing(0), lambda: fi.Filing(density=math.nan), lambda: fi.settle(None), lambda: fi.settle(u, "many"), lambda: fi.settle(u, centre=1), lambda: fi.drag(u, (0, 0)),
              lambda: fi.settle(u, 10, g=math.nan), lambda: fi.drag(u, (0, 0, 0), g=math.nan), lambda: F.threshold(math.inf), lambda: F.stands(1.0, 1.0, "g")):
        with pytest.raises(ValueError) as e:
            f()
        assert code_of(e.value) == "magnetics.bad_input"
    with pytest.raises(ValueError) as e:
        fi.settle(mf.Magnet(mf.Cuboid((0.1, 0.1, 0.1), 1.0)), 10, size=(0.05, 0.05))
    assert code_of(e.value) == "filings.no_room"
