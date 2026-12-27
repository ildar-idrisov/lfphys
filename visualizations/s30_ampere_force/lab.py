# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S30's Lab work (design ``lfphys/sources/explore_AB3_2026-12-25_design.md`` Part C §5; RULES §10 «Lab work»): six narrow
benches with the right and the wrong ways alike, nothing hidden, no grading. The force on a wire on a balance (FRP 8, AQA's
required practical 10), the torque of a coil (FRP 11), the motor made of it (FRP 8), the efficiency of a motor (FRP 8), the
specific charge of the electron (AQA 3.12.1.3), the force between two wires (FRP 11's demonstration, AP 2 unit 12).

``lab_reference``: the world's computed values of the laws, computed when a step's atlas is built.

The texts of INSTRUMENTS, STEPS and WORKSHEET and their translations are Site Materials: CC BY-NC-SA 4.0 (LICENSE.md §1
item 8, §9); the code around them LicenseRef-lfphys-Research-1.0.
"""

from __future__ import annotations

import math

import numpy as np

from lfphys.i18n import T

from .engine import beam as E
from .engine import force as F
from .engine import kit as K
from .engine import wires as W

G_TXT = f"{K.G:.4f}"
#: the makers' coil constants, mT/A, as their sheets give them
K_TUBE, K_COILS = round(1e3 * E.K_TUBE, 3), round(1e3 * E.K_COILS, 3)


def named(param: str, label, names: dict, default) -> dict:
    """A control of the parameter ``param`` whose values are shown by their names."""
    return {"id": f"set_{param}", "label": label, "values": [str(k) for k in names], "labels": list(names.values()),
            "sets": {param: list(names)}, "default": str(default)}


INSTRUMENTS = {
    # 1: the wire on the balance
    "ammeter": {"kind": "readout", "label": T("Fluke 87V: the current"), "unit": "A", "division": 0.01, "sigma": "I_err",
                "reads": "I_A", "error_note": T("the manual's accuracy of the 10 A input; + is a current towards you")},
    "balance": {"kind": "readout", "label": T("Balance"), "unit": "g", "division": 0.01, "sigma": "m_err", "reads": "m",
                "error_note": T("±0.03 g of linearity, as printed, and half a step")},
    "rule_l": {"kind": "readout", "label": T("Ruler: the magnets' length along the wire, or the loop's side"), "unit": "mm",
               "division": 1, "error": 0.5, "reads": "L", "error_note": T("half a division")},
    "protractor": {"kind": "readout", "label": T("Protractor: from the field to the current"), "unit": "°", "division": 1,
                   "error": 1, "reads": "angle", "error_note": T("the loop is turned by hand: a degree (assumed)")},
    "rule_z": {"kind": "readout", "label": T("Ruler: the wire above the magnets' middle"), "unit": "mm", "division": 1,
               "error": 0.5, "reads": "z", "error_note": T("half a division")},
    # 2, 3: the coil
    "coil_angle": {"kind": "readout", "label": T("Protractor: the coil's normal from the field"), "unit": "°", "division": 5,
                   "error": 1, "reads": "theta", "error_note": T("the coil is clamped every 5°, by hand to a degree (assumed)")},
    "coil_ammeter": {"kind": "readout", "label": T("Fluke 87V: the supply's current"), "unit": "A", "division": 0.01,
                     "sigma": "I_err", "reads": "I_A", "error_note": T("the manual's accuracy of the 10 A input")},
    "arm": {"kind": "readout", "label": T("Ruler: the arm on the balance"), "unit": "mm", "division": 1, "error": 0.5,
            "reads": "arm", "error_note": T("half a division")},
    "release": {"kind": "readout", "label": T("Protractor: where the coil is let go"), "unit": "°", "division": 5, "error": 1,
                "reads": "release", "error_note": T("by hand to a degree (assumed)")},
    "flicked": {"kind": "readout", "label": T("Flicked with"), "unit": "rpm", "division": 10, "error": 0,
                "reads": "flick", "error_note": T("the bench gives the same flick each time (an idealisation)")},
    "brushes": {"kind": "readout", "label": T("Protractor: the brushes turned by"), "unit": "°", "division": 5, "error": 1,
                "reads": "brush", "error_note": T("by hand to a degree (assumed)")},
    "counted": {"kind": "readout", "label": T("Slow-motion video: turns made in 0.6 s"), "unit": "", "division": 0.05,
                "error": 0.05, "reads": "turns", "error_note": T("the coil's angle in the last picture")},
    # 4: the motor lifts a weight
    "volts": {"kind": "readout", "label": T("Fluke 87V: the voltage on the motor"), "unit": "V", "division": 0.001, "sigma": "U_err",
              "reads": "U_V", "error_note": T("the manual's accuracy; the display changes four times a second")},
    "amps": {"kind": "readout", "label": T("Fluke 87V: the motor's current"), "unit": "A", "division": 0.001, "sigma": "I_err",
             "reads": "I_A", "error_note": T("the manual's accuracy; the display changes four times a second and gets through "
                                             "80 % of a change in 0.1 s")},
    "stopwatch": {"kind": "readout", "label": T("Stopwatch: the lift"), "unit": "s", "division": 0.01, "error": 0.2, "reads": "time",
                  "error_note": T("a hand's reaction")},
    "tape": {"kind": "readout", "label": T("Ruler: how high the weight went"), "unit": "cm", "division": 0.1, "error": 0.2, "reads": "h",
             "error_note": T("two readings of a millimetre scale at arm's length")},
    "labels": {"kind": "readout", "label": T("The weights' labels, with the holder"), "unit": "g", "division": 1, "error": 0,
               "reads": "mass", "error_note": T("the maker prints no tolerance")},
    # 5: the electron beam
    "anode_own": {"kind": "readout", "label": T("The supply's own voltmeter"), "unit": "V", "division": 10, "sigma": "U_err",
                  "reads": "U", "error_note": T("class 2.5 of its 500 V scale, as its dial says: ±12.5 V everywhere")},
    "anode_87v": {"kind": "readout", "label": T("Fluke 87V: the accelerating voltage"), "unit": "V", "division": 0.1, "sigma": "U87_err",
                  "reads": "U87", "error_note": T("the manual's accuracy of the 600 V range")},
    "coil_amps": {"kind": "readout", "label": T("Fluke 87V: the coils' current"), "unit": "A", "division": 0.01, "sigma": "I_err",
                  "reads": "I_A", "error_note": T("the manual's accuracy of the 10 A input")},
    "mark": {"kind": "readout", "label": T("The mark: the circle's radius"), "unit": "mm", "division": 1, "error": 0.5, "reads": "r",
             "error_note": T("the tube's marks stand every 20 mm; how well they are set is not printed (half a millimetre assumed)")},
    # 6: two wires
    "sensor": {"kind": "readout", "label": T("Force sensor"), "unit": "mN", "division": 0.01, "error": 0.01, "reads": "Fs",
               "error_note": T("one step of the 10 mN range (0.1 % of it, as printed)")},
    "supply_amps": {"kind": "readout", "label": T("The supply's own display"), "unit": "A", "division": 0.1, "sigma": "I_err", "reads": "cur",
                    "error_note": T("±(0.2 % + 3 steps), assumed from a supply of the same ratings: 1.7 % at 20 A; the Fluke 87V ends "
                                    "at 10 A")},
    "scale": {"kind": "readout", "label": T("The stand's scale, 0 where the wires touch"), "unit": "mm", "division": 0.2, "error": 0.1,
              "reads": "scale", "error_note": T("half a division of 0.2 mm")},
    "micrometer": {"kind": "readout", "label": T("Micrometer: the wire's diameter"), "unit": "mm", "division": 0.01, "error": 0.007,
                   "reads": "dia", "error_note": T("the instrument's limit and half a division")},
}

SETUPS = {
    "w40": T("the thick wire, magnets 40 mm along it"), "w25": T("the magnets turned: 25 mm along it"),
    "up5": T("the wire 5 mm above the middle"), "up10": T("the wire 10 mm above the middle"),
    "thin": T("the thin 28 swg wire"), "l90": T("a 2 cm loop across the field, one magnet a side"),
    "l30": T("the 2 cm loop at 30° to the field"), "s90": T("a 1 cm loop across the field"), "s30": T("the 1 cm loop at 30° to the field"),
    "drift": T("the thick wire, the balance's zero 0.02 g off")}
_SETUP = {"id": "setup", "label": T("On the bench"), "values": list(SETUPS), "labels": list(SETUPS.values()),
          "sets": {"conductor": ["wire", "wire", "wire", "wire", "thin", "loop", "loop", "loop", "loop", "wire"],
                   "sides": [2, 2, 2, 2, 2, 1, 1, 1, 1, 2], "along": ["40", "25", "40", "40", "40", "40", "40", "40", "40", "40"],
                   "height_mm": [0.0, 0.0, 5.0, 10.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
                   "side": ["20", "20", "20", "20", "20", "20", "20", "10", "10", "20"],
                   "angle": [90.0, 90.0, 90.0, 90.0, 90.0, 90.0, 30.0, 90.0, 30.0, 90.0],
                   "drift_g": [0.0] * 9 + [0.02]}, "default": "w40"}
WAY = {"out": T("towards you"), "into": T("away from you")}
SETS = {"north": T("the axis to the north"), "south": T("the axis to the south"), "reversed": T("the current reversed"),
        "opposed": T("one coil the wrong way round")}
CURRENTS = {"same": T("both one way"), "back": T("both reversed"), "opposite": T("opposite")}
_ALL = {"frames": "all"}

STEPS = [
    {"id": "balance", "title": T("The force on a wire, by a balance"),
     "goal": T("Send 1 to 6 A through the wire between the magnets, both ways, and read the balance under them. Find how the force "
               "depends on the current, on the magnets' length along the wire and on the angle, and compute B = F/(I·L)."),
     "hint": T("the balance is under the magnets: which way does it push when the wire is pushed up? Left hand: the field into the palm, "
               "the fingers along the current, the thumb shows the force. Is the magnets' length the length of wire in the field? At 30° "
               "and 6 A the loops read 0.19 g and 0.09 g, the balance is good to ±0.035 g: what can it tell of the sine?"),
     "preset": "balance", "fixed": {},
     "controls": [_SETUP, named("way", T("The current goes"), WAY, "out")],
     "time": "axis", "axis": {"label": T("Current"), "unit": T("A"), "measurable": "cur"}, "stop": _ALL,
     "instruments": ["ammeter", "balance", "rule_l", "protractor", "rule_z"],
     "columns": [{"id": "I", "label": T("I, A"), "from": "ammeter"},
                 {"id": "m", "label": T("m, g"), "from": "balance"},
                 {"id": "L", "label": T("L, mm"), "from": "rule_l"},
                 {"id": "a", "label": T("angle, °"), "from": "protractor"},
                 {"id": "z", "label": T("height, mm"), "from": "rule_z"},
                 {"id": "F", "label": T("F = m·g, mN"), "expr": f"m * {G_TXT}"},
                 {"id": "B", "label": T("F/(I·L), mT"), "expr": f"1000 * m * {G_TXT} / (I * L)"},
                 {"id": "Bs", "label": T("F/(I·L·sin), mT"), "expr": f"1000 * m * {G_TXT} / (I * L * sind(a))"}],
     "plot": {"x": "I", "y": "F", "fit": "line0", "fits": ["line0", "line", "quadratic"]},
     "laws": [{"x": "I", "y": "F", "model": "line0", "quantity": "slope", "label": T("force per ampere: {s}", s=SETUPS[k]),
               "unit": T("mN/A"), "reference": f"slope_{k}"} for k in ("w40", "w25", "up5", "up10")],
     "overlays": ["lines"], "readouts": ["F", "S", "Leff", "B0", "share", "sin"]},
    {"id": "torque", "atlas": "coil", "title": T("The torque on a coil"),
     "goal": T("Clamp the coil at angles from 0° to 360° and read the balance under the 50 mm arm. Find where the torque is largest "
               "and where it is nothing, and what the commutator and its brushes change."),
     "hint": T("compare the shape of the curve with the sine: in a uniform field the torque turns the coil's normal towards the field, "
               "−N I A B sin θ with the current in the coil itself; add up the torque over a whole turn: with flexible leads, with the "
               "commutator, with its brushes turned"),
     "instruments": ["coil_angle", "balance", "arm", "coil_ammeter"],
     "columns": [{"id": "th", "label": T("θ, °"), "from": "coil_angle"},
                 {"id": "m", "label": T("m, g"), "from": "balance"},
                 {"id": "l", "label": T("arm, mm"), "from": "arm"},
                 {"id": "I", "label": T("I, A"), "from": "coil_ammeter"},
                 {"id": "M", "label": T("torque, mN·m"), "expr": f"m * {G_TXT} * l / 1000"},
                 {"id": "s", "label": T("sin θ"), "expr": "sind(th)"}],
     "plot": {"x": "th", "y": "M"},
     "overlays": ["lines"], "readouts": ["T", "Tu", "mean", "warm"]},
    {"id": "motor", "title": T("The motor made of it"),
     "goal": T("Let the coil go at 90°, 50°, 30° and 0° with 3 A and see whether it runs. Give it a flick. Turn the brushes. Find from "
               "where it starts by itself and why it passes the gap of the commutator."),
     "hint": T("near the dead point the torque is less than the friction; beyond it, what carries the coil across the gap? What does "
               "each brush do when the coil has made half a turn? The gap turns with the brushes: is there a contact where you let go?"),
     "preset": "motor", "fixed": {},
     "controls": [{"param": "release", "label": T("Let go at"), "unit": "°", "values": [90.0, 50.0, 30.0, 0.0], "default": 90.0},
                  {"id": "push", "label": T("How it starts"), "values": ["none", "flick"], "labels": [T("let go"), T("flicked")],
                   "sets": {"flick": [0.0, 200.0]}, "default": "none"},
                  {"id": "br", "label": T("Brushes"), "values": ["0", "45", "90", "180"],
                   "labels": [T("in their place"), T("turned by 45°"), T("turned by 90°"), T("turned by 180°")],
                   "sets": {"feed": ["commutator", "brush45", "brush90", "brush180"]}, "default": "0"}],
     "acts": "next", "time": "flight", "frame_dt": 0.005, "speed": 0.05, "stop": {"world_s": 0.6},
     "instruments": ["release", "flicked", "brushes", "counted"],
     "columns": [{"id": "a", "label": T("release angle, °"), "from": "release"},
                 {"id": "f", "label": T("flick, turns a minute"), "from": "flicked"},
                 {"id": "b", "label": T("brushes, °"), "from": "brushes"},
                 {"id": "n", "label": T("turns in 0.6 s"), "from": "counted"}],
     "plot": {"x": "a", "y": "n"},
     "overlays": ["lines"], "readouts": ["turned", "T", "i", "t_half", "t_turn"]},
    {"id": "efficiency", "title": T("The efficiency of a motor that lifts a weight"),
     "goal": T("Let the motor lift the weight by 80 cm at 4, 5 and 6 V. Measure the voltage, the current and the time, compute the useful "
               "work m·g·h, the current's work U·I·t and the efficiency."),
     "hint": T("when does the ammeter show the current of steady motion? How much is the stopwatch's error of the lift's time? Is a "
               "heavier weight lifted with a better efficiency? Repeat with a motor that has run for a while."),
     "preset": "hoist", "fixed": {},
     "controls": [{"param": "voltage", "label": T("Voltage"), "values": [4.0, 5.0, 6.0], "default": 5.0},
                  {"param": "mass_g", "label": T("The weight"), "values": [20, 50, 100, 150, 200], "default": 100},
                  {"id": "wind", "label": T("The motor"), "values": ["cold", "warm"], "labels": [T("cold"), T("its winding 20 K warmer")],
                   "sets": {"warmer": [0.0, 20.0]}, "default": "cold"}],
     "acts": "next", "time": "flight", "fps": 20, "speed": "world", "stop": {"events": {"end": 1}, "after_s": 0.0, "max_world_s": 15.0},
     "instruments": ["volts", "amps", "stopwatch", "tape", "labels"],
     "columns": [{"id": "U", "label": T("U, V"), "from": "volts"},
                 {"id": "I", "label": T("I, A"), "from": "amps"},
                 {"id": "t", "label": T("t, s"), "from": "stopwatch"},
                 {"id": "h", "label": T("h, cm"), "from": "tape"},
                 {"id": "m", "label": T("m, g"), "from": "labels"},
                 {"id": "A", "label": T("useful work, J"), "expr": f"m * {G_TXT} * h / 100000"},
                 {"id": "E", "label": T("work of the current, J"), "expr": "U * I * t"},
                 {"id": "eta", "label": T("efficiency, %"), "expr": f"100 * m * {G_TXT} * h / 100000 / (U * I * t)"}],
     "plot": {"x": "m", "y": "eta"},
     "overlays": ["displays"], "readouts": ["I", "v", "eta", "eta_s", "eta_lo", "eta_hi", "eta_r9", "eta_r5"]},
    {"id": "charge", "title": T("The specific charge of the electron"),
     "goal": T("Set the accelerating voltage, then turn the coils' current until the beam passes the mark. Do it for three voltages and "
               "three marks and find e/m from the line of 2U against (B·r)²."),
     "hint": T("choose the current at which the beam passes nearest to the mark. The Earth's field adds to the coils' or takes "
               "from it: turn the coils round and take the mean. The electrons turn the way opposite to a positive charge."),
     "preset": "charge", "fixed": {},
     "controls": [{"param": "anode", "label": T("Voltage"), "values": [200.0, 250.0, 300.0], "default": 300.0},
                  {"param": "mark_mm", "label": T("The mark"), "unit": "mm", "values": [60.0, 80.0, 100.0], "default": 100.0},
                  named("coils", T("The coils"), SETS, "north")],
     "time": "axis", "axis": {"label": T("Coil current"), "unit": T("A"), "measurable": "cur"}, "stop": _ALL,
     "instruments": ["anode_own", "anode_87v", "coil_amps", "mark"],
     "columns": [{"id": "U", "label": T("U, V"), "from": "anode_87v"},
                 {"id": "I", "label": T("I, A"), "from": "coil_amps"},
                 {"id": "r", "label": T("r, mm"), "from": "mark"},
                 {"id": "Uo", "label": T("U by the supply, V"), "from": "anode_own"},
                 {"id": "y", "label": T("2U, V"), "expr": "2 * U"},
                 {"id": "x1", "label": T("(B·r)², mT²·cm², B = {k:.3f}·I", k=K_TUBE), "expr": f"({K_TUBE} * I * r / 10) ^ 2"},
                 {"id": "x2", "label": T("(B·r)², mT²·cm², B = {k:.3f}·I", k=K_COILS), "expr": f"({K_COILS} * I * r / 10) ^ 2"},
                 {"id": "em", "label": T("e/m, 10¹⁰ C/kg"), "expr": f"2 * U / ({K_TUBE} * I * r / 10) ^ 2"}],
     "plot": {"x": "x1", "y": "y", "fit": "line0", "fits": ["line0", "line"]},
     "laws": [{"x": "x1", "y": "y", "model": "line0", "quantity": "slope", "label": T("e/m with the tube's sheet's B"), "unit": T("10¹⁰ C/kg"),
               "reference": "em"},
              {"x": "x2", "y": "y", "model": "line0", "quantity": "slope", "label": T("e/m with the coils' sheet's B"), "unit": T("10¹⁰ C/kg"),
               "reference": "em_coils"}],
     "overlays": ["positive"], "readouts": ["d", "off", "v", "F", "T", "B", "zg"]},
    {"id": "pair", "title": T("The force between two wires"),
     "goal": T("Measure the force between two wires 0.30 m long at 4 to 20 A and at 4 to 20 mm. Find how it depends on the current and on "
               "the distance, and the constant k in F = k·I²·L/r."),
     "hint": T("the stand's scale is 0 where the wires touch: how far apart are their centres then? Reverse both currents: what stays, what "
               "changes sign? How well does the supply's own display know 20 A?"),
     "preset": "pair", "fixed": {},
     "controls": [{"param": "distance_mm", "label": T("Between the centres"), "values": [4.0, 5.0, 6.0, 8.0, 10.0, 15.0, 20.0], "default": 5.0},
                  named("currents", T("The currents"), CURRENTS, "same"),
                  {"id": "zero", "label": T("The scale's zero"), "values": ["true", "off"], "labels": [T("where the wires touch"), T("0.2 mm too high")],
                   "sets": {"zero_mm": [0.0, 0.2]}, "default": "true"}],
     "time": "axis", "axis": {"label": T("Current"), "unit": T("A"), "measurable": "cur"}, "stop": _ALL,
     "instruments": ["sensor", "supply_amps", "scale", "micrometer"],
     "columns": [{"id": "F", "label": T("F, mN"), "from": "sensor"},
                 {"id": "I", "label": T("I, A"), "from": "supply_amps"},
                 {"id": "s", "label": T("scale, mm"), "from": "scale"},
                 {"id": "d", "label": T("diameter, mm"), "from": "micrometer"},
                 {"id": "r", "label": T("r = scale + diameter, mm"), "expr": "s + d"},
                 {"id": "x", "label": T("I²L/r, 10⁴ A²"), "expr": "I ^ 2 * 300 / (s + d) / 10000"},
                 {"id": "k", "label": T("F·r/(I²·L), 10⁻⁷ N/A²"), "expr": "F * (s + d) / (I ^ 2 * 300) * 10000"},
                 {"id": "ks", "label": T("the same with the scale as r"), "expr": "F * s / (I ^ 2 * 300) * 10000"}],
     "plot": {"x": "x", "y": "F", "fit": "line0", "fits": ["line0", "line"]},
     "laws": [{"x": "x", "y": "F", "model": "line0", "quantity": "slope", "label": T("k: the slope of the force against I²L/r"),
               "unit": T("10⁻⁷ N/A²"), "reference": "k"}],
     "overlays": ["lines"], "readouts": ["F", "Fi", "ratio", "Fe"]},
]

_OOO = T("Russian federal programme, basic level, grades 7–9 (2025)")
_SOO = T("Russian federal programme, basic level, grades 10–11 (2025)")
ROWS = 14                                  # a table's rows on the task sheet
WORKSHEET = {
    "frp": [
        {"system": "FRP-OOO-2025-base", "programme": _OOO, "grade": 8, "kind": "lab", "part": "balance",
         "name": T("“Studying the action of a magnetic field on a conductor with a current”")},
        {"system": "FRP-SOO-2025-base", "programme": _SOO, "grade": 11, "kind": "lab", "part": "torque",
         "name": T("“Investigating the action of a permanent magnet on a frame with a current”")},
        {"system": "FRP-OOO-2025-base", "programme": _OOO, "grade": 8, "kind": "lab", "part": "motor",
         "name": T("“Building an electric motor and studying how it works”")},
        {"system": "FRP-OOO-2025-base", "programme": _OOO, "grade": 8, "kind": "lab", "part": "efficiency",
         "name": T("“Measuring the efficiency of an electric motor set-up”")},
        {"system": "FRP-SOO-2025-base", "programme": _SOO, "grade": 11, "kind": "demonstration", "part": "charge",
         "name": T("“The deflection of an electron beam by a magnetic field”")},
        {"system": "FRP-SOO-2025-base", "programme": _SOO, "grade": 11, "kind": "demonstration", "part": "pair",
         "name": T("“The interaction of two conductors with a current”")},
    ],
    "goal": T("Find what the force of a magnetic field on a current and on a moving charge depends on and which way it points, see how a "
              "motor makes use of it, and find where the simple formulas stop being exact."),
    "bench": [
        T("A steel yoke with Magnadur magnets 40 × 25 × 6 mm, a balance with steps of 0.01 g, copper wires of 1.63 mm and 0.376 mm (the "
          "thin one gets hot: do not touch it), loops of 1 and 2 cm, a supply for 6 A."),
        T("A model motor: 10 turns on a former of 44 × 30 × 12 mm in the same yoke, a commutator, a supply for 3 A, an arm of 50 mm for the "
          "balance. Held still at 3 A the winding passes 70 °C within half a minute: switch it off between readings."),
        T("A 12 V motor with a drum of 7 mm radius (assumed), a thread, slotted weights, two Fluke 87V, a ruler, a stopwatch. The maker's "
          "page of the motor prints 6 to 24 V, its experiment runs it at 4 to 6 V."),
        T("A fine beam tube with marks every 20 mm in two coils of 124 turns, a supply for 200 to 300 V (dangerous to touch)."),
        T("Two wires of 0.30 m, one on a force sensor, one on a stand with a scale, 20 A (only for short times), a micrometer. The maker's "
          "experiment says of the touching wires «the wire centers now have the distance r = 2 mm», its shop page «Wire diameter: 1 mm»: "
          "measure yours. This bench takes 2 mm."),
    ],
    "procedure": [
        T("The table of each part has {n} rows; for more, copy that page.", n=ROWS),
        T("Part 1: with each set-up read the balance at 1 to 6 A, the current both ways; plot m·g against the current; find B from the slope "
          "over the magnets' length for both ways the magnets stand."),
        T("Part 2: read the balance under the arm at every 15° from 0° to 180° with the commutator, then at every 30° from 0° to 360° with "
          "flexible leads; draw the torque against the angle and mark where it changes its sign."),
        T("Part 3: let the coil go from each angle, at rest, then flicked; repeat with the brushes at 45°, 90° and 180°."),
        T("Part 4: for each voltage lift the weights that the motor can lift; read the meters when they have settled, and the stopwatch; "
          "compute the efficiency. Repeat 100 g with the warm motor."),
        T("Part 5: for each voltage and mark find the current at which the beam passes nearest to it, the coils' axis to the north and to "
          "the south; compute e/m from both and from their mean."),
        T("Part 6: at 5 mm measure the force at five currents, at 20 A at seven distances; each time with both currents one way and with "
          "both reversed; take the mean of the two and find k."),
    ],
    "record": [
        T("the table of each part with its errors, each plot with its fit"),
        T("a drawing of the current, the field and the force for one reading of parts 1, 5 and 6"),
        T("B by both ways the magnets stand, and why they differ"),
        T("your conclusion for each part: what the measurements show, and how the ways of measuring differ"),
    ],
    "record_rows": ROWS,
    "variants": [
        {"id": "turned", "grade": 8, "label": T("The magnets turned"), "steps": ["balance"], "values": {"balance": {"setup": "w25"}},
         "text": {"goal": T("Do part 1 with the magnets turned and compare the force per ampere with that of a partner who has them the "
                            "other way: is the ratio that of their lengths?")}},
        {"id": "gauge5", "grade": 8, "label": T("The motor at 5 V"), "steps": ["efficiency"], "values": {"efficiency": {"voltage": 5.0}},
         "text": {"goal": T("Do part 4 at 5 V with every weight the motor lifts and find the weight with the best efficiency.")}},
        {"id": "south", "grade": 11, "label": T("The axis to the south"), "steps": ["charge"], "values": {"charge": {"set_coils": "south"}},
         "text": {"goal": T("Do part 5 with the coils' axis to the south and compare e/m with that of a partner who has it to the north.")}},
    ],
}


# --- the computed values of the laws --------------------------------------------------------------------------------------
_SLOPES = {"w40": ("2x40", 0.0), "w25": ("2x25", 0.0), "up5": ("2x40", 5.0), "up10": ("2x40", 10.0)}


def em_reading(arrangement: str, k: float, volts=(200.0, 250.0, 300.0), marks=(0.06, 0.08, 0.10)) -> float:
    """e/m (C/kg) from the slope of 2U against (k I r)² with the currents at which the computed beam passes the marks, read
    without an error."""
    x = np.array([(k * E.crossing(u, m, arrangement) * m / 2) ** 2 for u in volts for m in marks])
    y = np.array([2 * u for u in volts for _ in marks])
    return float(np.sum(x * y) / np.sum(x * x))


def lab_reference(step_id, fixed, values, reference=None):
    if step_id == "balance" and reference and reference.startswith("slope_"):
        k = reference.split("_", 1)[1]
        yid, z = _SLOPES[k]
        s = F.per_ampere(yid, z)
        _, along = K.YOKES[yid]
        return {"value": 1e3 * s, "unit": T("mN/A"), "label": T("force per ampere: {s}", s=SETUPS[k]),
                "how": T("∫B dl along the wire in the engine's solved field, B at the middle {b:.1f} mT, so an effective length of {l:.1f} mm; "
                         "over the magnets' {a:.0f} mm the slope reads as {c:.1f} mT", b=1e3 * F.middle(yid, z), l=1e3 * s / F.middle(yid, z),
                         a=1e3 * along, c=1e3 * s / along), "kind": "engine"}
    if step_id == "charge" and reference in ("em", "em_coils"):
        n, s = (1e-11 * em_reading(a, E.K_TUBE) for a in ("north", "south"))
        m = 1e-11 * em_reading("north", E.K_COILS), 1e-11 * em_reading("south", E.K_COILS)
        return {"value": 1e-10 * E.EM, "unit": T("10¹⁰ C/kg"), "label": T("e/m, the accepted value"),
                "how": T("CODATA's e/m. The engine's own beam, read without an error, gives by the tube's sheet's {k:.3f} mT/A {n:.3f} with the "
                         "axis to the north, {s:.3f} to the south, by the coils' sheet's {q:.3f} mT/A {a:.3f} and {b:.3f} (10¹¹ C/kg): the "
                         "real coils give {c:.4f} mT/A in their middle and less over the circle", k=1e3 * E.K_TUBE, n=n, s=s, q=1e3 * E.K_COILS,
                         a=m[0], b=m[1], c=1e3 * E.constant()), "kind": "accepted"}
    if step_id == "pair" and reference == "k":
        r = np.array([4.0, 5.0, 6.0, 8.0, 10.0, 15.0, 20.0])
        f = np.array([W.force(20.0, 20.0, 1e-3 * a) for a in r])
        x = 400 * K.WIRES["L"] / (1e-3 * r)
        v = float(np.sum(f * x) / np.sum(x * x))
        return {"value": 1e7 * v, "unit": T("10⁻⁷ N/A²"), "label": T("k for these two wires at 20 A"),
                "how": T("two wires of 0.30 m, seven distances, both directions averaged (the Earth's field drops out); endless wires would give "
                         "µ₀/2π = 2.000·10⁻⁷ N/A²"), "kind": "engine"}
    raise ValueError(T("no law {ref} for the step {step}", ref=str(reference), step=step_id))
