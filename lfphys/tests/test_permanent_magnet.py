# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""lfphys.theories.models.permanent_magnet (AB3 S29, E-MAG-C) against second methods: the bar cut into rigid cuboids of
core.em.magnetic_field one by one, the demagnetising factor of a prism's centre, a line material's energy, Gauss's rule on the
charged planes, the reaction on a coil; the school bar's numbers with the curves of core.data_alloys."""

import json
import math

import numpy as np
import pytest
from scipy.optimize import brentq

from lfphys.codes import code_of
from lfphys.core import data_alloys
from lfphys.core.em import magnetic_field as mf
from lfphys.core.em.induction import Winding
from lfphys.theories.models import permanent_magnet as pm

MU0 = pm.MU0
SIZE = (0.006, 0.015, 0.060)
needs_curves = pytest.mark.skipif(not hasattr(data_alloys, "magnet_curve"), reason="the curves of core.data_alloys (E-MAG-B)")


def steep():
    """A made-up steep curve of round numbers, of Alnico's kind."""
    H = np.array([-50, -48, -45, -40, -30, -20, -10, 0]) * 1e3
    return pm.MagnetMaterial((H, [0.0, 0.5, 0.9, 1.08, 1.17, 1.21, 1.235, 1.25]), 3.7)


def knee():
    """A made-up line with a knee (ferrite's kind)."""
    H = np.array([-200, -180, 0]) * 1e3
    return pm.MagnetMaterial((H, [0.0 + MU0 * H[0], 0.4 + 1.1 * MU0 * H[1], 0.4]), 1.1, straight=True)


def rigid(Br=1.0):
    return pm.MagnetMaterial(Br, 1.0, H_min=-math.inf)


def cuboids(bar):
    """The bar as rigid cuboids of core.em.magnetic_field, one per cell."""
    dx, dy, dz = (np.diff(e) for e in bar._edges)
    out = []
    for (i, j, k), J in np.ndenumerate(bar.J):
        out.append(mf.Magnet(mf.Cuboid((dx[i], dy[j], dz[k]), abs(J)), bar.places[i, j, k], np.sign(J) * bar.axis, side=bar._F[0]))
    return mf.Field(out)


def tilted(material, cells=(2, 3, 4), size=(0.01, 0.014, 0.03), **kw):
    return pm.BarMagnet(size, material, (0.004, -0.002, 0.001), (0.3, -0.5, 0.8), side=(1.0, 0.2, 0.0), cells=cells, **kw)


# ---------------------------------------------------------------------------------------------------------------- the material

def test_the_law_on_the_curve_and_on_a_recoil_line():
    for m in (steep(), knee()):
        H, B = m.curve
        assert m.J(H) == pytest.approx(B - MU0 * H, abs=1e-12)
        assert m.B(H) == pytest.approx(B, abs=1e-12) and m.B(0.0) == pytest.approx(B[-1], abs=1e-12)
        for low in (0.4 * H[0], 0.93 * H[0]):                                  # the first line meets the steep curve again
            h = np.linspace(low, 0, 200)
            line = m.J(low) + (m.mu_rec - 1) * MU0 * (h - low)
            assert m.J(h, low) == pytest.approx(np.minimum(m.J(h), line), abs=1e-12)
        assert np.any(line < m.J(h) - 0.01)                                    # something was lost
        assert m.J(low - 500.0, low) == pytest.approx(m.J(low - 500.0), abs=1e-12)          # and below ``low`` the curve goes on
        x, d = np.linspace(1.02 * H[0], -100.0, 997), 1e-3
        for lo in (0.0, low):
            slope = (m._law(x + d, np.minimum(lo, x + d))[0] - m._law(x - d, np.minimum(lo, x - d))[0]) / (2 * d)
            assert np.median(np.abs(slope - m._law(x, np.minimum(lo, x))[1])) < 1e-9 * m.Br / MU0 * MU0
            assert np.all(slope > -1e-12)
    line = pm.MagnetMaterial(1.3, 1.05, H_min=-9e5)
    assert line.J(-4e5) == pytest.approx(1.3 - 0.05 * MU0 * 4e5, rel=1e-14)
    assert line.J(-1e5, low=-8e5) == pytest.approx(line.J(-1e5), rel=1e-14)            # its recoil line is itself
    assert line.J(5e4) == pytest.approx(1.3 + 0.05 * MU0 * 5e4, rel=1e-14)             # and goes on where H points along J
    assert knee().J(4e4) == pytest.approx(0.4 + 0.1 * MU0 * 4e4, rel=1e-12)
    H, B = steep().curve
    flat = pm.MagnetMaterial((H, np.where(H > -15e3, 1.25 + MU0 * H, B)), 3.7)         # a curve that ends level is held at B_r
    assert flat.J(4e4) == pytest.approx(1.25, rel=1e-12)


def test_a_curves_end():
    m = steep()                                                                # goes on with its last slope to J = 0
    J0, s = MU0 * 50e3, (0.5 + MU0 * 48e3 - MU0 * 50e3) / 2e3
    assert m.H_min == pytest.approx(-50e3 - J0 / s, rel=1e-9) and m.J(m.H_min) == pytest.approx(0, abs=1e-12)
    with pytest.raises(ValueError) as e:
        m.J(m.H_min - 1)
    assert code_of(e.value) == "permanent_magnet.off_curve"
    with pytest.raises(ValueError) as e:                                       # nor can a cell have been there before
        m.J(-1e4, low=m.H_min - 1)
    assert code_of(e.value) == "permanent_magnet.off_curve"
    long = pm.MagnetMaterial(([-1e5, 0.0], [0.27, 0.4]), 1.1)                  # a curve cut off on its line is not continued
    assert long.H_min == -1e5


# ------------------------------------------------------------------------------------------------------------------- the field

def _points():
    rng = np.random.default_rng(3)
    d = rng.normal(size=(60, 3))
    return d / np.linalg.norm(d, axis=1)[:, None] * np.geomspace(0.003, 3.0, 60)[:, None]


def test_a_rigid_bar_is_a_cuboid():
    """µ_rec = 1: J = B_r whatever happens; inside, outside, turned, on both sides of the far level's border."""
    b, = pm.equilibrate(tilted(rigid(1.2), cells=(3, 4, 9)))
    assert np.all(b.J == 1.2) and b.mean_J == pytest.approx(1.2, rel=1e-14)
    c = mf.Magnet(mf.Cuboid(b.size, 1.2), b.centre, b.axis, side=b.side)
    X = b.centre + _points()
    assert np.sum(b.inside(X)) > 3 and np.array_equal(b.inside(X), c.inside(X))
    B, H = c.B(X), c.H(X)
    s = np.linalg.norm(B, axis=1)
    assert np.max(np.linalg.norm(b.B(X) - B, axis=1) / s) < 1e-7
    assert np.max(np.linalg.norm(b.H_at(X) - H, axis=1) / np.linalg.norm(H, axis=1)) < 1e-7
    assert b.moment == pytest.approx(c.moment, rel=1e-12)
    b, = pm.equilibrate(pm.BarMagnet(SIZE, rigid(), cells=(4, 4, 6)))          # on the pole faces and on a plane between cells
    c = mf.Magnet(mf.Cuboid(SIZE, 1.0))
    X = np.array([[1e-3, 2e-3, 0.03], [1e-3, 2e-3, -0.03], [1e-3, 2e-3, 0.0]])
    assert b.B(X) == pytest.approx(c.B(X), abs=1e-9)


def test_beside_an_edge():
    """0.05 to 1 mm from the bar's edges and corners, where B across grows as a logarithm."""
    b, = pm.equilibrate(pm.BarMagnet(SIZE, rigid(), cells=(2, 3, 4)))
    c = mf.Magnet(mf.Cuboid(SIZE, 1.0))
    h = 0.5 * np.array(SIZE)
    X = [h * (sx, sy, sz) + d * np.array(e) for sx, sy, sz in ((1, 0.3, 1), (-0.2, 1, 1), (1, 1, -1), (-1, 0.5, -1), (0.4, -1, -1))
         for d in (5e-5, 3e-4, 1e-3) for e in ((sx, sy, sz), (0, 0, sz), (0.3 * sx, 0.2 * sy, -0.1 * sz))]
    X = np.array([x for x in X if not c.inside(x) and c.skin(x) > 1e-6])
    assert len(X) > 25 and b.B(X) == pytest.approx(c.B(X), abs=1e-9)


@pytest.mark.parametrize("size", [(0.019, 0.050, 0.010), (0.04, 0.04, 0.002), (0.1, 0.002, 0.004), (0.01, 0.01, 0.01), (0.002, 0.002, 0.06), SIZE])
def test_the_far_sum_whatever_the_bars_shape(size):
    """A slab and a plate through their thickness, strips, a cube: B against cuboids just beyond the place where the point
    charges take over, where they are worst, and nearer (also at 0.8 of the length along J); one cell, and a random state of a few."""
    rng = np.random.default_rng(6)
    border = 0.8 * max(size)
    off = np.repeat([1.0001 * border, 1.2 * border, 0.9 * border, 0.81 * size[2], 0.4 * border], 30)
    for cells in ((1, 1, 1), (2, 1, 3)):
        d = pm.equilibrate(pm.BarMagnet(size, rigid(), cells=cells))[0].as_dict()
        b = pm.source({**d, "J": rng.uniform(0.3, 1.2, cells).tolist()})
        face = rng.integers(0, 3, len(off))
        X = rng.uniform(-0.5, 0.5, (len(off), 3)) * size
        X[np.arange(len(off)), face] = rng.choice([-1, 1], len(off)) * (0.5 * np.array(size)[face] + off)
        B = cuboids(b).B(X)
        assert np.max(np.linalg.norm(b.B(X) - B, axis=1) / np.linalg.norm(B, axis=1)) < 1e-7


def test_any_state_is_the_sum_of_its_cells():
    """A state of 24 unequal cells: B against 24 cuboids of the core, inside cells too."""
    d = pm.equilibrate(tilted(rigid()))[0].as_dict()
    J = np.random.default_rng(5).uniform(0.2, 1.2, (2, 3, 4))
    b = pm.source({**d, "J": J.tolist()})
    X = np.concatenate([b.centre + _points(), b.places.reshape(-1, 3) + 1e-4])
    B = cuboids(b).B(X)
    s = np.linalg.norm(B, axis=1)
    assert np.max(np.linalg.norm(b.B(X) - B, axis=1) / s) < 1e-7
    assert b.moment == pytest.approx(sum(c.moment for c in cuboids(b).sources), rel=1e-9)


def test_a_field_line_through_the_bar_comes_back():
    a, = pm.equilibrate(pm.BarMagnet(SIZE, steep(), cells=(2, 4, 16)))
    line, = mf.field_line(a, [(0.0, 0.006, 0.0301)], 0.6, through=True, tol=1e-7)
    assert line.end == "closed" and 0.3 < line.s[-1] < 0.6 and np.min(line.X[:, 2]) < -0.03


def test_a_bars_state_is_stored_to_the_bit():
    b, = pm.equilibrate(tilted(steep(), grade=(0.4, 0.7)))
    f = mf.Field([b, mf.Uniform((0, 1e-5, 0))])
    g = pm.source(json.loads(json.dumps(f.as_dict())))
    X = b.centre + _points()
    assert np.array_equal(f.B(X), g.B(X)) and g.sources[0].material == b.material
    out = (3e3, -1e3, 4e3)                                                     # with what it has lost: its history goes on
    late, = pm.equilibrate(b, (0, 0, -2e4))
    again = pm.source(json.loads(json.dumps(late.as_dict())))
    assert np.array_equal(again.low, late.low) and np.any(late.low < b.low)
    assert np.array_equal(pm.equilibrate(again, out)[0].J, pm.equilibrate(late, out)[0].J)
    endless, = pm.equilibrate(tilted(rigid()))                                 # a line without an end is written as null
    text = json.dumps(endless.as_dict(), allow_nan=False)
    assert pm.source(json.loads(text)) == endless and pm.source(json.loads(text)).material.H_min == -math.inf
    fresh = tilted(steep())
    assert pm.source(fresh.as_dict()).J is None
    moved = b.at((1, 2, 3))
    assert np.array_equal(moved.J, b.J) and moved.B(X - b.centre + moved.centre) == pytest.approx(b.B(X), rel=1e-6, abs=1e-15)


# ------------------------------------------------------------------------------------------------------------- the equilibrium

def _prism(a, b, c):
    """The demagnetising factor at the centre of a uniformly magnetised prism of the edges a, b, c, along c."""
    return 2 / math.pi * math.atan(a * b / (c * math.sqrt(a * a + b * b + c * c)))


@pytest.mark.parametrize("size", [(0.01, 0.01, 0.01), (0.03, 0.02, 0.001), (0.004, 0.006, 0.05)])
def test_one_cell_is_a_prism(size):
    """A line: J = B_r/(1 + χN); for a cube N = 1/3 by symmetry. And a turn down a steep curve and back up its recoil line."""
    N = _prism(*size)
    if size[0] == size[2]:
        assert N == pytest.approx(1 / 3, rel=1e-14)
    line = pm.MagnetMaterial(0.4, 1.3, H_min=-math.inf)
    b, = pm.equilibrate(pm.BarMagnet(size, line, cells=(1, 1, 1)))
    assert b.J[0, 0, 0] == pytest.approx(0.4 / (1 + 0.3 * N), rel=1e-12)
    assert b.H[0, 0, 0] == pytest.approx(-N * b.J[0, 0, 0] / MU0, rel=1e-12)

    m, out = steep(), -40e3                                                    # 40 kA/m against it, then nothing
    if N < 0.04:
        def state(h):
            return brentq(lambda x: x + N * m.J(x) / MU0 - h, m.H_min, 0, xtol=1e-9)
        b, = pm.equilibrate(pm.BarMagnet(size, m, axis=(0, 1, 0), cells=(1, 1, 1)), (0, out, 0))
        low = state(out)
        assert b.H[0, 0, 0] == pytest.approx(low, rel=1e-9)
        back, = pm.equilibrate(b)
        J = (m.J(low) - m.chi * MU0 * low) / (1 + m.chi * N)
        assert J < m.J(state(0.0)) - 1e-3
        assert back.J[0, 0, 0] == pytest.approx(J, rel=1e-9) and back.low[0, 0, 0] == pytest.approx(low, rel=1e-9)
        whole, = pm.equilibrate(b, history=False)
        assert whole.J[0, 0, 0] == pytest.approx(m.J(state(0.0)), rel=1e-9) and np.array_equal(whole.low, b.low)
        assert np.array_equal(pm.equilibrate(b.fresh(), history=False)[0].low, 0 * b.low)
        assert pm.equilibrate(b.fresh())[0].J[0, 0, 0] == pytest.approx(m.J(state(0.0)), rel=1e-9)


def _holds(bars, H_ext, lows):
    """Every cell of every bar: H from the cells as cuboids and the outer field, J by the law."""
    for b, low in zip(bars, lows):
        X = b.places.reshape(-1, 3)
        B = sum(cuboids(c).B(X) for c in bars) @ b.u + (H_ext.B(X) @ b.u if H_ext is not None else 0.0)
        H = (B - b.J.ravel()) / MU0
        assert b.H.ravel() == pytest.approx(H, abs=1.0)
        assert b.J.ravel() == pytest.approx(b.material.J(H, np.minimum(low, H.reshape(b.cells)).ravel()), abs=1e-6)


def test_every_cell_holds_its_equation():
    """Two unlike bars, turned against each other, in a coil's field, after a like pole was near: against 2 × 24 cuboids."""
    a = pm.BarMagnet((0.01, 0.014, 0.03), steep(), cells=(2, 3, 4))
    b = pm.BarMagnet((0.02, 0.01, 0.012), knee(), (0.004, 0.003, 0.026), (0.2, 0.1, -1.0), cells=(3, 2, 4))
    a, = pm.equilibrate(a)
    _holds([a], None, [0 * a.H])
    a1, b1 = pm.equilibrate([a, b])
    _holds([a1, b1], None, [a.low, 0 * b.low])
    coil = mf.Coil(Winding("circle", 0.05, 0.0, 0.03, 200), 2.0, (0, 0, 0.01), (0, 0.6, 0.8))
    b2 = b1.at((0.004, 0.003, 0.05))
    a2, b3 = pm.equilibrate([a1, b2], coil)
    _holds([a2, b3], coil, [a1.low, b1.low])
    assert np.any(a2.H > a1.low + 100.0) and np.all(a2.low <= a1.low)


def test_mirror_images_change_nothing(monkeypatch):
    """The orbits of the mirror planes against the solution for every cell by itself."""
    a = pm.BarMagnet(SIZE, steep(), cells=(2, 4, 8))
    sets = [([a], 0.0), ([a.at((0, 0, -0.031)), a.at((0, 0, 0.031), axis=(0, 0, -1))], 0.0), ([a, a.at((0, 0.015, 0))], 0.0),
            ([a.at((0, 0, -0.032)), a.at((0.003, 0, 0.032))], 0.0), ([a], (0, 0, -3e3)),
            ([a], mf.Magnet(mf.Cuboid((0.01, 0.01, 0.01), 0.3), (0.0, 0.03, 0.02))),
            ([a.at((x, y, 0), axis=(0, 0, u)) for x, y, u in ((-0.005, 0, 1), (0.005, 0, 1), (-0.005, 0.02, 1), (0.005, 0.02, -1))], 0.0)]
    # pairs in mirror places that are no mirror images: another material, grading, width, history; a field nearly even
    kw = dict(centre=(0, 0, 0.032), axis=(0, 0, -1), cells=(2, 4, 8))
    low = a.at((0, 0, -0.032))
    used = pm.equilibrate([low, low.at((0, 0, 0.0285), axis=(0, 0, -1))])[1].at((0, 0, 0.032))
    for b in (pm.BarMagnet(SIZE, knee(), **kw), pm.BarMagnet(SIZE, steep(), grade=(0.5, 0.95), **kw),
              pm.BarMagnet((0.008, 0.015, 0.060), steep(), **kw), used):
        sets += [([low, b], 0.0), ([low.at((0, -0.008, 0)), b.at((0, 0.008, 0))], 0.0)]
    sets += [([a], mf.Magnet(mf.Cuboid((0.05, 0.05, 0.05), 1.0), (0.0, 0.0, 0.5))), ([a], mf.Magnet(mf.Cuboid((0.05, 0.05, 0.05), 1.0), (0.0, 0.3, 0.0)))]
    few = [pm.equilibrate(*s) for s in sets]
    monkeypatch.setattr(pm, "_mirrors", lambda *_: [])
    for s, f in zip(sets, few):
        for x, y in zip(f, pm.equilibrate(*s)):
            assert x.J == pytest.approx(y.J, abs=1e-10)


def test_the_sweeps_find_the_same_state(monkeypatch):
    """Newton's step refused every time: the nonlinear Gauss–Seidel sweeps alone lead to the same state."""
    for m in (steep(), knee()):
        a = pm.BarMagnet((0.01, 0.01, 0.012), m, cells=(2, 2, 6))
        s = [a.at((0, 0, -0.0062)), a.at((0, 0, 0.0062), axis=(0, 0, -1))]
        want = pm.equilibrate(s)
        with monkeypatch.context() as p:
            p.setattr(np.linalg, "solve", lambda A, b: np.zeros(len(b)))
            got = pm.equilibrate(s, rtol=1e-10)
        for x, y in zip(want, got):
            assert x.J == pytest.approx(y.J, abs=1e-8)


def _near(a, g, u=-1, b=None):
    return pm.equilibrate([a.at((0, 0, -0.5 * a.size[2] - g / 2)), (b or a).at((0, 0, 0.5 * a.size[2] + g / 2), axis=(0, 0, u))])


def test_what_is_lost_and_what_is_not():
    """A like pole pushed near costs an AlNiCo-like bar part of its moment for good, an unlike one nothing; one step and many
    end in the same state; a second visit costs nothing more; ferrite above its knee loses nothing."""
    a, = pm.equilibrate(pm.BarMagnet(SIZE, steep(), cells=(2, 4, 16)))
    m = a.moment[2]
    p = _near(a, 0.001)
    q = (a, a)
    for g in (0.05, 0.02, 0.01, 0.004, 0.002, 0.001):
        q = _near(q[0], g, b=q[1])
    assert p[0].J == pytest.approx(q[0].J, abs=1e-10)
    alone, = pm.equilibrate(p[0])
    assert 0.85 < alone.moment[2] / m < 0.97
    again, = pm.equilibrate(_near(alone, 0.001, b=alone)[0])
    assert again.moment[2] == pytest.approx(alone.moment[2], rel=1e-10)
    r = _near(a, 0.001, 1)
    assert r[0].moment[2] > 1.03 * m and pm.equilibrate(r[0])[0].moment[2] == pytest.approx(m, rel=2e-3)
    f, = pm.equilibrate(pm.BarMagnet(SIZE, knee(), cells=(2, 4, 16)))
    assert pm.equilibrate(_near(f, 0.03)[0])[0].moment[2] == pytest.approx(f.moment[2], rel=1e-10)
    assert _near(f, 0.0)[0].H.min() < -180e3                                    # pushed together it passes the knee
    assert pm.equilibrate(_near(f, 0.0)[0])[0].moment[2] < f.moment[2] * (1 - 1e-4)
    pieces, = pm.equilibrate(pm.BarMagnet((0.006, 0.015, 0.030), steep(), cells=(2, 4, 16)))
    assert pieces.moment[2] < 0.4 * m                                           # half a bar has less than half its moment


def test_the_field_beyond_the_curve_is_refused():
    f = pm.BarMagnet(SIZE, knee(), cells=(2, 2, 8))
    with pytest.raises(ValueError) as e:
        pm.equilibrate(f, (0, 0, -2.1e5))
    assert code_of(e.value) == "permanent_magnet.off_curve" and e.value.data["H"] < e.value.data["H_min"] == pytest.approx(-2e5)
    pm.equilibrate(f, (0, 0, -5e4))
    pm.equilibrate(f, (0, 0, 1.9e5))


# --------------------------------------------------------------------------------------------------------------------- the pull

def test_the_pull_between_rigid_bars_is_the_cores():
    """The closed form against core.em.magnetic_field.force_on_magnet (Gauss's rule on two faces): apart, side by side,
    shifted, turned by right angles, touching; and Newton's third law."""
    A = pm.BarMagnet(SIZE, rigid(1.1), cells=(2, 2, 3))
    a, = pm.equilibrate(A)
    b0, = pm.equilibrate(pm.BarMagnet((0.01, 0.008, 0.02), rigid(0.7), cells=(2, 3, 2)))
    for centre, axis, side in (((0, 0, 0.045), (0, 0, 1), None), ((0, 0, 0.045), (0, 0, -1), None), ((0.02, 0.004, 0.01), (0, 0, 1), None),
                               ((0.003, 0.02, -0.02), (0, 0, -1), (0, 1, 0)), ((-0.02, -0.003, 0.033), (0, 0, 1), (0, -1, 0))):
        b = b0.at(centre, axis, side)
        L = mf.force_on_magnet(mf.Magnet(mf.Cuboid(b.size, 0.7), centre, axis, side=side), mf.Magnet(mf.Cuboid(SIZE, 1.1)), rtol=1e-9)
        want = L.F
        assert pm.load(b, a, rtol=1e-6).T == pytest.approx(L.T, abs=1e-5 * np.linalg.norm(want) * 0.02)
        assert pm.pull(b, a) == pytest.approx(want, abs=1e-7 * np.linalg.norm(want))
        assert pm.pull(a, b) == pytest.approx(-want, abs=1e-7 * np.linalg.norm(want))
    c = [pm.pull(a.at((0, 0, 0.06 + g)), a)[2] for g in (0.0, 1e-7)]
    assert c[0] == pytest.approx(c[1], rel=1e-3) and c[0] < -1.0
    cube, = pm.equilibrate(pm.BarMagnet((0.01, 0.01, 0.01), rigid(), cells=(1, 1, 1)))
    m = cube.moment[2]
    assert pm.pull(cube.at((0, 0, 0.5)), cube)[2] == pytest.approx(-3 * MU0 * m * m / (2 * math.pi * 0.5 ** 4), rel=1e-3)


LEVEL = [(0, 0.016, 0), (0, 0.045, 0), (0.007, 0, 0), (0.106, 0, 0), (0, 0.015, 0), (0.006, 0, 0), (0, 0.003, 0.06), (0.003, 0, 0.06), (0, -0.016, 0.06),
         (0.006, 0.015, 0), (-0.006, 0.015, 0.06), (0.006, 0, 0.02), (0, 0.016, 0.02)]


def test_the_pull_where_edges_lie_in_one_line():
    """Bars level side by side, apart or touching, corner to corner, a step in a stack: an edge of the one lies in the line of an
    edge of the other, where the closed form has 0 × ln 0. Rigid ones against the core; Newton's third law does not see an error
    here, but 0.1 µm aside it is gone."""
    a, = pm.equilibrate(pm.BarMagnet(SIZE, rigid(), cells=(1, 2, 2)))
    half, = pm.equilibrate(pm.BarMagnet((0.006, 0.015, 0.03), rigid(0.8), cells=(1, 1, 2)))
    for b, Br, places in ((a, 1.0, LEVEL), (half, 0.8, [(0, 0.016, 0.015), (0, 0.016, -0.015), (0.0065, 0, 0.015)])):
        for c in places:
            for u in (1, -1):
                x = b.at(c, axis=(0, 0, u))
                want = mf.force_on_magnet(mf.Magnet(mf.Cuboid(b.size, Br), c, (0, 0, u)), mf.Magnet(mf.Cuboid(SIZE, 1.0)), rtol=1e-7).F
                F = pm.pull(x, a)
                assert F == pytest.approx(want, abs=2e-6 * np.linalg.norm(want))
                assert pm.pull(a, x) == pytest.approx(-F, abs=1e-9 * np.linalg.norm(want))
                aside = pm.pull(x.at(np.array(c) + (1e-7, 1e-7, 0)), a)
                assert aside == pytest.approx(F, abs=5e-4 * np.linalg.norm(want))


@pytest.mark.parametrize("u", [1, -1])
def test_the_pull_of_a_level_pair(u):
    """Two steep bars side by side in their own state: the closed form against Gauss's rule from 1 to 100 mm; a line material:
    against −dE/dg."""
    a = pm.BarMagnet(SIZE, steep(), cells=(2, 4, 12))
    F = []
    for e, w in (((0, 1, 0), 0.015), ((1, 0, 0), 0.006)):
        for g in (0.001, 0.01, 0.1):
            p = pm.equilibrate([a, a.at(np.array(e) * (w + g), axis=(0, 0, u))])
            F.append(pm.pull(p[1], p[0]))
            L = pm.load(p[1], p[0], rtol=1e-6)
            assert F[-1] == pytest.approx(L.F, abs=1e-5 * np.linalg.norm(L.F))
            assert u * F[-1] @ e > 0                                          # alike side by side they repel
    F = np.linalg.norm(F, axis=1)
    assert np.all(F[[2, 5]] < 0.01 * F[[0, 3]])                                # and little of it is left at 100 mm
    line = pm.MagnetMaterial(0.8, 1.5, H_min=-math.inf)
    c = pm.BarMagnet((0.01, 0.01, 0.02), line, cells=(8, 8, 16))

    def pair(g):
        return pm.equilibrate([c, c.at((0, 0.01 + g, 0), axis=(0, 0, u))])

    def energy(g):
        return sum(float(np.sum(b.volumes * ((b.J - 0.8) ** 2 / MU0 - 0.5 * b.J * b.H))) for b in pair(g))
    d = 2e-4
    p = pair(0.005)
    assert pm.pull(p[1], p[0])[1] == pytest.approx(-(energy(0.005 + d) - energy(0.005 - d)) / (2 * d), rel=1.5e-2)


def test_bars_that_are_not_parallel_go_by_gauss():
    """At a right angle, and turned by 5° about each axis, against the charges by rigid cuboids' own force."""
    a, = pm.equilibrate(pm.BarMagnet(SIZE, rigid(), cells=(1, 2, 3)))
    A = mf.Magnet(mf.Cuboid(SIZE, 1.0))
    t = math.radians(5)
    for c, axis, side in (((0.04, 0, 0.02), (1, 0, 0), (0, 1, 0)), ((0, 0.045, 0.02), (0, -1, 0), (1, 0, 0)), ((0, 0.004, 0.066), (0, math.sin(t), math.cos(t)), (1, 0, 0)),
                          ((0.002, 0, 0.066), (math.sin(t), 0, math.cos(t)), None), ((0.002, 0.003, 0.062), (0, 0, 1), (math.cos(t), math.sin(t), 0))):
        want = mf.force_on_magnet(mf.Magnet(mf.Cuboid(SIZE, 1.0), c, axis, side=side), A, rtol=1e-8).F
        assert pm.pull(a.at(c, axis, side), a) == pytest.approx(want, abs=1e-4 * np.linalg.norm(want))


def test_a_pull_that_does_not_settle_is_refused():
    """A magnet in contact with a few large cells: load tells its error, pull refuses; with a gap both are right."""
    a, = pm.equilibrate(pm.BarMagnet(SIZE, rigid(), cells=(1, 1, 2)))
    for gap in (0.0, 0.01):
        small = mf.Magnet(mf.Cuboid((0.004, 0.004, 0.004), 1.0), (0.0005, 0.001, 0.032 + gap))
        want = -mf.force_on_magnet(small, mf.Magnet(mf.Cuboid(SIZE, 1.0)), rtol=1e-8).F
        L = pm.load(a, small)
        if gap:
            assert pm.pull(a, small) == pytest.approx(want, abs=1e-3 * np.linalg.norm(want))
        else:
            assert L.error > 1e-3 * np.linalg.norm(want) and np.linalg.norm(L.F - want) < 3 * L.error
            with pytest.raises(RuntimeError) as e:
                pm.pull(a, small)
            assert code_of(e.value) == "permanent_magnet.no_convergence" and "load" in str(e.value)


def test_the_pull_of_any_states_against_gauss():
    """Bars with unequal cells: the closed form against the charges of one in the field of the other; torques about one
    point cancel."""
    a, b = _near(pm.equilibrate(pm.BarMagnet(SIZE, steep(), cells=(2, 4, 12)))[0], 0.004)
    b = b.at((0.004, -0.003, 0.034))
    F = pm.pull(b, a)
    o = (0.01, 0.02, 0.005)
    L, K = pm.load(b, a, about=o, rtol=1e-7), pm.load(a, b, about=o, rtol=1e-7)
    assert F == pytest.approx(L.F, abs=1e-5 * np.linalg.norm(F)) and L.error < 1e-5 * np.linalg.norm(F)
    assert L.F + K.F == pytest.approx(np.zeros(3), abs=1e-5 * np.linalg.norm(F))
    assert L.T + K.T == pytest.approx(np.zeros(3), abs=1e-5 * np.linalg.norm(L.T))
    r = np.random.default_rng(4)                                                 # no symmetry left, a quarter turn
    d, a2 = [{**x.as_dict(), "J": r.uniform(0.2, 1.2, x.cells).tolist()} for x in (b, a)]
    d["side"], a2 = [0.0, 1.0, 0.0], pm.source(a2)
    F, L = pm.pull(pm.source(d), a2), pm.load(pm.source(d), a2, rtol=1e-7)
    assert F == pytest.approx(L.F, abs=2e-5 * np.linalg.norm(F))
    both = mf.Field([a, mf.Magnet(mf.Cuboid((0.01, 0.01, 0.01), 0.5), (0.05, 0, 0.03))])
    assert pm.pull(b, both) == pytest.approx(pm.load(b, both, rtol=1e-6).F, abs=2e-5 * np.linalg.norm(F))


def test_a_coil_pulls_the_bar_as_the_bar_pulls_the_coil():
    a, = pm.equilibrate(pm.BarMagnet(SIZE, steep(), cells=(2, 4, 12)))
    coil = mf.Coil(Winding("circle", 0.03, 0.0, 0.05, 300), 2.0, (0.0, 0.0, 0.07))
    a, = pm.equilibrate(a, coil)
    F = pm.pull(a, coil)
    assert F[2] > 0.1                                                          # its north pole towards the coil's south
    assert F == pytest.approx(-mf.force_on_coil(coil, a).F, abs=2e-4 * F[2])


def test_the_pull_is_the_slope_of_the_energy():
    """Two bars of a line material (µ_rec 1.5): E = Σ V[(J − B_r)²/(2χµ₀) − JH/2] is stationary in J, so F = −dE/dg."""
    line = pm.MagnetMaterial(0.8, 1.5, H_min=-math.inf)
    a, = pm.equilibrate(pm.BarMagnet((0.01, 0.01, 0.02), line, cells=(8, 8, 40)))

    def energy(g, u):
        return sum(float(np.sum(b.volumes * ((b.J - 0.8) ** 2 / (MU0 * 0.5 * 2) - 0.5 * b.J * b.H))) for b in _near(a, g, u))
    for u in (1, -1):
        d = 2e-4
        slope = -(energy(0.005 + d, u) - energy(0.005 - d, u)) / (2 * d)
        p = _near(a, 0.005, u)
        assert pm.pull(p[1], p[0])[2] == pytest.approx(slope, rel=8e-3)
        assert u * slope < 0


# --------------------------------------------------------------------------------------------------------------------- refusals

def test_refusals():
    m = steep()
    H = np.array([-1e5, -5e4, 0.0])
    bad = [lambda: pm.MagnetMaterial(0.4, 1.1), lambda: pm.MagnetMaterial(0.4, 0.99, H_min=-1e5), lambda: pm.MagnetMaterial(0.4, 1.1, H_min=1.0),
           lambda: pm.MagnetMaterial("curve", 1.1), lambda: pm.MagnetMaterial((H, [0.1, 0.3]), 1.1), lambda: pm.MagnetMaterial(0.4, 1.1, H_min=[1, [2]]),
           lambda: pm.MagnetMaterial((H[::-1], [0.1, 0.3, 0.4]), 1.1), lambda: pm.MagnetMaterial((H + 1, [0.1, 0.3, 0.4]), 1.1),
           lambda: pm.MagnetMaterial((H, [0.1, 0.4, 0.3]), 1.1), lambda: pm.MagnetMaterial((H, [-0.3, 0.3, 0.4]), 1.1),
           lambda: pm.MagnetMaterial((H, [0.1, math.nan, 0.4]), 1.1), lambda: pm.MagnetMaterial((H, [0.1, 0.3, 0.4]), 1.1, H_min=-2e5),
           lambda: pm.BarMagnet(SIZE, 1.2), lambda: pm.BarMagnet(SIZE, m, cells=(1, 2)), lambda: pm.BarMagnet(SIZE, m, cells=(0, 2, 2)),
           lambda: pm.BarMagnet(SIZE, m, cells=(1.5, 2, 2)), lambda: pm.BarMagnet(SIZE, m, cells=(100, 100, 100)), lambda: pm.BarMagnet(SIZE, m, grade=0.9),
           lambda: pm.BarMagnet(SIZE, m, grade=(0.5, 1.0)), lambda: pm.BarMagnet(SIZE, m, grade=(math.nan, 0.5)), lambda: pm.equilibrate([]),
           lambda: pm.equilibrate([1]), lambda: pm.equilibrate(pm.BarMagnet(SIZE, m), 5.0), lambda: pm.equilibrate(pm.BarMagnet(SIZE, m), (0, 0, math.nan)),
           lambda: pm.equilibrate(pm.BarMagnet(SIZE, m), rtol=0.1)]
    for f in bad:
        with pytest.raises(ValueError) as e:
            f()
        assert code_of(e.value) == "permanent_magnet.bad_input"
    for f in (lambda: pm.MagnetMaterial(None, 1.1), lambda: pm.BarMagnet((0, 1, 1), m), lambda: pm.BarMagnet(SIZE, m, axis=(0, 0, 0)), lambda: pm.BarMagnet(SIZE, m, (0, 0))):
        with pytest.raises(ValueError) as e:
            f()
        assert code_of(e.value) == "magnetics.bad_input"
    fresh = pm.BarMagnet((0.01, 0.01, 0.01), m, cells=(2, 2, 2))
    for f in (lambda: fresh.moment, lambda: fresh.mean_J, lambda: fresh.B((0, 0, 1)), lambda: pm.pull(fresh, mf.Uniform((0, 0, 1)))):
        with pytest.raises(ValueError) as e:
            f()
        assert code_of(e.value) == "permanent_magnet.not_settled"
    a, = pm.equilibrate(pm.BarMagnet((0.01, 0.01, 0.01), rigid(), cells=(2, 2, 2)))
    near = a.at((0.005, 0.004, 0.009), axis=(0.1, 0, 1))
    small = mf.Magnet(mf.Cuboid((0.008, 0.008, 0.008), 1.0), (0.002, 0, 0))
    for f in (lambda: pm.equilibrate([a, near]), lambda: pm.pull(a, near), lambda: pm.load(a, small)):
        with pytest.raises(ValueError) as e:
            f()
        assert code_of(e.value) == "magnetics.inside_magnet"
    pm.equilibrate([a, a.at((0, 0, 0.01)), a.at((0.01, 0, 0))])                # touching bars share no volume
    sliver = a.at((0.00997, 0, 0.00997))                                      # 30 µm of a corner
    for f in (lambda: pm.pull(a, sliver), lambda: pm.load(a, sliver), lambda: pm.equilibrate([a, sliver]), lambda: pm.equilibrate(a, sliver)):
        with pytest.raises(ValueError) as e:
            f()
        assert code_of(e.value) == "magnetics.inside_magnet"
    with pytest.raises(ValueError) as e:                                      # B jumps on a side face
        a.B((0.005, 0, 0))
    assert code_of(e.value) == "magnetics.on_current"


def test_when_two_bars_overlap():
    """Turned bars that only the direction across an edge of each parts, or a face of the second only: apart by 0.1 mm, and not."""
    a, = pm.equilibrate(pm.BarMagnet((0.01, 0.01, 0.06), rigid(), cells=(1, 1, 1)))
    # two square rods crossed like an X, each standing on an edge: edge upon edge at the height 2 · 0.01/√2
    x = a.at((0, 0, 0), axis=(1, 0, 0), side=(0, 1, 1))
    top = 0.01 * math.sqrt(2)
    y = lambda h: a.at((0, 0, h), axis=(0, 1, 0), side=(1, 0, 1))                                    # noqa: E731
    # a rod lying across a corner of a cube
    cube, = pm.equilibrate(pm.BarMagnet((0.02, 0.02, 0.02), rigid(), cells=(1, 1, 1)))
    n = np.array([1.0, 1.0, 0.0]) / math.sqrt(2)
    z = lambda h: a.at((0.01 * math.sqrt(2) + 0.005 + h) * n, axis=(0, 0, 1), side=n)                # noqa: E731
    t = np.array([1.0, 1.0, 1.0]) / math.sqrt(3)
    w = lambda h: a.at((0.01 * math.sqrt(3) + 0.005 + h) * t, axis=(1, -1, 0), side=t)               # noqa: E731
    for first, second, h in ((x, y, top), (y(top), lambda d: x.at((0, 0, -d)), 0.0), (cube, z, 0.0), (z(0.0), lambda d: cube.at(-d * n), 0.0), (cube, w, 0.0)):
        pm.equilibrate([first, second(h + 1e-4)])
        with pytest.raises(ValueError) as e:
            pm.equilibrate([first, second(h - 1e-4)])
        assert code_of(e.value) == "magnetics.inside_magnet"


def test_what_lies_inside_a_bar_is_refused():
    """A magnet, a wire, a winding's copper, a dipole or another bar inside a bar are no outer field, for the state and the force
    alike; beside it, in contact or round it they are."""
    a, = pm.equilibrate(pm.BarMagnet(SIZE, steep(), cells=(2, 3, 6)))
    cube = lambda *c: mf.Magnet(mf.Cuboid((0.004, 0.004, 0.004), 1.0), c)                            # noqa: E731
    wire = lambda y: mf.Filament([(-0.1, y, 0.001), (0.1, y, 0.001)], 5.0)                           # noqa: E731
    up = mf.Uniform((0, 0, 1e-4))
    for s in (cube(0, 0, 0), cube(0.0045, 0.009, 0.0315), wire(0.0), wire(0.0074), mf.Coil(Winding("circle", 0.002, 0.02, 0.02, 100), 2.0),
              mf.Dipole((0, 0, 1.0), (0.001, 0, 0.0)), a.at((0, 0.005, 0.01)), mf.Magnet(mf.Cuboid((0.05, 0.05, 0.2), 0.1))):
        for f in (lambda: pm.equilibrate(a, mf.Field([up, s])), lambda: pm.pull(a, mf.Field([up, s])), lambda: pm.load(a, s)):
            with pytest.raises(ValueError) as e:
                f()
            assert code_of(e.value) == "magnetics.inside_magnet"
    b = pm.BarMagnet(SIZE, steep(), (0, 0.02, 0), cells=(2, 3, 6))
    with pytest.raises(ValueError) as e:                                      # the second of two bars
        pm.equilibrate([a, b], cube(0, 0.02, 0.01))
    assert code_of(e.value) == "magnetics.inside_magnet"
    for s in (cube(0, 0, 0.032), cube(0.005, 0, 0), wire(0.0076), mf.Coil(Winding("circle", 0.02, 0.005, 0.05, 100), 2.0), a.at((0, 0.015, 0))):
        assert np.all(np.isfinite(pm.equilibrate(a, s)[0].J))

    class Lump(mf.Source):                                                    # a body of a kind of its own: by its inside
        def _eval(self, Q):
            return np.zeros(Q.shape), None

        def _inside(self, Q):
            return np.linalg.norm(Q, axis=1) < 0.012
    for f in (lambda: pm.equilibrate(a, Lump()), lambda: pm.load(a, Lump())):
        with pytest.raises(ValueError) as e:
            f()
        assert code_of(e.value) == "magnetics.inside_magnet"


def test_a_broken_description_is_refused():
    a, = pm.equilibrate(pm.BarMagnet(SIZE, knee(), cells=(2, 2, 3)))
    d = a.as_dict()
    J, low, m = a.J.tolist(), a.low.tolist(), d["material"]
    nan, above = np.array(J), np.array(low)
    nan[0, 1, 2], above[1, 0, 1] = math.nan, 1.0
    bad = [{"kind": "bar_magnet"}, {k: v for k, v in d.items() if k != "J"}, {**d, "colour": "red"}, {**d, "J": J[0]}, {**d, "J": "x"}, {**d, "J": nan.tolist()},
           {**d, "low": above.tolist()}, {**d, "low": None}, {**d, "H": None}, {**d, "J": None}, {**d, "material": 3}, {**d, "material": {"curve": 1.0}},
           {**d, "material": {**m, "H_min": -9e9}}, {**d, "cells": [2, 2]}, {"kind": "field"}, {"kind": "field", "sources": 3},
           {"kind": "field", "sources": [d, {"kind": "bar_magnet"}]}]
    for x in bad:
        with pytest.raises(ValueError) as e:
            pm.source(x)
        assert code_of(e.value) == "permanent_magnet.bad_input"
    for x in ({**d, "size": None}, {**d, "centre": "here"}, {"kind": "nothing"}, 3):
        with pytest.raises(ValueError) as e:
            pm.source(x)
        assert code_of(e.value) == "magnetics.bad_input"
    assert pm.source(d) == a


# ----------------------------------------------------------------------------------------------------- the school's bar (S29)

@needs_curves
def test_the_school_bar_alone():
    """The design's §4.3, §5.3 (AB3 S29), here with cells thinner towards the sides (≤ 0.3 % from its table)."""
    for name, m, J, B in (("alnico5_cast", 4.3087, 0.805, (95.55, 41.14, 13.24, 2.121)), ("ferrite_y30", 1.6264, 0.996, (52.25, 20.21, 5.837, 0.8459)),
                          ("ndfeb_n42", 5.5676, 0.997, (179.1, 69.25, 19.99, 2.896))):
        a, = pm.equilibrate(pm.BarMagnet(SIZE, pm.MagnetMaterial.named(name)))
        assert a.cells == (4, 8, 48) and a.moment[2] == pytest.approx(m, rel=3e-4)
        assert a.mean_J / a.material.Br == pytest.approx(J, abs=1.5e-3)
        assert [1e3 * a.B((0, 0, 0.03 + d))[2] for d in (0.005, 0.01, 0.02, 0.05)] == pytest.approx(B, rel=1.5e-3)


@needs_curves
def test_the_school_bars_pole_to_pole():
    """First approach, N to S and N to N, and after 1 mm (N): within 0.5 % of the design's table at 10 mm."""
    for name, FNS, FNN, back, after in (("alnico5_cast", 2.1999, 1.6424, 1.2927, 0.933), ("ferrite_y30", 0.4607, 0.4581, 0.4490, 0.9989),
                                        ("ndfeb_n42", 5.4053, 5.3799, 5.3799, 1.0)):
        a, = pm.equilibrate(pm.BarMagnet(SIZE, pm.MagnetMaterial.named(name)))
        p = _near(a, 0.01, 1)
        assert pm.pull(p[1], p[0])[2] == pytest.approx(-FNS, rel=5e-4)
        p = _near(a, 0.01)
        assert pm.pull(p[1], p[0])[2] == pytest.approx(FNN, rel=5e-4)
        q = _near(a, 0.001)
        p = _near(q[0], 0.01, b=q[1])
        assert pm.pull(p[1], p[0])[2] == pytest.approx(back, rel=5e-4)
        assert pm.equilibrate(q[0])[0].moment[2] / a.moment[2] == pytest.approx(after, abs=5e-4)


@needs_curves
def test_the_school_bars_side_by_side():
    """The force between bars level beside each other, alike and opposite, 1 and 10 mm apart (N): also by Gauss's rule."""
    for name, alike, opposite in (("alnico5_cast", (4.7529, 1.9698), (-7.3742, -2.2672)), ("ferrite_y30", (1.0700, 0.27190), (-1.0772, -0.27240)),
                                  ("ndfeb_n42", (12.558, 3.1864), (-12.628, -3.1912))):
        a, = pm.equilibrate(pm.BarMagnet(SIZE, pm.MagnetMaterial.named(name)))
        for u, want in ((1, alike), (-1, opposite)):
            p = [pm.equilibrate([a, a.at((0, 0.015 + g, 0), axis=(0, 0, u))]) for g in (0.001, 0.01)]
            assert [pm.pull(y, x)[1] for x, y in p] == pytest.approx(want, rel=5e-4)
            assert pm.load(p[1][1], p[1][0], rtol=1e-6).F[1] == pytest.approx(want[1], rel=5e-4)


@needs_curves
def test_the_school_bars_joined_and_cut():
    a, = pm.equilibrate(pm.BarMagnet(SIZE, pm.MagnetMaterial.named("alnico5_cast")))
    m = a.moment[2]
    for (x, y, z), u, both, one in (((0, 0, 0.03), 1, 2.125, 1.0), ((0, 0.0075, 0), 1, 1.756, 0.910), ((0.003, 0, 0), 1, 1.553, 0.825), ((0.003, 0, 0), -1, 0, 1)):
        p = pm.equilibrate([a.at((-x, -y, -z)), a.at((x, y, z), axis=(0, 0, u))])
        assert (p[0].moment[2] + p[1].moment[2]) / m == pytest.approx(both, abs=5e-3)
        assert pm.equilibrate(p[0])[0].moment[2] / m == pytest.approx(one, abs=2e-3)
    half, = pm.equilibrate(pm.BarMagnet((*SIZE[:2], 0.03), a.material))
    assert half.moment[2] / m == pytest.approx(0.294, abs=2e-3)
    p = pm.equilibrate([half.at((0, 0, -0.015)), half.at((0, 0, 0.015))])
    assert (p[0].moment[2] + p[1].moment[2]) / m == pytest.approx(0.659, abs=3e-3)


@needs_curves
def test_the_cells_of_the_school_bar():
    """The errors fall as 1/n²: the default cells against (6, 12, 72): forces 0.2 % apart at 10 mm, 0.6 % at 1 mm."""
    al = pm.MagnetMaterial.named("alnico5_cast")
    F = {}
    for cells in (None, (6, 12, 72)):
        a, = pm.equilibrate(pm.BarMagnet(SIZE, al, cells=cells))
        F[cells] = [pm.pull(*_near(a, g, 1)[::-1])[2] for g in (0.01, 0.001)]
    assert F[None] == pytest.approx(F[6, 12, 72], rel=6e-3) and F[None][0] == pytest.approx(F[6, 12, 72][0], rel=2.5e-3)


@needs_curves
def test_an_ndfeb_bar_beyond_the_least_its_sheets_print_is_refused():
    """Its line ends where core.data_alloys ends it, and never beyond the least H_cJ: like poles 1 mm apart are still on it
    (−846 of −860 kA/m), 0.5 mm apart no more; side by side even in contact."""
    al = pm.MagnetMaterial.named("ndfeb_n42")
    assert al.H_min == max(data_alloys.magnet_curve("ndfeb_n42")[0][0], -data_alloys.NDFEB_N42["Hcj_min"])
    n, = pm.equilibrate(pm.BarMagnet(SIZE, al))
    for refused in (lambda: pm.equilibrate(n, (0, 0, -6e5)), lambda: _near(n, 0.0005)):
        with pytest.raises(ValueError) as e:
            refused()
        assert code_of(e.value) == "permanent_magnet.off_curve" and e.value.data["H_min"] == pytest.approx(al.H_min)
    assert min(b.low.min() for b in _near(n, 0.001)) > al.H_min
    assert min(b.low.min() for b in pm.equilibrate([n, n.at((0, 0.015, 0))])) > 0.7 * al.H_min
