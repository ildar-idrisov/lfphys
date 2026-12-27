# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S29's Lab work «The magnetic field» (design ``lfphys/sources/explore_AB3_2026-12-25_design.md`` Part B §5.3; RULES §10 «Lab
work»): five narrow benches, one for each FRP lab of the topic, the right and the wrong ways alike, nothing hidden, no
grading. Current and needle; two magnets on a balance; joining and splitting magnets; the field of a coil; coil and magnet.

``lab_reference``: the world's computed values of the laws, computed when a step's atlas is built.

The texts of INSTRUMENTS, STEPS and WORKSHEET and their translations are Site Materials: CC BY-NC-SA 4.0 (LICENSE.md §1
item 8, §9); the code around them LicenseRef-lfphys-Research-1.0.
"""

from __future__ import annotations

import math

import numpy as np

from lfphys.i18n import T

from .b_coil import PROBE_NAMES, SPOTS
from .b_core import COIL_NAMES, POLE_NAMES, SETUP_NAMES
from .b_magnets import AS_PAIR, LAB_GAPS, PAIRS, PIECE_NAMES, WAYS
from .engine import coil as C
from .engine import core as I
from .engine import kit as K
from .engine import magnets as G
from .engine import needle as N


def named(param: str, label, names: dict, default: str) -> dict:
    """A control of the parameter ``param`` whose values are shown by their names (a select's own values are no words of
    the student's language: only a compound control names them)."""
    return {"id": f"set_{param}", "label": label, "values": list(names), "labels": list(names.values()),
            "sets": {param: list(names)}, "default": default}


INSTRUMENTS = {
    "rule_d": {"kind": "readout", "label": T("Ruler: from the needle to the wire"), "unit": "cm", "division": 0.1,
               "error": 0.05, "reads": "control:dist_cm", "error_note": T("half a division")},
    "ammeter": {"kind": "readout", "label": T("Ammeter: the current, + to the north or to the east"), "unit": "A",
                "division": 0.05, "error": 0.05, "reads": "control:amps"},
    "scale_now": {"kind": "readout", "label": T("Compass scale: the needle now"), "unit": "°", "division": 2, "error": 1,
                  "reads": "phi", "error_note": T("half a division; + to the east, − to the west")},
    "scale_tap": {"kind": "readout", "label": T("Compass scale after light taps on the table"), "unit": "°", "division": 2,
                  "error": 1, "reads": "tapped",
                  "error_note": T("half a division; the taps free the needle from its pivot's friction")},
    "spacers": {"kind": "readout", "label": T("Wooden spacers: the gap between the poles"), "unit": "mm", "division": 0.5,
                "error": 0.25, "reads": "gap", "error_note": T("half a division")},
    "balance": {"kind": "readout", "label": T("Balance, zero with the magnet on it"), "unit": "g", "division": 0.01,
                "error": 0.055, "reads": "shown", "error_note": T("the maker's linearity, ±0.05 g, and half a digit")},
    "balance_coil": {"kind": "readout", "label": T("Balance, zero with the magnet on it"), "unit": "g", "division": 0.01,
                     "error": 0.055, "reads": "shown", "error_note": T("the maker's linearity, ±0.05 g, and half a digit")},
    "scales": {"kind": "readout", "label": T("Balance: the magnet's mass"), "unit": "g", "division": 0.01, "error": 0.055,
               "reads": "mass", "error_note": T("the maker's linearity, ±0.05 g, and half a digit")},
    "rule_m": {"kind": "readout", "label": T("Ruler: the magnet's length"), "unit": "mm", "division": 1, "error": 0.5,
               "reads": "length", "error_note": T("half a division")},
    "rule_p": {"kind": "readout", "label": T("Ruler: the probe from the magnet's end"), "unit": "mm", "division": 1, "error": 0.5,
               "reads": "dist", "error_note": T("half a division")},
    "hall_bar": {"kind": "readout", "label": T("Hall probe beyond the end, + away from it"), "unit": "mT", "division": 0.005,
                 "sigma": "err", "reads": "shown",
                 "error_note": T("±2 % of the reading and ±0.05 mT, as its maker prints for the range of ±10 mT")},
    "ammeter_sign": {"kind": "readout", "label": T("Ammeter: the current in the coil, with its direction"), "unit": "A",
                     "division": 0.05, "error": 0.02, "reads": "amp"},
    "turns": {"kind": "readout", "label": T("Printed on the coil: turns"), "unit": "", "division": 1, "error": 0.0,
              "error_note": T("a printed number"), "reads": "turns"},
    "ammeter_coil": {"kind": "readout", "label": T("Ammeter: the current in the coil"), "unit": "A", "division": 0.05,
                     "error": 0.05, "reads": "amp"},
    "rule_l": {"kind": "readout", "label": T("Ruler: the coil's length"), "unit": "cm", "division": 0.1, "error": 0.1,
               "reads": "control:length_cm", "error_note": T("half a division at each end")},
    "rule_x": {"kind": "readout", "label": T("Ruler: the probe from the coil's middle"), "unit": "cm", "division": 0.1,
               "error": 0.1, "reads": "x", "error_note": T("half a division at each end")},
    "hall": {"kind": "readout", "label": T("Hall probe"), "unit": "mT", "division": 0.005, "sigma": "err", "reads": "shown",
             "error_note": T("±2 % of the reading and ±0.05 mT, as its maker prints for the range of ±10 mT")},
}

_ALL = {"frames": "all"}
_REST = {"events": {"rest": 1}, "after_s": 2.0, "max_world_s": 135.0}
STEPS = [
    {"id": "needle", "title": T("Current and needle"),
     "goal": T("Find how the needle's turn depends on the current, on its direction, on the distance and on how the wire lies; "
               "from the angle find the wire's field by the rule B = H·tan φ, with the Earth's H = 16.65 µT."),
     "hint": T("the needle swings for up to two minutes: read it when it rests, or tap the table; the rule holds for a needle "
               "much shorter than the distance to the wire; where does the return lead go?"),
     "preset": "needle", "fixed": {},
     "controls": [named("wire", T("The wire"), {"over": T("over the needle, along it, the leads aside"),
                                                "under": T("under the needle, along it, the leads aside"),
                                                "beside": T("over it, the return lead 1 cm beside the wire"),
                                                "lead_under": T("over it, the return lead 5.5 cm under the needle"),
                                                "across": T("over it, across the needle")}, "over"),
                  {"param": "dist_cm", "values": [2.0, 3.0, 5.0, 10.0], "default": 3.0},
                  {"param": "amps", "values": [-5.0, -3.0, -2.0, -1.0, 1.0, 2.0, 3.0, 5.0], "default": 1.0},
                  named("needle", T("Needle"), {"50": T("50 mm"), "100": T("100 mm")}, "50")],
     "fps": 20, "speed": 2.0, "stop": _REST, "instruments": ["ammeter", "rule_d", "scale_now", "scale_tap"],
     "columns": [{"id": "I", "label": T("I, A"), "from": "ammeter"}, {"id": "d", "label": T("d, cm"), "from": "rule_d"},
                 {"id": "f", "label": T("φ now, °"), "from": "scale_now"},
                 {"id": "ft", "label": T("φ after taps, °"), "from": "scale_tap"},
                 {"id": "tg", "label": T("|tan φ|"), "expr": "abs(tand(ft))"},
                 {"id": "B", "label": T("H·|tan φ|, µT"), "expr": "16.65 * abs(tand(ft))"},
                 {"id": "Bnow", "label": T("the same by φ now, µT"), "expr": "16.65 * abs(tand(f))"},
                 {"id": "aI", "label": T("|I|, A"), "expr": "abs(I)"}, {"id": "u", "label": T("1/d, 1/cm"), "expr": "1 / d"},
                 {"id": "Bw", "label": T("µ₀I/2πd, µT"), "expr": "20 * abs(I) / d"}],
     "plot": {"x": "aI", "y": "B", "fit": "line0", "fits": ["line0", "line"]},
     "laws": [{"x": "aI", "y": "B", "model": "line0", "quantity": "slope",
               "label": T("the wire's field per ampere at 3 cm"), "unit": T("µT/A"), "reference": "wire"}],
     "overlays": ["fields"], "readouts": ["phi", "rest", "tapped", "hold_lo", "hold_hi", "Bw", "H"]},
    {"id": "balance", "title": T("The force between two magnets"),
     "goal": T("Measure how two bar magnets pull and push at gaps from 50 down to 5 mm. Does the force go as 1/gap²? Is the push of like "
               "poles as strong as the pull of unlike ones?"),
     "hint": T("the balance is set to zero with the lower magnet on it; a strong pull can lift what stands on the pan; does a magnet "
               "forget that it was pushed against another?"),
     "preset": "balance", "fixed": {},
     "controls": [named("poles", T("The poles that face each other"), PAIRS, "attract"),
                  named("material", T("Material"), K.MATERIAL_NAMES, "alnico"),
                  named("hold", T("The lower magnet"), WAYS, "held")],
     "time": "axis", "axis": {"label": T("Gap between the poles"), "unit": T("mm"), "measurable": "gap"}, "stop": _ALL,
     "instruments": ["spacers", "balance"],
     "columns": [{"id": "g", "label": T("the gap, mm"), "from": "spacers"}, {"id": "m", "label": T("display, g"), "from": "balance"},
                 {"id": "F", "label": T("|F|, N"), "expr": "0.00981 * abs(m)"},
                 {"id": "u", "label": T("1/gap², 1/cm²"), "expr": "100 / (g * g)"},
                 {"id": "lg", "label": T("ln (gap/mm)"), "expr": "ln(g)"},
                 {"id": "lF", "label": T("ln (F/N)"), "expr": "ln(0.00981 * abs(m))"}],
     "plot": {"x": "lg", "y": "lF", "fit": "line", "fits": ["line", "line0"]},
     "laws": [{"x": "lg", "y": "lF", "model": "line", "quantity": "slope",
               "label": T("the power of the gap: the slope of ln F against ln gap"), "unit": "", "reference": "power"}],
     "overlays": ["force"], "readouts": ["shown", "force"]},
    {"id": "pieces", "title": T("Joining and splitting magnets"),
     "goal": T("Join two bars in every way and cut one into halves and quarters; measure the mass and the field 50 mm beyond the end. "
               "Do two magnets make twice the field? Does half a magnet make half of it? How many poles has a quarter?"),
     "hint": T("the filings and the small compasses show the poles; compare one bar with a bar taken out of a pair; is the answer the "
               "same with the probe nearer and farther?"),
     "preset": "pieces", "fixed": {},
     "controls": [named("piece", T("On the table"), PIECE_NAMES, "one"),
                  named("material", T("Material"), K.MATERIAL_NAMES, "alnico")],
     "time": "axis", "axis": {"label": T("The probe from the magnet's end"), "unit": T("mm"), "measurable": "dist"}, "stop": _ALL,
     "instruments": ["scales", "rule_m", "rule_p", "hall_bar"],
     "columns": [{"id": "m", "label": T("m, g"), "from": "scales"}, {"id": "L", "label": T("L, mm"), "from": "rule_m"},
                 {"id": "x", "label": T("from the end, mm"), "from": "rule_p"}, {"id": "B", "label": T("B, mT"), "from": "hall_bar"},
                 {"id": "q", "label": T("B per gram, mT/g"), "expr": "B / m"}],
     "plot": {"x": "m", "y": "B"}, "overlays": ["compasses", "filings", "lines"], "readouts": ["shown", "err", "moment", "moment2"]},
    {"id": "coil", "title": T("The field of a coil"),
     "goal": T("Measure B in a coil of 30 turns against the current and against the coil's length, plot it against NI/L and "
               "find µ₀ from the slope. How far is the formula of a long coil from this one?"),
     "hint": T("the coil is 8 cm wide and only 10 to 40 cm long: what does √(L² + D²) in place of L change? Zero the probe before "
               "the current is on, and hold it along the axis"),
     "preset": "coil_lab", "fixed": {},
     "controls": [{"param": "length_cm", "values": [10.0, 15.0, 20.0, 30.0, 40.0], "default": 15.0},
                  named("probe", T("The Hall probe"), PROBE_NAMES, "good"),
                  named("spot", T("The probe stands at"), SPOTS, "middle")],
     "time": "axis", "axis": {"label": T("Current"), "unit": T("A"), "measurable": "amp"}, "stop": _ALL,
     "instruments": ["ammeter_coil", "rule_l", "rule_x", "hall"],
     "columns": [{"id": "I", "label": T("I, A"), "from": "ammeter_coil"}, {"id": "L", "label": T("L, cm"), "from": "rule_l"},
                 {"id": "x", "label": T("from the middle, cm"), "from": "rule_x"},
                 {"id": "B", "label": T("B, mT"), "from": "hall"},
                 {"id": "h", "label": T("30·I/L, kA/m"), "expr": "3 * I / L"},
                 {"id": "hd", "label": T("30·I/√(L² + D²), kA/m"), "expr": "3 * I / sqrt(L * L + 64)"},
                 {"id": "u", "label": T("1/L, 1/m"), "expr": "100 / L"},
                 {"id": "m", "label": T("B·L/30I, µT·m/A"), "expr": "B * L / (3 * I)"}],
     "plot": {"x": "h", "y": "B", "fit": "line0", "fits": ["line0", "line"]},
     "laws": [{"x": "h", "y": "B", "model": "line0", "quantity": "slope", "label": T("µ₀ by the formula of a long coil"),
               "unit": T("µT·m/A"), "reference": "mu0"},
              {"x": "hd", "y": "B", "model": "line0", "quantity": "slope", "label": T("µ₀ with √(L² + D²) in place of L"),
               "unit": T("µT·m/A"), "reference": "mu0d"}],
     "overlays": ["lines"], "readouts": ["shown", "err"]},
    {"id": "coil_magnet", "title": T("A coil and a magnet"),
     "goal": T("Find how the force between a coil and a magnet depends on the current, on its direction, on the magnet's pole and on the "
               "number of turns. What does an iron bar left in the coil change?"),
     "hint": T("the balance is set to zero with the magnet on it and without a current; 1 g is 9.81 mN; keep the coil at one height: a "
               "millimetre counts"),
     "preset": "coil_magnet", "fixed": {},
     "controls": [named("setup", T("The magnet and the coil"), SETUP_NAMES, "n42"), named("coil", T("The coil"), COIL_NAMES, "562_14"),
                  named("pole", T("The magnet's upper pole"), POLE_NAMES, "n")],
     "time": "axis", "axis": {"label": T("Current"), "unit": T("A"), "measurable": "amp"}, "stop": _ALL,
     "instruments": ["ammeter_sign", "turns", "balance_coil"],
     "columns": [{"id": "I", "label": T("I, A"), "from": "ammeter_sign"}, {"id": "N", "label": T("{s}", s="N"), "from": "turns"},
                 {"id": "m", "label": T("display, g"), "from": "balance_coil"},
                 {"id": "F", "label": T("F, N, + towards the coil"), "expr": "-0.00981 * m"},
                 {"id": "NI", "label": T("N·I, A"), "expr": "N * I"}],
     "plot": {"x": "I", "y": "F", "fit": "line", "fits": ["line", "line0"]},
     "laws": [{"x": "I", "y": "F", "model": "line", "quantity": "slope", "label": T("the force per ampere of this coil"),
               "unit": T("N/A"), "reference": "ampere"},
              {"x": "NI", "y": "F", "model": "line", "quantity": "slope", "label": T("the force per ampere-turn"), "unit": T("N/A"),
               "reference": "turn"}],
     "overlays": ["force"], "readouts": ["shown", "force", "band", "left"]},
]

_OOO = T("Russian federal programme, basic level, grades 7–9 (2025)")
_SOO = T("Russian federal programme, basic level, grades 10–11 (2025)")
WORKSHEET = {
    "frp": [
        {"system": "FRP-OOO-2025-base", "programme": _OOO, "grade": 8, "kind": "lab", "part": "needle",
         "name": T("“Investigating the action of an electric current on a magnetic needle”")},
        {"system": "FRP-OOO-2025-base", "programme": _OOO, "grade": 8, "kind": "lab", "part": "balance",
         "name": T("“Investigating the magnetic interaction of permanent magnets”")},
        {"system": "FRP-OOO-2025-base", "programme": _OOO, "grade": 8, "kind": "lab", "part": "pieces",
         "name": T("“Studying the magnetic field of permanent magnets when they are joined and divided”")},
        {"system": "FRP-SOO-2025-base", "programme": _SOO, "grade": 11, "kind": "lab", "part": "coil",
         "name": T("“Studying the magnetic field of a coil with a current”")},
        {"system": "FRP-OOO-2025-base", "programme": _OOO, "grade": 8, "kind": "lab", "part": "coil_magnet",
         "name": T("“Experiments that show how the force between a coil with a current and a magnet depends on the current and on "
                   "its direction in the coil”")},
    ],
    "goal": T("Find how a current acts on a compass needle, how two magnets act on one another, what joining and cutting does to a "
              "magnet, what the field of a coil depends on and how a coil acts on a magnet."),
    "bench": [
        T("A compass needle of 50 or 100 mm on a pivot over a scale of 2° divisions, a straight wire 40 cm long, a supply up to 5 A, "
          "an ammeter, a ruler."),
        T("Two bar magnets of 60 × 15 × 6 mm (AlNiCo, ferrite or neodymium), a school balance for 2000 g that shows 0.01 g, a "
          "wooden block 10 cm high, a brass plate of 550 g, wooden spacers of 5 to 50 mm."),
        T("Bars, halves and quarters of a bar, a card with iron filings, small compasses, a Hall probe with a range of ±10 mT."),
        T("A coil of 30 turns, 80 mm wide, that can be stretched from 6 to 42 cm, a supply up to 10 A, the same Hall probe."),
        T("Coils of 250, 500 and 1000 turns, a neodymium cylinder of 15 × 30 mm, an iron bar of 4 × 4 × 15 cm, a stand, the "
          "balance."),
    ],
    "procedure": [
        T("Part 1: lay the wire along the needle; read the angle at 1, 2, 3 and 5 A in both directions and at four distances, "
          "when the needle rests and after light taps; repeat with the wire under the needle, with the return lead near it and with "
          "the wire across it."),
        T("Part 2: fasten one magnet to the block on the balance and set the balance to zero; hold the other above it on spacers and "
          "read the balance at every gap from 50 mm down, unlike poles first, then like ones. Plot ln F against ln gap."),
        T("Part 3: for every set of magnets weigh it, look where the filings and the compasses show poles and read the probe 50 mm "
          "beyond the end; compare two bars with one, a half with a whole."),
        T("Part 4: zero the probe without a current, put it in the middle of the coil along its axis and read B from 0 to 10 A at "
          "every length; plot B against 30·I/L. Repeat with the probe turned, not zeroed, and at the coil's end."),
        T("Part 5: fasten the magnet to the block, hang the coil over it and set the balance to zero without a current; read it from the "
          "largest current one way to the largest the other way; turn the magnet over; change the coil. Repeat with the iron bar in "
          "the coil."),
    ],
    "record": [
        T("the table of each part with every reading and its error"),
        T("each plot with its fit: the model, the points used, the parameters with their errors"),
        T("which way the needle turned for the wire over and under it and for both directions of the current"),
        T("µ₀ from part 4 by both formulas, and the force per ampere of each coil from part 5, with their errors"),
        T("your conclusion for each part: what the measurements show, and how the ways of measuring differ"),
    ],
    "record_rows": 14,
    "variants": [
        {"id": "hundred", "grade": 8, "label": T("The long needle"), "steps": ["needle"],
         "values": {"needle": {"set_needle": "100"}},
         "text": {"goal": T("Do part 1 with the needle of 100 mm: at which distance does the rule H·tan φ begin to hold for it?")}},
        {"id": "ferrite", "grade": 8, "label": T("Ferrite bars"), "steps": ["balance", "pieces"],
         "values": {"balance": {"set_material": "ferrite"}, "pieces": {"set_material": "ferrite"}},
         "text": {"goal": T("Do parts 2 and 3 with ferrite bars: are pull and push equal, and what does half of a bar keep?")}},
        {"id": "thousand", "grade": 8, "label": T("The coil of 1000 turns"), "steps": ["coil_magnet"],
         "values": {"coil_magnet": {"set_coil": "562_15"}},
         "text": {"goal": T("Do part 5 with the coil of 1000 turns: what is the same for all three coils?")}},
        {"id": "short", "grade": 11, "label": T("The short coil"), "steps": ["coil"], "values": {"coil": {"length_cm": 10.0}},
         "text": {"goal": T("Do part 4 with the coil at 10 cm: which formula gives µ₀ within the probe's error?")}},
    ],
}


# --- the computed values of the laws ------------------------------------------------------------------------------------
def _defaults(step_id, fixed, values):
    from .viz import SCHEMA  # noqa: PLC0415 - the schema's defaults under the step's set-up

    step = next(s for s in STEPS if s["id"] == step_id)
    p = {**SCHEMA.defaults(), **SCHEMA.presets[step["preset"]]["params"], **dict(fixed or {})}
    for c in step["controls"]:
        if "param" in c:
            p[c["param"]] = c["default"]
        else:
            at = (values or {}).get(c["id"], c["default"])  # the site gives a control's whole list: its default stands
            k = c["values"].index(c["default"] if isinstance(at, (list, tuple)) else at)
            p.update({name: v[k] for name, v in c["sets"].items()})
    for k, v in (values or {}).items():
        if k in p and not isinstance(v, (list, tuple)):
            p[k] = v
    return p


def slope0(x, y) -> float:
    """The slope of a line through zero, equal weights."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    return float(x @ y / (x @ x))


def lab_reference(step_id, fixed, values, reference=None):
    p = _defaults(step_id, fixed, values)
    if step_id == "needle" and reference == "wire":
        d = 0.01 * float(p["dist_cm"])
        amps = (1.0, 2.0, 3.0, 5.0)
        B = [1e6 * abs(N.tangent_rule(N.still("over", i, d, p["place"], p["needle"])["tapped"], p["place"])) for i in amps]
        return {"value": 1e6 * N.endless(1.0, d), "unit": T("µT/A"), "label": T("an endless wire, µ₀/2πd at {d:g} cm", d=100 * d),
                "how": T("the rule H·tan φ, read without an error from the tapped 50 mm needle at 1, "
                         "2, 3 and 5 A, gives a slope of {k:.2f} µT/A: the needle's poles stand farther from the wire than its "
                         "middle. The wire itself, 40 cm long, has {w:.3f} of an endless one's field at {d:g} cm", d=100 * d,
                         k=slope0(amps, B), w=float(np.linalg.norm(N.at_centre("over", 1.0, d)[:1])) / N.endless(1.0, d)),
                "kind": "closed form"}
    if step_id == "coil_magnet" and reference in ("ampere", "turn"):
        # the site computes a law once, for the step's defaults, and shows it beside every set-up: the text names its own
        z, turns = I.SETUPS[p["setup"]][1], K.COILS[p["coil"]]["turns"]
        up = 1.0 if p["pole"] == "n" else -1.0
        q = 1.0 if reference == "ampere" else turns
        k = up * I.per_ampere(p["coil"], z) / q
        lo, hi = (up * I.per_ampere(p["coil"], z, v) / q for v in (0.060, 0.078))
        rest = {c: up * I.per_ampere(c, z) / (1.0 if reference == "ampere" else K.COILS[c]["turns"]) for c in K.COILS}
        a, b, c = rest["562_13"], rest["562_14"], rest["562_15"]
        far = up * I.per_ampere(p["coil"], I.SETUPS["higher"][1]) / q
        return {"value": k, "unit": T("N/A"),
                "label": T("{n} turns, the N42 cylinder with its pole {pole} up, the centres {z:g} mm apart, no iron", n=turns,
                           pole="N" if up > 0 else "S", z=1e3 * z),
                "how": T("I·dΨ/dz of the magnet's flux through the coil, the winding 70 mm long. The coils of 250, 500 and 1000 turns give "
                         "{a:.3g}, {b:.3g} and {c:.3g} N/A at this place; {n} turns 10 mm higher {far:.3g} N/A; with the other pole up "
                         "the sign turns. LD does not print the winding's length: for 60 and 78 mm it is {lo:.3g} and {hi:.3g} N/A, so a "
                         "real coil may differ by a tenth", a=a, b=b, c=c, n=turns, far=far, lo=lo, hi=hi), "kind": "closed form"}
    if step_id == "balance" and reference == "power":
        x = np.log(np.array(LAB_GAPS))

        def line(material, poles):  # the slope through all the gaps, and between every two of them
            arr = AS_PAIR[poles]
            y = np.log([abs(G.force(G.pair(material, arr, g), arr)) for g in LAB_GAPS])
            return float(np.polyfit(x, y, 1)[0]), np.diff(y) / np.diff(x)
        value, k = line(p["material"], p["poles"])
        every = {f"{m[0]}{i}": line(m, w)[0] for m in K.MATERIALS for i, w in enumerate(PAIRS)}
        return {"value": value, "unit": "", "label": T("{material}, {poles}: a line through all the gaps",
                                                       material=K.MATERIAL_NAMES[p["material"]], poles=PAIRS[p["poles"]]),
                "how": T("computed for {material}, {poles}; no single power holds: between {a:g} and {b:g} mm it is {near:.1f}, between {c:g} "
                         "and {d:g} mm {far:.1f}. Two bars pull as 1/r⁴ only from many times their length away. The same line for "
                         "N to S; N to N for the first time; N to N after they were pushed together: AlNiCo {a0:.2f}; {a1:.2f}; {a2:.2f}, "
                         "ferrite {f0:.2f}; {f1:.2f}; {f2:.2f}, neodymium {n0:.2f}; {n1:.2f}; {n2:.2f}",
                         a=LAB_GAPS[0], b=LAB_GAPS[1], near=float(k[0]), c=LAB_GAPS[-2], d=LAB_GAPS[-1], far=float(k[-1]),
                         material=K.MATERIAL_NAMES[p["material"]], poles=PAIRS[p["poles"]], **every),
                "kind": "computed"}
    if step_id == "coil" and reference in ("mu0", "mu0d"):
        L = 0.01 * float(p["length_cm"])
        q = float(C.on_axis(L, 1.0, 0.0)[0]) / C.long_coil(L, 1.0)
        d = float(C.on_axis(L, 1.0, 0.0)[0]) / C.diagonal(L, 1.0)
        return {"value": 0.4 * math.pi, "unit": T("µT·m/A"), "label": T("µ₀"),
                "how": T("4π·10⁻⁷ T·m/A. In the middle of a coil of 30 turns, 80 mm wide and {L:g} cm long, B is {q:.3f} of "
                         "µ₀NI/√(L² + D²): an evenly wound sheet has just that", L=100 * L, q=d) if reference == "mu0d" else T("4π·10⁻⁷ T·m/A. In the middle of a coil of 30 turns, 80 mm wide and {L:g} cm long, B is {q:.3f} of "
                         "µ₀NI/L: the formula of a long coil gives {m:.3f} for this one",
                         L=100 * L, q=q, m=0.4 * math.pi * q), "kind": "constant"}
    raise ValueError(T("no law {ref} for the step {step}", ref=str(reference), step=step_id))
