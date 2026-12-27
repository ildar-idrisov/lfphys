# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Looking through a flat surface (design ``lfphys/sources/explore_AB3_2026-12-25_design.md`` §S35.5, Explore 3): where a
point under water, or a mark under a glass block, is seen, and what an eye under water sees through the surface.

**The image** is where the rays that enter the eyes come from: two pupils ``PUPILS`` mm apart, at the distance ``EYE``
from the place where the middle ray leaves the water, at the angle θ from the vertical. The ray from the point into each
pupil is found by turning it until it hits the pupil (a bisection on the engine's traced ray); the two rays' lines,
continued back, cross at the image. Two eyes side by side (both pupils at one height) see it straight above the point;
two pupils one above the other see it higher and nearer: an oblique look through a flat surface has two images. For
pupils close together these are the sagittal and the tangential image (``theories.approx.ray_optics.apparent_depth``).

**From under the water**: a line of sight at θ from the vertical is traced up to the surface (the light comes down it
the other way: the shares are the same both ways); beyond the critical angle the surface is a mirror.

Coordinates: x horizontal, y across the drawing, z up with the surface at 0; mm, degrees.
"""

from __future__ import annotations

import math
from functools import lru_cache

import numpy as np

from lfphys.core.optics import rays as R

from . import kit as K

EYE = 1000.0  # mm from the place where the light leaves the surface to the middle between the pupils
PUPILS = 65.0  # mm between the pupils
SCENES = {"water": (100.0, "water"), "glass": (50.0, "crown")}  # the depth of the point (mm), the medium over it
EYE_DEPTH = 300.0  # mm: the eye under water


@lru_cache(maxsize=4)
def surface(medium: str) -> R.Scene:
    """The flat surface z = 0, the medium below it, air above."""
    face = R.PosedSurface(R.Quadric(), R.Pose((0, 0, 0), (0, 0, 1), (0, 1, 0)), R.Circle(20000.0), "refract",
                          K.MEDIA[medium], R.AIR, name="surface")
    return R.Scene([face])


def _up(medium: str, depth: float, g) -> tuple[np.ndarray, np.ndarray]:
    """The rays from the point at ``depth`` at the angles ``g`` (radians) from the vertical, in the plane y = 0, traced
    through the surface: where they leave it (x) and dx/dz above it (inf: totally reflected)."""
    g = np.asarray(g, float).ravel()
    D = np.stack([np.sin(g), 0 * g, np.cos(g)], 1)
    r = R.trace_scene(surface(medium), K.SODIUM, np.repeat([[0.0, 0.0, -depth]], len(g), 0), D,
                      medium=K.MEDIA[medium], split=False)
    x, m = depth * np.tan(g), np.full(len(g), np.inf)
    k = np.flatnonzero(r.escaping & (r.D[:, 2] > 0))
    x[r.origin[k]], m[r.origin[k]] = r.P0[k, 0], r.D[k, 0] / r.D[k, 2]
    return x, m


def into(medium: str, depth: float, rho, height) -> tuple[np.ndarray, np.ndarray]:
    """The ray from the point into a pupil ``rho`` mm aside and ``height`` mm above the surface (arrays): where it leaves
    the surface and its slope dx/dz in the air, by bisection on the angle it starts at."""
    rho, height = np.asarray(rho, float), np.asarray(height, float)
    lo, hi = np.zeros(rho.shape), np.full(rho.shape, math.asin(1.0 / K.MEDIA[medium].n(K.SODIUM)))
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        x, m = _up(medium, depth, mid)
        far = x.reshape(rho.shape) + m.reshape(rho.shape) * height > rho
        lo, hi = np.where(far, lo, mid), np.where(far, mid, hi)
    x, m = _up(medium, depth, lo)
    return x.reshape(rho.shape), m.reshape(rho.shape)


def look(what: str, thetas) -> dict:
    """The images at every angle of view: ``up`` (n, 2: x, depth) for pupils one above the other, ``side`` (depth; it
    stands over the point) for eyes side by side, ``exit`` (n: x where the middle ray leaves), ``eye`` (n, 2: x, z),
    ``exits`` (n, 2: the two upright pupils' rays), ``gamma`` (degrees: the middle ray under the surface), ``share``
    (its light that goes through the surface)."""
    depth, medium = SCENES[what]
    n = K.MEDIA[medium].n(K.SODIUM)
    th = np.radians(np.asarray(thetas, float))
    x0 = depth * np.tan(np.arcsin(np.sin(th) / n))
    c = np.stack([x0 + EYE * np.sin(th), EYE * np.cos(th)], 1)
    u = np.stack([np.cos(th), -np.sin(th)], 1)
    q = c[:, None, :] + np.array([-0.5, 0.5])[None, :, None] * PUPILS * u[:, None, :]
    sign = np.where(q[..., 0] < 0, -1.0, 1.0)  # straight above, one pupil stands on the other side of the vertical
    x, m = into(medium, depth, np.abs(q[..., 0]), q[..., 1])
    x, m = sign * x, sign * m
    z = -(x[:, 1] - x[:, 0]) / (m[:, 1] - m[:, 0])  # x_i + m_i z is one point
    up = np.stack([x[:, 0] + m[:, 0] * z, -z], 1)
    rr = np.hypot(c[:, 0], 0.5 * PUPILS)
    y, s = into(medium, depth, rr, c[:, 1])
    gamma = np.arctan(x0 / depth)
    share, out, gap = through(medium, depth, gamma)
    return {"gamma": np.degrees(gamma), "share": share, "out": out, "balance": gap, "up": up, "side": y / s, "exit": x0, "eye": c, "exits": x, "slopes": m, "depth": depth, "n": n,
            "medium": medium}


def through(medium: str, depth: float, gammas) -> tuple[np.ndarray, np.ndarray, float]:
    """Rays from ``depth`` under the surface at the angles ``gammas`` (radians) from the vertical: the share each sends
    through the surface, its angle in the air (degrees; NaN beyond the critical angle), the ledger's gap."""
    th = np.asarray(gammas, float)
    D = np.stack([np.sin(th), 0 * th, np.cos(th)], 1)
    r = R.trace_scene(surface(medium), K.SODIUM, np.repeat([[0.0, 0.0, -depth]], len(th), 0), D, medium=K.MEDIA[medium],
                      floor=1e-12)
    share, out = np.zeros(len(th)), np.full(len(th), np.nan)
    for k in np.flatnonzero(r.escaping & (r.D[:, 2] > 0)):
        i = r.origin[k]
        share[i], out[i] = r.power0[k], math.degrees(math.atan2(r.D[k, 0], r.D[k, 2]))
    return share, out, abs(r.ledger["balance"]) / len(th)


def from_below(thetas) -> dict:
    """The eye under water: per angle the share of the line of sight that goes through the surface, the angle it has in
    the air (NaN beyond the critical one)."""
    th = np.radians(np.asarray(thetas, float))
    share, out, gap = through("water", EYE_DEPTH, th)
    n = K.WATER.n(K.SODIUM)
    c = math.degrees(math.asin(1.0 / n))
    return {"share": share, "out": out, "critical": c, "n": n, "exit": EYE_DEPTH * np.tan(th),
            "window": EYE_DEPTH * math.tan(math.radians(c)), "balance": gap}
