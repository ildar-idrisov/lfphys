# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S26: a lamp in a circuit — a lamp switched on, how the current flows, the lamp's current against its voltage with
real meters (school, FRP grades 8 and 10; EX3 electricity design ``lfphys/sources/explore_EX3_electricity_2026-11-29_design.md``
§3.1, §3.2, §6, §7, §9).

What the run computes (README.md of this folder has the model in full): a fixed bench (design §1.4) of a laboratory
supply, a switch, the lamp MN 3.5-0.26 (or a 15 Ω resistor, or two lamps), copper leads and Fluke 87V meters placed by
the set-up's slots (``engine/bench.py``), computed by the engine's network solver (``lfphys.theories.approx.circuits``:
Kirchhoff's laws, TR-BDF2 with error control) with the lamp's tungsten filament heating by its own measured data
(``lfphys.theories.models.circuit_devices``), the meters, the meters' fuses and the supply from their manuals
(``lfphys.theories.models.instruments_electric``), and the electrons of the copper lead
(``lfphys.theories.models.free_electrons``). From the moment the switch closes (t = 0): every branch's current and
every node's voltage, the filament's temperature, colour and light, what each meter shows, the fuse or the filament
when they give way, the electrons' mean displacement in the lead (the charge that has passed over n e A).

«How the current flows» (design §3.1): the current's value and direction on every branch (the schematic), the meters'
readings, the I(t) and T(t) of the lamp, and the electrons in a magnified piece of the lead at their real mean drift —
never charges racing round the loop at a display speed.

The screens: Watch (``warmup``: the switch closes, the inrush and the warm-up; ``drift``: one minute of the electrons'
drift), Explore «The circuit» (supply voltage × element), and Lab work, a narrow bench in three parts (the lamp's
current against its voltage with the meters placed right and wrong; cold and hot resistance with an ohmmeter; above the
rating), nothing hidden and nothing judged, with a task sheet the teacher may change. No law parameter (school).
"""

from __future__ import annotations

import hashlib
import json
import math

import numpy as np
from lfviz.errors import Refusal
from lfviz.params import Param, Schema
from lfviz.sim import Simulation as BaseSimulation

from lfphys.i18n import T
from lfphys.theories.models import instruments_electric as M

from .engine import bench as B

N_E = 40               # electrons drawn in the window (each one a tagged electron at the mean displacement)
STEADY_TIMES = 10.0    # the steady-state check holds once the run has lasted this many small-signal thermal times
LAB_END = 6.0          # s after the switch closes: Lab work's parts 1 and 2 stop here (the lamp settled at 0.25 V)
CHECK_AT = (0.2, LAB_END, 60.0)   # s after the switch closes: the checks are computed (again) when the run reaches these

ELEMENT_LABELS = {"lamp": T("the lamp 3.5 V, 0.26 A"), "resistor": T("a 15 Ω resistor"),
                  "two_series": T("two lamps in series"), "two_parallel": T("two lamps in parallel")}
AMMETER_LABELS = {"series": T("in series"), "across": T("across the element"), "none": T("not connected")}
INPUT_LABELS = {"mA": T("mA input (0.44 A fuse)"), "A": T("A input (11 A fuse)")}
VOLTMETER_LABELS = {"lamp": T("across the element"), "lamp_ammeter": T("across the element and the ammeter"),
                    "series": T("in series"), "none": T("not connected")}

SCHEMA = Schema([
    Param("U", T("Supply voltage"), "float", 3.5, unit=T("V"), min=0.0, max=15.0,
          help=T("The voltage set on the laboratory supply Agilent E3610A: its 8 V range (current limit 3 A) up to 8 V, "
                 "its 15 V range (limit 2 A) above.")),
    Param("element", T("Element"), "select", "lamp", options=list(ELEMENT_LABELS.items())),
    Param("ammeter", T("Ammeter"), "select", "none", options=list(AMMETER_LABELS.items()),
          help=T("A Fluke 87V on a current input: in series with the element (the right place) or across it.")),
    Param("input", T("Ammeter's input"), "select", "A", options=list(INPUT_LABELS.items()),
          help=T("The mA input: a 1.8 Ω burden behind a 0.44 A fuse, ranges 60 and 400 mA. The A input: 0.03 Ω behind "
                 "an 11 A fuse, ranges 6 and 10 A.")),
    Param("voltmeter", T("Voltmeter"), "select", "none", options=list(VOLTMETER_LABELS.items()),
          help=T("A Fluke 87V on its voltage input (10 MΩ): across the element (the right place), across the element "
                 "and the ammeter together, or in series.")),
    Param("ohmmeter", T("Ohmmeter on the cold element first"), "bool", False,
          help=T("Part 2: a third Fluke 87V on its 600 Ω range (1 mA test current) on the element for 0.1 s with the "
                 "supply's switch open; its reading is held (HOLD) when it is lifted off and the switch closes.")),
    Param("window_um", T("Length of the window into the lead"), "float", 50.0, unit=T("µm"), min=10.0, max=5000.0,
          help=T("How long a piece of the lead the «inside the wire» window shows (a display setting).")),
    Param("plot_s", T("Time span of the plot"), "float", 0.25, unit=T("s"), min=0.05, max=120.0,
          help=T("The time axis of the I(t) and T(t) plot (a display setting).")),
], presets={
    "circuit": {"label": T("The supply, the switch and an element, without meters"),
                "params": {"U": 3.5, "element": "lamp", "ammeter": "none", "voltmeter": "none", "plot_s": 0.25}},
    "warmup": {"label": T("The lamp switched on, with an ammeter and a voltmeter"),
               "params": {"U": 3.5, "element": "lamp", "ammeter": "series", "input": "A", "voltmeter": "lamp",
                          "plot_s": 0.2}},
    "drift": {"label": T("One minute of the lamp lit: the electrons in the lead"),
              "params": {"U": 3.5, "element": "lamp", "ammeter": "series", "input": "A", "voltmeter": "lamp",
                         "window_um": 3000.0, "plot_s": 60.0}},
    "bench": {"label": T("The lamp with an ammeter and a voltmeter"),
              "params": {"U": 3.5, "element": "lamp", "ammeter": "series", "input": "mA", "voltmeter": "lamp",
                         "plot_s": LAB_END}},
    "cold_hot": {"label": T("The ohmmeter on the cold element, then the supply"),
                 "params": {"U": 3.5, "element": "lamp", "ammeter": "series", "input": "mA", "voltmeter": "lamp",
                            "ohmmeter": True, "plot_s": B.T_OHM + LAB_END}},
    "above": {"label": T("The lamp above its rating"),
              "params": {"U": 6.0, "element": "lamp", "ammeter": "series", "input": "A", "voltmeter": "lamp",
                         "plot_s": 0.2}},
})

MEASURABLES = [
    {"id": "t_s", "label": T("Time since the switch closed"), "unit": "s"},
    {"id": "I", "label": T("Current from the supply"), "unit": "A"},
    {"id": "U_el", "label": T("Voltage on the element"), "unit": "V"},
    {"id": "I_el", "label": T("Current through the element"), "unit": "A"},
    {"id": "P_el", "label": T("Power of the element"), "unit": "W"},
    {"id": "T_L1", "label": T("Filament temperature (lamp 1)"), "unit": "K"},
    {"id": "light", "label": T("Light, × the rated (lamp 1)"), "unit": ""},
    {"id": "I_peak", "label": T("Largest current since the switch closed"), "unit": "A"},
    {"id": "t_peak", "label": T("Its moment after the closing"), "unit": "s"},
    {"id": "v_d", "label": T("Electrons' drift in the lead"), "unit": T("µm/s")},
    {"id": "U_V", "label": T("Voltmeter"), "unit": "V", "sigma": "U_V_err"},
    {"id": "U_V_err", "label": T("Voltmeter's accuracy"), "unit": "V"},
    {"id": "I_A", "label": T("Ammeter"), "unit": "A", "sigma": "I_A_err"},
    {"id": "I_A_err", "label": T("Ammeter's accuracy"), "unit": "A"},
    {"id": "I_pk", "label": T("Ammeter, Peak MAX"), "unit": "A", "sigma": "I_pk_err"},
    {"id": "I_pk_err", "label": T("Peak MAX's accuracy"), "unit": "A"},
    {"id": "R_ohm", "label": T("Ohmmeter"), "unit": "Ω", "sigma": "R_ohm_err"},
    {"id": "R_ohm_err", "label": T("Ohmmeter's accuracy"), "unit": "Ω"},
]


def rng_for(seed: int, params: dict) -> np.random.Generator:
    """A generator seeded by the seed and the set-up together (RULES.md §10: the parameters as sorted JSON, hashed to 64
    bits): the electrons' places in the window differ between the set-ups of an atlas."""
    key = int.from_bytes(hashlib.sha256(json.dumps(params, sort_keys=True, default=str).encode()).digest()[:8], "big")
    return np.random.default_rng([int(seed), key])


def _r(x, digits: int = 7):
    """A number for a frame's JSON, to ``digits`` significant digits (None stays None)."""
    if x is None:
        return None
    x = float(x)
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


class Simulation(BaseSimulation):
    default_speed = 0.1
    speed_range = (1e-4, 100.0)

    @classmethod
    def check_params(cls, params):
        U = float(params["U"])
        if U > 15.0 * 1.05:
            raise Refusal(T("The supply E3610A gives at most {v:.2f} V", v=15.0 * 1.05), T("lower the supply voltage"))

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        self.s = B.Setup.of(params)
        self.b = B.Bench(self.s)
        self.t_on = self.s.t_on
        self.window = float(params.get("window_um", 50.0))
        self.plot_s = float(params.get("plot_s", 0.25))
        rng = rng_for(seed, {k: params[k] for k in sorted(params) if k not in ("window_um", "plot_s")})
        self.x0 = rng.uniform(0.0, 1.0, N_E)
        self.y0 = rng.uniform(0.06, 0.94, N_E)
        self.k_sent = -1          # the last sample sent to the plot
        self.n_events = 0         # the engine's events revealed so far
        self.closed = False
        self.checks_done = set()
        self.vis_rated = None
        if self.s.lamps:
            f = self.b.filaments["L1"]
            self.vis_rated = f.light(f.steady_temperature(3.5))["visible_W"]
        self._refuse_overload()

    def _refuse_overload(self):
        """Lab work's parts read the meters at their stop (RULES.md §10: every instrument reads on every point): an
        ammeter whose display reads OL to the end of the bench's time (on its mA input across the element, where its
        fuse does not clear) has nothing to read, so that set-up is refused with what it shows and why (computed)."""
        if "AM" not in self.b.has or self.s.input != "mA":
            return
        k = self.b.index_at(self.t_on + LAB_END)
        r = self.b.reading("AM", k)
        if r.shown is not None:
            return
        i = abs(float(self.b.i["AM"][k]))
        fuse = M.INSTRUMENTS[B.METER]["data"]["fuse"]["mA"]
        tc = M.clearing_time(fuse, i)
        # [error in earlier] (review EX3-circuits S2) «never: … which it carries indefinitely» stated the model's
        # assumption below the curve as the fuse's behaviour; the sheet only stops there
        i_end, t_end = M.curve_end(fuse)
        when = (T("at a time the sheet does not give: its curve ends at {i:.4g} A ({te:.3g} s), so none within the "
                  "{t:g} s", i=i_end, te=t_end, t=LAB_END) if not math.isfinite(tc)
                else T("after {s:.3g} s at this current", s=tc))
        raise Refusal(T("The ammeter on its mA input reads OL from the start to the end ({t:g} s): {i:.3g} A flows through "
                        "it, beyond the 600.0 mA its display holds, and its 0.44 A fuse clears {when}; the lamp has "
                        "{u:.3g} V", t=LAB_END, i=i, when=when, u=self.b.volt("a", k) - self.b.volt("b", k)),
                      T("move the ammeter in series with the element, or use its A input"))

    def engine_modules(self):
        return ["theories.approx.circuits", "theories.models.circuit_devices", "theories.models.instruments_electric",
                "theories.models.free_electrons", "core.data:copper_iacs", "tools.colour"]

    # --- the header ------------------------------------------------------------------------------------------------------
    def header(self):
        s, b = self.s, self.b
        d = b.describe()
        lamp = d["lamp"]
        appr = [
            T("lumped elements (Kirchhoff's laws): the bench is about 1 m across, so the field crosses it in a few "
              "nanoseconds, far below the 20 µs between the first samples"),
            T("the lamp MN 3.5-0.26: a straight tungsten filament in vacuum sized from its rating at an assumed operating "
              "temperature of 2500 K (no miniature lamp with published filament data was found); no heat to its "
              "leads; the emittance below 2300 K extrapolated; burn-out at tungsten's melting point (a real lamp "
              "fails sooner, at a hot spot)"),
            T("below about 2 V the lamp's steady current depends on the extrapolated emittance and on the leads' heat "
              "left out: radiation is then the filament's only loss, and the extrapolation is about three times "
              "electropolished tungsten's measured emittance at 1000 K; with it halved or quartered the lamp's "
              "R = U/I at 0.25 V would be 4.77 or 5.59 Ω instead of 4.07 Ω, at 1 V 8.98 or 10.49 Ω instead of "
              "7.67 Ω"),
            T("the switch and the ohmmeter's leads: ideal contacts, no bounce (no data for a school switch were found); "
              "the switch's lead is one element with it"),
            T("the voltmeter's input capacitance (< 100 pF) left out: with the bench's resistances its time constant "
              "is below 2 ns"),
            T("a meter's display: one pole reaching 80 % of a step in 100 ms (the manual's response); its four "
              "updates a second are not modelled"),
            T("the supply E3610A: the output resistance bounded by its load regulation, the current limit as an "
              "instant crossover from constant voltage to constant current (its 50 µs recovery not modelled)"),
            T("the 15 Ω resistor exact and independent of its temperature (no resistor data sheet was read)"),
            T("the leads at 20 °C (their own heating, a few mK at 0.3 A, left out)"),
        ]
        h = {
            "title": T("A lamp in a circuit: {el}", el=ELEMENT_LABELS[s.element]),
            "text": T("A laboratory supply drives an element through a switch and copper leads; Fluke 87V meters are "
                      "placed in or across the circuit. The switch closes at t = 0 (in part 2, after the ohmmeter has "
                      "read the cold element). Kirchhoff's laws are solved in this run by the engine with the lamp's "
                      "tungsten filament heating by its measured data, the meters' and the supply's own resistances, "
                      "limits and fuses: every branch's current and every node's voltage, the filament's temperature "
                      "and light, and what the meters show are the run's."),
            "circuit": {"netlist": b.netlist,
                        "slots": {"element": s.element, "ammeter": s.ammeter, "input": s.input,
                                  "voltmeter": s.voltmeter, "ohmmeter": "on" if s.ohmmeter else "off"},
                        "probes": {}},
            "plot": {"t_span": self.plot_s, "I_max": b.i_limit * 1.05, "T_max": 3700.0, "t_on": self.t_on,
                     "lamp": bool(s.lamps)},
            "bench": {"U": s.U, "range": d["range"], "i_limit": d["i_limit"], "r_out": d["r_out"], "r_lead": d["r_lead"],
                      "lead_m": B.LEAD_LENGTH, "lead_mm2": B.LEAD_AREA * 1e6, "lamp": lamp,
                      "burden": M.INSTRUMENTS[B.METER]["data"]["burden"][s.input] if s.ammeter != "none" else None,
                      "R_V": M.INSTRUMENTS[B.METER]["data"]["R_in"] if s.voltmeter != "none" else None,
                      "n_cu": B.N_CU},
            # the window's electrons: their places at t = −1 ms (seeded by the set-up), each frame shifting them all by
            # the mean displacement the run computed (frame.wire.shift_um), within the window's length
            "wire": {"span_um": self.window, "area_mm2": B.LEAD_AREA * 1e6, "n": N_E,
                     "x0_um": [round(float(x) * self.window, 3) for x in self.x0],
                     "y": [round(float(y), 3) for y in self.y0]},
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
        if k > self.k_sent:
            sl = slice(self.k_sent + 1, k + 1)
            cols = [b.t[sl], -b.i["PS"][sl], b.v["a"][sl] - (b.v["b"][sl] if "b" in b.v else 0.0)]
            cols.append(b.T["L1"][sl] if "L1" in b.T else np.full(k - self.k_sent, np.nan))
            # the ammeter's display at each sample (NaN where it reads OL or there is no ammeter)
            disp = np.full(k - self.k_sent, np.nan)
            if "AM" in b.has:
                for j, kk in enumerate(range(self.k_sent + 1, k + 1)):
                    sh = b.reading("AM", kk).shown
                    disp[j] = np.nan if sh is None else sh
            cols.append(disp)
            rows = np.column_stack(cols).astype(np.float32)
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
            name = {"L1": T("lamp 1"), "L2": T("lamp 2")}.get(e["element"], e["element"])
            if e["kind"] == "burnt":
                self.emit({"type": "event", "kind": "burnt", "name": e["element"], "t": float(e["t"]),
                           "text": T("{name} burns out: its filament reaches tungsten's melting point, 3695 K", name=name),
                           "data": {"t_s": float(e["t"]) - self.t_on}, "notify": True})
            elif e["kind"] == "blown":
                self.emit({"type": "event", "kind": "fuse", "name": e["element"], "t": float(e["t"]),
                           "text": T("the ammeter's fuse clears: its current input is open"),
                           "data": {"t_s": float(e["t"]) - self.t_on}, "notify": True})
        for ta in CHECK_AT:
            if ta not in self.checks_done and t >= self.t_on + ta - 1e-9:
                self.checks_done.add(ta)
                self._checks(k)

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

    def _checks(self, k):
        b, s = self.b, self.s
        # Tellegen's theorem (the solver's own measure); its floor where the bench carries only a voltmeter's 0.35 µA
        # through milliohm leads at volts: a double's rounding of a node voltage, ε·U/(R_lead·I_max), relative
        i_max = float(np.max(np.abs(b.i["PS"][: k + 1]))) or 1e-300
        floor = 2.3e-16 * max(s.U, 1e-3) / (b.r_lead * i_max)
        tol = max(1e-9, 4.0 * floor)
        # [error in earlier] (review EX3-circuits E2) both were shown as balances of the physics; they hold for any
        # element law (the physics is checked by the inrush, the steady state and Ohm's law below)
        self._check("tellegen", T("the solver's consistency: Kirchhoff's laws (Tellegen)"), b.tr.tellegen, None, "", tol,
                    T("the largest |Σp| over the run's largest |p|: Σp is Kirchhoff's current law weighted by the node "
                      "voltages, so it checks the solver's equations, whatever the parts' laws; tolerance 10⁻⁹ or four "
                      "times the rounding of a node voltage at this current, {f:.1e}", f=floor),
                    ok=b.tr.tellegen <= tol)
        en = b.tr.energy()
        self._check("energy", T("the solver's consistency: energy quadrature"), en["relative"], None, "",
                    max(1e-7, 4.0 * floor),
                    T("the energy the supply gave, integrated step by step, against the heat the parts' own laws give "
                      "and the change of their stored energy: |residual| over the largest of them; it checks the "
                      "integration, whatever the parts' laws"), ok=en["relative"] <= max(1e-7, 4.0 * floor))
        # the inrush: the network solved as resistors on its own, each filament at the temperature the run computed for
        # that moment (at 3 A a cold filament warms by about 0.4 K in 1 µs, 0.14 % of its resistance)
        k0 = int(np.searchsorted(b.t, self.t_on + 1e-6 - 1e-12))
        if k0 < b.t.size and abs(b.t[k0] - self.t_on - 1e-6) < 1e-9:
            T1 = {n: float(b.T[n][k0]) for n in s.lamps}
            ref = B.thevenin_inrush(b, T1)
            val = b.supply_current(k0)
            if ref > 1e-12:
                self._check("inrush", T("current 1 µs after the switch closes"), val, ref, "A", 1e-5,
                            T("against the bench's resistances solved on their own (each lamp at its resistance at that "
                              "moment: at 3 A a cold filament warms by about 0.4 K in 1 µs), the supply's current limit "
                              "applied; tolerance 10⁻⁵, the solver's 10⁻⁶ per step"), t=float(b.t[k0]))
        # each lamp in its steady state, once the run has lasted STEADY_TIMES of its thermal time at its voltage since
        # the last change of the circuit (the switch closing, a fuse clearing: at 3.25 V the mA input's fuse across the
        # lamp clears at 0.17 s, and the lamp starts warming again from there)
        tk = float(b.t[k])
        last = max([self.t_on] + [float(e["t"]) for e in b.events if float(e["t"]) <= tk + 1e-12])
        age = tk - last
        for n in s.lamps:
            f = b.filaments[n]
            if f.burnt:
                continue
            a, c = b.netlist[n]
            u = abs(b.volt(a, k) - b.volt(c, k))
            Tn = float(b.T[n][k])
            # the resistance in series with the lamp, from the run: (the supply's EMF − the lamp's voltage)/its
            # current (exact for one loop; with a second lamp beside it, larger than the true one, so the thermal time
            # is the longer). [error in earlier] (review EX3-circuits S6) it was taken as 0: 0.491 s instead of
            # 0.586 s at 0.25 V through the mA input's 1.8 Ω
            i_n = abs(float(b.i[n][k]))
            r_s = max((s.U - u) / i_n, 0.0) if i_n > 0 else 0.0
            tau = B.thermal_time(f, Tn, u + r_s * i_n, r_s)
            ref = f.steady_temperature(u)
            name = {"L1": T("lamp 1"), "L2": T("lamp 2")}[n]
            if age >= STEADY_TIMES * tau:
                self._check(f"steady_{n}", T("{name}: filament's temperature", name=name), Tn, ref, "K", 1e-4,
                            T("against the steady state at the lamp's voltage (electric power = radiated power), "
                              "{n:.0f} of its thermal times ({tau:.3g} s) after the circuit last changed", n=age / tau,
                              tau=tau))
            else:
                self._check(f"steady_{n}", T("{name}: filament's temperature", name=name), Tn, ref, "K", 1e-4,
                            T("still warming: {n:.1f} of its thermal times ({tau:.3g} s) since the circuit last changed; "
                              "the steady state at this voltage is the reference", n=age / tau, tau=tau), info=True)
        if s.element == "resistor":
            u = b.volt("a", k) - b.volt("b", k)
            self._check("ohm", T("the resistor's current"), b.element_current(k), u / B.R_RESISTOR, "A", 1e-9,
                        T("Ohm's law at the resistor's own voltage, U / 15 Ω"))
        if s.lamps:
            # [error in earlier] (review EX3-circuits S1) shown as a check against R_hot/ratio, which is R_cold by the
            # ratio's definition: an identity; now a value with how it is derived (no reference)
            lamp = b.describe()["lamp"]
            self._check("r_cold", T("cold filament's resistance (a value, not a check)"), lamp["R_cold"], None, "Ω",
                        None, T("the filament's size from the rating (3.5 V, 0.26 A at an assumed 2500 K) and tungsten's "
                                "resistivity at 293.15 K: d = {d:.2f} µm, l = {l:.2f} mm, {m:.0f} µg; hot "
                                "{rh:.3f} Ω, {x:.2f} times the cold", d=lamp["d"] * 1e6, l=lamp["l"] * 1e3,
                                m=lamp["mass"] * 1e9, rh=lamp["R_hot"], x=lamp["ratio"]), info=True)

    # --- frames ------------------------------------------------------------------------------------------------------------
    def _lamp_look(self, n, Tf, burnt):
        from lfphys.tools import colour
        f = self.b.filaments[n]
        if burnt or Tf < 700.0:
            return {"T_K": _r(Tf, 6), "rgb": [0.0, 0.0, 0.0], "level": 0.0}
        xyz = np.asarray(colour.blackbody_xyz(Tf))[0]
        lin = np.maximum(colour.XYZ_TO_SRGB @ (xyz / max(xyz[1], 1e-300)), 0.0)
        rgb = colour.srgb_encode(lin / max(float(lin.max()), 1e-300))
        level = min(1.0, f.light(Tf)["visible_W"] / self.vis_rated)
        return {"T_K": _r(Tf, 6), "rgb": [round(float(c), 4) for c in rgb], "level": round(float(level), 4)}

    def frame(self):
        b, s = self.b, self.s
        k = b.index_at(self.t)
        tk = float(b.t[k])
        # the frame at the closing's own moment shows the state just before it (the solver reports the left side of the
        # switch's breakpoint): the switch drawn open, the clock not yet running
        on = tk > self.t_on + 1e-12 and self.t > self.t_on + 1e-12
        i = {n: _r(v[k], 10) for n, v in b.i.items()}
        v = {n: _r(x[k], 10) for n, x in b.v.items()}
        blown = {}
        for e in b.events[: self.n_events]:
            blown[e["element"]] = True
        meta = {"circuit": {"i": i, "v": v, "t": tk},
                "switches": {"S": on, **({"SO": not on} if s.ohmmeter else {})}, "blown": blown}
        lamps = {n: self._lamp_look(n, float(b.T[n][k]), n in blown) for n in s.lamps}
        if lamps:
            meta["lamps"] = lamps
        readings, meas = {}, {}
        rv = b.reading("VM", k) if "VM" in b.has else None
        ra = b.reading("AM", k) if "AM" in b.has else None
        rp = b.peak_reading(k) if ("AM" in b.has and on) else None
        ro = b.ohm_reading(k)
        if rv is not None:
            readings["VM"] = _text(rv)
        if ra is not None:
            readings["AM"] = _text(ra, mA=s.input == "mA")
        if ro is not None:
            readings["OM"] = (_text(ro) + (" H" if on else "")) if ro.shown is not None else "OL"
        meta["readings"] = readings
        meta["wire"] = {"shift_um": _r(b.drift_shift_um(k), 7), "v_d_um_s": _r(b.drift_velocity_um_s(k), 5),
                        "t_s": _r(max(0.0, tk - self.t_on), 9)}
        ipk, tpk = b.inrush_peak(k)
        u_el = b.volt("a", k) - b.volt("b", k)
        i_el = b.element_current(k)
        T1 = float(b.T["L1"][k]) if "L1" in b.T else None
        light = None
        if T1 is not None:
            lk = lamps["L1"]
            light = 0.0 if lk["level"] == 0.0 else self.b.filaments["L1"].light(T1)["visible_W"] / self.vis_rated
        meas.update({
            "t_s": _r(self.t - self.t_on, 9) if on else None,
            "I": _r(b.supply_current(k)), "U_el": _r(u_el), "I_el": _r(i_el), "P_el": _r(u_el * i_el),
            "T_L1": _r(T1, 6), "light": _r(light, 4),
            "I_peak": _r(ipk) if on else None, "t_peak": _r(tpk, 6) if on else None,
            "v_d": _r(b.drift_velocity_um_s(k), 5),
            "U_V": rv.shown if rv is not None else None, "U_V_err": _r(rv.err_high, 3) if rv is not None and rv.shown is not None else None,
            "I_A": ra.shown if ra is not None else None, "I_A_err": _r(ra.err_high, 3) if ra is not None and ra.shown is not None else None,
            "I_pk": rp.shown if rp is not None else None, "I_pk_err": _r(rp.err_high, 3) if rp is not None and rp.shown is not None else None,
            "R_ohm": ro.shown if ro is not None else None, "R_ohm_err": _r(ro.err_high, 3) if ro is not None and ro.shown is not None else None,
        })
        meta["meas"] = {k2: v2 for k2, v2 in meas.items() if v2 is not None}
        return meta, {}

    # --- Lab work's computed values ---------------------------------------------------------------------------------------
    @classmethod
    def lab_reference(cls, step_id, fixed, values, reference=None):
        """The world's computed values for a lab step's laws (listed in the drawer under «Computed for this bench», never
        beside the student's fit): part 1 ``g_resistor`` (closed form: the ammeter in series carries the resistor's
        and the voltmeter's currents, so I = U·(1/15 Ω + 1/10 MΩ)) and ``g_lamp`` (the engine: the line through the
        origin over the lamp's computed readings at the step's voltages with the meters placed right)."""
        if step_id == "iu" and reference == "g_resistor":
            r_v = M.INSTRUMENTS[B.METER]["data"]["R_in"]
            g = 1.0 / B.R_RESISTOR + 1.0 / r_v
            return {"value": g, "unit": T("A/V"), "label": T("slope of I against U, the resistor"),
                    "how": T("the formula: with the voltmeter across the resistor and the ammeter in series, the "
                             "ammeter carries the resistor's current and the voltmeter's, I = U·(1/15 Ω + 1/10 MΩ) = "
                             "{g:.7f} A/V; the meters' reading errors scatter the points about it", g=g),
                    "kind": "closed form"}
        if step_id == "iu" and reference == "g_lamp":
            us = sorted(float(u) for u in (values.get("U") or [3.5]))
            xs, ys, ex, ey = [], [], [], []
            for u in us:
                sim = B.Bench(B.Setup(U=u, element="lamp", ammeter="series", input="mA", voltmeter="lamp"))
                k = sim.index_at(LAB_END)
                rv, ra = sim.reading("VM", k), sim.reading("AM", k)
                if rv.shown is None or ra.shown is None:
                    continue
                xs.append(rv.shown); ys.append(ra.shown); ex.append(rv.err_high); ey.append(ra.err_high)
            from lfphys.tools.stats import linear_fit
            fit = linear_fit(np.array(xs), np.array(ys), np.array(ex), np.array(ey), "line0")
            g, sg = float(fit["params"][-1]), float(fit["sigma"][-1])
            return {"value": g, "unit": T("A/V"), "label": T("slope of a line through the origin, the lamp"),
                    "how": T("computed by the engine: the line through the origin over the lamp's readings at {t:g} s "
                             "at the step's voltages (the voltmeter across the lamp, the ammeter's mA input in series) "
                             "has the slope {g:.4f} ± {s:.4f} A/V (the manual's accuracies); the readings bend away from "
                             "it: the filament's resistance grows from {r0:.2f} Ω to {r1:.2f} Ω", t=LAB_END, g=g,
                             s=sg, r0=xs[0] / ys[0], r1=xs[-1] / ys[-1]),
                    "kind": "engine"}
        raise ValueError(T("no law {ref} for the step {step}", ref=str(reference), step=step_id))


# --- the screens (design §3.2) ----------------------------------------------------------------------------------------
_U_EXPLORE = [0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 6.0]
_U_LAB = [round(0.25 * k, 2) for k in range(1, 25)]
_ELEMENT = {"id": "elem", "label": T("Element"), "values": list(ELEMENT_LABELS),
            "labels": [ELEMENT_LABELS[e] for e in ELEMENT_LABELS], "sets": {"element": list(ELEMENT_LABELS)},
            "default": "lamp"}
_AMM = ["series_mA", "series_A", "across_mA", "across_A"]
_AMMETER = {"id": "amm", "label": T("Ammeter"), "values": _AMM,
            "labels": [T("in series, mA input"), T("in series, A input"), T("across the element, mA input"),
                       T("across the element, A input")],
            "sets": {"ammeter": [a.split("_")[0] for a in _AMM], "input": [a.split("_")[1] for a in _AMM]},
            "default": "series_mA"}
_VM = ["lamp", "lamp_ammeter", "series"]
_VOLTMETER = {"id": "vm", "label": T("Voltmeter"), "values": _VM, "labels": [VOLTMETER_LABELS[v] for v in _VM],
              "sets": {"voltmeter": _VM}, "default": "lamp"}
_ELEMENT_LAB = {"id": "elem", "label": T("Element"), "values": ["lamp", "resistor"],
                "labels": [ELEMENT_LABELS["lamp"], ELEMENT_LABELS["resistor"]], "sets": {"element": ["lamp", "resistor"]},
                "default": "lamp"}

INSTRUMENTS = {
    "voltmeter": {"kind": "readout", "label": T("Voltmeter (Fluke 87V, V input; error: the manual's accuracy)"), "unit": "V", "division": 0.0001,
                  "reads": "U_V", "sigma": "U_V_err"},
    "ammeter": {"kind": "readout", "label": T("Ammeter (Fluke 87V, current input; error: the manual's accuracy)"), "unit": "A", "division": 0.00001,
                "reads": "I_A", "sigma": "I_A_err"},
    "peak": {"kind": "readout", "label": T("Ammeter's Peak MIN MAX: the largest reading since the switch closed; error: the manual's ±100 counts"),
             "unit": "A", "division": 0.001, "reads": "I_pk", "sigma": "I_pk_err"},
    "ohmmeter": {"kind": "readout", "label": T("Ohmmeter (Fluke 87V, 600 Ω range, its reading held; error: the manual's accuracy)"), "unit": "Ω",
                 "division": 0.1, "reads": "R_ohm", "sigma": "R_ohm_err"},
    "clock": {"kind": "readout", "label": T("Clock: the time since the switch closed"), "unit": "s", "division": 0.001,
              "error": 0.0, "error_note": T("the world's clock: the moment shown"), "reads": "t_s"},
}

# The texts of STEPS and WORKSHEET (titles, goals, hints, the FRP names, the task sheet's goal, bench, procedure, record
# and variants) and their translations in locales/ are Site Materials: CC BY-NC-SA 4.0 (LICENSE.md §1 item 8, §9). The
# code and the other data around them stay under LicenseRef-lfphys-Research-1.0.
STEPS = [
    {"id": "iu", "title": T("Current against voltage"),
     "goal": T("Find how the lamp's current depends on its voltage. Set the supply, place the meters, close the switch "
               "and read both meters once the readings have settled; then do the same with the 15 Ω resistor."),
     "hint": T("the ammeter goes in series with the element and the voltmeter across it; try the other places too and "
               "see what the meters and the lamp do; R = U/I and P = U·I are columns of the table"),
     "preset": "bench", "fixed": {},
     "controls": [{"param": "U", "values": _U_LAB, "default": 3.5, "label": T("Supply"), "unit": T("V")},
                  dict(_ELEMENT_LAB), dict(_AMMETER), dict(_VOLTMETER)],
     "instruments": ["voltmeter", "ammeter", "clock"],
     "columns": [{"id": "U", "label": T("U, V"), "from": "voltmeter"},
                 {"id": "I", "label": T("I, A"), "from": "ammeter"},
                 {"id": "t", "label": T("t, s"), "from": "clock"},
                 {"id": "R", "label": T("R = U / I, Ω"), "expr": "U / I"},
                 {"id": "P", "label": T("P = U·I, W"), "expr": "U * I"}],
     "plot": {"x": "U", "y": "I", "fit": "line0", "fits": ["line0", "line", "quadratic"]},
     "laws": [{"x": "U", "y": "I", "model": "line0", "quantity": "slope", "label": T("slope of I against U, the resistor"),
               "unit": T("A/V"), "reference": "g_resistor"},
              {"x": "U", "y": "I", "model": "line0", "quantity": "slope",
               "label": T("slope of a line through the origin, the lamp"), "unit": T("A/V"), "reference": "g_lamp"}],
     "frame_dt": 0.2, "stop": {"world_s": LAB_END}, "drop": {"types": ["samples"]},
     "readouts": ["t_s", "U_V", "I_A", "T_L1"], "overlays": ["electrons"]},
    {"id": "cold_hot", "title": T("Cold and hot"),
     "goal": T("Measure the element's resistance with the ohmmeter while it is cold, then switch the supply on and "
               "measure its voltage and current; compare the two resistances, and the current the ohmmeter's resistance "
               "predicts with the current that flows."),
     "hint": T("the ohmmeter's reading is held after it is lifted off; R = U/I in operation and I = U / R_ohmmeter are "
               "columns of the table"),
     "preset": "cold_hot", "fixed": {},
     "controls": [dict(_ELEMENT_LAB), {"param": "U", "values": [1.0, 2.0, 3.5], "default": 3.5, "label": T("Supply"),
                                       "unit": T("V")}],
     "instruments": ["ohmmeter", "voltmeter", "ammeter", "clock"],
     "columns": [{"id": "R0", "label": T("R ohmmeter, Ω"), "from": "ohmmeter"},
                 {"id": "U", "label": T("U, V"), "from": "voltmeter"},
                 {"id": "I", "label": T("I, A"), "from": "ammeter"},
                 {"id": "t", "label": T("t, s"), "from": "clock"},
                 {"id": "R", "label": T("R = U / I, Ω"), "expr": "U / I"},
                 {"id": "I0", "label": T("I = U / R ohmmeter, A"), "expr": "U / R0"}],
     "plot": {"x": "U", "y": "R", "fit": "line", "fits": ["line0", "line", "quadratic"]},
     "frame_dt": 0.1, "stop": {"world_s": B.T_OHM + LAB_END}, "drop": {"types": ["samples"]},
     "readouts": ["t_s", "R_ohm", "U_V", "I_A", "T_L1"], "overlays": ["electrons"]},
    {"id": "above", "title": T("Above the rating"),
     "goal": T("Switch the lamp on at its rated 3.5 V and above it; read the ammeter, its Peak MAX and the voltmeter, "
               "and watch what happens at 12 V."),
     "hint": T("the ammeter's display follows its current in about a tenth of a second; Peak MIN MAX records the "
               "largest current that lasted 250 µs; read the ammeter at 10 ms and at 0.2 s"),
     "preset": "above", "fixed": {},
     "controls": [{"param": "U", "values": [3.5, 4.5, 6.0, 9.0, 12.0], "default": 6.0, "label": T("Supply"),
                   "unit": T("V")}],
     "instruments": ["voltmeter", "ammeter", "peak", "clock"],
     "columns": [{"id": "U", "label": T("U, V"), "from": "voltmeter"},
                 {"id": "I", "label": T("I, A"), "from": "ammeter"},
                 {"id": "Ipk", "label": T("I Peak MAX, A"), "from": "peak"},
                 {"id": "t", "label": T("t, s"), "from": "clock"},
                 {"id": "P", "label": T("P = U·I, W"), "expr": "U * I"}],
     "plot": {"x": "U", "y": "P", "fit": "quadratic", "fits": ["line0", "line", "quadratic"]},
     "frame_dt": 0.001, "stop": {"world_s": 0.2}, "quantize": {"samples.s": "u16:col"},
     "readouts": ["t_s", "U_V", "I_A", "I_pk", "T_L1"], "overlays": ["plot"]},
]

WORKSHEET = {
    "frp": [
        {"system": "FRP-OOO-2025-base", "programme": T("Russian federal programme, basic level, grades 7–9 (2025)"),
         "grade": 8, "kind": "lab", "part": "iu",
         "name": T("“A study of how the current through a lamp depends on the voltage across it”")},
        {"system": "FRP-SOO-2025-base", "programme": T("Russian federal programme, basic level, grades 10–11 (2025)"),
         "grade": 10, "kind": "topic", "name": T("“Joule–Lenz law. Power of an electric current”")},
    ],
    "goal": T("Study how the current through a lamp depends on the voltage across it, why it is not proportional, and "
              "how the meters' places change what they read."),
    "bench": [
        T("A laboratory supply Agilent E3610A (0–8 V with a 3 A current limit, up to 15 V with 2 A), a switch, the lamp "
          "MN 3.5-0.26 (3.5 V, 0.26 A) or a 15 Ω resistor, copper leads of 0.5 mm², and Fluke 87V multimeters: a "
          "voltmeter (10 MΩ), an ammeter (its mA input with a 0.44 A fuse, or its A input with an 11 A fuse) and, in "
          "part 2, an ohmmeter."),
        T("The switch closes at t = 0 and the clock counts from then. The ammeter and the voltmeter can be placed in "
          "series with the element or across it; the computed circuit is the one drawn."),
    ],
    "procedure": [
        T("Part 1: with the ammeter in series and the voltmeter across the lamp, set each voltage, close the switch and "
          "read both meters at the end (6 s). Plot I against U and try a line through the origin and a parabola. Do "
          "the same with the 15 Ω resistor. Then move the voltmeter across the lamp and the ammeter, or put a meter "
          "in series or across, and note what changes."),
        T("Part 2: read the ohmmeter on the cold lamp (and on the resistor), then switch the supply on and read U and "
          "I. Compare the resistance in operation with the cold one, and the current I = U / R_cold with the current "
          "measured."),
        T("Part 3: switch the lamp on at 3.5–12 V; read the ammeter at 10 ms and at 0.2 s and its Peak MAX; see what "
          "happens at 12 V."),
    ],
    "record": [
        T("the table of each part with every reading and its error"),
        T("the plot of I against U for the lamp and for the resistor, with the fits you chose"),
        T("the cold and the hot resistance of the lamp, and their ratio"),
        T("your conclusion for each part: what the measurements show, and what the meters' places changed"),
    ],
    "record_rows": 24,
    "variants": [
        {"id": "grade8", "grade": 8, "label": T("Grade 8: the lamp's I(U)"),
         "steps": ["iu"], "values": {"iu": {"elem": "lamp", "amm": "series_mA", "vm": "lamp"}},
         "text": {"goal": T("Find how the current through the lamp depends on the voltage across it."),
                  "procedure": [T("With the ammeter in series and the voltmeter across the lamp, set the supply to "
                                  "0.5, 1, 1.5 … 4.5 V; at each, close the switch and read both meters at 6 s. Plot I "
                                  "against U. Is it a straight line through the origin?")],
                  "record": [T("the table of U and I with their errors"), T("the plot of I against U"),
                             T("your conclusion: is the lamp's current proportional to its voltage?")]}},
        {"id": "grade10", "grade": 10, "label": T("Grade 10: power and resistance"),
         "steps": ["iu", "cold_hot"], "values": {"iu": {"elem": "lamp", "amm": "series_A", "vm": "lamp"}},
         "text": {"goal": T("Find how the lamp's power and resistance depend on its voltage, and compare the cold and "
                            "the hot resistance."),
                  "procedure": [T("Part 1: measure U and I at each voltage; plot P = U·I and R = U/I against U."),
                                T("Part 2: read the cold resistance with the ohmmeter, then U and I in operation.")]}},
    ],
}

#: the Watch's captions' numbers, read off the recordings (tests/test_s26_screens.py checks them against the recordings)
WARMUP = {"r": 0.96, "x": 14, "i": 3.0, "j": 3.4, "n": 13.1, "a": 0.129, "b": 0.50, "t": 42, "i_s": 0.259, "T": 2496}
DRIFT = {"v": 38.4, "d": 2.3}

VIZ = {
    "id": "s26_lamp_circuit",
    "title": T("A lamp in a circuit"),
    "summary": T("A lamp switched on: the current on every branch, the cold filament's inrush and its warm-up, the "
                 "electrons' slow drift, and the lamp's current against its voltage read with real meters placed right "
                 "and wrong."),
    "purpose": T("The school laboratory work on a computed bench: assemble the circuit from its slots, place the meters, "
                 "measure, fill the table and plot it; the teacher judges the results."),
    "version": "1.0",
    "schema": SCHEMA,
    "simulation": Simulation,
    "audience": "school",
    "section": "electromagnetism",
    "ui": "school",
    "teaser": T("A cold lamp takes fourteen times its current for the first milliseconds."),
    "curriculum": [{"system": "FRP-OOO-2025-base", "grade": 8}, {"system": "FRP-SOO-2025-base", "grade": 10},
                   {"system": "AP2", "unit": 11}, {"system": "IB-2025", "topic": "B.5"}],
    # EX4 (I4): the planned ids S24, S25, S27, S46 replaced by their worlds
    "related": ["s24_ohms_law", "s25_connections", "s27_emf_internal_resistance", "S28", "s46_oscillating_circuit",
                "s32_ac_filter", "u45_power_electronics", "u46_electrons_in_wire", "r14_long_circuit"],
    "recordings": [
        {"id": "warmup", "preset": "warmup", "seconds": 8, "fps": 30, "speed": 0.025, "seed": 1, "poster": 6,
         "quantize": {"samples.s": "u16:col"},
         "captions": [
             {"at": 0.0, "text": T("The switch closes on 3.5 V. The filament is cold: {r:.2f} Ω, 1/{x:.0f} of its "
                                   "resistance when lit.", r=WARMUP["r"], x=WARMUP["x"]), "hold": 3.0},
             {"at": 0.3, "text": T("The current jumps to {i:.2f} A, the supply's current limit: the cold filament "
                                   "alone would take {j:.1f} A, {n:.1f} times the 0.26 A it takes when lit.",
                                   i=WARMUP["i"], j=WARMUP["j"], n=WARMUP["n"])},
             {"at": 1.6, "text": T("The filament heats in milliseconds and its resistance rises: the current falls. "
                                   "The ammeter's display follows only in about 0.1 s: at 10 ms it shows {a:.3f} A "
                                   "while {b:.2f} A flows.", a=WARMUP["a"], b=WARMUP["b"])},
             {"at": 4.0, "text": T("After {t:.0f} ms the current is within 10 % of its steady {i:.3f} A and the "
                                   "filament glows at {T:.0f} K.", t=WARMUP["t"], i=WARMUP["i_s"], T=WARMUP["T"])}]},
        {"id": "drift", "preset": "drift", "seconds": 6, "fps": 10, "speed": 10.0, "seed": 1, "poster": 5,
         "quantize": {"samples.s": "u16:col"},
         "captions": [
             {"at": 0.0, "text": T("One minute with the lamp lit. The window shows a piece of the lead, 0.5 mm² of "
                                   "copper, magnified: its free electrons drift at {v:.1f} µm/s, against the current.",
                                   v=DRIFT["v"]), "hold": 3.0},
             {"at": 2.0, "text": T("In a minute they move {d:.1f} mm, while each of them runs at 1570 km/s in random "
                                   "directions and collides every 2.4·10⁻¹⁴ s.", d=DRIFT["d"])},
             {"at": 4.0, "text": T("The lamp lit at once: the field that drives them crossed the bench in "
                                   "nanoseconds.")}]},
    ],
    "screens": [
        {"id": "watch", "kind": "watch", "recording": "warmup", "more": ["drift"]},
        {"id": "explore", "kind": "explore", "label": T("The circuit"), "preset": "circuit", "fixed": {},
         "controls": [{"param": "U", "values": _U_EXPLORE, "default": 3.5, "label": T("Supply"), "unit": T("V")},
                      dict(_ELEMENT)],
         "acts": "next", "time": "flight", "fps": 60, "speed": 0.1, "stop": {"world_s": 0.25},
         "quantize": {"samples.s": "u16:col"},
         "overlays": ["voltages", "electrons", "plot"], "traces": 0,
         "readouts": ["t_s", "I", "U_el", "P_el", "T_L1", "light", "I_peak", "t_peak"]},
        {"id": "lab", "kind": "lab", "instruments": INSTRUMENTS, "steps": STEPS, "worksheet": WORKSHEET},
    ],
}
