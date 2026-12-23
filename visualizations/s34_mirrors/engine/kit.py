# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The kit of S34's mirror benches (design ``lfphys/sources/explore_AB4_2026-12-19_design.md`` §3.2): the lamp, the
backlit picture, the mirrors and their coatings, the glass plate and the colours. No physics of its own: the
reflectances come from the engine (``core.optics.rays.Coating``, the metals' and glasses' data in ``core.data``).

* **The lamp** is S36's: a black body at 2856 K (CIE illuminant A's temperature, ``core.optics.radiation``).
* **The picture** is S36's backlit transparency (its definitions copied here, so that this world's code is its own:
  ``s36_lenses/engine/bench.py`` keeps the originals): 40 × 40 mm on 128² pixels, a white «F» 24 mm high, a red, a
  green and a blue square, gratings of 1, 2 and 4 mm; each pixel a sum of three smooth filter curves times the lamp's
  spectrum, its white set to 1000 cd/m² (a setting of the bench), Lambertian.
* **The mirrors** (all 50.8 mm across, a catalogue size; their edges ground and blackened):
  - ``al``: a front-surface aluminium mirror (Rakić's aluminium) under a protective SiO₂ film (Gao's evaporated
    film). **The film's thickness is not printed by makers** (STATUS V59 (f)): taken as a half wave at 550 nm
    (``AL_FILM_NM``: a half-wave film leaves the reflectance at 550 nm as the bare metal's; review AB4-S34 F-12: no
    maker's statement that this is the usual thickness was found, so it is not called usual), an assumption whose
    band — from the bare metal (0 nm) through the quarter wave (the least reflectance at 550 nm) to the half wave —
    every world shows (``film_band``);
  - ``silvered``: a back-silvered mirror: soda-lime float glass (Rubin's formula and clear glass's κ; STATUS V59 (w):
    not N-BK7) of 2, 4 or 6 mm with silver (Johnson and Christy) on its back;
  - ``gold``: a bare gold mirror (Johnson and Christy's gold; gold needs no protective film);
  - the curved mirrors: a concave and a convex sphere of R = 200 mm at the vertex and a concave paraboloid of the
    same vertex radius (K = −1), each aluminised as ``al``;
  - ``glass``: an uncoated soda-lime plate of 2, 4 or 6 mm (FRP's «стеклянная пластина» as a semi-mirror).
* **Colours**: CIE 1931 (``tools.colour``) to linear sRGB in lux, negative components set to 0 (outside sRGB).
"""

from __future__ import annotations

import math

import numpy as np

from lfphys.core.optics import imaging as I
from lfphys.core.optics import rays as R
from lfphys.core.optics.radiation import planck_lambda
from lfphys.i18n import T
from lfphys.tools import colour

LAMS = np.arange(440.0, 681.0, 30.0)  # the nine wavelengths of every computation in white light (nm)
LAM_MID = 560.0  # the middle of the nine: single-wavelength checks
LAMP_T = 2856.0  # K
KM = 683.0  # lm/W at 555 nm (the candela's definition)
L_WHITE = 1000.0  # cd/m²: the picture's white (the lightbox's setting, S36's)
PICTURE_SIZE = 40.0  # mm
PICTURE_PX = 128
FILTERS = ((615.0, 40.0), (535.0, 35.0), (455.0, 30.0))  # the picture's red, green, blue: centre and sigma (nm)
F_MARKS = ((-8.0, 12.0), (-8.0, -12.0))  # the ends of the F's stem (mm on the picture)
F_HEIGHT = 24.0  # mm: the F's stem from mark to mark

SEMI = 25.4  # mm: every mirror's and plate's clear radius (50.8 mm across)
R_CURVED = 200.0  # mm: the curved mirrors' vertex radius
GLASS_ID = "soda_lime_rubin"
THICKNESSES = (2.0, 4.0, 6.0)  # mm: the back-silvered mirrors and the glass plates

MIRRORS = {  # the mirror kinds: their names (the controls' labels)
    "al": T("front-surface aluminium"),
    "silvered": T("back-silvered glass"),
    "gold": T("gold"),
    "concave": T("concave sphere"),
    "parabolic": T("concave paraboloid"),
    "convex": T("convex sphere"),
    "glass": T("glass plate"),
}
PLANE = ("al", "silvered", "gold", "glass")
CURVED = ("concave", "parabolic", "convex")


# --- the materials and the coatings -----------------------------------------------------------------------------------
GLASS = R.Material(GLASS_ID)
_AL = R.Material("al_rakic")
_SIO2 = R.Material("sio2_film_gao")
_AG = R.Material("ag_johnson_christy")
_AU = R.Material("au_johnson_christy")
AL_FILM_NM = round(550.0 / (2.0 * float(_SIO2.n(550.0))), 1)  # the half wave at 550 nm (an assumption: not printed)
AL_QUARTER_NM = round(550.0 / (4.0 * float(_SIO2.n(550.0))), 1)


def al_coating(film_nm: float = AL_FILM_NM) -> R.Coating:
    """Protected aluminium: Rakić's aluminium under Gao's SiO₂ film of ``film_nm`` (0: bare)."""
    layers = ((_SIO2, float(film_nm)),) if film_nm > 0 else ()
    return R.Coating(_AL, layers, name="Al+SiO2" if layers else "Al")


AL = al_coating()
SILVER = R.Coating(_AG, name="Ag")
GOLD = R.Coating(_AU, name="Au")


def coating_of(kind: str) -> R.Coating | None:
    """The coating of a mirror kind (the back-silvered mirror's silver is seen through its glass)."""
    return {"al": AL, "concave": AL, "parabolic": AL, "convex": AL, "silvered": SILVER, "gold": GOLD}.get(kind)


def reflectance(coat: R.Coating, lam: float, angle_deg: float = 0.0, n0: float = 1.0) -> tuple[float, float, float]:
    """(R_s, R_p, mean) of a coating at ``angle_deg`` from a medium of index ``n0`` (the engine's r_s, r_p)."""
    s2 = math.sin(math.radians(angle_deg)) ** 2
    rs, rp = coat.r(n0, np.array([s2]), float(lam))
    Rs, Rp = float(abs(rs[0]) ** 2), float(abs(rp[0]) ** 2)
    return Rs, Rp, 0.5 * (Rs + Rp)


def film_band(lams=(450.0, 550.0, 650.0)) -> dict:
    """The protected aluminium's normal reflectance at ``lams`` for the bare metal, the quarter wave at 550 nm (the
    least at 550 nm) and the half wave (the model's): the band of the unprinted film thickness."""
    out = {}
    for name, d in (("bare", 0.0), ("quarter", AL_QUARTER_NM), ("half", AL_FILM_NM)):
        c = al_coating(d)
        out[name] = {"film_nm": d, "R": [reflectance(c, lam)[2] for lam in lams]}
    out["lams"] = list(lams)
    return out


# --- the lamp, the picture, the colours (S36's definitions) -----------------------------------------------------------
def lamp_shape(lam) -> np.ndarray:
    """The lamp's spectral radiance shape: Planck's law at 2856 K (per m of wavelength, any scale)."""
    return planck_lambda(np.asarray(lam, float) * 1e-9, LAMP_T)


def filters(lam) -> np.ndarray:
    """The picture's three filters' transmittances at lam (nm): (…, 3), red, green, blue (S36's smooth curves)."""
    lam = np.asarray(lam, float)
    return np.stack([np.exp(-0.5 * ((lam - c) / s) ** 2) for c, s in FILTERS], axis=-1)


def _white_scale() -> float:
    lam = colour.LAMBDA_NM
    s = lamp_shape(lam) * filters(lam).sum(-1)
    return L_WHITE / (KM * float(np.sum(s * colour.cmf(lam, "y"))))


WHITE_K = _white_scale()


def chart(npx: int = PICTURE_PX) -> np.ndarray:
    """The transparency's three filter weights per pixel (npx, npx, 3; row 0 at the top, +y up): S36's chart."""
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


def picture_radiance(lams=LAMS) -> np.ndarray:
    """(n_lam, 128, 128): the picture's spectral radiance (W m⁻² sr⁻¹ nm⁻¹)."""
    lams = np.asarray(lams, float)
    B = filters(lams) * (WHITE_K * lamp_shape(lams))[:, None]
    return np.einsum("yxk,lk->lyx", chart(), B)


def white_radiance(lams=LAMS) -> np.ndarray:
    """The picture's white (W m⁻² sr⁻¹ nm⁻¹) at ``lams``."""
    lams = np.asarray(lams, float)
    return WHITE_K * lamp_shape(lams) * filters(lams).sum(-1)


def picture(z: float, lams=LAMS) -> I.LambertianPicture:
    """The picture as the engine's Lambertian plane at z (emitting into +z), centred on the bench's axis."""
    lams = np.asarray(lams, float)
    return I.LambertianPicture(picture_radiance(lams), lams, PICTURE_SIZE, float(z))


def luminous_weights(lams=LAMS) -> np.ndarray:
    """683 ȳ(λ) Δλ per sample (lm/W · nm): Σ E_λ · w = the illuminance (lux) of E_λ sampled at ``lams``."""
    return KM * colour.cmf(lams, "y") * I.band_weights(lams)


def to_rgb(E, lams=LAMS, axis: int = 0) -> np.ndarray:
    """Linear sRGB (…, 3) in lux of spectral irradiances E (W m⁻² nm⁻¹, the wavelengths along ``axis``)."""
    xyz = KM * I.to_xyz(E, lams, colour.cmfs(lams), axis=axis)
    return np.clip(xyz @ colour.XYZ_TO_SRGB.T, 0.0, None)


def lamp_weights(lams=LAMS) -> np.ndarray:
    """The ray box's light per wavelength sample (the lamp's spectrum times the band each sample stands for),
    normalised to sum 1: the white light of the slit's ray."""
    w = lamp_shape(lams) * I.band_weights(lams)
    return w / w.sum()


def rgb_of_spectrum(power, lams=LAMS) -> list[float]:
    """The colour (linear sRGB, the largest channel 1) of a ray whose power per wavelength sample is ``power``."""
    p = np.asarray(power, float)
    xyz = I.to_xyz(p[None, :] / I.band_weights(lams)[None, :], lams, colour.cmfs(lams), axis=1)[0]
    rgb = np.clip(xyz @ colour.XYZ_TO_SRGB.T, 0.0, None)
    m = float(rgb.max())
    return [float(v / m) for v in rgb] if m > 0 else [0.0, 0.0, 0.0]


def rgb_relative(power, lams=LAMS) -> list[float]:
    """The colour (linear sRGB, the largest channel 1) of a ray whose power per wavelength sample is ``power`` times
    the lamp's (``lamp_weights``), against the lamp's own colour (each channel over the lamp's: the eye adapts to the
    lamp's white, a display choice): an aluminium mirror's ray is nearly white, a gold mirror's yellow."""
    w = lamp_weights(lams)
    a = np.asarray(rgb_of_spectrum(np.asarray(power, float) * w, lams))
    b = np.asarray(rgb_of_spectrum(w, lams))
    with np.errstate(divide="ignore", invalid="ignore"):
        c = np.where(b > 0, a / b, 0.0)
    m = float(c.max())
    return [float(v / m) for v in c] if m > 0 else [0.0, 0.0, 0.0]


def luminous_share(power, ref, lams=LAMS) -> float:
    """The luminous (eye-weighted) ratio of two spectra sampled at ``lams`` (each a power per sample)."""
    y = colour.cmf(lams, "y")
    den = float(np.sum(np.asarray(ref, float) * y))
    return float(np.sum(np.asarray(power, float) * y)) / den if den > 0 else 0.0
