# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""``core.optics.rays``' posed surfaces and non-sequential trace (AB4-b, step E-RP; design
``sources/explore_AB4_2026-12-19_design.md`` §3.1): the posed tracer against the centred one (bit for bit where the
poses are trivial; to round-off under a rigid motion), against closed forms (a prism's minimum deviation, a plate's
lateral shift, Coddington's astigmatic foci of a tilted spherical mirror, a flask's concentric shells), the metal
mirrors' coatings against ``interfaces.stack``, the design's numbers (`ab4_optics.txt` (R), (M), (P), (B)), the
carried fields against the boundary conditions (refraction; total reflection with the evanescent wave; the ideal
mirror as a perfect conductor), and the non-sequential split's energy ledger; after review R-AB4b-RP also the floor
of a mirror's chain, a mirror's absorbing back, a polished edge by Snell's law about its axis, a prism's edges, a
coating at grazing incidence, the pose's default roll and an iris to round-off. Units mm and nm."""

import math

import numpy as np
import pytest

from lfphys.codes import code_of
from lfphys.core import data
from lfphys.core.optics import interfaces as IF
from lfphys.core.optics import rays as R
from lfphys.theories.approx import rainbow

BK7, F2, SF11 = R.Material("schott_n_bk7"), R.Material("schott_n_f2"), R.Material("schott_n_sf11")
AL, AG, AU = R.Material("al_rakic"), R.Material("ag_johnson_christy"), R.Material("au_johnson_christy")
LINES = {"h": 404.66, "g": 435.83, "F": 486.13, "e": 546.07, "d": 587.56, "C": 656.27, "r": 706.52}  # the design's


def _skew_bundle(m, seed, z0=-100.0, spread=3.0, reach=14.0):
    rng = np.random.default_rng(seed)
    P = np.column_stack([rng.uniform(-spread, spread, m), rng.uniform(-spread, spread, m), np.full(m, z0)])
    tg = np.column_stack([rng.uniform(-reach, reach, m), rng.uniform(-reach, reach, m), np.zeros(m)])
    D = tg - P
    return P, D / np.linalg.norm(D, axis=1)[:, None]


SYSTEMS = {
    "two lenses": R.System([R.Lens(0.0, 100.0, -100.0, 8.0, 25.0, BK7),
                            R.Lens(30.0, 60.0, math.inf, 5.0, 20.0, F2)]),
    "conic doublet in glass": R.System([R.Lens(0.0, 51.68, -80.0, 9.0, 18.0, SF11, K1=-0.6),
                                        R.Lens(15.0, -60.0, math.inf, 4.0, 18.0, BK7, K1=0.4)]),
    "concave mirror": R.System([R.Surface(0.0, -200.0, 25.4, mirror=True)]),
}


@pytest.mark.parametrize("name", list(SYSTEMS))
def test_trivial_poses_trace_the_centred_systems_bit_for_bit(name):
    """``Scene.from_system`` (trivial poses) and the forward path (``split=False``) against ``trace``: every ray that
    stays inside the clear apertures leaves the last surface at the same point, in the same direction, with the same
    optical and group paths, bit for bit (the same arithmetic: the poses' local coordinates are P - vertex); the
    power factor to 2e-15 (complex against real carried fields)."""
    S = SYSTEMS[name]
    P, D = _skew_bundle(3000, 1, reach=9.0 if "mirror" not in name else 20.0)
    c = R.trace(S, 550.0, P, D)
    s = R.trace_scene(R.Scene.from_system(S), 550.0, P, D, split=False)
    leaf = np.flatnonzero(s.escaping)
    o = s.origin[leaf]
    k = c.alive[o]
    assert k.sum() > 2500
    leaf, o = leaf[k], o[k]
    assert np.array_equal(s.P0[leaf], c.P[o]) and np.array_equal(s.D[leaf], c.D[o])
    assert np.array_equal(s.opl0[leaf], c.opl[o]) and np.array_equal(s.gpl0[leaf], c.gpl[o])
    assert np.max(np.abs(s.power0[leaf] - c.w[o])) < 2e-15
    assert abs(s.ledger["balance"]) < 1e-12 * s.ledger["launched"]


def test_a_rigid_motion_of_the_whole_system_changes_nothing():
    """The two lenses decentred and tilted together (a rotation of 23 degrees about a skew axis and a shift): the
    rays traced in the moved frame and moved back equal the centred trace within 2e-12 mm and 2e-15 in direction —
    the posed surfaces' rotations, normals and roots."""
    S = SYSTEMS["two lenses"]
    M = R.rotation((0.3, -0.5, 0.8), math.radians(23.0))
    shift = np.array([12.5, -40.0, 7.0])
    surfs = []
    for ps in R.Scene.from_system(S).surfaces:
        v = M @ ps.pose.origin + shift
        surfs.append(R.PosedSurface(ps.shape, R.Pose(tuple(v), tuple(M[:, 2]), tuple(M[:, 1])), ps.aperture,
                                    ps.kind, ps.minus, ps.plus, name=ps.name))
    P, D = _skew_bundle(2000, 2, reach=9.0)
    c = R.trace(S, 486.13, P, D)
    s = R.trace_scene(R.Scene(surfs), 486.13, P @ M.T + shift, D @ M.T, split=False)
    leaf = np.flatnonzero(s.escaping)
    o = s.origin[leaf]
    k = c.alive[o]
    leaf, o = leaf[k], o[k]
    assert len(o) > 1800
    assert np.max(np.abs((s.P0[leaf] - shift) @ M - c.P[o])) < 2e-12
    assert np.max(np.abs(s.D[leaf] @ M - c.D[o])) < 2e-15
    assert np.max(np.abs(s.opl0[leaf] - c.opl[o])) < 1e-11


def _deviation(d_in, d_out):
    return math.atan2(np.linalg.norm(np.cross(d_in, d_out)), float(np.dot(d_in, d_out)))


@pytest.mark.parametrize("mat", ["sio2_malitson", "schott_n_bk7", "schott_n_f2", "schott_n_sf11", "schott_n_sf66"])
def test_a_prisms_minimum_deviation_and_its_spectrum(mat):
    """A 60-degree prism of five glasses (design §3.3, (P)): at each line's symmetric passage the traced deviation is
    the closed form 2 asin(n sin(A/2)) - A within 4e-15 rad (the design's 2-D prototype: 2.4e-15); the prism set at
    d's minimum: every line's deviation equals i + asin(n sin(A - asin(sin i / n))) - A within 4e-15 rad, and N-SF66
    totally reflects the h and g lines at its second face (n_h sin 30 deg > 1: no symmetric passage of h); the h - r
    spread (F - C for N-SF66) is the design's."""
    g = R.Material(mat)
    A = math.radians(60.0)
    sc = R.Scene(R.prism(R.Pose(), 60.0, 30.0, 20.0, g))
    f1 = sc.surfaces[0]
    w = f1.pose.matrix[:, 2]  # the first face's inward normal

    def run(i1, lam):
        d = R.rotation((1.0, 0.0, 0.0), -i1) @ w  # meets the first face at i1, leaves through the second
        r = R.trace_scene(sc, lam, [f1.pose.origin - 50 * d], [d], split=False)
        out = np.flatnonzero(r.escaping)
        assert len(out) == 1
        return d, r, out[0]

    nd = g.n(LINES["d"])
    i_d = math.asin(nd * math.sin(A / 2))
    dev = {}
    for k, lam in LINES.items():
        n = g.n(lam)
        if n * math.sin(A / 2) < 1:
            d, r, o = run(math.asin(n * math.sin(A / 2)), lam)
            assert [s for s, _ in r.path(o)] == [-1, 0, 1]
            assert _deviation(d, r.D[o]) == pytest.approx(2 * math.asin(n * math.sin(A / 2)) - A, abs=4e-15)
        d, r, o = run(i_d, lam)
        arg = n * math.sin(A - math.asin(math.sin(i_d) / n))
        if arg >= 1:
            assert mat == "schott_n_sf66" and k in ("h", "g")  # the design: h and g at d's incidence
            assert r.path(o)[2] == (1, "tir")  # totally reflected inside at the second face
            continue
        assert [s for s, _ in r.path(o)] == [-1, 0, 1]
        dev[k] = _deviation(d, r.D[o])
        assert dev[k] == pytest.approx(i_d + math.asin(arg) - A, abs=4e-15)
    spread = {"sio2_malitson": 1.218, "schott_n_bk7": 1.537, "schott_n_f2": 3.873, "schott_n_sf11": 10.249}
    if mat in spread:
        assert math.degrees(dev["h"] - dev["r"]) == pytest.approx(spread[mat], abs=5e-4)
    else:
        assert math.degrees(dev["F"] - dev["C"]) == pytest.approx(11.639, abs=5e-4)


@pytest.mark.parametrize("tilt", [0.0, 10.0, 45.0, 70.0])
def test_a_plates_lateral_shift(tilt):
    """A 6 mm N-BK7 plate turned by ``tilt`` about x: the forward ray comes out parallel to itself, shifted by
    t sin(i - r) / cos(r) (to 1e-13 mm), with the optical path n t / cos(r) + the air (to 1e-12 mm)."""
    lam = 550.0
    n = BK7.n(lam)
    pose = R.Pose.rotated((0.0, 3.0, 0.0), rx=tilt)
    sc = R.Scene(R.plate(pose, 6.0, 25.0, BK7))
    r = R.trace_scene(sc, lam, [[0.0, 0.0, -40.0]], [[0.0, 0.0, 1.0]], split=False)
    o = np.flatnonzero(r.escaping)[0]
    i = math.radians(tilt)
    t = math.asin(math.sin(i) / n)
    assert np.max(np.abs(r.D[o] - [0.0, 0.0, 1.0])) < 4e-15
    shift = math.hypot(r.P0[o, 0], r.P0[o, 1])  # the ray's distance from the z axis
    assert shift == pytest.approx(6.0 * math.sin(i - t) / math.cos(t), abs=1e-13)
    z_out = r.P0[o, 2]
    assert r.opl0[o] - (z_out + 40.0) == pytest.approx(6.0 * (n / math.cos(t) - math.cos(i - t) / math.cos(t)),
                                                         abs=1e-12)


@pytest.mark.parametrize("adeg", [5.0, 10.0, 20.0])
def test_coddingtons_foci_of_a_tilted_spherical_mirror(adeg):
    """A concave sphere R = 200 mm turned by a about x, a parallel beam along z, the stop at the mirror (design
    §3.2, (M)): thin fans in the plane of incidence and normal to it converge at f cos a and f / cos a from the
    vertex (Coddington's equations of a mirror), within 1e-8 mm for fans of +-0.001 mm (the fans' own error falls as
    their width squared, 1.3e-5 mm at 0.1 mm); the design's 99.6195 / 100.3820, 98.4808 / 101.5427, 93.9693 /
    106.4178 mm."""
    sc = R.Scene([R.PosedSurface(R.Quadric(-200.0), R.Pose.rotated(rx=adeg), R.Circle(25.4), "mirror")])

    def focus(eps, plane):
        P = np.zeros((2, 3))
        P[:, 2] = -50.0
        P[:, 1 if plane == "t" else 0] = [-eps, eps]
        r = R.trace_scene(sc, 550.0, P, [[0.0, 0.0, 1.0]] * 2)
        e = r.escaping
        (p1, p2), (q1, q2) = r.P0[e], r.D[e]
        st = np.linalg.lstsq(np.stack([q1, -q2], 1), p2 - p1, rcond=None)[0]
        return float(np.linalg.norm(0.5 * (p1 + st[0] * q1 + p2 + st[1] * q2)))

    a = math.radians(adeg)
    ft, fs = focus(1e-3, "t"), focus(1e-3, "s")
    assert ft == pytest.approx(100.0 * math.cos(a), abs=1e-8)
    assert fs == pytest.approx(100.0 / math.cos(a), abs=1e-8)
    design = {5.0: (99.6195, 100.3820), 10.0: (98.4808, 101.5427), 20.0: (93.9693, 106.4178)}[adeg]
    assert (round(ft, 4), round(fs, 4)) == design
    assert abs(focus(0.1, "t") - 100.0 * math.cos(a)) == pytest.approx(1.3e-5, rel=0.5)


def test_the_concave_spheres_aberration_and_the_paraboloids_focus():
    """On axis (design (M)): the exact rays of the sphere cross the axis |R|/(2 cos u) - |R|/2 nearer the mirror
    (sin u = h/|R|) within 1e-12 mm — the design's 0.0313, 0.504, 0.816 mm at 5, 20, 25.4 mm; the paraboloid's within
    1e-12 mm of its focus; the mirror decentred by 7 mm and its beam with it: the same numbers."""
    for dx in (0.0, 7.0):
        for K in (0.0, -1.0):
            sc = R.Scene([R.PosedSurface(R.Quadric(-200.0, K), R.Pose((dx, 0.0, 0.0)), R.Circle(25.4), "mirror")])
            hs = np.array([0.5, 5.0, 20.0, 25.0, 25.4])
            P = np.column_stack([np.full(5, dx), hs, np.full(5, -50.0)])
            r = R.trace_scene(sc, 550.0, P, [[0.0, 0.0, 1.0]] * 5)
            e = r.escaping
            zc = r.P0[e, 2] - r.P0[e, 1] / r.D[e, 1] * r.D[e, 2]
            shift = 100.0 + zc
            ref = 100.0 / np.cos(np.arcsin(hs / 200.0)) - 100.0 if K == 0.0 else np.zeros(5)
            assert np.max(np.abs(shift - ref)) < 1e-12
            if K == 0.0:  # the design's digits at 5, 20 and 25.4 mm, read off the traced rays
                assert (round(shift[1], 4), round(shift[2], 3), round(shift[4], 3)) == (0.0313, 0.504, 0.816)


def test_coatings_against_interfaces_stack():
    """The vectorised reflection of a coated metal against ``interfaces.stack`` (s, p, the complex r) at random
    angles: bare aluminium, silver and gold, aluminium under 95 nm of SiO2 film and silver under MgF2 + SiO2 films,
    from air and from N-BK7 (a back-silvered mirror); within 1e-13."""
    rng = np.random.default_rng(5)
    th = rng.uniform(0.0, 1.5, 40)
    sio2, mgf2 = R.Material("sio2_film_gao"), R.Material("mgf2_film_rodriguez")
    cases = [(R.Coating(AL), R.AIR), (R.Coating(AG), BK7), (R.Coating(AU), R.AIR),
             (R.Coating(AL, ((sio2, 95.0),)), R.AIR), (R.Coating(AG, ((mgf2, 120.0), (sio2, 40.0))), R.AIR)]
    for lam in (450.0, 550.0, 650.0):
        for coat, inc in cases:
            n0 = inc.n(lam)
            rs, rp = coat.r(n0, np.sin(th) ** 2, lam)
            ns = [n0] + [complex(m.n(lam), m.kappa(lam)) for m, _ in coat.layers] + \
                [complex(coat.metal.n(lam), coat.metal.kappa(lam))]
            ds = [d for _, d in coat.layers]
            for k, a in enumerate(th):
                assert abs(rs[k] - IF.stack(ns, ds, lam, a, "s")["r"]) < 1e-13
                assert abs(rp[k] - IF.stack(ns, ds, lam, a, "p")["r"]) < 1e-13


def test_metal_mirrors_reflect_the_designs_fractions():
    """A ray reflected once by a bare metal mirror carries |r|^2 (the mean of its two fields): the design's (R)
    numbers — aluminium 92.21 / 91.57 / 90.57 %, silver 98.02 / 98.30 / 98.98 %, gold 40.83 / 79.23 / 95.87 % at
    normal incidence; 91.17 % (s 93.99, p 88.35), 98.23 %, 79.07 % at 45 degrees and 550 nm — and the ledger books the
    rest as the mirror's absorption; an ideal mirror reflects all and is flagged an idealisation."""
    ref0 = {"al_rakic": (92.21, 91.57, 90.57), "ag_johnson_christy": (98.02, 98.30, 98.98),
            "au_johnson_christy": (40.83, 79.23, 95.87)}
    ref45 = {"al_rakic": 91.17, "ag_johnson_christy": 98.23, "au_johnson_christy": 79.07}
    for mat, vals in ref0.items():
        coat = R.Coating(R.Material(mat))
        for lam, v in zip((450.0, 550.0, 650.0), vals):
            sc = R.Scene([R.PosedSurface(R.Quadric(), R.Pose(), R.Circle(10.0), "mirror", coating=coat)])
            r = R.trace_scene(sc, lam, [[0.0, 0.0, -5.0]], [[0.0, 0.0, 1.0]])
            o = np.flatnonzero(r.escaping)[0]
            assert round(100 * r.power0[o], 2) == v
            assert r.ledger["mirror"] == pytest.approx(1 - r.power0[o], abs=1e-15)
        sc = R.Scene([R.PosedSurface(R.Quadric(), R.Pose.rotated(rx=45.0), R.Circle(10.0), "mirror", coating=coat)])
        r = R.trace_scene(sc, 550.0, [[0.0, 0.0, -5.0]], [[0.0, 0.0, 1.0]])
        assert round(100 * r.power0[np.flatnonzero(r.escaping)[0]], 2) == ref45[mat]
    # s and p apart: a field along x (normal to the plane of incidence y-z) and one along y
    sc = R.Scene([R.PosedSurface(R.Quadric(), R.Pose.rotated(rx=45.0), R.Circle(10.0), "mirror",
                                 coating=R.Coating(AL))])
    E = np.array([[[1.0, 0.0, 0.0], [1.0, 0.0, 0.0]], [[0.0, 1.0, 0.0], [0.0, 1.0, 0.0]]])
    r = R.trace_scene(sc, 550.0, [[0.0, 0.0, -5.0]] * 2, [[0.0, 0.0, 1.0]] * 2, fields=E)
    e = r.escaping
    assert np.round(100 * r.power0[e], 2).tolist() == [93.99, 88.35]
    ideal = R.Scene([R.PosedSurface(R.Quadric(), R.Pose.rotated(rx=45.0), R.Circle(10.0), "mirror", name="m")])
    assert ideal.idealisations == ["m"]
    r = R.trace_scene(ideal, 550.0, [[0.0, 0.0, -5.0]], [[0.0, 0.0, 1.0]])
    assert r.power0[r.escaping][0] == pytest.approx(1.0, abs=1e-15)
    assert r.ledger["mirror"] == pytest.approx(0, abs=1e-15)


def test_the_back_silvered_mirrors_double_image():
    """A back-silvered N-BK7 plate 4 mm thick at 45 degrees (design §3.2, (R); N-BK7 the stand-in glass): the front
    surface's reflection 5.28 %, the silver's through the glass 87.62 %, the next ghost 4.195 %, the beams 2.977 mm
    apart (2 t tan(r) cos(i)); the closed forms of the design's script (Fresnel with the real index, the silver behind
    the glass, the bulk factor of the double path) within 1e-12; the ledger closes."""
    lam = 550.0
    ag = R.Coating(AG)
    sc = R.Scene(R.plate(R.Pose.rotated(rx=-45.0), 4.0, 30.0, BK7, back="mirror", coating=ag))
    r = R.trace_scene(sc, lam, [[0.0, 0.0, -20.0]], [[0.0, 0.0, 1.0]], floor=1e-9)
    e = np.flatnonzero(r.escaping)
    paths = {tuple(s for s, _ in r.path(k)): k for k in e}
    front, main, ghost = paths[(-1, 0)], paths[(-1, 0, 1, 0)], paths[(-1, 0, 1, 0, 1, 0)]
    ng = BK7.n(lam)
    nag = complex(AG.n(lam), AG.kappa(lam))
    ti = math.radians(45.0)
    tt = math.asin(math.sin(ti) / ng)
    ref = {}
    for pol in ("s", "p"):
        Rf = IF.fresnel(1.0, ng, ti, pol)[2]
        Rag = IF.fresnel(ng, nag, tt, pol)[2]
        Rb = IF.fresnel(ng, 1.0, tt, pol)[2]
        tau = math.exp(-4 * math.pi * BK7.kappa(lam) * (2 * 4.0 / math.cos(tt)) * 1e6 / lam)
        ref[pol] = (Rf, (1 - Rf) * Rag * tau * (1 - Rb), (1 - Rf) * Rag * tau * Rb * Rag * tau * (1 - Rb))
    for k, j in ((front, 0), (main, 1), (ghost, 2)):
        assert r.power0[k] == pytest.approx(0.5 * (ref["s"][j] + ref["p"][j]), abs=1e-12)
    assert [round(100 * r.power0[k], 3) for k in (front, main, ghost)] == [5.284, 87.621, 4.195]
    gap = abs(r.P0[main, 2] - r.P0[front, 2])  # the beams leave along -y: their distance is in z
    assert gap == pytest.approx(2 * 4.0 * math.tan(tt) * math.cos(ti), abs=1e-12)
    assert round(gap, 3) == 2.977
    assert abs(r.ledger["balance"]) < 1e-15 and r.ledger["mirror"] > 0.02


def _flask(nw, ng, Ri=40.0, Ro=41.5):
    return R.Scene([R.sphere((0, 0, 0), Ro, inside=ng, outside=R.AIR, name="glass-air"),
                    R.sphere((0, 0, 0), Ri, inside=nw, outside=ng, name="water-glass")])


def _shell_deviation(b, nw, ng, Ri, Ro, where):
    th = lambda n, r: math.asin(b / (n * r))  # noqa: E731
    a_o, g_o, g_i, w_i = th(1.0, Ro), th(ng, Ro), th(ng, Ri), th(nw, Ri)
    D = 2 * (a_o - g_o) + 2 * (g_i - w_i)
    D += math.pi - 2 * w_i if where == "inner" else 2 * (g_i - w_i) + math.pi - 2 * g_o
    return abs(math.atan2(math.sin(D), math.cos(D)))


def test_a_flasks_concentric_shells_against_the_closed_form():
    """A round flask (water at 20 C by IAPWS R9-97 in a glass wall of n = 1.473, constant: the design's *estimate*):
    the rays reflected once inside at the water-glass or at the glass-air surface leave at the deviation of the
    closed-form sum over the five or seven interfaces (design (B)) within 2e-14 rad for every impact parameter; the
    minimum deviations reproduce the design's bows 46.132 and 42.946 deg at 550 nm (the drop's 41.834 deg, by
    Descartes, for the wall -> 0)."""
    lam = 550.0
    nw = R.Constant(float(data.water_index(lam, 20.0)), name="water")
    ng = R.Constant(1.473, name="glass")
    sc = _flask(nw, ng)
    bs = np.linspace(5.0, 39.5, 70)
    P = np.column_stack([np.zeros_like(bs), bs, np.full_like(bs, -100.0)])
    r = R.trace_scene(sc, lam, P, [[0.0, 0.0, 1.0]] * len(bs), floor=0.0, max_events=12)
    seq = {"inner": [-1, 0, 1, 1, 1, 0], "outer": [-1, 0, 1, 1, 0, 1, 1, 0]}
    found = {"inner": 0, "outer": 0}
    for k in np.flatnonzero(r.escaping):
        path = r.path(k)
        for where, s in seq.items():
            if [p for p, _ in path] == s and sum(a in ("reflect", "tir") for _, a in path) == 1 and \
                    (where == "outer") == (path[4][1] == "reflect"):
                b = bs[r.origin[k]]
                assert _deviation(np.array([0.0, 0.0, 1.0]), r.D[k]) == pytest.approx(
                    _shell_deviation(b, nw.n(lam), 1.473, 40.0, 41.5, where), abs=2e-14)
                found[where] += 1
    assert found == {"inner": 70, "outer": 70}

    def bow(where, Ro=41.5):
        from scipy.optimize import minimize_scalar
        f = lambda b: _shell_deviation(b, nw.n(lam), 1.473, 40.0, Ro, where)  # noqa: E731
        return 180.0 - math.degrees(minimize_scalar(f, bounds=(20.0, 39.9), method="bounded",
                                                    options={"xatol": 1e-10}).fun)

    assert round(bow("inner"), 3) == 46.132 and round(bow("outer"), 3) == 42.946
    drop = 180 - math.degrees(rainbow.descartes(nw.n(lam), 2)["theta"])
    assert round(drop, 3) == 41.834 and bow("inner", 40.0 + 1e-7) == pytest.approx(drop, abs=1e-5)


def test_the_carried_fields_satisfy_the_boundary_conditions_at_a_tilted_sphere():
    """A tilted, decentred N-SF11 sphere (the posed normals): for random skew rays and both carried fields the
    incident and reflected tangential E and H equal the transmitted ones (to 1e-13) with the transmitted field
    unscaled from its power factor; the two children's power is the parent's (to 1e-14)."""
    lam = 587.56
    n = SF11.n(lam)
    pose = R.Pose((2.0, -3.0, 1.0), (0.2, -0.1, 1.0))
    sc = R.Scene([R.PosedSurface(R.Quadric(40.0), pose, R.Circle(30.0), "refract", R.AIR, SF11)])
    P, D = _skew_bundle(300, 11, z0=-50.0, spread=5.0, reach=15.0)
    r = R.trace_scene(sc, lam, P, D, keep_fields=True, floor=0.0, max_events=2)
    inc = np.flatnonzero((r.gen == 0) & (r.end == R.END_REFRACT))
    assert len(inc) > 250
    kids = {(int(o), int(b)): k for k, o, b in zip(range(len(r.gen)), r.origin, r.born) if r.gen[k] == 1}
    q = pose.to_local(r.P1[inc])
    N = pose.vectors_to_global(np.stack([q[:, 0] / 40, q[:, 1] / 40, (q[:, 2] - 40) / 40], 1))
    for i, k in enumerate(inc):
        t, f = kids[(int(r.origin[k]), R.TRANSMIT)], kids[(int(r.origin[k]), R.REFLECT)]
        cosi = abs(np.dot(N[i], r.D[k]))
        cost = abs(np.dot(N[i], r.D[t]))
        scale = math.sqrt(n * cost / cosi)
        for j in range(2):
            Ei, Er, Et = r.fields0[k, j], r.fields0[f, j], r.fields0[t, j] / scale
            Hi, Hr, Ht = np.cross(r.D[k], Ei), np.cross(r.D[f], Er), n * np.cross(r.D[t], Et)

            def tang(V):
                return V - np.dot(V, N[i]) * N[i]

            assert np.max(np.abs(tang(Ei + Er - Et))) < 1e-13 and np.max(np.abs(tang(Hi + Hr - Ht))) < 1e-13
        assert r.power0[t] + r.power0[f] == pytest.approx(r.power0[k], abs=1e-14)


def test_the_non_sequential_ledger_closes():
    """Fresnel's split down to the floor (design §3.1): the launched power equals the escaped + absorbed (bulk,
    coatings, stops) + dropped (below the floor, truncated) power within 1e-13 of it, for a prism of N-SF11 at
    400 nm (its glass absorbs) with a ground base, the flask, a gold back-silvered plate and a closed glass box of
    many internal reflections; a lower floor follows more light (less dropped)."""
    rng = np.random.default_rng(2)
    m = 400
    P = np.column_stack([rng.uniform(-3, 3, m), rng.uniform(-3, 3, m), np.full(m, -60.0)])
    D = np.column_stack([rng.normal(0, 0.05, m), rng.normal(0, 0.05, m), np.ones(m)])
    scenes = {
        "prism": (R.Scene(R.prism(R.Pose(), 60.0, 30.0, 20.0, SF11, base="stop")), 400.0),
        "flask": (_flask(R.Constant(1.335, name="water"), R.Constant(1.473, name="glass")), 550.0),
        "gold plate": (R.Scene(R.plate(R.Pose.rotated(rx=-30.0), 3.0, 20.0, BK7, back="mirror",
                                       coating=R.Coating(AU))), 500.0),
    }
    for name, (sc, lam) in scenes.items():
        drops = []
        for floor in (1e-3, 1e-7):
            r = R.trace_scene(sc, lam, P, D, floor=floor)
            L = r.ledger
            assert abs(L["balance"]) < 1e-13 * L["launched"], name
            least = {"prism": 0.05, "flask": 0.5, "gold plate": 0.3}[name]
            assert L["mismatch"] == 0.0 and L["escaped"] > least * L["launched"], name
            drops.append(L["floor"] + L["truncated"])
        assert drops[1] < drops[0] or drops[0] == 0.0, name
    assert drops[0] > 0  # the gold plate's chain of ghosts is cut by the floor
    L = R.trace_scene(scenes["prism"][0], 400.0, P, D, floor=1e-7).ledger
    assert L["bulk"] > 1e-4 * L["launched"] and L["stopped"] > 0
    box = R.Scene(R.prism(R.Pose(), 60.0, 30.0, 20.0, BK7, base="refract", ends="refract"))
    r = R.trace_scene(box, 550.0, P, D, floor=1e-12, max_events=40)
    assert abs(r.ledger["balance"]) < 1e-13 * r.ledger["launched"] and r.ledger["floor"] > 0
    r = R.trace_scene(box, 550.0, P, D, floor=1e-12, max_events=6)
    assert abs(r.ledger["balance"]) < 1e-13 * r.ledger["launched"] and r.ledger["truncated"] > 0
    assert r.gen.max() == 5


def test_split_false_is_the_forward_path_and_books_the_reflections():
    """``split=False``: one ray per launched ray (transmitted at every refracting surface); the reflected light is
    booked as ``unsplit`` and equals what the split trace's reflected children carry at their birth."""
    sc = R.Scene(R.plate(R.Pose.rotated(rx=20.0), 5.0, 20.0, BK7))
    P, D = _skew_bundle(200, 4, z0=-30.0, spread=2.0, reach=4.0)
    a = R.trace_scene(sc, 550.0, P, D, split=False)
    assert np.bincount(a.origin).max() == 3 and a.ledger["unsplit"] > 0
    b = R.trace_scene(sc, 550.0, P, D, floor=0.0, max_events=3)
    born_r = (b.born == R.REFLECT) & (b.n_fresnel == 1) & np.isin(b.parent, np.flatnonzero(b.n_fresnel == 0))
    assert a.ledger["unsplit"] == pytest.approx(b.power0[born_r].sum(), rel=1e-13)


def test_media_mismatch_stops_and_is_booked():
    """A glass block whose second face says it borders water while the ray is in N-BK7: the ray stops there, booked
    as ``mismatch`` (a scene to fix), and the ledger still closes."""
    water = R.Constant(1.333, name="water")
    s1 = R.surface((0, 0, 0), before=R.AIR, after=BK7, aperture=R.Circle(10.0))
    s2 = R.surface((0, 0, 5.0), before=water, after=R.AIR, aperture=R.Circle(10.0))
    r = R.trace_scene(R.Scene([s1, s2]), 550.0, [[0, 0, -5.0]], [[0, 0, 1.0]])
    assert r.ledger["mismatch"] > 0.9 and abs(r.ledger["balance"]) < 1e-15
    assert R.END_MISMATCH in r.end.tolist()


def test_posed_refusals_and_inputs():
    """A posed sphere smaller than its aperture is refused (``rays.radius_small``); a degenerate pose, a refracting
    surface without its media, an aperture on a whole sphere, a coating on a lens and an unknown side are errors."""
    with pytest.raises(ValueError) as e:
        R.PosedSurface(R.Quadric(20.0), R.Pose.rotated(rx=5.0), R.Circle(25.0), "mirror")
    assert code_of(e.value) == "rays.radius_small"
    for bad in (lambda: R.Pose((0, 0, 0), (0, 0, 0)), lambda: R.Pose((0, 0, 0), (0, 1, 0), (0, 2, 0)),
                lambda: R.PosedSurface(R.Quadric(), kind="refract", minus=R.AIR),
                lambda: R.PosedSurface(R.Sphere(5.0), aperture=R.Circle(1.0), kind="stop"),
                lambda: R.PosedSurface(R.Quadric(), R.Pose(), R.Circle(1.0), "refract", R.AIR, BK7,
                                       coating=R.Coating(AL)),
                lambda: R.PosedSurface(R.Quadric(), R.Pose(), R.Circle(1.0), "mirror", reflects="up")):
        with pytest.raises(ValueError):
            bad()
    assert R.Pose().trivial and not R.Pose.rotated(rx=1e-9).trivial
    assert R.Polygon(((0, 0), (2, 0), (0, 2))).contains(np.array([0.5, 1.5, 1.0]), np.array([0.5, 1.5, 1.0])).tolist() \
        == [True, False, True]


# --- added by the processing of review R-AB4b-RP (2026-12-22) ------------------------------------------------------
def test_with_an_iris_the_posed_trace_agrees_to_round_off():
    """The conic doublet with an iris between its lenses: the centred trace steps to the iris's plane and on, the
    posed one passes the opening in a single step, so the two agree to round-off, not bit for bit (the module
    docstring; measured 1.8e-15 mm); the iris stops the same rays."""
    S = R.System([R.Lens(0.0, 51.68, -80.0, 9.0, 18.0, SF11, K1=-0.6),
                  R.Surface(12.0, math.inf, 8.0, stop=True, name="iris"),
                  R.Lens(15.0, -60.0, math.inf, 4.0, 18.0, BK7, K1=0.4)])
    P, D = _skew_bundle(4000, 3, reach=9.0)
    c = R.trace(S, 550.0, P, D)
    s = R.trace_scene(R.Scene.from_system(S), 550.0, P, D, split=False)
    leaf = np.flatnonzero(s.escaping)
    o = s.origin[leaf]
    k = c.alive[o]
    assert k.sum() > 1000 and k.sum() == c.alive.sum()  # every ray the centred trace passes leaves the scene
    leaf, o = leaf[k], o[k]
    assert np.max(np.abs(s.P0[leaf] - c.P[o])) < 1e-13 and np.max(np.abs(s.D[leaf] - c.D[o])) < 1e-15
    assert np.max(np.abs(s.opl0[leaf] - c.opl[o])) < 1e-12 and np.max(np.abs(s.gpl0[leaf] - c.gpl[o])) < 1e-12
    assert s.ledger["stopped_by_surface"][2] > 0


def _random_fields(D, rng):
    """Two random elliptical (complex) fields normal to each direction."""
    E = rng.normal(size=(len(D), 2, 3)) + 1j * rng.normal(size=(len(D), 2, 3))
    return E - np.einsum("ikj,ij->ik", E, D)[:, :, None] * D[:, None, :]


def test_an_ideal_mirror_reflects_the_field_as_a_perfect_conductor():
    """An ideal mirror (r_s = -1, r_p = +1 in Born & Wolf's p sign) reflects every field as a perfect conductor:
    E' = -E + 2 (N . E) N and d' = d - 2 (N . d) N, N the surface's normal at the hit point (computed here from the
    shape: a sphere's centre, a paraboloid's gradient), on 400 skew rays with random elliptical fields, at a tilted and
    decentred concave sphere, a tilted and decentred paraboloid and the centred mirror of ``Scene.from_system``;
    within 1e-13."""
    rng = np.random.default_rng(21)
    sph = R.PosedSurface(R.Quadric(-150.0), R.Pose((3.0, -2.0, 0.5), (0.15, 0.1, 1.0)), R.Circle(25.0), "mirror")
    par = R.PosedSurface(R.Quadric(-150.0, -1.0), R.Pose((-4.0, 1.0, 0.0), (-0.1, 0.2, 1.0)), R.Circle(25.0),
                         "mirror")
    cen = R.Scene.from_system(SYSTEMS["concave mirror"]).surfaces[0]
    for srf in (sph, par, cen):
        P, D = _skew_bundle(400, 22, z0=-80.0, spread=5.0, reach=15.0)
        E0 = _random_fields(D, rng)
        r = R.trace_scene(R.Scene([srf]), 550.0, P, D, fields=E0, keep_fields=True)
        kid = np.flatnonzero(r.born == R.MIRROR_REFLECT)
        assert len(kid) > 300
        pa = r.parent[kid]
        X = r.P1[pa]
        M, v = srf.pose.matrix, srf.pose.origin
        if srf.shape.K == 0.0:  # a sphere: the normal points to its centre (R < 0: at v + R axis)
            N = X - (v + srf.shape.R * M[:, 2])
        else:  # the paraboloid c r^2 = 2 z: grad (c x, c y, -1) in its frame
            q = (X - v) @ M
            N = np.stack([q[:, 0] / srf.shape.R, q[:, 1] / srf.shape.R, -np.ones(len(q))], 1) @ M.T
        N /= np.linalg.norm(N, axis=1)[:, None]
        Di = r.D[pa]
        assert np.max(np.abs(r.D[kid] - (Di - 2 * np.einsum("ij,ij->i", Di, N)[:, None] * N))) < 1e-13
        for j in range(2):
            Ei = r.fields0[pa, j]
            want = -Ei + 2 * np.einsum("ij,ij->i", Ei, N)[:, None] * N
            assert np.max(np.abs(r.fields0[kid, j] - want)) < 1e-13


def _tir_boundary_solve(Ei, D, z, n1, n2):
    """The reflected field of a plane wave of field Ei (3,) and direction D (3,) in a medium n1 at a plane of normal z
    (into the medium n2) under total reflection, by the boundary conditions solved here: tangential E and H = k x E
    continuous, the transmitted wave evanescent, k_z = i sqrt(n1^2 sin^2 i - n2^2) (decaying into n2 in the engine's
    time convention e^{i (k r - w t)}, the one of its n + i kappa and its bulk factor exp(-4 pi kappa L / lam))."""
    ci = float(D @ z)
    x = D - ci * z
    si = float(np.linalg.norm(x))
    x /= si
    y = np.cross(z, x)
    B = np.stack([x, y, z])  # rows: the local axes
    kx = n1 * si
    kz2 = 1j * math.sqrt(kx * kx - n2 * n2)
    ki, kr, kt = np.array([kx, 0, n1 * ci]), np.array([kx, 0, -n1 * ci]), np.array([kx, 0, kz2])
    ei = B @ Ei
    br = [np.array([0, 1, 0]), np.array([ci, 0, si])]  # a basis normal to the reflected wave
    bt = [np.array([0, 1, 0]), np.array([-kz2, 0, kx])]  # and to the evanescent one (k . E = 0)
    A = np.zeros((4, 4), complex)
    rhs = np.zeros(4, complex)
    for c in range(2):  # x and y components
        for m, b in enumerate(br):
            A[c, m] = b[c]
            A[2 + c, m] = np.cross(kr, b)[c]
        for m, b in enumerate(bt):
            A[c, 2 + m] = -b[c]
            A[2 + c, 2 + m] = -np.cross(kt, b)[c]
        rhs[c] = -ei[c]
        rhs[2 + c] = -np.cross(ki, ei)[c]
    a = np.linalg.solve(A, rhs)
    return B.T @ (a[0] * br[0] + a[1] * br[1])


def test_a_total_reflections_fields_against_the_boundary_conditions():
    """A total reflection inside glass (n = 1.51) at a tilted, decentred plane, 60 rays at 42-85 degrees and random
    azimuths with random elliptical fields: the reflected fields equal the boundary-value solution with the
    evanescent wave (``_tir_boundary_solve``) within 1e-13 (the decaying branch fixes the phases' sign); no light is
    transmitted, the power is kept. Two total reflections at Fresnel's rhomb's 54.6 degrees turn light polarised at 45
    degrees to the plane of incidence circular (45 degrees of phase between s and p each): |E . E| / |E|^2 < 1e-3.
    A total reflection is counted in ``n_fresnel`` but is not a partial reflection (``n_partial``)."""
    rng = np.random.default_rng(31)
    glass = R.Constant(1.51, name="rhomb glass")
    pose = R.Pose((1.0, -2.0, 3.0), (0.3, -0.2, 1.0))
    z = pose.matrix[:, 2]
    sc = R.Scene([R.PosedSurface(R.Quadric(), pose, R.Circle(80.0), "refract", glass, R.AIR)])
    m = 60
    inc = rng.uniform(math.radians(42.0), math.radians(85.0), m)
    phi = rng.uniform(0.0, 2 * math.pi, m)
    e1, e2 = pose.matrix[:, 0], pose.matrix[:, 1]
    D = (np.sin(inc) * np.cos(phi))[:, None] * e1 + (np.sin(inc) * np.sin(phi))[:, None] * e2 + np.cos(inc)[:, None] * z
    P = pose.origin + 5.0 * e1 - 20.0 * D
    E0 = _random_fields(D, rng)
    r = R.trace_scene(sc, 550.0, P, D, medium=glass, fields=E0, keep_fields=True, max_events=2)
    kid = np.flatnonzero(r.gen == 1)
    assert len(kid) == m and np.all(r.born[kid] == R.TIR_REFLECT) and not np.any(r.born == R.TRANSMIT)
    assert np.all(r.n_fresnel[kid] == 1) and np.all(r.n_partial[kid] == 0)
    for k in kid:
        pa = r.parent[k]
        for j in range(2):
            want = _tir_boundary_solve(r.fields0[pa, j], r.D[pa], z, 1.51, 1.0)
            assert np.max(np.abs(r.fields0[k, j] - want)) < 1e-13
    assert r.power0[kid] == pytest.approx(r.power0[r.parent[kid]], abs=1e-14)
    # Fresnel's rhomb: two parallel glass-air faces 10 mm apart, the ray between them at 54.6 degrees
    i = math.radians(54.6)
    top = R.PosedSurface(R.Quadric(), R.Pose((0.0, 0.0, 0.0)), R.Circle(80.0), "refract", glass, R.AIR)
    bot = R.PosedSurface(R.Quadric(), R.Pose((0.0, 0.0, -10.0), (0.0, 0.0, -1.0)), R.Circle(80.0), "refract", glass,
                         R.AIR)
    d = np.array([math.sin(i), 0.0, math.cos(i)])
    s_ = np.array([0.0, 1.0, 0.0])
    p_ = np.cross(s_, d)
    E = ((s_ + p_) / math.sqrt(2.0)).astype(complex)
    r = R.trace_scene(R.Scene([top, bot]), 550.0, [[0.0, 0.0, -5.0]], [d], medium=glass, fields=[[E, E]],
                      keep_fields=True, max_events=3)
    two = np.flatnonzero(r.gen == 2)[0]
    assert r.born[two] == R.TIR_REFLECT
    E2 = r.fields0[two, 0]
    assert abs(np.dot(E2, E2)) / np.vdot(E2, E2).real < 1e-3


def test_a_polished_plate_edge_refracts_by_snells_law_about_its_axis():
    """A plate with a polished edge (``plate(edge="refract")``): rays from inside the glass with an axial component
    leave through the cylinder by Snell's law with the cylinder's normal, radial and normal to its axis (computed here
    from the hit point): the tangential components n_1 (d - (d . N) N) = n_2 (d' - (d' . N) N) within 1e-14."""
    rng = np.random.default_rng(41)
    sc = R.Scene(R.plate(R.Pose.rotated((1.0, 2.0, 0.0), rx=15.0, ry=-10.0), 6.0, 10.0, BK7, edge="refract"))
    pose = R.Pose.rotated((1.0, 2.0, 0.0), rx=15.0, ry=-10.0)
    M, v = pose.matrix, pose.origin
    m = 300
    th = rng.uniform(0.0, 2 * math.pi, m)
    Dl = np.column_stack([np.cos(th), np.sin(th), rng.uniform(-0.15, 0.15, m)])
    Dl /= np.linalg.norm(Dl, axis=1)[:, None]
    Pl = np.column_stack([rng.uniform(-2, 2, m), rng.uniform(-2, 2, m), np.full(m, 3.0)])
    r = R.trace_scene(sc, 550.0, v + Pl @ M.T, Dl @ M.T, medium=BK7, split=False, max_events=2)
    out = np.flatnonzero((r.gen == 1) & (r.born == R.TRANSMIT))
    pa = r.parent[out]
    assert len(out) > 250 and np.all(r.surface[pa] == 2)
    q = (r.P1[pa] - v) @ M
    N = np.column_stack([q[:, 0], q[:, 1], np.zeros(len(q))]) @ M.T
    N /= np.linalg.norm(N, axis=1)[:, None]
    n1, n2 = BK7.n(550.0), 1.0
    d1, d2 = r.D[pa], r.D[out]
    t1 = n1 * (d1 - np.einsum("ij,ij->i", d1, N)[:, None] * N)
    t2 = n2 * (d2 - np.einsum("ij,ij->i", d2, N)[:, None] * N)
    assert np.max(np.abs(t1 - t2)) < 1e-14
    assert np.all(np.einsum("ij,ij->i", d2, N) > 0)


def test_a_mirrors_back_absorbs():
    """A one-sided mirror (ideal and coated) reflects the light from its reflecting side and absorbs the light that
    reaches its back: the ray ends there (``END_BACK``), with no child, booked in ``stopped`` (per surface)."""
    for coat in (None, R.Coating(AL)):
        m = R.PosedSurface(R.Quadric(), R.Pose.rotated((0.0, 0.0, 0.0), rx=20.0), R.Circle(10.0), "mirror",
                           coating=coat, reflects="minus")
        sc = R.Scene([m])
        r = R.trace_scene(sc, 550.0, [[0.0, 0.0, 5.0]], [[0.0, 0.0, -1.0]])  # from the plus side: the back
        assert len(r.gen) == 1 and r.end[0] == R.END_BACK
        assert r.ledger["stopped"] == pytest.approx(1.0, abs=1e-15)
        assert r.ledger["stopped_by_surface"][0] == pytest.approx(1.0, abs=1e-15) and r.ledger["escaped"] == 0.0
        r = R.trace_scene(sc, 550.0, [[0.0, 0.0, -5.0]], [[0.0, 0.0, 1.0]])  # from the minus side: reflected
        assert r.end[0] == R.END_MIRROR and r.born[1] == R.MIRROR_REFLECT and r.ledger["stopped"] == 0.0


def test_the_floor_ends_a_chain_between_metal_mirrors():
    """Two facing gold mirrors 10 mm apart and one ray between them at normal incidence (500 nm: R = |r|^2 from the
    coating): with ``split`` the chain stops at the first reflection whose power R^k falls below the floor (the
    floor applies to a mirror's child as to Fresnel's), booked as ``floor``, nothing ``truncated``; the ledger
    closes."""
    au = R.Coating(AU)
    sc = R.Scene([R.PosedSurface(R.Quadric(), R.Pose((0.0, 0.0, 0.0)), R.Circle(10.0), "mirror", coating=au,
                                 reflects="plus"),
                  R.PosedSurface(R.Quadric(), R.Pose((0.0, 0.0, 10.0)), R.Circle(10.0), "mirror", coating=au,
                                 reflects="minus")])
    Rn = abs(au.r(1.0, np.array([0.0]), 500.0)[0][0]) ** 2
    assert 0.3 < Rn < 0.6
    for floor in (1e-3, 1e-6):
        k = 1
        while Rn ** k >= floor:
            k += 1
        r = R.trace_scene(sc, 500.0, [[0.0, 0.0, 5.0]], [[0.0, 0.0, 1.0]], floor=floor)
        assert len(r.gen) == k and r.n_mirror.max() == k - 1
        assert r.ledger["floor"] == pytest.approx(Rn ** k, rel=1e-10) and r.ledger["truncated"] == 0.0
        assert abs(r.ledger["balance"]) < 1e-15
    r = R.trace_scene(sc, 500.0, [[0.0, 0.0, 5.0]], [[0.0, 0.0, 1.0]], split=False, max_events=64)
    assert len(r.gen) == 64 and r.ledger["truncated"] > 0  # the forward path: no floor (``split`` only)


def test_a_coating_at_grazing_incidence():
    """At exactly grazing incidence r_s = r_p = -1 (the limit; the p admittance diverges there), continuous with the
    angles below it: no NaN reaches a ray's fields."""
    for coat in (R.Coating(AL), R.Coating(AG, ((R.Material("mgf2_film_rodriguez"), 120.0),))):
        rs, rp = coat.r(1.0, np.array([1.0, 1.0 - 1e-12, 0.5]), 550.0)
        assert rs[0] == -1.0 and rp[0] == -1.0
        assert abs(rp[1] + 1.0) < 1e-4 and abs(rs[1] + 1.0) < 1e-4 and np.all(np.isfinite(rp))


def test_the_default_up_turns_continuously_with_the_axis():
    """A pose's default local y is the global y's part normal to the axis: it turns continuously as the axis sweeps
    the y-z plane up to 89.9 degrees from -z (no jump; the review found one at 64 degrees), and only an axis within
    1e-6 of y takes the global x."""
    prev = None
    for a in np.arange(0.0, 89.95, 0.1):
        t = math.radians(a)
        ey = R.Pose((0, 0, 0), (0.0, math.sin(t), -math.cos(t))).matrix[:, 1]
        if prev is not None:
            assert np.linalg.norm(ey - prev) < 0.01, a
        prev = ey
    assert np.allclose(R.Pose((0, 0, 0), (0.0, 1.0, 0.0)).matrix[:, 1], [1.0, 0.0, 0.0])


def test_a_ray_beside_a_prisms_edge_misses_it():
    """A prism's faces end at its edges: a ray parallel to the apex's plane 1 um above the apex edge passes (one
    escaping segment), one 1 um below it enters; a polygon's edge tolerance is round-off (1e-12 of its size)."""
    sc = R.Scene(R.prism(R.Pose(), 60.0, 30.0, 20.0, BK7))
    ya = 2 * 30.0 * math.cos(math.radians(30.0)) / 3  # the apex edge's height above the centroid
    for dy, n_seg in ((1e-3, 1), (-1e-3, None)):
        r = R.trace_scene(sc, 550.0, [[0.0, ya + dy, -50.0]], [[0.0, 0.0, 1.0]], split=False)
        if n_seg == 1:
            assert len(r.gen) == 1 and r.end[0] == R.END_ESCAPE
        else:
            assert r.surface[0] == 0 and len(r.gen) > 1
    sq = R.Polygon(((0.0, 0.0), (10.0, 0.0), (10.0, 10.0), (0.0, 10.0)))
    assert sq.contains(np.array([5.0, 5.0, 5.0]), np.array([-1e-6, -1e-12, 1e-6])).tolist() == [False, True, True]
