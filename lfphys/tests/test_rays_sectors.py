# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""``core.optics.rays``' cylinder sectors, torus and half-cylinders (AB3, step E-OPT; design
``sources/explore_AB3_2026-12-25_design.md`` §S35.4, §S35.6).

The older shapes against frozen copies of the two functions the sector and the torus changed (bit for bit).

Second methods: a half-cylinder against its closed form in the plane (written here from Snell's law and the circle), a
torus's crossings against the companion matrix's eigenvalues, a fine march with bisection and two circles, its normal
against the wall's numerical gradient, the kept angular momentum, a sector's two halves against the whole; the design's
numbers for the disc, the water cell and the S-shaped bar (its prototypes ``explore_AB3_2026-12-25/s35_shapes.py``,
``s35_disc.py``, ``s35_sbar.py``)."""

import math

import numpy as np
import pytest

from lfphys.codes import code_of
from lfphys.core.optics import rays as R

ACRYLIC, BK7 = R.Material("pmma_beadie2015"), R.Material("schott_n_bk7")
G149, WATER = R.Constant(1.49, name="glass"), R.Constant(1.332, name="water")
LASER = 635.0


def _norm(v):
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def _tube(shape, inside=G149, outside=R.AIR, pose=R.Pose()):
    return R.PosedSurface(shape, pose, None, "refract", inside, outside, name="wall")


# --- the shapes that were there before ------------------------------------------------------------------------------
def _hit_distance_before(srf, P, D, departing):
    """``rays._hit_distance`` as it was before the sectors and the torus (2026-12-24), kept word for word."""
    q, d = srf.pose.to_local(P, D)
    sh = srf.shape
    best = np.full(len(P), np.inf)
    with np.errstate(divide="ignore", invalid="ignore", over="ignore"):
        if isinstance(sh, R.Quadric):
            roots, real = R._quadric_roots(q, d, sh)
        elif isinstance(sh, R.Sphere):
            roots, real = R._round_roots(q, d, R._dot(d, d), R._dot(q, d), R._dot(q, q) - sh.radius ** 2)
        else:
            roots, real = R._round_roots(q, d, d[:, 0] ** 2 + d[:, 1] ** 2, q[:, 0] * d[:, 0] + q[:, 1] * d[:, 1],
                                       q[:, 0] ** 2 + q[:, 1] ** 2 - sh.radius ** 2)
        excl = [np.zeros(len(P), bool) for _ in roots]
        if departing.any():
            if len(roots) == 1:
                excl[0] = departing
            else:
                first = np.abs(roots[0]) <= np.abs(np.where(np.isnan(roots[1]), np.inf, roots[1]))
                excl = [departing & first, departing & ~first]
        for tt, ex in zip(roots, excl):
            good = real & np.isfinite(tt) & (tt > R._T_AHEAD) & ~ex
            x, y, z = q[:, 0] + tt * d[:, 0], q[:, 1] + tt * d[:, 1], q[:, 2] + tt * d[:, 2]
            if isinstance(sh, R.Quadric):
                if sh.c != 0.0:
                    good &= 1.0 - (1.0 + sh.K) * sh.c * z >= -1e-12
                if srf.aperture is not None:
                    good &= srf.aperture.contains(x, y)
            elif isinstance(sh, R.Cylinder):
                good &= np.abs(z) <= sh.half_length * (1.0 + 1e-12)
            best = np.where(good & (tt < best), tt, best)
        if isinstance(sh, R.Quadric) and sh.c != 0.0:  # the Newton step of ``_intersect``
            c, k1 = sh.c, 1.0 + sh.K
            ok = np.isfinite(best)
            tb = np.where(ok, best, 0.0)
            x, y, z = q[:, 0] + tb * d[:, 0], q[:, 1] + tb * d[:, 1], q[:, 2] + tb * d[:, 2]
            F = c * (x * x + y * y + k1 * z * z) - 2.0 * z
            dF = 2.0 * c * (x * d[:, 0] + y * d[:, 1] + k1 * z * d[:, 2]) - 2.0 * d[:, 2]
            corr = np.where(ok & (dF != 0), F / dF, 0.0)
            best = np.where(np.abs(corr) <= 1e-9 * (1.0 + np.abs(tb)), best - corr, best)
    return best


def _oriented_normal_before(srf, Pa, Da):
    """``rays._oriented_normal`` as it was before the torus (2026-12-24), kept word for word."""
    q, d = srf.pose.to_local(Pa, Da)
    sh = srf.shape
    if isinstance(sh, R.Quadric):
        c = sh.c
        if c == 0.0:
            N = np.zeros_like(q)
            N[:, 2] = np.where(d[:, 2] < 0, -1.0, 1.0)
            plus = d[:, 2] > 0
        else:
            N = np.stack([c * q[:, 0], c * q[:, 1], c * (1.0 + sh.K) * q[:, 2] - 1.0], axis=1)
            N /= np.sqrt(R._dot(N, N))[:, None]
            s = R._dot(N, d)
            plus = s < 0  # this N is -grad F's opposite: the plus side is where -N points
            N = N * np.where(s < 0, -1.0, 1.0)[:, None]
    else:
        N = q.copy()
        if isinstance(sh, R.Cylinder):
            N[:, 2] = 0.0
        N /= np.sqrt(R._dot(N, N))[:, None]
        s = R._dot(N, d)
        plus = s > 0
        N = N * np.where(s < 0, -1.0, 1.0)[:, None]
    return srf.pose.vectors_to_global(N), plus


@pytest.mark.parametrize("shape, aperture", [
    (R.Quadric(), None), (R.Quadric(), R.Circle(9.0)), (R.Quadric(30.0, -0.6), R.Annulus(2.0, 12.0)),
    (R.Quadric(-40.0, 0.3), R.Rect(6.0, 9.0)), (R.Sphere(11.0), None), (R.Cylinder(9.0, 7.0), None)])
def test_the_older_shapes_are_unchanged_bit_for_bit(shape, aperture):
    """The distances and the normals of planes, conics, spheres and whole cylinders against the functions as they were,
    for rays from afar and for rays that leave the surface."""
    rng = np.random.default_rng(20)
    srf = R.PosedSurface(shape, R.Pose((1.0, -2.0, 0.5), (0.2, -0.1, 1.0), (0.0, 1.0, 0.3)), aperture, "refract", G149,
                         R.AIR)
    P, D = rng.uniform(-15, 15, (4000, 3)), _norm(rng.normal(size=(4000, 3)))
    off = np.zeros(4000, bool)
    t = R._hit_distance(srf, P, D, off)
    k = np.isfinite(t)
    assert k.sum() > 200 and np.array_equal(t, _hit_distance_before(srf, P, D, off))
    X, V = P[k] + t[k][:, None] * D[k], _norm(rng.normal(size=(k.sum(), 3)))
    for d in (D[k], V):
        for a, b in zip(R._oriented_normal(srf, X, d), _oriented_normal_before(srf, X, d)):
            assert np.array_equal(a, b)
    dep = rng.random(k.sum()) < 0.7
    assert np.array_equal(R._hit_distance(srf, X, V, dep), _hit_distance_before(srf, X, V, dep))


# --- cylinder sectors ------------------------------------------------------------------------------------------------
def test_two_halves_are_the_whole_cylinder_bit_for_bit():
    """A cylinder as one shape and as sectors that meet: the same distances to the last bit; the traced segments (in
    another order, so in other batches of the array arithmetic) to round-off; a whole-turn sector is the cylinder."""
    def rows(s):
        o = np.lexsort([s.born, s.gen, s.origin])  # a closed cylinder: one segment per ray, generation and kind of birth
        return np.column_stack([s.origin, s.gen, s.born, s.P0, s.D, np.minimum(s.length, 1e9), s.power0, s.opl0])[o]

    rng = np.random.default_rng(1)
    P = np.column_stack([rng.uniform(-12, 12, 800), rng.uniform(-12, 12, 800), np.full(800, -30.0)])
    D = _norm(np.column_stack([rng.normal(0, 0.4, 800), rng.normal(0, 0.4, 800), np.ones(800)]))
    pose = R.Pose((0.3, 0.2, 0.0), (0.3, 1.0, 0.1))
    ref = R.trace_scene(R.Scene([_tube(R.Cylinder(8.0, 20.0), pose=pose)]), LASER, P, D)
    assert (ref.surface >= 0).sum() > 500
    for secs in (((0.0, 360.0),), ((-30.0, 100.0), (100.0, 330.0)), ((0, 120), (120, 240), (240, 360))):
        walls = [_tube(R.Cylinder(8.0, 20.0, q), pose=pose) for q in secs]
        off = np.zeros(800, bool)
        t = np.min([R._hit_distance(w, P, D, off) for w in walls], 0)
        assert np.array_equal(t, R._hit_distance(_tube(R.Cylinder(8.0, 20.0), pose=pose), P, D, off)), secs
        a, b = rows(R.trace_scene(R.Scene(walls), LASER, P, D)), rows(ref)
        assert np.array_equal(a[:, :3], b[:, :3]) and np.max(np.abs(a - b) / (1 + np.abs(b))) < 1e-10, secs


def test_a_sector_lets_light_through_where_there_is_no_wall():
    s = R.Scene([_tube(R.Cylinder(5.0, 5.0, (-90.0, 90.0)), inside=R.AIR, outside=R.AIR)])
    P, D = np.array([[-20.0, 1.0, 0.0], [20.0, 1.0, 0.0], [0.0, -20.0, 0.0]]), np.array([[1.0, 0, 0], [-1.0, 0, 0], [0, 1.0, 0]])
    r = R.trace_scene(s, LASER, P, D, split=False)
    x = [r.P1[(r.origin == i) & np.isfinite(r.P1[:, 0]), 0] for i in range(3)]
    assert [len(v) for v in x] == [1, 1, 2]  # one wall at x > 0; along x = 0 both ends of the sector belong to it
    assert x[0] == pytest.approx([math.sqrt(24.0)]) and x[1] == pytest.approx([math.sqrt(24.0)])


# --- the half-cylinder -----------------------------------------------------------------------------------------------
def _half_disc(x0, alpha, n, r):
    """The ray meeting the flat face y = 0 at x0 at the angle alpha, in the glass behind it (z > 0), out of the round
    face: (the exit point, the exit direction's angle), by Snell's law and the circle; NaN: totally reflected
    there."""
    g = np.arcsin(np.sin(alpha) / n)
    b = x0 * np.sin(g)
    t = -b + np.sqrt(b * b + r * r - x0 * x0)
    x, z = x0 + t * np.sin(g), t * np.cos(g)
    i = g - np.arctan2(x, z)  # the signed incidence on the round face, from its normal at the polar angle atan2(x, z)
    with np.errstate(invalid="ignore"):
        return x, z, np.arctan2(x, z) + np.arcsin(n * np.sin(i))


def test_half_cylinder_against_the_closed_form():
    rng = np.random.default_rng(2)
    x0, al = rng.uniform(-20.0, 20.0, 1000), np.radians(rng.uniform(-80.0, 80.0, 1000))
    sc = R.Scene(R.half_cylinder(R.Pose(), 25.0, 10.0, G149))
    D = np.stack([np.sin(al), 0 * al, np.cos(al)], 1)
    r = R.trace_scene(sc, LASER, np.stack([x0, 0 * x0, 0 * x0], 1) - 100.0 * D, D, split=False)
    x, z, out = _half_disc(x0, al, 1.49, 25.0)
    first = (r.gen == 2) & (r.born == 1) & r.escaping  # in by the flat face, out by the round one
    o = r.origin[first]
    assert np.array_equal(np.sort(o), np.flatnonzero(np.isfinite(out))) and len(o) > 700
    assert np.max(np.abs(r.P0[first] - np.stack([x, 0 * x, z], 1)[o])) < 1e-12
    assert np.max(np.abs(np.arctan2(r.D[first, 0], r.D[first, 2]) - out[o])) < 1e-12
    assert r.ledger["mismatch"] == 0.0


def test_the_disc_s_angles_and_shares():
    """The design's (B): a thin ray through the centre reads Snell's angle; the shares reflected and refracted out."""
    sc = R.Scene(R.half_cylinder(R.Pose(), 45.0, 20.0, ACRYLIC))
    al = np.radians([10.0, 45.0, 60.0, 80.0])
    D = np.stack([np.sin(al), 0 * al, np.cos(al)], 1)
    r = R.trace_scene(sc, LASER, -125.0 * D, D)
    first = (r.gen == 2) & (r.born == 1) & r.escaping & (r.n_fresnel == 0)
    o = np.argsort(r.origin[first])
    assert np.degrees(np.arctan2(r.D[first, 0], r.D[first, 2]))[o] == pytest.approx([6.689, 28.316, 35.516, 41.347], abs=6e-4)
    assert 100 * r.power0[first][o] == pytest.approx([92.39, 91.41, 87.69, 59.01], abs=6e-3)
    back = (r.gen == 1) & r.escaping
    assert 100 * r.power0[back][np.argsort(r.origin[back])] == pytest.approx([3.88, 4.89, 8.76, 38.61], abs=6e-3)


def test_out_of_the_block_near_the_critical_angle():
    """The design's (D): a 2 mm light through the round face onto the flat one, R = 25 mm: the refracted share against
    the angle to the critical one (42.129 degrees), none 0.9 degrees behind it."""
    crit = math.asin(1 / ACRYLIC.n(LASER))
    assert math.degrees(crit) == pytest.approx(42.129, abs=6e-4)
    sc = R.Scene(R.half_cylinder(R.Pose(), 25.0, 10.0, ACRYLIC))
    for off, share in ((-1.0, 61.10), (0.0, 21.88), (0.6, 2.47), (0.9, 0.0)):
        a = crit + math.radians(off)
        d = np.array([-math.sin(a), 0.0, -math.cos(a)])  # from z > 0 towards the centre
        y = ((np.arange(401) + 0.5) / 401 - 0.5) * 2.0
        P = -60.0 * d + y[:, None] * np.array([math.cos(a), 0.0, -math.sin(a)])
        r = R.trace_scene(sc, LASER, P, np.repeat(d[None], 401, 0))
        got = r.power0[(r.gen == 2) & (r.born == 1) & r.escaping & (r.D[:, 2] < 0)].sum() / 401
        assert 100 * got == pytest.approx(share, abs=0.15), off


def test_turned_rays_are_a_turned_block():
    """Many positions of the disc in one trace: the rays turned against the block turned the other way (Pose)."""
    f = np.radians([17.0, -40.0, 66.0])
    D0, P0 = np.array([0.0, 0.0, 1.0]), np.array([0.7, 1.0, -50.0])
    rot = lambda a: np.array([[math.cos(a), 0, math.sin(a)], [0, 1.0, 0], [-math.sin(a), 0, math.cos(a)]])
    all_in_one = R.trace_scene(R.Scene(R.half_cylinder(R.Pose(), 25.0, 10.0, G149)), LASER,
                               np.stack([rot(a) @ P0 for a in f]), np.stack([rot(a) @ D0 for a in f]))
    for i, a in enumerate(f):
        pose = R.Pose((0.0, 0.0, 0.0), tuple(rot(-a) @ np.array([0, 0, 1.0])), (0.0, 1.0, 0.0))
        one = R.trace_scene(R.Scene(R.half_cylinder(pose, 25.0, 10.0, G149)), LASER, P0[None], D0[None])
        k = np.flatnonzero(all_in_one.origin == i)
        assert np.array_equal(one.surface, all_in_one.surface[k])
        assert one.power0 == pytest.approx(all_in_one.power0[k], abs=1e-13)
        assert np.max(np.abs(one.D @ rot(a).T - all_in_one.D[k])) < 1e-13


def test_the_block_s_top_and_bottom_absorb():
    sc = R.Scene(R.half_cylinder(R.Pose(), 25.0, 10.0, G149))
    assert [s.name for s in sc.surfaces] == ["block:flat", "block:round", "block:top", "block:bottom"]
    d = _norm(np.array([[0.0, 1.0, 1.0], [0.0, -1.0, 1.0]]))
    r = R.trace_scene(sc, LASER, np.zeros((2, 3)) - 10 * d, d)
    assert r.ledger["stopped"] == pytest.approx(2 * (1 - r.power0[r.gen == 1][r.D[r.gen == 1, 2] < 0].mean()), rel=1e-12)
    assert np.flatnonzero(np.asarray(r.ledger["stopped_by_surface"]) > 0).tolist() == [2, 3]
    a = np.radians([20.0])  # in the disc's plane no light is lost to them
    D = np.stack([np.sin(a), 0 * a, np.cos(a)], 1)
    assert R.trace_scene(sc, LASER, -60 * D, D).ledger["stopped"] == 0.0


def test_the_block_s_top_and_bottom_lie_at_half_its_height():
    """Where rays inside a posed block, and a water cell, end on the absorbing faces: y = +-height / 2 in the block's
    own frame; a ray a hair below the edge of the round face still goes out."""
    pose = R.Pose((3.0, -2.0, 5.0), (0.3, 0.2, 1.0), (0.0, 1.0, 0.1))
    m, h = pose.matrix, 10.0
    for faces in (R.half_cylinder(pose, 25.0, h, G149), R.half_cylinder_cell(pose, 25.0, h, 2.0, WATER, G149)):
        d = _norm(np.array([[0.2, 0.9, 1.0], [-0.3, -0.8, 1.0], [0.0, 2.0, 1.0]]))
        P = np.array([[1.0, 0.5, 0.0], [-2.0, 0.0, 0.0], [0.0, 4.0, 0.0]]) - 7.0 * d
        r = R.trace_scene(R.Scene(faces), LASER, pose.origin + P @ m.T, d @ m.T)
        k = np.flatnonzero(np.array([faces[i].name.endswith((":top", ":bottom")) for i in r.surface]) & (r.surface >= 0)
                           & (r.n_fresnel == 0))
        at = (r.P1[k] - pose.origin) @ m
        assert sorted(r.origin[k]) == [0, 1, 2]
        assert np.max(np.abs(at[:, 1] - 0.5 * h * np.sign(d[r.origin[k], 1]))) < 1e-12
        flat = np.array([[0.0, y, -9.0] for y in (0.4999 * h, -0.4999 * h, 0.5001 * h)])
        r = R.trace_scene(R.Scene(faces), LASER, pose.origin + flat @ m.T, np.tile(m[:, 2], (3, 1)))
        out = r.escaping & (r.n_fresnel == 0) & (r.gen >= 2)
        assert r.origin[out].tolist() == [0, 1] and r.ledger["stopped"] == 0.0


def test_water_cell():
    """LD's cell, 60 mm across with 2 mm walls: the angle in the water by the scale within 0.004 degrees of Snell's for
    water alone (the design), no gap or overlap of its walls, the refracted shares."""
    sc = R.Scene(R.half_cylinder_cell(R.Pose(), 30.0, 20.0, 2.0, WATER, ACRYLIC))
    assert [s.name for s in sc.surfaces][:4] == ["cell:flat outside", "cell:flat inside", "cell:round inside",
                                                 "cell:round outside"]
    al = np.radians(np.arange(-80.0, 81.0, 10.0))
    D = np.stack([np.sin(al), 0 * al, np.cos(al)], 1)
    r = R.trace_scene(sc, LASER, -30.0 * D, D)
    way = (r.gen == 4) & (r.born == 1) & r.escaping & (r.n_fresnel == 0)
    X, V = r.P0[way], r.D[way]
    t = -(X @ V.T).diagonal() + np.sqrt((X @ V.T).diagonal() ** 2 - np.sum(X * X, 1) + 125.0 ** 2)
    at = X + t[:, None] * V  # the light on a scale of 125 mm about the centre
    read = np.degrees(np.arctan2(at[:, 0], at[:, 2]))
    snell = np.degrees(np.arcsin(np.sin(al) / 1.332))[r.origin[way]]
    assert way.sum() == 17 and np.max(np.abs(read - snell)) < 0.0045
    rng = np.random.default_rng(3)  # rays from everywhere, in the plane and out of it
    P = np.column_stack([rng.uniform(-50, 50, 600), rng.uniform(-5, 5, 600), rng.uniform(-60, -40, 600)])
    Q = np.column_stack([rng.uniform(-29, 29, 600), rng.uniform(-8, 8, 600), np.zeros(600)])
    r = R.trace_scene(sc, LASER, P, _norm(Q - P))
    assert r.ledger["mismatch"] == 0.0 and abs(r.ledger["balance"]) < 1e-9 * 600


def test_circular_segment():
    s = R.CircularSegment(2.0, 0.5)
    u, v = np.array([0.4, 0.6, 1.9, 1.9, -1.0]), np.array([0.0, 0.0, 0.0, 1.0, 0.0])
    assert s.contains(u, v).tolist() == [False, True, True, False, False]
    (cu, cv), rad = s.bounds()
    assert (cu, cv) == (0.5, 0.0) and rad == pytest.approx(math.sqrt(3.75))  # the smallest circle around it
    assert R.CircularSegment(2.0).bounds() == ((0.0, 0.0), 2.0) and s.rmax == 2.0


# --- the torus -------------------------------------------------------------------------------------------------------
def _distance(X, major, radius):
    return np.hypot(np.hypot(X[..., 0], X[..., 1]) - major, X[..., 2]) - radius


@pytest.mark.parametrize("major, radius", [(25.0, 0.49), (3.0, 0.5), (90.0, 10.0), (1.5, 1.0)])
def test_every_crossing_against_the_companion_matrix(major, radius):
    """All four roots of rays from everywhere: as many as the eigenvalues have, every point on the wall."""
    rng = np.random.default_rng(4)
    n = 1500
    f, g, s = rng.uniform(0, 2 * np.pi, n), rng.uniform(0, 2 * np.pi, n), radius * np.sqrt(rng.random(n)) * 1.5
    q = np.stack([(major + s * np.cos(g)) * np.cos(f), (major + s * np.cos(g)) * np.sin(f), s * np.sin(g)], 1)
    d = _norm(rng.normal(size=(n, 3)))
    q[: n // 3] -= 5 * major * d[: n // 3]  # a third from afar
    t = R._torus_distances(R.Torus(major, radius), q, d, np.zeros(n, bool))
    k = np.isfinite(t)
    X = q[None] + np.where(k, t, 0.0)[..., None] * d[None]
    assert np.max(np.abs(_distance(X, major, radius)[k])) < 1e-11 * max(1.0, major)
    w = np.hypot(q[:, 0], q[:, 1]) - major
    c = R.torus_quartic(major, radius, w, q[:, 2], q[:, 0] * d[:, 0] + q[:, 1] * d[:, 1], d[:, 2])
    for i in range(n):
        z = np.roots([1.0, c[3, i], c[2, i], c[1, i], c[0, i]])
        # a grazing pair, real within the eigenvalues' own error or not, is left out
        if np.min(np.abs(z[:, None] - z[None]) + 1e9 * np.eye(4)) < 1e-4 * major:
            continue
        ref = np.sort(z.real[(np.abs(z.imag) < 1e-6 * major) & (z.real > 1e-9)])
        assert len(ref) == k[:, i].sum(), i
        assert np.max(np.abs(np.sort(t[k[:, i], i]) - ref), initial=0.0) < 1e-6 * major


def test_the_wall_from_inside_against_bisection_and_circles():
    major, a = 25.0, 0.49
    rng = np.random.default_rng(5)
    n = 300
    f, g, s = rng.uniform(0, 2 * np.pi, n), rng.uniform(0, 2 * np.pi, n), 0.98 * a * np.sqrt(rng.random(n))
    q = np.stack([(major + s * np.cos(g)) * np.cos(f), (major + s * np.cos(g)) * np.sin(f), s * np.sin(g)], 1)
    d = _norm(rng.normal(size=(n, 3)))
    srf = _tube(R.Torus(major, a))
    t = R._hit_distance(srf, q, d, np.zeros(n, bool))
    for i in range(n):
        h = np.arange(0.0, 20.0, 2e-3)
        v = _distance(q[i] + h[:, None] * d[i], major, a) > 0
        lo, hi = h[np.argmax(v) - 1], h[np.argmax(v)]
        for _ in range(60):
            m = 0.5 * (lo + hi)
            lo, hi = (lo, m) if _distance(q[i] + m * d[i], major, a) > 0 else (m, hi)
        assert t[i] == pytest.approx(lo, abs=1e-11), i
    # rays in the torus's plane: the nearer of the circles R + a and R - a
    f, x = rng.uniform(0, 2 * np.pi, n), rng.uniform(-0.45, 0.45, n)
    q, p = np.stack([major + x, 0 * x, 0 * x], 1), np.stack([np.cos(f), np.sin(f), 0 * f], 1)
    b, c = q[:, 0] * p[:, 0], q[:, 0] ** 2
    outer = -b + np.sqrt(b * b - c + (major + a) ** 2)
    with np.errstate(invalid="ignore"):
        inner = -b - np.sqrt(b * b - c + (major - a) ** 2)
    ref = np.where(inner > 0, np.fmin(inner, outer), outer)
    assert np.max(np.abs(R._hit_distance(srf, q, p, np.zeros(n, bool)) - ref)) < 1e-11


def test_the_normal_is_the_wall_s_gradient():
    rng = np.random.default_rng(6)
    major, a, n = 4.0, 1.3, 400
    f, g = rng.uniform(0, 2 * np.pi, n), rng.uniform(0, 2 * np.pi, n)
    X = np.stack([(major + a * np.cos(g)) * np.cos(f), (major + a * np.cos(g)) * np.sin(f), a * np.sin(g)], 1)
    h = 1e-6
    grad = np.stack([(_distance(X + h * e, major, a) - _distance(X - h * e, major, a)) / (2 * h) for e in np.eye(3)], 1)
    d = _norm(rng.normal(size=(n, 3)))
    pose = R.Pose((1.0, 2.0, 3.0), (1.0, -2.0, 0.5), (0.0, 0.0, 1.0))
    N, plus = R._oriented_normal(_tube(R.Torus(major, a), pose=pose), pose.origin + pose.vectors_to_global(X),
                                 pose.vectors_to_global(d))
    s = np.sum(grad * d, 1)
    assert np.array_equal(plus, s > 0)  # outwards through the wall: to the plus side
    assert np.max(np.abs(N - pose.vectors_to_global(grad * np.where(s < 0, -1.0, 1.0)[:, None]))) < 1e-8


def test_angular_momentum_over_a_whole_turn():
    """rho d_phi through 360 degrees of total reflections, in the plane and out of it; in the plane z stays 0."""
    major, a = 25.0, 0.49
    sc = R.Scene([_tube(R.Torus(major, a))], G149)  # glass to air: total for these rays
    x = np.linspace(-0.45, 0.45, 7)
    P = np.stack([major + x, 0 * x, np.r_[0, 0, 0, 0, 0.1, -0.1, 0.12]], 1)
    D = _norm(np.stack([0.3 * np.sin(5 * x), np.ones(7), np.r_[0, 0, 0, 0, 0.1, 0.2, -0.15]], 1))
    r = R.trace_scene(sc, LASER, P, D, medium=G149, max_events=200, split=False)
    J = r.P0[:, 0] * r.D[:, 1] - r.P0[:, 1] * r.D[:, 0]
    assert len(J) > 1000 and np.max(np.abs(J - J[r.origin])) < 1e-11
    assert np.max(np.abs(r.P0[r.origin < 4, 2])) == 0.0
    turned = np.unwrap(np.arctan2(r.P0[r.origin == 0, 1], r.P0[r.origin == 0, 0]))
    assert turned[-1] > 2 * math.pi and np.all(np.diff(turned) > 0)


def test_refraction_through_a_torus_from_outside():
    """Snell's law at every wall of a glass ring met from afar, and the ledger with Fresnel's split."""
    rng = np.random.default_rng(7)
    P = np.column_stack([rng.uniform(-30, 30, 2000), rng.uniform(-30, 30, 2000), np.full(2000, -80.0)])
    D = _norm(np.column_stack([rng.normal(0, 0.3, 2000), rng.normal(0, 0.3, 2000), np.ones(2000)]))
    major, a = 18.0, 7.0
    r = R.trace_scene(R.Scene([_tube(R.Torus(major, a))]), LASER, P, D)
    assert r.ledger["mismatch"] == 0.0 and abs(r.ledger["balance"]) < 1e-9 * 2000
    k = np.flatnonzero((r.born == 1) & (r.gen > 0))
    X, n = r.P0[k], np.array([m.n(LASER) for m in r.media])
    f = np.arctan2(X[:, 1], X[:, 0])
    N = _norm(X - major * np.stack([np.cos(f), np.sin(f), 0 * f], 1))
    before = n[r.medium[r.parent[k]]][:, None] * np.cross(N, r.D[r.parent[k]])
    after = n[r.medium[k]][:, None] * np.cross(N, r.D[k])
    assert len(k) > 2500 and np.max(np.abs(_distance(X, major, a))) < 1e-11 and np.max(np.abs(before - after)) < 1e-12


def test_torus_sector_and_a_straight_limit():
    """A ray through the open part of a bend meets nothing; a tube of a large radius is a cylinder."""
    bend = _tube(R.Torus(25.0, 0.5, (0.0, 90.0)))
    P = np.array([[25.0, 5.0, -10.0], [-25.0, 5.0, -10.0]])
    r = R.trace_scene(R.Scene([bend]), LASER, P, np.array([[0, 0, 1.0], [0, 0, 1.0]]), split=False)
    assert (r.origin == 0).sum() > 1 and (r.origin == 1).sum() == 1
    major, a = 1e6, 0.49
    rng = np.random.default_rng(8)
    f, s = rng.uniform(0, 2 * np.pi, 200), 0.95 * a * np.sqrt(rng.random(200))
    x, z = s * np.cos(f), s * np.sin(f)
    d = _norm(np.column_stack([rng.normal(0, 0.2, 200), np.ones(200), rng.normal(0, 0.2, 200)]))
    t = R._hit_distance(_tube(R.Torus(major, a)), np.stack([major + x, 0 * x, z], 1), d, np.zeros(200, bool))
    cyl = _tube(R.Cylinder(a, 1e3), pose=R.Pose((0.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)))
    ref = R._hit_distance(cyl, np.stack([x, 0 * x, z], 1), d, np.zeros(200, bool))
    slope = ((x + ref * d[:, 0]) * d[:, 0] + (z + ref * d[:, 2]) * d[:, 2]) / a
    move = ref ** 2 / (2 * major) / slope  # the bend moves the wall by L^2 / (2 R), the crossing by that over the slope
    k = move < 1e-3 * ref
    assert k.sum() > 150 and np.all(np.abs(t - ref)[k] < 1.1 * move[k] + 1e-9)
    assert np.max(np.abs(t - ref)[k]) > 1e-7  # and it does move it


# --- refusals --------------------------------------------------------------------------------------------------------
def test_refusals():
    for bad in ((3.0, 3.0), (2.0, 5.0)):
        with pytest.raises(ValueError) as e:
            R.Torus(*bad)
        assert code_of(e.value) == "rays.torus_radius"
    for act in (lambda: R.Torus(5.0, 0.0), lambda: R.Torus(math.inf, 1.0), lambda: R.Cylinder(1.0, 1.0, (10.0, 10.0)),
                lambda: R.Cylinder(1.0, 1.0, (0.0, 361.0)), lambda: R.Torus(5.0, 1.0, (0.0, math.nan)),
                lambda: R.CircularSegment(1.0, 1.0), lambda: R.half_cylinder(R.Pose(), 0.0, 1.0, G149),
                lambda: R.half_cylinder_cell(R.Pose(), 10.0, 5.0, 5.0, WATER, G149),
                lambda: R.PosedSurface(R.Torus(5.0, 1.0), R.Pose(), R.Circle(1.0), "refract", G149, R.AIR)):
        with pytest.raises(ValueError):
            act()


# --- the S-shaped bar ------------------------------------------------------------------------------------------------
def _s_bar(side, Rc=90.0, psi=60.0, half=10.0, length=220.0):
    """The design's bar of 20 x 20 mm: a straight end, an arc up, an arc back, a straight end; its axis from (0, 0)."""
    rad = math.radians
    L1 = 0.5 * (length - 2 * Rc * math.sin(rad(psi)))
    out = []

    def walls(x0, z0, x1):
        for s in (-1.0, 1.0):
            z = z0 + s * half
            out.append(R.flat_face([(x0, -half, z), (x1, -half, z), (x1, half, z), (x0, half, z)], (0, 0, -s),
                                   inside=ACRYLIC, outside=side, name="flat"))

    def arc(C, f0, f1, nm):
        pose = R.Pose(tuple(C), (0.0, 1.0, 0.0), (1.0, 0.0, 0.0))
        # the pose's local x, y: the sector is given by the angle from the global z towards x
        ex, ey = pose.vectors_to_global(np.eye(3)[:2])
        ang = lambda f: math.degrees(math.atan2(ey @ (v := np.array([math.sin(rad(f)), 0, math.cos(rad(f))])), ex @ v))
        m, h = ang(0.5 * (f0 + f1)), 0.5 * (f1 - f0)
        out.append(R.PosedSurface(R.Cylinder(Rc + half, half, (m - h, m + h)), pose, None, "refract", ACRYLIC, side,
                                  name=nm + ":outer"))
        out.append(R.PosedSurface(R.Cylinder(Rc - half, half, (m - h, m + h)), pose, None, "refract", side, ACRYLIC,
                                  name=nm + ":inner"))

    C1 = np.array([L1, 0.0, Rc])
    C2 = C1 + 2 * Rc * np.array([math.sin(rad(180 - psi)), 0.0, math.cos(rad(180 - psi))])
    walls(0.0, 0.0, L1)
    arc(C1, 180.0 - psi, 180.0, "arc1")
    arc(C2, 360.0 - psi, 360.0, "arc2")
    walls(length - L1, C2[2] + Rc, length)
    for x, z, nx, nm in ((0.0, 0.0, 1.0, "in"), (length, C2[2] + Rc, -1.0, "out")):
        out.append(R.flat_face([(x, -half, z - half), (x, half, z - half), (x, half, z + half), (x, -half, z + half)],
                               (nx, 0, 0), inside=ACRYLIC, outside=R.AIR, name=nm))
    return R.Scene(out), C1


@pytest.mark.parametrize("side, theta, percent", [(R.AIR, 0.0, 92.4), (R.AIR, 45.0, 73.2), (WATER, 0.0, 8.5)])
def test_the_s_shaped_bar(side, theta, percent):
    """The design's shares out of the far end of the bar with arcs of 90 mm, the whole end lit with 401 rays."""
    sc, _ = _s_bar(side)
    a = math.radians(theta)
    d = np.array([math.cos(a), 0.0, math.sin(a)])
    z = ((np.arange(401) + 0.5) / 401 - 0.5) * 20.0
    r = R.trace_scene(sc, LASER, np.stack([0 * z, 0 * z, z], 1) - 5 * d, np.repeat(d[None], 401, 0), floor=1e-5,
                      max_events=200)
    end = r.escaping & (r.surface[np.maximum(r.parent, 0)] == len(sc.surfaces) - 1) & (r.born == 1) & (r.D[:, 0] > 0)
    # the water of the design is the measured one (1.3316 at 635 nm), 0.0004 below the constant here: 0.4 points of
    # slack
    assert 100 * r.power0[end].sum() / 401 == pytest.approx(percent, abs=0.4)
    assert abs(r.ledger["balance"]) < 1e-9 * 401 and r.ledger["mismatch"] == 0.0


def test_the_arc_lets_out_the_rays_below_the_kept_momentum():
    """A ray that meets an arc's outer wall is let out just where rho d_phi < (R + a) n2 / n1 (the bend's limit)."""
    sc, C1 = _s_bar(R.AIR, Rc=60.0)
    rng = np.random.default_rng(9)
    z, th = rng.uniform(-10, 10, 1500), np.radians(rng.uniform(-50, 50, 1500))
    P = np.stack([np.full(1500, C1[0] + 1e-6), 0 * z, z], 1)
    D = np.stack([np.cos(th), 0 * z, np.sin(th)], 1)
    r = R.trace_scene(sc, LASER, P, D, medium=ACRYLIC, floor=1e-6, max_events=60, split=False)
    outer = [i for i, s in enumerate(sc.surfaces) if s.name == "arc1:outer"][0]
    J = np.abs((P[:, 0] - C1[0]) * D[:, 2] - (P[:, 2] - C1[2]) * D[:, 0])
    out = np.isin(np.arange(1500), r.origin[(r.gen == 1) & (r.born == 1)])
    k = r.surface[r.gen == 0][np.argsort(r.origin[r.gen == 0])] == outer
    assert k.sum() > 700
    assert np.array_equal(out[k], J[k] < 70.0 / ACRYLIC.n(LASER))
