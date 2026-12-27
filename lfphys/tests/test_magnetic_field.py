# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""core.em.magnetic_field and the closed forms of B in core.em.induction (AB3 step E-MAG-A): each against a closed form
written here on its own, 40-digit arithmetic or a second method (Biot–Savart over chords, magnetic charges, I dΨ/dz,
Newton's third law), with tolerances far above round-off and far below a changed sign, factor 2 or unit."""

import itertools
import json
import math
import time
import tracemalloc

import mpmath as mp
import numpy as np
import pytest

from lfphys.codes import code_of, data_of
from lfphys.core.em import induction as ind
from lfphys.core.em import magnetic_field as mf

MU0 = ind.MU0
K = MU0 / (4 * math.pi)
O = np.zeros(3)


def rel(a, b):
    """The largest |a − b|/|b| over vectors."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    return float(np.max(np.linalg.norm(a - b, axis=-1) / np.linalg.norm(b, axis=-1)))


def raises(code, f, *a, **k):
    with pytest.raises((ValueError, RuntimeError)) as e:
        f(*a, **k)
    assert code_of(e.value) == code, e.value
    return e.value


def biot_savart(points, X, current=1.0, n=24):
    """B of a polyline by Gauss–Legendre on every segment (the test's own Biot–Savart)."""
    x, w = np.polynomial.legendre.leggauss(n)
    P = np.asarray(points, float)
    X = np.atleast_2d(np.asarray(X, float))
    a, d = P[:-1], np.diff(P, axis=0)
    out = np.zeros(X.shape)
    for xi, wi in zip(0.5 * (x + 1), 0.5 * w):
        r = X[:, None, :] - (a + xi * d)
        out += wi * np.sum(np.cross(d, r) / np.linalg.norm(r, axis=-1)[..., None] ** 3, axis=1)
    return K * current * out


def charges(m, X, n=40, cuts=3):
    """B of a magnet from its surface charges by plain Gauss–Legendre, plus µ₀M inside."""
    x, w = np.polynomial.legendre.leggauss(n)
    U = np.stack(np.meshgrid(0.5 * (x + 1), 0.5 * (x + 1), indexing="ij"), -1).reshape(-1, 2)
    W = np.outer(0.5 * w, 0.5 * w).ravel() / cuts ** 2
    out = np.zeros(X.shape)
    for p in m.patches():
        for ij in itertools.product(range(cuts), repeat=2):
            Y, q = p.f((U + ij) / cuts)
            for k, x_ in enumerate(X):
                r = x_ - Y
                out[k] += (q * W) @ (r / np.linalg.norm(r, axis=1)[:, None] ** 3)
    return K * out + np.where(m.inside(X)[:, None], MU0 * m.moment / m.body.volume, 0.0)


# ------------------------------------------------------------------------------------------------ straight wires

def _segment_mp(a, b, x):
    with mp.workdps(40):
        a, b, x = ([mp.mpf(float(t)) for t in v] for v in (a, b, x))
        r1, r2 = [p - q for p, q in zip(x, a)], [p - q for p, q in zip(x, b)]
        n1, n2 = mp.sqrt(sum(t * t for t in r1)), mp.sqrt(sum(t * t for t in r2))
        c = (r1[1] * r2[2] - r1[2] * r2[1], r1[2] * r2[0] - r1[0] * r2[2], r1[0] * r2[1] - r1[1] * r2[0])
        k = mp.mpf(MU0) / (4 * mp.pi) * (n1 + n2) / (n1 * n2 * (n1 * n2 + sum(p * q for p, q in zip(r1, r2))))
        return np.array([float(k * t) for t in c])


@pytest.mark.parametrize("a,b,x", [
    ((0, 0, -1), (0, 0, 1), (0.3, 0.2, 0.4)), ((0, 0, -1), (0, 0, 1), (1e-7, 0, 0.25)),          # beside the wire
    ((0, 0, -1), (0, 0, 1), (1e4, 2e4, 3e4)), ((0.1, 0.2, 0.3), (0.4, 0.5, 0.9), (1e6, -1e6, 1e6)),        # far away
    ((0, 0, -1), (0, 0, 1), (1e-6, 0, 3.0))])                                                    # nearly on its line
def test_segment_against_40_digits(a, b, x):
    a, b, x = (np.array(v, float) for v in (a, b, x))
    assert rel(ind.segment_B(a, b, x), _segment_mp(a, b, x)) < 1e-12


def test_long_wire_and_the_right_hand_rule():
    """I along +z, a point on +x: B = +µ₀I/(2πr) ŷ."""
    w = mf.Filament([[0, 0, -1e4], [0, 0, 1e4]], 5.0)
    assert np.allclose(w.B((0.02, 0, 0)), [0, MU0 * 5 / (2 * math.pi * 0.02), 0], rtol=1e-11, atol=1e-18)
    assert rel(w.B((0, 0.02, 7.0)), [-MU0 * 5 / (2 * math.pi * 0.02), 0, 0]) < 1e-9
    short = mf.Filament([[0, 0, -0.2], [0, 0, 0.2]], 1.0).B((0.1, 0, 0))[1] / (MU0 / (2 * math.pi * 0.1))
    assert short == pytest.approx(0.4 / math.hypot(0.4, 0.2), rel=1e-13)               # L/√(L² + 4d²)


def test_polyline_open_closed_and_dropped_segments():
    P = np.array([[0.1, 0.2, 0.0], [0.4, -0.1, 0.2], [0.4, -0.1, 0.2], [-0.3, 0.2, 0.5], [0.0, 0.6, -0.4]])
    X = np.array([[1.0, 0.4, 0.3], [-0.6, -0.9, 0.2], [0.1, 0.1, 1.5]])
    Q = P[[0, 1, 3, 4]]
    assert rel(mf.Filament(P, 2.5).B(X), biot_savart(Q, X, 2.5)) < 1e-10
    closed = mf.Filament(P, 2.5, closed=True)
    assert rel(closed.B(X), biot_savart(np.vstack([Q, Q[:1]]), X, 2.5)) < 1e-10
    assert closed.length == pytest.approx(np.sum(np.linalg.norm(np.diff(np.vstack([Q, Q[:1]]), axis=0), axis=1)))
    many = np.random.default_rng(0).normal(size=(3, 50, 3)) + 2.0                      # any shape in, the same out
    assert closed.B(many).shape == (3, 50, 3) and np.array_equal(closed.B(many)[1, 7], closed.B(many[1, 7]))


def test_filament_refuses_its_own_wire():
    w = mf.Filament([[0, 0, 0], [0, 0, 1]], 1.0, radius=1e-3)
    e = raises("magnetics.on_current", w.B, [[1, 0, 0], [0.5e-3, 0, 0.5]])
    assert data_of(e)["x"] == 0.5e-3 and data_of(e)["z"] == 0.5
    b = w.B([[1, 0, 0], [0.5e-3, 0, 0.5], [1e-3, 0, 0.5]], "nan")                      # the surface itself has a value
    assert np.isnan(b[1]).all() and np.isfinite(b[[0, 2]]).all()
    assert b[2][1] == pytest.approx(MU0 / (2 * math.pi * 1e-3), rel=1e-5)
    thin = mf.Filament([[0, 0, 0], [0, 0, 1]])
    raises("magnetics.on_current", thin.B, (0, 0, 0.3))
    assert np.array_equal(thin.B((0, 0, 1.5)), O)                                      # on the line beyond an end: 0
    assert w.inside((0, 0, 0.5)) and not w.inside((0.01, 0, 0.5))
    raises("magnetics.bad_input", mf.Filament, [[0, 0, 0], [0, 0, 0]])
    raises("magnetics.bad_input", mf.Filament, [[0, 0, 0]])
    raises("magnetics.bad_input", mf.Filament, [[0, 0, 0], [0, 0, math.nan]])
    raises("magnetics.bad_input", w.B, (math.nan, 0, 0))
    raises("magnetics.bad_input", w.B, (0, 0))


# ------------------------------------------------------------------------------------------- loops, sheets, windings

def _loop_mp(R, r, z):
    """(B_r, B_z) of 1 A by the usual closed form in 40 digits."""
    with mp.workdps(40):
        R, r, z = mp.mpf(float(R)), mp.mpf(float(r)), mp.mpf(float(z))
        D, d = (R + r) ** 2 + z * z, (R - r) ** 2 + z * z
        m = 4 * R * r / D
        k, e = mp.ellipk(m), mp.ellipe(m)
        c = mp.mpf(MU0) / (2 * mp.pi * mp.sqrt(D))
        Br = c * z / r * (-k + (R * R + r * r + z * z) / d * e) if r else mp.mpf(0)
        return float(Br), float(c * (k + (R * R - r * r - z * z) / d * e))


@pytest.mark.parametrize("r,z", [(0.03, 0.02), (1e-9, 0.02), (0.0, 0.05), (0.03, 0.0), (0.05, 1e-6), (0.0500001, 0.0),
                                 (0.39, 0.05), (0.41, 0.05), (3.0, 40.0), (1e4, 2e3)])
def test_loop_against_40_digits(r, z):
    b, ref = np.array(ind.loop_B(0.05, r, z, 1.0)), np.array(_loop_mp(0.05, r, z))
    assert np.max(np.abs(b - ref)) < 1e-12 * np.linalg.norm(ref)
    if ref[0]:
        assert b[0] == pytest.approx(ref[0], rel=1e-11, abs=0)                  # B_r keeps its own digits near the axis


def test_loop_against_a_polygon_and_its_sense():
    n = 4000
    f = 2 * math.pi * np.arange(n + 1) / n
    R = 0.05 * (1 + (math.pi / n) ** 2 / 3)                     # the inscribed polygon of the same dipole (to 1/n⁴)
    P = np.stack([R * np.cos(f), R * np.sin(f), 0 * f], -1)
    X = np.array([[0.02, 0.01, 0.03], [0.1, -0.05, 0.02]])
    c = mf.Coil(ind.Winding("circle", 0.05, 0.0, 0.0, 1.0), 3.0)
    assert rel(c.B(X), biot_savart(P, X, 3.0, n=2)) < 1e-6
    assert c.B(O)[2] == pytest.approx(MU0 * 3.0 / (2 * 0.05), rel=1e-14)        # counter-clockwise current: B along +z


def test_sheet_against_its_axis_and_against_loops():
    a, h = 0.04, 0.15
    for z in (0.0, 0.05, 0.075, 0.2, 5.0):
        zp, zm = z + h / 2, z - h / 2
        axis = 0.5 * (zp / math.hypot(a, zp) - zm / math.hypot(a, zm))
        assert ind.sheet_B(a, h, 0.0, z)[1] == pytest.approx(axis, rel=1e-9 if z == 5.0 else 1e-13)
        assert ind.sheet_B(a, h, 0.0, z)[0] == 0.0
    x, w = np.polynomial.legendre.leggauss(80)
    for r, z in ((0.02, 0.03), (0.0399, 0.09), (0.06, 0.0), (0.3, 0.4), (0.7, 0.8)):
        loops = sum(0.5 * wi * np.array(ind.loop_B(a, r, z - 0.5 * h * xi, h / MU0)) for xi, wi in zip(x, w))
        assert np.max(np.abs(np.array(ind.sheet_B(a, h, r, z)) - loops)) < 1e-12 * np.linalg.norm(loops)
    inside, outside = (ind.sheet_B(a, h, a * (1 + s * 1e-9), 0.02)[1] for s in (-1, 1))
    assert inside - outside == pytest.approx(1.0, abs=1e-7)                     # the sheet's jump: µ₀K = 1 T
    assert ind.sheet_B(a, h, a, 0.02)[1] == pytest.approx(0.5 * (inside + outside), abs=1e-7)


def test_no_value_beside_a_loop_is_lost():
    """Within 10⁻¹⁶ … 10⁻³ of the radius from the wire 4Rr/D rounds to 1 or above: every B stays finite."""
    rng = np.random.default_rng(3)
    e = 10 ** rng.uniform(-15.5, -3, 20000)
    r, z = 0.0015 * (1 + rng.choice([-1, 1], e.size) * e), 0.0015 * rng.choice([0, 1], e.size) * e[::-1]
    off = (r != 0.0015) | (z != 0)
    assert np.isfinite(ind.loop_B(0.0015, r[off], z[off])).all()


def _thick_axis(a1, a2, h, z):
    """B_z/(µ₀ n I per area) on the axis of a coil of rectangular section, in closed form."""
    s = 0.0
    for zz, sg in ((z + h / 2, 1), (z - h / 2, -1)):
        s += sg * zz * math.log((a2 + math.hypot(a2, zz)) / (a1 + math.hypot(a1, zz)))
    return 0.5 * s


def test_thick_coil_on_the_axis_in_the_bore_and_in_the_copper():
    a1, t, h, N, current = 0.02, 0.015, 0.04, 100.0, 2.0
    c = mf.Coil(ind.Winding("circle", a1, t, h, N), current)
    J = N * current / (t * h)
    for z in (0.0, 0.019, 0.05, 0.3):
        assert c.B((0, 0, z))[2] == pytest.approx(MU0 * J * _thick_axis(a1, a1 + t, h, z), rel=1e-11)
    e = 2e-4
    for p in ((0.027, 0, 0.003), (0.02 + 1e-3, 0, -0.018), (0.01, 0.003, 0.0), (0.05, 0, 0.0)):        # curl B = µ₀J
        p = np.array(p)
        E = np.eye(3) * e
        d = [(8 * (c.B(p + E[k]) - c.B(p - E[k])) - (c.B(p + 2 * E[k]) - c.B(p - 2 * E[k]))) / (12 * e)
             for k in range(3)]
        curl = np.array([d[1][2] - d[2][1], d[2][0] - d[0][2], d[0][1] - d[1][0]])
        want = MU0 * J * np.array([-p[1], p[0], 0]) / math.hypot(p[0], p[1]) if c.inside(p) else O
        assert np.linalg.norm(curl - want) < 1e-6 * MU0 * J
        assert abs(d[0][0] + d[1][1] + d[2][2]) < 1e-6 * MU0 * J
    assert c.inside((0.027, 0, 0)) and not c.inside((0.01, 0, 0)) and not c.inside((0.027, 0, 0.03))


def test_far_away_every_source_is_its_dipole():
    """10³ to 10⁷ sizes off, where the closed forms' terms cancel: the dipole of the moment m, to (size/distance)²."""
    w = [ind.Winding(k, 0.01, t, h, 100.0) for k in ("circle", "square", "wound") for t in (0.0, 0.004)
         for h in (0.0, 0.03) if t or k != "wound"]
    area = {"circle": lambda r: math.pi * r * r, "square": lambda r: 4 * r * r,
            "wound": lambda r: 4e-4 + 0.08 * (r - 0.01) + math.pi * (r - 0.01) ** 2}
    g, wg = np.polynomial.legendre.leggauss(3)
    src = [(mf.Coil(v, 2.0), 200.0 * sum(0.5 * b * area[v.shape](0.01 + v.thickness * (0.5 + 0.5 * a))
                                         for a, b in zip(g, wg))) for v in w]
    src += [(mf.Magnet(b), b.moment) for b in (ind.Cylinder(0.01, 0.03, 1.2, 0.004), mf.Cuboid(2 * H3, 1.2))]
    u = np.array([[0.6, 0.0, 0.8], [0.1, -0.2, 0.9], [0.0, 1.0, 0.0], [0.0, 0.0, -1.0]])
    u /= np.linalg.norm(u, axis=1)[:, None]
    for s, m in src:
        for d in (30.0, 1e3, 1e5):
            assert rel(s.B(d * u), mf.Dipole((0, 0, m)).B(d * u)) < 1e-6 + (0.1 / d) ** 2


@pytest.mark.parametrize("shape", ["circle", "square", "wound"])
def test_amperes_law_deep_in_a_long_thin_windings_copper(shape):
    """The layers on both sides of a point in the copper count with their own signs, with far ends too: curl B =
    µ₀J in the middle of a winding ten times as long as thick, and B falls linearly across it (∮B·dl of a rectangle)."""
    t, h, N = 0.01, 0.1, 50.0
    c = mf.Coil(ind.Winding(shape, 0.03, t, h, N), 2.0, side=(1, 0, 0))
    x = 0.03 + t * np.array([0.05, 0.3, 0.6, 0.95])
    lo, hi = -0.01, 0.01
    g, w = np.polynomial.legendre.leggauss(20)
    for a, b in zip(x[:-1], x[1:]):
        up = [np.sum(w * c.B(np.stack([0 * g + s, 0 * g, 0.01 * g], -1))[:, 2]) * 0.01 for s in (a, b)]
        q = 0.5 * (a + b) + 0.5 * (b - a) * g
        across = [np.sum(w * c.B(np.stack([q, 0 * q, 0 * q + s], -1))[:, 0]) * 0.5 * (b - a) for s in (lo, hi)]
        ring = MU0 * 2 * N / (t * h) * (b - a) * (hi - lo)
        assert up[0] - up[1] + across[1] - across[0] == pytest.approx(ring, rel=1e-7)


@pytest.mark.parametrize("shape,t,h", [("square", 0.015, 0.04), ("square", 0.0, 0.04), ("square", 0.015, 0.0),
                                       ("wound", 0.015, 0.04), ("wound", 0.015, 0.0), ("wound", 0.0, 0.04)])
def test_square_and_wound_windings_against_their_turns(shape, t, h):
    """Against filaments of Gauss' weights, 16 across and 24 along; a wound turn's corners as chords, their number
    extrapolated (the error goes as its inverse square)."""
    w = ind.Winding(shape, 0.02, t, h, 7.0, 0.004)
    c = mf.Coil(w, 1.5, (0.01, 0, 0), (0, 0, 1), side=(1, 0, 0))
    X = np.array([[0.0, 0, 0], [0.012, 0.004, 0.01], [0.06, 0.01, 0.0], [0.05, 0.052, 0.01], [0.1, 0.1, 0.1],
                  [0.4, 0.2, 0.5]])
    x, g = np.polynomial.legendre.leggauss(24)
    y, k = np.polynomial.legendre.leggauss(16)

    def turns(chords):
        out = np.zeros(X.shape)
        for d, gd in zip(t * 0.5 * (y + 1), 0.5 * k) if t else [(0.0, 1.0)]:
            p = []
            for q, corner in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
                f = 0.5 * math.pi * (q + np.linspace(0, 1, chords + 1))
                p.append(0.02 * np.array(corner) + d * np.stack([np.cos(f), np.sin(f)], -1)
                         if shape == "wound" and d else
                         (0.02 + d) * np.array([corner]))
            p = np.concatenate(p) + [0.01, 0]
            for z, gz in zip(0.5 * h * x, 0.5 * g) if h else [(0.0, 1.0)]:
                out += 7.0 * 1.5 * gd * gz * mf.Filament(np.c_[p, np.full(len(p), z + 0.004)], closed=True).B(X)
        return out

    ref = (4 * turns(80) - turns(40)) / 3 if shape == "wound" and t else turns(1)
    assert rel(c.B(X), ref) < 1e-8


def test_windings_agree_where_they_must():
    """A thick winding thinned to nothing, a long one shortened to a turn, the far field, a turned and shifted frame."""
    X = np.array([[0.01, 0.02, 0.05], [0.0, -0.06, 0.01]])
    for shape in ("circle", "square"):
        thin = mf.Coil(ind.Winding(shape, 0.03, 0.0, 0.04, 5.0)).B(X)
        assert rel(mf.Coil(ind.Winding(shape, 0.03 - 5e-7, 1e-6, 0.04, 5.0)).B(X), thin) < 1e-7
        turn = mf.Coil(ind.Winding(shape, 0.03, 0.0, 0.0, 5.0)).B(X)
        assert rel(mf.Coil(ind.Winding(shape, 0.03, 0.0, 1e-5, 5.0)).B(X), turn) < 1e-7
    mean = (0.035 ** 3 - 0.03 ** 3) / 0.015
    for shape, area in (("circle", math.pi * mean), ("square", 4 * mean)):
        c = mf.Coil(ind.Winding(shape, 0.03, 0.005, 0.04, 5.0), 2.0, (1, 2, 3), (1, -1, 2))
        n = np.array([1, -1, 2]) / math.sqrt(6)
        far = np.array([[60.0, 40.0, -30.0]])
        assert rel(c.B(far), mf.Dipole(10.0 * area * n, (1, 2, 3)).B(far)) < 1e-6
        near_ = np.array([1, 2, 3]) + 0.9 * n
        assert rel(c.B(near_ * (1 + 1e-9)), c.B(near_)) < 1e-7
    # across the switch from the closed form to the exterior harmonics (8 circumscribed radii)
    for body in (mf.Coil(ind.Winding("circle", 0.03, 0.01, 0.04, 5.0)), mf.Magnet(ind.Cylinder(0.01, 0.03, 1.0)),
                 mf.Magnet(mf.Cuboid((0.02, 0.03, 0.01), 1.0))):
        u = np.array([0.6, 0.48, 0.64])
        for s in (8.0, 12.0):
            x = s * body._size * u
            assert rel(body.B(x * (1 - 1e-12)), body.B(x * (1 + 1e-12))) < 2e-11


def test_separate_turns():
    z = np.array([-0.02, 0.0, 0.03])
    c = mf.Coil.of_turns(0.04, z, 2.0, (0, 0, 0.1), wire_radius=1e-3)
    X = np.array([[0.01, 0.02, 0.05], [0.03, 0.03, 0.2]])
    ref = sum(mf.Coil(ind.Winding("circle", 0.04, 0, 0, 1.0), 2.0, (0, 0, 0.1 + s)).B(X) for s in z)
    assert rel(c.B(X), ref) < 1e-13
    raises("magnetics.on_current", c.B, (0.0405, 0, 0.1))
    assert np.isfinite(c.B((0.0415, 0, 0.1))).all()
    sq = mf.Coil.of_turns(0.04, z, 2.0, shape="square", side=(1, 0, 0))
    s = 0.04 * np.array([[1, -1], [1, 1], [-1, 1], [-1, -1]])
    ref = sum(mf.Filament(np.c_[s, np.full(4, k)], 2.0, closed=True).B(X) for k in z)
    assert rel(sq.B(X), ref) < 1e-12
    raises("magnetics.bad_input", mf.Coil.of_turns, 0.04, z, 2.0, shape="wound")


def test_where_a_winding_has_no_value():
    thin = mf.Coil(ind.Winding("circle", 0.04, 0.0, 0.1, 30.0), 1.0)
    raises("magnetics.on_current", thin.B, (0.04, 0, 0.02))
    assert thin.skin((0.03, 0, 0)) == pytest.approx(0.01)
    flat = mf.Coil(ind.Winding("circle", 0.02, 0.02, 0.0, 30.0), 1.0)                  # a flat spiral is a sheet too
    raises("magnetics.on_current", flat.B, (0.03, 0, 0))
    assert np.isfinite(flat.B((0.01, 0, 0))).all() and flat.skin((0.03, 0, 1e-3)) == pytest.approx(1e-3)
    thick = mf.Coil(ind.Winding("circle", 0.02, 0.02, 0.05, 30.0), 1.0)
    edges = np.array([[0.02, 0, 0.0], [0.04, 0, 0.025], [0.03, 0, 0.025], [0.02, 0, 0.025]])
    assert np.isfinite(thick.B(edges)).all() and np.isinf(thick.skin((0.03, 0, 0)))   # an even current has B everywhere
    assert rel(thick.B(edges), thick.B(edges + [1e-9, 0, 1e-9])) < 1e-6


# ----------------------------------------------------------------------------------------------------------- magnets

def _cuboid_mp(p, h):
    """B/B_r by the corner sums of the two charged faces in 50 digits."""
    with mp.workdps(50):
        P, H = [mp.mpf(float(t)) for t in p], [mp.mpf(float(t)) for t in h]
        B = [mp.mpf(0)] * 3
        for i, j, k in itertools.product((0, 1), repeat=3):
            u, v, w = (a + (-1) ** s * b for a, b, s in zip(P, H, (i, j, k)))
            s, R = (-1) ** (i + j + k), mp.sqrt(u * u + v * v + w * w)
            B[0] += s * mp.log(v + R)
            B[1] += s * mp.log(u + R)
            B[2] -= s * mp.atan(u * v / (w * R))
        out = np.array([float(t / (4 * mp.pi)) for t in B])
    if all(abs(a) < b for a, b in zip(P, H)):
        out[2] += 1
    return out


H3 = np.array([0.02, 0.01, 0.004])


@pytest.mark.parametrize("p", [(0.05, -0.03, 0.02), (0.003, -0.002, 0.001), (0, 0, 0.03), (0.02 + 1e-9, 0.003, 0.001),
                               (0.02 + 1e-9, 0.003, 0.004 + 1e-9), (0.02 + 1e-8, 0.01 - 1e-8, 0.004 + 1e-8),
                               (0.03, 0.01, 0.004 + 1e-10), (0.02 + 1e-10, 0.05, 0.004), (0.001, 0.002, 0.004 - 1e-12),
                               (0.15, 0.15, -0.15), (0.16, 0.17, -0.17), (20.0, 10.0, 5.0)])
def test_cuboid_against_50_digits(p):
    p = np.array(p) + [0, 0, 1e-15 if p[2] == 0.004 else 0]
    assert rel(mf.cuboid_B(p, H3), _cuboid_mp(p, H3)) < 1e-12


def test_cuboid_on_its_faces():
    """B is continuous through both pole faces (the design's prototype lost µ₀M on the lower one); it jumps by µ₀M along
    a side, where a magnet has no value."""
    m = mf.Magnet(mf.Cuboid(2 * H3, 1.2))
    for z in (0.004, -0.004):
        at, up, down = (m.B((0.001, 0.002, z + s)) for s in (0.0, 1e-9, -1e-9))
        assert rel(at, 0.5 * (up + down)) < 1e-7 and at[2] > 0.2
    out, in_ = m.B((0.02 + 1e-10, 0.003, 0.001)), m.B((0.02 - 1e-10, 0.003, 0.001))
    assert np.allclose(in_ - out, [0, 0, 1.2], atol=1e-6)
    for p in ((0.02, 0.003, 0.001), (0.02, 0.003, 0.004), (0.02, 0.01, 0.004), (0.02, 0.01, 0.0)):
        raises("magnetics.on_current", m.B, p)
    assert np.isfinite(m.B([(0.02, 0.003, 0.0041), (0.02, 0.05, 0.004), (0.02, 0.01, 0.005)])).all()
    q = mf.cuboid_B([[0.02 + e, 0.003, 0.001] for e in (0.0, 1e-9, -1e-9)], H3)     # the function's value: the mean
    assert np.allclose(q[0], 0.5 * (q[1] + q[2]), atol=1e-6)


AX, C0 = np.array([0.3, -0.5, 0.7]), np.array([0.01, 0.02, -0.01])
BODIES = {"cylinder": (ind.Cylinder(0.01, 0.03, 1.2), {}), "ring": (ind.Cylinder(0.01, 0.03, -1.2, 0.004), {}),
          "sphere": (ind.Sphere(0.01, Br=1.2), {}), "cuboid": (mf.Cuboid((0.01, 0.02, 0.03), 1.2), {"side": (1, 0, 0)}),
          "diametric": (ind.DiametricCylinder(0.01, 0.03, 1.2), {"body_axis": (0.5, 0.3, 0.0)})}


@pytest.mark.parametrize("name", BODIES)
def test_magnets_inside_and_outside_against_their_charges(name):
    body, kw = BODIES[name]
    m = mf.Magnet(body, C0, AX, **kw)
    rng = np.random.default_rng(3)
    X = C0 + np.concatenate([rng.normal(size=(12, 3)) * 0.02, rng.uniform(-0.008, 0.008, (25, 3))])
    X = X[m.skin(X) > 1.5e-3]
    assert 3 <= m.inside(X).sum() < len(X) - 3
    assert rel(m.B(X), charges(m, X)) < 1e-9
    far = C0 + 3.0 * np.array([[0.6, 0.0, 0.8], [0.0, -1.0, 0.0]])
    assert rel(m.B(far), mf.Dipole(m.moment, C0).B(far)) < 1e-4
    assert np.linalg.norm(m.moment) == pytest.approx(abs(body.Br) / MU0 * body.volume)
    inner = X[m.inside(X)]
    J = body.Br / abs(body.Br) * 1.2 * AX / np.linalg.norm(AX)
    assert np.allclose(m.B(inner) - MU0 * m.H(inner), J, atol=1e-12)


def test_magnets_on_their_axes():
    """The textbook closed forms: B_r/2 [(z + h/2)/√(a² + …) − …], the cuboid's arctangents, 2B_r/3 in a sphere."""
    cyl, box = mf.Magnet(ind.Cylinder(0.0075, 0.03, 1.3)), mf.Magnet(mf.Cuboid((0.015, 0.006, 0.06), 0.9))
    for z in (0.0, 0.01, 0.0155, 0.05):
        p, q = z + 0.015, z - 0.015
        want = 0.65 * (p / math.hypot(p, 0.0075) - q / math.hypot(q, 0.0075))
        assert cyl.B((0, 0, z))[2] == pytest.approx(want, rel=1e-12)
    for z in (0.0305, 0.035, 0.08, 0.13):
        f = lambda s: math.atan(0.015 * 0.006 / (2 * s * math.sqrt(4 * s * s + 0.015 ** 2 + 0.006 ** 2)))   # noqa: E731
        assert box.B((0, 0, z))[2] == pytest.approx(0.9 / math.pi * (f(z - 0.03) - f(z + 0.03)), rel=1e-11)
    ball = mf.Magnet(ind.Sphere(0.01, Br=1.2), axis=(0, 1, 0))
    assert np.allclose(ball.B([(0, 0, 0), (0.003, 0.004, 0.005)]), [0, 0.8, 0], atol=1e-14)


def test_dipole_uniform_sum_and_factor():
    d = mf.Dipole((0, 0, 2.0), (0, 0, 0.1))
    assert np.allclose(d.B((0, 0, 0.3)), [0, 0, 2 * K * 2.0 / 0.008])
    assert np.allclose(d.B((0.2, 0, 0.1)), [0, 0, -K * 2 / 0.008])
    raises("magnetics.on_current", d.B, (0, 0, 0.1))
    f = d + mf.Uniform((1e-5, 0, 0)) + mf.Field([mf.Filament([[1, 0, 0], [1, 1, 0]], 3.0)])
    assert len(f.sources) == 3
    x = (0.1, 0.2, 0.3)
    assert np.allclose(f.B(x), d.B(x) + [1e-5, 0, 0] + mf.Filament([[1, 0, 0], [1, 1, 0]], 3.0).B(x), rtol=1e-15)
    assert np.allclose((-2.5 * f).B(x), -2.5 * f.B(x), rtol=1e-14)
    assert np.array_equal(mf.Field([]).B(np.ones((2, 3))), np.zeros((2, 3)))
    raises("magnetics.bad_input", mf.Field, [3.0])


# -------------------------------------------------------------------------------------------- maps, stored sources

PAIR = mf.Field([mf.Magnet(mf.Cuboid((0.05, 0.05, 0.025), 0.2), (0, 0, s * 0.0375)) for s in (1, -1)])
SYM = {"x": "tangential", "y": "tangential", "z": "normal"}


def _table(h, start=0.0):
    x, z = ((np.arange(int(round(b / h)) + 1) + start) * h for b in (0.06, 0.02))
    return (x, x, z), PAIR.B(np.stack(np.meshgrid(x, x, z, indexing="ij"), -1))


@pytest.mark.parametrize("start", [0.0, 0.5])
def test_field_map_between_two_poles(start):
    """An eighth of the gap of two slabs, its mirror planes: against the slabs themselves; linear ∝ h², cubic ∝ h³ …"""
    X = np.random.default_rng(1).uniform(-1, 1, (1500, 3)) * [0.05, 0.05, 0.018]
    ref = PAIR.B(X)
    err = {}
    for method in ("linear", "cubic"):
        for h in (0.004, 0.002):
            m = mf.FieldMap(*_table(h, start), SYM, method)
            err[method, h] = np.max(np.linalg.norm(m.B(X) - ref, axis=1)) / np.max(np.linalg.norm(ref, axis=1))
    assert err["linear", 0.002] < 8e-3 and err["linear", 0.004] > 2.5 * err["linear", 0.002]
    assert err["cubic", 0.002] < 6e-4 and err["cubic", 0.004] > 6 * err["cubic", 0.002]


def test_field_map_is_exact_where_it_must_be_and_refuses_outside():
    ax = (np.array([0.0, 0.1, 0.3]), np.array([-0.2, 0.0, 0.5]), np.array([1.0, 1.5, 2.5, 4.0]))
    G = np.stack(np.meshgrid(*ax, indexing="ij"), -1)
    A = np.array([[1.0, 2, 3], [-1, 0.5, 2], [0.3, 0.7, -1.5]])
    m = mf.FieldMap(ax, G @ A.T + [1, 2, 3])                                    # linear between the nodes: exact
    X = np.array([[0.02, 0.3, 3.9], [0.3, 0.5, 4.0], [0.0, -0.2, 1.0]])
    assert np.allclose(m.B(X), X @ A.T + [1, 2, 3], rtol=1e-13)
    assert np.allclose(m.B(G), G @ A.T + [1, 2, 3], rtol=1e-13)
    e = raises("magnetics.outside_map", m.B, (0.31, 0, 2.0))
    assert data_of(e)["x"] == 0.31
    assert np.isnan(m.B((0.31, 0, 2.0), "nan")).all()
    # moved and turned: the map's x along the laboratory's y
    F = np.array([[0, 1.0, 0], [-1, 0, 0], [0, 0, 1]])
    q = mf.FieldMap(ax, G @ A.T + [1, 2, 3], centre=(5, 6, 7), frame=F, scale=-2.0)
    assert np.allclose(q.B([5, 6, 7] + X @ F), -2 * (X @ A.T + [1, 2, 3]) @ F, rtol=1e-12)
    # mirror planes: odd and even components, zero where odd
    s = mf.FieldMap(ax, G @ A.T + [1, 2, 3], {"x": "normal"})
    b, c = s.B([(0.2, 0.1, 2.0), (-0.2, 0.1, 2.0)])
    assert np.allclose(c, b * [1, -1, -1]) and np.array_equal(s.B((0, 0.1, 2.0))[1:], [0, 0])
    t = mf.FieldMap(ax, G @ A.T + [1, 2, 3], {"x": "tangential"})
    b, c = t.B([(0.2, 0.1, 2.0), (-0.2, 0.1, 2.0)])
    assert np.allclose(c, b * [-1, 1, 1])
    for bad in (dict(symmetry={"y": "normal"}), dict(symmetry={"x": "odd"}), dict(method="cubic"),
                dict(frame=-np.eye(3))):
        raises("magnetics.bad_input", mf.FieldMap, ax, G, **bad)
    raises("magnetics.bad_input", mf.FieldMap, ax, G[:, :, ::-1][:, :, :2])
    far = (np.array([0.1, 0.2, 0.4]), *ax[1:])                                 # a whole cell off its mirror plane
    raises("magnetics.bad_input", mf.FieldMap, far, G, {"x": "normal"})


def test_field_map_of_a_solved_problem():
    """Two magnets of 40 × 25 × 12 mm, 0.2 T, 26 mm apart (S30's slabs without their yoke) solved on a 3-D grid as
    current sheets, a quarter of space: the map in the gap against the closed form, and ∫B dy along a wire."""
    from lfphys.core.em import magnetostatics as ms
    gx = ms.axis([-0.025, -0.013, 0.0, 0.013, 0.025], 0.002, -0.3, 0.3, 1.3)
    gy = ms.axis([-0.02, 0.0, 0.02], 0.002, -0.3, 0.3, 1.3)
    gx, gy = gx[gx >= -1e-12], gy[gy >= -1e-12]
    gz = ms.axis([-0.0125, 0.0, 0.0125], 0.002, -0.3, 0.3, 1.3)
    src = ms.Winding(axis=0, centre=(0.0, 0.0), span=(0.013, 0.025), bore=(0.02, 0.0125), thickness=0.0, turns=1.0)
    p = ms.Magnetostatics(ms.Grid(gx, gy, gz), iron=[], sources=[src], boundary={"y-": "neumann"}, symmetry=4.0)
    m = mf.FieldMap.from_solution(p.solve([0.2 / MU0 * 0.012]), (0, 0, -0.012), (0.013, 0.2, 0.012),
                                  {"x": "normal", "y": "tangential"})
    k = mf.Cuboid((0.040, 0.025, 0.012), 0.2)
    exact = mf.Field([mf.Magnet(k, (s * 0.019, 0, 0), (1, 0, 0), side=(0, 1, 0)) for s in (1, -1)])
    B0 = exact.B(O)[0]
    X = np.array([[0, 0, 0], [0.004, 0.01, 0.005], [-0.004, -0.015, -0.005], [0.0, 0.03, 0.0]])
    assert np.max(np.linalg.norm(m.B(X) - exact.B(X), axis=1)) < 0.02 * B0
    w = mf.Filament([[0, -0.12, 0], [0, 0.12, 0]], 1.0)
    f, g = mf.force_on_current(w, m, rtol=1e-6).F, mf.force_on_current(w, exact).F
    assert f[2] == pytest.approx(g[2], rel=0.015) and g[2] < 0                  # I ŷ × B x̂ = −ẑ


SOURCES = [mf.Coil(ind.Winding("wound", 0.02, 0.01, 0.04, 10.0, 0.003), 2.0, (0.1, 0, 0), (1, 2, 3)),
           mf.Coil(ind.Winding("circle", 0.02, 0.01, 0.04, 10.0), -2.0, (0.1, 0, 0), (1, 2, 3)),
           mf.Coil(ind.Winding("square", 0.02, 0.0, 0.04, 10.0), 2.0, (0.1, 0, 0), (1, 2, 3), side=(1, 0, 0)),
           mf.Coil.of_turns(0.03, [0, 0.01], 3.0, wire_radius=0.001),
           mf.Filament([[0, 0, 0], [1, 2, 3], [3, 2, 1.0]], 2.0, True, 0.001), mf.Dipole((1, 2, 3)),
           mf.Uniform((1, 2, 3)),
           *[mf.Magnet(b, C0, AX, **kw) for b, kw in BODIES.values()], mf.FieldMap(*_table(0.005), SYM, "cubic"),
           mf.near(mf.Coil(ind.Winding("circle", 0.1, 0.01, 0.04, 10.0)), O, 0.05)]


@pytest.mark.parametrize("s", SOURCES, ids=lambda s: s.as_dict()["kind"])
def test_a_stored_source_comes_back_to_the_bit(s):
    X = np.random.default_rng(5).uniform(-0.01, 0.01, (30, 3))
    t = mf.source(json.loads(json.dumps(s.as_dict())))
    assert t == s and np.array_equal(t.B(X), s.B(X))
    for k in ("wire_radius", "radius", "closed", "scale", "method"):                # what the X above need not show
        assert getattr(t, k, None) == getattr(s, k, None)
    both = mf.Field([s, mf.Uniform((0, 0, 1e-5))])
    assert np.array_equal(mf.source(json.loads(json.dumps(both.as_dict()))).B(X), both.B(X))
    assert rel((0.37 * s).B(X), 0.37 * s.B(X)) < 1e-12
    assert np.max(np.linalg.norm(np.array([s.B(x) for x in X[:5]]) - s.B(X)[:5], axis=1)) \
        < 1e-13 * np.max(np.linalg.norm(s.B(X), axis=1))


def test_unknown_stored_source():
    raises("magnetics.bad_input", mf.source, {"kind": "monopole"})
    raises("magnetics.bad_input", mf.source, {"kind": "magnet", "body": {"shape": "cone"}})


# ------------------------------------------------------------------------------------------------- the inner series

def _beam_coils(current=1.0):
    """S30's bench E: two coils of 124 turns, section 12 × 23.3 mm, mean radius 149.5 mm, 150 mm apart."""
    w = ind.Winding("circle", 0.1435, 0.012, 0.0233, 124.0)
    return mf.Field([mf.Coil(w, current, (0, 0, s * 0.075)) for s in (1, -1)])


def test_near_is_the_exact_field_in_its_ball():
    d = np.random.default_rng(2).normal(size=(400, 3))
    d *= (np.random.default_rng(3).random(400) ** (1 / 3) / np.linalg.norm(d, axis=1))[:, None]
    f = _beam_coils(1.6) + mf.Uniform((1e-5, 2e-5, -4e-5))
    n = mf.near(f, O, 0.095)
    assert rel(n.B(0.095 * d), f.B(0.095 * d)) < 1e-11
    assert rel([n.B(x) for x in 0.095 * d[:50]], f.B(0.095 * d[:50])) < 1e-11
    a, c = np.array([1.0, 2, -1]) / math.sqrt(6), np.array([0.1, 0.2, 0.3])
    g = mf.Field([mf.Coil(ind.Winding("circle", 0.03, 0.01, 0.05, 300.0, 0.002), 1.5, c + 0.06 * a, -a),
                  mf.Magnet(ind.Cylinder(0.02, 0.03, 1.1, 0.005), c - 0.07 * a, a),
                  mf.Coil.of_turns(0.04, [-0.05, 0.0, 0.05], 2.0, c, a)])
    n = mf.near(g, c, 0.02)
    assert rel(n.B(c + 0.02 * d), g.B(c + 0.02 * d)) < 1e-11
    raises("magnetics.outside_map", n.B, c + [0.021, 0, 0])
    assert np.isnan(n.B(c + [0.021, 0, 0], "nan")).all()
    off = mf.Field([g, mf.Coil(ind.Winding("circle", 1, 0, 0, 1))])
    for bad, r in ((g, 0.05), (mf.Dipole((0, 0, 1)), 0.01), (off, 0.01)):
        raises("magnetics.bad_input", mf.near, bad, c, r)
    assert np.allclose(mf.near(mf.Uniform((1, 2, 3)), O, 1.0).B((0.1, 0.2, 0.3)), [1, 2, 3])
    n = mf.near(f, O, 0.095)
    assert np.allclose((-2.0 * n).B((0.01, 0.02, 0.03)), -2.0 * n.B((0.01, 0.02, 0.03)), rtol=1e-14)


def test_near_is_fast_enough_for_a_tracer():
    """The tracer asks for one point at a time, 10⁵ times: 10 µs a point on the project's machine (the record says how
    measured); here only that it is far from the ~ 1 ms of the coils' own closed forms."""
    n = mf.near(_beam_coils(), O, 0.095)
    x = np.array([0.03, 0.05, 0.01])
    best = 1.0
    for _ in range(5):
        t = time.perf_counter()
        for _ in range(500):
            n.B(x)
        best = min(best, (time.perf_counter() - t) / 500)
    assert best < 1e-4


# ----------------------------------------------------------------------------------------------------------- forces

MAGNET = ind.Cylinder(0.0075, 0.030, 1.30)


@pytest.mark.parametrize("shape,z", [("circle", 0.02), ("circle", 0.06), ("wound", 0.06), ("square", 0.045)])
def test_magnet_and_coil_against_the_flux_linkage(shape, z):
    """F_z = I dΨ/dz (core.em.induction, by the vector potential) = −(the force on the coil)."""
    w = ind.Winding(shape, 0.0135, 0.01, 0.05, 600.0)
    m, c = mf.Magnet(MAGNET, (0, 0, z)), mf.Coil(w, 1.5)
    want = 1.5 * ind.dlinkage_dz(MAGNET, w, z, scale=4)
    a, b = mf.force_on_magnet(m, c), mf.force_on_coil(c, m)
    assert a.F[2] == pytest.approx(want, rel=1e-8) and b.F[2] == pytest.approx(-want, rel=1e-8)
    assert np.linalg.norm(a.F[:2]) + np.linalg.norm(a.T) < 1e-10 * abs(want)
    assert a.error < 1e-8 * abs(want)


def test_torque_on_a_turning_magnet_against_the_flux_linkage():
    """The torque about the magnet's centre is I dΨ/dθ, off the coil's axis."""
    w = ind.Winding("circle", 0.03, 0.004, 0.02, 200.0)
    at = (0.01, 0.0, 0.05)
    u = lambda t: (math.sin(t), 0.0, math.cos(t))                               # noqa: E731
    psi = lambda t: ind.flux_linkage(MAGNET, w, at, u(t))                       # noqa: E731
    t0, e = 0.7, 1e-3
    d = (8 * (psi(t0 + e) - psi(t0 - e)) - (psi(t0 + 2 * e) - psi(t0 - 2 * e))) / (12 * e)
    got = mf.force_on_magnet(mf.Magnet(MAGNET, at, u(t0)), mf.Coil(w, 2.0))
    assert got.T[1] == pytest.approx(2.0 * d, rel=1e-7)                         # θ from z to x: about +y
    x = lambda s: ind.flux_linkage(MAGNET, w, (0.01 + s, 0, 0.05), u(t0))       # noqa: E731
    d = (8 * (x(1e-4) - x(-1e-4)) - (x(2e-4) - x(-2e-4))) / 12e-4
    assert got.F[0] == pytest.approx(2.0 * d, rel=1e-7)


SET = {"cuboid": mf.Magnet(mf.Cuboid((0.01, 0.02, 0.03), 1.2), (0.03, 0.01, 0.04), (0.3, -0.5, 0.7), side=(1, 0, 0)),
       "cylinder": mf.Magnet(ind.Cylinder(0.01, 0.02, 1.1), O, (0.1, 0.2, 1.0)),
       "diametric": mf.Magnet(ind.DiametricCylinder(0.008, 0.02, 1.1), (-0.03, 0, 0.03), (0.1, 0.2, 1.0),
                               body_axis=(1, 0, -0.1)),
       "sphere": mf.Magnet(ind.Sphere(0.01, Br=1.0), (-0.03, 0, -0.03), (0.1, 0.2, 1.0)),
       "coil": mf.Coil(ind.Winding("circle", 0.015, 0.004, 0.01, 100.0), 3.0, (0, 0.05, 0.01), (1, 1, 0.2)),
       "wound": mf.Coil(ind.Winding("wound", 0.015, 0.004, 0.01, 100.0), 3.0, (0, -0.05, 0.01), (1, 1, 0.2)),
       "wire": mf.Filament([[-0.1, -0.04, -0.1], [0.1, -0.04, -0.1], [0.1, 0.04, -0.12], [-0.1, 0.04, -0.1]], 10.0,
                            closed=True)}


def _load(b, f, about):
    g = {mf.Magnet: mf.force_on_magnet, mf.Coil: mf.force_on_coil, mf.Filament: mf.force_on_current}[type(b)]
    return g(b, f, about)


@pytest.mark.parametrize("a,b", list(itertools.combinations(SET, 2)))
def test_newtons_third_law_and_the_balance_of_torques(a, b):
    """Two integrals over two different bodies in two different fields."""
    about = (0.02, -0.01, 0.03)
    p, q = _load(SET[a], SET[b], about), _load(SET[b], SET[a], about)
    assert np.linalg.norm(p.F + q.F) < 1e-8 * np.linalg.norm(p.F)
    assert np.linalg.norm(p.T + q.T) < 1e-8 * np.linalg.norm(p.T)
    F, T = p
    assert F is p.F and T is p.T


def test_no_value_on_a_curved_surface():
    """On a sphere and on a magnet magnetised across its axis B jumps on the whole surface, not beside it."""
    ball = mf.Magnet(ind.Sphere(0.01, Br=1.0))
    across = mf.Magnet(ind.DiametricCylinder(0.01, 0.03, 1.0), axis=(1, 0, 0), body_axis=(0, 0, 1))
    for m, p in ((ball, (0.006, 0, 0.008)), (ball, (0, 0, 0.01)), (across, (0.006, 0.008, 0.001)),
                 (across, (0.001, 0.002, 0.015))):
        raises("magnetics.on_current", m.B, p)
        assert np.isfinite(m.B(np.multiply.outer([1 - 1e-6, 1 + 1e-6], p))).all()


@pytest.mark.parametrize("shape", ["circle", "square"])
def test_force_on_separate_turns(shape):
    """Three turns of 2 A beside a magnet: against the magnet's part of the action and reaction, and the square turns
    against wires."""
    z = [-0.01, 0.0, 0.015]
    c = mf.Coil.of_turns(0.03, z, 2.0, (0, 0, 0.05), (0.1, 0.0, 1.0), shape)
    m = SET["cylinder"]
    got, back = mf.force_on_coil(c, m, O), mf.force_on_magnet(m, c, O)
    assert np.linalg.norm(got.F) > 1e-3 and np.linalg.norm(got.F + back.F) < 1e-7 * np.linalg.norm(got.F)
    assert np.linalg.norm(got.T + back.T) < 1e-7 * np.linalg.norm(got.T)
    if shape == "square":
        F, q = c._F, 0.03 * np.array([[1, -1, 0], [1, 1, 0], [-1, 1, 0], [-1, -1, 0]])
        turns = [mf.Filament([0, 0, 0.05] + (q + [0, 0, k]) @ F, 2.0, closed=True) for k in z]
        assert np.allclose(sum(mf.force_on_current(t, m).F for t in turns), got.F, rtol=1e-8, atol=1e-12)


def test_a_wire_that_leaves_its_map_is_refused():
    """Not a force of the part inside, and not a NaN."""
    ax = np.linspace(-0.05, 0.05, 5)
    m = mf.FieldMap((ax, ax, ax), np.zeros((5, 5, 5, 3)) + [0, 0, 0.1])
    inside = mf.Filament([[-0.05, 0, 0], [0.05, 0, 0]], 2.0)
    assert np.allclose(mf.force_on_current(inside, m).F, [0, -0.02, 0], atol=1e-15)
    for f in (m, m + mf.Uniform((0, 0, 1e-5))):
        raises("magnetics.outside_map", mf.force_on_current, mf.Filament([[-0.05, 0, 0], [0.06, 0, 0]], 2.0), f)
    raises("magnetics.outside_map", mf.force_on_coil, mf.Coil(ind.Winding("circle", 0.06, 0.0, 0.01, 10.0)), m)
    raises("magnetics.outside_map", mf.force_on_magnet, mf.Magnet(ind.Sphere(0.01, Br=1.0), (0, 0, 0.045)), m)


def test_a_windings_own_shift():
    """``Winding.centre`` moves the copper along the coil's axis: the same field and force as the coil moved."""
    w = [ind.Winding("circle", 0.02, 0.004, 0.01, 100.0, c) for c in (0.012, 0.0)]
    a = np.array([0.1, 0.0, 1.0]) / math.hypot(0.1, 1.0)
    p, q = mf.Coil(w[0], 2.0, (0, 0, 0.04), a), mf.Coil(w[1], 2.0, (0, 0, 0.04) + 0.012 * a, a)
    X = np.array([[0.0, 0.0, 0.06], [0.01, 0.02, 0.03], [0.021, 0.001, 0.05], [1.0, 2.0, 3.0]])
    assert rel(p.B(X), q.B(X)) < 1e-12 and np.array_equal(p.inside(X), q.inside(X))
    f, g = (mf.force_on_coil(c, SET["cylinder"], O) for c in (p, q))
    assert np.allclose(f.F, g.F, rtol=1e-9, atol=1e-12) and np.allclose(f.T, g.T, rtol=1e-9, atol=1e-12)


def test_touching_magnets_pull_as_much_as_their_charged_discs():
    """Vokoun's equal coaxial cylinders in contact. The second method: four pairs of discs, πµ₀M²a² G(z/a) each, G(ζ) =
    ∫J₁(q)² e^{−qζ}/q dq, G(0) = 1/2, so F = πµ₀M²a² (1/2 − 2G(h/a) + G(2h/a)); half of µ₀M²·πa² for long ones."""
    from scipy.integrate import quad
    from scipy.special import j1
    G = lambda u: quad(lambda q: j1(q) ** 2 * math.exp(-q * u) / q, 0, 40 / u, epsabs=1e-13, limit=400)[0]  # noqa: E731
    a, M = 0.0015, 0.859e6
    for h, design in ((0.003, 2.758), (0.006, 3.114), (0.009, 3.201)):
        c = ind.Cylinder(a, h, MU0 * M)
        r = mf.force_on_magnet(mf.Magnet(c, (0, 0, h)), mf.Magnet(c), rtol=1e-8)
        want = math.pi * MU0 * (M * a) ** 2 * (0.5 - 2 * G(h / a) + G(2 * h / a))
        assert -r.F[2] == pytest.approx(want, rel=1e-8) and want == pytest.approx(design, abs=6e-4)
        assert np.linalg.norm(r.F[:2]) < 1e-9 * want
    apart = mf.force_on_magnet(mf.Magnet(c, (0, 0, h + 0.002)), mf.Magnet(c)).F[2]
    want = math.pi * MU0 * (M * a) ** 2 * (G(0.002 / a) - 2 * G((h + 0.002) / a) + G((2 * h + 0.002) / a))
    assert -apart == pytest.approx(want, rel=1e-8)


def test_magnet_on_a_magnets_side_and_a_coil_on_a_magnet():
    """A pole face on another magnet's side and a single layer wound on a magnet: a touching node takes the outer B,
    so the force is the limit of a closing gap."""
    a = mf.Magnet(ind.Cylinder(0.01, 0.02, 1.1))
    cube = lambda g: mf.Magnet(mf.Cuboid((0.01, 0.01, 0.01), 1.0), (0.015 + g, 0, 0), (1, 0, 0))    # noqa: E731
    box = mf.Magnet(mf.Cuboid((0.02, 0.02, 0.02), 1.1))
    f0, f1 = (mf.force_on_magnet(cube(g), box, rtol=1e-6).F for g in (0.0, 1e-7))
    assert np.linalg.norm(f0 - f1) < 1e-4 * np.linalg.norm(f1)
    c0, c1 = (mf.force_on_coil(mf.Coil(ind.Winding("circle", 0.01 + g, 0.0, 0.01, 50.0), 1.0, (0, 0, 0.004)), a,
                               rtol=1e-6).F for g in (0.0, 1e-7))
    assert np.linalg.norm(c0 - c1) < 1e-4 * np.linalg.norm(c1) and abs(c1[2]) > 1e-3


def test_force_on_a_wire_and_its_density():
    long = mf.Filament([[0, 0, -1e3], [0, 0, 1e3]], 10.0)
    w = mf.Filament([[0.02, 0, -0.15], [0.02, 0, 0.15]], 10.0)
    r = mf.force_on_current(w, long, density=6)
    want = MU0 * 100 / (2 * math.pi * 0.02)
    assert np.allclose(r.F, [-want * 0.3, 0, 0], rtol=1e-7, atol=1e-12)         # parallel currents attract
    assert np.allclose(r.f, [-want, 0, 0], rtol=1e-7, atol=1e-12) and np.allclose(r.s, 0.3 * (np.arange(6) + 0.5) / 6)
    assert np.allclose(r.X[:, 2], r.s - 0.15) and np.sum(r.f[:, 0]) * 0.05 == pytest.approx(r.F[0], rel=1e-7)
    # in a uniform field: F = 0 on a closed loop, T = m × B about any point; on an open wire I L × B
    B = np.array([0.01, 0.02, -0.03])
    loop = mf.Filament([[0, 0, 0], [0.1, 0, 0], [0.1, 0.05, 0], [0, 0.05, 0]], 4.0, closed=True)
    F, T = mf.force_on_current(loop, mf.Uniform(B), (3, 4, 5))
    assert np.linalg.norm(F) < 1e-16 and np.allclose(T, np.cross([0, 0, 4.0 * 0.005], B), rtol=1e-9)
    F, T = mf.force_on_current(mf.Filament([[0, 0, 0], [0, 0.2, 0]], 4.0), mf.Uniform(B))
    assert np.allclose(F, 4.0 * np.cross([0, 0.2, 0], B)) and np.allclose(T, np.cross([0, 0.1, 0], F))
    m = SET["cuboid"]
    F, T = mf.force_on_magnet(m, mf.Uniform(B))
    assert np.linalg.norm(F) < 1e-13 and np.allclose(T, np.cross(m.moment, B), rtol=1e-12)


def test_overlaps_are_refused_and_touches_are_not():
    cyl = mf.Magnet(ind.Cylinder(0.01, 0.02, 1.1))
    raises("magnetics.inside_magnet", mf.force_on_magnet, cyl, mf.Magnet(ind.Sphere(0.01, Br=1.0), (0.012, 0, 0)))
    raises("magnetics.inside_magnet", mf.force_on_magnet, cyl, cyl)
    raises("magnetics.inside_magnet", mf.force_on_magnet, cyl, mf.Filament([[-1, 0, 0], [1, 0, 0]]))
    raises("magnetics.inside_magnet", mf.force_on_current, mf.Filament([[-1, 0, 0], [1, 0, 0]]), cyl)
    raises("magnetics.inside_magnet", mf.force_on_coil, mf.Coil(ind.Winding("circle", 0.005, 0.002, 0.01, 10.0)), cyl)
    raises("magnetics.inside_magnet", mf.force_on_magnet, cyl, mf.Coil(ind.Winding("circle", 0.005, 0.002, 0.01, 10.0)))
    raises("magnetics.on_current", mf.force_on_coil, SET["coil"], mf.Field([SET["coil"], SET["wire"]]))
    raises("magnetics.on_current", mf.force_on_current, SET["wire"], SET["wire"])
    ring = mf.Magnet(ind.Cylinder(0.02, 0.01, 1.0, 0.012))
    assert mf.force_on_magnet(cyl, ring).error < 1e-6                           # a magnet in a ring's bore
    for body, kw in ((ind.Sphere(0.01, Br=1.0), {}), (mf.Cuboid((0.012, 0.012, 0.03), 1.0), {}),
                     (ind.DiametricCylinder(0.01, 0.03, 1.0), dict(axis=(1, 0, 0), body_axis=(0, 0, 1))),
                     (ind.Cylinder(0.01, 0.03, 1.0, 0.005), {})):
        b = mf.Magnet(body, (0.001, 0, 0.004), **kw)
        there, back = mf.force_on_magnet(b, ring), mf.force_on_magnet(ring, b)
        assert np.linalg.norm(there.F + back.F) < 1e-7 * np.linalg.norm(there.F)
        b = mf.Magnet(body, (0.005, 0, 0.004), **kw)
        raises("magnetics.inside_magnet", mf.force_on_magnet, b, ring)
        raises("magnetics.inside_magnet", mf.force_on_magnet, ring, b)
    raises("magnetics.inside_magnet", mf.force_on_magnet, cyl, mf.Magnet(ind.Cylinder(0.02, 0.01, 1.0, 0.009)))
    rng = np.random.default_rng(7)
    for _ in range(40):                                                         # any two boxes: against sampled points
        A, B = (mf.Magnet(mf.Cuboid(rng.uniform(0.01, 0.04, 3), 1.0), rng.uniform(-0.02, 0.02, 3), rng.normal(size=3))
                for _ in "ab")
        P = A.centre + rng.uniform(-1, 1, (20000, 3)) * A.body.half @ A._F
        deep = B.inside(P) & (B.skin(P) > 3e-4) & (A.skin(P) > 3e-4)
        hit = mf._meet(A, B)
        if hit is None:
            assert not deep.any()
        else:
            assert A.inside(hit) or A.skin(hit) < 1e-7
            assert B.inside(hit) or B.skin(hit) < 1e-7


def test_parallel_wires():
    """The closed form against 40 digits of the textbook's four roots, Gauss of B along the wire, d/dd of the mutual
    integral (theories.approx.thin_wires)."""
    from lfphys.theories.approx.thin_wires import parallel_static
    assert mf.force_parallel(1, 1, 0.30, 0.30, 0.005) == pytest.approx(1.180166654938379e-05, rel=1e-13)      # S30's
    for L1, L2, d, x0 in ((0.3, 0.3, 0.005, 0.0), (0.3, 0.4, 0.02, 0.07), (0.1, 0.5, 30.0, 0.2), (1.0, 0.1, 0.01, 2.0)):
        with mp.workdps(40):
            f = lambda u: mp.sqrt(mp.mpf(u) ** 2 + mp.mpf(d) ** 2)              # noqa: B023, E731
            a, b, x = (mp.mpf(L1) + mp.mpf(L2)) / 2, (mp.mpf(L1) - mp.mpf(L2)) / 2, mp.mpf(x0)
            want = float(mp.mpf(MU0) * 6 / (4 * mp.pi * mp.mpf(d)) * (f(a + x) + f(a - x) - f(b + x) - f(b - x)))
        got = mf.force_parallel(2.0, 3.0, L1, L2, d, x0)
        assert got == pytest.approx(want, rel=1e-13)
        A = mf.Filament([[0, 0, -L1 / 2], [0, 0, L1 / 2]], 2.0)
        B = mf.Filament([[d, 0, x0 - L2 / 2], [d, 0, x0 + L2 / 2]], 3.0)
        assert mf.force_on_current(B, A).F[0] == pytest.approx(-got, rel=1e-9)
        M = lambda s: K * float(np.sum(parallel_static(-L1 / 2, L1 / 2, x0 - L2 / 2, x0 + L2 / 2, s)))  # noqa: E731
        e = 1e-3 * d
        dM = (8 * (M(d + e) - M(d - e)) - (M(d + 2 * e) - M(d - 2 * e))) / (12 * e)
        assert -6.0 * dM == pytest.approx(got, rel=1e-7)
    assert mf.force_parallel(1, -1, 1, 1, 0.1) < 0
    assert mf.force_parallel(5, 5, 1e5, 0.3, 0.01) == pytest.approx(MU0 * 25 * 0.3 / (2 * math.pi * 0.01), rel=1e-9)
    e = raises("magnetics.bad_input", mf.force_parallel, 1, 1, 0.3, 0.3, 0.002, 0.0, 0.002)
    assert data_of(e)["d"] == 0.002
    raises("magnetics.bad_input", mf.force_parallel, 1, 1, 0.0, 0.3, 0.002)


# ------------------------------------------------------------------------------------------------------ field lines

def test_field_lines_of_a_dipole():
    """r = L sin²θ; both ways; upstream and downstream are not mixed up."""
    lines = mf.field_line(mf.Dipole((0, 0, 1.0)), [[0.1, 0, 0], [0.0, 0.2, 0]], 0.12, both=True, tol=1e-11)
    for ln, L in zip(lines, (0.1, 0.2)):
        r, rho2 = np.linalg.norm(ln.X, axis=1), ln.X[:, 0] ** 2 + ln.X[:, 1] ** 2
        assert np.max(np.abs(r ** 3 / rho2 / L - 1)) < 1e-8
        assert np.all(np.diff(ln.s) > 0) and ln.s[0] < 0 < ln.s[-1]
        assert ln.X[0, 2] > 0 > ln.X[-1, 2]                                     # on the equator B points to −z
        assert np.max(np.linalg.norm(np.diff(ln.X, axis=0), axis=1) / np.diff(ln.s)) <= 1 + 1e-9
    assert lines[1].end == lines[1].start == "length"
    down = mf.field_line(mf.Dipole((0, 0, 1.0)), [[0.05, 0, 0]], 1.0)[0]
    assert down.end == "source" and np.linalg.norm(down.X[-1]) < 1e-4


@pytest.mark.parametrize("src,seeds", [
    (mf.Coil(ind.Winding("circle", 0.05, 0.0, 0.0, 1.0)), (0.03, 0.045)),
    (mf.Coil(ind.Winding("circle", 0.04, 0.0, 0.1, 30.0)), (0.02, 0.035)),                         # through a sheet
    (mf.Coil(ind.Winding("circle", 0.03, 0.01, 0.05, 30.0)), (0.015, 0.033)),                      # through copper
    (mf.Magnet(ind.Cylinder(0.01, 0.05, 1.0)), (0.005, 0.009))])                                   # through a magnet
def test_closed_lines_keep_their_flux(src, seeds):
    """r A_φ, the flux inside a surface of lines over 2π, is the same all along, and the line closes. A_φ is that of the
    winding's sheets (loops at Gauss' places in ``test_the_sheets_potential``)."""
    w = src.winding if isinstance(src, mf.Coil) else ind.Winding("circle", 0.01, 0.0, 0.05, 1.0)
    x, g = np.polynomial.legendre.leggauss(40)

    def flux(r, z):
        if not w.length:
            return r * float(ind.loop_A(w.inner, r, z))
        sheet = lambda R: r * r * ind._sheet(R, w.length, np.array([r]), np.array([z]), True)[2][0]    # noqa: E731
        if not w.thickness:
            return sheet(w.inner)
        cuts = np.unique(np.clip([w.inner, r, w.inner + w.thickness], w.inner, w.inner + w.thickness))
        return sum(0.5 * (q - p) * gi * sheet(p + 0.5 * (q - p) * (xi + 1))
                   for p, q in zip(cuts[:-1], cuts[1:]) for xi, gi in zip(x, g))

    for ln in mf.field_line(src, [[r, 0, 0] for r in seeds], 3.0, through=True, tol=1e-10):
        assert ln.end == ln.start == "closed" and np.array_equal(ln.X[0], ln.X[-1])
        X = ln.X[::max(1, len(ln.X) // 25)]
        psi = np.array([flux(math.hypot(p[0], p[1]), p[2]) for p in X])
        assert np.max(np.abs(psi / psi[0] - 1)) < 1e-6
        assert np.max(X[:, 2]) > 4e-3 and np.max(np.abs(X[:, 1])) < 1e-12              # it goes round, in its plane


def test_the_sheets_potential():
    x, g = np.polynomial.legendre.leggauss(80)
    for r, z in ((0.02, 0.03), (0.039, 0.09), (0.003, 0.05), (0.06, 0.0), (0.5, 0.1), (0.7, 0.8)):
        loops = sum(0.5 * gi * ind.loop_A(0.04, r, z - 0.05 * xi, 0.1 / MU0) for xi, gi in zip(x, g))
        assert r * ind._sheet(0.04, 0.1, np.array([r]), np.array([z]), True)[2][0] == pytest.approx(loops, rel=1e-11)


def test_lines_stop_at_magnets_and_at_a_maps_edge():
    m = mf.Magnet(ind.Cylinder(0.01, 0.05, 1.0))
    seeds = [[0.004, 0, 0.025], [0.03, 0, 0.0], [0, 0.03, 0.01]]
    a, b, c = mf.field_line(m, seeds, 1.0, both=True)
    assert a.start == "magnet" and a.end in ("magnet", "length")
    assert b.start == b.end == c.end == "magnet"
    assert b.X[-1][2] < 0 < b.X[0][2] and abs(b.X[-1][2] + b.X[0][2]) < 1e-7    # from the north pole to the south pole
    assert m.skin(b.X[-1]) < 1e-7 and not m.inside(b.X).any()
    ax = np.linspace(-0.01, 0.01, 5)
    M = mf.FieldMap((ax, ax, ax), np.tile([0, 0, 1e-3], (5, 5, 5, 1)))
    ln = mf.field_line(M, [O], 1.0, both=True)[0]
    assert ln.start == ln.end == "map" and np.allclose(ln.X[[0, -1], 2], [-0.01, 0.01], atol=1e-9)
    raises("magnetics.outside_map", mf.field_line, M, [[0.02, 0, 0]], 1.0)


def test_a_line_and_dop853():
    from scipy.integrate import solve_ivp
    f = mf.Field([SET["cuboid"], mf.Uniform((0, 1.6e-5, -4.7e-5)),
                  mf.Filament([[-0.5, -0.2, 0], [0.5, -0.2, 0.1]], 20.0)])
    for ln in mf.field_line(f, [[0.1, 0.1, 0.1], [0, -0.05, -0.03]], 0.25, tol=1e-11):
        g = lambda s, x: f.B(x) / np.linalg.norm(f.B(x))                        # noqa: E731
        ref = solve_ivp(g, (0, ln.s[-1]), ln.X[0], method="DOP853", rtol=1e-11, atol=1e-13)
        assert np.linalg.norm(ref.y[:, -1] - ln.X[-1]) < 1e-9


def test_null_points():
    two = mf.Field([mf.Dipole((0, 0, 1.0), (0, 0, -0.1)), mf.Dipole((0, 0, -1.0), (0, 0, 0.1))])
    e = raises("magnetics.null_point", mf.field_line, two, [O], 1.0)
    assert data_of(e)["z"] == 0.0
    ln = mf.field_line(two, [[0, 0, -0.05]], 1.0)[0]
    assert ln.end == "null" and np.linalg.norm(ln.X[-1]) < 1e-6
    raises("magnetics.null_point", mf.field_line, two, [[0, 0, -0.05]], 1.0, null="refuse")
    raises("magnetics.bad_input", mf.field_line, two, [[0, 0, -0.05]], 1.0, null="pass")
    raises("magnetics.bad_input", mf.field_line, two, [[0, 0, -0.05]], -1.0)


def test_seeds_with_equal_flux():
    wire = mf.Filament([[0, 0, -1e4], [0, 0, 1e4]], 5.0)
    X, step = mf.flux_seeds(wire, (0.005, 0, 0), (0.08, 0, 0), 9, plane=(0, 0, 1))
    assert np.allclose(X[1:, 0] / X[:-1, 0], 16 ** (1 / 8), rtol=1e-9)          # equal steps of A_z: a geometric series
    assert step == pytest.approx(MU0 * 5 / (2 * math.pi) * math.log(16) / 8, rel=1e-9)
    X, step = mf.flux_seeds(mf.Uniform((0, 0, 0.1)), O, (0.1, 0, 0), 4, about=(O, (0, 0, 1)), ends=False)
    assert np.allclose(X[:, 0], 0.1 * np.sqrt((np.arange(4) + 0.5) / 4))
    assert step == pytest.approx(0.1 * math.pi * 0.01 / 4)
    c = mf.Coil(ind.Winding("circle", 0.04, 0.0, 0.1, 30.0), 2.0)
    X, step = mf.flux_seeds(c, O, (0.035, 0, 0), 6, about=(O, (0, 0, 1)))
    x, g = np.polynomial.legendre.leggauss(40)
    psi = lambda r: 2 * math.pi * r * np.sum(0.5 * g * ind.loop_A(0.04, r, 0.05 * x, 60.0))    # noqa: E731
    assert np.allclose(np.diff([0.0] + [psi(r) for r in X[1:, 0]]), step, rtol=1e-8)
    up = mf.Uniform((0, 0, 0.1))
    raises("magnetics.bad_input", mf.flux_seeds, up, O, (0, 0, 0.1), 4, plane=(0, 1, 0))               # no flux
    raises("magnetics.bad_input", mf.flux_seeds, up, O, (0.1, 0, 0), 4)
    raises("magnetics.bad_input", mf.flux_seeds, up, (0, 0, 0), (0, 0, 0.1), 4, about=(O, (0, 0, 1)))


# -------------------------------------------------------------- what the independent review of 2026-12-26 asked for

def test_the_direction_of_a_side():
    """``side`` turns a square turn, square separate turns and a cuboid about their axis: against wires and the corner
    sums at the turned places."""
    f = 0.4
    F = np.array([[math.cos(f), math.sin(f), 0], [-math.sin(f), math.cos(f), 0], [0, 0, 1.0]])
    X = np.array([[0.05, 0.01, 0.02], [-0.01, 0.04, -0.03], [0.012, 0.003, 0.04]])
    turn = mf.Filament(0.02 * np.array([[1, -1, 0], [1, 1, 0], [-1, 1, 0], [-1, -1, 0]]) @ F, 3.0, closed=True)
    w = ind.Winding("square", 0.02, 0.0, 0.0, 1.0)
    for c in (mf.Coil(w, 3.0, side=F[0]), mf.Coil(w, 3.0, side=F[0] + [0, 0, 5.0]),       # its part across the axis
              mf.Coil.of_turns(0.02, [0.0], 3.0, shape="square", side=F[0])):
        assert rel(c.B(X), turn.B(X)) < 1e-12
    m = mf.Magnet(mf.Cuboid(2 * H3, 1.0), side=F[0])
    assert rel(m.B(X), np.array([_cuboid_mp(p, H3) for p in X @ F.T]) @ F) < 1e-12


def test_a_stored_maps_factor_and_pose():
    ax = np.linspace(-1.0, 1.0, 5)
    G = np.stack(np.meshgrid(ax, ax, ax, indexing="ij"), -1)
    F = np.array([[0, 1.0, 0], [-1, 0, 0], [0, 0, 1]])
    m = mf.FieldMap((ax, ax, ax), G, centre=(0.1, 0.2, 0.3), frame=F, scale=-2.5)
    x = np.array([[0.3, -0.2, 0.5], [0.1, 0.2, 0.4]])
    assert np.allclose(m.B(x), -2.5 * (x - [0.1, 0.2, 0.3]), rtol=1e-13)
    assert np.array_equal(mf.source(json.loads(json.dumps(m.as_dict()))).B(x), m.B(x))


def test_a_solutions_box_holds_the_cells_whose_centres_lie_in_it():
    class Solution:
        class grid:
            xc = yc = zc = np.arange(10) + 0.5

        @staticmethod
        def cell_B():
            return np.stack(np.meshgrid(*[np.arange(10) + 0.5] * 3, indexing="ij"), -1)
    m = mf.FieldMap.from_solution(Solution, (2, 3, 2.5), (7, 6.5, 9.4))
    assert [a.tolist() for a in m.axes] == [[k + 0.5 for k in range(*r)] for r in ((2, 7), (3, 7), (2, 9))]
    assert np.allclose(m.B((6.5, 3.5, 8.5)), (6.5, 3.5, 8.5))
    raises("magnetics.outside_map", m.B, (2.0, 4.0, 4.0))                       # the box's own face: half a cell beyond
    raises("magnetics.bad_input", mf.FieldMap.from_solution, Solution, (2, 2, 2), (3, 7, 7))


def test_no_value_on_a_rings_bore_nor_on_a_curved_side():
    ring = mf.Magnet(ind.Cylinder(0.01, 0.02, 1.2, 0.004))
    for x in ((0.004, 0, 0.003), (0, 0.004, 0.01), (0.01, 0, 0.003), (0.006, 0.008, 0.01)):
        raises("magnetics.on_current", ring.B, x)
    assert np.isfinite(ring.B([(0.007, 0, 0.01), (0.0041, 0, 0.0), (0.0039, 0, 0.0)])).all()
    across = ind.DiametricCylinder(0.01, 0.03, 1.0)             # the function's own value there: the mean of its sides
    b = across.B_local(np.array([[0.006, 0.008, 0.002]]) * (1 + np.array([[0.0], [1e-7], [-1e-7]])))
    assert np.allclose(b[0], 0.5 * (b[1] + b[2]), atol=1e-5) and np.linalg.norm(b[1] - b[2]) > 0.5


def test_the_skin_of_a_sum_is_the_nearest_surface():
    a, b = mf.Magnet(ind.Sphere(0.01, Br=1.0)), mf.Magnet(ind.Sphere(0.01, Br=1.0), (0.1, 0, 0))
    turn = mf.Coil(ind.Winding("circle", 0.05, 0.0, 0.0, 1.0))
    for f in (mf.Field([a, b, turn]), mf.Field([turn, b, a])):
        assert f.skin([(0.02, 0, 0), (0.085, 0, 0)]) == pytest.approx([0.01, 0.005])
    assert np.isinf(turn.skin((0.04, 0, 0)))                                    # one turn is no sheet: B does not jump


def _across_layers(R0, t, h, N, r, z):
    """B_r, B_z of a thick round winding of 1 A as an adaptive integral over its layers."""
    from scipy.integrate import quad
    f = lambda R, k: float(ind.sheet_B(R, h, r, z)[k]) * MU0 * N / (h * t)      # noqa: E731
    return np.array([quad(f, R0, R0 + t, (k,), epsabs=0, epsrel=1e-12, limit=200)[0] for k in (0, 1)])


def test_a_thick_winding_at_less_than_two_thicknesses():
    c = mf.Coil(ind.Winding("circle", 0.02, 0.01, 0.03, 100.0))
    for r, z in ((0.033, 0.018), (0.035, 0.002), (0.012, 0.016)):
        ref = _across_layers(0.02, 0.01, 0.03, 100.0, r, z)
        assert np.linalg.norm(c.B((r, 0, z))[[0, 2]] - ref) < 3e-11 * np.linalg.norm(ref)


def test_the_memory_beside_a_wound_winding():
    """The nodes round its corners are many for a place beside them: a picture must not take gigabytes."""
    c = mf.Coil(ind.Winding("wound", 0.03, 0.01, 0.05, 100.0), 1.5)
    X = np.random.default_rng(5).normal(size=(120, 3)) * 0.02
    tracemalloc.start()
    c.B(X, "nan")
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    assert peak < 2e8


def test_amperes_law_at_a_wound_corner():
    """Round a rectangle that cuts the copper of the round corner of LD's turns, at 0.3 rad."""
    p, t, h = 0.02, 0.01, 0.04
    c = mf.Coil(ind.Winding("wound", p, t, h, 100.0), side=(1, 0, 0))
    e = np.array([math.cos(0.3), math.sin(0.3), 0.0])
    x, w = np.polynomial.legendre.leggauss(40)
    P = [np.array([p, p, 0]) + d * e + [0, 0, z]
         for d, z in ((0.002, -0.01), (0.002, 0.01), (0.008, 0.01), (0.008, -0.01))]
    ring = sum(0.5 * w @ c.B(a + 0.5 * (x[:, None] + 1) * (b - a)) @ (b - a) for a, b in zip(P, P[1:] + P[:1]))
    assert ring == pytest.approx(MU0 * 100 / (t * h) * 0.006 * 0.02, rel=1e-8)


def test_near_out_to_its_largest_ball_and_with_reversed_coils():
    u = np.array([[0, 0, 1.0], [1, 0, 0], [0.6, 0, 0.8], [0, 0.8, -0.6]])
    for w, R in ((ind.Winding("circle", 0.03, 0.0, 0.0, 1.0), 0.0209999),       # one turn: the slowest series
                 (ind.Winding("circle", 0.03, 0.002, 1.0, 100.0), 0.0209)):     # a long winding: many panels
        c = mf.Coil(w)
        assert rel(mf.near(c, O, R).B(0.999999 * R * u), c.B(0.999999 * R * u)) < 1e-11
    a, o = np.array([1.0, 2, -1]) / math.sqrt(6), np.array([0.1, 0.2, 0.3])
    f = mf.Field([mf.Magnet(ind.Cylinder(0.02, 0.03, 1.1), o - 0.07 * a, a),
                  mf.Coil(ind.Winding("circle", 0.03, 0.01, 0.03, 300.0, 0.004), 1.5, o + 0.05 * a, -a),   # shifted
                  mf.Coil.of_turns(0.04, [-0.05, 0.01, 0.02], 2.0, o, -a),                                # uneven
                  mf.Magnet(ind.Cylinder(0.01, 0.01, 0.6), o + 0.09 * a, -a)])
    assert rel(mf.near(f, o, 0.02).B(o + 0.02 * u), f.B(o + 0.02 * u)) < 1e-11


def test_near_without_a_current():
    """No current is an ordinary setting: a ball without a field, or with the Earth's alone."""
    w, earth = ind.Winding("circle", 0.1435, 0.012, 0.0233, 124.0), mf.Uniform((1e-5, 2e-5, -4e-5))
    off = [mf.Coil(w, 0.0, (0, 0, s * 0.075)) for s in (1, -1)]
    x = np.array([[0.01, 0.02, 0.03], [0, 0, 0]])
    for f in (off[0], mf.Field(off), 0 * _beam_coils(), mf.Field([mf.Coil(w), mf.Coil(w, -1.0)])):
        assert np.array_equal(mf.near(f, O, 0.05).B(x), np.zeros((2, 3)))
        assert np.array_equal(mf.near(f + earth, O, 0.05).B(x), np.tile(earth.vector, (2, 1)))
        assert np.array_equal(mf.near(f + earth, O, 0.05).B(x[0]), earth.vector)
    raises("magnetics.bad_input", mf.Near, O, (0, 0, 1), 0.1, [math.nan])
    raises("magnetics.bad_input", mf.Near, O, (0, 0, 1), 0.1, [])


def test_a_source_times_zero():
    x = np.array([[0.02, 0.01, 0.03], [0.001, 0.002, 0.0]])
    ring = mf.Magnet(ind.Cylinder(0.01, 0.02, 1.0, 0.004))
    for s in [*SET.values(), ring, mf.Dipole((0, 0, 1)), mf.Uniform((1, 2, 3))]:
        z = 0 * s
        assert type(z) is type(s) and np.array_equal(z.B(x), np.zeros((2, 3)))
        assert np.array_equal(mf.source(json.loads(json.dumps(z.as_dict()))).B(x), np.zeros((2, 3)))
    r = mf.force_on_magnet(0 * SET["cylinder"], SET["wire"])
    assert np.array_equal(r.F, O) and np.array_equal(r.T, O)


def test_junk_in_a_stored_source_and_in_the_wires_diameter():
    good = mf.Filament([[0, 0, 0], [0, 0, 1]]).as_dict()
    for d in ({"kind": "coil"}, {"kind": "filament"}, {**good, "colour": 3}, {"kind": "field"},
              {"kind": "field", "sources": 5}, {"kind": "magnet", "body": {"shape": "cuboid"}},
              {"kind": "magnet", "body": None}, {"kind": "coil", "winding": 3},
              {"kind": "near", "centre": O, "axis": (0, 0, 1), "radius": 1.0, "coefficients": "x"}, {"kind": ["map"]}):
        raises("magnetics.bad_input", mf.source, d)
    raises("magnetics.bad_input", mf.force_parallel, 1.0, 1.0, 0.3, 0.3, 0.005, 0.0, -1.0)
    raises("magnetics.bad_input", mf.flux_seeds, mf.Uniform((0, 0, 1)), O, (0.1, 0, 0), 1e9, plane=(0, 1, 0))


# ------------------------------------------------------------------------------------------------ bodies that overlap

def _all_refuse(a, b, code="magnetics.inside_magnet"):
    """Action and reaction are refused alike."""
    g = {mf.Magnet: mf.force_on_magnet, mf.Coil: mf.force_on_coil, mf.Filament: mf.force_on_current}
    for p, q in ((a, b), (b, a)):
        raises(code, g[type(p)], p, q)
        raises(code, g[type(p)], p, mf.Field([mf.Uniform((0, 0, 1e-5)), q]))


def test_a_wire_through_a_thin_plate_is_refused():
    """2 m of wire, plates down to a micrometre: no node of a quadrature need fall into them."""
    wire = mf.Filament([[0.001, 0.002, -1], [0.001, 0.002, 1]], 5.0)
    for t, z in itertools.product((1e-6, 1e-4, 1e-3), (-0.31, 0.0123, 0.2718)):
        _all_refuse(wire, mf.Magnet(mf.Cuboid((0.05, 0.05, t), 1.2), (0, 0, z)))
    disc = mf.Magnet(ind.Cylinder(0.01, 1e-4, 1.0, 0.004), (0, 0, 0.1))     # a ring: through its bore, itself
    assert mf.force_on_current(wire, disc).error < 1e-6
    _all_refuse(mf.Filament(wire.points + [0.005, 0, 0], 5.0), disc)
    _all_refuse(mf.Filament([[0.0099, -1, 0], [0.0099, 1, 0]]), mf.Magnet(ind.Cylinder(0.01, 0.02, 1.1)))    # a chord


@pytest.mark.parametrize("shape", ["circle", "square", "wound"])
def test_a_magnet_in_the_copper_or_across_a_layer_is_refused(shape):
    """Small magnets at places between the turns that a sample of the winding would see."""
    rng = np.random.default_rng(4)
    a, C = np.array([0.3, -0.2, 1.0]), np.array([0.01, 0, 0])
    thick, layer, flat, turn = (mf.Coil(ind.Winding(shape, 0.04, t, h, 100.0, 0.003), 1.0, C, a, side=(1, 0, 0))
                                for t, h in ((0.01, 0.07), (0.0, 0.2), (0.01, 0.0), (0.0, 0.0)))
    bodies = (ind.Cylinder(0.0015, 0.003, 1.2), ind.Sphere(0.0015, Br=1.0), mf.Cuboid((0.003,) * 3, 1.0),
              ind.Cylinder(0.0015, 0.003, 1.2, 0.0007))
    for body, b in itertools.product(bodies, (0.0, 1.0)):
        f, z = rng.uniform(-0.6, 0.6), rng.uniform(-0.03, 0.03)
        e = np.array([math.cos(f), math.sin(f), 0]) if shape == "circle" else np.array([1.0, math.tan(f), 0])

        def put(d, z):
            """The body, turned at random, with its middle d outwards of the innermost turn at the height z."""
            return mf.Magnet(body, C + ((0.04 + d) * e + [0, 0, z]) @ thick._F, rng.normal(size=3))     # noqa: B023
        _all_refuse(put(0.005, z), thick)
        _all_refuse(put(0.0003 * b, z), layer)
        _all_refuse(put(0.005, 0.003 + 0.0005 * b), flat)
        _all_refuse(put(0.0011, 0.003), turn)                                   # through the ring too, not its bore
        for d, c in itertools.product((-0.003, 0.014), (thick, layer)):         # beside it: in the bore, outside
            m = put(d, z)
            assert mf._meet(m, c) is None and mf._meet(c, m) is None


def test_a_small_coil_inside_a_ring_magnets_wall():
    """No surface of the ring meets it."""
    ring, w = mf.Magnet(ind.Cylinder(0.02, 0.02, 1.0, 0.01)), ind.Winding("circle", 0.001, 0.0005, 0.001, 10.0)
    _all_refuse(ring, mf.Coil(w, 1.0, (0.015, 0, 0.005)))
    assert mf._meet(ring, mf.Coil(w, 1.0, (0.0084, 0, 0.005))) is None


def test_the_radii_of_wires_count():
    a = mf.Filament([[0, 0, -1], [0, 0, 1]], 5.0, radius=2e-3)
    at = lambda x, r=2e-3: mf.Filament([[x, 0, -1], [x, 0, 1]], 5.0, radius=r)  # noqa: E731
    _all_refuse(a, at(3e-3), "magnetics.on_current")
    _all_refuse(a, at(1.9e-3, 0.0), "magnetics.on_current")
    for w in (at(4e-3), at(2e-3, 0.0)):                                         # they touch: force_parallel's formula
        F = mf.force_parallel(5, 5, 2, 2, w.points[0, 0])
        assert mf.force_on_current(w, a).F[0] == pytest.approx(-F, rel=1e-8)
    skew = mf.Filament([[-1, 0.0039, 0.1], [1, 0.0039, 0.3]], 1.0, radius=2e-3)
    _all_refuse(a, skew, "magnetics.on_current")
    _all_refuse(mf.Filament([[-1, 0, 0], [1, 0, 0]]), mf.Filament([[0, 0, -1], [0, 0, 1]]), "magnetics.on_current")
    # two parts of one circuit, joined at the ends: straight on (no force), and a fat rod between thin leads
    lead = mf.Filament([[0, 0, 1], [0, 0, 1.5]], 5.0, radius=2e-3)
    assert np.linalg.norm(mf.force_on_current(lead, mf.Filament(a.points, 5.0)).F) < 1e-15
    # against a magnet, a winding, a turn: r = 4 mm, the axis 2 mm off the side
    rod = mf.Filament([[0, 0, -1], [0, 0, 1]], 5.0, radius=4e-3)
    _all_refuse(rod, mf.Magnet(ind.Cylinder(0.005, 0.01, 1.2), (0.007, 0, 0)))
    assert np.isfinite(mf.force_on_current(rod, mf.Magnet(ind.Cylinder(0.005, 0.01, 1.2), (0.009, 0, 0))).F).all()

    def coil(x, shape="circle"):
        return mf.Coil(ind.Winding(shape, 0.02, 0.01, 0.03, 50.0), 1.0, (x, 0, 0), side=(1, 0, 0))
    _all_refuse(rod, coil(0.0239), "magnetics.on_current")
    _all_refuse(rod, coil(0.0339), "magnetics.on_current")
    assert mf._meet(rod, coil(0.0341)) is None and mf._meet(rod, coil(0.0159)) is None
    corner = 0.03 + 0.0041 / math.sqrt(2)                                       # past a square's corner: 4.1 mm
    past = lambda q: mf.Filament([[q, q, -1], [q, q, 1]], 5.0, radius=4e-3)     # noqa: E731
    assert mf._meet(past(corner), coil(0.0, "square")) is None
    _all_refuse(past(corner - 1e-4), coil(0.0, "square"), "magnetics.on_current")
    thin = mf.Coil.of_turns(0.02, [0.0, 0.01], 1.0)                             # no radii: where the lines cross
    e = np.array([math.cos(0.7), math.sin(0.7), 0])
    cut = mf.Filament([0.02 * e - [0, 0, 1], 0.02 * e + [0, 0, 0.9]])
    _all_refuse(cut, thin, "magnetics.on_current")
    assert mf._meet(mf.Filament([0.0201 * e - [0, 0, 1], 0.0201 * e + [0, 0, 0.9]]), thin) is None
    across = mf.Filament([[-1, 0.001, 0.002], [0.7, 0.001, 0.0021]])
    skin = ind.Winding("circle", 0.03, 1e-4, 0.05, 50.0)
    for p, q in ((cut, thin), (across, mf.Coil(skin)), (across, mf.Filament([[0.1, 0.001, -1], [0.1, 0.001, 0.4]]))):
        assert mf._meet(p, q) is not None and mf._meet(q, p) is not None        # before any integral
    ring = mf.Coil.of_turns(0.02, [0.0, 0.01], 1.0, wire_radius=1e-3)
    _all_refuse(mf.Filament([[0.0245, 0, -1], [0.0245, 0, 1]], radius=4e-3), ring, "magnetics.on_current")
    _all_refuse(mf.Magnet(ind.Sphere(0.005, Br=1.0), (0.0255, 0, 0.01)), ring)
    assert mf._meet(mf.Magnet(ind.Sphere(0.005, Br=1.0), (0.0261, 0, 0.01)), ring) is None


def test_a_thin_wire_crosses_a_layer_between_its_turns():
    """The one crossing that is let through: both forces exist, and are opposite."""
    layer = mf.Coil(ind.Winding("circle", 0.03, 0.0, 0.05, 50.0), 2.0)
    loop = [[-0.1, 0.002, 0.004], [0.1, 0.002, 0.004], [0.1, 0.002, 0.2], [-0.1, 0.002, 0.2]]
    loop = mf.Filament(loop, 5.0, closed=True)
    f, g = mf.force_on_current(loop, layer, rtol=1e-6).F, mf.force_on_coil(layer, loop, rtol=1e-4).F
    assert np.linalg.norm(f) > 1e-5 and np.linalg.norm(f + g) < 1e-3 * np.linalg.norm(f)


def test_bodies_that_touch_are_not_refused():
    rod = mf.Magnet(ind.Cylinder(0.01, 0.03, 1.1))
    box = mf.Magnet(mf.Cuboid((0.02, 0.02, 0.03), 1.1))

    def w(shape="circle", inner=0.01, t=0.004, h=0.02, z=0.0):
        return mf.Coil(ind.Winding(shape, inner, t, h, 50.0), 1.0, (0, 0, z))

    def wire(x, r):
        return mf.Filament([[x, 0, -1], [x, 0, 1]], radius=r)
    ring = lambda b: mf.Magnet(ind.Cylinder(0.02, 0.01, 1.0, b))                # noqa: E731
    pairs = [(rod, w()), (rod, w(t=0.0)), (rod, w(h=0.0)), (box, w("square")), (box, w("wound")),       # wound on it
             (w(), w(inner=0.014)), (w(), w(z=0.02)),                          # another winding on the first, beside it
             (rod, wire(0.012, 0.002)), (rod, wire(0.01, 0.0)),
             (mf.Magnet(ind.Cylinder(0.01, 0.03, 1.0), (0, 0, 0.025)), w()),    # standing on the winding's end
             (ring(0.014), w()), (ring(0.01), rod)]
    for a, b in pairs:
        assert mf._meet(a, b) is None and mf._meet(b, a) is None
    for a, b in ((rod, w(inner=0.0099)), (rod, w(inner=0.0099, t=0.0)), (rod, w(inner=0.009, h=0.0)),
                 (w(), w(inner=0.0139)), (ring(0.0139), w()), (ring(0.0099), rod), (rod, wire(0.0119, 0.002))):
        for x, q in itertools.product((mf._meet(a, b), mf._meet(b, a)), (a, b)):                    # it lies in both
            assert x is not None
            if not isinstance(b, mf.Filament):                                  # else it lies on the wire's axis
                gap = q._to_section(q._own(x[None])) if isinstance(q, mf.Coil) else q.skin(x) * ~q.inside(x)
                assert gap < 1e-6
    seat = 0.01 + math.sqrt(0.012 ** 2 - 0.01 ** 2)                            # a ball on the mouth of the bore
    for lift in (1e-6, -1e-6):
        ball = mf.Magnet(ind.Sphere(0.012, Br=1.0), (0, 0, seat + lift))
        assert (mf._meet(ball, w()) is None) == (mf._meet(w(), ball) is None) == (lift > 0)
    wedge = mf.Cuboid((0.02, 0.004, 0.02), 1.0)                                 # an edge dips into the bore, 45°
    for dip in (0.005, 0.0097, 0.0099):                                         # wider than the bore above it
        m = mf.Magnet(wedge, (0, 0, 0.01 + 0.02 / math.sqrt(2) - dip), (1, 0, 1), side=(1, 0, -1))
        assert (mf._meet(m, w()) is None) == (mf._meet(w(), m) is None) == (dip < math.sqrt(0.01 ** 2 - 0.002 ** 2))
    past = mf.Magnet(ind.Sphere(2e-4, Br=1.0), ((0.01 + 0.0043 / math.sqrt(2)),) * 2 + (0.0,))       # at the corner:
    assert mf._meet(past, w("wound")) is None and mf._meet(past, w("square")) is not None         # rounded, square


def test_magnets_that_overlap_at_a_small_angle_or_along_their_axis():
    """Two bars end to end, one tilted a little, its lowest corner sunk into the other or lifted off it: nearly parallel
    faces, between which projections in turn creep. Two rods on one axis."""
    a, body = mf.Magnet(mf.Cuboid((0.02, 0.01, 0.06), 1.2)), mf.Cuboid((0.02, 0.01, 0.06), 1.2)
    for tilt, depth in itertools.product((1e-3, 0.01, 0.05), (3e-4, 1e-5, -1e-5)):
        t = np.array([math.sin(tilt), 0, math.cos(tilt)])
        b = mf.Magnet(body, [0, 0, 0.03 + 0.01 * math.sin(tilt) - depth] + 0.03 * t, t, side=(1, 0, 0))
        assert (mf._meet(a, b) is None) == (mf._meet(b, a) is None) == (depth < 0)
    rod = ind.Cylinder(0.01, 0.02, 1.1)
    _all_refuse(mf.Magnet(rod), mf.Magnet(rod, (0, 0, 0.0199)))
    _all_refuse(mf.Magnet(rod, axis=(1, 0, 0)), mf.Magnet(ind.Cylinder(0.001, 0.05, 1.0), (0.0345, 0, 0), (1, 0, 0)))
    u, n = np.array([math.cos(0.3), 0, math.sin(0.3)]), np.array([-math.sin(0.3), 0, math.cos(0.3)])
    for tip, hit in ((0.0099, True), (0.0101, False)):                          # a plate aslant, one edge in the face
        plate = mf.Magnet(mf.Cuboid((0.04, 0.01, 0.004), 1.0), [0, 0, tip] + 0.02 * u + 0.002 * n, n, side=u)
        assert (mf._meet(mf.Magnet(rod), plate) is not None) == (mf._meet(plate, mf.Magnet(rod)) is not None) == hit


@pytest.mark.parametrize("shape", ["square", "wound"])
def test_a_plate_aslant_with_one_edge_in_the_copper(shape):
    """From outside; the place of the plate nearest to the winding's middle is not in the copper."""
    coil = mf.Coil(ind.Winding(shape, 0.01, 0.004, 0.02, 50.0))
    u, n = np.array([math.sin(0.3), math.cos(0.3), 0]), np.array([math.cos(0.3), -math.sin(0.3), 0])
    for tip, hit in ((0.0139, True), (0.0141, False)):
        plate = mf.Magnet(mf.Cuboid((0.04, 0.01, 0.004), 1.0), [tip, -0.008, 0] + 0.02 * u + 0.002 * n, n, side=u)
        assert (mf._meet(plate, coil) is not None) == (mf._meet(coil, plate) is not None) == hit


def test_a_magnet_of_another_module_is_its_outline():
    """A source with ``solid``, ``inside``, ``skin``, ``_size`` and the rigid ``_shell`` (E-MAG-C's magnets) is looked
    at as closely as a ``Magnet``."""
    class Other(mf.Source):
        solid = True

        def __init__(self, m):
            self._shell, self._size, self.inside, self.skin, self._eval = m, m._size, m.inside, m.skin, m._eval

    plate = Other(mf.Magnet(mf.Cuboid((0.05, 0.05, 1e-4), 1.2), (0, 0, 0.0123)))
    raises("magnetics.inside_magnet", mf.force_on_current, mf.Filament([[0, 0, -1], [0, 0, 1]], 5.0), plate)
    raises("magnetics.inside_magnet", mf.force_on_coil, mf.Coil(ind.Winding("circle", 0.01, 0.002, 0.04, 50.0)), plate)
    raises("magnetics.inside_magnet", mf.force_on_magnet, mf.Magnet(ind.Cylinder(0.001, 0.03, 1.0)), plate)
    f, g = (mf.force_on_magnet(mf.Magnet(ind.Sphere(0.01, Br=1.0), (0, 0, 0.03)), s).F for s in (plate, plate._shell))
    assert np.array_equal(f, g) and np.linalg.norm(f) > 1e-3
    rod = Other(mf.Magnet(ind.Cylinder(0.011, 0.02, 1.0)))                      # no outline: a coil's nodes find it
    del rod._shell
    raises("magnetics.inside_magnet", mf.force_on_coil, mf.Coil(ind.Winding("circle", 0.01, 0.002, 0.04, 50.0)), rod)


def test_a_dipole_inside_a_magnet_and_a_wire_near_its_rim():
    m = mf.Magnet(ind.Cylinder(0.01, 0.02, 1.1))
    raises("magnetics.inside_magnet", mf.force_on_magnet, m, mf.Dipole((0, 0, 1.0), (0.005, 0, 0.009)))
    assert mf.force_on_magnet(m, mf.Dipole((0, 0, 1.0), (0.03, 0, 0))).error < 1e-6


def test_the_default_point_of_the_torque_and_the_error():
    """A coil's own centre, the origin for a wire; ``error`` bounds what a coarse tolerance leaves."""
    B = mf.Dipole((0, 0.3, 1.0), (0.3, 0.2, 0.4))
    c = mf.Coil(ind.Winding("circle", 0.03, 0.004, 0.02, 100.0), 2.0, (0.1, 0.05, 0.02), (0.3, 0, 1))
    F, T = mf.force_on_coil(c, B)
    assert np.allclose(T, mf.force_on_coil(c, B, (0.1, 0.05, 0.02)).T, rtol=1e-12)
    assert np.linalg.norm(T - mf.force_on_coil(c, B, O).T) > 1e-3 * np.linalg.norm(T)
    w = mf.Filament([[0.1, 0.05, 0.02], [0.2, 0.05, 0.02]], 2.0)
    assert np.allclose(mf.force_on_current(w, B).T, mf.force_on_current(w, B, O).T, rtol=1e-12)
    m = SET["cylinder"]
    fine = mf.force_on_magnet(m, SET["coil"], rtol=1e-11)
    coarse = mf.force_on_magnet(m, SET["coil"], rtol=1e-3)
    assert 0 < fine.error < 1e-9 * np.linalg.norm(fine.F)
    assert 1e-12 < coarse.error and np.linalg.norm(coarse.F - fine.F) <= coarse.error


# ------------------------------------------------------------------------------------ where a line ends, a line's steps

def test_lines_that_meet_a_side_at_a_small_angle_end_at_the_magnet():
    """Seeds beside the middle of a side, where B runs almost along it: every line ends on the magnet in a few dozen
    steps, however flat it comes in."""
    rod, bar = mf.Magnet(ind.Cylinder(0.01, 0.03, 1.2)), mf.Magnet(mf.Cuboid((0.015, 0.005, 0.06), 1.2), side=(1, 0, 0))
    for m, x, h in ((rod, 0.01, 0.03), (bar, 0.0075, 0.06)):
        z = np.linspace(-0.12, 0.12, 13) * h
        S = np.concatenate([np.stack([x + d + 0 * z, 0 * z, z], -1) for d in (5e-5, 1e-4, 2e-4)])
        for ln in mf.field_line(m, S, 0.3, both=True, max_steps=300):
            assert ln.start == ln.end == "magnet"
            assert max(m.skin(ln.X[0]), m.skin(ln.X[-1])) < 1e-7 and not m.inside(ln.X).any()
    ln, = mf.field_line(rod, [(0.0101565, 0, 0.00151991)], 0.5, both=True, max_steps=100)
    assert ln.start == "magnet" and len(ln.X) < 40
    for angle in (3e-3, 9e-4, 3e-5):                            # a weak magnet in a strong field: the angle is given
        f = mf.Field([mf.Uniform((-angle, 0, 1.0)), mf.Magnet(mf.Cuboid((0.02, 0.02, 0.1), 1e-9))])
        ln, = mf.field_line(f, [(0.01 + 0.02 * angle, 0.001, -0.02)], 0.5, max_steps=300)
        assert ln.end == "magnet" and ln.X[-1] == pytest.approx([0.01, 0.001, 0.0], abs=2e-5)


@pytest.mark.parametrize("other", [mf.Magnet(ind.Cylinder(0.0005, 0.001, 1.0), (0.06, 0, 0)),
                                   mf.Coil(ind.Winding("circle", 0.001, 0.0, 0.0, 1.0), 1.0, (0.06, 0, 0))])
def test_lines_beside_bodies_of_very_different_sizes(other):
    """A tenth of a millimetre beside a decimetre: the large magnet still stops the lines, or lets them through."""
    big = mf.Magnet(mf.Cuboid((0.05, 0.05, 0.1), 1.2))
    S = [(0.01, 0.003, 0.06), (0.04, 0, 0), (0.03, 0.01, 0.02)]
    for ln in mf.field_line(mf.Field([big, other]), S, 0.5, both=True, max_steps=400)[1:]:
        assert ln.start == ln.end == "magnet" and big.skin(ln.X[-1]) < 1e-7
    for ln in mf.field_line(mf.Field([big, other]), S, 1.0, both=True, through=True, max_steps=800)[1:]:
        assert ln.start == ln.end == "closed"
    short, = mf.field_line(big, [(0.01, 0.003, 0.0501)], 1e-3, both=True, max_steps=200)
    assert short.start == "magnet" and short.end == "length"


def test_a_line_that_runs_into_a_thick_wire_ends_at_the_wire():
    f = mf.Field([mf.Filament([[0, 0, -5], [0, 0, 5]], 1.0, radius=2e-3), mf.Uniform((1e-3, 0, 0))])
    ln, = mf.field_line(f, [(-0.02, 0.0005, 0)], 0.05)
    assert ln.end == "wire" and np.hypot(*ln.X[-1][:2]) == pytest.approx(2e-3, rel=1e-6)
    turns = mf.Field([mf.Coil.of_turns(0.02, [0.0], 1e-3, wire_radius=1e-3), mf.Uniform((0, 0, 1e-3))])
    assert mf.field_line(turns, [(0.02, 0, -0.02)], 0.05)[0].end == "wire"


def test_a_line_to_a_magnet_whose_face_is_a_tables_edge():
    """Across the face there is no B: the line ends at once, at the magnet, or at the table's edge if it may pass."""
    g = np.linspace(-0.05, 0.05, 5)
    air = mf.FieldMap((np.linspace(0.01, 0.05, 5), g, g), np.zeros((5, 5, 5, 3)) + [-1.0, 0.0, 0.0])
    f = mf.Field([air, mf.Magnet(mf.Cuboid((0.02, 0.02, 0.02), 1e-9))])
    for through, end in ((False, "magnet"), (True, "map")):
        ln, = mf.field_line(f, [(0.03, 0.001, 0.002)], 0.1, through=through, max_steps=300)
        assert ln.end == end and len(ln.X) < 30 and ln.X[-1] == pytest.approx([0.01, 0.001, 0.002], abs=1e-9)


def test_a_narrow_helix_is_not_a_closed_line():
    """A wire along z and a weak field along it: 2 mm of pitch round 0.25 m of way, at a loose tolerance too."""
    f = mf.Field([mf.Filament([[0, 0, -1e4], [0, 0, 1e4]], 5.0), mf.Uniform((0, 0, 2e-7))])
    pitch = 2 * math.pi * 0.04 * 2e-7 / (MU0 * 5 / (2 * math.pi * 0.04))
    for tol in (1e-9, 1e-5):
        ln, = mf.field_line(f, [(0.04, 0, 0)], 0.6, tol=tol)
        assert ln.end == "length" and ln.X[-1, 2] == pytest.approx(pitch * 0.6 / (2 * math.pi * 0.04), rel=1e-3)
    for tol in (1e-9, 1e-6):                                                    # without it the circle closes, once
        ln, = mf.field_line(f.sources[0], [(0.04, 0, 0)], 1.0, both=True, tol=tol)
        assert ln.start == ln.end == "closed" and ln.s[0] == 0
        assert ln.s[-1] == pytest.approx(2 * math.pi * 0.04, rel=1e-5)


def test_the_steps_of_a_line():
    """At most ``max_turn`` a step and ``max_step`` (by default a twentieth of the length)."""
    wire = mf.Filament([[0, 0, -10], [0, 0, 10]], 5.0)
    turn = lambda q: np.arccos(np.clip(np.sum(q[1:] * q[:-1], 1), -1, 1))      # noqa: E731
    for limit in (0.12, 0.03):
        X = mf.field_line(wire, [(0.04, 0, 0)], 0.2, tol=1e-3, max_turn=limit)[0].X
        assert 0.6 * limit < np.max(turn(X / np.linalg.norm(X, axis=1)[:, None])) <= limit * (1 + 1e-6)
    up = mf.Uniform((0, 0, 1.0))
    assert np.max(np.diff(mf.field_line(up, [O], 0.4)[0].s)) == pytest.approx(0.02)
    assert np.max(np.diff(mf.field_line(up, [O], 0.4, max_step=0.007)[0].s)) == pytest.approx(0.007)


def test_seeds_across_a_wire_and_across_a_jump():
    """Beside a thin wire the flux grows without limit: no seeds. Across a magnet's side, where B only jumps, there are:
    against the flux 2πr A_φ of the magnet's own sheet."""
    wire = mf.Filament([[0, 0, -10], [0, 0, 10]], 5.0)
    for f in (wire, mf.Field([wire, mf.Magnet(ind.Sphere(0.01, Br=1.0), (0, 0.1, 0))])):
        for a in (-0.031, -0.05, -0.0123):
            with pytest.raises((ValueError, RuntimeError)) as e:
                mf.flux_seeds(f, (a, 0, 0), (0.05, 0, 0), 9, plane=(0, 0, 1))
            assert code_of(e.value) in ("magnetics.no_convergence", "magnetics.on_current")
    turn = mf.Coil(ind.Winding("circle", 0.04, 0.0, 0.0, 30.0))
    e = raises("magnetics.no_convergence", mf.flux_seeds, turn, O, (0.07, 0, 0), 9, about=(O, (0, 0, 1)))
    assert "0.04" in str(e)
    m = mf.Magnet(ind.Cylinder(0.01, 0.03, 1.2))
    sheet = lambda r: ind._sheet(0.01, 0.03, np.array([r]), np.array([0.0]), True)[2][0]        # noqa: E731
    psi = lambda r: 2 * math.pi * 1.2 * r * r * sheet(r)                        # noqa: E731
    X, step = mf.flux_seeds(m, O, (0.017, 0, 0), 12, about=(O, (0, 0, 1)))
    inner = X[:, 0] <= 0.01
    assert np.allclose([psi(r) for r in X[1:, 0][inner[1:]]], step * np.arange(1, inner.sum()), rtol=1e-9)
    total = 2 * psi(0.01) - psi(0.017)                                          # outside B points down: |B| counts
    assert step * 11 == pytest.approx(total, rel=2e-8)
    w = mf.Coil(ind.Winding("circle", 0.03, 0.0, 0.05, 30.0))
    X, step = mf.flux_seeds(w, O, (0.0299, 0, 0.0249), 7, about=(O, (0, 0, 1)), panels=2)      # near an edge: refined
    Y, fine = mf.flux_seeds(w, O, (0.0299, 0, 0.0249), 7, about=(O, (0, 0, 1)), panels=200)
    assert step == pytest.approx(fine, rel=1e-9) and np.allclose(X, Y, atol=1e-11)
    raises("magnetics.bad_input", mf.flux_seeds, w, (0.01, 0, 0), (0.0, 0.02, 0.01), 5, about=(O, (0, 0, 1)))  # skew


# ------------------------------------------------------------------------------------- the designs' numbers (S29, S30)

def test_design_numbers():
    turns = lambda L, i: mf.Coil.of_turns(0.04, (np.arange(30) - 14.5) * L / 30, i)    # noqa: E731, LD 516 242
    for L, mT in ((0.08, 6.665), (0.15, 4.436), (0.40, 1.848)):
        assert 1e3 * turns(L, 20.0).B(O)[2] == pytest.approx(mT, abs=6e-4)
    assert 1e3 * np.linalg.norm(turns(0.15, 20.0).B((0.06, 0, 0.075))) == pytest.approx(0.669, abs=6e-4)
    m = mf.Magnet(MAGNET)
    got = [1e3 * abs(m.B((r, 0, 0))[2]) for r in (0.015, 0.03, 0.045)]
    assert got == pytest.approx([58.493, 15.089, 5.261], abs=6e-4)
    slab = mf.Cuboid((0.040, 0.025, 0.006), 0.20)
    f = mf.Field([mf.Magnet(slab, (s * 0.022, 0, 0), (1, 0, 0), side=(0, 1, 0)) for s in (1, -1)])
    X = [(0, 0, 0), (0, 0.01, 0), (0, 0.02, 0), (0, 0.03, 0), (0.008, 0.01, 0.006), (0, 0, 0.02)]
    assert 1e3 * f.B(X)[:, 0] == pytest.approx([16.133, 14.271, 8.31, 2.296, 16.717, 4.412], abs=6e-4)
    c = _beam_coils()
    k = c.B(O)[2]
    assert 1e3 * k == pytest.approx(0.7442, abs=6e-5)
    assert 100 * (c.B((0.08, 0, 0))[2] / k - 1) == pytest.approx(-4.348, abs=6e-4)


def test_a_line_does_not_step_over_a_thin_plate():
    """A weak plate 0.1 mm thick across a strong uniform field: the field gives no reason for a short step, the plate
    does."""
    f = mf.Field([mf.Uniform((0, 0, 1.0)), mf.Magnet(mf.Cuboid((0.02, 0.02, 1e-4), 1e-3))])
    for z, end in ((-0.21, -0.5e-4), (-0.05, -0.5e-4)):
        q, = mf.field_line(f, [(0.001, 0.002, z)], 1.0)
        assert q.end == "magnet" and q.X[-1][2] == pytest.approx(end, abs=1e-8)
        q, = mf.field_line(f, [(0.001, 0.002, z)], 1.0, through=True)
        assert q.end == "length" and q.X[-1][2] == pytest.approx(z + 1.0, abs=1e-8)


def test_what_is_not_numbers_is_refused_with_a_code():
    """A world reads its settings from a page: text, a list of the wrong shape or nothing must come out as a refusal."""
    coil = mf.Coil.of_turns(0.02, [0.0, 0.01])
    ax, junk = (0.0, 1.0), [None, "abc", [[1, 2], [3]], {}, math.nan]
    for j in junk:
        for f, a in ((mf.Filament, (j,)), (coil.B, (j,)), (mf.near(coil, O, 0.005).B, (j,)), (mf.Uniform, (j,)),
                     (mf.Coil.of_turns, (0.02, j)), (mf.Coil.of_turns, (j, [0.0])),
                     (mf.FieldMap, (j, np.zeros((2, 2, 2, 3)))), (mf.FieldMap, ((ax, ax, ax), j)), (mf.source, (j,)),
                     (mf.near, (coil, O, 0.005, j)), (mf.near, (coil, O, j)),
                     (mf.field_line, (coil, j, 0.1)), (mf.field_line, (coil, [O], j)), (mf.field_line, (j, [O], 0.1)),
                     (mf.force_on_coil, (coil, j)), (mf.force_parallel, (1.0, j, 1.0, 1.0, 0.1))):
            raises("magnetics.bad_input", f, *a)
        raises("magnetics.bad_input", mf.flux_seeds, coil, O, (0.01, 0, 0), j, about=(O, (0, 0, 1)))
        raises("magnetics.bad_input", mf.flux_seeds, coil, O, (0.01, 0, 0), 3, about=j if j is not None else (O, None))
