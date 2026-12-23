# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The optical disc of S34 (design ``lfphys/sources/explore_AB4_2026-12-19_design.md`` §3.2, Explore «Law of
reflection», Lab part 1, Watch «A flash in the mirrors»): the apparatus and the orchestration over the engine's
non-sequential trace (``core.optics.rays.trace_scene``), no physics of its own.

**The bench.** A disc of radius ``RHO`` (a protractor of 1° divisions, 0° along the mirror's normal), a plane mirror
standing on it with its front face on the disc's 90°–90° diameter (the standard placement: the light meets the front
face at the disc's centre), and a ray box on S36's lamp (2856 K) with one slit of ``SLIT`` mm open: its ray reaches
the disc's rim at the angle of incidence chosen and runs to the centre. The ray is drawn as ``N_RAYS`` parallel rays
across the slit's width in the disc's plane (the ray box's lens makes the light parallel: an idealisation; a real
ray box's beam diverges by its filament's size over the lens's focal length) at the nine wavelengths of the kit,
unpolarised; each is traced through the scene with Fresnel's split down to a power floor, so a back-silvered mirror's
front-face reflection, its silver reflection and the further reflections inside its glass are each traced as they
are.

**What is read.** The outgoing light is grouped by its path: the reflection from a metal's front (``main``), or for the
back-silvered mirror the front face's reflection (``front``), the silver's (``main``, the brightest) and the rest
(``ghosts``: more than one passage of the glass). For each group: its power per wavelength (a share of the incident
ray's, the lamp's spectrum), its luminous share, its colour, its direction and where its middle and its two edges
cross the disc's rim — the protractor's readings, which differ from the ray's direction when the ray does not pass
through the disc's centre (the silver's reflection leaves the glass 2t·tan θ_t·cos α beside the front face's).

Coordinates: the disc's plane is x (to the right, along the mirror's face), z (along the normal; the light comes from
z < 0); mm.
"""

from __future__ import annotations

import math

import numpy as np

from lfphys.core.optics import rays as R

from . import kit as K

RHO = 100.0  # mm: the disc's radius (its rim's scale), a property of this bench
SLIT = 2.0  # mm: the ray box's slit (the ray's width)
N_RAYS = 20  # parallel rays across the slit (at the middles of equal parts)
FLOOR = 1e-6  # the trace's power floor (a share of each launched ray)
C_MM_S = 299_792_458_000.0


def scene(kind: str, t: float = 4.0) -> R.Scene:
    """The mirror on the disc: its front face in the plane z = 0, its reflecting side towards z < 0."""
    pose = R.Pose((0.0, 0.0, 0.0), (0.0, 0.0, 1.0))
    if kind == "silvered":
        return R.Scene(R.plate(pose, float(t), K.SEMI, K.GLASS, back="mirror", coating=K.SILVER, name="mirror"))
    if kind == "glass":
        return R.Scene(R.plate(pose, float(t), K.SEMI, K.GLASS, back="glass", name="plate"))
    coat = K.coating_of(kind)
    if coat is None:
        raise ValueError(f"no plane mirror {kind!r} on the disc")
    return R.Scene([R.PosedSurface(R.Quadric(), pose, R.Circle(K.SEMI), "mirror", coating=coat, name="mirror")])


def incident(alpha_deg: float, n: int = N_RAYS) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The slit's rays: starts on the rim (n, 3), the direction (3,) and the offsets across the beam (mm; + towards
    +x on the incident side of the normal)."""
    a = math.radians(alpha_deg)
    d = np.array([math.sin(a), 0.0, math.cos(a)])
    perp = np.array([math.cos(a), 0.0, -math.sin(a)])  # in the disc's plane, normal to the ray
    off = ((np.arange(n) + 0.5) / n - 0.5) * SLIT
    P = -RHO * d[None, :] + off[:, None] * perp[None, :]
    return P, d, off


def group_of(nm: int, npart: int, gen: int, kind: str) -> str:
    """The path group of a reflected segment: ``main`` (a metal's reflection, the silver's, or the glass plate's back
    face's), ``front`` (the glass's front face), ``ghosts`` (more passages of the glass)."""
    if kind in ("al", "gold"):
        return "main"
    if kind == "silvered":
        if nm == 0:
            return "front"
        return "main" if npart == 0 else "ghosts"
    # the glass plate: the front face's reflection (one segment after the launch), the back face's (three), the rest
    return "front" if gen == 1 else ("main" if gen == 3 and npart == 1 else "ghosts")


GROUP_CODES = {"in": 0, "main": 1, "front": 2, "ghosts": 3}  # the view's codes of ``segment_group``


def segment_group(nm: int, npart: int, gen: int, kind: str) -> str:
    """The path group of any segment of the tree, for drawing (review AB4-S34 F-9: the view used its own rule, which
    called the glass plate's back-face ray the front face's): ``in`` before any reflection (the incident ray, the light
    entering the glass), else the group of the light it carries — for a reflected ray leaving the mirror exactly
    ``group_of``; inside the glass plate the back face's reflection (generation 2) is ``main``, as it leaves (3)."""
    if nm == 0 and npart == 0:
        return "in"
    if kind == "glass" and npart == 1 and gen == 2:
        return "main"
    return group_of(nm, npart, gen, kind)


def rim_angle(Q, u) -> float:
    """Where the line Q + s u (s > 0) crosses the rim: its angle from the normal line (the −z axis), + to the right."""
    Q, u = np.asarray(Q, float), np.asarray(u, float)
    b = float(np.dot(Q, u))
    c = float(np.dot(Q, Q)) - RHO * RHO
    s = -b + math.sqrt(max(b * b - c, 0.0))
    X = Q + s * u
    return math.degrees(math.atan2(X[0], -X[2]))


def trace(kind: str, alpha_deg: float, t: float = 4.0, lams=K.LAMS) -> dict:
    """The slit's light on the mirror: every outgoing group's power per wavelength (a share of the incident ray's),
    its direction and its rim readings; the incident ray's; and the segments of the middle ray's whole tree at the
    middle wavelength for drawing (with their group paths, for the flash)."""
    sc = scene(kind, t)
    P, d, off = incident(alpha_deg)
    D = np.repeat(d[None, :], len(P), 0)
    lams = np.asarray(lams, float)
    groups: dict = {}
    ledger_bal, ledger_launch = 0.0, 0.0
    for il, lam in enumerate(lams):
        r = R.trace_scene(sc, float(lam), P, D, floor=FLOOR)
        ledger_bal = max(ledger_bal, abs(r.ledger["balance"]))
        ledger_launch += r.ledger["launched"]
        out = r.escaping & (r.D[:, 2] < 0)  # the reflected light, back towards the ray box's side
        for k in np.flatnonzero(out):
            g = group_of(int(r.n_mirror[k]), int(r.n_partial[k]), int(r.gen[k]), kind)
            e = groups.setdefault(g, {"p": np.zeros(len(lams)), "s1": np.zeros(3), "s0": 0.0, "d": np.zeros(3),
                                      "offs": []})
            pw = float(r.power0[k]) / len(P)
            e["p"][il] += pw
            if il == len(lams) // 2:  # the geometry at the middle wavelength (the metals' and the glass's dispersion
                e["s1"] += pw * r.P0[k]  # moves the silver's ray by < 0.01 mm: stated by the check «dispersion»)
                e["s0"] += pw
                e["d"] += pw * r.D[k]
                e["offs"].append((float(r.P0[k] @ np.array([-r.D[k][2], 0.0, r.D[k][0]])), pw, r.P0[k].copy(),
                                  r.D[k].copy()))
    w = K.lamp_weights(lams)
    res = {}
    for g, e in groups.items():
        if e["s0"] <= 0:
            continue
        u = e["d"] / np.linalg.norm(e["d"])
        Q = e["s1"] / e["s0"]
        # the group's edges: its outermost rays (the slit's edges), as lines of the same direction
        nrm = np.array([-u[2], 0.0, u[0]])
        o = [float((x[2] - Q) @ nrm) for x in e["offs"]]
        lo, hi = min(o) - 0.5 * SLIT / N_RAYS, max(o) + 0.5 * SLIT / N_RAYS  # the outer rays' strips: the edges
        dir_deg = math.degrees(math.atan2(u[0], -u[2]))
        share = K.luminous_share(e["p"] * w, w, lams)
        res[g] = {"power": e["p"].tolist(), "share": share, "rgb": K.rgb_relative(e["p"], lams),
                  "dir": dir_deg, "rim": rim_angle(Q, u), "rim_lo": rim_angle(Q + lo * nrm, u),
                  "rim_hi": rim_angle(Q + hi * nrm, u), "Q": Q.tolist(), "u": u.tolist(), "width": hi - lo,
                  "offset": float(np.dot(Q, nrm))}  # the middle line's distance from the disc's centre
    return {"groups": res, "alpha": float(alpha_deg), "kind": kind, "t": float(t), "balance": ledger_bal,
            "launched": ledger_launch, "tree": tree(sc, alpha_deg, float(lams[len(lams) // 2]))}


def tree(sc: R.Scene, alpha_deg: float, lam: float) -> dict:
    """The middle ray's and the slit's two edge rays' segments for drawing: start (x, z), end (x, z; a ray leaving
    the scene ends on the rim), the group path at the start (mm), the medium's group index, the power at the start
    (a share of the launched ray's), the generation and the parent."""
    a = math.radians(alpha_deg)
    d = np.array([math.sin(a), 0.0, math.cos(a)])
    D = np.repeat(d[None, :], 3, 0)
    perp = np.array([math.cos(a), 0.0, -math.sin(a)])
    P = -RHO * d[None, :] + np.array([-SLIT / 2, 0.0, SLIT / 2])[:, None] * perp[None, :]
    r = R.trace_scene(sc, lam, P, D, floor=FLOOR)
    ng = np.array([m.group_index(lam) for m in r.media])[r.medium]
    P1 = r.P1.copy()
    esc = ~np.isfinite(r.length)
    for k in np.flatnonzero(esc):  # an escaping segment: to the rim (or 20 mm when it starts outside it)
        q, u = r.P0[k], r.D[k]
        b = float(q @ u)
        c = float(q @ q) - RHO * RHO
        s = -b + math.sqrt(b * b - c) if b * b - c >= 0 and c < 0 else 20.0
        P1[k] = q + s * u
    return {"p0": r.P0[:, [0, 2]].astype(np.float32), "p1": P1[:, [0, 2]].astype(np.float32),
            "gp0": r.gpl0.astype(np.float64), "ng": ng.astype(np.float64), "w": r.power0.astype(np.float32),
            "gen": r.gen.astype(np.int16), "parent": r.parent.astype(np.int32), "origin": r.origin.astype(np.int16),
            "mirror": r.n_mirror.astype(np.int8), "partial": r.n_partial.astype(np.int8)}
