# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""U45: a transformer, an inverter's phase switching and soft switching (university; EX3 electricity design
``lfphys/sources/explore_EX3_electricity_2026-11-29_design.md`` §4.1, §6, §7, §9), on Infineon AN201709's published
800 W phase-shifted full bridge, so that its measured soft-switching thresholds check the bench.

What the runs compute (README.md of this folder has the model in full), by the engine's network solver
(``lfphys.theories.approx.circuits``: Kirchhoff's laws, TR-BDF2 with error control, the periodic steady state) with real
parts (``lfphys.theories.models.circuit_devices``: the CoolMOS IPA60R280CFD7 and IPP60R180P7 from their data sheets, the
AN201709 transformer module and resonant inductor, the ETD 39 core in N87) and the bench's parts read for this world
(``engine/parts.py``: the synchronous rectifiers BSC026N08NS5, the output choke on the High Flux 58930A2 core, the gate
network of AN201709's schematic and its driver's edges):

* ``experiment: transformer`` (Explore «Transformer»): the module or the ETD 39 transformer driven by a function
  generator (0.5 V RMS) or the full bridge (±400 V square), at 50 Hz to 100 kHz, the secondary open, on 1 Ω or
  shorted; the periodic steady state; the windings' currents, the core's flux, saturation, the losses.
* ``experiment: lcr`` (Lab part 1): the module's two inductances measured with a generator, a sense resistor and the
  oscilloscope at AN201709's test conditions, from either side, the other winding open or shorted; an ohmmeter.
* ``experiment: inverter`` (Explore «Inverter», Lab part 3): an H-bridge of CFD7 at 400 V with sine–triangle PWM
  (bipolar or unipolar), a dead time, an LC filter and a load, one 50 Hz period; the output's spectrum and distortion.
* ``experiment: psfb`` (Watch; Explore «Soft switching»; Lab part 2): AN201709's converter in its periodic steady
  state with 12 V at the output (the shift found by the bench), each leg's transition at five dead times.

Nothing is hidden and nothing judged; the task sheet's basis is AN201709's own words.
"""

from __future__ import annotations

import math

import numpy as np
from lfviz.errors import Refusal
from lfviz.params import Param, Schema
from lfviz.sim import Simulation as BaseSimulation

from lfphys.i18n import T
from lfphys.theories.models import circuit_devices as CD
from lfphys.theories.models import instruments_electric as M

from .engine import inverter as INV
from .engine import parts as P
from .engine import psfb as F
from .engine import xfmr as X

PHASES = [float(k) for k in range(0, 361, 10)]
T_LCR = 1e-5                                             # the lab bench's period (100 kHz)          # the axis of the transformer's and the inverter's period (°)
LCR_PHASES = [float(k) for k in range(0, 361, 45)]
DEADS_NS = [50.0, 100.0, 200.0, 300.0, 400.0]          # the soft-switching axis: the dead time of the transition (ns)
SS_DEAD = 200e-9                                         # the steady state's dead time on both legs (s)
LOADS = [0.10, 0.24, 0.40, 0.58, 0.75, 0.89, 1.00]      # fractions of 67 A
BRIDGES = {"cfd7_lr": ("cfd7", True), "p7_lr": ("p7", True), "cfd7_none": ("cfd7", False)}
BRIDGE_LABELS = {"cfd7_lr": T("CFD7 with the 21 µH resonant inductor (AN201709)"),
                 "p7_lr": T("P7 with the 21 µH resonant inductor"),
                 "cfd7_none": T("CFD7 without the resonant inductor")}
CORE_LABELS = {"module": T("AN201709's module (measured)"), "etd39": T("ETD 39 in N87, 44 : 2 turns")}
DRIVE_LABELS = {"sine": T("generator, 0.5 V RMS sine"), "sine10": T("generator at its largest, 10 V peak sine"),
                "square": T("full bridge, ±400 V square")}
SECONDARY_LABELS = {"open": T("open-circuit"), "r1": T("1 Ω"), "short": T("shorted")}
MOD_LABELS = {"bipolar": T("bipolar"), "unipolar": T("unipolar")}
#: the zero-voltage criterion (review 2026-12-06 U2): AN201709 §5.1 «ZVS behavior is as usual clearly recognized by the
#: absence of the Miller Plateau in the VGS waveform»; with no drain voltage left where the gate crosses V_GS(th) (the
#: channel's start), C_gd takes no charge from the gate: V_DS ≤ ZVS_CUT there. [error in earlier: V_DS ≤ 4 V (1 % of the
#: bus) read at the gate's command, which counted a drain still at 4–9 V as soft]
ZVS_CUT = 0.0
TELLEGEN_WINDOW = 3e-2                                   # the transitions' Tellegen tolerance (its excess reached 1.44 %
                                                         # at 10 %, 2.6 × another run's; e_on is checked by the ledger)
LEDGER_TOL, LEDGER_FLOOR = 0.1, 0.05e-6                  # the switching MOSFET's energy ledger: 10 % of max(E_diss, 0.05 µJ)

SCHEMA = Schema([
    Param("experiment", T("Experiment"), "select", "psfb",
          options=[("transformer", T("a transformer on a source")), ("lcr", T("the module's inductances measured")),
                   ("inverter", T("an inverter at 50 Hz")), ("psfb", T("AN201709's phase-shifted full bridge"))],
          help=T("Which bench of this world runs.")),
    Param("core", T("Transformer"), "select", "module", options=list(CORE_LABELS.items())),
    Param("f_hz", T("Frequency"), "float", 100e3, unit=T("Hz"), min=50.0, max=100e3),
    Param("drive", T("Source"), "select", "sine", options=list(DRIVE_LABELS.items())),
    Param("secondary", T("Secondary"), "select", "open", options=list(SECONDARY_LABELS.items())),
    Param("side", T("Winding driven"), "select", "primary",
          options=[("primary", T("primary, terminals 2–10")), ("secondary", T("secondary, terminals 11–15"))]),
    Param("other", T("Other winding"), "select", "open", options=[("open", T("open-circuit")), ("short", T("shorted"))]),
    Param("modulation", T("Modulation"), "select", "bipolar", options=list(MOD_LABELS.items())),
    Param("m_a", T("Modulation index"), "float", 0.8, min=0.1, max=1.0),
    Param("dead_ns", T("Dead time"), "float", 300.0, unit=T("ns"), min=0.0, max=3200.0,
          help=T("The time between one switch of a leg turning off and the other turning on.")),
    Param("f_sw_khz", T("Switching frequency"), "float", 10.0, unit=T("kHz"), min=5.0, max=50.0),
    Param("load", T("Load"), "float", 1.0, unit=T("× 67 A"), min=0.05, max=1.0,
          help=T("The output current as a fraction of the converter's 67 A.")),
    Param("bridge", T("Bridge"), "select", "cfd7_lr", options=list(BRIDGE_LABELS.items())),
], presets={
    "transformer": {"label": T("A transformer on a source"),
                    "params": {"experiment": "transformer", "core": "module", "f_hz": 100e3, "drive": "sine",
                               "secondary": "open"}},
    "lcr": {"label": T("The module's inductances at 100 kHz, 0.5 V RMS"),
            "params": {"experiment": "lcr", "side": "primary", "other": "open"}},
    "inverter": {"label": T("An H-bridge inverter at 50 Hz"),
                 "params": {"experiment": "inverter", "modulation": "bipolar", "m_a": 0.8, "dead_ns": 300.0,
                            "f_sw_khz": 10.0}},
    "psfb": {"label": T("AN201709's converter at full load"),
             "params": {"experiment": "psfb", "load": 1.0, "bridge": "cfd7_lr"}},
})

MEASURABLES = [
    # transformer
    {"id": "phase", "label": T("Phase of the period"), "unit": "°"},
    {"id": "v1", "label": T("Primary voltage"), "unit": T("V")},
    {"id": "i1", "label": T("Primary current"), "unit": T("A")},
    {"id": "v2", "label": T("Secondary voltage"), "unit": T("V")},
    {"id": "i2", "label": T("Secondary current"), "unit": T("A")},
    {"id": "i_m", "label": T("Magnetising current (referred to the primary)"), "unit": T("A")},
    {"id": "b_mt", "label": T("Flux density in the core"), "unit": T("mT")},
    {"id": "b_peak", "label": T("Peak flux density of the period"), "unit": T("mT")},
    {"id": "p_core", "label": T("Core loss (iGSE)"), "unit": T("W")},
    {"id": "p_cu", "label": T("Winding loss"), "unit": T("W")},
    {"id": "i1_peak", "label": T("Peak primary current of the period"), "unit": T("A")},
    # lab part 1
    {"id": "f_khz", "label": T("Frequency"), "unit": T("kHz")},
    {"id": "v_w", "label": T("Winding's voltage, CH1 − CH2 (RMS)"), "unit": T("mV"), "sigma": "v_w_err"},
    {"id": "v_w_err", "label": T("Its error (the scope's ±3 % gain and its 8 bits)"), "unit": T("mV")},
    {"id": "v_s", "label": T("Sense resistor's voltage, CH2 (RMS)"), "unit": T("mV"), "sigma": "v_s_err"},
    {"id": "v_s_err", "label": T("Its error (the scope's ±3 % gain and its 8 bits)"), "unit": T("mV")},
    {"id": "delay", "label": T("Delay from CH1 − CH2 to CH2"), "unit": T("ns"), "sigma": "delay_err"},
    {"id": "delay_err", "label": T("Its error (one sample)"), "unit": T("ns")},
    {"id": "r_ohm", "label": T("Ohmmeter on the winding (DC)"), "unit": "Ω", "sigma": "r_ohm_err"},
    {"id": "r_ohm_err", "label": T("Ohmmeter's accuracy"), "unit": "Ω"},
    # inverter
    {"id": "v_out", "label": T("Output voltage (after the filter)"), "unit": T("V")},
    {"id": "v_bridge", "label": T("Bridge's output voltage (before the filter)"), "unit": T("V")},
    {"id": "i_l", "label": T("Filter inductor's current"), "unit": T("A")},
    {"id": "v1_amp", "label": T("Output's fundamental, amplitude"), "unit": T("V")},
    {"id": "v1_ideal", "label": T("m_a × 400 V × the filter's gain"), "unit": T("V")},
    {"id": "thd", "label": T("Output's total harmonic distortion (to the 40th)"), "unit": "%"},
    {"id": "v3_amp", "label": T("Third harmonic, amplitude"), "unit": T("V")},
    {"id": "v5_amp", "label": T("Fifth harmonic, amplitude"), "unit": T("V")},
    {"id": "dead_set", "label": T("Dead time set"), "unit": T("µs")},
    {"id": "i_through", "label": T("Largest current through both switches of a leg at once"), "unit": T("A")},
    {"id": "q_through", "label": T("Charge through both switches of a leg at once in one commutation"), "unit": T("nC")},
    # psfb
    {"id": "dead", "label": T("Dead time of the transition"), "unit": T("ns")},
    {"id": "load_pct", "label": T("Load"), "unit": "%"},
    {"id": "i_out", "label": T("Output current"), "unit": T("A")},
    {"id": "shift_us", "label": T("Phase shift between the legs"), "unit": T("µs")},
    {"id": "i_lead", "label": T("Primary current at the leading leg's turn-off"), "unit": T("A")},
    {"id": "i_lag", "label": T("Primary current at the lagging leg's turn-off"), "unit": T("A")},
    {"id": "vds_lead", "label": T("Leading leg (B): V_DS at its gate's turn-on"), "unit": T("V")},
    {"id": "vds_lag", "label": T("Lagging leg (D): V_DS at its gate's turn-on"), "unit": T("V")},
    {"id": "vmin_lead", "label": T("Leading leg: lowest V_DS before the turn-on"), "unit": T("V")},
    {"id": "vmin_lag", "label": T("Lagging leg: lowest V_DS before the turn-on"), "unit": T("V")},
    {"id": "vth_lead", "label": T("Leading leg (B): V_DS where its gate crosses V_GS(th)"), "unit": T("V")},
    {"id": "vth_lag", "label": T("Lagging leg (D): V_DS where its gate crosses V_GS(th)"), "unit": T("V")},
    {"id": "qm_lead", "label": T("Leading leg: Miller charge left at the threshold, Q_gd(V_DS) − Q_gd(0)"), "unit": T("nC")},
    {"id": "qm_lag", "label": T("Lagging leg: Miller charge left at the threshold, Q_gd(V_DS) − Q_gd(0)"), "unit": T("nC")},
    {"id": "i_lead2", "label": T("Primary current at the leading leg's other turn-off (B)"), "unit": T("A")},
    {"id": "vds_lead2", "label": T("Leading leg's other transition (A): V_DS at its gate's turn-on"), "unit": T("V")},
    {"id": "vth_lead2", "label": T("Leading leg's other transition (A): V_DS where its gate crosses V_GS(th)"), "unit": T("V")},
    {"id": "qm_lead2", "label": T("Leading leg's other transition: Miller charge left at the threshold, Q_gd(V_DS) − Q_gd(0)"), "unit": T("nC")},
    {"id": "e_lead2", "label": T("Leading leg's other transition: turn-on loss in A's channel"), "unit": T("µJ")},
    {"id": "i_lag2", "label": T("Primary current at the lagging leg's other turn-off (D)"), "unit": T("A")},
    {"id": "vds_lag2", "label": T("Lagging leg's other transition (C): V_DS at its gate's turn-on"), "unit": T("V")},
    {"id": "vth_lag2", "label": T("Lagging leg's other transition (C): V_DS where its gate crosses V_GS(th)"), "unit": T("V")},
    {"id": "qm_lag2", "label": T("Lagging leg's other transition: Miller charge left at the threshold, Q_gd(V_DS) − Q_gd(0)"), "unit": T("nC")},
    {"id": "e_lag2", "label": T("Lagging leg's other transition: turn-on loss in C's channel"), "unit": T("µJ")},
    {"id": "valley_lead", "label": T("Leading leg: V_DS at the valley of its free swing"), "unit": T("V")},
    {"id": "tvalley_lead", "label": T("Leading leg: time from the turn-off to the valley"), "unit": T("ns")},
    {"id": "valley_lag", "label": T("Lagging leg: V_DS at the valley of its free swing"), "unit": T("V")},
    {"id": "tvalley_lag", "label": T("Lagging leg: time from the turn-off to the valley"), "unit": T("ns")},
    {"id": "e_lead", "label": T("Leading leg: turn-on loss in B's channel"), "unit": T("µJ")},
    {"id": "e_lag", "label": T("Lagging leg: turn-on loss in D's channel"), "unit": T("µJ")},
    {"id": "e_lead_1x", "label": T("Leading leg: turn-on loss read through a 1X probe (6 MHz)"), "unit": T("µJ")},
    {"id": "e_lead_10x", "label": T("Leading leg: turn-on loss read through a 10X probe (60 MHz)"), "unit": T("µJ")},
    {"id": "qrr_lead", "label": T("Charge through B's body diode in the dead time"), "unit": T("nC")},
    {"id": "efficiency", "label": T("Efficiency, output ÷ input power"), "unit": "%"},
]
_IDS = {
    "transformer": ["phase", "v1", "i1", "v2", "i2", "i_m", "b_mt", "b_peak", "p_core", "p_cu", "i1_peak"],
    "lcr": ["phase", "f_khz", "v_w", "v_w_err", "v_s", "v_s_err", "delay", "delay_err", "r_ohm", "r_ohm_err"],
    "inverter": ["phase", "v_out", "v_bridge", "i_l", "v1_amp", "v1_ideal", "thd", "v3_amp", "v5_amp", "dead_set",
                 "i_through", "q_through"],
    "psfb": ["dead", "load_pct", "i_out", "shift_us", "i_lead", "i_lag", "vds_lead", "vds_lag", "vmin_lead", "vmin_lag",
             "vth_lead", "vth_lag", "qm_lead", "qm_lag", "valley_lead", "tvalley_lead", "valley_lag", "tvalley_lag",
             "i_lag2", "vds_lag2", "vth_lag2", "qm_lag2", "e_lag2", "i_lead2", "vds_lead2", "vth_lead2", "qm_lead2",
             "e_lead2",
             "e_lead", "e_lag", "e_lead_1x", "e_lead_10x", "qrr_lead", "efficiency"],
}


def _r(x, digits: int = 7):
    """A number for a frame's JSON, to ``digits`` significant digits (None and non-finite stay None)."""
    if x is None:
        return None
    x = float(x)
    if not math.isfinite(x):
        return None
    return 0.0 if x == 0.0 else float(f"{x:.{digits}g}")


PSFB_NETLIST = {"VB": ["bus", "0"], "CB": ["bus", "0"], "QA": ["bus", "gA", "a"], "QB": ["a", "gB", "0"],
                "QC": ["bus", "gC", "c"], "QD": ["c", "gD", "0"], "GA": ["gA", "a"], "GB": ["gB", "0"],
                "GC": ["gC", "c"], "GD": ["gD", "0"], "TX": ["a", "r", "s1", "ct"], "TX.s2": ["ct", "s2"],
                "LR": ["r", "c"], "D2": ["r", "bus"], "D3": ["0", "r"],
                "SR1": ["s1", "0"], "SR2": ["s2", "0"], "LO": ["ct", "o"], "CO": ["o", "0"], "RL": ["o", "0"]}


def psfb_netlist(lr: bool) -> dict:
    """The drawn netlist of the converter: with the resonant inductor the clamp node r (AN201709's terminal 2), without
    it r is the lagging leg's midpoint c (terminals 1–2 shorted)."""
    if lr:
        return dict(PSFB_NETLIST)
    nl = {k: [("c" if n == "r" else n) for n in v] for k, v in PSFB_NETLIST.items() if k != "LR"}
    return nl


def _measurables(kind):
    return [m for m in MEASURABLES if m["id"] in _IDS[kind]]


class Simulation(BaseSimulation):
    default_speed = 1e-6
    speed_range = (1e-9, 1.0)

    @classmethod
    def check_params(cls, params):
        kind = params.get("experiment", "psfb")
        if kind == "transformer" and params.get("core") == "module" and params.get("drive") == "square" \
                and float(params.get("f_hz", 1e5)) < 1e5 - 1e-6:
            f = float(params["f_hz"])
            ratio = 1e5 / f
            raise Refusal(T("The module's core is not published, so its saturation cannot be computed: ±400 V at "
                            "{f:g} Hz puts {r:g} times the volt-seconds of its 100 kHz operation on it, "
                            "{vs:.3g} V·s per half period against 2 mV·s (its magnetising current would ramp to "
                            "{i:.3g} A on the measured 2.1 mH)", f=f, r=ratio, vs=400.0 / (2 * f),
                            i=400.0 / (2 * f) / (2 * 2.1e-3)),
                          T("take the ETD 39 transformer, whose N87 core saturates by its measured curve, or 100 kHz"))
        if kind == "transformer" and params.get("core") == "module" and params.get("drive") == "square" \
                and params.get("secondary") == "open":
            m = CD.AN201709_MODULE
            i_m = 400.0 * (0.25 / 1e5) / m["L_m"]
            raise Refusal(T("Not run: with the secondary open only the scope's probe (17 pF) loads it, and the module's "
                            "measured leakage rings with that capacitance through every half period; the engine's "
                            "transient then takes some 4·10⁴ steps per microsecond (measured: 0.4 µs of the period in a "
                            "minute). The magnetising current it would show follows from the module's 2.1 mH: ±400 V for "
                            "a quarter period, ±{i:.3g} A peak", i=i_m),
                          T("take the 1 Ω load, the short, or the generator"))
        if kind == "transformer" and params.get("core") == "etd39" and params.get("drive") == "square" \
                and float(params.get("f_hz", 1e5)) < 1e5 - 1e-6:
            f = float(params["f_hz"])
            tr = CD.etd39_transformer(44, 2)
            Ae, B_end, N = tr.core.shape.Ae, tr.core.B_end, tr.N[0]
            dB = 400.0 / (2 * f) / (N * Ae)                     # the flux density's swing a half period asks for (T)
            t_sat = 2 * B_end * N * Ae / 400.0                  # the time from −B_end to +B_end at 400 V
            r = tr.R[0] + tr.R[1] * (N / tr.N[1]) ** 2 + X.R_BRIDGE
            raise Refusal(T("±400 V for half a period at {f:g} Hz asks the ETD 39's core for a swing of {db:.3g} T, {k:.3g} "
                            "times the 2 × {be:.0f} mT its N87 curve holds: the core saturates {ts:.3g} µs into each half "
                            "period of {th:.4g} µs, and then only the windings' and the bridge's {r:.3g} Ω limit the "
                            "current, to about {i:.3g} A. Not run: the engine's transient does not get through this "
                            "saturation in reasonable time (measured: no progress past 7 µs in 5 minutes at 10 kHz; no "
                            "convergence at 50 Hz)", f=f, db=dB, k=dB / (2 * B_end), be=B_end * 1e3, ts=t_sat * 1e6,
                            th=1e6 / (2 * f), r=r, i=400.0 / r),
                          T("at 100 kHz the swing is within the curve; or take the generator"))
        if kind == "transformer" and params.get("core") == "etd39" and params.get("drive") == "square" \
                and params.get("secondary") == "short":
            r = sum(CD.etd39_transformer(44, 2).R[k] * (44.0 / 2.0) ** (2 * k) for k in range(2))
            raise Refusal(T("With the secondary shorted only the leakage inductance limits the current, and the ETD 39 "
                            "transformer's leakage is not given (it depends on how the windings are wound): without it "
                            "±400 V would drive {i:.3g} A through the windings' resistance alone ({r:.3g} Ω seen from "
                            "the primary with the bridge's 0.474 Ω)", i=400.0 / (r + X.R_BRIDGE), r=r + X.R_BRIDGE),
                          T("take the 1 Ω load, the generator, or the module, whose leakage is measured"))
        if kind == "inverter" and float(params.get("dead_ns", 0.0)) * 1e-9 * float(params.get("f_sw_khz", 10.0)) * 1e3 > 0.1:
            raise Refusal(T("A dead time of {d:g} ns is more than a tenth of the switching period"),
                          T("shorten the dead time or lower the switching frequency"))

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        self.params = dict(params)
        self.kind = self.params.get("experiment", "psfb")
        self.axis = False
        self.k_shown = -1
        self.checks_done = False
        if self.kind == "transformer":
            self._init_transformer()
        elif self.kind == "lcr":
            self._init_lcr()
        elif self.kind == "inverter":
            self._init_inverter()
        else:
            self._init_psfb()

    def engine_modules(self):
        return ["theories.approx.circuits", "theories.models.circuit_devices", "theories.models.instruments_electric",
                "core.data:ferrite_n87"]

    # ======================================================================================== the transformer
    def _init_transformer(self):
        p = self.params
        self.f = float(p["f_hz"])
        self.default_speed = 1.0 / self.f / 8.0          # a period in 8 s when recorded in time
        self.b = X.Bench(p["core"], self.f, p["drive"], p["secondary"])
        try:
            ch = self.b.run()
        except RuntimeError as e:
            raise Refusal(T("The engine's transient did not converge: {e}", e=str(e)),
                          T("a solver limit, recorded for the engine"))
        b = self.b
        t = np.asarray(ch["t"]) - b.t0
        n = X.SAMPLES
        sl = slice(-n - 1, None)                         # the last period, both ends
        self.tt = t[sl] - t[sl][0]
        tr = b.tr
        I = np.asarray(ch["i"]["TX"])
        W = len(tr.N)
        self.v1 = np.asarray(ch["v"]["p"])[sl]
        self.i1 = I[sl, 0]
        self.v2 = np.asarray(ch["v"]["s"])[sl]
        self.i2 = -I[sl, 2]                              # the current out of the secondary's dotted end into the load
        self.i_b2 = I[sl, -1]                            # into the secondary's other end (the module's 15, the ETD's b2)
        iv = lambda n: np.asarray(ch["i"][n])[sl]
        self.i_p1 = iv("P1") + iv("P1.C")
        self.i_p2 = iv("P2") + iv("P2.C")
        self.i_rl = iv("RL") if "RL" in ch["i"] else None
        self.i_g = iv("G")
        self.phi = ch["x"][sl, b.c.node("TX.phi")]
        Ae = tr.core.shape.Ae if tr.core is not None else None
        self.B = None if Ae is None else self.phi / Ae
        F_, _ = np.vectorize(lambda ph: tr.mmf(ph))(self.phi)
        self.im = F_ / tr.N[0]
        self.p_core = tr.core_loss(self.tt, self.phi) if tr.core is not None else None
        xi = ch["x"][sl]
        cur = [xi[:, b.c.node(f"TX.i{k + 1}")] for k in range(W)]
        self.p_cu = float(sum(tr.R[k] * np.trapezoid(cur[k] ** 2, self.tt) / self.tt[-1] for k in range(W)))
        self.events = [e for e in ch["events"]]

    def _transformer_header(self):
        p = self.params
        tr = self.b.tr
        appr = [
            T("lumped windings: the transformer far smaller than a wavelength at 100 kHz"),
            T("the module: the measured magnetising and leakage inductances and DCR (AN201709 §3.3.1), its leakage put "
              "on the primary, its core unknown (no saturation, no core loss computed for it)"),
            T("the ETD 39: the N87 mean magnetisation curve at 25 °C (no hysteresis loop: the loop's area is the core "
              "loss, computed after the run by the iGSE from the flux waveform and not fed back), no leakage (the "
              "winding arrangement is not given), the windings' resistance at DC (no skin or proximity effect)"),
            T("the bridge's ±400 V as an ideal square behind two CFD7 channels (0.474 Ω): its 100 ns transitions are "
              "Explore «Soft switching»'s"),
            T("the 1 Ω load and the short ideal; the scope's 10X probes (10 MΩ ∥ 17 pF) on both windings"),
        ]
        h = {"title": T("{core} on the {drive}, {f:g} Hz, secondary {sec}", core=CORE_LABELS[p["core"]],
                        drive=DRIVE_LABELS[p["drive"]], f=self.f, sec=SECONDARY_LABELS[p["secondary"]]),
             "text": T("A transformer driven at its primary; the run is its periodic steady state (the engine's shooting "
                       "method), so the flux carries no offset. Faraday's law sets the flux by the volt-seconds on a "
                       "turn: the lower the frequency, the larger the swing, until a ferrite core saturates."),
             "mode": "transformer",
             "circuit": {"netlist": {"G": ["p", "0"], "TX": ["p", "0", "s", "0"], "P1": ["p", "0"], "P2": ["s", "0"],
                                     **({"RL": ["s", "0"]} if p["secondary"] != "open" else {})},
                         "slots": {"secondary": p["secondary"], "core": p["core"]}, "probes": {"CH1": "p", "CH2": "s"}},
             "xfmr": {"N": list(tr.N), "R": list(tr.R), "L_m": tr.L_m, "Ls": list(tr.Ls), "f": self.f,
                      "Ae": tr.core.shape.Ae if tr.core is not None else None,
                      "B_end": tr.core.B_end if tr.core is not None else None, "period": 1.0 / self.f},
             "measurables": _measurables("transformer"), "units": {"t": "°"}, "actions": [], "approximations": appr}
        rows = np.column_stack([self.tt, self.v1, self.v2, self.i1, self.im,
                                self.B if self.B is not None else np.zeros_like(self.tt)]).astype(np.float32)
        return h, {"trace": rows.ravel()}

    def _transformer_checks(self):
        b, tr = self.b, self.b.tr
        self._check("tellegen", T("power balance (Tellegen)"), b.trn.tellegen, None, "", 1e-9,
                    T("the largest |Σp| over the run's largest |p| (the solver's own measure)"),
                    ok=b.trn.tellegen <= 1e-9)
        res = b.periodic["residual"]
        if b.periodic["how"] == "shooting":
            self._check("periodic", T("periodic steady state: the state's change over a period"), res, None, "", 1e-6,
                        T("the engine's shooting method: max |x(T) − x(0)| over each unknown's scale"), ok=res <= 1e-6)
        else:
            self._check("periodic", T("periodic steady state: the state's change over a period"), res, None, "", 1e-3,
                        T("the core saturates deeply, so the shooting method's Newton does not converge: {n:d} periods "
                          "run from rest, the last against the one before (max |Δx| over each unknown's scale); "
                          "tolerance 10⁻³", n=b.periodic["periods"]), ok=res <= 1e-3)
        # Faraday's law over the half period: ΔΦ = ∫(v₁ − R₁i₁ − L_σ di₁/dt)/N₁ dt (the trapezoid on the samples)
        t = self.tt
        h = len(t) // 2
        L1 = tr.Ls[0]
        e = self.v1 - tr.R[0] * self.i1
        dphi_v = (np.trapezoid(e[:h + 1], t[:h + 1]) - L1 * (self.i1[h] - self.i1[0])) / tr.N[0]
        dphi = self.phi[h] - self.phi[0]
        scale = max(abs(self.phi).max(), 1e-30)
        self._check("faraday", T("Faraday's law: the flux's change over half a period"), dphi, dphi_v, T("Wb"),
                    float(2e-3 * scale / max(abs(dphi_v), 1e-30)),
                    T("against the volt-seconds on the primary less its resistance's and leakage's drops, over N₁ "
                      "(the trapezoid on {n:d} samples: tolerance 0.2 % of the flux's peak)", n=h + 1))
        if self.p_core is not None:
            bh = float((self.B.max() - self.B.min()) / 2)
            self._check("core_loss", T("core loss by the iGSE (N87, ETD 39)"), self.p_core, None, T("W"), None,
                        T("the improved generalised Steinmetz equation over the period's flux waveform with N87's local "
                          "Steinmetz parameters at {f:g} Hz and B̂ = {b:.0f} mT (an estimate: the material's curves at "
                          "100 °C scaled to 25 °C; outside the drawn 25–200 mT or 25 kHz–1 MHz it is extrapolated)",
                          f=self.f, b=bh * 1e3), info=True)

    def _transformer_frame(self, z):
        k = int(round(z / 360.0 * (len(self.tt) - 1)))
        k = min(max(k, 0), len(self.tt) - 1)
        b = self.b
        ch = b.ch
        meas = {"phase": _r(z, 6), "v1": _r(self.v1[k]), "i1": _r(self.i1[k]), "v2": _r(self.v2[k]),
                "i2": _r(self.i2[k]), "i_m": _r(self.im[k]),
                "b_mt": _r(self.B[k] * 1e3) if self.B is not None else None,
                "b_peak": _r(float(np.abs(self.B).max()) * 1e3) if self.B is not None else None,
                "p_core": _r(self.p_core), "p_cu": _r(self.p_cu), "i1_peak": _r(float(np.abs(self.i1).max()))}
        i = {"G": _r(self.i_g[k], 9), "TX.a1": _r(self.i1[k], 9), "TX.b1": _r(-self.i1[k], 9),
             "TX.a2": _r(-self.i2[k], 9), "TX.b2": _r(self.i_b2[k], 9), "P1": _r(self.i_p1[k], 9),
             "P2": _r(self.i_p2[k], 9)}
        if self.i_rl is not None:
            i["RL"] = _r(self.i_rl[k], 9)
        v = {"p": _r(self.v1[k], 9), "s": _r(self.v2[k], 9), "0": 0.0}
        meta = {"circuit": {"i": i, "v": v, "t": float(self.tt[k])}, "k": k,
                "meas": {a: c for a, c in meas.items() if c is not None}}
        return meta, {}

    # ======================================================================================== lab part 1
    def _init_lcr(self):
        p = self.params
        self.b = X.LCRBench(p["side"], p["other"])
        try:
            self.b.run()
        except RuntimeError as e:
            raise Refusal(T("The engine's transient did not converge: {e}", e=str(e)),
                          T("a solver limit, recorded for the engine"))
        self.rd = self.b.readings()
        tr = self.b.tr
        r_dc = tr.R[0] if p["side"] == "primary" else tr.R[1] + tr.R[2]
        mm = M.Multimeter("fluke_87v")
        self.ohm = mm.read_ohms(r_dc * 1e-3, 1e-3, range=600.0)
        self.r_dc = r_dc
        ch = self.b.ch
        t = np.asarray(ch["t"]) - self.b.t0
        self.tt = t
        self.vw = np.asarray(ch["v"]["w"]) - np.asarray(ch["v"]["m"])
        self.vs = np.asarray(ch["v"]["m"])

    def _lcr_header(self):
        p = self.params
        appr = [T("the generator: its 50 Ω and its amplitude set for a high-impedance load (EMF 0.5 V RMS); the sense "
                  "resistor 10 Ω exact (no resistor data read); the scope's probes 10 MΩ ∥ 17 pF; its readings with its "
                  "±3 % gain, its 8 bits at the most sensitive volts/division that holds each trace, one sample of time "
                  "resolution (the record's 2500 points at 2.5 µs/div); its noise not modelled"),
                T("the module as measured (AN201709 §3.3.1): its leakage on the primary, its DCR at the maxima printed; "
                  "the printed 280 mΩ is that of terminals 1–10 (the resonant inductor and the primary in series), all "
                  "of it put on the primary 2–10 since the split is not printed: the ohmmeter's reading on 2–10 is an "
                  "upper bound")]
        h = {"title": T("The module's inductance: the {side} driven, the other winding {other}",
                        side={"primary": T("primary"), "secondary": T("secondary")}[p["side"]],
                        other={"open": T("open-circuit"), "short": T("shorted")}[p["other"]]),
             "text": T("A function generator drives one winding of AN201709's transformer module at 100 kHz, 0.5 V RMS, "
                       "through a 10 Ω sense resistor; the oscilloscope shows the winding's voltage and the sense "
                       "voltage. Z = V/I and the phase φ between them give L = Z·sin φ/(2πf)."),
             "mode": "lcr", "lcr": {"f": X.LCRBench.F, "shunt": X.SHUNT, "r_dc": self.r_dc},
             "circuit": {"netlist": {"G": ["w", "0"], "TX": ["w", "m", "x", "0"], "RS": ["m", "0"], "P1": ["w", "0"],
                                     "P2": ["m", "0"], "P3": ["x", "0"],
                                     **({"RX": ["x", "0"]} if p["other"] == "short" else {})},
                         "slots": {"side": p["side"], "other": p["other"]}, "probes": {"CH1": "w", "CH2": "m"}},
             "measurables": _measurables("lcr"), "units": {"t": "°"}, "actions": [], "approximations": appr}
        rows = np.column_stack([self.tt, self.vw, self.vs]).astype(np.float32)
        return h, {"trace": rows.ravel()}

    def _lcr_checks(self):
        b = self.b
        self._check("tellegen", T("power balance (Tellegen)"), b.trn.tellegen, None, "", 1e-9,
                    T("the largest |Σp| over the run's largest |p| (the solver's own measure)"),
                    ok=b.trn.tellegen <= 1e-9)
        tr = b.tr
        w = 2 * math.pi * X.LCRBench.F
        n = tr.N[0] / (tr.N[1] + tr.N[2])          # the primary against the whole secondary 11–15: 22 : 2
        r2 = tr.R[1] + tr.R[2] + (1e-6 if self.params["other"] == "short" else 0.0)
        if self.params["side"] == "primary":
            L = tr.L_m + tr.Ls[0] if self.params["other"] == "open" else tr.Ls[0]
            R = tr.R[0] + (0.0 if self.params["other"] == "open" else r2 * n * n)
        else:
            L = (tr.L_m + tr.Ls[0]) / n ** 2 if self.params["other"] == "open" else tr.Ls[0] / n ** 2
            R = tr.R[1] + tr.R[2] + (0.0 if self.params["other"] == "open" else (tr.R[0] + 1e-6) / n ** 2)
        Z = complex(R, w * L)
        if self.params["other"] == "open":
            # the other winding's probe (10 MΩ ∥ 17 pF) seen through the turns ratio
            pr = M.INSTRUMENTS["tek_p2220"]["data"][10]
            k = (1.0 / n) if self.params["side"] == "primary" else n
            Z = 1.0 / (1.0 / Z + (1.0 / pr["R"] + 1j * w * pr["C"]) * k * k)
        # the run's own winding voltage and current (not the scope's readings, which carry its gain and its 8 bits),
        # their 100 kHz components over the last two periods by projection on cos and sin
        ch = self.b.ch
        t = self.tt
        k = t >= t[-1] - 2 * T_LCR - 1e-15
        vw = (np.asarray(ch["v"]["w"]) - np.asarray(ch["v"]["m"]))[k]
        im = (np.asarray(ch["v"]["m"]) / X.SHUNT)[k]
        e = np.exp(-1j * w * t[k])
        z_run = abs(np.mean(vw * e) / np.mean(im * e))
        self._check("impedance", T("winding's |Z| from the run's voltage and current at 100 kHz"), z_run, abs(Z), "Ω",
                    0.01,
                    T("the 100 kHz components of the winding's voltage and the sense current over the last two periods, "
                      "against |R + jωL| of the module's printed values seen from this winding ({l:.4g} H, {r:.4g} Ω), "
                      "an open other winding's probe (10 MΩ ∥ 17 pF) through the turns ratio beside it, the sense "
                      "probe's current left out (10⁻⁴); tolerance 1 %", l=L, r=R))

    def _lcr_frame(self, z):
        rd = self.rd
        g = rd["gain_err"]
        meas = {"phase": _r(z, 6), "f_khz": 100.0,
                "v_w": _r(rd["V_w"] * 1e3, 5), "v_w_err": _r(rd["V_w_err"] * 1e3, 3),
                "v_s": _r(rd["V_s"] * 1e3, 5), "v_s_err": _r(rd["V_s_err"] * 1e3, 3),
                "delay": _r(rd["delay"] * 1e9, 5), "delay_err": _r(rd["dt_sample"] * 1e9, 3),
                "r_ohm": self.ohm.shown, "r_ohm_err": _r(self.ohm.err_high, 3)}
        ch = self.b.ch
        n = len(self.tt)
        T_ = 1.0 / X.LCRBench.F
        k = int(np.argmin(np.abs(self.tt - (self.tt[-1] - T_ + z / 360.0 * T_))))   # the last period's phase
        I = np.asarray(ch["i"]["TX"])[k]
        cur = lambda nm: float(np.asarray(ch["i"][nm])[k])
        side = self.params["side"]
        # the module's terminals as the bench wired them: the primary driven (w, m, x, ct, ct, 0) or the secondary
        # driven (x, 0, w, ct, ct, m); the drawing's TX.a1/b1 is the driven winding, a2/b2 the other
        if side == "primary":
            pins = {"TX.a1": I[0], "TX.b1": I[1], "TX.a2": I[2], "TX.b2": I[5]}
        else:
            pins = {"TX.a1": I[2], "TX.b1": I[5], "TX.a2": I[0], "TX.b2": I[1]}
        i = {kk: _r(vv, 9) for kk, vv in pins.items()}
        i.update({"G": _r(cur("G"), 9), "RS": _r(cur("RS"), 9), "P1": _r(cur("P1") + cur("P1.C"), 9),
                  "P2": _r(cur("P2") + cur("P2.C"), 9), "P3": _r(cur("P3") + cur("P3.C"), 9)})
        if self.params["other"] == "short":
            i["RX"] = _r(cur("RX"), 9)
        v = {nm: _r(float(np.asarray(ch["v"][nm])[k]), 9) for nm in ("w", "m", "x")}
        v["0"] = 0.0
        meta = {"circuit": {"i": i, "v": v, "t": float(self.tt[k])},
                "meas": {a: c for a, c in meas.items() if c is not None}}
        return meta, {}

    # ======================================================================================== the inverter
    def _init_inverter(self):
        p = self.params
        self.dead = float(p["dead_ns"]) * 1e-9
        self.f_sw = float(p["f_sw_khz"]) * 1e3
        self.b = INV.Bench(p["modulation"], float(p["m_a"]), self.dead, self.f_sw)
        b = self.b
        t0, t1 = INV.T_START, INV.T_OUT
        n = 2500                                         # the scope's record over the period (8 µs a sample)
        self.ts = np.round(np.linspace(0.0, t1, n + 1), 15)
        # a zoom on leg A's first turn-off after the sine's peak (5 ms), from 1.5 µs before to 2.5 µs after, every 4 ns:
        # the dead time's commutation through the body diode
        ga = b.gates["A"]
        e0 = float(ga.t[(ga.t > 0.25 * INV.T_OUT) & ~ga.on][0])
        self.zt = np.round(e0 + np.arange(-1.5e-6, 2.5e-6 + 1e-12, 4e-9), 15)
        tp = P.merge_times(b.corners(t0, t1), self.ts[1:], self.zt, [0.0])
        try:
            tr = b.c.transient(t1, t0=t0, start=b.initial(), reltol=1e-3, error_norm="states", t_points=tp)
            # advanced 1 ms at a time: one continuous run of the unipolar bench reported one sample (at a gate's
            # corner, −0.62 ms) whose power balance was the whole run's largest power (the engine's bookkeeping at a
            # landing point; an engine item for STATUS); advanced in pieces, the same sample balances to 10⁻⁹
            parts = [tr.advance(min(t1, t0 + k * 1e-3)) for k in range(1, int(math.ceil((t1 - t0) / 1e-3)) + 1)]
            ch = {"t": np.concatenate([p["t"] for p in parts]),
                  "x": np.concatenate([np.asarray(p["x"]).reshape(len(p["t"]), -1) for p in parts]),
                  "v": {k: np.concatenate([np.asarray(p["v"][k]) for p in parts]) for k in parts[0]["v"]},
                  "i": {k: np.concatenate([np.asarray(p["i"][k]) for p in parts]) for k in parts[0]["i"]},
                  "tellegen": np.concatenate([np.asarray(p["tellegen"]) for p in parts])}
        except RuntimeError as e:
            raise Refusal(T("The engine's transient did not converge: {e}", e=str(e)),
                          T("a solver limit, recorded for the engine"))
        self.trn, self.ch = tr, ch
        t = np.asarray(ch["t"])
        def at(arr, ts):
            idx = np.searchsorted(t, ts - 1e-15)
            return np.asarray(arr)[np.clip(idx, 0, t.size - 1)]
        va, vc, vo = (np.asarray(ch["v"][k]) for k in ("a", "c", "o"))
        iL = np.asarray(ch["i"]["LF"])
        self.vab = at(va - vc, self.ts)
        self.vo = at(vo - vc, self.ts)
        self.il = at(iL, self.ts)
        self.z_vab, self.z_il = at(va - vc, self.zt), at(iL, self.zt)
        self.nodes = {n: at(np.asarray(ch["v"][n]), self.ts) for n in ("bus", "a", "c", "o")}
        self.cur = {n: at(np.asarray(ch["i"][n]), self.ts) for n in ("VB", "CB", "LF", "CF", "RL")}
        for q in "ABCD":
            ic, ib, io = (at(np.asarray(ch["i"][f"Q{q}.{s}"]), self.ts) for s in ("ch", "bd", "oss"))
            self.cur[f"Q{q}.d"] = ic + io - ib
        self.z_va = at(va, self.zt)
        # each channel's current at every reported time (for the through-current)
        def chan(q, d, s):
            m, g = b.ms[q], b.gates[q]
            vd = np.asarray(ch["v"][d]) if d != "0" else np.zeros_like(t)
            vs = np.asarray(ch["v"][s]) if s != "0" else np.zeros_like(t)
            return np.array([m.channel(g.value(tk), vdk - vsk)[0] for tk, vdk, vsk in zip(t, vd, vs)])
        ia, ib = chan("A", "bus", "a"), chan("B", "a", "0")
        icc, idd = chan("C", "bus", "c"), chan("D", "c", "0")
        through = np.maximum(np.minimum(ia, ib), np.minimum(icc, idd))
        self.i_through_switch = float(max(through.max(), 0.0))     # the switch level's (no Miller plateau)
        # the zoomed commutation (leg A's turn-off at e0) again at the device level (the engine's MOSFET with its gate
        # charge and Miller plateau, behind AN201709's gate network), the load's current there held by the 5 mH filter:
        # shoot-through at a dead time of 0 is computed here (review 2026-12-06 U4; the switch level's gate, an RC with
        # no Miller plateau, turns off before the partner turns on and showed none)
        self.i_comm = float(np.interp(e0, t, iL))
        try:
            self.comm = INV.device_commutation(self.dead, self.i_comm)
        except RuntimeError as e:
            raise Refusal(T("The engine's transient did not converge in the device-level commutation: {e}",
                            e=str(e)[:300]), T("a solver limit, recorded for the engine"))
        self.i_through = self.comm["i_through"]
        self.t_through = e0 + self.comm["t_through"]
        # the output's spectrum over the period (the samples at 8 µs: 2500 points, harmonics of 50 Hz)
        y = self.vo[:-1]
        Y = np.fft.rfft(y) / y.size * 2.0
        self.spec = np.abs(Y[:401])
        self.v1 = float(self.spec[1])
        h = self.spec[2:41]
        self.thd = float(np.sqrt(np.sum(h ** 2)) / self.v1 * 100.0)
        w = 2 * math.pi * INV.F_OUT
        Zp = 1.0 / (1.0 / INV.R_LOAD + 1j * w * INV.C_F)
        H = Zp / (1j * w * INV.L_F + Zp)
        self.H = H
        self.v1_ideal = float(p["m_a"]) * F.V_IN * abs(H)

    def _inverter_header(self):
        p = self.params
        appr = [
            T("the switches at the switch level: the CFD7's channel law at a prescribed gate voltage (the gate charging "
              "through AN201709's gate network into C_iss, one RC each way: no Miller plateau, so the turn-off delay is "
              "shorter than a real one), its C_oss from the sheet and its body diode without its reverse recovery "
              "(with it the engine's transient fails to start: recorded for the engine); so the period's waveforms "
              "leave out the current through both switches of a leg at a dead time of 0, which leg A's zoomed "
              "commutation computes again at the device level (the check «largest current through both switches of a "
              "leg at once»)"),
            T("the filter and the load ideal: L 5 mH, C 10 µF, R 51.2 Ω (no parts' data read: values by the design "
              "rule, a corner at 712 Hz)"),
            T("the 400 V bus behind 0.01 Ω and 0.57 µF; the run from −5 ms in the filter's AC steady state for the "
              "fundamental, the period shown 0–20 ms; the scope's record of 2500 points (8 µs each) and a zoom of "
              "4 µs around leg A's first turn-off after 5 ms sampled every 4 ns"),
        ]
        h = {"title": T("H-bridge inverter, {mod} PWM, m_a {m:g}, dead time {d:g} ns, {f:g} kHz",
                        mod=MOD_LABELS[p["modulation"]], m=float(p["m_a"]), d=float(p["dead_ns"]),
                        f=float(p["f_sw_khz"])),
             "text": T("Four CFD7 MOSFETs switch the 400 V bus across an LC filter and a load: a sine compared with a "
                       "triangle sets when each leg switches; in the dead time neither switch of a leg conducts and the "
                       "load's current flows through a body diode, so the leg's voltage follows the current's sign, "
                       "not the command."),
             "mode": "inverter",
             "circuit": {"netlist": {"VB": ["bus", "0"], "CB": ["bus", "0"], "QA": ["bus", "gA", "a"],
                                     "QB": ["a", "gB", "0"], "QC": ["bus", "gC", "c"], "QD": ["c", "gD", "0"],
                                     "LF": ["a", "o"], "CF": ["o", "c"], "RL": ["o", "c"]},
                         "slots": {"modulation": p["modulation"]}, "probes": {}},
             "inverter": {"dead": self.dead, "f_sw": self.f_sw, "m_a": float(p["m_a"]), "L": INV.L_F, "C": INV.C_F,
                          "R": INV.R_LOAD, "taus": list(self.b.taus), "zoom": [float(self.zt[0]), float(self.zt[-1])]},
             "measurables": _measurables("inverter"), "units": {"t": "°"}, "actions": [], "approximations": appr}
        rows = np.column_stack([self.ts, self.vab, self.vo, self.il]).astype(np.float32)
        zoom = np.column_stack([self.zt, self.z_vab, self.z_va, self.z_il]).astype(np.float32)
        return h, {"trace": rows.ravel(), "zoom": zoom.ravel(), "spec": self.spec.astype(np.float32)}

    def _inverter_checks(self):
        tr = self.trn
        tl = np.asarray(self.ch.get("tellegen", []), float)
        self._check("tellegen", T("power balance (Tellegen) at the samples shown"),
                    float(np.median(tl)) if tl.size else None, None, "", 3e-2,
                    T("the median over the reported samples of |Σp| over that sample's largest |p|; their largest "
                      "{mx:.3g}, and the run's own measure over every step {run:.3g} (a few steps at the switching edges "
                      "carry the solver's bookkeeping at its relative tolerance 10⁻³, not the circuit's balance; an "
                      "engine item for STATUS)", mx=float(tl.max()) if tl.size else 0.0, run=tr.tellegen),
                    ok=bool(tl.size) and float(np.median(tl)) <= 3e-2)
        dv = -(8.0 / math.pi) * F.V_IN * self.dead * self.f_sw * abs(self.H)
        self._check("deadtime_law", T("fundamental's shortfall from the dead time"), self.v1 - self.v1_ideal, dv,
                    T("V"), None,
                    T("against −(8/π)·V·t_d·f_sw·|H| (each leg's volt-second error V·t_d per switching period, its "
                      "sign the current's, a square wave in phase with the current; the commutation through the body "
                      "diode assumed complete within the dead time, the current's phase taken as the voltage's)"),
                    info=True)
        cm = self.comm
        self._check("through", T("largest current through both switches of a leg at once"), self.i_through, None,
                    T("A"), None,
                    T("leg A's commutation at {t:.4g} ms computed again at the device level (the engine's MOSFET with "
                      "its gate charge, so its Miller plateau, behind AN201709's gate network; the load's {il:.3g} A as "
                      "a current source): min(i_high, i_low) of the two channels, both conducting from the bus to "
                      "ground, {q:.4g} nC through both and {e:.4g} µJ from the bus in this commutation; the period's "
                      "switch-level run (its gate an RC with no Miller plateau) gives {sw:.3g} A and leaves this "
                      "current out of the waveforms", t=self.t_through * 1e3, il=self.i_comm, q=cm["q_through"] * 1e9,
                      e=cm["e_through"] * 1e6, sw=self.i_through_switch), info=True)
        tg = cm["tellegen"] if cm.get("tellegen_excess") is None else cm["tellegen_excess"]
        self._check("tellegen_comm", T("power balance (Tellegen) in the device-level commutation"), tg, None, "", 1e-4,
                    T("the largest |Σp| over the run's largest |p| beyond each step's rounding allowance (the solver's "
                      "own measure; raw {raw:.3g}) at the relative tolerance 10⁻⁵", raw=cm["tellegen"]), ok=tg <= 1e-4)

    def _inverter_frame(self, z):
        k = int(round(z / 360.0 * (len(self.ts) - 1)))
        k = min(max(k, 0), len(self.ts) - 1)
        meas = {"phase": _r(z, 6), "v_out": _r(self.vo[k]), "v_bridge": _r(self.vab[k]), "i_l": _r(self.il[k]),
                "v1_amp": _r(self.v1), "v1_ideal": _r(self.v1_ideal), "thd": _r(self.thd, 5),
                "v3_amp": _r(self.spec[3]), "v5_amp": _r(self.spec[5]), "dead_set": _r(self.dead * 1e6, 6),
                "i_through": _r(self.i_through), "q_through": _r(self.comm["q_through"] * 1e9)}
        i = {n: _r(self.cur[n][k], 9) for n in ("VB", "CB", "LF", "CF", "RL")}
        for q in "ABCD":
            idd = float(self.cur[f"Q{q}.d"][k])
            i.update({f"Q{q}.d": _r(idd, 9), f"Q{q}.g": 0.0, f"Q{q}.s": _r(-idd, 9)})
        v = {n: _r(self.nodes[n][k], 9) for n in ("bus", "a", "c", "o")}
        v["0"] = 0.0
        meta = {"circuit": {"i": i, "v": v, "t": float(self.ts[k])}, "k": k,
                "meas": {a: c for a, c in meas.items() if c is not None}}
        return meta, {}

    # ======================================================================================== the PSFB
    def _init_psfb(self):
        p = self.params
        dev, lr = BRIDGES[p["bridge"]]
        self.setup = F.Setup(float(p["load"]), SS_DEAD, dev, lr)
        self.default_speed = 1e-6                           # 10 µs of the converter in 10 s when recorded in time
        def tps(shift):
            # the display's 1000 samples, the windows' starts, the four turn-offs, and every nanosecond of the 1.5 µs
            # after each half period's start, where the off rectifier's drain rings up (its peak against its rating)
            return (self._display_times() + [x for leg in F.LEGS for x in F.window_starts(leg, shift)]
                    + [shift % F.PERIOD, (shift + F.HALF) % F.PERIOD] + self._ring_times()
                    + self._lag_times(shift))
        try:
            ss = F.steady_state(self.setup, t_points=tps)
        except RuntimeError as e:
            raise Refusal(T("The engine's transient did not converge: {e}", e=str(e)),
                          T("a solver limit, recorded for the engine"))
        self.ss = ss
        self.per = (ss["bench"], ss["transient"], ss["chunk"])
        sh = ss["shift"]
        t = np.asarray(ss["chunk"]["t"])
        self.x_w = {}
        for leg in F.LEGS:
            self.x_w[leg] = {}
            for back, tk in zip(F.WINDOW_STARTS, F.window_starts(leg, sh)):
                k = int(np.argmin(np.abs(t - tk)))
                self.x_w[leg][back] = np.array(ss["chunk"]["x"][k])
        self.windows = {}
        try:
            for dn in DEADS_NS:                           # every transition now: a failure refuses the set-up
                for leg in F.LEGS:
                    self._window(leg, dn * 1e-9)
        except RuntimeError as e:
            raise Refusal(T("The engine's transient did not converge in a transition: {e}", e=str(e)[:300]),
                          T("a solver limit, recorded for the engine"))

    @staticmethod
    def _lag_times(shift):
        """Every nanosecond of the 80 ns around each lagging turn-off (the secondary's ringing there: its swing)."""
        g = np.round(np.arange(-40, 41) * 1e-9, 15)
        return [round((t0 + x) % F.PERIOD, 15) for t0 in (shift, shift + F.HALF) for x in g if (t0 + x) % F.PERIOD > 0]

    @staticmethod
    def _ring_times():
        g = list(np.round(np.arange(1, 1501) * 1e-9, 15))
        return g + [round(F.HALF + x, 15) for x in g]

    @staticmethod
    def _display_times():
        return list(np.round(np.arange(1, 1001) * (F.PERIOD / 1000), 15))

    def _psfb_period(self):
        b, tr, ch = self.per
        t = np.asarray(ch["t"])
        keep = np.isin(np.round(t, 15), np.round(self._display_times(), 15)) | (t == 0)
        I = np.asarray(ch["i"]["TX"])
        rows = np.column_stack([t[keep], np.asarray(ch["v"]["a"])[keep], np.asarray(ch["v"]["c"])[keep],
                                I[keep, 0], np.asarray(ch["i"]["LO"])[keep], np.asarray(ch["v"]["s1"])[keep],
                                np.asarray(ch["v"]["s2"])[keep]])
        return rows

    def _window(self, leg, dead):
        key = (leg, round(dead * 1e12))
        if key in self.windows:
            return self.windows[key]
        w = F.transition(self.setup, self.ss["shift"], self.x_w[leg], leg, dead)
        b, ch = w["bench"], w["chunk"]
        q = F.LEGS[leg][1]                                    # the switch that turns on
        dn, sn = {"B": ("a", "0"), "D": ("c", "0"), "A": ("bus", "a"), "C": ("bus", "c")}[q]
        t = np.asarray(ch["t"])
        node = lambda nm: np.zeros_like(t) if nm == "0" else np.asarray(ch["v"][nm])
        vs_ = node(sn)
        vds = node(dn) - vs_
        vg = np.asarray(ch["v"][f"g{q}"]) - vs_
        xi = ch["x"]
        mos = [e for e in b.c.elements if e.name == f"Q{q}"][0].device
        vgi_abs = xi[:, b.c.node(f"Q{q}.gi")]
        vbi_abs = xi[:, b.c.node(f"Q{q}.bi")]
        vgi = vgi_abs - vs_
        vbi = vbi_abs - vs_
        ich = np.array([mos.channel(g, v)[0] for g, v in zip(vgi, vds)])
        ibd = -vbi / mos.body.rs                              # the body diode's current from source to its junction
        ipri = np.asarray(ch["i"]["TX"])[:, 0]
        on = w["t_on"]
        k_on = int(np.searchsorted(t, on - 1e-15))
        v_on = float(vds[min(k_on, t.size - 1)])
        pre = (t >= w["t_off"]) & (t <= on + 1e-15)
        v_min = float(vds[pre].min()) if pre.any() else v_on
        post = t >= on - 1e-15
        p_ch = ich * vds
        e_on = float(np.trapezoid(np.where(post, np.maximum(p_ch, 0.0), 0.0), t))
        sc = M.Oscilloscope()
        def probe_e(att):
            vr = sc.trace(t, vds, attenuation=att)["v"]
            return float(np.trapezoid(np.where(post, np.maximum(ich * np.asarray(vr), 0.0), 0.0), t))
        q_bd = float(np.trapezoid(np.where(pre, np.maximum(ibd, 0.0), 0.0), t))
        k_off = int(np.searchsorted(t, w["t_off"] - 1e-15))
        # the physical criterion (review 2026-12-06 U2): AN201709 §5.1 recognises ZVS «by the absence of the Miller
        # Plateau in the VGS waveform». The channel starts to conduct where v_GS (at the die, past R_G) crosses its
        # threshold V_GS(th) (the sheet's typical); the drain voltage left there is what the channel must still
        # discharge, and the charge C_gd must then take from the gate, Q_gd(V_DS) − Q_gd(0) by the sheet's C_rss
        # curve, is the Miller plateau's charge. V_DS ≤ 0 at the crossing: C_oss fully discharged, the body diode
        # conducting, no plateau.
        vth = float(mos.data.printed["Vth"][1])
        k_th = np.nonzero(post & (vgi >= vth))[0]
        if k_th.size and k_th[0] > 0:
            k1 = int(k_th[0])
            f = (vth - vgi[k1 - 1]) / (vgi[k1] - vgi[k1 - 1])
            v_th = float(vds[k1 - 1] + f * (vds[k1] - vds[k1 - 1]))
            t_th = float(t[k1 - 1] + f * (t[k1] - t[k1 - 1]))
        else:
            v_th, t_th = float(vds[-1]), math.nan
        q_m = float(mos.crss.charge(v_th - vth) - mos.crss.charge(-vth))
        # the switching MOSFET's own energy ledger over the window (review 2026-12-06 U6): the energy into its pins
        # ∫Σv·i against what its laws dissipate (channel, R_G, body diode) and the change of its stored energy (C_ds,
        # C_gd, C_gs, the junction): their difference is the error of the window's quadrature on its samples, the same
        # quadrature that gives e_on
        X5 = np.column_stack([node(dn), np.asarray(ch["v"][f"g{q}"]), vs_, vgi_abs, vbi_abs])
        pins = np.asarray(ch["i"][f"Q{q}"])
        e_in = float(np.trapezoid(np.sum(X5[:, :3] * pins, axis=1), t))
        e_diss = float(np.trapezoid(np.array([mos.dissipated_power(r) for r in X5]), t))
        d_stored = mos.stored_energy(X5[-1]) - mos.stored_energy(X5[0])
        ledger = e_in - e_diss - d_stored
        kk = (t - (w["t_off"] - F.WINDOW_BEFORE)) / F.WINDOW_DT
        show = np.abs(kk - np.round(kk)) < 1e-3              # the samples shown: every WINDOW_DT
        out = {"start": w["start"], "t": (t - w["t_off"])[show], "vds": vds[show], "vg": vg[show], "ipri": ipri[show],
               "ich": ich[show],
               "v_on": v_on, "v_min": v_min, "e_on": e_on, "e1": probe_e(1), "e10": probe_e(10), "q_bd": q_bd,
               "v_th": v_th, "t_th": t_th - w["t_on"], "q_m": max(q_m, 0.0), "vth": vth,
               "ledger": ledger, "e_diss": e_diss, "e_in": e_in,
               "tellegen_excess": getattr(w["transient"], "tellegen_excess", None),
               "i_off": float(ipri[min(k_off, t.size - 1)]), "tellegen": w["transient"].tellegen,
               "reltol": w["reltol"]}
        # the swing before any turn-on: its lowest point (the valley, where AN201709 §4.3 sets the leading leg's
        # adaptive dead time) and when, over this window's dead time
        if pre.any():
            kv = int(np.argmin(np.where(pre, vds, np.inf)))
            out["valley"], out["t_valley"] = float(vds[kv]), float(t[kv] - w["t_off"])
        self.windows[key] = out
        return out

    def _psfb_header(self):
        p = self.params
        s = self.setup
        ss = self.ss
        appr = [
            T("lumped circuit: no PCB or package inductance (none is printed); the transformer's interwinding "
              "capacitance not printed, not modelled; AN201709's current transformer not modelled; its clamp diodes "
              "D2, D3 (STTH3R06U, their forward curve, junction capacitance and recovery fitted to ST's sheet) from "
              "the resonant inductor's transformer end to the rails, as its Fig. 84 wires them"),
            T("the windings' DC resistances only (the module's 280 mΩ of terminals 1–10, which include the resonant "
              "inductor, put on the primary: their split is not printed): no AC resistance and no core loss at the "
              "secondary's ringing (the leakage with the rectifiers' C_oss, tens of MHz), which only those DC "
              "resistances damp here"),
            T("the MOSFETs at 25 °C by their sheets' typical curves (no self-heating); the gate network of AN201709's "
              "schematic with the 2EDN7524's edges (5.3 ns rise, 4.5 ns fall as linear ramps), the BAT165 as an "
              "ideal diode; the pulse transformer's −12 V during the partner's on-time left out (an off gate held at "
              "0 V: with −12 V the engine's transient does not start)"),
            T("the synchronous rectifiers in AN201709's mode 2 at every load (the board switches modes at light load), "
              "their channels changing within the driver's edges, their timing one dead time after the lagging "
              "switch (AN201709's adaptive delays are not printed)"),
            T("the output choke by its core maker's DC-bias curve (3.09 µH at full load against AN201709's printed "
              "2.05 µH); the output capacitors' ESR of a substitute part (Nichicon UPW 2200 µF 35 V, 3 mΩ for six); "
              "the 400 V bus behind 0.01 Ω"),
            T("the periodic steady state with 12 V at the output by Broyden's method on the period map (the shift, "
              "the choke's current and the core's flux), each period the bench's transient at a relative tolerance "
              "of 10⁻³; the steady state's dead time 200 ns on both legs; each transition shown re-run from that "
              "state with the dead time of the axis"),
        ]
        dev, lr = BRIDGES[p["bridge"]]
        m = CD.DEVICES[F.MOSFETS[dev]]["make"](25.0)
        h = {"title": T("AN201709's converter at {l:.0f} % load ({i:.1f} A), {b}", l=s.load * 100, i=s.I_out,
                        b=BRIDGE_LABELS[p["bridge"]]),
             "text": T("A phase-shifted full bridge converts 400 V into 12 V at 100 kHz: the leading leg (A–B) starts "
                       "each power transfer, the lagging leg (C–D) ends it. In each dead time the current of the "
                       "inductances discharges one MOSFET's output capacitance and charges the other's: when it "
                       "finishes before the gate turns on, the MOSFET turns on at zero voltage."),
             "mode": "psfb",
             "circuit": {"netlist": psfb_netlist(self.setup.lr),
                         "slots": {"bridge": p["bridge"]}, "probes": {}},
             "psfb": {"load": s.load, "I_out": s.I_out, "shift": ss["shift"], "converged": bool(ss["converged"]),
                      "residual": [float(r) for r in ss["residual"]], "scale": [float(r) for r in ss["scale"]],
                      "iterations": ss["iterations"], "period": F.PERIOD, "ss_dead": SS_DEAD,
                      "device": dev, "lr": lr, "coss_qv": m.qoss(400.0) * 400.0, "eoss2": 2 * m.eoss(400.0),
                      "an": F.AN_ZVS},
             "measurables": _measurables("psfb"), "units": {"t": T("ns")}, "actions": [], "approximations": appr}
        return h, {"period": self._psfb_period().astype(np.float32).ravel()}

    def _psfb_checks(self):
        ss = self.ss
        b, tr, ch = self.per
        self._check("tellegen", T("power balance (Tellegen) over the period shown"), tr.tellegen, None, "", 3e-2,
                    T("the largest |Σp| over the run's largest |p| (the solver's own measure); tolerance 3 % at the "
                      "run's relative tolerance 10⁻³ (the switching edges' steep currents)"),
                    ok=tr.tellegen <= 3e-2)
        r, sc = ss["residual"], ss["scale"]
        self._check("steady", T("periodic steady state: largest residual over its scale"),
                    float(np.max(np.abs(r) / sc)), None, "", 1.0,
                    T("the choke's current change over a period {a:.3g} A, the output capacitor's mean current {c:.3g} A "
                      "(scales {s:.3g} A each), the flux's half-wave asymmetry {f:.3g} µWb (scale {g:.3g}), in the "
                      "period shown, number {k:d} of the {n:d} run (when the fast states do not settle, the period "
                      "at which these held best)", a=r[0], c=r[1], s=sc[0], f=r[2], g=sc[2], k=ss["iterations"],
                      n=ss.get("periods_run", ss["iterations"])),
                    ok=bool(ss["converged"]))
        if ss.get("fast_residual") is not None:
            # information, with the state that is least periodic: a point whose fast states do not settle within
            # FAST_MAX periods (computed: the P7 and the bridge without L_r at 10 %) is stated, not refused; the tests list such points
            self._check("periodic_full", T("periodic steady state of every state (the fast ones too)"),
                        ss["fast_residual"], None, "", F.FAST_TOL,
                        T("max over the circuit's {n:d} states of |x(T) − x(0)| over (the state's largest |x| in the "
                          "period + its absolute tolerance/{tol:g}), the largest in {st}, in the period shown, number "
                          "{k:d} of the {r:d} run (at most {m:d}): the secondary's ringing and the clamps' currents "
                          "settled when it is within {tol:g}, not only the slow states", n=len(b.c.names),
                          tol=F.FAST_TOL, st=ss.get("fast_state", ""), k=ss["iterations"],
                          r=ss.get("periods_run", ss["iterations"]), m=F.FAST_MAX), info=True)
        # the four turn-offs of the period: a periodic steady state is half-wave symmetric (B's and A's, D's and C's
        # turn-off currents opposite). The lagging leg turns off at the end of the power transfer, while the
        # secondary's ringing (the leakage with the off rectifier's C_oss) still runs: its swing over the 80 ns around
        # each lagging turn-off is the spread its phase allows, and the two lagging turn-offs may differ by that much
        t = np.asarray(ch["t"])
        ip = np.asarray(ch["i"]["TX"])[:, 0]
        sh = ss["shift"]
        at = lambda tt: float(ip[int(np.argmin(np.abs(t - tt)))])
        i4 = {"A": at(F.HALF), "B": float(ip[-1]), "D": at(sh % F.PERIOD), "C": at((sh + F.HALF) % F.PERIOD)}
        def swing(t0):
            d = (t - t0 + F.HALF) % F.PERIOD - F.HALF
            near = np.abs(d) <= 40e-9 + 1e-15
            return float(np.ptp(ip[near])) if near.sum() > 1 else 0.0
        self.ring_lag = max(swing(sh % F.PERIOD), swing((sh + F.HALF) % F.PERIOD))
        asym_lag = abs(i4["D"] + i4["C"])
        self.i4 = i4
        self._check("halfwave", T("the leading leg's turn-off currents"), abs(i4["A"] + i4["B"]), None, T("A"),
                    None,
                    T("A's turn-off {a:+.4g} A, B's {b:+.4g} A: they differ by |i + i'| = {x:.3g} A (a half-wave "
                      "symmetric state would have them opposite); the leading leg turns off after the freewheeling "
                      "interval, whose current is what the lagging transition left, so it inherits the ringing's "
                      "phase too: both leading transitions are computed and shown", a=i4["A"], b=i4["B"],
                      x=abs(i4["A"] + i4["B"])), info=True)
        self._check("halfwave_lag", T("the lagging leg's turn-off currents and the secondary's ringing"), asym_lag,
                    None, T("A"), None,
                    T("D's turn-off {d:+.4g} A, C's {c:+.4g} A: they differ by |i + i'| = {x:.3g} A; the primary "
                      "current's swing within 40 ns of each lagging turn-off is {r:.3g} A (the secondary's ringing at "
                      "the end of the power transfer, damped here only by the windings' DC resistances): its phase at "
                      "the turn-off is not reproducible to better than that swing (it changes with the solver's "
                      "tolerance and its sampling grid), so both lagging transitions are computed and shown", d=i4["D"], c=i4["C"], x=asym_lag, r=self.ring_lag), info=True)
        # the off rectifier's drain against its rating, and the clamp diodes' currents (computed facts, not checks of
        # the computation: a peak above the rating is stated, not hidden)
        vs = max(float(np.max(np.asarray(ch["v"]["s1"]))), float(np.max(np.asarray(ch["v"]["s2"]))))
        self.v_sr = vs
        rating = P.BSC026["V_DS"]
        self._check("sr_peak", T("the off synchronous rectifier's peak drain voltage"), vs, rating, T("V"), None,
                    T("the largest of both rectifiers' drain voltages over the period (sampled every nanosecond of the "
                      "1.5 µs after each half period's start) against their rating, BSC026N08NS5's 80 V; the clamp "
                      "diodes D2, D3 (AN201709 Fig. 84) return the resonant inductor's surplus to the bus; the bench has "
                      "no avalanche model, so a peak above the rating would be stated here, not limited"), info=True)
        if vs > rating:
            self.emit({"type": "event", "kind": "rating", "t": 0.0, "notify": True, "data": {"v": vs},
                       "text": T("the off synchronous rectifier's drain reaches {v:.1f} V, above its 80 V rating",
                                 v=vs)})
        if F.CLAMPS:
            def pin(nm):
                a = np.asarray(ch["i"][nm])
                return a[:, 0] if a.ndim == 2 else a
            idc = {nm: pin(nm) for nm in ("D2", "D3")}
            # the diodes' currents from anode to cathode (the element's first pin is its anode)
            pk = max(float(np.max(v)) for v in idc.values())
            mean = sum(float(np.trapezoid(v, t)) for v in idc.values()) / (t[-1] - t[0])
            self._check("clamps", T("clamp diodes' current"), pk, None, T("A"), None,
                        T("the largest forward current of D2 and D3 (STTH3R06U) over the period, their mean together "
                          "{m:.4g} A (the resonant inductor's current above the transformer's, returned to the bus)",
                          m=mean), info=True)
        if self.setup.load == 1.0 and self.setup.lr and self.setup.device == "cfd7":
            self._check("shift_an", T("phase shift at full load"), ss["shift"] * 1e6, F.AN_ZVS["shift_full"] * 1e6,
                        T("µs"), None,
                        T("against AN201709 §4.1: «Phase shift applied at 100% of load is approximately 3.66 µs» (the "
                          "board's own controller, at its own dead times and temperature)"), info=True)
        # efficiency over the period: the bus's power in, the load's out
        t = np.asarray(ch["t"])
        p_in = float(np.trapezoid(-np.asarray(ch["p"]["VB"]), t) / (t[-1] - t[0]))
        vo = np.asarray(ch["v"]["o"])
        p_out = float(np.trapezoid(vo * vo / self.setup.R_load, t) / (t[-1] - t[0]))
        self.eff = p_out / p_in * 100.0 if p_in > 0 else None
        # the magnetics' losses the bench has: their windings' DC resistances only (no core loss, no AC resistance)
        X_ = np.asarray(ch["x"])
        c = b.c
        mean = lambda y: float(np.trapezoid(y, t) / (t[-1] - t[0]))
        p_tx = sum(b.tx.R[k] * mean(X_[:, c.node(f"TX.i{k + 1}")] ** 2) for k in range(3))
        p_lo = P.CHOKE["dcr"] * mean(np.asarray(ch["i"]["LO"]) ** 2)
        mod = CD.AN201709_MODULE
        self._check("efficiency", T("efficiency over the period"), self.eff, None, "%", None,
                    T("the load's power over the bus's ({po:.1f} W of {pi:.1f} W); AN201709 measured ≥ 96 % at full "
                      "load and ≥ 93 % at 20 %. Its losses include what the bench does not have: the gate drives, the "
                      "controller and the fan; the module's printed {mc:g} W core and {mu:g} W copper losses at 800 W "
                      "and the choke's 0.81 W core and 4.89 W copper losses (AN201709 Fig. 22), of which the bench "
                      "has only the windings' DC resistances: {ptx:.2f} W in the module and {plo:.2f} W in the choke "
                      "here (no core loss of either: the module's core is not published, the choke's powder core's "
                      "loss not modelled; no AC resistance)", po=p_out, pi=p_in, mc=mod["core_loss"],
                      mu=mod["copper_loss"], ptx=p_tx, plo=p_lo), info=True)
        dev = BRIDGES[self.params["bridge"]][0]
        m = CD.DEVICES[F.MOSFETS[dev]]["make"](25.0)
        L = CD.AN201709_MODULE["L_lk"] + (F.L_R if self.setup.lr else 0.0)
        # the energy to swing the leading leg (one MOSFET's C_oss charged to 400 V, the other's discharged): Q_oss·V
        # (for a linear C_oss this is 2·E_oss) [error in earlier: the text printed 2·Q_oss·V and 2·2·E_oss, twice
        # the energies it named; the currents were right; review 2026-12-06 U3]
        qv = m.qoss(400.0) * 400.0
        ee = 2 * m.eoss(400.0)
        n = CD.AN201709_MODULE["n"]
        i1, i2 = math.sqrt(2 * qv / L), math.sqrt(2 * ee / L)
        self._check("zvs_energy", T("current for the leading leg's transition by energy, Q_oss·V of the leg"),
                    i1, None, T("A"), None,
                    T("½·L·I² = Q_oss(400 V)·400 V = {q:.3g} µJ (one MOSFET's output charge moved through 400 V: one "
                      "C_oss charged, the other discharged) with L = {l:.3g} µH: I = {i:.3g} A in the primary, "
                      "{o:.3g} A at the output ({p:.0f} % of 67 A); with 2·E_oss = {e:.3g} µJ (what Q_oss·V would be "
                      "for a linear C_oss): {i2:.3g} A, {o2:.3g} A ({p2:.0f} %) — estimates that leave out the "
                      "magnetising current, the choke's ripple and the clamp diodes", q=qv * 1e6, l=L * 1e6, i=i1, o=i1 * n,
                      p=i1 * n / 67 * 100, e=ee * 1e6, i2=i2, o2=i2 * n, p2=i2 * n / 67 * 100), info=True)

    def _psfb_frame(self, dead):
        lead, lead2, lag, lag2 = (self._window(leg, dead) for leg in F.LEGS)
        s = self.setup
        meas = {"dead": _r(dead * 1e9, 6), "load_pct": _r(s.load * 100, 6), "i_out": _r(s.I_out),
                "shift_us": _r(self.ss["shift"] * 1e6), "i_lead": _r(lead["i_off"]), "i_lag": _r(lag["i_off"]),
                "vds_lead": _r(lead["v_on"]), "vds_lag": _r(lag["v_on"]), "vmin_lead": _r(lead["v_min"]),
                "vmin_lag": _r(lag["v_min"]), "e_lead": _r(lead["e_on"] * 1e6), "e_lag": _r(lag["e_on"] * 1e6),
                "e_lead_1x": _r(lead["e1"] * 1e6), "e_lead_10x": _r(lead["e10"] * 1e6),
                "qrr_lead": _r(lead["q_bd"] * 1e9), "efficiency": _r(getattr(self, "eff", None), 5),
                "vth_lead": _r(lead["v_th"]), "vth_lag": _r(lag["v_th"]), "qm_lead": _r(lead["q_m"] * 1e9),
                "qm_lag": _r(lag["q_m"] * 1e9), "i_lag2": _r(lag2["i_off"]), "vds_lag2": _r(lag2["v_on"]),
                "vth_lag2": _r(lag2["v_th"]), "qm_lag2": _r(lag2["q_m"] * 1e9), "e_lag2": _r(lag2["e_on"] * 1e6),
                "i_lead2": _r(lead2["i_off"]), "vds_lead2": _r(lead2["v_on"]), "vth_lead2": _r(lead2["v_th"]),
                "qm_lead2": _r(lead2["q_m"] * 1e9), "e_lead2": _r(lead2["e_on"] * 1e6)}
        # the valley of each leg's free swing: from the longest dead time's window (no turn-on before it)
        for leg, key in (("leading", "lead"), ("lagging", "lag")):
            wl = self._window(leg, DEADS_NS[-1] * 1e-9)
            if "valley" in wl:
                meas[f"valley_{key}"] = _r(wl["valley"])
                meas[f"tvalley_{key}"] = _r(wl["t_valley"] * 1e9, 6)
        names = {"leading": T("the leading leg's transition (A off, B on)"),
                 "leading2": T("the leading leg's other transition (B off, A on)"),
                 "lagging": T("the lagging leg's transition (C off, D on)"),
                 "lagging2": T("the lagging leg's other transition (D off, C on)")}
        for leg, w in zip(F.LEGS, (lead, lead2, lag, lag2)):
            tg = w["tellegen"] if w.get("tellegen_excess") is None else w["tellegen_excess"]
            self._check(f"tellegen_{leg}", T("power balance (Tellegen) in {leg}", leg=names[leg]), tg, None, "",
                        TELLEGEN_WINDOW,
                        T("the solver's own measure over the transition's window (beyond each step's rounding "
                          "allowance where the engine gives it; raw {raw:.3g}) at the run's relative tolerance {rt:g}",
                          raw=w["tellegen"], rt=w["reltol"]), ok=tg <= TELLEGEN_WINDOW)
            e_ref = max(abs(w["e_diss"]), LEDGER_FLOOR)
            self._check(f"ledger_{leg}", T("the switching MOSFET's energy ledger in {leg}", leg=names[leg]),
                        abs(w["ledger"]) / e_ref, None, "", LEDGER_TOL,
                        T("∫Σv·i into its pins {ei:.4g} µJ against what its laws dissipate {ed:.4g} µJ (the turn-on "
                          "loss e_on {eo:.4g} µJ among them) and its stored energy's change: the difference {d:.3g} µJ "
                          "over the larger of the dissipated energy and {fl:g} µJ, the error of the samples' quadrature "
                          "that gives e_on", ei=w["e_in"] * 1e6, ed=w["e_diss"] * 1e6, eo=w["e_on"] * 1e6,
                          d=w["ledger"] * 1e6, fl=LEDGER_FLOOR * 1e6), ok=abs(w["ledger"]) / e_ref <= LEDGER_TOL)
        ts = np.asarray(self.ss["chunk"]["t"])
        k0 = int(np.argmin(np.abs(ts - F.window_starts("leading", self.ss["shift"])[0])))
        meta = {"dead": dead, "circuit": self._psfb_state(k0),
                "meas": {a: c for a, c in meas.items() if c is not None}}
        def rows(w):
            return np.column_stack([w["t"], w["vds"], w["vg"], w["ipri"]]).astype(np.float32).ravel()
        return meta, {"lead": rows(lead), "lag": rows(lag)}

    # ======================================================================================== the common parts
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

    def axis_values(self) -> list[float]:
        self.axis = True
        if self.kind == "psfb":
            return list(DEADS_NS)
        if self.kind == "lcr":
            return list(LCR_PHASES)
        return list(PHASES)

    def header(self):
        return {"transformer": self._transformer_header, "lcr": self._lcr_header, "inverter": self._inverter_header,
                "psfb": self._psfb_header}[self.kind]()

    def after_header(self):
        {"transformer": self._transformer_checks, "lcr": self._lcr_checks, "inverter": self._inverter_checks,
         "psfb": self._psfb_checks}[self.kind]()
        if self.kind == "transformer":
            for e in self.b.ch["events"]:
                if e.get("kind") == "saturation":
                    self.emit({"type": "event", "kind": "saturation", "t": 0.0,
                               "text": T("the core's flux density leaves the N87 curve's drawn end ({b:.0f} mT): the "
                                         "ferrite saturates", b=self.b.tr.core.B_end * 1e3),
                               "data": {}, "notify": True})
                    break

    def advance(self, t_target):
        self.t = float(t_target)

    def max_step(self):
        return None

    def frame(self):
        z = self.t
        if self.kind == "psfb":
            if self.axis:
                return self._psfb_frame(z * 1e-9)
            return self._psfb_time_frame(z)
        return {"transformer": self._transformer_frame, "lcr": self._lcr_frame,
                "inverter": self._inverter_frame}[self.kind](z)

    def _psfb_state(self, k):
        """The schematic's state at the steady state's reported sample k: every drawn part's current (a MOSFET's into
        each pin; a gate driver's from the gate back to the source; a rectifier's channel, body diode and C_oss
        together from drain to source; the transformer's into its primary's and its first secondary half's pins, its
        second half from the centre tap) and every node's voltage."""
        ch = self.ss["chunk"]
        val = lambda arr: np.asarray(arr)[k]
        i = {n: _r(val(ch["i"][n]), 9) for n in ("VB", "CB", "LO", "CO", "RL")}
        for q in "ABCD":
            d, g, s_ = (float(x) for x in val(ch["i"][f"Q{q}"]))
            i.update({f"Q{q}.d": _r(d, 9), f"Q{q}.g": _r(g, 9), f"Q{q}.s": _r(s_, 9), f"G{q}": _r(-g, 9)})
        tx = [float(x) for x in val(ch["i"]["TX"])]
        i.update({"TX.a1": _r(tx[0], 9), "TX.b1": _r(tx[1], 9), "TX.a2": _r(tx[2], 9), "TX.b2": _r(tx[3], 9),
                  "TX.s2": _r(tx[4], 9)})
        for sr in ("SR1", "SR2"):
            i[sr] = _r(float(val(ch["i"][f"{sr}.ch"])) + float(val(ch["i"][f"{sr}.oss"]))
                       - float(val(ch["i"][f"{sr}.bd"])), 9)
        for nm in ("LR", "D2", "D3"):
            if nm in ch["i"]:
                a_ = np.asarray(ch["i"][nm])[k]
                i[nm] = _r(float(a_[0]) if np.ndim(a_) else float(a_), 9)
        v = {n: _r(val(ch["v"][n]), 9) for n in ("bus", "a", "c", "s1", "ct", "s2", "o", "gA", "gB", "gC", "gD")
             + (("r",) if "r" in ch["v"] else ())}
        v["0"] = 0.0
        return {"i": i, "v": v, "t": float(np.asarray(ch["t"])[k])}

    def _psfb_time_frame(self, t):
        ch = self.ss["chunk"]
        ts = np.asarray(ch["t"])
        k = int(np.argmin(np.abs(ts - min(max(t, 0.0), F.PERIOD))))
        meas = {"load_pct": _r(self.setup.load * 100, 6), "i_out": _r(self.setup.I_out),
                "shift_us": _r(self.ss["shift"] * 1e6)}
        meta = {"circuit": self._psfb_state(k), "k": k, "meas": {a: c for a, c in meas.items() if c is not None}}
        return meta, {}

    @classmethod
    def lab_reference(cls, step_id, fixed, values, reference=None):
        """Part 3's law: the slope of the output's fundamental against the dead time, −(8/π)·V·f_sw·|H| (each leg's
        volt-second error per switching period, a square wave in phase with the current)."""
        if step_id == "deadtime" and reference == "slope":
            f_sw = float((values.get("f_sw_khz") or [10.0])[0]) * 1e3
            w = 2 * math.pi * INV.F_OUT
            Zp = 1.0 / (1.0 / INV.R_LOAD + 1j * w * INV.C_F)
            H = abs(Zp / (1j * w * INV.L_F + Zp))
            k = -(8.0 / math.pi) * F.V_IN * f_sw * H * 1e-6
            return {"value": k, "unit": T("V/µs"), "label": T("slope of the fundamental against the dead time"),
                    "how": T("the closed form −(8/π)·V·f_sw·|H| = {k:.4g} V per µs at {f:g} kHz: each leg loses "
                             "V·t_d of volt-seconds per switching period, its sign the current's; |H| = {h:.4f} the "
                             "filter's gain at 50 Hz", k=k, f=f_sw / 1e3, h=H),
                    "kind": "closed form"}
        raise ValueError(T("no law {ref} for the step {step}", ref=str(reference), step=step_id))


# --- the screens (design §4.1) ----------------------------------------------------------------------------------------
def _compound(cid, label, param, values, labels, default, unit=None):
    c = {"id": cid, "label": label, "values": list(values), "labels": list(labels), "sets": {param: list(values)},
         "default": default}
    if unit is not None:
        c["unit"] = unit
    return c


# the frequency as four buttons (a slider's last detent label, «100,000» or «100 kHz», widened a 390 px page)
_FREQ = {"id": "f_c", "label": T("Frequency"), "values": ["50hz", "1khz", "10khz", "100khz"],
         "labels": [T("50 Hz"), T("1 kHz"), T("10 kHz"), T("100 kHz")],
         "sets": {"f_hz": [50.0, 1000.0, 10000.0, 100000.0]}, "default": "100khz"}
_PHASE_AXIS = {"label": T("Phase"), "unit": T("°"), "measurable": "phase"}
_DEAD_AXIS = {"label": T("Dead time"), "unit": T("ns"), "measurable": "dead"}
_CORE = _compound("core_c", T("Transformer"), "core", list(CORE_LABELS), list(CORE_LABELS.values()), "module")
_DRIVE = _compound("drive_c", T("Source"), "drive", list(DRIVE_LABELS), list(DRIVE_LABELS.values()), "sine")
_SEC = _compound("sec_c", T("Secondary"), "secondary", list(SECONDARY_LABELS), list(SECONDARY_LABELS.values()), "open")
_MOD = _compound("mod_c", T("Modulation"), "modulation", list(MOD_LABELS), list(MOD_LABELS.values()), "bipolar")
_BRIDGE = _compound("bridge_c", T("Bridge"), "bridge", list(BRIDGE_LABELS), list(BRIDGE_LABELS.values()), "cfd7_lr")
_LOAD = {"id": "load_c", "label": T("Load"), "unit": "%", "values": [round(x * 100) for x in LOADS],
         "sets": {"load": list(LOADS)}, "default": 100}
_SIDE = _compound("side_c", T("Winding driven"), "side", ["primary", "secondary"],
                  [T("primary, terminals 2–10"), T("secondary, terminals 11–15")], "primary")
_OTHER = _compound("other_c", T("Other winding"), "other", ["open", "short"], [T("open-circuit"), T("shorted")], "open")

INSTRUMENTS = {
    "ch12": {"kind": "readout", "label": T("Oscilloscope, CH1 − CH2: the winding's voltage (cycle RMS; error: its ±3 % gain and 8 bits)"),
             "unit": "mV", "division": 0.01, "reads": "v_w", "sigma": "v_w_err"},
    "ch2": {"kind": "readout", "label": T("Oscilloscope, CH2: the 10 Ω sense resistor's voltage (cycle RMS; error: its ±3 % gain and 8 bits)"),
            "unit": "mV", "division": 0.01, "reads": "v_s", "sigma": "v_s_err"},
    "delay": {"kind": "readout", "label": T("Oscilloscope's cursors: the delay from CH1 − CH2's rising zero to CH2's (error: one sample)"),
              "unit": "ns", "division": 0.1, "reads": "delay", "sigma": "delay_err"},
    "ohm": {"kind": "readout", "label": T("Ohmmeter (Fluke 87V, 600 Ω range) on the driven winding at DC (error: the manual's accuracy)"),
            "unit": "Ω", "division": 0.1, "reads": "r_ohm", "sigma": "r_ohm_err"},
    "load": {"kind": "readout", "label": T("Electronic load's setting"), "unit": "%", "division": 1, "error": 0.0,
             "error_note": T("the bench's set-up: the load is set"), "reads": "load_pct"},
    "deadset": {"kind": "readout", "label": T("Controller's dead time"), "unit": "ns", "division": 1, "error": 0.0,
                "error_note": T("the controller sets it exactly"), "reads": "dead"},
    "vds_b": {"kind": "readout", "label": T("V_DS of B (leading leg) when its gate turns on, read on the scope (half a division of 1 V)"),
              "unit": "V", "division": 1, "reads": "vds_lead"},
    "vds_d": {"kind": "readout", "label": T("V_DS of D (lagging leg) when its gate turns on, read on the scope (half a division of 1 V)"),
              "unit": "V", "division": 1, "reads": "vds_lag"},
    "vth_b": {"kind": "readout", "label": T("V_DS of B (leading leg) where its gate–source voltage crosses V_GS(th) (the sheet's typical: 4 V for the CFD7, 3.5 V for the P7), read on the scope (half a division of 1 V)"),
              "unit": "V", "division": 1, "reads": "vth_lead"},
    "vth_a": {"kind": "readout", "label": T("V_DS of A (the leading leg's other transition) where its gate–source voltage crosses V_GS(th), read on the scope (half a division of 1 V)"),
              "unit": "V", "division": 1, "reads": "vth_lead2"},
    "vth_d": {"kind": "readout", "label": T("V_DS of D (lagging leg) where its gate–source voltage crosses V_GS(th), read on the scope (half a division of 1 V)"),
              "unit": "V", "division": 1, "reads": "vth_lag"},
    "vth_c": {"kind": "readout", "label": T("V_DS of C (the lagging leg's other transition) where its gate–source voltage crosses V_GS(th), read on the scope (half a division of 1 V)"),
              "unit": "V", "division": 1, "reads": "vth_lag2"},
    "e_b": {"kind": "readout", "label": T("B's turn-on loss: ∫v_DS·i_D dt with a 10X probe (60 MHz)"), "unit": "µJ",
            "division": 0.01, "reads": "e_lead_10x"},
    "e_b1": {"kind": "readout", "label": T("B's turn-on loss: ∫v_DS·i_D dt with a 1X probe (6 MHz)"), "unit": "µJ",
             "division": 0.01, "reads": "e_lead_1x"},
    "deadinv": {"kind": "readout", "label": T("Inverter's dead time"), "unit": "µs", "division": 0.001, "error": 0.0,
                "error_note": T("the controller sets it exactly"), "reads": "dead_set"},
    "v1": {"kind": "readout", "label": T("Spectrum: the output's 50 Hz amplitude"), "unit": "V", "division": 0.01,
           "reads": "v1_amp"},
    "thd": {"kind": "readout", "label": T("Spectrum: total harmonic distortion"), "unit": "%", "division": 0.001,
            "reads": "thd"},
}

# The texts of STEPS and WORKSHEET (titles, goals, hints, the task sheet's goal, bench, procedure, record and variants)
# and their translations in locales/ are Site Materials: CC BY-NC-SA 4.0 (LICENSE.md §1 item 8, §9). The code and the
# other data around them stay under LicenseRef-lfphys-Research-1.0.
STEPS = [
    {"id": "inductances", "title": T("The transformer's two inductances"),
     "goal": T("Measure the module's inductance at AN201709's test conditions (100 kHz, 0.5 V RMS) from the primary with "
               "the secondary open, and with it shorted; then from the secondary; and its resistance with an ohmmeter."),
     "hint": T("Z = V/I, the phase φ = 360°·f·Δt, L = Z·sin φ/(2πf), R = Z·cos φ; compare each L with the module's "
               "printed values and ask which inductance each set-up measures"),
     "preset": "lcr", "fixed": {}, "controls": [dict(_SIDE), dict(_OTHER)],
     "time": "axis", "axis": _PHASE_AXIS, "stop": {"frames": "all"},
     "instruments": ["ch12", "ch2", "delay", "ohm"],
     "columns": [{"id": "V", "label": T("V winding, mV"), "from": "ch12"},
                 {"id": "Vs", "label": T("V sense, mV"), "from": "ch2"},
                 {"id": "dt", "label": T("Δt, ns"), "from": "delay"},
                 {"id": "Rdc", "label": T("R ohmmeter, Ω"), "from": "ohm"},
                 {"id": "Z", "label": T("Z = V / I, Ω"), "expr": "V / (Vs / 10)"},
                 {"id": "phi", "label": T("φ = 360°·f·Δt, °"), "expr": "0.036 * dt"},
                 {"id": "L", "label": T("L = Z·sin φ / (2πf), µH"), "expr": "Z * sind(0.036 * dt) / (2 * pi * 0.1)"},
                 {"id": "R", "label": T("R = Z·cos φ, Ω"), "expr": "Z * cosd(0.036 * dt)"}],
     "plot": {"x": "Vs", "y": "V", "fit": "line0", "fits": ["line0", "line"]},
     "readouts": ["v_w", "v_s", "delay", "r_ohm"]},
    {"id": "zvs", "atlas": "soft", "title": T("When does a leg switch softly?"),
     "goal": T("For each load, read each leg's drain voltage where its gate–source voltage crosses its threshold "
               "V_GS(th), when the channel starts to conduct; find the load above which each leg turns on at zero "
               "voltage, at the dead time you choose."),
     "hint": T("AN201709 recognises zero-voltage switching by the absence of the Miller plateau in v_GS: the drain must "
               "be at zero before the channel conducts; the leading leg (A–B) switches after the freewheeling "
               "interval, the lagging leg (C–D) at the end of the power transfer; a leg is soft when both its "
               "transitions are; try the dead times on the axis, the P7, and the bridge without the resonant "
               "inductor"),
     "instruments": ["load", "deadset", "vth_b", "vth_a", "vth_d", "vth_c", "vds_b", "vds_d", "e_b", "e_b1"],
     "columns": [{"id": "load", "label": T("load, %"), "from": "load"},
                 {"id": "td", "label": T("t_d, ns"), "from": "deadset"},
                 {"id": "VB", "label": T("V_DS B at V_GS(th), V"), "from": "vth_b"},
                 {"id": "VA", "label": T("V_DS A at V_GS(th), V"), "from": "vth_a"},
                 {"id": "VD", "label": T("V_DS D at V_GS(th), V"), "from": "vth_d"},
                 {"id": "VC", "label": T("V_DS C at V_GS(th), V"), "from": "vth_c"},
                 {"id": "EB", "label": T("E_on B (10X), µJ"), "from": "e_b"},
                 {"id": "EB1", "label": T("E_on B (1X), µJ"), "from": "e_b1"}],
     "plot": {"x": "load", "y": "VB", "fit": "line", "fits": ["line", "quadratic"]},
     "readouts": ["vth_lead", "vth_lead2", "vth_lag", "vth_lag2", "qm_lead", "vds_lead", "vds_lag", "valley_lead",
                  "tvalley_lead", "i_lead", "i_lead2", "i_lag", "i_lag2", "e_lead", "qrr_lead"]},
    {"id": "deadtime", "atlas": "inverter", "title": T("Dead time and distortion"),
     "goal": T("Measure the output's 50 Hz amplitude and its distortion at each dead time; find how much amplitude each "
               "microsecond of dead time costs."),
     "hint": T("in the dead time the load's current flows through a body diode, so the leg's voltage is the current's, "
               "not the command's; a dead time of 0 lets both switches of a leg conduct at once"),
     "instruments": ["deadinv", "v1", "thd"],
     "columns": [{"id": "td", "label": T("t_d, µs"), "from": "deadinv"},
                 {"id": "V1", "label": T("V₁, V"), "from": "v1"},
                 {"id": "THD", "label": T("THD, %"), "from": "thd"}],
     "plot": {"x": "td", "y": "V1", "fit": "line", "fits": ["line", "line0", "quadratic"]},
     "laws": [{"x": "td", "y": "V1", "model": "line", "quantity": "slope",
               "label": T("slope of the fundamental against the dead time"), "unit": T("V/µs"), "reference": "slope"}],
     "readouts": ["v1_amp", "v1_ideal", "thd", "v3_amp", "v5_amp", "i_through", "q_through"]},
]

WORKSHEET = {
    "basis": [
        {"text": T("The bench is Infineon's published 800 W converter; its words on the transitions:"),
         "source": "Infineon AN201709, 800 W ZVS phase shift full bridge evaluation board, rev. 1.1 (2025-11-28), §2.1.1",
         "quote": "In order to reach a zero-voltage turn-on, the energy stored in the resonant inductance is used to "
                  "discharge the output capacitance of MOSFET C and charge the output capacitance of MOSFET D",
         "quote_lang": "en"},
        {"text": T("Why the two legs differ:"),
         "source": "Infineon AN201709, rev. 1.1, §2.1.1",
         "quote": "This is because C–D starts a ZVS transition after a power transfer phase, so with more resonant "
                  "energy available compared to A–B, which starts the transition before the power transfer.",
         "quote_lang": "en"},
        {"text": T("Its measurements, which the bench is checked against:"),
         "source": "Infineon AN201709, rev. 1.1, §5.1 and §3.3.1",
         "quote": "the minimum load current needed to achieve ZVS. This corresponds to around 24% of full load … which "
                  "corresponds to around 89% of full load … Magnetizing inductance 2–10 2.1 mH +/- 20% @ 100 kHz, "
                  "0.5 Vrms",
         "quote_lang": "en"},
    ],
    "goal": T("Measure a transformer's two inductances, find when each leg of a phase-shifted full bridge switches at "
              "zero voltage, and how the dead time distorts an inverter's output."),
    "bench": [
        T("Part 1: AN201709's transformer module, a function generator (Tektronix AFG1022, 50 Ω) at 100 kHz and 0.5 V "
          "RMS, a 10 Ω sense resistor, a two-channel oscilloscope (TDS2002B with 10X probes) and a Fluke 87V ohmmeter. "
          "Either winding can be driven, the other open or shorted."),
        T("Part 2: AN201709's converter, 400 V to 12 V at 100 kHz, at seven loads, with its CFD7 or with the P7, with or "
          "without the 21 µH resonant inductor; the scope shows each leg's drain and gate voltages and the primary "
          "current through the transition; the dead time is the axis."),
        T("Part 3: an H-bridge of four CFD7 on 400 V, sine–triangle PWM at 10 kHz (bipolar or unipolar), an LC filter "
          "and a 51.2 Ω load at 50 Hz; the dead time 0, 0.1, 0.3 or 1 µs; the output's spectrum."),
    ],
    "procedure": [
        T("Part 1: with the primary driven and the secondary open, read V, V_sense, Δt and the ohmmeter; compute Z, φ, "
          "L and R. Repeat with the secondary shorted, then drive the secondary."),
        T("Part 2: at each load read V_DS of B, A, D and C where each gate–source voltage crosses V_GS(th), at 200 ns; "
          "plot them against the load and find each leg's threshold (a leg is soft when both its transitions are); "
          "repeat at other dead times, with the P7 and without the resonant inductor."),
        T("Part 3: at each dead time read the fundamental's amplitude and the THD; plot V₁ against the dead time and "
          "fit a line."),
    ],
    "record": [
        T("each part's table with every reading and its error"),
        T("part 1: which inductance each set-up gives, and the module's printed values beside them"),
        T("part 2: each leg's threshold load at each dead time, and AN201709's 24 % and 89 % beside them"),
        T("part 3: the plot of V₁ against the dead time with your fit, and your explanation of its slope"),
    ],
    "record_rows": 14,
    "variants": [
        {"id": "cfd7", "label": T("Part 2: the board as built (CFD7, 21 µH)"), "steps": ["zvs"],
         "values": {"zvs": {"bridge_c": "cfd7_lr"}},
         "text": {"goal": T("Find the load above which each leg of AN201709's converter switches at zero voltage."),
                  "procedure": [T("Read V_DS of B, A, D and C where each gate crosses V_GS(th) at every load at "
                                  "200 ns; find each leg's threshold and compare it with 24 % and 89 %.")]}},
        {"id": "p7", "label": T("Part 2: the P7 in place of the CFD7"), "steps": ["zvs"],
         "values": {"zvs": {"bridge_c": "p7_lr"}}},
        {"id": "no_lr", "label": T("Part 2: without the resonant inductor"), "steps": ["zvs"],
         "values": {"zvs": {"bridge_c": "cfd7_none"}}},
        {"id": "unipolar", "label": T("Part 3: unipolar PWM"), "steps": ["deadtime"],
         "values": {"deadtime": {"mod_c": "unipolar"}}},
    ],
}

#: the Watch captions' numbers, read off the recording (tests/test_u45_screens.py checks them against it)
WATCH = {"shift": 3.72, "an": 3.66, "i_lead": 2.7, "i_lag": 3.9}   # review 2026-12-06 U1: the clamped bench (was 3.70, 2.9, 2.8)

VIZ = {
    "id": "u45_power_electronics",
    "title": T("Transformer, inverter and soft switching"),
    "summary": T("A transformer's two inductances and its core's saturation, an inverter's phase switching with its dead "
                 "time, and the soft switching of Infineon's published 800 W phase-shifted full bridge, computed from "
                 "its parts' data and checked against its measured thresholds."),
    "purpose": T("The university's power-electronics bench: real parts, a published converter, the instruments of a "
                 "laboratory; measure, fit, compare with the manufacturer's measurements; the teacher judges."),
    "version": "1.0",
    "schema": SCHEMA,
    "simulation": Simulation,
    "audience": "university",
    "section": "electromagnetism",
    "ui": "standard",
    "teaser": T("By the board's own criterion, no Miller plateau, the leading leg switches softly from 89 % of full load, as AN201709 measured; the lagging leg from 40 % here, about a quarter on the board."),
    "courses": [{"text": T("R. W. Erickson, D. Maksimović, Fundamentals of Power Electronics, 2nd ed. (2001)"),
                 "chapters": T("magnetics, inverters, resonant conversion and soft switching")},
                {"text": T("Infineon AN201709, 800 W ZVS phase shift full bridge evaluation board, rev. 1.1 (2025)"),
                 "chapters": "2.1, 3.3, 4.1–4.4, 5.1"}],
    # s46_oscillating_circuit added at EX4 (I4): it lists u45
    "related": ["U12", "s26_lamp_circuit", "s32_ac_filter", "u46_electrons_in_wire", "s46_oscillating_circuit"],
    "recordings": [
        {"id": "converter", "preset": "psfb", "seconds": 10, "fps": 20, "speed": 1e-6, "seed": 1, "poster": 5,
         "captions": [
             {"at": 0.0, "text": T("AN201709's converter at full load: 400 V in, 12 V and 67 A out, one 10 µs period. "
                                   "The bench found the phase shift that holds 12 V: {s:.2f} µs (the board's "
                                   "controller: about {a:.2f} µs).", s=WATCH["shift"], a=WATCH["an"]), "hold": 3.0},
             {"at": 2.0, "text": T("A and D conduct: the power transfer. Then D turns off and the primary's "
                                   "{i:.1f} A swings the lagging leg to the other rail before C's gate turns on.",
                                   i=WATCH["i_lag"])},
             {"at": 5.0, "text": T("A turns off with {i:.1f} A in the primary: only the inductors' energy swings the "
                                   "leading leg; B turns on at zero voltage only if it was enough.",
                                   i=WATCH["i_lead"])},
             {"at": 7.5, "text": T("B and C transfer the next half period; the synchronous rectifiers swap.")}]},
    ],
    "screens": [
        {"id": "watch", "kind": "watch", "recording": "converter"},
        {"id": "transformer", "kind": "explore", "label": T("Transformer"), "preset": "transformer", "fixed": {},
         "controls": [dict(_CORE), _FREQ, dict(_DRIVE), dict(_SEC)],
         "time": "axis", "axis": _PHASE_AXIS, "stop": {"frames": "all"},
         "overlays": ["voltages"], "traces": 0,
         "readouts": ["v1", "i1", "v2", "i_m", "b_mt", "b_peak", "p_core", "p_cu"]},
        {"id": "inverter", "kind": "explore", "label": T("Inverter"), "preset": "inverter",
         "fixed": {"f_sw_khz": 10.0, "m_a": 0.9},
         "controls": [dict(_MOD),
                      {"param": "dead_ns", "values": [0.0, 100.0, 300.0, 1000.0], "default": 300.0,
                       "label": T("Dead time"), "unit": T("ns")}],
         "time": "axis", "axis": _PHASE_AXIS, "stop": {"frames": "all"},
         "overlays": ["voltages"], "traces": 0,
         "readouts": ["v_out", "v_bridge", "i_l", "v1_amp", "v1_ideal", "thd", "i_through"]},
        {"id": "soft", "kind": "explore", "label": T("Soft switching"), "preset": "psfb", "fixed": {},
         "controls": [dict(_LOAD), dict(_BRIDGE)],
         "time": "axis", "axis": _DEAD_AXIS, "stop": {"frames": "all"},
         "overlays": ["voltages"], "traces": 0,
         "readouts": ["shift_us", "i_lead", "i_lag", "vds_lead", "vds_lag", "e_lead", "e_lag", "efficiency"]},
        {"id": "lab", "kind": "lab", "instruments": INSTRUMENTS, "steps": STEPS, "worksheet": WORKSHEET},
    ],
}
