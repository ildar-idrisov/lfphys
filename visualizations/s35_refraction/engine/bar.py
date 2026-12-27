# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The S-shaped acrylic bar as a light guide (design ``lfphys/sources/explore_AB3_2026-12-25_design.md`` §S35.5, Explore
4 and Watch 2): 220 × 20 × 20 mm, two arcs of 90 mm (assumed: the maker prints no radius) turning by 60°, straight ends;
polished all round, its sides in the air or in water, its two ends dry. The light is parallel, 635 nm, in the plane of
the bends. The engine's non-sequential trace follows every ray, the ones that leave the bar and come back into it
through the water too.

The light at the far end is told apart: **guided all the way** (every piece of its path inside the bar) and **come back**
(it left the bar and entered it again). The acrylic's own absorption is not known (its source gives none): every share is
an upper bound.

Coordinates: x along the bar's straight ends, z across, the bar's axis from (0, 0); mm.
"""

from __future__ import annotations

import math
from functools import lru_cache

import numpy as np

from lfphys.core.constants import C
from lfphys.core.optics import light_guide as LG
from lfphys.core.optics import rays as R

from . import kit as K

HALF, LENGTH, ARC, PSI = 10.0, 220.0, 90.0, 60.0  # mm, mm, mm, degrees
SPOT = 2.0  # mm: the narrow light
FLOOR = 1e-4  # of a launched ray's light: a ray fainter than this is not followed (its sum is in the ledger)
EVENTS = 200
N_RAYS = {"whole": 401, "spot": 101}
N_DRAWN = {"whole": 9, "spot": 3}
C_MM_NS = C * 1e-6  # mm of vacuum per ns


def _u(f: float) -> np.ndarray:
    return np.array([math.sin(math.radians(f)), 0.0, math.cos(math.radians(f))])


def shape(arc: float = ARC) -> dict:
    """The bar's plan: the straight ends' length, the arcs' centres and angles, the far end's height, the axis's
    length."""
    end = 0.5 * (LENGTH - 2 * arc * math.sin(math.radians(PSI)))
    if end < 1:
        raise ValueError("the arcs do not fit the bar's length")
    c1 = np.array([end, 0.0, arc])
    fe = 180.0 - PSI
    c2 = c1 + 2 * arc * _u(fe)
    return {"end": end, "c1": c1, "c2": c2, "fe": fe, "z2": float(c2[2] + arc),
            "path": 2 * end + 2 * arc * math.radians(PSI)}


@lru_cache(maxsize=8)
def scene(around: str, arc: float = ARC) -> R.Scene:
    """The bar's surfaces: the flat ends (dry), the walls and the arcs between the acrylic and what is ``around``."""
    g, out, s = K.ACRYLIC, R.AIR if around == "air" else K.WATER, shape(arc)
    faces = []

    def walls(x0, z0, x1):
        for k in (-1.0, 1.0):
            z = z0 + k * HALF
            faces.append(R.flat_face([(x0, -HALF, z), (x1, -HALF, z), (x1, HALF, z), (x0, HALF, z)], (0, 0, -k),
                                     inside=g, outside=out, name=f"wall{k:+.0f}@{x0:.0f}"))

    def bend(c, f0, f1, name):
        pose = R.Pose(tuple(c), (0.0, 1.0, 0.0), (1.0, 0.0, 0.0))
        for radius, a, b, side in ((arc + HALF, g, out, ":outer"), (arc - HALF, out, g, ":inner")):
            faces.append(R.PosedSurface(R.Cylinder(radius, HALF, (f0, f1)), pose, None, "refract", a, b,
                                        name=name + side))

    walls(0.0, 0.0, s["end"])
    bend(s["c1"], s["fe"], 180.0, "arc1")
    bend(s["c2"], s["fe"] + 180.0, 360.0, "arc2")
    walls(LENGTH - s["end"], s["z2"], LENGTH)
    for x, z, nx, nm in ((0.0, 0.0, 1.0, "in"), (LENGTH, s["z2"], -1.0, "out")):
        faces.append(R.flat_face([(x, -HALF, z - HALF), (x, HALF, z - HALF), (x, HALF, z + HALF), (x, -HALF, z + HALF)],
                                 (nx, 0, 0), inside=g, outside=R.AIR, name=nm))
    return R.Scene(faces)


BEFORE = 5.0  # mm: how far before the near end the light starts


def _light(lit: str, n: int, thetas, before: float = BEFORE) -> tuple[np.ndarray, np.ndarray]:
    """Parallel light at the angles ``thetas`` to the bar's axis on the whole near end or on 2 mm in its middle."""
    a = np.radians(np.atleast_1d(np.asarray(thetas, float)))
    w = 2 * HALF if lit == "whole" else SPOT
    z = ((np.arange(n) + 0.5) / n - 0.5) * w
    D = np.stack([np.cos(a), 0 * a, np.sin(a)], 1)
    P = np.stack([0 * z, 0 * z, z], 1)[None, :, :] - before * D[:, None, :]
    return P.reshape(-1, 3), np.repeat(D, n, 0)


def _far(r, sc) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The segments that leave through the far end, how many times the light of each crossed a face between the two
    ends (0: it never left the bar), and its reflections."""
    names = [s.name for s in sc.surfaces]
    out = names.index("out")
    crossed = np.zeros(len(r.parent), np.int64)
    for g in range(1, int(r.gen.max()) + 1):
        k = np.flatnonzero(r.gen == g)
        crossed[k] = crossed[r.parent[k]] + (r.born[k] == 1)
    by = np.where(r.parent >= 0, r.surface[r.parent], -1)
    k = np.flatnonzero(r.escaping & (by == out) & (r.born == 1) & (r.D[:, 0] > 0))
    return k, crossed[k] - 2, r.n_fresnel[k]


def point(around: str, lit: str, thetas, arc: float = ARC) -> dict:
    """The bar at every angle of the light (degrees to its axis, + towards the first arc's centre): ``end`` (the share
    of the light on the near end that leaves through the far one), ``guided`` (of it, never outside), ``back`` (come
    back through what is around), ``sides`` (out through the sides), ``near`` (back out of the near end or off it),
    ``bounces`` (reflections on the way of the guided light, the mean; NaN where none arrives), ``spread`` (ps: how
    much later than its first 5 % the last 5 % of the light arrives; ``early``, ``late``: when these arrive at the far
    end, as a group path (mm) counted from the moment the light's plane front passes the middle of the near end), the
    drawn rays."""
    sc, m = scene(around, arc), N_RAYS[lit]
    thetas = np.asarray(thetas, float)
    n = len(thetas)
    out = {k: np.zeros(n) for k in ("end", "guided", "near", "sides")}
    out["bounces"], out["spread"], out["early"], out["late"] = (np.full(n, np.nan) for _ in range(4))
    s, gap, floor = shape(arc), 0.0, 0.0
    first = [i for i, x in enumerate(sc.surfaces) if x.name == "in"][0]
    for i, th in enumerate(thetas):
        P, D = _light(lit, m, th)
        r = R.trace_scene(sc, K.LASER, P, D, floor=FLOOR, max_events=EVENTS)
        gap = max(gap, abs(r.ledger["balance"]) / m)
        floor = max(floor, (r.ledger["floor"] + r.ledger["truncated"]) / m)
        k, crossed, bounces = _far(r, sc)
        w = r.power0[k] / m
        own = crossed == 0
        out["end"][i], out["guided"][i] = w.sum(), w[own].sum()
        if own.any():
            out["bounces"][i] = float(w[own] @ bounces[own] / w[own].sum())
        if len(k):  # the plane front that passes the near end's middle at 0 passes a ray's start P at P·D
            t = r.gpl0[k] + P[r.origin[k]] @ D[0]
            o = np.argsort(t)
            c = np.cumsum(w[o]) / w.sum()
            out["early"][i], out["late"][i] = (t[o][np.searchsorted(c, q)] for q in (0.05, 0.95))
            out["spread"][i] = 1e3 * (out["late"][i] - out["early"][i]) / C_MM_NS
        by = np.where(r.parent >= 0, r.surface[r.parent], -1)
        out["near"][i] = float(r.power0[r.escaping & (by == first) & (r.D[:, 0] < 0)].sum()) / m
        out["sides"][i] = (r.ledger["escaped"] + r.ledger["escaped_in_medium"]) / m - out["end"][i] - out["near"][i]
    out["back"] = out["end"] - out["guided"]
    return {**out, "drawn": drawn(around, lit, thetas, arc), "gap": gap, "floor": floor, "shape": s,
            "thetas": thetas}


def drawn(around: str, lit: str, thetas, arc: float = ARC, faint: float = 1e-2, before: float = 12.0,
          count: int | None = None) -> K.Drawn:
    """The rays drawn: a few across the light, every branch above ``faint`` of its ray's light; what leaves the bar is
    drawn for 60 mm more."""
    sc, m = scene(around, arc), count or N_DRAWN[lit]
    P, D = _light(lit, m, thetas, before)
    r = R.trace_scene(sc, K.LASER, P, D, floor=faint, max_events=EVENTS)
    n = len(np.atleast_1d(thetas))
    dr = K.Drawn(0.01)
    dr.add(r, np.repeat(np.arange(n), m), np.tile(np.arange(m), n), 0, lambda p, v: p + 60.0 * v, faint=faint)
    dr.media = [x.group_index(K.LASER) for x in r.media]
    return dr


def outline(arc: float = ARC, step: float = 5.0) -> list[list[float]]:
    """The bar's outline in its plan, for the drawing: (x, z) round it."""
    s = shape(arc)
    f1 = np.arange(180.0, s["fe"] - 1e-9, -step)
    f2 = np.arange(s["fe"] + 180.0, 360.0 + 1e-9, step)
    side = []
    for k in (-1.0, 1.0):
        a = [[0.0, k * HALF]] + [[*(s["c1"] + (arc - k * HALF) * _u(f))[[0, 2]]] for f in f1]
        b = [[*(s["c2"] + (arc + k * HALF) * _u(f))[[0, 2]]] for f in f2] + [[LENGTH, s["z2"] + k * HALF]]
        side.append(a + b)
    return [[round(float(v), 3) for v in p] for p in side[0] + side[1][::-1]]


def straight_limit(around: str) -> float:
    """The largest angle (degrees, outside the end) at which the bar's straight parts keep the light
    (``light_guide.acceptance``); 90 in the air."""
    n2 = 1.0 if around == "air" else K.WATER.n(K.LASER)
    return float(LG.acceptance(K.ACRYLIC.n(K.LASER), n2)["angle"])


def tightest(around: str) -> float:
    """The radius of the axis above which an arc keeps every ray that comes along the axis (mm;
    ``light_guide.bend_limit``)."""
    n2 = 1.0 if around == "air" else K.WATER.n(K.LASER)
    return LG.bend_limit(K.ACRYLIC.n(K.LASER), n2, HALF)
