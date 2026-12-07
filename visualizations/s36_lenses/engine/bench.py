# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The lens bench of S36 (design ``lfphys/sources/explore_EX3_lenses_2026-11-29_design.md`` §2, §3): the apparatus
and the orchestration over the engine, no physics of its own.

* **The picture**: a backlit transparency of 40 × 40 mm on 128² pixels (a white «F», a red, a green and a blue square,
  gratings of 1, 2 and 4 mm periods), each pixel a sum of three smooth filter curves (Gaussians: red 615 ± 40, green
  535 ± 35, blue 455 ± 30 nm, the design's definitions) times the lamp's spectrum, a black body at 2856 K
  (``core.optics.radiation.planck_lambda``); the white parts pass all three. Lambertian (a diffuser behind it). The
  lightbox is set so that the picture's white has the luminance ``L_WHITE`` = 1000 cd/m² (a setting of the bench, not
  a measured lamp), so every irradiance is absolute (lux, lumens).
* **The lenses**: one to three, each surface convex, flat or concave with its own radius, a centre thickness, a clear
  diameter and a glass of ``GLASSES``: one of the engine's fourteen real glasses (``materials.lens_glasses``: thirteen
  SCHOTT glasses and Malitson's fused silica, each with its dispersion and absorption) or the model glass of a chosen
  n_d and V_d (``rays.ModelGlass``, an idealisation); the first lens's middle is the bench's zero, the others
  stand at their distances (middle to middle) behind it. An iris of clear radius a stands 0.5 mm before the first
  lens's front surface (before its rim when that surface is concave).
* **The screens**: positions along the bench at whole millimetres of its scale (``screen_positions``): before the
  iris (the screen sees the whole picture: ``imaging.free_space_planes``, exact) and behind the last lens (the strip:
  ``imaging.image_planes``, exact rays), finest (1 mm) around the paraxial image and the smallest blur.
* **The images**: one direct trace per wavelength (nine, 440 … 680 nm) through the system, every pixel's rays over
  its area and over the iris (1152 per pixel and wavelength: two independent halves, whose difference is the sampling
  error), Fresnel's transmittance and the bulk absorption on every ray (the s/p mean: ``polarization="sp"``), plus
  the two-reflection ghosts (a separate trace of 32 rays per pixel, whose ghost light alone is used); binned at 384²
  over the 60 mm window and summed into 128², 96², 64², 48², 32², 24², 16², 12² or 8² per plane: the finest the
  plane's blur asks for (the picture centre's RMS spot below 0.5 mm: 128²; below 1.5 mm: 96²; else 64²) that keeps
  the image's sampling error within 3 % (``RES_LADDER``). XYZ by the CIE 1931 functions (``tools.colour``), then
  linear sRGB in lux, negative components set to 0 (colours outside sRGB; stated).

Nothing here computes an image, a ray or a focal length: the engine does (``lfphys.core.optics.rays``,
``imaging``, ``theories.approx.ray_optics``); this module chooses where, with what and how finely, and converts
units.
"""

from __future__ import annotations

import functools
import hashlib
import json
import math
import os
import warnings
from concurrent.futures import ThreadPoolExecutor

import numpy as np

from lfphys.codes import code_of
from lfphys.core.optics import imaging as I
from lfphys.core.optics import materials
from lfphys.core.optics import rays as R
from lfphys.core.optics.radiation import planck_lambda
from lfphys.i18n import T
from lfphys.theories.approx import ray_optics as RO
from lfphys.tools import colour

# --- the bench's fixed parts ------------------------------------------------------------------------------------------
LAMS = np.arange(440.0, 681.0, 30.0)  # the nine wavelengths of the images in white light (nm)
LAMS_GREEN = np.arange(499.0, 572.0, 9.0)  # behind the green filter: nine wavelengths over its ±2.8 σ (nm)
GREEN = (535.0, 30.0)  # the green filter: a Gaussian band, centre and FWHM (nm; a stated idealisation, design §2.1)
LIGHTS = ("white", "green")
PICTURES = ("chart", "lamp")  # the transparency; a small lamp: a white disc of 3 mm (a bright point-like source)
LAM_D = 587.5618  # the helium d line: the paraxial and thin-lens values (SCHOTT's n_d)
FAN_LAMS = (470.0, 560.0, 650.0)  # the 2-D view's rays: blue, green, red (three of LAMS)
FAN_LAMS_GREEN = (508.0, 535.0, 562.0)  # behind the green filter (three of LAMS_GREEN)
FAN_POINTS = (10.0, 0.0)  # the picture's points whose meridional rays are drawn: the F's top bar, the centre (mm)
F_MARKS = ((-8.0, 12.0), (-8.0, -12.0))  # the ends of the F's stem: the image's height between them (Lab work)
PICTURE_SIZE = 40.0  # mm
PICTURE_PX = 128
WINDOW = 60.0  # the screen's window, mm (fixed: the image's change of size is seen)
BASE = 384  # the binning of the traced images (divisible by every entry of RES_LADDER)
RES_LADDER = (128, 96, 64, 48, 32, 24, 16, 12, 8)
SAMPLING_TOL = 0.03  # the sampling error of a shown image (relative rms on its lit pixels)
L_WHITE = 1000.0  # cd/m²: the picture's white (the lightbox's setting)
LAMP_T = 2856.0  # K: the lamp, a black body at CIE illuminant A's temperature
FILTERS = ((615.0, 40.0), (535.0, 35.0), (455.0, 30.0))  # red, green, blue: centre and sigma (nm)
KM = 683.0  # lm/W: the luminous efficacy at 555 nm (the definition of the candela)
FREE_PAD = 32  # the free-space screens: the picture's lattice extended by 32 pixels each side = 60 mm
IRIS_GAP = 0.5  # mm before the first lens's front surface (or its rim)
RAYS = {"atlas": (24, 48), "preview": (12, 24)}  # rays per pixel and wavelength: 1152 or 288
GHOST_RAYS = (4, 8)
MAX_THREADS = 4  # the wavelengths' traces run on up to four threads (each holds its screens' accumulators)
C_MM_S = 299_792_458_000.0  # the speed of light, mm/s

# The glasses (the owner's decision of 2026-12-04 on design §9 (b)): the engine's catalogue of real glasses, each with
# its own dispersion and absorption (``materials.lens_glasses``: thirteen SCHOTT glasses and fused silica, fourteen in
# the order of n_d; EX3 step E-L4), and the «model glass» of a chosen n_d and Abbe number V_d (``rays.ModelGlass``:
# Buchdahl's dispersion formula through n_d and V_d, a normal glass, no absorption), an idealisation, not a real
# material: the header lists it among the approximations wherever a lens is of it.
MODEL_GLASS = "model"
GLASSES = {g["id"]: T("{glass} ({family})", glass=g["name"], family=g["family_name"]) for g in materials.lens_glasses()}
GLASSES[MODEL_GLASS] = T("model glass (an idealisation)")
MODEL_DEFAULT = (1.5168, 64.17)  # n_d, V_d: N-BK7's printed values
SHAPES = {"convex": T("convex"), "flat": T("flat"), "concave": T("concave")}
MAX_LENSES = 3

LENS_SETS = {  # the Explore screen's lenses (design §2.4; the prototype's six lenses, s36_design_numbers.py)
    "biconvex": {"label": T("biconvex N-BK7, R ±100 mm"),
                 "lenses": [("convex", 100.0, "convex", 100.0, 8.0, 50.0, "schott_n_bk7", 0.0)]},
    "plano_curved": {"label": T("plano-convex N-BK7, curved side to the picture"),
                     "lenses": [("convex", 51.68, "flat", 51.68, 6.0, 40.0, "schott_n_bk7", 0.0)]},
    "plano_flat": {"label": T("plano-convex N-BK7, flat side to the picture"),
                   "lenses": [("flat", 51.68, "convex", 51.68, 6.0, 40.0, "schott_n_bk7", 0.0)]},
    "dense_flint": {"label": T("biconvex N-SF11, R ±100 mm"),
                    "lenses": [("convex", 100.0, "convex", 100.0, 8.0, 50.0, "schott_n_sf11", 0.0)]},
    "biconcave": {"label": T("biconcave N-BK7, R ±100 mm"),
                  "lenses": [("concave", 100.0, "concave", 100.0, 3.0, 40.0, "schott_n_bk7", 0.0)]},
    "two": {"label": T("the biconvex and the biconcave 40 mm behind it"),
            "lenses": [("convex", 100.0, "convex", 100.0, 8.0, 50.0, "schott_n_bk7", 0.0),
                       ("concave", 100.0, "concave", 100.0, 3.0, 40.0, "schott_n_bk7", 40.0)]},
}
LENS_KEYS = ("front", "r1", "back", "r2", "t", "diam", "glass", "gap")


def lens_params(k: int) -> list[str]:
    return [f"l{k}_{key}" for key in LENS_KEYS]


def set_params(set_id: str) -> dict:
    """The schema's parameters of a lens set (``LENS_SETS``): every lens parameter, unused lenses at their defaults."""
    out = {"n_lenses": len(LENS_SETS[set_id]["lenses"])}
    for k in range(1, MAX_LENSES + 1):
        vals = LENS_SETS[set_id]["lenses"][k - 1] if k <= out["n_lenses"] else DEFAULT_LENS
        out.update({key: v for key, v in zip(lens_params(k), vals) if key != "l1_gap"})  # the first has no gap
    return out


DEFAULT_LENS = ("convex", 100.0, "convex", 100.0, 8.0, 50.0, "schott_n_bk7", 40.0)


# --- seeds ------------------------------------------------------------------------------------------------------------
def setup_key(params: dict) -> int:
    """The set-up's key: its parameters but the mode (strip or flash: the same bench draws the same rays) as sorted
    JSON, hashed to 64 bits; every random stream of a set-up is seeded by the run's seed and this key, so that the
    points of an atlas, which share one seed, draw independent samples (RULES §10, «Stochastic points»)."""
    text = json.dumps({k: params[k] for k in sorted(params) if k != "mode"}, sort_keys=True, default=repr)
    return int.from_bytes(hashlib.sha256(text.encode("utf-8")).digest()[:8], "little")


def seed_of(seed: int, params: dict, *stream: int) -> list[int]:
    return [int(seed), setup_key(params), *map(int, stream)]


# --- the picture ------------------------------------------------------------------------------------------------------
def picture_weights(picture: str = "chart", npx: int = PICTURE_PX) -> np.ndarray:
    """The three filter weights per pixel of a picture: the chart (``chart``) or the lamp, a white disc of 3 mm
    diameter at the centre (each pixel weighted by its covered share, from a 16 × 16 subgrid)."""
    if picture == "chart":
        return chart(npx)
    if picture != "lamp":
        raise ValueError(T("unknown picture {p}", p=picture))
    sub = 16
    u = ((np.arange(npx * sub) + 0.5) / (npx * sub)) * PICTURE_SIZE - PICTURE_SIZE / 2
    X, Y = np.meshgrid(u, -u)
    cover = (X * X + Y * Y <= 1.5 ** 2).reshape(npx, sub, npx, sub).mean(axis=(1, 3))
    return np.repeat(cover[:, :, None], 3, axis=2)


def lams_of(light: str = "white") -> np.ndarray:
    """The wavelengths sampled for a light: nine over the visible (white) or over the green filter's band."""
    return LAMS_GREEN if light == "green" else LAMS


def green_filter(lam) -> np.ndarray:
    """The green filter's transmittance: a Gaussian of 535 nm centre and 30 nm FWHM (peak 1; an idealisation)."""
    c, fwhm = GREEN
    return np.exp(-0.5 * ((np.asarray(lam, float) - c) / (fwhm / (2.0 * math.sqrt(2.0 * math.log(2.0))))) ** 2)


def chart(npx: int = PICTURE_PX) -> np.ndarray:
    """The transparency's three filter weights per pixel (npx, npx, 3: red, green, blue; row 0 at the top, +y up):
    the white «F» (its stem at x = −8 mm from y = −12 to +12 mm), the red, green and blue squares (7 mm) at
    x = 10 mm, gratings of 1, 2 and 4 mm periods along the bottom; elsewhere opaque."""
    W = np.zeros((npx, npx, 3))
    u = (np.arange(npx) + 0.5) / npx * PICTURE_SIZE - PICTURE_SIZE / 2
    X, Y = np.meshgrid(u, -u)
    F = ((abs(X + 8) < 2) & (Y > -12) & (Y < 12)) | ((Y > 8) & (Y < 12) & (X > -10) & (X < 4)) | \
        ((Y > -2) & (Y < 2) & (X > -10) & (X < 0))
    W[F] = 1.0
    for (cx, cy, k) in ((10, 10, 0), (10, 0, 1), (10, -10, 2)):
        W[(abs(X - cx) < 3.5) & (abs(Y - cy) < 3.5), k] = 1.0
    for x0, per in ((-18, 1.0), (-14, 2.0), (2, 4.0)):
        W[(Y < -15) & (Y > -19) & (X > x0) & (X < x0 + 3 * per) & (np.mod(X - x0, per) < per / 2)] = 1.0
    return W


def filters(lam) -> np.ndarray:
    """The three filters' transmittances at lam (nm): (…, 3), red, green, blue (the design's smooth curves)."""
    lam = np.asarray(lam, float)
    return np.stack([np.exp(-0.5 * ((lam - c) / s) ** 2) for c, s in FILTERS], axis=-1)


def lamp_shape(lam) -> np.ndarray:
    """The lamp's spectral radiance shape: Planck's law at 2856 K (per m of wavelength, any scale)."""
    return planck_lambda(np.asarray(lam, float) * 1e-9, LAMP_T)


def _white_scale() -> float:
    """The factor k making the white's spectral radiance k · lamp(λ) · Σ filters(λ) (W m⁻² sr⁻¹ nm⁻¹) have the
    luminance L_WHITE: L_v = 683 lm/W ∫ L_λ ȳ dλ on the CIE functions' 1 nm grid."""
    lam = colour.LAMBDA_NM
    s = lamp_shape(lam) * filters(lam).sum(-1)
    return L_WHITE / (KM * float(np.sum(s * colour.cmf(lam, "y"))))


WHITE_K = _white_scale()


def white_radiance(lam) -> np.ndarray:
    """The white's spectral radiance (W m⁻² sr⁻¹ nm⁻¹) at lam (nm)."""
    return WHITE_K * lamp_shape(lam) * filters(lam).sum(-1)


def picture_radiance(lams=LAMS, light: str = "white", picture: str = "chart") -> np.ndarray:
    """(n_lam, 128, 128): the picture's spectral radiance (W m⁻² sr⁻¹ nm⁻¹), behind the green filter when ``light`` is
    green."""
    W = picture_weights(picture)
    lams = np.asarray(lams, float)
    B = filters(lams) * (WHITE_K * lamp_shape(lams) * (green_filter(lams) if light == "green" else 1.0))[:, None]
    return np.einsum("yxk,lk->lyx", W, B)


def white_light(lams, light: str = "white") -> np.ndarray:
    """The white's spectral radiance at ``lams``, behind the green filter when ``light`` is green."""
    return white_radiance(lams) * (green_filter(lams) if light == "green" else 1.0)


def luminous_weights(lams=LAMS) -> np.ndarray:
    """683 ȳ(λ) Δλ per sample (lm/W · nm): Σ E_λ · w = the illuminance (lux) of a spectral irradiance E_λ (W m⁻² nm⁻¹)
    sampled at ``lams`` (the bands of ``imaging.band_weights``)."""
    return KM * colour.cmf(lams, "y") * I.band_weights(lams)


def to_rgb(E, lams=LAMS, axis: int = 0) -> np.ndarray:
    """Linear sRGB (…, 3) in lux of spectral irradiances E (W m⁻² nm⁻¹, the wavelengths along ``axis``): XYZ by the
    CIE 1931 functions (``tools.colour``) times 683 lm/W, then the sRGB primaries; negative components (colours
    outside sRGB's gamut) set to 0."""
    xyz = KM * I.to_xyz(E, lams, colour.cmfs(lams), axis=axis)
    return np.clip(xyz @ colour.XYZ_TO_SRGB.T, 0.0, None)


# --- the bench as parameters ------------------------------------------------------------------------------------------
def medium_of(glass: str, n_d: float | None = None, v_d: float | None = None) -> R.Medium:
    """The lens's medium: a real glass of the engine (``rays.Material``), or the model glass of n_d and V_d
    (``rays.ModelGlass``; outside its range a coded refusal ``glass.model_parameters``)."""
    if glass not in GLASSES:
        raise ValueError(T("unknown glass {g}", g=glass))
    if glass == MODEL_GLASS:
        nd, vd = MODEL_DEFAULT if n_d is None else (float(n_d), float(v_d))
        return R.ModelGlass(nd, vd, name="model glass")
    return R.Material(glass)


def internal_transmittance(ln: dict, lam: float) -> float:
    """The lens's internal transmittance over its centre thickness: a real glass's from its data
    (``materials.internal_transmittance``), the model glass's from its κ (none: 1)."""
    if ln["glass"] != MODEL_GLASS:
        return float(materials.internal_transmittance(ln["glass"], lam, ln["t"]))
    return float(math.exp(-4.0 * math.pi * ln["medium"].kappa(lam) * ln["t"] * 1e6 / lam))


def radius(shape: str, r: float, side: int) -> float:
    """The surface's signed radius (``core.optics.rays``: > 0 its centre to the right) from its shape seen from
    outside the lens: a convex front surface (side 1) bulges to the left (R > 0), a convex back surface (side 2) to
    the right (R < 0); flat: infinite."""
    if shape == "flat":
        return math.inf
    sign = 1.0 if (shape == "convex") == (side == 1) else -1.0
    return sign * float(r)


def lenses_of(params: dict) -> list[dict]:
    """The lenses as dicts: R1, R2, t, semi, glass, z_mid (the middle of the centre thickness, mm on the bench),
    z_front."""
    n = int(params["n_lenses"])
    out, z_mid = [], 0.0
    for k in range(1, n + 1):
        p = {key: params.get(f"l{k}_{key}", 0.0) for key in LENS_KEYS}
        if k > 1:
            z_mid += float(p["gap"])
        t = float(p["t"])
        nd, vd = params.get(f"l{k}_nd", MODEL_DEFAULT[0]), params.get(f"l{k}_vd", MODEL_DEFAULT[1])
        out.append({"k": k, "R1": radius(p["front"], p["r1"], 1), "R2": radius(p["back"], p["r2"], 2), "t": t,
                    "semi": float(p["diam"]) / 2.0, "glass": p["glass"], "z_mid": z_mid, "z_front": z_mid - t / 2.0,
                    "front": p["front"], "back": p["back"], "nd": float(nd), "vd": float(vd)})
    return out


class BenchError(ValueError):
    """A set-up the bench cannot build: ``text`` and ``hint`` for the owner (``lfviz.errors.Refusal``)."""

    def __init__(self, text, hint=None):
        super().__init__(text)
        self.text, self.hint = text, hint


def build(params: dict) -> dict:
    """The bench of ``params``: the system (the iris and the lenses), the picture's plane and the limits of the
    screens. Raises ``BenchError`` (a lens the engine refuses: its edge, its radii, lenses that overlap; a picture
    too near the lens)."""
    L = lenses_of(params)
    a = float(params["iris_mm"])
    d = float(params["d_mm"])
    first = L[0]
    try:
        for ln in L:
            ln["medium"] = medium_of(ln["glass"], ln["nd"], ln["vd"])
        s1 = R.Surface(first["z_front"], first["R1"], first["semi"], R.AIR)
        z_iris = first["z_front"] + min(0.0, float(s1.sag(min(a, first["semi"])))) - IRIS_GAP
        elements = [R.Surface(z_iris, math.inf, a, stop=True, name="iris")]
        for ln in L:
            elements.append(R.Lens(ln["z_front"], ln["R1"], ln["R2"], ln["t"], ln["semi"], ln["medium"],
                                   name=f"lens{ln['k']}"))
        system = R.System(elements)
    except ValueError as e:
        code = code_of(e)
        hint = {"rays.edge_thickness": T("make the lens thicker in the middle, its radii larger or its diameter "
                                         "smaller"),
                "rays.radius_small": T("make the radius larger than half the lens's diameter, or the diameter "
                                       "smaller"),
                "rays.overlap": T("move the lenses farther apart"),
                "glass.model_parameters": T("choose the model glass's n_d and V_d within the ranges said")}.get(code)
        raise BenchError(e.args[0] if e.args else T("the lens cannot be built"), hint) from e
    z_pic = -d
    if z_pic > z_iris - 3.0:
        raise BenchError(T("the picture at {d:g} mm from the lens's middle stands at or behind the iris",
                           d=d), T("put the picture farther from the lens"))
    last = system.surfaces[-1]
    z_back = last.z + max(0.0, float(last.sag(last.semi)))  # the last surface's rearmost point
    light, picture = params.get("light", "white"), params.get("picture", "chart")
    if light not in LIGHTS or picture not in PICTURES:
        raise BenchError(T("unknown light {l} or picture {p}", l=str(light), p=str(picture)))
    return {"system": system, "lenses": L, "iris": {"z": z_iris, "a": a}, "z_pic": z_pic, "d": d,
            "z_back": z_back, "z_min": float(math.ceil(z_back + 1.0)), "light": light, "picture": picture,
            "lams": lams_of(light)}


# --- the school's laws beside the traced ones -------------------------------------------------------------------------
def school_laws(bench: dict) -> dict:
    """The paraxial values at the d line (``ray_optics``: the matrices of the real thick lenses) and the thin-lens
    ones (the lensmaker's f of every lens at its middle, the thin-lens equation, as the school measures): f, the
    image's position (mm on the bench, from the first lens's middle) and the magnification."""
    S = bench["system"]
    cp = RO.cardinal_points(S, LAM_D)
    im = RO.image(S, LAM_D, bench["z_pic"])
    mats, z_prev, f_thin = [], bench["z_pic"], []
    for ln in bench["lenses"]:
        n = ln["medium"].n(LAM_D)
        f = RO.lensmaker_f(float(n), ln["R1"], ln["R2"])
        f_thin.append(f)
        mats += [RO.free(ln["z_mid"] - z_prev), RO.thin_lens(f)]
        z_prev = ln["z_mid"]
    M = RO.system(*mats)
    z_thin = z_prev - M[0, 1] / M[1, 1] if M[1, 1] != 0 else math.inf
    m_thin = M[0, 0] - M[0, 1] / M[1, 1] * M[1, 0] if M[1, 1] != 0 else math.inf
    lens_mats = []  # the thin lenses alone, from the first lens's middle to the last's: their combined power
    for i, (ln, f) in enumerate(zip(bench["lenses"], f_thin)):
        if i:
            lens_mats.append(RO.free(ln["z_mid"] - bench["lenses"][i - 1]["z_mid"]))
        lens_mats.append(RO.thin_lens(f))
    P_thin = -RO.system(*lens_mats)[1, 0]
    single = len(bench["lenses"]) == 1
    out = {"efl": float(cp["efl"]), "bfl": float(cp["bfl"]), "z_F": float(cp["z_F"]), "z_Fp": float(cp["z_Fp"]),
           "z_H": float(cp["z_H"]), "z_Hp": float(cp["z_Hp"]),
           "z_par": float(im["z"]), "m_par": float(im["m"]), "virtual": bool(im["virtual"]),
           "f_thin": float(1.0 / P_thin) if P_thin != 0 else math.inf, "z_thin": float(z_thin),
           "m_thin": float(m_thin), "f_thin_each": [float(f) for f in f_thin]}
    if single:
        ln = bench["lenses"][0]
        n = float(ln["medium"].n(LAM_D))
        out["f_gullstrand"] = float(RO.thick_lens_f(n, ln["R1"], ln["R2"], ln["t"]))
        out["n_d"] = n
    return out


def near_axis_focus(bench: dict, h_rel: float = 1e-3) -> float:
    """The image of the axial point by two real rays at the heights ±h_rel × the iris's radius (d line): where they
    cross the axis behind the last surface (a virtual image: their backward extensions). The paraxial limit of the
    exact rays: the check against the matrices."""
    S = bench["system"]
    h = h_rel * min(bench["iris"]["a"], min(s.semi for s in S.surfaces))
    P = np.array([[0.0, 0.0, bench["z_pic"]]] * 2)
    targets = np.array([[0.0, h], [0.0, -h]])
    a = R.aim(S, LAM_D, P, targets, 0)
    r = R.trace(S, LAM_D, a["P"], a["D"])
    z = r.P[:, 2] - r.P[:, 1] * r.D[:, 2] / r.D[:, 1]
    return float(np.mean(z))


def axial_weight(bench: dict, lam: float) -> tuple[float, float]:
    """The axial ray's Fresnel and bulk weight (traced) and its closed form: Π over the surfaces of
    1 − ((n₁ − n₂)/(n₁ + n₂))² (unpolarised, normal incidence) times Π of each glass's internal transmittance over its
    centre thickness (``internal_transmittance``)."""
    S = bench["system"]
    r = R.trace(S, lam, [[0.0, 0.0, bench["z_pic"]]], [[0.0, 0.0, 1.0]])
    ref = 1.0
    for ln in bench["lenses"]:
        n = float(ln["medium"].n(lam))
        ref *= (1.0 - ((n - 1.0) / (n + 1.0)) ** 2) ** 2 * internal_transmittance(ln, lam)
    return float(r.w[0]), float(ref)


def glass_delay(bench: dict, lam: float) -> tuple[float, float]:
    """The axial ray's delay by the glass (s): its group path less the geometric length, over c (traced), and the
    closed form Σ (n_g − 1) t / c with n_g = n − λ dn/dλ of each glass (its medium's n and dn/dλ: SCHOTT's or
    Malitson's formula, ``materials.dindex``, or the model glass's)."""
    S = bench["system"]
    z_end = bench["z_back"] + 1.0
    r = R.trace(S, lam, [[0.0, 0.0, bench["z_pic"]]], [[0.0, 0.0, 1.0]])
    gpl = float(r.to_plane(z_end)["gpl"][0])
    ref = 0.0
    for ln in bench["lenses"]:
        n = float(ln["medium"].n(lam))
        dn = float(ln["medium"].dn(lam))
        ref += (n - lam * dn - 1.0) * ln["t"]
    return (gpl - (z_end - bench["z_pic"])) / C_MM_S, ref / C_MM_S


# --- spots: the blur, the centroids, the smallest blur ----------------------------------------------------------------
def white_spots(bench: dict, points, zs, *, rays=(32, 64), seed=0) -> tuple[np.ndarray, np.ndarray]:
    """The luminous-weighted (the white's L_λ ȳ Δλ) centroid (n_pt, n_z, 2) and RMS radius (n_pt, n_z) of the spots of
    the picture's points ``points`` [(x, y), …] on the planes ``zs`` behind the last surface, over the nine
    wavelengths (``imaging.spot``: a jittered stratified grid over the iris)."""
    S = bench["system"]
    zs = np.asarray(zs, float)
    lams = bench["lams"]
    wl = white_light(lams, bench["light"]) * luminous_weights(lams)
    cen = np.full((len(points), len(zs), 2), np.nan)
    rms = np.full((len(points), len(zs)), np.nan)
    for ip, (x, y) in enumerate(points):
        S0, S1, S2 = 0.0, np.zeros((len(zs), 2)), np.zeros(len(zs))
        for il, lam in enumerate(lams):
            sp = I.spot(S, float(lam), (x, y, bench["z_pic"]), (), rays=rays, seed=seed + 7919 * il + 104729 * ip,
                        polarization="sp")
            pw = sp.power * wl[il]
            if not pw.size:
                continue
            S0 += float(pw.sum())
            for c0 in range(0, len(zs), 256):
                H = I._carry(sp.P, sp.D, zs[c0:c0 + 256])  # (k, n, 2)
                S1[c0:c0 + 256] += np.einsum("kni,n->ki", H, pw)
                S2[c0:c0 + 256] += np.einsum("kn,n->k", (H * H).sum(-1), pw)
        if S0 > 0:
            cen[ip] = S1 / S0
            rms[ip] = np.sqrt(np.maximum(S2 / S0 - (cen[ip] ** 2).sum(-1), 0.0))
    return cen, rms


def smallest_blur(bench: dict, laws: dict, seed: int = 0) -> dict:
    """Where the picture centre's white spot is smallest (RMS) behind the last lens: a scan at 0.5 mm, refined at
    0.02 mm around its minimum. ``z_best`` None when the smallest is the scan's first plane (the light only spreads
    behind the lens: no real image)."""
    z0 = bench["z_min"]
    if not laws["virtual"] and laws["z_par"] > z0:
        z1 = laws["z_par"] + 60.0
    else:
        z1 = z0 + 300.0
    zs = np.arange(z0, z1 + 1e-9, 0.5)
    _, rms = white_spots(bench, [(0.0, 0.0)], zs, rays=(24, 48), seed=seed)
    k = int(np.nanargmin(rms[0]))
    if k == 0:
        return {"z_best": None, "rms_best": float(rms[0, 0]), "z_scan": (float(z0), float(z1))}
    fine = np.arange(zs[k] - 1.0, zs[k] + 1.0 + 1e-9, 0.02)
    _, rf = white_spots(bench, [(0.0, 0.0)], fine, rays=(24, 48), seed=seed)
    j = int(np.nanargmin(rf[0]))
    return {"z_best": float(fine[j]), "rms_best": float(rf[0, j]), "z_scan": (float(z0), float(z1))}


# --- the screens' positions -------------------------------------------------------------------------------------------
def screen_positions(bench: dict, laws: dict, best: dict, fine: bool = False) -> tuple[list[float], list[float]]:
    """(before, behind): the screens' positions (mm on the bench, whole millimetres of its scale). Before the iris: 2,
    5, 10, 20, 40, 80, 160, 320 mm from the picture while they stay 2 mm before the iris, and one just before it.
    Behind the last lens, with a real image: every millimetre within 6 mm of the smallest blur, the paraxial image
    and its two neighbours when they lie beyond that, two positions 5 mm apart on each side, two 20 mm apart beyond,
    and up to six evenly from just behind the lens to the near side; without one: 0, 2, 5, 10, 20, 40, 60, 80, 100,
    150 and 200 mm behind the lens (farther, the light has spread far past the 60 mm window). ``fine`` (Lab work's
    far object, design §2.5 part 2a): no screen before the lens, and every half millimetre from 4 mm before the nearer of
    the smallest blur and the paraxial image to 4 mm beyond the farther, and four positions 10 and 20 mm beyond each
    end."""
    zi, zp = bench["iris"]["z"], bench["z_pic"]
    last_free = math.floor(zi - 1.5)
    before = sorted({round(zp + dz) for dz in (2, 5, 10, 20, 40, 80, 160, 320) if zp + dz <= last_free - 2}
                    | {last_free})
    before = [float(z) for z in before if z > zp]
    z0 = bench["z_min"]
    real = (not laws["virtual"]) and laws["z_par"] > z0 + 8 and best["z_best"] is not None
    if real and fine:
        lo = math.floor(2 * (min(best["z_best"], laws["z_par"]) - 4.0)) / 2
        hi = math.ceil(2 * (max(best["z_best"], laws["z_par"]) + 4.0)) / 2
        run = [lo + 0.5 * k for k in range(int(round(2 * (hi - lo))) + 1)]
        ends = [lo - 20, lo - 10, hi + 10, hi + 20]
        return [], sorted({float(z) for z in run + ends if z >= z0})  # the far picture's step: behind the lens only
    if real:
        c = round(best["z_best"])
        a, b = max(z0, c - 6), c + 6
        fine = list(range(int(a), int(b) + 1))
        zp = round(laws["z_par"])
        if zp > b:  # the paraxial image beyond the fine run: it and its neighbours (the school's law's place)
            fine += [zp - 1, zp, zp + 1]
            b = zp + 1
        elif zp < a:
            fine += [zp - 1, zp, zp + 1]
            a = max(z0, zp - 1)
        near = [a - 10, a - 5] if a - 5 > z0 + 2 else []
        far = [b + 5, b + 10, b + 30, b + 50]
        lens_side = []
        top = (near[0] if near else a) - 10
        if top > z0:
            k = int(min(6, max(1, math.ceil((top - z0) / 20.0))))
            lens_side = sorted({round(v) for v in np.linspace(z0, top, k + 1)[:-1]} | {int(z0)})
        behind = sorted({float(z) for z in lens_side + near + fine + far if z >= z0})
    else:
        behind = [float(z0 + dz) for dz in (0, 2, 5, 10, 20, 40, 60, 80, 100, 150, 200)]
    return before, behind


# --- the images -------------------------------------------------------------------------------------------------------
def _memory_parts(n_planes: int, arrival: bool) -> tuple[float, float]:
    """(shared, per thread) bytes of a strip of ``n_planes`` screens behind the lenses: the images, their half
    differences and the ghosts' (float32, nine wavelengths, BASE²; with the flash also the nine arrival maps, float64)
    plus 450 MB for the rest; per thread the accumulators of ``imaging.image_planes`` (two halves and three images of
    float64 per screen; with the flash two more). Measured: 1.51 GB at 28 screens and four threads (the strip), 1.91 GB
    at 25 (the flash), against 1.56 and 1.94 GB here."""
    img = n_planes * BASE ** 2
    shared = 3 * len(LAMS) * img * 4 + (len(LAMS) * img * 8 if arrival else 0) + 450e6
    return shared, (7 if arrival else 5) * img * 8


def memory_estimate(n_planes: int, arrival: bool = False) -> float:
    """The least memory a strip needs (bytes): the shared part and one thread (``trace_strip`` runs as many threads
    as the process's memory limit allows, up to MAX_THREADS: the results do not depend on their number)."""
    shared, per = _memory_parts(n_planes, arrival)
    return shared + per


def _threads(n_planes: int | None = None, arrival: bool = False) -> int:
    """The threads of ``trace_strip``: the CPUs given, at most MAX_THREADS, and no more than the process's memory
    limit (RLIMIT_DATA, set by lfviz.limits for a worker) leaves room for."""
    try:
        n = len(os.sched_getaffinity(0))
    except AttributeError:
        n = os.cpu_count() or 1
    n = max(1, min(MAX_THREADS, n))
    if n_planes:
        try:
            import resource  # noqa: PLC0415 - POSIX only
            lim = resource.getrlimit(resource.RLIMIT_DATA)[0]
        except (ImportError, OSError, ValueError):
            lim = -1
        if lim not in (-1, getattr(resource, "RLIM_INFINITY", -1)) and lim > 0:
            shared, per = _memory_parts(n_planes, arrival)
            n = max(1, min(n, int((lim - shared) // per)))
    return n


def _block(a: np.ndarray, k: int, how: str = "sum") -> np.ndarray:
    """(…, n, n) → (…, n/k, n/k): sums (or minima, NaN ignored) over k × k blocks."""
    *lead, n, m = a.shape
    b = a.reshape(*lead, n // k, k, m // k, k)
    if how == "sum":
        return b.sum(axis=(-3, -1))
    with warnings.catch_warnings():  # a block where no light arrives stays NaN
        warnings.simplefilter("ignore", RuntimeWarning)
        return np.nanmin(np.nanmin(b, axis=-1), axis=-2)


def _rel_error(img: np.ndarray, err: np.ndarray, lit: float = 0.05) -> float:
    """The relative rms sampling error on the lit pixels (above ``lit`` of the maximum), as
    ``ImagePlanes.sampling_error``."""
    mx = img.max()
    if not mx > 0:
        return float("nan")
    m = img > lit * mx
    return float(np.sqrt(np.mean((err[m] / img[m]) ** 2)))


def trace_strip(bench: dict, zs, *, rays=(24, 48), seed=(0,), arrival: bool = False, ghosts: bool = True) -> dict:
    """The spectral images on the screens ``zs`` behind the last lens, at BASE² over the window: one direct trace per
    wavelength (``imaging.image_planes``; seeds ``seed + [il]``), run on up to MAX_THREADS threads (the results do
    not depend on their number), and the two-reflection ghosts' light from a second trace of GHOST_RAYS per
    pixel (its ghost light alone). Returns E, half (n_z, n_lam, BASE, BASE; float32), E_ghost, flux_window, flux_out,
    flux_launched, flux_ghost (per wavelength), fates, arrival (n_z, BASE, BASE: the earliest group path, mm, over the
    wavelengths)."""
    S = bench["system"]
    lams = bench["lams"]
    rad = picture_radiance(lams, bench["light"], bench["picture"])
    zs = np.asarray(zs, float)
    has_ghosts = ghosts and bool(R.ghost_paths(S))

    def one(il):
        pic = I.LambertianPicture(rad[il:il + 1], lams[il:il + 1], PICTURE_SIZE, bench["z_pic"])
        ip = I.image_planes(S, pic, zs, window=WINDOW, pixels=BASE, rays=rays, seed=list(seed) + [il],
                            polarization="sp", arrival=arrival, check_diffraction=False)  # checked on the shown pixel
        out = {"E": ip.E[:, 0].astype(np.float32), "half": ip.half_diff[:, 0].astype(np.float32),
               "fw": ip.flux_window[:, 0], "fo": float(ip.flux_out[0]), "fl": float(ip.flux_launched[0]),
               "fates": ip.fates, "arr": ip.arrival, "fg": 0.0, "Eg": None}
        if has_ghosts:
            ig = I.image_planes(S, pic, zs, window=WINDOW, pixels=BASE, rays=GHOST_RAYS, seed=list(seed) + [100 + il],
                                polarization="sp", ghosts=True, check_diffraction=False)
            out["Eg"] = ig.E_ghost[:, 0].astype(np.float32)
            out["fg"] = float(ig.flux_ghost[0])
            area = (WINDOW / BASE) ** 2
            out["fw"] = out["fw"] + ig.E_ghost[:, 0].sum(axis=(1, 2)) * area
        return out

    with ThreadPoolExecutor(_threads(len(zs), arrival)) as ex:
        res = list(ex.map(one, range(len(lams))))
    nz, nl = len(zs), len(lams)
    E = np.empty((nz, nl, BASE, BASE), np.float32)
    half = np.empty_like(E)
    Eg = np.zeros_like(E) if has_ghosts else None
    for il, r in enumerate(res):
        E[:, il] = r["E"] + (r["Eg"] if r["Eg"] is not None else 0.0)
        half[:, il] = r["half"]
        if Eg is not None:
            Eg[:, il] = r["Eg"]
    fates = {k: sum(r["fates"][k] for r in res) for k in res[0]["fates"]}
    arr = None
    if arrival:
        with warnings.catch_warnings():  # a pixel no light reaches stays NaN
            warnings.simplefilter("ignore", RuntimeWarning)
            arr = np.nanmin(np.stack([r["arr"] for r in res]), axis=0)
    return {"E": E, "half": half, "E_ghost": Eg, "z": zs,
            "flux_window": np.stack([r["fw"] for r in res], axis=1),
            "flux_out": np.array([r["fo"] for r in res]), "flux_launched": np.array([r["fl"] for r in res]),
            "flux_ghost": np.array([r["fg"] for r in res]),
            "fates": fates, "arrival": arr}


def choose_resolution(Ey: np.ndarray, hy: np.ndarray, rms_blur: float) -> tuple[int, float]:
    """A plane's pixels: the finest of RES_LADDER its blur asks for (the RMS spot of the picture's centre below 0.5
    mm: 128²; below 1.5 mm: 96²; else 64²; no spot: 64²), coarsened while the image's sampling error (relative rms of
    the luminance on its lit pixels) exceeds SAMPLING_TOL. Returns (pixels, that error)."""
    if math.isfinite(rms_blur) and rms_blur < 0.5:
        start = 128
    elif math.isfinite(rms_blur) and rms_blur < 1.5:
        start = 96
    else:
        start = 64
    err = float("nan")
    for n in RES_LADDER[RES_LADDER.index(start):]:
        k = BASE // n
        err = _rel_error(_block(Ey, k), _block(hy, k))  # the half difference is linear: its block sum is the sum's
        if not err > SAMPLING_TOL:
            return n, err
    return RES_LADDER[-1], err


def free_space(bench: dict, zs) -> dict:
    """The screens before the iris (they see the whole picture): ``imaging.free_space_planes`` on the picture's
    lattice extended to the 60 mm window (192², 0.3125 mm), exact. Pixels: 192² within 5 mm of the picture, 96² within
    20 mm, 64² beyond (the light of a point spreads over about the distance). The «F»'s height on each
    (``image_h``): the picture's own (``F_MARKS``), not a computed image — before a lens the light of every point
    spreads symmetrically about it (the view factor is even), so the centroids of the marks' light stay on the marks;
    the header says so."""
    rad = picture_radiance(bench["lams"], bench["light"], bench["picture"])
    pic = I.LambertianPicture(rad, bench["lams"], PICTURE_SIZE, bench["z_pic"])
    dz = np.asarray(zs, float) - bench["z_pic"]
    fs = I.free_space_planes(pic, dz, margin=FREE_PAD)
    out = []
    px = PICTURE_SIZE / PICTURE_PX
    for iz, d in enumerate(dz):
        k = 1 if d <= 5 else (2 if d <= 20 else 3)
        E = fs.E[iz] if k == 1 else _block(fs.E[iz], k) / (k * k)
        out.append({"E": E, "n": E.shape[-1], "flux": E.sum(axis=(1, 2)) * (px * k) ** 2, "k": k,
                    "image_h": abs(F_MARKS[0][1] - F_MARKS[1][1])})
    return {"planes": out, "kernel_share": fs.kernel_share, "x": fs.x, "y": fs.y}


def _rect_disc_area(x0: float, x1: float, y0: float, y1: float, r: float) -> float:
    """The exact area of the rectangle [x0, x1] × [y0, y1] inside the disc of radius r about the origin: the integral
    over u of the chord's part within [y0, y1], piecewise in closed form (∫ √(r² − u²) du = (u √(r² − u²) +
    r² asin(u/r)) / 2) between the points where the circle crosses y = y0 and y = y1."""
    a, b = max(x0, -r), min(x1, r)
    if not a < b:
        return 0.0
    cuts = [a, b]
    for y in (y0, y1):
        if abs(y) < r:
            u = math.sqrt(r * r - y * y)
            cuts += [v for v in (-u, u) if a < v < b]
    cuts = sorted(cuts)

    def G(u):  # ∫ √(r² − u²) du
        return 0.5 * (u * math.sqrt(max(r * r - u * u, 0.0)) + r * r * math.asin(max(-1.0, min(1.0, u / r))))

    area = 0.0
    for p, q in zip(cuts[:-1], cuts[1:]):
        m = 0.5 * (p + q)
        s = math.sqrt(max(r * r - m * m, 0.0))
        top, bottom = min(y1, s), max(y0, -s)
        if top <= bottom:
            continue
        area += (y1 * (q - p) if y1 < s else G(q) - G(p)) - (y0 * (q - p) if y0 > -s else -(G(q) - G(p)))
    return area


@functools.lru_cache(maxsize=16)
def disc_weights(n: int, radius: float = 2.5) -> np.ndarray:
    """(n, n): the area (mm²) of each pixel of the 60 mm window on an n² grid that lies inside the central disc of
    ``radius`` mm — the exact overlap of the square pixel and the disc (``_rect_disc_area``); they sum to π r²."""
    edges = np.arange(n + 1) / n * WINDOW - WINDOW / 2
    w = np.zeros((n, n))
    for i in range(n):
        y0, y1 = edges[i], edges[i + 1]
        for j in range(n):
            x0, x1 = edges[j], edges[j + 1]
            near = math.hypot(max(x0, 0.0, -x1), max(y0, 0.0, -y1))  # the pixel's point nearest the centre
            if near >= radius:
                continue
            far = math.hypot(max(abs(x0), abs(x1)), max(abs(y0), abs(y1)))
            w[i, j] = (x1 - x0) * (y1 - y0) if far <= radius else _rect_disc_area(x0, x1, y0, y1, radius)
    w.setflags(write=False)
    return w


def central_light(E, wy, radius: float = 2.5) -> float:
    """The luminous flux (mlm) on the screen's central disc of ``radius`` mm (a photometer's 5 mm aperture): the
    spectral image E (n_lam, n, n; W m⁻² nm⁻¹ over the 60 mm window, pixel averages or centre values) times each
    pixel's exact area inside the disc (``disc_weights``): a uniform irradiance gives E π r² at every resolution (an
    earlier build counted the pixels whose centres lie in the disc with their whole area: +1.0 … +7.4 % by the
    resolution)."""
    n = E.shape[-1]
    return float(np.einsum("lyx,yx,l->", E, disc_weights(int(n), float(radius)), wy) * 1e-3)


def free_arrival(bench: dict, z: float, n: int) -> np.ndarray:
    """The earliest arrival (group path in air, mm) of the flash at the n² pixel centres of a screen before the iris:
    the distance to the nearest lit pixel centre of the picture (air: n_g = 1, the bench's air; light reaches a pixel
    first from the nearest lit point)."""
    W = picture_weights(bench["picture"]).sum(-1) > 0
    u = (np.arange(PICTURE_PX) + 0.5) / PICTURE_PX * PICTURE_SIZE - PICTURE_SIZE / 2
    X, Y = np.meshgrid(u, -u)
    lit = np.stack([X[W], Y[W]], 1)
    c = (np.arange(n) + 0.5) / n * WINDOW - WINDOW / 2
    sx, sy = np.meshgrid(c, -c)
    pts = np.stack([sx.ravel(), sy.ravel()], 1)
    best = np.full(len(pts), np.inf)
    for c0 in range(0, len(lit), 512):
        d2 = ((pts[:, None, :] - lit[None, c0:c0 + 512, :]) ** 2).sum(-1)
        best = np.minimum(best, d2.min(axis=1))
    dz = z - bench["z_pic"]
    return np.sqrt(best + dz * dz).reshape(n, n)


# --- the 2-D view's rays ----------------------------------------------------------------------------------------------
def fans(bench: dict, z_end: float, n: int = 9) -> dict:
    """The meridional rays drawn in the 2-D view (``rays.meridional_fan``): from each of FAN_POINTS at each of
    FAN_LAMS, ``n`` rays over the iris, continued to ``z_end``. Returns pts (n_fan · n, n_vert, 2: z, y; NaN where a
    ray stopped), gp (the group path at every vertex, mm: each segment's length times its medium's group index),
    gpl_engine (each ray's group path at its last surface, from the engine's trace), point (the picture point's
    index), lam."""
    S = bench["system"]
    pts, gps, gpl_eng, gp_last, which, lam_of = [], [], [], [], [], []
    for ip, y in enumerate(FAN_POINTS):
        for lam in (FAN_LAMS_GREEN if bench["light"] == "green" else FAN_LAMS):
            f = R.meridional_fan(S, lam, y, bench["z_pic"], n, z_end=z_end)
            P = f.points  # (n, steps + 2, 3)
            media = [S.forward.steps[0].before] + [st.after for st in S.forward.steps]
            ng = np.array([m.group_index(lam) for m in media])  # segment j (vertex j → j + 1) is in media[j]
            seg = np.linalg.norm(np.diff(P, axis=1), axis=-1)
            gp = np.concatenate([np.zeros((n, 1)), np.cumsum(seg * ng[None, :seg.shape[1]], axis=1)], axis=1)
            pts.append(P[..., [2, 1]])
            gps.append(gp)
            alive = f.rays.alive
            gpl_eng.append(np.where(alive, f.rays.gpl, np.nan))
            gp_last.append(np.where(alive, gp[:, len(S.surfaces)], np.nan))
            which += [ip] * n
            lam_of += [lam] * n
    return {"pts": np.concatenate(pts).astype(np.float32), "gp": np.concatenate(gps).astype(np.float32),
            "gpl_engine": np.concatenate(gpl_eng), "gp_last": np.concatenate(gp_last),
            "point": np.array(which, np.int8), "lam": np.array(lam_of, np.float32)}


def airy_radius(bench: dict, laws: dict) -> float | None:
    """The Airy radius 0.61 λ / (n′ sin U′) of the axial point's image at the longest wavelength
    (``imaging.airy_radius``: the image-space cone of the rays that pass), or None without a real image (no focus to
    diffract)."""
    if laws["virtual"] or not math.isfinite(laws["z_par"]):
        return None
    return float(I.airy_radius(bench["system"], float(bench["lams"][-1]), bench["z_pic"]))


def scene3d(z0: float, z1: float, half: float = 35.0) -> dict:
    """The header's 3-D scene for the shared environment (EX3 F-L2): the box along the bench, no objects (the view
    builds the lenses, the iris, the picture, the screen and the rays from the header's own data), no slice planes."""
    zc = 0.5 * (z0 + z1)
    return {"box": [[-half, -half, z0], [half, half, z1]], "units": T("mm"), "objects": [], "layers": [],
            "coord_names": ["x", "y", "z"],
            "planes": {"max": 0, "center": [0.0, 0.0, zc],
                       "defaults": {"1": [0, 1, 0], "2": [1, 0, 0], "3": [0, 0, 1]}}}


def lens_outline(ln: dict, n: int = 33) -> list[list[float]]:
    """A lens's section (z, y) for drawing: its two surfaces' sags up to the clear semi-diameter (``rays.sag``)."""
    s1 = R.Surface(ln["z_front"], ln["R1"], ln["semi"], R.AIR)
    s2 = R.Surface(ln["z_front"] + ln["t"], ln["R2"], ln["semi"], R.AIR)
    y = np.linspace(-ln["semi"], ln["semi"], n)
    front = [[float(s1.z + s1.sag(abs(v))), float(v)] for v in y]
    back = [[float(s2.z + s2.sag(abs(v))), float(v)] for v in y[::-1]]
    return front + back


def check_error_code(e: Exception):
    return code_of(e)
