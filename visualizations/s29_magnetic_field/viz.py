# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S29: the magnetic field of magnets and currents, Oersted's experiment, the electromagnet (school, FRP grades 8 and 11, AP 2
unit 12; design ``lfphys/sources/explore_AB3_2026-12-25_design.md`` Part B, step W29).

One world, a bench per set-up (``bench``; RULES §10 «A different simulation per set-up»):

* **the needle** (``needle``: Explore «Wire and needle», Lab part 1; ``oersted``: Watch «Oersted's needle»), ``b_needle.py``;
* **the filings' card** (``card``: Explore «Field pictures»), ``b_card.py``;
* **the coil** (``coil``: Explore «Coil»; ``coil_lab``: Lab part 4), ``b_coil.py``;
* **the magnets** (``magnets``: Explore «Magnets»; ``balance``: Lab part 2; ``pieces``: Lab part 3), ``b_magnets.py``;
* **the electromagnet** (``core``: Explore «Electromagnet»; ``lets_go``: Watch «The electromagnet lets go»;
  ``coil_magnet``: Lab part 5), ``b_core.py``.

No law parameter (school, rule 4); every bench's set-up is a world parameter (a change is a new world). The lab is in
``lab.py``.
"""

from __future__ import annotations

from lfphys.i18n import T
from lfviz.params import Param, Schema
from lfviz.sim import Simulation as BaseSimulation

from . import b_card as BF
from . import b_coil as BC
from . import b_core as BI
from . import b_magnets as BM
from . import b_needle as BN
from .engine import kit as K
from .engine import needle as N
from .lab import INSTRUMENTS, STEPS, WORKSHEET, named

BENCHES = {"needle": T("a wire and a compass needle"), "oersted": T("Oersted's experiment in stages"),
           "card": T("filings and compasses on a card"), "coil": T("a coil and its field"),
           "coil_lab": T("a coil and a Hall probe"), "magnets": T("bar magnets under a card"),
           "balance": T("two magnets on a balance"), "pieces": T("magnets joined and cut"),
           "core": T("an electromagnet"), "lets_go": T("the yoke that stays when the current is off"),
           "coil_magnet": T("a coil over a magnet on a balance")}
_SIMS = {"needle": BN.NeedleBench, "oersted": BN.OerstedBench, "card": BF.CardBench, "coil": BC.CoilBench,
         "coil_lab": BC.CoilLabBench, "magnets": BM.MagnetsBench, "balance": BM.BalanceBench, "pieces": BM.PiecesBench,
         "core": BI.CoreBench, "lets_go": BI.LetsGoBench, "coil_magnet": BI.CoilMagnetBench}


def _on(*benches):
    return {"bench": list(benches)}


SCHEMA = Schema([
    Param("bench", T("The bench"), "select", "needle", options=list(BENCHES.items())),
    Param("place", T("Place on the Earth"), "select", "moscow", options=[(k, p["label"]) for k, p in K.PLACES.items()],
          show_if=_on("needle")),
    Param("wire", T("The wire"), "select", "over", options=list(BN.WAY_NAMES.items()), show_if=_on("needle")),
    Param("dist_cm", T("Distance to the needle"), "float", 3.0, unit=T("cm"), min=0.5, max=30.0, show_if=_on("needle")),
    Param("source", T("The conductor"), "select", "wire", options=list(BF.SOURCE_NAMES.items()), show_if=_on("card")),
    Param("length_cm", T("The coil's length"), "float", 15.0, unit=T("cm"), min=6.0, max=42.0,
          show_if=_on("coil", "coil_lab")),
    Param("amps", T("Current"), "float", 3.0, unit=T("A"), min=-20.0, max=20.0, show_if=_on("needle", "card", "coil")),
    Param("taps", T("Taps on the card"), "int", 0, min=0, max=300, show_if=_on("card")),
    Param("earth", T("The Earth's field"), "select", "on", options=[("on", T("as in Moscow")), ("off", T("switched off"))],
          show_if=_on("card")),
    Param("probe", T("The Hall probe"), "select", "good", options=list(BC.PROBE_NAMES.items()), show_if=_on("coil_lab")),
    Param("spot", T("The probe stands at"), "select", "middle", options=list(BC.SPOTS.items()), show_if=_on("coil_lab")),
    Param("needle", T("Needle"), "select", "50", options=[("50", T("50 mm")), ("100", T("100 mm"))],
          show_if=_on("needle")),
    Param("pair", T("The magnets lie"), "select", "ns", options=list(BM.ARRANGEMENT_NAMES.items()), show_if=_on("magnets")),
    Param("gap_mm", T("Gap between the magnets (0: the second one taken away)"), "float", 10.0, unit=T("mm"), min=0.0,
          max=100.0, show_if=_on("magnets")),
    Param("material", T("Material"), "select", "alnico", options=list(K.MATERIAL_NAMES.items()),
          show_if=_on("magnets", "balance", "pieces")),
    Param("poles", T("The poles that face each other"), "select", "attract", options=list(BM.PAIRS.items()),
          show_if=_on("balance")),
    Param("hold", T("The lower magnet"), "select", "held", options=list(BM.WAYS.items()), show_if=_on("balance")),
    Param("piece", T("On the table"), "select", "one", options=list(BM.PIECE_NAMES.items()), show_if=_on("pieces")),
    Param("core", T("The coil's core"), "select", "g0", options=list(BI.CORE_NAMES.items()), show_if=_on("core")),
    Param("setup", T("The magnet and the coil"), "select", "n42", options=list(BI.SETUP_NAMES.items()), show_if=_on("coil_magnet")),
    Param("coil", T("The coil"), "select", "562_14", options=list(BI.COIL_NAMES.items()), show_if=_on("coil_magnet")),
    Param("pole", T("The magnet's upper pole"), "select", "n", options=list(BI.POLE_NAMES.items()), show_if=_on("coil_magnet")),
], presets={
    "needle": {"label": T("A wire over a compass needle"), "params": {"bench": "needle"}},
    "oersted": {"label": T("Oersted's needle"), "params": {"bench": "oersted"}},
    "card": {"label": T("Filings round a wire"), "params": {"bench": "card", "amps": 10.0, "taps": 30, "earth": "on"}},
    "coil": {"label": T("The field along a coil"), "params": {"bench": "coil", "amps": 10.0}},
    "coil_lab": {"label": T("A Hall probe in a coil"), "params": {"bench": "coil_lab"}},
    "magnets": {"label": T("Two bar magnets"), "params": {"bench": "magnets"}},
    "balance": {"label": T("Two magnets on a balance"), "params": {"bench": "balance"}},
    "pieces": {"label": T("Magnets joined and cut"), "params": {"bench": "pieces"}},
    "core": {"label": T("A U-core with its yoke"), "params": {"bench": "core"}},
    "lets_go": {"label": T("The electromagnet lets go"), "params": {"bench": "lets_go"}},
    "coil_magnet": {"label": T("A coil over a magnet"), "params": {"bench": "coil_magnet"}},
})


class Simulation(BaseSimulation):
    """The world's simulation: the one of the set-up's bench."""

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
    return _SIMS.get((params or {}).get("bench", "needle"), BN.NeedleBench)


# --- the recordings ---------------------------------------------------------------------------------------------------
#: the captions' numbers (tests/test_s29_magnetic_field.py computes each from the engine; N, mA, degrees, s, µT)
FACTS = {"first": 92, "first_s": 1.06, "back": 4, "rest": 45.8, "rest_s": 28.6, "tapped": 45.4, "east": 45.4, "east_s": 51.6, "under": 46.2,
         "wire_ut": 19.8, "earth_ut": 16.6, "along": 1.3,
         "at_max": 2300, "off": 200, "loop_off": 160, "loop_end": 0.94, "falls": -60, "falls_lo": -71, "falls_hi": -52,
         "zero": -79, "paper_max": 2000, "paper_off": 34, "paper_lo": 28, "paper_hi": 42, "paper_falls": -21, "card_max": 1100,
         "card_falls": 137, "card_off": 2.3, "weight": 18.4}
#: Oersted's playback: (world seconds a played second, up to the world second): the first swings as they are, the dying ones
#: faster; the last swing to the east and the rest after it as they are again
_OERSTED = ((1.0, 10.0), (5.0, 34.0), (1.0, 40.0), (6.0, 84.4), (1.0, 88.0), (3.0, 114.0), (1.0, 121.0), (5.0, 148.0), (6.0, 174.0),
            (1.0, 184.0))


def played(table, start: float = 0.0) -> list[tuple[float, float | None]]:
    """(played seconds, speed) at which a speed table's parts begin; the last one is the end."""
    out, at, t = [], 0.0, start
    for speed, until in table:
        out.append((round(at, 6), speed))
        at += (until - t) / speed
        t = until
    return [*out, (round(at, 6), None)]


def played_at(table, world: float) -> float:
    """The played second of a world second."""
    at, t = 0.0, 0.0
    for speed, until in table:
        if world <= until:
            return round(at + (world - t) / speed, 3)
        at += (until - t) / speed
        t = until
    return round(at, 3)


def _script(table) -> list:
    return [{"at": at, "cmd": "speed", "args": {"value": v}} for at, v in played(table)[1:-1]]


def _at(k: int, plus: float = 0.0) -> float:
    """The played second of the start of stage ``k`` of Oersted's run."""
    return played_at(_OERSTED, sum(s[2] for s in N.STAGES[:k]) + plus)


RECORDINGS = [
    {"id": "oersted", "preset": "oersted", "seconds": round(played(_OERSTED)[-1][0]), "fps": 20, "speed": _OERSTED[0][0],
     "seed": 1, "poster": _at(1, 30.0), "script": _script(_OERSTED),
     "captions": [
         {"at": 0.0, "text": T("A compass needle in Moscow points to the north, along the Earth's field. A wire is stretched "
                               "3 cm above it, from the south to the north; there is no current yet."), "hold": 2.5},
         {"at": _at(1), "text": T("3 A to the north. The north pole swings to the west: to {a:.0f}° in {s:.2f} s and nearly "
                                  "back.", a=FACTS["first"], s=FACTS["first_s"])},
         {"at": _at(1, 10.0), "text": T("The pivot's friction stops it after {s:.1f} s at {a:.1f}° to the west: between the "
                                        "Earth's field, {H:.1f} µT, and the wire's, {B:.1f} µT, which points across the wire.",
                                        s=FACTS["rest_s"], a=FACTS["rest"], H=FACTS["earth_ut"], B=FACTS["wire_ut"])},
         {"at": _at(2), "text": T("The current is reversed: the needle turns to the east.")},
         {"at": _at(2, 6.0), "text": T("The swings die away in the pivot's friction (shown six times faster).")},
         {"at": _at(2, FACTS["east_s"]), "text": T("It rests, {s:.1f} s after the reversal, at {a:.1f}° to the east.", s=FACTS["east_s"],
                                                   a=FACTS["east"])},
         {"at": _at(3), "text": T("The current is off: the needle goes back to the north.")},
         {"at": _at(4), "text": T("The same wire 3 cm under the needle.")},
         {"at": _at(5), "text": T("3 A to the north again, and the needle turns to the east: under the wire and over it the "
                                  "field points to opposite sides. It goes round the wire.")},
         {"at": _at(6), "text": T("The current is off.")},
         {"at": _at(7), "text": T("The wire over the needle again, but laid from the west to the east.")},
         {"at": _at(8), "text": T("3 A to the east. The wire's field now points along the Earth's: the needle turns by about "
                                  "{a:.0f}° and stays.", a=FACTS["along"]), "hold": 3.0}]},
    {"id": "lets_go", "preset": "lets_go", "seconds": 62, "fps": 20, "speed": 1.0, "seed": 1, "poster": 14.0,
     "captions": [
         {"at": 0.0, "text": T("An iron core with a coil of 500 turns; its yoke of 1.88 kg is brought up to it. The iron is demagnetised, "
                               "there is no current yet."), "hold": 1.4},
         {"at": 1.5, "text": T("The current rises to 2.5 A: the core pulls the yoke with about {F:g} N.", F=FACTS["at_max"])},
         {"at": 6.6, "text": T("The stand goes down: the yoke hangs.")},
         {"at": 7.6, "text": T("The current goes back to zero …")},
         {"at": 12.6, "text": T("… and the yoke still hangs, held with {F:g} N, more than ten times its weight. (After 0.94 A, where LD's measured "
                                "loop ends, about {G:g} N would be left.)", F=FACTS["off"], G=FACTS["loop_off"])},
         {"at": 16.6, "text": T("Now a small current the other way. At {i:g} mA the pull is down to the yoke's weight, {W:g} N, and it "
                                "falls: before the field in the iron itself is gone, at {z:g} mA.", i=FACTS["falls"],
                                W=FACTS["weight"], z=FACTS["zero"])},
         {"at": 25.6, "text": T("Again, with a sheet of paper of 0.1 mm between the core and the yoke.")},
         {"at": 38.1, "text": T("With the current off only {F:g} N are left ({a:g}–{b:g}): the gap undoes the iron's memory.",
                                F=FACTS["paper_off"], a=FACTS["paper_lo"], b=FACTS["paper_hi"])},
         {"at": 44.2, "text": T("It falls already at {i:g} mA.", i=FACTS["paper_falls"])},
         {"at": 47.3, "text": T("Again, with a card of 0.5 mm.")},
         {"at": 54.7, "text": T("The current goes back, and at {i:g} mA, still the same way, the yoke falls: with no current only {F:g} N would "
                                "be left.", i=FACTS["card_falls"], F=FACTS["card_off"]), "hold": 3.0}]},
]

# --- the screens ------------------------------------------------------------------------------------------------------
_REST = {"events": {"rest": 1}, "after_s": 2.0, "max_world_s": 135.0}
_ALL = {"frames": "all"}
_STATIC = {"acts": "now", "time": "none", "frame_dt": 1.0, "stop": {"world_s": 1.0}, "traces": 0}
SCREENS = [
    {"id": "watch", "kind": "watch", "recording": "oersted", "more": ["lets_go"]},
    {"id": "needle", "kind": "explore", "label": T("Wire and needle"), "preset": "needle", "fixed": {},
     "controls": [named("place", T("Place on the Earth"), {k: p["label"] for k, p in K.PLACES.items()}, "moscow"),
                  named("wire", T("The wire"), {k: BN.WAY_NAMES[k] for k in ("over", "under", "across")}, "over"),
                  {"param": "dist_cm", "values": [2.0, 3.0, 5.0, 10.0], "default": 3.0},
                  {"param": "amps", "values": [-5.0, -3.0, -1.0, 1.0, 3.0, 5.0], "default": 3.0},
                  named("needle", T("Needle"), {"50": T("50 mm"), "100": T("100 mm")}, "50")],
     "acts": "next", "time": "flight", "fps": 20, "speed": 2.0, "stop": _REST, "overlays": ["fields"], "traces": 0,
     "readouts": ["rest", "t_rest", "tapped", "hold_lo", "hold_hi", "phi", "Bw", "H"]},
    {"id": "card", "kind": "explore", "label": T("Field pictures"), "preset": "card", "fixed": {},
     "controls": [named("source", T("The conductor"), BF.SOURCE_NAMES, "wire"),
                  {"param": "amps", "values": [-20.0, -10.0, 5.0, 10.0, 20.0], "default": 10.0},
                  {"param": "taps", "values": [0, 10, 30, 100], "default": 30},
                  named("earth", T("The Earth's field"), {"on": T("as in Moscow"), "off": T("switched off")}, "on")],
     **_STATIC, "overlays": ["compasses", "filings", "lines"],
     "readouts": ["at", "turned", "half", "reach", "reach_lo", "reach_hi"]},
    {"id": "magnets", "kind": "explore", "label": T("Magnets"), "preset": "magnets", "fixed": {},
     "controls": [named("pair", T("The magnets lie"), BM.ARRANGEMENT_NAMES, "ns"),
                  {"id": "gap", "label": T("Gap between the magnets"), "values": ["1", "5", "10", "20", "50", "100", "away"],
                   "labels": [*(T("{g} mm", g=g) for g in (1, 5, 10, 20, 50, 100)), T("the second bar taken away")],
                   "sets": {"gap_mm": [1.0, 5.0, 10.0, 20.0, 50.0, 100.0, 0.0]}, "default": "10"},
                  named("material", T("Material"), K.MATERIAL_NAMES, "alnico")],
     **_STATIC, "overlays": ["compasses", "filings", "lines", "force"],
     "readouts": ["force", "force2", "B50", "now", "left", "left2", "move"]},
    {"id": "coil", "kind": "explore", "label": T("Coil"), "preset": "coil", "fixed": {},
     "controls": [{"param": "length_cm", "values": [10.0, 15.0, 20.0, 30.0, 40.0], "default": 15.0},
                  {"param": "amps", "values": [-10.0, -8.0, -6.0, -4.0, -2.0, 2.0, 4.0, 6.0, 8.0, 10.0], "default": 10.0}],
     "acts": "now", "time": "axis", "axis": {"label": T("From the coil's middle"), "unit": T("cm"), "measurable": "x"},
     "stop": _ALL, "overlays": ["lines"], "traces": 0, "readouts": ["B", "share", "middle"]},
    {"id": "core", "kind": "explore", "label": T("Electromagnet"), "preset": "core", "fixed": {},
     "controls": [named("core", T("The coil's core"), BI.CORE_NAMES, "g0")],
     "acts": "now", "time": "axis", "axis": {"label": T("The current: up, back to 0, then backwards"), "unit": T("A"), "measurable": "amp"},
     "stop": _ALL, "overlays": ["graph"], "traces": 0, "readouts": ["B", "pull", "lo", "hi", "mass"]},
    {"id": "lab", "kind": "lab", "instruments": INSTRUMENTS, "steps": STEPS, "worksheet": WORKSHEET},
]

VIZ = {
    "id": "s29_magnetic_field",
    "title": T("The magnetic field of magnets and currents: Oersted's experiment, the electromagnet"),
    "summary": T("A compass needle under a wire, iron filings on a card, school bar magnets alone, in pairs and cut, a coil and "
                 "an electromagnet: every field computed from its currents and magnets, the needle with its pivot's friction, "
                 "a magnet with its material's own curve, the iron with its hysteresis."),
    "purpose": T("See which way a current turns a compass, what a magnet's field and force depend on, and why an electromagnet "
                 "still holds after the current is off; measure it as a class does, right and wrong ways alike."),
    "version": "1.0",
    "schema": SCHEMA,
    "simulation": Simulation,
    "audience": "school",
    "section": "electromagnetism",
    "ui": "school",
    "teaser": T("Switch on a wire over a compass and the needle swings aside. Then build the picture with filings, magnets and "
                "an electromagnet that does not let go."),
    "curriculum": [{"system": "FRP-OOO-2025-base", "grade": 8}, {"system": "FRP-SOO-2025-base", "grade": 11},
                   {"system": "AP2", "unit": 12}, {"system": "IB-2025", "topic": "D.2"}],
    "related": ["s31_induction", "s30_ampere_force", "s46_oscillating_circuit"],
    "recordings": RECORDINGS,
    "screens": SCREENS,
}
