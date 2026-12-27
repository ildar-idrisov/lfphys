# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S25: series, parallel and mixed connections — two or three resistors on a laboratory supply, the voltages and
currents read with real meters placed right and wrong (school, FRP grades 8 and 10; EX4 design
``lfphys/sources/explore_EX4_2026-12-07_design.md`` §1, §4, §4.2, §5–§7).

What the run computes (README.md of this folder has the model in full): a fixed bench (design §1.4, §4) of a laboratory
supply, a switch, copper leads, Vishay PR02 resistors connected in series, in parallel or mixed, and two Fluke 87V meters
placed by the set-up's slots (``engine/bench.py``), computed by the engine's network solver
(``lfphys.theories.approx.circuits``: Kirchhoff's laws, TR-BDF2 with error control) with the resistors' data sheet
(``lfphys.theories.models.circuit_parts``), the meters, their fuses and the supply from their manuals
(``lfphys.theories.models.instruments_electric``). From the moment the switch closes (t = 0): every branch's current and
every node's voltage, what each meter shows as its display settles, and each resistor's film temperature.

The screens: Watch (``story``: the voltmeter moved across one resistor, the other and both; the same with 1 MΩ; the
ammeter moved between a parallel connection's branches), Explore «Connections» (the settled bench: the connection, the
set of resistors, the voltmeter's and the ammeter's places, the ammeter's input), and Lab work, a narrow bench in three
parts (the voltages in series, the currents in parallel, a mixed connection), nothing hidden and nothing judged, with a
task sheet the teacher may change. No law parameter (school).
"""

from __future__ import annotations

import math

import numpy as np
from lfviz.errors import Refusal
from lfviz.params import Param, Schema
from lfviz.sim import Simulation as BaseSimulation

from lfphys.i18n import T
from lfphys.theories.models import instruments_electric as M

from .engine import bench as B

CHECK_AT = 0.5        # s after the switch closes: the checks are computed when the run reaches it (the displays settled)
LAB_END = 1.0         # s: Lab work's parts stop here (the displays settled to 10⁻⁷ of their change)
DIG = 7

TOPO_LABELS = {"series": T("R1 and R2 in series"), "parallel": T("R1 and R2 in parallel"),
               "mixed": T("R1 in series with R2 ∥ R3")}
SET_LABELS = {"low": T("10, 20 and 47 Ω"), "mid": T("100, 200 and 470 kΩ"), "high": T("three of 1 MΩ")}
VM_LABELS = {"R1": T("across R1"), "R2": T("across R2"), "R3": T("across R3"), "all": T("across the whole connection"),
             "none": T("not connected")}
AM_LABELS = {"main": T("in the main line"), "R1": T("in the branch of R1"), "R2": T("in the branch of R2"),
             "R3": T("in the branch of R3"), "none": T("not connected")}
INPUT_LABELS = {"mA": T("mA input (0.44 A fuse)"), "A": T("A input (11 A fuse)"), "uA": T("µA input (0.44 A fuse)")}
INPUT_UNIT = {"uA": (1e-6, "µA"), "mA": (1e-3, "mA"), "A": (1.0, "A")}

SCHEMA = Schema([
    Param("U", T("Supply voltage"), "float", 3.0, unit=T("V"), min=0.5, max=15.0,
          help=T("The voltage set on the laboratory supply Agilent E3610A: its 8 V range (current limit 3 A) up to 8 V, "
                 "its 15 V range (limit 2 A) above.")),
    Param("topology", T("Connection"), "select", "series", options=list(TOPO_LABELS.items())),
    Param("set", T("Resistors"), "select", "low", options=list(SET_LABELS.items()),
          help=T("Vishay PR02 resistors (2 W, ±5 %) at their marked values: R1, R2 and R3 in this order.")),
    Param("voltmeter", T("Voltmeter"), "select", "none", options=list(VM_LABELS.items()),
          help=T("A Fluke 87V on its voltage input (10 MΩ in parallel with less than 100 pF).")),
    Param("ammeter", T("Ammeter"), "select", "none", options=list(AM_LABELS.items()),
          help=T("A Fluke 87V on a current input, in series in the main line or in a branch.")),
    Param("input", T("Ammeter's input"), "select", "mA", options=list(INPUT_LABELS.items()),
          help=T("The µA input: a 100 Ω burden, ranges 600 and 6000 µA; the mA input: 1.8 Ω, ranges 60 and 400 mA; "
                 "both behind a 0.44 A fuse. The A input: 0.03 Ω behind an 11 A fuse, ranges 6 and 10 A.")),
], presets={
    "explore": {"label": T("Two resistors in series with a voltmeter and an ammeter"),
                "params": {"U": 3.0, "topology": "series", "set": "low", "voltmeter": "R1", "ammeter": "main",
                           "input": "mA"}},
    "story": {"label": T("Series, then parallel: the meters moved"),
              "params": {"U": 6.0, "topology": "series", "set": "low", "voltmeter": "R1", "ammeter": "main",
                         "input": "mA"}},
    "lab_series": {"label": T("The voltages in series"),
                   "params": {"U": 6.0, "topology": "series", "set": "low", "voltmeter": "R1", "ammeter": "none",
                              "input": "mA"}},
    "lab_parallel": {"label": T("The currents in parallel"),
                     "params": {"U": 3.0, "topology": "parallel", "set": "low", "voltmeter": "all", "ammeter": "main",
                                "input": "mA"}},
    "lab_mixed": {"label": T("A mixed connection"),
                  "params": {"U": 6.0, "topology": "mixed", "set": "low", "voltmeter": "all", "ammeter": "main",
                             "input": "mA"}},
})

MEASURABLES = [
    {"id": "t_s", "label": T("Time since the switch closed"), "unit": "s"},
    {"id": "U_V", "label": T("Voltmeter"), "unit": "V", "sigma": "U_V_err", "ref": "U_V0",
     "ref_label": T("without the meters")},
    {"id": "U_V_err", "label": T("Voltmeter's accuracy"), "unit": "V"},
    {"id": "U_V0", "label": T("Voltage at the voltmeter's place without the meters"), "unit": "V"},
    {"id": "I_A", "label": T("Ammeter"), "unit": "A", "sigma": "I_A_err", "ref": "I_A0",
     "ref_label": T("without the meters")},
    {"id": "I_A_err", "label": T("Ammeter's accuracy"), "unit": "A"},
    {"id": "I_A0", "label": T("Current at the ammeter's place without the meters"), "unit": "A"},
    {"id": "I", "label": T("Current from the supply"), "unit": "A"},
    {"id": "U_ab", "label": T("Voltage across the whole connection"), "unit": "V"},
]


def _r(x, digits: int = DIG):
    """A number for a frame's JSON, to ``digits`` significant digits (None stays None)."""
    if x is None:
        return None
    x = float(x)
    return 0.0 if x == 0.0 else float(f"{x:.{digits}g}")


def _text(r, inp: str | None = None) -> str:
    """A meter's display as a text with its unit (a current input shows its ranges' unit: µA, mA or A)."""
    if r is None:
        return ""
    if r.shown is None:
        return "OL"
    if r.unit == "A" and inp in ("uA", "mA"):
        f, u = INPUT_UNIT[inp]
        nd = max(0, -int(math.floor(math.log10(r.resolution / f) + 1e-9)))
        return f"{r.shown / f:.{nd}f} {u}"
    return f"{r.text} {r.unit}"


def _ohms(R: float) -> str:
    """A marked value as the drawing writes it: «10 Ω», «100 kΩ», «1 MΩ»."""
    for f, u in ((1e6, "MΩ"), (1e3, "kΩ"), (1.0, "Ω")):
        if R >= f:
            return f"{R / f:g} {u}"
    return f"{R:g} Ω"


def _ohms_text(R: float):
    """The same value in a sentence, in the reader's language."""
    return T("{r:g} MΩ", r=R / 1e6) if R >= 1e6 else T("{r:g} kΩ", r=R / 1e3) if R >= 1e3 else T("{r:g} Ω", r=R)


def _refusal(params: dict):
    s = B.Setup.of(params)
    r = B.place_refusal(s)
    if r is not None:
        return Refusal(r[0], r[1])
    rng, _lim = B.supply_range(s.U)
    if not (0.0 < s.U <= 15.0 * 1.05):
        return Refusal(T("The supply E3610A gives at most {v:.2f} V", v=15.0 * 1.05), T("lower the supply voltage"))
    # the resistors' data sheet: the film at its steady temperature (the closed form, the same network): above 250 °C
    # the sheet gives no resistance, the run is refused
    cf = B.closed_form(s)
    for name, R in s.values.items():
        from lfphys.theories.models import circuit_parts as CP
        part = CP.PR02Resistor(R, B.TOLERANCE, deviation=0.0, tcr=0.0)
        P = cf["U"][name] ** 2 / R
        T_f = part.hot_spot(P, B.T_AMB)
        if T_f > CP.PR02["T_film_max"]:
            return Refusal(T("{r} ({v}) would take {p:.3g} W at {u:.3g} V: its film would reach {t:.0f} °C, above the "
                             "250 °C where its data sheet ends (rated 2 W)", r=name, v=_ohms_text(R), p=P, u=s.U, t=T_f),
                           T("lower the supply voltage"))
    return None


class Simulation(BaseSimulation):
    default_speed = 0.5
    speed_range = (1e-3, 10.0)

    @classmethod
    def check_params(cls, params):
        r = _refusal(params)
        if r is not None:
            raise r

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        r = _refusal(params)
        if r is not None:
            raise r
        self.s = B.Setup.of(params)
        self.b = B.Bench(self.s)
        self.cf = B.closed_form(self.s)
        self.cf0 = B.closed_form(self.s, meters=False)
        self.closed = False
        self.n_events = 0
        self.checked = False

    def engine_modules(self):
        return ["theories.approx.circuits", "theories.models.circuit_parts", "theories.models.instruments_electric",
                "core.data:copper_iacs"]

    # --- the header ------------------------------------------------------------------------------------------------------
    def header(self):
        s, b = self.s, self.b
        vals = s.values
        appr = [
            T("lumped elements (Kirchhoff's laws): the bench is about 1 m across, so the field crosses it in a few "
              "nanoseconds, far below the 1 µs of the first sample"),
            T("the resistors at their marked values: a real PR02 lies within ±5 % of it, and its resistance changes "
              "with its film's temperature by up to ±250 ppm/K of either sign (the sheet's bound); the drawer gives "
              "each resistor's band at its power"),
            T("the switch: an ideal contact, no bounce (no data for a school switch were found); the switch's lead is "
              "one element with it"),
            T("the meters' own leads and the connections between the resistors: no resistance (no data); the "
              "supply's two leads are copper, 0.5 m of 0.5 mm² each"),
            T("a meter's display: one pole reaching 80 % of a step in 100 ms (the manual's response); its four "
              "updates a second are not modelled"),
            T("the supply E3610A: the output resistance bounded by its load regulation, the current limit as an "
              "instant crossover from constant voltage to constant current"),
            T("the resistors' film at its steady temperature for its power (the sheet prints no thermal time "
              "constant); the room at 20 °C"),
        ]
        slots = view_slots(s)
        h = {
            "title": T("Connections: {topo}", topo=TOPO_LABELS[s.topology]),
            "text": T("A laboratory supply drives two or three resistors connected in series, in parallel or mixed, "
                      "through a switch and copper leads; Fluke 87V meters are placed in or across the circuit. The "
                      "switch closes at t = 0. Kirchhoff's laws are solved in this run by the engine with the "
                      "resistors' data sheet and the meters' and the supply's own resistances, limits and fuses: every "
                      "branch's current, every node's voltage and what the meters show are the run's."),
            "circuit": {"netlist": {k: v for k, v in b.netlist.items()}, "slots": slots, "probes": {}},
            "bench": {"U": s.U, "range": b.range, "i_limit": b.i_limit, "r_out": b.r_out, "r_lead": b.r_lead,
                      "values": {k: float(v) for k, v in vals.items()},
                      "marks": {k: _ohms(v) for k, v in vals.items()},
                      "burden": M.INSTRUMENTS[B.METER]["data"]["burden"][s.inp] if s.am != "none" else None,
                      "R_V": M.INSTRUMENTS[B.METER]["data"]["R_in"] if s.vm != "none" else None},
            "measurables": MEASURABLES, "units": {"t": T("s")}, "actions": [],
            "approximations": appr,
        }
        return h, {}

    def after_header(self):
        self._send(0.0)

    # --- time --------------------------------------------------------------------------------------------------------------
    def advance(self, t_target):
        self.t = float(t_target)
        self.b.advance(self.t)
        self._send(self.t)

    def max_step(self):
        return 0.05

    def _send(self, t):
        b = self.b
        k = b.index_at(t)
        if not self.closed and t >= -1e-12:
            self.closed = True
            self.emit({"type": "event", "kind": "switch", "t": 0.0, "text": T("the switch closes"), "data": {}})
        while self.n_events < len(b.events) and b.events[self.n_events]["t"] <= t + 1e-12:
            e = b.events[self.n_events]
            self.n_events += 1
            # the engine's events on this bench: the ammeter's fuse (the resistors' sheet is applied to the settled
            # operating point in the checks)
            name = e.get("element", "")
            text = (T("the ammeter's fuse clears: its current input is open") if e["kind"] == "blown"
                    else T("{r}: {k}", r=name, k=str(e["kind"])))
            self.emit({"type": "event", "kind": e["kind"], "name": name, "t": float(e["t"]), "text": text,
                       "data": {}, "notify": True})
        if not self.checked and t >= CHECK_AT - 1e-9:
            self.checked = True
            self._checks(k)

    # --- checks ------------------------------------------------------------------------------------------------------------
    def _check(self, cid, label, value, ref, unit, tol, note, ok=None, info=False):
        value = None if value is None else float(value)
        ref = None if ref is None else float(ref)
        rel = (value - ref) / ref if (ref not in (None, 0.0) and value is not None) else None
        m = {"type": "check", "t": self.t, "id": cid, "label": label, "value": value, "ref": ref,
             "unit": unit, "rel": rel, "tol": tol, "group": "", "note": note}
        if ok is not None:
            m["ok"] = bool(ok)
        if info:
            m["info"] = True
        self.emit(m)

    def _checks(self, k):
        b, s, cf = self.b, self.s, self.cf
        i_max = float(np.max(np.abs(b.i["PS"][: k + 1]))) or 1e-300
        floor = 2.3e-16 * max(s.U, 1e-3) / (b.r_lead * i_max)
        tol = max(1e-9, 4.0 * floor)
        self._check("tellegen", T("the solver's consistency: Kirchhoff's laws (Tellegen)"), b.tr.tellegen, None, "", tol,
                    T("the largest |Σp| over the run's largest |p|: Σp is Kirchhoff's current law weighted by the node "
                      "voltages, so it checks the solver's equations, whatever the parts' laws; tolerance 10⁻⁹ or four "
                      "times the rounding of a node voltage at this current, {f:.1e}", f=floor),
                    ok=b.tr.tellegen <= tol)
        en = b.tr.energy()
        etol = max(1e-6, 4.0 * floor)
        self._check("energy", T("the solver's consistency: energy quadrature"), en["relative"], None, "", etol,
                    T("the energy the supply gave, integrated step by step, against the heat the parts' own laws give "
                      "and the change of their stored energy: |residual| over the largest of them; it checks the "
                      "integration, whatever the parts' laws"), ok=en["relative"] <= etol)
        tl = 1e-7
        note = T("against the same bench solved by the rules of series and parallel connection (every resistance of the "
                 "bench, the meters' and the leads' included); tolerance 10⁻⁷ (the solver's error control, 10⁻⁶ per "
                 "step, on a settled circuit)")
        self._check("I", T("current from the supply"), b.supply_current(k), cf["I"], "A", tl, note)
        if "VM" in b.has:
            self._check("VM", T("voltage across the voltmeter"), b.signal("VM", k), cf["VM"], "V", tl, note)
        if "AM" in b.has:
            self._check("AM", T("current through the ammeter"), b.signal("AM", k), cf["AM"], "A", tl, note)
        for name in s.values:
            self._check(f"I_{name}", T("{r}'s current", r=name), b.current(name, k), cf["I_R"][name], "A", tl, note)
        for key, cid in (("VM", "VM0"), ("AM", "AM0")):
            if key not in b.has:
                continue
            ref = self.cf0[key]
            here = cf[key]
            self._check(cid, T("the voltmeter: the change the meters make") if key == "VM"
                        else T("the ammeter: the change the meters make"),
                        here, ref, "V" if key == "VM" else "A", None,
                        T("the value at the meter's place with both meters connected (the rules of connection, every "
                          "resistance of the bench) against the same place without the meters: {d:+.3g} %",
                          d=100.0 * (here / ref - 1.0) if ref else 0.0), info=True)
        for name in s.values:
            st = b.sheet(name, k)
            for flag, text in (("over_P", T("{r} takes more than its derated power", r=name)),
                               ("over_U", T("{r} is above its voltage limit", r=name)),
                               ("over_hot_spot", T("{r}'s film is above the sheet's hot-spot limit of 220 °C", r=name))):
                if st[flag]:
                    self.emit({"type": "event", "kind": flag, "name": name, "t": self.t, "text": text, "data": {},
                               "notify": True})
            lo, hi = st["band"]
            R = s.values[name]
            self._check(f"sheet_{name}", T("{r}'s film temperature (a value, not a check)", r=name), st["T_film"], None,
                        "°C", None,
                        T("{r} ({v}): {p:.3g} W (derated limit {pm:.3g} W), the film at {t:.1f} °C by the sheet's "
                          "75 K/W; with the sheet's ±5 % and ±250 ppm/K its resistance lies between {lo:.6g} and "
                          "{hi:.6g} Ω at this power", r=name, v=_ohms_text(R), p=st["P"], pm=st["P_max"], t=st["T_film"],
                          lo=lo, hi=hi), info=True)
        for key in ("VM", "AM"):
            if key in b.has:
                sig, disp = b.signal(key, k), b.display(key, k)
                self._check(f"disp_{key}", T("the voltmeter's display settled (a value, not a check)") if key == "VM"
                            else T("the ammeter's display settled (a value, not a check)"),
                            abs(disp - sig) / max(abs(sig), 1e-300), None, "", None,
                            T("the display's relative difference from its input at {t:g} s after the switch closed (its "
                              "response: 80 % of a step in 100 ms)", t=float(b.t[k])), info=True)

    # --- frames ------------------------------------------------------------------------------------------------------------
    def frame(self):
        b, s = self.b, self.s
        k = b.index_at(self.t)
        tk = float(b.t[k])
        on = tk > 1e-12 and self.t > 1e-12
        i = {n: _r(v[k], 10) for n, v in b.i.items()}
        v = {n: _r(x[k], 10) for n, x in b.v.items()}
        meta = {"circuit": {"i": i, "v": v, "t": tk}, "switches": {"S": on}}
        readings, meas, notes = {}, {}, {}
        rv = b.reading("VM", k) if "VM" in b.has else None
        ra = b.reading("AM", k) if "AM" in b.has else None
        if rv is not None:
            readings["VM"] = _text(rv)
        if ra is not None:
            readings["AM"] = _text(ra, s.inp)
        meta["readings"] = readings
        meas["t_s"] = _r(self.t, 9) if on else None
        if rv is not None:
            meas["U_V"] = rv.shown
            meas["U_V_err"] = _r(rv.err_high, 3) if rv.shown is not None else None
            meas["U_V0"] = _r(self.cf0["VM"])
            if rv.shown is None:
                notes["U_V"] = T("the display reads OL: {u:.4g} V, beyond the 1000 V it holds", u=b.display("VM", k))
        if ra is not None:
            meas["I_A"] = ra.shown
            meas["I_A_err"] = _r(ra.err_high, 3) if ra.shown is not None else None
            meas["I_A0"] = _r(self.cf0["AM"])
            if ra.shown is None:
                f, u = INPUT_UNIT[s.inp]
                top = {"uA": 6000.0, "mA": 600.0, "A": 10.0}[s.inp]
                notes["I_A"] = T("the display reads OL: {i:.3g} {u} flows through the {inp}, beyond the {m:g} {u} it "
                                 "holds", i=abs(b.display("AM", k)) / f, u=u, inp=INPUT_LABELS[s.inp], m=top)
        meas["I"] = _r(b.supply_current(k))
        meas["U_ab"] = _r(b.volt("a", k) - b.volt("b", k))
        meta["meas"] = {k2: v2 for k2, v2 in meas.items() if v2 is not None}
        if notes:
            meta["meas_note"] = notes
        return meta, {}

    # --- Lab work's computed values ---------------------------------------------------------------------------------------
    @classmethod
    def lab_reference(cls, step_id, fixed, values, reference=None):
        """The world's computed values for a lab step's laws (listed in the drawer under «Computed for this bench», never
        beside the student's fit), by the rules of series and parallel connection with every resistance of the bench
        (``engine/bench.py closed_form``)."""
        spec = LAWS.get((step_id, reference))
        if spec is None:
            raise ValueError(T("no law {ref} for the step {step}", ref=str(reference), step=step_id))
        base = dict(SCHEMA.presets[spec["preset"]]["params"])
        base.update(spec["set"])
        us = sorted(float(u) for u in (values.get("U") or [base["U"]]))
        if spec["kind"] == "ratio":
            # the voltmeter's voltage against the supply's setting: the least-squares line through the origin over the
            # step's voltages (the supply's output resistance grows with its setting: the ratio moves by 10⁻⁵)
            ys = [B.closed_form(B.Setup.of({**base, "U": u}))["VM"] for u in us]
            g = sum(u * y for u, y in zip(us, ys)) / sum(u * u for u in us)
            how = T("the rules of connection with every resistance of the bench: the least-squares line through the "
                    "origin of the voltmeter's voltage against the supply's setting over the step's voltages, "
                    "{g:.5f}; the meters' reading errors scatter the points about it", g=g)
        else:
            cf = B.closed_form(B.Setup.of({**base, "U": us[-1]}))
            g = cf["AM"] / cf["VM"]
            how = T("the rules of connection with every resistance of the bench: the ammeter's current over the "
                    "voltmeter's voltage, {g:.6g} A/V, the same at every setting of the supply; the meters' reading "
                    "errors scatter the points about it", g=g)
        return {"value": g, "unit": spec["unit"], "label": spec["label"], "how": how, "kind": "closed form"}


def view_slots(s) -> dict:
    """The schematic's slots of a set-up (``web/view.js`` LAYOUT): the main line's ammeter, the connection with an
    ammeter in a branch, the voltmeter's place."""
    br = s.am if s.am in B.BRANCHES[s.topology] else "none"
    return {"main": "on" if s.am == "main" else "off",
            "net": s.topology if s.topology == "series" else f"{s.topology}_{br}",
            "vm": f"{s.topology}_{s.vm}"}


# --- the screens (design §4.2) ----------------------------------------------------------------------------------------
def _ctl(cid, label, param, values, labels, default):
    return {"id": cid, "label": label, "values": list(values), "labels": [labels[v] for v in values],
            "sets": {param: list(values)}, "default": default}


_TOPO = _ctl("topo", T("Connection"), "topology", B.TOPOLOGIES, TOPO_LABELS, "series")
_SET = _ctl("rs", T("Resistors"), "set", ("low", "mid", "high"), SET_LABELS, "low")
_VM = _ctl("vm", T("Voltmeter"), "voltmeter", ("R1", "R2", "R3", "all", "none"), VM_LABELS, "R1")
_AM = _ctl("am", T("Ammeter"), "ammeter", ("main", "R1", "R2", "R3", "none"), AM_LABELS, "main")
_INP = _ctl("inp", T("Ammeter's input"), "input", ("mA", "A", "uA"), INPUT_LABELS, "mA")

INSTRUMENTS = {
    "voltmeter": {"kind": "readout", "label": T("Voltmeter (Fluke 87V, V input; error: the manual's accuracy)"),
                  "unit": "V", "division": 0.0001, "reads": "U_V", "sigma": "U_V_err"},
    "ammeter": {"kind": "readout", "label": T("Ammeter (Fluke 87V, current input; error: the manual's accuracy)"),
                "unit": "A", "division": 1e-7, "reads": "I_A", "sigma": "I_A_err"},
    "supply": {"kind": "readout", "label": T("The supply's setting"), "unit": "V", "division": 0.01, "error": 0.0,
               "error_note": T("the setting the set-up gives the supply (its own display is not modelled)"),
               "reads": "control:U"},
    "clock": {"kind": "readout", "label": T("Clock: the time since the switch closed"), "unit": "s", "division": 0.01,
              "error": 0.0, "error_note": T("the world's clock: the moment shown"), "reads": "t_s"},
}

#: the laws' set-ups (lab_reference)
LAWS = {
    ("series", "k_low"): {"preset": "lab_series", "set": {"voltmeter": "R1", "set": "low"}, "kind": "ratio",
                          "unit": "", "label": T("slope of U against U₀, the voltmeter across R1 of 10 Ω and 20 Ω")},
    ("series", "k_high"): {"preset": "lab_series", "set": {"voltmeter": "R1", "set": "high"}, "kind": "ratio",
                           "unit": "", "label": T("slope of U against U₀, the voltmeter across R1 of 1 MΩ and 1 MΩ")},
    ("parallel", "g_main"): {"preset": "lab_parallel", "set": {"ammeter": "main", "input": "mA", "set": "low"},
                             "kind": "slope", "unit": T("A/V"),
                             "label": T("slope of I against U, the ammeter's mA input in the main line, 10 Ω ∥ 20 Ω")},
    ("parallel", "g_r1"): {"preset": "lab_parallel", "set": {"ammeter": "R1", "input": "mA", "set": "low"},
                           "kind": "slope", "unit": T("A/V"),
                           "label": T("slope of I against U, the ammeter's mA input in the branch of R1 = 10 Ω")},
    ("mixed", "g_all"): {"preset": "lab_mixed", "set": {"ammeter": "main", "voltmeter": "all", "input": "mA",
                                                         "set": "low"},
                         "kind": "slope", "unit": T("A/V"),
                         "label": T("slope of I against U, the whole connection, 10 Ω + 20 Ω ∥ 47 Ω")},
}

_STEP_CLOCK = {"frame_dt": 0.05, "stop": {"world_s": LAB_END}}

# The texts of STEPS and WORKSHEET (titles, goals, hints, the FRP names, the task sheet's goal, bench, procedure, record
# and variants) and their translations in locales/ are Site Materials: CC BY-NC-SA 4.0 (LICENSE.md §1 item 8, §9). The
# code and the other data around them stay under LicenseRef-lfphys-Research-1.0.
STEPS = [
    {"id": "series", "title": T("The voltages in series"),
     "goal": T("Check how the voltages add in a series connection. Connect the voltmeter across R1, across R2 and across "
               "both, close the switch and read it once the display has settled; do it for each supply voltage and "
               "each set of resistors."),
     "hint": T("U₁ + U₂ against U of the whole: compare them yourself, row by row; with the 1 MΩ resistors look at what "
               "the voltmeter's own 10 MΩ does"),
     "preset": "lab_series", "fixed": {},
     "controls": [{"param": "U", "values": [1.5, 3.0, 4.5, 6.0, 7.5, 9.0], "default": 6.0, "label": T("Supply"),
                   "unit": T("V")},
                  _ctl("vm", T("Voltmeter"), "voltmeter", ("R1", "R2", "all"), VM_LABELS, "R1"),
                  dict(_SET)],
     "instruments": ["supply", "voltmeter", "clock"],
     "columns": [{"id": "U0", "label": T("U₀ (supply), V"), "from": "supply"},
                 {"id": "U", "label": T("U, V"), "from": "voltmeter"},
                 {"id": "t", "label": T("t, s"), "from": "clock"},
                 {"id": "k", "label": T("U / U₀"), "expr": "U / U0"}],
     "plot": {"x": "U0", "y": "U", "fit": "line0", "fits": ["line0", "line"]},
     "laws": [{"x": "U0", "y": "U", "model": "line0", "quantity": "slope", "label": LAWS[("series", "k_low")]["label"],
               "unit": "", "reference": "k_low"},
              {"x": "U0", "y": "U", "model": "line0", "quantity": "slope", "label": LAWS[("series", "k_high")]["label"],
               "unit": "", "reference": "k_high"}],
     **_STEP_CLOCK, "readouts": ["t_s", "U_V"]},
    {"id": "parallel", "title": T("The currents in parallel"),
     "goal": T("Check how the current divides in a parallel connection. With the voltmeter across the pair, put the "
               "ammeter in the main line, then in the branch of R1, then of R2, and read both meters each time."),
     "hint": T("I₁ + I₂ against the main line's I: compare them yourself; try each input of the ammeter, and the "
               "kΩ and MΩ resistors"),
     "preset": "lab_parallel", "fixed": {},
     "controls": [{"param": "U", "values": [0.5, 1.0, 1.5, 2.0, 2.5, 3.0], "default": 3.0, "label": T("Supply"),
                   "unit": T("V")},
                  _ctl("am", T("Ammeter"), "ammeter", ("main", "R1", "R2"), AM_LABELS, "main"),
                  dict(_INP), dict(_SET)],
     "instruments": ["voltmeter", "ammeter", "clock"],
     "columns": [{"id": "U", "label": T("U, V"), "from": "voltmeter"},
                 {"id": "I", "label": T("I, A"), "from": "ammeter"},
                 {"id": "t", "label": T("t, s"), "from": "clock"},
                 {"id": "R", "label": T("R = U / I, Ω"), "expr": "U / I"}],
     "plot": {"x": "U", "y": "I", "fit": "line0", "fits": ["line0", "line"]},
     "laws": [{"x": "U", "y": "I", "model": "line0", "quantity": "slope", "label": LAWS[("parallel", "g_main")]["label"],
               "unit": T("A/V"), "reference": "g_main"},
              {"x": "U", "y": "I", "model": "line0", "quantity": "slope", "label": LAWS[("parallel", "g_r1")]["label"],
               "unit": T("A/V"), "reference": "g_r1"}],
     **_STEP_CLOCK, "readouts": ["t_s", "U_V", "I_A"]},
    {"id": "mixed", "title": T("A mixed connection"),
     "goal": T("Study R1 in series with R2 ∥ R3: measure the voltage across each part and across the whole, and the "
               "current in the main line and in each branch; find the whole connection's resistance."),
     "hint": T("the rules of series and parallel connection apply part by part; R = U / I is a column of the table"),
     "preset": "lab_mixed", "fixed": {},
     "controls": [{"param": "U", "values": [3.0, 4.5, 6.0, 7.5, 9.0], "default": 6.0, "label": T("Supply"),
                   "unit": T("V")},
                  _ctl("vm", T("Voltmeter"), "voltmeter", ("all", "R1", "R2", "R3"), VM_LABELS, "all"),
                  _ctl("am", T("Ammeter"), "ammeter", ("main", "R2", "R3"), AM_LABELS, "main"),
                  dict(_INP), dict(_SET)],
     "instruments": ["voltmeter", "ammeter", "clock"],
     "columns": [{"id": "U", "label": T("U, V"), "from": "voltmeter"},
                 {"id": "I", "label": T("I, A"), "from": "ammeter"},
                 {"id": "t", "label": T("t, s"), "from": "clock"},
                 {"id": "R", "label": T("R = U / I, Ω"), "expr": "U / I"}],
     "plot": {"x": "U", "y": "I", "fit": "line0", "fits": ["line0", "line"]},
     "laws": [{"x": "U", "y": "I", "model": "line0", "quantity": "slope", "label": LAWS[("mixed", "g_all")]["label"],
               "unit": T("A/V"), "reference": "g_all"}],
     **_STEP_CLOCK, "readouts": ["t_s", "U_V", "I_A"]},
]

WORKSHEET = {
    "frp": [
        {"system": "FRP-OOO-2025-base", "programme": T("Russian federal programme, basic level, grades 7–9 (2025)"),
         "grade": 8, "kind": "lab", "part": "series",
         "name": T("“Checking the rule of adding voltages in a series connection of two resistors”")},
        {"system": "FRP-OOO-2025-base", "programme": T("Russian federal programme, basic level, grades 7–9 (2025)"),
         "grade": 8, "kind": "lab", "part": "parallel",
         "name": T("“Checking the rule for the current in a parallel connection of resistors”")},
        {"system": "FRP-SOO-2025-base", "programme": T("Russian federal programme, basic level, grades 10–11 (2025)"),
         "grade": 10, "kind": "lab", "part": "mixed", "name": T("“A study of a mixed connection of resistors”")},
    ],
    "goal": T("Check the rules of series and parallel connection on a bench with real meters, and see when and why the "
              "meters' readings depart from them."),
    "bench": [
        T("A laboratory supply Agilent E3610A (0–8 V with a 3 A current limit, up to 15 V with 2 A), a switch, copper "
          "leads of 0.5 mm², Vishay PR02 resistors (2 W, ±5 %): 10, 20 and 47 Ω, or 100, 200 and 470 kΩ, or three of "
          "1 MΩ; and two Fluke 87V multimeters: a voltmeter (10 MΩ) and an ammeter (its µA input with a 100 Ω burden, "
          "its mA input with 1.8 Ω, both behind a 0.44 A fuse, or its A input with 0.03 Ω behind an 11 A fuse)."),
        T("The switch closes at t = 0 and the clock counts from then; the meters' displays settle in a few tenths of a "
          "second. The meters can be put in several places; the computed circuit is the one drawn."),
    ],
    "procedure": [
        T("Part 1: R1 and R2 in series. Put the voltmeter across R1, across R2 and across both; at each supply voltage "
          "close the switch and read it at the end (1 s). Compare U₁ + U₂ with U. Do the same with the 1 MΩ "
          "resistors."),
        T("Part 2: R1 and R2 in parallel, the voltmeter across the pair. Put the ammeter in the main line, then in each "
          "branch; read both meters. Compare I₁ + I₂ with I. Try each input of the ammeter and each set of resistors."),
        T("Part 3: R1 in series with R2 ∥ R3. Measure the voltage across R1, across the pair and across the whole, the "
          "current in the main line and in each branch; find the whole connection's resistance from U and I and "
          "compare it with the rules of connection."),
    ],
    "record": [
        T("the table of each part with every reading and its error"),
        T("the sums U₁ + U₂ and I₁ + I₂ against U and I, with their errors"),
        T("the resistance of the whole connection from your readings and from the marked values"),
        T("your conclusion for each part: where the rules held within the errors, and what the meters changed"),
    ],
    "record_rows": 20,
    "variants": [
        {"id": "grade8", "grade": 8, "label": T("Grade 8: series and parallel"),
         "steps": ["series", "parallel"],
         "values": {"series": {"vm": "R1", "rs": "low"}, "parallel": {"am": "main", "inp": "mA", "rs": "low"}},
         "text": {"goal": T("Check the rule of adding voltages in a series connection and the rule for the current in "
                            "a parallel connection."),
                  "procedure": [T("Part 1: with 10 Ω and 20 Ω in series, read the voltmeter across R1, across R2 and "
                                  "across both at 3, 6 and 9 V. Does U₁ + U₂ equal U?"),
                                T("Part 2: with 10 Ω and 20 Ω in parallel, read the ammeter in the main line and in "
                                  "each branch at 3 V. Does I₁ + I₂ equal I? Repeat with the A input.")],
                  "record": [T("the tables of both parts with the errors"),
                             T("your conclusion: did the rules hold within the errors?")]}},
        {"id": "grade10", "grade": 10, "label": T("Grade 10: a mixed connection"),
         "steps": ["mixed"], "values": {"mixed": {"vm": "all", "am": "main", "inp": "mA", "rs": "low"}},
         "text": {"goal": T("Study a mixed connection of resistors and find its resistance."),
                  "procedure": [T("Measure U and I of the whole connection at several supply voltages, then the "
                                  "voltage across each part and the current in each branch at 6 V; compare R = U / I "
                                  "with R1 + R2·R3 / (R2 + R3).")]}},
    ],
}

#: the Watch's worlds: (the moment it starts, s played; its parameters over the preset «story»)
STORY = [(0.0, {}), (3.0, {"voltmeter": "R2"}), (6.0, {"voltmeter": "all"}),
         (9.0, {"set": "high", "voltmeter": "R1", "input": "uA"}), (12.0, {"set": "high", "voltmeter": "R2", "input": "uA"}),
         (15.0, {"set": "high", "voltmeter": "all", "input": "uA"}),
         (18.0, {"topology": "parallel", "U": 3.0, "voltmeter": "all", "ammeter": "main"}),
         (21.0, {"topology": "parallel", "U": 3.0, "voltmeter": "all", "ammeter": "R1"}),
         (24.0, {"topology": "parallel", "U": 3.0, "voltmeter": "all", "ammeter": "R2"})]
STORY_SPEED = 0.5      # world seconds per played second: each world 1.5 s of the bench in 3 s
#: the Watch's captions' numbers, read off the recording at 1 s after each switch closes (tests/test_s25_screens.py
#: checks them against it)
WATCH = {"u1": 1.885, "i": 188.5, "u2": 3.769, "u": 5.654, "s": 5.654, "h1": 2.857, "h2": 2.857, "hu": 6.000,
         "hs": 5.714, "d": 4.77, "im": 352.9, "i1": 253.0, "i2": 136.9, "is": 389.9, "p": 10.48}

VIZ = {
    "id": "s25_connections",
    "title": T("Series, parallel and mixed connections"),
    "summary": T("Two or three resistors on a laboratory supply, in series, in parallel or mixed: the voltages add, the "
                 "currents divide, and real meters placed in the circuit change what they measure."),
    "purpose": T("The school laboratory works on series, parallel and mixed connection on a computed bench: connect the "
                 "meters, measure, fill the table and compare the sums; the teacher judges the results."),
    "version": "1.0",
    "schema": SCHEMA,
    "simulation": Simulation,
    "audience": "school",
    "section": "electromagnetism",
    "ui": "school",
    "teaser": T("Two 1 MΩ resistors on 6 V: the voltmeter reads less than 3 V across each."),
    "curriculum": [{"system": "FRP-OOO-2025-base", "grade": 8}, {"system": "FRP-SOO-2025-base", "grade": 10},
                   {"system": "AP2", "unit": 11}],
    # the design §1.1: «the four with each other» (S24, S25, S27, S46), and the EX3 circuit worlds; [error in earlier]
    # (review R-S4a R2) s46_oscillating_circuit was missing
    "related": ["s24_ohms_law", "s27_emf_internal_resistance", "s46_oscillating_circuit", "s26_lamp_circuit",
                "u46_electrons_in_wire", "r14_long_circuit"],
    "recordings": [
        {"id": "story", "preset": "story", "seconds": 27, "fps": 10, "speed": STORY_SPEED, "seed": 1, "poster": 8,
         "script": [{"at": at, "cmd": "new_world", "args": {"preset": "story", "params": p}} for at, p in STORY[1:]],
         "captions": [
             {"at": 0.0, "text": T("R1 = 10 Ω and R2 = 20 Ω in series on 6 V, a voltmeter across R1 and an ammeter in "
                                   "the main line. The switch closes; the meters' displays settle in a few tenths of a "
                                   "second."), "hold": 2.5},
             {"at": 2.0, "text": T("The voltmeter across R1 reads {u1:.3f} V, the ammeter in the main line {i:.1f} mA.",
                                   u1=WATCH["u1"], i=WATCH["i"]), "hold": 2.0},
             {"at": 5.0, "text": T("Moved across R2, the voltmeter reads {u2:.3f} V.", u2=WATCH["u2"])},
             {"at": 8.0, "text": T("Across both: {u:.3f} V; {u1:.3f} + {u2:.3f} = {s:.3f} V. One current flows through "
                                   "both, and the voltages add.", u=WATCH["u"], u1=WATCH["u1"], u2=WATCH["u2"],
                                   s=WATCH["s"]), "hold": 3.0},
             {"at": 11.0, "text": T("The same with two resistors of 1 MΩ: across R1 the voltmeter reads {h1:.3f} V, "
                                    "not half of 6 V.", h1=WATCH["h1"]), "hold": 2.0},
             {"at": 17.0, "text": T("Across both {hu:.3f} V, but {h1:.3f} + {h2:.3f} = {hs:.3f} V, {d:.1f} % less. The "
                                    "voltmeter's own 10 MΩ in parallel with 1 MΩ lowers the voltage it measures: the "
                                    "meter has changed the circuit.", hu=WATCH["hu"], h1=WATCH["h1"], h2=WATCH["h2"],
                                    hs=WATCH["hs"], d=WATCH["d"]), "hold": 4.0},
             {"at": 20.0, "text": T("R1 and R2 in parallel on 3 V: the ammeter on its mA input in the main line reads "
                                    "{im:.1f} mA.", im=WATCH["im"])},
             {"at": 26.0, "text": T("In the branch of R1 it read {i1:.1f} mA, in the branch of R2 {i2:.1f} mA: together "
                                    "{s:.1f} mA, {p:.1f} % more than in the main line. Wherever it is put, the mA "
                                    "input's 1.8 Ω changes the circuit.", i1=WATCH["i1"], i2=WATCH["i2"],
                                    s=WATCH["is"], p=WATCH["p"]), "hold": 4.0}]},
    ],
    "screens": [
        {"id": "watch", "kind": "watch", "recording": "story"},
        {"id": "explore", "kind": "explore", "label": T("Connections"), "preset": "explore", "fixed": {},
         "controls": [dict(_TOPO), dict(_SET), dict(_VM), dict(_AM), dict(_INP)],
         "acts": "now", "time": "none", "frame_dt": 1.0, "stop": {"world_s": 1.0},
         "overlays": ["voltages"], "traces": 0, "readouts": ["U_V", "I_A"]},
        {"id": "lab", "kind": "lab", "instruments": INSTRUMENTS, "steps": STEPS, "worksheet": WORKSHEET},
    ],
}
