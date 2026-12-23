# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The rainbow of S37 (design ``lfphys/sources/explore_AB4_2026-12-19_design.md`` §3.3): a water drop in sunlight and a
round flask of water in a lamp's light, traced by the engine's non-sequential tracer (``core.optics.rays.trace_scene``:
the drop a whole water sphere, the flask a water sphere inside a glass shell; Snell's law and Fresnel's split at every
surface, so every order of reflections inside is followed down to a power floor). No physics of its own.

* **The drop**: a sphere of water of radius ``DROP_R`` (its size does not enter ray optics: every angle is the same
  for any drop much larger than the wavelength), water at 20 °C by IAPWS R9-97 with SR6-08's density
  (``core.data.water_index``; the release's wavelength is the vacuum's, the bench's is taken for it: 0.16 nm at 550
  nm, stated), relative to air taken as n = 1 (air's own 1 + 2.8·10⁻⁴ would move every bow outward by a few hundredths of a
  degree, +0.054° at 550 nm: the world's check ``air`` measures it). Water's absorption is not in the engine's data and is not counted.
* **The flask**: a round-bottom flask's bulb, a water sphere of radius ``FLASK_RI`` inside a glass wall of
  ``FLASK_WALL`` (a stated size: no maker's wall thickness was read; the bow's place depends on it, the world's
  check ``wall`` gives its sensitivity). The wall's glass is a borosilicate 3.3 of n_d 1.4714–1.4735
  (``lfphys/sources/optics_data_2026-12-21.md``: SCHOTT's BOROFLOAT 33, n_d 1.47140, and DURAN, n_d «1.473» printed to
  three decimals): BOROFLOAT 33's printed indices (``schott_borofloat33``) at the band's lower end, the same curve
  raised by 0.0021 at its upper end (DURAN's dispersion is not printed: an assumption).
* **The light**: a parallel beam along +z (the Sun, or a lamp far enough). Rays at ``N_B`` impact parameters b in the
  meridional plane (every ray of a sphere lies in a plane through its centre: the plane's trace is exact for the whole
  sphere), each weighted by its ring's area 2π b db. Each ray leaving the sphere is counted at its angle α from the
  antisolar point (180° minus the scattering angle) in bins of ``DALPHA`` with the power it carries, by the number of
  reflections on its way (``k``: 1 the primary bow's family, 2 the secondary's; light reflected once from outside is
  counted apart as ``outside``); the sky's radiance per bin is that power over the bin's solid angle 2π sin α Δα.
* **The Sun's disc** (sunlight only): the result convolved with a uniform disc of the Sun's angular radius (the IAU's
  nominal radius over the astronomical unit, 0.2664°; the limb's darkening not counted). The lamp and the sodium lamp
  are taken as points (their size not counted); the sodium lamp's doublet D2 : D1 as the prism bench's
  (``prism_bench.line_power``: 2 : 1).
"""

from __future__ import annotations

import functools
import math

import numpy as np
from scipy import constants as SC

from lfphys.core import constants as K
from lfphys.core import data as D
from lfphys.core import data_optics as DO
from lfphys.core.optics import rays as R
from lfphys.core.optics.radiation import planck_lambda
from lfphys.tools import colour

from . import prism_bench as PB

DROP_R = 1.0                # mm
FLASK_RI, FLASK_WALL = 40.0, 1.5  # mm: the water's radius and the wall's thickness
N_B = 6000                  # impact parameters per wavelength
DALPHA = 0.05               # degrees: the sky's bins
ALPHA_MAX = 70.0            # degrees from the antisolar point
LAMS = np.arange(400.0, 701.0, 10.0)
WATER_C = 20.0              # °C
SUN_T = D.SUN_TEFF_NOMINAL_K
LAMP_T = 2856.0
SUN_RADIUS_DEG = math.degrees(math.asin(K.R_SUN / SC.au))
FLOOR = 1e-5
KM = 683.0
BODIES = ("drop", "flask_bf33", "flask_hi")
LIGHTS = ("sun", "lamp", "na")
ND_BAND = (1.47140, 1.4735)   # the wall's n_d: BOROFLOAT 33's printed value; DURAN's «1.473» to its last digit's half


class Water(R.Medium):
    """Water at ``t_C`` by IAPWS R9-97 (real part; the engine's ``core.data.water_index``), relative to air of n = 1."""

    name = "water"

    def __init__(self, t_C: float = WATER_C, rel: float = 1.0):
        self.t_C, self.rel = float(t_C), float(rel)

    def n(self, lam_nm):
        return float(D.water_index(lam_nm, self.t_C)) / self.rel

    def dn(self, lam_nm):
        h = 0.01
        return (self.n(lam_nm + h) - self.n(lam_nm - h)) / (2 * h)

    def kappa(self, lam_nm):
        return 0.0

    def __eq__(self, other):
        return isinstance(other, Water) and (self.t_C, self.rel) == (other.t_C, other.rel)

    def __hash__(self):
        return hash(("water", self.t_C, self.rel))


class Wall(R.Medium):
    """The flask's borosilicate: BOROFLOAT 33's indices raised by ``shift`` (0 at the band's lower end)."""

    name = "borosilicate"

    def __init__(self, shift: float = 0.0):
        self.base = R.Material("schott_borofloat33")
        self.shift = float(shift)

    def n(self, lam_nm):
        return float(self.base.n(lam_nm)) + self.shift

    def dn(self, lam_nm):
        return float(self.base.dn(lam_nm))

    def kappa(self, lam_nm):
        return float(self.base.kappa(lam_nm))

    def __eq__(self, other):
        return isinstance(other, Wall) and self.shift == other.shift

    def __hash__(self):
        return hash(("wall", self.shift))


def scene_of(body: str, wall: float = FLASK_WALL, air_rel: float = 1.0) -> tuple[R.Scene, float]:
    """The body's scene and its outer radius."""
    water = Water(rel=air_rel)
    if body == "drop":
        return R.Scene([R.sphere((0, 0, 0), DROP_R, inside=water, outside=R.AIR, name="drop")]), DROP_R
    shift = 0.0 if body == "flask_bf33" else ND_BAND[1] - ND_BAND[0]
    g = Wall(shift)
    s = [R.sphere((0, 0, 0), FLASK_RI, inside=water, outside=g, name="water-glass"),
         R.sphere((0, 0, 0), FLASK_RI + wall, inside=g, outside=R.AIR, name="glass-air")]
    return R.Scene(s), FLASK_RI + wall


@functools.lru_cache(maxsize=None)
def _impacts(n: int = N_B) -> np.ndarray:
    return (np.arange(n) + 0.5) / n  # b / R_outer, midpoints


def trace_lambda(body: str, lam: float, n_b: int = N_B, wall: float = FLASK_WALL, air_rel: float = 1.0) -> dict:
    """The light of one wavelength leaving the body: per escaping segment its angle α from the antisolar point
    (degrees), its power (in units of the beam's irradiance × mm²: the ring's area 2π b db times the trace's power),
    its reflections ``k``, whether its single reflection was from outside (``outside``), and for one reflection the
    surface it was made at (``at``: the scene's index; the drop 0, the flask 0 water–glass, 1 glass–air) and whether
    it was made in the water (``in_water``: the light reflected back into the water)."""
    scene, Ro = scene_of(body, wall, air_rel)
    bb = _impacts(n_b) * Ro
    P = np.stack([np.zeros(n_b), bb, np.full(n_b, -2.0 * Ro)], axis=1)
    Dd = np.tile([0.0, 0.0, 1.0], (n_b, 1))
    tr = R.trace_scene(scene, lam, P, Dd, split=True, floor=FLOOR, max_events=60)
    esc = np.flatnonzero(tr.escaping & (tr.medium == 0))
    dz = np.clip(tr.D[esc, 2], -1.0, 1.0)
    alpha = 180.0 - np.degrees(np.arccos(dz))   # 180 − scattering angle
    ring = 2.0 * math.pi * bb * (Ro / n_b)
    pw = tr.power0[esc] * ring[tr.origin[esc]]
    k = tr.n_fresnel[esc].astype(int)
    # the reflections on each escaping ray's way: where (surface) and from which side (the reflected segment's medium)
    born_reflect = R.BORN.index("reflect")
    born_tir = R.BORN.index("tir")
    outside = np.zeros(len(esc), bool)
    at = np.full(len(esc), -1)
    side = np.full(len(esc), -1)
    cur = esc.copy()
    while True:
        live = cur >= 0
        if not live.any():
            break
        b_ = np.where(live, tr.born[np.maximum(cur, 0)], -1)
        refl = live & ((b_ == born_reflect) | (b_ == born_tir))
        if refl.any():
            par = tr.parent[cur[refl]]
            at[refl] = tr.surface[par]
            side[refl] = tr.medium[cur[refl]]
            outside[refl] = tr.medium[cur[refl]] == 0
        cur = np.where(live, tr.parent[np.maximum(cur, 0)], -1)
    water_id = next(i for i, m in enumerate(scene.media) if isinstance(m, Water))
    return {"lam": lam, "alpha": alpha, "w": pw, "k": k, "outside": outside & (k == 1), "at": at,
            "in_water": side == water_id,
            "balance": float(tr.ledger["balance"]), "launched": float(tr.ledger["launched"]),
            "escaped": float(tr.ledger["escaped"]), "R": Ro}


def source(light: str, lam) -> np.ndarray:
    """The beam's spectral irradiance, relative (a black body's shape: the Sun's 5772 K, the lamp's 2856 K)."""
    lam = np.asarray(lam, float)
    T = SUN_T if light == "sun" else LAMP_T
    return planck_lambda(lam * 1e-9, T) / planck_lambda(550e-9, T)


def sky(body: str, light: str, lams=LAMS, n_b: int = N_B) -> dict:
    """The sky's colour by angle α from the antisolar point, per family of rays (``k1``: one reflection inside,
    ``k2``: two, ``other``: none, three or more, and the light reflected once from outside), as CIE XYZ (relative
    radiance), with the bow's edge per wavelength and per surface (the largest α of the one-reflection rays inside:
    Descartes' angle for the drop), and the bins' centres."""
    nb = int(round(ALPHA_MAX / DALPHA))
    edges = np.linspace(0.0, ALPHA_MAX, nb + 1)
    cen = 0.5 * (edges[:-1] + edges[1:])
    solid = 2 * math.pi * (np.cos(np.radians(edges[:-1])) - np.cos(np.radians(edges[1:])))  # sr per bin (about the axis)
    out = {k: np.zeros((nb, 3)) for k in ("k1", "k2", "other")}
    if light == "na":
        lines = DO.lamp_lines("Na", 580.0, 600.0)
        lam_list = [x["lambda_nm"] for x in lines]
        weights = [PB.line_power("na", x) for x in lines]
        dl = [1.0 for _ in lines]
    else:
        lam_list = [float(x) for x in lams]
        weights = list(source(light, lams))
        dl = [float(lams[1] - lams[0])] * len(lam_list)
    edges_of = []
    for lam, wt, d in zip(lam_list, weights, dl):
        r = trace_lambda(body, lam, n_b)
        cm = colour.cmfs(np.array([lam]))[0] * KM
        fam = {"k1": (r["k"] == 1) & ~r["outside"], "k2": r["k"] == 2}
        fam["other"] = ~(fam["k1"] | fam["k2"])
        for key, sel in fam.items():
            h, _ = np.histogram(r["alpha"][sel], bins=edges, weights=r["w"][sel])
            out[key] += (h / solid)[:, None] * (wt * d) * cm[None, :]
        e = {"lam": lam}
        k1 = fam["k1"]
        tot = float(r["w"].sum())
        # the bows of one reflection: reflected back into the water at its surface (the drop's; the flask's at the
        # water–glass surface, «wg»), or back into the glass at the glass–air surface («ga»)
        for key, m in (("water", k1 & r["in_water"]), ("ga", k1 & (r["at"] == 1) & ~r["in_water"])):
            if m.any():
                e[f"edge_{key}"] = float(r["alpha"][m].max())
                e[f"share_{key}"] = float(r["w"][m].sum() / tot)
        k2 = fam["k2"]
        if k2.any():
            e["k2_min"] = float(r["alpha"][k2 & (r["alpha"] > 30)].min()) if (k2 & (r["alpha"] > 30)).any() else None
        e["balance"] = r["balance"] / r["launched"]
        edges_of.append(e)
    if light == "sun":
        for key in out:
            out[key] = sun_disc(out[key], cen)
    return {"alpha": cen, "dalpha": DALPHA, **out, "edges": edges_of, "R": r["R"]}


def sun_disc(img: np.ndarray, cen: np.ndarray) -> np.ndarray:
    """The sky's radiance seen with the Sun's disc: the convolution in α with the disc's profile (a uniform disc of
    angular radius ``SUN_RADIUS_DEG``: its chord's length at each offset; the limb's darkening not counted)."""
    a = SUN_RADIUS_DEG
    m = int(math.ceil(a / DALPHA))
    off = np.arange(-m, m + 1) * DALPHA
    # the disc's share in each bin of offset: the area of the strip |x - o| < DALPHA/2 of a unit disc of radius a
    def seg(x):
        x = np.clip(x / a, -1.0, 1.0)
        return (np.arcsin(x) + x * np.sqrt(1 - x * x))
    k = seg(off + DALPHA / 2) - seg(off - DALPHA / 2)
    k /= k.sum()
    outp = np.zeros_like(img)
    for ch in range(img.shape[1]):
        outp[:, ch] = np.convolve(img[:, ch], k, mode="same")
    return outp


def descartes_alpha(m: float, p: int) -> float:
    """Descartes' bow (the closed form, ``theories.approx.rainbow``): its angle from the antisolar point, degrees."""
    from lfphys.theories.approx import rainbow  # noqa: PLC0415
    d = rainbow.descartes(m, p)
    return 180.0 - math.degrees(d["theta"]) if "theta" in d else None


def sky_edges(body: str, lam: float, wall: float = FLASK_WALL, air_rel: float = 1.0, n_b: int = N_B) -> dict:
    """The bows' angles at one wavelength (degrees from the antisolar point): ``edge_water`` the largest angle of the
    light reflected once back into the water (Descartes' primary bow for the drop), ``edge_ga`` (the flask) of the
    light reflected once at the glass–air surface back into the glass, ``sec`` the smallest angle above 30° of the
    light reflected twice (the drop's secondary bow), and their shares of the light leaving."""
    r = trace_lambda(body, lam, n_b, wall, air_rel)
    k1 = (r["k"] == 1) & ~r["outside"]
    tot = float(r["w"].sum())
    out = {"lam": lam}
    for key, m in (("water", k1 & r["in_water"]), ("ga", k1 & (r["at"] == 1) & ~r["in_water"])):
        if m.any():
            out[f"edge_{key}"] = float(r["alpha"][m].max())
            out[f"share_{key}"] = float(r["w"][m].sum() / tot)
    k2 = (r["k"] == 2) & (r["alpha"] > 30.0)
    out["sec"] = float(r["alpha"][k2].min()) if k2.any() else None
    return out
