# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""A toy school demonstration for the tests of the circuit worlds' schematic and oscilloscope (EX3 step F-S, design
``lfphys/sources/explore_EX3_electricity_2026-11-29_design.md`` §1.4, §3.1, §6; the player's ``schematic.js`` and
``scope.js``; found only through ``LFVIZ_EXTRA``, never in the catalogue). Its atlases are built by the browser tests'
fixtures (``site/fixtures.py --world s96_circuit_toy``).

A fixed bench with slots (design §1.4): a laboratory supply (EMF ``U``, output resistance 0.5 Ω), a switch (0.01 Ω
closed) that closes at t = 0.1 s (the event ``switch``; the time since then, ``t_s``, is «—» before it), an ammeter
(shunt 0.1 Ω) in series with the element or, the wrong way, across it, the
element (slot ``element``: a 1 kΩ resistor charging a 1000 µF capacitor, or the school lamp МН 3,5-0,26 of
``lfphys.theories.models.circuit_devices``), and a voltmeter (10 MΩ) across the element. The meters' and the supply's
values are the toy's own round numbers (stated: not a real instrument's; the circuit worlds read theirs from the
manuals, design step E-M). Every combination of the controls is an atlas point (2 × 2 × 2), the wrong placement included.

The circuit is computed by ``lfphys.theories.approx.circuits`` (MNA, TR-BDF2 with error control; the lamp's filament
heats by its own thermal model); the world reports every computed sample (every 0.5 ms for the 0.1 s after the switch
closes, else every 5 ms) to the oscilloscope as ``scope`` messages (blob ``s``: t, then the probes' voltages: CH1 at the supply's
terminal, CH2 at the capacitor or the lamp), and every frame carries the circuit's state (``circuit``: each element's
current from its first terminal to its second, each node's voltage), the lamp's colour and brightness on the screen
(``lamps``: its filament's temperature, the colour of a black body at it by ``lfphys.tools.colour``, the brightness its
visible power over that at its rating, capped at 1: a display scale), the switch's state and ``meas`` (the meters'
readings: the voltmeter's and the ammeter's terminals' computed voltage and current, without a display's digits).
The header carries the netlist (``circuit.netlist``: each element's nodes; the schematic checks its drawing against
it), the slots chosen and the probes' nodes. The «inside the wire» window: the electrons of the lead (0.5 mm² of copper)
at their mean drift v_d = I/(n e A) from ``lfphys.theories.models.free_electrons`` (n of copper), seeded uniform
positions in a 50 µm piece, each displaced by v_d·t (the drift alone: each electron's own motion, at the Fermi speed
in random directions, is not drawn and is stated so).

Checks at the stop: the capacitor's voltage against the closed form V_th(1 − e^(−t/τ)) of the bench's Thevenin
equivalent (the resistor), the lamp's temperature against the steady state of the filament at the lamp's computed
voltage (``Filament.steady_temperature``, a second method: the balance of the electric and the radiated power), and
the power balance of the circuit (Tellegen's theorem, every reported sample)."""

from __future__ import annotations

import math

import numpy as np

from lfviz.i18n import T
from lfviz.params import Param, Schema
from lfviz.sim import Simulation as Base

R_OUT, R_SW, R_SHUNT, R_VM = 0.5, 0.01, 0.1, 1.0e7  # the toy's supply, switch, ammeter and voltmeter (Ω)
R_LOAD, C_LOAD = 1000.0, 1.0e-3  # the element «rc»
LEAD_AREA = 0.5e-6  # the lead's cross-section, m²
SPAN_UM = 50.0  # the «inside the wire» window's length, µm
N_E = 40  # electrons drawn in the window
T_END = 10.0  # the computed run's end, s (the screens stop at 3 s)
LAMP = "mn_3_5_0_26"
T_ON = 0.1  # the switch closes 0.1 s after the start (the bench before it, the supply on and the switch open)

SCHEMA = Schema([
    Param("U", T("Supply voltage"), "float", 3.5, unit=T("V"), min=0.5, max=6.0),
    Param("element", T("Element"), "select", "rc",
          options=[("rc", T("a 1 kΩ resistor and a 1000 µF capacitor")), ("lamp", T("a lamp 3.5 V 0.26 A"))]),
    Param("ammeter", T("Ammeter"), "select", "series",
          options=[("series", T("in series")), ("across", T("across the element"))]),
], presets={"bench": {"label": T("A supply, a switch, meters and an element"), "params": {"U": 3.5}}})

MEASURABLES = [{"id": "I_A", "label": T("Ammeter"), "unit": "A"},
               {"id": "U_V", "label": T("Voltmeter"), "unit": "V"},
               {"id": "t_s", "label": T("Time since the switch closed"), "unit": "s"},
               {"id": "T_lamp", "label": T("Filament temperature"), "unit": "K"}]


def _times():
    """The reported samples: every 0.5 ms for the 0.1 s after the switch closes, else every 5 ms (the frames' times
    among them)."""
    a = np.round(T_ON + np.arange(0, 201) * 0.5e-3, 12)
    b = np.round(np.arange(0, int(round(T_END / 5e-3)) + 1) * 5e-3, 12)
    return np.unique(np.concatenate([a, b]))


class Simulation(Base):
    default_speed = 1.0
    speed_range = (0.01, 10.0)

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        from lfphys.theories.approx import circuits as K
        from lfphys.theories.models import circuit_devices as CD
        from lfphys.theories.models import free_electrons as FE
        self.U = float(params["U"])
        self.elem = params["element"]
        self.amm = params["ammeter"]
        nb = "a" if self.amm == "series" else "b"  # the ammeter across: the series path is a wire, a and b one node
        parts = [K.VSource("B", "p", "0", K.DC(self.U), r_out=R_OUT),
                 K.Switch("S", "p", nb, r_on=R_SW, r_off=math.inf, schedule=[(T_ON, True)]),
                 K.Resistor("V", "b", "0", R_VM),
                 K.Resistor("A", "a", "b", R_SHUNT) if self.amm == "series" else K.Resistor("A", "b", "0", R_SHUNT)]
        self.filament = None
        if self.elem == "rc":
            parts += [K.Resistor("R", "b", "c", R_LOAD), K.Capacitor("C", "c", "0", C_LOAD)]
        else:
            self.filament = CD.lamp(LAMP)
            parts.append(CD.as_element(self.filament, "L", "b", "0"))
        self.circuit = K.Circuit()
        self.circuit.add(*parts)
        self.netlist = {e.name: list(e.nodes) for e in parts}
        self.probes = {"CH1": "p", "CH2": "c" if self.elem == "rc" else "b"}
        self.tp = _times()
        self.tr = self.circuit.transient(T_END, t_points=self.tp, start="dc")
        self.state = None  # the last reported sample: t, v, i, T
        self.done_checks = False
        self.n_cu = FE.electron_density(FE.METALS["copper"])
        self._fe = FE
        self.x0 = self.rng.uniform(0.0, SPAN_UM, N_E)
        self.y0 = self.rng.uniform(0.05, 0.95, N_E)
        self.vis_rated = None
        if self.filament is not None:
            self.vis_rated = self.filament.light(self.filament.steady_temperature(3.5))["visible_W"]
        self.closed = False
        self._pending = self.tr.advance(0.0)  # the state at t = 0 (the switch still open): sent after the header
        self._take(self._pending, send=False)

    def after_header(self):
        if self._pending is not None:
            self._take(self._pending)
            self._pending = None

    def engine_modules(self):
        return ["theories.approx.circuits", "theories.models.circuit_devices", "theories.models.free_electrons",
                "tools.colour"]

    def header(self):
        return {"title": T("A switch, meters and an element for the tests of the circuit view"),
                "circuit": {"netlist": self.netlist, "slots": {"element": self.elem, "ammeter": self.amm},
                            "probes": self.probes},
                "measurables": MEASURABLES, "units": {"t": T("s")}, "actions": []}, {}

    def _take(self, ch, send=True):
        """Keep the chunk's last sample and send its samples to the oscilloscope."""
        ts = np.asarray(ch["t"], float)
        if not ts.size:
            return
        rows = np.column_stack([ts] + [np.asarray(ch["v"][self.probes[k]], float) for k in ("CH1", "CH2")])
        if send:
            self.emit({"type": "scope", "t": float(ts[-1]), "n": int(ts.size)}, {"s": rows.astype(np.float64).ravel()})
        Tf = None
        if self.filament is not None:
            Tf = float(np.asarray(ch["x"])[-1, self.circuit.node("L.T")])
        self.state = {"t": float(ts[-1]), "v": {k: float(np.asarray(v)[-1]) for k, v in ch["v"].items()},
                      "i": {k: float(np.asarray(v)[-1]) for k, v in ch["i"].items()}, "T": Tf}

    def advance(self, t_target):
        self.t = float(t_target)
        t_solve = min(self.t, T_END)
        # a frame's time a round-off away from a reported sample is that sample's for the solver: it is not asked for a
        # sliver of a step (2.7·10⁻¹⁵ s after 3 s gave the capacitor no current and Tellegen's residual 0.95: E-C's open
        # item); the world's own time stays the one asked for
        k = int(np.searchsorted(self.tp, t_solve))
        for j in (k - 1, k):
            if 0 <= j < self.tp.size and abs(self.tp[j] - t_solve) <= 1e-9 * max(1.0, t_solve):
                t_solve = float(self.tp[j])
        if not self.closed and self.t >= T_ON:
            self.closed = True
            self.emit({"type": "event", "kind": "switch", "t": T_ON, "text": T("the switch closes"), "data": {}})
        if t_solve > self.state["t"]:
            self._take(self.tr.advance(t_solve))
        if not self.done_checks and self.t >= 3.0 - 1e-9:
            self.done_checks = True
            self._checks()

    def _checks(self):
        s = self.state
        if self.elem == "rc":  # the capacitor through the resistor: the Thevenin equivalent at b
            r_s = R_OUT + R_SW + (R_SHUNT if self.amm == "series" else 0.0)
            r_p = R_VM if self.amm == "series" else 1.0 / (1.0 / R_VM + 1.0 / R_SHUNT)
            v_th = self.U * r_p / (r_s + r_p)
            tau = (r_s * r_p / (r_s + r_p) + R_LOAD) * C_LOAD
            ref = v_th * (1.0 - math.exp(-(s["t"] - T_ON) / tau))
            self.emit({"type": "check", "t": s["t"], "id": "v_c", "label": T("capacitor's voltage"),
                       "value": s["v"]["c"], "ref": ref, "unit": "V", "rel": (s["v"]["c"] - ref) / ref, "tol": 1e-4,
                       "group": "", "note": T("against V_th(1 − e^(−t/τ)) of the bench's Thevenin equivalent")})
        else:
            u = s["v"]["b"]
            ref = self.filament.steady_temperature(u)
            self.emit({"type": "check", "t": s["t"], "id": "t_lamp", "label": T("filament's temperature"),
                       "value": s["T"], "ref": ref, "unit": "K", "rel": (s["T"] - ref) / ref, "tol": 1e-4, "group": "",
                       "note": T("against the steady state at the lamp's voltage (electric power = radiated power)")})
        self.emit({"type": "check", "t": s["t"], "id": "tellegen", "label": T("power balance (Tellegen)"),
                   "value": self.tr.tellegen, "unit": "", "ok": self.tr.tellegen <= 1e-9, "group": "",
                   "note": T("the largest |Σp| over the run's largest |p| (the solver's own measure)")})

    def _lamp(self):
        from lfphys.tools import colour
        Tf = self.state["T"]
        xyz = np.asarray(colour.blackbody_xyz(Tf))[0]
        lin = np.maximum(colour.XYZ_TO_SRGB @ (xyz / max(xyz[1], 1e-300)), 0.0)
        rgb = colour.srgb_encode(lin / max(float(lin.max()), 1e-300))
        level = min(1.0, self.filament.light(Tf)["visible_W"] / self.vis_rated)
        return {"T_K": Tf, "rgb": [round(float(c), 4) for c in rgb], "level": round(float(level), 4)}

    def frame(self):
        s = self.state
        i_lead = s["i"]["S"]
        v_d = self._fe.drift_velocity(i_lead, LEAD_AREA, self.n_cu) if i_lead else 0.0  # m/s, signed (electrons: −)
        t_on = max(0.0, self.t - T_ON)  # the drift since the switch closed (v_d is the current's since then)
        xs = np.mod(self.x0 + v_d * 1e6 * t_on, SPAN_UM)
        meta = {"circuit": {"i": s["i"], "v": s["v"], "t": s["t"]},
                "switches": {"S": self.closed},
                "wire": {"x_um": [round(float(x), 4) for x in xs], "y": [round(float(y), 3) for y in self.y0],
                         "span_um": SPAN_UM, "v_d_um_s": v_d * 1e6, "t_s": t_on},
                "meas": {"I_A": s["i"]["A"], "U_V": s["v"]["b"], "t_s": (self.t - T_ON) if self.closed else None,
                         "T_lamp": s["T"] if self.filament is not None else None}}
        if self.filament is not None:
            meta["lamps"] = {"L": self._lamp()}
        return meta, {}

    def max_step(self):
        return 0.05


_COLS = [{"id": "t", "label": T("t, s"), "from": "clock"},
         {"id": "U", "label": T("U, V"), "from": "voltmeter"},
         {"id": "I", "label": T("I, A"), "from": "ammeter"}]

VIZ = {
    "id": "s96_circuit_toy", "title": T("A switch, meters and an element for the tests of the circuit view"),
    "summary": "", "purpose": "", "version": "1.0", "schema": SCHEMA, "simulation": Simulation, "audience": "school",
    "section": "electromagnetism", "teaser": T("Close the switch: where does the current go, and what do the meters read?"),
    "related": [],
    "curriculum": [{"system": "FRP-OOO-2025-base", "grade": 8}, {"system": "AP2", "unit": 11}],
    "recordings": [{"id": "close", "preset": "bench", "seconds": 3, "fps": 10, "speed": None, "seed": 1, "poster": 1.0}],
    "screens": [
        {"id": "explore", "kind": "explore", "label": T("The circuit"), "preset": "bench", "fixed": {},
         "controls": [{"param": "U", "values": [2.0, 3.5], "default": 3.5, "label": T("Supply"), "unit": T("V")},
                      {"id": "elem", "label": T("Element"), "values": ["rc", "lamp"],
                       "labels": [T("1 kΩ and 1000 µF"), T("a lamp 3.5 V")], "sets": {"element": ["rc", "lamp"]},
                       "default": "rc"},
                      {"id": "amm", "label": T("Ammeter"), "values": ["series", "across"],
                       "labels": [T("in series"), T("across the element")], "sets": {"ammeter": ["series", "across"]},
                       "default": "series"}],
         "acts": "next", "time": "flight", "frame_dt": 0.05, "stop": {"world_s": 3.0},
         "overlays": ["voltages", "electrons"], "traces": 0, "readouts": ["t_s", "I_A", "U_V", "T_lamp"]},
        {"id": "lab", "kind": "lab",
         "instruments": {
             "voltmeter": {"kind": "readout", "label": T("Voltmeter"), "unit": "V", "division": 0.001,
                           "reads": "U_V"},
             "ammeter": {"kind": "readout", "label": T("Ammeter"), "unit": "A", "division": 0.0001,
                         "reads": "I_A"},
             "clock": {"kind": "readout", "label": T("Clock"), "unit": "s", "division": 0.01, "error": 0.0,
                       "error_note": T("the world's clock"), "reads": "t_s"}},
         "steps": [{"id": "meters", "atlas": "explore", "title": T("The meters' readings"),
                    "goal": T("Read both meters at moments of your choice, with the ammeter in series and across"),
                    "instruments": ["clock", "voltmeter", "ammeter"], "columns": _COLS,
                    "plot": {"x": "t", "y": "I", "fit": "line", "fits": ["line"]}, "readouts": ["I_A", "U_V"]}],
         "worksheet": {"frp": [{"system": "FRP-OOO-2025-base", "grade": 8,
                                "programme": T("A programme for the tests of the site"),
                                "name": T("Measuring a current and a voltage")}],
                       "goal": T("Read a current and a voltage with the meters placed in different ways"),
                       "bench": [T("A supply, a switch, an ammeter, a voltmeter and an element: a resistor with a "
                                   "capacitor, or a lamp.")],
                       "procedure": [T("Place the ammeter, close the switch, read both meters at several moments.")],
                       "record": [T("the table of your readings with their errors"),
                                  T("each fit: the model, the points used, the parameters with their errors")],
                       "record_rows": 8}},
    ],
}
