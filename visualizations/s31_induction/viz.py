# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S31: electromagnetic induction — Faraday's experiments, Lenz's rule, the generator (school, FRP grades 8 and 11; AB4
design ``lfphys/sources/explore_AB4_2026-12-19_design.md`` §4.2, step W31).

What the run computes (README.md of this folder has the model in full), on the engine's ``lfphys.core.em.induction``
(``engine/kit.py`` names the parts, ``engine/tables.py`` made the engine's tables once, ``engine/worlds.py`` runs them):

* the magnet Ø15 × 30 mm (N42) moved along the axis of LD's coils 562 13, 562 14, 562 15 by a hand at a constant speed
  or dropped through them: the flux linkage from the magnet's surface currents, the EMF, the current the circuit
  lets flow and its force on the magnet in one ODE; the scope's record, the Fluke 87V's display, MIN MAX and Peak
  MIN MAX; the ledger of the hand's work and the coil's heat;
* Lenz's rings (Labbox, order 838, item 2.14.84): the magnet pushed into a ring on a pivoted bar or pulled out of it,
  the bar's turning from the ring's current;
* a magnet falling through copper, aluminium and acrylic tubes 1 m long: the eddy braking of the wall, the light
  gates at the tube's ends;
* a generator: a diametric magnet (ALB-D8X0DIA) spun by a motor before 562 13 or 562 15, open, on 10 Ω or shorted
  through the 87V; the scope, the 87V's AC reading and the motor's torque.

The screens: Watch («Faraday's experiment», «The slow fall»), Explore «Magnet and coil», «Lenz's rings», «Pipe»,
«Generator», and Lab work in four parts, nothing hidden and nothing judged, with a task sheet the teacher may change.
No law parameter (school).
"""

from __future__ import annotations

from lfviz.params import Param, Schema
from lfviz.sim import Simulation as BaseSimulation

from lfphys.i18n import T

from .engine import kit
from .engine.worlds import (CIRCUIT_TEXT, COIL_TEXT, MAG_TEXT, R_IN_OPEN, TUBE_TEXT, CoilWorld, GeneratorWorld,
                            PipeWorld, RingWorld, coil_table, steepest)

WORLDS = {"coil": CoilWorld, "rings": RingWorld, "pipe": PipeWorld, "generator": GeneratorWorld}

SCHEMA = Schema([
    Param("bench", T("Bench"), "select", "coil",
          options=[("coil", T("a magnet and a coil")), ("rings", T("Lenz's rings")),
                   ("pipe", T("a magnet falling through a tube")), ("generator", T("a generator"))]),
    Param("coil", T("Coil"), "select", "562_15", options=list(COIL_TEXT.items()), show_if={"bench": ["coil"]},
          help=T("LD Didactic's coils with their printed turns, resistance and inductance: 562 13 (250 turns, 0.6 Ω), "
                 "562 14 (500, 2.5 Ω), 562 15 (1000, 9.5 Ω); the bore 45.8 mm wide, the winding 70 mm long.")),
    Param("motion", T("The magnet"), "select", "push",
          options=[("push", T("pushed through the coil")), ("in", T("pushed into the coil")),
                   ("out", T("pulled out of the coil")), ("inout", T("pushed in and pulled out")),
                   ("drop", T("dropped through the coil"))], show_if={"bench": ["coil"]},
          help=T("A hand moves the magnet along the coil's axis at a constant speed (from 25 cm before the coil's centre, "
                 "through it, into its centre, or back out), or the magnet is released at rest above the coil held "
                 "with its axis vertical and falls through it.")),
    Param("v", T("Hand's speed"), "float", 0.3, unit=T("m/s"), min=0.05, max=2.0,
          show_if={"bench": ["coil"], "motion": ["push", "in", "out", "inout"]}),
    Param("h", T("Released above the coil's centre"), "float", 0.10, unit=T("m"), min=0.03, max=0.25,
          show_if={"bench": ["coil"], "motion": ["drop"]}),
    Param("pole", T("Pole facing the coil"), "select", "N", options=[("N", T("north")), ("S", T("south"))],
          show_if={"bench": ["coil"]},
          help=T("The magnet's pole toward the coil as the hand moves it in (for a drop: its lower pole).")),
    Param("circuit", T("Circuit"), "select", "open", options=list(CIRCUIT_TEXT.items()), show_if={"bench": ["coil"]},
          help=T("Open: the scope's 10X probe and the Fluke 87V's volts across the coil (10 MΩ each, almost no "
                 "current). Closed: the 87V's mA input (1.8 Ω) closes the coil; the scope then shows the voltage the "
                 "current makes across the meter.")),
    Param("ground", T("Scope's ground clip"), "select", "t1",
          options=[("t1", T("on terminal 1")), ("t2", T("on terminal 2"))], show_if={"bench": ["coil"]},
          help=T("The probe's tip on one terminal of the coil and its ground clip on the other: swapped, the trace is "
                 "inverted.")),
    Param("ring", T("Ring"), "select", "closed", options=[("closed", T("the closed ring")), ("cut", T("the cut ring"))],
          show_if={"bench": ["rings"]}),
    Param("ring_move", T("The magnet"), "select", "in",
          options=[("in", T("pushed into the ring")), ("out", T("pulled out of the ring"))],
          show_if={"bench": ["rings"]}),
    Param("ring_v", T("Hand's speed"), "float", 1.0, unit=T("m/s"), min=0.05, max=2.0, show_if={"bench": ["rings"]}),
    Param("tube", T("Tube"), "select", "cu10", options=list(TUBE_TEXT.items()), show_if={"bench": ["pipe"]},
          help=T("Wieland's EN 1057 copper plumbing tubes (Cu-DHP), Lemvigh-Müller's EN AW-6060/6063 aluminium tube, "
                 "RS PRO's acrylic tube; each 1 m long, upright, light gates at its ends.")),
    Param("magnet", T("Magnet"), "select", "d12x12", options=list(MAG_TEXT.items()), show_if={"bench": ["pipe"]},
          help=T("ALB Materials' N42 cylinders: Ø12 × 12 mm (10.18 g) and Ø10 × 20 mm (11.78 g), axially "
                 "magnetised.")),
    Param("compare", T("Side by side"), "select", "none",
          options=[("none", T("one tube")), ("plastic", T("and the acrylic tube beside it"))],
          show_if={"bench": ["pipe"]}),
    Param("gen_coil", T("Coil"), "select", "562_15",
          options=[("562_13", COIL_TEXT["562_13"]), ("562_15", COIL_TEXT["562_15"])], show_if={"bench": ["generator"]}),
    Param("rate", T("Motor's rate"), "float", 10.0, unit=T("rev/s"), min=1.0, max=25.0,
          show_if={"bench": ["generator"]}),
    Param("load", T("Load"), "select", "open",
          options=[("open", T("open (the scope and the 87V's volts)")), ("r10", T("10 Ω and the 87V's mA input")),
                   ("short", T("shorted through the 87V's A input"))], show_if={"bench": ["generator"]}),
], presets={
    "faraday": {"label": T("The magnet pushed into LD 562 15 and pulled out, at 0.3 m/s"),
                "params": {"bench": "coil", "coil": "562_15", "motion": "inout", "v": 0.3, "pole": "N",
                           "circuit": "open"}},
    "coil": {"label": T("The magnet pushed through a coil"),
             "params": {"bench": "coil", "coil": "562_15", "motion": "push", "v": 0.3, "pole": "N", "circuit": "open"}},
    "lab_dir": {"label": T("Value and direction of the induced current"),
                "params": {"bench": "coil", "coil": "562_15", "motion": "in", "v": 0.1, "pole": "N",
                           "circuit": "closed", "ground": "t1"}},
    "lab_rate": {"label": T("EMF and the rate of change of flux"),
                 "params": {"bench": "coil", "coil": "562_15", "motion": "push", "v": 0.3, "pole": "N",
                            "circuit": "open"}},
    "lab_drop": {"label": T("The magnet dropped through the coil"),
                 "params": {"bench": "coil", "coil": "562_15", "motion": "drop", "h": 0.10, "pole": "N",
                            "circuit": "open"}},
    "rings": {"label": T("Lenz's rings: the magnet pushed into the closed ring"),
              "params": {"bench": "rings", "ring": "closed", "ring_move": "in", "ring_v": 1.0}},
    "pipe": {"label": T("A magnet falling through a copper tube"),
             "params": {"bench": "pipe", "tube": "cu10", "magnet": "d10x20", "compare": "none"}},
    "slow_fall": {"label": T("The slow fall: copper and acrylic tubes side by side"),
                  "params": {"bench": "pipe", "tube": "cu10", "magnet": "d12x12", "compare": "plastic"}},
    "generator": {"label": T("The generator: a magnet spun before a coil"),
                  "params": {"bench": "generator", "gen_coil": "562_15", "rate": 10.0, "load": "open"}},
})


class Simulation(BaseSimulation):
    """Dispatches to the bench's world (RULES.md §10, «A different simulation per set-up»)."""
    default_speed = 1.0

    def __new__(cls, params=None, seed=1, emit=None):
        if cls is Simulation and isinstance(params, dict):
            return WORLDS[params.get("bench", "coil")](params, seed, emit)
        return super().__new__(cls)

    @classmethod
    def check_params(cls, params):
        return None

    @classmethod
    def lab_reference(cls, step_id, fixed, values, reference=None):
        return lab_reference(step_id, fixed, values, reference)


def slope_ref(cid: str) -> float:
    """The scope's peak against the hand's speed (open coil): |dΨ/dz|max · R_in/(R_in + R_c) (V per m/s)."""
    d = kit.coil_data(cid)
    return steepest(coil_table(cid)) * R_IN_OPEN / (R_IN_OPEN + d["R"])


def lab_reference(step_id, fixed, values, reference=None):
    if step_id == "rate" and reference and reference.startswith("slope_"):
        cid = reference.split("_", 1)[1]
        d = kit.coil_data(cid)
        return {"value": slope_ref(cid), "unit": T("V·s/m"),
                "label": T("slope of the peak against the speed: {c}", c=COIL_TEXT[cid]),
                "how": T("the engine's steepest dΨ/dz of the coil's linkage table (wound turns, B_r 1.30 T), {d:.5g} "
                         "Wb/m, times the share of the EMF across the 5 MΩ of the scope and the meter, "
                         "{r:.7f}: the peak of −Ψ'(z)·v at a constant speed is this slope times v",
                         d=slope_ref(cid) * (R_IN_OPEN + d["R"]) / R_IN_OPEN, r=R_IN_OPEN / (R_IN_OPEN + d["R"])),
                "kind": "engine"}
    raise ValueError(T("no law {ref} for the step {step}", ref=str(reference), step=step_id))


# --- the screens ------------------------------------------------------------------------------------------------------
def _sel(cid, label, values, labels, param, default):
    return {"id": cid, "label": label, "values": [str(v) for v in values], "labels": labels,
            "sets": {param: list(values)}, "default": str(default)}


_COIL3 = _sel("cl", T("Coil"), list(COIL_TEXT), list(COIL_TEXT.values()), "coil", "562_15")
_POLE = _sel("pl", T("Pole facing the coil"), ["N", "S"], [T("north"), T("south")], "pole", "N")
_CIRC = _sel("ci", T("Circuit"), ["open", "closed"], [CIRCUIT_TEXT["open"], CIRCUIT_TEXT["closed"]], "circuit", "open")
_MOTION = {"id": "mo", "label": T("The magnet"), "values": ["p01", "p03", "p10", "d10", "d20"],
           "labels": [T("pushed through at {v:.1f} m/s", v=0.1), T("pushed through at {v:.1f} m/s", v=0.3),
                      T("pushed through at {v:.1f} m/s", v=1.0), T("dropped from {h} cm", h="10"),
                      T("dropped from {h} cm", h="20")],
           "sets": {"motion": ["push", "push", "push", "drop", "drop"], "v": [0.1, 0.3, 1.0, 0.3, 0.3],
                    "h": [0.10, 0.10, 0.10, 0.10, 0.20]}, "default": "p03"}
_RING = _sel("rg", T("Ring"), ["closed", "cut"], [T("the closed ring"), T("the cut ring")], "ring", "closed")
_RMOVE = _sel("rm", T("The magnet"), ["in", "out"], [T("pushed into the ring"), T("pulled out of the ring")],
              "ring_move", "in")
_TUBE = _sel("tb", T("Tube"), list(TUBE_TEXT), list(TUBE_TEXT.values()), "tube", "cu10")
# the magnet first, Ø10 × 20 by default: a sweep of the first control (a student's, the framework's browser test's) and a
# switch of the tube then meet built set-ups only (the Ø12 magnet does not pass the 15 × 1.5 tube)
_MAG = _sel("mg", T("Magnet"), list(MAG_TEXT), list(MAG_TEXT.values()), "magnet", "d10x20")
_GCOIL = _sel("gc", T("Coil"), ["562_13", "562_15"], [COIL_TEXT["562_13"], COIL_TEXT["562_15"]], "gen_coil", "562_15")
_LOAD = _sel("ld", T("Load"), ["open", "r10", "short"],
             [T("open (the scope and the 87V's volts)"), T("10 Ω and the 87V's mA input"),
              T("shorted through the 87V's A input")], "load", "open")
_GROUND = _sel("gr", T("Scope's ground clip"), ["t1", "t2"], [T("on terminal 1"), T("on terminal 2")], "ground", "t1")

INSTRUMENTS = {
    "turns": {"kind": "readout", "label": T("The coil's label: its turns"), "unit": "", "division": 1, "error": 0,
              "reads": "N", "error_note": T("LD prints the number of turns")},
    "speed": {"kind": "readout", "label": T("The hand's speed"), "unit": "m/s", "division": 0.01, "error": 0,
              "reads": "v_set", "error_note": T("the bench moves the magnet at the set speed (an idealisation)")},
    # the 87V on its mA input (part 1: the coil closed through it) and on its volts (part 2: across the open coil)
    "am_now": {"kind": "readout", "label": T("87V: the display"), "unit": "mA", "division": 0.01, "sigma": "D_err",
               "reads": "D", "error_note": T("the manual's accuracy of the reading; the display's last update (four a "
                                             "second)")},
    "am_max": {"kind": "readout", "label": T("87V MIN MAX: MAX"), "unit": "mA", "division": 0.01, "sigma": "Dmax_err",
               "reads": "Dmax", "error_note": T("the manual's accuracy; the largest display response since the start "
                                                "(100 ms to 80 %)")},
    "am_min": {"kind": "readout", "label": T("87V MIN MAX: MIN"), "unit": "mA", "division": 0.01, "sigma": "Dmin_err",
               "reads": "Dmin", "error_note": T("the manual's accuracy; the smallest display response since the start "
                                                "(100 ms to 80 %)")},
    "pk_max": {"kind": "readout", "label": T("87V Peak MIN MAX: MAX"), "unit": "mA", "division": 0.01,
               "sigma": "Pmax_err", "reads": "Pmax",
               "error_note": T("±100 counts; extremes lasting longer than 250 µs")},
    "pk_min": {"kind": "readout", "label": T("87V Peak MIN MAX: MIN"), "unit": "mA", "division": 0.01,
               "sigma": "Pmin_err", "reads": "Pmin",
               "error_note": T("±100 counts; extremes lasting longer than 250 µs")},
    "vm_max": {"kind": "readout", "label": T("87V MIN MAX: MAX"), "unit": "V", "division": 0.001, "sigma": "Dmax_err",
               "reads": "Dmax", "error_note": T("the manual's accuracy; the largest display response since the start "
                                                "(100 ms to 80 %)")},
    "sc_max": {"kind": "readout", "label": T("Scope: Max of CH1"), "unit": "V", "division": 0.0001,
               "sigma": "Vmax_err", "reads": "Vmax",
               "error_note": T("±(3 % of the reading + 0.1 division + 1 mV), the manual's")},
    "sc_min": {"kind": "readout", "label": T("Scope: Min of CH1"), "unit": "V", "division": 0.0001,
               "sigma": "Vmin_err", "reads": "Vmin",
               "error_note": T("±(3 % of the reading + 0.1 division + 1 mV), the manual's")},
    "sc_pos": {"kind": "readout", "label": T("Saved record: area above zero"), "unit": "mV·s", "division": 0.01,
               "sigma": "Spos_err", "reads": "Spos",
               "error_note": T("the scope's ±3 % gain; the record's 2500 points summed by trapezoids")},
    "sc_neg": {"kind": "readout", "label": T("Saved record: area below zero"), "unit": "mV·s", "division": 0.01,
               "sigma": "Sneg_err", "reads": "Sneg",
               "error_note": T("the scope's ±3 % gain; the record's 2500 points summed by trapezoids")},
    "rule_h": {"kind": "readout", "label": T("Ruler: the magnet's centre above the coil's centre"), "unit": "cm",
               "division": 0.1, "error": 0.05, "reads": "h_rel"},
    "gates": {"kind": "readout", "label": T("Light gates: the time between them"), "unit": "s", "division": 0.001,
              "error": 0.001, "reads": "gate", "error_note": T("the timer counts whole milliseconds")},
    "rule_len": {"kind": "readout", "label": T("Ruler: the distance between the gates"), "unit": "m", "division": 0.001,
               "error": 0.0005, "reads": "L_g"},
    "balance": {"kind": "readout", "label": T("Balance: the magnet"), "unit": "g", "division": 0.001, "error": 0.001,
                "reads": "m_g"},
    "cal_d": {"kind": "readout", "label": T("Calipers: the magnet's diameter"), "unit": "mm", "division": 0.01,
              "error": 0.1, "reads": "d_mm", "error_note": T("the seller's tolerance ±0.1 mm")},
    "cal_l": {"kind": "readout", "label": T("Calipers: the magnet's length"), "unit": "mm", "division": 0.01,
              "error": 0.1, "reads": "l_mm", "error_note": T("the seller's tolerance ±0.1 mm")},
    "cal_b": {"kind": "readout", "label": T("Calipers: the tube's bore"), "unit": "mm", "division": 0.01,
              "error": 0.05, "reads": "bore"},
    "cal_w": {"kind": "readout", "label": T("Calipers: the tube's wall"), "unit": "mm", "division": 0.01,
              "error": 0.05, "reads": "wall"},
    "sheet_br": {"kind": "readout", "label": T("Seller's sheet: the magnet's remanence"), "unit": "T",
                 "division": 0.01, "error": 0.02, "reads": "Br",
                 "error_note": T("N42: 1.29–1.33 T over two sellers' sheets")},
    "sheet_s": {"kind": "readout", "label": T("Sheet: the tube's conductivity"), "unit": "MS/m", "division": 0.01,
                "sigma": "sigma_err", "reads": "sigma",
                "error_note": T("half the sheets' band (copper 43–49.3, aluminium 31–38 MS/m)")},
}

# The texts of STEPS and WORKSHEET (titles, goals, hints, the FRP names, the task sheet's goal, bench, procedure, record
# and variants) and their translations in locales/ are Site Materials: CC BY-NC-SA 4.0 (LICENSE.md §1 item 8, §9). The
# code and the other data around them stay under LicenseRef-lfphys-Research-1.0.
G_TXT = f"{kit.G:.4f}"
STEPS = [
    {"id": "direction", "title": T("Value and direction of the induced current"),
     "goal": T("Push the magnet into a coil and pull it out, with either pole toward the coil, slowly and fast, through "
               "each of LD's coils closed by the 87V's mA input. Read the current's largest value and its sign on the "
               "87V and on the scope across the meter, and find what they depend on."),
     "hint": T("the 87V's display follows a change within about 0.1 s: watch its MIN MAX and its Peak MIN MAX; the "
               "scope's sign depends on which terminal its ground clip is on; the 87V's red lead is on terminal 2"),
     "preset": "lab_dir", "fixed": {"circuit": "closed"},
     "controls": [_COIL3, _sel("dr", T("The magnet"), ["in", "out"], [T("pushed into the coil"),
                                                                     T("pulled out of the coil")], "motion", "in"),
                  _POLE, {"param": "v", "values": [0.1, 1.0], "default": 0.1}, _GROUND],
     "fps": 15, "stop": {"events": {"end": 1}, "after_s": 0.0, "max_world_s": 6.0},
     "quantize": {"scope.s": "u16:col"},
     "instruments": ["turns", "speed", "am_now", "am_max", "am_min", "pk_max", "pk_min", "sc_max", "sc_min"],
     "columns": [{"id": "N", "label": T("N, turns"), "from": "turns"},
                 {"id": "vh", "label": T("v, m/s"), "from": "speed"},
                 {"id": "Imax", "label": T("MIN MAX: MAX, mA"), "from": "am_max"},
                 {"id": "Imin", "label": T("MIN MAX: MIN, mA"), "from": "am_min"},
                 {"id": "Pmax", "label": T("Peak MAX, mA"), "from": "pk_max"},
                 {"id": "Pmin", "label": T("Peak MIN, mA"), "from": "pk_min"},
                 {"id": "Vmax", "label": T("scope Max, V"), "from": "sc_max"},
                 {"id": "Vmin", "label": T("scope Min, V"), "from": "sc_min"}],
     # (the set-up it opens on, the north pole pushed in, drives a negative current: its reading is the MIN)
     "plot": {"x": "N", "y": "Pmin", "fit": "line", "fits": ["line0", "line"]},
     "readouts": ["I", "D", "Dmax", "Dmin", "Pmax", "Pmin", "Vmax", "Vmin"]},
    {"id": "rate", "title": T("EMF and the rate of change of flux"),
     "goal": T("Push the magnet through each open coil at six speeds and read the EMF's largest value on the scope; "
               "read the areas of the two lobes of the saved record and the 87V's MIN MAX. Find how the peak and the "
               "areas depend on the speed and on the coil."),
     "hint": T("the peak is the EMF at the moment the flux changes fastest; a lobe's area is the change of the flux "
               "linkage N ΔΦ; the 87V's MIN MAX shows its slow display's largest response, not the peak"),
     "preset": "lab_rate", "fixed": {"circuit": "open", "motion": "push", "pole": "N"},
     "controls": [{"param": "v", "values": [0.1, 0.2, 0.3, 0.5, 0.7, 1.0], "default": 0.3}, _COIL3],
     "fps": 15, "stop": {"events": {"end": 1}, "after_s": 0.0, "max_world_s": 6.0},
     "quantize": {"scope.s": "u16:col"},
     "instruments": ["speed", "turns", "sc_max", "sc_min", "sc_pos", "sc_neg", "vm_max"],
     "columns": [{"id": "vh", "label": T("v, m/s"), "from": "speed"},
                 {"id": "N", "label": T("N, turns"), "from": "turns"},
                 {"id": "Vmax", "label": T("scope Max, V"), "from": "sc_max"},
                 {"id": "Vmin", "label": T("scope Min, V"), "from": "sc_min"},
                 {"id": "Sp", "label": T("area above zero, mV·s"), "from": "sc_pos"},
                 {"id": "Sn", "label": T("area below zero, mV·s"), "from": "sc_neg"},
                 {"id": "Um", "label": T("87V MIN MAX: MAX, V"), "from": "vm_max"},
                 {"id": "share", "label": T("87V MAX / scope Max"), "expr": "Um / Vmax"}],
     "plot": {"x": "vh", "y": "Vmax", "fit": "line0", "fits": ["line0", "line", "quadratic"]},
     "laws": [{"x": "vh", "y": "Vmax", "model": "line0", "quantity": "slope",
               "label": T("slope of the peak against the speed: {c}", c=COIL_TEXT[c]), "unit": T("V·s/m"),
               "reference": f"slope_{c}"} for c in kit.COIL_IDS],
     "readouts": ["emf", "Vmax", "Spos", "Sneg", "Dmax"]},
    {"id": "drop", "title": T("The magnet dropped through the coil"),
     "goal": T("Drop the magnet through each open coil from five heights above its centre and read the two lobes of "
               "the scope's trace: their peaks and their areas. Find why the lobes differ."),
     "hint": T("the magnet speeds up as it falls: it leaves the coil faster than it entered; from a low height it "
               "starts inside the coil's field"),
     "preset": "lab_drop", "fixed": {"circuit": "open", "motion": "drop", "pole": "N"},
     "controls": [{"param": "h", "values": [0.05, 0.10, 0.15, 0.20, 0.25], "default": 0.10}, _COIL3],
     "fps": 15, "stop": {"events": {"end": 1}, "after_s": 0.0, "max_world_s": 2.0},
     "quantize": {"scope.s": "u16:col"},
     "instruments": ["rule_h", "turns", "sc_max", "sc_min", "sc_pos", "sc_neg"],
     "columns": [{"id": "hh", "label": T("h, cm"), "from": "rule_h"},
                 {"id": "N", "label": T("N, turns"), "from": "turns"},
                 {"id": "Vmax", "label": T("scope Max, V"), "from": "sc_max"},
                 {"id": "Vmin", "label": T("scope Min, V"), "from": "sc_min"},
                 {"id": "Sp", "label": T("area above zero, mV·s"), "from": "sc_pos"},
                 {"id": "Sn", "label": T("area below zero, mV·s"), "from": "sc_neg"},
                 {"id": "ratio", "label": T("−Min/Max"), "expr": "-Vmin / Vmax"},
                 {"id": "sr", "label": T("−area below / area above"), "expr": "-Sn / Sp"}],
     "plot": {"x": "hh", "y": "ratio", "fit": "line", "fits": ["line", "quadratic"]},
     "readouts": ["emf", "Vmax", "Vmin", "v"]},
    {"id": "braking", "title": T("Magnetic braking"),
     "goal": T("Drop each magnet through each tube and read the time between the light gates at its ends; find the "
               "speed of the fall, and compare it with the dipole formula and with free fall."),
     "hint": T("in a metal tube the magnet falls at a constant speed from about 3 cm below its top (0.1–0.2 s); the dipole "
               "formula treats the magnet as a point; the magnet passes the top gate already moving"),
     "atlas": "pipe",
     "instruments": ["gates", "rule_len", "balance", "cal_d", "cal_l", "cal_b", "cal_w", "sheet_br", "sheet_s"],
     "columns": [{"id": "tg", "label": T("t, s"), "from": "gates"},
                 {"id": "Lg", "label": T("L, m"), "from": "rule_len"},
                 {"id": "m", "label": T("m, g"), "from": "balance"},
                 {"id": "d", "label": T("d, mm"), "from": "cal_d"},
                 {"id": "l", "label": T("l, mm"), "from": "cal_l"},
                 {"id": "b", "label": T("bore, mm"), "from": "cal_b"},
                 {"id": "w", "label": T("wall, mm"), "from": "cal_w"},
                 {"id": "Br", "label": T("B_r, T"), "from": "sheet_br"},
                 {"id": "sg", "label": T("σ, MS/m"), "from": "sheet_s"},
                 {"id": "vf", "label": T("v = L/t, cm/s"), "expr": "100 * Lg / tg"},
                 {"id": "x", "label": T("σ·w, MS/m·mm"), "expr": "sg * w"},
                 {"id": "iv", "label": T("1/v, s/cm"), "expr": "1 / vf"},
                 {"id": "vd", "label": T("dipole formula, cm/s"),
                  "expr": f"100 * m / 1000 * {G_TXT} * 1024 * ((b + w) / 2000)^4 / (45 * Br^2 * (pi * d^2 * l / 4 * "
                          "1e-9)^2 * sg * 1e6 * w / 1000)"},
                 {"id": "tf", "label": T("free fall over L from rest, s"), "expr": f"sqrt(2 * Lg / {G_TXT})"}],
     "plot": {"x": "x", "y": "iv", "fit": "line0", "fits": ["line0", "line"]},
     "readouts": ["h", "v", "gate", "Q"]},
]

#: the task sheet: what the bench is, one suggested procedure, what to record and hand in (no questions, no answers)
WORKSHEET = {
    "frp": [
        {"system": "FRP-OOO-2025-base", "programme": T("Russian federal programme, basic level, grades 7–9 (2025)"),
         "grade": 8, "kind": "lab", "part": "direction",
         "name": T("“Experiments on electromagnetic induction: investigating the changes of the value and the "
                   "direction of the induced current”")},
        {"system": "FRP-SOO-2025-base", "programme": T("Russian federal programme, basic level, grades 10–11 (2025)"),
         "grade": 11, "kind": "lab", "part": "rate", "name": T("“Investigating electromagnetic induction”")},
        {"system": "FRP-SOO-2025-base", "programme": T("Russian federal programme, basic level, grades 10–11 (2025)"),
         "grade": 11, "kind": "demonstration", "part": "rate",
         "name": T("“The dependence of the induced EMF on the rate of change of the magnetic flux”")},
    ],
    "goal": T("Study electromagnetic induction on a bench: what the induced current's value and direction depend on, "
              "how the EMF follows the rate of change of the flux, and how the induced currents brake a falling "
              "magnet."),
    "bench": [
        T("Parts 1–3: a NdFeB magnet Ø15 × 30 mm (N42), LD's coils 562 13, 562 14 and 562 15, a Fluke 87V multimeter "
          "and a Tektronix TDS2002B oscilloscope with a 10X probe; the magnet moved along the coil's axis at a set "
          "speed or dropped through the coil held upright."),
        T("Part 4: copper tubes 15 × 1.0 and 15 × 1.5 mm, an aluminium tube 15 × 1.0 mm and an acrylic tube 22 × 16 "
          "mm, each 1 m long and upright, light gates at its ends; magnets Ø12 × 12 and Ø10 × 20 mm; a balance, "
          "calipers and the sellers' sheets."),
    ],
    "procedure": [
        T("Part 1: for each coil, push the magnet into it and pull it out, each pole toward it, slowly and fast; "
          "record the 87V's MIN MAX, its Peak MIN MAX and the scope's Max and Min."),
        T("Part 2: push the magnet through each open coil at six speeds; plot the scope's Max against the speed and "
          "compare the lobes' areas."),
        T("Part 3: drop the magnet from five heights; compare the two lobes' peaks and areas."),
        T("Part 4: drop each magnet through each tube; find the speed from the gates' time and compare it with the "
          "dipole formula and with free fall."),
    ],
    "record": [
        T("the table of each part with every reading and its error"),
        T("each plot with its fit: the model, the points used, the parameters with their errors"),
        T("your conclusion for each part: what the measurements show, and how the ways of reading and processing "
          "them differ"),
    ],
    "record_rows": 12,
    "variants": [
        {"id": "grade8", "grade": 8, "label": T("Grade 8: the direction of the induced current"),
         "steps": ["direction"], "values": {"direction": {"cl": "562_15", "v": 0.1}},
         "text": {"goal": T("Find how the direction of the current in a coil depends on the pole of the magnet and on "
                            "whether it is pushed in or pulled out."),
                  "procedure": [T("Push the magnet slowly into LD's coil 562 15 and pull it out, first with its north "
                                  "pole toward the coil, then with its south pole; record the sign of the 87V's Peak "
                                  "MAX and MIN.")],
                  "record": [T("the table of the four cases with the readings"),
                             T("your conclusion: what changes the current's direction?")]}},
        {"id": "rate11", "grade": 11, "label": T("Grade 11: the EMF and the rate of change of flux"),
         "steps": ["rate"], "values": {"rate": {"cl": "562_15"}},
         "text": {"goal": T("Find how the peak EMF of LD's coil 562 15 depends on the magnet's speed, and what stays "
                            "the same.")}},
        {"id": "braking11", "grade": 11, "label": T("Grade 11: magnetic braking"),
         "steps": ["braking"],
         "text": {"goal": T("Compare the falls of a magnet through copper, aluminium and acrylic tubes.")}},
    ],
}

#: the Watch captions' numbers, computed by the worlds (tests/test_s31_induction.py checks them against the worlds)
WATCH = {"faraday": {"peak": 0.4107, "area": 72.51, "dpsi": 72.49, "disp": 81, "closed_peak": 36.31, "heat": 3.560},
         "slow_fall": {"free": 0.401, "copper": 18.69, "v": 5.30, "ratio": 47}}

VIZ = {
    "id": "s31_induction",
    "title": T("Electromagnetic induction: Faraday's experiments, Lenz's rule, the generator"),
    "summary": T("A magnet moved through LD's coils, Lenz's rings on their bar, a magnet falling slowly through a "
                 "copper tube and a magnet spun before a coil: the EMF, the current, the meters' readings and the "
                 "braking force computed from the magnet's field."),
    "purpose": T("The school laboratory work on a computed bench: the value and direction of the induced current, the "
                 "EMF and the rate of change of flux, magnetic braking; the teacher judges the results."),
    "version": "1.0",
    "schema": SCHEMA,
    "simulation": Simulation,
    "audience": "school",
    "section": "electromagnetism",
    "ui": "school",
    "teaser": T("A magnet takes nineteen seconds to fall through a metre of copper tube."),
    "curriculum": [{"system": "FRP-OOO-2025-base", "grade": 8}, {"system": "FRP-SOO-2025-base", "grade": 11},
                   {"system": "AP2", "unit": 12}, {"system": "IB-2025", "topic": "D.4"},
                   {"system": "AQA-7408", "section": "3.7.5.4"}],
    # mutual (design §1.1, §9 Q7): the coil of the oscillating circuit; the damped swing
    "related": ["s46_oscillating_circuit", "s12_oscillations", "s29_magnetic_field", "s30_ampere_force"],
    "recordings": [
        {"id": "faraday", "preset": "faraday", "seconds": 20, "fps": 20, "speed": 0.5, "seed": 1, "poster": 4,
         "quantize": {"scope.s": "u16:col"},
         "script": [{"at": 10.0, "cmd": "new_world", "args": {"preset": "faraday", "params": {"circuit": "closed"}}},
                    {"at": 10.0, "cmd": "speed", "args": {"value": 0.5}}],
         "captions": [
             {"at": 0.0, "text": T("The magnet is pushed into LD's coil 562 15 at 0.3 m/s and pulled out again; the "
                                   "scope and the 87V's volts are across the coil."), "hold": 2.0},
             {"at": 2.0, "text": T("The EMF reaches {p:.4f} V as the magnet enters and reverses as it leaves; each "
                                   "lobe of the saved record has the area {a:.2f} mV·s: the change of the flux "
                                   "linkage, {d:.2f} mWb, within the record's sampling.",
                                   p=WATCH["faraday"]["peak"], a=WATCH["faraday"]["area"], d=WATCH["faraday"]["dpsi"])},
             {"at": 6.0, "text": T("The 87V's display is slow: its largest response is {d:d} % of the peak.",
                                   d=WATCH["faraday"]["disp"])},
             {"at": 10.0, "text": T("Now the 87V's mA input closes the coil: {i:.2f} mA flows, its force opposes the "
                                    "hand, and the hand's work, {q:.3f} mJ, becomes heat in the coil and the meter.",
                                    i=WATCH["faraday"]["closed_peak"], q=WATCH["faraday"]["heat"]), "hold": 2.0}]},
        {"id": "slow_fall", "preset": "slow_fall", "seconds": 24, "fps": 20, "speed": 0.05, "seed": 1, "poster": 20,
         "script": [{"at": 12.0, "cmd": "speed", "args": {"value": 1.6}}],
         "captions": [
             {"at": 0.0, "text": T("Two equal magnets Ø12 × 12 mm are released, one above a copper tube, the other "
                                   "above an acrylic tube, each 1 m long."), "hold": 2.0},
             {"at": 4.0, "text": T("In the acrylic tube it falls freely: {t:.3f} s between the gates.",
                                   t=WATCH["slow_fall"]["free"])},
             {"at": 13.0, "text": T("In the copper tube the currents it drives round the wall brake it: it falls at "
                                    "{v:.2f} cm/s and takes {t:.2f} s, {r:d} times longer.",
                                    v=WATCH["slow_fall"]["v"], t=WATCH["slow_fall"]["copper"],
                                    r=WATCH["slow_fall"]["ratio"])}]},
    ],
    "screens": [
        {"id": "watch", "kind": "watch", "recording": "faraday", "more": ["slow_fall"]},
        {"id": "coil", "kind": "explore", "label": T("Magnet and coil"), "preset": "coil", "fixed": {},
         "controls": [_COIL3, _MOTION, _POLE, _CIRC],
         "acts": "next", "time": "flight", "fps": 15, "speed": "world",
         "stop": {"events": {"end": 1}, "after_s": 0.0, "max_world_s": 6.0},
         "quantize": {"scope.s": "u16:col"}, "traces": 0, "overlays": [],
         "readouts": ["lobe1", "z", "emf", "I", "D", "Spos", "Sneg", "Q"]},
        {"id": "rings", "kind": "explore", "label": T("Lenz's rings"), "preset": "rings", "fixed": {},
         "controls": [_RING, _RMOVE, {"param": "ring_v", "values": [0.2, 1.0], "default": 1.0}],
         "acts": "next", "time": "flight", "fps": 20, "speed": "world",
         "stop": {"events": {"end": 1}, "after_s": 0.0, "max_world_s": 12.0},
         "traces": 0, "overlays": [], "readouts": ["a_stop", "alpha", "omega", "i", "y", "torque", "Wh", "Qr", "Ek"]},
        {"id": "pipe", "kind": "explore", "label": T("Pipe"), "preset": "pipe", "fixed": {"compare": "none"},
         "controls": [_MAG, _TUBE],
         "acts": "next", "time": "flight", "fps": 10, "speed": "world",
         "stop": {"events": {"gate_bottom": 1}, "after_s": 0.3, "max_world_s": 20.0},
         "traces": 0, "overlays": [], "readouts": ["gate", "h", "v", "Q"]},
        {"id": "generator", "kind": "explore", "label": T("Generator"), "preset": "generator", "fixed": {},
         "controls": [_GCOIL, {"param": "rate", "values": [5.0, 10.0, 20.0], "default": 10.0}, _LOAD],
         "acts": "next", "time": "flight", "fps": 15, "speed": "world",
         "stop": {"events": {"end": 1}, "after_s": 0.0, "max_world_s": 1.0},
         "quantize": {"scope.s": "u16:col"}, "traces": 0, "overlays": [],
         "readouts": ["tq_mean", "P", "emf", "I", "D", "D_err"]},
        {"id": "lab", "kind": "lab", "instruments": INSTRUMENTS, "steps": STEPS, "worksheet": WORKSHEET},
    ],
}
