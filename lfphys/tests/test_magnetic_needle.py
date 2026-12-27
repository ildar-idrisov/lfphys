# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""lfphys.theories.models.magnetic_needle (AB3 S29, E-MAG-C) against closed forms: the torque under an endless wire (a logarithm),
the pendulum's period by K(k), the work of the friction, the damped oscillator, the time between stops by quadrature; and the
numbers of Oersted's experiment in the Earth's field of core.em.geomagnetic."""

import math

import numpy as np
import pytest
from scipy.integrate import quad
from scipy.optimize import brentq
from scipy.special import ellipk

from lfphys.codes import code_of
from lfphys.core.em import magnetic_field as mf
from lfphys.core.em.geomagnetic import earth_field
from lfphys.theories.models import magnetic_needle as nd

DEG = 180 / math.pi
H = 16.65e-6
N = nd.Needle(0.050)
EARTH = mf.Uniform((0, H, 0))


def wire(I, h, length=0.40, turn=0.0, back=None):
    """A straight rod over the needle by h, turned by ``turn`` from the meridian to the east; ``back``: its return lead."""
    e, o = np.array([math.sin(turn), math.cos(turn), 0.0]), np.array([math.cos(turn), -math.sin(turn), 0.0])
    a, b = [0, 0, h] - 0.5 * length * e, [0, 0, h] + 0.5 * length * e
    path = [a, b] if back is None else [a, b, b + np.dot(back, [o, e, [0, 0, 1]]), a + np.dot(back, [o, e, [0, 0, 1]])]
    return mf.Filament(path, I, closed=back is not None, radius=0.002)


def endless(I, h, L, phi):
    """The torque per moment (T, to the east) on a rhombic needle of the length L under an endless wire along the meridian:
    τ = −(2µ₀Ih/πL²) cos φ ln(1 + (L sin φ/2h)²)/sin²φ (∫ s ds/(s² sin²φ + h²) over a half, twice)."""
    s = np.sin(phi)
    return -2 * mf.MU0 * I * h / (math.pi * L * L) * np.cos(phi) * np.log1p((0.5 * L * s / h) ** 2) / s ** 2


# --------------------------------------------------------------------------------------------------------------- the torque

def test_the_needles_numbers():
    n = nd.Needle(0.1, M=2e5, density=8000.0)
    m, I = 2e5, 8000.0 * 0.1 ** 2 / 24                                          # per volume: ∫ρ s² over a rhombus = ρL²/24
    s = np.linspace(-0.5, 0.5, 200001)
    assert np.trapezoid(s * s * 2 * (1 - 2 * abs(s)), s) == pytest.approx(1 / 24, rel=1e-6)
    assert n.ratio == pytest.approx(m / I, rel=1e-12)
    assert n.period(2e-5) == pytest.approx(2 * math.pi * math.sqrt(I / (m * 2e-5)), rel=1e-12)
    p = nd.Pivot.holding(math.radians(1.3), H)
    assert p.torque_per_moment == pytest.approx(H * math.sin(1.3 / DEG), rel=1e-14) and p.dead_band(H) * DEG == pytest.approx(1.3)
    assert p.dead_band(0.5 * p.torque_per_moment) == math.pi


def test_an_even_field():
    """τ = B_h sin(φ_B − φ), whatever stands upright in B; north to east is counted up."""
    b, a = 3e-5, 0.7
    t = nd.torque(N, mf.Uniform((b * math.sin(a), b * math.cos(a), -4e-5)))
    x = np.linspace(-7, 7, 101)
    assert t(x) == pytest.approx(b * np.sin(a - x), abs=1e-13 * b * 10)
    assert t(0.2) == pytest.approx(b * math.sin(a - 0.2), rel=1e-12) and t.slope(0.2) == pytest.approx(-b * math.cos(a - 0.2), rel=1e-12)
    assert t.work(0.1, 9.0) == pytest.approx(b * (math.cos(a - 9.0) - math.cos(a - 0.1)), rel=1e-12)
    assert t.largest == pytest.approx(b, rel=1e-6) and nd.Torque(N, [-1e-5, 2e-6]).largest == pytest.approx(1.2e-5, rel=1e-9)
    e = nd.deflections(N, t)
    assert [(q.angle, q.stable) for q in e] == [(pytest.approx(a - math.pi), False), (pytest.approx(a), True)]
    assert e[1].stiffness == pytest.approx(b, rel=1e-12)
    assert nd.deflections(N, mf.Uniform((0, 0, 1e-5))) == []
    t = nd.Torque(N, [2e-6, 1e-5 + 3e-6j, 1e-6j])                              # any series: 2 + 10 cos φ − 3 sin φ − sin 2φ
    assert t(0.4) == pytest.approx(1e-6 * (2 + 10 * math.cos(0.4) - 3 * math.sin(0.4) - math.sin(0.8)), rel=1e-12)
    assert t.work(-1.0, 2.5) == pytest.approx(quad(t, -1.0, 2.5, epsabs=1e-18)[0], rel=1e-10)


@pytest.mark.parametrize("L,h", [(0.05, 0.03), (0.1, 0.02), (0.1, -0.05), (0.1, 0.004)])
def test_under_an_endless_wire(L, h):
    t = nd.torque(nd.Needle(L), wire(5.0, h, 20000.0))
    x = np.linspace(0.02, 3.1, 60)
    want = endless(5.0, h, L, x)
    assert t(x) == pytest.approx(want, abs=1e-9 * np.max(np.abs(want)))
    assert t(-x) == pytest.approx(want, abs=1e-9 * np.max(np.abs(want)))
    if h > 0:                                                                  # a wire over it, the current to the north: north pole west
        assert t(0.0) == pytest.approx(-mf.MU0 * 5.0 / (2 * math.pi * h), rel=1e-6) and t(0.3) < 0
    d = 1e-5
    assert t.slope(0.7) == pytest.approx((t(0.7 + d) - t(0.7 - d)) / (2 * d), rel=1e-6)
    assert t.work(0.3, 2.0) == pytest.approx(quad(t, 0.3, 2.0, epsabs=1e-16)[0], rel=1e-9)


def test_a_field_without_symmetry():
    """A coil beside the needle: τ from the definition, −∫λ(s) s (u × B)_z ds, by another quadrature; a pivot off the origin."""
    from lfphys.core.em.induction import Winding
    f = mf.Field([mf.Coil(Winding("circle", 0.03, 0.0, 0.02, 100), 0.3, (0.07, 0.02, 0.03), (0.3, 1.0, 0.4)), EARTH])
    at = np.array([0.01, 0.02, -0.01])
    t = nd.torque(N, f, at)

    def g(s, p):
        u = np.array([math.sin(p), math.cos(p), 0.0])
        B = f.B(at + s * u)
        return -4 / N.length ** 2 * abs(s) * (u[0] * B[1] - u[1] * B[0])
    for p in (0.3, 2.0, -1.2):
        want = quad(g, -0.025, 0, args=(p,))[0] + quad(g, 0, 0.025, args=(p,))[0]
        assert t(p) == pytest.approx(want, rel=1e-8)


# ------------------------------------------------------------------------------------------------------------------- at rest

def test_the_deflection_under_a_wire():
    """H sin φ = the logarithm: the root of the closed form; the wire over it and the current to the north turn it to the west,
    under it or reversed to the east; a long needle turns less than a point."""
    for L in (0.05, 0.1):
        n = nd.Needle(L)
        for I in (1.0, 5.0):
            x = brentq(lambda p: -H * math.sin(p) + endless(I, 0.03, L, p), -1.55, -1e-3, xtol=1e-14)
            assert nd.tapped(n, mf.Field([EARTH, wire(I, 0.03, 2000.0)])) == pytest.approx(x, abs=1e-8)
            assert nd.tapped(n, mf.Field([EARTH, wire(I, -0.03, 2000.0)])) == pytest.approx(-x, abs=1e-8)
            assert nd.tapped(n, mf.Field([EARTH, wire(-I, 0.03, 2000.0)])) == pytest.approx(-x, abs=1e-8)
            assert abs(x) < math.atan(mf.MU0 * I / (2 * math.pi * 0.03 * H))


def test_the_bands_of_rest():
    q = nd.Pivot(0.2 * H)
    a = math.asin(0.2)
    r = nd.rests(N, EARTH, q)
    assert [(b.lo, b.hi, b.stable) for b in r] == [(pytest.approx(-a), pytest.approx(a), True), (pytest.approx(math.pi - a), pytest.approx(math.pi + a), False)]
    assert [(b.lo, b.stable) for b in nd.rests(N, EARTH, nd.Pivot())] == [(pytest.approx(0, abs=1e-12), True)]
    for turn in (0.05, -0.05):                                                 # the band about south passes ±π from either side
        south = nd.rests(N, mf.Uniform((H * math.sin(turn), H * math.cos(turn), 0)), q)[1]
        assert (south.lo, south.hi) == (pytest.approx(math.pi + turn - a), pytest.approx(math.pi + turn + a))
        assert len(south.equilibria) == 1 and not south.stable
    whole, = nd.rests(N, EARTH, nd.Pivot(1.01 * H))
    assert whole.hi - whole.lo == pytest.approx(2 * math.pi) and len(whole.equilibria) == 2
    f = mf.Field([EARTH, wire(3.0, 0.03)])
    t = nd.torque(N, f)
    for b in nd.rests(N, f, q):
        assert abs(t(b.lo)) == pytest.approx(0.2 * H, rel=1e-9) and abs(t(b.hi)) == pytest.approx(0.2 * H, rel=1e-9)
        assert abs(t(0.5 * (b.lo + b.hi))) < 0.2 * H < min(abs(t(b.lo - 0.01)), abs(t(b.hi + 0.01)))


def test_a_tapped_needle_goes_where_the_torque_points():
    assert nd.tapped(N, EARTH, 3.0) == pytest.approx(0, abs=1e-9)
    assert nd.tapped(N, EARTH, -3.0) == pytest.approx(0, abs=1e-9)
    assert nd.tapped(N, EARTH, 3.5) == pytest.approx(2 * math.pi)             # past south it goes on round
    assert nd.tapped(N, EARTH, math.pi) == pytest.approx(2 * math.pi)         # exactly at the top: eastwards, by convention
    assert nd.tapped(N, mf.Uniform((0, 0, 1.0)), 0.4) == 0.4
    for I in (0.0, 1.0, 3.0, -4.0):                                           # where it is at rest it stays
        f = nd.torque(N, mf.Field([EARTH, wire(I, 0.03)]))
        x = nd.tapped(N, f, 0.1)
        for off in (0.0, 1e-14, -1e-14):
            assert nd.tapped(N, f, x + off) == pytest.approx(x, abs=1e-9)
        for turns in (2 * math.pi, -2 * math.pi):
            assert nd.tapped(N, f, x + turns) == pytest.approx(x + turns, abs=1e-9)


def test_across_the_meridian():
    """A wire laid exactly across: with the current one way north stays the only rest, the other way it stops being stable at a
    current above that of a point needle; between them the needle has rests on both sides."""
    f = lambda I: mf.Field([EARTH, wire(I, 0.03, turn=math.pi / 2)])                          # noqa: E731
    assert [(round(e.angle * DEG), e.stable) for e in nd.deflections(N, f(3.0))] == [(0, True), (180, False)]
    e = nd.deflections(N, f(-3.0))
    assert [q.stable for q in e] == [True, False, True, False, True, False] and e[0].angle == pytest.approx(-e[4].angle, abs=1e-9)
    assert [(round(q.angle * DEG), q.stable) for q in nd.deflections(N, f(-5.0))] == [(0, False), (180, True)]
    critical = brentq(lambda I: nd.torque(N, f(-I)).slope(0.0), 2, 5)
    assert 2 * math.pi * 0.03 * H / mf.MU0 * 1.2 < critical < 2 * math.pi * 0.03 * H / mf.MU0 * 1.5


# ------------------------------------------------------------------------------------------------------------------ in time

def test_a_free_needle_is_a_pendulum():
    """Period (2/π) K(sin(φ₀/2)) T₀ and a constant energy; thrown over the top it goes round."""
    r = nd.swing(N, EARTH, math.radians(60), duration=20.0, rtol=1e-12)
    T0 = N.period(H)
    times = [t for t, _ in r.turns]
    assert np.diff(times)[1::2] + np.diff(times)[:-1:2] == pytest.approx(2 / math.pi * ellipk(0.25) * T0, rel=1e-9)
    assert [a * DEG for _, a in r.turns[:2]] == pytest.approx([-60, 60], abs=1e-6) and r.rest is None
    w0 = 2.2 * math.sqrt(N.ratio * H)                                          # a pendulum turns over from 2 on
    r = nd.swing(N, EARTH, 0.0, rate0=w0, duration=10.0)
    t = np.linspace(0, 10, 501)
    phi, w = r.at(t, rate=True)
    assert not r.turns and phi[-1] > 2 * math.pi
    assert 0.5 * w * w - N.ratio * H * np.cos(phi) == pytest.approx(0.5 * w0 ** 2 - N.ratio * H, rel=1e-7)
    over = (2.2 ** 2 - 4) / 2                                                  # what is left at the top, over the largest torque
    assert r.margin == pytest.approx(over, rel=1e-3)


def test_dry_friction_takes_its_work_at_every_swing():
    """Between two stops the field's work is the friction's, τ_pivot |Δφ|; the time between them by quadrature of the energy; it
    ends at the first stop inside the band."""
    q = 0.0227 * H
    r = nd.swing(N, mf.Field([EARTH, wire(3.0, 0.03)]), 0.0, nd.Pivot(q))
    tau = nd.torque(N, mf.Field([EARTH, wire(3.0, 0.03)]))
    stops = [(0.0, 0.0), *r.turns]
    assert len(stops) > 20 and r.rest == stops[-1][1] and r.rest_time == stops[-1][0]
    for (_, a), (_, b) in zip(stops, stops[1:]):
        assert tau.work(a, b) == pytest.approx(q * abs(b - a), rel=1e-7)
    assert all(abs(tau(a)) > q for _, a in stops[:-1]) and abs(tau(r.rest)) < q
    (_, a), (_, b) = stops[0], stops[1]                                       # φ = middle + half sin u: both ends' roots go
    mid, half = 0.5 * (a + b), 0.5 * (b - a)

    def g(u):
        p = mid + half * math.sin(u)
        return abs(half) * math.cos(u) / math.sqrt(2 * N.ratio * max(tau.work(a, p) - q * abs(p - a), 1e-300))
    assert stops[1][0] == pytest.approx(quad(g, -math.pi / 2 + 1e-7, math.pi / 2 - 1e-7, limit=200)[0], rel=1e-5)
    assert r.margin == pytest.approx(min(abs(abs(tau(a)) - q) for _, a in stops) / tau.largest, rel=1e-9)


def test_viscous_damping():
    """Small swings: φ₀ e^{−kt/2}(cos wt + (k/2w) sin wt)."""
    k, a = 0.4, 1e-4
    r = nd.swing(N, EARTH, a, viscous=k, duration=10.0, rtol=1e-12)
    w = math.sqrt(N.ratio * H - k * k / 4)
    t = np.linspace(0, 10, 101)
    assert r.at(t) == pytest.approx(a * np.exp(-0.5 * k * t) * (np.cos(w * t) + 0.5 * k / w * np.sin(w * t)), abs=1e-6 * a)


def test_the_run_is_whole():
    p = nd.Pivot(0.02 * H)
    f = mf.Field([EARTH, wire(3.0, 0.03)])
    r = nd.swing(N, f, 0.0, p)
    for t, a in r.turns:
        assert r.at(t) == pytest.approx(a, abs=1e-9) and abs(r.at(t, rate=True)[1]) < 1e-9
    assert np.all(r.at(np.linspace(r.rest_time, r.end, 20)) == r.rest) and r.end == 120.0
    x = r.at(np.arange(0, 120, 0.05))
    assert x[0] == 0.0 and np.max(np.abs(np.diff(x))) < 0.5
    cut = nd.swing(N, f, 0.0, p, duration=5.0)
    assert cut.rest is None and cut.at(5.0) == pytest.approx(r.at(5.0), abs=1e-7)
    still = nd.swing(N, f, r.rest, p)
    assert still.rest == r.rest and still.rest_time == 0.0 and still.at(3.0) == r.rest
    fine = nd.swing(N, f, 0.0, p, rtol=1e-12)
    assert fine.rest == pytest.approx(r.rest, abs=1e-7) and fine.margin == pytest.approx(r.margin, abs=1e-7)
    nothing = nd.swing(N, mf.Uniform((0, 0, 0)), 0.3, p)
    assert nothing.rest == 0.3 and nothing.margin == math.inf and nd.swing(N, mf.Uniform((0, 0, 0)), 0.3).rest == 0.3


def test_the_margin_of_a_tie():
    """Let go without friction exactly at the unstable equilibrium the needle rests there: a tie, margin 0; beside it the margin
    says how far; at the stable one nothing is to be decided; a pivot that holds it is a decision with its own margin."""
    top = nd.swing(N, EARTH, math.pi, duration=2.0)
    assert top.rest == math.pi and top.margin == 0.0
    assert nd.swing(N, EARTH, math.pi - 1e-3, duration=2.0).margin == pytest.approx(1e-3, rel=1e-3)
    assert nd.swing(N, EARTH, 0.0, duration=2.0).margin == math.inf
    assert nd.swing(N, EARTH, math.pi, nd.Pivot(0.02 * H), duration=2.0).margin == pytest.approx(0.02, rel=1e-6)
    assert nd.swing(N, EARTH, 0.0, nd.Pivot(0.02 * H), duration=2.0).margin == pytest.approx(0.02, rel=1e-6)


# ---------------------------------------------------------------------------------------------------- Oersted's bench (S29)

def test_oersteds_bench():
    """The design's §5.3 part 1 (AB3 S29): LD's rod of 40 cm, its leads 0.5 m aside, Moscow and Nicosia on 2026.0."""
    h = {"Moscow": earth_field(55.75, 37.62, 150.0, 2026.0)["H"], "Nicosia": earth_field(35.17, 33.36, 150.0, 2026.0)["H"]}
    aside = (0.5, 0, 0)

    def bench(I, d, place="Moscow", back=aside, turn=0.0):
        return mf.Field([mf.Uniform((0, h[place], 0)), wire(I, d, back=back, turn=turn)])
    table = [("Moscow", 0.05, 0.03, (20.75, 35.38, 45.42, 58.00)), ("Moscow", 0.1, 0.03, (19.06, 30.66, 38.64, 49.51)),
             ("Nicosia", 0.05, 0.03, (12.92, 23.83, 32.51, 44.99)), ("Moscow", 0.05, 0.1, (6.02, 11.91, 17.53, 27.68))]
    for place, L, d, want in table:
        assert [-DEG * nd.tapped(nd.Needle(L), bench(I, d, place)) for I in (1, 2, 3, 5)] == pytest.approx(want, abs=0.006)
    assert -DEG * nd.tapped(N, bench(3, 0.03, back=(0.01, 0, 0))) == pytest.approx(6.69, abs=0.006)
    assert -DEG * nd.tapped(N, bench(3, 0.03, back=(0, 0, -0.085))) == pytest.approx(58.32, abs=0.006)
    p = nd.Pivot.holding(math.radians(1.3), h["Moscow"])
    r, = (b for b in nd.rests(N, bench(-3, 0.03), p) if b.stable)
    assert (DEG * r.lo, DEG * r.hi) == (pytest.approx(44.6, abs=0.06), pytest.approx(46.2, abs=0.06))
    run = nd.swing(N, bench(3, 0.03), 0.0, p)
    assert (run.turns[0][0], DEG * run.turns[0][1]) == (pytest.approx(1.06, abs=0.006), pytest.approx(-92.2, abs=0.06))
    assert (run.rest_time, DEG * run.rest) == (pytest.approx(28.56, abs=0.01), pytest.approx(-45.85, abs=0.01))
    off = math.radians(92)                                                     # across, 2° off, the current to the west
    assert DEG * nd.swing(N, bench(-3, 0.03, turn=off), 0.0, p).rest == pytest.approx(-10.2, abs=0.06)
    assert DEG * nd.tapped(N, bench(-3, 0.03, turn=off)) == pytest.approx(-130.1, abs=0.06)
    assert DEG * nd.swing(N, bench(-5, 0.03, turn=off), 0.0, p).rest == pytest.approx(-175.5, abs=0.06)


# --------------------------------------------------------------------------------------------------------------- refusals

def test_refusals():
    p = nd.Pivot(1e-7)
    t = nd.torque(N, EARTH)
    run = nd.swing(N, EARTH, 0.5, p, duration=3.0)
    for f in (lambda: nd.Pivot(-1e-9), lambda: nd.Pivot.holding(-0.1, H), lambda: nd.Pivot.holding(2.0, H), lambda: nd.torque(1, EARTH), lambda: nd.torque(nd.Needle(0.1), t),
              lambda: nd.rests(N, EARTH, 1e-7), lambda: nd.swing(N, EARTH, 0.0, 1e-7), lambda: nd.swing(N, EARTH, viscous=-1), lambda: nd.swing(N, EARTH, rtol=1.0),
              lambda: run.at(3.1), lambda: run.at(-0.1), lambda: run.at(math.nan)):
        with pytest.raises(ValueError) as e:
            f()
        assert code_of(e.value) == "needle.bad_input"
    for f in (lambda: nd.Needle(0), lambda: nd.Needle(0.05, M=-1), lambda: nd.Needle(0.05, density=math.inf), lambda: nd.Pivot("x"), lambda: nd.torque(N, None), lambda: nd.torque(N, EARTH, (0, 0)),
              lambda: nd.swing(N, EARTH, math.nan), lambda: nd.swing(N, EARTH, duration=0), lambda: N.period(-1), lambda: nd.tapped(N, EARTH, None)):
        with pytest.raises(ValueError) as e:
            f()
        assert code_of(e.value) == "magnetics.bad_input"
    with pytest.raises(ValueError) as e:                                      # a wire through the needle
        nd.torque(N, wire(1.0, 0.0, turn=0.3))
    assert code_of(e.value) == "magnetics.on_current"
    with pytest.raises(RuntimeError) as e:
        nd.torque(N, mf.Filament([[0.0251, 0, -1], [0.0251, 0, 1]], 5.0))
    assert code_of(e.value) == "needle.no_convergence"
