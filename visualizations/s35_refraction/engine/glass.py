# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Flat faces: the plate, the right-angle prism as a mirror, and the block on a sheet of paper (design
``lfphys/sources/explore_AB3_2026-12-25_design.md`` §S35.5, Explore 2 and Lab part 2). Apparatus over
``core.optics.rays.trace_scene``; no physics of its own.

* **The plate** (``plate_point``): a block with two parallel polished faces 30 mm (acrylic) or 50 mm (crown glass) apart,
  its other two sides matt; a laser beam 1 mm wide (635 nm) at 0–80°. Read: the lateral shift, the light that goes
  through, off the first face and off the second.
* **The prism** (``prism_point``): right-angled, legs of 40 mm; the beam meets the middle of a leg and is turned by the
  long face (``turn``), or enters through the long face 12 mm from its middle and is sent back by both legs (``back``);
  the prism is turned by −12…+12° under the fixed beam; behind the reflecting faces is air or water.
* **The paper** (``paper_point``): the block's outline is drawn, the block taken away, the two outer rays drawn back to
  the outline and joined: the ray "in the glass" is a construction, and an outline drawn wide of the block, or a block
  turned after it was drawn, puts it wrong. The rays are the engine's, at 589 nm.
"""

from __future__ import annotations

import dataclasses
import math

import numpy as np

from lfphys.core.optics import interfaces as IF
from lfphys.core.optics import rays as R

from . import kit as K

THICK = {"acrylic": 30.0, "crown": 50.0}  # mm between the parallel faces (LD 459 44; Eisco PH0566B)
LONG = {"acrylic": 60.0, "crown": 75.0}  # mm: the faces' length
LEG = 40.0  # mm: the prism's legs (LD 465 47)
HEIGHT = 20.0  # mm: the blocks' height off the bench
BEAM = 1.0  # mm: the laser beam's width
BESIDE = 12.0  # mm: from the long face's middle to where the beam enters (``back``)
CIRCLE = 40.0  # mm: the circle drawn about the point of entry (Lab part 2)
FLOOR = 1e-7
EVENTS = 24


def _gap(r) -> float:
    """What a trace's ledger leaves unaccounted, as a share of the launched light."""
    return abs(r.ledger["balance"]) / r.ledger["launched"]


def _side_walls(medium, t: float, long: float) -> list:
    """The matt sides that close a plate between z = 0 and t: they absorb."""
    h, out = 0.5 * HEIGHT, []
    for s in (-1.0, 1.0):
        x = s * 0.5 * long
        out.append(R.flat_face([(x, -h, 0.0), (x, -h, t), (x, h, t), (x, h, 0.0)], (-s, 0.0, 0.0), kind="stop",
                               name=f"side{s:+.0f}"))
    return out


def slab(medium, t: float, long: float, z0: float = 0.0, turn: float = 0.0, at=(0.0, 0.0)) -> R.Scene:
    """A block with two parallel faces ``t`` mm apart, the first through the point ``at`` = (x, z), turned by ``turn``
    degrees about the axis normal to the drawing's plane there."""
    p = math.radians(turn)
    pose = R.Pose((at[0], 0.0, at[1] + z0), (math.sin(p), 0.0, math.cos(p)))
    return R.Scene(R.plate(pose, t, long, medium, name="block"))


# --- the plate --------------------------------------------------------------------------------------------------------
def plate_point(material: str, alphas) -> dict:
    """The laser beam through the plate at every angle of ``alphas`` (degrees): arrays ``shift`` (mm), ``gamma``
    (degrees, in the block), ``out`` (the direction it leaves in), ``through``, ``first``, ``second`` (shares), the
    drawn rays, the ledger's gap."""
    med, t, long = K.MEDIA[material], THICK[material], LONG[material]
    alphas = np.asarray(alphas, float)
    a = np.radians(alphas)
    D = np.stack([np.sin(a), 0 * a, np.cos(a)], 1)
    x0 = -0.5 * t * math.tan(math.asin(math.sin(math.radians(80.0)) / med.n(K.LASER)))  # the way in the block, centred
    sc = R.Scene(R.plate(R.Pose(), t, 4 * long, med, name="block") + _side_walls(med, t, long))
    C = np.array([x0, 0.0, 0.0])
    n = len(alphas)
    r = R.trace_scene(sc, K.LASER, C - 60.0 * D, D, floor=FLOOR, max_events=EVENTS)
    out = {k: np.full(n, np.nan) for k in ("shift", "gamma", "out")}
    sh = {"through": np.zeros(n), "first": np.zeros(n), "second": np.full(n, np.nan)}  # NaN: it meets the matt side
    for k in range(len(r.parent)):
        i = int(r.origin[k])
        if r.gen[k] == 1 and r.born[k] == 1:
            out["gamma"][i] = math.degrees(math.atan2(r.D[k, 0], r.D[k, 2]))
        if not r.escaping[k]:
            continue
        if r.n_fresnel[k] == 0:
            sh["through"][i] = r.power0[k]
            q = r.P0[k] - C
            out["shift"][i] = abs(q[0] * D[i, 2] - q[2] * D[i, 0])
            out["out"][i] = math.degrees(math.atan2(r.D[k, 0], r.D[k, 2]))
        elif r.gen[k] == 1:
            sh["first"][i] = r.power0[k]
        elif r.gen[k] == 3 and r.n_fresnel[k] == 1:
            sh["second"][i] = r.power0[k]
    dr = K.Drawn(0.005)
    y = np.array([-0.5, 0.0, 0.5]) * BEAM
    perp = np.stack([D[:, 2], 0 * a, -D[:, 0]], 1)
    P3 = (C - 60.0 * D)[:, None, :] + y[None, :, None] * perp[:, None, :]
    r3 = R.trace_scene(sc, K.LASER, P3.reshape(-1, 3), np.repeat(D, 3, 0), floor=1e-4, max_events=EVENTS)
    dr.add(r3, np.repeat(np.arange(n), 3), np.tile(np.arange(3), n), 0, lambda P, V: P + 70.0 * V)
    return {**out, **sh, "drawn": dr, "balance": max(_gap(r), _gap(r3)), "x0": x0, "t": t,
            "long": long, "n": med.n(K.LASER)}


# --- the prism --------------------------------------------------------------------------------------------------------
def right_prism(material: str, behind: str, use: str) -> R.Scene:
    """The right-angle prism, its right angle up (+y), its long face down; ``behind`` («air», «water») the medium behind
    the faces that reflect: the long one (``use`` «turn»), or the two legs («back»)."""
    faces = R.prism(R.Pose(), 90.0, LEG, HEIGHT, K.MEDIA[material], name="prism")
    if behind == "water":
        for i, s in enumerate(faces):
            if s.name.split("prism")[-1] in ((":base",) if use == "turn" else (":first", ":second")):
                faces[i] = dataclasses.replace(s, **{"minus" if s.minus is R.AIR else "plus": K.WATER})
    return R.Scene(faces)


def corners() -> np.ndarray:
    """The prism's section in its own plane (z to the right, y up): the right angle, the first leg's end, the
    second's."""
    h, w = LEG * math.sqrt(0.5), LEG * math.sqrt(2.0)
    return np.array([[0.0, 2 * h / 3], [-w / 2, -h / 3], [w / 2, -h / 3]])


def prism_point(material: str, behind: str, use: str, tilts) -> dict:
    """The beam on the prism turned by every tilt (degrees, + turns the beam at the reflecting long face away from its
    normal, for ``turn``): ``turned`` (the share that leaves where a mirror would send it), ``behind`` (the share that
    leaves through the reflecting faces), ``dev`` (the angle between the beam coming and going), ``inc`` (the angle of
    incidence on the reflecting face, for ``back`` the smaller of the two), ``leak`` (the share let through where the
    beam first meets the reflecting faces), ``kept`` (what the glass's absorption leaves of the turned light), the drawn
    rays in the bench's frame (the beam comes along +u), the ledger's gap."""
    tilts = np.asarray(tilts, float)
    sc = right_prism(material, behind, use)
    names = [s.name.split("prism")[-1] for s in sc.surfaces]
    n, med = len(tilts), K.MEDIA[material]
    c = corners()
    if use == "turn":  # the middle of the first leg; the beam along its inward normal at tilt 0
        A, base = 0.5 * (c[0] + c[1]), -45.0
    else:  # through the long face, BESIDE its middle, upwards
        A, base = np.array([BESIDE, c[1][1]]), 90.0
    # (z, y): the direction at the angle phi from +z
    phi = np.radians(base + (tilts if use == "turn" else -tilts))
    D = np.stack([0 * phi, np.sin(phi), np.cos(phi)], 1)
    C = np.array([0.0, A[1], A[0]])
    r = R.trace_scene(sc, K.LASER, C - 40.0 * D, D, floor=FLOOR, max_events=EVENTS)
    turned, away, dev, inc = np.zeros(n), np.zeros(n), np.full(n, np.nan), np.full(n, 90.0)
    leak, kept = np.zeros(n), np.full(n, np.nan)
    want = ([":first", ":base", ":second"] if use == "turn" else None)
    mirrors = (":base",) if use == "turn" else (":first", ":second")
    for k in range(len(r.parent)):
        i = int(r.origin[k])
        hit = names[r.surface[k]] if r.surface[k] >= 0 else ""
        if hit in mirrors and r.gen[k] in ((1,) if use == "turn" else (1, 2)):
            s = sc.surfaces[r.surface[k]]
            inc[i] = min(inc[i], math.degrees(math.acos(min(1.0, abs(float(r.D[k] @ s.pose.matrix[:, 2]))))))
        if not r.escaping[k]:
            continue
        up = int(r.parent[k])
        if up >= 0 and r.born[k] == 1 and names[r.surface[up]] in mirrors and r.gen[up] in ((1,) if use == "turn" else
                                                                                            (1, 2)):
            leak[i] += r.power0[k]
        way = [names[s] for s, _ in r.path(k)[1:]]
        if way == want or (use == "back" and way[0] == ":base" and way[-1] == ":base" and len(way) == 4
                           and set(way[1:3]) == {":first", ":second"}):
            turned[i] += r.power0[k]
            tau = 1.0
            while up >= 0:
                tau, up = tau * r.power1[up] / r.power0[up], int(r.parent[up])
            kept[i] = tau
            dev[i] = math.degrees(math.acos(float(np.clip(r.D[k] @ D[i], -1.0, 1.0))))
        elif way[-1] in mirrors and r.born[k] == 1:
            away[i] += r.power0[k]
    # the drawing's frame: the beam comes along +u and meets the prism at the origin, which turns
    dr = K.Drawn(0.005)
    y = np.array([-0.5, 0.0, 0.5]) * BEAM
    perp = np.stack([0 * phi, np.cos(phi), -np.sin(phi)], 1)
    P3 = (C - 40.0 * D)[:, None, :] + y[None, :, None] * perp[:, None, :]
    where, ray = np.repeat(np.arange(n), 3), np.tile(np.arange(3), n)
    r3 = R.trace_scene(sc, K.LASER, P3.reshape(-1, 3), np.repeat(D, 3, 0), floor=1e-4, max_events=EVENTS)
    far = 75.0
    dr.add(r3, where, ray, 0, lambda P, V: P + far * V, axes=(2, 1))
    for q, row in enumerate(dr.rows):
        i = row[0]
        cs, sn = math.cos(-phi[i]), math.sin(-phi[i])
        z0, y0, z1, y1 = row[4] - C[2], row[5] - C[1], row[6] - C[2], row[7] - C[1]
        dr.rows[q] = (*row[:4], cs * z0 - sn * y0, sn * z0 + cs * y0, cs * z1 - sn * y1, sn * z1 + cs * y1, *row[8:])
    nb = K.WATER.n(K.LASER) if behind == "water" else 1.0
    return {"turned": turned, "behind": away, "dev": dev, "inc": inc, "drawn": dr,
            "balance": max(_gap(r), _gap(r3)), "n": med.n(K.LASER), "n_behind": nb,
            "critical": math.degrees(math.asin(nb / med.n(K.LASER))), "corners": c - A, "phi": np.degrees(phi),
            "leak": leak, "kept": kept}


def aluminium_mirror() -> float:
    """What a bare aluminium mirror reflects at 45°, 635 nm (Rakić's aluminium, the mean of s and p)."""
    m = R.Material("al_rakic")
    N = complex(m.n(K.LASER), m.kappa(K.LASER))
    return 0.5 * sum(abs(IF.fresnel(1.0, N, math.radians(45.0), p)[0]) ** 2 for p in ("s", "p"))


# --- the sheet of paper -----------------------------------------------------------------------------------------------
def paper_point(material: str, alphas, gap: float = 0.0, turn: float = 0.0, moved: float = 0.0) -> dict:
    """The block on the paper: its outline is drawn with both long lines ``gap`` mm wide of the faces; then the block is
    turned by ``turn`` degrees about the point where the ray enters, or moved by ``moved`` mm along the outline's
    normal; a thin ray of 589 nm at every angle (degrees from the outline's normal). Arrays ``gamma`` (the angle of
    refraction as drawn), ``chord_in``, ``chord_out`` (mm, half-chords of the circle about the entry), ``shift`` (mm
    between the two outer rays); ``lines``: per angle the points (x, z) of the drawing — where the incident ray begins,
    where it meets the outline, the true entry and exit, where the ray drawn back meets the outline, where it ends."""
    med, t = K.MEDIA[material], THICK[material]
    alphas = np.asarray(alphas, float)
    a = np.radians(alphas)
    D = np.stack([np.sin(a), 0 * a, np.cos(a)], 1)
    E = np.array([0.0, 0.0, moved])  # where the ray enters the block that stands there
    sc = slab(med, t, 400.0, turn=turn, at=(0.0, moved))
    r = R.trace_scene(sc, K.SODIUM, E - 60.0 * D, D, floor=1e-9, max_events=6, split=False)
    n = len(a)
    X, V, inside = np.zeros((n, 3)), np.zeros((n, 3)), np.zeros(n)
    for k in range(len(r.parent)):
        i = int(r.origin[k])
        if r.escaping[k]:
            X[i], V[i] = r.P0[k], r.D[k]
        elif r.gen[k] == 1:
            inside[i] = math.degrees(math.atan2(r.D[k, 0], r.D[k, 2]))
    z1, z2 = -gap, t + gap
    x1 = E[0] + (z1 - E[2]) * np.tan(a)
    x2 = X[:, 0] + (z2 - X[:, 2]) * V[:, 0] / V[:, 2]
    gamma = np.degrees(np.arctan2(x2 - x1, z2 - z1))
    q = X - E
    shift = np.abs(q[:, 0] * D[:, 2] - q[:, 2] * D[:, 0])
    far = 45.0
    lines = np.stack([np.stack([x1 - far * D[:, 0], z1 - far * D[:, 2]], 1), np.stack([x1, 0 * a + z1], 1),
                      np.repeat(E[None, [0, 2]], n, 0), X[:, [0, 2]], np.stack([x2, 0 * a + z2], 1),
                      np.stack([x2 + far * V[:, 0], z2 + far * V[:, 2]], 1)], 1)
    return {"gamma": gamma, "inside": inside, "chord_in": CIRCLE * np.sin(a), "chord_out":
            CIRCLE * np.sin(np.radians(gamma)), "shift": shift, "lines": lines, "t": t, "n": med.n(K.SODIUM),
            "dir": np.degrees(np.arctan2(V[:, 0], V[:, 2])), "balance": _gap(r)}


def index_from_shift(alpha, shift, t: float):
    """n from the lateral shift: tan γ = tan α − d/(t cos α), n = sin α / sin γ."""
    a = np.radians(alpha)
    return np.sin(a) / np.sin(np.arctan(np.tan(a) - np.asarray(shift) / (t * np.cos(a))))
