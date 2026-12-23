# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The mirror bench of S34 (design ``lfphys/sources/explore_AB4_2026-12-19_design.md`` §3.2, Explore «Image in a
plane mirror» and «Concave and convex mirror», Lab part 3): the apparatus and the orchestration over the engine, no
physics of its own.

**The bench.** S36's backlit picture (``kit``) faces a mirror along the bench: the picture's plane at z = −d, the
mirror's vertex (its pole) at the origin, its axis along the bench turned by the ``tilt`` about the horizontal x axis
(a real concave-mirror bench turns its mirror so that the screen stands beside the picture's light: STATUS V59). The
light comes back along the *reflected axis*, the bench's axis reflected by the mirror's (turned by twice the tilt), and
the screen slides along it: its position s is its distance from the pole along that axis. Around the picture stands
its lightbox (an opaque face 70 mm square just behind the picture's plane): the light that comes back to it is
absorbed. An iris (Lab part 3) stands 3 mm before the mirror's rim, turned with it.

**The screens' images** are ``core.optics.imaging.image_screens``'s (the non-sequential trace with the metal's and the
glass's Fresnel factors, the screen's own shadow on the incoming light, every screen position its own set-up), at the
nine wavelengths of the kit, binned at BASE² over the screen's window and summed into the finest resolution of
``RES_LADDER`` that the plane's blur asks for and its sampling error (two independent halves) allows: S36's rule (the
relative rms on the lit pixels ≤ 3 %), coarsened down to 8²; where even 8² does not reach it (a dim patch far from
the mirror, or a card's shadow edge), its noise as the strip shows it is held to ≤ 1 % of the strip's white (one
exposure for every screen). **The picture's direct light** is not in ``image_screens``: a screen whose face could see
the picture directly (its face towards the picture and inside the picture's emitting half-space) is not built here
(``direct_light``), so no shown screen lacks light it would receive.

**The readouts** come from exact rays of single picture points (``spots``): the luminous-weighted (white light)
centroid and RMS of the light that lands on each screen position (the screen's shadow included: a ray that the screen
stops on its way to the mirror does not land), their RMS across and along (x, y of the screen), the «F»'s height
between the centroids of its two ends; the sharpest image (the smallest RMS of the picture's centre) by a scan; and
**the image of near-pole rays** (``near_pole_image``): two pairs of rays near the pole, in the plane of the tilt
(tangential) and across it (sagittal), their lines' crossings extrapolated to the pole — the paraxial image, real in
front of the mirror (s > 0) or virtual behind it (s < 0, where the reflected rays seem to come from). The mirror
formula (1/d + 1/d′ = 2/R) and Coddington's equations are shown beside these as references, never in their place.

Coordinates: x horizontal (across the bench), y up, z along the bench from the picture to the mirror; mm, nm.
"""

from __future__ import annotations

import math
import os

import numpy as np

from lfphys.codes import code_of
from lfphys.core.optics import imaging as I
from lfphys.core.optics import rays as R
from lfphys.i18n import T
from lfphys.theories.approx import ray_optics as RO

from . import kit as K

BASE = 384  # the binning of the traced images (divisible by every entry of RES_LADDER)
RES_LADDER = (128, 96, 64, 48, 32, 24, 16, 12, 8)
SAMPLING_TOL = 0.03  # the image's own relative rms sampling error (S36's)
DISPLAY_TOL = 0.01  # or its rms sampling error against the strip's white (one exposure for the strip, as shown)
WINDOWS = {"card": 60.0, "small": 10.0}  # mm: the screen (a card as large as its window: its shadow)
RAYS = {"atlas": (24, 48), "coarse": (16, 32)}  # rays per picture pixel and wavelength: 1152 or 512
FLOOR = 1e-4  # the trace's power floor in the images (a share of each launched ray; the light below it is booked)
LIGHTBOX = 35.0  # mm: the lightbox's half-size around the picture
IRIS_GAP = 3.0  # mm before the mirror's rim
EYE_H = 1e-2  # the near-pole rays' height, a share of the clear radius (and twice it: Richardson)
SPOT_RAYS = (24, 48)


class BenchError(ValueError):
    """A set-up the bench cannot build: ``text`` and ``hint`` for the owner (``lfviz.errors.Refusal``)."""

    def __init__(self, text, hint=None):
        super().__init__(text)
        self.text, self.hint = text, hint


# --- the bench --------------------------------------------------------------------------------------------------------
def mirror_pose(tilt: float) -> R.Pose:
    """The mirror's pose: its vertex at the origin, its axis (pointing away from the picture, into the mirror) the
    bench's +z turned by ``tilt`` degrees about x."""
    return R.Pose.rotated((0.0, 0.0, 0.0), rx=float(tilt))


def reflected_axis(tilt: float) -> np.ndarray:
    """The bench's axis reflected at the pole: d − 2 (d·n) n for d = +z and the mirror's axis n."""
    n = mirror_pose(tilt).matrix[:, 2]
    d = np.array([0.0, 0.0, 1.0])
    return d - 2.0 * float(d @ n) * n


def build(params: dict) -> dict:
    """The bench of ``params``: the scene (the mirror, the lightbox, the iris), the picture's plane, the screens'
    frame. Raises ``BenchError``."""
    kind = params.get("mirror", "concave")
    if kind not in ("al", "silvered", "gold", "concave", "parabolic", "convex"):
        raise BenchError(T("unknown mirror {m}", m=str(kind)))
    d = float(params["d_mm"])
    tilt = float(params.get("tilt", 0.0))
    t = float(params.get("t_mm", 4.0))
    iris = float(params.get("iris_mm", 0.0))
    window = WINDOWS.get(params.get("screen", "card"))
    if window is None:
        raise BenchError(T("unknown screen {s}", s=str(params.get("screen"))))
    pose = mirror_pose(tilt)
    surfs = []
    try:
        if kind == "silvered":
            surfs += R.plate(pose, t, K.SEMI, K.GLASS, back="mirror", coating=K.SILVER, name="mirror")
        else:
            Rv = {"concave": -K.R_CURVED, "parabolic": -K.R_CURVED, "convex": K.R_CURVED}.get(kind, math.inf)
            Kc = -1.0 if kind == "parabolic" else 0.0
            surfs.append(R.PosedSurface(R.Quadric(Rv, Kc), pose, R.Circle(K.SEMI), "mirror",
                                        coating=K.coating_of(kind), name="mirror"))
    except ValueError as e:
        raise BenchError(e.args[0] if e.args else T("the mirror cannot be built"), None) from e
    shape = surfs[0].shape
    sag_rim = float(shape.sag(K.SEMI))
    if iris > 0:
        if iris >= K.SEMI:
            raise BenchError(T("the iris's radius {a:g} mm is not smaller than the mirror's {r:g} mm", a=iris,
                               r=K.SEMI), T("choose a smaller iris, or none"))
        z_iris = min(0.0, sag_rim) - IRIS_GAP  # local z: before the rim (or the pole) on the picture's side
        p_iris = R.Pose(tuple(pose.points_to_global(np.array([[0.0, 0.0, z_iris]]))[0]), tuple(pose.matrix[:, 2]))
        surfs.append(R.PosedSurface(R.Quadric(), p_iris, R.Annulus(iris, 40.0), "stop", name="iris"))
    if d < 40.0:
        raise BenchError(T("the picture at {d:g} mm is too near the mirror", d=d), T("put it 40 mm away or more"))
    surfs.append(R.PosedSurface(R.Quadric(), R.Pose((0.0, 0.0, -d - 0.5)), R.Rect(LIGHTBOX, LIGHTBOX), "stop",
                                name="lightbox"))
    sc = R.Scene(surfs)
    return {"scene": sc, "kind": kind, "d": d, "tilt": tilt, "t": t, "iris": iris, "window": window, "pose": pose,
            "rd": reflected_axis(tilt), "z_pic": -d, "sag_rim": sag_rim, "entrance": 0,
            "R": None if math.isinf(getattr(shape, "R", math.inf)) else float(shape.R),
            "K": float(getattr(shape, "K", 0.0))}


def screens(bench: dict, distances) -> I.Screens:
    """The screens along the reflected axis from the pole (``up``: the global y, so that their y stays up)."""
    return I.Screens((0.0, 0.0, 0.0), tuple(bench["rd"]), list(distances), up=(0.0, 1.0, 0.0))


def path_ok(kind: str, n_mirror, n_partial, gen) -> np.ndarray:
    """The rays of the main image: one reflection by the metal (for the back-silvered mirror: through the front face,
    the silver, back through the front face: no partial reflection)."""
    return (np.asarray(n_mirror) == 1) & (np.asarray(n_partial) == 0)


# --- school laws beside the traced ones -------------------------------------------------------------------------------
def school_laws(bench: dict) -> dict:
    """The mirror formula (1/d + 1/d′ = 1/f with f = R/2: ``ray_optics.image_distance``, the thin-lens equation's form)
    and Coddington's equations for the tilted sphere (1/d + 1/s_t = 2/(R cos θ), 1/d + 1/s_s = 2 cos θ/R; a plane
    mirror: −d), with distances from the pole: d′ > 0 in front of the mirror (real), < 0 behind it (virtual)."""
    d, th = bench["d"], math.radians(bench["tilt"])
    if bench["R"] is None:
        return {"f": None, "s_formula": -d, "s_t": -d, "s_s": -d, "m_formula": 1.0}
    f = -bench["R"] / 2.0  # a concave mirror (R < 0 in the engine's sign: its centre towards the picture) f > 0
    s = RO.image_distance(f, d)
    st = 1.0 / (2.0 / (-bench["R"] * math.cos(th)) - 1.0 / d)
    ss = 1.0 / (2.0 * math.cos(th) / (-bench["R"]) - 1.0 / d)
    return {"f": f, "s_formula": float(s), "s_t": float(st), "s_s": float(ss), "m_formula": float(-s / d)}


# --- rays of single points --------------------------------------------------------------------------------------------
def surface_area_vector(shape, ux, uy) -> np.ndarray:
    """The vector area of the mirror's surface z = f(x, y) per unit of its local x-y projection (local coordinates,
    (n, 3)): (−∂f/∂x, −∂f/∂y, 1). For the quadric of revolution f = c r² / (1 + √(1 − (1 + K) c² r²)) (``R.Quadric``:
    c = 1/R, the conic constant K), ∂f/∂x = c x / √(1 − (1 + K) c² r²); a plane gives (0, 0, 1)."""
    ux, uy = np.asarray(ux, float), np.asarray(uy, float)
    c = float(getattr(shape, "c", 0.0))
    K = float(getattr(shape, "K", 0.0))
    if c == 0.0:
        return np.stack([np.zeros_like(ux), np.zeros_like(uy), np.ones_like(ux)], axis=-1)
    q = np.sqrt(1.0 - (1.0 + K) * c * c * (ux * ux + uy * uy))
    return np.stack([-c * ux / q, -c * uy / q, np.ones_like(ux)], axis=-1)


def _toward_mirror(bench: dict, O, ux, uy):
    """Rays from the points O (n, 3) to the points (ux, uy) of the mirror's clear disc (local x, y; on its surface, or
    on the plate's front face), and each ray's weight cos θ_o dΩ / dA_proj: the picture's cos θ_o (its emitting
    normal +z) times the solid angle of the surface patch over its local x-y projection, |D·N| / r² with N the
    surface's vector area per projected area (``surface_area_vector``: exact for a surface given over its local plane,
    the slope included; review AB4-S34 F-4)."""
    pose = bench["pose"]
    shape = bench["scene"].surfaces[0].shape
    r = np.hypot(ux, uy)
    Q = pose.points_to_global(np.stack([ux, uy, shape.sag(r)], axis=-1))
    d = Q - O
    L = np.linalg.norm(d, axis=1)
    D = d / L[:, None]
    N = surface_area_vector(shape, ux, uy) @ pose.matrix.T  # local → global (the pose's columns are its axes)
    w = np.maximum(D[:, 2], 0.0) * np.abs(np.einsum("ij,ij->i", D, N)) / (L * L)
    return D, w


def _aperture(bench: dict) -> float:
    return min(K.SEMI, bench["iris"]) if bench["iris"] > 0 else K.SEMI


def spots(bench: dict, points, distances, *, rays=SPOT_RAYS, seed: int = 0, lams=K.LAMS, shadow=True) -> dict:
    """The white light's spots of the picture's points ``points`` [(x, y), …] on the screens at ``distances``: per
    point and screen the luminous-weighted centroid (x, y of the screen), the RMS radius, the RMS across (x) and along
    (y), and the light's share that lands (of the light reaching the mirror). Rays from each point over the mirror's
    clear disc (a jittered equal-area grid of ``rays`` cells), traced with Fresnel's split; the main image's path only
    (``path_ok``); with ``shadow`` a ray whose way to the mirror crosses the screen's card (``WINDOWS``) does not land
    there."""
    sc, kind = bench["scene"], bench["kind"]
    dist = np.asarray(distances, float)
    o = np.zeros(3)
    scr = screens(bench, dist)
    _, ex, ey, ax = scr.frame
    lams = np.asarray(lams, float)
    wl = K.white_radiance(lams) * K.luminous_weights(lams)
    rng = np.random.default_rng(seed)
    a = _aperture(bench)
    half = bench["window"] / 2.0
    out = {k: np.full((len(points), len(dist)), np.nan) for k in ("cx", "cy", "rms", "rx", "ry", "share")}
    for ip, (x, y) in enumerate(points):
        ux, uy = I.disc_cells(int(rays[0]), int(rays[1]), rng, jitter=True)
        ux, uy = a * ux[0], a * uy[0]
        O = np.repeat(np.array([[x, y, bench["z_pic"]]]), len(ux), 0)
        D, g = _toward_mirror(bench, O, ux, uy)
        S0, S1, S2, Sx, Sy = (np.zeros(len(dist)) for _ in range(5))
        S1y = np.zeros(len(dist))
        tot = 0.0
        for il, lam in enumerate(lams):
            r = R.trace_scene(sc, float(lam), O, D, floor=1e-6)
            first = r.gen == 0
            tot += float((g * wl[il]).sum())
            sel = np.flatnonzero(path_ok(kind, r.n_mirror, r.n_partial, r.gen) & (r.medium == 0) & (r.D @ ax > 0))
            if not sel.size:
                continue
            pw = r.power0[sel] * g[r.origin[sel]] * wl[il]
            s0 = (r.P0[sel] - o) @ ax
            da = r.D[sel] @ ax
            # the launched segment of each ray (its way to the mirror): where it crosses each screen's plane
            l0 = np.flatnonzero(first)
            P0l, Dl, Ll = r.P0[l0], r.D[l0], r.length[l0]
            for kz, s in enumerate(dist):
                tt = (s - s0) / da
                ok = (tt > 0) & (tt <= r.length[sel])
                X = r.P0[sel] + tt[:, None] * r.D[sel]
                u, v = (X - o) @ ex, (X - o) @ ey
                if shadow:
                    with np.errstate(divide="ignore", invalid="ignore"):
                        tl = (s - (P0l - o) @ ax) / (Dl @ ax)
                    Xl = P0l + tl[:, None] * Dl
                    ul, vl = (Xl - o) @ ex, (Xl - o) @ ey
                    blocked = np.zeros(len(O), bool)
                    blocked[r.origin[l0]] = (tl > 0) & (tl <= Ll) & (np.abs(ul) <= half) & (np.abs(vl) <= half)
                    ok &= ~blocked[r.origin[sel]]
                w = pw[ok]
                S0[kz] += w.sum()
                Sx[kz] += (w * u[ok]).sum()
                Sy[kz] += (w * v[ok]).sum()
                S1[kz] += (w * u[ok] ** 2).sum()
                S1y[kz] += (w * v[ok] ** 2).sum()
        with np.errstate(divide="ignore", invalid="ignore"):
            cx, cy = Sx / S0, Sy / S0
            vx, vy = np.maximum(S1 / S0 - cx * cx, 0.0), np.maximum(S1y / S0 - cy * cy, 0.0)
        live = S0 > 0
        out["cx"][ip, live], out["cy"][ip, live] = cx[live], cy[live]
        out["rx"][ip, live], out["ry"][ip, live] = np.sqrt(vx[live]), np.sqrt(vy[live])
        out["rms"][ip, live] = np.sqrt(vx[live] + vy[live])
        out["share"][ip] = S0 / tot if tot > 0 else np.nan
    return out


def _lines_meet(P1, D1, P2, D2) -> np.ndarray:
    """The midpoint of the shortest segment between two lines (their crossing when they meet)."""
    w0 = P1 - P2
    a, b, c = D1 @ D1, D1 @ D2, D2 @ D2
    d, e = D1 @ w0, D2 @ w0
    den = a * c - b * b
    s = (b * e - c * d) / den
    t = (a * e - b * d) / den
    return 0.5 * ((P1 + s * D1) + (P2 + t * D2))


def _pole_pairs(bench: dict, point, lam: float, which: str, h: float) -> tuple:
    """The crossings of two pairs of rays at ±h from the pole: in the plane of the tilt (y) and across it (x)."""
    sc, kind = bench["scene"], bench["kind"]
    ux = np.array([0.0, 0.0, h, -h])
    uy = np.array([h, -h, 0.0, 0.0])
    O = np.repeat(np.array([[point[0], point[1], bench["z_pic"]]]), 4, 0)
    D, _ = _toward_mirror(bench, O, ux, uy)
    r = R.trace_scene(sc, float(lam), O, D, floor=1e-9)
    if which == "front":
        sel = (r.n_mirror == 0) & (r.n_partial == 1) & (r.gen == 1)
    else:
        sel = path_ok(kind, r.n_mirror, r.n_partial, r.gen) & (r.medium == 0) & (r.D @ bench["rd"] > 0)
    seg = {int(r.origin[k]): k for k in np.flatnonzero(sel)}
    if len(seg) < 4:
        return None, None
    k = [seg[i] for i in range(4)]
    return (_lines_meet(r.P0[k[0]], r.D[k[0]], r.P0[k[1]], r.D[k[1]]),
            _lines_meet(r.P0[k[2]], r.D[k[2]], r.P0[k[3]], r.D[k[3]]))


def near_pole_image(bench: dict, point=(0.0, 0.0), lam: float = K.LAM_MID, which: str = "main") -> dict:
    """The image of a picture point by near-pole rays (the paraxial limit of exact rays): two rays at ±h from the pole
    in the plane of the tilt (y: tangential) and two across it (x: sagittal), each pair's outgoing lines crossed, at
    h = 10⁻² and 2·10⁻² of the clear radius and extrapolated to h → 0 (Richardson: the crossing moves as h², so
    (4 X(h) − X(2h))/3 leaves an error of order h⁴; nearer rays would meet at too small an angle for the round-off).
    ``which``: the main image (``path_ok``) or, for the back-silvered mirror, the front face's (``front``). Returns
    s_t, s_s (along the reflected axis from the pole: > 0 real, < 0 virtual, behind the mirror) and the image points
    (global)."""
    h = EYE_H * K.SEMI
    a_t, a_s = _pole_pairs(bench, point, lam, which, h)
    b_t, b_s = _pole_pairs(bench, point, lam, which, 2.0 * h)
    if a_t is None or b_t is None:
        return {"s_t": None, "s_s": None, "X_t": None, "X_s": None}
    Xt = (4.0 * a_t - b_t) / 3.0
    Xs = (4.0 * a_s - b_s) / 3.0
    rd = bench["rd"]
    return {"s_t": float(Xt @ rd), "s_s": float(Xs @ rd), "X_t": Xt, "X_s": Xs}


# --- the screens' positions -------------------------------------------------------------------------------------------
def s_min(bench: dict) -> float:
    """The nearest screen position (whole mm) whose plane clears the mirror's body by 2 mm (its rim points and the
    plate's back all lie behind it, seen along the reflected axis)."""
    pose, rd = bench["pose"], bench["rd"]
    phi = np.linspace(0.0, 2 * math.pi, 73)
    back = bench["t"] if bench["kind"] == "silvered" else 0.0
    pts = []
    for zl in (bench["sag_rim"], 0.0, back, bench["sag_rim"] + back):
        pts.append(pose.points_to_global(np.stack([K.SEMI * np.cos(phi), K.SEMI * np.sin(phi),
                                                   np.full(phi.shape, zl)], axis=1)))
    far = float(np.max(np.concatenate(pts) @ rd))
    return float(math.ceil(far + 2.0))


def direct_light(bench: dict, s: float, n: int = 9) -> bool:
    """True when the screen card at s could receive the picture's direct light: some point of the picture and some
    point of the card (each on a 9 × 9 grid over its square, corners included) such that the light from the one to
    the other travels into the picture's emitting half-space (+z) and lands on the card's face (along the reflected
    axis) — such a screen is not built (``image_screens`` leaves that light out); the mirror's own shade of such
    light is not counted (conservative)."""
    scr = screens(bench, [s])
    o, ex, ey, ax = scr.frame
    c = o + s * ax
    g = np.linspace(-1.0, 1.0, n)
    h = bench["window"] / 2.0
    card = (c[None, None, :] + h * g[:, None, None] * ex[None, None, :] + h * g[None, :, None] * ey[None, None, :])
    card = card.reshape(-1, 3)
    p = K.PICTURE_SIZE / 2.0
    X, Y = np.meshgrid(p * g, p * g)
    pic = np.stack([X.ravel(), Y.ravel(), np.full(X.size, bench["z_pic"])], axis=1)
    dv = card[None, :, :] - pic[:, None, :]
    return bool(np.any((dv @ ax > 0) & (dv[..., 2] > 1e-9)))


MAX_POSITIONS = 60  # a set-up's screen positions at most (the atlases' largest point has 57; F-2 of review AB4-S34)


def positions(bench: dict, laws: dict, best: dict, fine: bool = False) -> tuple[list[float], dict]:
    """The screen's positions (whole millimetres, or half millimetres with ``fine``) along the reflected axis, and
    what was left out. A real image (the near-pole image in front of the mirror and a smallest blur found): every
    millimetre within 6 mm of the smallest blur and around the tangential and sagittal near-pole images, two
    positions 5 and 10 mm beyond each end, two 30 and 50 mm farther, and up to six evenly from the nearest position;
    no real image: 0, 5, 10, 20, 40, 60, 80, 100, 150, 200 and 300 mm beyond the nearest. ``fine`` (Lab part 3's far
    picture): every half millimetre from 4 mm before the nearest of them to 4 mm beyond the farthest, and four positions
    10 and 20 mm beyond each end. Left out: positions nearer than the mirror's body allows (``s_min``), at a tilt of 0°
    those at or beyond the picture's lightbox (it stands on the axis), and those whose card would see the picture
    directly (``direct_light``)."""
    z0 = s_min(bench)
    np_ = [v for v in (laws.get("s_t"), laws.get("s_s")) if v is not None and v > z0 + 8.0]
    real = [v for v in (best.get("s_best"), best.get("s_bx"), best.get("s_by")) if v is not None] if np_ else []
    if real:
        lo = min(real + np_)
        hi = max(real + np_)
        if fine:
            a, b = math.floor(2 * (lo - 4.0)) / 2, math.ceil(2 * (hi + 4.0)) / 2
            run = [a + 0.5 * k for k in range(int(round(2 * (b - a))) + 1)]
            pos = run + [a - 20, a - 10, b + 10, b + 20]
        else:
            a, b = round(lo) - 6, round(hi) + 6
            run = list(range(int(a), int(b) + 1))
            pos = run + [a - 10, a - 5, b + 5, b + 10, b + 30, b + 50]
            top = a - 20
            if top > z0:
                k = int(min(6, max(1, math.ceil((top - z0) / 20.0))))
                pos += [round(v) for v in np.linspace(z0, top, k + 1)[:-1]]
    else:
        pos = [z0 + dz for dz in (0, 5, 10, 20, 40, 60, 80, 100, 150, 200, 300)]
    kept, left = [], {"near": 0, "lightbox": 0, "direct": 0}
    for s in sorted({float(v) for v in pos}):
        if s < z0:
            left["near"] += 1
        elif bench["tilt"] == 0.0 and s >= bench["d"] - 3.0:
            left["lightbox"] += 1
        elif direct_light(bench, s):
            left["direct"] += 1
        else:
            kept.append(s)
    return kept, left


def smallest_blur(bench: dict, laws: dict, seed: int = 0) -> dict:
    """Where the picture centre's white spot is smallest (RMS; and across, along) in front of the mirror without the
    screen's shadow (where a card would focus the light it lets through): a scan at 0.5 mm from the nearest position
    to 60 mm beyond the farther near-pole image, refined at 0.02 mm. None without a real near-pole image (the light
    only spreads in front of the mirror: ``why`` «virtual»), when the smallest is at an end of the scan («end»), or
    when it is at the last position (or the first) where the light still lands: the light is stopped there — at 0° by
    the picture's lightbox, which stands on the reflected axis — before it gathers («stopped», ``stop_at`` the last
    lit position; review AB4-S34 F-1: the scan's minimum there is the stop, not a sharpest place)."""
    z0 = s_min(bench)
    front = [v for v in (laws["s_t"], laws["s_s"]) if v is not None and v > z0 + 8.0]
    if not front:  # the near-pole image is virtual (or at the mirror): the light only spreads in front of it
        return {"s_best": None, "s_bx": None, "s_by": None, "why": "virtual"}
    far = max(front) + 60.0
    zs = np.arange(z0, far + 1e-9, 0.5)
    sp = spots(bench, [(0.0, 0.0)], zs, seed=seed, shadow=False)
    out, why = {}, {}
    for key, name in (("rms", "s_best"), ("rx", "s_bx"), ("ry", "s_by")):
        v = sp[key][0]
        lit = np.flatnonzero(np.isfinite(v))
        out[name] = None
        if not lit.size:
            why[name] = "dark"
            continue
        k = int(np.nanargmin(v))
        if k == 0 or k == len(zs) - 1:
            why[name] = "end"
            continue
        if k == lit[-1] or k == lit[0]:  # the light stops landing just beyond it: stopped, not gathered
            why[name] = "stopped"
            out["stop_at"] = float(zs[lit[-1]])
            continue
        fine = np.arange(zs[k] - 1.0, zs[k] + 1.0 + 1e-9, 0.02)
        sf = spots(bench, [(0.0, 0.0)], fine, seed=seed, shadow=False)[key][0]
        litf = np.flatnonzero(np.isfinite(sf))
        j = int(np.nanargmin(sf))
        if j == litf[-1] and litf[-1] < len(fine) - 1:  # the refined minimum is where the light stops landing
            why[name] = "stopped"
            out["stop_at"] = float(fine[litf[-1]])
            continue
        out[name] = float(fine[j])
        out[name.replace("s_", "r_")] = float(sf[j])
    if why:
        out["why"] = why.get("s_best") or next(iter(why.values()))
    return out


# --- the images -------------------------------------------------------------------------------------------------------
def _block(a: np.ndarray, k: int) -> np.ndarray:
    *lead, n, m = a.shape
    return a.reshape(*lead, n // k, k, m // k, k).sum(axis=(-3, -1))


def _rel_error(img: np.ndarray, err: np.ndarray, lit: float = 0.05) -> float:
    mx = img.max()
    if not mx > 0:
        return float("nan")
    m = img > lit * mx
    return float(np.sqrt(np.mean((err[m] / img[m]) ** 2)))


def strip_white(st: dict, n: int = 64) -> float:
    """The strip's white: the 99.5th percentile of the lit pixels' luminance (lux, pixel averages at n²) over every
    screen of the strip (the view shows the strip with one exposure)."""
    k = BASE // n
    Y = _block(st["XYZ"][..., 1].astype(np.float64), k) / (k * k)
    top = float(Y.max())
    lit = Y[Y > 1e-3 * top] if top > 0 else Y.ravel()
    return float(np.quantile(lit, 0.995)) if lit.size else 0.0


def choose_resolution(Ey: np.ndarray, hy: np.ndarray, rms_blur: float, window: float,
                      white: float = 0.0) -> tuple[int, float, float]:
    """A plane's pixels (S36's rule on this window): the finest of RES_LADDER whose pixel is not much finer than the
    blur (the RMS of the picture's centre below 1/120 of the window: 128²; below 1/40: 96²; else 64²), coarsened while
    the image's relative rms sampling error on its lit pixels exceeds SAMPLING_TOL (S36's measure), down to the
    ladder's last; there its rms error against the strip's ``white`` (the noise as the screen shows it, one exposure
    for the strip) is what the check holds to DISPLAY_TOL (a dim patch's few edge rays). Returns (pixels, the relative
    error, the error against the white)."""
    if math.isfinite(rms_blur) and rms_blur < window / 120.0:
        start = 128
    elif math.isfinite(rms_blur) and rms_blur < window / 40.0:
        start = 96
    else:
        start = 64
    err, disp = float("nan"), float("nan")
    for n in RES_LADDER[RES_LADDER.index(start):]:
        k = BASE // n
        Yb, hb = _block(Ey, k), _block(hy, k)
        err = _rel_error(Yb, hb)
        disp = _display_error(Yb / (k * k), hb / (k * k), white)
        if not err > SAMPLING_TOL:
            return n, err, disp
    return RES_LADDER[-1], err, disp


def _display_error(img: np.ndarray, err: np.ndarray, white: float, lit: float = 0.05) -> float:
    """The rms sampling error on the lit pixels (above ``lit`` of the maximum) against the strip's white."""
    mx = img.max()
    if not (mx > 0 and white > 0):
        return float("nan")
    m = img > lit * mx
    return float(np.sqrt(np.mean(err[m] ** 2)) / white)


MAX_THREADS = 2  # the wavelengths' traces run on up to two threads (S36's pattern: the results do not depend on it)


def _memory_parts(n_planes: int) -> tuple[float, float]:
    """(shared, per thread) bytes of a strip of ``n_planes`` screens: the summed colour and half difference (float32,
    BASE²) and 400 MB for the rest; per thread ``image_screens``' accumulators and one wavelength's images (about three
    float64 arrays of the screens, with a margin of 1.5) and 400 MB for a chunk's traced segments (a back-silvered
    plate's rays split into about ten segments each)."""
    img = n_planes * BASE * BASE
    return 4 * img * 4 + 4e8, 1.5 * 3 * img * 8 + 4e8


def memory_estimate(n_planes: int) -> float:
    """The least memory a strip needs (bytes): the shared part and one thread."""
    shared, per = _memory_parts(n_planes)
    return shared + per


def _threads(n_planes: int) -> int:
    """The threads of ``trace_strip``: the CPUs given, at most MAX_THREADS, and no more than the process's memory
    limit (RLIMIT_DATA, set by lfviz.limits for a worker) leaves room for (``_memory_parts``)."""
    try:
        n = len(os.sched_getaffinity(0))
    except AttributeError:
        n = os.cpu_count() or 1
    n = max(1, min(MAX_THREADS, n))
    lim, inf = -1, -1
    try:
        import resource  # noqa: PLC0415 - POSIX only
        lim, inf = resource.getrlimit(resource.RLIMIT_DATA)[0], resource.RLIM_INFINITY
    except (ImportError, OSError, ValueError, AttributeError):
        lim = -1
    if lim not in (-1, inf) and lim > 0:
        shared, per = _memory_parts(n_planes)
        n = max(1, min(n, int((lim - shared) // per)))
    return n


def trace_strip(bench: dict, distances, *, rays=RAYS["atlas"], seed=(0,), lams=K.LAMS) -> dict:
    """The images on the screens at ``distances``: one ``imaging.image_screens`` per wavelength (seeds ``seed + [il]``)
    over the window, the card's own shadow, on up to ``MAX_THREADS`` threads (``_threads``), summed in the wavelengths'
    order (so the
    sums do not depend on the threads) into the colour (X, Y, Z in lux: the CIE 1931 functions times 683 lm/W and each
    sample's band) and the luminance's half difference (the sampling error), at BASE² (n_z, BASE, BASE; float32). Also
    the fluxes per wavelength (the picture's power unit times mm²: W/nm) and the ledger's largest relative balance."""
    from concurrent.futures import ThreadPoolExecutor  # noqa: PLC0415

    from lfphys.tools import colour  # noqa: PLC0415

    pic_all = K.picture_radiance(lams)
    scr = screens(bench, distances)
    nz, nl = len(distances), len(lams)
    cw = K.KM * colour.cmfs(lams) * I.band_weights(lams)[:, None]  # (n_lam, 3): X, Y, Z per W m⁻² nm⁻¹
    XYZ = np.zeros((nz, BASE, BASE, 3), np.float32)
    hy = np.zeros((nz, BASE, BASE), np.float32)
    fw = np.zeros((nz, nl))
    f_out, f_launch, f_ghost, f_missed = (np.zeros(nl) for _ in range(4))
    f_shadow = np.zeros((nz, nl))
    bal = 0.0

    def one(il):
        lam = lams[il]
        pic = I.LambertianPicture(pic_all[il:il + 1], np.array([lam]), K.PICTURE_SIZE, bench["z_pic"])
        return I.image_screens(bench["scene"], pic, scr, window=bench["window"], pixels=BASE, rays=rays,
                               seed=list(seed) + [il], entrance=bench["entrance"], floor=FLOOR,
                               check_diffraction=False)

    with ThreadPoolExecutor(_threads(nz)) as ex:
        for il, ip in enumerate(ex.map(one, range(nl))):  # in the wavelengths' order
            E = ip.E[:, 0]
            XYZ += (E[..., None] * cw[il][None, None, None, :]).astype(np.float32)
            hy += (ip.half_diff[:, 0] * cw[il][1]).astype(np.float32)
            fw[:, il] = ip.flux_window[:, 0]
            f_out[il], f_launch[il], f_ghost[il] = ip.flux_out[0], ip.flux_launched[0], ip.flux_ghost[0]
            f_missed[il] = ip.info["flux_missed"][0]
            f_shadow[:, il] = ip.info["flux_shadow"][:, 0]
            led = ip.info["ledger"][0]
            bal = max(bal, abs(led["balance"]) / max(led["launched"], 1e-300))
            del ip, E
    return {"XYZ": XYZ, "hy": hy, "flux_window": fw, "flux_out": f_out, "flux_launched": f_launch,
            "flux_ghost": f_ghost, "flux_missed": f_missed, "flux_shadow": f_shadow, "balance": bal}


def plane_image(st: dict, iz: int, rms_blur: float, window: float, white: float = 0.0):
    """One screen's shown image: its resolution (``choose_resolution``), its sampling errors (relative, against the
    strip's white) and its linear sRGB in lux (n, n, 3; negative components set to 0: colours outside sRGB), pixel
    averages."""
    from lfphys.tools import colour  # noqa: PLC0415

    XYZ = st["XYZ"][iz].astype(np.float64)
    n, err, disp = choose_resolution(XYZ[..., 1], st["hy"][iz].astype(np.float64), rms_blur, window, white)
    k = BASE // n
    blk = XYZ.reshape(n, k, n, k, 3).sum(axis=(1, 3)) / (k * k)
    rgb = np.clip(blk @ colour.XYZ_TO_SRGB.T, 0.0, None)
    return n, err, disp, rgb.astype(np.float32)


def airy_ratio(bench: dict, finest: int) -> float | None:
    """The Airy radius 0.61 λ/(n′ sin U′) at the longest wavelength (``imaging.airy_radius_scene``) over the finest
    pixel shown; None when no real image forms."""
    try:
        rA = I.airy_radius_scene(bench["scene"], float(K.LAMS[-1]), (0.0, 0.0, bench["z_pic"]), bench["entrance"])
    except ValueError as e:
        if code_of(e) == "rays.no_light":
            return None
        raise
    return rA / (bench["window"] / finest)
