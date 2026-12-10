# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The school bench of ``s24_ohms_law`` (EX4 design ``lfphys/sources/explore_EX4_2026-12-07_design.md`` §4, §4.1; step
W24): one circuit per set-up, built from real parts, computed by the engine's network solver, and what its meters show.

**The element bench** (Explore, Lab parts 1 and 2): a laboratory supply Agilent E3610A (its 8 V / 3 A range up to 8 V,
its 15 V / 2 A range above; the current limit at the range's full current; its output resistance bounded by its load
regulation), a copper lead of 0.5 m and 0.5 mm² from its + terminal to a switch, the switch, the meters a slot puts in
series, the element, a second lead of the same copper back to the supply's − terminal, and the meters a slot puts
across. The element is a Vishay PR02 resistor (10, 20, 47 or 100 Ω, ±5 %, at its marked value; its film at the
temperature its own power gives, ``lfphys.theories.models.circuit_parts``), or a wire of 3B Scientific's resistance
apparatus 1009949 (constantan 0.35, 0.5, 0.7, 1.0 mm and brass 0.5 mm, each 1 m; the two 0.7 mm wires in series or in
parallel), heated by its current in still air (``lfphys.theories.models.resistance_wire``). The meters are Fluke 87V
(``lfphys.theories.models.instruments_electric``): a voltmeter (10 MΩ), an ammeter (its mA input: 1.8 Ω burden behind
the 0.44 A fuse; its A input: 0.03 Ω behind the 11 A fuse) and in part 2 an ohmmeter (1 mA test current, 7.3 V
compliance) on the cold element through the same copper leads, lifted off before the switch closes; the micrometer
Mitutoyo 103-137 reads the wire's diameter.

**The rheostat bench** (Lab part 3): the supply at 4 V, the switch, a PHYWE slide rheostat 06114-03 (100 Ω, 1.25 A) by
two terminals (end A and the slider: in series), by its two fixed ends, or by three terminals (a divider), an 87V
ammeter (mA input) in series with the load (a PR02 of 10 or 47 Ω) and a voltmeter across the load.

The world's clock: t = 0 is the moment the switch closes (in part 2 the ohmmeter is on the cold element from t = 0 and the
switch closes at t = 1 s). The circuit is computed from 1 ms before t = 0 from its operating point with the switch open
(``theories.approx.circuits``: TR-BDF2 with error control; the wires at the air's 20 °C), to the set-up's span after the
switch, and reported at fixed sample times (``sample_times``): every 0.1 s, and after the switch closes at 1 µs, every
2 ms to 0.1 s and every 10 ms to 1 s; a frame shows the last sample at or before its time (every frame of the screens
falls on one). A part leaving its data sheet in the run (a PR02's film reaching the sheet's 250 °C) refuses the set-up
with the engine's own text.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from lfphys.codes import code_of
from lfphys.core import data as D
from lfphys.i18n import T
from lfphys.theories.approx import circuits as K
from lfphys.theories.models import circuit_devices as CD
from lfphys.theories.models import circuit_parts as CP
from lfphys.theories.models import instruments_electric as M
from lfphys.theories.models import resistance_wire as RW

METER = "fluke_87v"
SUPPLY = "agilent_e3610a"
MICROMETER = "mitutoyo_103_137"
RHEOSTAT = "phywe_06114_03"
LEAD_LENGTH = 0.5          # m, each lead (the bench's two, and the ohmmeter's two)
LEAD_AREA = 0.5e-6         # m²
R_SO = 1e-6                # Ω: the ohmmeter's lead on the element (an ideal contact; a finite value for the solver)
R_OFF_OHM = 1e12           # Ω: the ohmmeter's lead lifted off (7 pA at 7.3 V)
IABSTOL = 1e-15            # A: the solver's absolute current tolerance (a voltmeter in series passes 0.6 µA)
T_PRE = 1e-3               # s: the circuit starts this long before t = 0, from its operating point
T_OHM = 1.0                # s: part 2, the ohmmeter on the cold element before the switch closes
U_RHEO = 4.0               # V: the rheostat bench's supply
T_AMB = 293.15             # K
PR02_TOL = 0.05            # the resistors' marked tolerance (E24, ±5 %)

#: the elements: (kind, the part's key or value)
ELEMENTS = {
    "r10": ("pr02", 10.0), "r20": ("pr02", 20.0), "r47": ("pr02", 47.0), "r100": ("pr02", 100.0),
    "c035": ("wire", "constantan_0_35"), "c05": ("wire", "constantan_0_5"), "c07": ("wire", "constantan_0_7"),
    "c10": ("wire", "constantan_1_0"), "brass": ("wire", "brass_0_5"),
    "pair_s": ("pair_s", "constantan_0_7"), "pair_p": ("pair_p", "constantan_0_7"),
}
WIRES = ("c035", "c05", "c07", "c10", "brass", "pair_s", "pair_p")
RESISTORS = ("r10", "r20", "r47", "r100")
LOADS = ("r10", "r47")
CONNECTIONS = ("series", "divider", "ends")
AMMETER = ("series", "across")
INPUTS = ("mA", "A")
VOLTMETER = ("element", "element_ammeter", "series")


def supply_range(U: float) -> tuple[str, float]:
    """The E3610A's range for the set voltage and the current limit used: its 8 V / 3 A range up to 8 V, its 15 V / 2 A
    range above, the limit at the range's full current."""
    return ("8V", 3.0) if U <= 8.0 else ("15V", 2.0)


def lead_resistance() -> float:
    return D.copper_wire_resistance(LEAD_LENGTH, LEAD_AREA, 20.0)


def lead_kw() -> dict:
    cu = D.COPPER_IACS
    return dict(length=LEAD_LENGTH, area=LEAD_AREA, resistivity=cu["rho20"], alpha=cu["alpha20"], t_ref_K=T_AMB,
                temperature_K=T_AMB)


def wire_geometry(element: str) -> dict:
    """The conductor of a wire element as the apparatus has it: one wire's diameter (m), the length of the conductor (m)
    and the number of wires side by side (the 0.7 mm pair: 2 m in series, two wires in parallel)."""
    kind, key = ELEMENTS[element]
    d = RW.WIRES_3B[key][1]
    l = RW.WIRE_LENGTH_3B
    return {"d": d, "l": 2 * l if kind == "pair_s" else l, "n": 2 if kind == "pair_p" else 1,
            "alloy": RW.WIRES_3B[key][0]}


def r20_of(element: str) -> float:
    """The element's resistance at 20 °C (Ω): the resistor's marked value, the wire's nominal resistivity × l/A."""
    kind, key = ELEMENTS[element]
    if kind == "pr02":
        return float(key)
    r = RW.wire_3b(key).R20
    return {"wire": r, "pair_s": 2 * r, "pair_p": r / 2}[kind]


@dataclass(frozen=True)
class Setup:
    bench: str = "element"         # "element" | "rheostat"
    element: str = "c05"
    U: float = 1.0
    ammeter: str = "series"        # series | across
    input: str = "A"               # mA | A
    voltmeter: str = "element"     # element | element_ammeter | series
    ohmmeter: bool = False
    connection: str = "series"     # the rheostat: series | divider | ends
    x: float = 0.5                 # the rheostat's slider, the share of the winding from end A
    load: str = "r10"
    span: float = 30.0             # s computed after the switch closes

    @classmethod
    def of(cls, p: dict) -> "Setup":
        return cls(str(p.get("bench", "element")), str(p.get("element", "c05")), float(p.get("U", 1.0)),
                   str(p.get("ammeter", "series")), str(p.get("input", "A")), str(p.get("voltmeter", "element")),
                   bool(p.get("ohmmeter", False)), str(p.get("connection", "series")), float(p.get("x", 0.5)),
                   str(p.get("load", "r10")), float(p.get("span", 30.0)))

    @property
    def t_on(self) -> float:
        return T_OHM if (self.ohmmeter and self.bench == "element") else 0.0

    @property
    def supply_U(self) -> float:
        return U_RHEO if self.bench == "rheostat" else self.U


def sample_times(t_on: float, t_end: float) -> np.ndarray:
    """The reported samples (s): every 0.1 s from 0 to ``t_end`` (every screen's frames fall on them), and after the
    switch closes at ``t_on``: 1 µs, every 2 ms to 0.1 s, every 10 ms to 1 s."""
    base = np.arange(0, int(round(t_end / 0.1)) + 1) * 0.1
    fine = t_on + np.concatenate(([1e-6], np.arange(1, 51) * 2e-3, 0.1 + np.arange(1, 91) * 0.01))
    ts = np.unique(np.round(np.concatenate((base, fine)), 12))
    keep = np.concatenate(([True], np.diff(ts) > 1e-9))
    return ts[keep & (ts <= t_end + 1e-12)]


class BenchRefused(Exception):
    """The set-up is refused by a part's law (a PR02's film at the sheet's 250 °C): ``text`` the engine's, ``hint``."""

    def __init__(self, text, hint=None, t=None):
        self.text, self.hint, self.t = text, hint, t
        super().__init__(str(text))


class Bench:
    """The circuit of one set-up (``Setup``), its run to the span's end, and what the meters show."""

    def __init__(self, s: Setup):
        self.s = s
        self.meter = M.Multimeter(METER)
        rng, i_lim = supply_range(s.supply_U)
        self.range = rng
        self.supply = M.LabSupply(SUPPLY, rng)
        self.i_limit = i_lim
        self.r_lead = lead_resistance()
        self.t_on = s.t_on
        self.t_end = self.t_on + float(s.span)
        self.wires: dict = {}          # element name → ResistanceWire device
        self.resistors: dict = {}      # element name → SelfHeatedResistor
        self.rheostat = None
        self.am_in = None              # the ammeter's red terminal's node
        parts = list(self.supply.elements("PS", "p", "0", v_set=s.supply_U, i_limit=i_lim))
        if s.bench == "element":
            parts += self._element_bench()
        else:
            parts += self._rheostat_bench()
        self.parts = parts
        self.netlist = {e.name: list(e.nodes) for e in parts}
        self.has = {e.name for e in parts}
        self.circuit = K.Circuit()
        self.circuit.add(*parts)
        self.ts = sample_times(self.t_on, self.t_end)
        self.iT = {n: self.circuit.node(f"{n}.T") for n in self.wires}
        self._run()

    # --- the circuits ---------------------------------------------------------------------------------------------------
    def _element(self, a: str, b: str) -> list:
        s = self.s
        kind, key = ELEMENTS[s.element]
        if kind == "pr02":
            part = CP.PR02Resistor(float(key), PR02_TOL)
            el = part.self_heated("R1", a, b, T_amb=T_AMB - 273.15)
            self.resistors["R1"] = el
            return [el]
        if kind == "wire":
            w = RW.wire_3b(key)
            self.wires["W1"] = w
            return [CD.as_element(w, "W1", a, b)]
        w1, w2 = RW.wire_3b(key), RW.wire_3b(key)
        self.wires["W1"], self.wires["W2"] = w1, w2
        if kind == "pair_s":
            return [CD.as_element(w1, "W1", a, "m"), CD.as_element(w2, "W2", "m", b)]
        return [CD.as_element(w1, "W1", a, b), CD.as_element(w2, "W2", a, b)]

    def _element_bench(self) -> list:
        s = self.s
        lead = lead_kw()
        chain = (["VM"] if s.voltmeter == "series" else []) + (["AM"] if s.ammeter == "series" else [])
        nodes = ["s2"] + [f"c{k}" for k in range(1, len(chain))] + ["a"] if chain else ["a"]
        # the switch with an ideal contact on the first lead: closed, it is the lead's copper (one element)
        parts = [K.Switch("S", "p", nodes[0], r_on=self.r_lead, r_off=math.inf, schedule=[(self.t_on, True)],
                          closed=False)]
        for k, name in enumerate(chain):
            a, b = nodes[k], nodes[k + 1]
            if name == "VM":
                parts += M.MeterPart(self.meter, "VM", a, b, role="voltmeter").elements()
            else:
                parts += M.MeterPart(self.meter, "AM", a, b, role="ammeter", terminal=s.input).elements()
                self.am_in = a
        parts += self._element("a", "b")
        parts.append(K.Wire("LR", "b", "0", **lead))
        if s.ammeter == "across":
            parts += M.MeterPart(self.meter, "AM", "a", "b", role="ammeter", terminal=s.input).elements()
            self.am_in = "a"
        if s.voltmeter == "element":
            parts += M.MeterPart(self.meter, "VM", "a", "b", role="voltmeter").elements()
        elif s.voltmeter == "element_ammeter":
            parts += M.MeterPart(self.meter, "VM", self.am_in or "a", "b", role="voltmeter").elements()
        if s.ohmmeter:
            parts += self.meter.ohmmeter("OM", "o1", "o2", range=600.0)
            parts += [K.Wire("OL1", "o1", "oa", **lead),
                      K.Switch("SO", "oa", "a", r_on=R_SO, r_off=R_OFF_OHM, schedule=[(self.t_on, False)], closed=True),
                      K.Wire("OL2", "o2", "b", **lead)]
        return parts

    def _rheostat_bench(self) -> list:
        s = self.s
        lead = lead_kw()
        # the rheostat's terminals: a (end A), w (the slider), b (end B); by connection, the circuit's path through it
        parts = [K.Switch("S", "p", "ra", r_on=self.r_lead, r_off=math.inf, schedule=[(0.0, True)], closed=False)]
        if s.connection == "series":        # end A and the slider: x·R in the circuit, end B free
            self.rheostat = CP.Rheostat("RH", "ra", "rw", "rb", RHEOSTAT, s.x, deviation=0.0)
            out = "rw"
        elif s.connection == "ends":        # the two fixed ends: the whole winding, the slider free
            self.rheostat = CP.Rheostat("RH", "ra", "rw", "rb", RHEOSTAT, s.x, deviation=0.0)
            out = "rb"
        else:                               # a divider: the winding across the supply, the load from the slider to B
            self.rheostat = CP.Rheostat("RH", "ra", "rw", "n0", RHEOSTAT, s.x, deviation=0.0)
            out = "rw"
        parts.append(self.rheostat)
        parts += M.MeterPart(self.meter, "AM", out, "a", role="ammeter", terminal="mA").elements()
        self.am_in = out
        part = CP.PR02Resistor(float(ELEMENTS[s.load][1]), PR02_TOL)
        el = part.self_heated("R1", "a", "b", T_amb=T_AMB - 273.15)
        self.resistors["R1"] = el
        parts.append(el)
        if s.connection == "divider":
            parts.append(K.Wire("LB", "b", "n0", **lead))     # the load's return to end B
            parts.append(K.Wire("LR", "n0", "0", **lead))     # end B to the supply's −
        else:
            parts.append(K.Wire("LR", "b", "0", **lead))
        parts += M.MeterPart(self.meter, "VM", "a", "b", role="voltmeter").elements()
        return parts

    # --- the run -----------------------------------------------------------------------------------------------------------
    def _run(self):
        for el in self.resistors.values():
            el.check(0.0)                    # the operating point with the switch open (no voltage across it)
        try:
            tr = self.circuit.transient(self.t_end, t0=-T_PRE, start="dc", t_points=self.ts, iabstol=IABSTOL)
            self.tr = tr
            out = tr.run()
        except RuntimeError as exc:
            # [error in earlier] (review R-S4a R1) the engine's refusal to find a DC operating point escaped uncaught:
            # a set-up the engine cannot start is refused with its text, never a failure of the run
            if code_of(exc) != "circuit.no_dc":
                raise
            raise BenchRefused(exc.args[0], T("this set-up has no DC operating point the engine can find: take "
                                              "another place for the voltmeter")) from exc
        except ValueError as exc:
            if code_of(exc) != "data.out_of_range":
                raise
            t_ref = (getattr(exc, "data", {}) or {}).get("t")
            raise BenchRefused(exc.args[0], T("take a larger resistor or a lower voltage: a PR02 is rated 2 W"),
                               t=None if t_ref is None else float(t_ref) - self.t_on) from exc
        self.t = np.asarray(out["t"], float)
        n = self.t.size
        self.v = {k: np.asarray(v, float) for k, v in out["v"].items()}
        self.i_full = {k: np.asarray(v, float).reshape(n, -1) for k, v in out["i"].items()}
        # copies, not views of ``i_full``: a restored session would otherwise hold two separate arrays where the run
        # held one buffer (tests/test_checkpoint.py, RULES §3)
        self.i = {k: v[:, 0].copy() for k, v in self.i_full.items()}
        x = np.asarray(out["x"], float)
        self.T = {nm: x[:, col] for nm, col in self.iT.items()}
        self.events = list(out["events"])
        self.disp = {}
        tau = self.meter.response_tau("dc")
        for key in ("VM", "AM"):
            if key in self.has:
                self.disp[key] = M.Display(tau).push(self.t, self._meter_signal(key))

    def _meter_signal(self, key):
        if key == "AM":
            return self.i["AM"]
        a, b = self.netlist["VM"]
        return self.v[a] - (self.v[b] if b != "0" else 0.0)

    def index_at(self, t: float) -> int:
        """The last sample at or before t (within 10⁻⁹ s)."""
        return max(0, int(np.searchsorted(self.t, t + 1e-9, side="right")) - 1)

    # --- quantities at a sample ----------------------------------------------------------------------------------------
    def volt(self, node: str, k: int) -> float:
        return 0.0 if node == "0" else float(self.v[node][k])

    def element_voltage(self, k: int) -> float:
        return self.volt("a", k) - self.volt("b", k)

    def element_current(self, k: int) -> float:
        """The current through the element (the pair's total), from a to b."""
        if "R1" in self.i:
            return float(self.i["R1"][k])
        if ELEMENTS[self.s.element][0] == "pair_p":
            return float(self.i["W1"][k] + self.i["W2"][k])
        return float(self.i["W1"][k])

    def element_temperature(self, k: int):
        """The element's temperature (°C): a wire's mean (the pair's hotter one; they are equal), a resistor's film at
        its hot spot."""
        if self.wires:
            return max(float(self.T[n][k]) for n in self.wires) - 273.15
        el = self.resistors["R1"]
        u = self.element_voltage(k)
        return float(el.state(u, refuse=False)["T_film"])

    def supply_current(self, k: int) -> float:
        return -float(self.i["PS"][k])

    def supply_voltage(self, k: int) -> float:
        return self.volt("p", k)

    def current_limited(self, k: int) -> bool:
        """The supply in its current limit at sample k (its constant-current crossover)."""
        return self.supply_current(k) >= self.i_limit * (1.0 - 1e-6)

    def reading(self, key: str, k: int):
        """A meter's display at sample k (``instruments_electric.Reading``)."""
        y = float(self.disp[key][k])
        q = "A" if key == "AM" else "V"
        term = "mA" if (self.s.bench == "rheostat" and key == "AM") else self.s.input
        return self.meter.read_dc([0.0, 1.0], [y, y], quantity=q, terminal=term, response=False)

    def ohm_reading(self, k: int):
        """The ohmmeter's display (part 2): live while it is on the element (t < t_on), then the reading held at the last
        sample before the switch closed (the 87V's HOLD)."""
        if not (self.s.ohmmeter and self.s.bench == "element"):
            return None
        k_hold = max(0, int(np.searchsorted(self.t, self.t_on + 1e-12, side="right")) - 1)
        while k_hold > 0 and self.t[k_hold] >= self.t_on - 1e-12:
            k_hold -= 1
        kk = min(k, k_hold)
        i_out = -float(self.i["OM"][kk])
        v_ab = self.volt("o1", kk) - self.volt("o2", kk)
        return self.meter.read_ohms(v_ab, i_out, range=600.0)

    def micrometer(self):
        """The micrometer's reading of the wire's diameter (``Reading``; metres), None for a resistor."""
        if self.s.bench != "element" or ELEMENTS[self.s.element][0] == "pr02":
            return None
        return M.Micrometer(MICROMETER).read(wire_geometry(self.s.element)["d"])

    def rheostat_currents(self, k: int) -> dict:
        """The currents into the rheostat's terminals a, w, b at sample k."""
        r = self.i_full["RH"][k]
        return {"a": float(r[0]), "w": float(r[1]), "b": float(r[2])}

    def first_event(self, kind: str):
        for e in self.events:
            if e.get("kind") == kind:
                return e
        return None

    # --- the bench's own numbers (the drawer) ------------------------------------------------------------------------------
    def describe(self) -> dict:
        s = self.s
        out = {"r_lead": self.r_lead, "r_out": self.supply.r_out(s.supply_U), "i_limit": self.i_limit,
               "range": self.range, "U": s.supply_U, "t_on": self.t_on, "span": s.span}
        if s.bench == "element":
            out["R20"] = r20_of(s.element)
            if self.wires:
                out["wire"] = {k: v for k, v in self.wires["W1"].describe().items() if k != "tcr"}
                out["geometry"] = wire_geometry(s.element)
        if self.resistors:
            d = self.resistors["R1"].part.describe()
            out["resistor"] = {"R_nom": d["R_nom"], "tolerance": d["tolerance"], "P70": d["P70"], "R_th": d["R_th"]}
        if self.rheostat is not None:
            d = self.rheostat.describe()
            out["rheostat"] = {"R": d["R"], "x": d["x"], "I_rated": d["I_rated"], "key": d["part"]}
        return out


# --- second methods ---------------------------------------------------------------------------------------------------------
def resistances(b: Bench, k: int) -> list:
    """The bench at sample k as resistors (a, b, R): every element at its resistance at that moment (a wire at R(T) of
    the run's temperature, a resistor at R(v) of its own law, a meter's input or burden — a cleared fuse at its r_open —,
    a lead,
    the switch closed or open, the ohmmeter's lead on the element or lifted off); the supply and the ohmmeter's source
    left out (the callers add their own)."""
    s = b.s
    tk = float(b.t[k])
    on = tk > b.t_on + 1e-12
    blown = {e["element"] for e in b.events if e.get("kind") == "blown" and float(e["t"]) <= tk + 1e-12}
    res, alias = [], {}
    for e in b.parts:
        n = e.name
        if n in ("PS", "OM"):
            continue
        if n == "S":
            if on:
                res.append((e.nodes[0], e.nodes[1], b.r_lead))
        elif n == "SO":
            res.append((e.nodes[0], e.nodes[1], R_OFF_OHM if on else R_SO))
        elif n in b.wires:
            res.append((e.nodes[0], e.nodes[1], float(b.wires[n].resistance(float(b.T[n][k])))))
        elif n in b.resistors:
            u = b.volt(e.nodes[0], k) - b.volt(e.nodes[1], k)
            res.append((e.nodes[0], e.nodes[1], float(b.resistors[n].state(u)["R"])))
        elif n == "AM":
            # a cleared fuse is the engine's open fuse, r_open (10¹² Ω), as the run has it. [error in earlier] (review
            # R-S4a R3) it was left out (∞): beside the 10 MΩ voltmeter's path that differs by R_V/r_open = 10⁻⁵, and the
            # «resistive» check of brass on 3 V through the mA input passed by 1.4 % of its 10⁻⁵ tolerance
            r_am = e.r_open if n in blown else b.meter.d["burden"]["mA" if s.bench == "rheostat" else s.input]
            res.append((e.nodes[0], e.nodes[1], float(r_am)))
        elif n == "RH":
            a, w, bb = e.nodes
            # a section of zero length is a short: its two nodes are one (the engine's branch current makes it exact)
            for x, y, r in ((a, w, b.rheostat.R1), (w, bb, b.rheostat.R2)):
                if r > 0:
                    res.append((x, y, r))
                else:
                    alias[y] = x
        else:
            res.append((e.nodes[0], e.nodes[1], float(e.R)))

    def one(x):
        while x in alias:
            x = alias[x]
        return x
    return [(one(x), one(y), r) for x, y, r in res]


def _nodal(res: list, extra_nodes=()) -> tuple:
    nodes = sorted(({x for a, c, _r in res for x in (a, c)} | set(extra_nodes)) - {"0"})
    idx = {n: j for j, n in enumerate(nodes)}
    G = np.zeros((len(nodes), len(nodes)))
    for a, c, r in res:
        g = 1.0 / r
        for x, y in ((a, c), (c, a)):
            if x != "0":
                G[idx[x], idx[x]] += g
                if y != "0":
                    G[idx[x], idx[y]] -= g
    return G, idx


def resistive_solve(b: Bench, k: int) -> dict:
    """The bench at sample k solved as resistors by its own nodal equations (numpy.linalg.solve; a second method beside
    the engine's TR-BDF2): ``resistances`` with the supply's EMF behind its output resistance, its current limit applied
    if exceeded. Returns the supply's current and the node voltages."""
    s = b.s
    G0, idx = _nodal(resistances(b, k), ("p",))
    p = idx["p"]
    ro = b.supply.r_out(s.supply_U)

    def solve(kind, val):
        G = G0.copy()
        rhs = np.zeros(len(idx))
        if kind == "cv":
            G[p, p] += 1.0 / ro
            rhs[p] += val / ro
        else:
            rhs[p] += val
        vv = np.linalg.solve(G, rhs)
        i = (val - vv[p]) / ro if kind == "cv" else val
        return i, {n: float(vv[j]) for n, j in idx.items()}

    i, vv = solve("cv", s.supply_U)
    if i > b.i_limit:
        i, vv = solve("cc", b.i_limit)
    return {"I": float(i), "v": vv}


def resistance_seen(b: Bench, k: int, n1: str, n2: str) -> float:
    """The resistance between the nodes n1 and n2 of the bench at sample k (``resistances``; the supply's EMF off, its
    output resistance in place): a test current of 1 A in at n1 and out at n2, by the same nodal equations."""
    res = resistances(b, k) + [("p", "0", b.supply.r_out(b.s.supply_U))]
    G, idx = _nodal(res, (n1, n2))
    rhs = np.zeros(len(idx))
    if n1 != "0":
        rhs[idx[n1]] += 1.0
    if n2 != "0":
        rhs[idx[n2]] -= 1.0
    vv = np.linalg.solve(G, rhs)
    return float((vv[idx[n1]] if n1 != "0" else 0.0) - (vv[idx[n2]] if n2 != "0" else 0.0))


def residue_floors(b: Bench, k: int) -> dict:
    """Per element of sample k, the current below which its computed current is the solver's residue, not a current
    (A): ten times the current a double's rounding of a node voltage drives through the element, ε·V/R with V the
    sample's voltage scale (its largest node voltage or source EMF), plus the solver's absolute current tolerance
    ``IABSTOL``. A 0.017 Ω lead beside the
    ohmmeter's 7.3 V gets 9·10⁻¹³ A (its residue with the switch open is 10⁻¹³ A); the lifted ohmmeter lead (10¹² Ω)
    10⁻¹⁴ A, under its 7 pA; an element without a resistance of its own (the supply's EMF, the ohmmeter's source, a
    rheostat section that may be 0 Ω) only the tolerance's."""
    tk = float(b.t[k])
    on = tk > b.t_on + 1e-12
    # the voltage scale of the sample's equations: its node voltages and the sources' EMFs (the ohmmeter's 7.3 V
    # compliance stands in its equation while its 1 mA holds the nodes at millivolts)
    emf = [b.s.supply_U] + ([b.meter.d["ohm_v_oc"]] if "OM" in b.has else [])
    v_max = max([abs(float(v[k])) for v in b.v.values()] + emf + [1e-3])
    blown = {e["element"] for e in b.events if e.get("kind") == "blown" and float(e["t"]) <= tk + 1e-12}
    out = {}
    for e in b.parts:
        n = e.name
        R = None
        if n == "PS":
            R = b.supply.r_out(b.s.supply_U)
        elif n == "S":
            R = b.r_lead if on else None
        elif n == "SO":
            R = R_OFF_OHM if on else R_SO
        elif n in b.wires:
            R = float(b.wires[n].resistance(float(b.T[n][k])))
        elif n in b.resistors:
            R = float(b.resistors[n].state(b.volt(e.nodes[0], k) - b.volt(e.nodes[1], k), refuse=False)["R"])
        elif n == "AM":
            R = e.r_open if n in blown else b.meter.d["burden"]["mA" if b.s.bench == "rheostat" else b.s.input]
        elif hasattr(e, "R") and n not in ("RH", "OM"):
            R = float(e.R)
        out[n] = 10.0 * ((2.3e-16 * v_max / R if R else 0.0) + IABSTOL)
    return out
