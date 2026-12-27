# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S30: the Ampère force, the electric motor, the Lorentz force (school, FRP grades 8 and 11, AP 2 unit 12, AQA 7408 3.7.5;
design ``lfphys/sources/explore_AB3_2026-12-25_design.md`` Part C, step W30).

One world, a bench per set-up (``bench``; ``worlds.py``, RULES §10 «A different simulation per set-up»): **the wire on the
balance** (``force``), **the model motor's coil** held (``coil``) or let go (``start``), **the motor that lifts a weight**
(``hoist``), **the electron beam** (``beam``; its current raised, ``sweep``), **two wires** (``wires``), **the conductor swing**
(``swing``). No law parameter (school, rule 4). The lab is in ``lab.py``, the fields solved once offline in
``engine/table_data.py``.
"""

from __future__ import annotations

from lfphys.i18n import T
from lfviz.params import Param, Schema
from lfviz.sim import Simulation as BaseSimulation

from . import worlds as W
from .lab import CURRENTS, INSTRUMENTS, SETS, STEPS, WAY, WORKSHEET, named

BENCHES = {"force": T("a wire between magnets on a balance"), "coil": T("a coil held between the poles"),
           "start": T("the same coil let go"), "hoist": T("a motor lifts a weight"), "beam": T("an electron beam in two coils"),
           "sweep": T("the beam while the coil current rises"), "wires": T("two parallel wires"),
           "swing": T("a wire on strands in a magnet"),
           "force_steps": T("the wire on the balance at 1 to 6 A"), "beam_steps": T("the beam near a mark, by the knob's steps"),
           "wires_steps": T("the two wires at 4 to 20 A")}
_SIMS = {"force": W.ForceSimulation, "coil": W.CoilSimulation, "start": W.StartSimulation, "hoist": W.HoistSimulation,
         "beam": W.BeamSimulation, "sweep": W.SweepSimulation, "wires": W.WiresSimulation, "swing": W.SwingSimulation,
         "force_steps": W.ForceSteps, "beam_steps": W.BeamSteps, "wires_steps": W.WiresSteps}
CONDUCTORS = {"wire": T("a thick wire"), "thin": T("a thin wire"), "loop": T("a short loop")}
FEEDS = {"leads": T("flexible leads"), "commutator": T("the commutator"), "brush45": T("the brushes turned by 45°"),
         "brush90": T("the brushes turned by 90°"), "brush180": T("the brushes turned by 180°")}
ALONG = {"40": T("40 mm"), "25": T("25 mm")}


def _on(*benches):
    return {"bench": list(benches)}


SCHEMA = Schema([
    Param("bench", T("The bench"), "select", "force", options=list(BENCHES.items())),
    Param("conductor", T("Conductor"), "select", "wire", options=list(CONDUCTORS.items()), show_if=_on("force")),
    Param("current", T("Current"), "float", 6.0, unit=T("A"), min=0.0, max=6.0, show_if=_on("force", "force_steps")),
    Param("way", T("The current goes"), "select", "out", options=list(WAY.items()), show_if=_on("force")),
    Param("sides", T("Magnets on each side"), "int", 2, min=1, max=2, show_if=_on("force", "force_steps")),
    Param("along", T("The magnets' length along the wire or the shaft"), "select", "40", options=list(ALONG.items()),
          show_if=_on("force", "force_steps", "coil", "start")),
    Param("angle", T("Angle between the loop's current and the field"), "float", 90.0, unit="°", min=0.0, max=90.0, show_if=_on("force")),
    Param("side", T("The loop's lower side"), "select", "20", options=[("20", T("20 mm")), ("10", T("10 mm"))], show_if=_on("force", "force_steps")),
    Param("height_mm", T("The wire above the magnets' middle"), "float", 0.0, unit=T("mm"), min=0.0, max=10.0, show_if=_on("force", "force_steps")),
    Param("drift_g", T("The balance's zero has moved by"), "float", 0.0, unit=T("g"), min=-0.1, max=0.1, show_if=_on("force", "force_steps")),
    Param("coil_current", T("Current"), "float", 3.0, unit=T("A"), min=0.5, max=3.0, show_if=_on("coil", "start")),
    Param("feed", T("Current to the coil through"), "select", "commutator", options=list(FEEDS.items()), show_if=_on("coil", "start")),
    Param("release", T("Let go at an angle of"), "float", 90.0, unit="°", min=0.0, max=180.0, show_if=_on("start")),
    Param("flick", T("Flicked with"), "float", 0.0, unit=T("rpm"), min=0.0, max=400.0, show_if=_on("start")),
    Param("friction", T("Friction"), "float", 0.2, unit=T("mN·m"), min=0.05, max=0.5, show_if=_on("start")),
    Param("run_s", T("Duration of the run"), "float", 0.6, unit=T("s"), min=0.1, max=1.0, show_if=_on("start")),
    Param("voltage", T("Voltage"), "float", 6.0, unit=T("V"), min=4.0, max=12.0, show_if=_on("hoist")),
    Param("mass_g", T("The weight with its holder"), "int", 100, unit=T("g"), min=20, max=200, show_if=_on("hoist")),
    Param("warmer", T("The winding warmer by"), "float", 0.0, unit=T("K"), min=0.0, max=40.0, show_if=_on("hoist")),
    Param("anode", T("Accelerating voltage"), "float", 300.0, unit=T("V"), min=200.0, max=300.0, show_if=_on("beam", "beam_steps", "sweep")),
    Param("beam_current", T("Coil current"), "float", 1.5, unit=T("A"), min=0.0, max=5.0, show_if=_on("beam")),
    Param("coils", T("The coils"), "select", "north", options=list(SETS.items()), show_if=_on("beam", "beam_steps", "sweep")),
    Param("mark_mm", T("The mark: the circle's width"), "float", 100.0, unit=T("mm"), min=60.0, max=100.0, show_if=_on("beam_steps")),
    Param("wire_current", T("Current in each wire"), "float", 20.0, unit=T("A"), min=1.0, max=20.0, show_if=_on("wires")),
    Param("distance_mm", T("Between the wires' centres"), "float", 5.0, unit=T("mm"), min=2.0, max=20.0, show_if=_on("wires", "wires_steps")),
    Param("currents", T("The currents"), "select", "same", options=list(CURRENTS.items()), show_if=_on("wires", "wires_steps")),
    Param("on_sensor", T("In the Earth's field"), "bool", False, show_if=_on("wires", "wires_steps")),
    Param("zero_mm", T("The scale's zero too high by"), "float", 0.0, unit=T("mm"), min=0.0, max=1.0, show_if=_on("wires", "wires_steps")),
], presets={
    "wire": {"label": T("A wire on the balance"), "params": {"bench": "force"}},
    "loop": {"label": T("A short loop at 30° to the field"), "params": {"bench": "force", "conductor": "loop", "angle": 30.0, "sides": 1}},
    "balance": {"label": T("The wire on the balance, step by step"), "params": {"bench": "force_steps"}},
    "thin": {"label": T("A thin wire that bows"), "params": {"bench": "force", "conductor": "thin"}},
    "coil": {"label": T("A coil between the poles"), "params": {"bench": "coil"}},
    "motor": {"label": T("The model motor starts"), "params": {"bench": "start"}},
    "hoist": {"label": T("A motor lifts 100 g"), "params": {"bench": "hoist"}},
    "beam": {"label": T("The electron beam in a circle"), "params": {"bench": "beam"}},
    "charge": {"label": T("The beam at a mark"), "params": {"bench": "beam_steps"}},
    "sweep": {"label": T("The coil current is raised"), "params": {"bench": "sweep"}},
    "wires": {"label": T("Two parallel wires"), "params": {"bench": "wires"}},
    "pair": {"label": T("Two wires on a force sensor"), "params": {"bench": "wires_steps", "on_sensor": True}},
    "swing": {"label": T("The wire swings"), "params": {"bench": "swing"}},
})


class Simulation(BaseSimulation):
    """The world's simulation: the one of the set-up's bench (``worlds``)."""

    def __new__(cls, params=None, seed=1, emit=None):
        if cls is Simulation and isinstance(params, dict):
            return _kind(params)(params, seed, emit)
        return super().__new__(cls)

    @classmethod
    def lab_reference(cls, step_id, fixed, values, reference=None):
        from .lab import lab_reference  # noqa: PLC0415
        return lab_reference(step_id, fixed, values, reference)

    @classmethod
    def check_params(cls, params):
        return _kind(params).check_params(params)

    @classmethod
    def estimate_bytes(cls, params):
        return _kind(params).estimate_bytes(params)


def _kind(params):
    return _SIMS.get((params or {}).get("bench", "force"), W.ForceSimulation)


# --- the recordings -------------------------------------------------------------------------------------------------------
#: the captions' numbers (tests/test_s30_ampere_force.py computes each from the engine)
FACTS = {"rest05": 10.1, "rest1": 13.6, "rest2": 17.0, "rest6": 23.5, "ratio": 1.7, "left": 16.0, "half": 134.0, "turn": 204.0, "slow": 50,
         "flick": 200, "close": 1.13, "close_mm": 139.0, "at100": 1.55, "ns": 30.5, "at60": 2.60}
_SLOW = 1.0 / FACTS["slow"]
RECORDINGS = [
    {"id": "swing", "preset": "swing", "seconds": 27, "fps": 20, "speed": 1.0, "seed": 1, "poster": 16.0,
     "captions": [
         {"at": 0.0, "text": T("A copper wire hangs on two strands between the poles of a magnet; you look along it. The field in the "
                               "gap points up."), "hold": 1.8},
         {"at": 2.0, "text": T("0.5 A, away from you: the wire is pushed across the current and across the field, and comes to rest "
                               "{x:.1f} mm out.", x=FACTS["rest05"])},
         {"at": 7.0, "text": T("1 A: it comes to rest {x:.1f} mm out.", x=FACTS["rest1"])},
         {"at": 12.0, "text": T("2 A: it comes to rest {x:.1f} mm out.", x=FACTS["rest2"])},
         {"at": 17.0, "text": T("6 A, six times the 1 A, but only {k:.1f} times the deflection, {x:.1f} mm: the wire has left the field. There "
                                "an ampere is pushed with {p:.0f} % of the force in the middle.", k=FACTS["ratio"], x=FACTS["rest6"], p=FACTS["left"])},
         {"at": 22.0, "text": T("1 A the other way: the force turns round with the current. Left hand: the field into the palm, the fingers along "
                                "the current, the thumb shows the force.")}]},
    {"id": "start", "preset": "motor", "seconds": 27, "fps": 20, "speed": _SLOW, "seed": 1, "poster": 4.0,
     "script": [{"at": 13.0, "cmd": "new_world", "args": {"preset": "motor", "params": {"release": 0.0}}},
                {"at": 13.0, "cmd": "speed", "args": {"value": _SLOW}},
                {"at": 17.0, "cmd": "new_world", "args": {"preset": "motor", "params": {"release": 0.0, "flick": float(FACTS["flick"])}}},
                {"at": 17.0, "cmd": "speed", "args": {"value": _SLOW}}],
     "captions": [
         {"at": 0.0, "text": T("The coil of a model motor, 3 A, let go with its plane along the field and shown {n:d} times slower. The forces "
                               "on its two sides are opposite: they turn it.", n=FACTS["slow"]), "hold": 2.5},
         {"at": 3.6, "text": T("Near the dead point, its plane across the field, the forces only stretch the coil, and the commutator's gap "
                               "cuts the current: the coil goes on by itself.")},
         {"at": 6.0, "text": T("Past the gap the commutator has reversed the current, so the torque keeps its sense. The first half turn will "
                               "take {a:.0f} ms, the first turn {b:.0f} ms.", a=FACTS["half"], b=FACTS["turn"])},
         {"at": 13.0, "text": T("Let go at the dead point it does not start: no contact, no force to turn it.")},
         {"at": 17.0, "text": T("The same with a flick of {f:d} turns a minute: past the gap the current takes over.", f=FACTS["flick"])}]},
    {"id": "sweep", "preset": "sweep", "seconds": 27, "fps": 10, "speed": 1.0, "seed": 1, "poster": 16.0,
     "captions": [
         {"at": 0.0, "text": T("Electrons of 300 V leave a gun to the right. No current in the coils: the beam runs straight into the glass (the "
                               "Earth's field bends it a little)."), "hold": 2.5},
         {"at": 3.5, "text": T("The coils' field points out of the screen, towards you. A positive charge would turn down; the electron is "
                               "negative and turns up.")},
         {"at": 11.3, "text": T("From {i:.2f} A the beam misses the glass and closes into a circle {d:.0f} mm wide.", i=FACTS["close"],
                                d=FACTS["close_mm"])},
         {"at": 15.5, "text": T("{i:.2f} A: 100 mm. The force is always across the motion: the speed does not change, only its direction.",
                                i=FACTS["at100"])},
         {"at": 20.0, "text": T("A stronger field, a smaller circle, a shorter turn: at 100 mm it took {n:.1f} ns.", n=FACTS["ns"])},
         {"at": 26.0, "text": T("{i:.2f} A: 60 mm.", i=FACTS["at60"])}]},
]

# --- the screens ----------------------------------------------------------------------------------------------------------
_STATIC = {"acts": "now", "time": "none", "frame_dt": 1.0, "stop": {"world_s": 1.0}}
_COND = {"id": "cond", "label": T("Conductor"), "values": ["wire", "l90", "l60", "l30", "l0"],
         "labels": [T("a wire through the magnets"), T("a 2 cm loop at 90° to the field"), T("the loop at 60°"), T("the loop at 30°"),
                    T("the loop along the field")],
         "sets": {"conductor": ["wire", "loop", "loop", "loop", "loop"], "angle": [90.0, 90.0, 60.0, 30.0, 0.0]}, "default": "wire"}
_BEAM_I = [0.0, 0.5, *[round(1.0 + 0.1 * k, 1) for k in range(21)]]
SCREENS = [
    {"id": "watch", "kind": "watch", "recording": "swing", "more": ["start", "sweep"]},
    {"id": "force", "kind": "explore", "label": T("Force on a wire"), "preset": "wire", "fixed": {},
     "controls": [_COND, {"param": "current", "label": T("Current"), "values": [0.0, 1.0, 2.0, 3.0, 4.0, 5.0, 6.0], "default": 6.0},
                  named("way", T("The current goes"), WAY, "out"),
                  {"param": "sides", "label": T("Magnets a side"), "values": [1, 2], "default": 2},
                  named("along", T("Their length along the wire"), ALONG, "40")], **_STATIC,
     "overlays": ["lines"], "traces": 0, "readouts": ["F", "m", "S", "Leff", "Bm", "B0", "share", "sin"]},
    {"id": "coil", "kind": "explore", "label": T("Coil between poles"), "preset": "coil", "fixed": {},
     "controls": [named("feed", T("Current through"), {k: FEEDS[k] for k in ("leads", "commutator", "brush45", "brush90")}, "commutator"),
                  {"param": "coil_current", "label": T("Current"), "values": [1.0, 2.0, 3.0], "default": 3.0},
                  named("along", T("The magnets' length along the shaft"), ALONG, "40")],
     "time": "axis", "axis": {"label": T("The coil turned by"), "unit": T("°"), "measurable": "theta"}, "stop": {"frames": "all"},
     "overlays": ["lines", "uniform"], "traces": 0, "readouts": ["T", "Tu", "mean", "m", "s1", "s2", "s4"]},
    {"id": "hoist", "kind": "explore", "label": T("Motor lifts a weight"), "preset": "hoist", "fixed": {},
     "controls": [{"param": "voltage", "label": T("Voltage"), "values": [4.0, 5.0, 6.0, 8.0, 12.0], "default": 6.0},
                  {"param": "mass_g", "label": T("The weight"), "values": [20, 50, 100, 150, 200], "default": 100}],
     "acts": "next", "time": "flight", "fps": 20, "speed": "world", "stop": {"events": {"end": 1}, "after_s": 0.0, "max_world_s": 15.0},
     "overlays": ["displays", "band"], "traces": 0, "readouts": ["time", "x", "v", "I", "eta", "eta_s", "eta_lo", "eta_hi", "eta_r9", "eta_r5"]},
    {"id": "beam", "kind": "explore", "label": T("Electron beam"), "preset": "beam", "fixed": {},
     "controls": [{"param": "beam_current", "label": T("Coil current"), "values": _BEAM_I, "default": 1.5},
                  {"param": "anode", "label": T("Voltage"), "values": [200.0, 250.0, 300.0], "default": 300.0},
                  named("coils", T("The coils"), SETS, "north")], **_STATIC,
     "overlays": ["positive"], "traces": 0, "readouts": ["d", "v", "F", "T", "B", "zg"]},
    {"id": "wires", "kind": "explore", "label": T("Two wires"), "preset": "wires", "fixed": {},
     "controls": [{"param": "wire_current", "label": T("Current"), "values": [5.0, 10.0, 15.0, 20.0], "default": 20.0},
                  {"param": "distance_mm", "label": T("Between the centres"), "values": [4.0, 5.0, 6.0, 8.0, 10.0, 15.0, 20.0], "default": 5.0},
                  named("currents", T("The currents"), {k: CURRENTS[k] for k in ("same", "opposite")}, "same")], **_STATIC,
     "overlays": ["lines"], "traces": 0, "readouts": ["F", "Fi", "ratio", "Fs"]},
    {"id": "lab", "kind": "lab", "instruments": INSTRUMENTS, "steps": STEPS, "worksheet": WORKSHEET},
]

VIZ = {
    "id": "s30_ampere_force",
    "title": T("The Ampère force, the electric motor, the Lorentz force"),
    "summary": T("A wire between magnets on a balance, a coil between the poles and the motor made of it, a motor that lifts a weight, an "
                 "electron beam bent into a circle, two wires that pull at each other: the forces computed in the real, uneven fields of "
                 "real kits."),
    "purpose": T("Measure the force on a current and on a moving charge as a class does, right and wrong ways alike, and see which way it points, "
                 "what a commutator does and where F = I·B·L stops being exact."),
    "version": "1.0",
    "schema": SCHEMA,
    "simulation": Simulation,
    "audience": "school",
    "section": "electromagnetism",
    "ui": "school",
    "teaser": T("Send a current through a wire between magnets: the wire is pushed up, and the balance shows the magnets pushed down. Then make a "
                "motor of it."),
    "curriculum": [{"system": "FRP-OOO-2025-base", "grade": 8}, {"system": "FRP-SOO-2025-base", "grade": 11}, {"system": "AP2", "unit": 12},
                   {"system": "IB-2025", "topic": "D.3"}, {"system": "AQA-7408", "section": "3.7.5.1"},
                   {"system": "AQA-7408", "section": "3.7.5.2"}],
    "related": ["s31_induction", "s29_magnetic_field", "s27_emf_internal_resistance", "s04_circular_motion"],
    "recordings": RECORDINGS,
    "screens": SCREENS,
}
