# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S24: Ohm's law and the resistance of a wire (school, FRP grades 8 and 10; EX4 design
``lfphys/sources/explore_EX4_2026-12-07_design.md`` §1, §2.3–§2.5, §4.1, §5–§7; step W24).

What the run computes (README.md of this folder has the model in full): a fixed bench (``engine/bench.py``) of the
laboratory supply Agilent E3610A, a switch, copper leads, Fluke 87V meters placed by the set-up's slots and an element —
a Vishay PR02 resistor at the temperature its own power gives its film, or a wire of 3B Scientific's resistance
apparatus (constantan as ISOTAN, brass as CuZn37) heated by its current in still air, its temperature a state of the
circuit — or, in Lab part 3, a PHYWE slide rheostat by two or three terminals with a PR02 load; solved by the engine's
network solver (``lfphys.theories.approx.circuits``). From the moment the switch closes: every branch's current and
every node's voltage, the wire's temperature and resistance, what each meter shows, a fuse or the supply's current
limit when they act.

The screens: Watch (``ohm``: one wire at four voltages; ``warm``: brass and a thin constantan wire warming;
``pair``: the length and the cross-section), Explore «Current and voltage» (the element × the supply, 30 s after the
switch), and Lab work, a narrow bench in three parts (current against voltage and resistance with the meters placed
right and wrong; the resistance of a wire with the meters, an ohmmeter and a micrometer; regulating the current with a
rheostat), nothing hidden and nothing judged, with a task sheet the teacher may change. No law parameter (school).
"""

from __future__ import annotations

import math

import numpy as np
from lfviz.headless import PointRefused
from lfviz.params import Param, Schema
from lfviz.sim import Simulation as BaseSimulation

from lfphys.core import data_alloys as DA
from lfphys.i18n import T
from lfphys.theories.models import instruments_electric as M
from lfphys.theories.models import resistance_wire as RW

from .engine import bench as B

DIG = 7
I_FLOOR = 10 * B.IABSTOL   # A: the least residue floor of a branch current (``bench.residue_floors``)

ELEMENT_LABELS = {
    "r10": T("resistor 10 Ω"), "r20": T("resistor 20 Ω"), "r47": T("resistor 47 Ω"), "r100": T("resistor 100 Ω"),
    "c035": T("constantan 0.35 mm"), "c05": T("constantan 0.5 mm"), "c07": T("constantan 0.7 mm"),
    "c10": T("constantan 1.0 mm"), "brass": T("brass 0.5 mm"),
    "pair_s": T("two 0.7 mm in series"), "pair_p": T("two 0.7 mm in parallel"),
}
#: the short names the schematic writes beside the element
ELEMENT_VALUE = {"r10": "10 Ω", "r20": "20 Ω", "r47": "47 Ω", "r100": "100 Ω", "c035": "CuNi 0.35 mm",
                 "c05": "CuNi 0.5 mm", "c07": "CuNi 0.7 mm", "c10": "CuNi 1.0 mm", "brass": "CuZn 0.5 mm",
                 "pair_s": "CuNi 0.7 mm", "pair_p": "CuNi 0.7 mm"}
AMMETER_LABELS = {"series": T("in series"), "across": T("across the element")}
INPUT_LABELS = {"mA": T("mA input (0.44 A fuse)"), "A": T("A input (11 A fuse)")}
VOLTMETER_LABELS = {"element": T("across the element"), "element_ammeter": T("across the element and the ammeter"),
                    "series": T("in series")}
CONNECTION_LABELS = {"series": T("end A and the slider (in series)"), "divider": T("three terminals (a divider)"),
                     "ends": T("the two fixed ends")}
LOAD_LABELS = {"r10": T("resistor 10 Ω"), "r47": T("resistor 47 Ω")}

SCHEMA = Schema([
    Param("bench", T("Bench"), "select", "element",
          options=[("element", T("an element on the supply")), ("rheostat", T("a rheostat and a load"))]),
    Param("element", T("Element"), "select", "c05", options=list(ELEMENT_LABELS.items()),
          show_if={"bench": ["element"]},
          help=T("A Vishay PR02 resistor (2 W, ±5 %) or a wire of 3B Scientific's resistance apparatus 1009949 (each "
                 "wire 1 m long between its sockets).")),
    Param("U", T("Supply voltage"), "float", 1.0, unit=T("V"), min=0.0, max=15.0, show_if={"bench": ["element"]},
          help=T("The voltage set on the laboratory supply Agilent E3610A: its 8 V range (current limit 3 A) up to 8 V, "
                 "its 15 V range (limit 2 A) above.")),
    Param("ammeter", T("Ammeter"), "select", "series", options=list(AMMETER_LABELS.items()),
          show_if={"bench": ["element"]},
          help=T("A Fluke 87V on a current input: in series with the element (the right place) or across it.")),
    Param("input", T("Ammeter's input"), "select", "A", options=list(INPUT_LABELS.items()),
          show_if={"bench": ["element"]},
          help=T("The mA input: a 1.8 Ω burden behind a 0.44 A fuse, ranges 60 and 400 mA. The A input: 0.03 Ω behind "
                 "an 11 A fuse, ranges 6 and 10 A.")),
    Param("voltmeter", T("Voltmeter"), "select", "element", options=list(VOLTMETER_LABELS.items()),
          show_if={"bench": ["element"]},
          help=T("A Fluke 87V on its voltage input (10 MΩ): across the element (the right place), across the element "
                 "and the ammeter together, or in series.")),
    Param("ohmmeter", T("Ohmmeter on the cold element first"), "bool", False, show_if={"bench": ["element"]},
          help=T("Part 2: a third Fluke 87V on its 600 Ω range (1 mA test current) on the element through two copper "
                 "leads for 1 s with the supply's switch open; its reading is held (HOLD) when it is lifted off and "
                 "the switch closes.")),
    Param("connection", T("Rheostat's connection"), "select", "series", options=list(CONNECTION_LABELS.items()),
          show_if={"bench": ["rheostat"]},
          help=T("A PHYWE slide rheostat 100 Ω (1.25 A) on the supply at 4 V: by end A and its slider, by its two fixed "
                 "ends, or by all three terminals as a voltage divider with the load between the slider and end B.")),
    Param("x", T("Slider's position"), "float", 0.5, min=0.0, max=1.0, show_if={"bench": ["rheostat"]},
          help=T("The share of the winding between end A and the slider (0: the slider at A, 1: at B).")),
    Param("load", T("Load"), "select", "r10", options=list(LOAD_LABELS.items()), show_if={"bench": ["rheostat"]}),
    Param("span", T("Time computed after the switch closes"), "float", 30.0, unit=T("s"), min=0.5, max=120.0,
          help=T("How long after the switch closes the bench is computed; later frames hold its last state.")),
], presets={
    "explore": {"label": T("An element on the supply, with an ammeter and a voltmeter"),
                "params": {"bench": "element", "element": "c05", "U": 1.0, "ammeter": "series", "input": "A",
                           "voltmeter": "element", "span": 30.0}},
    "ohm": {"label": T("A constantan wire at four voltages"),
            "params": {"bench": "element", "element": "c05", "U": 1.0, "ammeter": "series", "input": "A",
                       "voltmeter": "element", "span": 4.0}},
    "warm": {"label": T("The brass wire warms"),
             "params": {"bench": "element", "element": "brass", "U": 1.0, "ammeter": "series", "input": "A",
                        "voltmeter": "element", "span": 30.0}},
    "hot": {"label": T("The thin constantan wire at 2 A"),
            "params": {"bench": "element", "element": "c035", "U": 12.0, "ammeter": "series", "input": "A",
                       "voltmeter": "element", "span": 30.0}},
    "pair": {"label": T("One 0.7 mm wire, two in series, two in parallel"),
             "params": {"bench": "element", "element": "c07", "U": 1.0, "ammeter": "series", "input": "A",
                        "voltmeter": "element", "span": 4.0}},
    "iu": {"label": T("A resistor with an ammeter and a voltmeter"),
           "params": {"bench": "element", "element": "r20", "U": 3.0, "ammeter": "series", "input": "mA",
                      "voltmeter": "element", "span": 2.0}},
    "wire": {"label": T("The ohmmeter on the cold wire, then the supply"),
             "params": {"bench": "element", "element": "c05", "U": 1.0, "ammeter": "series", "input": "A",
                        "voltmeter": "element", "ohmmeter": True, "span": 30.0}},
    "rheostat": {"label": T("A rheostat and a load"),
                 "params": {"bench": "rheostat", "connection": "series", "x": 0.5, "load": "r10", "span": 2.0}},
})

MEAS_ELEMENT = [
    {"id": "t_s", "label": T("Time since the switch closed"), "unit": "s"},
    {"id": "U_el", "label": T("Voltage on the element"), "unit": "V"},
    {"id": "I_el", "label": T("Current through the element"), "unit": "A"},
    {"id": "R_el", "label": T("R = U/I of the element"), "unit": "Ω", "ref": "R20", "ref_label": T("at 20 °C")},
    {"id": "R20", "label": T("The element's resistance at 20 °C"), "unit": "Ω"},
    {"id": "T_el", "label": T("Element's temperature (a wire's mean, a resistor's film)"), "unit": "°C"},
    {"id": "P_el", "label": T("Power of the element"), "unit": "W"},
    {"id": "U_out", "label": T("Supply's terminals"), "unit": "V"},
    {"id": "U_V", "label": T("Voltmeter"), "unit": "V", "sigma": "U_V_err",
     "error_note": T("the manual's accuracy: ±(0.05 % of the reading + 1 count) on 6 V")},
    {"id": "U_V_err", "label": T("Voltmeter's accuracy"), "unit": "V"},
    {"id": "I_A", "label": T("Ammeter"), "unit": "A", "sigma": "I_A_err",
     "error_note": T("the manual's accuracy: ±(0.2 % of the reading + 2 or 4 counts) by the range")},
    {"id": "I_A_err", "label": T("Ammeter's accuracy"), "unit": "A"},
]
MEAS_OHM = [
    {"id": "R_ohm", "label": T("Ohmmeter (held)"), "unit": "Ω", "sigma": "R_ohm_err",
     "error_note": T("the manual's accuracy on 600 Ω: ±(0.2 % of the reading + 2 counts)")},
    {"id": "R_ohm_err", "label": T("Ohmmeter's accuracy"), "unit": "Ω"},
]
MEAS_WIRE = [
    {"id": "d_mm", "label": T("Micrometer: the wire's diameter"), "unit": "mm"},
    {"id": "l_m", "label": T("Length of the conductor"), "unit": "m"},
    {"id": "n_w", "label": T("Wires side by side"), "unit": ""},
]


def _r(x, digits: int = DIG):
    if x is None:
        return None
    x = float(x)
    if not math.isfinite(x):
        return None
    return 0.0 if x == 0.0 else float(f"{x:.{digits}g}")


def _text(r, mA: bool = False) -> str:
    """A meter's display as a text with its unit (the mA input shows mA, its ranges' unit)."""
    if r is None:
        return ""
    if r.shown is None:
        return "OL"
    if mA:
        nd = max(0, -int(math.floor(math.log10(r.resolution * 1e3) + 1e-9)))
        return f"{r.shown * 1e3:.{nd}f} mA"
    return f"{r.text} {r.unit}"


_CACHE: dict = {}


def bench_of(s: B.Setup) -> B.Bench:
    """The bench of a set-up (a small cache: Lab work's references and the tests ask for the same set-ups again)."""
    if s not in _CACHE:
        if len(_CACHE) > 16:
            _CACHE.pop(next(iter(_CACHE)))
        _CACHE[s] = B.Bench(s)
    return _CACHE[s]


class Simulation(BaseSimulation):
    default_speed = 1.0
    speed_range = (1e-3, 100.0)

    @classmethod
    def check_params(cls, params):
        if params.get("bench", "element") == "element" and float(params.get("U", 1.0)) > 15.0 * 1.05:
            raise PointRefused(T("The supply E3610A gives at most {v:.2f} V", v=15.0 * 1.05),
                               T("lower the supply voltage"))

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        self.s = B.Setup.of(params)
        try:
            self.b = bench_of(self.s)
        except B.BenchRefused as exc:
            raise PointRefused(exc.text, exc.hint) from exc
        self.t_on = self.b.t_on
        self.wire = self.s.bench == "element" and B.ELEMENTS[self.s.element][0] != "pr02"
        self.k_sent = -1
        self.n_events = 0
        self.closed = False
        self.limit_sent = False
        self.checks_done = set()
        self.t = 0.0
        b = self.b
        on = np.nonzero(b.t > self.t_on + 1e-12)[0]
        lim = [k for k in on if b.current_limited(k)]
        self.k_limit = int(lim[0]) if lim else None

    def engine_modules(self):
        mods = ["theories.approx.circuits", "theories.models.circuit_parts", "theories.models.instruments_electric",
                "core.data:copper_iacs"]
        if self.wire:
            mods += ["theories.models.resistance_wire",
                     "core.data_alloys:" + ("cuzn37" if self.s.element == "brass" else "isotan")]
        return mods

    # --- the header ------------------------------------------------------------------------------------------------------
    def _approximations(self):
        s = self.s
        out = [
            T("lumped elements (Kirchhoff's laws): the bench is about 1 m across, so the field crosses it in a few "
              "nanoseconds"),
            T("the switch, the sockets and the plugs: ideal contacts (no data for a school switch or a 4 mm socket "
              "were found); the switch's lead is one element with it"),
            T("the leads at 20 °C: their own warming is not computed (at 3 A a 10 K rise of both would change the "
              "brass circuit's current by less than 0.4 %)"),
            T("the voltmeter's input capacitance (< 100 pF) left out: with the bench's resistances its time constant "
              "is below 10 ns"),
            T("a meter's display: one pole reaching 80 % of a step in 100 ms (the manual's response); its four "
              "updates a second are not modelled"),
            T("the supply E3610A: the output resistance bounded by its load regulation, the current limit as an "
              "instant crossover from constant voltage to constant current (its 50 µs recovery not modelled)"),
        ]
        if s.bench == "element" and B.ELEMENTS[s.element][0] != "pr02":
            out += [
                T("the wire: one temperature for the whole wire (its ends through the fin solution), in still, "
                  "unbounded air far from other bodies (the apparatus's base and the neighbouring wires not "
                  "modelled); natural convection by Churchill and Chu's correlation, whose published neighbours give "
                  "a rise from about 20 % lower to 15 % higher (the drawer shows Kuehn and Goldstein's); the emittance "
                  "taken at the high end of the band 0.03–0.56 (no sheet prints a wire's; the drawer shows the low "
                  "end)"),
                T("the wire at its nominal diameter and the alloy's nominal resistivity (the wire table's limits shown "
                  "in the drawer); the apparatus names only «constantan» and «brass»: ISOTAN and CuZn37 are "
                  "assumptions"),
            ]
            if B.ELEMENTS[s.element][0] in ("pair_s", "pair_p"):
                out.append(T("the pair's jumpers between the sockets: ideal"))
        if s.bench == "rheostat" or (s.bench == "element" and B.ELEMENTS[s.element][0] == "pr02"):
            out.append(T("the resistor PR02 at its marked value and the middle of its temperature-coefficient band "
                         "(the sheet allows ±5 % and ±250 ppm/K: the drawer shows the band at the run's power); its film "
                         "at the steady temperature of its power at once (the sheet prints no thermal time constant), "
                         "the whole film at its hot spot"))
        if s.bench == "rheostat":
            out.append(T("the rheostat: a uniform winding at its marked 100 Ω, a continuous slider, no contact "
                         "resistance, no self-heating"))
        if s.ohmmeter:
            out.append(T("the ohmmeter's test leads taken as the bench's copper leads, 0.5 m of 0.5 mm² each (Fluke "
                         "prints no test lead's resistance); its relative mode (REL) not modelled"))
        if self.wire:
            out.append(T("the micrometer: the wire at its nominal diameter, read to the nearest 0.01 mm with ±7 µm (the "
                         "maximum permissible error and half a graduation); the wire's flattening under the ratchet "
                         "not modelled"))
        return out

    def _netlist(self):
        net = {k: list(v) for k, v in self.b.netlist.items()}
        if "RH" in net:                         # the schematic's rheostat pins: a, b, w
            a, w, bb = net["RH"]
            net["RH"] = [a, bb, w]
        if "PS" in net:
            net["PS"] = net["PS"][:2]
        return net

    def header(self):
        s, b = self.s, self.b
        d = b.describe()
        if s.bench == "element":
            title = T("Ohm's law: {el} at {u} V", el=ELEMENT_LABELS[s.element], u=f"{s.U:g}")
            text = T("A laboratory supply drives the element through a switch and copper leads; Fluke 87V meters are "
                     "placed in or across the circuit. The switch closes at t = 0 (in part 2, after the ohmmeter has "
                     "read the cold element). Kirchhoff's laws are solved in this run by the engine with the element's "
                     "own law — a wire heated by its current and cooled by the air, or a resistor at its film's "
                     "temperature — and the meters' and the supply's own resistances, limits and fuses: every "
                     "current, voltage and temperature and what the meters show are the run's.")
            slots = {"element": B.ELEMENTS[s.element][0].replace("pr02", "resistor"), "ammeter": s.ammeter,
                     "voltmeter": s.voltmeter, "ohmmeter": "on" if s.ohmmeter else "off"}
            meas = MEAS_ELEMENT + (MEAS_OHM if s.ohmmeter else []) + (MEAS_WIRE if self.wire else [])
            labels = {"element": ELEMENT_VALUE[s.element], "input": s.input}
        else:
            title = T("A rheostat by {c}, load {l}", c=CONNECTION_LABELS[s.connection], l=LOAD_LABELS[s.load])
            text = T("The supply at 4 V drives a load through a PHYWE slide rheostat connected by two or three of its "
                     "terminals; an 87V ammeter (mA input) is in series with the load, a voltmeter across it. The "
                     "engine solves Kirchhoff's laws for the rheostat's two sections at the slider's position, the "
                     "load at its film's temperature, the meters and the leads.")
            slots = {"connection": s.connection}
            meas = MEAS_ELEMENT
            labels = {"element": ELEMENT_VALUE[s.load], "x": s.x, "input": "mA"}
        h = {
            "title": title, "text": text,
            "circuit": {"netlist": self._netlist(), "slots": slots, "probes": {}},
            "plot": {"t_span": b.t_end, "I_max": b.i_limit * 1.05, "t_on": self.t_on,
                     "T_max": self._t_max(), "wire": self.wire},
            "bench": {**{k: v for k, v in d.items() if k in ("r_lead", "r_out", "i_limit", "range", "U", "t_on", "span",
                                                            "R20")},
                      **labels},
            "measurables": meas, "units": {"t": T("s")}, "actions": [],
            "approximations": self._approximations(),
        }
        return h, {}

    def _t_max(self):
        """The plot's temperature axis (°C): the run's largest temperature rounded up to 50 °C, at least 50 °C."""
        b = self.b
        hi = max(b.element_temperature(k) for k in range(0, b.t.size, max(1, b.t.size // 200)))
        hi = max(hi, b.element_temperature(b.t.size - 1))
        return float(max(50.0, 50.0 * math.ceil(hi / 50.0 + 1e-9)))

    def after_header(self):
        self._send(0.0)

    # --- time --------------------------------------------------------------------------------------------------------------
    def advance(self, t_target):
        self.t = float(t_target)
        self._send(self.t)

    def max_step(self):
        return 0.1

    def _send(self, t):
        b = self.b
        k = b.index_at(t)
        if k > self.k_sent:
            sl = slice(self.k_sent + 1, k + 1)
            n = k - self.k_sent
            disp = b.disp["AM"][sl] if "AM" in b.disp else np.full(n, np.nan)
            temp = np.array([b.element_temperature(j) for j in range(self.k_sent + 1, k + 1)])
            rows = np.column_stack([b.t[sl], -b.i["PS"][sl], b.v["a"][sl] - b.v["b"][sl], temp, disp]).astype(np.float32)
            self.emit({"type": "samples", "t": float(b.t[k]), "n": int(rows.shape[0])}, {"s": rows})
            self.k_sent = k
        if not self.closed and t >= self.t_on - 1e-12:
            self.closed = True
            text = (T("the ohmmeter is lifted off with its reading held, and the switch closes") if self.s.ohmmeter
                    else T("the switch closes"))
            self.emit({"type": "event", "kind": "switch", "t": self.t_on, "text": text, "data": {}})
        while self.n_events < len(b.events) and b.events[self.n_events]["t"] <= t + 1e-12:
            e = b.events[self.n_events]
            self.n_events += 1
            self._event(e)
        if not self.limit_sent and self.k_limit is not None and t >= float(b.t[self.k_limit]) - 1e-12:
            self.limit_sent = True
            tl = float(b.t[self.k_limit])
            self.emit({"type": "event", "kind": "limit", "t": tl,
                       "text": T("the supply reaches its current limit, {i:g} A: it now holds the current, and its "
                                 "voltage falls below the setting", i=b.i_limit),
                       "data": {"t_s": tl - self.t_on}})
        kc = b.index_at(self.t_on + 1e-6)
        if "cold" not in self.checks_done and t >= float(b.t[kc]) - 1e-12 and b.t[kc] > self.t_on:
            self.checks_done.add("cold")
            self._check_cold(kc)
        for ta in (1.0, float(self.s.span)):
            key = f"at{ta:g}"
            if key not in self.checks_done and t >= self.t_on + ta - 1e-9:
                self.checks_done.add(key)
                self._checks(b.index_at(self.t_on + ta))

    def _event(self, e):
        kind, el, te = e.get("kind"), e.get("element"), float(e["t"])
        data = {"t_s": te - self.t_on}
        if kind == "blown":
            self.emit({"type": "event", "kind": "fuse", "name": el, "t": te, "data": data, "notify": True,
                       "text": T("the ammeter's fuse clears: its current input is open")})
        elif kind == "over_P":
            self.emit({"type": "event", "kind": "over_P", "name": el, "t": te, "data": data, "notify": True,
                       "text": T("the resistor takes more than its rated 2 W")})
        elif kind == "over_hot_spot":
            self.emit({"type": "event", "kind": "over_hot_spot", "name": el, "t": te, "data": data, "notify": True,
                       "text": T("the resistor's film passes the sheet's hot-spot limit of 220 °C")})
        elif kind == "over_U":
            self.emit({"type": "event", "kind": "over_U", "name": el, "t": te, "data": data, "notify": True,
                       "text": T("the voltage across the resistor passes its limit √(2 W · R)")})
        elif kind == "beyond_data":
            self.emit({"type": "event", "kind": "beyond_data", "name": el, "t": te, "data": data, "notify": True,
                       "text": T("the wire passes the temperature where its alloy's data end: beyond it the run "
                                 "continues the last data")})
        else:
            self.emit({"type": "event", "kind": str(kind), "name": el, "t": te, "data": data,
                       "text": T("the part {name}: {kind}", name=str(el), kind=str(kind))})

    # --- checks ------------------------------------------------------------------------------------------------------------
    def _check(self, cid, label, value, ref, unit, tol, note, ok=None, info=False, t=None):
        value = None if value is None else float(value)
        ref = None if ref is None else float(ref)
        rel = (value - ref) / ref if (ref not in (None, 0.0) and value is not None) else None
        m = {"type": "check", "t": self.t if t is None else t, "id": cid, "label": label, "value": value, "ref": ref,
             "unit": unit, "rel": rel, "tol": tol, "group": "", "note": note}
        if ok is not None:
            m["ok"] = bool(ok)
        if info:
            m["info"] = True
        self.emit(m)

    def _check_cold(self, k):
        b = self.b
        ref = B.resistive_solve(b, k)["I"]
        val = b.supply_current(k)
        if ref > 1e-9:
            self._check("cold", T("current 1 µs after the switch closes"), val, ref, "A", 1e-5,
                        T("against the bench's resistances solved on their own by a nodal solve written beside the "
                          "engine (each wire at its resistance at that moment, a resistor at its own law, the meters' "
                          "burdens and inputs, the leads, the supply's output resistance and its current limit); "
                          "tolerance 10⁻⁵, the solver's 10⁻⁶ per step"), t=float(b.t[k]))

    def _checks(self, k):
        b, s = self.b, self.s
        tk = float(b.t[k])
        info = b.tr
        i_max = float(np.max(np.abs(b.i["PS"][: k + 1]))) or 1e-300
        floor = 2.3e-16 * max(s.supply_U, 1e-3) / (b.r_lead * i_max)
        tol = max(1e-9, 4.0 * floor)
        self._check("tellegen", T("the solver's consistency: Kirchhoff's laws (Tellegen)"), info.tellegen, None, "",
                    tol, T("the largest |Σp| over the run's largest |p|: Kirchhoff's current law weighted by the node "
                           "voltages, so it checks the solver's equations, whatever the parts' laws; tolerance 10⁻⁹ or "
                           "four times the rounding of a node voltage at this current, {f:.1e}", f=floor),
                    ok=info.tellegen <= tol, t=tk)
        en = info.energy()
        etol = max(1e-7, 4.0 * floor)
        note = T("the energy the supply gave, integrated step by step, against the heat the parts' own laws give and "
                 "the change of their stored energy: |residual| over the largest of them; it checks the integration, "
                 "whatever the parts' laws")
        if self.wire:
            note = T("{n} A wire's row balances by construction (its electric power is booked as heat): the wire's "
                     "thermal balance is tested elsewhere, against an independent integration and a steady energy "
                     "balance (lfphys/tests/test_resistance_wire.py).", n=note)
        self._check("energy", T("the solver's consistency: energy quadrature"), en["relative"], None, "", etol, note,
                    ok=en["relative"] <= etol, t=tk)
        if tk > self.t_on:
            ref = B.resistive_solve(b, k)["I"]
            val = b.supply_current(k)
            if ref > 1e-9:
                self._check("resistive", T("the supply's current against the resistive network"), val, ref, "A", 1e-5,
                            T("the bench at this moment solved as resistors by a nodal solve written beside the engine: "
                              "each wire at R(T) of the run's temperature, a resistor at its own law, a cleared fuse "
                              "at the engine's 10¹² Ω of an open fuse ([error in earlier]: it was taken as ∞, 10⁻⁵ "
                              "apart beside the voltmeter's 10 MΩ); tolerance 10⁻⁵"), t=tk)
        for n, w in b.wires.items():
            self._check_wire(n, w, k)
        if b.resistors:
            self._check_resistor(k)
        if b.rheostat is not None:
            rc = b.rheostat_currents(k)
            chk = b.rheostat.check(rc["a"], -rc["b"])
            self._check("rheostat", T("the rheostat's largest section current against its rating"),
                        chk["I_max_winding"], chk["I_rated"], "A", None,
                        T("PHYWE rates the 100 Ω winding 1.25 A (its safety note says 0.95 A)"), info=True, t=tk)
        if s.ohmmeter and s.bench == "element":
            self._check_ohmmeter()

    def _check_wire(self, n, w, k):
        b = self.b
        tk = float(b.t[k])
        a, c = b.netlist[n]
        u = abs(b.volt(a, k) - b.volt(c, k))
        Tk = float(b.T[n][k])
        name = T("wire 1") if n == "W1" else T("wire 2")
        st = w.steady(U=u)
        # the small-signal thermal time at this voltage: between constant voltage and constant current (the bench's
        # series resistance and the supply's limit lie between); the longer one
        tau = max(w.time_constant(st["T"], U=u), w.time_constant(st["T"], I=st["I"]))
        last = max([self.t_on] + [float(e["t"]) for e in b.events if e.get("kind") == "blown" and float(e["t"]) <= tk])
        age = tk - last
        if u <= 0.0:
            return
        if age >= 10.0 * tau:
            self._check(f"steady_{n}", T("{name}: its temperature", name=name), Tk, st["T"], "K", 1e-4,
                        T("against the steady state at the wire's voltage (electric power = convection + radiation + "
                          "the ends' conduction), {n:.0f} of its thermal times ({tau:.3g} s) after the circuit last "
                          "changed", n=age / tau, tau=tau), t=tk)
        else:
            self._check(f"steady_{n}", T("{name}: its temperature", name=name), Tk, st["T"], "K", 1e-4,
                        T("still warming: {n:.1f} of its thermal times ({tau:.3g} s) since the circuit last changed; "
                          "the steady state at this voltage is the reference", n=age / tau, tau=tau), info=True, t=tk)
        if n == "W1" and tk >= b.t_end - 1e-9:      # the bands once, at the span's end
            key = w.name
            nom, lo, hi = RW.r20_band(key)
            self._check("r20_band", T("the wire's resistance at 20 °C (a value, not a check)"), w.R20, None, "Ω", None,
                        T("its nominal resistivity × l/A; the wire table allows {lo:.4g}–{hi:.4g} Ω for this diameter "
                          "(a real wire lies anywhere in it)", lo=lo, hi=hi), info=True, t=tk)
            lo_eps = RW.wire_3b(key, emissivity="low").steady(U=u)["T"]
            kg = RW.wire_3b(key, correlation="kuehn_goldstein").steady(U=u)["T"]
            self._check("t_band", T("the steady temperature by other models (a value, not a check)"),
                        st["T"] - 273.15, None, "°C", None,
                        T("at this voltage the run's model gives {t:.1f} °C; with the emittance at the band's low end "
                          "(0.03) {e:.1f} °C, with Kuehn and Goldstein's correlation {g:.1f} °C", t=st["T"] - 273.15,
                          e=lo_eps - 273.15, g=kg - 273.15), info=True, t=tk)

    def _check_resistor(self, k):
        b = self.b
        tk = float(b.t[k])
        el = b.resistors["R1"]
        u = b.element_voltage(k)
        st = el.state(u)
        ref = u / st["R"]
        self._check("ohm", T("the resistor's current against Ohm's law at its own resistance"),
                    b.element_current(k), ref if abs(ref) > 0 else None, "A", 1e-9,
                    T("U / R(T) with R at its film's temperature (the PR02's law)"), t=tk)
        lo, hi = el.part.drift_band(st["P"])
        self._check("drift", T("the resistor's possible resistance at this power (a value, not a check)"),
                    st["R"], None, "Ω", None,
                    T("computed at its marked {r:g} Ω; the sheet allows ±5 % and a temperature coefficient of ±250 ppm/K "
                      "with the film at {tf:.1f} °C ({p:.3g} W × 75 K/W above the air): a real PR02 lies within "
                      "{lo:.4g}–{hi:.4g} Ω", r=el.part.R_nom, tf=st["T_film"], p=st["P"], lo=lo, hi=hi),
                    info=True, t=tk)

    def _check_ohmmeter(self):
        b = self.b
        kh = max(0, int(np.searchsorted(b.t, self.t_on + 1e-12, side="right")) - 1)
        while kh > 0 and b.t[kh] >= self.t_on - 1e-12:
            kh -= 1
        r = b.ohm_reading(kh)
        val = r.value
        ref = B.resistance_seen(b, kh, "o1", "o2")
        self._check("ohmmeter", T("the ohmmeter's value against the network it sees"), val, ref, "Ω", 1e-6,
                    T("the element at its temperature, the two copper leads ({l:.4f} Ω each) and the meters across it, "
                      "solved by a nodal solve written beside the engine; the display rounds it to 0.1 Ω",
                      l=b.r_lead), t=float(b.t[kh]))

    # --- frames ------------------------------------------------------------------------------------------------------------
    def _currents(self, k):
        """The branches' currents of sample k for the schematic. A current below its element's residue floor
        (``bench.residue_floors``: ten times what a double's rounding of the largest node voltage drives through the
        element, plus the solver's absolute current tolerance) is the solver's residue, not a current, and is drawn as 0;
        the smallest current the bench carries, the lifted ohmmeter lead's 7.3 V / 10¹² Ω = 7.3 pA, stays above its
        floor. [error in earlier] (review R-S4a V3) the return lead showed «0.00266 pA» with an arrow while the switch was
        open (at other moments its residue reaches 10⁻¹³ A beside the ohmmeter's 7.3 V)."""
        b = self.b
        fl = B.residue_floors(b, k)
        out = {}
        for n, v in b.i_full.items():
            if n == "RH":
                rc = b.rheostat_currents(k)
                out.update({"RH.a": rc["a"], "RH.w": rc["w"], "RH.b": rc["b"]})
            else:
                out[n] = float(v[k, 0])
        return {n: (0.0 if abs(v) < fl.get(n.split(".")[0], I_FLOOR) else _r(v, 10)) for n, v in out.items()}

    def frame(self):
        b, s = self.b, self.s
        k = b.index_at(self.t)
        tk = float(b.t[k])
        on = tk > self.t_on + 1e-12 and self.t > self.t_on + 1e-12
        blown = {e["element"]: True for e in b.events[: self.n_events] if e.get("kind") == "blown"}
        meta = {"circuit": {"i": self._currents(k), "v": {n: _r(x[k], 10) for n, x in b.v.items()}, "t": tk},
                "switches": {"S": on, **({"SO": not on} if s.ohmmeter and s.bench == "element" else {})},
                "blown": blown}
        readings, notes = {}, {}
        rv = b.reading("VM", k) if "VM" in b.has else None
        ra = b.reading("AM", k) if "AM" in b.has else None
        ro = b.ohm_reading(k)
        mA = s.input == "mA" or s.bench == "rheostat"
        if rv is not None:
            readings["VM"] = _text(rv)
        if ra is not None:
            readings["AM"] = _text(ra, mA=mA)
        if ro is not None:
            readings["OM"] = (_text(ro) + (" H" if on else "")) if ro.shown is not None else "OL"
        meta["readings"] = readings
        u = b.element_voltage(k)
        i = b.element_current(k)
        R20 = B.r20_of(s.element) if s.bench == "element" else float(B.ELEMENTS[s.load][1])
        m = {"t_s": _r(self.t - self.t_on, 9) if on else None, "U_el": _r(u), "I_el": _r(i),
             "R_el": _r(u / i) if abs(i) > 1e-12 else None, "R20": _r(R20),
             "T_el": _r(b.element_temperature(k), 6), "P_el": _r(u * i), "U_out": _r(b.supply_voltage(k))}
        if m["R_el"] is None:
            notes["R_el"] = T("no current flows through the element")
        for key, rd in (("U_V", rv), ("I_A", ra)):
            if rd is None:
                continue
            if rd.shown is None:
                m[key] = None
                notes[key] = self._ol_note(k) if key == "I_A" else T("the display reads OL")
            else:
                m[key], m[key + "_err"] = rd.shown, _r(rd.err_high, 3)
        if ro is not None:
            if ro.shown is None:
                notes["R_ohm"] = T("the display reads OL")
            else:
                m["R_ohm"], m["R_ohm_err"] = ro.shown, _r(ro.err_high, 3)
        if self.wire:
            g = B.wire_geometry(s.element)
            mic = b.micrometer()
            m.update(d_mm=_r(mic.shown * 1e3, 6), l_m=g["l"], n_w=g["n"])
        meta["meas"] = {kk: v for kk, v in m.items() if v is not None}
        if notes:
            meta["meas_note"] = notes
        return meta, {}

    def _ol_note(self, k):
        """Why the ammeter reads OL (computed): the current through its mA input beyond the 600.0 mA its display holds,
        and when its 0.44 A fuse clears at that current by the fuse's curve (or that the sheet's curve gives no time)."""
        b = self.b
        i = abs(float(b.i["AM"][k]))
        fuse = M.INSTRUMENTS[B.METER]["data"]["fuse"]["mA"]
        tc = M.clearing_time(fuse, i)
        i_end, t_end = M.curve_end(fuse)
        when = (T("at a time the sheet does not give: its curve ends at {i:.4g} A ({te:.3g} s)", i=i_end, te=t_end)
                if not math.isfinite(tc) else T("after {s:.3g} s at this current", s=tc))
        return T("the display reads OL: {i:.3g} A flows through the mA input, beyond the 600.0 mA its display holds; "
                 "its 0.44 A fuse clears {when}", i=i, when=when)

    # --- Lab work's computed values ---------------------------------------------------------------------------------------
    @classmethod
    def lab_reference(cls, step_id, fixed, values, reference=None):
        """The world's computed values for a lab step's laws (listed in the drawer under «Computed for this bench», never
        beside the student's fit): part 1 ``r10`` … ``r100`` (closed form: with the voltmeter across the resistor and
        the ammeter in series, the ammeter carries the resistor's and the voltmeter's currents, so U/I = R ∥ 10 MΩ);
        part 2 ``rho_c`` (constantan's nominal resistivity, ISOTAN's 49 µΩ·cm)."""
        if step_id == "iu" and reference in ("r10", "r20", "r47", "r100"):
            r = float(B.ELEMENTS[reference][1])
            r_v = M.INSTRUMENTS[B.METER]["data"]["R_in"]
            g = r * r_v / (r + r_v)
            return {"value": g, "unit": T("Ω"), "label": T("slope of U against I, the {r:g} Ω resistor", r=r),
                    "how": T("the formula: with the voltmeter across the resistor and the ammeter in series, the ammeter "
                             "carries the resistor's current and the voltmeter's, so U/I = R·R_V/(R + R_V) with the "
                             "marked R = {r:g} Ω and R_V = 10 MΩ: {g:.6g} Ω; a real PR02 lies within ±5 % of its mark, "
                             "and its film's temperature may move it by up to ±250 ppm/K", r=r, g=g),
                    "kind": "closed form"}
        if step_id == "wire" and reference == "rho_c":
            rho = DA.ISOTAN["rho20"] * 1e6          # Ω·mm²/m
            return {"value": rho, "unit": T("Ω·mm²/m"), "label": T("slope of R against l/A, constantan"),
                    "how": T("the data sheet: ISOTAN's resistivity at 20 °C, 49 µΩ·cm = {r:.3g} Ω·mm²/m (its "
                             "tolerance ±10 %); the bench's constantan wires are computed at it, so their cold R over "
                             "l/A has this slope; a warm wire's changes by less than 0.3 % (its temperature "
                             "coefficient), brass's lies far below it", r=rho),
                    "kind": "closed form"}
        raise ValueError(T("no law {ref} for the step {step}", ref=str(reference), step=step_id))


# --- the screens (design §4.1) ----------------------------------------------------------------------------------------------
def _sel(cid, label, values, labels, param, default):
    return {"id": cid, "label": label, "values": list(values), "labels": labels, "sets": {param: list(values)},
            "default": default}


_U_EXPLORE = [0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0, 5.5, 6.0]
_EXPLORE_ELEMENTS = ["r10", "r47", "c035", "c05", "c10", "brass", "pair_s", "pair_p"]
_ELEMENT = _sel("elem", T("Element"), _EXPLORE_ELEMENTS, [ELEMENT_LABELS[e] for e in _EXPLORE_ELEMENTS], "element",
                "c05")
_RESISTOR = _sel("res", T("Resistor"), list(B.RESISTORS), [ELEMENT_LABELS[e] for e in B.RESISTORS], "element", "r20")
_WIRE = _sel("wire", T("Wire"), list(B.WIRES), [ELEMENT_LABELS[e] for e in B.WIRES], "element", "c05")
_AMM = ["series_mA", "series_A", "across_mA", "across_A"]
_AMMETER = {"id": "amm", "label": T("Ammeter"), "values": _AMM,
            "labels": [T("in series, mA input"), T("in series, A input"), T("across the element, mA input"),
                       T("across the element, A input")],
            "sets": {"ammeter": [a.split("_")[0] for a in _AMM], "input": [a.split("_")[1] for a in _AMM]},
            "default": "series_mA"}
_VM = ["element", "element_ammeter", "series"]
_VOLTMETER = _sel("vm", T("Voltmeter"), _VM, [VOLTMETER_LABELS[v] for v in _VM], "voltmeter", "element")
_VM2 = _sel("vm", T("Voltmeter"), _VM[:2], [VOLTMETER_LABELS[v] for v in _VM[:2]], "voltmeter", "element")
_INPUT = _sel("inp", T("Ammeter's input"), ["A", "mA"], [INPUT_LABELS["A"], INPUT_LABELS["mA"]], "input", "A")
_CONN = _sel("conn", T("Rheostat's connection"), list(B.CONNECTIONS), [CONNECTION_LABELS[c] for c in B.CONNECTIONS],
             "connection", "series")
_LOAD = _sel("ld", T("Load"), list(B.LOADS), [LOAD_LABELS[c] for c in B.LOADS], "load", "r10")
_X = [round(0.1 * k, 1) for k in range(11)]

INSTRUMENTS = {
    "voltmeter": {"kind": "readout", "label": T("Voltmeter (Fluke 87V, V input; error: the manual's accuracy)"),
                  "unit": "V", "division": 0.0001, "reads": "U_V", "sigma": "U_V_err",
                  "error_note": T("the manual's accuracy: ±(0.05 % of the reading + 1 count) on 6 V")},
    "ammeter": {"kind": "readout", "label": T("Ammeter (Fluke 87V, current input; error: the manual's accuracy)"),
                "unit": "A", "division": 0.00001, "reads": "I_A", "sigma": "I_A_err",
                "error_note": T("the manual's accuracy: ±(0.2 % of the reading + 2 or 4 counts) by the range")},
    "ohmmeter": {"kind": "readout", "label": T("Ohmmeter (Fluke 87V, 600 Ω range, its reading held; error: the "
                                               "manual's accuracy)"), "unit": "Ω", "division": 0.1,
                 "reads": "R_ohm", "sigma": "R_ohm_err",
                 "error_note": T("the manual's accuracy on 600 Ω: ±(0.2 % of the reading + 2 counts)")},
    "micrometer": {"kind": "readout", "label": T("Micrometer (Mitutoyo 103-137): the wire's diameter"), "unit": "mm",
                   "division": 0.01, "error": 0.007, "reads": "d_mm",
                   "error_note": T("±7 µm: the maximum permissible error (±2 µm) and half a graduation")},
    "length": {"kind": "readout", "label": T("Length of the conductor between the sockets"), "unit": "m",
               "division": 0.001, "error": 0.0, "reads": "l_m",
               "error_note": T("the apparatus's wires are 1000 mm (two in series: 2000 mm), taken as exact: no "
                               "tolerance is printed")},
    "count": {"kind": "counter", "label": T("Wires side by side"), "unit": "", "error": 0, "reads": "n_w"},
    "clock": {"kind": "readout", "label": T("Clock: the time since the switch closed"), "unit": "s", "division": 0.1,
              "error": 0.0, "error_note": T("the world's clock: the moment shown"), "reads": "t_s"},
    "slider": {"kind": "readout", "label": T("The slider's position: the share of the winding from end A"), "unit": "",
               "division": 0.1, "error": 0.0, "reads": "control:x",
               "error_note": T("the bench's setting: the slider set at tenths of the winding")},
}

# The texts of STEPS and WORKSHEET (titles, goals, hints, the FRP names, the task sheet's goal, bench, procedure, record
# and variants) and their translations in locales/ are Site Materials: CC BY-NC-SA 4.0 (LICENSE.md §1 item 8, §9). The
# code and the other data around them stay under LicenseRef-lfphys-Research-1.0.
STEPS = [
    {"id": "iu", "title": T("Current against voltage and resistance"),
     "goal": T("Find how the current through a resistor depends on the voltage across it and on its resistance. Choose "
               "a resistor, set the supply, place the meters, close the switch and read both meters once they have "
               "settled."),
     "hint": T("the ammeter goes in series with the resistor and the voltmeter across it; try the other places and the "
               "other input too and see what the meters read; R = U/I is a column of the table. A PR02 is rated 2 W"),
     "preset": "iu", "fixed": {},
     "controls": [dict(_RESISTOR), {"param": "U", "values": _U_EXPLORE, "default": 3.0, "label": T("Supply"),
                                    "unit": T("V")},
                  dict(_AMMETER), dict(_VOLTMETER)],
     "instruments": ["voltmeter", "ammeter", "clock"],
     "columns": [{"id": "U", "label": T("U, V"), "from": "voltmeter"},
                 {"id": "I", "label": T("I, A"), "from": "ammeter"},
                 {"id": "t", "label": T("t, s"), "from": "clock"},
                 {"id": "R", "label": T("R = U / I, Ω"), "expr": "U / I"},
                 {"id": "P", "label": T("P = U·I, W"), "expr": "U * I"}],
     "plot": {"x": "I", "y": "U", "fit": "line0", "fits": ["line0", "line", "quadratic"]},
     "laws": [{"x": "I", "y": "U", "model": "line0", "quantity": "slope", "unit": T("Ω"), "reference": r,
               "label": T("slope of U against I, the {r:g} Ω resistor", r=float(B.ELEMENTS[r][1]))}
              for r in B.RESISTORS],
     "frame_dt": 0.2, "stop": {"world_s": 2.0}, "drop": {"types": ["samples"]},
     "readouts": ["t_s", "U_V", "I_A", "T_el"], "overlays": ["voltages"]},
    {"id": "wire", "title": T("The resistance of a wire"),
     "goal": T("Find how a wire's resistance depends on its length, its cross-section and its material. Read the "
               "ohmmeter on the cold wire and the micrometer; then close the switch and read the voltmeter and the "
               "ammeter; compute R = U/I, the wire's cross-section and the resistivity."),
     "hint": T("the two 0.7 mm wires in series are twice as long, in parallel twice as thick; read the meters soon "
               "after the switch closes and again later: a wire warms; the cross-section is π·d²/4"),
     "preset": "wire", "fixed": {},
     "controls": [dict(_WIRE), {"param": "U", "values": [0.5, 1.0, 2.0, 3.0], "default": 1.0, "label": T("Supply"),
                                "unit": T("V")},
                  dict(_VM2), dict(_INPUT)],
     "instruments": ["voltmeter", "ammeter", "clock", "ohmmeter", "micrometer", "length", "count"],
     "columns": [{"id": "U", "label": T("U, V"), "from": "voltmeter"},
                 {"id": "I", "label": T("I, A"), "from": "ammeter"},
                 {"id": "t", "label": T("t, s"), "from": "clock"},
                 {"id": "R0", "label": T("R ohmmeter, Ω"), "from": "ohmmeter"},
                 {"id": "d", "label": T("d, mm"), "from": "micrometer"},
                 {"id": "l", "label": T("l, m"), "from": "length"},
                 {"id": "n", "label": T("wires"), "from": "count"},
                 {"id": "R", "label": T("R = U / I, Ω"), "expr": "U / I"},
                 {"id": "S", "label": T("A = n·π·d²/4, mm²"), "expr": "n * pi * d ^ 2 / 4"},
                 {"id": "lS", "label": T("l / A, m/mm²"), "expr": "l / S"},
                 {"id": "rho", "label": T("ρ = R·A / l, Ω·mm²/m"), "expr": "R * S / l"},
                 {"id": "rho4", "label": T("R·n·π·d² / l (the diameter for the radius), Ω·mm²/m"),
                  "expr": "R * n * pi * d ^ 2 / l"}],
     "plot": {"x": "lS", "y": "R", "fit": "line0", "fits": ["line0", "line"]},
     "laws": [{"x": "lS", "y": "R", "model": "line0", "quantity": "slope", "unit": T("Ω·mm²/m"),
               "label": T("slope of R against l/A, constantan"), "reference": "rho_c"}],
     "frame_dt": 1.0, "stop": {"world_s": B.T_OHM + 30.0}, "drop": {"types": ["samples"]},
     "readouts": ["t_s", "U_V", "I_A", "R_ohm", "T_el"], "overlays": ["voltages"]},
    {"id": "rheostat", "title": T("Regulating the current"),
     "goal": T("Regulate the current through a load with a slide rheostat: connect it by end A and the slider, by its "
               "two fixed ends, or as a divider by all three terminals; move the slider and read the ammeter and the "
               "voltmeter."),
     "hint": T("the ammeter is in series with the load, the voltmeter across it; compare the three connections over "
               "the slider's whole travel"),
     "preset": "rheostat", "fixed": {},
     "controls": [{"param": "x", "values": _X, "default": 0.5, "label": T("Slider")}, dict(_CONN), dict(_LOAD)],
     "instruments": ["slider", "voltmeter", "ammeter"],
     "columns": [{"id": "x", "label": T("slider"), "from": "slider"},
                 {"id": "U", "label": T("U, V"), "from": "voltmeter"},
                 {"id": "I", "label": T("I, A"), "from": "ammeter"},
                 {"id": "R", "label": T("R = U / I, Ω"), "expr": "U / I"}],
     "plot": {"x": "x", "y": "I", "fit": "line", "fits": ["line", "quadratic"]},
     "frame_dt": 0.2, "stop": {"world_s": 2.0}, "drop": {"types": ["samples"]},
     "readouts": ["t_s", "U_V", "I_A", "T_el"], "overlays": ["voltages"]},
]

WORKSHEET = {
    "frp": [
        {"system": "FRP-OOO-2025-base", "programme": T("Russian federal programme, basic level, grades 7–9 (2025)"),
         "grade": 8, "kind": "lab", "part": "iu",
         "name": T("“A study of how the current through a resistor depends on the resistor's resistance and on the "
                   "voltage across it”")},
        {"system": "FRP-OOO-2025-base", "programme": T("Russian federal programme, basic level, grades 7–9 (2025)"),
         "grade": 8, "kind": "lab", "part": "wire",
         "name": T("“Experiments showing how a conductor's electric resistance depends on its length, its "
                   "cross-sectional area and its material”")},
        {"system": "FRP-OOO-2025-base", "programme": T("Russian federal programme, basic level, grades 7–9 (2025)"),
         "grade": 8, "kind": "lab", "part": "rheostat", "name": T("“Measuring and regulating the current”")},
        {"system": "FRP-SOO-2025-base", "programme": T("Russian federal programme, basic level, grades 10–11 (2025)"),
         "grade": 10, "kind": "demonstration", "part": "wire",
         "name": T("“How the resistance of cylindrical conductors depends on their length, cross-sectional area and "
                   "material”")},
    ],
    "goal": T("Find how the current through a conductor depends on the voltage across it, what its resistance depends "
              "on, and how the meters' places and a rheostat change what flows and what the meters read."),
    "bench": [
        T("A laboratory supply Agilent E3610A (0–8 V with a 3 A current limit, up to 15 V with 2 A), a switch, copper "
          "leads of 0.5 m and 0.5 mm², and Fluke 87V multimeters: a voltmeter (10 MΩ), an ammeter (its mA input with "
          "a 0.44 A fuse, or its A input with an 11 A fuse) and, in part 2, an ohmmeter."),
        T("Part 1: Vishay PR02 resistors of 10, 20, 47 and 100 Ω (2 W, ±5 %). Part 2: 3B Scientific's resistance "
          "apparatus — wires 1 m long of constantan 0.35, 0.5, 0.7 (two) and 1.0 mm and of brass 0.5 mm — and a "
          "micrometer Mitutoyo 103-137. Part 3: a PHYWE slide rheostat 100 Ω (1.25 A) on the supply at 4 V with a "
          "load of 10 or 47 Ω."),
        T("The switch closes at t = 0 and the clock counts from then (in part 2 the ohmmeter is on the cold wire for "
          "1 s before). The meters can be placed in series with the element or across it; the computed circuit is the "
          "one drawn."),
    ],
    "procedure": [
        T("Part 1: with the ammeter in series and the voltmeter across the resistor, set each voltage, close the switch "
          "and read both meters; plot U against I for each resistor and fit a line through the origin. Then move the "
          "voltmeter across the resistor and the ammeter, or the ammeter across the resistor, and note what changes."),
        T("Part 2: for each wire read the ohmmeter and the micrometer, then U and I after the switch closes; compute R, "
          "A and ρ; plot R against l/A. Read the brass wire soon after the switch closes and again after 30 s."),
        T("Part 3: for each connection move the slider from end A to end B and read I and U; plot I against the "
          "slider's position."),
    ],
    "record": [
        T("the table of each part with every reading and its error"),
        T("the plots: U against I (part 1), R against l/A (part 2), I against the slider's position (part 3), with the "
          "fits you chose"),
        T("your conclusion for each part: what the measurements show, and what the meters' places and the moment of "
          "reading changed"),
    ],
    "record_rows": 12,
    "variants": [
        {"id": "grade8_ohm", "grade": 8, "label": T("Grade 8: Ohm's law"),
         "steps": ["iu"], "values": {"iu": {"res": "r20", "amm": "series_mA", "vm": "element"}},
         "text": {"goal": T("Find how the current through a resistor depends on the voltage across it."),
                  "procedure": [T("With the ammeter in series and the voltmeter across the 20 Ω resistor, set the "
                                  "supply to 0.5, 1, 1.5 … 6 V; at each, close the switch and read both meters. Plot U "
                                  "against I. Is it a straight line through the origin? Repeat with another resistor.")],
                  "record": [T("the table of U and I with their errors"), T("the plot of U against I"),
                             T("your conclusion: is the current proportional to the voltage?")]}},
        {"id": "grade8_wire", "grade": 8, "label": T("Grade 8: the resistance of a wire"),
         "steps": ["wire"], "values": {"wire": {"vm": "element", "inp": "A"}},
         "text": {"goal": T("Find how a wire's resistance depends on its length, its cross-section and its material."),
                  "procedure": [T("At 1 V read U and I for each wire and compute R = U/I. Compare the 0.7 mm wire alone, "
                                  "two in series and two in parallel; then the constantan wires of different diameters; "
                                  "then the brass wire.")]}},
        {"id": "grade10_rho", "grade": 10, "label": T("Grade 10: the resistivity"),
         "steps": ["wire"], "values": {"wire": {"vm": "element", "inp": "A"}},
         "text": {"goal": T("Measure the resistivity of constantan and of brass."),
                  "procedure": [T("Read the micrometer and U and I for each wire; compute A = π·d²/4 and ρ = R·A/l; plot "
                                  "R against l/A and fit a line through the origin over the constantan wires.")]}},
        {"id": "grade8_rheostat", "grade": 8, "label": T("Grade 8: regulating the current"),
         "steps": ["rheostat"], "values": {"rheostat": {"conn": "series", "ld": "r10"}},
         "text": {"goal": T("Find how a slide rheostat regulates the current through a load."),
                  "procedure": [T("Connect the rheostat by end A and the slider; move the slider from A to B and read "
                                  "the current; then connect it by its two fixed ends and do the same.")]}},
    ],
}

#: the Watch's captions' numbers, read off the recordings (tests/test_s24_screens.py checks them against the recordings)
WATCH = {"ohm": {"I1": 0.391, "I2": 0.781, "I4": 1.562, "I6": 2.343, "R": 2.50},
         "warm": {"I0": 2.460, "I30": 2.378, "T30": 47.5, "dR": 4.1, "Th": 250, "dRh": -0.24},
         "pair": {"R1": 1.27, "Rs": 2.55, "Rp": 0.64}}

VIZ = {
    "id": "s24_ohms_law",
    "title": T("Ohm's law and the resistance of a wire"),
    "summary": T("A resistor's current against its voltage, and the wires of a resistance apparatus — their length, "
                 "cross-section, material and warming — measured with real meters placed right and wrong, an ohmmeter, "
                 "a micrometer and a rheostat."),
    "purpose": T("The school laboratory work on a computed bench: assemble the circuit from its slots, place the meters, "
                 "measure, fill the table and plot it; the teacher judges the results."),
    "version": "1.0",
    "schema": SCHEMA,
    "simulation": Simulation,
    "audience": "school",
    "section": "electromagnetism",
    "ui": "school",
    "teaser": T("Twice the voltage, twice the current — until the wire warms."),
    "curriculum": [{"system": "FRP-OOO-2025-base", "grade": 8}, {"system": "FRP-SOO-2025-base", "grade": 10},
                   {"system": "AP2", "unit": 11}, {"system": "IB-2025", "topic": "B.5"},
                   {"system": "AQA-7408", "section": "3.5.1"}],
    # the four EX4 school worlds with each other (design §1.1; review R-S4a R2), and the EX3 circuit worlds
    "related": ["s25_connections", "s27_emf_internal_resistance", "s46_oscillating_circuit", "s26_lamp_circuit",
                "u46_electrons_in_wire", "r14_long_circuit"],
    "recordings": [
        {"id": "ohm", "preset": "ohm", "seconds": 12, "fps": 10, "speed": 1.0, "seed": 1, "poster": 10,
         "quantize": {"samples.s": "u16:col"},
         "script": [{"at": 3.0, "cmd": "new_world", "args": {"preset": "ohm", "params": {"U": 2.0}}},
                    {"at": 6.0, "cmd": "new_world", "args": {"preset": "ohm", "params": {"U": 4.0}}},
                    {"at": 9.0, "cmd": "new_world", "args": {"preset": "ohm", "params": {"U": 6.0}}}],
         "captions": [
             {"at": 0.0, "text": T("The 0.5 mm constantan wire, 1 m long, on 1 V: the ammeter reads {i:.3f} A.",
                                   i=WATCH["ohm"]["I1"]), "hold": 2.0},
             {"at": 3.0, "text": T("On 2 V: {i:.3f} A — twice the voltage, twice the current.", i=WATCH["ohm"]["I2"])},
             {"at": 6.0, "text": T("On 4 V: {i:.3f} A.", i=WATCH["ohm"]["I4"])},
             {"at": 9.0, "text": T("On 6 V: {i:.3f} A. U/I stays {r:.2f} Ω: Ohm's law, I = U/R, for a constantan "
                                   "wire.", i=WATCH["ohm"]["I6"], r=WATCH["ohm"]["R"])}]},
        {"id": "warm", "preset": "warm", "seconds": 20, "fps": 10, "speed": 3.0, "seed": 1, "poster": 9,
         "quantize": {"samples.s": "u16:col"},
         "script": [{"at": 10.0, "cmd": "new_world", "args": {"preset": "hot", "params": {}}},
                    {"at": 10.0, "cmd": "speed", "args": {"value": 3.0}}],
         "captions": [
             {"at": 0.0, "text": T("The brass wire on 1 V: {i0:.3f} A after the first second.", i0=WATCH["warm"]["I0"]),
              "hold": 2.0},
             {"at": 4.0, "text": T("It warms to {t:.1f} °C in 30 s and its resistance grows by another {d:.1f} %: the "
                                   "current falls to {i:.3f} A. Ohm's law holds «under constant physical conditions».",
                                   t=WATCH["warm"]["T30"], d=WATCH["warm"]["dR"], i=WATCH["warm"]["I30"])},
             {"at": 10.0, "text": T("The thin constantan wire, 0.35 mm, at the supply's 2 A limit (the 15 V range).")},
             {"at": 14.0, "text": T("It reaches {t:.0f} °C — a hot wire — yet its resistance changes by only {d:.2f} %: "
                                    "constantan is made for that.", t=WATCH["warm"]["Th"], d=WATCH["warm"]["dRh"])}]},
        {"id": "pair", "preset": "pair", "seconds": 9, "fps": 10, "speed": 1.0, "seed": 1, "poster": 8,
         "quantize": {"samples.s": "u16:col"},
         "script": [{"at": 3.0, "cmd": "new_world", "args": {"preset": "pair", "params": {"element": "pair_s"}}},
                    {"at": 6.0, "cmd": "new_world", "args": {"preset": "pair", "params": {"element": "pair_p"}}}],
         "captions": [
             {"at": 0.0, "text": T("One 0.7 mm constantan wire, 1 m: R = U/I = {r:.2f} Ω.", r=WATCH["pair"]["R1"]),
              "hold": 2.0},
             {"at": 3.0, "text": T("Two of them in series, 2 m: {r:.2f} Ω — twice the length, twice the resistance.",
                                   r=WATCH["pair"]["Rs"])},
             {"at": 6.0, "text": T("Two side by side, twice the cross-section: {r:.2f} Ω — half the resistance.",
                                   r=WATCH["pair"]["Rp"])}]},
    ],
    "screens": [
        {"id": "watch", "kind": "watch", "recording": "ohm", "more": ["warm", "pair"]},
        {"id": "explore", "kind": "explore", "label": T("Current and voltage"), "preset": "explore", "fixed": {},
         "controls": [dict(_ELEMENT), {"param": "U", "values": _U_EXPLORE, "default": 1.0, "label": T("Supply"),
                                       "unit": T("V")}],
         "acts": "next", "time": "flight", "frame_dt": 0.3, "speed": 3.0, "stop": {"world_s": 30.0},
         "quantize": {"samples.s": "u16:col"},
         "overlays": ["voltages", "plot"], "traces": 0,
         "readouts": ["t_s", "U_V", "I_A", "R_el", "T_el", "P_el"]},
        {"id": "lab", "kind": "lab", "instruments": INSTRUMENTS, "steps": STEPS, "worksheet": WORKSHEET},
    ],
}
