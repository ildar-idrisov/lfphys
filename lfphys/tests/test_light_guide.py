# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""``core.optics.light_guide`` (AB3, step E-OPT; design ``sources/explore_AB3_2026-12-25_design.md`` §S35.4, §S35.6).

Second methods: the non-sequential trace of ``core.optics.rays`` on the same fibre as a scene of cylinders and nested
tori (guided rays one by one; the light that Fresnel's equations split, by its sum), the closed form of a straight part
against the walk from wall to wall, random rays against the closed forms, the limit of a large radius, the mirror image,
and the design's numbers (its prototype ``explore_AB3_2026-12-25/s35_guide.py``, another program). The Monte Carlo runs
have fixed seeds; their tolerances are four or more standard errors. Added by the response to the review of 2026-12-26
(O1–O5, O8): the streams of random numbers, rays along a wall, light that goes on into another fibre, and what a second
set of mutants left alive (surroundings other than air, the cladding's absorption, `outside`, places and signs)."""

import dataclasses
import math

import numpy as np
import pytest

from lfphys.codes import code_of
from lfphys.core import data
from lfphys.core.optics import interfaces as IF
from lfphys.core.optics import light_guide as LG
from lfphys.core.optics import rays as R
from lfphys.core.optics.light_guide import ABSORBER, Bend, Guide, Straight, trace_guide

A, B = 0.49, 0.5
N1, N2 = 1.49, math.sqrt(1.49 ** 2 - 0.25)
CORE, CLAD = R.Constant(N1, name="core"), R.Constant(N2, name="cladding")
WATER = R.Constant(1.332, name="water")


def _guide(*sections, core=CORE, clad=CLAD):
    return Guide(A, B, core, clad, sections)


def _within(n, seed, top_deg, sections=(Straight(1.0),)):
    """n random rays in the core up to ``top_deg`` to the axis inside it."""
    L = LG.launch(_guide(*sections), 650.0, n, na=N1 * math.sin(math.radians(top_deg)), seed=seed)
    return L["P"], L["D"]


# --- closed forms ----------------------------------------------------------------------------------------------------
def test_acceptance_of_the_fibre_and_of_a_bare_rod():
    a = LG.acceptance(N1, N2)
    assert a["na"] == pytest.approx(0.5, abs=1e-14)
    assert (a["angle"], a["inside"], a["critical"]) == pytest.approx((30.0, 19.6072, 70.3928), abs=1e-4)
    assert a["inside"] + a["critical"] == pytest.approx(90.0, abs=1e-12)
    assert N1 * math.sin(math.radians(a["inside"])) == pytest.approx(0.5, abs=1e-14)  # Snell at the end
    rod = LG.acceptance(1.4907, 1.0)
    assert rod["angle"] == 90.0 and rod["na"] == pytest.approx(1.1055, abs=1e-4)  # every ray entering the end is kept
    assert LG.acceptance(1.4907, 1.332)["angle"] == pytest.approx(42.0, abs=0.1)
    assert LG.acceptance(N1, N2, 1.332)["angle"] == pytest.approx(math.degrees(math.asin(0.5 / 1.332)), abs=1e-12)


@pytest.mark.parametrize("spot", [1.0, 0.7, 0.2])
def test_accepted_fraction_against_random_rays(spot):
    """The closed form against 2e5 random rays per angle and the invariant cos i of each (``core_guided``)."""
    g = _guide(Straight(1.0))
    for i, th in enumerate((10.0, 29.9, 30.5, 31.0, 33.0, 36.0, 40.0, 60.0, 85.0)):
        L = LG.launch(g, 650.0, 200_000, angle=th, spot=spot, seed=i)
        share = LG.core_guided(L["P"], L["D"], A, N1, N2).mean()
        assert LG.accepted_fraction(th, 0.5, spot) == pytest.approx(share, abs=0.0055), th


def test_accepted_fraction_values_and_limits():
    v = LG.accepted_fraction([0.0, 30.0, 31.0, 33.0, 40.0, 60.0], 0.5)
    assert 100 * v == pytest.approx([100.0, 100.0, 69.75, 50.87, 25.62, 9.17], abs=0.006)  # the design's (L3)
    assert LG.accepted_fraction(33.13, 0.5) == pytest.approx(0.5, abs=2e-3)
    assert LG.accepted_fraction(30.5, 0.5, 0.1) == 0.0 and LG.accepted_fraction(30.0, 0.5, 0.1) == 1.0
    assert LG.accepted_fraction(89.0, 1.2) == 1.0  # NA above 1: everything that enters
    assert np.all(np.diff(LG.accepted_fraction(np.linspace(30.0, 90.0, 50), 0.5)) < 0)


def test_bend_limit_values():
    n = 1.4907
    assert LG.bend_limit(n, 1.0, 10.0) == pytest.approx(10.0 * (n + 1) / (n - 1), rel=1e-12)
    assert LG.bend_limit(n, 1.0, 10.0) == pytest.approx(50.8, abs=0.05)
    assert LG.bend_limit(n, 1.3315, 10.0) == pytest.approx(177.0, abs=1.0)
    for out, r_min in ((0.0, 16.41), (5.0, 16.90), (10.0, 18.53), (20.0, 30.00)):  # the design's (M)
        inside = math.degrees(math.asin(math.sin(math.radians(out)) / N1))
        assert LG.bend_limit(N1, N2, A, inside) == pytest.approx(r_min, abs=0.006), out
    assert LG.bend_limit(N1, N2, A, 25.0) == math.inf  # a straight guide lets it out already


@pytest.mark.parametrize("theta", [0.0, 8.0])
def test_bend_limit_keeps_every_ray_above_it_and_not_below(theta):
    """Above the limit no ray of the cone, skew ones included, ever leaves the core; 1 % below it the ray from the inner
    wall in the bend's plane goes through the outer wall."""
    lim = LG.bend_limit(N1, N2, A, theta)
    P, D = _within(3000, 1, max(theta, 1e-6))
    r = trace_guide(_guide(Bend(1.0001 * lim, 720.0, ABSORBER)), 650.0, P, D).end
    assert r.core.all() and np.all(r.power == 1.0) and r.path_cladding.max() == 0.0
    t = math.radians(theta)
    P, D = np.array([[-A * (1 - 1e-9), 0.0, 0.0]]), np.array([[math.sin(t), math.cos(t), 0.0]])
    below = trace_guide(_guide(Bend(0.99 * lim, 720.0, ABSORBER)), 650.0, np.repeat(P, 300, 0), np.repeat(D, 300, 0)).end
    assert below.absorbed.mean() > 0.5


# --- a straight part -------------------------------------------------------------------------------------------------
def _r_mean(n1, n2, cos_i):
    """Fresnel's reflectance for unpolarised light by ``core.optics.interfaces`` (1 beyond the critical angle)."""
    s = math.sqrt(1.0 - cos_i * cos_i)
    if n1 * s >= n2:
        return 1.0
    return 0.5 * sum(IF.fresnel(n1, n2, math.asin(s), pol)[2] for pol in ("s", "p"))


def test_straight_closed_form_against_the_walk_from_wall_to_wall():
    """Guided rays: place, direction, path and number of reflections after 400 mm (up to 150 reflections)."""
    P, D = _within(400, 2, 19.6)
    g = _guide(Straight(400.0, ABSORBER))
    a, b = trace_guide(g, 650.0, P, D).end, trace_guide(g, 650.0, P, D, polylines=400).end
    assert np.array_equal(a.hits, b.hits) and a.hits.max() > 100
    for f in ("x", "z", "dx", "dy", "dz"):
        assert np.max(np.abs(getattr(a, f) - getattr(b, f))) < 1e-10, f
    assert np.max(np.abs(a.path_core - b.path_core)) < 1e-9 and np.all(a.power == 1) and np.all(b.power == 1)


def test_straight_closed_form_against_the_scene():
    """The same guided rays through ``rays.trace_scene``'s cylinders."""
    P, D = _within(200, 3, 19.6)
    r = trace_guide(_guide(Straight(30.0, ABSORBER)), 650.0, P, D).end
    X, V = _scene_exit(_fibre_scene(None, 0.0, 30.0, 0.0), P, D)
    assert np.max(np.abs(X - r.P)) < 1e-11 and np.max(np.abs(V - r.D)) < 1e-11


def test_unguided_light_in_a_jacketed_straight_part():
    """R^N and the jacket's share against the walk with Fresnel's chances, and against the scene's split."""
    P, D = _within(4000, 4, 35.0)
    k = ~LG.core_guided(P, D, A, N1, N2)
    P, D = P[k][:1500], D[k][:1500]
    for al in (0.0, 3e-6):  # kappa: with an absorption of 0.06 per mm too
        g = _guide(Straight(12.0, ABSORBER), core=R.Constant(N1, al))
        a, b = trace_guide(g, 650.0, P, D).end, trace_guide(g, 650.0, P, D, polylines=1500, seed=5).end
        assert np.max(np.abs(a.power + a.absorbed + a.bulk - 1.0)) < 1e-12 and a.bulk.min() > -1e-12
        for f in ("power", "absorbed", "bulk"):
            x, y = getattr(a, f), getattr(b, f)
            assert x.mean() == pytest.approx(y.mean(), abs=4 * y.std() / math.sqrt(1500) + 1e-12), (al, f)
    sc = _fibre_scene(None, 0.0, 12.0, 0.0, outside="stop")
    s = R.trace_scene(sc[0], 650.0, P, D, medium=CORE, floor=1e-9, max_events=300)
    ends = np.flatnonzero(s.escaping)
    ends = ends[np.hypot(*_in_the_end(s, ends, *sc[1:])[0][:, ::2].T) < A]
    # the scene carries both fields from wall to wall, the guide the mean of s and p: the difference is stated below 1 %
    a = trace_guide(_guide(Straight(12.0, ABSORBER)), 650.0, P, D).end
    assert s.power0[ends].sum() / 1500 == pytest.approx(a.power.mean(), rel=0.03)


def test_the_jacket_s_share_ray_by_ray_against_the_walk_from_circle_to_circle():
    """An unguided ray in a jacketed absorbing core, its walls found here by the circle in the cross-section: at every
    wall the jacket takes 1 - R of what the bulk left on the way there."""
    P, D = _within(400, 25, 35.0)
    k = ~LG.core_guided(P, D, A, N1, N2)
    P, D = P[k][:60], D[k][:60]
    al, L, kappa = 0.05, 9.0, 0.05 * 650e-6 / (4 * math.pi)
    r = trace_guide(_guide(Straight(L, ABSORBER), core=R.Constant(N1, kappa)), 650.0, P, D).end
    for i, (p, d) in enumerate(zip(P, D)):
        x, v, y, left, taken = p[[0, 2]], d[[0, 2]], 0.0, 1.0, 0.0
        while True:
            b = x @ v
            t = (-b + math.sqrt(b * b - v @ v * (x @ x - A * A))) / (v @ v)
            if y + t * d[1] >= L:
                left *= math.exp(-al * (L - y) / d[1])
                break
            x, y, left = x + t * v, y + t * d[1], left * math.exp(-al * t)
            n = x / np.linalg.norm(x)
            share = _r_mean(N1, N2, abs(v @ n))
            taken, left, v = taken + left * (1 - share), left * share, v - 2 * (v @ n) * n
        assert (r.power[i], r.absorbed[i]) == pytest.approx((left, taken), abs=1e-10), i
    assert r.absorbed.max() > 0.5 and r.bulk.max() > 0.1


def test_the_cladding_s_own_absorption():
    """A clear core in a cladding that absorbs: a ray in the cladding loses along its path there only; one that stays in
    the core loses nothing."""
    kappa = 0.03 * 650e-6 / (4 * math.pi)
    g = _guide(Straight(20.0), clad=R.Constant(N2, kappa))
    r = trace_guide(g, 650.0, np.array([[0.495, 0.0, 0.0], [0.2, 0.0, 0.0]]), np.tile([0.0, 1.0, 0.0], (2, 1)),
                    core=[False, True]).end
    assert r.power == pytest.approx([math.exp(-0.03 * 20.0), 1.0], rel=1e-12)
    assert r.bulk == pytest.approx(1.0 - r.power, abs=1e-14)
    L = LG.launch(g, 650.0, 2000, na=1.0, seed=26)
    b = trace_guide(_guide(Bend(6.0, 90.0), clad=R.Constant(N2, kappa)), 650.0, L["P"], L["D"], seed=27).end
    k = b.power > 0
    assert b.power[k] == pytest.approx(np.exp(-0.03 * b.path_cladding[k]), rel=1e-10) and b.path_cladding[k].max() > 5.0


def test_bulk_loss_and_time():
    """The maker's limit, 200 dB/km: 95.5 / 63.1 / 10.0 % after 1 / 10 / 50 m; the slowest guided ray's delay."""
    g = LG.fibre_ck40([Straight(1000.0, ABSORBER)])
    t = math.acos(N2 / N1) - 1e-9  # the slowest guided ray through the axis
    P, D = np.zeros((2, 3)), np.array([[0.0, 1.0, 0.0], [math.sin(t), math.cos(t), 0.0]])
    r = trace_guide(g, 650.0, P, D, at=[(0, 500.0)])
    assert r.end.power[0] == pytest.approx(10 ** -0.02, rel=1e-9)
    assert r.end.power[1] == pytest.approx(10 ** (-0.02 * N1 / N2), rel=1e-8)
    assert r.stations[0].power[0] == pytest.approx(10 ** -0.01, rel=1e-9)
    ns = r.end.group_path / 299.792458
    assert ns[0] == pytest.approx(5.0380, abs=1e-3) and ns[1] - ns[0] == pytest.approx(0.3102, abs=2e-4)
    assert abs(r.end.hits[1] - 363.5) <= 1
    for L, share in ((1.0, 95.50), (10.0, 63.10), (50.0, 10.00)):
        t = LG.straight_transmission(g, 650.0, 1e3 * L, 0.0)
        assert 100 * t["bulk"] == pytest.approx(share, abs=0.005)
    assert 100 * (1 - t["ends"]) == pytest.approx(7.6, abs=0.05)


# --- a bend ----------------------------------------------------------------------------------------------------------
def _fibre_scene(major, angle, lead, tail, outside=R.AIR, sense=1):
    """The fibre as a scene, (scene, end, direction there): its axis along +y from (0, 0, 0) for ``lead`` mm, a bend
    of ``angle`` degrees with its centre at (-major, lead, 0) (``sense`` 1; -1: the mirror image), a straight tail;
    the ends open (the media go on), the outer wall a boundary to ``outside`` or a stop."""
    outer = ("stop", None, None) if outside == "stop" else ("refract", CLAD, outside)
    p, u, out = np.zeros(3), np.array([0.0, 1.0, 0.0]), []

    def tube(L, nm):
        pose = R.Pose(tuple(p + 0.5 * L * u), tuple(u), (0.0, 0.0, 1.0))
        out.append(R.PosedSurface(R.Cylinder(A, L / 2), pose, None, "refract", CORE, CLAD, name=nm + ":core"))
        out.append(R.PosedSurface(R.Cylinder(B, L / 2), pose, None, *outer, name=nm + ":cladding"))
        return p + L * u

    if lead:
        p = tube(lead, "lead")
    if major is not None:
        f, c = math.radians(angle), p - np.array([sense * major, 0.0, 0.0])
        pose = R.Pose(tuple(c), (0.0, 0.0, float(sense)), (0.0, 1.0, 0.0))  # local x from the centre to the bend's start
        out.append(R.PosedSurface(R.Torus(major, A, (0.0, angle)), pose, None, "refract", CORE, CLAD, name="bend:core"))
        out.append(R.PosedSurface(R.Torus(major, B, (0.0, angle)), pose, None, *outer, name="bend:cladding"))
        p, u = c + major * np.array([sense * math.cos(f), math.sin(f), 0.0]), np.array([-sense * math.sin(f), math.cos(f), 0.0])
    if tail:
        p = tube(tail, "tail")
    return R.Scene(out, R.AIR), p, u


def _in_the_end(s, k, p, u):
    """(P, D) of the segments k in the frame of the guide's last cross-section (p, u)."""
    X, V = s.P0[k], s.D[k]
    X = X + (((p - X) @ u) / (V @ u))[:, None] * V - p
    ex = np.array([u[1], -u[0], 0.0])  # the frame's x: away from the centre of a bend of sense 1
    return tuple(np.stack([q @ ex, q @ u, q[:, 2]], axis=1) for q in (X, V))


def _scene_exit(scene, P, D):
    """Rays that total reflection keeps in the core, through the scene without Fresnel's split: (P, D) at its end."""
    s = R.trace_scene(scene[0], 650.0, P, D, medium=CORE, split=False, max_events=5000)
    leaf = np.flatnonzero(s.escaping)
    leaf = leaf[np.argsort(s.origin[leaf])]
    assert np.array_equal(s.origin[leaf], np.arange(len(P)))
    return _in_the_end(s, leaf, *scene[1:])


@pytest.mark.parametrize("sense", [1, -1])
@pytest.mark.parametrize("major, angle", [(25.0, 90.0), (6.0, 300.0)])
def test_guided_rays_in_a_bend_ray_by_ray_against_the_scene(major, angle, sense):
    """The rays that no wall lets out: the place and the direction at the end against ``trace_scene`` on the tori, up to
    a hundred reflections (chaotic growth of round-off included)."""
    P, D = _within(2500, 6, 12.0)
    g = _guide(Straight(2.0, ABSORBER), Bend(major, angle, ABSORBER, sense), Straight(3.0, ABSORBER))
    r = trace_guide(g, 650.0, P, D).end
    k = np.flatnonzero((r.path_cladding == 0) & (r.power == 1.0) & r.guided)
    # leave out the rays whose fate hung on Fresnel's chance: they reflect in the scene too only if total everywhere
    s = R.trace_scene(_fibre_scene(major, angle, 2.0, 3.0, outside="stop", sense=sense)[0], 650.0, P[k], D[k],
                      medium=CORE, max_events=5000, floor=1e-12)
    split = np.unique(s.origin[s.gen > 0][s.n_partial[s.gen > 0] > 0])
    k = np.delete(k, split)
    assert len(k) > 150
    X, V = _scene_exit(_fibre_scene(major, angle, 2.0, 3.0, outside="stop", sense=sense), P[k], D[k])
    off = np.maximum(np.max(np.abs(X - r.P[k]), 1), np.max(np.abs(V - r.D[k]), 1))
    assert np.median(off) < 1e-11 and np.quantile(off, 0.95) < 1e-9 and np.mean(off > 1e-6) < 0.01


@pytest.mark.parametrize("major, outside", [(6.0, R.AIR), (3.0, R.AIR), (3.0, WATER), (6.0, "stop")])
def test_split_light_in_a_bend_against_the_scene(major, outside):
    """Fresnel's reflections as chances against the scene's split of every ray into both of its parts: the light in the
    core and guided after a bend of 90 degrees with 2 mm of straight fibre on both sides."""
    n = 250
    outer = ABSORBER if outside == "stop" else outside
    g = _guide(Straight(2.0, outer), Bend(major, 90.0, outer), Straight(2.0, outer))
    L = LG.launch(g, 650.0, n, seed=7)
    sc = _fibre_scene(major, 90.0, 2.0, 2.0, outside=outside)
    s = R.trace_scene(sc[0], 650.0, L["P"], L["D"], medium=CORE, floor=1e-4, max_events=400)
    assert abs(s.ledger["balance"]) < 1e-9 * n
    leaf = np.flatnonzero(s.escaping & np.array([m is CORE for m in s.media])[s.medium])
    X, V = _in_the_end(s, leaf, *sc[1:])
    ok = LG.core_guided(X, V, A, N1, N2) & (V[:, 1] > 0)
    each = np.bincount(s.origin[leaf[ok]], s.power0[leaf[ok]], minlength=n)  # the same rays in both methods
    m = 40
    r = trace_guide(g, 650.0, np.repeat(L["P"], m, 0), np.repeat(L["D"], m, 0), seed=8).end
    mine = (r.power * r.guided).reshape(n, m)
    err = math.sqrt(np.sum(mine.var(1, ddof=1) / m)) / n
    assert err < 0.004
    # the scene carries the s and p fields through; the guide takes their mean at every wall: with 1000 rays, each 200
    # times, and a floor of 1e-6 that changed this share by at most 5e-4 (R 3, 6 mm in the air; R 3, 6, 13 mm in the
    # jacket; the errors were 2e-4 to 4e-4); the floor of 1e-4 here drops more light than that
    floor = s.ledger["floor"] / n
    assert floor < 0.005
    assert mine.mean() == pytest.approx(each.mean(), abs=4 * err + floor + 0.002)


@pytest.mark.parametrize("major", [3.0, 13.0])
def test_a_fibre_bare_everywhere_loses_nothing(major):
    """The design's «bare everywhere»: what a tight turn puts into the cladding goes on in it (the cladding against the
    air keeps far steeper light than the core against the cladding); a jacket behind the turn takes just that light."""
    L = LG.launch(_guide(Straight(1.0)), 650.0, 3000, seed=21)
    far = {}
    for outer in (R.AIR, ABSORBER):
        g = _guide(Straight(5.0), Bend(major, 360.0), Straight(50.0, outer))
        far[outer] = trace_guide(g, 650.0, L["P"], L["D"], seed=22).end.shares()
    bare, jacket = far[R.AIR], far[ABSORBER]
    assert bare["core"] + bare["cladding"] > 0.9995 and bare["escaped"] < 5e-4 and bare["cladding"] > 0.004
    assert jacket["absorbed"] > 0.05 and jacket["cladding"] < 1e-3


def test_a_straight_part_in_water_lets_out_what_air_keeps():
    """Light in the cladding beyond the critical angle of water, 71.6 degrees, but not of air, 45.4: 60 degrees at the
    outer wall is kept in air, in water its share after one meeting is Fresnel's."""
    t = math.radians(30.0)  # in a plane through the axis: 60 degrees of incidence
    P, D = np.tile([0.495, 0.0, 0.0], (20_000, 1)), np.tile([math.sin(t), math.cos(t), 0.0], (20_000, 1))
    length = 0.006 / math.tan(t)  # 0.005 mm to the outer wall, 0.001 mm back: not yet at the core again
    air, water = (trace_guide(_guide(Straight(length, m)), 650.0, P, D, core=np.zeros(len(P), bool),
                              seed=28).end.shares() for m in (R.AIR, WATER))
    share = _r_mean(N2, 1.332, math.sin(t))
    err = 5 * math.sqrt(share * (1 - share) / len(P))
    assert air["cladding"] == pytest.approx(1.0, abs=1e-12) and 0.005 < share < 0.02
    assert (water["cladding"], water["escaped"]) == pytest.approx((share, 1 - share), abs=err)


def test_a_bend_of_a_large_radius_is_the_straight_guide():
    P, D = _within(300, 9, 19.0)
    s = trace_guide(_guide(Straight(20.0, ABSORBER)), 650.0, P, D).end
    d = []
    for Rb in (1e5, 1e7):
        b = trace_guide(_guide(Bend(Rb, math.degrees(20.0 / Rb), ABSORBER)), 650.0, P, D).end
        d.append(np.max(np.abs(b.P - s.P)))
    assert d[1] < 1e-3 and d[1] < 0.03 * d[0]  # falls as 1 / R: no loss of digits at R / a = 2e7


def test_the_angular_momentum_is_kept():
    """rho d_phi in reflections, n rho d_phi through a wall."""
    P, D = _within(5000, 10, 19.0)
    Rb = 8.0
    J0 = (Rb + P[:, 0]) * D[:, 1] * N1
    r = trace_guide(_guide(Bend(Rb, 360.0, R.AIR)), 650.0, P, D, at=[(0, 45.0), (0, 200.0)], seed=1)
    for g in (*r.stations, r.end):
        k = g.power > 0
        n = np.where(g.core, N1, N2)
        assert np.max(np.abs(((Rb + g.x) * g.dy * n - J0)[k])) < 1e-11
        assert (~g.core[k]).sum() > 0
        assert np.max(np.abs(g.dx ** 2 + g.dy ** 2 + g.dz ** 2 - 1.0)) < 1e-12


def test_mirrored_bends():
    """A bend to the other side is the mirror image of a bend of the mirrored light, and an S is not a C."""
    P, D = _within(2000, 11, 19.6)
    M = np.array([-1.0, 1.0, 1.0])
    a = trace_guide(_guide(Bend(7.0, 120.0, R.AIR, 1), Straight(5.0, ABSORBER)), 650.0, P, D, seed=3).end
    b = trace_guide(_guide(Bend(7.0, 120.0, R.AIR, -1), Straight(5.0, ABSORBER)), 650.0, P * M, D * M, seed=3).end
    assert np.array_equal(a.x, -b.x) and np.array_equal(a.dx, -b.dx) and np.array_equal(a.power, b.power)
    c = trace_guide(_guide(Bend(7.5, 180.0, ABSORBER), Bend(7.5, 180.0, ABSORBER)), 650.0, P, D).end.shares()
    s = trace_guide(_guide(Bend(7.5, 180.0, ABSORBER), Bend(7.5, 180.0, ABSORBER, -1)), 650.0, P, D).end.shares()
    assert s["guided"] < 0.4 * c["guided"]


def _db(light, w=None):
    return -10.0 * math.log10(light.shares(w)["guided"])


@pytest.mark.parametrize("major, outer, even, wide, narrow", [  # the design's (N), one turn: dB for the three launches
    (3.0, ABSORBER, 8.48, 7.31, 6.72), (6.0, ABSORBER, 6.70, 5.33, 4.66), (13.0, ABSORBER, 2.43, 1.44, 0.98),
    (25.0, ABSORBER, 0.55, 0.16, 0.03), (6.0, R.AIR, 1.05, 0.78, 0.64), (13.0, R.AIR, 0.34, 0.15, 0.06)])
def test_the_design_s_losses_in_one_turn(major, outer, even, wide, narrow):
    g = _guide(Bend(major, 360.0, outer), Straight(100.0, ABSORBER))
    L = LG.launch(g, 650.0, 8000, seed=12)
    r = trace_guide(g, 650.0, L["P"], L["D"], seed=13).end
    th = L["theta"]
    fwhm30, e2_18 = np.exp(-math.log(2.0) * (th / 15.0) ** 2), np.exp(-2.0 * (th / 18.0) ** 2)
    for w, ref in ((None, even), (fwhm30, wide), (e2_18, narrow)):
        s = r.shares(w)
        q = (np.ones(len(th)) if w is None else w) / (len(th) if w is None else w.sum())
        se = math.sqrt(np.sum(q * q * ((r.power * r.guided) - s["guided"]) ** 2)) / s["guided"] * 10 / math.log(10)
        assert -10 * math.log10(s["guided"]) == pytest.approx(ref, abs=5 * se + 0.006), (major, ref)
        assert abs(s["balance"]) < 1e-12


def test_the_jacketed_tail_takes_the_unguided_light():
    """After a bare turn at 6 mm 19 % of the light is in the core and not guided; 100 mm of jacketed fibre leave less
    than 0.01 % of the launched light so (the design's (Q))."""
    g = _guide(Bend(6.0, 360.0, R.AIR), Straight(100.0, ABSORBER))
    L = LG.launch(g, 650.0, 8000, seed=14)
    r = trace_guide(g, 650.0, L["P"], L["D"], seed=15, at=[(0, 360.0)])
    s, e = r.stations[0].shares(), r.end.shares()
    assert s["core"] - s["guided"] == pytest.approx(0.1929, abs=0.02) and s["cladding"] == pytest.approx(0.0134, abs=0.006)
    assert e["core"] - e["guided"] < 1e-4
    assert e["guided"] == pytest.approx(s["guided"], abs=1e-12)  # none of the cladding's light becomes guided


# --- stations, lines, going on ---------------------------------------------------------------------------------------
def test_stations_are_the_ends_of_shorter_bends():
    P, D = _within(3000, 16, 14.0)
    long = trace_guide(_guide(Straight(5.0, ABSORBER), Bend(25.0, 270.0, ABSORBER), Straight(4.0, ABSORBER)), 650.0, P, D,
                       at=[(1, 200.0), (0, 2.0), (1, 30.0), (2, 4.0), (1, 270.0)])
    places = [(s.section, s.at) for s in long.stations]
    assert places == [(1, 200.0), (0, 2.0), (1, 30.0), (2, 4.0), (1, 270.0)]
    for s, secs in zip(long.stations, ([Straight(5.0, ABSORBER), Bend(25.0, 200.0, ABSORBER)], [Straight(2.0, ABSORBER)],
                                       [Straight(5.0, ABSORBER), Bend(25.0, 30.0, ABSORBER)])):
        short = trace_guide(_guide(*secs), 650.0, P, D).end
        k = (short.power == 1) & (s.power == 1) & (short.path_cladding == 0) & (s.path_cladding == 0)
        assert k.sum() > 2500
        for f in ("x", "z", "dx", "dy", "dz", "path_core"):
            assert np.max(np.abs(getattr(s, f) - getattr(short, f))[k]) < 1e-9, f
        assert np.array_equal(s.hits[k], short.hits[k])
    end = long.stations[3]
    for f in ("x", "power", "absorbed", "path_core", "hits", "lost_section"):
        assert np.array_equal(getattr(end, f), getattr(long.end, f)), f
    # the light never comes back: what a later station holds an earlier one held too, and every balance closes
    order = [long.stations[i].shares() for i in (1, 2, 0, 4, 3)]
    assert all(a["core"] + a["cladding"] >= b["core"] + b["cladding"] for a, b in zip(order, order[1:]))
    assert all(abs(s["balance"]) < 1e-12 for s in order)


def test_where_the_light_is_lost():
    g = _guide(Straight(5.0, ABSORBER), Bend(6.0, 360.0, ABSORBER))
    L = LG.launch(g, 650.0, 4000, seed=17)
    r = trace_guide(g, 650.0, L["P"], L["D"], at=[(1, 90.0)])
    gone = r.end.power == 0
    assert np.all(r.end.lost_section[gone] == 1) and np.all(r.end.lost_section[~gone] == -1)
    at = r.end.lost_at[gone]
    assert at.min() > 0 and at.max() <= 360.0 and np.all(np.isnan(r.end.lost_at[~gone]))
    assert np.sum(at <= 90.0) == np.sum(r.stations[0].power == 0) and np.median(at) < 60.0


def test_light_lost_in_an_earlier_section_stays_lost_there():
    """The rays that the first bend's jacket took keep their section, their place and their path through the second."""
    secs = (Bend(6.0, 120.0, ABSORBER), Bend(6.0, 200.0, ABSORBER, -1), Straight(10.0, ABSORBER))
    L = LG.launch(_guide(*secs), 650.0, 3000, seed=29)
    r = trace_guide(_guide(*secs), 650.0, L["P"], L["D"], seed=30, at=[(0, 120.0)])
    first, end = r.stations[0], r.end
    gone = first.power == 0
    assert 500 < gone.sum() < 2500 and np.all(end.lost_section[gone] == 0) and np.all(end.lost_section[~gone] != 0)
    for f in ("lost_at", "x", "z", "dx", "dy", "dz", "path_core", "path_cladding", "hits", "absorbed"):
        assert np.array_equal(getattr(first, f)[gone], getattr(end, f)[gone]), f
    assert np.all(end.lost_at[gone] <= 120.0)


def test_a_station_in_a_bend_to_the_other_side():
    """The place and the direction at a station in a bend of sense -1 are given in the guide's frame, not in the
    mirrored one: the mirror image of the station of the mirrored light, and the end of the shorter bend."""
    P, D = _within(500, 31, 14.0)
    M = np.array([-1.0, 1.0, 1.0])
    s = trace_guide(_guide(Bend(25.0, 90.0, ABSORBER, -1)), 650.0, P, D, at=[(0, 40.0)]).stations[0]
    m = trace_guide(_guide(Bend(25.0, 90.0, ABSORBER, 1)), 650.0, P * M, D * M, at=[(0, 40.0)]).stations[0]
    assert np.array_equal(s.x, -m.x) and np.array_equal(s.dx, -m.dx) and np.array_equal(s.z, m.z)
    e = trace_guide(_guide(Bend(25.0, 40.0, ABSORBER, -1)), 650.0, P, D).end
    k = (s.path_cladding == 0) & (e.path_cladding == 0)
    assert k.sum() > 400 and np.max(np.abs(s.P - e.P)[k]) < 1e-9 and np.max(np.abs(s.D - e.D)[k]) < 1e-9
    assert abs(np.mean(s.x[k])) > 0.05  # the light leans to the outer side: a lost sign would show


def test_going_on_from_a_station():
    """A second guide that starts with the light of a first: the same as one guide of both."""
    P, D = _within(2000, 18, 12.0)
    secs = (Bend(25.0, 90.0, ABSORBER), Bend(25.0, 90.0, ABSORBER, -1), Straight(50.0, ABSORBER))
    whole = trace_guide(_guide(*secs), 650.0, P, D).end
    part = trace_guide(_guide(*secs[:1]), 650.0, P, D).end
    rest = trace_guide(_guide(*secs[1:]), 650.0, part).end
    k = (whole.power == 1) & (rest.power == 1) & (whole.path_cladding + rest.path_cladding == 0)
    assert k.sum() > 1500 and np.array_equal(whole.hits[k], rest.hits[k])
    assert np.max(np.abs(whole.P - rest.P)[k]) < 1e-9 and np.max(np.abs(whole.path_core - rest.path_core)[k]) < 1e-9
    assert abs(rest.shares()["balance"]) < 1e-12
    assert part.power.sum() + part.absorbed.sum() == pytest.approx(2000)  # the first result is not changed


class _SameGroup(R.Constant):
    """Another index at 650 nm, the group index of the fibre's medium ``of``."""
    def __init__(self, index, of):
        super().__init__(index)
        object.__setattr__(self, "of", of)

    def dn(self, lam_nm):
        return (self.index - self.of) / lam_nm


class _SameIndex(R.Constant):
    """The same index at 650 nm, another group index."""
    def dn(self, lam_nm):
        return -1e-5


@pytest.mark.parametrize("other, lam", [
    (Guide(0.25, 0.26, CORE, CLAD, [Straight(5.0)]), 650.0), (Guide(A, 0.495, CORE, CLAD, [Straight(5.0)]), 650.0),
    (Guide(0.48, B, CORE, CLAD, [Straight(5.0)]), 650.0),
    (_guide(Straight(5.0), core=R.Constant(1.5)), 650.0), (_guide(Straight(5.0), clad=R.Constant(1.3)), 650.0),
    (_guide(Straight(5.0), core=_SameGroup(1.5, N1)), 650.0), (_guide(Straight(5.0), clad=_SameGroup(1.3, N2)), 650.0),
    (_guide(Straight(5.0), core=_SameIndex(N1)), 650.0), (_guide(Straight(5.0), clad=_SameIndex(N2)), 650.0),
    (_guide(Straight(5.0), core=R.Constant(N1, 1e-9)), 650.0),
    (_guide(Straight(5.0), clad=R.Constant(N2, 1e-9)), 650.0), (_guide(Straight(5.0)), 651.0)])
def test_light_goes_on_only_in_its_own_fibre(other, lam):
    """Another core, cladding, medium or wavelength is a joint, not a longer guide: refused; the same fibre made anew is
    the same fibre."""
    P, D = _within(50, 32, 5.0)
    e = trace_guide(_guide(Straight(5.0)), 650.0, P, D).end
    with pytest.raises(ValueError) as err:
        trace_guide(other, lam, e)
    assert code_of(err.value) == "guide.bad_input"
    again = trace_guide(_guide(Bend(25.0, 30.0), core=R.Constant(N1), clad=R.Constant(N2)), 650.0, e).end
    assert again.guided.all()
    a = trace_guide(LG.fibre_ck40([Straight(5.0)]), 650.0, P, D).end
    assert trace_guide(LG.fibre_ck40([Bend(25.0, 30.0)]), 650.0, a).end.guided.all()


def test_polylines():
    g = _guide(Straight(3.0, R.AIR), Bend(6.0, 180.0, R.AIR), Straight(2.0, ABSORBER))
    L = LG.launch(g, 650.0, 60, seed=19)
    r = trace_guide(g, 650.0, L["P"], L["D"], polylines=40, pieces=3, seed=20)
    assert len(r.polylines) == 40
    for i, q in enumerate(r.polylines):
        rad = np.hypot(q.x, q.z)
        assert np.all(np.diff(q.s) > -1e-12) and q.s[0] == 0.0
        assert rad.max() <= B * (1 + 1e-9) and np.all(rad[q.core] <= A * (1 + 1e-9))
        assert np.all((np.abs(rad[q.wall] - A) < 1e-9) | (np.abs(rad[q.wall] - B) < 1e-9))
        assert q.wall.sum() == r.end.hits[i]
        if q.fate in ("core", "cladding"):
            assert q.s[-1] == pytest.approx(g.length, abs=1e-9)
            assert (q.x[-1], q.z[-1]) == pytest.approx((r.end.x[i], r.end.z[i]), abs=1e-12)
        else:
            assert r.end.power[i] == 0
    straight = trace_guide(_guide(Straight(20.0)), 650.0, L["P"][:5], L["D"][:5], polylines=5)
    for i, q in enumerate(straight.polylines):  # the pieces' lengths add up to the path
        assert np.sum(np.sqrt(np.diff(q.s) ** 2 + np.diff(q.x) ** 2 + np.diff(q.z) ** 2)) == pytest.approx(
            straight.end.path_core[i] + straight.end.path_cladding[i], rel=1e-12)


def test_a_curved_piece_lies_on_a_straight_line():
    """The points within a piece in a bend, put back into space, lie on one line."""
    g = _guide(Bend(6.0, 60.0, R.AIR, -1))
    P, D = _within(4, 21, 5.0)
    for q in trace_guide(g, 650.0, P, D, polylines=4, pieces=4).polylines:
        f, rho = q.s / 6.0, 6.0 - q.x  # sense -1: the centre at +x
        X = np.stack([rho * np.cos(f), rho * np.sin(f), q.z], 1)[:6]
        v = X[5] - X[0]
        v /= np.linalg.norm(v)
        off = (X - X[0]) - ((X - X[0]) @ v)[:, None] * v
        assert np.max(np.abs(off)) < 1e-12


def test_max_hits_gives_up_and_says_so():
    P, D = _within(200, 22, 15.0)
    r = trace_guide(_guide(Bend(25.0, 360.0, R.AIR)), 650.0, P, D, max_hits=10).end
    s = r.shares()
    assert s["unfinished"] > 0.5 and abs(s["balance"]) < 1e-12 and r.hits.max() == 10
    assert np.all(r.lost_section[r.unfinished > 0] == 0)


# --- the random numbers ----------------------------------------------------------------------------------------------
def _coins(seed, light=None, n=4000):
    """One toss per ray by ``trace_guide(seed=seed)``: n like rays through the axis meet the core's wall at the
    incidence at which Fresnel's R is 1/2, once within the guide (reflected: still in the core); or the light of an
    earlier toss goes on to the next wall."""
    lo, hi = math.sqrt(1.0 - (N2 / N1) ** 2), 1.0  # cos i: R falls from 1 to 0.001
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if _r_mean(N1, N2, mid) > 0.5 else (lo, mid)
    way = A * math.sqrt(1 - lo * lo) / lo  # along the axis, from the axis to the wall
    if light is None:
        rays = np.zeros((n, 3)), np.tile([lo, math.sqrt(1 - lo * lo), 0.0], (n, 1))
        return trace_guide(_guide(Straight(1.05 * way)), 650.0, *rays, seed=seed).end
    return trace_guide(_guide(Straight(2.0 * way)), 650.0, light, seed=seed).end


@pytest.mark.parametrize("launched", [0, 1, 2])
def test_equal_seeds_give_launch_and_trace_streams_of_their_own(launched):
    """The seeds 0, 1, 2 of ``launch`` against 0, 1, 2 of the trace (0 and 0 are the defaults): the launch radius
    squared foretells no ray's first chance. (With one stream for both the two agreed for every ray; with [1, seed]
    for the trace the pair 0, 1 would still share one: numpy pads with zeros.)"""
    L = LG.launch(_guide(Straight(1.0)), 650.0, 4000, seed=launched)
    q = (L["P"][:, 0] ** 2 + L["P"][:, 2] ** 2) / A ** 2
    for seed in (0, 1, 2):
        kept = _coins(seed).core
        assert abs(kept.mean() - 0.5) < 0.04 and abs(np.mean(kept == (q < 0.5)) - 0.5) < 0.04, seed


def test_light_that_goes_on_meets_new_chances():
    """The same seed in a first trace and in the one that goes on with its light, and in a third."""
    first = _coins(0)
    second = _coins(0, first)
    third = _coins(0, second)
    assert (first.legs, second.legs, third.legs) == (1, 2, 3)
    k = first.core  # these meet the wall again at the same incidence
    assert 1800 < k.sum() < 2200 and abs(second.core[k].mean() - 0.5) < 0.06
    k = first.core & second.core
    assert abs(third.core[k].mean() - 0.5) < 0.08
    g = _guide(Straight(2.0))  # a station counts as the end does
    P, D = _within(5, 39, 5.0)
    r = trace_guide(g, 650.0, P, D, at=[(0, 1.0)])
    on = trace_guide(g, 650.0, r.stations[0], at=[(0, 1.0)])
    assert (r.stations[0].legs, r.end.legs, on.stations[0].legs, on.end.legs) == (1, 1, 2, 2)


def test_seeds():
    """An integer repeats itself, a Generator is used as it is and goes on; anything else is refused."""
    g = _guide(Bend(3.0, 90.0, ABSORBER))
    L = LG.launch(g, 650.0, 500, seed=5)
    assert np.array_equal(L["P"], LG.launch(g, 650.0, 500, seed=np.int64(5))["P"])
    a, b, c = (trace_guide(g, 650.0, L["P"], L["D"], seed=s).end.power for s in (5, np.int64(5), 6))
    assert np.array_equal(a, b) and not np.array_equal(a, c)
    rng = np.random.default_rng(7)
    twice = [LG.launch(g, 650.0, 500, seed=rng)["P"] for _ in range(2)]
    ref = np.random.default_rng(7)
    assert np.hypot(twice[0][:, 0], twice[0][:, 2]) == pytest.approx(A * np.sqrt(ref.random(500)), rel=1e-12)
    assert not np.array_equal(*twice)
    for bad in (-1, 1.5, None, [1, 2]):
        for act in (lambda: LG.launch(g, 650.0, 5, seed=bad), lambda: trace_guide(g, 650.0, L["P"], L["D"], seed=bad)):
            with pytest.raises(ValueError) as e:
                act()
            assert code_of(e.value) == "guide.bad_input", bad


# --- rays along a wall -----------------------------------------------------------------------------------------------
@pytest.mark.parametrize("wall, core", [(A, True), (A, False), (B, False)])
@pytest.mark.parametrize("section, turn", [(Straight(30.0), 0), (Straight(30.0, ABSORBER), 0),
                                           (Bend(25.0, 90.0, ABSORBER), 1), (Bend(6.0, 90.0, R.AIR, -1), -1)])
def test_a_tangent_start_on_a_wall(section, turn, wall, core):
    """Rays on a wall, tangent to it, at 24 places around it: refused just where the wall curves into the ray's way, by
    the distance's second derivative along the ray, written here; the others go on inside the walls (some creep on:
    then in many short chords). Drawn or not, the answer is the same. (Before, some of them left the guide and were
    reported as guided, up to 1e17 mm from it.)"""
    refused = 0
    for az in np.radians(np.arange(0.0, 360.0, 15.0) + 0.3):
        for s in (0.0, 0.2, -0.05):
            P = np.array([[wall * math.cos(az), 0.0, wall * math.sin(az)]])
            D = np.array([[-s * math.sin(az), 1.0, s * math.cos(az)]])
            x = turn * P[0, 0]
            into = s * s + (x / (section.radius + x) if turn else 0.0)  # > 0: outwards through the wall
            along = into > 0 if core or wall == B else into < 0
            for drawn in (0, 1):
                act = lambda: trace_guide(_guide(section), 650.0, P, D, core=[core], polylines=drawn, seed=33)
                if along:
                    with pytest.raises(ValueError) as e:
                        act()
                    assert code_of(e.value) == "guide.bad_input"
                    refused += 1
                else:
                    r = act().end
                    assert r.power[0] + r.absorbed[0] + r.escaped[0] == pytest.approx(1.0, abs=1e-12)
                    assert np.hypot(r.x, r.z)[0] <= (A if r.core[0] else B) * (1 + 1e-9)
    assert (refused > 0) == (bool(turn) or core or wall == B)


def test_how_near_a_wall_a_start_may_be():
    """Parallel to the axis at a bend's outer side: 1e-10 of the radius inside the wall the way stays within ``ALONG``
    of it (refused); 1e-8 inside it creeps until ``max_hits`` (unfinished, where it stands); 1e-5 inside it makes the
    turn, in chords of the length that the bend's radius and the depth give."""
    def start(eps, **kw):
        return trace_guide(_guide(Bend(6.0, 90.0, ABSORBER)), 650.0, np.array([[A * (1 - eps), 0.0, 0.0]]),
                           np.array([[0.0, 1.0, 0.0]]), **kw).end
    with pytest.raises(ValueError) as e:
        start(1e-10)
    assert code_of(e.value) == "guide.bad_input" and 1e-10 < LG.ALONG < 1e-8
    r = start(1e-8, max_hits=300)
    assert r.hits[0] == 300 and r.unfinished[0] == 1.0 and 0.1 < r.lost_at[0] < 90.0
    r = start(1e-5)
    wall = 6.0 + A
    chord = 2.0 * math.acos((wall - A * 1e-5) / wall)
    assert r.guided[0] and abs(r.hits[0] - math.radians(90.0) / chord) <= 1.0
    # from the top of the bend a ray 3e-9 inside the wall comes to run along it: no refusal, given up where it does
    r = trace_guide(_guide(Bend(6.0, 90.0, ABSORBER)), 650.0, np.array([[0.0, 0.0, A * (1 - 3e-9)]]),
                    np.array([[0.0, 1.0, 0.0]])).end
    assert 1 < r.hits[0] < 100 and r.unfinished[0] == 1.0 and 0.0 < r.lost_at[0] < 5.0


@pytest.mark.parametrize("sense", [1, -1])
def test_parallel_to_the_axis_at_the_top_and_the_bottom_of_a_bend(sense):
    """Where the wall is parallel to the bend's plane its curvature along such a ray is nothing but round-off: the bend
    carries the ray outwards, away from the core for a cladding ray (it reaches the jacket where the circle through its
    height does), through the wall for one in the core or on the outer wall (refused). A tilt of the size of round-off
    may have a cladding ray refused too, but gives no other answer."""
    e, refused = 1e-15, 0
    way = math.degrees(math.acos(25.0 / (25.0 + math.sqrt(B * B - A * A))))
    turn = lambda *a, core: trace_guide(_guide(Bend(25.0, 90.0, ABSORBER, sense)), 650.0, *a, core=[core]).end
    for P in np.array([[x, 0.0, z] for x in (0.0, A * math.cos(math.pi / 2), e, -e) for z in (A, -A)]):
        for D in np.array([[dx, 1.0, dz] for dx in (0.0, e, -e) for dz in (0.0, e, -e)]):
            for wall, core in ((A, True), (B, False)):
                with pytest.raises(ValueError) as err:
                    turn(P[None] * [1, 1, wall / A], D[None], core=core)
                assert code_of(err.value) == "guide.bad_input"
            try:
                r = turn(P[None], D[None], core=False)
            except ValueError as err:
                assert code_of(err) == "guide.bad_input" and np.any(D[[0, 2]] != 0)
                refused += 1
                continue
            assert r.absorbed[0] == 1.0 and r.hits[0] <= 2 and r.lost_at[0] == pytest.approx(way, abs=1e-6)
    assert refused < 5


def test_a_wall_that_is_not_found_is_no_way_out(monkeypatch):
    """No straight line stays within a bend: should the search for the next wall fail there, the light is given up,
    never reported as light in the guide."""
    P, D = _within(20, 40, 5.0)
    e = trace_guide(_guide(Straight(5.0)), 650.0, P, D).end
    monkeypatch.setattr(LG._Ring, "wall", lambda self, r, on, leaving, x, *rest: np.full(len(x), np.inf))
    r = trace_guide(_guide(Bend(25.0, 90.0)), 650.0, e).end
    assert np.all(r.unfinished == 1.0) and not r.guided.any() and np.all(r.lost_at == 0.0)


@pytest.mark.parametrize("sense", [1, -1])
@pytest.mark.parametrize("radius, angle, around", [(25.0, 60.0, [180.0]), (1e4, 0.4, np.linspace(265.0, 268.0, 31))])
def test_a_ray_that_only_touches_a_wall_goes_on(radius, angle, around, sense):
    """On a bend's inner side the wall curves away from a tangent ray: tilted into the wall by 1e-14 to 1e-10, or not at
    all, on it or a round-off inside or outside, it goes the same way. (Near the bottom of a wide bend the ray meets the
    wall at an incidence that small and then crosses the core in a chord of 30 mm.)"""
    tilt = np.concatenate([[0.0], 10.0 ** np.arange(-14.0, -9.0), [4e-11, 2e-11], -(10.0 ** np.arange(-14.0, -9.0))])
    for az in np.radians(around):
        for off in (0.0, 1e-16, 2e-16, 1e-15, -1e-16, -2e-16, -1e-15):
            P = np.tile([sense * A * (1 + off) * math.cos(az), 0.0, A * (1 + off) * math.sin(az)], (len(tilt), 1))
            D = np.stack([sense * tilt * math.cos(az), np.ones(len(tilt)), tilt * math.sin(az)], 1)
            e = trace_guide(_guide(Bend(radius, angle, ABSORBER, sense)), 650.0, P, D).end
            assert np.all(e.power == 1.0) and e.guided.all(), (az, off)
            assert max(np.ptp(e.x), np.ptp(e.z)) < 1e-6, (az, off)


@pytest.mark.parametrize("wall, core", [(A, True), (A, False), (B, False)])
@pytest.mark.parametrize("section", [Straight(3.0), Bend(25.0, 9.0), Bend(6.0, 25.0, R.AIR, -1)])
def test_a_start_on_a_wall_is_the_start_just_inside_it(section, wall, core):
    """Rays that start on a wall, to round-off or by the start's tolerance on its other side, go the way of rays that
    start 1e-10 of the radius on their own side: the same walls met, the same chances, the same end. (Before, a core
    ray a round-off outside and going outwards on a bend's inner side was followed outside to the next crossing.)"""
    rng = np.random.default_rng(37)
    n = 600
    az, s = rng.uniform(0, 2 * np.pi, n), rng.uniform(-0.2, 0.2, n)
    tilt = 10.0 ** rng.uniform(-2.5, -0.7, n) * rng.choice([-1, 1], n)
    D = np.stack([tilt * np.cos(az) - s * np.sin(az), np.ones(n), tilt * np.sin(az) + s * np.cos(az)], 1)
    side = -1.0 if core or wall == B else 1.0  # the rays' own side of the wall
    ends = []
    for off in (1e-10 * side, 0.0, -1e-10 * side, -9e-10 * side):
        r = wall * (1.0 + off)
        P = np.stack([r * np.cos(az), np.zeros(n), r * np.sin(az)], 1)
        ends.append(trace_guide(_guide(section), 650.0, P, D, core=np.full(n, core), seed=38).end)
    ref = ends[0]
    assert np.all(ref.hits[tilt * side < 0] > 0)
    for e in ends[1:]:
        assert np.array_equal(e.hits, ref.hits) and np.array_equal(e.core, ref.core)
        assert np.max(np.abs(np.stack([e.x - ref.x, e.z - ref.z]))) < 1e-5


@pytest.mark.parametrize("section", [Straight(30.0), Bend(25.0, 90.0), Bend(3.0, 200.0, ABSORBER, -1)])
def test_no_ray_near_a_wall_leaves_the_guide_unseen(section):
    """Light that arrives on a wall or up to 1e-3 of its radius inside, tilted out of it or into it by 1e-16 to 1e-2:
    whatever is still reported in the guide is inside it, and what runs along the wall is given up at once."""
    rng = np.random.default_rng(34)
    n = 1500
    az, tilt = rng.uniform(0, 2 * np.pi, n), 10.0 ** rng.uniform(-16, -2, n) * rng.choice([-1, 1], n)
    off, s = 10.0 ** rng.uniform(-16, -3, n) * rng.integers(0, 2, n), rng.choice([1e-3, 0.05, 0.3], n)
    core = rng.random(n) < 0.6
    r0 = np.where(core, A, B) * (1 - off)
    D = np.stack([tilt * np.cos(az) - s * np.sin(az), np.ones(n), tilt * np.sin(az) + s * np.cos(az)], 1)
    D /= np.linalg.norm(D, axis=1)[:, None]
    light = trace_guide(_guide(Straight(1.0)), 650.0, np.zeros((n, 3)), np.tile([0.0, 1.0, 0.0], (n, 1))).end
    light = dataclasses.replace(light, x=r0 * np.cos(az), z=r0 * np.sin(az), dx=D[:, 0], dy=D[:, 1], dz=D[:, 2],
                                core=core)
    r = trace_guide(_guide(section), 650.0, light, seed=35, max_hits=300, polylines=n).end
    k = r.power > 0
    assert k.sum() > 40
    assert np.all(np.hypot(r.x, r.z)[k] <= np.where(r.core, A, B)[k] * (1 + 1e-9))
    assert np.max(np.abs(r.power + r.absorbed + r.escaped + r.unfinished - 1.0)) < 1e-12
    along = (r.unfinished > 0) & (r.hits <= 1)
    assert along.sum() > 200 and np.all(r.lost_at[along] < 0.1)


@pytest.mark.parametrize("sense", [1, -1])
def test_a_fan_across_the_end_with_its_edges(sense):
    """Nine rays parallel to the axis, the core's rim included: into a bend the one on the outer edge is refused by its
    number; behind a straight part, which it passes along the rim, it is given up at once where the bend begins, and the
    others make the turn. A thousandth of the radius inside it makes the turn too."""
    x = np.linspace(-A, A, 9)
    P, D = np.stack([x, 0 * x, 0 * x], 1), np.tile([0.0, 1.0, 0.0], (9, 1))
    turn, edge = Bend(25.0, 360.0, ABSORBER, sense), 8 if sense == 1 else 0
    with pytest.raises(ValueError) as e:
        trace_guide(_guide(turn), 650.0, P, D)
    assert code_of(e.value) == "guide.bad_input" and f"ray {edge} " in str(e.value)
    through = trace_guide(_guide(Straight(5.0)), 650.0, P, D, polylines=9)
    assert np.all(through.end.hits == 0) and np.array_equal(through.end.x, x) and through.end.guided.all()
    whole = trace_guide(_guide(Straight(5.0), turn), 650.0, P, D, polylines=9)
    on = trace_guide(_guide(turn), 650.0, through.end)  # the same light, going on
    for r in (whole.end, on.end):
        assert r.unfinished.tolist() == [float(i == edge) for i in range(9)]
        assert r.hits[edge] <= 2 and abs(r.lost_at[edge]) < 1e-12 and not r.guided[edge] and r.guided.sum() == 8
    assert whole.end.lost_section[edge] == 1 and whole.polylines[edge].fate == "unfinished"
    r = trace_guide(_guide(turn), 650.0, 0.999 * P, D).end
    assert np.all(r.power == 1.0) and 100 < r.hits[edge] < 1000


# --- the ends --------------------------------------------------------------------------------------------------------
def test_launch():
    g = _guide(Straight(1.0))
    L = LG.launch(g, 650.0, 100_000, seed=23)
    s = np.sin(np.radians(L["theta"]))
    assert LG.core_guided(L["P"], L["D"], A, N1, N2).all() and s.max() <= 0.5 * (1 + 1e-12)
    assert np.mean(s ** 2) == pytest.approx(0.125, abs=1e-3)  # even radiance: sin^2 even from 0 to NA^2
    assert np.mean(np.hypot(L["P"][:, 0], L["P"][:, 2]) ** 2) == pytest.approx(A * A / 2, rel=0.01)
    assert np.max(np.abs(np.linalg.norm(L["D"], axis=1) - 1)) < 1e-14
    assert np.max(np.abs(np.hypot(L["D"][:, 0], L["D"][:, 2]) * N1 - s)) < 1e-14
    W = LG.launch(g, 650.0, 10, angle=20.0, spot=0.2, outside=WATER)
    assert np.allclose(W["theta"], 20.0) and np.hypot(W["P"][:, 0], W["P"][:, 2]).max() <= 0.2 * A
    assert np.allclose(np.hypot(W["D"][:, 0], W["D"][:, 2]), 1.332 * math.sin(math.radians(20.0)) / N1)


def _half(f, lo, hi):
    ref = 0.5 * f(0.0)
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if f(mid) > ref else (lo, mid)
    return lo


def test_the_light_meter_of_lab_4():
    """The design's (L3b): where the light at the far end has fallen to a half."""
    g = LG.fibre_ck40([Straight(1000.0, ABSORBER)])
    f = lambda key, L, **k: _half(lambda th: LG.straight_transmission(g, 650.0, L, th, **k)[key], 20.0, 60.0)
    assert f("beam", 1000.0) == pytest.approx(31.92, abs=0.006)
    assert f("beam", 10_000.0) == pytest.approx(31.75, abs=0.006)
    assert f("beam", 50_000.0) == pytest.approx(31.11, abs=0.006)
    assert f("accepted", 1000.0) == pytest.approx(33.13, abs=0.01)
    assert f("power", 1000.0, spot=0.1 / 0.49) == pytest.approx(30.12, abs=0.012)  # a narrow spot enters whole
    t = LG.straight_transmission(g, 650.0, 1000.0, 20.0)
    assert t["inside"] == pytest.approx(13.27, abs=0.005) and t["reflections"] == pytest.approx(240.7, abs=0.1)
    assert t["path"] == pytest.approx(1027.43, abs=0.01) and t["delay_ns"] == pytest.approx(5.1771, abs=1e-3)
    assert t["power"] == t["accepted"] * t["ends"] * t["bulk"]


def test_straight_transmission_against_traced_rays():
    g = LG.fibre_ck40([Straight(2000.0, ABSORBER)])
    for th in (15.0, 32.0):
        L = LG.launch(g, 650.0, 40_000, angle=th, seed=24)
        r = trace_guide(g, 650.0, L["P"], L["D"]).end
        t = LG.straight_transmission(g, 650.0, 2000.0, th)
        assert r.power.mean() == pytest.approx(t["accepted"] * t["bulk"], abs=0.012), th


def test_straight_transmission_from_water():
    """The ends in water: Snell's angle and Fresnel's shares there, the acceptance NA / 1.332 (22.06 degrees), against
    rays launched from water."""
    g = LG.fibre_ck40([Straight(2000.0, ABSORBER)])
    for th in (10.0, 21.0, 23.0, 30.0):
        t = LG.straight_transmission(g, 650.0, 2000.0, th, outside=WATER)
        inside = math.asin(1.332 * math.sin(math.radians(th)) / 1.49)
        assert t["inside"] == pytest.approx(math.degrees(inside), abs=1e-10)
        assert t["path"] == pytest.approx(2000.0 / math.cos(inside), rel=1e-12)
        assert t["ends"] == pytest.approx((1 - _r_mean(1.332, 1.49, math.cos(math.radians(th)))) ** 2, abs=1e-12)
        L = LG.launch(g, 650.0, 40_000, angle=th, seed=36, outside=WATER)
        traced = trace_guide(g, 650.0, L["P"], L["D"]).end.power.mean()
        assert traced == pytest.approx(t["accepted"] * t["bulk"], abs=0.012)
        assert (t["accepted"] == 1.0) == (th < 22.0)


def test_the_real_fibre():
    d = data.FIBRE_CK40
    g = LG.fibre_ck40([Bend(d["bend_radius_mm"], 90.0, ABSORBER)])
    assert (g.core_radius, g.clad_radius) == (0.49, 0.5) and g.na(650.0) == pytest.approx(0.5, abs=1e-14)
    assert g.indices(650.0) == pytest.approx((1.49, 1.4036), abs=5e-5) and g.v_number(650.0) == pytest.approx(2368, abs=1)
    # the acrylic's own group index is 1.5106 (its n is 1.4902 here): the sheet's 1.49 and its dispersion give 0.0002
    # less
    assert g.core.group_index(650.0) == pytest.approx(1.5104, abs=1e-4)
    assert R.Material("pmma_beadie2015").group_index(650.0) == pytest.approx(1.5106, abs=5e-5)
    assert g.core.kappa(650.0) == pytest.approx(2.4e-9, abs=0.05e-9)
    with pytest.raises(ValueError) as e:
        LG.launch(g, 550.0, 3), trace_guide(g, 550.0, np.zeros((1, 3)), np.array([[0.0, 1.0, 0.0]]))
    assert code_of(e.value) == "material.out_of_range"
    free = LG.fibre_ck40([Straight(1.0)], loss=False)
    assert free.na(500.0) == pytest.approx(0.5, abs=1e-14) and free.core.n(500.0) > free.core.n(650.0)
    h = 1e-3
    for m in (free.core, free.cladding):  # the dispersion against a central difference
        assert m.dn(550.0) == pytest.approx((m.n(550.0 + h) - m.n(550.0 - h)) / (2 * h), rel=1e-6)


# --- refusals --------------------------------------------------------------------------------------------------------
Z = np.zeros((1, 3))
Y = np.array([[0.0, 1.0, 0.0]])


@pytest.mark.parametrize("code, act", [
    ("guide.index", lambda: LG.acceptance(1.4, 1.5)),
    ("guide.index", lambda: LG.bend_limit(1.5, 1.5, 1.0)),
    ("guide.index", lambda: trace_guide(_guide(Straight(1.0), clad=R.Constant(1.6)), 650.0, Z, Y)),
    ("guide.bend_radius", lambda: _guide(Bend(0.5, 90.0))),
    ("guide.few_modes", lambda: trace_guide(Guide(0.004, 0.0625, R.Constant(1.4504), R.Constant(1.4447), [Straight(1.0)]),
                                            1550.0, Z, Y)),
    ("guide.few_modes", lambda: trace_guide(Guide(0.025, 0.0625, R.Constant(1.4732), R.Constant(1.4596), [Straight(1.0)]),
                                            850.0, Z, Y)),  # a telecom fibre 50/125, NA 0.2: V = 37
    ("guide.bad_input", lambda: Straight(0.0)),
    ("guide.bad_input", lambda: Straight(1.0, "black")),
    ("guide.bad_input", lambda: Bend(5.0, 90.0, sense=0)),
    ("guide.bad_input", lambda: Bend(5.0, -90.0)),
    ("guide.bad_input", lambda: Guide(0.5, 0.4, CORE, CLAD, [Straight(1.0)])),
    ("guide.bad_input", lambda: Guide(0.4, 0.5, CORE, CLAD, [])),
    ("guide.bad_input", lambda: LG.accepted_fraction(91.0, 0.5)),
    ("guide.bad_input", lambda: LG.accepted_fraction(30.0, 0.5, 1.5)),
    ("guide.bad_input", lambda: LG.bend_limit(1.5, 1.4, -1.0)),
    ("guide.bad_input", lambda: trace_guide(_guide(Straight(1.0)), 650.0, np.array([[0.6, 0.0, 0.0]]), Y)),
    ("guide.bad_input", lambda: trace_guide(_guide(Straight(1.0)), 650.0, Z, -Y)),
    ("guide.bad_input", lambda: trace_guide(_guide(Straight(1.0)), 650.0, Z, Y, at=[(0, 1.5)])),
    ("guide.bad_input", lambda: trace_guide(_guide(Straight(1.0)), 650.0, Z, Y, at=[(1, 0.5)])),
    ("guide.bad_input", lambda: trace_guide(_guide(Straight(1.0)), 650.0, Z, Y, max_hits=0)),
    ("guide.bad_input", lambda: trace_guide(_guide(Straight(1.0)), 650.0, Z, Y).end.shares([0.0])),
    ("guide.bad_input", lambda: trace_guide(_guide(Straight(1.0)), 650.0, trace_guide(_guide(Straight(1.0)), 650.0, Z,
                                                                                      Y).end, Y)),
    ("guide.bad_input", lambda: LG.launch(_guide(Straight(1.0)), 650.0, 5, na=0.2, angle=3.0)),
    ("guide.bad_input", lambda: LG.launch(_guide(Straight(1.0)), 650.0, 5, na=1.2)),
    ("guide.bad_input", lambda: LG.straight_transmission(_guide(Straight(1.0)), 650.0, 10.0, 90.0)),
    ("guide.bad_input", lambda: LG.straight_transmission(_guide(Straight(1.0)), 650.0, math.inf, 10.0)),
    ("refraction.total_reflection", lambda: LG.straight_transmission(_guide(Straight(1.0)), 650.0, 10.0, 80.0,
                                                                     outside=R.Constant(1.6))),
    ("guide.bad_input", lambda: LG.acceptance(1.49, 1.4, 0.0)),
    ("guide.bad_input", lambda: LG.acceptance(1.49, 1.4, -1.0)),
    ("guide.bad_input", lambda: LG.acceptance(1.49, 1.4, math.nan)),
    ("guide.bad_input", lambda: LG.acceptance(1.49, 1.4, math.inf)),
    ("guide.bad_input", lambda: LG.accepted_fraction(30.0, math.inf)),
    ("guide.bad_input", lambda: LG.kappa_of_loss(-200.0, 650.0)),
    ("guide.bad_input", lambda: LG.kappa_of_loss(math.inf, 650.0)),
    ("guide.bad_input", lambda: LG.kappa_of_loss(200.0, 0.0)),
    ("guide.bad_input", lambda: LG.kappa_of_loss(200.0, math.inf)),
    ("guide.bad_input", lambda: trace_guide(_guide(Straight(1.0)), 0.0, Z, Y)),
    ("guide.bad_input", lambda: trace_guide(_guide(Straight(1.0)), -650.0, Z, Y)),
    ("guide.bad_input", lambda: trace_guide(_guide(Straight(1.0)), math.nan, Z, Y)),
    ("guide.bad_input", lambda: trace_guide(_guide(Straight(1.0)), 650.0, Z, Y).end.shares([math.inf])),
    # a denser medium outside: no aperture above the core's own index (the rays had no direction)
    ("guide.bad_input", lambda: LG.launch(_guide(Straight(1.0)), 650.0, 5, na=1.6, outside=R.Constant(1.6))),
    ("guide.bad_input", lambda: LG.launch(_guide(Straight(1.0)), 650.0, 5, angle=80.0, outside=R.Constant(1.6))),
])
def test_refusals(code, act):
    with pytest.raises(ValueError) as e:
        act()
    assert code_of(e.value) == code


def test_light_that_starts_in_the_cladding():
    """Launched between the walls: declared by ``core``; refused where the place does not fit."""
    P, D = np.array([[0.495, 0.0, 0.0]]), np.array([[0.0, 1.0, 0.0]])
    g = _guide(Straight(10.0, ABSORBER))
    r = trace_guide(g, 650.0, P, D, core=[False]).end
    assert not r.core[0] and r.power[0] == 1.0 and r.path_cladding[0] == 10.0 and r.path_core[0] == 0.0
    with pytest.raises(ValueError):
        trace_guide(g, 650.0, P, D)


@pytest.mark.parametrize("section", [Straight(5.0, ABSORBER), Bend(25.0, 20.0, ABSORBER)])
def test_a_ray_that_starts_on_a_wall_to_round_off(section):
    """As a section may end just beyond the wall: outwards from the core it is reflected at once; inwards from the
    cladding it enters the core at once."""
    s, c = math.sin(0.2), math.cos(0.2)
    P, D = np.array([[A * (1 + 5e-10), 0.0, 0.0]]), np.array([[s, c, 0.0]])
    r = trace_guide(_guide(section), 650.0, P, D, polylines=1).end
    n = trace_guide(_guide(section), 650.0, P * (1 - 1e-9), D, polylines=1).end  # the same from just inside
    assert r.guided[0] and r.hits[0] == n.hits[0] > 0 and np.max(np.abs(r.P - n.P)) < 1e-6
    r = trace_guide(_guide(section), 650.0, np.array([[A * (1 - 5e-10), 0.0, 0.0]]), np.array([[-1.0, 1.0, 0.0]]),
                    core=[False], seed=1).end
    assert r.path_core[0] > 0.9 * A


def test_rays_along_the_axis_and_through_the_centre():
    """No division by zero for a ray on the axis, one parallel to it, one that goes through it."""
    P = np.array([[0.0, 0, 0], [0.3, 0, 0.1], [0.0, 0, 0], [0.2, 0, 0]])
    D = np.array([[0.0, 1, 0], [0, 1, 0], [0.1, 1, 0], [0.1, 1, 0]])
    with np.errstate(all="raise", under="ignore"):
        r = trace_guide(_guide(Straight(50.0, ABSORBER)), 650.0, P, D).end
    assert np.array_equal(r.hits[:2], [0, 0]) and np.allclose(r.P[:2], P[:2]) and np.all(r.power == 1)
    assert np.allclose(r.z[2:], 0.0, atol=1e-14) and np.all(np.abs(r.x[2:]) <= A)
    zig = lambda x0: abs((x0 + 5.0 + A) % (4 * A) - 2 * A) - A  # the unfolded way of a ray through the axis
    assert abs(r.x[2]) == pytest.approx(abs(zig(0.0)), abs=1e-12) and abs(r.x[3]) == pytest.approx(abs(zig(0.2)), abs=1e-12)
