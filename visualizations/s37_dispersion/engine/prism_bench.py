# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The prism bench of S37 (design ``lfphys/sources/explore_AB4_2026-12-19_design.md`` §3.3): Newton's arrangement —
a lamp behind a slit, an iris, a lens that images the slit, one prism (or two, the second inverted) and a screen —
built of the engine's posed surfaces and traced by its non-sequential tracer (``core.optics.rays.trace_scene``:
Snell's law at every face, Fresnel's split into the transmitted and the reflected ray with the polarisation carried,
total reflection, the glass's absorption on every path). The apparatus and the orchestration only: no physics of its
own.

**The bench** (the table's plane is the y–z plane; the light runs along +z, the prism's apex points to +y):

* **The lamp and the slit**: a black body at 2856 K (S36's lamp, CIE illuminant A's temperature) behind a condenser
  that fills the slit (a setting: the slit's luminance in white light ``L_SLIT``); the slit ``w`` wide across the table
  (0.05–5 mm; Lab work 0.1–2 mm) and ``SLIT_H`` = 10 mm high, Lambertian. Line lamps (Hg, Na) emit only their lines
  (``core.data_optics.lamp_lines``; their relative powers by the strength classes, an assumption: ``CLASS_POWER``,
  except the sodium doublet: D2 : D1 = ``NA_D2_D1`` = 2 : 1, the optically thin ratio of g·A, ``line_power``).
* **The iris and the lens**: an iris of radius ``IRIS_R`` just before a biconvex N-BK7 lens (radii ``LENS_R``, centre
  thickness ``LENS_T``, 40 mm across: f = 500 mm at the d line; a bench's stated lens, not a maker's part), its rim
  ground and blackened; the slit stands where the lens images it, for the d line at the minimum deviation, on the
  screen (``focus``).
* **The prism**: a 60° prism of a real glass (fused silica, N-BK7, N-F2, N-SF11, N-SF66 of the engine's data), faces
  ``PRISM_FACE`` mm from the apex edge to the base, ``PRISM_H`` mm high, its base and ends ground and blackened; it
  turns on its table about the centroid of its section; at the d line's minimum deviation the beam meets the first
  face's middle. ``layout`` "two": a second, identical prism inverted, its faces parallel to the first's, its first
  face's middle on the d ray ``GAP2`` mm (of air, along that ray) after the first prism's exit point: the two prisms
  nearly in contact, a parallelogram of glass (the recombination).
* **The screen**: a flat white screen ``SCREEN_W`` × ``SCREEN_HT`` mm, fixed in the room: normal to the d line's ray at
  the minimum deviation, ``L_SCREEN`` mm from the point where that ray leaves the (last) prism; its scale ``u`` across
  the table, zero where that ray meets it, positive toward the base's side (the larger deviation).

**What is computed per wavelength** (``trace_lambda``): rays from ``n_slit`` points (their images at most ``SLIT_STEP``
bins apart) across the slit's width at its middle height to ``N_IRIS`` points of the iris (a sunflower lattice, the
same for every wavelength), every ray's power at the screen (its two carried fields: unpolarised light, exact for skew
rays), and the chief ray (the slit's centre to the iris's centre) with its deviation and its group path. The
irradiance across the screen at the slit image's middle is the line-spread function of these rays over the screen's u
(every hit counted whatever its height: for a uniform slit much longer than the blur this is the slit image's profile
along its middle; the vertical magnification taken from the slit's end ray, ``image_height``).

**The iris's diffraction** (``diffraction_kernel``): the ray profile is convolved with the line-spread function of
the iris as a uniform circular pupil — the engine's Airy pattern (``core.optics.pupil_psf.airy_pattern``) integrated
along the slit (``_lsf_table``) — at the image-space numerical aperture across the table that the traced rays through
the iris's edges give (``_cone``: the prism's anamorphic magnification included) and the screen's tilt to the light.
An approximation (exact for an image without aberrations, and where either the rays' blur or the diffraction
dominates); the rest is ray optics.

**White light** is traced at ``LAMS_TRACE`` (380–780 nm every 10 nm, within the glass's data: N-SF66's from 390 nm),
with ``N_IRIS_WHITE`` rays to the iris per slit point, and refined (``_refine``): every interval between two traced
wavelengths that reach the screen gets a direct trace at its middle, which is compared with the interpolation (the
place by a monotone cubic through the centroids, the power linear) and then kept as a node; where they differ by more
than the tolerance (``tol_place``: half a bin, or 1/20 of the line image's rms width where the image is wider; the power
2 % of the larger end's), the two halves are refined again, down to ``MIN_DLAM``; an interval with a total-reflection
edge inside is bisected to ``MIN_DLAM`` (the light between its last dark and first lit wavelength is not drawn).
Between the nodes the line image's place (the monotone cubic) and its shape (the two neighbouring profiles about their
centroids, blended linearly) are interpolated on a grid whose step moves the image by at most a quarter of a bin
(``spectrum``). Line lamps are traced at their lines (no interpolation).
"""

from __future__ import annotations

import functools
import math

import numpy as np

from lfphys.core import data_optics as DO
from lfphys.core.optics import materials
from lfphys.core.optics import pupil_psf as PP
from lfphys.core.optics import rays as R
from lfphys.core.optics.radiation import planck_lambda
from lfphys.i18n import T
from lfphys.tools import colour

# --- the bench's fixed parts (mm, nm) ----------------------------------------------------------------------------------
LAMP_T = 2856.0             # K: the lamp, a black body at CIE illuminant A's temperature (S36's lamp)
L_SLIT = 1.0e6              # cd/m²: the slit's luminance in the lamp's white light (a setting of the condenser)
KM = 683.0                  # lm/W at 555 nm (the definition of the candela)
SLIT_H = 10.0               # the slit's height
IRIS_R = 6.0                # the iris's clear radius
LENS_R = 517.0              # the lens's radii (biconvex, R1 = -R2)
LENS_T = 4.0                # the lens's centre thickness
LENS_SEMI = 20.0            # its clear radius (40 mm across)
LENS_GLASS = "schott_n_bk7"
LENS_GAP = 60.0             # the lens's middle to the beam's point on the first prism face (at the d minimum)
PRISM_A = 60.0              # the apex angle, degrees
PRISM_FACE = 50.0           # a face from the apex edge to the base
PRISM_H = 50.0              # the prism's height (its edges' length)
GAP2 = 2.0                  # the air the d ray crosses from the first prism's exit to the second's first face
L_SCREEN = 1000.0           # the screen from the exit point of the d ray
SCREEN_W, SCREEN_HT = 600.0, 100.0
LAM_D = 587.5618            # the helium d line (SCHOTT's n_d)
LAMS_TRACE = np.arange(380.0, 781.0, 10.0)
N_IRIS = 160               # rays to the iris per slit point (a sunflower lattice): a line lamp's lines
N_IRIS_WHITE = 96          # the same for each traced wavelength of white light (their line images are blended)
SLIT_STEP = 0.4             # the slit's points: at most this many bins apart on the screen (``n_slit``)
BIN = 0.05                  # the screen's bins across, mm
FLOOR = 1e-4                # the non-sequential trace's power floor (a share of the launched ray)
MIN_DLAM = 10.0 / 32        # nm: the white light's finest refinement (five halvings of the 10 nm grid)
REFINE_P = 0.02             # the power's tolerance at a refined interval's middle, of the larger end's power
LSF_V = 120.0               # the diffraction kernel's half-width in v = 2π NA u / λ (31 first zeros; ``_lsf_table``)
C_MM_S = 299_792_458_000.0

GLASSES = {"sio2_malitson": "fused silica", "schott_n_bk7": "N-BK7", "schott_n_f2": "N-F2",
           "schott_n_sf11": "N-SF11", "schott_n_sf66": "N-SF66"}
LIGHTS = ("lamp", "hg", "na")
#: the relative power of a line by its class (``data_optics.LINE_CLASSES``; the classes are this project's reading of
#: NIST's printed intensities: «strong» from 0.25 of the spectrum's strongest, «medium» 0.05–0.25): an assumption
#: of the bench, a line of a class drawn with one power
CLASS_POWER = {"strong": 1.0, "medium": 0.2}
#: the sodium doublet's powers, D2 (588.995 nm) : D1 (589.592 nm): an optically thin source radiates in the ratio of
#: g_k A_ki ν, 4 · 0.616 : 2 · 0.614 (10⁸ s⁻¹; NIST's Handbook of Basic Atomic Spectroscopic Data, Na I persistent
#: lines, the upper levels 3p ²P°3/2 and ²P°1/2), 2.01 : 1, which the Handbook's printed intensities (1000 : 500)
#: also give; self-absorption in a real lamp lowers it toward 1 : 1 (the band, README §5). The world draws 2 : 1.
NA_D2_D1 = 2.0


class BenchError(Exception):
    def __init__(self, text, hint=None):
        super().__init__(str(text))
        self.text, self.hint = text, hint


# --- light ---------------------------------------------------------------------------------------------------------------
@functools.lru_cache(maxsize=None)
def _lamp_scale() -> float:
    lam = np.arange(360.0, 831.0, 1.0)
    B = planck_lambda(lam * 1e-9, LAMP_T) * 1e-9  # W m⁻² sr⁻¹ nm⁻¹
    lum = KM * float(np.sum(B * colour.cmf(lam, "y")))
    return L_SLIT / lum


def lamp_radiance(lam) -> np.ndarray:
    """The slit's spectral radiance in the lamp's light, W m⁻² sr⁻¹ nm⁻¹ (luminance ``L_SLIT``)."""
    lam = np.asarray(lam, float)
    return _lamp_scale() * planck_lambda(lam * 1e-9, LAMP_T) * 1e-9


def lines_of(light: str) -> list[dict]:
    """The line lamp's lines in 380–780 nm with their assumed relative radiances (``CLASS_POWER``): the same
    luminance scale as the lamp's continuum (the lines' radiance, W m⁻² sr⁻¹, set so that the line lamp's luminance
    is ``L_SLIT``: a setting)."""
    el = {"hg": "Hg", "na": "Na"}[light]
    ls = DO.lamp_lines(el, 380.0, 780.0)
    w = np.array([line_power(light, x) for x in ls])
    lam = np.array([x["lambda_nm"] for x in ls])
    lum = KM * float(np.sum(w * colour.cmf(lam, "y")))
    k = L_SLIT / lum
    return [{"lam": float(x["lambda_nm"]), "strength": x["strength"], "L": float(k * wi), "text": x["text"]}
            for x, wi in zip(ls, w)]


def line_power(light: str, line: dict, d2_d1: float | None = None) -> float:
    """A line's assumed relative power: by its class (``CLASS_POWER``), the sodium doublet's D2 ``d2_d1`` (default
    ``NA_D2_D1``) times D1's."""
    if light == "na":
        r = NA_D2_D1 if d2_d1 is None else float(d2_d1)
        return r if abs(line["lambda_nm"] - 588.995) < 0.01 else 1.0
    return CLASS_POWER[line["strength"]]


# --- the bench ------------------------------------------------------------------------------------------------------------
def _unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def _prism_faces(pose: R.Pose, glass: R.Medium, name: str) -> list:
    return R.prism(pose, PRISM_A, PRISM_FACE, PRISM_H, glass, base="stop", ends="stop", name=name)


def _face_geometry(rx: float, centroid, flip: bool = False):
    """The first face's middle and inward normal of a prism turned by rx (degrees about x) about its section's
    centroid (``flip``: apex down, the second prism)."""
    pose = R.Pose.rotated(tuple(centroid), rx=rx + (180.0 if flip else 0.0))
    faces = _prism_faces(pose, R.Constant(1.5, name="probe"), "probe")
    f = faces[0]
    mid = f.pose.origin
    inward = f.pose.matrix[:, 2]  # flat_face: local z is the inward normal (minus = outside)
    return pose, faces, mid, inward


def incidence_of(rx: float, flip: bool = False) -> float:
    """The angle of incidence (degrees) on the first face of a ray along +z, the prism turned by rx."""
    _p, _f, _m, n = _face_geometry(rx, (0.0, 0.0, 0.0), flip)
    return math.degrees(math.acos(min(1.0, float(np.dot(n, [0.0, 0.0, 1.0])))))


@functools.lru_cache(maxsize=None)
def _rx_sign() -> float:
    """+1 when turning the prism by +rx raises the incidence on its first face, else -1."""
    return 1.0 if incidence_of(1.0) > incidence_of(0.0) else -1.0


def rx_for(incidence: float) -> float:
    """The prism's turn (degrees about x) for an incidence on its first face (0 at 30°: the face's normal 30° from z)."""
    return _rx_sign() * (incidence - incidence_of(0.0))


def min_dev_incidence(n: float) -> float:
    """The incidence of the symmetric passage, sin i = n sin(A/2) (degrees; the closed form of the minimum)."""
    s = n * math.sin(math.radians(PRISM_A / 2))
    if s >= 1.0:
        raise BenchError(T("no symmetric passage: n sin(A/2) = {s:.4f} ≥ 1 (total reflection at the second face)",
                           s=s))
    return math.degrees(math.asin(s))


def min_deviation_closed(n: float) -> float:
    """δ_min = 2 asin(n sin(A/2)) − A (degrees)."""
    return 2.0 * min_dev_incidence(n) - PRISM_A


def glass_n(glass: str, lam) -> np.ndarray:
    """The glass's real index n (relative to air) at lam (nm)."""
    return np.real(np.asarray(materials.index(glass, lam)))


def build(params: dict) -> dict:
    """The bench of a set-up: glass, layout ("one" | "two"), slit width; incidence (degrees, or None: the d line's
    minimum); light. The fixed parts (the screen, the slit's distance) follow from the d line at its minimum."""
    glass = params.get("glass", "schott_n_bk7")
    if glass not in GLASSES:
        raise BenchError(T("unknown glass {g}", g=glass))
    layout = params.get("layout", "one")
    w = float(params.get("slit_mm", 0.5))
    if not 0.05 <= w <= 5.0:
        raise BenchError(T("the slit's width must be 0.05–5 mm"))
    med = R.Material(glass)
    n_d = float(glass_n(glass, LAM_D))
    i_min = min_dev_incidence(n_d)
    inc = params.get("incidence")
    inc = i_min if inc in (None, "min") else float(inc)
    if not 5.0 <= inc <= 89.0:
        raise BenchError(T("the incidence must be 5–89°"))
    # the prism at the d minimum: its first face's middle on the beam's axis (y = 0) at z = 0
    rx0 = rx_for(i_min)
    _p, _f, mid0, _n = _face_geometry(rx0, (0.0, 0.0, 0.0))
    centroid = -mid0
    rx = rx_for(inc)
    pose1 = R.Pose.rotated(tuple(centroid), rx=rx)
    prism1 = _prism_faces(pose1, med, "prism")
    lens_m = R.Material(LENS_GLASS)
    z_lens = -LENS_GAP
    zf, zb = z_lens - LENS_T / 2, z_lens + LENS_T / 2
    lens = [R.surface((0, 0, zf), (0, 0, 1), R=LENS_R, aperture=R.Circle(LENS_SEMI), before=R.AIR, after=lens_m,
                      name="lens:front"),
            R.surface((0, 0, zb), (0, 0, 1), R=-LENS_R, aperture=R.Circle(LENS_SEMI), before=lens_m, after=R.AIR,
                      name="lens:back"),
            R.PosedSurface(R.Cylinder(LENS_SEMI, LENS_T / 2 + 1.0), R.Pose((0, 0, z_lens), (0, 0, 1)), None, "stop",
                           name="lens:edge")]
    z_iris = zf - 2.0
    iris = [R.surface((0, 0, z_iris), (0, 0, 1), aperture=R.Annulus(IRIS_R, 60.0), kind="stop", name="iris")]
    parts = lens + iris + prism1
    # the reference geometry: the d chief ray at the minimum through the first prism (and the second)
    ref_parts = list(lens + iris + _prism_faces(R.Pose.rotated(tuple(centroid), rx=rx0), med, "prism"))
    centroid2 = rx2 = None
    if layout == "two":
        tr = R.trace_scene(R.Scene(ref_parts), LAM_D, [[0, 0, z_iris - 1.0]], [[0, 0, 1.0]], split=False)
        esc = tr.escaping
        P1, D1 = tr.P0[esc][0], tr.D[esc][0]
        # the second prism: inverted (apex down), faces parallel to the first's; its first face (the flipped prism's
        # «second» face, parallel to the first prism's exit face) has its middle on the d ray, GAP2 of air after it
        rx2 = rx0  # turned as the first, then flipped by 180° about x: faces parallel, apex opposite
        _p2, f2, _m2, _n2 = _face_geometry(rx2, (0.0, 0.0, 0.0), flip=True)
        mid2 = f2[1].pose.origin
        target = P1 + GAP2 * D1
        centroid2 = target - mid2
        prism2_ref = _prism_faces(R.Pose.rotated(tuple(centroid2), rx=rx2 + 180.0), med, "prism2")
        ref_parts += prism2_ref
        # the second prism turns with the first (one table): about the first's centroid
        rot = rx - rx0
        c2 = centroid + R.rotation((1, 0, 0), math.radians(rot)) @ (centroid2 - centroid)
        parts += _prism_faces(R.Pose.rotated(tuple(c2), rx=rx2 + 180.0 + rot), med, "prism2")
    elif layout != "one":
        raise BenchError(T("unknown layout {l}", l=layout))
    tr = R.trace_scene(R.Scene(ref_parts), LAM_D, [[0, 0, z_iris - 1.0]], [[0, 0, 1.0]], split=False)
    esc = np.flatnonzero(tr.escaping)
    if not len(esc) or tr.medium[esc[0]] != 0:
        raise BenchError(T("the d line's ray does not leave the prism at its minimum"))
    k = esc[0]
    P_exit, D_exit, g_exit = tr.P0[k], tr.D[k], tr.gpl0[k]
    sc_c = P_exit + L_SCREEN * D_exit
    screen = R.surface(tuple(sc_c), tuple(D_exit), aperture=R.Rect(SCREEN_HT / 2, SCREEN_W / 2), kind="stop",
                       name="screen")
    # u: the screen's local y (in the table's plane), positive toward the larger deviation: away from the first
    # prism's apex (+y), i.e. the direction a ray turns to when its deviation grows
    sgn = -1.0 if float(screen.pose.matrix[:, 1] @ _unit(np.cross(D_exit, [1.0, 0.0, 0.0]))) >= 0 else 1.0
    b = {"glass": glass, "glass_name": GLASSES[glass], "medium": med, "n_d": n_d, "layout": layout, "w": w,
         "incidence": inc, "i_min": i_min, "rx": rx, "rx0": rx0, "centroid": centroid, "centroid2": centroid2,
         "parts": parts, "screen": screen, "u_sign": sgn, "z_iris": z_iris, "z_lens": z_lens, "zf": zf, "zb": zb,
         "P_exit": P_exit, "D_exit": D_exit, "g_exit": g_exit, "sc_c": sc_c, "light": params.get("light", "lamp")}
    b["z_slit"] = focus(b)
    b["scene"] = R.Scene(parts + [screen])
    return b


def n_slit(b: dict) -> int:
    """The slit's points across its width: their images on the screen at most ``SLIT_STEP`` bins apart (the slit's
    image about 1.2 times the slit), at least 9."""
    return max(9, int(math.ceil(1.2 * b["w"] / (SLIT_STEP * BIN))))


def cic(u, w, lo: float, n: int) -> np.ndarray:
    """A histogram of the hits u with the weights w on n bins of ``BIN`` from lo, each hit shared linearly between
    the two nearest bins' centres (cloud in cell): a sum of shifted points stays smooth."""
    x = (np.asarray(u) - lo) / BIN - 0.5
    i0 = np.floor(x).astype(int)
    f = x - i0
    out = np.zeros(n + 2)
    np.add.at(out, np.clip(i0 + 1, 0, n + 1), w * (1 - f))
    np.add.at(out, np.clip(i0 + 2, 0, n + 1), w * f)
    return out[1:n + 1]


def _launch(b: dict, n_slit_: int | None = None, n_iris: int = N_IRIS, y0: float = 0.0, x0: float = 0.0):
    """Rays from n_slit points across the slit's width (midpoints of equal strips) at the height x0 to n_iris points
    of the iris (a sunflower lattice), with each ray's étendue element dA cos²θ / r² (mm² sr) of its slit strip."""
    w = b["w"]
    n_s = n_slit(b) if n_slit_ is None else int(n_slit_)
    ys = y0 + (np.arange(n_s) + 0.5) / n_s * w - w / 2
    k = np.arange(n_iris) + 0.5
    r = IRIS_R * np.sqrt(k / n_iris)
    ph = k * math.pi * (3.0 - math.sqrt(5.0))
    tx, ty = r * np.cos(ph), r * np.sin(ph)
    zs, zi = b["z_slit"], b["z_iris"]
    P = np.stack(np.broadcast_arrays(np.full((n_s, n_iris), x0), ys[:, None] + 0 * tx[None, :],
                                     np.full((n_s, n_iris), zs)), axis=-1).reshape(-1, 3)
    T_ = np.stack(np.broadcast_arrays(tx[None, :] + 0 * ys[:, None], ty[None, :] + 0 * ys[:, None],
                                      np.full((n_s, n_iris), zi)), axis=-1).reshape(-1, 3)
    D = T_ - P
    rr = np.linalg.norm(D, axis=1)
    cos = D[:, 2] / rr
    dA_slit = (w / n_s) * 1.0  # per mm of the slit's height (the line-spread function)
    dA_iris = math.pi * IRIS_R ** 2 / n_iris
    etendue = dA_slit * dA_iris * cos * cos / (rr * rr)  # mm (per mm of slit height) · sr
    return P, D / rr[:, None], etendue


def focus(b: dict) -> float:
    """The slit's z for which the lens images it on the screen for the d line at the minimum deviation: two rays from
    the slit's centre through the iris at ±0.5 mm in the table's plane meet the screen at one point (secant method on
    the slit's distance)."""
    sc = b["screen"]
    scene = R.Scene(_ref_parts(b) + [sc])
    zi = b["z_iris"]

    def miss(zs):
        P = np.array([[0.0, 0.0, zs], [0.0, 0.0, zs]])
        D = np.array([[0.0, 0.5, zi - zs], [0.0, -0.5, zi - zs]])
        tr = R.trace_scene(scene, LAM_D, P, D, split=False, max_events=32)
        u = []
        for o in (0, 1):
            m = np.flatnonzero((tr.origin == o) & (tr.end == R.END_STOP) & (tr.surface == len(scene.surfaces) - 1))
            if not len(m):
                raise BenchError(T("the focusing rays miss the screen"))
            u.append(float(sc.pose.to_local(tr.P1[m[-1]][None, :])[0, 1]))
        return u[0] - u[1]

    z0, z1 = zi - 900.0, zi - 1100.0
    f0, f1 = miss(z0), miss(z1)
    for _ in range(40):
        if f1 == f0:
            break
        z2 = z1 - f1 * (z1 - z0) / (f1 - f0)
        z0, f0, z1 = z1, f1, z2
        f1 = miss(z1)
        if abs(z1 - z0) < 1e-7:
            break
    return float(z1)


def _ref_parts(b: dict) -> list:
    """The bench at the d line's minimum (the slit's focus and the screen are set on it)."""
    med = b["medium"]
    lens_m = R.Material(LENS_GLASS)
    zf, zb, z_lens = b["zf"], b["zb"], b["z_lens"]
    parts = [R.surface((0, 0, zf), (0, 0, 1), R=LENS_R, aperture=R.Circle(LENS_SEMI), before=R.AIR, after=lens_m),
             R.surface((0, 0, zb), (0, 0, 1), R=-LENS_R, aperture=R.Circle(LENS_SEMI), before=lens_m, after=R.AIR)]
    parts += _prism_faces(R.Pose.rotated(tuple(b["centroid"]), rx=b["rx0"]), med, "prism")
    if b["layout"] == "two":
        parts += _prism_faces(R.Pose.rotated(tuple(b["centroid2"]), rx=b["rx0"] + 180.0), med, "prism2")
    return parts



# --- tracing ------------------------------------------------------------------------------------------------------------
def chief(b: dict, lam: float, x0: float = 0.0, y_iris: float = 0.0) -> dict:
    """The chief ray at lam (the slit's centre, or the height x0 along it, to the iris's centre), the forward path
    (``split=False``: at a refracting face the transmitted ray, under total reflection the reflected one): where it
    ends (``fate``: "screen", "trapped" — it leaves through a ground face or stays in the glass —, "missed"), its
    deviation (degrees, the angle between its first and last directions in the table's plane; None unless it left the
    last prism into the air), its point on the screen (u, x in mm) and group path there (mm), and its polyline."""
    zs = b["z_slit"]
    P = np.array([[x0, 0.0, zs]])
    D = np.array([[-x0, y_iris, b["z_iris"] - zs]])
    D /= np.linalg.norm(D)
    tr = R.trace_scene(b["scene"], lam, P, D, split=False, max_events=48)
    k_sc = len(b["scene"].surfaces) - 1
    last = int(np.flatnonzero(tr.origin == 0)[-1])
    out = {"lam": lam, "fate": "missed", "dev": None, "u": None, "x": None, "gpl": None}
    pts, gps = [tr.P0[0]], [0.0]
    for k in range(len(tr.P0)):
        if np.all(np.isfinite(tr.P1[k])):
            pts.append(tr.P1[k])
            gps.append(float(tr.gpl0[k] + tr.length[k] * tr.media[tr.medium[k]].group_index(lam)))
        else:  # leaving the scene: 400 mm drawn
            pts.append(tr.P0[k] + 400.0 * tr.D[k])
            gps.append(float(tr.gpl0[k] + 400.0 * tr.media[tr.medium[k]].group_index(lam)))
    out["poly"], out["gp"] = np.array(pts), np.array(gps)
    if tr.end[last] == R.END_STOP and tr.surface[last] == k_sc:
        q = b["screen"].pose.to_local(tr.P1[last][None, :])[0]
        out.update(fate="screen", u=float(b["u_sign"] * q[1]), x=float(q[0]), gpl=float(tr.gpl0[last] + tr.length[last]))
        d1 = tr.D[last]  # the deviation: from the beam's axis (+z, the chief ray's first direction) to the last
        out["dev"] = float(math.degrees(abs(math.atan2(d1[1], d1[2]))))
    elif tr.end[last] == R.END_STOP:
        out["fate"] = "trapped"
    elif tr.medium[last] != 0:
        out["fate"] = "trapped"
    return out


def trace_lambda(b: dict, lam: float, n_slit_: int | None = None, n_iris: int = N_IRIS) -> dict:
    """The light of one wavelength on the screen: per hit its u (mm), its power per unit radiance (mm · sr per mm of
    the slit's height: the étendue element times the trace's power factor), its group path (mm) and whether it was
    split off by a partial Fresnel reflection on its way (``ghost``); ``balance``: the trace's ledger remainder over
    the launched power (round-off)."""
    P, D, et = _launch(b, n_slit_, n_iris)
    tr = R.trace_scene(b["scene"], lam, P, D, split=True, floor=FLOOR, max_events=48)
    k_sc = len(b["scene"].surfaces) - 1
    hit = (tr.end == R.END_STOP) & (tr.surface == k_sc)
    q = b["screen"].pose.to_local(tr.P1[hit])
    w = tr.power1[hit] * et[tr.origin[hit]]
    led = tr.ledger
    return {"lam": lam, "u": b["u_sign"] * q[:, 1], "x": q[:, 0], "w": w, "gpl": tr.gpl0[hit] + tr.length[hit],
            "ghost": tr.n_partial[hit] > 0, "launched": float(et.sum()),
            "on_screen": float(w.sum()), "balance": float(led["balance"]) / float(led["launched"]),
            "n_seg": int(len(tr.P0)),
            "stopped": led["stopped_by_surface"] * float(et.mean())}


def image_height(b: dict) -> float:
    """The vertical magnification of the slit's image: the d chief ray from the slit's end (x0 = SLIT_H/2) on the
    screen, over SLIT_H/2 (its sign dropped: the image is inverted). A world takes it from the bench at the d line's
    minimum deviation (the turn of the prism changes it little); None when that ray misses the screen."""
    c = chief(b, LAM_D, x0=SLIT_H / 2)
    if c["fate"] != "screen":
        return None
    return abs(c["x"]) / (SLIT_H / 2)


# --- the screen's image ---------------------------------------------------------------------------------------------------
def _deposit(acc, idx0, frac, vals):
    """Add vals (n, m) at bins idx0 + j (n,) with the fraction frac (n,) moved to the next bin: a shift by a
    fraction of a bin without rounding."""
    n, m = vals.shape
    j = idx0[:, None] + np.arange(m)[None, :]
    a = vals * (1.0 - frac)[:, None]
    c = vals * frac[:, None]
    np.add.at(acc, j.ravel(), a.ravel())
    np.add.at(acc, (j + 1).ravel(), c.ravel())


# --- the iris's diffraction --------------------------------------------------------------------------------------------
@functools.lru_cache(maxsize=None)
def _lsf_table():
    """The line-spread function of a uniform circular pupil in v = 2π NA u / λ: L(v) = ∫ PSF(√(v² + s²)) ds with the
    engine's Airy pattern [2 J₁(r)/r]² (``pupil_psf.airy_pattern``), on v = 0 … ``LSF_V`` (step 0.02), the integral
    along the slit by the trapezoid rule to s = 400 (step 0.01) plus the pattern's mean tail beyond (4/(π s³) per unit
    s), divided by the pattern's whole power 4π (its encircled energy → 1). Returns (v, L, the share of the whole LSF
    within |v| ≤ LSF_V)."""
    dr = 0.01
    r = np.arange(0.0, 400.0 * math.sqrt(2.0) + 2 * dr, dr)
    A = np.concatenate([PP.airy_pattern(r[i:i + 4000], 2.0 * math.pi * 1e6, 1.0) for i in range(0, len(r), 4000)])
    v = np.arange(0.0, LSF_V + 1e-9, 0.02)
    s_ = np.arange(0.0, 400.0 + 1e-9, 0.01)
    wts = np.full(len(s_), 0.01)
    wts[0] = wts[-1] = 0.005
    L = np.empty(len(v))
    for i in range(0, len(v), 64):
        rr = np.sqrt(v[i:i + 64, None] ** 2 + s_[None, :] ** 2)
        L[i:i + 64] = 2.0 * (np.interp(rr, r, A) @ wts)
    L += 2.0 * 2.0 / (math.pi * 400.0 ** 2)  # both tails beyond |s| = 400: ∫ 4/(π s³) ds
    L /= 4.0 * math.pi
    inside = 2.0 * float(np.trapezoid(L, v))
    return v, L, inside


def diffraction_kernel(lam: float, na: float | None, tilt_cos: float = 1.0) -> np.ndarray:
    """The iris's line-spread function on the screen's bins: the share of the line's light in each bin of ``BIN``
    centred at j·BIN (j = −J … J), for the wavelength lam (nm), the image-space numerical aperture ``na`` across the
    table and the cosine of the screen's tilt to the light (a tilted screen stretches the pattern by 1/cos); the tails
    beyond ``LSF_V`` (``_lsf_table``'s share) put back by normalising to 1. [1.0] without an aperture (``na`` None)."""
    if not na:
        return np.ones(1)
    v, L, _ = _lsf_table()
    k = 2.0 * math.pi * na * tilt_cos / (lam * 1e-6)  # v per mm on the screen
    J = int(math.ceil((LSF_V / k) / BIN - 0.5))
    edges = (np.arange(-J, J + 2) - 0.5) * BIN * k  # the bins' edges in v
    cum = np.concatenate([[0.0], np.cumsum(0.5 * (L[1:] + L[:-1]) * np.diff(v))])
    C = np.sign(edges) * np.interp(np.abs(edges), v, cum)
    K = np.diff(C)
    return K / K.sum()


def _cone(b: dict, lam: float):
    """The image-space numerical aperture across the table and the cosine of the screen's tilt to the light at lam:
    from the slit's centre the chief ray and the rays through the iris's edges in the table's plane (0.999 of its
    radius), their last directions where they meet the screen (one of the edge rays with the chief when the other is
    stopped). (None, 1) when none of them reaches the screen."""
    zs, zi = b["z_slit"], b["z_iris"]
    ys = (0.0, 0.999 * IRIS_R, -0.999 * IRIS_R)
    P = np.array([[0.0, 0.0, zs]] * 3)
    D = np.array([[0.0, y, zi - zs] for y in ys])
    D /= np.linalg.norm(D, axis=1)[:, None]
    tr = R.trace_scene(b["scene"], lam, P, D, split=False, max_events=48)
    k_sc = len(b["scene"].surfaces) - 1
    th = {}
    for o in range(3):
        m = np.flatnonzero((tr.origin == o) & (tr.end == R.END_STOP) & (tr.surface == k_sc))
        if len(m):
            d = tr.D[m[-1]]
            th[o] = (math.atan2(d[1], d[2]), d)
    if 0 not in th:
        return None, 1.0
    nrm = b["screen"].pose.matrix[:, 2]
    tc = abs(float(np.dot(th[0][1], nrm)) / float(np.linalg.norm(th[0][1])))
    if 1 in th and 2 in th:
        return math.sin(abs(th[1][0] - th[2][0]) / 2.0), tc
    if 1 in th or 2 in th:
        o = 1 if 1 in th else 2
        return math.sin(abs(th[o][0] - th[0][0])), tc
    return None, tc


# --- the screen's image ---------------------------------------------------------------------------------------------------
def tol_place(rms: float) -> float:
    """The refinement's tolerance on a line image's place (mm): half a bin, or 1/20 of the image's rms width where the
    image is wider (a shift by a twentieth of a wide image's width changes its colours little)."""
    return max(BIN / 2, rms / 20.0)


def _node(b, lam, n_slit_, n_iris):
    r = trace_lambda(b, float(lam), n_slit_, n_iris)
    m = ~r["ghost"]
    W = float(r["w"][m].sum())
    r["P"] = W
    r["c"] = float(np.sum(r["u"][m] * r["w"][m]) / W) if W > 0 else float("nan")
    r["rms"] = float(np.sqrt(np.sum((r["u"][m] - r["c"]) ** 2 * r["w"][m]) / W)) if W > 0 else float("nan")
    r["g"] = float(r["gpl"][m].min()) if W > 0 else float("nan")
    return r


def _refine(b, nodes: dict, n_slit_, n_iris) -> list:
    """The white light's adaptive grid (module docstring): adds nodes to ``nodes`` (λ → traced node) and returns the
    checks of the interpolation at the refined intervals' middles: (λ, |Δ place| mm, its tolerance mm, |Δ power| /
    larger end's power, the interval in nm, whether it passed)."""
    out = []
    lam0 = sorted(nodes)

    def lit(lam):
        return nodes[lam]["P"] > 0

    def go(a, c, depth):
        if c - a < MIN_DLAM * 1.5:
            return
        mid = 0.5 * (a + c)
        if lit(a) != lit(c):  # an edge inside: bisect toward it
            nodes[mid] = _node(b, mid, n_slit_, n_iris)
            go(a, mid, depth + 1) if lit(a) != lit(mid) else go(mid, c, depth + 1)
            return
        if not lit(a):
            return
        xs = sorted(x for x in nodes if lit(x))
        pc = materials.Pchip(np.array(xs), np.array([nodes[x]["c"] for x in xs]))
        pred_c = float(pc(mid))
        pred_p = 0.5 * (nodes[a]["P"] + nodes[c]["P"])
        nd = nodes[mid] = _node(b, mid, n_slit_, n_iris)
        if nd["P"] <= 0:  # a dark gap inside a lit interval: bisect both halves
            go(a, mid, depth + 1)
            go(mid, c, depth + 1)
            return
        dc = abs(pred_c - nd["c"])
        tol = tol_place(min(nodes[a]["rms"], nodes[c]["rms"]))
        dp = abs(pred_p - nd["P"]) / max(nodes[a]["P"], nodes[c]["P"])
        ok = dc <= tol and dp <= REFINE_P
        out.append((mid, dc, tol, dp, c - a, ok))
        if not ok:
            go(a, mid, depth + 1)
            go(mid, c, depth + 1)

    for a, c in zip(lam0[:-1], lam0[1:]):
        go(a, c, 0)
    return out


def _trapezoid(lams) -> np.ndarray:
    """Each node's share of the wavelength axis (nm): half the intervals on its two sides."""
    lams = np.asarray(lams, float)
    w = np.zeros(len(lams))
    d = np.diff(lams)
    w[:-1] += d / 2
    w[1:] += d / 2
    return w


def spectrum(b: dict, light: str | None = None, lams=LAMS_TRACE, n_slit_: int | None = None,
             n_iris: int = N_IRIS, m_v: float | None = None, n_iris_white: int = N_IRIS_WHITE,
             refine: bool = True, diffraction: bool = True) -> dict:
    """The screen's light across u in the light ``light`` ("lamp": the continuum, traced at ``lams``, refined
    (``_refine``) and interpolated between; "hg", "na": the lines, traced at each), each wavelength's ray profile
    convolved with the iris's diffraction (``diffraction_kernel``). Returns the bins (``u0``, ``BIN``, ``n``), the colour
    per bin as CIE XYZ in lux (``xyz``: Y the illuminance at the slit image's middle), the earliest group path per bin
    (``arr``, mm; inf where dark: a bin counts as reached by a wavelength's image where that image is above 10⁻³ of its
    peak), per traced wavelength its centroid on the screen, its share of the launched light on the screen, the ghost
    light's share, its radiance and its share of the wavelength axis (``dlam``), the refinement's checks
    (``refined``), and the luminance drawn from the main light and from the ghosts (``Y_main``, ``Y_ghost``)."""
    light = light or b["light"]
    m_v = image_height(b) if m_v is None else float(m_v)
    traced = []
    refined = []
    if light == "lamp":
        lo_g, hi_g = materials.info(b["glass"])["range_nm"]
        lams = [float(x) for x in lams if lo_g <= x <= hi_g]  # N-SF66's data begin at 390 nm
        nodes = {lam: _node(b, lam, n_slit_, n_iris_white) for lam in lams}
        if refine:
            refined = _refine(b, nodes, n_slit_, n_iris_white)
        traced = [nodes[x] for x in sorted(nodes)]
    else:
        for ln in lines_of(light):
            r = trace_lambda(b, ln["lam"], n_slit_, n_iris)
            r["L"] = ln["L"]
            traced.append(r)
    for r in traced:
        na, tc = _cone(b, r["lam"]) if diffraction else (None, 1.0)
        r["K"] = diffraction_kernel(r["lam"], na, tc)
        r["na"] = na
    J = max((len(r["K"]) - 1) // 2 for r in traced) if traced else 0
    # the window: the main light (no partial reflection on its way) and 1 mm and the kernel's half-width beyond;
    # light is deposited only more than the kernel's half-width inside it (so no blurred light leaves it); ghost
    # light outside is counted in ``traced``' shares, not drawn
    us = np.concatenate([r["u"][~r["ghost"]] for r in traced]) if traced else np.zeros(0)
    lam_k = np.array([r["lam"] for r in traced])
    dlam_k = _trapezoid(lam_k) if light == "lamp" and len(traced) > 1 else np.ones(len(traced))
    if not len(us):
        return {"n": 0, "u0": 0.0, "bin": BIN, "xyz": np.zeros((0, 3)), "arr": np.zeros(0),
                "traced": [{"lam": float(r["lam"]), "c": None, "share": 0.0,
                            "ghost": float(r["w"].sum() / r["launched"]), "dlam": float(dl),
                            "L": float(r["L"]) if "L" in r else float(lamp_radiance(r["lam"]))}
                           for r, dl in zip(traced, dlam_k)],
                "m_v": m_v, "lit": False, "raw": traced, "refined": refined, "Y_main": 0.0, "Y_ghost": 0.0}
    mg = 1.0 + J * BIN
    lo = math.floor((us.min() - mg) / BIN) * BIN
    hi = math.ceil((us.max() + mg) / BIN) * BIN
    n = int(round((hi - lo) / BIN)) + 2
    in_lo, in_hi = lo + (J + 1) * BIN, lo + (n - J - 2) * BIN  # where light is deposited
    xyz = np.zeros((n, 3))
    arr = np.full(n, np.inf)
    y_main = y_ghost = 0.0
    norm = 1.0 / (m_v * BIN)  # W/m²/nm per (W m⁻² sr⁻¹ nm⁻¹ × mm·sr per mm of height) in a bin (module docstring)
    if light == "lamp":
        # every traced wavelength's main light (no partial reflection on its way) as a line-spread function about its
        # centroid, blurred by the iris's diffraction; the ghosts deposited where they fall, at their own wavelengths
        main = [(r["u"][~r["ghost"]], r["w"][~r["ghost"]]) for r in traced]
        P_k = np.array([r["P"] for r in traced])
        ok = P_k > 0
        c_k = np.array([r["c"] for r in traced])
        g_k = np.array([r["g"] for r in traced])
        rel = np.concatenate([u - c for (u, _w), c in zip(main, c_k) if len(u)])
        hw = math.ceil((np.abs(rel).max() + 2 * BIN) / BIN) * BIN + J * BIN if len(rel) else 2 * BIN
        m = int(round(2 * hw / BIN))
        lsf = np.zeros((len(traced), m))
        for k, (u, w) in enumerate(main):
            if w.sum() > 0:
                h = cic(u - c_k[k], w, -hw, m) / w.sum()
                lsf[k] = np.convolve(h, traced[k]["K"], mode="same")
        sel = np.flatnonzero(ok)
        if len(sel) >= 2:
            pc = materials.Pchip(lam_k[sel], c_k[sel])
            pg = materials.Pchip(lam_k[sel], g_k[sel])
        cmax = [0.0, 0.0, 0.0]
        # interpolation on the runs of consecutive wavelengths that reach the screen
        for k in range(len(traced) - 1):
            if not (ok[k] and ok[k + 1]):
                continue
            dc = abs(c_k[k + 1] - c_k[k])
            steps = max(1, int(math.ceil(dc / (BIN / 4))))
            f = (np.arange(steps) + 0.5) / steps
            lam = lam_k[k] + f * (lam_k[k + 1] - lam_k[k])
            c = pc(lam)
            p = (1 - f) * P_k[k] + f * P_k[k + 1]
            shape = (1 - f)[:, None] * lsf[k][None, :] + f[:, None] * lsf[k + 1][None, :]
            dlam = (lam_k[k + 1] - lam_k[k]) / steps
            amt = (lamp_radiance(lam) * p * dlam * norm)[:, None] * shape  # W/m² per bin (this wavelength step)
            pos = (c - hw - lo) / BIN  # the LSF's first bin's lower edge, in bins of the screen
            i0 = np.floor(pos).astype(int)
            fr = pos - i0
            cm = colour.cmfs(lam) * KM
            for ch in range(3):
                acc = np.zeros(n + m + 2)
                _deposit(acc, i0, fr, amt * cm[:, ch][:, None])
                xyz[:, ch] += acc[:n]
                if ch == 1:
                    y_main += float(acc[:n].sum())
            gp = pg(lam)
            lit = shape > 1e-3 * shape.max(axis=1, keepdims=True)
            jj = (i0[:, None] + np.arange(m)[None, :])
            np.minimum.at(arr, np.clip(jj[lit], 0, n - 1), np.broadcast_to(gp[:, None], shape.shape)[lit])
        for r, dl in zip(traced, dlam_k):  # the ghosts at their traced wavelengths, over the node's share of λ
            gh = r["ghost"] & (r["u"] > in_lo) & (r["u"] < in_hi)
            if gh.any():
                L = float(lamp_radiance(r["lam"]))
                h = np.convolve(cic(r["u"][gh], r["w"][gh] * L * dl * norm, lo, n), r["K"], mode="same")
                cm = colour.cmfs(np.array([r["lam"]]))[0] * KM
                for ch in range(3):
                    xyz[:, ch] += h * cm[ch]
                y_ghost += float(h.sum()) * cm[1]
        out_traced = [{"lam": float(r["lam"]), "c": None if not ok[k] else float(c_k[k]),
                       "share": float(P_k[k] / r["launched"]), "ghost": float(r["w"][r["ghost"]].sum() / r["launched"]),
                       "dlam": float(dlam_k[k]), "L": float(lamp_radiance(r["lam"])), "rms": float(r["rms"])}
                      for k, r in enumerate(traced)]
    else:
        out_traced = []
        for r in traced:
            inw = (r["u"] > in_lo) & (r["u"] < in_hi)
            cm = colour.cmfs(np.array([r["lam"]]))[0] * KM
            h = np.convolve(cic(r["u"][inw], r["w"][inw] * r["L"] * norm, lo, n), r["K"], mode="same")
            for ch in range(3):
                xyz[:, ch] += h * cm[ch]
            gh = r["ghost"][inw]
            y_main += float(h.sum()) * cm[1]
            hg = cic(r["u"][inw][gh], r["w"][inw][gh] * r["L"] * norm, lo, n)
            y_ghost += float(hg.sum()) * cm[1]
            y_main -= float(hg.sum()) * cm[1]
            idx = np.floor((r["u"][inw] - lo) / BIN).astype(int)
            np.minimum.at(arr, idx, r["gpl"][inw])  # the hits' own bins (the lines' arrival is not drawn)
            main = ~r["ghost"]
            wm = r["w"][main]
            out_traced.append({"lam": float(r["lam"]), "c": float(np.sum(r["u"][main] * wm) / wm.sum()) if wm.sum() > 0
                               else None, "share": float(wm.sum() / r["launched"]),
                               "ghost": float(r["w"][r["ghost"]].sum() / r["launched"]), "dlam": 1.0,
                               "L": float(r["L"])})
    return {"n": n, "u0": lo, "bin": BIN, "xyz": xyz, "arr": arr, "traced": out_traced, "m_v": m_v, "lit": True,
            "raw": traced, "refined": refined, "Y_main": y_main, "Y_ghost": y_ghost}


def to_rgb(xyz) -> np.ndarray:
    """Linear sRGB in lux of XYZ (lux): the IEC 61966-2-1 primaries (``tools.colour``), negative components (colours
    outside sRGB's gamut: every pure spectral colour) set to 0."""
    return np.clip(np.asarray(xyz) @ colour.XYZ_TO_SRGB.T, 0.0, None)


def prism_outlines(b: dict) -> list:
    """Each prism's principal section as a triangle [(z, y), ...] (apex, base's two corners): for drawing."""
    out = []
    A = math.radians(PRISM_A)
    h, w = PRISM_FACE * math.cos(A / 2), 2 * PRISM_FACE * math.sin(A / 2)
    tri = np.array([[0.0, 2 * h / 3, 0.0], [0.0, -h / 3, -w / 2], [0.0, -h / 3, w / 2]])  # local (x, y, z)
    rot = b["rx"] - b["rx0"]
    poses = [R.Pose.rotated(tuple(b["centroid"]), rx=b["rx"])]
    if b["layout"] == "two":
        c2 = b["centroid"] + R.rotation((1, 0, 0), math.radians(rot)) @ (b["centroid2"] - b["centroid"])
        poses.append(R.Pose.rotated(tuple(c2), rx=b["rx0"] + 180.0 + rot))
    for pose in poses:
        g = pose.points_to_global(tri)
        out.append([[float(p[2]), float(p[1])] for p in g])
    return out
