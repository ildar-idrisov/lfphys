# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S12: the pendulum and the spring: damping, forced oscillations, resonance (school, FRP grades 9 and 11; AB4 design
``lfphys/sources/explore_AB4_2026-12-19_design.md`` §2.2 with the integrator's decision on the forced oscillations,
step W12).

What the run computes (README.md of this folder has the model in full), on the engine's
``lfphys.core.mechanics.oscillators`` (``engine/kit.py`` names the parts, ``engine/worlds.py`` runs them):

* a bob on a thread (a steel or a wooden ball of 25.4 mm, LD's ball 346 39 of 60 mm) released from rest: its swing as a
  rigid body about the pivot with the air's buoyancy, the air it carries along, its drag by the measured sphere curve and
  the thread's drag element by element, at the WGS 84 gravity of the bench's place; the light gate's periods, the
  amplitude at each turning point, the energy lost to each drag;
* a mass on one of LD's helical springs (352 10, 352 07, 352 08), pulled down and released: the coil's own modes with
  its own mass (from k and its size; LD's measuring example shows no initial tension), the maker's max. load and a
  closing coil (an open coil's zero tension) refused;
* LD 352 07 with 100 g and a damping disc (10 cm in air or 5 cm in water) driven by a motor's eccentric: the steady
  state at each frequency (an axis over the drive's frequency), and in time the swing building up from rest.

The forced oscillations deviate from the design (the integrator's decision of 2026-12-19 on E-OSC's open item 1): with
a 10 cm disc in air, drives of 2–10 mm would swing the end by 207–462 mm, while every coil of the hanging spring stays
open only below about 98 mm; the bench drives the same spring with the disc in air at 0.05–0.2 mm and with the 5 cm
disc deep in water at up to 10 mm, so that the resonance's sharpness against the damping is the lesson, and the larger
drives in air are refused with the engine's own reason (review R-S12 processed: the thread's mass, the coils' mass from
LD's own data, the stroboscope's frame, the disc's oscillating-flow band, the unbounded water).

The screens: Watch (``decay``: a steel and a wooden bob from 30°; ``amplitudes``: one bob from 5°, 45° and 90°;
``resonance``: the motor switched on below, at and above the resonance), Explore «Pendulum» (time), «Spring» (time),
«Resonance» (an axis over the drive's frequency), and Lab work in four parts, nothing hidden and nothing judged, with a
task sheet the teacher may change. No law parameter (school).
"""

from __future__ import annotations

import math

import numpy as np
from lfviz.params import Param, Schema
from lfviz.sim import Simulation as BaseSimulation

from lfphys.i18n import T

from .engine import kit
from .engine.worlds import DrivenWorld, PendulumWorld, ResonanceWorld, SpringWorld

WORLDS = {"pendulum": PendulumWorld, "spring": SpringWorld, "resonance": ResonanceWorld, "driven": DrivenWorld}
BOB_LABELS = {"steel": T("steel ball 25.4 mm, 67.35 g"), "wood": T("wooden ball 25.4 mm, 6.0 g"),
              "ld": T("LD's ball 346 39: 60 mm, 0.8 kg")}
SPRING_LABELS = {"352_10": T("LD 352 10: 3 N/m, max. 2 N"), "352_07": T("LD 352 07: 10 N/m, max. 5 N"),
                 "352_08": T("LD 352 08: 25 N/m, max. 5 N")}
DAMPER_LABELS = {"air": T("a 10 cm disc in air"), "water": T("a 5 cm disc in water")}
PLACE_LABELS = {"moscow": T("Moscow, 55.75° N"), "nicosia": T("Nicosia, 35.17° N")}
G_MOSCOW = kit.g_at("moscow")
G_NICOSIA = kit.g_at("nicosia")

SCHEMA = Schema([
    Param("bench", T("Bench"), "select", "pendulum",
          options=[("pendulum", T("a pendulum")), ("spring", T("a mass on a spring")),
                   ("resonance", T("forced oscillations: the steady state at each frequency")),
                   ("driven", T("forced oscillations in time"))]),
    Param("bob", T("The bob"), "select", "steel", options=list(BOB_LABELS.items()), show_if={"bench": ["pendulum"]},
          help=T("A bearing ball of 1 inch (steel 7850 kg/m³), a wooden ball of the same size (700 kg/m³, an "
                 "assumption), or LD's ball 346 39 (60 mm, 0.8 kg as printed).")),
    Param("thread_m", T("Thread from the pivot to the knot"), "float", 1.0, unit=T("m"), min=0.1, max=3.0,
          show_if={"bench": ["pendulum"]},
          help=T("What a metre rule reads: the thread from the pivot to the knot at the bob's top. The length to the "
                 "bob's centre is this plus the bob's radius.")),
    Param("theta0", T("Release angle"), "float", 10.0, unit="°", min=1.0, max=90.0, show_if={"bench": ["pendulum"]},
          help=T("The bob is released from rest at this angle to the vertical.")),
    Param("compare", T("Side by side"), "select", "none",
          options=[("none", T("one pendulum")), ("bobs", T("a steel and a wooden bob")),
                   ("amplitudes", T("the same bob from 5°, 45° and 90°"))], show_if={"bench": ["pendulum"]}),
    Param("angle_error_deg", T("Setting error of the release angle (bound)"), "float", 0.0, unit="°", min=0.0,
          max=2.0, show_if={"bench": ["pendulum"]},
          help=T("A bob held by hand at a mark of the protractor is released within half a division of it: the real "
                 "angle is drawn within ± this bound for each set-up (seeded by the set-up) and shown in “How we "
                 "know this is right”. 0: exactly at the mark.")),
    Param("spring", T("Spring"), "select", "352_07", options=list(SPRING_LABELS.items()),
          show_if={"bench": ["spring"]},
          help=T("LD Didactic's helical springs with their printed stiffness, max. load, length and diameter; LD prints "
                 "neither their coils' own mass nor an initial tension: the masses follow from k and their size, and "
                 "LD's own measuring example shows no initial tension.")),
    Param("mass_g", T("Mass hung"), "float", 100.0, unit=T("g"), min=10.0, max=1000.0, show_if={"bench": ["spring"]}),
    Param("pull_cm", T("Pulled down by"), "float", 2.0, unit=T("cm"), min=0.1, max=20.0, show_if={"bench": ["spring"]},
          help=T("The mass is pulled down this far below its rest position and released.")),
    Param("damper", T("Damper"), "select", "water", options=list(DAMPER_LABELS.items()),
          show_if={"bench": ["resonance", "driven"]},
          help=T("A disc of 1 mm sheet under the 100 g on LD's spring 352 07: 10 cm across in air, or 5 cm across deep "
                 "in a wide tank of water (drawn cut off).")),
    Param("drive_mm", T("Drive's amplitude (the eccentric)"), "float", 5.0, unit=T("mm"), min=0.01, max=20.0,
          show_if={"bench": ["resonance", "driven"]},
          help=T("The motor's eccentric moves the spring's support up and down by this much.")),
    Param("f_Hz", T("Drive's frequency"), "float", 1.3, unit=T("Hz"), min=0.3, max=5.0, show_if={"bench": ["driven"]}),
    Param("place", T("Where the bench stands"), "select", "moscow", options=list(PLACE_LABELS.items()),
          help=T("At sea level: g is the WGS 84 normal gravity there (9.8157 m/s² in Moscow, 9.7975 m/s² in "
                 "Nicosia).")),
    Param("t_end", T("Duration"), "float", 60.0, unit=T("s"), min=1.0, max=300.0,
          show_if={"bench": ["pendulum", "spring", "driven"]}),
], presets={
    "pendulum": {"label": T("A steel bob on 1 m of thread, released from 10°"),
                 "params": {"bench": "pendulum", "bob": "steel", "thread_m": 1.0, "theta0": 10.0, "t_end": 60.0}},
    "decay": {"label": T("A steel and a wooden bob released from 30° side by side"),
              "params": {"bench": "pendulum", "compare": "bobs", "thread_m": 1.0, "theta0": 30.0, "t_end": 90.0}},
    "amplitudes": {"label": T("The same bob released from 5°, 45° and 90° side by side"),
                   "params": {"bench": "pendulum", "compare": "amplitudes", "bob": "steel", "thread_m": 1.0,
                              "t_end": 30.0}},
    "lab_length": {"label": T("The period and the length"),
                   "params": {"bench": "pendulum", "bob": "steel", "thread_m": 1.0, "theta0": 5.0, "t_end": 30.0,
                              "angle_error_deg": 0.5}},
    "lab_g": {"label": T("g from a pendulum"),
              "params": {"bench": "pendulum", "bob": "steel", "thread_m": 1.0, "theta0": 5.0, "t_end": 37.0,
                         "angle_error_deg": 0.5}},
    "spring": {"label": T("100 g on LD's spring 352 07, pulled down 2 cm"),
               "params": {"bench": "spring", "spring": "352_07", "mass_g": 100.0, "pull_cm": 2.0, "t_end": 20.0}},
    "spring_lab": {"label": T("The spring's k two ways"),
                   "params": {"bench": "spring", "spring": "352_07", "mass_g": 100.0, "pull_cm": 1.0, "t_end": 25.0}},
    "resonance": {"label": T("Forced oscillations: a sweep of the drive's frequency"),
                  "params": {"bench": "resonance", "damper": "water", "drive_mm": 5.0}},
    "driven": {"label": T("Forced oscillations in time"),
               "params": {"bench": "driven", "damper": "water", "drive_mm": 5.0, "f_Hz": 0.8, "t_end": 12.0}},
})


class Simulation(BaseSimulation):
    """Dispatches to the bench's world (RULES.md §10, «A different simulation per set-up»)."""
    default_speed = 1.0

    def __new__(cls, params=None, seed=1, emit=None):
        if cls is Simulation and isinstance(params, dict):
            return WORLDS[params.get("bench", "pendulum")](params, seed, emit)
        return super().__new__(cls)

    @classmethod
    def check_params(cls, params):
        return None

    @classmethod
    def lab_reference(cls, step_id, fixed, values, reference=None):
        """The world's computed values for the lab steps' laws (the drawer's «Computed for this bench»; data, never set
        beside the student's fit)."""
        return lab_reference(step_id, fixed, values, reference)


# --- the bench's computed values ----------------------------------------------------------------------------------------
def _ppm(bob_id: str, place: str, thread_m: float = 1.0) -> float:
    """The real bob's small-swing period against 2π√(l/g), ppm (closed forms of the engine's model): the bob's own size
    (l to its centre and its moment of inertia), the thread's own mass and the air (buoyancy and the air carried
    along)."""
    P = kit.pendulum(bob_id, thread_m, place, drag=False)
    return 1e6 * (P.T0 / P.T_simple - 1.0)


def lab_reference(step_id, fixed, values, reference=None):
    if step_id == "length" and reference == "two_pi_sqrt_g":
        g = G_MOSCOW
        P = kit.pendulum("steel", 1.0, "moscow", drag=False)
        amp = 100.0 * (P.period(30.0) / P.period(5.0) - 1.0)
        return {"value": 2 * math.pi / math.sqrt(g), "unit": T("s/√m"), "label": T("slope of T against √l: 2π/√g"),
                "how": T("the closed form T = 2π√(l/g) of a point bob in small swings, g = {g:.5f} m/s² (WGS 84, "
                         "Moscow); this bench's bobs swing slower by {s:.0f} ppm (steel) and {w:.0f} ppm (wood) at 1 m "
                         "(the bob's size, the thread's own mass and the air), and from 30° by {a:.2f} % (2K(m)/π at "
                         "the release)", g=g, s=_ppm("steel", "moscow"), w=_ppm("wood", "moscow"), a=amp),
                "kind": "closed form"}
    if step_id == "g" and reference in ("four_pi2_g_moscow", "four_pi2_g_nicosia"):
        place = reference.rsplit("_", 1)[1]
        other = "nicosia" if place == "moscow" else "moscow"
        g = kit.g_at(place)
        return {"value": 4 * math.pi ** 2 / g, "unit": T("s²/m"),
                "label": T("slope of T² against l: 4π²/g in {p}", p=PLACE_LABELS[place]),
                "how": T("the closed form 4π²/g with g = {g:.5f} m/s² (WGS 84 at sea level; {o}: {go:.5f} m/s²); the "
                         "bobs' size, the thread's own mass and the air lengthen the period by {s:.0f} ppm (steel) and "
                         "{l:.0f} ppm (LD's ball) at 1 m, a 5° swing by 0.048 %", g=g, o=PLACE_LABELS[other],
                         go=kit.g_at(other), s=_ppm("steel", place), l=_ppm("ld", place)),
                "kind": "closed form"}
    if step_id == "spring" and reference and reference.startswith("k_"):
        sid = reference.split("_", 1)[1]
        c = kit.COILS[sid]
        if kit.SPRINGS[sid]["wound"] == "open":
            return {"value": kit.SPRINGS[sid]["k"], "unit": T("N/m"),
                    "label": T("slope of F against x: k of {s}", s=sid.replace("_", " ")),
                    "how": T("LD's printed k. An open coil (LD's photograph) has no initial tension: with x read from "
                             "the unloaded spring's end the line F(x) passes through the origin"),
                    "kind": "closed form"}
        return {"value": kit.SPRINGS[sid]["k"], "unit": T("N/m"),
                "label": T("slope of F against x: k of {s}", s=sid.replace("_", " ")),
                "how": T("LD's printed k. With x read from the unloaded spring's end and no initial tension (LD's "
                         "measuring example) the line F(x) passes through the origin; an initial tension F₀ below the "
                         "coil's weight m_s·g would move it by F₀²/(2·m_s·g): at most {i:.3f} N here (F₀ ≤ {f:.2f} N, "
                         "m_s = {m:.1f} g)", f=c["tension_band"][1], m=1e3 * c["mass"],
                         i=c["tension_band"][1] ** 2 / (2 * c["mass"] * G_MOSCOW)),
                "kind": "closed form"}
    if step_id == "spring" and reference == "t2_352_07":
        k, ms = kit.SPRINGS["352_07"]["k"], kit.COILS["352_07"]["mass"]
        dev = max(abs(kit.oscillator("352_07", m, "moscow").period / kit.oscillator("352_07", m, "moscow").period_rule
                      - 1.0) for m in (0.05, 0.3))
        return {"value": 4 * math.pi ** 2 / k, "unit": T("s²/kg"), "label": T("slope of T² against m: 4π²/k of {s}",
                                                                              s="352 07"),
                "how": T("the rule T² = 4π²(m + m_s/3)/k: slope 4π²/k = {s:.4f} s²/kg, intercept 4π²·m_s/(3k) = {i:.5f} "
                         "s² (m_s = {m:.1f} g, the coil's computed mass); the coil's exact fundamental differs from it "
                         "by at most {d:.1e}",
                         s=4 * math.pi ** 2 / k, i=4 * math.pi ** 2 * ms / (3 * k), m=1e3 * ms, d=dev),
                "kind": "closed form"}
    raise ValueError(T("no law {ref} for the step {step}", ref=str(reference), step=step_id))


# --- the screens ------------------------------------------------------------------------------------------------------
def _sel(cid, label, values, labels, param, default):
    return {"id": cid, "label": label, "values": [str(v) for v in values], "labels": labels,
            "sets": {param: list(values)}, "default": str(default)}


_BOB3 = _sel("bb", T("The bob"), list(BOB_LABELS), list(BOB_LABELS.values()), "bob", "steel")
_BOB2 = _sel("bb", T("The bob"), ["steel", "wood"], [BOB_LABELS["steel"], BOB_LABELS["wood"]], "bob", "steel")
_BOB2G = _sel("bb", T("The bob"), ["steel", "ld"], [BOB_LABELS["steel"], BOB_LABELS["ld"]], "bob", "steel")
_SPRING3 = _sel("sp", T("Spring"), list(SPRING_LABELS), list(SPRING_LABELS.values()), "spring", "352_07")
_DAMPER = _sel("dm", T("Damper"), list(DAMPER_LABELS), list(DAMPER_LABELS.values()), "damper", "water")
# the drives span 0.05–10 mm: a select of their values (on a slider's linear scale the four smallest would crowd)
_PLACE = _sel("pl", T("Where the bench stands"), list(PLACE_LABELS), list(PLACE_LABELS.values()), "place", "moscow")
DRIVES = [0.05, 0.1, 0.2, 0.5, 2.0, 5.0, 10.0]
# listed from the largest: a sweep of the drives (a student's, the framework's browser test's) then ends at the smallest,
# where the other damper (the disc in air) is built too
_DRIVE = _sel("dr", T("Drive's amplitude (the eccentric)"), DRIVES[::-1], [T("{y} mm", y=f"{y:g}") for y in DRIVES[::-1]],
              "drive_mm", 5.0)

# the stopwatch's error: Faux & Godolphin, Am. J. Phys. 87, 110 (2019), from 4304 timekeepers' reaction times: N(0.11,
# 0.07²) s each, so a start-and-stop interval scatters as N(0, 0.10²) s (as S03's, checked 2026-11-14)
INSTRUMENTS = {
    "rule": {"kind": "readout", "label": T("Metre rule: the thread from the pivot to the knot"), "unit": "m",
             "division": 0.001, "error": 0.0005, "reads": "control:thread_m"},
    "calipers": {"kind": "readout", "label": T("Calipers: the bob's diameter"), "unit": "mm", "division": 0.1,
                 "error": 0.05, "reads": "d_bob"},
    "protractor": {"kind": "readout", "label": T("Protractor at the pivot: the release mark"), "unit": "°",
                   "division": 1, "error": 0.5, "reads": "control:theta0",
                   "error_note": T("the bob, held by hand at a mark, is released within half a division of it")},
    "stopwatch": {"kind": "stopwatch", "label": T("Stopwatch (by hand)"), "unit": "s", "division": 0.01, "error": 0.1,
                  "manual": True, "error_note": T("your reaction: a start and a stop by hand scatter by about 0.1 s")},
    "gate": {"kind": "readout", "label": T("Light gate: the last full period"), "unit": "s", "division": 0.001,
             "error": 0.001, "reads": "T_gate", "error_note": T("the gate's timer counts whole milliseconds")},
    "balance": {"kind": "readout", "label": T("Balance: the mass hung"), "unit": "g", "division": 0.1, "error": 0.1,
                "reads": "m_load"},
    "balance_s": {"kind": "readout", "label": T("Balance: the spring itself"), "unit": "g", "division": 0.1,
                  "error": 0.1, "reads": "m_spring"},
    "rule_x": {"kind": "readout", "label": T("Ruler: the spring's stretch at rest, from its unloaded end"), "unit": "m",
               "division": 0.001, "error": 0.0005, "reads": "x_static"},
    "counter": {"kind": "readout", "label": T("Motor's frequency counter"), "unit": "Hz", "division": 0.0001,
                "error": 0.0001, "reads": "f"},
    "scale": {"kind": "readout", "label": T("Scale beside the mass: half of its swing, top to bottom"), "unit": "mm",
              "division": 1, "error": 0.5, "reads": "X"},
    "eccentric": {"kind": "readout", "label": T("Eccentric's throw"), "unit": "mm", "division": 0.01, "error": 0.0,
                  "reads": "control:drive_mm", "error_note": T("the eccentric is set at its throw exactly")},
}
LAB_P = {"frame_dt": 0.05, "quantize": {"swing.s": "u16:col"}}
L_COLS = [{"id": "L", "label": T("L (thread), m"), "from": "rule"},
          {"id": "d", "label": T("d (bob), mm"), "from": "calipers"}]
T_COLS = [{"id": "t", "label": T("t (stopwatch), s"), "from": "stopwatch"},
          {"id": "T10", "label": T("T = t/10, s"), "expr": "t / 10"},
          {"id": "T", "label": T("T (gate), s"), "from": "gate"},
          {"id": "l", "label": T("l = L + d/2, m"), "expr": "L + d / 2000"}]

# The texts of STEPS and WORKSHEET (titles, goals, hints, the FRP names, the task sheet's goal, bench, procedure, record
# and variants) and their translations in locales/ are Site Materials: CC BY-NC-SA 4.0 (LICENSE.md §1 item 8, §9). The
# code and the other data around them stay under LicenseRef-lfphys-Research-1.0.
STEPS = [
    {"id": "length", "title": T("The period and the length"),
     "goal": T("Hang the bob on a thread of each length, release it and time its swing: by hand over ten periods and "
               "with the light gate. Find how the period depends on the length, and whether it depends on the bob and "
               "on the release angle."),
     "hint": T("the metre rule reads the thread to the knot at the bob's top: the length of the pendulum is to the "
               "bob's centre; start the stopwatch at the release and count the returns, the release itself is not "
               "«one»; T against √l is a line through the origin"),
     "preset": "lab_length", "fixed": {"compare": "none", "t_end": 30.0, "angle_error_deg": 0.5},
     "controls": [{"param": "thread_m", "values": [0.2, 0.4, 0.6, 0.8, 1.0, 1.2], "default": 1.0}, _BOB2,
                  {"param": "theta0", "values": [5.0, 30.0], "default": 5.0}],
     **LAB_P, "stop": {"events": {"period": 12}, "after_s": 0.5, "max_world_s": 30.0},
     "instruments": ["rule", "calipers", "protractor", "stopwatch", "gate"],
     "columns": L_COLS + [{"id": "th", "label": T("θ₀, °"), "from": "protractor"}] + T_COLS +
                [{"id": "sl", "label": T("√l, √m"), "of": "l", "op": "sqrt"},
                 {"id": "T2", "label": T("T², s²"), "of": "T", "op": "square"}],
     "plot": {"x": "sl", "y": "T", "fit": "line0", "fits": ["line0", "line", "quadratic"]},
     "laws": [{"x": "sl", "y": "T", "model": "line0", "quantity": "slope", "label": T("slope of T against √l: 2π/√g"),
               "unit": T("s/√m"), "reference": "two_pi_sqrt_g"}],
     "readouts": ["T_gate", "amp", "n_gate"]},
    {"id": "g", "title": T("g from a pendulum"),
     "goal": T("Measure the period at six lengths from 0.25 m to 2 m with a small swing, plot T² against the length to "
               "the bob's centre and find g from the slope. The bench can stand in Moscow or in Nicosia."),
     "hint": T("T² = (4π²/g)·l: g = 4π²/slope; compare a line through the origin with a free line; the two places' g "
               "differ by 0.19 %"),
     "preset": "lab_g", "fixed": {"compare": "none", "t_end": 37.0, "angle_error_deg": 0.5, "theta0": 5.0},
     "controls": [{"param": "thread_m", "values": [0.25, 0.5, 0.75, 1.0, 1.5, 2.0], "default": 1.0}, _BOB2G, _PLACE],
     **LAB_P, "stop": {"events": {"period": 12}, "after_s": 0.5, "max_world_s": 37.0},
     "instruments": ["rule", "calipers", "stopwatch", "gate"],
     "columns": L_COLS + T_COLS + [{"id": "T2", "label": T("T², s²"), "of": "T", "op": "square"},
                                   {"id": "g", "label": T("g = 4π²·l/T², m/s²"), "expr": "4 * pi^2 * l / T2"}],
     "plot": {"x": "l", "y": "T2", "fit": "line", "fits": ["line0", "line"]},
     "laws": [{"x": "l", "y": "T2", "model": "line", "quantity": "slope",
               "label": T("slope of T² against l: 4π²/g in {p}", p=PLACE_LABELS["moscow"]), "unit": T("s²/m"),
               "reference": "four_pi2_g_moscow"},
              {"x": "l", "y": "T2", "model": "line", "quantity": "slope",
               "label": T("slope of T² against l: 4π²/g in {p}", p=PLACE_LABELS["nicosia"]), "unit": T("s²/m"),
               "reference": "four_pi2_g_nicosia"}],
     "readouts": ["T_gate", "amp", "n_gate"]},
    {"id": "spring", "title": T("The spring's k two ways"),
     "goal": T("Hang each mass on each spring: read the stretch at rest on the ruler, then pull the mass down 1 cm, "
               "release it and time the oscillation with the light gate. Find each spring's k from the stretch and "
               "from the period, and compare."),
     "hint": T("F = m·g; k from one load (F/x) is not the slope of F against x; in T² = 4π²·m/k the spring's own mass "
               "counts a third; a load above the spring's max. load is refused"),
     "preset": "spring_lab", "fixed": {"pull_cm": 1.0, "t_end": 25.0},
     # the mass first: a sweep of the first control (a student's, the framework's browser test's) varies the plots' x;
     # the springs from 352 07, so that the next one at the largest mass is built (352 10 refuses 250 and 300 g)
     "controls": [{"param": "mass_g", "values": [50.0, 100.0, 150.0, 200.0, 250.0, 300.0], "default": 100.0},
                  _sel("sp", T("Spring"), ["352_07", "352_08", "352_10"],
                       [SPRING_LABELS[k] for k in ("352_07", "352_08", "352_10")], "spring", "352_07")],
     "frame_dt": 1 / 30, "stop": {"events": {"period": 11}, "after_s": 0.3, "max_world_s": 25.0},
     "quantize": {"trace.s": "u16:col"},
     "instruments": ["balance", "balance_s", "rule_x", "gate", "stopwatch"],
     "columns": [{"id": "m", "label": T("m, g"), "from": "balance"},
                 {"id": "ms", "label": T("m_s (spring), g"), "from": "balance_s"},
                 {"id": "x", "label": T("x (stretch), m"), "from": "rule_x"},
                 {"id": "F", "label": T("F = m·g, N"), "expr": f"m * {G_MOSCOW:.5f} / 1000"},
                 {"id": "k1", "label": T("k = F/x, N/m"), "expr": "F / x"},
                 {"id": "T", "label": T("T (gate), s"), "from": "gate"},
                 {"id": "t", "label": T("t (stopwatch), s"), "from": "stopwatch"},
                 {"id": "mk", "label": T("m, kg"), "expr": "m / 1000"},
                 {"id": "T2", "label": T("T², s²"), "of": "T", "op": "square"},
                 {"id": "k2", "label": T("k = 4π²m/T², N/m"), "expr": "4 * pi^2 * mk / T2"},
                 {"id": "k3", "label": T("k = 4π²(m + m_s/3)/T², N/m"), "expr": "4 * pi^2 * (m + ms / 3) / 1000 / T2"}],
     "plot": {"x": "x", "y": "F", "fit": "line", "fits": ["line0", "line"]},
     "laws": [{"x": "x", "y": "F", "model": "line", "quantity": "slope", "label": T("slope of F against x: k of {s}",
                                                                                     s=s.replace("_", " ")),
               "unit": T("N/m"), "reference": f"k_{s}"} for s in kit.SPRING_IDS] +
             [{"x": "mk", "y": "T2", "model": "line", "quantity": "slope",
               "label": T("slope of T² against m: 4π²/k of {s}", s="352 07"), "unit": T("s²/kg"),
               "reference": "t2_352_07"}],
     "readouts": ["T_gate", "x_static", "n_gate"]},
    {"id": "resonance", "title": T("The resonance curve"),
     "goal": T("Drive the spring at each frequency the motor offers and read the swing's amplitude on the scale beside "
               "the mass; draw the resonance curve, find its peak and its width, with the disc in water and in air, "
               "at several drives."),
     "hint": T("in air the peak is a few millihertz wide: step through it slowly; Q = f / width at 1/√2 of the peak; "
               "a parabola through the rows near the top gives the peak's frequency as its vertex; a drive that would "
               "close the spring's coils is refused"),
     "atlas": "resonance",
     "instruments": ["counter", "scale", "eccentric"],
     "columns": [{"id": "f", "label": T("f, Hz"), "from": "counter"},
                 {"id": "X", "label": T("X, mm"), "from": "scale"},
                 {"id": "Y", "label": T("Y, mm"), "from": "eccentric"},
                 {"id": "r", "label": T("X/Y"), "expr": "X / Y"}],
     # no law: the plot's x is the axis (the drive's frequency); the resonance's frequency and Q by harmonic balance
     # are the screen's readouts
     # only a parabola (review R-S12, N-6): through the rows near the top its vertex is the peak's frequency; a line
     # through a resonance curve fits nothing the bench is about
     "plot": {"x": "f", "y": "X", "fit": "quadratic", "fits": ["quadratic"]},
     "readouts": ["f", "X", "lag"]},
]

#: the task sheet: what the bench is, one suggested procedure, what to record and hand in (no questions, no answers)
WORKSHEET = {
    "frp": [
        {"system": "FRP-OOO-2025-base", "programme": T("Russian federal programme, basic level, grades 7–9 (2025)"),
         "grade": 9, "kind": "lab", "part": "length",
         "name": T("“Determining the frequency and the period of a simple pendulum”")},
        {"system": "FRP-OOO-2025-base", "programme": T("Russian federal programme, basic level, grades 7–9 (2025)"),
         "grade": 9, "kind": "lab", "part": "length",
         "name": T("“Investigating how the period of a load hung on a thread depends on the thread's length”")},
        {"system": "FRP-OOO-2025-base", "programme": T("Russian federal programme, basic level, grades 7–9 (2025)"),
         "grade": 9, "kind": "lab", "part": "length",
         "name": T("“Checking that the period of a load hung on a thread does not depend on the load's mass”")},
        {"system": "FRP-OOO-2025-base", "programme": T("Russian federal programme, basic level, grades 7–9 (2025)"),
         "grade": 9, "kind": "lab", "part": "g", "name": T("“Measuring the acceleration of free fall”")},
        {"system": "FRP-OOO-2025-base", "programme": T("Russian federal programme, basic level, grades 7–9 (2025)"),
         "grade": 9, "kind": "lab", "part": "spring", "name": T("“Determining a spring's stiffness”")},
        {"system": "FRP-OOO-2025-base", "programme": T("Russian federal programme, basic level, grades 7–9 (2025)"),
         "grade": 9, "kind": "lab", "part": "spring",
         "name": T("“Investigating how the period of a spring pendulum depends on the load's mass”")},
        {"system": "FRP-SOO-2025-base", "programme": T("Russian federal programme, basic level, grades 10–11 (2025)"),
         "grade": 11, "kind": "lab", "part": "length",
         "name": T("“Investigating how the period of small oscillations of a load on a thread depends on the thread's "
                   "length and the load's mass”")},
        {"system": "FRP-SOO-2025-base", "programme": T("Russian federal programme, basic level, grades 10–11 (2025)"),
         "grade": 11, "kind": "demonstration", "part": "resonance", "name": T("“Observing resonance”")},
    ],
    "goal": T("Study a pendulum and a mass on a spring: what their periods depend on, how to find g and a spring's "
              "stiffness from them, and how a driven spring answers the drive's frequency."),
    "bench": [
        T("Parts 1 and 2: a bob on a 0.3 mm thread — a steel ball 25.4 mm (67.35 g), a wooden ball of that size (6.0 g) "
          "or LD's ball 346 39 (60 mm, 0.8 kg); a metre rule, calipers, a protractor, a stopwatch and a light gate under "
          "the pivot; in Moscow (g = 9.8157 m/s²) or Nicosia (9.7975 m/s²)."),
        T("Part 3: LD's springs 352 10, 352 07 and 352 08, slotted masses of 50–300 g, a balance, a ruler and a light "
          "gate; each spring's own mass is computed from its size (LD prints none), without an initial tension (LD's "
          "own measuring example)."),
        T("Part 4: LD 352 07 with 100 g and a disc (10 cm in air or 5 cm deep in a wide tank of water) on a support a "
          "motor's eccentric moves; the frequency counter and a scale beside the mass. A drive that would close the "
          "coils is refused."),
    ],
    "procedure": [
        T("Part 1: for each length release the bob from 5°, time ten returns by hand and read the gate; repeat with the "
          "wooden bob and from 30°; plot T against √l."),
        T("Part 2: plot T² against l to the bob's centre and find g = 4π²/slope, in Moscow and in Nicosia."),
        T("Part 3: read each spring's stretch and period for each mass; plot F = m·g against x and T² against m; "
          "compare the k's."),
        T("Part 4: step the frequency through the resonance, read the amplitude, plot X against f and find the peak "
          "and its width."),
    ],
    "record": [
        T("the table of each part with every reading and its error"),
        T("each plot with its fit: the model, the points used, the parameters with their errors"),
        T("g, each spring's k by each method and each resonance's frequency and width, with their errors"),
        T("your conclusion for each part: what the measurements show, and how the ways of processing them differ"),
    ],
    "record_rows": 24,
    "variants": [
        {"id": "grade9", "grade": 9, "label": T("Grade 9: the period of a pendulum and its length"),
         "steps": ["length"], "values": {"length": {"theta0": 5.0, "bb": "steel"}},
         "text": {"goal": T("Find how the period of a pendulum depends on the length of its thread, and check that it "
                            "does not depend on the bob."),
                  "procedure": [T("For each length, release the steel bob from 5° and time ten periods with the "
                                  "stopwatch; then do the same with the wooden bob. Plot T against l.")],
                  "record": [T("the table of lengths and periods with their errors"), T("the plot of T against l"),
                             T("your conclusion: how does T change when l is four times longer?")]}},
        {"id": "spring9", "grade": 9, "label": T("Grade 9: a spring's stiffness"),
         "steps": ["spring"], "values": {"spring": {"sp": "352_07"}},
         "text": {"goal": T("Find the stiffness of LD's spring 352 07 from its stretch, and check how the period of "
                            "the mass on it depends on the mass.")}},
        {"id": "resonance11", "grade": 11, "label": T("Grade 11: resonance and damping"),
         "steps": ["resonance"],
         "text": {"goal": T("Draw the resonance curve of the driven spring with the disc in water at two drives, and "
                            "with the disc in air; compare the peaks' heights and widths.")}},
    ],
}

#: the Watch captions' numbers, computed by the recordings (tests/test_s12_oscillations.py checks them against the built
#: recordings and, without recordings, against the worlds run at the captions' moments)
WATCH = {"decay": {"T1_s": 2.0532, "T1_w": 2.0511, "dT": 0.1, "Ts": 2.0182, "heavier": 11, "a_s": 24.8, "a_w": 8.0,
                   "T_w": 2.0211, "share": 41},
         "amplitudes": {"p5": 0.048, "p45": 3.96, "p90": 17.6},
         # (the swings at the recording's last frame of each 12 s world, 11.95 s: at 2.00 Hz it still beats, 3.7–4.2 mm
         # over the last 0.15 s round its steady 3.9 mm)
         "resonance": {"f": [0.8, 1.3, 2.0], "X": [8.2, 28.2, 3.8], "X_steady": [8.2, 28.2, 3.9], "lag": [2, 92, 178]}}

VIZ = {
    "id": "s12_oscillations",
    "title": T("The pendulum and the spring: damping, forced oscillations, resonance"),
    "summary": T("A bob on a thread and a mass on LD's springs swing, slow down in the air and answer a motor's drive: "
                 "the period against the length, the bob, the swing and the spring's own mass; g and k measured; the "
                 "resonance sharp in air and broad in water."),
    "purpose": T("The school laboratory work on a computed bench: the period of a pendulum, g, a spring's k, the "
                 "resonance curve; the teacher judges the results."),
    "version": "1.0",
    "schema": SCHEMA,
    "simulation": Simulation,
    "audience": "school",
    "section": "mechanics",
    "ui": "school",
    "teaser": T("Two bobs swing side by side, and the lighter one dies down first."),
    "curriculum": [{"system": "FRP-OOO-2025-base", "grade": 9}, {"system": "FRP-SOO-2025-base", "grade": 11},
                   {"system": "AP1", "unit": 7}, {"system": "IB-2025", "topic": "C.1"},
                   {"system": "AQA-7408", "section": "3.6.1.3"}, {"system": "AQA-7408", "section": "3.6.1.4"}],
    # the mutual links (s04_circular_motion of AB4-a; s46_oscillating_circuit, whose own VIZ must link back) are made at
    # the integration (design §9 Q7): a link to a folder this snapshot has not, or a one-sided one, fails the registry test
    "related": ["S04", "s04_circular_motion"],
    "recordings": [
        {"id": "decay", "preset": "decay", "seconds": 45, "fps": 20, "speed": 2.0, "seed": 1, "poster": 6,
         "quantize": {"swing.s": "u16:col"},
         "captions": [
             {"at": 0.0, "text": T("A steel and a wooden bob of the same size, each on 1 m of thread, are released "
                                   "from 30° side by side."), "hold": 2.0},
             {"at": 3.0, "text": T("The first periods are {a:.4f} s (steel) and {b:.4f} s (wood), within {d:.1f} %, "
                                   "though the steel bob is {h:d} times heavier; 2π√(l/g) is {c:.4f} s: a wide swing "
                                   "is slower.", a=WATCH["decay"]["T1_s"], b=WATCH["decay"]["T1_w"],
                                   d=WATCH["decay"]["dT"], h=WATCH["decay"]["heavier"], c=WATCH["decay"]["Ts"])},
             {"at": 15.0, "text": T("The air takes the light wooden bob's swing much faster; the thread's own drag "
                                    "takes {p:d} % of the steel bob's loss.", p=WATCH["decay"]["share"])},
             {"at": 38.0, "text": T("By 90 s the steel bob swings {a:.1f}°, the wooden one {b:.1f}°: the smaller "
                                    "swing's period, {t:.4f} s, is nearer 2π√(l/g).", a=WATCH["decay"]["a_s"],
                                    b=WATCH["decay"]["a_w"], t=WATCH["decay"]["T_w"])}]},
        {"id": "amplitudes", "preset": "amplitudes", "seconds": 30, "fps": 25, "speed": 1.0, "seed": 1, "poster": 20,
         "quantize": {"swing.s": "u16:col"},
         "captions": [
             {"at": 0.0, "text": T("Three steel bobs on 1 m of thread are released together from 5°, 45° and 90°."),
              "hold": 2.0},
             {"at": 4.0, "text": T("They do not keep step: against a small swing the first period is {a:.3f} % "
                                   "longer from 5°, {b:.2f} % from 45° and {c:.1f} % from 90°.",
                                   a=WATCH["amplitudes"]["p5"], b=WATCH["amplitudes"]["p45"],
                                   c=WATCH["amplitudes"]["p90"])},
             {"at": 18.0, "text": T("The period of a pendulum does not depend on the swing only while the swing is "
                                    "small.")}]},
        {"id": "resonance", "preset": "driven", "seconds": 36, "fps": 20, "speed": 1.0, "seed": 1, "poster": 20,
         "quantize": {"trace.s": "u16:col"},
         "script": [
             {"at": 12.0, "cmd": "new_world", "args": {"preset": "driven", "params": {"f_Hz": WATCH["resonance"]["f"][1]}}},
             {"at": 24.0, "cmd": "new_world", "args": {"preset": "driven", "params": {"f_Hz": WATCH["resonance"]["f"][2]}}}],
         "captions": [
             {"at": 0.0, "text": T("The motor moves the spring's support by 5 mm at {f:.2f} Hz, below the resonance: "
                                   "after 12 s the mass swings {x:.1f} mm, almost in step with the support.",
                                   f=WATCH["resonance"]["f"][0], x=WATCH["resonance"]["X"][0]), "hold": 2.0},
             {"at": 12.0, "text": T("At {f:.2f} Hz, at the resonance: after 12 s the swing has built up to {x:.1f} mm "
                                    "and lags the drive by {l:d}°; the disc in the water takes what the motor gives.",
                                    f=WATCH["resonance"]["f"][1], x=WATCH["resonance"]["X"][1],
                                    l=WATCH["resonance"]["lag"][1])},
             {"at": 24.0, "text": T("At {f:.2f} Hz, above it: after 12 s {x:.1f} mm (steady {s:.1f} mm), against the "
                                    "drive.", f=WATCH["resonance"]["f"][2], x=WATCH["resonance"]["X"][2],
                                    s=WATCH["resonance"]["X_steady"][2])}]},
    ],
    "screens": [
        {"id": "watch", "kind": "watch", "recording": "decay", "more": ["amplitudes", "resonance"]},
        {"id": "pendulum", "kind": "explore", "label": T("Pendulum"), "preset": "pendulum", "fixed": {"t_end": 60.0},
         "controls": [{"param": "thread_m", "values": [0.25, 0.5, 1.0, 2.0], "default": 1.0},
                      {"param": "theta0", "values": [5.0, 20.0, 45.0, 90.0], "default": 20.0}, _BOB3],
         "acts": "next", "time": "flight", "fps": 10, "speed": 3.0, "stop": {"world_s": 60.0},
         "quantize": {"swing.s": "u16:col"}, "traces": 2, "overlays": ["plot", "energy"],
         "readouts": ["T_gate", "amp", "T_mean", "n_gate", "E_left", "lost_bob", "lost_thread"]},
        {"id": "spring", "kind": "explore", "label": T("Spring"), "preset": "spring", "fixed": {"t_end": 20.0},
         "controls": [_SPRING3, {"param": "mass_g", "values": [50.0, 100.0, 200.0], "default": 100.0},
                      {"param": "pull_cm", "values": [2.0, 5.0], "default": 2.0}],
         "acts": "next", "time": "flight", "fps": 30, "speed": 1.0, "stop": {"world_s": 20.0},
         "quantize": {"trace.s": "u16:col"}, "traces": 0, "overlays": ["plot"],
         "readouts": ["T_gate", "z", "x_static", "T_rule", "T_ideal", "F_end"]},
        {"id": "resonance", "kind": "explore", "label": T("Resonance"), "preset": "resonance", "fixed": {},
         # the drive first: its seven values are all built with the default damper (in water), so a sweep of the first
         # control (the framework's browser test's, a student's) meets no refused set-up; the air's large drives are
         # refused only with the damper changed
         "controls": [_DRIVE, _DAMPER],
         "acts": "now", "time": "axis", "axis": {"label": T("Drive's frequency"), "unit": T("Hz"), "measurable": "f"},
         "stop": {"frames": "all"},
         "quantize": {"cycle.s": "u16:col", "cycle.prof": "u16", "cycle.ysup": "u16"}, "traces": 0, "overlays": ["plot"],
         "readouts": ["f", "X", "ratio", "lag", "P", "KC", "f_peak", "Q"]},
        {"id": "lab", "kind": "lab", "instruments": INSTRUMENTS, "steps": STEPS, "worksheet": WORKSHEET},
    ],
}
