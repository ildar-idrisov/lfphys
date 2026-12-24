# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S08: simple machines: the lever, pulleys and the inclined plane (school, FRP grades 7, 9 and 10; AB4 design
``lfphys/sources/explore_AB4_2026-12-19_design.md`` §4.3, step W08).

What the run computes (README.md of this folder has the model in full), on the engine's
``lfphys.core.mechanics.rigid`` with the dynamometers of ``lfphys.theories.models.instruments_mechanical`` and the
friction of ``lfphys.core.data_friction`` (``engine/kit.py`` names the parts, ``engine/worlds.py`` runs them):

* 3B Scientific's lever (1 m, 0.458 kg, 21 holes) on its ball bearing in the middle hole or in the last one, a load of
  50 g weights hung from a hole and the school dynamometer 5 N holding the arm level, pulled up at an angle: the moments
  of the load, of the arm's own weight and of the pull, and the band of pulls the bearing holds;
* LD's 50 mm pulleys as a fixed pulley, a movable one or a 2 + 2 block and tackle (drawn as one movable block of two
  sheaves under one fixed block): every segment's tension with the pulleys' weight and their axles' friction, the
  holding band, the efficiency and the energy ledger;
* PASCO's block dragged up a board through the school dynamometer 4 N at 5 cm/s: the start's jump and the stick–slip
  through the dynamometer's own spring, the mean pull and the efficiency.

The screens: Watch («Pulled up the incline»: the block on wood at 30°, then on felt), Explore «Lever», «Pulleys»
(static) and «Incline» (time), and Lab work in three parts, nothing hidden and nothing judged, with a task sheet the
teacher may change. No law parameter (school).
"""

from __future__ import annotations

from lfviz.params import Param, Schema
from lfviz.sim import Simulation as BaseSimulation

from lfphys.i18n import T

from .engine import kit
from .engine.worlds import InclineWorld, LeverWorld, PulleyWorld

WORLDS = {"lever": LeverWorld, "pulleys": PulleyWorld, "incline": InclineWorld}
PIVOT_LABELS = {"centre": T("the middle hole"), "end": T("the last hole")}
MACHINE_LABELS = {"fixed": T("fixed pulley"), "movable": T("movable pulley"), "tackle": T("block and tackle 2 + 2")}
SURFACE_LABELS = {"wood": T("wood on wood"), "felt": T("wood on felt")}
ZERO_LABELS = {"used": T("zeroed as it is used"), "hanging": T("zeroed hanging")}

SCHEMA = Schema([
    Param("bench", T("Bench"), "select", "incline",
          options=[("lever", T("the lever")), ("pulleys", T("pulleys")), ("incline", T("the inclined plane"))]),
    Param("pivot", T("The ball bearing's hole"), "select", "centre", options=list(PIVOT_LABELS.items()),
          show_if={"bench": ["lever"]},
          help=T("3B's lever arm turns on a ball bearing fastened in its middle hole (a two-arm lever) or in its last "
                 "hole (a one-arm lever: the arm's own weight then has a moment).")),
    Param("arm_m", T("Load's arm from the pivot"), "float", 0.2, unit=T("m"), min=0.05, max=0.95,
          show_if={"bench": ["lever"]}, help=T("The load hangs from a hole this far from the pivot (holes 50 mm "
                                               "apart).")),
    Param("load_g", T("The load"), "float", 100.0, unit=T("g"), min=50.0, max=600.0, show_if={"bench": ["lever", "pulleys"]},
          help=T("Weights of 50 g (the lever's set) or of 100 g (the pulleys').")),
    Param("phi_deg", T("Dynamometer's angle from the vertical"), "float", 0.0, unit="°", min=0.0, max=45.0,
          show_if={"bench": ["lever"]}),
    Param("positions", T("Positions"), "select", "one",
          options=[("one", T("one set-up")), ("angles", T("the dynamometer's angles 0–40°")),
                   ("lift", T("the load's rise 2–10 cm"))], show_if={"bench": ["lever", "pulleys"]}),
    Param("machine", T("Pulleys"), "select", "movable", options=list(MACHINE_LABELS.items()),
          show_if={"bench": ["pulleys"]}),
    Param("pulley_g", T("Each pulley's mass"), "float", 50.0, unit=T("g"), min=0.0, max=100.0,
          show_if={"bench": ["pulleys"]},
          help=T("LD prints no mass of its pulley 340 911: the bench takes 20 or 50 g each with its share of the "
                 "bridge and the hook, of it the turning sheave 10 g (assumed, 5–20 g) and the rest the frame.")),
    Param("zero", T("The dynamometer"), "select", "used", options=list(ZERO_LABELS.items()),
          show_if={"bench": ["pulleys", "incline"]},
          help=T("Its zero set with nothing on the hook, held as it is then used, or hanging (the habit).")),
    Param("angle_deg", T("Board's angle"), "float", 30.0, unit="°", min=0.0, max=60.0, show_if={"bench": ["incline"]}),
    Param("surface", T("Surfaces"), "select", "wood", options=list(SURFACE_LABELS.items()),
          show_if={"bench": ["incline"]}),
    Param("block_load_g", T("Loads on the block"), "float", 0.0, unit=T("g"), min=0.0, max=300.0,
          show_if={"bench": ["incline"]}),
    Param("speed_cm_s", T("Hand's speed"), "float", 5.0, unit=T("cm/s"), min=2.0, max=10.0,
          show_if={"bench": ["incline"]}),
    Param("t_end", T("Duration"), "float", 10.0, unit=T("s"), min=2.0, max=10.0, show_if={"bench": ["incline"]}),
], presets={
    "lever": {"label": T("The lever: 100 g at 0.2 m, the pivot in the middle"),
              "params": {"bench": "lever", "pivot": "centre", "arm_m": 0.2, "load_g": 100.0, "phi_deg": 0.0}},
    "lab_lever": {"label": T("The equilibrium of a lever"),
                  "params": {"bench": "lever", "pivot": "centre", "arm_m": 0.2, "load_g": 100.0,
                             "positions": "angles"}},
    "pulleys": {"label": T("A movable pulley lifting 100 g"),
                "params": {"bench": "pulleys", "machine": "movable", "load_g": 100.0, "pulley_g": 50.0}},
    "lab_pulleys": {"label": T("Work with pulleys"),
                    "params": {"bench": "pulleys", "machine": "movable", "load_g": 100.0, "pulley_g": 50.0,
                               "positions": "lift"}},
    "incline": {"label": T("The block dragged up a board at 30°"),
                "params": {"bench": "incline", "angle_deg": 30.0, "surface": "wood", "block_load_g": 0.0}},
    "watch": {"label": T("Pulled up the incline: wood on wood"),
              "params": {"bench": "incline", "angle_deg": 30.0, "surface": "wood", "block_load_g": 0.0,
                         "zero": "hanging"}},
    "watch_felt": {"label": T("Pulled up the incline: wood on felt"),
                   "params": {"bench": "incline", "angle_deg": 30.0, "surface": "felt", "block_load_g": 0.0,
                              "zero": "hanging"}},
    "lab_incline": {"label": T("The efficiency of an incline"),
                    "params": {"bench": "incline", "angle_deg": 30.0, "surface": "wood", "block_load_g": 0.0,
                               "zero": "hanging"}},
})


class Simulation(BaseSimulation):
    """Dispatches to the bench's world (RULES.md §10, «A different simulation per set-up»)."""
    default_speed = 1.0

    def __new__(cls, params=None, seed=1, emit=None):
        if cls is Simulation and isinstance(params, dict):
            return WORLDS[params.get("bench", "incline")](params, seed, emit)
        return super().__new__(cls)

    @classmethod
    def check_params(cls, params):
        return None

    @classmethod
    def lab_reference(cls, step_id, fixed, values, reference=None):
        """The world's computed values for the lab steps' laws (the drawer's «Computed for this bench»; data, never set
        beside the student's fit)."""
        return lab_reference(step_id, fixed, values, reference)


def lab_reference(step_id, fixed, values, reference=None):
    if step_id == "lever" and reference == "slope_one":
        p = kit.lever_pull("centre", 0.2, 0.1, 0.0)
        return {"value": 1.0, "unit": "", "label": T("slope of F·l against W·a: the rule of moments"),
                "how": T("the closed form F·l = W·a + M·g·d of a lever at rest (the moments about the pivot), held "
                         "vertically; the bearing's friction moves F by ±{b:.4f} N at the middle hole (a band of "
                         "pulls, τ₀ = {t:.3g} N·m assumed), far below a division", b=p["cf_band"], t=kit.TAU0[0]),
                "kind": "closed form"}
    if step_id == "lever" and reference == "bar_end":
        p = kit.lever_pull("end", 0.2, 0.1, 0.0)
        return {"value": p["moment_bar"], "unit": T("N·m"),
                "label": T("intercept of F·l against W·a: the arm's own moment, the bearing in the last hole"),
                "how": T("M·g·d with M = 0.458 kg (3B's sheet: «4.49 N») and d = 0.5 m from the last hole to the "
                         "arm's middle: {m:.4f} N·m; with the bearing in the middle hole the intercept is 0",
                         m=p["moment_bar"]),
                "kind": "closed form"}
    raise ValueError(T("no law {ref} for the step {step}", ref=str(reference), step=step_id))


# --- the screens ------------------------------------------------------------------------------------------------------
def _sel(cid, label, values, labels, param, default):
    return {"id": cid, "label": label, "values": [str(v) for v in values], "labels": labels,
            "sets": {param: list(values)}, "default": str(default)}


_PIVOT = _sel("pv", T("The ball bearing's hole"), list(PIVOT_LABELS), list(PIVOT_LABELS.values()), "pivot", "centre")
_MACHINE = _sel("mc", T("Pulleys"), list(MACHINE_LABELS), list(MACHINE_LABELS.values()), "machine", "movable")
_SURFACE = _sel("sf", T("Surfaces"), list(SURFACE_LABELS), list(SURFACE_LABELS.values()), "surface", "wood")
_ZERO = _sel("zr", T("The dynamometer"), ["hanging", "used"], [ZERO_LABELS["hanging"], ZERO_LABELS["used"]], "zero",
             "hanging")
ARMS = [0.1, 0.15, 0.2, 0.25, 0.3, 0.4]
# the arms, the weights and the loads are selects (compound controls): a load hangs at a hole (50 mm apart) and is a
# whole number of weights, so no value between them exists on the bench (as S32's catalogue parts)
_ARM = _sel("ar", T("Load's arm from the pivot"), ARMS, [T("{a:.2f} m", a=a) for a in ARMS], "arm_m", 0.2)


def _weights(cid, label, grams, piece, default):
    return _sel(cid, label, [float(g) for g in grams],
                [T("no load") if g == 0 else T("{n} × {m} g", n=int(round(g / piece)), m=piece) for g in grams],
                {"ld": "load_g", "lp": "load_g", "lb": "block_load_g"}[cid], float(default))


_LEVER_LOAD_X = _weights("ld", T("The load"), [100, 200], 50, 100)
_LEVER_LOAD_L = _weights("ld", T("The load"), [50, 100, 150, 200], 50, 100)
#: FIPI's kit has three loads of (100 ± 2) g (review R-W08 F-15: no fourth)
_PULLEY_LOAD = _weights("lp", T("The load"), [100, 200, 300], 100, 100)
_BLOCK_LOAD = _weights("lb", T("Loads on the block"), [0, 100, 200], 100, 0)
_STATIC = {"frame_dt": 1.0, "stop": {"world_s": 1.0}}
_INCLINE_CLOCK = {"frame_dt": 0.04, "stop": {"world_s": 10.0}, "quantize": {"trace.s": "u16:col"}}

INSTRUMENTS = {
    "arm_scale": {"kind": "readout", "label": T("Lever's scale: the load's hole from the pivot"), "unit": "m",
                  "division": 0.01, "error": 0.0, "reads": "arm",
                  "error_note": T("the holes are 50 mm apart as printed: the load hangs at a hole's centre")},
    "dyn_arm": {"kind": "readout", "label": T("Lever's scale: the dynamometer's hole from the pivot"), "unit": "m",
                "division": 0.01, "error": 0.0, "reads": "l_dyn",
                "error_note": T("the holes are 50 mm apart as printed: the hook is in a hole's centre")},
    "weights": {"kind": "readout", "label": T("Weights: their marked mass"), "unit": "g", "division": 1, "error": 0.0,
                "reads": "m_load", "error_note": T("the set's pieces as marked (their makers print no tolerance)")},
    "dyn": {"kind": "readout", "label": T("Dynamometer"), "unit": "N", "division": 0.1, "error": 0.1, "reads": "F",
            "error_note": T("±0.05 N (the school dynamometer) plus half a division")},
    "protractor": {"kind": "readout", "label": T("Protractor: the dynamometer's angle from the vertical"), "unit": "°",
                   "division": 5, "error": 2.5, "reads": "phi"},
    "ruler_h": {"kind": "readout", "label": T("Ruler: the load's rise"), "unit": "m", "division": 0.001,
                "error": 0.0005, "reads": "h"},
    "ruler_s": {"kind": "readout", "label": T("Ruler: the hand's travel"), "unit": "m", "division": 0.001,
                "error": 0.0005, "reads": "s"},
    "dyn_max": {"kind": "readout", "label": T("Dynamometer: the highest it showed (the jerk at the start)"),
                "unit": "N", "division": 0.1, "error": 0.1, "reads": "F_max",
                "error_note": T("±0.05 N (the school dynamometer) plus half a division")},
    "dyn_mid": {"kind": "readout", "label": T("Dynamometer: the middle of its swing over the last second"),
                "unit": "N", "division": 0.1, "error": 0.1, "reads": "F_mid",
                "error_note": T("±0.05 N (the school dynamometer) plus half a division")},
    "dyn_w": {"kind": "readout", "label": T("Dynamometer zeroed hanging, the block hung on it: its weight"), "unit": "N",
              "division": 0.1, "error": 0.1, "reads": "W",
              "error_note": T("±0.05 N (the school dynamometer) plus half a division; the block weighed with the zero "
                              "set hanging, whatever zero the drag then uses")},
    "tape_s": {"kind": "readout", "label": T("Ruler along the board: the block's travel"), "unit": "m",
               "division": 0.001, "error": 0.0005, "reads": "s"},
    "tape_h": {"kind": "readout", "label": T("Ruler upright: the block's rise"), "unit": "m", "division": 0.001,
               "error": 0.0005, "reads": "h"},
    "tape_board": {"kind": "readout", "label": T("Tape: the board's length"), "unit": "m", "division": 0.001,
               "error": 0.0005, "reads": "L"},
    "tape_end": {"kind": "readout", "label": T("Tape: the board's upper end above the table"), "unit": "m",
               "division": 0.001, "error": 0.0005, "reads": "H_end"},
}

# The texts of STEPS and WORKSHEET (titles, goals, hints, the FRP names, the task sheet's goal, bench, procedure, record
# and variants) and their translations in locales/ are Site Materials: CC BY-NC-SA 4.0 (LICENSE.md §1 item 8, §9). The
# code and the other data around them stay under LicenseRef-lfphys-Research-1.0.
STEPS = [
    {"id": "lever", "title": T("Equilibrium of a lever"),
     "goal": T("Hang a load from a hole of the lever and hold the arm level with the dynamometer at its right end. "
               "Read the pull for each load and arm, with the bearing in the middle hole and in the last one, and with "
               "the dynamometer held upright and at an angle; compare the moments F·l and W·a."),
     "hint": T("the moment is the force times the distance from the pivot to the force's line: held at an angle the "
               "dynamometer's arm is l·cos φ; with the bearing in the last hole the arm's own weight (0.458 kg) acts at "
               "its middle; the bearing holds the arm over a narrow band of pulls"),
     "preset": "lab_lever", "fixed": {"positions": "angles"},
     "controls": [_ARM, _LEVER_LOAD_L, _PIVOT],
     "time": "axis", "axis": {"label": T("Dynamometer's angle"), "unit": T("°"), "measurable": "phi"},
     "stop": {"frames": "all"},
     "instruments": ["arm_scale", "dyn_arm", "weights", "dyn", "protractor"],
     "columns": [{"id": "a", "label": T("a (load), m"), "from": "arm_scale"},
                 {"id": "l", "label": T("l (dynamometer), m"), "from": "dyn_arm"},
                 {"id": "m", "label": T("m, g"), "from": "weights"},
                 {"id": "F", "label": T("F, N"), "from": "dyn"},
                 {"id": "phi", "label": T("φ, °"), "from": "protractor"},
                 {"id": "W", "label": T("W = m·g, N"), "expr": f"m * {kit.G:.5f} / 1000"},
                 {"id": "MW", "label": T("W·a, N·m"), "expr": "W * a"},
                 {"id": "MF", "label": T("F·l, N·m"), "expr": "F * l"},
                 {"id": "MFc", "label": T("F·l·cos φ, N·m"), "expr": "F * l * cosd(phi)"}],
     "plot": {"x": "MW", "y": "MF", "fit": "line", "fits": ["line0", "line"]},
     "laws": [{"x": "MW", "y": "MF", "model": "line", "quantity": "slope",
               "label": T("slope of F·l against W·a: the rule of moments"), "unit": "", "reference": "slope_one"},
              {"x": "MW", "y": "MF", "model": "line", "quantity": "intercept",
               "label": T("intercept of F·l against W·a: the arm's own moment, the bearing in the last hole"),
               "unit": T("N·m"), "reference": "bar_end"}],
     "readouts": ["F", "F_pull", "F_naive", "M_load", "M_bar", "phi"]},
    {"id": "pulleys", "title": T("Work with pulleys"),
     "goal": T("Lift the load slowly with a fixed pulley, a movable one and the block and tackle; at each rise read "
               "the load's rise h, the hand's travel s and the dynamometer's pull F, and compare the work F·s with "
               "W·h."),
     "hint": T("a movable pulley halves the pull only if it weighs nothing and turns freely: its own weight is lifted "
               "too; pulled down over a fixed pulley the dynamometer hangs hook upwards, so set its zero as it is "
               "held; efficiency W·h/(F·s)"),
     "preset": "lab_pulleys", "fixed": {"positions": "lift"},
     "controls": [_PULLEY_LOAD, _MACHINE, {"param": "pulley_g", "values": [20.0, 50.0], "default": 50.0}, _ZERO],
     "time": "axis", "axis": {"label": T("Load's rise"), "unit": T("m"), "measurable": "h"},
     "stop": {"frames": "all"},
     "instruments": ["weights", "ruler_h", "ruler_s", "dyn"],
     "columns": [{"id": "m", "label": T("m, g"), "from": "weights"},
                 {"id": "h", "label": T("h, m"), "from": "ruler_h"},
                 {"id": "s", "label": T("s, m"), "from": "ruler_s"},
                 {"id": "F", "label": T("F, N"), "from": "dyn"},
                 {"id": "W", "label": T("W = m·g, N"), "expr": f"m * {kit.G:.5f} / 1000"},
                 {"id": "Au", "label": T("W·h, J"), "expr": "W * h"},
                 {"id": "Ah", "label": T("F·s, J"), "expr": "F * s"},
                 {"id": "eta", "label": T("η = W·h/(F·s), %"), "expr": "100 * Au / Ah"},
                 {"id": "n", "label": T("s/h"), "expr": "s / h"}],
     "plot": {"x": "Au", "y": "Ah", "fit": "line", "fits": ["line0", "line"]},
     "readouts": ["F", "F_pull", "F_ideal", "eta", "lost_block", "lost_axle"]},
    {"id": "incline", "title": T("Efficiency of an incline"),
     "goal": T("Weigh the block (the dynamometer zeroed hanging), drag it up the board through the dynamometer, read "
               "the pull, the block's travel and its rise, and find the efficiency W·h/(F·l) at each angle, on wood and "
               "on felt."),
     "hint": T("the pointer jerks up as the block starts and then wavers: the jerk is static friction, the middle of "
               "the swing the sliding friction; set the zero as the dynamometer is held, along the board; h and l are "
               "the block's rise and its travel, not the board's upper end above the table and its length"),
     "preset": "lab_incline", "fixed": {},
     "controls": [{"param": "angle_deg", "values": [10.0, 20.0, 30.0, 45.0], "default": 30.0}, _SURFACE, _ZERO,
                  _BLOCK_LOAD],
     **_INCLINE_CLOCK,
     "instruments": ["dyn_w", "dyn_max", "dyn_mid", "tape_s", "tape_h", "tape_board", "tape_end"],
     "columns": [{"id": "W", "label": T("W, N"), "from": "dyn_w"},
                 {"id": "Fx", "label": T("F (jerk), N"), "from": "dyn_max"},
                 {"id": "Fm", "label": T("F (middle), N"), "from": "dyn_mid"},
                 {"id": "l", "label": T("l (block's travel), m"), "from": "tape_s"},
                 {"id": "h", "label": T("h (block's rise), m"), "from": "tape_h"},
                 {"id": "L", "label": T("L (board), m"), "from": "tape_board"},
                 {"id": "H", "label": T("H (board's end), m"), "from": "tape_end"},
                 {"id": "eta", "label": T("η = W·h/(F·l), %"), "expr": "100 * W * h / (Fm * l)"},
                 {"id": "eta_b", "label": T("η = W·H/(F·L), %"), "expr": "100 * W * H / (Fm * L)"},
                 {"id": "sa", "label": T("h/l"), "expr": "h / l"}],
     "plot": {"x": "sa", "y": "eta", "fit": "line", "fits": ["line", "quadratic"]},
     "readouts": ["F", "F_start", "F_peak", "F_mean", "F_mean_zh", "eta", "eta_start"]},
]

#: the task sheet: what the bench is, one suggested procedure, what to record and hand in (no questions, no answers)
_OOO = T("Russian federal programme, basic level, grades 7–9 (2025)")
_SOO = T("Russian federal programme, basic level, grades 10–11 (2025)")
WORKSHEET = {
    "frp": [
        {"system": "FRP-OOO-2025-base", "programme": _OOO, "grade": 7, "kind": "lab", "part": "lever",
         "name": T("“Investigating the conditions of a lever's equilibrium”")},
        {"system": "FRP-OOO-2025-base", "programme": _OOO, "grade": 7, "kind": "lab", "part": "incline",
         "name": T("“Measuring the efficiency of an inclined plane”")},
        {"system": "FRP-OOO-2025-base", "programme": _OOO, "grade": 9, "kind": "lab", "part": "pulleys",
         "name": T("“Determining the work of the elastic force when a load is lifted with a fixed and a movable "
                   "pulley”")},
        {"system": "FRP-SOO-2025-base", "programme": _SOO, "grade": 10, "kind": "lab", "part": "lever",
         "name": T("“Investigating the conditions of equilibrium of a rigid body with an axis of rotation”")},
    ],
    "goal": T("Study the simple machines: when a lever is in equilibrium, what a pulley gains in force and loses in "
              "travel, and how much of the work an incline returns."),
    "bench": [
        T("Part 1: 3B Scientific's lever (1 m, 0.458 kg, 21 holes 50 mm apart) on a ball bearing in its middle hole or "
          "its last one, 50 g weights, the school dynamometer 5 N (division 0.1 N) and a protractor."),
        T("Part 2: LD's 50 mm pulleys as a fixed pulley, a movable one or a 2 + 2 block and tackle (each pulley 20 or "
          "50 g: LD prints no mass), loads of 100 g, the dynamometer 5 N and two rulers."),
        T("Part 3: PASCO's wooden block (110 g, felt on two sides) and loads of 100 g on a 1 m board at 10–45°, wood or "
          "a felt strip, the school dynamometer 4 N pulled along the board at 5 cm/s, a ruler and a tape."),
    ],
    "procedure": [
        T("Part 1: for each load and hole hold the arm level with the dynamometer upright and read it; repeat with the "
          "bearing in the last hole and with the dynamometer at an angle; plot F·l against W·a."),
        T("Part 2: for each machine and load lift the load slowly, read h, s and F at several rises, and compute the "
          "work done and the efficiency."),
        T("Part 3: weigh the block with the dynamometer zeroed hanging, set its zero for the drag, drag the block up "
          "the board, read the dynamometer's middle, the block's travel and its rise; compute η at each angle on each "
          "surface."),
    ],
    "record": [
        T("the table of each part with every reading and its error"),
        T("each plot with its fit: the model, the points used, the parameters with their errors"),
        T("the moments' balance, each machine's gain in force and its efficiency, the incline's efficiency, with "
          "their errors"),
        T("your conclusion for each part: what the measurements show, and how the ways of reading and processing "
          "them differ"),
    ],
    "record_rows": 20,
    "variants": [
        {"id": "lever7", "grade": 7, "label": T("Grade 7: the rule of the lever"),
         "steps": ["lever"], "values": {"lever": {"pv": "centre", "ld": "100.0"}},
         "text": {"goal": T("With the bearing in the middle hole and the dynamometer upright, find how the pull that "
                            "holds the lever level depends on the load's arm.")}},
        {"id": "incline7", "grade": 7, "label": T("Grade 7: the efficiency of an incline"),
         "steps": ["incline"], "values": {"incline": {"sf": "wood", "zr": "used"}},
         "text": {"goal": T("Find the efficiency of the board at four angles with the block on wood.")}},
        {"id": "pulleys9", "grade": 9, "label": T("Grade 9: work with a fixed and a movable pulley"),
         "steps": ["pulleys"], "values": {"pulleys": {"zr": "used"}},
         "text": {"goal": T("Compare the work of the dynamometer's pull with the work that lifts the load, with a fixed "
                            "and with a movable pulley.")}},
        {"id": "rigid10", "grade": 10, "label": T("Grade 10: a body with an axis and its own weight"),
         "steps": ["lever"], "values": {"lever": {"pv": "end"}},
         "text": {"goal": T("With the bearing in the lever's last hole, find the arm's own moment from the readings "
                            "and compare it with its weight times the distance to its middle.")}},
    ],
}

#: the Watch captions' numbers, computed by the recordings (tests/test_s08_simple_machines.py checks them against the
#: worlds run at the captions' moments): 110 g on a board at 30°, the school 4 N zeroed hanging, held along the board.
#: The efficiencies are quoted as the instruments read (review R-W08 F-3): the dynamometer to its division 0.1 N (the
#: middle of the swing over the last second «mid_read», the start's «start_read», the block's weight «W_read»; h/l =
#: sin 30° exactly), the unrounded values only beside them («mean», «F_start», «eta», «eta_start»), labelled
WATCH = {"wood": {"t_slip": 0.262, "F_start": 0.77, "F_peak": 0.81, "jump": 0.046, "rel": 6, "lo": 0.51, "hi": 0.81,
                  "period": 0.36, "mean": 0.66, "eta": 81.2, "eta_used": 77.3, "eta_start": 70.4, "low_by": 0.034,
                  "W_read": 1.1, "mid_read": 0.7, "start_read": 0.8, "eta_read": 78.6, "eta_start_read": 68.8,
                  "mid_used_read": 0.7, "low_div": 0.34, "mean3": 0.664, "start3": 0.767},
         "felt": {"t_slip": 0.271, "F_start": 0.78, "F_peak": 0.84, "jump": 0.061, "mean": 0.71, "eta": 75.9,
                  "eta_used": 72.4, "mid_read": 0.7, "eta_read": 78.6, "mean3": 0.711}}

VIZ = {
    "id": "s08_simple_machines",
    "title": T("Simple machines: the lever, pulleys and the inclined plane"),
    "summary": T("A lever on a ball bearing, pulleys with their own weight and friction, a block dragged up a board "
                 "through a dynamometer: the moments with the arm's own weight, the work a pulley saves and costs, the "
                 "start's jerk and the efficiency of an incline."),
    "purpose": T("The school laboratory work on a computed bench: the equilibrium of a lever, work with pulleys, the "
                 "efficiency of an incline; the teacher judges the results."),
    "version": "1.0",
    "schema": SCHEMA,
    "simulation": Simulation,
    "audience": "school",
    "section": "mechanics",
    "ui": "school",
    "teaser": T("The dynamometer jerks up as the block starts, then wavers as it sticks and slips."),
    "curriculum": [{"system": "FRP-OOO-2025-base", "grade": 7}, {"system": "FRP-OOO-2025-base", "grade": 9},
                   {"system": "FRP-SOO-2025-base", "grade": 10}, {"system": "AP1", "unit": 5},
                   {"system": "AP1", "unit": 6}, {"system": "IB-2025", "topic": "A.4"},
                   {"system": "AQA-7408", "section": "3.4.1.2"}],
    "related": [],
    "recordings": [
        {"id": "pulled", "preset": "watch", "seconds": 20, "fps": 25, "speed": 0.5, "seed": 1, "poster": 3,
         "quantize": {"trace.s": "u16:col"},
         "captions": [
             {"at": 0.0, "text": T("A hand drags PASCO's 110 g block up a board at 30° through the school dynamometer "
                                   "4 N, at 5 cm/s; the dynamometer was zeroed hanging. Slow motion: half speed."),
              "hold": 2.0},
             {"at": 0.6, "text": T("The block holds until the spring's pull reaches static friction's limit: at "
                                   "{t:.2f} s the dynamometer shows {f:.2f} N, then jerks up to {p:.2f} N (+{d:.3f} N, "
                                   "{r:d} %) while the block gets going.", t=WATCH["wood"]["t_slip"],
                                   f=WATCH["wood"]["F_start"], p=WATCH["wood"]["F_peak"], d=WATCH["wood"]["jump"],
                                   r=WATCH["wood"]["rel"]), "hold": 3.0},
             {"at": 4.0, "text": T("Then it sticks and slips: the pointer swings between {a:.2f} and {b:.2f} N every "
                                   "{T:.2f} s, about {m:.2f} N in the middle — sliding friction.",
                                   a=WATCH["wood"]["lo"], b=WATCH["wood"]["hi"], T=WATCH["wood"]["period"],
                                   m=WATCH["wood"]["mean"])},
             {"at": 11.0, "text": T("Read to its division the middle of the swing is {m:.1f} N and the start {f:.1f} N: "
                                    "with W = {W:.1f} N and h/l = sin 30° the efficiency W·h/(F·l) comes out {e:.1f} % "
                                    "and {s:.1f} % (unrounded, {mu:.3f} N and {fu:.3f} N give {eu:.1f} % and "
                                    "{su:.1f} %). Zeroed hanging and held along the board it reads {lo:.3f} N low, "
                                    "{q:.2f} of a division: zeroed along the board the middle still reads {mz:.1f} N "
                                    "(unrounded {u:.1f} %).",
                                    m=WATCH["wood"]["mid_read"], f=WATCH["wood"]["start_read"],
                                    W=WATCH["wood"]["W_read"], e=WATCH["wood"]["eta_read"],
                                    s=WATCH["wood"]["eta_start_read"], mu=WATCH["wood"]["mean3"],
                                    fu=WATCH["wood"]["start3"], eu=WATCH["wood"]["eta"], su=WATCH["wood"]["eta_start"],
                                    lo=WATCH["wood"]["low_by"], q=WATCH["wood"]["low_div"],
                                    mz=WATCH["wood"]["mid_used_read"], u=WATCH["wood"]["eta_used"])}]},
        {"id": "pulled_felt", "preset": "watch_felt", "seconds": 20, "fps": 25, "speed": 0.5, "seed": 1, "poster": 3,
         "quantize": {"trace.s": "u16:col"},
         "captions": [
             {"at": 0.0, "text": T("The same block on a felt strip: felt is the rougher, static and sliding."),
              "hold": 2.0},
             {"at": 0.6, "text": T("It starts at {t:.2f} s at {f:.2f} N and jerks up to {p:.2f} N (+{d:.3f} N); the "
                                   "swing's middle is about {m:.2f} N.", t=WATCH["felt"]["t_slip"],
                                   f=WATCH["felt"]["F_start"], p=WATCH["felt"]["F_peak"], d=WATCH["felt"]["jump"],
                                   m=WATCH["felt"]["mean"]), "hold": 3.0},
             {"at": 11.0, "text": T("Read to its division the middle is again {m:.1f} N, so the efficiency comes out "
                                    "{e:.1f} % as on wood: with the 110 g block alone the dynamometer's 0.1 N does not "
                                    "tell felt from wood. Unrounded, the middle {mu:.3f} N against wood's {mw:.3f} N "
                                    "gives {eu:.1f} % against {ew:.1f} % ({u:.1f} % zeroed along the board): the "
                                    "rougher surface takes more of the hand's work.", m=WATCH["felt"]["mid_read"],
                                    e=WATCH["felt"]["eta_read"], mu=WATCH["felt"]["mean3"], mw=WATCH["wood"]["mean3"],
                                    eu=WATCH["felt"]["eta"], ew=WATCH["wood"]["eta"], u=WATCH["felt"]["eta_used"])}]},
    ],
    "screens": [
        {"id": "watch", "kind": "watch", "recording": "pulled", "more": ["pulled_felt"]},
        {"id": "lever", "kind": "explore", "label": T("Lever"), "preset": "lever", "fixed": {"phi_deg": 0.0},
         "controls": [_ARM, _LEVER_LOAD_X, _PIVOT],
         "acts": "now", "time": "none", **_STATIC, "traces": 0, "overlays": [],
         "readouts": ["F_div", "F_pull", "F_lo", "F_hi", "F_naive", "M_load", "M_bar"]},
        {"id": "pulleys", "kind": "explore", "label": T("Pulleys"), "preset": "pulleys", "fixed": {"zero": "used"},
         "controls": [_PULLEY_LOAD, _MACHINE, {"param": "pulley_g", "values": [20.0, 50.0], "default": 50.0}],
         "acts": "now", "time": "none", **_STATIC, "traces": 0, "overlays": [],
         "readouts": ["F_div", "F_pull", "F_ideal", "F_massless", "hold_lo", "hold_hi", "eta", "lost_block",
                      "lost_axle"]},
        {"id": "incline", "kind": "explore", "label": T("Incline"), "preset": "incline", "fixed": {"zero": "used"},
         "controls": [{"param": "angle_deg", "values": [10.0, 20.0, 30.0, 45.0], "default": 30.0}, _SURFACE,
                      _BLOCK_LOAD],
         "acts": "next", "time": "flight", **_INCLINE_CLOCK, "speed": 1.0, "traces": 1, "overlays": ["plot"],
         "readouts": ["F_start", "F", "F_peak", "F_mean", "eta", "eta_start", "s"]},
        {"id": "lab", "kind": "lab", "instruments": INSTRUMENTS, "steps": STEPS, "worksheet": WORKSHEET},
    ],
}

