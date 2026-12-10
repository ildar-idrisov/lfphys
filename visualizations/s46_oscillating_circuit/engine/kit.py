# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The parts of S46's bench (EX4 design §3; step W46): LD Didactic's demountable transformer kit — the U-core 562 11
with its yoke and the coils 562 18, 562 13, 562 14, 562 15 with their printed turns, DC resistance and air inductance
(``lfphys.theories.models.iron_core``) — the WIMA MKS 4 film capacitors and the Vishay PR02 resistors
(``lfphys.theories.models.circuit_parts``), the copper leads, and the 3-D field's numbers tabulated offline
(``ms_tables``; never computed at run time).

**A coil** is one of three set-ups (``coil_parts``):

* **air** (``"none"``): the printed «Inductance without iron core» in series with the printed «DC resistance»
  (both «approx.»: taken as exact, stated);
* **on the closed core** (``"closed"``, the U-core with its yoke): ``iron_core.IronTransformer`` with one winding —
  the core's hysteresis (the energy-based model fitted to LD's published loop) and the laminations' eddy currents as a
  shorted winding along the mean path l_e (0.48 m by default; 0.41 and 0.56 m as the stated sensitivity, review R-E4b
  L1), plus the winding's leakage inductance from the 3-D field (``TABLE``, review R-E4b L2);
* **on the open core** (``"open"``, the yoke removed): the 3-D field's secant inductance (nearly linear: the iron
  stays far below its knee) with the laminations' classical eddy currents as a resistance R_p across it (``TABLE``),
  in series with the printed DC resistance; the open core's hysteresis is left out of the circuit and its loss is
  computed afterwards from the 3-D field's distribution of |H| (``open_core_hysteresis``).

The 3-D values enter as **secant** values for an amplitude (review R-E4b L7); a coupling shown is the circuit's own,
``magnetostatics.coupling`` with the 1-D magnetising inductance at the operating point (L4)."""

from __future__ import annotations

import math

import numpy as np

from lfphys.core import data as D
from lfphys.i18n import T
from lfphys.theories.approx import circuits as K
from lfphys.theories.models import circuit_parts as CP
from lfphys.theories.models import iron_core as IC

COILS = IC.LD_COILS
COIL_KEYS = ("562_18", "562_13", "562_14", "562_15")
PRIMARIES = ("562_18", "562_13", "562_14")
LEAD_LENGTH = 0.5          # m, each lead (as S26's bench: 4 mm laboratory leads)
LEAD_AREA = 0.5e-6         # m² of copper
LE_SENSITIVITY = (0.41, 0.48, 0.56)   # m: the core's mean path (review R-E4b L1; 0.56 m the shop page's height)
CAP_LOSSES = "typical"     # the MKS 4's losses: WIMA's general guides for the PET film (the sheet's maxima: a check)
CAP_RS = True              # the MKS 4's series resistance R_s (the sheet's impedance minima; review R-S4b P4)


def lead() -> float:
    """One lead's resistance (Ω): 0.5 m of 0.5 mm² standard annealed copper at 20 °C."""
    return D.copper_wire_resistance(LEAD_LENGTH, LEAD_AREA, 20.0)


def coil_label(key: str) -> str:
    return key.replace("_", " ")


def turns(key: str) -> int:
    return int(COILS[key]["turns"])


# --- the 3-D field's numbers (ms_tables; the first-order limits, their uncertainty and the far grid's floor beside) ---
#: ``ms_table_data.TABLE``: ``ms_tables.summarise`` of the offline run (each value: the three grids' values, the
#: first-order limit ``value``, its step from the finest grid = its uncertainty ``u``, the far grid's floor); the
#: circuit takes ``value``
from .ms_table_data import TABLE  # noqa: E402


def _ms(key: str, q: str) -> float:
    try:
        e = TABLE[key][q]
    except KeyError as exc:
        raise KeyError(f"the 3-D table has no {q} for {key}") from exc
    return float(e["value"])


def leakage(primary: str, secondary: str) -> tuple:
    """(L_σ1, L_σ2) of a pair with the yoke on (H), the 3-D field's secant values at N₁I₁ = 50 A."""
    k = f"on:{primary}:{secondary}"
    return _ms(k, "Ls1"), _ms(k, "Ls2")


#: the leakage inductances' numerical uncertainty, relative: the largest |step| of the first-order limit from the
#: finest grid over every pair (review R-S4b T1); way 8's loaded ratios are given at both ends
LEAK_U = max(abs(v[q]["u"] / v[q]["value"]) for k, v in TABLE.items() if k.startswith("on:") for q in ("Ls1", "Ls2"))
LEAK_BAND = (1.0 - LEAK_U, 1.0 + LEAK_U)


def own_leakage(coil: str) -> float:
    """A single coil's leakage inductance on the closed core: its value as the winding of a pair (the 3-D field gives
    the same within a few per mille for every partner, E-B §4.5): 562 18, 13, 14 as primaries of 562 13, 562 15 as the
    secondary of 562 13."""
    if coil == "562_15":
        return leakage("562_13", "562_15")[1]
    return leakage(coil, "562_13")[0]


def open_core(coil: str) -> dict:
    """The coil alone on the open U (yoke removed): its secant inductance L (H), the eddy form G (in the laminations'
    plane; the normal component's G_z beside it) and R_p = L²/G (Ω)."""
    k = f"single:{coil}"
    L = _ms(k, "L")
    G = _ms(k, "G_xy")
    return {"L": L, "G": G, "G_z": _ms(k, "G_z"), "R_p": L * L / G, "h_bins": TABLE[k].get("h_bins"),
            "h_volume": TABLE[k].get("h_volume"), "h_max": TABLE[k].get("h_max")}


def open_pair(primary: str, secondary: str) -> dict:
    """A pair on the open U: the secant matrix (L11, L22, M ≥ 0 with the windings' senses chosen so) and the eddy forms
    G_xy, G_z (2 × 2, H²/Ω units: P = i̇ᵀ G i̇)."""
    k = f"off:{primary}:{secondary}"
    e = TABLE[k]
    G = np.array(e["G_xy"]["value"], float) if e.get("G_xy") else None
    return {"L11": _ms(k, "L11"), "L22": _ms(k, "L22"), "M": abs(_ms(k, "M")), "G": G}


# --- the parts ----------------------------------------------------------------------------------------------------
def capacitor(name: str, C: float, a: str, b: str) -> tuple:
    """A WIMA MKS 4 of the marked capacitance C (F), the typical individual at its marked value (deviation 0), its
    series resistance R_s and dielectric network (Debye branches and the dielectric absorption) between a and b (its
    inner node name.m): (elements, the part). Its terminal current is ``capacitor_current``'s."""
    part = CP.MKS4Capacitor(C, "M", losses=CAP_LOSSES, deviation=0.0)
    return part.elements(name, a, b, rs=CAP_RS), part


def capacitor_current(i: dict, name: str, k: int) -> float:
    """The capacitor's terminal current (into its first node) at sample k of the run's currents ``i``: R_s's, or (no
    R_s) the sum over its network's branches."""
    if f"{name}.Rs" in i:
        return float(i[f"{name}.Rs"][k])
    return sum(float(i[n][k]) for n in i if n == f"{name}.C" or n.startswith(f"{name}.R"))


def resistor(name: str, R: float, a: str, b: str) -> tuple:
    """A Vishay PR02 of the marked value R (Ω, E24, ±5 %) at its marked value and TCR 0 (the band's middle), or a lead
    when R = 0: (elements, the part or None)."""
    if R <= 0:
        return [K.Resistor(name, a, b, lead())], None
    part = CP.PR02Resistor(R, 0.05, deviation=0.0, tcr=0.0)
    return [part.element(name, a, b)], part


def iron_core(le: float = 0.48) -> IC.IronCore:
    """LD's closed U-core with yoke: the fitted material, the 4 cm × 4 cm section, the mean path ``le``."""
    g = IC.CoreGeometry(f"ld_562_11_le{round(le * 100)}", Ae=IC.LD_U_CORE.Ae, le=float(le), basis=IC.LD_U_CORE.basis)
    return IC.IronCore(geometry=g)


def coil_parts(name: str, coil: str, a: str, b: str, core: str, le: float = 0.48) -> tuple:
    """One coil between a and b on ``core`` ("none", "closed", "open"): (elements, info). The closed core's element is
    ``name`` (an ``IronCoreElement``, its current ``i[name]``); the air coil is one inductor ``name``; the open core's
    coil is the inductor ``name`` (its current the coil's: the eddy resistance ``name.Rp`` across the inductance only,
    the winding's resistance ``name.R`` in series)."""
    c = COILS[coil]
    if core == "none":
        return [K.Inductor(name, a, b, c["L_air"], dcr=c["R"])], {"L": c["L_air"], "R": c["R"], "core": core}
    if core == "closed":
        dev = IC.IronTransformer((c["turns"],), (c["R"],), (own_leakage(coil),), iron_core(le),
                                 title=T("LD coil {name} on the U-core 562 11", name=coil_label(coil)))
        return [IC.as_iron_element(dev, name, a, b)], {"device": dev, "R": c["R"], "Ls": own_leakage(coil),
                                                        "core": core, "le": le}
    if core == "open":
        oc = open_core(coil)
        m = f"{name}.m"
        return ([K.Inductor(name, a, m, oc["L"]), K.Resistor(f"{name}.Rp", a, m, oc["R_p"]),
                 K.Resistor(f"{name}.R", m, b, c["R"])],
                {"L": oc["L"], "R": c["R"], "R_p": oc["R_p"], "core": core, "open": oc})
    raise ValueError(T("a core is none, closed or open, not {c}", c=str(core)))


def coil_current(i: dict, name: str, core: str, k=None):
    """The coil's terminal current (from a to b) from a run's currents (the open core: the inductance's and the eddy
    resistance's together)."""
    def one(x):
        x = np.asarray(x, float)
        return x.reshape(x.shape[0], -1)[:, 0] if x.ndim > 1 else x
    if core == "open":
        out = one(i[name]) + one(i[f"{name}.Rp"])
    else:
        out = one(i[name])
    return out if k is None else float(out[k])


def open_core_hysteresis(coil: str, I_hat: float) -> float:
    """The hysteresis energy (J) per symmetric cycle of the coil's current amplitude I_hat (A) in the open core, from
    the 3-D field's volume distribution of |H| per ampere (``TABLE``: the field at N·I = 20 A, nearly linear): Σ V·w(Ĥ)
    with w the fitted material's closed-form cycle loss at the bin's |H| times I_hat (the field's direction fixed: a
    scalar loop per volume element, the model's own idealisation)."""
    oc = open_core(coil)
    if not oc["h_bins"]:
        return float("nan")
    edges = np.asarray(oc["h_bins"], float)
    vol = np.asarray(oc["h_volume"], float)
    mid = np.sqrt(edges[:-1] * edges[1:])
    m = IC.ld_material()
    return float(sum(v * m.cycle_loss(-h * I_hat, h * I_hat) for h, v in zip(mid, vol) if v > 0))


MU_A_MID = 1900.0       # the fitted core's amplitude permeability, mid-range (1490 at the origin, 2465 at its top)


def closed_L_estimate(coil: str) -> float:
    """An estimate of a coil's inductance on the closed core (H): the 1-D model's at a mid-range amplitude permeability
    plus the winding's leakage — only to place a screen or a sweep (the run finds what it finds)."""
    g = IC.LD_U_CORE
    return IC.MU0 * MU_A_MID * COILS[coil]["turns"] ** 2 * g.Ae / g.le + own_leakage(coil)


def thomson_period(L: float, C: float) -> float:
    return 2.0 * math.pi * math.sqrt(L * C)
