# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S29's filings' card: ``CardBench`` — small compasses, iron filings and field lines round a wire, a loop and a coil, and the
map a probe is read from (Explore «Field pictures»)."""

from __future__ import annotations

import numpy as np

from lfphys.core.em.magnetic_field import MU0
from lfphys.i18n import T
from lfviz.errors import Refusal

from .base import Bench, r_
from .engine import card as C
from .engine import kit as K
from .engine import maps as M

MT, UT = T("mT"), T("µT")
SOURCE_NAMES = {"wire": T("a straight wire through the card"), "loop": T("a loop of 80 mm"),
                "coil": T("a coil of 30 turns, 15 cm long")}
PLACE_NAMES = {"wire": T("B 20 mm from the wire"), "loop": T("B in the middle of the loop"),
               "coil": T("B in the middle of the coil")}
FORMULAS = {"wire": T("an endless wire, µ₀I/2πd"), "loop": T("one turn, µ₀I/2a"), "coil": T("a long coil, µ₀NI/L")}


def measurables(source: str) -> list:
    return [
        {"id": "at", "label": PLACE_NAMES[source], "unit": MT, "ref": "formula", "ref_label": FORMULAS[source]},
        {"id": "formula", "label": T("The formula there"), "unit": MT},
        {"id": "turned", "label": T("Filings within 10° of the field"), "unit": "%", "ref": "random",
         "ref_label": T("thrown at random")},
        {"id": "random", "label": T("… thrown at random"), "unit": "%"},
        {"id": "half", "label": T("Half of the full order where B is above"), "unit": MT},
        {"id": "reach", "label": T("… that is, up to this far from the middle of the wire"), "unit": T("mm")},
        {"id": "reach_lo", "label": T("… with taps of 10 ms"), "unit": T("mm")},
        {"id": "reach_hi", "label": T("… with taps of 40 ms"), "unit": T("mm")},
    ]


def approximations(source: str, taps: int, earth: bool) -> list:
    leads = {"wire": T("the wire: 40 cm long, 4 mm thick, straight up through the middle of the card; its leads are left out "
                       "(the makers do not say where they go): at 5 A a return wire 0.5 m away would turn a compass 5 cm from the "
                       "wire by up to some 20°"),
             "loop": T("the loop: one round turn of 80 mm, the wire 4 mm thick, standing half above the card; its leads are "
                       "left out"),
             "coil": T("the coil: 30 round turns of 80 mm over 15 cm, standing half above the card; its leads and the slope of "
                       "its winding are left out")}[source]
    out = [leads,
           T("the filings: 3000 iron rods of 1 × 0.25 mm, µ = 0.3 on the card (assumed), each for itself. Real filings also "
             "attract one another and stick together end to end, so a real picture has chains; here there are none"),
           T("a tap throws every rod up for 20 ms without spinning it (assumed; no source gives it): the distance to which the "
             "filings turn hangs on that") if taps else
           T("without a tap a rod begins to turn only where the field's torque overcomes its friction on the card: above {b:.2f} mT "
             "for this rod (0.4–2.6 mT over the shapes and the friction of real ones); rods that lie at every angle reach half of "
             "the full order only in the stronger field given beside the card", b=1e3 * _threshold()),
           T("a line shows the field's direction; its density shows the strength only round the straight wire (equal steps of the "
             "flux between the lines, the same step at every current). Read B on the probe") if source == "wire" else
           T("a line shows the field's direction only: between neighbouring lines runs the same flux through a ring round the "
             "axis. Read B on the probe")]
    if earth:
        if source != "wire":
            out.append(T("a line of B has no end. With the Earth's field the lines near a turn do not close in the plane of the card: "
                         "they wind round the turn, each time a little farther out. A line is drawn to the card's edge, into a "
                         "turn's copper or until it comes back to itself"))
        out.append(T("the Earth's field in Moscow, {H:.2f} µT along the card to the north, acts on the compasses, the filings and "
                     "the lines alike", H=1e6 * K.horizontal("moscow")))
    else:
        out.append(T("the Earth's field is switched off for the compasses, the filings and the lines alike: no real card is "
                     "without it"))
    return out


def _threshold() -> float:
    from lfphys.theories.models.iron_filings import Filing  # noqa: PLC0415

    return Filing().threshold()


class CardBench(Bench):
    @classmethod
    def check_params(cls, params):
        if params.get("source") not in C.SOURCES or not 0 <= int(params.get("taps", 0)) <= 300:
            raise Refusal(T("the card has no such source or number of taps"), T("choose them from the lists"))
        if not 0.5 <= abs(float(params["amps"])) <= K.WIRE["I_max"]:
            raise Refusal(T("the apparatus carries 0.5–{a:g} A", a=K.WIRE["I_max"]), T("choose a current between them"))

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        self.check_params(params)
        p = params
        self.source, self.I, self.taps, self.earth = p["source"], float(p["amps"]), int(p["taps"]), p["earth"] == "on"
        self.field = C.field(self.source, self.I, self.earth)
        self.map = C.card_map(self.field)
        self.rods = C.filings(self.field, self.taps)
        self.at, self.ref = C.reading(self.source, self.I)
        self.xs = [0.0]

    def engine_modules(self):
        return ["core.em.magnetic_field", "core.em.geomagnetic", "theories.models.iron_filings"]

    def header(self):
        k = K.COIL["turns"]
        shape = {"wire": {"d": K.WIRE["diameter"]}, "loop": {"D": K.LOOP["diameter"], "d": K.LOOP["wire"]},
                 "coil": {"D": K.COIL["diameter"], "d": K.COIL["wire"], "L": C.COIL_LENGTH,
                          "places": [round(float(v), 6) for v in (np.arange(k) - 0.5 * (k - 1)) * C.COIL_LENGTH / k]}}
        return {"title": T("Field pictures on a card"),
                "text": T("A card with iron filings and small compasses round a current. Every filing and every compass turns in the "
                          "field computed where it lies; the lines are followed through the same field. Put the probe on the "
                          "card to read B."),
                "mode": "card", "bench": {"kind": "card", "source": self.source, "I": self.I, "taps": self.taps,
                                          "earth": self.earth, "half": list(C.HALF), "step": C.STEP, "rod": 1e-3,
                                          "low": M.LOW, "decade": M.STEP, "none": M.NONE, **shape[self.source]},
                "measurables": measurables(self.source), "units": {"t": T("s"), "x": T("mm")},
                "approximations": approximations(self.source, self.taps, self.earth), "actions": []}, {}

    def after_header(self):
        m, r = self.map, self.rods
        self.emit({"type": "data", "t": 0.0, "what": "map"}, M.pack(m["B"][..., 0], m["B"][..., 1], m["inside"]))
        self.emit({"type": "data", "t": 0.0, "what": "lines"}, C.lines(self.source, self.I, self.earth))
        self.emit({"type": "data", "t": 0.0, "what": "places"}, {"xy": np.round(r.X[:, :2] / 1e-5).astype(np.int16)})
        self.emit({"type": "data", "t": 0.0, "what": "rods"}, {"angle": M.pack_angles(r.angle)})
        flat = float(np.nanmax(np.abs(m["B"][..., 2]))) / float(np.nanmax(np.hypot(m["B"][..., 0], m["B"][..., 1])))
        self._check("flat", T("the part of B across the card, of its largest part along it"), flat, None, "",
                    T("the current's plane of symmetry lies in the card: compasses, filings and lines there see the whole field"),
                    ok=flat < 1e-9)
        if self.source == "wire":
            b, d = self._ampere()
            self._check("ampere", T("the field round the wire on a circle of 30 mm: its mean along the circle"), 1e3 * b, 1e3 * d, MT,
                        T("the wire's own field against µ₀I/2πd · h/√(h² + d²), h half the wire's length"), tol=1e-9)
        else:
            self._check("middle", T("B in the middle"), 1e3 * self.at, 1e3 * self._middle(), MT,
                        T("the engine's turns against the closed form of a turn's axis"), tol=1e-9)

    def _ampere(self):
        d, h = 0.030, 0.5 * K.WIRE["length"]
        a = (np.arange(12) + 0.5) / 12 * 2 * np.pi
        P = d * np.stack([np.cos(a), np.sin(a), 0 * a], -1)
        B = C.source("wire", self.I).B(P)
        along = np.mean(-np.sin(a) * B[:, 0] + np.cos(a) * B[:, 1])
        return abs(float(along)), MU0 * abs(self.I) / (2 * np.pi * d) * h / np.hypot(h, d)

    def _middle(self):
        from .engine import coil as CO  # noqa: PLC0415

        if self.source == "coil":
            return abs(float(CO.loops(C.COIL_LENGTH, self.I, 0.0)[0]))
        return C.reading("loop", self.I)[1]

    def frame(self):
        half = C.half_field(self.taps)
        meas = {"at": r_(1e3 * self.at, 5), "formula": r_(1e3 * self.ref, 5), "turned": r_(100 * C.turned(self.rods), 3),
                "random": r_(2 * C.TURNED / 180 * 100, 3), "half": r_(1e3 * half, 3), "reach": None, "reach_lo": None,
                "reach_hi": None}
        notes = {}
        if self.source == "wire":
            # (the wire's copper is no place for a filing)
            nowhere = T("nowhere: at the wire's surface B is only {b:.2f} mT", b=1e3 * C.at_surface(self.I))
            hops = {"reach": C.HOP, **(dict(zip(("reach_lo", "reach_hi"), C.HOP_BAND)) if self.taps else {})}
            for k, hop in hops.items():
                at = C.reach(self.I, C.half_field(self.taps, hop))
                if at > 0.5 * K.WIRE["diameter"]:
                    meas[k] = r_(1e3 * at, 3)
                else:
                    notes[k] = nowhere
            if not self.taps:
                notes.update({k: T("no taps") for k in ("reach_lo", "reach_hi")})
        else:
            notes = {k: T("only round a straight wire") for k in ("reach", "reach_lo", "reach_hi")}
        out = {"meas": meas}
        if notes:
            out["meas_note"] = notes
        return out, {}
