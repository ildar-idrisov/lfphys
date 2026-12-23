# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The glass plate and the second candle of S34's Lab part 2 (design ``lfphys/sources/explore_AB4_2026-12-19_design.md``
§3.2; FRP 9's lab «Изучение характеристик изображения предмета в плоском зеркале»): the apparatus and the
orchestration over the engine's non-sequential trace, no physics of its own.

**The bench** (seen from above; x across, z along the plate's normal, y up; mm): an uncoated soda-lime glass plate
(``kit.GLASS``) of thickness t standing upright, its front face in the plane z = 0, 200 mm across (a round plate:
the shape does not matter to the rays used); a burning candle (its flame a point) at the distance a before the front
face; a second, unlit candle (its wick a point) behind the plate at the distance b from the front face, on the same
normal; an observer's eye 400 mm from the middle of the plate's front face (the origin), looking at it at the angle θ
from its normal, moved by ±32.5 mm across the line of sight (the two eyes, or the head moved: the parallax method).

**What is computed**, by exact rays (``rays.trace_scene``, Fresnel's split): for each eye, the ray from the flame
reflected by the plate's front face (the front image), the one that enters, is reflected by the back face and leaves
by the front face (the back image), and the ray from the wick through the plate (the wick seen through it), each found
by aiming (a secant iteration on the launch angle in the plane of the flame, the wick and the eye, until the ray
passes through the eye's point to 10⁻⁹ mm), with its power (Fresnel's factors and the glass's absorption). Each image's
direction seen by each eye; the two eyes' lines crossed: where each image and the wick appear to be; the **parallax**:
how much the angle between an image and the wick changes from the left eye to the right (arcmin; 0 where the wick
stands at the image's place and the two move together as the head moves — the lab's criterion).
"""

from __future__ import annotations

import math

import numpy as np

from lfphys.core.optics import rays as R

from . import kit as K

PLATE_SEMI = 100.0  # mm: the plate's radius (200 mm across)
EYE_DIST = 400.0  # mm from the middle of the plate's front face (the origin; review AB4-S34 F-10)
EYE_HALF = 32.5  # mm: half the eyes' spacing (or the head's move)
LAM = K.LAM_MID
TOL = 1e-9  # mm: how near the eye's point an aimed ray passes
PATHS = ("front", "back", "wick")


def scene(t: float) -> R.Scene:
    return R.Scene(R.plate(R.Pose((0.0, 0.0, 0.0), (0.0, 0.0, 1.0)), float(t), PLATE_SEMI, K.GLASS, back="glass",
                          name="plate"))


def eyes(theta_deg: float) -> np.ndarray:
    """The left and the right eye (2, 3): 400 mm from the middle of the plate's front face at θ from its normal, on the
    flame's side, ±32.5 mm across the line of sight."""
    th = math.radians(theta_deg)
    E0 = EYE_DIST * np.array([math.sin(th), 0.0, -math.cos(th)])
    perp = np.array([math.cos(th), 0.0, math.sin(th)])
    return np.array([E0 - EYE_HALF * perp, E0 + EYE_HALF * perp])


def _select(r: R.SceneRays, path: str) -> np.ndarray:
    if path == "front":
        return (r.gen == 1) & (r.n_partial == 1) & r.escaping & (r.D[:, 2] < 0)
    if path == "back":
        return (r.gen == 3) & (r.n_partial == 1) & r.escaping & (r.D[:, 2] < 0)
    return (r.gen == 2) & (r.n_partial == 0) & r.escaping & (r.D[:, 2] < 0)


def aim(sc: R.Scene, src, eye, path: str, lam: float = LAM) -> dict:
    """The ray of ``path`` from ``src`` that passes through ``eye`` (both in the plane y = 0): the launch angle in
    that plane by a secant iteration on the signed miss distance (bracketed first by a scan). Returns the arriving
    direction (unit, at the eye), the power at the eye (a share of the launched ray's), the segments (for drawing)
    and the miss distance."""
    src, eye = np.asarray(src, float), np.asarray(eye, float)
    base = math.atan2(-src[0], -src[2])  # towards the middle of the front face: the scan's centre

    def shoot(phi):
        D = np.array([[math.sin(phi), 0.0, math.cos(phi)]])
        r = R.trace_scene(sc, lam, src[None, :], D, floor=1e-12)
        k = np.flatnonzero(_select(r, path))
        if not k.size:
            return None, r, None
        k = int(k[0])
        P, d = r.P0[k], r.D[k]
        q = eye - P
        miss = d[2] * q[0] - d[0] * q[2]  # the 2-D cross product: the eye's signed distance from the ray's line
        return float(miss), r, k

    grid = base + np.radians(np.linspace(-60.0, 60.0, 49))
    vals = [(phi, shoot(phi)[0]) for phi in grid]
    bracket = None
    for (p0, m0), (p1, m1) in zip(vals[:-1], vals[1:]):
        if m0 is not None and m1 is not None and m0 * m1 <= 0:
            bracket = (p0, m0, p1, m1)
            break
    if bracket is None:
        raise ValueError(f"no {path} ray reaches the eye")
    p0, m0, p1, m1 = bracket
    for _ in range(100):  # the secant iteration kept inside its bracket (regula falsi, Illinois)
        p = p1 - m1 * (p1 - p0) / (m1 - m0) if m1 != m0 else 0.5 * (p0 + p1)
        m, r, k = shoot(p)
        if m is None:
            p = 0.5 * (p0 + p1)
            m, r, k = shoot(p)
        if abs(m) < TOL:
            break
        if m * m1 < 0:
            p0, m0 = p1, m1
        else:
            m0 *= 0.5
        p1, m1 = p, m
    m, r, k = shoot(p)
    chain = []
    j = k
    while j >= 0:
        chain.append(j)
        j = int(r.parent[j])
    chain.reverse()
    pts = [r.P0[j] for j in chain] + [eye]
    return {"dir": -r.D[k], "power": float(r.power0[k]), "miss": abs(m), "pts": np.array(pts)[:, [0, 2]],
            "phi": p}


def azimuth(v, eye_line) -> float:
    """The angle (rad) of the direction v from the eye's line of sight, + to the right of it."""
    a = math.atan2(v[0], v[2]) - math.atan2(eye_line[0], eye_line[2])
    return (a + math.pi) % (2 * math.pi) - math.pi


def _seen(sc, src, E, path) -> dict:
    """One source seen by the two eyes along ``path``: the aimed rays, their directions and powers."""
    return {"res": [aim(sc, src, e, path) for e in E]}


def view(t: float, a: float, b: float, theta_deg: float, cache: dict | None = None) -> dict:
    """Everything the two eyes see at one place of the wick: per path its direction for each eye, the parallax
    against the wick (arcmin), where it appears (the eyes' lines crossed: z behind the front face, x) and its power;
    the rays for drawing. ``cache`` keeps the flame's two images (they do not depend on the wick's place)."""
    sc = scene(t)
    E = eyes(theta_deg)
    E0 = E.mean(0)
    line = -E0 / np.linalg.norm(E0)  # the line of sight, to the middle of the front face
    flame = np.array([0.0, 0.0, -float(a)])
    wick = np.array([0.0, 0.0, float(b)])
    out = {}
    for path in PATHS:
        key = (path, float(t), float(a), float(theta_deg))
        if path != "wick" and cache is not None and key in cache:
            seen = cache[key]
        else:
            seen = _seen(sc, wick if path == "wick" else flame, E, path)
            if path != "wick" and cache is not None:
                cache[key] = seen
        res = seen["res"]
        az = [azimuth(x["dir"], line) for x in res]
        # where it appears: the two eyes' lines towards it crossed (in the plane y = 0)
        P1, D1 = E[0][[0, 2]], res[0]["dir"][[0, 2]]
        P2, D2 = E[1][[0, 2]], res[1]["dir"][[0, 2]]
        den = D1[0] * D2[1] - D1[1] * D2[0]
        s = ((P2[0] - P1[0]) * D2[1] - (P2[1] - P1[1]) * D2[0]) / den
        X = P1 + s * D1
        out[path] = {"az": az, "x": float(X[0]), "z": float(X[1]), "power": [x["power"] for x in res],
                     "miss": max(x["miss"] for x in res), "pts": [x["pts"] for x in res]}
    for path in ("front", "back"):
        d = [out[path]["az"][i] - out["wick"]["az"][i] for i in range(2)]
        out[path]["parallax"] = math.degrees(d[1] - d[0]) * 60.0  # arcmin: the change from the left eye to the right
        out[path]["offset"] = math.degrees(0.5 * (d[0] + d[1])) * 60.0  # arcmin: the mean angle image − wick
    out["eyes"] = E[:, [0, 2]]
    return out


def no_parallax(t: float, a: float, theta_deg: float, path: str = "front") -> float:
    """The wick's distance b (from the front face) at which the parallax of ``path`` against it vanishes (a secant
    iteration on b over the computed parallax)."""
    cache: dict = {}

    def f(b):
        return view(t, a, b, theta_deg, cache)[path]["parallax"]
    b0, b1 = a - 5.0, a + 10.0
    f0, f1 = f(b0), f(b1)
    for _ in range(60):
        if f1 == f0:
            break
        b0, b1, f0 = b1, b1 - f1 * (b1 - b0) / (f1 - f0), f1
        f1 = f(b1)
        if abs(b1 - b0) < 1e-9:
            break
    return float(b1)
