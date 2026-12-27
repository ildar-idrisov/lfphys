# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S29's needle benches: ``NeedleBench`` — the current switched on over a needle at rest in the meridian (Explore «Wire and
needle», Lab work part 1), in time until the needle rests; ``OerstedBench`` — Oersted's experiment in stages (Watch)."""

from __future__ import annotations

import math

import numpy as np

from lfphys.core.em import magnetic_field as mf
from lfphys.i18n import T
from lfphys.theories.models import magnetic_needle as nd
from lfviz.errors import Refusal

from .base import Bench, fixed, r_
from .engine import kit as K
from .engine import needle as N

UT = T("µT")
WAY_NAMES = {"over": T("over the needle"), "under": T("under the needle"), "across": T("over it, across the meridian"),
             "beside": T("over it, the return lead 1 cm beside the wire"),
             "lead_under": T("over it, the return lead 5.5 cm under the needle")}
ENGINE = ["core.em.magnetic_field", "core.em.geomagnetic", "theories.models.magnetic_needle"]

MEAS = [
    {"id": "phi", "label": T("The north pole now (+ east, − west)"), "unit": "°"},
    {"id": "rest", "label": T("It comes to rest at"), "unit": "°"},
    {"id": "t_rest", "label": T("… after"), "unit": T("s")},
    {"id": "tapped", "label": T("Lightly tapped, it settles at"), "unit": "°"},
    {"id": "hold_lo", "label": T("The pivot can hold it from"), "unit": "°"},
    {"id": "hold_hi", "label": T("… to"), "unit": "°"},
    {"id": "Bw", "label": T("The wire's field at its middle"), "unit": UT, "ref": "endless",
     "ref_label": T("an endless wire")},
    {"id": "endless", "label": T("The field of an endless wire, µ₀I/2πd"), "unit": UT},
    {"id": "H", "label": T("The Earth's horizontal field"), "unit": UT},
]
MOVING = T("still swinging")


def approximations(place: str, way: str, needle: str) -> list:
    e = K.earth(place)
    out = [{"beside": T("the wire: 40 cm long, 4 mm thick, the current along its middle (Biot and Savart's law piece by piece), its "
                        "return lead at the same height 1 cm to the east of it"),
            "lead_under": T("the wire: 40 cm long, 4 mm thick, the current along its middle (Biot and Savart's law piece by piece), its "
                            "return lead 5.5 cm under the needle's middle")}.get(way) or
           T("the wire: 40 cm long, 4 mm thick, the current along its middle (Biot and Savart's law piece by piece); its "
             "leads go 0.5 m to the side of the wire"),
           T("the Earth's field by the World Magnetic Model 2025 for {place}, the beginning of 2026: {H:.2f} µT along the "
             "ground, {Z:.1f} µT down; the needle is balanced for its place, so the part down does not dip it; iron in the "
             "building is not modelled", place=K.PLACES[place]["label"], H=1e6 * e["H"], Z=1e6 * e["Z"]),
           T("the needle: {L:.0f} mm long, thin, a flat rhombus magnetised evenly along its length; how strongly (0.30 MA/m, "
             "assumed; 0.15–0.50 is possible) decides how fast it swings, not where it rests",
             L=1e3 * K.NEEDLES[needle]),
           T("the pivot: dry friction that can hold the needle {a:.1f}° off the meridian in Moscow (assumed: {lo:.1f}° a sharp "
             "pivot, {hi:.0f}° a worn one), the same torque everywhere; no damping by the air", a=K.PIVOT_DEG,
             lo=K.PIVOT_BAND[0], hi=K.PIVOT_BAND[1])]
    if way == "across":
        out.append(T("across the meridian: the wire is laid 2° off the right angle, as no hand lays it exactly; the angle "
                     "decides what happens when the wire's field is against the Earth's"))
    return out


class NeedleBench(Bench):
    """The needle at rest in the meridian; at t = 0 the current is switched on (``engine/needle.py``)."""

    default_speed = 2.0

    @classmethod
    def check_params(cls, params):
        if params.get("wire") not in N.WAYS or params.get("needle") not in K.NEEDLES or params.get("place") not in K.PLACES:
            raise Refusal(T("the bench has no such wire, needle or place"), T("choose them from the lists"))
        d, I = float(params["dist_cm"]), float(params["amps"])
        if not (0.5 <= d <= 30.0 and 0.0 < abs(I) <= K.WIRE["I_max"]):
            raise Refusal(T("the wire lies 0.5–30 cm from the needle and carries up to {I:g} A", I=K.WIRE["I_max"]),
                          T("bring the distance and the current into these limits"))

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        self.check_params(params)
        p = self.params
        self.way, self.I, self.d = p["wire"], float(p["amps"]), 0.01 * float(p["dist_cm"])
        self.place, self.needle = p["place"], p["needle"]
        self.H = K.horizontal(self.place)
        self.Bw = N.at_centre(self.way, self.I, self.d)
        self.still = N.still(self.way, self.I, self.d, self.place, self.needle)
        self.run = N.swung(self.way, self.I, self.d, self.place, self.needle)
        if self.run.rest is None:
            raise Refusal(T("the needle does not come to rest within {t:g} s", t=N.DURATION),
                          T("take a weaker current or a greater distance"))
        self.hold = N.band_at(self.still["bands"], self.run.rest)
        self.told = False

    def engine_modules(self):
        return ENGINE

    def _bench(self) -> dict:
        s = self.still
        other = [round(N.deg(N.wrapped(e)), 2) for e in s["stable"]
                 if abs(math.remainder(e - s["tapped"], 2 * math.pi)) > 1e-3]
        return {"kind": "needle", "way": self.way, "I": self.I, "d": self.d, "place": K.PLACES[self.place]["label"],
                "L": K.NEEDLES[self.needle], "path": [[r_(v, 6) for v in q] for q in N.path(self.way, self.d)],
                "wire_d": K.WIRE["diameter"], "H": r_(self.H), "Bw": [r_(v) for v in self.Bw],
                "hold": [r_(v) for v in self.hold], "tapped": r_(s["tapped"]), "other": other, "step": K.SCALE_STEP}

    def header(self):
        return {"title": T("A wire over a compass needle"),
                "text": T("A compass needle rests along the Earth's field. At the start the current in the wire is switched on: "
                          "the wire's field turns the needle, it swings against its pivot's friction and comes to rest. Its "
                          "motion is computed from the fields of the wire and the Earth at every point of the needle."),
                "mode": "needle", "bench": self._bench(), "measurables": MEAS, "units": {"t": T("s"), "x": T("m")},
                "approximations": approximations(self.place, self.way, self.needle), "actions": []}, {}

    def after_header(self):
        n, tau = nd.Needle(K.NEEDLES[self.needle]), nd.torque(nd.Needle(K.NEEDLES[self.needle]),
                                                              N.field(self.way, self.I, self.d, self.place))
        # the side: the wire's field over the needle by the cross product I dl × r alone, against where the pole goes
        path = N.path(self.way, self.d)
        dl, r = (path[1] - path[0]) * math.copysign(1.0, self.I), -0.5 * (path[0] + path[1])
        side = np.cross(dl, r)
        cos = float(np.dot(side[:2], self.Bw[:2]) / (np.linalg.norm(side[:2]) * np.linalg.norm(self.Bw[:2])))
        self._check("side", T("the direction of the wire's field at the needle"), cos, 1.0, "",
                    T("the cosine of the angle between the computed field of the wire with its leads and the direction of the "
                      "current × the way from the wire to the needle, both along the ground"), tol=1e-3)
        # the wire's own field against the closed form of a straight piece
        w = mf.Filament(path[:2], self.I).B(np.zeros(3))
        half = 0.5 * K.WIRE["length"]
        self._check("wire", T("the wire's field without its leads"), 1e6 * float(np.linalg.norm(w)),
                    1e6 * N.endless(self.I, self.d) * half / math.hypot(half, self.d), UT,
                    T("µ₀I/2πd · l/√(l² + d²), l half the wire's length"), tol=1e-9)
        # the energy: from the start to its last stop the field's work is the friction's
        worst, a = 0.0, self.run.start
        for _t, b in self.run.turns:
            loss = K.pivot().torque_per_moment * abs(b - a)
            if abs(b - a) > 1e-6:
                worst = max(worst, abs(tau.work(a, b) - loss) / (tau.largest * abs(b - a)))
            a = b
        self._check("work", T("the field's work between two stops of the needle"), worst, None, "",
                    T("against the friction's torque times the angle turned: the largest difference, over the largest torque "
                      "times the angle"), ok=worst < 1e-6)
        self._check("period", T("the needle's free small swings in the Earth's field alone"), n.period(self.H), None, T("s"),
                    T("by its assumed magnetisation: 0.15–0.50 MA/m would give {a:.2f}–{b:.2f} s",
                      a=nd.Needle(n.length, M=0.50e6).period(self.H), b=nd.Needle(n.length, M=0.15e6).period(self.H)),
                    info=True)

    def advance(self, t_target):
        if not self.told and t_target >= self.run.rest_time:
            self.told = True
            self.t = self.run.rest_time
            self.emit({"type": "event", "kind": "rest", "t": self.run.rest_time,
                       "text": T("the needle rests at {a:.1f}°", a=N.deg(self.run.rest)), "data": {}})
        self.t = float(t_target)

    def next_event_time(self):
        return None if self.told else self.run.rest_time

    def frame(self):
        """At t = 0 the current is only being switched on: nothing that it brings about has a value yet. Where a tapped needle
        settles is known from then on (a tap at any moment brings it there), the pivot's band once the needle rests in it."""
        s, t = self.still, min(self.t, self.run.end)
        on, still = self.t > 0.0, self.t >= self.run.rest_time
        meas = {"phi": fixed(N.deg(self.run.at(t)), 2), "rest": fixed(N.deg(self.run.rest), 2) if still else None,
                "t_rest": fixed(self.run.rest_time, 2) if still else None, "tapped": fixed(N.deg(s["tapped"]), 2) if on else None,
                "hold_lo": fixed(N.deg(self.hold[0]), 2) if still else None,
                "hold_hi": fixed(N.deg(self.hold[1]), 2) if still else None, "Bw": r_(1e6 * math.hypot(self.Bw[0], self.Bw[1]), 5),
                "endless": r_(1e6 * N.endless(self.I, self.d), 5), "H": r_(1e6 * self.H, 5)}
        out = {"meas": meas}
        if on and not still:
            out["meas_note"] = {k: MOVING for k in ("rest", "t_rest", "hold_lo", "hold_hi")}
        return out, {}


# --- Oersted's experiment (Watch) -------------------------------------------------------------------------------------------
class OerstedBench(Bench):
    """The stages of ``engine/needle.STAGES`` one after another, every needle let go where the one before left it."""

    default_speed = 1.0

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        self.place, self.needle = "moscow", N.STAGE_NEEDLE
        self.H = K.horizontal(self.place)
        self.stages = N.story(self.place)
        self.told = 0

    def engine_modules(self):
        return ENGINE

    def header(self):
        st = [{"way": s["way"], "I": s["I"], "t0": s["t0"], "path": [[r_(v, 6) for v in q] for q in N.path(s["way"], N.STAGE_D)],
               "Bw": [r_(v) for v in N.at_centre(s["way"], s["I"], N.STAGE_D)]} for s in self.stages]
        return {"title": T("Oersted's needle"),
                "text": T("A wire over a compass needle, the current switched on, reversed and switched off; the wire under the "
                          "needle; the wire across the meridian. Between the stages the wire is laid anew with the current "
                          "off."),
                "mode": "oersted", "bench": {"kind": "needle", "d": N.STAGE_D, "place": K.PLACES[self.place]["label"],
                                             "L": K.NEEDLES[self.needle], "wire_d": K.WIRE["diameter"], "H": r_(self.H),
                                             "step": K.SCALE_STEP, "stages": st},
                "measurables": [], "units": {"t": T("s"), "x": T("m")},
                "approximations": approximations(self.place, "across", self.needle), "actions": []}, {}

    def after_header(self):
        m = min(s["swing"].margin for s in self.stages)
        self._check("margin", T("how far the needle's closest stop was from a tie"), m, None, "",
                    T("at a stop the friction holds the needle or lets it go; the difference of the two torques over the "
                      "largest one, against 10⁻⁸ of the integration"), ok=m > 1e-6)

    def stage(self, t: float) -> int:
        return max(k for k, s in enumerate(self.stages) if k == 0 or t >= s["t0"] - 1e-9)

    def advance(self, t_target):
        while self.told < len(self.stages):
            s = self.stages[self.told]
            at = s["t0"] + s["swing"].rest_time
            if at > t_target:
                break
            self.told += 1
            if s["I"]:
                self.emit({"type": "event", "kind": "rest", "t": at,
                           "text": T("the needle rests at {a:.1f}°", a=N.deg(s["swing"].rest)), "data": {}})
        self.t = float(t_target)

    def frame(self):
        k = self.stage(self.t)
        s = self.stages[k]
        phi = s["swing"].at(min(max(self.t - s["t0"], 0.0), s["swing"].end))
        return {"stage": k, "phi": fixed(N.deg(phi), 2)}, {}
