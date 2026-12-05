# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""``lfphys.core.optics.rays`` against Optiland 0.6.3 (MIT; EX3 lenses design §4.4, step E-L1).

Compared: real (exact) rays through the design's lenses (§2.4: biconvex N-BK7 R ±100 t 8, plano-convex N-BK7 R 51.68
both ways round, biconcave N-BK7 R ∓100 t 3, biconvex N-SF11, and the biconvex N-BK7 with the biconcave 40 mm behind
it) at the wavelengths 486.1327, 587.5618 and 656.2725 nm, each glass given to both sides as the same binary64 index
(the engine's SCHOTT value at that wavelength: Optiland's ``IdealMaterial``), so that the tracers are compared, not
the glass data. Two families of five rays per case: parallel to the axis at 0.1 … 0.9 of the first semi-diameter in
the meridional plane, and skew rays from the object point (0, 20, z_1 - 300) mm aimed at (0.6 h, 0.8 h) on the first
vertex plane. Rows: the ray's x and y on the plane 100 mm behind the last vertex, its direction cosines L and M after
the last surface, and its optical path from the start to that plane. Optiland traces by its own conic intersection
(numba) and vector refraction; the engine by its quadric roots with a Newton step and its own vector refraction.

Exact reference: the same rays in 40-digit mpmath, intersecting each sphere as |p + t d - C| = |R| (the plane: t
= (z_v - p_z)/d_z) — a third form of the intersection —, refraction in the vector form: eng_err, lib_err.

Tolerance "ray conditioning": each side computes every surface's intersection point and refracted direction with at
most K = 32 roundings per component (the engine: the quadric coefficients, the root, the Newton step, the normal and
the refraction — counted in ``core.optics.rays``; Optiland's conic distance and its vector refraction are of the same
form and length), i.e. exactly for states perturbed by at most K u relative per component after every surface; the
output's error is then at most K u sum_k sum_c |d out / d s_kc| |s_kc| (s_kc the components of position and direction
after surface k; the derivatives taken in mpmath by central differences of 1e-18), plus 4 u |out| for the last step;
the row's tolerance is that bound for both sides added. The design's budget for this comparison was 1e-9 mm; the
derived tolerances are 1e-14 … 1e-12 mm.
"""

from __future__ import annotations

import functools
import math
import warnings

import mpmath as mp
import numpy as np
import pytest

with warnings.catch_warnings():  # numba's pedantic IR warnings on import and first JIT
    warnings.simplefilter("ignore")
    # skipped, with this reason, until the image lfphys-ext carries Optiland's pins (README §4)
    pytest.importorskip("optiland", reason="Optiland 0.6.3 is not installed in this image (README §4: its pins)")
    from optiland import optic
    from optiland.materials import IdealMaterial
    from optiland.rays import RealRays

from lfphys.core.optics import rays as R

from _common import U, Row, check, params

GROUP = "rays (Optiland)"
DPS = 40
K_ROUND = 32
LAMS = (486.1327, 587.5618, 656.2725)
SCREEN = 100.0  # mm behind the last vertex
# (name, [(R, thickness to the next surface, glass or None for air)], semi of the first surface)
CASES = [
    ("biconvex N-BK7", [(100.0, 8.0, "schott_n_bk7"), (-100.0, None, None)], 25.0),
    ("plano-convex, curved side first", [(51.68, 6.0, "schott_n_bk7"), (math.inf, None, None)], 20.0),
    ("plano-convex, flat side first", [(math.inf, 6.0, "schott_n_bk7"), (-51.68, None, None)], 20.0),
    ("biconcave N-BK7", [(-100.0, 3.0, "schott_n_bk7"), (100.0, None, None)], 20.0),
    ("biconvex N-SF11", [(100.0, 8.0, "schott_n_sf11"), (-100.0, None, None)], 25.0),
    ("biconvex and biconcave 40 mm behind", [(100.0, 8.0, "schott_n_bk7"), (-100.0, 40.0, None),
                                             (-100.0, 3.0, "schott_n_bk7"), (100.0, None, None)], 25.0),
]


def _indices(case, lam):
    return [float(R.Material(g).n(lam)) if g else 1.0 for _, _, g in case[1]]


def _engine(case, lam, P, D):
    z, surfs = 0.0, []
    for (Rr, t, g), n in zip(case[1], _indices(case, lam)):
        surfs.append(R.Surface(z, Rr, case[2], R.Constant(n)))
        z += t or 0.0
    s = R.System(surfs)
    r = R.trace(s, lam, P, D, polarization="sp")
    out = r.to_plane(z + SCREEN)
    return out["P"], r.D, out["opl"], r.alive


def _optiland(case, lam, P, D):
    lens = optic.Optic()
    lens.surfaces.add(index=0, thickness=np.inf)
    for i, ((Rr, t, g), n) in enumerate(zip(case[1], _indices(case, lam))):
        mat = IdealMaterial(n=n) if g else "air"
        lens.surfaces.add(index=i + 1, thickness=SCREEN if t is None else t, radius=Rr, is_stop=(i == 0),
                          material=mat)
    lens.surfaces.add(index=len(case[1]) + 1)
    lens.set_aperture(aperture_type="EPD", value=2 * case[2])
    lens.add_field(y=0)
    lens.add_wavelength(value=lam / 1000.0, is_primary=True)
    m = len(P)
    rays = RealRays(P[:, 0].copy(), P[:, 1].copy(), P[:, 2].copy(), D[:, 0].copy(), D[:, 1].copy(), D[:, 2].copy(),
                    np.ones(m), np.full(m, lam / 1000.0))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        lens.surface_group.trace(rays, skip=1)
    Pl = np.stack([np.asarray(rays.x), np.asarray(rays.y), np.asarray(rays.z)], 1)
    Dl = np.stack([np.asarray(rays.L), np.asarray(rays.M), np.asarray(rays.N)], 1)
    return Pl, Dl, np.asarray(rays.opd)


# --- the exact reference ----------------------------------------------------------------------------------------
def _mp_trace(case, lam, p, d, perturb=None, record=None):
    """One ray in mpmath: returns (x, y, L, M, OPL) on the screen. ``perturb`` = (k, c, h): after surface k (k = -1:
    the start) the state's component c (0-2 position, 3-5 direction) is moved by h (the direction then renormalised,
    which leaves the first-order sensitivity to the normalised component). ``record``: a list that receives the state
    (p + d) at the start and after every surface."""
    ns = [mp.mpf(1)] + [mp.mpf(n) for n in _indices(case, lam)]
    p = [mp.mpf(v) for v in p]
    d = [mp.mpf(v) for v in d]
    nd = mp.sqrt(sum(v * v for v in d))
    d = [v / nd for v in d]

    def bump(k):
        nonlocal p, d
        if perturb is not None and perturb[0] == k:
            c, h = perturb[1], perturb[2]
            if c < 3:
                p[c] += h
            else:
                d[c - 3] += h
                nn = mp.sqrt(sum(v * v for v in d))
                d = [v / nn for v in d]
        if record is not None:
            record.append(p + d)

    bump(-1)
    opl, z = mp.mpf(0), mp.mpf(0)
    for k, (Rr, t, _) in enumerate(case[1]):
        n1, n2 = ns[k], ns[k + 1]
        if math.isinf(Rr):
            tt = (z - p[2]) / d[2]
            p = [p[i] + tt * d[i] for i in range(3)]
            N = [mp.mpf(0), mp.mpf(0), mp.mpf(1)]
        else:  # the sphere |p + t d - C| = |R|; its vertex cap: the first root for R > 0, the second for R < 0
            Rm = mp.mpf(Rr)
            C = [mp.mpf(0), mp.mpf(0), z + Rm]
            q = [p[i] - C[i] for i in range(3)]
            b = sum(q[i] * d[i] for i in range(3))
            disc = mp.sqrt(b * b - (sum(v * v for v in q) - Rm * Rm))
            tt = -b - disc if Rm > 0 else -b + disc
            p = [p[i] + tt * d[i] for i in range(3)]
            N = [(p[i] - C[i]) / abs(Rm) for i in range(3)]
        opl += n1 * tt
        ci = sum(N[i] * d[i] for i in range(3))
        if ci < 0:
            N, ci = [-v for v in N], -ci
        mu = n1 / n2
        ct = mp.sqrt(1 - mu * mu * (1 - ci * ci))
        d = [mu * d[i] + (ct - mu * ci) * N[i] for i in range(3)]
        bump(k)
        z += mp.mpf(t or 0.0)
    tt = (z + SCREEN - p[2]) / d[2]
    opl += ns[-1] * tt
    return [p[0] + tt * d[0], p[1] + tt * d[1], d[0], d[1], opl]


@mp.workdps(DPS)
def _bound(case, lam, p, d):
    """The exact outputs and K u sum_k sum_c |d out / d s_kc| |s_kc| + 4 u |out| for the five outputs (module
    docstring)."""
    states = []
    base = _mp_trace(case, lam, p, d, record=states)
    bound = [mp.mpf(0)] * 5
    h = mp.mpf(10) ** -18
    for k in range(-1, len(case[1])):
        s = states[k + 1]
        for c in range(6):
            plus = _mp_trace(case, lam, p, d, (k, c, h))
            minus = _mp_trace(case, lam, p, d, (k, c, -h))
            for o in range(5):
                bound[o] += abs((plus[o] - minus[o]) / (2 * h)) * abs(s[c])
    return base, [float(K_ROUND * U * b + 4 * U * abs(v)) for b, v in zip(bound, base)]


def _rays(case):
    semi = case[2]
    hs = np.array([0.1, 0.3, 0.5, 0.7, 0.9]) * semi
    P1 = np.stack([np.zeros(5), hs, np.full(5, -5.0)], 1)  # before every first surface's rim
    D1 = np.tile([0.0, 0.0, 1.0], (5, 1))
    P2 = np.tile([0.0, 20.0, -300.0], (5, 1))
    D2 = np.stack([0.6 * hs, 0.8 * hs - 20.0, np.full(5, 300.0)], 1)
    D2 /= np.linalg.norm(D2, axis=1)[:, None]
    return [("parallel", P1, D1), ("skew from (0, 20, -300)", P2, D2)]


QUANT = ("x on the screen", "y on the screen", "L", "M", "optical path")


@functools.lru_cache(maxsize=None)
def rows() -> list[Row]:
    out = []
    for case in CASES:
        for lam in LAMS:
            for fam, P, D in _rays(case):
                Pe, De, Oe, alive = _engine(case, lam, P, D)
                assert alive.all()
                Pl, Dl, Ol = _optiland(case, lam, P, D)
                for i in range(len(P)):
                    base, tol = _bound(case, lam, P[i], D[i])
                    eng = [Pe[i, 0], Pe[i, 1], De[i, 0], De[i, 1], Oe[i]]
                    lib = [Pl[i, 0], Pl[i, 1], Dl[i, 0], Dl[i, 1], Ol[i]]
                    for o, q in enumerate(QUANT):
                        if fam == "parallel" and o in (0, 2):
                            continue  # x and L are 0 in the meridional plane on both sides
                        ex = float(base[o])
                        out.append(Row(GROUP, q, f"{case[0]}, {lam:g} nm, {fam}, ray {i + 1}", float(eng[o]),
                                       float(lib[o]), 2 * tol[o], "ray conditioning", abs(float(eng[o]) - ex),
                                       abs(float(lib[o]) - ex)))
    return out


@pytest.mark.parametrize("row", params(rows()))
def test_rays(row):
    check(row)


@mp.workdps(DPS)
def test_reference_against_closed_forms():
    """The mpmath reference: a ray aimed at a sphere's centre of curvature goes on undeviated; a ray along the normal
    of a plane-parallel plate leaves along it with the optical path (start to the plate) + n t + the screen's
    distance."""
    lam = 587.5618
    case = ("sphere", [(50.0, 5.0, "schott_n_bk7"), (math.inf, None, None)], 20.0)
    rec = []
    _mp_trace(case, lam, [0.0, 3.0, -50.0], [0.0, -3.0, 100.0], record=rec)
    assert max(abs(a - b) for a, b in zip(rec[0][3:], rec[1][3:])) < mp.mpf(10) ** -35
    plate = ("plate", [(math.inf, 7.0, "schott_n_bk7"), (math.inf, None, None)], 20.0)
    n = mp.mpf(R.Material("schott_n_bk7").n(lam))
    out = _mp_trace(plate, lam, [0.0, 1.0, -2.0], [0.0, 0.0, 1.0])
    assert abs(out[3]) < mp.mpf(10) ** -35 and abs(out[4] - (2 + n * 7 + SCREEN)) < mp.mpf(10) ** -30
