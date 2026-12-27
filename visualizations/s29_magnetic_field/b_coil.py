# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S29's coil benches: ``CoilBench`` — B along the axis of LD's stretchable coil, an axis screen over the probe's place
(Explore «Coil»); ``CoilLabBench`` — the Hall probe's readings against the current (Lab work part 4)."""

from __future__ import annotations

import numpy as np

from lfphys.i18n import T
from lfviz.errors import Refusal

from .base import Bench, r_
from .engine import coil as C
from .engine import kit as K

MT = T("mT")
ENGINE = ["core.em.magnetic_field"]
PROBE_NAMES = {"good": T("along the axis, zeroed"), "tilt10": T("turned 10° from the axis, zeroed"),
               "tilt30": T("turned 30° from the axis, zeroed"), "raw": T("along the axis, not zeroed"),
               "tangential": T("the tangential sensor, zeroed")}
SPOTS = {"middle": T("the middle of the coil"), "off2": T("2 cm from the middle"), "off5": T("5 cm from the middle"),
         "end": T("the end of the coil")}

MEAS = [
    {"id": "x", "label": T("From the coil's middle"), "unit": T("cm")},
    {"id": "B", "label": T("B on the axis"), "unit": MT, "ref": "long", "ref_label": T("a long coil, µ₀NI/L")},
    {"id": "long", "label": T("A long coil: µ₀NI/L"), "unit": MT},
    {"id": "share", "label": T("B over the long coil's"), "unit": "%"},
    {"id": "middle", "label": T("B over that in the middle"), "unit": "%"},
]
MEAS_LAB = [
    {"id": "amp", "label": T("Current"), "unit": T("A")},
    {"id": "shown", "label": T("The Hall probe shows"), "unit": MT, "sigma": "err"},
    {"id": "err", "label": T("The probe's own accuracy, ±2 % ± 0.05 mT"), "unit": MT},
    {"id": "B", "label": T("B along the axis where the probe stands"), "unit": MT},
    {"id": "x", "label": T("From the coil's middle"), "unit": T("cm")},
]


def approximations(lab: bool) -> list:
    out = [T("the coil: 30 round turns of 80 mm at equal steps over its length, the current along their middles; the slope of a "
             "real winding is left out (0.01 % at the middle), and so are its leads"),
           T("the Earth's field (0.017 mT) is left out: a probe zeroed in its place takes it off with its own zero")]
    if lab:
        out.append(T("the Hall probe: LD's sensor 524 0381 on its range of ±10 mT, ±2 % of the reading and ±0.05 mT as printed; "
                     "its zero before “Compensation” 0.3 mT (assumed); the reading is the mean over its element of 1 × 1 × 3 mm "
                     "(assumed)"))
    else:
        out.append(T("a line of the picture gives the field's direction; between neighbouring lines runs the same flux through a "
                     "ring round the axis, so their density is not the strength: read it on the graph"))
    return out


def _bench(L: float, I: float) -> dict:
    n = K.COIL["turns"]
    return {"L": L, "I": I, "turns": n, "D": K.COIL["diameter"], "wire": K.COIL["wire"], "window": list(C.WINDOW),
            "places": [round(float(v), 6) for v in (np.arange(n) - 0.5 * (n - 1)) * L / n]}


def _limits(params):
    L, I = 0.01 * float(params["length_cm"]), float(params["amps"])
    if not (0.06 <= L <= 0.42):
        raise Refusal(T("the coil stretches from 6 to 42 cm"), T("take a length between them"))
    if abs(I) > K.COIL["I_max"]:
        raise Refusal(T("the coil carries {a:g} A at most", a=K.COIL["I_max"]), T("lower the current"))
    return L, I


class CoilBench(Bench):
    default_speed = 5.0

    @classmethod
    def check_params(cls, params):
        if _limits(params)[1] == 0:
            raise Refusal(T("without a current the coil has no field"), T("switch the current on"))

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        self.check_params(params)
        self.L, self.I = _limits(params)
        self.B = C.on_axis(self.L, self.I, C.PLACES)
        self.xs = [round(100 * x, 3) for x in C.PLACES]
        far = C.long_coil(self.L, self.I)
        self.rows = [({"x": x, "B": r_(1e3 * b, 6), "long": r_(1e3 * far, 6), "share": r_(100 * b / far, 5),
                       "middle": r_(100 * b / self.B[0], 5)}, {}) for x, b in zip(self.xs, self.B)]
        self.t = 0.0

    def engine_modules(self):
        return ENGINE

    def header(self):
        return {"title": T("The field of a coil"),
                "text": T("LD's stretchable coil of 30 turns: B on its axis from its middle outwards, the sum of its turns, beside "
                          "the formula of a long coil. Pull the coil out: the shorter it is, the farther it is from the "
                          "formula, and at its end only about half of the field is left."),
                "mode": "coil", "bench": {"kind": "coil", **_bench(self.L, self.I),
                                          "curve": [r["B"] for r, _ in self.rows]}, "measurables": MEAS,
                "units": {"t": T("cm"), "x": T("cm")}, "approximations": approximations(False), "actions": []}, {}

    def after_header(self):
        self.emit({"type": "data", "t": self.t, "what": "lines"}, C.picture(self.L))
        ref = C.loops(self.L, self.I, C.PLACES)
        k = int(np.argmax(np.abs(self.B / ref - 1)))
        self._check("turns", T("B on the axis where the two ways differ most"), 1e3 * self.B[k], 1e3 * ref[k], MT,
                    T("the engine's coil against the closed form of a turn's axis, µ₀Ia²/2(a² + x²)^{e}, summed over the 30 "
                      "turns", e="3/2"), tol=1e-9)
        self._check("diagonal", T("B in the middle"), 1e3 * self.B[0], 1e3 * C.diagonal(self.L, self.I), MT,
                    T("against µ₀NI/√(L² + D²), an evenly wound sheet of this length"), info=True)


class CoilLabBench(Bench):
    default_speed = 1.0

    @classmethod
    def check_params(cls, params):
        _limits({"length_cm": params["length_cm"], "amps": 1.0})
        if params.get("probe") not in C.HELD or params.get("spot") not in SPOTS:
            raise Refusal(T("the probe has no such place or position"), T("choose them from the lists"))

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        self.check_params(params)
        self.L = 0.01 * float(params["length_cm"])
        self.held = params["probe"]
        self.x = {"middle": 0.0, "off2": 0.02, "off5": 0.05, "end": 0.5 * self.L}[params["spot"]]
        self.xs = [float(i) for i in range(11)]
        per = float(C.on_axis(self.L, 1.0, self.x)[0])
        self.rows = []
        for I in self.xs:
            r = C.read(self.held, self.L, I, self.x)
            err = 0.02 * abs(r.shown) + 5e-3 * r.range
            self.rows.append(({"amp": I, "shown": r_(r.shown, 6), "err": r_(err, 3), "B": r_(1e3 * per * I, 6),
                               "x": round(100 * self.x, 3)}, {}))
        self.t = 0.0

    def engine_modules(self):
        return [*ENGINE, "theories.models.instruments_magnetic"]

    def header(self):
        element, tilt, zeroed = C.HELD[self.held]
        return {"title": T("The field of a coil: the Hall probe"),
                "text": T("LD's stretchable coil of 30 turns and an axial or tangential Hall probe on its axis: what the probe "
                          "shows as the current is raised from 0 to 10 A."),
                "mode": "coil_lab", "bench": {"kind": "coil", **_bench(self.L, 1.0),
                                              "probe": {"x": self.x, "tilt": tilt, "element": element, "zeroed": zeroed}},
                "measurables": MEAS_LAB, "units": {"t": T("A"), "x": T("cm")}, "approximations": approximations(True),
                "actions": []}, {}

    def after_header(self):
        self.emit({"type": "data", "t": self.t, "what": "lines"}, C.picture(self.L))
        b = 1e3 * float(C.on_axis(self.L, 10.0, self.x)[0])
        self._check("turns", T("B at the probe, 10 A"), b, 1e3 * float(C.loops(self.L, 10.0, self.x)[0]), MT,
                    T("the engine's coil against the closed form of a turn's axis, summed over the 30 turns"), tol=1e-9)
