# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S27: the EMF and the internal resistance of a cell (school, FRP grade 10; EX4 design
``lfphys/sources/explore_EX4_2026-12-07_design.md`` §1, §2.2, §4, §4.3, §5–§7; step W27).

What the run computes (README.md of this folder has the model in full): an Energizer E91 AA cell — fresh, half
discharged, or fresh with a 4.7 Ω resistor in series (an artificial cell) — or the laboratory supply E3610A set to
1.5 V, a switch, a Fluke 87V as the ammeter (A or mA input), a PHYWE slide rheostat as the load (or none: the ammeter
is the short), copper leads, and a second 87V as the voltmeter (``engine/bench.py``), solved by the engine's network
solver (``lfphys.theories.approx.circuits``) with the cell's fitted equivalent circuit (``lfphys.theories.models.cell``:
its EMF falls with the charge drawn, an ohmic part and three polarisation branches of milliseconds, a third of a second
and hours, scaled with the temperature) and the instruments from their manuals
(``lfphys.theories.models.instruments_electric``): from the moment the switch closes, every branch's current and every
node's voltage, the cell's own EMF, ohmic drop and polarisation, what each meter shows.

The screens: Watch (``story``: the fresh cell on 1 Ω, the switch opened after 20 s; then the supply), Explore «A
complete circuit» (an axis over the time since the switch closed: source × load × the cell's temperature), and Lab work
in two parts (EMF and internal resistance from U(I); the short circuit), nothing hidden and nothing judged, with a task
sheet the teacher may change. No law parameter (school).
"""

from __future__ import annotations

import math

import numpy as np
from lfviz.headless import PointRefused
from lfviz.params import Param, Schema
from lfviz.sim import Simulation as BaseSimulation

from lfphys.i18n import T
from lfphys.theories.models import cell as CE
from lfphys.theories.models import instruments_electric as M

from .engine import bench as B

SOURCE_LABELS = {"fresh": T("an E91 cell, fresh"), "half": T("an E91 cell, half discharged"),
                 "art": T("an E91 cell with 4.7 Ω in series"), "supply": T("the lab supply at 1.5 V")}
LOAD_LABELS = {"r20": T("20 Ω"), "r10": T("10 Ω"), "r5": T("5 Ω"), "r2": T("2 Ω"), "r1": T("1 Ω"), "r05": T("0.5 Ω"),
               "short": T("a short (the ammeter alone)")}
VM_LABELS = {"cell": T("across the source"), "cell_am": T("across the source and the ammeter")}
INPUT_LABELS = {"A": T("A input (0.03 Ω)"), "mA": T("mA input (1.8 Ω)")}
DIG = 8
RHEO_SAFETY = 0.95    # A: PHYWE's operating instructions' safety note (circuit_parts.RHEOSTATS, «I_safety»)
CHECK_AT = (1e-3, 1.0, 20.0, 60.0)   # s: a run in time emits its checks (again) when it reaches these
I_OFF = 1e-4      # A: below it the loop is taken as open (the voltmeter's 0.16 µA): no (E − U)/I

SCHEMA = Schema([
    Param("source", T("Source"), "select", "fresh", options=list(SOURCE_LABELS.items()),
          help=T("An Energizer E91 AA alkaline cell, fresh or with half of its charge drawn (and rested); the same fresh "
                 "cell with a 4.7 Ω resistor in series (an artificial cell of a large internal resistance); or the "
                 "laboratory supply Agilent E3610A set to 1.5 V (current limit 3 A).")),
    Param("load", T("Load"), "select", "r10", options=list(LOAD_LABELS.items()),
          help=T("A PHYWE slide rheostat (33 Ω) with its slider set to the resistance in the loop, or no load: the "
                 "ammeter alone closes the loop.")),
    Param("vm", T("Voltmeter"), "select", "cell", options=list(VM_LABELS.items()),
          help=T("A Fluke 87V (10 MΩ) across the source's terminals, or across the source and the ammeter together.")),
    Param("input", T("Ammeter's input"), "select", "A", options=list(INPUT_LABELS.items()),
          help=T("A Fluke 87V in series: its A input (0.03 Ω burden, 11 A fuse, ranges 6 and 10 A) or its mA input "
                 "(1.8 Ω, 0.44 A fuse, ranges 60 and 400 mA; its display holds up to 600.0 mA).")),
    Param("T_C", T("Cell's temperature"), "float", B.T_ROOM, unit=T("°C"), min=CE.E91["T_range"][0],
          max=CE.E91["T_range"][1],
          help=T("The cell's temperature, −20 to 50 °C (the cell model's range; the rest of the bench at room "
                 "temperature); the supply does not depend on it.")),
    Param("t_open", T("Switch opens at"), "float", 0.0, unit=T("s"), min=0.0, max=B.T_END,
          help=T("The moment the switch opens again (0: it stays closed).")),
], presets={
    "complete": {"label": T("A cell on a load"),
                 "params": {"source": "fresh", "load": "r10", "vm": "cell", "input": "A", "T_C": B.T_ROOM}},
    "story": {"label": T("A fresh cell on 1 Ω, the switch opened after 20 s"),
              "params": {"source": "fresh", "load": "r1", "vm": "cell", "input": "A", "T_C": B.T_ROOM, "t_open": 20.0}},
    "story_supply": {"label": T("The lab supply on 1 Ω"),
                     "params": {"source": "supply", "load": "r1", "vm": "cell", "input": "A", "T_C": B.T_ROOM}},
    "story_short": {"label": T("The lab supply shorted through the ammeter"),
                    "params": {"source": "supply", "load": "short", "vm": "cell", "input": "A", "T_C": B.T_ROOM}},
    "ui": {"label": T("EMF and internal resistance from U(I)"),
           "params": {"source": "fresh", "load": "r10", "vm": "cell", "input": "A", "T_C": B.T_ROOM}},
    "short": {"label": T("The short circuit"),
              "params": {"source": "art", "load": "short", "vm": "cell", "input": "A", "T_C": B.T_ROOM}},
})

MEASURABLES = [
    {"id": "t_s", "label": T("Time since the switch closed"), "unit": "s"},
    {"id": "U", "label": T("Voltage at the source's terminals"), "unit": "V"},
    {"id": "I", "label": T("Current in the loop"), "unit": "A"},
    {"id": "E", "label": T("E: the voltage at the terminals before the switch closed"), "unit": "V"},
    {"id": "dU", "label": T("E − U"), "unit": "V"},
    {"id": "r", "label": T("(E − U)/I"), "unit": "Ω"},
    {"id": "P", "label": T("Power in the load"), "unit": "W"},
    {"id": "U_ohm", "label": T("Inside the cell: its ohmic drop R0·I"), "unit": "V"},
    {"id": "U_pol", "label": T("Inside the cell: its polarisation"), "unit": "V"},
    {"id": "E_now", "label": T("Inside the cell: its EMF at the charge drawn so far"), "unit": "V"},
    {"id": "Q", "label": T("Charge drawn from the source"), "unit": T("mA·h")},
    {"id": "U_V", "label": T("Voltmeter"), "unit": "V", "sigma": "U_V_err"},
    {"id": "U_V_err", "label": T("Voltmeter's accuracy"), "unit": "V"},
    {"id": "I_A", "label": T("Ammeter"), "unit": "A", "sigma": "I_A_err"},
    {"id": "I_A_err", "label": T("Ammeter's accuracy"), "unit": "A"},
    {"id": "E_V", "label": T("Voltmeter, read before the switch closed"), "unit": "V", "sigma": "E_V_err"},
    {"id": "E_V_err", "label": T("Its accuracy"), "unit": "V"},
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
    if r.shown is None:
        return "OL"
    if mA:
        nd = max(0, -int(math.floor(math.log10(r.resolution * 1e3) + 1e-9)))
        return f"{r.shown * 1e3:.{nd}f} mA"
    return f"{r.text} {r.unit}"


_CACHE: dict = {}


def bench_of(s: B.Setup) -> B.Bench:
    """A bench run to its end, cached (the lab's law references and the tests run the same set-ups)."""
    if s not in _CACHE:
        if len(_CACHE) > 16:
            _CACHE.pop(next(iter(_CACHE)))
        b = B.Bench(s)
        b.run_all()
        _CACHE[s] = b
    return _CACHE[s]


class Simulation(BaseSimulation):
    default_speed = 0.1
    speed_range = (1e-4, 100.0)

    @classmethod
    def check_params(cls, params: dict) -> None:
        lo, hi = CE.E91["T_range"]
        if not (lo <= float(params.get("T_C", B.T_ROOM)) <= hi):
            raise PointRefused(T("the cell model covers {lo:g} to {hi:g} °C (the maker's published data)", lo=lo, hi=hi),
                               T("choose a temperature in that range"))
        t_open = float(params.get("t_open") or 0.0)
        if t_open and not (0.0 < t_open < B.T_END):
            raise PointRefused(T("the switch opens between 0 and {t:g} s", t=B.T_END), T("set another moment"))

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        self.s = B.Setup.of(params)
        self.b = B.Bench(self.s)
        self.axis = False
        self.k_sent = -1          # the last sample sent to the plot
        self.n_events = 0         # the engine's events revealed so far
        self.said = set()         # the world's own events and the checks emitted
        self.E0 = None

    def engine_modules(self):
        mods = ["theories.approx.circuits", "theories.models.instruments_electric", "core.data:copper_iacs"]
        if self.s.is_cell:
            mods.insert(1, "theories.models.cell")
        if self.s.source == "art" or self.b.rheostat is not None:
            mods.insert(-1, "theories.models.circuit_parts")
        return mods

    def axis_values(self):
        """The moments of an axis screen (s after the switch closes; ``bench.T_POS``)."""
        self.axis = True
        return list(B.T_POS)

    # --- the header ---------------------------------------------------------------------------------------------------
    def _approximations(self):
        s = self.s
        out = [T("lumped elements (Kirchhoff's laws): the bench is about 1 m across; the leads 0.5 m of 0.5 mm² copper "
                 "each at 20 °C; the switch's contact ideal (no bounce, no contact resistance)"),
               T("the meters' displays: one pole reaching 80 % of a step in 100 ms (the manual's response), their four "
                 "updates a second not modelled; the mA input's 0.44 A fuse does not clear below 1.235 A, where its "
                 "maker's curve ends (an assumption; no current here reaches it); the voltmeter's < 100 pF left out: "
                 "with at most about 20 Ω of the bench across it, its time constant is below 2 ns, far below the first "
                 "moment shown (1 ms)")]
        if s.is_cell:
            out.append(T("the cell: Energizer's typical E91 as a fitted equivalent circuit (not electrochemistry, not a "
                         "particular cell): its EMF falls with the charge drawn, an ohmic part and three polarisation "
                         "branches (6.5 ms, 0.32 s, 2.7 h at 21 °C), fitted to the maker's published curves with "
                         "residuals of 8 to 46 mV rms at 21 °C and about 70 mV rms at 0 and −20 °C (maxima 0.12 and "
                         "0.14 V) [error in earlier: «8 to 46 mV» alone]; linear in the current (above the published 2 A "
                         "a linear extrapolation, marked by an event); between 0.03 s and an hour it rests on the 0.32 s "
                         "branch, whose time constant the published trace fixes only to 28 %: a hypothesis there; the "
                         "cell holder's contact resistance not modelled (no data)"))
            out.append(T("the cell's own warming not modelled: shorted through the A input it dissipates about 400 J "
                         "inside itself in 60 s, which would warm an AA cell (about 23 g and 1 J/(g·K), estimates) by up "
                         "to about 17 K and lower its fast resistances to about 0.73 of theirs (the bulletin's fig. 2 at "
                         "38 °C): the short's fall of current over a minute is an upper bound"))
            out.append(T("the maker's documents disagree, and the model keeps the E91's own figures: on about 10 Ω for "
                         "one to two seconds Energizer's handbook says «A fresh (unused) battery will typically test "
                         "at about 1.5 volts CCV»; the model reads 1.585 V at 1 s, as the same handbook's curves do "
                         "(1.581 to 1.593 V); its resistance at 1 s, 0.189 Ω, is 45 % above the handbook's «1 Sec Ri» of "
                         "0.130 Ω, while the bulletin gives this cell 0.137 Ω already at 100 ms (a resistance that only "
                         "grows with time cannot meet both)"))
            if s.source == "half":
                out.append(T("the half-discharged cell: half the charge of the maker's 50 mA discharge drawn "
                             "({q:.4g} A·h), then rested until every polarisation has relaxed (a long rest)",
                             q=CE.CELLS["half"]["Q0_Ah"]))
            if s.T_C != B.T_ROOM:
                out.append(T("the cell at {t:g} °C throughout (its temperature dependence from the bulletin's fig. 2 and "
                             "the handbook's cold discharges); its open-circuit voltage taken as independent of the "
                             "temperature (no published value); the rest of the bench at room temperature", t=s.T_C))
        if s.source == "art":
            out.append(T("the artificial cell's resistor: a Vishay PR02 4.7 Ω ±5 % (an E24 value) at its marked value "
                         "(the sheet allows ±5 % and ±250 ppm/K)"))
        if s.source == "supply":
            out.append(T("the supply E3610A: its output resistance bounded by its load regulation, the current limit "
                         "an instant crossover from constant voltage to constant current"))
            if s.T_C != B.T_ROOM:
                out.append(T("the supply does not depend on the cell's temperature: this point is the same run as at "
                             "21 °C"))
        if self.b.rheostat is not None:
            out.append(T("the rheostat: a continuous slider set to the resistance named, the winding at its marked "
                         "33 Ω and room temperature, no contact resistance at the slider; on 1 Ω and 0.5 Ω its current "
                         "passes PHYWE's safety note (0.95 A) and on 0.5 Ω its rating (2.2 A; up to 2.59 A from the cell, "
                         "2.65 A from the supply), marked by events; the section in the loop (1.5 to 3 % of the winding) "
                         "then takes up to 3.5 W, its heating not modelled (constantan's −80 … +40 ppm/K: at most 0.8 % "
                         "per 100 K)"))
        return out

    def header(self):
        s, b = self.s, self.b
        d = b.describe()
        net = dict(b.netlist)
        if "RL" in net:   # the schematic's rheostat pins: a, b, w (the element's nodes are a, w, b)
            a, w, x = net["RL"]
            net["RL"] = [a, x, w]
        title = T("{src}; load: {load}", src=SOURCE_LABELS[s.source], load=LOAD_LABELS[s.load])
        h = {
            "title": title,
            "text": T("A source drives a load through a switch, an ammeter and copper leads; a voltmeter reads the "
                      "voltage across the source. The switch closes at t = 0. Kirchhoff's laws are solved in this run "
                      "with the cell's fitted equivalent circuit (its EMF, its ohmic resistance and its polarisation) "
                      "and the meters' own resistances: every current and voltage, and what the meters show, are the "
                      "run's."),
            "circuit": {"netlist": net, "slots": {"source": "supply" if s.source == "supply" else
                                                  ("art" if s.source == "art" else "cell"),
                                                  "load": "short" if s.load == "short" else "rheo",
                                                  "vm": s.vm, "input": s.input},
                        "probes": {}},
            "bench": {"source": s.source, "load": s.load, "R_load": B.R_LOAD[s.load], "vm": s.vm, "input": s.input,
                      "T_C": s.T_C, "t_open": s.t_open, "r_lead": _r(d["r_lead"]), "R_ext": _r(d["R_ext"]),
                      "burden": d["burden"], "cell": ({k: (_r(v) if not isinstance(v, list) else [_r(x) for x in v])
                                                       for k, v in d["cell"].items()} if "cell" in d else None),
                      "rheostat": ({k: _r(v) for k, v in d["rheostat"].items()} if "rheostat" in d else None),
                      "x": _r(b.rheostat.x, 6) if b.rheostat is not None else None,
                      "supply": d.get("supply")},
            "plot": {"t1": B.T_END, "t0": 1e-3, "U_max": 2.0, "I_max": 11.0 if s.load == "short" else 3.0},
            "measurables": MEASURABLES, "units": {"t": T("s")}, "actions": [],
            "approximations": self._approximations(),
        }
        return h, {}

    # --- time ---------------------------------------------------------------------------------------------------------
    def advance(self, t_target):
        self.t = float(t_target)
        b = self.b
        if self.axis:
            if "axis_run" not in self.said:    # an axis point: the whole run first, and what holds for the whole set-up
                self.said.add("axis_run")
                b.run_all()
                self._send(B.T_END)
                self._checks()
        else:
            b.advance(self.t)
            self._send(self.t)
            for ta in CHECK_AT:     # a run in time: the checks of what has been computed, again as it goes on
                if ta not in self.said and self.t >= ta * (1 - 1e-12):
                    self.said.add(ta)
                    self._checks()

    def max_step(self):
        return 0.5

    def _send(self, t):
        b = self.b
        k = b.index_at(t)
        if self.E0 is None:
            self.E0 = b.open_circuit()
        k0 = b.index_at(0.0)
        if k > self.k_sent:
            lo = max(self.k_sent + 1, k0)
            if k >= lo:
                sl = slice(lo, k + 1)
                i_src = (-b.i["PS"][sl]) if self.s.source == "supply" else (-b.i["E"][sl])
                rows = np.column_stack([b.t[sl], b.v["p"][sl], i_src]).astype(np.float32)
                self.emit({"type": "samples", "t": float(b.t[k]), "n": int(rows.shape[0])}, {"s": rows})
            self.k_sent = k
        if "close" not in self.said and t >= 0.0:
            self.said.add("close")
            self.emit({"type": "event", "kind": "switch", "t": 0.0, "text": T("the switch closes"), "data": {}})
        if self.s.t_open and "open" not in self.said and t >= self.s.t_open:
            self.said.add("open")
            self.emit({"type": "event", "kind": "switch", "name": "open", "t": self.s.t_open,
                       "text": T("the switch opens"), "data": {}})
        while self.n_events < len(b.events) and b.events[self.n_events]["t"] <= t + 1e-12:
            e = b.events[self.n_events]
            self.n_events += 1
            tt = max(0.0, float(e["t"]))
            if e["kind"] == "beyond_data":
                self.emit({"type": "event", "kind": "beyond_data", "t": tt,
                           "text": T("the cell's current is above the maker's published data (2 A): from here the "
                                     "model is a linear extrapolation"), "data": {}, "notify": True})
            elif e["kind"] == "within_data":
                self.emit({"type": "event", "kind": "within_data", "t": tt,
                           "text": T("the cell's current is back within the published data (2 A)"), "data": {}})
            elif e["kind"] == "charging":
                self.emit({"type": "event", "kind": "charging", "t": tt,
                           "text": T("a current is driven into the cell: it is being charged, outside its model"),
                           "data": {}, "notify": True})
            elif e["kind"] == "blown":
                self.emit({"type": "event", "kind": "fuse", "t": tt,
                           "text": T("the ammeter's fuse clears: its current input is open"), "data": {},
                           "notify": True})
        for tc, lev, way in b.rheostat_crossings((RHEO_SAFETY, b.rheostat.data["I_max"]) if b.rheostat else ()):
            key = ("rheo", lev, way, round(tc, 12))
            if key in self.said or tc > t + 1e-12:
                continue
            self.said.add(key)
            rated = lev != RHEO_SAFETY
            if way == "up":
                text = (T("the rheostat's current is above its rating, {i:.3g} A (PHYWE's table for this winding)", i=lev)
                        if rated else T("the rheostat's current is above {i:.3g} A, the current PHYWE's safety note says "
                                        "not to exceed", i=lev))
            else:
                text = (T("the rheostat's current is back below its rating, {i:.3g} A", i=lev) if rated
                        else T("the rheostat's current is back below {i:.3g} A (the safety note)", i=lev))
            self.emit({"type": "event", "kind": "rheostat_rating" if rated else "rheostat_safety",
                       "name": way, "t": tc, "text": text, "data": {"I": lev}, **({"notify": True} if way == "up" else {})})
        tl = b.limit_time()
        if tl is not None and "limit" not in self.said and t >= tl:
            self.said.add("limit")
            self.emit({"type": "event", "kind": "current_limit", "t": 0.0 if tl <= 1e-6 + 1e-15 else tl,
                       "text": T("the supply reaches its current limit, {i:g} A: it now holds the current, not the "
                                 "voltage", i=B.I_LIMIT), "data": {}})

    # --- checks -------------------------------------------------------------------------------------------------------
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

    def _checks(self):
        b, s = self.b, self.s
        t_end = float(b.t[b.index_at(self.t)]) if not self.axis else float(b.t[-1])
        self._check("tellegen", T("the solver's consistency: Kirchhoff's laws (Tellegen)"), b.tr.tellegen, None, "",
                    1e-9, T("the largest |Σp| over the run's largest |p| so far: Kirchhoff's current law weighted by "
                            "the node voltages, whatever the parts' laws"), ok=b.tr.tellegen <= 1e-9)
        en = b.tr.energy()["relative"]
        self._check("energy", T("the solver's consistency: the energy ledger"), en, None, "", B.ENERGY_TOL,
                    T("the energy the source gave, integrated step by step (for the cell: the chemical energy drawn, "
                      "∫E dQ), against the heat the parts' own laws give and the change of their stored energy, over the "
                      "largest of them, from 1 ms before the closing to {t:g} s; tolerance {tol:.0e} at the run's "
                      "relative tolerance {rt:.0e}", t=t_end, tol=B.ENERGY_TOL, rt=B.RELTOL),
                    ok=en <= B.ENERGY_TOL)
        for tc, tol, lab in ((1e-6, 1e-8, T("the current 1 µs after the closing")),
                             (1.0, None, T("the current 1 s after the closing"))):
            if t_end < tc:
                continue
            k = b.index_at(tc)
            if abs(b.t[k] - tc) > 1e-12:
                continue
            val, ref = b.source_current(k), b.linear_current(tc)
            if tol is None:
                tol = 2.0 * b.dR_dQ_effect(tc) + 1e-6
            if s.is_cell:
                note = T("against a second method: the cell as its linear network about its rested state (EMF "
                         "E(Q₀) + E′(Q₀)·q, R0 and the three branches R ∥ C at the start's charge, frozen) on the "
                         "bench's resistances reduced by a nodal solve, solved exactly by the matrix exponential; "
                         "tolerance {tol:.1e}: twice the largest relative change of the cell's resistances with the "
                         "charge drawn by then (the term the second method freezes) and 10⁻⁶",
                         tol=tol)
            else:
                note = T("against the supply's closed form: its EMF over its output resistance and the bench's "
                         "resistances (a nodal solve), or its current limit")
            self._check(f"i_{tc:g}".replace(".", "_"), lab, val, ref, "A", tol, note,
                        ok=abs(val / ref - 1.0) <= tol, t=tc)
        k = b.index_at(min(1.0, t_end))
        if b.rheostat is not None:
            imax = float(np.max(np.abs(b.i["RL.a"])))
            chk = b.rheostat.check(imax, 0.0)
            if chk["over_I"] or chk.get("over_safety_note"):
                self._check("rheostat", T("the rheostat's largest current against its rating"), imax, chk["I_rated"],
                            "A", None, T("PHYWE's table rates this winding {r:.3g} A; its operating instructions' "
                                         "safety note says not to exceed 0.95 A", r=chk["I_rated"]), info=True)
        if s.is_cell:
            c = b.cell
            dsc = c.describe()
            self._check("cell_r", T("the cell's resistance seen by a current step (a value)"), dsc["R_1s"], None, "Ω",
                        None, T("the model's (E − U)/I for a current step from rest, the charge frozen: {a:.4g} Ω at "
                                "1 ms, {b:.4g} Ω at 100 ms (the bulletin's «total effective resistance»), {c:.4g} Ω at "
                                "1 s, {d:.4g} Ω at 60 s; R0 {r0:.4g} Ω, the time constants {t1:.3g} ms, {t2:.3g} s and "
                                "{t3:.3g} h", a=c.effective_resistance(1e-3), b=dsc["R_100ms"], c=dsc["R_1s"],
                                d=dsc["R_60s"], r0=dsc["R0"], t1=dsc["tau"][0] * 1e3, t2=dsc["tau"][1],
                                t3=dsc["tau"][2] / 3600.0), info=True)
            if any(e["kind"] == "beyond_data" for e in b.events):
                ipk = float(np.max(np.abs(b.i["E"])))
                self._check("cell_data", T("the cell's largest current against its published data"), ipk,
                            c.d["I_data"], "A", None,
                            T("the E91 sheet's constant-current curves reach 2 A; above it the fitted model is a "
                              "linear extrapolation (the event marks when)"), info=True)
            if s.T_C < -18.0:
                self._check("cell_cold", T("the cell's temperature against the E91 sheet's operating range"), s.T_C,
                            -18.0, "°C", None, T("the sheet: «Operating Temp: -18°C to 55°C»; the fitted model reaches "
                                                 "−20 °C (the handbook's cold discharge)"), info=True)
            if s.source == "fresh" and s.load == "r10" and s.T_C == B.T_ROOM and t_end >= 1.0:
                k1 = b.index_at(1.0)
                self._check("about_1_5", T("a fresh cell on 10 Ω after 1 s, against the handbook's «about 1.5 volts»"),
                            b.terminal_voltage(k1), 1.5, "V", None,
                            T("Energizer's handbook: «A fresh (unused) battery will typically test at about 1.5 volts "
                              "CCV» on about 10 Ω, read after one to two seconds — a round figure for every size; the "
                              "same handbook's curves put a fresh AA here at 1.581 to 1.593 V"), info=True, t=1.0)
        if s.source == "supply":
            tl = b.limit_time()
            if tl is not None:
                self._check("limit", T("the supply's current at its limit"), b.source_current(k), B.I_LIMIT, "A",
                            1e-6, T("the E3610A in constant current: the bench's resistances would take {i:.4g} A at "
                                    "1.5 V", i=B.V_SUPPLY / (b.external_resistance() + b.supply.r_out(B.V_SUPPLY))),
                            ok=abs(b.source_current(k) / B.I_LIMIT - 1.0) <= 1e-6)

    # --- frames -------------------------------------------------------------------------------------------------------
    def frame(self):
        b, s = self.b, self.s
        k = b.index_at(self.t)
        tk = float(b.t[k])
        closed = self.t > 0.0 and tk > 0.0 and not (s.t_open and tk > s.t_open)
        # a current below the solver's absolute current tolerance (10⁻¹⁵ A) is no computed current: [error in earlier]
        # (review R-S4a V1) the artificial cell's resistor carried its rounding current, 2.4·10⁻¹⁷ A, with the switch
        # open, the only current at its node, and the schematic's Kirchhoff test said the drawing does not match
        i = {}
        for n, x in b.i.items():
            i[n] = 0.0 if abs(float(x[k])) < B.IABSTOL else _r(x[k], 10)
        v = {n: _r(x[k], 10) for n, x in b.v.items()}
        meta = {"circuit": {"i": i, "v": v, "t": tk}, "switches": {"S": bool(closed)}}
        rv, ra = b.reading("VM", k), b.reading("AM", k)
        meta["readings"] = {"VM": _text(rv), "AM": _text(ra, mA=s.input == "mA")}
        U = b.terminal_voltage(k)
        I = b.source_current(k)
        E = self.E0 if self.E0 is not None else b.open_circuit()
        on = abs(I) > I_OFF
        notes = {}
        m = {"t_s": _r(self.t if self.axis else max(0.0, tk), 9), "U": _r(U), "I": _r(I), "E": _r(E),
             "dU": _r(E - U), "r": _r((E - U) / I) if on else None, "P": _r(b.load_power(k)),
             "Q": _r(b.q_drawn[k] / 3.6, 6)}
        if not on:
            notes["r"] = T("no current: the switch is open")
        if m["P"] is None:
            notes["P"] = T("no load: the ammeter itself closes the loop")
        cs = b.cell_states(k)
        if cs is not None:
            m.update(U_ohm=_r(cs["ohmic"]), U_pol=_r(sum(cs["v"])), E_now=_r(cs["E_now"]))
        else:
            for key in ("U_ohm", "U_pol", "E_now"):
                notes[key] = T("the lab supply: no cell inside")
        for key, rd in (("U_V", rv), ("I_A", ra)):
            m[key] = rd.shown
            m[key + "_err"] = _r(rd.err_high, 3) if rd.shown is not None else None
            if rd.shown is None:
                notes[key] = T("the display reads OL")
        r0 = b.reading_before()
        m["E_V"], m["E_V_err"] = r0.shown, _r(r0.err_high, 3)
        meta["meas"] = {kk: x for kk, x in m.items() if x is not None}
        if notes:
            meta["meas_note"] = notes
        return meta, {}

    # --- Lab work's computed values ---------------------------------------------------------------------------------
    @classmethod
    def lab_reference(cls, step_id, fixed, values, reference=None):
        """The world's computed values for a lab step's laws (the drawer's «Computed for this bench»): part 1's slope
        of U against I for the fresh cell (−r at 1 s, the closed form of its fitted network) and its intercept (E), the
        artificial cell's slope, and the engine's line over the fresh cell's readings at 1 s."""
        if step_id != "ui":
            raise ValueError(T("no law {ref} for the step {step}", ref=str(reference), step=step_id))
        c = CE.e91("fresh", B.T_ROOM)
        r1 = c.effective_resistance(1.0)
        if reference == "r_fresh":
            return {"value": -r1, "unit": T("Ω"), "label": T("slope of U against I: −r of the fresh cell at 1 s"),
                    "how": T("the closed form of the cell's fitted network for a current step from rest, the charge "
                             "frozen: r(t) = R0 + Σ R_k (1 − e^(−t/τ_k)) = {r:.4g} Ω at 1 s (R0 {r0:.4g} Ω; {a:.4g} Ω "
                             "at 100 ms, {b:.4g} Ω at 60 s); a line through readings taken at one moment after "
                             "closing has the slope −r of that moment within about 1 % (the charge drawn by then: on "
                             "this bench at 1 s the true U(I) over the six loads has −0.1896 Ω) [error in earlier: «the "
                             "slope −r of that moment»]", r=r1, r0=c.describe()["R0"],
                             a=c.effective_resistance(0.1), b=c.effective_resistance(60.0)),
                    "kind": "closed form"}
        if reference == "e_fresh":
            return {"value": c.open_circuit_voltage(), "unit": T("V"),
                    "label": T("intercept of U against I: E of the fresh cell"),
                    "how": T("the fitted open-circuit voltage of a rested fresh E91, E(0) = {e:.5g} V (Energizer's "
                             "handbook curves; residual 8 mV on its first pulse)", e=c.open_circuit_voltage()),
                    "kind": "closed form"}
        if reference == "r_art":
            r = r1 + B.R_ART
            return {"value": -r, "unit": T("Ω"), "label": T("slope of U against I: −r of the artificial cell at 1 s"),
                    "how": T("the fresh cell's {r1:.4g} Ω at 1 s and the PR02's marked 4.7 Ω in series: {r:.4g} Ω",
                             r1=r1, r=r), "kind": "closed form"}
        if reference == "r_fresh_fit":
            from lfphys.tools.stats import linear_fit
            xs, ys, ex, ey = [], [], [], []
            for load in [ld for ld in B.LOADS if ld != "short"]:
                b = bench_of(B.Setup(source="fresh", load=load, vm="cell", input="A"))
                k = b.index_at(1.0)
                rv, ra = b.reading("VM", k), b.reading("AM", k)
                if rv.shown is None or ra.shown is None:
                    continue
                xs.append(ra.shown); ys.append(rv.shown); ex.append(ra.err_high); ey.append(rv.err_high)
            fit = linear_fit(np.array(xs), np.array(ys), np.array(ex), np.array(ey), "line")
            a, sa = float(fit["params"][-1]), float(fit["sigma"][-1])
            return {"value": a, "unit": T("Ω"), "label": T("the engine's line over the fresh cell's readings at 1 s"),
                    "how": T("computed by the engine: York's line through the voltmeter's and the ammeter's readings at "
                             "1 s (the voltmeter across the cell, the A input) over the six loads has the slope "
                             "{a:.4g} ± {s:.2g} Ω (the manual's accuracies) and the intercept {e:.4g} V", a=a, s=sa,
                             e=float(fit["params"][0])),
                    "kind": "engine"}
        raise ValueError(T("no law {ref} for the step {step}", ref=str(reference), step=step_id))


# --- the screens (design §4.3) ------------------------------------------------------------------------------------------
def _sel(cid, label, values, labels, param, default, unit=None):
    c = {"id": cid, "label": label, "values": [str(v) for v in values], "labels": labels,
         "sets": {param: list(values)}, "default": str(default)}
    if unit is not None:
        c["unit"] = unit
    return c


_SRC4 = _sel("src", T("Source"), list(B.SOURCES), [SOURCE_LABELS[k] for k in B.SOURCES], "source", "fresh")
_SRC3 = _sel("src", T("Source"), ["fresh", "art", "supply"], [SOURCE_LABELS[k] for k in ("fresh", "art", "supply")],
             "source", "fresh")
_LOAD7 = _sel("ld", T("Load"), list(B.LOADS), [LOAD_LABELS[k] for k in B.LOADS], "load", "r10")
_VM2 = _sel("vmp", T("Voltmeter"), list(B.VOLTMETER), [VM_LABELS[k] for k in B.VOLTMETER], "vm", "cell")
_IN2 = _sel("inp", T("Ammeter's input"), list(B.INPUTS), [INPUT_LABELS[k] for k in B.INPUTS], "input", "A")
_AXIS = {"label": T("Time since the switch closed"), "unit": T("s"), "measurable": "t_s"}

INSTRUMENTS = {
    "vm": {"kind": "readout", "label": T("Voltmeter (Fluke 87V, V input; error: the manual's accuracy)"), "unit": "V",
           "division": 0.0001, "reads": "U_V", "sigma": "U_V_err",
           "error_note": T("the manual's DC accuracy: ±(0.05 % of the reading + 1 count)")},
    "am": {"kind": "readout", "label": T("Ammeter (Fluke 87V, current input; error: the manual's accuracy)"),
           "unit": "A", "division": 0.00001, "reads": "I_A", "sigma": "I_A_err",
           "error_note": T("the manual's DC accuracy: ±(0.2 % of the reading + 2 or 4 counts)")},
    "vm0": {"kind": "readout", "label": T("Voltmeter, read before the switch closed (error: the manual's accuracy)"),
            "unit": "V", "division": 0.0001, "reads": "E_V", "sigma": "E_V_err",
            "error_note": T("the reading written down with the switch still open; the manual's DC accuracy")},
    "clock": {"kind": "readout", "label": T("Clock: the time since the switch closed"), "unit": "s",
              "division": 0.001, "error": 0.0, "error_note": T("the world's clock: the moment shown"), "reads": "t_s"},
}

# The texts of STEPS and WORKSHEET (titles, goals, hints, the FRP names, the task sheet's goal, bench, procedure, record
# and variants) and their translations in locales/ are Site Materials: CC BY-NC-SA 4.0 (LICENSE.md §1 item 8, §9). The
# code and the other data around them stay under LicenseRef-lfphys-Research-1.0.
STEPS = [
    {"id": "ui", "title": T("EMF and internal resistance from U(I)"),
     "goal": T("Close the switch on each load and read the voltmeter and the ammeter at a moment you choose; plot the "
               "voltage against the current and fit a line: its intercept is the EMF, its slope minus the internal "
               "resistance. Do it for the cell, the artificial cell and the lab supply."),
     "hint": T("the voltmeter belongs across the source, the ammeter in series; try the voltmeter across the source and "
               "the ammeter together, the mA input, and readings taken late after the closing — the cell polarises "
               "while it works"),
     "preset": "ui", "fixed": {"T_C": B.T_ROOM},
     "controls": [dict(_LOAD7), dict(_VM2), dict(_IN2), dict(_SRC3)],
     "time": "axis", "axis": dict(_AXIS), "stop": {"frames": "all"}, "quantize": {"samples.s": "u16:col"},
     "instruments": ["am", "vm", "clock"],
     "columns": [{"id": "I", "label": T("I, A"), "from": "am"},
                 {"id": "U", "label": T("U, V"), "from": "vm"},
                 {"id": "t", "label": T("t, s"), "from": "clock"},
                 {"id": "P", "label": T("P = U·I, W"), "expr": "U * I"}],
     "plot": {"x": "I", "y": "U", "fit": "line", "fits": ["line0", "line", "quadratic"]},
     "laws": [{"x": "I", "y": "U", "model": "line", "quantity": "slope",
               "label": T("slope of U against I: −r of the fresh cell at 1 s"), "unit": T("Ω"), "reference": "r_fresh"},
              {"x": "I", "y": "U", "model": "line", "quantity": "intercept",
               "label": T("intercept of U against I: E of the fresh cell"), "unit": T("V"), "reference": "e_fresh"},
              {"x": "I", "y": "U", "model": "line", "quantity": "slope",
               "label": T("slope of U against I: −r of the artificial cell at 1 s"), "unit": T("Ω"),
               "reference": "r_art"},
              {"x": "I", "y": "U", "model": "line", "quantity": "slope",
               "label": T("the engine's line over the fresh cell's readings at 1 s"), "unit": T("Ω"),
               "reference": "r_fresh_fit"}],
     "readouts": ["t_s", "U_V", "I_A", "U", "I"], "overlays": ["plot"]},
    {"id": "short", "title": T("The short circuit"),
     "goal": T("Read the voltmeter on the source with the switch open: that is its EMF. Then close the switch with "
               "nothing but the ammeter in the loop and read the current; estimate the internal resistance as E/I."),
     "hint": T("the ammeter and the leads are in the loop too, and the current falls while you read it; the voltmeter "
               "still on the terminals gives (E − U)/I"),
     "preset": "short", "fixed": {"load": "short", "vm": "cell", "T_C": B.T_ROOM},
     # the artificial cell by default and last: its short (0.33 A) reads on both inputs; the real cell's 6 A and the
     # supply's 3 A read «OL» on the mA input (way 5)
     "controls": [_sel("src", T("Source"), ["fresh", "supply", "art"], [SOURCE_LABELS[k] for k in ("fresh", "supply", "art")],
                       "source", "art"), dict(_IN2)],
     "time": "axis", "axis": dict(_AXIS), "stop": {"frames": "all"}, "quantize": {"samples.s": "u16:col"},
     "instruments": ["vm0", "am", "vm", "clock"],
     "columns": [{"id": "E", "label": T("E (switch open), V"), "from": "vm0"},
                 {"id": "I", "label": T("I, A"), "from": "am"},
                 {"id": "U", "label": T("U, V"), "from": "vm"},
                 {"id": "t", "label": T("t, s"), "from": "clock"},
                 {"id": "r1", "label": T("r = E / I, Ω"), "expr": "E / I"},
                 {"id": "r2", "label": T("r = (E − U) / I, Ω"), "expr": "(E - U) / I"}],
     "plot": {"x": "t", "y": "I", "fit": "line", "fits": ["line0", "line", "quadratic"]},
     "readouts": ["t_s", "E_V", "U_V", "I_A"], "overlays": ["plot"]},
]

WORKSHEET = {
    "frp": [
        {"system": "FRP-SOO-2025-base", "programme": T("Russian federal programme, basic level, grades 10–11 (2025)"),
         "grade": 10, "kind": "lab", "part": "ui",
         "name": T("“Measurement of the electromotive force of a current source and of its internal resistance”")},
        {"system": "FRP-SOO-2025-base", "programme": T("Russian federal programme, basic level, grades 10–11 (2025)"),
         "grade": 10, "kind": "demonstration", "part": "short",
         "name": T("“Direct measurement of an electromotive force. Short circuit of a galvanic cell and an estimate of "
                   "its internal resistance”")},
    ],
    "goal": T("Find the EMF and the internal resistance of a cell from the voltage at its terminals and the current, "
              "and see why a measurement depends on where the meters are and when they are read."),
    "bench": [
        T("Part 1: an Energizer E91 AA cell (fresh), the same cell with a 4.7 Ω resistor in series, or the lab supply "
          "Agilent E3610A set to 1.5 V; a switch; a Fluke 87V as the ammeter (A input: 0.03 Ω; mA input: 1.8 Ω, its "
          "display up to 600 mA); a PHYWE slide rheostat set to 20, 10, 5, 2, 1 or 0.5 Ω, or no load; copper leads "
          "of 0.5 mm²; a second 87V as the voltmeter across the source, or across the source and the ammeter."),
        T("Part 2: the same source with the voltmeter on its terminals and the ammeter alone in the loop (a short "
          "circuit through the ammeter)."),
        T("The switch closes at t = 0; the readings can be taken from 1 ms to 60 s after it. The cell is at room "
          "temperature (21 °C) and rested before each closing."),
    ],
    "procedure": [
        T("Part 1: with the voltmeter across the cell and the ammeter's A input, close the switch on each load and "
          "read both meters 1 s after the closing; plot U against I and fit a line. Then read again at 60 s, with the "
          "voltmeter across the cell and the ammeter, with the mA input, and with the artificial cell and the supply."),
        T("Part 2: read the voltmeter with the switch open, close it and read the ammeter at 1 s; compute E/I and "
          "(E − U)/I and compare with part 1."),
    ],
    "record": [
        T("the table of each part with every reading and its error"),
        T("the plot of U against I with the line you fitted, its intercept and its slope with their errors"),
        T("your conclusion: the cell's EMF and internal resistance, and what changed them in your readings"),
    ],
    "record_rows": 12,
    "variants": [
        {"id": "grade10", "grade": 10, "label": T("Grade 10: the EMF and the internal resistance"),
         "steps": ["ui"], "values": {"ui": {"vmp": "cell", "inp": "A", "src": "fresh"}},
         "text": {"goal": T("Find the EMF and the internal resistance of a cell from a line through U(I)."),
                  "procedure": [T("With the voltmeter across the cell and the ammeter's A input, read U and I at 1 s "
                                  "for each load; plot U against I and fit a line.")],
                  "record": [T("the table of U and I with their errors"), T("the plot and the line"),
                             T("E and r with their errors")]}},
        {"id": "grade10_art", "grade": 10, "label": T("Grade 10: the artificial cell"),
         "steps": ["ui"], "values": {"ui": {"vmp": "cell", "inp": "A", "src": "art"}},
         "text": {"goal": T("Find the internal resistance of an artificial cell (a cell with a resistor in series) "
                            "and the load at which it gives the largest power."),
                  "procedure": [T("Read U and I at 1 s for each load; plot U against I, and P = U·I against I with a "
                                  "parabola: its vertex is the largest power.")]}},
        {"id": "grade10_short", "grade": 10, "label": T("Grade 10: the short circuit"),
         "steps": ["short"], "values": {"short": {"src": "fresh", "inp": "A"}},
         "text": {"goal": T("Estimate the internal resistance from the EMF and the short-circuit current."),
                  "procedure": [T("Read E with the switch open, then I through the ammeter alone at 1 s; compute "
                                  "E/I.")]}},
    ],
}

#: the Watch's captions' numbers, read off the recording (tests/test_s27_screens.py checks them against the bench)
WATCH = {"E": 1.614, "U0": 1.498, "I0": 1.41, "R0": 0.083, "U1": 1.371, "r1": 0.19, "U20": 1.358, "Ur": 1.599,
         "Us": 1.499, "ro": 0.72, "Uk": 0.193}

VIZ = {
    "id": "s27_emf_internal_resistance",
    "title": T("EMF and internal resistance of a cell"),
    "summary": T("A real AA cell, an artificial cell and a lab supply on a rheostat: the voltage at the terminals falls "
                 "with the current, at once and then as the cell polarises; the EMF and the internal resistance read "
                 "with real meters placed right and wrong."),
    "purpose": T("The school laboratory work on a computed bench: the EMF and the internal resistance of a source from "
                 "U(I) and from a short circuit; the teacher judges the results."),
    "version": "1.0",
    "schema": SCHEMA,
    "simulation": Simulation,
    "audience": "school",
    "section": "electromagnetism",
    "ui": "school",
    "teaser": T("A cell's voltage falls when it works: part at once, part over seconds."),
    "curriculum": [{"system": "FRP-SOO-2025-base", "grade": 10}, {"system": "AQA-7408", "section": "3.5.1"}],
    # the four EX4 school worlds with each other (design §1.1; s46 added at I4), and the EX3 circuit worlds
    "related": ["s24_ohms_law", "s25_connections", "s46_oscillating_circuit", "s26_lamp_circuit",
                "u46_electrons_in_wire", "r14_long_circuit", "s30_ampere_force"],
    "recordings": [
        {"id": "story", "preset": "story", "seconds": 23.8, "fps": 30, "speed": 0.01, "seed": 1, "poster": 7,
         "quantize": {"samples.s": "u16:col"},
         "script": [
             {"at": 2.0, "cmd": "speed", "args": {"value": 0.245}},
             {"at": 6.0, "cmd": "speed", "args": {"value": 5.0}},
             {"at": 9.8, "cmd": "speed", "args": {"value": 0.25}},
             {"at": 13.8, "cmd": "speed", "args": {"value": 5.0}},
             {"at": 17.8, "cmd": "new_world", "args": {"preset": "story_supply"}},
             {"at": 17.8, "cmd": "speed", "args": {"value": 0.2}},
             {"at": 20.8, "cmd": "new_world", "args": {"preset": "story_short"}},
             {"at": 20.8, "cmd": "speed", "args": {"value": 0.2}}],
         "captions": [
             {"at": 0.0, "text": T("A fresh AA cell (Energizer E91) and 1 Ω of a rheostat. Before the switch closes the "
                                   "voltmeter on the cell reads {e:.3f} V: its EMF.", e=WATCH["E"]), "hold": 2.0},
             {"at": 0.4, "text": T("The switch closes: at once the voltage falls to {u:.3f} V and {i:.2f} A flows — the "
                                   "cell's ohmic resistance, {r:.3f} Ω, takes the difference. The meters' displays "
                                   "follow in about 0.1 s.", u=WATCH["U0"], i=WATCH["I0"], r=WATCH["R0"]), "hold": 2.0},
             {"at": 2.0, "text": T("Then the voltage keeps falling as the cell polarises: {u:.3f} V after 1 s, so the "
                                   "cell now acts as {r:.2f} Ω.", u=WATCH["U1"], r=WATCH["r1"])},
             {"at": 6.0, "text": T("Slower still: {u:.3f} V after 20 s — the charge drawn lowers the EMF itself.",
                                   u=WATCH["U20"])},
             {"at": 9.8, "text": T("The switch opens: the voltage jumps back by the ohmic part and recovers, {u:.3f} V "
                                   "after 1 s, not yet the EMF of the rested cell.", u=WATCH["Ur"])},
             {"at": 17.8, "text": T("The lab supply set to 1.5 V on the same 1 Ω: {u:.3f} V. It does not sag: its "
                                    "output resistance is about {r:.2f} mΩ.", u=WATCH["Us"], r=WATCH["ro"])},
             {"at": 20.8, "text": T("Shorted through the ammeter, the supply holds its current limit, 3 A, and its "
                                    "voltage falls to {u:.3f} V: E/I tells nothing about a regulated supply.",
                                    u=WATCH["Uk"])}]},
    ],
    "screens": [
        {"id": "watch", "kind": "watch", "recording": "story"},
        {"id": "explore", "kind": "explore", "label": T("A complete circuit"), "preset": "complete",
         "fixed": {"vm": "cell", "input": "A"},
         "controls": [dict(_SRC4), dict(_LOAD7),
                      {"param": "T_C", "values": list(B.TEMPS), "default": B.T_ROOM, "label": T("Cell's temperature"),
                       "unit": T("°C")}],
         "acts": "now", "time": "axis", "axis": dict(_AXIS), "stop": {"frames": "all"},
         "quantize": {"samples.s": "u16:col"}, "overlays": ["voltages", "plot"], "traces": 0,
         "readouts": ["t_s", "U", "I", "E", "dU", "r", "P", "U_ohm", "U_pol", "E_now", "Q"]},
        {"id": "lab", "kind": "lab", "instruments": INSTRUMENTS, "steps": STEPS, "worksheet": WORKSHEET},
    ],
}
