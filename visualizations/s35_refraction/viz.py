# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S35: refraction of light, total internal reflection, the light guide (school, FRP grades 9 and 11, AP 2 unit 13;
design ``lfphys/sources/explore_AB3_2026-12-25_design.md`` Part A, step W35).

One world, a bench per set-up (``bench``; ``worlds.py``, RULES §10 «A different simulation per set-up»):

* **the disc** (``disc``; an axis over the angle of incidence): a ray box's or a laser's light on a half-cylinder of
  acrylic, crown glass or water, into it or out of it (Explore «On the disc», Lab parts 1 and 3); in time ``turntable``
  (Watch «The disc turns»);
* **the plate and the prism** (``faces``) and **the block on a sheet of paper** (``paper``, Lab part 2);
* **looking into water and glass** (``water``);
* **the light guides**: an S-shaped acrylic bar (``bar``; its flash ``flash`` in time, Watch «A flash in the light
  guide»), a plastic fibre (``fibre``, Lab part 4) and one turn of it (``bend``).

No law parameter (school, rule 4); every bench's set-up is a world parameter (a change is a new world). The lab is in
``lab.py``.
"""

from __future__ import annotations

from lfphys.i18n import T
from lfviz.params import Param, Schema
from lfviz.sim import Simulation as BaseSimulation

from . import worlds as W
from .engine import kit as K
from .lab import GLASSES, INSTRUMENTS, LIGHTS, STEPS, WAY, WORKSHEET, named

BENCHES = {"disc": T("a half-cylinder on a graduated disc"), "turntable": T("the disc turning in time"),
           "faces": T("a plate or a prism"), "paper": T("a block on a sheet of paper"),
           "water": T("looking into water or glass"), "bar": T("an S-shaped bar"),
           "flash": T("a flash in the S-shaped bar"), "fibre": T("a straight plastic fibre"),
           "bend": T("one turn of the plastic fibre")}
_SIMS = {"disc": W.DiscSimulation, "turntable": W.TurntableSimulation, "faces": W.FacesSimulation,
         "paper": W.PaperSimulation, "water": W.WaterSimulation, "bar": W.BarSimulation, "flash": W.FlashSimulation,
         "fibre": W.FibreSimulation, "bend": W.BendSimulation}
WAYS = {"into": T("into the block, through its flat face"), "out": T("out of the block, through its flat face")}
SPANS = {"explore": T("every angle, finer near the critical one"), "lab1": T("every 2° on both sides of the normal"),
         "lab3": T("both sides of the normal, finer near the critical angle"), "lab4": T("0–45°, finer near 30°")}
PIECES = {"plate": T("a plate"), "turn": T("a prism that turns the light by 90°"),
          "back": T("a prism that sends the light back")}
AROUND = {"air": T("air"), "water": T("water")}
PLACES = {"above": T("a point under 100 mm of water, from above"), "glass": T("a mark under 50 mm of glass, from above"),
          "below": T("from under the water")}
LIT = {"whole": T("the whole end"), "spot": T("2 mm in its middle")}
FIBRE_LIGHT = {"beam": T("a beam wider than the fibre"), "spot": T("a spot of 0.2 mm in the middle")}
OUTSIDE = {"jacket": T("a black jacket"), "bare": T("bare in the bend, a jacket behind it")}


def _on(*benches):
    return {"bench": list(benches)}


SCHEMA = Schema([
    Param("bench", T("The bench"), "select", "disc", options=list(BENCHES.items())),
    Param("block", T("Block"), "select", "acrylic", options=list(K.BLOCK_NAMES.items()), show_if=_on("disc")),
    Param("way", T("The light goes"), "select", "into", options=list(WAYS.items()), show_if=_on("disc")),
    Param("light", T("Light"), "select", "lamp", options=list(K.LIGHT_NAMES.items()), show_if=_on("disc")),
    Param("off_mm", T("The light misses the centre by"), "float", 0.0, unit=T("mm"), min=0.0, max=12.0,
          show_if=_on("disc")),
    Param("span", T("Angles"), "select", "explore", options=list(SPANS.items()), show_if=_on("disc", "fibre")),
    Param("piece", T("Piece of glass"), "select", "plate", options=list(PIECES.items()), show_if=_on("faces")),
    Param("material", T("Material"), "select", "acrylic", options=list(GLASSES.items()),
          show_if=_on("faces", "paper")),
    Param("behind", T("Behind the reflecting faces"), "select", "air", options=list(AROUND.items()),
          show_if=_on("faces")),
    Param("gap_mm", T("The outline drawn wide of the block by"), "float", 0.0, unit=T("mm"), min=0.0, max=3.0,
          show_if=_on("paper")),
    Param("turn_deg", T("The block turned after its outline was drawn"), "float", 0.0, unit="°", min=-5.0, max=5.0,
          show_if=_on("paper")),
    Param("moved_mm", T("The block moved after its outline was drawn"), "float", 0.0, unit=T("mm"), min=0.0, max=5.0,
          show_if=_on("paper")),
    Param("place", T("What you look at"), "select", "above", options=list(PLACES.items()), show_if=_on("water")),
    Param("around", T("Around the bar"), "select", "air", options=list(AROUND.items()), show_if=_on("bar")),
    Param("lit", T("Light on the bar's end"), "select", "whole", options=list(LIT.items()), show_if=_on("bar")),
    Param("length_m", T("Length of the fibre"), "float", 1.0, unit=T("m"), min=0.1, max=100.0, show_if=_on("fibre")),
    Param("fibre_light", T("Light on the fibre's end"), "select", "beam", options=list(FIBRE_LIGHT.items()),
          show_if=_on("fibre")),
    Param("radius_mm", T("Radius of the turn"), "float", 25.0, unit=T("mm"), min=2.0, max=100.0, show_if=_on("bend")),
    Param("outside", T("Outside the fibre"), "select", "jacket", options=list(OUTSIDE.items()), show_if=_on("bend")),
    Param("rays", T("Rays"), "int", 16000, min=200, max=100000, show_if=_on("bend")),
], presets={
    "disc": {"label": T("The disc: into acrylic"), "params": {"bench": "disc"}},
    "exam": {"label": T("The exam kit's half-cylinder"),
             "params": {"bench": "disc", "block": "exam", "light": "slit", "span": "lab1"}},
    "critical": {"label": T("The disc: out of acrylic, both sides of the normal"),
                 "params": {"bench": "disc", "way": "out", "span": "lab3"}},
    "turntable": {"label": T("The disc turns"), "params": {"bench": "turntable"}},
    "plate": {"label": T("A plate"), "params": {"bench": "faces", "piece": "plate"}},
    "prism": {"label": T("A prism as a mirror"), "params": {"bench": "faces", "piece": "turn", "material": "crown"}},
    "paper": {"label": T("A block on a sheet of paper"), "params": {"bench": "paper"}},
    "above": {"label": T("A point under water"), "params": {"bench": "water", "place": "above"}},
    "below": {"label": T("From under the water"), "params": {"bench": "water", "place": "below"}},
    "bar": {"label": T("The S-shaped bar in the air"), "params": {"bench": "bar"}},
    "flash": {"label": T("A flash in the S-shaped bar"), "params": {"bench": "flash"}},
    "fibre": {"label": T("A plastic fibre, 1 m"), "params": {"bench": "fibre"}},
    "bend": {"label": T("One turn of the fibre"), "params": {"bench": "bend", "radius_mm": 6.0}},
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
    return _SIMS.get((params or {}).get("bench", "disc"), W.DiscSimulation)


# --- the recordings ---------------------------------------------------------------------------------------------------
#: the disc's playback: (world seconds a played second, world seconds): fast into the block, the turning round, out of it
#: up to 40°, slowly through the critical angle (40–43.6°), on to 59.6°
_TURN = ((3.0, 30.0), (1.0, 2.0), (2.0, 10.0), (0.2, 1.8), (2.0, 8.0))
_FLASH_SPEED = 1.3e-10
#: the captions' numbers (tests/test_s35_refraction.py computes each from the engine)
FACTS = {"straight": 3.9, "at60": 8.8, "deg1": 66.0, "deg01": 30.0, "critical": 42.1, "axis_mm": 253.0,
         "early_ns": 1.33, "late_ns": 1.37, "air": 92.4, "water": 8.5, "bend1": 40.0, "bend2": 48.0, "slower": 7.7}


def played(table=_TURN) -> list[tuple[float, float]]:
    """(played seconds, speed) at which a speed table's parts begin."""
    out, at = [], 0.0
    for speed, world in table:
        out.append((round(at, 6), speed))
        at += world / speed
    return [*out, (round(at, 6), None)]


_PARTS = played()
RECORDINGS = [
    {"id": "turning", "preset": "turntable", "seconds": 30, "fps": 20, "speed": _TURN[0][0], "seed": 1, "poster": 18.0,
     "script": [{"at": at, "cmd": "speed", "args": {"value": v}} for at, v in _PARTS[1:-1]],
     "captions": [
         {"at": 0.0, "text": T("Light meets the flat face of an acrylic block at its middle. Straight in, it goes on "
                               "without turning; {p:.1f} % of it is reflected.", p=FACTS["straight"]), "hold": 2.5},
         {"at": 3.0, "text": T("The disc turns. The refracted light lags behind: inside the block it goes nearer the "
                               "normal than outside.")},
         {"at": 7.0, "text": T("The reflected light grows with the angle: {p:.1f} % at 60°.", p=FACTS["at60"])},
         {"at": 10.0, "text": T("The lamp is off; the block is turned round.")},
         {"at": 12.0, "text": T("Now the light goes out of the block into the air: the refracted light turns away from "
                                "the normal.")},
         {"at": 17.0, "text": T("Slower now. The refracted light dims and spreads into colours: the blue goes first, "
                                "the red last.")},
         {"at": 19.8, "text": T("Of a parallel ray the flat face still lets out {a:.0f} % at 1° before the critical angle, "
                                "{b:.0f} % at 0.1° before it.",
                                a=FACTS["deg1"], b=FACTS["deg01"])},
         {"at": 23.6, "text": T("Beyond the critical angle, {c:.1f}° here, there is no refracted ray: the light is "
                                "totally reflected.", c=FACTS["critical"])}]},
    {"id": "flash", "preset": "flash", "seconds": 28, "fps": 20, "speed": _FLASH_SPEED, "seed": 1, "poster": 6.0,
     "captions": [
         {"at": 0.0, "text": T("A flash of light enters an S-shaped acrylic bar in the air. It is shown {n:.1f} billion "
                               "times slower than it runs.", n=FACTS["slower"]), "hold": 2.5},
         {"at": 3.5, "text": T("In the bar light has two thirds of its speed in the air. At the walls it is totally "
                               "reflected and stays inside, through both bends.")},
         {"at": 11.1, "text": T("The bar is {d:.0f} mm long along its axis; from wall to wall the light takes {a:.2f}–"
                                "{b:.2f} ns. {p:.1f} % of it leaves the far end (at most: the plastic's own absorption "
                                "is not counted); the ends reflected the rest.", d=FACTS["axis_mm"],
                                a=FACTS["early_ns"], b=FACTS["late_ns"], p=FACTS["air"]), "hold": 3.0},
         {"at": 14.7, "text": T("The same bar in water, its ends dry.")},
         {"at": 17.0, "text": T("Water's refractive index is close to acrylic's, so the critical angle is large: in the "
                                "bends most of the light meets the wall more steeply and goes out, {a:.0f} % of it at the "
                                "first, {b:.0f} % at the second.", a=FACTS["bend1"], b=FACTS["bend2"])},
         {"at": 25.6, "text": T("{p:.1f} % arrives at the far end.", p=FACTS["water"])}]},
]

# --- the screens ------------------------------------------------------------------------------------------------------
_BLOCKS = {k: K.BLOCK_NAMES[k] for k in ("acrylic", "crown", "water")}
_FACES = {"id": "glass", "label": T("Piece of glass"), "values": ["plate", "turn", "turn_wet", "back", "back_wet"],
          "labels": [T("a plate with parallel faces"), T("a prism that turns the light by 90°"),
                     T("the same, water behind its long face"), T("a prism that sends the light back"),
                     T("the same, water behind its legs")],
          "sets": {"piece": ["plate", "turn", "turn", "back", "back"],
                   "behind": ["air", "air", "water", "air", "water"]}, "default": "plate"}
_GUIDES = {"id": "guide", "label": T("Light guide"), "values": ["air", "air_spot", "water", "water_spot", "fibre"],
           "labels": [T("the bar in the air, its whole end lit"), T("the bar in the air, a light of 2 mm"),
                      T("the bar in water, its whole end lit"), T("the bar in water, a light of 2 mm"),
                      T("a straight plastic fibre, 1 m")],
           "sets": {"bench": ["bar", "bar", "bar", "bar", "fibre"], "around": ["air", "air", "water", "water", "air"],
                    "lit": ["whole", "spot", "whole", "spot", "whole"]}, "default": "air"}
_ALL = {"frames": "all"}
SCREENS = [
    {"id": "watch", "kind": "watch", "recording": "turning", "more": ["flash"]},
    {"id": "disc", "kind": "explore", "label": T("On the disc"), "preset": "disc", "fixed": {},
     "controls": [named("block", T("Block"), _BLOCKS, "acrylic"), named("way", T("The light goes"), WAY, "into"),
                  named("light", T("Light"), LIGHTS, "lamp")],
     "time": "axis", "axis": {"label": T("Angle of incidence"), "unit": T("°"), "measurable": "alpha"}, "stop": _ALL,
     "overlays": ["shares", "critical"], "traces": 0,
     "readouts": ["refr", "ratio", "P_pass", "P_refl", "P_s", "P_p"]},
    {"id": "faces", "kind": "explore", "label": T("Plate and prism"), "preset": "plate", "fixed": {},
     "controls": [_FACES, named("material", T("Material"), GLASSES, "acrylic")],
     "time": "axis", "axis": {"label": T("Angle of incidence"), "unit": T("°"), "measurable": "turn"}, "stop": _ALL,
     "overlays": ["shares"], "traces": 0, "readouts": ["sent_on", "inc", "dev", "shift", "behind"]},
    {"id": "water", "kind": "explore", "label": T("Into water and glass"), "preset": "above", "fixed": {},
     "controls": [named("place", T("What you look at"),
                        {"above": T("a point under water"), "glass": T("a mark under glass"),
                         "below": T("up from under the water")}, "above")],
     "time": "axis", "axis": {"label": T("From the vertical"), "unit": T("°"), "measurable": "view"}, "stop": _ALL,
     "overlays": ["lines"], "traces": 0, "readouts": ["deep_side", "deep_up", "nearer", "other", "P_out"]},
    {"id": "guide", "kind": "explore", "label": T("Light guide"), "preset": "bar", "fixed": {},
     "controls": [_GUIDES],
     "time": "axis", "axis": {"label": T("Light from the axis"), "unit": T("°"), "measurable": "theta"}, "stop": _ALL,
     "overlays": ["shares"], "traces": 0, "readouts": ["P_end", "P_guided", "P_back", "bounces", "spread"]},
    {"id": "bend", "kind": "explore", "label": T("Bent fibre"), "preset": "bend", "fixed": {},
     "controls": [{"param": "radius_mm", "values": [3.0, 6.0, 13.0, 25.0], "default": 6.0},
                  named("outside", T("Outside the fibre"), {"jacket": T("a black jacket"), "bare": T("bare in the bend")},
                        "bare")],
     "time": "axis", "axis": {"label": T("Bent by"), "unit": T("°"), "measurable": "turn"}, "stop": _ALL,
     "overlays": ["other"], "traces": 0,
     "readouts": ["loss_even", "loss_wide", "loss_narrow", "measured", "goes_on"]},
    {"id": "lab", "kind": "lab", "instruments": INSTRUMENTS, "steps": STEPS, "worksheet": WORKSHEET},
]

VIZ = {
    "id": "s35_refraction",
    "title": T("Refraction of light, total internal reflection, the light guide"),
    "summary": T("A light on a half-cylinder of acrylic, glass or water, a plate, a prism, a look into water, a light "
                 "guide straight and bent: every ray traced through the real shape, with the light each face reflects — "
                 "so the critical angle has the blur a real kit gives it, and a bent fibre its loss."),
    "purpose": T("Measure the refractive index as a class does, right and wrong ways alike; see the refracted ray fade "
                 "and vanish at the critical angle, and how total internal reflection carries light round a bend."),
    "version": "1.0",
    "schema": SCHEMA,
    "simulation": Simulation,
    "audience": "school",
    "section": "optics",
    "ui": "school",
    "teaser": T("Turn a block of glass in a light: the refracted ray bends, fades and vanishes at the critical angle. "
                "Then send light round the bends of a light guide."),
    "curriculum": [{"system": "FRP-OOO-2025-base", "grade": 9}, {"system": "FRP-SOO-2025-base", "grade": 11},
                   {"system": "AP2", "unit": 13}, {"system": "IB-2025", "topic": "C.3"}],
    "related": ["u35_optics_bench", "s34_mirrors", "s37_dispersion", "s36_lenses", "u31_light_travel"],
    "recordings": RECORDINGS,
    "screens": SCREENS,
}
