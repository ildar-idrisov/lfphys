# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S32: alternating current, a diode and a capacitor — the school's AC supply, a diode, a bridge, a smoothing capacitor
and an RC circuit on an oscilloscope (school, FRP grades 10 and 11; EX3 electricity design
``lfphys/sources/explore_EX3_electricity_2026-11-29_design.md`` §1.4, §3.3, §6, §7, §9).

What the run computes (README.md of this folder has the model in full): a fixed bench (design §1.4) whose slots choose
the source (the school's transformer Block VC 10/1/9, or a laboratory supply at 9 V DC), the filter (none; a 1N4007 in
series; four as a bridge; either with a Nichicon UPW electrolytic capacitor across the output), the capacitor and the
load (1 kΩ, 100 Ω, a 12 V 5 W lamp), with a Tektronix TDS2002B's two 10X probes and two Fluke multimeters in the
circuit (``engine/bench.py``); computed by the engine's network solver (``lfphys.theories.approx.circuits``) with the
real parts of ``lfphys.theories.models.circuit_devices`` and the instruments of
``lfphys.theories.models.instruments_electric``, in its periodic steady state (the run-in integrated and not shown).
Lab work's part 2 is an RC circuit driven by a function generator's square wave (Tektronix AFG1022), its capacitor's
voltage on the oscilloscope. Every branch's current and every node's voltage, the filament's temperature and light,
what the scope's channels and the meters show are the run's.

The screens: Watch (``lamp_ac``: the lamp on the transformer, its filament's temperature at 100 Hz; ``half_wave``: a
diode in series; ``smoothed``: a bridge and a capacitor), Explore «Filter» (source × filter × capacitor × load), and
Lab work in two parts (peak, rms and ripple of a half-wave rectifier with a capacitor; the time constant of an RC
circuit on a square wave), nothing hidden and nothing judged, with a task sheet the teacher may change. No law
parameter (school).
"""

from __future__ import annotations

import math

import numpy as np
from lfviz.params import Param, Schema
from lfviz.sim import Simulation as BaseSimulation

from lfphys.i18n import T
from lfphys.theories.models import instruments_electric as M

from .engine import bench as B

FILTER_LABELS = {"none": T("none"), "diode": T("diode"), "diode_c": T("diode + C"), "bridge": T("bridge"),
                 "bridge_c": T("bridge + C")}
SOURCE_LABELS = {"ac": T("the school's AC supply (9 V, 50 Hz)"), "dc": T("a laboratory supply, 9 V DC")}
LOAD_LABELS = {"r1k": T("1 kΩ"), "r100": T("100 Ω"), "lamp": T("a lamp 12 V 5 W")}
METER_LABELS = {"87v": T("Fluke 87V (True RMS)"), "83v": T("Fluke 83V (average responding)")}
COUPLING_LABELS = {"dc": T("DC"), "ac": T("AC")}
PROBE_LABELS = {"x10": T("10X probes, scope set to 10X"), "x1": T("1X probes, scope set to 1X"),
                "x10_set1": T("10X probes, scope left at 1X")}
AFG_LABELS = {"highz": T("High Z"), "50": T("50 Ω")}
C_VALUES = sorted(B.CAPS)
R_VALUES = [10e3, 100e3, 1e6]
R_LABELS = {10e3: T("10 kΩ"), 100e3: T("100 kΩ"), 1e6: T("1 MΩ")}
C_RC_VALUES = [0.1, 1.0]
METERS = {"87v": "fluke_87v", "83v": "fluke_83v"}

# the scope's settings (the world's own scales, no autoscale: RULES.md §10)
SCOPE_RECT = {"timeDiv": 0.01, "CH1": {"perDiv": 5.0, "offsetDiv": 0.0}, "CH2_dc": {"perDiv": 5.0, "offsetDiv": -2.0},
              "CH2_ac": {"perDiv": 1.0, "offsetDiv": 0.0}}
SCOPE_RC = {"CH1": {"perDiv": 2.0, "offsetDiv": -3.0}, "CH2": {"perDiv": 2.0, "offsetDiv": -3.0}}
# a reading's digits
DIG_I = 10  # a frame's currents: Kirchhoff's sum at a node of nanoamperes beside microamperes (the drawing's check, 10⁻⁶)

SCHEMA = Schema([
    Param("bench", T("Bench"), "select", "rectifier",
          options=[("rectifier", T("AC, a rectifier and a filter")), ("rc", T("an RC circuit on a square wave"))]),
    Param("source", T("Source"), "select", "ac", options=list(SOURCE_LABELS.items()), show_if={"bench": ["rectifier"]},
          help=T("The school's safety transformer Block VC 10/1/9 (230 V to 9 V, 10 VA), or an Agilent E3610A set to "
                 "9 V DC.")),
    Param("filter", T("Filter"), "select", "diode_c", options=list(FILTER_LABELS.items()),
          show_if={"bench": ["rectifier"]},
          help=T("1N4007 diodes: one in series (half-wave), or four as a bridge (full-wave); with or without a "
                 "capacitor across the output.")),
    Param("C_uF", T("Capacitor"), "select", 470, unit=T("µF"),
          options=[(c, T("{c} µF", c=c)) for c in C_VALUES], show_if={"bench": ["rectifier"]},
          help=T("A Nichicon UPW aluminium electrolytic capacitor: its capacitance, ESR and leakage from its sheet.")),
    Param("load", T("Load"), "select", "r1k", options=list(LOAD_LABELS.items()), show_if={"bench": ["rectifier"]}),
    Param("meter", T("Multimeters"), "select", "87v", options=list(METER_LABELS.items()),
          show_if={"bench": ["rectifier"]},
          help=T("Both multimeters of the bench: true-rms (87V) or average responding, rms indicating (83V); the "
                 "same input (10 MΩ) in the circuit.")),
    Param("coupling2", T("Scope's CH2 coupling"), "select", "dc", options=list(COUPLING_LABELS.items()),
          show_if={"bench": ["rectifier"]}),
    Param("R", T("Resistor"), "select", 10e3, unit=T("Ω"), options=[(r, R_LABELS[r]) for r in R_VALUES],
          show_if={"bench": ["rc"]}),
    Param("C_rc", T("Film capacitor"), "select", 0.1, unit=T("µF"), options=[(c, T("{c} µF", c=f"{c:g}")) for c in
                                                                         C_RC_VALUES],
          show_if={"bench": ["rc"]}),
    Param("probe", T("Scope probes"), "select", "x10", options=list(PROBE_LABELS.items()), show_if={"bench": ["rc"]},
          help=T("Tektronix P2220 probes: 10X (10 MΩ ∥ 17 pF at the tip) or 1X (1 MΩ ∥ 110 pF); the scope's probe "
                 "setting divides the trace by the factor it is set to.")),
    Param("afg_load", T("Generator's load setting"), "select", "highz", options=list(AFG_LABELS.items()),
          show_if={"bench": ["rc"]},
          help=T("The AFG1022 shows the amplitude for the load set in its menu: at «50 Ω» its EMF is twice the shown "
                 "amplitude (it expects half of it to drop on its own 50 Ω).")),
    Param("coupling", T("Scope's coupling"), "select", "dc", options=list(COUPLING_LABELS.items()),
          show_if={"bench": ["rc"]}),
], presets={
    "filter": {"label": T("A half-wave rectifier with a capacitor"),
               "params": {"bench": "rectifier", "source": "ac", "filter": "diode_c", "C_uF": 470, "load": "r1k"}},
    "lamp_ac": {"label": T("A lamp on the AC supply"),
                "params": {"bench": "rectifier", "source": "ac", "filter": "none", "load": "lamp"}},
    "half_wave": {"label": T("A lamp behind a diode"),
                  "params": {"bench": "rectifier", "source": "ac", "filter": "diode", "load": "lamp"}},
    "smoothed": {"label": T("A lamp behind a bridge and a capacitor"),
                 "params": {"bench": "rectifier", "source": "ac", "filter": "bridge_c", "C_uF": 1000, "load": "lamp"}},
    "ripple": {"label": T("Peak, rms and ripple"),
               "params": {"bench": "rectifier", "source": "ac", "filter": "diode_c", "C_uF": 470, "load": "r1k",
                          "meter": "87v", "coupling2": "dc"}},
    "rc": {"label": T("An RC circuit on a square wave"),
           "params": {"bench": "rc", "R": 10e3, "C_rc": 0.1, "probe": "x10", "afg_load": "highz", "coupling": "dc"}},
})

MEASURABLES_RECT = [
    {"id": "t_s", "label": T("Time on the scope's screen"), "unit": "s"},
    {"id": "v_src", "label": T("Transformer's voltage"), "unit": "V"},
    {"id": "v_out", "label": T("Output voltage"), "unit": "V"},
    {"id": "i_d", "label": T("Current of diode D1"), "unit": "A"},
    {"id": "i_load", "label": T("Load current"), "unit": "A"},
    {"id": "T_f", "label": T("Filament temperature"), "unit": "K"},
    {"id": "out_mean", "label": T("Output: mean"), "unit": "V"},
    {"id": "out_rms", "label": T("Output: rms"), "unit": "V"},
    {"id": "out_max", "label": T("Output: peak"), "unit": "V"},
    {"id": "out_pp", "label": T("Output: ripple peak to peak"), "unit": "V"},
    {"id": "src_rms", "label": T("Transformer: rms"), "unit": "V"},
    {"id": "src_max", "label": T("Transformer: peak"), "unit": "V"},
    {"id": "d_peak", "label": T("Diode D1: peak current"), "unit": "A"},
    {"id": "d_angle", "label": T("Diode D1: conduction angle"), "unit": "°"},
    {"id": "light", "label": T("Light, × the rated (mean)"), "unit": ""},
    {"id": "light_mod", "label": T("Light's flicker (max − min)/(max + min)"), "unit": ""},
    {"id": "U_src", "label": T("Multimeter 1: AC volts across the transformer"), "unit": "V", "sigma": "U_src_err"},
    {"id": "U_src_err", "label": T("Multimeter 1's accuracy"), "unit": "V"},
    {"id": "U_dc", "label": T("Multimeter 2: DC volts across the output"), "unit": "V", "sigma": "U_dc_err"},
    {"id": "U_dc_err", "label": T("Multimeter 2's DC accuracy"), "unit": "V"},
    {"id": "U_ac", "label": T("Multimeter 2: AC volts across the output"), "unit": "V", "sigma": "U_ac_err"},
    {"id": "U_ac_err", "label": T("Multimeter 2's AC accuracy"), "unit": "V"},
    {"id": "V1", "label": T("Scope CH1"), "unit": "V", "sigma": "V1_err"},
    {"id": "V1_err", "label": T("Scope CH1's accuracy"), "unit": "V"},
    {"id": "V2", "label": T("Scope CH2"), "unit": "V", "sigma": "V2_err"},
    {"id": "V2_err", "label": T("Scope CH2's accuracy"), "unit": "V"},
    {"id": "Vpp2", "label": T("Scope: Pk-Pk of CH2 over the screen"), "unit": "V", "sigma": "Vpp2_err"},
    {"id": "Vpp2_err", "label": T("Pk-Pk's accuracy"), "unit": "V"},
    {"id": "C_mark", "label": T("Capacitor's marked capacitance"), "unit": T("mF"), "sigma": "C_tol"},
    {"id": "C_tol", "label": T("Its tolerance (±20 %)"), "unit": T("mF")},
]
MEASURABLES_RC = [
    {"id": "t_s", "label": T("Time since the generator's rising edge"), "unit": "s"},
    {"id": "t_err", "label": T("Half the step between the moments shown"), "unit": "s"},
    {"id": "v_g", "label": T("Generator's output voltage"), "unit": "V"},
    {"id": "v_c", "label": T("Capacitor's voltage"), "unit": "V"},
    {"id": "i_c", "label": T("Current through the resistor"), "unit": "A"},
    {"id": "V1", "label": T("Scope CH1"), "unit": "V", "sigma": "V1_err"},
    {"id": "V1_err", "label": T("Scope CH1's accuracy"), "unit": "V"},
    {"id": "V2", "label": T("Scope CH2"), "unit": "V", "sigma": "V2_err"},
    {"id": "V2_err", "label": T("Scope CH2's accuracy"), "unit": "V"},
    # [error in earlier] (review EX3-circuits S3) the closed-form τ and final voltage were listed among the bench's
    # readouts: the answers of the measurement on the bench (AGENTS.md §3 rule 2); they are only the check rc_closed's
]

_RECT_CACHE: dict = {}
_RC_CACHE: dict = {}


def rectifier(s: B.Setup) -> B.Rectifier:
    """The bench of a set-up, computed once per process (a capacitor's value is no part of a bench without one, so the
    Explore grid's duplicates are one computation; the screens that share a set-up share it)."""
    key = s.normal()
    if key not in _RECT_CACHE:
        _RECT_CACHE[key] = B.Rectifier(key)
    return _RECT_CACHE[key]


def rc_bench(s: B.RCSetup) -> B.RCBench:
    key = s.circuit_key()
    if key not in _RC_CACHE:
        _RC_CACHE[key] = B.RCBench(s)
    return _RC_CACHE[key]


def _r(x, digits: int = 7):
    if x is None:
        return None
    x = float(x)
    if not math.isfinite(x):
        return None
    return 0.0 if x == 0.0 else float(f"{x:.{digits}g}")


def _meter_text(r) -> str:
    return "OL" if r.shown is None else f"{r.text} {r.unit}"


class Simulation(BaseSimulation):
    default_speed = 0.02
    speed_range = (1e-4, 10.0)

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        self.mode = params.get("bench", "rectifier")
        self.k_sent = -1
        self.checked = False
        if self.mode == "rc":
            self._init_rc(params)
        else:
            self._init_rect(params)

    # --- the rectifier bench --------------------------------------------------------------------------------------------
    def _init_rect(self, params):
        self.s = B.Setup(params.get("source", "ac"), params.get("filter", "diode_c"), int(params.get("C_uF", 470)),
                         params.get("load", "r1k")).normal()
        self.meter = M.Multimeter(METERS[params.get("meter", "87v")])
        self.coupling2 = params.get("coupling2", "dc")
        self.b = rectifier(self.s)
        b = self.b
        n = B.N_PER
        # the five periods shown, each the steady period (its last sample is the next one's first)
        reps = B.N_SHOW
        t5 = np.arange(reps * n + 1) * (B.PERIOD / n)
        idx = np.concatenate([np.arange(n)] * reps + [np.array([0])])
        self.t5, self.idx5 = t5, idx
        v1 = b.v["a"][idx]
        v2 = b.v_out[idx]
        tr1 = B.periodic_trace(b.scope, t5, v1, B.PERIOD, attenuation=10, coupling="dc")
        tr2 = B.periodic_trace(b.scope, t5, v2, B.PERIOD, attenuation=10, coupling=self.coupling2)
        sel = np.arange(0, t5.size, B.SCOPE_EVERY)
        self.dt_scope = B.SCOPE_EVERY * B.PERIOD / n
        self.scope_t = sel * (B.PERIOD / n)
        self.scope_rows = np.column_stack([self.scope_t, tr1[sel], tr2[sel]])
        self.tr1, self.tr2 = tr1, tr2
        self.ch2 = SCOPE_RECT["CH2_ac" if self.coupling2 == "ac" else "CH2_dc"]
        st = b.stats()
        self.st = st
        # the multimeters (steady readings over one whole period)
        t = b.t
        # an ac-coupled reading of a constant signal is 0 (on the laboratory supply the samples are equal to their
        # rounding; instruments_electric.read_ac divides by its rectified mean, 0 there: the signal less its mean)
        ac = lambda v: (np.zeros_like(v) if np.ptp(v) <= 1e-12 * max(float(np.max(np.abs(v))), 1e-300) else v)
        self.r_src = self.meter.read_ac(t, ac(b.v_src), 0.0, B.PERIOD, frequency=B.F_MAINS)
        ss = M.window_stats(t, b.v_src, 0.0, B.PERIOD)
        # on the laboratory supply multimeter 1 is on its DC range (the bench's own choice for a DC source)
        self.r_src_dc = self.meter.read_dc([0.0, 1.0], [ss["mean"], ss["mean"]], quantity="V", response=False)
        so = M.window_stats(t, b.v_out, 0.0, B.PERIOD)
        rd = self.meter.read_dc([0.0, 1.0], [so["mean"], so["mean"]], quantity="V", response=False)
        self.r_dc = rd
        self.r_dc_extra = B.NMRR * so["peak_ac"]  # the normal-mode rejection's residue of the ripple (a bound)
        self.r_ac = self.meter.read_ac(t, ac(b.v_out), 0.0, B.PERIOD, frequency=B.F_MAINS)
        # the scope's Pk-Pk of CH2 over its record (the screen: 2500 points)
        rec = tr2[sel]
        self.vpp2 = float(np.max(rec) - np.min(rec))

    # --- the RC bench ---------------------------------------------------------------------------------------------------
    def _init_rc(self, params):
        self.rs = B.RCSetup(float(params.get("R", 10e3)), float(params.get("C_rc", 0.1)), params.get("probe", "x10"),
                            str(params.get("afg_load", "highz")), params.get("coupling", "dc"))
        self.b = rc_bench(self.rs)
        b = self.b
        s = self.rs
        tr = {}
        for ch_id, node in (("CH1", "g"), ("CH2", "c")):
            tr[ch_id] = B.periodic_trace(b.scope, b.t, b.v[node], b.period, attenuation=s.attenuation,
                                         setting=s.setting, coupling=s.coupling)
        self.tr = tr
        tau = s.tau_nominal
        self.dt_scope = b.period / (b.t.size - 1)
        self.scope_t = np.arange(b.t.size) * self.dt_scope
        self.scope_rows = np.column_stack([self.scope_t, tr["CH1"], tr["CH2"]])
        self.dz = tau / B.RC_FRAMES_PER_TAU
        self.every = int(round(self.dz / self.dt_scope))
        # the moments of one period, the generator's next rising edge (the period's last sample, where the next
        # period begins) left out: at that sample the solver's reported currents straddle the edge
        self.positions = [float(self.scope_t[k]) for k in range(0, b.t.size - 1, self.every)]
        self.default_speed = b.period / 5.0
        self.th = b.thevenin()

    def axis_values(self):
        if self.mode != "rc":
            raise ValueError(T("the rectifier bench is played in time, not on an axis"))
        return list(self.positions)

    def engine_modules(self):
        return ["theories.approx.circuits", "theories.models.circuit_devices", "theories.models.instruments_electric",
                "tools.colour"]

    # --- the header -----------------------------------------------------------------------------------------------------
    def _approximations(self):
        common = [
            T("lumped elements (Kirchhoff's laws): the bench is about 1 m across, so the field crosses it in a few "
              "nanoseconds, far below the 10 µs between the samples"),
        ]
        if self.mode == "rc":
            return common + [
                T("the generator's square wave with ideal edges (its rise time, under 12 ns, is far below the time "
                  "constants of 1 ms to 1 s)"),
                T("the film capacitor an ideal capacitance beside its insulation resistance: its dielectric loss (tan δ "
                  "at most 0.008 at 1 kHz) is not a series resistance and is left out; the resistor exact at its "
                  "marked value (no resistor data sheet was read), the capacitor at its marked value (its tolerance "
                  "not drawn)"),
                T("the scope's 8-bit resolution not modelled (the trace and its readings unrounded); the probes' "
                  "compensation ideal"),
            ]
        return common + [
            T("the periodic steady state: the run-in (until each slow state repeats to 10⁻⁷ of itself and every unknown to 10⁻⁶) is integrated and "
              "not shown; the screen shows the steady period repeated"),
            T("the transformer Block VC 10/1/9 as a T-network from its data sheet: its winding capacitance a typical "
              "value of its class (550 pF; none published for it), its core loss a resistance (the 50 Hz no-load loss), "
              "its magnetising inductance left out (no no-load current printed), the mains an ideal 230 V 50 Hz sine"),
            T("the transformer's leakage inductance, 5.64 mH, is the whole series reactance that its sheet's u_k of 24 % "
              "gives (no split is printed); the output depends on it: at 470 µF it reads 13.94 V, with a leakage of 1 mH "
              "it would read 14.17 V; at 47 and 100 µF its L·di/dt as each charging pulse ends lifts the terminal's "
              "crest above the no-load 15.42 V"),
            T("the 1N4007: Vishay's SPICE model (level 1) at 27 °C; the capacitor's ESR from its sheet's tan δ at "
              "120 Hz, its leakage the sheet's maximum; the resistors exact (no resistor data sheet was read)"),
            T("the lamp 12 V 5 W: a straight tungsten filament in vacuum sized from its rating at an assumed operating "
              "temperature of 2700 K; no heat to its leads"),
            T("the scope's 8-bit resolution not modelled (the trace and its readings unrounded); the multimeters' "
              "displays steady (their response and four updates a second not modelled: the bench is in its steady "
              "state)"),
        ]

    def header(self):
        if self.mode == "rc":
            return self._header_rc()
        s, b = self.s, self.b
        st = self.st
        ch2 = self.ch2
        h = {
            "title": T("AC, a rectifier and a filter: {f}, {l}", f=FILTER_LABELS[s.filter], l=LOAD_LABELS[s.load]),
            "text": T("The school's AC supply (or a laboratory supply) feeds a filter and a load; a two-channel "
                      "oscilloscope (10X probes) and two multimeters are connected. The engine solves Kirchhoff's laws "
                      "for the real parts in this run until each period repeats the last; the screen shows that "
                      "steady state: every branch's current, every node's voltage, the scope's traces and what the "
                      "meters show are the run's."),
            "circuit": {"netlist": b.drawn_netlist(),
                        "slots": {"source": s.source, "filter": s.filter, "load": s.load},
                        "probes": {}},
            "scope": {"bench": "rectifier", "timeDiv": SCOPE_RECT["timeDiv"], "dt": self.dt_scope, "mode": "sweep",
                      "channels": [{"id": "CH1", "probe": "10:1", "coupling": "dc", **SCOPE_RECT["CH1"]},
                                   {"id": "CH2", "probe": "10:1", "coupling": self.coupling2, **ch2}]},
            "bench": {"C_uF": s.C_uF if s.has_c else None, "C": b.cap["C"] if b.cap else None,
                      "esr": b.cap["esr"] if b.cap else None, "r_leak": b.cap["r_leak"] if b.cap else None,
                      "load_ohm": B.LOADS[s.load], "meter": self.meter.key,
                      "run_in": {k: v for k, v in b.info.items() if k in ("loose", "tight", "anderson", "steps")},
                      "stats": {k: _r(v, 7) for k, v in st.items() if k != "vis"}},
            "measurables": MEASURABLES_RECT, "units": {"t": T("s")}, "actions": [],
            "approximations": self._approximations(),
        }
        return h, {}

    def _header_rc(self):
        s, b, th = self.rs, self.b, self.th
        h = {
            "title": T("An RC circuit on a square wave: {r} and {c} µF", r=f"{s.R:g} Ω", c=f"{s.C_uF:g}"),
            "text": T("A function generator gives a 0–5 V square wave (as its display says) through a resistor to a "
                      "film capacitor; the oscilloscope's CH1 is on the generator's output, CH2 on the capacitor. The "
                      "square wave's period is ten times R·C; the engine computes the circuit with the probes in it, "
                      "and the scope's traces through its probe setting and coupling."),
            "circuit": {"netlist": b.drawn_netlist(), "slots": {"bench": "rc"}, "probes": {}},
            "scope": {"bench": "rc", "timeDiv": s.tau_nominal, "dt": self.dt_scope, "mode": "fixed",
                      "channels": [{"id": "CH1", "probe": "10:1" if s.attenuation == 10 else "1:1", "coupling": s.coupling,
                                    "setting": f"{s.setting}X", **SCOPE_RC["CH1"]},
                                   {"id": "CH2", "probe": "10:1" if s.attenuation == 10 else "1:1", "coupling": s.coupling,
                                    "setting": f"{s.setting}X", **SCOPE_RC["CH2"]}]},
            "bench": {"R": s.R, "C_uF": s.C_uF, "f": b.f, "period": b.period, "emf_factor": b.emf_factor,
                      "tau_nominal": s.tau_nominal},
            "measurables": MEASURABLES_RC, "units": {"t": T("s")}, "actions": [],
            "approximations": self._approximations(),
        }
        return h, {}

    def after_header(self):
        self._send(0.0)

    # --- time -------------------------------------------------------------------------------------------------------------
    def advance(self, t_target):
        self.t = float(t_target)
        self._send(self.t)

    def max_step(self):
        return 0.05

    def _send(self, t):
        k = int(np.searchsorted(self.scope_t, t + 1e-9 * max(self.dt_scope, 1e-12), side="right")) - 1
        if k > self.k_sent:
            rows = self.scope_rows[self.k_sent + 1: k + 1]
            self.emit({"type": "scope", "t": float(self.scope_t[k]), "n": int(rows.shape[0])},
                      {"s": rows.astype(np.float64)})
            self.k_sent = k
        if not self.checked:
            self.checked = True
            self._checks()

    # --- checks -----------------------------------------------------------------------------------------------------------
    def _check(self, cid, label, value, ref, unit, tol, note, ok=None, info=False):
        value = None if value is None else float(value)
        ref = None if ref is None else float(ref)
        rel = (value - ref) / ref if (ref not in (None, 0.0) and value is not None) else None
        m = {"type": "check", "t": self.t, "id": cid, "label": label, "value": value, "ref": ref, "unit": unit,
             "rel": rel, "tol": tol, "group": "", "note": note}
        if ok is not None:
            m["ok"] = bool(ok)
        if info:
            m["info"] = True
        self.emit(m)

    def _checks(self):
        b = self.b
        info = b.info
        # [error in earlier] (review EX3-circuits E2) both were shown as balances of the physics: they hold for any law
        # of the parts (the physics is the second method's, below)
        self._check("tellegen", T("the solver's consistency: Kirchhoff's laws (Tellegen)"), info["tellegen"], None, "",
                    1e-7,
                    T("the largest |Σp| over the run's largest |p| at the shown period's steps: Σp is Kirchhoff's current "
                      "law weighted by the node voltages, so it checks the solver's equations (held to Newton's "
                      "tolerance: the probes' microamperes beside the circuit's milliamperes and amperes leave it "
                      "between 10⁻¹⁰ and 3·10⁻⁸), whatever the parts' laws"),
                    ok=info["tellegen"] <= 1e-7)
        en = info["energy"]
        self._check("energy", T("the solver's consistency: energy quadrature over the shown period"), en["relative"],
                    None, "", 1e-6,
                    T("the energy the source gave, integrated step by step, against the heat the parts' own laws give "
                      "(the diodes' included) and the change of their stored energy: |residual| over the largest of "
                      "them; it checks the integration, whatever the parts' laws"), ok=en["relative"] <= 1e-6)
        self._check("periodic", T("the period closes"), info["residual"], None, "", 1e-6,
                    T("max over the unknowns of |x(T) − x(0)| over (its largest magnitude + its tolerance/10⁻⁶): the "
                      "shown period ends in the state it began with"), ok=info["residual"] <= 1e-6)
        if self.mode == "rc":
            self._checks_rc()
        else:
            self._checks_rect()

    def _checks_rect(self):
        b, s = self.b, self.s
        if b.slow:
            self._check("steady", T("slow states over the shown period"), b.info["slow_change"], None, "",
                        B.TOL_STEADY,
                        T("the largest change of a capacitor's voltage or a filament's temperature over the period, "
                          "relative to itself, after {lo} periods at the loose tolerance and {ti} at the solver's (run-in "
                          "not shown)", lo=b.info["loose"], ti=b.info["tight"]),
                        ok=b.info["slow_change"] <= B.TOL_STEADY)
        ref = B.second_method(b)
        if ref is not None:
            self._check(ref["id"], ref["label"], ref["value"], ref["ref"], ref["unit"], ref["tol"], ref["note"],
                        ok=ref.get("ok"))

    def _checks_rc(self):
        b, th = self.b, self.th
        tau = self.rs.tau_nominal
        worst = 0.0
        for k in (1, 2, 3, 5):
            j = int(round(k * B.RC_PER_TAU))
            ref = B.rc_closed_form(th, b.period, b.t[j])
            worst = max(worst, abs(b.v["c"][j] - ref) / max(abs(th["v_final"]), 1e-300))
        self._check("rc_closed", T("capacitor's voltage against the closed form"), worst, None, "", 1e-5,
                    T("the largest difference at t = τ, 2τ, 3τ, 5τ (nominal τ = {tau:.4g} s) from the periodic "
                      "steady state of the bench's Thevenin equivalent (τ = {tt:.6g} s, final {vf:.6g} V), over the "
                      "final value", tau=tau, tt=th["tau"], vf=th["v_final"]), ok=worst <= 1e-5)

    # --- frames ------------------------------------------------------------------------------------------------------------
    def _lamp_look(self, Tf, vis):
        from lfphys.tools import colour
        if Tf < 700.0:
            return {"T_K": _r(Tf, 6), "rgb": [0.0, 0.0, 0.0], "level": 0.0}
        xyz = np.asarray(colour.blackbody_xyz(Tf))[0]
        lin = np.maximum(colour.XYZ_TO_SRGB @ (xyz / max(xyz[1], 1e-300)), 0.0)
        rgb = colour.srgb_encode(lin / max(float(lin.max()), 1e-300))
        return {"T_K": _r(Tf, 6), "rgb": [round(float(c), 4) for c in rgb], "level": round(float(min(1.0, vis)), 4)}

    def frame(self):
        if self.mode == "rc":
            return self._frame_rc()
        b, s, st = self.b, self.s, self.st
        j = int(round(self.t / (B.PERIOD / B.N_PER)))  # the sample on the shown grid
        j = min(max(j, 0), self.t5.size - 1)
        k = int(self.idx5[j])
        tk = float(self.t5[j])
        i = {n: _r(v, DIG_I) for n, v in b.drawn_currents(k).items()}
        v = {n: _r(b.v[n][k], DIG_I) for n in ("a", "b", "p") if n in b.v}
        meta = {"circuit": {"i": i, "v": v, "t": tk}}
        if b.T_f is not None:
            meta["lamps"] = {"L1": self._lamp_look(float(b.T_f[k]), float(st["vis"][k]))}
        vm1 = _meter_text(self.r_src) + " ~" if s.source == "ac" else _meter_text(self.r_src_dc)
        meta["readings"] = {"VM1": vm1, "VM2": _meter_text(self.r_dc)}
        v1 = float(self.tr1[j]); v2 = float(self.tr2[j])
        m = {
            "t_s": _r(tk, 9), "v_src": _r(b.v_src[k]), "v_out": _r(b.v_out[k]),
            "i_d": _r(b.i["D1"][k]) if "D1" in b.i else None, "i_load": _r(b.i[b.load][k]),
            "T_f": _r(b.T_f[k], 6) if b.T_f is not None else None,
            "out_mean": _r(st["out_mean"]), "out_rms": _r(st["out_rms"]), "out_max": _r(st["out_max"]),
            "out_pp": _r(st["out_pp"]), "src_rms": _r(st["src_rms"]), "src_max": _r(st["src_max"]),
            "d_peak": _r(st["d_peak"]), "d_angle": _r(st["d_angle"], 5),
            "light": _r(st.get("light_mean"), 4), "light_mod": _r(st.get("light_mod"), 4),
            "U_src": self.r_src.shown, "U_src_err": _r(self.r_src.err_high, 3),
            "U_dc": self.r_dc.shown, "U_dc_err": _r(self.r_dc.err_high + self.r_dc_extra, 3) if self.r_dc.err_high is not None else None,
            "U_ac": self.r_ac.shown, "U_ac_err": _r(self.r_ac.err_high, 3),
            "V1": _r(v1, 7), "V1_err": _r(B.scope_error(v1, SCOPE_RECT["CH1"]["perDiv"]), 3),
            "V2": _r(v2, 7), "V2_err": _r(B.scope_error(v2, self.ch2["perDiv"]), 3),
            "Vpp2": _r(self.vpp2, 7), "Vpp2_err": _r(B.scope_delta_error(self.vpp2, self.ch2["perDiv"]), 3),
            "C_mark": s.C_uF / 1000.0 if s.has_c else None, "C_tol": B.C_TOL * s.C_uF / 1000.0 if s.has_c else None,
        }
        if self.t <= 0.0:
            m["t_s"] = None  # the screen before the sweep starts: its clock not yet running (a readout «—»)
        meta["meas"] = {k2: v2_ for k2, v2_ in m.items() if v2_ is not None}
        return meta, {}

    def _frame_rc(self):
        b, s, th = self.b, self.rs, self.th
        k = int(round(self.t / self.dt_scope))
        k = min(max(k, 0), b.t.size - 1)
        tk = float(self.scope_t[k])
        i = {n: _r(v, DIG_I) for n, v in b.drawn_currents(k).items()}
        v = {n: _r(b.v[n][k], DIG_I) for n in ("g", "c")}
        v1, v2 = float(self.tr["CH1"][k]), float(self.tr["CH2"][k])
        m = {"t_s": tk, "t_err": _r(self.dz / 2.0, 4), "v_g": _r(b.v["g"][k]), "v_c": _r(b.v["c"][k]),
             "i_c": _r(b.i["R1"][k]),
             "V1": _r(v1, 7), "V1_err": _r(B.scope_error(v1, SCOPE_RC["CH1"]["perDiv"]), 3),
             "V2": _r(v2, 7), "V2_err": _r(B.scope_error(v2, SCOPE_RC["CH2"]["perDiv"]), 3)}
        meta = {"circuit": {"i": i, "v": v, "t": tk}, "meas": m}
        return meta, {}

    # --- Lab work's computed values --------------------------------------------------------------------------------------
    @classmethod
    def lab_reference(cls, step_id, fixed, values, reference=None):
        """The world's computed values for a lab step's laws (listed in the drawer under «Computed for this bench»):
        part 1 ``ripple_slope`` (the engine: the line through the origin of the scope's Pk-Pk against 1/C over the
        step's capacitors, with the closed form (V_p − V_F)/(R f) beside it); part 2 ``tau_slope`` (the closed form:
        the bench's Thevenin time constant over the nominal R·C with 10X probes and the generator at High Z)."""
        if step_id == "ripple" and reference == "ripple_slope":
            cs = sorted(int(c) for c in (values.get("C_uF") or C_VALUES))
            xs, ys = [], []
            vp = None
            for c in cs:
                b = rectifier(B.Setup("ac", "diode_c", c, "r1k"))
                sim_pp = b.stats()["out_pp"]
                xs.append(1000.0 / c); ys.append(sim_pp)  # 1/C in 1/mF
                vp = b.stats()["out_max"] if vp is None else vp
            xs, ys = np.array(xs), np.array(ys)
            g = float(np.sum(xs * ys) / np.sum(xs * xs))
            b470 = rectifier(B.Setup("ac", "diode_c", 470, "r1k")).stats()
            cf = b470["out_max"] / (1000.0 * B.F_MAINS) * 1e3
            return {"value": g, "unit": T("V·mF"), "label": T("slope of the ripple against 1/C"),
                    "how": T("computed by the engine: the line through the origin over the output's ripple (peak to "
                             "peak, the steady state) at the step's capacitors has the slope {g:.4g} V·mF; the closed "
                             "form V_peak/(R f C) with the output's peak {vp:.4g} V gives {cf:.4g} V·mF, larger for two "
                             "reasons: it lets the capacitor discharge for the whole period, while it discharges only "
                             "between the charging pulses, and at the peak's current, while its current falls with its "
                             "voltage", g=g, vp=b470["out_max"], cf=cf),
                    "kind": "engine"}
        if step_id == "tau" and reference == "tau_slope":
            b = rc_bench(B.RCSetup(10e3, 0.1, "x10", "highz", "dc"))
            th = b.thevenin()
            return {"value": th["tau"] / b.s.tau_nominal, "unit": "", "label": T("time to 63 % over R·C"),
                    "how": T("the closed form: the bench's Thevenin equivalent at the capacitor (the generator's "
                             "50 Ω, the resistor, the probes' 10 MΩ and 17 pF) has τ = {r:.6g}·R·C at 10 kΩ and "
                             "0.1 µF; at 1 MΩ the 10X probe makes it 0.909·R·C, a 1X probe 0.5·R·C",
                             r=th["tau"] / b.s.tau_nominal),
                    "kind": "closed form"}
        raise ValueError(T("no law {ref} for the step {step}", ref=str(reference), step=step_id))


# --- the screens (design §3.3) ------------------------------------------------------------------------------------------
_SOURCE = {"id": "src", "label": T("Source"), "values": ["ac", "dc"], "labels": [SOURCE_LABELS["ac"], SOURCE_LABELS["dc"]],
           "sets": {"source": ["ac", "dc"]}, "default": "ac"}
_FILTER = {"id": "flt", "label": T("Filter"), "values": list(B.FILTERS), "labels": [FILTER_LABELS[f] for f in B.FILTERS],
           "sets": {"filter": list(B.FILTERS)}, "default": "diode_c"}
_LOAD = {"id": "ld", "label": T("Load"), "values": list(B.LOADS), "labels": [LOAD_LABELS[x] for x in B.LOADS],
         "sets": {"load": list(B.LOADS)}, "default": "r1k"}
_METER = {"id": "mm", "label": T("Multimeters"), "values": ["87v", "83v"], "labels": [METER_LABELS["87v"], METER_LABELS["83v"]],
          "sets": {"meter": ["87v", "83v"]}, "default": "87v"}
_CPL2 = {"id": "cpl2", "label": T("CH2 coupling"), "values": ["dc", "ac"], "labels": [COUPLING_LABELS["dc"], COUPLING_LABELS["ac"]],
         "sets": {"coupling2": ["dc", "ac"]}, "default": "dc"}
_PROBE = {"id": "prb", "label": T("Scope probes"), "values": list(PROBE_LABELS), "labels": [PROBE_LABELS[p] for p in PROBE_LABELS],
          "sets": {"probe": list(PROBE_LABELS)}, "default": "x10"}
_AFG = {"id": "afg", "label": T("Generator's load setting"), "values": ["highz", "50"],
        "labels": [AFG_LABELS["highz"], AFG_LABELS["50"]], "sets": {"afg_load": ["highz", "50"]}, "default": "highz"}
_CPL = {"id": "cpl", "label": T("Scope's coupling"), "values": ["dc", "ac"], "labels": [COUPLING_LABELS["dc"], COUPLING_LABELS["ac"]],
        "sets": {"coupling": ["dc", "ac"]}, "default": "dc"}

INSTRUMENTS = {
    "mm_src": {"kind": "readout", "label": T("Multimeter 1 across the transformer, AC volts (error: the manual's accuracy)"),
               "unit": "V", "division": 0.001, "reads": "U_src", "sigma": "U_src_err"},
    "mm_dc": {"kind": "readout", "label": T("Multimeter 2 across the output, DC volts (error: the manual's accuracy and its "
                                            "rejection of the ripple)"),
              "unit": "V", "division": 0.001, "reads": "U_dc", "sigma": "U_dc_err"},
    "mm_ac": {"kind": "readout", "label": T("Multimeter 2 across the output, AC volts (error: the manual's accuracy)"),
              "unit": "V", "division": 0.0001, "reads": "U_ac", "sigma": "U_ac_err"},
    "ch1": {"kind": "readout", "label": T("Oscilloscope CH1 at the moment shown (error: the manual's DC measurement "
                                          "accuracy)"),
            "unit": "V", "division": 0.001, "reads": "V1", "sigma": "V1_err"},
    "ch2": {"kind": "readout", "label": T("Oscilloscope CH2 at the moment shown (error: the manual's DC measurement "
                                          "accuracy)"),
            "unit": "V", "division": 0.001, "reads": "V2", "sigma": "V2_err"},
    "pp2": {"kind": "readout", "label": T("Oscilloscope's Pk-Pk measurement of CH2 over the screen (error: the manual's "
                                          "delta-volts figure)"),
            "unit": "V", "division": 0.001, "reads": "Vpp2", "sigma": "Vpp2_err"},
    "cap": {"kind": "readout", "label": T("The capacitor's marking, in millifarads (error: its tolerance, ±20 %)"),
            "unit": "mF", "division": 0.001, "reads": "C_mark", "sigma": "C_tol"},
    "clock": {"kind": "readout", "label": T("Time on the scope's screen"), "unit": "s", "division": 0.0001, "error": 0.0,
              "error_note": T("the world's clock: the moment shown"), "reads": "t_s"},
    "clock_rc": {"kind": "readout", "label": T("Time since the generator's rising edge (error: half the step between "
                                               "the moments shown)"),
                 "unit": "s", "division": 1e-6, "reads": "t_s", "sigma": "t_err"},
    "res": {"kind": "readout", "label": T("The resistor's marking"), "unit": "Ω", "division": 1.0, "error": 0.0,
            "error_note": T("the bench computes the resistor at its marked value"), "reads": "control:R"},
    "film": {"kind": "readout", "label": T("The film capacitor's marking"), "unit": "µF", "division": 0.01, "error": 0.0,
             "error_note": T("the bench computes the capacitor at its marked value"), "reads": "control:C_rc"},
}

# The texts of STEPS and WORKSHEET (titles, goals, hints, the FRP names, the task sheet's goal, bench, procedure, record
# and variants) and their translations in locales/ are Site Materials: CC BY-NC-SA 4.0 (LICENSE.md §1 item 8, §9). The
# code and the other data around them stay under LicenseRef-lfphys-Research-1.0.
STEPS = [
    {"id": "ripple", "title": T("Peak, rms and ripple"),
     "goal": T("A diode and a capacitor turn the transformer's AC into a nearly steady voltage on a 1 kΩ load. Read "
               "the transformer's voltage with the multimeter and its peak on the scope; read the output's mean and its "
               "ripple; do it for each capacitor and compare the ripple with 1/C."),
     "hint": T("the multimeter's AC range reads an rms value, the scope a voltage at a moment; the scope's AC coupling "
               "on CH2 shows the ripple alone; the multimeter's DC range shows the mean; try the other multimeter and "
               "the other coupling too"),
     "preset": "ripple", "fixed": {},
     "controls": [{"param": "C_uF", "values": C_VALUES, "default": 470, "label": T("Capacitor"), "unit": T("µF")},
                  dict(_METER), dict(_CPL2)],
     "instruments": ["mm_src", "mm_dc", "mm_ac", "ch1", "ch2", "pp2", "cap", "clock"],
     "columns": [{"id": "C", "label": T("C, mF"), "from": "cap"},
                 {"id": "Us", "label": T("U transformer (meter), V"), "from": "mm_src"},
                 {"id": "V1", "label": T("CH1, V"), "from": "ch1"},
                 {"id": "Ud", "label": T("U output DC (meter), V"), "from": "mm_dc"},
                 {"id": "Ua", "label": T("U output AC (meter), V"), "from": "mm_ac"},
                 {"id": "V2", "label": T("CH2, V"), "from": "ch2"},
                 {"id": "pp", "label": T("ripple Pk-Pk (scope), V"), "from": "pp2"},
                 {"id": "t", "label": T("t, s"), "from": "clock"},
                 {"id": "k", "label": T("CH1 / U transformer"), "expr": "V1 / Us"},
                 {"id": "iC", "label": T("1/C, 1/mF"), "of": "C", "op": "inverse"},
                 {"id": "cf", "label": T("(V1 − 0.7 V)/(R f C), V"), "expr": "(V1 - 0.7) / (1000 * 50 * C * 0.001)"}],
     "plot": {"x": "iC", "y": "pp", "fit": "line0", "fits": ["line0", "line", "quadratic"]},
     "laws": [{"x": "iC", "y": "pp", "model": "line0", "quantity": "slope", "label": T("slope of the ripple against 1/C"),
               "unit": T("V·mF"), "reference": "ripple_slope"}],
     "frame_dt": 8e-4, "stop": {"world_s": B.SHOW}, "quantize": {"scope.s": "u16:col"},
     "readouts": ["t_s", "v_src", "v_out", "i_d", "out_pp"], "overlays": ["voltages"]},
    {"id": "tau", "title": T("The time constant"),
     "goal": T("A square wave from the generator charges and discharges a capacitor through a resistor. Find the time "
               "the capacitor's voltage takes to rise to 63 % of its final value, for each R and C, and compare it "
               "with R·C."),
     "hint": T("read the final value at the end of the rise first; the scope's probe setting, the probes' own "
               "resistance, the generator's load setting and the scope's AC coupling each change what you read: try "
               "them"),
     "preset": "rc", "fixed": {},
     "controls": [{"id": "res", "label": T("Resistor"), "values": ["10k", "100k", "1M"],
                   "labels": [R_LABELS[r] for r in R_VALUES], "sets": {"R": R_VALUES}, "default": "10k"},
                  {"param": "C_rc", "values": C_RC_VALUES, "default": 0.1, "label": T("Capacitor"), "unit": T("µF")},
                  dict(_PROBE), dict(_AFG), dict(_CPL)],
     "time": "axis", "axis": {"label": T("Time since the rising edge"), "unit": T("s"), "measurable": "t_s"},
     "stop": {"frames": "all"}, "quantize": {"scope.s": "u16:col"},
     "instruments": ["clock_rc", "ch2", "ch1", "res", "film"],
     "columns": [{"id": "t", "label": T("t, s"), "from": "clock_rc"},
                 {"id": "V2", "label": T("CH2, V"), "from": "ch2"},
                 {"id": "V1", "label": T("CH1, V"), "from": "ch1"},
                 {"id": "R", "label": T("R, Ω"), "from": "res"},
                 {"id": "C", "label": T("C, µF"), "from": "film"},
                 {"id": "RC", "label": T("R·C, s"), "expr": "R * C * 0.000001"},
                 {"id": "q", "label": T("t / (R·C)"), "expr": "t / (R * C * 0.000001)"}],
     "plot": {"x": "RC", "y": "t", "fit": "line0", "fits": ["line0", "line"]},
     "laws": [{"x": "RC", "y": "t", "model": "line0", "quantity": "slope", "label": T("time to 63 % over R·C"),
               "unit": "", "reference": "tau_slope"}],
     "readouts": ["t_s", "v_c", "V2"]},
]

WORKSHEET = {
    "frp": [
        {"system": "FRP-SOO-2025-base", "programme": T("Russian federal programme, basic level, grades 10–11 (2025)"),
         "grade": 11, "kind": "topic", "part": "ripple", "name": T("“Alternating current…”")},
        {"system": "FRP-SOO-2025-base", "programme": T("Russian federal programme, basic level, grades 10–11 (2025)"),
         "grade": 10, "kind": "demonstration", "part": "ripple", "name": T("“One-way conduction of a diode”")},
    ],
    "goal": T("Find how a diode and a capacitor turn alternating current into a steady voltage, what a multimeter and an "
              "oscilloscope read on it, and how a capacitor charges through a resistor."),
    "bench": [
        T("Part 1: the school's safety transformer Block VC 10/1/9 (230 V to 9 V, 10 VA), a 1N4007 diode, a Nichicon "
          "UPW electrolytic capacitor (47 to 2200 µF), a 1 kΩ load, a Tektronix TDS2002B oscilloscope with two 10X "
          "probes (CH1 on the transformer, CH2 on the output, both against the output's −), and two multimeters of "
          "the same model (a Fluke 87V, true rms, or a Fluke 83V, average responding): one across the transformer, "
          "one across the output."),
        T("Part 2: a function generator Tektronix AFG1022 giving a 0–5 V square wave (its period ten times R·C) "
          "through a resistor (10 kΩ, 100 kΩ or 1 MΩ) to a film capacitor (0.1 or 1 µF); the scope's CH1 on the "
          "generator's output, CH2 on the capacitor, with 10X or 1X probes."),
        T("The benches are shown in their steady state: the scope's screen (10 divisions) is one sweep, the time "
          "counts from its left edge."),
    ],
    "procedure": [
        T("Part 1: read the transformer's rms voltage on multimeter 1 and its peak on CH1 (move the time to a maximum). "
          "Read the output's mean on multimeter 2's DC range and its ripple: the AC range of multimeter 2 and the "
          "scope's Pk-Pk of CH2 (switch CH2 to AC coupling to see the ripple). Do it for each capacitor; plot the "
          "ripple against 1/C. Then compare the two multimeters and the closed form (V_peak − 0.7 V)/(R f C)."),
        T("Part 2: with 10X probes and the generator at High Z, read CH2 at the end of the rise (its final value), "
          "then find the moment CH2 shows 63 % of it; do it for each R and C and plot that time against R·C. Then "
          "change the probes, the generator's load setting and the scope's coupling and see what changes."),
    ],
    "record": [
        T("the table of each part with every reading and its error"),
        T("the plot of the ripple against 1/C and of the 63 % time against R·C, with the fits you chose"),
        T("the ratio of the transformer's peak to its rms voltage, and the output's mean against both"),
        T("your conclusion for each part: what the measurements show, and what the instruments' settings changed"),
    ],
    "record_rows": 12,
    "variants": [
        {"id": "grade11_ac", "grade": 11, "label": T("Grade 11: peak and rms"),
         "steps": ["ripple"], "values": {"ripple": {"C_uF": 470, "mm": "87v", "cpl2": "dc"}},
         "text": {"goal": T("Find the ratio of the peak to the rms value of the transformer's voltage, and the voltage a "
                            "diode and a capacitor give."),
                  "procedure": [T("With the 470 µF capacitor, read the transformer's rms voltage on multimeter 1 and "
                                  "its peak on CH1; read the output's mean on multimeter 2 (DC). Compare the peak with "
                                  "the rms value times √2, and the output with both.")],
                  "record": [T("the readings with their errors"), T("the ratio peak/rms and your conclusion")]}},
        {"id": "grade11_rc", "grade": 11, "label": T("Grade 11: the time constant"),
         "steps": ["tau"], "values": {"tau": {"prb": "x10", "afg": "highz", "cpl": "dc"}},
         "text": {"goal": T("Find how the time a capacitor takes to charge depends on R and C."),
                  "procedure": [T("For each R and C, read the final voltage and the moment CH2 shows 63 % of it; plot "
                                  "that time against R·C.")]}},
    ],
}

#: the Watch's captions' numbers, read off the recordings (tests/test_s32_screens.py checks them against the recordings)
WATCH = {"lamp_ac": {"U": 10.29, "Tmin": 2515, "Tmax": 2586, "L": 62, "m": 12},
         "half_wave": {"U": 4.21, "Tmin": 2099, "Tmax": 2254, "L": 14, "m": 34},
         "smoothed": {"U": 10.54, "Tmin": 2568, "Tmax": 2581, "L": 67, "m": 2, "ipk": 1.15, "pp": 2.01}}

VIZ = {
    "id": "s32_ac_filter",
    "title": T("Alternating current, a diode and a capacitor"),
    "summary": T("The school's AC supply on a lamp, through a diode, a bridge and a smoothing capacitor, and an RC circuit "
                 "on a square wave, all on an oscilloscope and real multimeters: peak and rms, the ripple, the time "
                 "constant, and what the instruments' settings change."),
    "purpose": T("The school laboratory work on a computed bench: assemble the rectifier from its slots, read the "
                 "oscilloscope and the multimeters, fill the table and plot it; the teacher judges the results."),
    "version": "1.0",
    "schema": SCHEMA,
    "simulation": Simulation,
    "audience": "school",
    "section": "electromagnetism",
    "ui": "school",
    "teaser": T("A diode lets the current through one way; a capacitor fills the gaps."),
    "curriculum": [{"system": "FRP-SOO-2025-base", "grade": 10}, {"system": "FRP-SOO-2025-base", "grade": 11},
                   {"system": "AQA-7408", "section": "3.7.5"}],
    # EX4 (I4): the planned id S46 replaced by its world
    "related": ["S28", "s46_oscillating_circuit", "U12", "s26_lamp_circuit", "u45_power_electronics",
                "u46_electrons_in_wire"],
    "recordings": [
        {"id": "lamp_ac", "preset": "lamp_ac", "seconds": 5, "fps": 30, "speed": 0.02, "seed": 1, "poster": 3,
         "quantize": {"scope.s": "u16:col"},
         "captions": [
             {"at": 0.0, "text": T("A 12 V 5 W lamp on the school's transformer: {U:.2f} V rms across it (the nameplate's "
                                   "9 V is for its full load of 1.11 A).", U=WATCH["lamp_ac"]["U"]), "hold": 1.5},
             {"at": 1.6, "text": T("The current reverses a hundred times a second. Each time it passes zero the filament "
                                   "cools a little: from {a:.0f} K to {b:.0f} K.", a=WATCH["lamp_ac"]["Tmax"],
                                   b=WATCH["lamp_ac"]["Tmin"])},
             {"at": 3.2, "text": T("So the lamp flickers at 100 Hz: its light swings by ±{m:.0f} % about its mean, "
                                   "{L:.0f} % of its rated light.", m=WATCH["lamp_ac"]["m"], L=WATCH["lamp_ac"]["L"])}]},
        {"id": "half_wave", "preset": "half_wave", "seconds": 5, "fps": 30, "speed": 0.02, "seed": 1, "poster": 3,
         "quantize": {"scope.s": "u16:col"},
         "captions": [
             {"at": 0.0, "text": T("The same lamp behind a diode: the current flows in one half of each period only, "
                                   "{U:.2f} V on average.", U=WATCH["half_wave"]["U"]), "hold": 1.5},
             {"at": 1.6, "text": T("The filament now cools for a whole half period: from {a:.0f} K to {b:.0f} K.",
                                   a=WATCH["half_wave"]["Tmax"], b=WATCH["half_wave"]["Tmin"])},
             {"at": 3.2, "text": T("It gives {L:.0f} % of its rated light, flickering by ±{m:.0f} % at 50 Hz.",
                                   L=WATCH["half_wave"]["L"], m=WATCH["half_wave"]["m"])}]},
        {"id": "smoothed", "preset": "smoothed", "seconds": 5, "fps": 30, "speed": 0.02, "seed": 1, "poster": 3,
         "quantize": {"scope.s": "u16:col"},
         "captions": [
             {"at": 0.0, "text": T("A bridge of four diodes charges a 1000 µF capacitor twice a period: the lamp gets "
                                   "{U:.2f} V, nearly steady.", U=WATCH["smoothed"]["U"]), "hold": 1.5},
             {"at": 1.6, "text": T("The capacitor recharges in short pulses through the diodes, up to {i:.2f} A; between "
                                   "them it feeds the lamp alone: a ripple of {pp:.2f} V at 100 Hz.",
                                   i=WATCH["smoothed"]["ipk"], pp=WATCH["smoothed"]["pp"])},
             {"at": 3.2, "text": T("The filament stays between {b:.0f} and {a:.0f} K and gives {L:.0f} % of its rated "
                                   "light, flickering by ±{m:.0f} %.", a=WATCH["smoothed"]["Tmax"],
                                   b=WATCH["smoothed"]["Tmin"], L=WATCH["smoothed"]["L"], m=WATCH["smoothed"]["m"])}]},
    ],
    "screens": [
        {"id": "watch", "kind": "watch", "recording": "lamp_ac", "more": ["half_wave", "smoothed"]},
        {"id": "explore", "kind": "explore", "label": T("Filter"), "preset": "filter", "fixed": {},
         "controls": [dict(_SOURCE), dict(_FILTER),
                      {"id": "cap", "label": T("Capacitor"), "values": ["100", "470", "1000"],
                       "labels": [T("{c} µF", c=c) for c in (100, 470, 1000)], "sets": {"C_uF": [100, 470, 1000]},
                       "default": "470"},
                      dict(_LOAD)],
         "acts": "next", "time": "flight", "fps": 25, "speed": 0.02, "stop": {"world_s": B.SHOW},
         "quantize": {"scope.s": "u16:col"}, "overlays": ["voltages"], "traces": 0,
         "readouts": ["t_s", "v_src", "v_out", "out_mean", "out_rms", "out_max", "out_pp", "d_peak", "d_angle", "T_f",
                      "light"]},
        {"id": "lab", "kind": "lab", "instruments": INSTRUMENTS, "steps": STEPS, "worksheet": WORKSHEET},
    ],
}
