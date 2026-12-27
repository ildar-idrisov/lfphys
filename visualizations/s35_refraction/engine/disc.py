# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The half-cylinder on the graduated disc (design ``lfphys/sources/explore_AB3_2026-12-25_design.md`` §S35.5, Explore 1,
Lab parts 1 and 3, Watch 1): the apparatus and the bookkeeping over the engine's non-sequential trace
(``core.optics.rays.trace_scene``), no physics of its own.

**The bench.** The block lies on the disc with the middle of its flat face at the disc's centre and the flat face along
the 90°–90° line; the scale's 0° is the normal of the flat face. The light comes ``into`` the block, through the flat
face, or ``out`` of it, through the round one (a ray aimed at the centre crosses the round face along its normal and is
not turned there). It is aimed at a point ``off`` mm from the centre along the flat face. Turning the disc is computed
as turning the light about a block that stands still: the same thing, and one trace serves every position.

**What is read.** Of the light that crossed the flat face without any reflection (``refr``, the refracted light) and of
the light the flat side reflected (``refl``; in a cell's wall also to and fro): its share of the light the source sent,
for unpolarised light and for light polarised across the disc's plane (s) or in it (p), and where its middle (weighted
by its light) and its edges cross the scale. A lamp's numbers are weighted by its spectrum and the eye's sensitivity. Beyond the critical angle no
ray of the light is refracted: the scale has nothing to read (``None``) and the share is a true 0; the last trace of it,
below ``GONE``, counts as gone too (the edge of a light carries no share of it, and would still be seen to leave).

Coordinates: the disc's plane is x (along the flat face), z (into the block); mm; angles in degrees from the normal, +
towards +x for the refracted and the reflected light, and for the incident light the angle its direction makes.
"""

from __future__ import annotations

import math
from functools import lru_cache

import numpy as np

from lfphys.core.optics import rays as R
from lfviz import optical_disc as OD

from . import kit as K

FLOOR = 1e-5  # the trace's power floor (a share of each launched ray)
EVENTS = 14  # the most surfaces a ray meets: both groups read leave after at most eight
GONE = 5e-4  # a smaller share of the light is no ray: a meter reads 0.0 %, the scale nothing, and none is drawn
CHUNK = 6000  # rays in one trace (memory)


@lru_cache(maxsize=8)
def scene(block: str) -> R.Scene:
    return R.Scene(K.BLOCKS[block].surfaces())


def grid(block: str, light: str, way: str, kind: str = "explore") -> list[float]:
    """The angles of incidence of a point (degrees). ``explore``: into the block 0–85° by 1°; out of it 0–84° by 2° and by
    0.1° from 1° before to 1.5° after the critical angle (the cell to 84° and to 82°: beyond, a part of the light runs
    along its wall and out at the wall's end). ``lab3``: both sides of the normal, 0–80° by 5° and by 0.1° from 1° before
    to 2° after the critical angle. ``lab1``: −80…+80° by 2°."""
    wall = bool(K.BLOCKS[block].wall)
    if kind == "lab1":
        return [float(a) for a in range(-80, 81, 2)]
    if way == "into":
        return [float(a) for a in range(0, 85 if wall else 86)]
    c = K.BLOCKS[block].critical(K.LASER)
    lo, hi = math.floor(10 * (c - 1.0)), math.ceil(10 * (c + (2.0 if kind == "lab3" else 1.5)))
    fine = {k for k in range(lo, hi + 1)}
    coarse = {50 * k for k in range(17)} if kind == "lab3" else {20 * k for k in range(42 if wall else 43)}
    p = sorted(fine | coarse)
    if kind == "lab3":
        p = sorted({-k for k in p} | set(p))
    return [k / 10 for k in p]


def direction(alpha, way: str) -> np.ndarray:
    """The light's direction at the angles ``alpha`` (degrees): (N, 3)."""
    a = np.radians(np.atleast_1d(np.asarray(alpha, float)))
    return np.stack([np.sin(a), 0 * a, (1.0 if way == "into" else -1.0) * np.cos(a)], axis=1)


def rays(alphas, way: str, light: K.Light, off: float, rho: float, y, e) -> tuple[np.ndarray, np.ndarray]:
    """The light's rays at every angle: from the slit at the scale's edge, the places ``y`` (mm) across it and the
    directions ``e`` (degrees) about the middle one: (N·len(y), 3) each."""
    d0 = direction(alphas, way)
    perp = np.stack([d0[:, 2], 0 * d0[:, 0], -d0[:, 0]], axis=1)
    y, e = np.asarray(y, float), np.radians(np.asarray(e, float))
    D = np.cos(e)[None, :, None] * d0[:, None, :] + np.sin(e)[None, :, None] * perp[:, None, :]
    P = np.array([off, 0.0, 0.0]) - rho * d0[:, None, :] + y[None, :, None] * perp[:, None, :]
    return P.reshape(-1, 3), D.reshape(-1, 3)


def bundle(light: K.Light) -> tuple[np.ndarray, np.ndarray]:
    """The rays that carry the light: the middles of equal parts of its width and of its spread."""
    y = ((np.arange(light.places) + 0.5) / light.places - 0.5) * light.width
    e = ((np.arange(light.directions) + 0.5) / light.directions - 0.5) * 2.0 * light.spread
    Y, E = np.meshgrid(y, e, indexing="ij")
    return Y.ravel(), E.ravel()


def outline(light: K.Light, fan: int = 5) -> tuple[np.ndarray, np.ndarray]:
    """The rays that are drawn, and that mark the light's edges on the scale: its middle and its outermost ones (a lamp's
    from both edges of its slit, at both ends of its spread; ``fan`` 3: one from each edge)."""
    w, s = 0.5 * light.width, light.spread
    if s > 0 and fan == 5:
        return np.array([-w, -w, 0.0, w, w]), np.array([-s, s, 0.0, -s, s])
    return np.array([-w, 0.0, w]), np.array([-s, 0.0, s])


def _trace(sc, lam: float, P, D, fields=True) -> list:
    """The trace of many rays in chunks: [(the first ray's number, SceneRays), ...]."""
    return [(k, R.trace_scene(sc, lam, P[k:k + CHUNK], D[k:k + CHUNK], floor=FLOOR, max_events=EVENTS,
                              keep_fields=fields)) for k in range(0, len(P), CHUNK)]


REFRACTED, REFLECTED, SENT_BACK = 1, 2, 3  # what a drawn ray that leaves the block is (``kit.Drawn``'s ``kinds``)


def _groups(r, flats) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The escaping segments of the refracted light (no reflection on the way), of the light the flat side reflected —
    at one flat face, or to and fro between the two faces of a cell's wall and back —, and of the light that the round
    face sent back at least once."""
    flat = np.ones(len(r.parent), bool)  # every reflection on the way was at a flat face
    for g in range(1, int(r.gen.max()) + 1):
        k = np.flatnonzero(r.gen == g)
        p = r.parent[k]
        flat[k] = flat[p] & (~np.isin(r.born[k], (2, 3)) | np.isin(r.surface[p], flats))
    esc = r.escaping
    return (np.flatnonzero(esc & (r.n_fresnel == 0)), np.flatnonzero(esc & (r.n_fresnel % 2 == 1) & flat),
            np.flatnonzero(esc & ~flat))


def measure(block: str, way: str, light: str, alphas, off: float = 0.0, fan: int = 5, draw: bool = True) -> dict:
    """Everything about a point at the angles ``alphas``: ``refr``, ``refl``: arrays over the angles — ``share`` (of the
    light sent, seen by the eye), ``s``, ``p`` (the same for polarised light), ``mid``, ``lo``, ``hi`` (degrees on the
    scale; NaN where no light goes), ``by`` (angles × wavelengths: each one's share), ``dir`` (the middle's direction)
    —, ``back`` (out of the block: the light that leaves through the flat face after a reflection, mostly at the round
    one), ``drawn`` (``kit.Drawn``), ``balance`` (the ledgers' largest gap), ``thin`` (the middle ray alone, ``_thin``:
    angles × drawn wavelengths)."""
    b, li, sc = K.BLOCKS[block], K.LIGHTS[light], scene(block)
    alphas = [float(a) for a in alphas]
    n, flats = len(alphas), [i for i, s in enumerate(sc.surfaces) if ":flat" in s.name]
    seen, m = li.seen(), li.places * li.directions
    sides = {"refr": 1.0 if way == "into" else -1.0, "refl": -1.0 if way == "into" else 1.0}
    out = {g: {"by": np.zeros((n, len(li.lams))), "s": np.zeros(n), "p": np.zeros(n), "sum": np.zeros(n),
               "dsum": np.zeros(n), "lo": np.full(n, np.inf), "hi": np.full(n, -np.inf)} for g in sides}
    balance, back = 0.0, np.zeros((n, len(li.lams)))

    def book(r, k0, per, w, whole):
        for g, idx in zip(("refr", "refl"), _groups(r, flats)[:2]):
            if not len(idx):
                continue
            o, pw, G = (r.origin[idx] + k0) // per, r.power0[idx], out[g]
            ang = OD.rim_angles(r.P0[idx], r.D[idx], b.rho, sides[g])
            k = r.n_fresnel[idx] <= 1  # the edges are those of the light reflected once
            np.minimum.at(G["lo"], o[k], ang[k])
            np.maximum.at(G["hi"], o[k], ang[k])
            if not whole:
                continue
            E = r.fields0[idx]
            tau = pw / (0.5 * np.einsum("ikj,ikj->i", E, E.conj()).real)
            s = tau * np.einsum("ik,ik->i", E[:, :, 1], E[:, :, 1].conj()).real  # the field along the disc's axis
            dr = np.degrees(np.arctan2(r.D[idx, 0], sides[g] * r.D[idx, 2]))
            for key, v in (("s", w * s), ("p", w * (2.0 * pw - s)), ("sum", w * pw * ang), ("dsum", w * pw * dr)):
                np.add.at(G[key], o, v / per)
            np.add.at(G["by"][:, il], o, pw / per)

    y, e = bundle(li)
    P, D = rays(alphas, way, li, off, b.rho, y, e)
    yo, eo = outline(li, fan)
    Po, Do = rays(alphas, way, li, off, b.rho, yo, eo)
    fo = len(yo)
    where, number = np.repeat(np.arange(n), fo), np.tile(np.arange(fo), n)
    drawn, end, kept = K.Drawn(), K.to_circle(b.rho), []
    thin = {q: np.full((n, len(li.shown)), np.nan) for q in ("inner", "air", "refl")}
    for il, lam in enumerate(li.lams):
        for k0, r in _trace(sc, lam, P, D):
            balance = max(balance, abs(r.ledger["balance"]) / r.ledger["launched"])
            book(r, k0, m, seen[il], True)
            if way == "out":  # through the flat face after a reflection: what the round face sent back to it
                q = np.flatnonzero(r.escaping & (r.n_fresnel > 0) & (r.D[:, 2] < 0))
                q = q[np.isin(r.surface[r.parent[q]], flats)]
                np.add.at(back[:, il], (r.origin[q] + k0) // m, r.power0[q] / m)
        if il not in li.shown:
            continue
        js = li.shown.index(il)
        for k0, r in _trace(sc, lam, Po, Do):
            book(r, k0, fo, 0.0, False)
            sel = slice(k0, k0 + CHUNK)
            if draw:
                kept.append((r, where[sel], number[sel], js))
            _thin(r, b, where[sel], number[sel] == fo // 2, js, way, flats, thin)
    for G in out.values():
        G["share"] = G["by"] @ seen
        with np.errstate(invalid="ignore", divide="ignore"):
            G["mid"], G["dir"] = G.pop("sum") / G["share"], G.pop("dsum") / G["share"]
        for q in ("mid", "dir", "lo", "hi"):
            G[q] = np.where(np.isfinite(G[q]) & (G["share"] >= GONE), G[q], np.nan)
    for r, at, ray, js in kept:
        kind = np.zeros(len(r.parent), np.uint8)
        k, *more = _groups(r, flats)
        for what, idx in zip((REFRACTED, REFLECTED, SENT_BACK), (k, *more)):
            kind[idx] = what
        drawn.add(r, at, ray, js, end, skip=k[out["refr"]["share"][at[r.origin[k]]] < GONE], kind=kind)
    return {"alphas": alphas, "block": block, "way": way, "light": light, "off": float(off), "balance": balance,
            "thin": thin, "drawn": drawn, "back": back @ seen, **out}


def sent_back(r: dict) -> float:
    """The most light that still leaves through the flat face where the refracted light is gone (a share of the light sent;
    ``measure``'s ``back``): the round face sent it back, and it leaves on the other side of the normal."""
    gone = r["refr"]["share"] < GONE
    return float(r["back"][gone].max()) if gone.any() else 0.0


def beside(r: dict) -> float:
    """The most light, over the angles, that goes neither with the refracted nor with the reflected light (a share of the
    light sent): the round face sent it back."""
    return float((1.0 - r["refr"]["share"] - r["refl"]["share"]).max())


def _thin(r, block: K.Block, where, middle, js: int, way: str, flats, thin):
    """The middle ray at the flat face: its angle from the normal in the block's medium (``inner``) and in the air beyond
    the face (``air``, NaN where it is totally reflected), and the share of the light it brought to the face that is
    reflected there (``refl``: of the first flat face it meets)."""
    med = r.media.index(K.MEDIA[block.medium])
    straight = (r.n_fresnel == 0) & middle[r.origin]
    deg = np.degrees(np.arctan2(r.D[:, 0], np.abs(r.D[:, 2])))
    k = np.flatnonzero(straight & (r.medium == med))
    thin["inner"][where[r.origin[k]], js] = deg[k]
    k = np.flatnonzero(straight & (r.gen == 0)) if way == "into" else np.flatnonzero(straight & r.escaping)
    thin["air"][where[r.origin[k]], js] = deg[k]
    face = flats[0] if way == "into" else flats[-1]
    k = np.flatnonzero((r.gen > 0) & np.isin(r.born, (2, 3)) & (r.n_fresnel == 1) & middle[r.origin])
    k = k[(r.surface[r.parent[k]] == face)]
    thin["refl"][where[r.origin[k]], js] = r.power0[k] / r.power1[r.parent[k]]


def set_on_scale(alpha: float, way: str, off: float, rho: float) -> float:
    """Where the middle of the incident light crosses the scale, as an angle of incidence (degrees): the angle set when
    the light is aimed at the centre, another when it misses it by ``off``."""
    side = -1.0 if way == "into" else 1.0
    return -OD.rim_angle((off, 0.0, 0.0), -direction(alpha, way)[0], rho, side)


# --- what a student takes from the readings ---------------------------------------------------------------------------
def slope(x, y) -> tuple[float, float, float]:
    """The slope of y = k x through zero; the slope and the free term of y = k x + c (least squares, equal weights)."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    k0 = float(x @ y / (x @ x))
    dx = x - x.mean()
    k1 = float(dx @ (y - y.mean()) / (dx @ dx))
    return k0, k1, float(y.mean() - k1 * x.mean())


def falls_below(alphas, share, level: float) -> float:
    """The angle at which a share that falls with the angle passes ``level`` (linear between the positions)."""
    a, s = np.asarray(alphas, float), np.asarray(share, float)
    k = int(np.flatnonzero(s > level).max())
    if k + 1 >= len(a):
        raise ValueError("the share does not fall below the level on these positions")
    return float(a[k] + (a[k + 1] - a[k]) * (s[k] - level) / (s[k] - s[k + 1]))
