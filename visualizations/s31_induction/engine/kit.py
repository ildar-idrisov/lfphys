# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S31's kit: LD Didactic's coils, the NdFeB magnets of named sellers, the tubes, Lenz's rings on their bar, the
instruments (AB4 design ``lfphys/sources/explore_AB4_2026-12-19_design.md`` §4.2, step W31; the engine and its sources:
``lfphys.core.em.induction``, ``lfphys/sources/induction_2026-12-23.md``).

Orchestration only (``RULES.md`` §1): every field, flux linkage, EMF, force and eddy drag is the engine's
(``core.em.induction``); this module names the parts and builds the engine's objects from them.

**Printed data** (read 2026-12-23; the downloaded texts are kept outside the repository, their sha256 prefixes here):

* LD's coils 562 13 / 562 14 / 562 15: 250 / 500 / 1000 turns, 0.6 / 2.5 / 9.5 Ω, L 2.2 / 9 / 36 mH (the engine's
  ``theories.models.iron_core.LD_COILS``, from LD's shop pages, EX4), their winding as ``iron_core.ld_winding`` builds
  it under ``LD_WINDING``'s stated assumptions (wound turns on a square former of half-side 22.91 mm, 70 mm long, the
  casing 80 mm along the axis);
* the magnets (``core.data_alloys.NDFEB_N42_CYLINDERS``, E-IND): ALB Materials' axially magnetised N42 cylinders
  Ø15 × 30 mm (39.761 g), Ø12 × 12 mm (10.179 g) and Ø10 × 20 mm (11.781 g); and, for the generator, ALB Materials'
  item ALB-D8X0DIA (albmaterials.com, sha256 716264e0ad7fc910…): «D8X0DIA Neodymium Cylinder Magnets is made of Grade
  N42 NdFeB, Nickel Plated. The dimension is 1/2" dia. x 1" thick, Diametric magnetized. Pull force is approximately
  22.33 lbs.», «Tolerance ±0.004"(±0.1mm)», «Weight 0.851 oz. (24.1 g)» — no seller of a diametric Ø15 × 30 mm magnet
  was found (K&J Magnetics' and first4magnets' pages refuse an automated client; ALB's 51 diametric cylinders include
  none of that size): the generator spins this sold 12.7 × 25.4 mm magnet (design §4.2's Ø15 × 30 replaced; its 24.1 g
  is the nominal volume × 7.5 g/cm³ to the printed digits);
* N42's remanence 1.29–1.32 T (supermagnete) and 1.30 T min, 1.33 T typical (Eclipse) (``NDFEB_N42``): the bench takes
  1.30 T (E-IND's and the design's), the band 1.29–1.33 T shown (every flux, EMF and current ∝ B_r, the eddy drag
  ∝ B_r²);
* the copper tubes: Wieland's EN 1057 plumbing tubes 15 × 1.0 (bore 13.0 mm) and 15 × 1.5 (bore 12.0 mm) of Cu-DHP,
  43–49.3 MS/m, 46 MS/m typical (``CU_DHP``); the aluminium tube: Lemvigh-Müller, LM no. ARR51510 (lemu.dk): «Aluminium
  tubes round alloy 6060/6063 15x1 mm», extruded, 6000 mm long, 1 mm thick, 13 mm inside and 15 mm outside — read in a
  web search's listing of the page (2026-12-24); the page itself answers an automated client with a bot check, so no
  copy of it was kept and nothing else of it is used ([error in earlier] this text gave the hash of the bot check's page
  as the product's); its conductivity the band of EN AW-6060, 31–38 MS/m, 31.25 typical (``AL_6060``; 6063 not read:
  its alloy as sold is one of the two);
  the plastic tube: RS PRO's «Clear Acrylic Round Acrylic Tube, 1 m x 22 mm OD x 16 mm ID» (RS 408-4024, the
  listing's title; the page refuses an automated client), an insulator;
* Lenz's rings: Labbox (labbox.ru), «Прибор для демонстрации правила Ленца», Russian school equipment list (order
  838) item 2.14.84 (sha256 5988d344299cd65f…): «двух одинаковых алюминиевых колец, закрепленных на концах
  алюминиевого коромысла», «Длина коромысла 160 мм.», «Диаметр каждого кольца не менее 55 мм, ширина не менее 17 мм и
  толщина не менее 1 мм.» — taken at those minimums (55 mm outside, 17 mm wide, 1 mm wall). The page's own photograph
  (its image 1330.970, sha256 91a40f4b1600764e…) shows the build: one aluminium strip as wide as the rings, balanced at
  its middle on a needle, its two ends curled into the rings under it, one end closed on the strip, the other ending
  short of it (the cut ring's slit, at its outer upper side). The whole is 2.99 ring diameters long in the picture; 160/55
  = 2.91. A second seller's device (skale.ru, sha256 13228dd8910e3113…): «Расстояние между центрами колец - 15 см.»,
  «Диаметр колец - 5 см», the arm 75 mm; the cut ring's gap 7 mm as a third prints it for its own device (schools.ru,
  sha256 16c8b201eef38545…: «Ширина технологического разреза: 7 мм»; the drawing only).

**Assumptions** (no maker prints them; each with its band, in the drawer and the README):

* the rings' aluminium: its alloy is not named; the band of EN AW-6060 (31–38 MS/m), its middle 34.5 MS/m taken;
* the rings' bar as the photograph shows it: a strip of the rings' own width and thickness (17 × 1 mm), and the printed
  160 mm read as the **overall** length (the photograph's proportions, not a dimensioned drawing), so that each ring's
  centre is (160 − 55)/2 = 52.5 mm from the needle; the moment of inertia: the straight strip between the rings' centres
  and two whole rings, 535 g·cm². The arm's band 52.5–75 mm holds both devices read (535–1067 g·cm² for the same
  strip). [error in earlier] The first version set the rings beyond the ends of an assumed 10 × 2 mm bar of 160 mm: an
  arm of 107.5 mm (2045 g·cm²) no device read has. The needle without friction (none is printed); its brass cap, the
  closed ring's riveted overlap and the slit's missing 7 mm of 170 mm of rim left out of the inertia;
* the hand: a constant speed along the axis, its starts and stops sudden (the force it needs computed); the motor: a
  constant rate from the start;
* the coil for the drops held on a stand with its axis vertical, a pad 25 cm below its centre;
* the tubes 1 m long, upright, the magnet released at rest with its centre 20 mm above the top end, coaxial (its
  rattle and its friction against the bore not modelled); the air's drag on the magnet neglected (in the plastic tube,
  where it falls fastest, an *estimate* of 2 % of its weight at the bottom, the air pushed through the gap);
* the bench in Moscow at sea level (g the WGS 84 normal gravity there), at 20 °C.
"""

from __future__ import annotations

import math
from functools import lru_cache

from lfphys.core import data_alloys as DA
from lfphys.core.em import induction as ind
from lfphys.core.mechanics.earth_frame import normal_gravity
from lfphys.theories.models.iron_core import LD_COILS, LD_WINDING, ld_winding

MU0 = ind.MU0
LAT = 55.75                      # Moscow, sea level (as S12)
G = float(normal_gravity(LAT))   # m/s²
BR = DA.NDFEB_N42["Br_estimate"]          # 1.30 T
BR_BAND = (DA.NDFEB_N42["Br_band"][0], DA.NDFEB_N42["Br_eclipse"][1])   # 1.29–1.33 T
NDFEB_RHO = DA.NDFEB_N42["density"]

COIL_IDS = ("562_13", "562_14", "562_15")
#: the casing's half-length along the axis (LD's «approx. 8 cm», ``LD_WINDING``) and the winding's half-length
CASING_HALF = LD_WINDING["casing_along_leg"] / 2
WINDING_HALF = LD_WINDING["length"] / 2


def coil_data(cid: str) -> dict:
    c = LD_COILS[cid]
    w = ld_winding(cid)
    return {"id": cid, "turns": c["turns"], "R": c["R"], "L": c["L_air"], "I_max": c["I_max"], "p": w["p"],
            "t": w["t"], "length": LD_WINDING["length"]}


def winding(cid: str) -> ind.Winding:
    """LD's coil as the engine's winding: wound turns (``LD_WINDING``), centred at z = 0, its axis +z."""
    d = coil_data(cid)
    return ind.Winding("wound", d["p"], d["t"], d["length"], d["turns"])


#: the magnets: seller, item, diameter, length (m), printed mass (kg), magnetisation
MAGNETS = {
    "d15x30": {"item": "ALB-D15x30mm", "d": 0.015, "l": 0.030, "mass": 39.761e-3, "diametric": False},
    "d12x12": {"item": "ALB-D12x12mm", "d": 0.012, "l": 0.012, "mass": 10.179e-3, "diametric": False},
    "d10x20": {"item": "C-D10H20-N42", "d": 0.010, "l": 0.020, "mass": 11.781e-3, "diametric": False},
    "d8x0dia": {"item": "ALB-D8X0DIA", "d": 0.0127, "l": 0.0254, "mass": 24.1e-3, "diametric": True},
}
MAG_TOL = 1e-4                  # ±0.1 mm


def magnet(mid: str, Br: float = BR):
    m = MAGNETS[mid]
    if m["diametric"]:
        return ind.DiametricCylinder(m["d"] / 2, m["l"], Br)
    return ind.Cylinder(m["d"] / 2, m["l"], Br)


def moment(mid: str, Br: float = BR) -> float:
    """The magnet's moment M·V (A m²), µ₀M = B_r."""
    m = MAGNETS[mid]
    return Br / MU0 * math.pi * (m["d"] / 2) ** 2 * m["l"]


#: the tubes: material, bore and outer radius (m), conductivity band and the value taken (S/m), their source
TUBE_LENGTH = 1.0
TUBES = {
    "cu10": {"material": "copper", "r_in": 0.0065, "r_out": 0.0075, "sigma": DA.CU_DHP["sigma_typical"],
             "band": DA.CU_DHP["sigma_band"], "name": "15 × 1.0"},
    "cu15": {"material": "copper", "r_in": 0.0060, "r_out": 0.0075, "sigma": DA.CU_DHP["sigma_typical"],
             "band": DA.CU_DHP["sigma_band"], "name": "15 × 1.5"},
    "al10": {"material": "aluminium", "r_in": 0.0065, "r_out": 0.0075, "sigma": DA.AL_6060["sigma_typical"],
             "band": DA.AL_6060["sigma_band"], "name": "15 × 1.0"},
    "pmma": {"material": "plastic", "r_in": 0.008, "r_out": 0.011, "sigma": 0.0, "band": (0.0, 0.0),
             "name": "22 × 16"},
}
TUBE_IDS = tuple(TUBES)
#: the magnet's centre at the release, above the tube's top end (m)
RELEASE_ABOVE = 0.020


def fits(mid: str, tid: str) -> bool:
    """Does the magnet (its diameter at the seller's +0.1 mm) pass the bore? Strictly smaller."""
    return MAGNETS[mid]["d"] + MAG_TOL < 2 * TUBES[tid]["r_in"]


# ------------------------------------------------------------------------------------------------------------------
# Lenz's rings (Labbox 2.14.84 at its printed minimums, built as the seller's photograph shows: one strip whose ends are
# curled into the rings under it; the printed 160 mm read as the overall length)
RING = {"d_out": 0.055, "width": 0.017, "wall": 0.001, "gap": 0.007}
RING_A = (RING["d_out"] - RING["wall"]) / 2          # mean radius 27.0 mm
AL_RHO = DA.AL_6060["density"]
RING_SIGMA = 0.5 * (DA.AL_6060["sigma_band"][0] + DA.AL_6060["sigma_band"][1])   # 34.5 MS/m, the band's middle
RING_SIGMA_BAND = DA.AL_6060["sigma_band"]
BAR = {"overall": 0.160, "width": RING["width"], "thick": RING["wall"]}
ARM = (BAR["overall"] - RING["d_out"]) / 2           # 52.5 mm: the rings inside the strip's overall length
ARM_BAND = (ARM, 0.075)                              # to skale.ru's 15 cm between the rings' centres


def ring_winding(n_t: int = 3, n_z: int = 8, n_path: int = 12) -> ind.Winding:
    """The ring as one turn spread over its section (1 mm radially, 17 mm along its axis)."""
    return ind.Winding("circle", RING_A - RING["wall"] / 2, RING["wall"], RING["width"], 1, n_t=n_t, n_z=n_z,
                       n_path=n_path)


def ring_R(sigma: float = RING_SIGMA) -> float:
    return ind.ring_resistance(RING_A, RING["width"] * RING["wall"], sigma)


def ring_L() -> float:
    return ind.ring_inductance(RING_A, ind.gmd_rectangle(RING["width"], RING["wall"]))


def ring_mass() -> float:
    return AL_RHO * 2 * math.pi * RING_A * RING["width"] * RING["wall"]


def bar_inertia(arm: float = ARM) -> float:
    """The bar with its two rings about the needle (kg m²): the straight strip between the rings' centres, m(L² +
    w²)/12 with L = 2ℓ, each ring a thin shell turned about a line through its centre in its plane, m(a²/2 + w²/12),
    plus m ℓ²."""
    L = 2 * arm
    mb = AL_RHO * L * BAR["width"] * BAR["thick"]
    Ib = mb * (L ** 2 + BAR["width"] ** 2) / 12
    mr = ring_mass()
    Ir = mr * (RING_A ** 2 / 2 + RING["width"] ** 2 / 12) + mr * arm ** 2
    return Ib + 2 * Ir


def skin_depth(omega: float, sigma: float) -> float:
    """δ = √(2/(ωµ₀σ)) (m)."""
    return math.sqrt(2.0 / (omega * MU0 * sigma))


# ------------------------------------------------------------------------------------------------------------------
# the generator: ALB-D8X0DIA spinning about its own axis before the coil
GEN_GAP = 0.010                                      # from the winding's face to the magnet's surface (design §4.2)
GEN_CENTRE = WINDING_HALF + GEN_GAP + MAGNETS["d8x0dia"]["d"] / 2    # 51.35 mm from the coil's centre
GEN_COILS = ("562_13", "562_15")
GEN_RATES = (5.0, 10.0, 20.0)
GEN_LOADS = ("open", "r10", "short")
R_LOAD = 10.0


@lru_cache(maxsize=None)
def gen_table(cid: str):
    """Ψ(θ) of the coil for the diametric magnet spinning about its own axis (the line y through its centre, along a
    side of the square turns): ``rotation_table`` of a ``DiametricCylinder`` (Ψ(θ) = Ψ(0) cos θ exactly)."""
    return ind.rotation_table(magnet("d8x0dia"), winding(cid), GEN_CENTRE, n=16, about=(0.0, 1.0, 0.0))
