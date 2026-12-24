# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S46: the oscillating circuit, resonance and the transformer (school, FRP grade 11; EX4 design
``lfphys/sources/explore_EX4_2026-12-07_design.md`` §1, §3, §5–§7; step W46).

What the run computes (README.md of this folder has the model in full): LD Didactic's demountable transformer kit —
the coils 562 18, 562 13, 562 14, 562 15 with their printed turns, resistance and air inductance, the U-core 562 11
with its yoke as the energy-based hysteresis model fitted to LD's published loop with the laminations' eddy currents
(``lfphys.theories.models.iron_core``), the leakage and the open core from the 3-D field tabulated offline
(``lfphys.core.em.magnetostatics``; ``engine/ms_tables.py``) — with WIMA MKS 4 capacitors and Vishay PR02 resistors
(``lfphys.theories.models.circuit_parts``), the laboratory supply E3610A, the generator AFG1022, the oscilloscope
TDS2002B with its 10X probes, the Fluke 87V and the school's AC supply Block VC 10/1/9
(``lfphys.theories.models.instruments_electric``), solved by the engine's network solver
(``lfphys.theories.approx.circuits``): a capacitor's free oscillation in the coil (air, closed core, open core), the
series circuit's periodic steady state at each frequency of the generator, and the transformer's periodic steady
state at 50 Hz under its load; and LD's own «Overhead line model» VP3.4.5.8 (step W46b, the owner's choice after
review R-S4c P3): the power supply 521 488 at 6 or 8 V (an ideal source) feeds the bulb 505 11, 2.5 V 0.1 A
(``lfphys.theories.models.circuit_devices``: a tungsten filament heated by its current, sized from the rating at an
assumed 2500 K) over a line with an STE resistor in each conductor, directly or through 1 : 4 or 1 : 8 step-up and
step-down transformers on two of LD's U-cores.

The screens: Watch (``free``: the air coil; ``iron``: the closed core; ``transformer``: 250 : 250 under three loads),
Explore «Free oscillations» (time), «Resonance» (an axis over the generator's frequency), «Transformer» (time, a 50 Hz
sweep), «Power line» (time, a 50 Hz sweep), and Lab work in three parts (alternating current in a series RLC circuit; the period of free oscillations; a
transformer's ratio), nothing hidden and nothing judged, with a task sheet the teacher may change. No law parameter
(school).
"""

from __future__ import annotations

import math

import numpy as np
from lfviz.headless import PointRefused
from lfviz.params import Param, Schema
from lfviz.sim import Simulation as BaseSimulation

from lfphys.i18n import T
from lfphys.theories.models import circuit_devices as CD
from lfphys.theories.models import instruments_electric as M

from .engine import bench as B
from .engine import kit

COIL_LABELS = {k: T("{c} ({n} turns)", c=kit.coil_label(k), n=kit.turns(k)) for k in kit.COIL_KEYS}
CORE_LABELS = {"none": T("no core (air)"), "closed": T("U-core with its yoke"), "open": T("U-core, yoke removed")}
LOAD_LABELS = {"open": T("open"), "r100": T("100 Ω"), "r10": T("10 Ω"), "r1": T("1 Ω"), "short": T("a short")}
VM_LABELS = {"R": T("across R"), "coil": T("across the coil"), "C": T("across C"), "all": T("across all three"),
             "RL": T("across R and the coil")}
CLIP_LABELS = {"return": T("at the generator's return"), "far": T("at the coil's far end")}
VM1_LABELS = {"coil": T("at the coil's sockets"), "supply": T("at the supply's sockets")}
TRANS_LABELS = {"direct": T("direct"), "x4": T("1 : 4 (250 : 1000)"), "x8": T("1 : 8 (125 : 1000)")}
RLINE_LABELS = {0.0: T("0 Ω (the leads)"), 10.0: T("10 Ω"), 47.0: T("47 Ω"), 100.0: T("100 Ω")}
USET_LABELS = {6.0: T("6 V"), 8.0: T("8 V")}
C_ALL = [0.1, 0.22, 0.47, 1.0, 2.2, 4.7, 10.0]
def lab_freqs(C_uF: float) -> list:
    """Lab part 1's 15 log-spaced frequencies from 200 Hz: to 2 kHz (the 87V's AC amperes' band, its resonance 839 Hz
    inside) for 1 µF; to 3 kHz for 0.1 µF, whose resonance (2.65 kHz) lies beyond the band: there the ammeter gives no
    specified reading (way 6, review R-S4b and the browser check of 2026-12-09)."""
    top = 3000.0 if C_uF < 0.5 else 2000.0
    return [float(f"{200.0 * (top / 200.0) ** (k / 14.0):.4g}") for k in range(15)]
N_SWEEP = 8             # ± semitones around the resonance estimate on the iron: 17 frequencies (2^(k/12), ±⅔ octave;
                        # the iron's resonance moves by a factor √(2465/1490) = 1.29 with the amplitude: ±0.37 octave)
PEAKS_MAX = 30          # Lab part 2: cursor 1 on at most 30 successive peaks
PEAKS_SPAN = 5          # cursor 2 also five peaks on: Δt over five periods, its record point shared by five
DIG = 7

SCHEMA = Schema([
    Param("bench", T("Bench"), "select", "ring",
          options=[("ring", T("free oscillations")), ("series", T("a series circuit on the generator")),
                   ("transformer", T("a transformer on the school's supply")),
                   ("line", T("a model of a power line"))]),
    Param("coil", T("Coil"), "select", "562_15", options=[(k, COIL_LABELS[k]) for k in ("562_14", "562_15")],
          show_if={"bench": ["ring", "series"]},
          help=T("LD Didactic's coils for the U-core: their turns, DC resistance and inductance without core as "
                 "printed on them.")),
    Param("core", T("Coil's core"), "select", "none", options=list(CORE_LABELS.items()), show_if={"bench": ["ring", "series"]},
          help=T("LD Didactic's laminated U-core 562 11 with its yoke (its published hysteresis loop), or with the yoke "
                 "removed (the field around it computed in 3-D), or no core.")),
    Param("C_uF", T("Capacitor"), "select", 1.0, unit=T("µF"), options=[(c, T("{c} µF", c=f"{c:g}")) for c in C_ALL],
          show_if={"bench": ["ring", "series"]},
          help=T("A WIMA MKS 4 polyester film capacitor (63 V): its dielectric loss and absorption from WIMA's typical "
                 "values.")),
    Param("R", T("Resistor"), "select", 0.0, unit=T("Ω"),
          options=[(0.0, T("none (a lead)")), (10.0, T("10 Ω")), (47.0, T("47 Ω"))], show_if={"bench": ["ring", "series"]},
          help=T("A Vishay PR02 resistor in series (±5 %, at its marked value).")),
    Param("V", T("Charge"), "select", 10.0, unit=T("V"), options=[(2.0, T("2 V")), (5.0, T("5 V")), (10.0, T("10 V"))],
          show_if={"bench": ["ring"]}, help=T("The laboratory supply E3610A's setting: the capacitor is charged to it.")),
    Param("ring", T("Screen"), "select", "time", options=[("time", T("in time")), ("peaks", T("the cursors on the peaks"))],
          show_if={"bench": ["ring"]}),
    Param("Vpp", T("Generator's amplitude"), "select", 10.0, unit=T("Vpp"),
          options=[(1.0, T("1 Vpp")), (10.0, T("10 Vpp"))], show_if={"bench": ["series"]},
          help=T("The AFG1022's sine as its display reads it with the load set to High Z: its EMF behind its 50 Ω.")),
    Param("sweep", T("Frequencies"), "select", "around",
          options=[("around", T("around the resonance")), ("lab", T("from 200 Hz, with the meters"))],
          show_if={"bench": ["series"]}),
    Param("vm", T("Voltmeter"), "select", "all", options=list(VM_LABELS.items()), show_if={"sweep": ["lab"]}),
    Param("clip", T("CH2's reference clip"), "select", "return", options=list(CLIP_LABELS.items()),
          show_if={"sweep": ["lab"]}),
    Param("primary", T("Primary coil"), "select", "562_13", options=[(k, COIL_LABELS[k]) for k in kit.PRIMARIES],
          show_if={"bench": ["transformer"]}),
    Param("secondary", T("Secondary coil"), "select", "562_13", options=[(k, COIL_LABELS[k]) for k in kit.COIL_KEYS],
          show_if={"bench": ["transformer"]}),
    Param("yoke", T("Yoke"), "bool", True, show_if={"bench": ["transformer"]},
          help=T("The U-core closed by its yoke, or the yoke removed.")),
    Param("load", T("Load"), "select", "r10", options=list(LOAD_LABELS.items()), show_if={"bench": ["transformer"]},
          help=T("PHYWE slide rheostats (10 Ω, 4 A; 100 Ω, 1.25 A): their whole winding, or the 10 Ω one's slider at "
                 "1 Ω; or the secondary open, or shorted by a lead.")),
    Param("meters", T("Meters"), "select", "scope", options=[("scope", T("the oscilloscope")),
                                                            ("volts", T("the oscilloscope and two voltmeters")),
                                                            ("lab", T("the oscilloscope and four multimeters"))],
          show_if={"bench": ["transformer"]}),
    Param("vm1", T("Primary's voltmeter"), "select", "coil", options=list(VM1_LABELS.items()),
          show_if={"meters": ["volts", "lab"]}),
    Param("transmission", T("Transmission"), "select", "direct", options=list(TRANS_LABELS.items()),
          show_if={"bench": ["line"]},
          help=T("LD's «Overhead line model»: the line joins the supply to the lamp directly, or LD's coils 562 13 "
                 "(250 turns, or 125 between its terminals A and M) → 562 15 (1000 turns) on a U-core step the voltage "
                 "up at the supply and a second pair steps it down at the lamp.")),
    Param("R_line", T("Resistor in each line conductor"), "select", 47.0, unit=T("Ω"), options=list(RLINE_LABELS.items()),
          show_if={"bench": ["line"]},
          help=T("LD's STE resistors, one in each of the line's two conductors (LD's set: 47 Ω, 577 28; also 10 Ω, "
                 "577 20, and 100 Ω, 577 32); 0 Ω: the conductors' leads alone.")),
    Param("U_set", T("Supply"), "select", 8.0, unit=T("V"), options=list(USET_LABELS.items()), show_if={"bench": ["line"]},
          help=T("LD's power supply 521 488, its AC output in 2 V steps: LD's experiment uses 8 V, and 6 V with 1 : 8.")),
], presets={
    "free": {"label": T("A capacitor discharges into the air coil"),
             "params": {"bench": "ring", "coil": "562_15", "core": "none", "C_uF": 1.0, "R": 0.0, "V": 5.0}},
    "free10": {"label": T("Free oscillations"),
               "params": {"bench": "ring", "coil": "562_15", "core": "none", "C_uF": 1.0, "R": 0.0, "V": 10.0}},
    "iron": {"label": T("The same coil on the closed U-core"),
             "params": {"bench": "ring", "coil": "562_15", "core": "closed", "C_uF": 10.0, "R": 0.0, "V": 10.0}},
    "period": {"label": T("The period of free oscillations"),
               "params": {"bench": "ring", "ring": "peaks", "coil": "562_15", "core": "none", "C_uF": 1.0, "R": 0.0,
                          "V": 10.0}},
    "resonance": {"label": T("Resonance"),
                  "params": {"bench": "series", "coil": "562_15", "core": "none", "C_uF": 1.0, "R": 0.0,
                             "Vpp": 10.0}},
    "rlc": {"label": T("Alternating current in a series RLC circuit"),
            "params": {"bench": "series", "sweep": "lab", "coil": "562_15", "core": "none", "C_uF": 1.0, "R": 10.0,
                       "Vpp": 10.0, "vm": "all", "clip": "return"}},
    "xf_open": {"label": T("A transformer, the secondary open"),
                "params": {"bench": "transformer", "primary": "562_13", "secondary": "562_13", "yoke": True,
                           "load": "open"}},
    "transformer": {"label": T("A transformer under load"),
                    "params": {"bench": "transformer", "primary": "562_13", "secondary": "562_13", "yoke": True,
                               "load": "r10"}},
    "ratio": {"label": T("A transformer's ratio"),
              "params": {"bench": "transformer", "primary": "562_13", "secondary": "562_15", "yoke": True,
                         "load": "open", "meters": "volts", "vm1": "coil"}},
    "line": {"label": T("A model of a power line"),
             "params": {"bench": "line", "transmission": "direct", "R_line": 47.0, "U_set": 8.0}},
    "currents": {"label": T("A transformer's currents"),
                 "params": {"bench": "transformer", "primary": "562_13", "secondary": "562_13", "yoke": True,
                            "load": "r1", "meters": "lab", "vm1": "coil"}},
})


def sweep_freqs(coil: str, core: str, C: float) -> list:
    """The frequencies of the «Resonance» screen (41 for the air coil, 2^(1/20) apart, an octave each way; 17
    on the iron, a semitone apart, ⅔ of an octave each way) of the resonance
    estimate 1/(2π√(LC)): the air coil's printed L; on the closed core the 1-D model's inductance at a mid-range
    amplitude permeability (1900: the fitted model's runs from 1490 at the origin to 2465) — an estimate that only
    places the sweep (the run finds the resonance)."""
    c = kit.COILS[coil]
    L = c["L_air"] if core == "none" else kit.closed_L_estimate(coil)
    f0 = 1.0 / (2.0 * math.pi * math.sqrt(L * C))
    if core == "none":       # the linear bench (cheap): 41 frequencies, 2^(1/20) apart (3.5 %), an octave each way
        return [float(f"{f0 * 2.0 ** (k / 20.0):.6g}") for k in range(-20, 21)]
    return [float(f"{f0 * 2.0 ** (k / 12.0):.6g}") for k in range(-N_SWEEP, N_SWEEP + 1)]


def _r(x, digits: int = DIG):
    if x is None:
        return None
    x = float(x)
    if not math.isfinite(x):
        return None
    return 0.0 if x == 0.0 else float(f"{x:.{digits}g}")


def _meter_text(r, unit_suffix=" ~") -> str:
    return "OL" if r.shown is None else f"{r.text} {r.unit}{unit_suffix}"


# --- the measurables ------------------------------------------------------------------------------------------------
MEAS_RING = [
    {"id": "t_s", "label": T("Time since the switch"), "unit": "s"},
    {"id": "U_C", "label": T("Capacitor's voltage"), "unit": "V"},
    {"id": "I_L", "label": T("Coil's current"), "unit": "mA"},
    {"id": "U_R", "label": T("Scope CH2: the resistor's voltage"), "unit": "V"},
    {"id": "W_C", "label": T("Energy in the capacitor"), "unit": "µJ"},
    {"id": "W_L", "label": T("Energy in the coil and its core"), "unit": "µJ"},
    {"id": "Q_cu", "label": T("Lost so far: the coil's winding"), "unit": "µJ"},
    {"id": "Q_hyst", "label": T("Lost so far: the core's hysteresis"), "unit": "µJ"},
    {"id": "Q_eddy", "label": T("Lost so far: the core's eddy currents"), "unit": "µJ"},
    {"id": "Q_cap", "label": T("Lost so far: the capacitor's dielectric"), "unit": "µJ"},
    {"id": "Q_R", "label": T("Lost so far: the resistor and the leads"), "unit": "µJ"},
    {"id": "T_last", "label": T("The last period (two zero crossings)"), "unit": "s", "ref": "T_th",
     "ref_label": T("2π√(LC)")},
    {"id": "T_th", "label": T("2π√(LC) with the coil's single L"), "unit": "s"},
    {"id": "U_amp", "label": T("The swing over the last period"), "unit": "V"},
]
MEAS_PEAKS = [
    {"id": "t_s", "label": T("Cursor 1: the peak's moment"), "unit": "s"},
    {"id": "n_peak", "label": T("The peak's number"), "unit": ""},
    {"id": "dt", "label": T("Scope: Δt from this peak to the next"), "unit": "s", "sigma": "dt_err"},
    {"id": "dt_err", "label": T("Δt's resolution: one record point"), "unit": "s"},
    {"id": "dt5", "label": T("Scope: Δt from this peak to the fifth one on"), "unit": "s", "sigma": "dt_err"},
    {"id": "U_pk", "label": T("Scope: CH1 at cursor 1"), "unit": "V", "sigma": "U_pk_err",
              "error_note": T("the manual's DC measurement accuracy: ±(3 % of the reading + 0.1 division + 1 mV)")},
    {"id": "U_pk_err", "label": T("CH1's accuracy"), "unit": "V"},
    {"id": "C_mark", "label": T("Capacitor's marked capacitance"), "unit": T("µF"), "sigma": "C_tol"},
    {"id": "C_tol", "label": T("Its tolerance (±20 %)"), "unit": T("µF")},
]
MEAS_SERIES = [
    {"id": "f", "label": T("Generator's frequency"), "unit": "Hz"},
    {"id": "I", "label": T("Current (rms)"), "unit": "A"},
    {"id": "U_g", "label": T("Generator's terminals (rms)"), "unit": "V"},
    {"id": "U_R", "label": T("Across R (rms)"), "unit": "V"},
    {"id": "U_L", "label": T("Across the coil (rms)"), "unit": "V"},
    {"id": "U_C", "label": T("Across C (rms)"), "unit": "V"},
    {"id": "phase", "label": T("The current's phase against the generator's terminals"), "unit": "°"},
]
MEAS_SERIES_LAB = MEAS_SERIES + [
    {"id": "U_vm", "label": T("Voltmeter (87V, AC volts)"), "unit": "V", "sigma": "U_vm_err"},
    {"id": "U_vm_err", "label": T("Voltmeter's accuracy"), "unit": "V"},
    {"id": "I_am", "label": T("Ammeter (87V, AC amperes, mA input)"), "unit": "A", "sigma": "I_am_err"},
    {"id": "I_am_err", "label": T("Ammeter's accuracy"), "unit": "A"},
    {"id": "pp1", "label": T("Scope: Pk-Pk of CH1"), "unit": "V", "sigma": "pp1_err"},
    {"id": "pp1_err", "label": T("Pk-Pk's accuracy"), "unit": "V"},
    {"id": "pp2", "label": T("Scope: Pk-Pk of CH2"), "unit": "V", "sigma": "pp2_err"},
    {"id": "pp2_err", "label": T("Pk-Pk's accuracy"), "unit": "V"},
    {"id": "f_set", "label": T("Generator's frequency setting"), "unit": "Hz"},
]
MEAS_XFMR = [
    {"id": "t_s", "label": T("Time on the scope's screen"), "unit": "s"},
    {"id": "u1", "label": T("Primary's voltage"), "unit": "V"},
    {"id": "u2", "label": T("Secondary's voltage"), "unit": "V"},
    {"id": "i1", "label": T("Primary's current"), "unit": "A"},
    {"id": "i2", "label": T("Secondary's current"), "unit": "A"},
    {"id": "U1", "label": T("Primary: U₁ (rms)"), "unit": "V"},
    {"id": "U2", "label": T("Secondary: U₂ (rms)"), "unit": "V"},
    {"id": "ratio", "label": T("U₂/U₁"), "unit": "", "ref": "n", "ref_label": T("N₂/N₁")},
    {"id": "n", "label": T("N₂/N₁"), "unit": ""},
    {"id": "I1", "label": T("Primary: I₁ (rms)"), "unit": "A"},
    {"id": "I2", "label": T("Secondary: I₂ (rms)"), "unit": "A"},
    {"id": "I_ratio", "label": T("I₁/I₂"), "unit": "", "ref": "n", "ref_label": T("N₂/N₁")},
    {"id": "I_mag", "label": T("Magnetising current (rms, the core's mmf over N₁)"), "unit": "A"},
    {"id": "B_hat", "label": T("Core's flux density: amplitude"), "unit": "T"},
    {"id": "P1", "label": T("Power into the primary"), "unit": "W"},
    {"id": "P2", "label": T("Power out of the secondary"), "unit": "W"},
    {"id": "Pcu", "label": T("Loss: the windings' copper"), "unit": "W"},
    {"id": "P_hyst", "label": T("Loss: the core's hysteresis"), "unit": "W"},
    {"id": "P_eddy", "label": T("Loss: the core's eddy currents"), "unit": "W"},
    {"id": "eff", "label": T("Efficiency P₂/P₁"), "unit": ""},
    {"id": "N1", "label": T("Primary's turns (printed)"), "unit": ""},
    {"id": "N2", "label": T("Secondary's turns (printed)"), "unit": ""},
]
MEAS_XFMR_LAB = MEAS_XFMR + [
    {"id": "U1_vm", "label": T("Voltmeter 1 (87V, AC volts) on the primary"), "unit": "V", "sigma": "U1_vm_err",
            "error_note": T("the manual's accuracy for the range and the frequency (none below 3 % of the range)")},
    {"id": "U1_vm_err", "label": T("Voltmeter 1's accuracy"), "unit": "V"},
    {"id": "U2_vm", "label": T("Voltmeter 2 (87V, AC volts) on the secondary"), "unit": "V", "sigma": "U2_vm_err",
            "error_note": T("the manual's accuracy for the range and the frequency (none below 3 % of the range)")},
    {"id": "U2_vm_err", "label": T("Voltmeter 2's accuracy"), "unit": "V"},
    {"id": "I1_am", "label": T("Ammeter 1 (87V, AC amperes, A input)"), "unit": "A", "sigma": "I1_am_err",
            "error_note": T("the manual's accuracy, specified from 45 Hz to 2 kHz and from 15 % of the 10 A range (3 % of the 6 A range)")},
    {"id": "I1_am_err", "label": T("Ammeter 1's accuracy"), "unit": "A"},
    {"id": "I2_am", "label": T("Ammeter 2 (87V, AC amperes, A input)"), "unit": "A", "sigma": "I2_am_err",
            "error_note": T("the manual's accuracy, specified from 45 Hz to 2 kHz and from 15 % of the 10 A range (3 % of the 6 A range)")},
    {"id": "I2_am_err", "label": T("Ammeter 2's accuracy"), "unit": "A"},
]
#: Lab part 3: the two voltmeters alone (no ammeter in the windings' circuits)
MEAS_XFMR_VOLTS = [m for m in MEAS_XFMR_LAB if not m["id"].startswith(("I1_am", "I2_am"))]
MEAS_LINE = [
    {"id": "t_s", "label": T("Time on the scope's screen"), "unit": "s"},
    {"id": "u_lamp", "label": T("Lamp's voltage"), "unit": "V"},
    {"id": "T_f", "label": T("Filament's temperature"), "unit": "K"},
    {"id": "U_supply", "label": T("Supply's terminals: U (rms)"), "unit": "V"},
    {"id": "U_high", "label": T("Line's voltage at the station's end (rms)"), "unit": "V"},
    {"id": "U_drop", "label": T("Line's voltage drop (rms)"), "unit": "V"},
    {"id": "I_line", "label": T("Line's current (rms)"), "unit": "A"},
    {"id": "U_lamp", "label": T("Lamp: U (rms)"), "unit": "V"},
    {"id": "I_lamp", "label": T("Lamp's current (rms)"), "unit": "A"},
    {"id": "P_rated", "label": T("Lamp's power over its rated 0.25 W"), "unit": ""},
    {"id": "P_supply", "label": T("Power from the supply"), "unit": "W"},
    {"id": "P_line", "label": T("Loss in the line: I²R of its resistors and leads"), "unit": "W"},
    {"id": "P_xfmr", "label": T("Loss in the two transformers"), "unit": "W"},
    {"id": "P_lamps", "label": T("Power delivered to the lamp"), "unit": "W"},
    {"id": "eff", "label": T("Share of the supply's power delivered to the lamp"), "unit": ""},
    {"id": "lumens", "label": T("Lamp's light (luminous flux, mean)"), "unit": "lm"},
    {"id": "light_pct", "label": T("Lamp's light (luminous flux): its share of the flux at 2.5 V"), "unit": "%"},
    {"id": "T_lamp", "label": T("Filament's temperature (mean)"), "unit": "K"},
    {"id": "life_lo_min", "label": T("A real bulb's life, estimate: shortest (its filament at the rating assumed at "
                                     "2700 K)"), "unit": "min"},
    {"id": "life_hi_min", "label": T("A real bulb's life, estimate: longest (2300 K assumed)"), "unit": "min"},
    {"id": "life_ratio", "label": T("Its life over its life at the rating (2500 K assumed)"), "unit": ""},
]

_CACHE: dict = {}


def _cached(key, make):
    if key not in _CACHE:
        if len(_CACHE) > 8:
            _CACHE.pop(next(iter(_CACHE)))
        _CACHE[key] = make()
    return _CACHE[key]


def ring_bench(coil, core, C_uF, R, V) -> B.Ring:
    return _cached(("ring", coil, core, C_uF, R, V), lambda: B.Ring(coil, core, C_uF * 1e-6, R, V))


#: the life readout's range (minutes): beyond it the readout gives its reason, «over a million minutes»
LIFE_SHOWN_MIN = 1e6


def line_bench(transmission, R_line, U_set) -> B.PowerLine:
    return _cached(("line", transmission, float(R_line), float(U_set)),
                   lambda: B.PowerLine(transmission, R_line, U_set))


def transformer_bench(primary, secondary, yoke, load, lab=None, le=0.48) -> B.Transformer:
    key = ("xfmr", primary, secondary, bool(yoke), load, None if lab is None else tuple(sorted(lab.items())), le)
    return _cached(key, lambda: B.Transformer(primary, secondary, yoke, load, lab=lab, le=le))


class Simulation(BaseSimulation):
    default_speed = 0.004
    speed_range = (1e-5, 10.0)

    @classmethod
    def check_params(cls, params: dict) -> None:
        bench = params.get("bench", "ring")
        if bench in ("ring", "series") and params.get("core") == "open" and bench == "series":
            raise PointRefused(T("the resonance bench takes the air coil or the closed core"),
                               T("the open core's coil on the generator is not a set-up of this bench"))

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        self.p = dict(params)
        self.mode = params.get("bench", "ring")
        self.k_sent = -1
        self.checked = False
        self.t = 0.0
        self.events_sent = set()
        if self.mode == "ring":
            self._init_ring()
        elif self.mode == "series":
            self._init_series()
        elif self.mode == "line":
            self._init_line()
        else:
            self._init_xfmr()

    # --- the ring ----------------------------------------------------------------------------------------------------
    def _init_ring(self):
        p = self.p
        self.coil, self.core = p.get("coil", "562_15"), p.get("core", "none")
        self.C_uF, self.R, self.V = float(p.get("C_uF", 1.0)), float(p.get("R", 0.0)), float(p.get("V", 10.0))
        self.b = ring_bench(self.coil, self.core, self.C_uF, self.R, self.V)
        b = self.b
        self.peaks_mode = p.get("ring", "time") == "peaks"
        self.scope_t = b.t
        self.scope_rows = np.column_stack([b.t, b.ch1, b.ch2])
        self.dt_scope = b.dt
        self.default_speed = b.window / 10.0
        if self.peaks_mode:
            pk = b.peaks()
            amp0 = abs(b.U0)
            keep = [k for k in pk if b.u_c[k] >= 0.02 * amp0][:PEAKS_MAX + PEAKS_SPAN]
            self.pk = keep
            self.positions = [float(b.t[k]) for k in keep[:-PEAKS_SPAN]]
            if not self.positions:
                raise PointRefused(T("the ring has fewer than six peaks above 2 % of the charge on the screen"))

    # --- the series circuit ---------------------------------------------------------------------------------------
    def _init_series(self):
        p = self.p
        self.coil, self.core = p.get("coil", "562_15"), p.get("core", "none")
        self.C_uF, self.R, self.Vpp = float(p.get("C_uF", 1.0)), float(p.get("R", 0.0)), float(p.get("Vpp", 10.0))
        self.lab = p.get("sweep", "around") == "lab"
        lab = {"vm": p.get("vm", "all"), "clip": p.get("clip", "return")} if self.lab else None
        self.freqs = lab_freqs(self.C_uF) if self.lab else sweep_freqs(self.coil, self.core, self.C_uF * 1e-6)
        self.b = B.Series(self.coil, self.core, self.C_uF * 1e-6, self.R, self.Vpp, self.freqs, lab=lab,
                          lazy=True)
        self.default_speed = 1.0
        self.positions = list(self.freqs)
        self.f_shown = None

    # --- the transformer ------------------------------------------------------------------------------------------
    def _init_xfmr(self):
        p = self.p
        self.primary, self.secondary = p.get("primary", "562_13"), p.get("secondary", "562_13")
        self.yoke, self.load = bool(p.get("yoke", True)), p.get("load", "r10")
        self.xlab = p.get("meters", "scope") in ("volts", "lab")
        self.xam = p.get("meters", "scope") == "lab"          # the ammeters (A input) in the windings' circuits
        lab = {"vm1": p.get("vm1", "coil"), "am": "A" if self.xam else None} if self.xlab else None
        self.b = transformer_bench(self.primary, self.secondary, self.yoke, self.load, lab=lab)
        b = self.b
        n = B.N_PER
        reps = 2
        self.t2 = np.arange(reps * n + 1) * (b.T / n)
        self.idx2 = np.concatenate([np.arange(n)] * reps + [np.array([0])])
        self.scope = M.Oscilloscope(B.SCOPE, B.PROBE)
        u1 = (b.v["p1"] - b.v["p2"])[self.idx2]
        u2 = (b.v["s1"] - b.v["s2"])[self.idx2]
        self.ch1 = np.asarray(self.scope.trace(self.t2, u1, attenuation=10)["v"])
        self.ch2 = np.asarray(self.scope.trace(self.t2, u2, attenuation=10)["v"])
        self.scope_t = self.t2
        self.scope_rows = np.column_stack([self.t2, self.ch1, self.ch2])
        self.dt_scope = b.T / n
        self.sm = b.summary()
        self.default_speed = 0.01
        self.sens = None
        if self.yoke and not self.xlab and self.load == "open":   # the magnetising current's sensitivity (R-E4b L1)
            self.sens = {le: transformer_bench(self.primary, self.secondary, True, self.load, le=le).summary()
                         for le in kit.LE_SENSITIVITY if le != 0.48}
        if self.xlab:
            T_ = b.T
            tp = b.tp
            mm = b.meter
            a, bb = ("p1", "p2") if p.get("vm1", "coil") == "coil" else ("sa", "sb")
            self.r_vm1 = mm.read_ac(tp, b.v[a] - b.v[bb], 0.0, T_, frequency=B.F_MAINS)
            self.r_vm2 = mm.read_ac(tp, b.v[b.s_out] - b.v["s2"], 0.0, T_, frequency=B.F_MAINS)
            if self.xam:
                self.r_am1 = mm.read_ac(tp, b.i["AM1"], 0.0, T_, frequency=B.F_MAINS, quantity="A", terminal="A")
                self.r_am2 = mm.read_ac(tp, b.i["AM2"], 0.0, T_, frequency=B.F_MAINS, quantity="A", terminal="A")

    # --- the power line ---------------------------------------------------------------------------------------------
    def _init_line(self):
        p = self.p
        self.transmission = p.get("transmission", "direct")
        self.R_line, self.U_set = float(p.get("R_line", 47.0)), float(p.get("U_set", 8.0))
        self.core = "closed" if self.transmission != "direct" else "none"
        try:
            self.b = line_bench(self.transmission, self.R_line, self.U_set)
        except B.LampBurnsOut as exc:
            if exc.by == "ripple":
                hint = T("set the supply to 6 V, or step up 1 : 4 only. Here the filament's own equations on the "
                         "network's 50 Hz Thevenin equivalent (a second method, integrated by SciPy) reach it at a peak "
                         "of its 100 Hz ripple {m:.1f} ms after the start, on a quasi-static mean of {t:.0f} K ({p:.1f} "
                         "times the lamp's rated 0.25 W); LD's note: «At 8 V, the lamp may burn out»", m=1e3 * exc.ripple["t_melt"], t=exc.closed["T"],
                         p=exc.closed["P_lamps"] / 0.25)
            elif exc.run:
                hint = T("set the supply to 6 V, or step up 1 : 4 only. Here the run's filament reaches it on its way "
                         "to the steady state (its 100 Hz ripple on a mean of {t:.0f} K by the closed form, {p:.1f} times "
                         "the lamp's rated 0.25 W); LD's note: «At 8 V, the lamp may burn out»", t=exc.closed["T"], p=exc.closed["P_lamps"] / 0.25)
            else:
                hint = T("set the supply to 6 V, or put a resistor in each line conductor. Here the closed form's steady "
                         "state puts {u:.2f} V on the 2.5 V lamp, {p:.1f} times its rated 0.25 W; LD's note: «At 8 V, the "
                         "lamp may burn out»", u=exc.closed["U"],
                         p=exc.closed["P_lamps"] / 0.25)
            raise PointRefused(T("the lamp burns out: its filament reaches tungsten's melting point (3695 K)"),
                               hint) from None
        b = self.b
        n = B.N_PER
        reps = 2
        self.t2 = np.arange(reps * n + 1) * (b.T / n)
        # the period's samples repeated, its start drawn from its end sample (the same state: the period closes): the
        # first sample carries the secant's step of the filaments' temperature as an impulse in the probes' and the
        # line's capacitances (review R-S4c N4: 568 nA drawn in the 2.9 pF where 50 Hz gives 3 nA)
        k = np.arange(reps * n + 1) % n
        self.idx2 = np.where(k == 0, n, k)
        self.scope = M.Oscilloscope(B.SCOPE, B.PROBE)
        u1 = (b.v["la"] - b.v["lb"])[self.idx2]
        self.ch1 = np.asarray(self.scope.trace(self.t2, u1, attenuation=10)["v"])
        self.scope_t = self.t2
        self.scope_rows = np.column_stack([self.t2, self.ch1])
        self.dt_scope = b.T / n
        self.sm = b.summary()
        self.default_speed = 0.01

    # --- the axis --------------------------------------------------------------------------------------------------
    def axis_values(self):
        if self.mode == "series" or (self.mode == "ring" and self.peaks_mode):
            return list(self.positions)
        raise ValueError(T("this bench is played in time, not on an axis"))

    def engine_modules(self):
        mods = ["theories.approx.circuits", "theories.models.circuit_parts", "theories.models.instruments_electric",
                "theories.models.iron_core"]
        if (self.mode not in ("transformer", "line") and self.core == "open") or \
                (self.mode == "transformer" and not self.yoke):
            mods.append("core.em.magnetostatics")
        if self.mode == "line":
            mods += ["theories.models.circuit_devices", "tools.colour"]
        return mods

    # --- the header -------------------------------------------------------------------------------------------------
    def _approximations(self):
        out = [T("lumped elements (Kirchhoff's laws): the bench is about 1 m across, far below the wavelength at a few "
                 "kilohertz; the coils' own capacitance (not printed) left out: with 10–500 pF it moves a resonance by "
                 "at most ½·C_coil/C, 0.25 % with 0.1 µF"),
               T("the coils' printed values («approx.») taken as exact; the switch's contacts ideal (no bounce); the "
                 "leads 0.5 m of 0.5 mm² copper each")]
        core = self.core if self.mode != "transformer" else ("closed" if self.yoke else "open")
        if self.mode == "line":
            out = [T("lumped elements (Kirchhoff's laws): the bench is a few metres across, the wavelength at 50 Hz "
                     "6000 km; the coils' own capacitance (not printed; 10–500 pF) left out: at 50 Hz it would take "
                     "below 3·10⁻⁴ of a winding's current (500 pF at the 1 : 8 line's 43 V)"),
                   T("the coils' printed values («approx.») taken as exact; LD's leads 2.5 mm² copper, 50 and "
                     "100 cm, with their printed 1.8 mΩ contact resistance; the line's resistors at their marked "
                     "values (±5 %)")]
        if core == "closed":
            out.append(T("the closed core: the energy-based hysteresis model fitted to LD's published loop, taken as "
                         "quasi-static with H = N·i/l_e, l_e = 0.48 m (0.41 and 0.56 m shown as its sensitivity); "
                         "minor loops and the small-amplitude (Rayleigh) loss are the model's prediction, below 50 A/m "
                         "with an assumed uniform density of pinning fields (LD's published data begin near 26 A/m: "
                         "the rings here stay below, their iron numbers a hypothesis until the core is measured); the "
                         "laminations assumed 0.5 mm thick with 30 µΩ·cm (eddy loss ×0.5 … ×1.2 over the 0.50 mm "
                         "grades' resistivities); the leakage from the 3-D field (its grids' uncertainty up to "
                         "±1.5 %), a computed hypothesis (no measured loaded ratio of the kit found)"))
        if core == "open":
            out.append(T("the yoke removed: the open core's inductances from the 3-D field (isotropic iron, its "
                         "published curve as the local law; secant values at 20 ampere-turns, nearly linear), its "
                         "laminations' classical eddy loss as a resistance across the coil; the open core's hysteresis "
                         "and the eddy currents of the flux normal to the laminations left out (their size beside the "
                         "copper's in the checks)"))
        if self.mode == "line":
            out.append(T("the lamp LD 505 11 (2.5 V, 0.1 A, 0.25 W): a straight tungsten filament in vacuum sized "
                         "from its rating at an assumed operating temperature of 2500 K (LD prints only the rating; the "
                         "engine's precedent, the MN 3.5-0.26), no heat to its leads. With 2300 or 2700 K assumed instead "
                         "with 47 Ω in each conductor the lamp's voltage changes by under 0.4 % (directly at 8 V, through "
                         "1 : 8 at 6 V, through 1 : 4 at 8 V with 2300 K), its filament's temperature by 160–260 K. Which "
                         "set-ups burn out follows from this assumption: with 2700 K also LD's own 1 : 4 at 47 Ω and 8 V, "
                         "1 : 4 at 0 and 10 Ω and 8 V, 1 : 8 at 0 and 10 Ω and 6 V, and directly 0 Ω at 6 V and 10 Ω at "
                         "8 V; with 2300 K none of the four 1 : 8 set-ups at 8 V. A supply 3 % above its setting burns "
                         "1 : 4 at 0 Ω and 8 V and directly 0 Ω at 6 V too; 3 % below spares 1 : 8 at 100 Ω and 8 V. The "
                         "bench starts as a supply turned up to its setting: a cold lamp switched on at the voltage's zero "
                         "crossing through 1 : 4 at 0 Ω and 8 V would melt after 8.9 ms (at the voltage's peak it "
                         "survives)"))
            out.append(T("the filament's total emittance is Cezairliyan and McClure's law, measured from 2300 to 3400 K, "
                         "extrapolated outside: below (directly at 47 and 100 Ω, 1000–2000 K: there it is about three "
                         "times tungsten's measured value at 1000 K, so the lamp's voltage and light come out low: with the "
                         "measured value joined linearly to the law at 2300 K the lamp's voltage there would rise by "
                         "4–29 %, by 3.6 % in LD's own direct set-up) and above (the overdriven lamp: its mean up to "
                         "3450 K, its 100 Hz peaks up to 3680 K, just under tungsten's melting point, 3695 K)"))
            out.append(T("the filament's life, an order-of-magnitude estimate: tungsten evaporates freely in vacuum at "
                         "the rate of Szwarc, Plante and Diamond's vapour pressure (1965; measured to 3183 K; the over-driven "
                         "filament runs above, where the rate is extrapolated and uncertain by about ×0.9–1.8), averaged "
                         "over the period's samples of the filament; the life ends, by assumption, when {f:.0f} % of the "
                         "diameter is gone (5 % halves it, 20 % doubles it), the temperature held. It is not a bound: a "
                         "thinning wire across a fixed voltage cools and lives about 1.5 × longer, behind a resistance it "
                         "lives shorter; coiling and a gas fill lengthen a real lamp's life, hot spots, the 100 Hz cycling "
                         "and recrystallisation shorten it. The assumed temperature at the rating dominates: over 2300–2700 "
                         "K the life of an over-driven point moves by a factor of about 160, so the screen gives it as a "
                         "range (2500 K from the run, the ends from the second method's periodic state of a filament "
                         "sized at 2300 and 2700 K). Its ratio to the life at the rating moves only a few times (2–4 on "
                         "this screen's over-driven points): the robust number. LD prints no life for 505 11 (at the rating the model gives {r:.0f} h with 2500 K, about "
                         "17 000 h with 2300 K, 19 h with 2700 K; RS's 2.5 V 0.3 A E10 lamp is rated 15 h, another "
                         "lamp). When the range's shorter end is under {m:.0f} minutes, a demonstration's length, the "
                         "screen says that a real bulb may burn out; the lamp is still shown glowing (only the melting "
                         "point refuses a set-up)",
                         f=100.0 * self.b.filament.LIFE_F, m=B.LIFE_DEMO_S / 60.0, r=self.sm["life_rated_s"] / 3600.0))
            out.append(T("an open question (review R-S4d P3): the model gives LD's own «bright» step, 1 : 4 at 8 V with 47 Ω, "
                         "a life from melting at once (2700 K assumed) to 12 minutes (2300 K), 38 s at 2500 K, and the "
                         "1 : 8 step at 6 V 9 s to 37 minutes, while LD's procedure gives no warning for the 1 : 4 step (its note «At 8 V, the lamp may burn out» follows the 1 : 8 step). Either "
                         "LD's bulb is consumed within a minute there, or the model overestimates the lamp's voltage (the "
                         "supply's real output, the computed leakage, the filament's real temperature at its rating). One "
                         "measurement of the lamp's voltage in LD's 1 : 4 set-up at 8 V would settle it"))
            out.append(T("the supply LD 521 488 as an ideal 50 Hz source at its setting (its instruction sheet prints no "
                         "output impedance or regulation): an isolating transformer of 60 VA sags a few per cent at its "
                         "full 3 A; at this set-up's 0.03–0.2 A it would lower the lamp's voltage by well under 1 %, while "
                         "its unloaded output may lie above the dial's value (the Block VC's sheet: 1.25 times at no "
                         "load), which would raise it in proportion"))
            out.append(T("the line's two conductors have about {c:.0f} pF between them (laid 5 cm apart: an assumption; "
                          "at 50 Hz it takes below 10⁻⁵ of the line's current: up to 7·10⁻⁶ through 1 : 8, where "
                          "the line runs at 43 V); between the transformers the line, and "
                          "the supply's loop, float: each potential fixed by 1 kΩ to the scope's earthed chassis (one "
                          "connection per circuit, no loop: no current); 562 13's A–M half (125 turns) the inner half of its layers, its resistance "
                          "half the printed 0.6 Ω (its shorter turns would give 0.27 Ω), its leakage from the 3-D field "
                          "(the outer half: 3 % less)", c=B.line_capacitance() * 1e12))
            return out
        out.append(T("the capacitor: WIMA MKS 4, WIMA's typical dielectric loss and absorption at its marked value "
                     "(the sheet's maximum loss would lower the air coil's ring's Q from 18.3 to 17.3)"))
        return out

    def header(self):
        if self.mode == "ring":
            return self._header_ring()
        if self.mode == "series":
            return self._header_series()
        if self.mode == "line":
            return self._header_line()
        return self._header_xfmr()

    def _header_ring(self):
        b = self.b
        net = {"PS": ["s", "0"], "S": ["c", "s", "l"], "C1": ["c", "0"], "L1": ["l", "r"], "R1": ["r", "rr"],
               "W1": ["rr", "0"], "P1": ["c", "0"], "P2": ["r", "0"]}
        h = {
            "title": T("Free oscillations: {coil}, {core}, {c} µF", coil=COIL_LABELS[self.coil],
                       core=CORE_LABELS[self.core], c=f"{self.C_uF:g}"),
            "text": T("The capacitor, charged to the supply's voltage, is switched onto the coil at t = 0. The engine "
                      "solves Kirchhoff's laws for the real parts: the capacitor's dielectric, the coil's winding and, "
                      "on the iron, the core's hysteresis and eddy currents; every current, voltage and energy is the "
                      "run's, the scope's traces are its CH1 on the capacitor and CH2 on the resistor."),
            "circuit": {"netlist": net, "slots": {"core": self.core, "R": "r0" if self.R == 0 else "r"},
                        "probes": {}},
            "scope": {"bench": "ring", "timeDiv": b.time_div, "dt": b.dt, "mode": "fixed",
                      "channels": [{"id": "CH1", "probe": "10:1", "coupling": "dc", "perDiv": b.v_div1,
                                    "offsetDiv": 0.0},
                                   {"id": "CH2", "probe": "10:1", "coupling": "dc", "perDiv": b.v_div2,
                                    "offsetDiv": 0.0}]},
            "bench": {"coil": self.coil, "core": self.core, "C_uF": self.C_uF, "R": self.R, "V": self.V,
                      "U0": _r(b.U0), "window": b.window, "cap": {k: v for k, v in b.cap.describe().items()
                                                                if k in ("part", "C", "R_s", "losses")},
                      "coil_L": _r(b.coil_info.get("L")), "coil_R": kit.COILS[self.coil]["R"],
                      "peaks": self.peaks_mode},
            "measurables": MEAS_PEAKS if self.peaks_mode else self._meas_ring(), "units": {"t": T("s")}, "actions": [],
            "approximations": self._approximations(),
        }
        return h, {}

    def _header_series(self):
        lab = self.b.lab
        net = {"G": ["g", "0"], "R1": ["a" if lab else "g", "l"], "L1": ["l", "m"], "C1": ["m", "cb"],
               "W1": ["cb", "0"], "P1": ["g", "0"]}
        if lab:
            net["AM"] = ["g", "a"]
            na, nb = B.VM_PLACES[lab["vm"]]
            net["VM"] = [na, nb]
            ref = "0" if lab["clip"] == "return" else "m"
            net["P2"] = ["l", ref]
        else:
            net["P2"] = ["m", "0"]
        h = {
            "title": T("The series circuit on the generator: {coil}, {core}, {c} µF, {r}",
                       coil=COIL_LABELS[self.coil], core=CORE_LABELS[self.core], c=f"{self.C_uF:g}",
                       r=T("{r} Ω", r=f"{self.R:g}") if self.R else T("no resistor")),
            "text": T("The generator drives the resistor, the coil and the capacitor in series. At each frequency the "
                      "engine computes the circuit's periodic steady state (the iron-cored coil by a run continued "
                      "from the frequency before, until each period repeats the last); the scope shows two periods, "
                      "the schematic the moment the current peaks."),
            "circuit": {"netlist": net, "slots": {"core": self.core, "R": "r0" if self.R == 0 else "r",
                                                 "vm": lab["vm"] if lab else "none",
                                                 "clip": lab["clip"] if lab else "none"},
                        "probes": {}},
            "scope": {"bench": "series", "mode": "fixed", "periods": 2,
                      "channels": [{"id": "CH1", "probe": "10:1", "coupling": "dc"},
                                   {"id": "CH2", "probe": "10:1", "coupling": "dc"}]},
            "bench": {"coil": self.coil, "core": self.core, "C_uF": self.C_uF, "R": self.R, "Vpp": self.Vpp,
                      "freqs": self.freqs, "lab": lab},
            "measurables": MEAS_SERIES_LAB if lab else MEAS_SERIES, "units": {"t": T("Hz")}, "actions": [],
            "approximations": self._approximations(),
        }
        return h, {}

    def _meas_ring(self):
        """The ring's measurables; the last period's reference (Thomson's 2π√(LC)) only where the coil has a single L:
        on the closed core there is none, and the readout names no reference (the browser check of 2026-12-09)."""
        if self.core != "closed":
            return MEAS_RING
        return [({k: v for k, v in m.items() if k not in ("ref", "ref_label")} if m["id"] == "T_last" else m)
                for m in MEAS_RING]

    def _header_xfmr(self):
        b = self.b
        net = {"AC": ["sa", "sb"], "W1": [("q" if self.xam else "sa"), "p1"], "W2": ["p2", "sb"],
               "T": ["p1", "p2", "s1", "s2"], "P1": ["p1", "p2"], "P2": ["s1", "s2"], "GND1": ["p2", "0"],
               "GND2": ["s2", "0"]}
        s_out = "s3" if self.xam else "s1"
        if self.load == "short":
            net["WL"] = [s_out, "s2"]
        elif self.load != "open":
            net["W3"] = [s_out, "s4"]
            net["RL"] = ["s4", "s6", "s5"]          # the schematic's rheostat pins: a, b, w
            net["W4"] = ["s5", "s2"]
        if self.xlab:
            a, bb = ("p1", "p2") if self.p.get("vm1", "coil") == "coil" else ("sa", "sb")
            net.update(VM1=[a, bb], VM2=[s_out, "s2"])
            if self.xam:
                net.update(AM1=["sa", "q"], AM2=["s1", "s3"])
        vd = lambda x: B.div_125(max(x, 1e-3) * math.sqrt(2.0) / 3.5)  # noqa: E731
        h = {
            "title": T("A transformer: {p} → {s}, {yoke}, load {load}", p=COIL_LABELS[self.primary],
                       s=COIL_LABELS[self.secondary], yoke=T("with its yoke") if self.yoke else T("yoke removed"),
                       load=LOAD_LABELS[self.load]),
            "text": T("The school's AC supply feeds the primary coil; the secondary feeds the load. The engine computes "
                      "the steady 50 Hz state of the supply, the leads, the windings on the core and the load; the "
                      "scope's CH1 is on the primary, CH2 on the secondary."),
            "circuit": {"netlist": net, "slots": {"yoke": "on" if self.yoke else "off", "load": self.load,
                                                 "meters": self.p.get("meters", "scope") if self.xlab else "scope",
                                                 "vm1": self.p.get("vm1", "coil") if self.xlab else "none"},
                        "probes": {}},
            "scope": {"bench": "transformer", "timeDiv": 0.004, "dt": self.dt_scope, "mode": "sweep",
                      "channels": [{"id": "CH1", "probe": "10:1", "coupling": "dc", "perDiv": vd(self.sm["U1"]),
                                    "offsetDiv": 0.0},
                                   {"id": "CH2", "probe": "10:1", "coupling": "dc", "perDiv": vd(self.sm["U2"]),
                                    "offsetDiv": 0.0}]},
            "bench": {"primary": self.primary, "secondary": self.secondary, "yoke": self.yoke, "load": self.load,
                      "N1": b.N1, "N2": b.N2, "leakage": [_r(x) for x in b.Ls] if self.yoke else None,
                      "open": {k: _r(v) for k, v in b.open.items() if k != "G"} if not self.yoke else None,
                      "le_sensitivity": ({str(le): {k: _r(v) for k, v in s.items() if k in ("I1", "I_mag", "ratio",
                                                                                            "B_hat")}
                                          for le, s in self.sens.items()} if self.sens else None)},
            "measurables": (MEAS_XFMR_LAB if self.xam else MEAS_XFMR_VOLTS) if self.xlab else MEAS_XFMR,
            "units": {"t": T("s")}, "actions": [],
            "approximations": self._approximations(),
        }
        return h, {}

    def line_netlist(self) -> dict:
        """The elements drawn, each on its nodes (a transformer's a1, b1, a2, b2)."""
        b = self.b
        net = {"AC": ["sa", "sb"], "W1": ["sa", "p1" if b.xfmr else "ls"], "W2": ["p2" if b.xfmr else "lsb", "sb"],
               "CL": ["lc", "lcb"], "LP1": ["la", "lb"], "P1": ["la", "lb"], "GND1": ["lb", "0"],
               "W5": ["u1" if b.xfmr else "lc", "la"], "W6": ["lb", "u2" if b.xfmr else "lcb"]}
        if b.R_line > 0:
            net.update(W3=["ls", "ra"], RL1=["ra", "lc"], RL2=["lcb", "rb"], W4=["rb", "lsb"])
        else:
            net.update(W3=["ls", "lc"], W4=["lcb", "lsb"])
        if b.xfmr:
            net.update(T1=["p1", "p2", "s1", "s2"], T2=["q1", "q2", "u1", "u2"], W7=["s1", "ls"], W8=["lsb", "s2"],
                       W9=["lc", "q1"], W10=["q2", "lcb"], ISO=["lsb", "0"], ISO2=["sb", "0"])
        return net

    @staticmethod
    def _life_text(end: dict):
        """One end of the life range as a text: «melts», seconds, minutes, hours or years (two significant digits)."""
        if end.get("melts"):
            return T("melts")
        x = end["s"]
        for lim, div, unit in ((90.0, 1.0, "s"), (5400.0, 60.0, "min"), (172800.0, 3600.0, "h")):  # i18n-msgids: "s" "min" "h"
            if x < lim:
                return T("{v:.2g} {u}", v=x / div, u=T(unit))
        if x < 3.15576e7:
            return T("{v:.2g} days", v=x / 86400.0)
        return T("{v:.2g} years", v=x / 3.15576e7)

    def _life_header(self) -> dict:
        """The filament's life for the screen's state (``web/view.js``): the 2500 K estimate of the run, its two ends
        over the assumed operating temperature (2700 K the shorter, 2300 K the longer; «melts» at 2700 K), the ratio to
        the rated life and the demonstration time."""
        sm = self.sm
        lo, hi = sm["life_ends"][B.LAMP_T_SENS[1]], sm["life_ends"][B.LAMP_T_SENS[0]]
        return {"s": _r(sm["life_s"], 4), "rated_s": _r(sm["life_rated_s"], 4),
                "ratio": _r(sm["life_s"] / sm["life_rated_s"], 4),
                "lo_s": None if lo.get("melts") else _r(lo["s"], 4), "lo_melts": bool(lo.get("melts")),
                "hi_s": None if hi.get("melts") else _r(hi["s"], 4), "demo_s": B.LIFE_DEMO_S,
                "f": self.b.filament.LIFE_F, "T_op": list(B.LAMP_T_SENS)}

    def _header_line(self):
        b = self.b
        vd = lambda x: B.div_125(max(x, 1e-3) * math.sqrt(2.0) / 3.5)  # noqa: E731
        lamp = b.filament.describe()
        h = {
            "title": T("LD's overhead line model: {tr}, {r} in each conductor, the supply at {u}",
                       tr=TRANS_LABELS[self.transmission], r=RLINE_LABELS[self.R_line], u=USET_LABELS[self.U_set]),
            "text": T("LD Didactic's «Overhead line model» (VP3.4.5.8): the supply set to 8 or 6 V feeds a 2.5 V 0.1 A lamp "
                      "over a «long line» with a resistor in each of its two conductors, directly or through a "
                      "step-up transformer at the supply and a step-down one at the lamp. The engine computes the steady "
                      "50 Hz state of the leads, the line, the transformers on their cores and the lamp's filament heated "
                      "by its current; the scope's CH1 is on the lamp."),
            "circuit": {"netlist": self.line_netlist(),
                        "slots": {"tr": "direct" if not b.xfmr else "xfmr", "line": "r" if b.R_line > 0 else "r0"},
                        "probes": {}},
            "scope": {"bench": "line", "timeDiv": 0.004, "dt": self.dt_scope, "mode": "sweep",
                      "channels": [{"id": "CH1", "probe": "10:1", "coupling": "dc", "perDiv": vd(self.sm["U_lamp"]),
                                    "offsetDiv": 0.0}]},
            "bench": {"transmission": self.transmission, "R_line": self.R_line, "U_set": self.U_set,
                      "N_low": B.coil(b.low)["turns"] if b.xfmr else None,
                      "resistor": ({"part": b.part[0], "load_W": b.part[1], "R": self.R_line} if b.part else None),
                      "C_line": _r(b.C_line), "tau_filament": _r(b.info.get("tau"), 4),
                      "lamp": {k: _r(v) for k, v in lamp.items()},
                      "leakage": ({n: [_r(x) for x in d.Ls] for n, d in b.devices.items()} if b.xfmr else None),
                      "closed": {m: {k: _r(v) for k, v in c.items() if isinstance(v, (int, float))}
                                 for m, c in self.line_closed().items()},
                      "life": self._life_header()},
            "measurables": MEAS_LINE, "units": {"t": T("s")}, "actions": [],
            "approximations": self._approximations(),
        }
        return h, {}

    def line_closed(self) -> dict:
        """The second methods' values for this set-up (``bench.line_closed_form``, ``bench.ripple_closed_form``; computed
        once)."""
        if getattr(self, "_cf", None) is not None:
            return self._cf
        if not self.b.xfmr:
            self._cf = {"network": self.b.closed, "ripple": self.b.ripple}
            return self._cf
        out = {m: B.line_closed_form(self.transmission, self.R_line, self.U_set, m)
               for m in ("ideal", "series", "magnetising")}
        out["ripple"] = self.b.ripple                     # the bench's own (its burn-out guard, before the run)
        self._cf = out
        return out

    def after_header(self):
        if self.mode == "series":
            return
        if self.mode == "ring" and self.peaks_mode:
            return
        self._send(0.0)

    # --- time ---------------------------------------------------------------------------------------------------------
    def advance(self, t_target):
        self.t = float(t_target)
        if self.mode == "series":
            self._send_series(self.t)
        elif self.mode == "ring" and self.peaks_mode:
            self._send_peaks(self.t)
        else:
            self._send(self.t)

    def max_step(self):
        return None

    def _send(self, t):
        k = int(np.searchsorted(self.scope_t, t + 1e-9 * max(self.dt_scope, 1e-12), side="right")) - 1
        if k > self.k_sent:
            rows = self.scope_rows[self.k_sent + 1: k + 1]
            self.emit({"type": "scope", "t": float(self.scope_t[k]), "n": int(rows.shape[0])},
                      {"s": rows.astype(np.float64)})
            self.k_sent = k
        if self.mode == "ring" and "screen_end" not in self.events_sent and t >= self.b.window * (1 - 1e-9):
            self.events_sent.add("screen_end")
            self.emit({"type": "event", "t": float(self.b.window), "kind": "screen_end",
                       "text": T("the screen's end: {w} s after the switch", w=f"{self.b.window:g}")})
        if self.mode in ("transformer", "line") and "screen_end" not in self.events_sent and \
                t >= 2 * self.b.T * (1 - 1e-9):
            self.events_sent.add("screen_end")
            self.emit({"type": "event", "t": 2 * self.b.T, "kind": "screen_end",
                       "text": T("the screen's end: two periods")})
        if not self.checked:
            self.checked = True
            self._checks()

    def _send_series(self, f):
        f = min(self.positions, key=lambda x: abs(x - f))
        self.f_shown = f
        r = self.b.at(f)
        t = r["t"]
        T_ = 1.0 / f
        # the scope's screen: the 1-2-5 time base that holds two periods, filled with the steady period repeated (the
        # periodic steady state is the same every period)
        self.time_div = B.div_125(2.0 * T_ / 10.0)
        reps = int(math.ceil(10.0 * self.time_div / T_ - 1e-9))
        tt = np.concatenate([t[:-1] + k * T_ for k in range(reps)] + [t[-1:] + (reps - 1) * T_])
        lab = self.b.lab
        if lab:
            ref = "0" if lab["clip"] == "return" else "m"
            v2n = r["v"]["l"] - r["v"][ref]
        else:
            v2n = r["v"]["m"]
        v1 = np.concatenate([r["v"]["g"][:-1]] * reps + [r["v"]["g"][-1:]])
        v2 = np.concatenate([v2n[:-1]] * reps + [v2n[-1:]])
        keep = tt <= 10.0 * self.time_div * (1 + 1e-12)
        tt, v1, v2 = tt[keep], v1[keep], v2[keep]
        tr1 = np.asarray(self.b.scope.trace(tt, v1, attenuation=10)["v"])
        tr2 = np.asarray(self.b.scope.trace(tt, v2, attenuation=10)["v"])
        d = slice(None, None, 2)       # the screen: 200 samples a period (the steady state's 400 for the readings)
        self.emit({"type": "scope", "t": f, "n": int(tt[d].size), "f": f, "replace": True},
                  {"s": np.column_stack([tt[d], tr1[d], tr2[d]]).astype(np.float64)})
        self.tr12 = (tt, tr1, tr2)
        self._checks_series(f)

    def _send_peaks(self, tpos):
        if self.k_sent < 0:
            self.emit({"type": "scope", "t": float(self.scope_t[-1]), "n": int(self.scope_rows.shape[0])},
                      {"s": self.scope_rows.astype(np.float64)})
            self.k_sent = self.scope_rows.shape[0] - 1
        if not self.checked:
            self.checked = True
            self._checks()

    # --- checks -------------------------------------------------------------------------------------------------------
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
        if self.mode == "ring":
            self._checks_ring()
        elif self.mode == "transformer":
            self._checks_xfmr()
        elif self.mode == "line":
            self._checks_line()

    def _check_solver(self, info, energy=True):
        self._check("tellegen", T("the solver's consistency: Kirchhoff's laws (Tellegen)"), info["tellegen"], None, "",
                    1e-6, T("the largest |Σp| over the run's largest |p|: Kirchhoff's current law weighted by the node "
                            "voltages, whatever the parts' laws"), ok=info["tellegen"] <= 1e-6)
        if energy:
            self._check("energy", T("the solver's consistency: the energy ledger"), info["energy"], None, "",
                        B.ENERGY_TOL,
                        T("the energy the sources gave, integrated step by step, against the heat the parts' own laws "
                          "give and the change of their stored energy (the core's hysteresis committed per step), over "
                          "the largest of them"), ok=info["energy"] <= B.ENERGY_TOL)

    def _checks_ring(self):
        b = self.b
        self._check_solver(b.info)
        self._check("charge", T("the capacitor's charge at the switch"), b.U0, self.V, "V", 1e-3,
                    T("the capacitor's voltage when the switch turns, against the supply's setting: the supply's "
                      "load regulation and the capacitor's insulation after {t} s on the supply",
                      t=f"{B.T_CHARGE:g}"), ok=abs(b.U0 / self.V - 1.0) <= 1e-3)
        if self.core != "closed":
            sm = b.second_method()
            self._check("period_ac", T("the period against the loop's own pole (a second method)"),
                        sm["T_run"], sm["T_ref"], "s", 2e-4,
                        T("the second period from the zero crossings against 2π/ω_d, −α + jω_d the zero of the loop's "
                          "impedance Z(s) written by hand from the parts' laws (the capacitor's network, the coil, "
                          "the resistor, the leads, the probes) and found by Newton's method; Q = |s|/2α = {q:.4g}",
                          q=sm["Q"]), **({"ok": sm["ok"]} if sm["enough"] else {"info": True}))
        if self.core == "open":
            Ih = float(np.max(np.abs(b.i_coil)))
            hy = kit.open_core_hysteresis(self.coil, Ih)
            per = b.last_period(b.window) or b.thomson()
            cu = kit.COILS[self.coil]["R"] * Ih ** 2 / 2.0 * per
            self._check("open_hyst", T("the open core's hysteresis, left out: its loss per cycle beside the copper's"),
                        hy / cu if cu > 0 else None, None, "", None,
                        T("at the first swing ({i:.3g} A): {h:.3g} J per cycle from the 3-D field's |H| against the "
                          "winding's {c:.3g} J", i=Ih, h=hy, c=cu), info=True)
            oc = kit.open_core(self.coil)
            self._check("open_normal", T("the eddy currents of the flux normal to the laminations, left out"),
                        oc["G_z"] / oc["G"], None, "", None,
                        T("the 3-D field's ∫B_z² over ∫(B_x² + B_y²) in the iron: the share the thin-lamination formula "
                          "would add (an underestimate: those currents run across the whole lamination)"), info=True)
        if self.core == "closed":
            sk = b.coil_info["device"].core.skin_factor(1.0 / (b.last_period(b.window) or 0.016), 2000.0)
            self._check("skin", T("the laminations' eddy formula at the ring's frequency (its skin factor)"), sk, 1.0,
                        "", None, T("the exact factor of a linear lamination (µr 2000) over the classical formula"),
                        info=True)

    def _checks_series(self, f):
        b = self.b
        r = b.at(f)
        if self.core == "closed":
            info = r["info"]
            self._check("closure", T("the period closes"), info["closure"], None, "", B.CLOSE_TIGHT,
                        T("max over the unknowns of |x(T) − x(0)| over (its largest magnitude + its tolerance/10⁻⁶) for "
                          "the period shown, after {l} periods at the loose tolerance and {t} at the tight one",
                          l=info["loose"], t=info["tight"]), ok=info["closure"] <= B.CLOSE_TIGHT)
            self._check_solver(info)
        else:
            sm = b.summary(f)
            ref = b.closed_form_current(f)
            self._check("series_closed", T("the current against the closed form of the series circuit"), sm["I"], ref,
                        "A", 1e-6, T("a nodal solve written by hand with the parts' own impedances: the generator's "
                                     "EMF behind its 50 Ω, the ammeter's burden, the resistor or a lead, the coil, the "
                                     "capacitor's network, the lead back, the probes, the voltmeter and the earth's "
                                     "paths"),
                        ok=abs(sm["I"] / ref - 1.0) <= 1e-6)

    def _checks_xfmr(self):
        b = self.b
        if self.yoke:
            info = b.info
            self._check("closure", T("the period closes"), info["closure"], None, "", B.CLOSE_TIGHT,
                        T("max over the unknowns of |x(T) − x(0)| over (its largest magnitude + its tolerance/10⁻⁶) for "
                          "the period shown, after {l} periods at the loose tolerance and {t} at the tight one",
                          l=info["loose"], t=info["tight"]), ok=info["closure"] <= B.CLOSE_TIGHT)
            self._check_solver(info)
            if self.sens:
                for le, s in sorted(self.sens.items()):
                    self._check(f"le_{round(le * 100)}", T("the core's path length {le} m instead of 0.48 m",
                                                          le=f"{le:g}"),
                                s["I1"], self.sm["I1"], "A", None,
                                T("LD does not print the path its loop's H = N·i/l_e was taken over: with {le} m the "
                                  "primary's current {i1:.4g} A (magnetising {im:.4g} A), U₂/U₁ {q:.4g}", le=f"{le:g}",
                                  i1=s["I1"], im=s["I_mag"], q=s["ratio"]), info=True)
        else:
            ref = b.closed_form_ratio()
            self._check("ratio_closed", T("U₂/U₁ against the closed form of the coupled windings"), self.sm["ratio"],
                        ref, "", 1e-6, T("a nodal solve written by hand: the supply's T-network, the leads, the "
                                         "windings' impedance matrix and resistances, the load, the probes and the "
                                         "scope's ground leads"),
                        ok=abs(self.sm["ratio"] / ref - 1.0) <= 1e-6)
            if self.sm["P_eddy_left_out"] is not None:
                pc = self.sm["Pcu1"] + self.sm["Pcu2"]
                self._check("open_eddy", T("the open core's eddy loss, left out: beside the copper's"),
                            self.sm["P_eddy_left_out"] / pc if pc > 0 else None, None, "", None,
                            T("{p:.3g} W from the 3-D field's eddy form against the windings' {c:.3g} W",
                              p=self.sm["P_eddy_left_out"], c=pc), info=True)
        if b.rheostat is not None:
            ii = b.i["RL"] if "RL" in b.i else None
            chk = b.rheostat.check(float(np.max(np.abs(b.i2))), 0.0)
            if chk["over_I"] or chk.get("over_safety_note"):
                self._check("rheostat", T("the rheostat's current against its rating"), chk["I_max_winding"],
                            chk["I_rated"], "A", None,
                            T("PHYWE rates the winding {r:.3g} A; its safety note says 0.95 A", r=chk["I_rated"]),
                            info=True)
            del ii
        rated = kit.COILS[self.primary]["I_max"]
        if self.sm["I1"] > rated:
            self._check("coil_rating", T("the primary's current against the coil's rating"), self.sm["I1"], rated, "A",
                        None, T("LD prints the coil's maximum continuous current"), info=True)
        r2 = kit.COILS[self.secondary]["I_max"]
        if self.sm["I2"] > r2:
            self._check("coil_rating2", T("the secondary's current against the coil's rating"), self.sm["I2"], r2, "A",
                        None, T("LD prints the coil's maximum continuous current"), info=True)

    def _checks_line(self):
        b, sm = self.b, self.sm
        info = b.info
        self._check("closure", T("the period closes"), info["closure"], None, "", B.CLOSE_TIGHT,
                    T("max over the unknowns of |x(T) − x(0)| over (its largest magnitude + its tolerance/10⁻⁶) for "
                      "the period shown, after {l} periods at the loose tolerance and {t} at the tight one",
                      l=info["loose"], t=info["tight"]), ok=info["closure"] <= B.CLOSE_TIGHT)
        self._check("steady", T("the filament's temperature is steady"), info["lamp_change"], None, "", B.TOL_LAMP,
                    T("how far the filament still is from its steady temperature at the start of the period shown, "
                      "relative: its change over the period over (1 − q), q = {q:.4g} the decay of that change from "
                      "one period to the next ({how}; the filament's thermal time {tau:.3g} s)", q=info["q"],
                      tau=info["tau"], how=T("from the last two periods") if info["q_measured"] else
                      T("not measured: its bound with the filament held at its voltage, the fastest decay, so the "
                        "steady state is not established")),
                    ok=info["lamp_change"] <= B.TOL_LAMP and bool(info["q_measured"]))
        self._check_solver(info)
        cf = self.line_closed()
        ripple = (sm["T_max"] - sm["T_min"]) / 2.0
        if not b.xfmr:
            c = cf["network"]
            self._check("lamp_closed", T("the lamp's voltage against a second method"), sm["U_lamp"], c["U"], "V",
                        B.LINE_CF_TOL,
                        T("a nodal solve written by hand (the ideal source, the leads, the line's resistors and "
                          "capacitance, the probe, the scope's ground lead) with the lamp as the resistance of its "
                          "filament at the steady temperature U²/R(T) = P_rad(T): {t:.1f} K. The run's filament ripples "
                          "by ±{r:.1f} K at 100 Hz, which the closed form leaves out", t=c["T"], r=ripple),
                        ok=abs(sm["U_lamp"] / c["U"] - 1.0) <= B.LINE_CF_TOL)
        else:
            n = B.coil(b.low)["turns"]
            notes = {"ideal": T("through ideal transformers (the line's resistors and leads referred by ({n}/1000)²; the "
                                "low sides' leads and the lamp as on the bench): the lamp would get this", n=n),
                     "series": T("the same with each winding's resistance and 3-D leakage in series (no magnetising "
                                 "current)"),
                     "magnetising": T("the same with each core's magnetising branch at its own flux (the fitted loop's "
                                      "amplitude permeability and loss: {m1:.0f} and {m2:.0f} at {b1:.3f} and {b2:.3f} "
                                      "T), the filament at its steady mean temperature (its ripple left out)",
                                      m1=cf["magnetising"]["mu1"], m2=cf["magnetising"]["mu2"],
                                      b1=cf["magnetising"]["B1"], b2=cf["magnetising"]["B2"]),
                     "ripple": T("the same network as a Thevenin equivalent at 50 Hz ({e:.3f} V behind {r:.3f} Ω and "
                                 "{l:.4g} H) driving the filament's own equations, integrated by SciPy's Radau method "
                                 "(not the engine's solver) to its periodic state: ripple ±{d:.0f} K (the run's ±{dr:.0f} "
                                 "K); left out: the magnetising currents' harmonics", e=cf["ripple"]["E_th"],
                                 r=cf["ripple"]["R_th"], l=cf["ripple"]["L_th"], d=cf["ripple"]["ripple"], dr=ripple)}
            labels = {"ideal": T("the lamp's voltage: ideal transformers"),
                      "series": T("the lamp's voltage: the windings' resistance and leakage"),
                      "magnetising": T("the lamp's voltage: with the cores' magnetising branches"),
                      "ripple": T("the lamp's voltage against a second method with the filament's ripple")}
            for m in ("ideal", "series", "magnetising"):
                self._check(f"lamp_{m}", labels[m], sm["U_lamp"], cf[m]["U"], "V", None, notes[m], info=True)
        # the second method with the filament's ripple, asserted at every point (reviews R-S4c T1, R-S4d T1–T3): the
        # over-driven 0.25 W filament ripples by up to ±234 K, which moves the rms by up to 2 % through the leakage
        # reactance, so the quasi-static forms stay as they are (the direct one a check, the transformed ones
        # information) and the ripple's form checks the lamp's voltage, the filament's mean temperature and its peak,
        # on which the burn-out class hangs
        rp = cf["ripple"]
        tol = B.LINE_RIPPLE_TOL["xfmr" if b.xfmr else "direct"]
        if not b.xfmr:
            notes = {"ripple": T("the same network as a Thevenin equivalent at 50 Hz ({e:.3f} V behind {r:.3f} Ω) "
                                 "driving the filament's own equations, integrated by SciPy's Radau method (not the "
                                 "engine's solver) to its periodic state: ripple ±{d:.1f} K (the run's ±{dr:.1f} K)",
                                 e=rp["E_th"], r=rp["R_th"], d=rp["ripple"], dr=ripple)}
            labels = {"ripple": T("the lamp's voltage against a second method with the filament's ripple")}
        self._check("lamp_ripple", labels["ripple"], sm["U_lamp"], rp["U"], "V", tol["U"], notes["ripple"],
                    ok=abs(sm["U_lamp"] / rp["U"] - 1.0) <= tol["U"])
        self._check("lamp_T_ripple", T("the filament's mean temperature against the same second method"), sm["T_lamp"],
                    rp["T"], "K", tol["T"], T("the period's mean of the run's filament against the second method's "
                                              "periodic state"),
                    ok=abs(sm["T_lamp"] / rp["T"] - 1.0) <= tol["T"])
        self._check("lamp_Tmax_ripple", T("the filament's peak temperature against the same second method"),
                    sm["T_max"], rp["T_max"], "K", tol["T_max"],
                    T("the run's highest temperature over the period's {n} samples against the second method's peak; "
                      "tungsten melts at {m:.0f} K, {g:.1f} K above the run's peak (a set-up whose second method reaches "
                      "the melting point is refused before any run)", n=B.N_PER, m=CD.Filament.T_MELT,
                      g=CD.Filament.T_MELT - sm["T_max"]),
                    ok=abs(sm["T_max"] / rp["T_max"] - 1.0) <= tol["T_max"] and sm["T_max"] < CD.Filament.T_MELT)
        # the filament's life (the owner's choice of 2026-12-13, review R-S4d P1): the bound from the run's own period
        # samples against the same second method's periodic state (a check), and the empirical lamp-life law as an order
        # of magnitude (information)
        f0 = b.filament
        self._check("lamp_life", T("the filament's life estimate against the same second method"), sm["life_s"],
                    rp["life_s"], "s", tol["life"],
                    T("tungsten's free evaporation (Szwarc, Plante and Diamond 1965) averaged over the period's samples "
                      "of the run's filament, until {f:.0f} % of its diameter is gone, against the same estimate from the "
                      "second method's periodic state; at the rating {r:.0f} h with the assumed 2500 K (LD prints no "
                      "life for 505 11); over 2300–2700 K this point's life is {lo} to {hi}, its ratio to the rated "
                      "life {qlo:.3g} to {qhi:.3g}", f=100.0 * f0.LIFE_F, r=sm["life_rated_s"] / 3600.0,
                      lo=self._life_text(sm["life_ends"][B.LAMP_T_SENS[1]]),
                      hi=self._life_text(sm["life_ends"][B.LAMP_T_SENS[0]]),
                      qlo=min(e.get("ratio", 0.0) for e in sm["life_ends"].values()),
                      qhi=max(e.get("ratio", 0.0) for e in sm["life_ends"].values())),
                    ok=abs(sm["life_s"] / rp["life_s"] - 1.0) <= tol["life"])
        k = sm["U_lamp"] / B.LAMP_RATING["V"]
        lo, hi = sorted(sm["life_rated_s"] * k ** -n for n in B.LIFE_LAW_N)
        self._check("lamp_life_law", T("the filament's life estimate against the empirical lamp-life law"), sm["life_s"],
                    sm["life_rated_s"] * k ** -float(np.mean(B.LIFE_LAW_N)), "s", None,
                    T("life ∝ V⁻ⁿ with n from 12 to 16 (Fink and Beaty; lamp catalogues), stated for a few per cent "
                      "around the rating: {lo:.3g}–{hi:.3g} s at {k:.2f} times the rated voltage, an order of magnitude "
                      "only so far from it (the reference: n = 14); near the rating the evaporation alone gives n ≈ 15",
                      lo=lo, hi=hi, k=k), info=True)
        # the lamp above its rating (LD: «Note: At 8 V, the lamp may burn out.»): the engine's filament has no rating
        # signal, only its burn-out at the melting point, so the over-rating is a computed information
        r = B.LAMP_RATING
        if sm["U_lamp"] > r["V"]:
            self._check("lamp_rating", T("the lamp's voltage against its rating"), sm["U_lamp"], r["V"], "V", None,
                        T("LD 505 11 is rated 2.5 V, 0.1 A, 0.25 W: here {p:.2g} times its power, the filament at "
                          "{t:.0f} K against the 2500 K assumed at the rating (tungsten melts at 3695 K); LD's note: «At "
                          "8 V, the lamp may burn out»", p=sm["P_lamps"] / r["P"], t=sm["T_lamp"]), info=True)
        if b.part is not None:
            p_res = sm["P_line_R"] / 2.0
            if p_res > b.part[1]:
                self._check("resistor_rating", T("each line resistor's power against its load capacity"), p_res,
                            b.part[1], "W", None, T("LD prints the load capacity of {part}", part=b.part[0]), info=True)

    # --- frames -------------------------------------------------------------------------------------------------------
    def frame(self):
        if self.mode == "ring":
            return self._frame_peaks() if self.peaks_mode else self._frame_ring()
        if self.mode == "series":
            return self._frame_series()
        if self.mode == "line":
            return self._frame_line()
        return self._frame_xfmr()

    def _ring_currents(self, k):
        b = self.b
        i = b.i
        sa, sb = float(i["S.a"][k]), float(i["S.b"][k])
        cap = kit.capacitor_current(i, "C1", k)
        # the two-way switch drawn as one part carries its common contact's current (into c); the earth symbol the
        # current into the earth (none: the scope's ground clip is the bench's only earthed point)
        out = {"PS": float(i["PS"][k]), "S": sa + sb, "S.c": sa + sb, "S.a": -sa, "S.b": -sb, "C1": cap, "PE": 0.0,
               "L1": float(b.i_coil[k]), "R1": float(i["R1"][k]), "W1": float(i["W1"][k]),
               "P1": float(i["P1"][k] + i["P1.C"][k]), "P2": float(i["P2"][k] + i["P2.C"][k])}
        return {n: _r(v, 8) for n, v in out.items()}

    def _frame_ring(self):
        b = self.b
        k = b.index(self.t)
        tk = float(b.t[k])
        e = b.energies(self.t)
        T_last = b.last_period(tk)
        T_th = b.thomson()
        uj = lambda x: None if x is None else x * 1e6  # noqa: E731  (J → µJ: the bench's energies are microjoules)
        m = {"t_s": _r(tk, 9) if tk > 0 else None, "U_C": _r(b.u_c[k]), "I_L": _r(1e3 * b.i_coil[k]),
             "U_R": _r(b.ch2[k]),
             "W_C": _r(uj(e["W_C"])), "W_L": _r(uj(e["W_L"])), "Q_cu": _r(uj(e["Q_cu"])), "Q_hyst": _r(uj(e["Q_hyst"])),
             "Q_eddy": _r(uj(e["Q_eddy"])), "Q_cap": _r(uj(e["Q_cap"])), "Q_R": _r(uj(e["Q_R"])), "T_last": _r(T_last),
             "T_th": _r(T_th), "U_amp": _r(b.amplitude(tk))}
        notes = {}
        if T_th is None:
            notes["T_th"] = T("an iron-cored coil has no single inductance: its permeability follows the swing")
        if e["Q_hyst"] is None:
            notes["Q_hyst"] = T("no hysteresis here: an air coil, or the open core's (left out, see the checks)") \
                if self.core == "open" else T("no core")
        if e["Q_eddy"] is None:
            notes["Q_eddy"] = T("no core")
        if T_last is None:
            notes["T_last"] = T("not yet two zero crossings")
        meta = {"circuit": {"i": self._ring_currents(k), "v": {n: _r(b.v[n][k], 8) for n in ("s", "c", "l", "r")},
                            "t": tk},
                "switches": {"S": "b" if tk > 0 else "a"},
                "meas": {kk: v for kk, v in m.items() if v is not None}}
        if notes:
            meta["meas_note"] = notes
        return meta, {}

    def _frame_peaks(self):
        b = self.b
        j = min(range(len(self.positions)), key=lambda q: abs(self.positions[q] - self.t))
        k, k2 = self.pk[j], self.pk[j + 1]
        dt = float(b.t[k2] - b.t[k])
        u = float(b.ch1[k])
        dt5 = float(b.t[self.pk[j + PEAKS_SPAN]] - b.t[k])
        m = {"t_s": _r(b.t[k], 9), "n_peak": j + 1, "dt": _r(dt, 9), "dt_err": _r(b.dt, 4), "dt5": _r(dt5, 9),
             "U_pk": _r(u), "U_pk_err": _r(B.scope_error(u, b.v_div1), 3), "C_mark": self.C_uF,
             "C_tol": _r(0.2 * self.C_uF, 4)}
        meta = {"circuit": {"i": self._ring_currents(k), "v": {n: _r(b.v[n][k], 8) for n in ("s", "c", "l", "r")},
                            "t": float(b.t[k])},
                "switches": {"S": "b"}, "cursors": [float(b.t[k]), float(b.t[k2])], "meas": m}
        return meta, {}

    def _frame_series(self):
        f = self.f_shown
        b = self.b
        r = b.at(f)
        sm = b.summary(f)
        k = sm["k_peak"]
        i = r["i"]

        def cur(n):
            return float(i[n][k])
        cap = kit.capacitor_current(i, "C1", k)
        cc = {"G": cur("G"), "R1": cur("R1"), "L1": float(r["i_coil"][k]), "C1": cap, "W1": cur("W1"),
              "P1": cur("P1") + cur("P1.C"), "P2": cur("P2") + cur("P2.C")}
        lab = b.lab
        m = {"f": f, "I": _r(sm["I"]), "U_g": _r(sm["U_g"]), "U_R": _r(sm["U_R"]), "U_L": _r(sm["U_L"]),
             "U_C": _r(sm["U_C"]), "phase": _r(sm["phase"], 5)}
        notes = {}
        meta = {}
        if lab:
            cc["AM"] = cur("AM")
            cc["VM"] = cur("VM") + cur("VM.C")
            mm = b.meter
            na, nb = B.VM_PLACES[lab["vm"]]
            rv = mm.read_ac(r["t"], r["v"][na] - r["v"][nb], 0.0, 1.0 / f, frequency=f)
            ra = mm.read_ac(r["t"], _arr(i["AM"]), 0.0, 1.0 / f, frequency=f, quantity="A", terminal="mA")
            tt, tr1, tr2 = self.tr12
            pp1 = float(np.max(tr1) - np.min(tr1))
            pp2 = float(np.max(tr2) - np.min(tr2))
            vd1, vd2 = B.div_125(pp1 / 7.0), B.div_125(max(pp2, 1e-3) / 7.0)
            # a reading the manual gives no accuracy for is no reading with an error: null, its reason in meas_note
            # (the display still shows its digits on the schematic); RULES §10 «A null with a reason»
            m.update(U_vm=rv.shown if rv.err_high is not None else None, U_vm_err=_r(rv.err_high, 3),
                     I_am=ra.shown if ra.err_high is not None else None, I_am_err=_r(ra.err_high, 3),
                     pp1=_r(pp1), pp1_err=_r(B.scope_delta_error(pp1, vd1), 3), pp2=_r(pp2),
                     pp2_err=_r(B.scope_delta_error(pp2, vd2), 3), f_set=f)
            for key, rd in (("U_vm", rv), ("I_am", ra)):
                nt = mm.note(rd, frequency=f)
                if nt is not None:
                    notes[key] = nt
                elif rd.shown is None:
                    notes[key] = T("the display reads OL")
            meta["readings"] = {"VM": _meter_text(rv), "AM": _meter_text(ra)}
            meta["scale"] = {"CH1": vd1, "CH2": vd2}
            ref = "0" if lab["clip"] == "return" else "m"
            # the earth symbols: the current from their node into the earth, through the instruments' earthed returns
            e_at = lambda node: sum(cur(n) for n in i if n.startswith("E.") and n in self.b.earth_nodes  # noqa: E731
                                    and self.b.earth_nodes[n] == node)
            cc["PE"] = e_at("0")
            if ref == "m":
                cc["PE2"] = e_at("m")
        else:
            cc["PE"] = 0.0          # both references at the generator's return: no current in the earth
            tt, tr1, tr2 = self.tr12
            meta["scale"] = {"CH1": B.div_125(float(np.max(np.abs(tr1))) / 3.5),
                             "CH2": B.div_125(max(float(np.max(np.abs(tr2))), 1e-3) / 3.5)}
        meta["circuit"] = {"i": {n: _r(v, 8) for n, v in cc.items()},
                           "v": {n: _r(r["v"][n][k], 8) for n in r["v"] if n in ("g", "a", "l", "m", "cb")},
                           "t": float(r["t"][k])}
        meta["timeDiv"] = self.time_div
        meta["meas"] = {kk: v for kk, v in m.items() if v is not None}
        if notes:
            meta["meas_note"] = notes
        return meta, {}

    def _frame_xfmr(self):
        b = self.b
        j = int(round(self.t / self.dt_scope))
        j = min(max(j, 0), self.t2.size - 1)
        k = int(self.idx2[j])
        sm = self.sm
        i = b.i

        def cur(n):
            return float(_arr(i[n])[k]) if n in i else 0.0
        cc = {"AC": cur("AC.Cw") - cur("AC.L2"), "W1": cur("W1"), "W2": cur("W2"), "T.a1": float(b.i1[k]), "T.b1": -float(b.i1[k]),
              "T.a2": float(b.i2[k]), "T.b2": -float(b.i2[k]), "P1": cur("P1") + cur("P1.C"),
              "P2": cur("P2") + cur("P2.C"), "GND1": cur("GND1"), "GND2": cur("GND2"),
              "PE": cur("GND1") + cur("GND2")}
        if self.load == "short":
            cc["WL"] = cur("WL")
        elif self.load != "open":
            rl = np.asarray(b.i_full["RL"], float)[k]        # into its terminals a, w, b
            cc.update(W3=cur("W3"), W4=cur("W4"), **{"RL.a": float(rl[0]), "RL.w": float(rl[1]), "RL.b": float(rl[2])})
        meta = {}
        m = {"t_s": _r(self.t2[j], 9) if self.t2[j] > 0 else None, "u1": _r(self.ch1[j]), "u2": _r(self.ch2[j]), "i1": _r(b.i1[k]),
             "i2": _r(b.i2[k]), "U1": _r(sm["U1"]), "U2": _r(sm["U2"]), "ratio": _r(sm["ratio"]), "n": _r(sm["n"]),
             "I1": _r(sm["I1"]), "I2": _r(sm["I2"]), "I_ratio": _r(sm["I_ratio"]), "I_mag": _r(sm["I_mag"]),
             "B_hat": _r(sm["B_hat"]), "P1": _r(sm["P1"]), "P2": _r(sm["P2"]),
             "Pcu": _r(sm["Pcu1"] + sm["Pcu2"]), "P_hyst": _r(sm["P_hyst"]), "P_eddy": _r(sm["P_eddy"]),
             "eff": _r(sm["eff"]), "N1": b.N1, "N2": b.N2}
        notes = {}
        if sm["I_ratio"] is None:
            notes["I_ratio"] = T("no current in the secondary: its circuit is open")
        if sm["eff"] is None:
            notes["eff"] = T("no load: nothing is delivered")
        if not self.yoke:
            notes["B_hat"] = T("the yoke removed: the flux spreads into the air, no single flux density")
            notes["I_mag"] = T("the yoke removed: no single magnetising current (the windings share only part of "
                               "the flux)")
            notes["P_hyst"] = T("left out of the open core's circuit (see the checks)")
            notes["P_eddy"] = T("left out of the open core's circuit (see the checks)")
        if self.xlab:
            reads = [("U1_vm", self.r_vm1, "V"), ("U2_vm", self.r_vm2, "V")]
            if self.xam:
                for nm in ("AM1", "AM2"):
                    cc[nm] = cur(nm)
                reads += [("I1_am", self.r_am1, "A"), ("I2_am", self.r_am2, "A")]
            for nm in ("VM1", "VM2"):
                cc[nm] = cur(nm) + cur(f"{nm}.C")
            mm = b.meter
            for key, rd, q in reads:
                m[key] = rd.shown if rd.err_high is not None else None
                m[key + "_err"] = _r(rd.err_high, 3)
                nt = mm.note(rd, frequency=B.F_MAINS)
                if nt is not None:
                    notes[key] = nt
                elif rd.shown is None:
                    notes[key] = T("the display reads OL")
            meta["readings"] = {"VM1": _meter_text(self.r_vm1), "VM2": _meter_text(self.r_vm2)}
            if self.xam:
                meta["readings"].update(AM1=_meter_text(self.r_am1), AM2=_meter_text(self.r_am2))
        meta["circuit"] = {"i": {n: _r(v, 8) for n, v in cc.items()},
                           "v": {n: _r(b.v[n][k], 8) for n in ("sa", "sb", "p1", "p2", "s1", "s2") if n in b.v},
                           "t": float(self.t2[j])}
        meta["meas"] = {kk: v for kk, v in m.items() if v is not None}
        if notes:
            meta["meas_note"] = notes
        return meta, {}

    def _lamp_look(self, Tf: float) -> dict:
        """The lamp's glass on the schematic: the filament's colour (a black body at its temperature, in sRGB) and its
        visible power over the value at its rating, 2.5 V (the display's scale; as S26's)."""
        from lfphys.tools import colour
        f0 = next(iter(self.b.filaments.values()))
        if Tf < 700.0:
            return {"T_K": _r(Tf, 6), "rgb": [0.0, 0.0, 0.0], "level": 0.0}
        xyz = np.asarray(colour.blackbody_xyz(Tf))[0]
        lin = np.maximum(colour.XYZ_TO_SRGB @ (xyz / max(xyz[1], 1e-300)), 0.0)
        rgb = colour.srgb_encode(lin / max(float(lin.max()), 1e-300))
        # the visible power over its value at the rating, not capped at 1 (review R-S4d V1: an over-driven lamp is
        # drawn brighter than rated, its glow beyond the glass growing with the ratio; capped at 1000 for the drawing)
        level = min(1000.0, f0.light(Tf)["visible_W"] / self.b.vis_rated)
        return {"T_K": _r(Tf, 6), "rgb": [round(float(c), 4) for c in rgb], "level": round(float(level), 4)}

    def _frame_line(self):
        b, sm = self.b, self.sm
        j = int(round(self.t / self.dt_scope))
        j = min(max(j, 0), self.t2.size - 1)
        k = int(self.idx2[j])
        i = b.i

        def cur(n):
            return float(_arr(i[n])[k]) if n in i else 0.0
        names = ["AC", "W1", "W2", "W3", "W4", "W5", "W6", "CL", "GND1", "LP1"]
        if b.R_line > 0:
            names += ["RL1", "RL2"]
        if b.xfmr:
            names += ["W7", "W8", "W9", "W10", "ISO", "ISO2"]
        cc = {n: cur(n) for n in names}
        cc.update(P1=cur("P1") + cur("P1.C"), PE=cur("GND1"))
        if b.xfmr:
            for n, d in b.xf.items():
                cc.update(**{f"{n}.a1": float(d["i1"][k]), f"{n}.b1": -float(d["i1"][k]),
                             f"{n}.a2": float(d["i2"][k]), f"{n}.b2": -float(d["i2"][k])})
        Tk = float(b.T_lamp[k])
        m = {"t_s": _r(self.t2[j], 9) if self.t2[j] > 0 else None, "u_lamp": _r(self.ch1[j]),
             "P_rated": _r(sm["P_lamps"] / B.LAMP_RATING["P"], 5),
             "T_f": _r(Tk, 6), "U_supply": _r(sm["U_supply"]), "U_high": _r(sm["U_high"]),
             "U_drop": _r(sm["U_line"]), "I_line": _r(sm["I_line"]), "U_lamp": _r(sm["U_lamp"]),
             "I_lamp": _r(sm["I_lamp"]), "P_supply": _r(sm["P_supply"]), "P_line": _r(sm["P_line"]),
             "P_xfmr": _r(sm.get("P_cores")), "P_lamps": _r(sm["P_lamps"]), "eff": _r(sm["eff"]),
             "lumens": _r(sm["lumens"], 4), "light_pct": _r(100.0 * sm["lumens"] / sm["lm_rated"], 4), "T_lamp": _r(sm["T_lamp"], 6),
             "life_ratio": _r(sm["life_s"] / sm["life_rated_s"], 4)}
        notes = {}
        for key, T_ in (("life_lo_min", B.LAMP_T_SENS[1]), ("life_hi_min", B.LAMP_T_SENS[0])):
            end = sm["life_ends"][T_]
            if end.get("melts"):
                m[key], notes[key] = None, T("melts (its filament's steady peak passes tungsten's melting point)")
            elif end["s"] > 60.0 * LIFE_SHOWN_MIN:
                m[key], notes[key] = None, T("over a million minutes (about two years)")
            else:
                m[key] = _r(end["s"] / 60.0, 4)
        if not b.xfmr:
            notes["P_xfmr"] = T("a direct line: no transformers")
        nodes = ("sa", "sb", "ls", "lsb", "lc", "lcb", "la", "lb") + (("p1", "p2", "s1", "s2", "q1", "q2", "u1", "u2")
                                                                     if b.xfmr else ())
        meta = {"circuit": {"i": {n: _r(v, 8) for n, v in cc.items()},
                            "v": {n: _r(b.v[n][k], 8) for n in nodes if n in b.v},
                            "t": float(self.t2[j])},
                "lamps": {"LP1": self._lamp_look(Tk)},
                "meas": {kk: v for kk, v in m.items() if v is not None}}
        if notes:
            meta["meas_note"] = notes
        return meta, {}

    # --- Lab work's computed values ---------------------------------------------------------------------------------
    @classmethod
    def lab_reference(cls, step_id, fixed, values, reference=None):
        """The world's computed values for a lab step's laws (the drawer's «Computed for this bench»): part 2
        ``slope_air`` (Thomson's 2π√L for the air coil's printed L); part 3 ``ratio_open`` (the closed form N₂/N₁)."""
        if step_id == "period" and reference == "slope_air":
            L = kit.COILS["562_15"]["L_air"]
            # the two effects Thomson's form leaves out, from the loop's pole (B.ring_pole) at the smallest and the
            # largest capacitor (review R-S4b P2)
            ends = []
            for c in (C_ALL[0], C_ALL[-1]):
                _el, cap = kit.capacitor("C1", c * 1e-6, "c", "0")
                R = kit.COILS["562_15"]["R"] + 3 * kit.lead() + cap.R_s
                fr = 1.0 / math.sqrt(1.0 - R * R * c * 1e-6 / (4 * L)) - 1.0
                d = 2 * math.pi / B.ring_pole("562_15", "none", cap, 0.0).imag / (2 * math.pi * math.sqrt(L * c * 1e-6))
                ends.append((fr, d - 1.0 - fr))
            return {"value": 2.0 * math.pi * math.sqrt(L) * 1e-3, "unit": T("s/√µF"),
                    "label": T("slope of T against √C (air coil)"),
                    "how": T("the closed form: Thomson's T = 2π√(LC) with the printed «Inductance without iron core» "
                             "of 562 15, 36 mH: 2π√L = {s:.4g} s per √F, {m:.4g} ms per √µF. It leaves out two "
                             "effects that grow with C: the loop's resistance R (the coil, the leads, the capacitor's "
                             "own) lengthens the period by 1/√(1 − R²C/(4L)): {r0:+.1e} at {c0:g} µF, {r1:+.1e} at "
                             "{c1:g} µF; the film's capacitance changes with the frequency (the mark is at 1 kHz): "
                             "a further {f0:+.1e} and {f1:+.1e}. A line through the origin over the bench's "
                             "capacitors is therefore a few tenths of a per cent steeper. On the iron no line: T "
                             "depends on the swing", s=2 * math.pi * math.sqrt(L), m=2 * math.pi * math.sqrt(L) * 1e3,
                             r0=ends[0][0], r1=ends[1][0], f0=ends[0][1], f1=ends[1][1], c0=C_ALL[0], c1=C_ALL[-1]),
                    "kind": "closed form"}
        if step_id == "currents" and reference == "currents_ideal":
            return {"value": 1.0, "unit": "", "label": T("I₁/I₂ over N₂/N₁ (ideal transformer)"),
                    "how": T("the ideal transformer's closed form: N₁I₁ = N₂I₂, so the slope of I₁/I₂ against N₂/N₁ is "
                             "1; the bench's runs give more (the magnetising current, the core's losses), most at a "
                             "light load"),
                    "kind": "closed form"}
        if step_id == "ratio" and reference == "ratio_open":
            return {"value": 1.0, "unit": "", "label": T("U₂/U₁ over N₂/N₁ (ideal transformer)"),
                    "how": T("the ideal transformer's closed form: U₂/U₁ = N₂/N₁, so the slope of U₂/U₁ against N₂/N₁ "
                             "is 1; the bench's runs give less under load (the leakage, the windings' resistance, the "
                             "supply's own impedance)"),
                    "kind": "closed form"}
        raise ValueError(T("no law {ref} for the step {step}", ref=str(reference), step=step_id))


def _arr(x):
    x = np.asarray(x, float)
    return x.reshape(x.shape[0], -1)[:, 0] if x.ndim > 1 else x


# --- the screens (design §3) ------------------------------------------------------------------------------------------
def _sel(cid, label, values, labels, param, default, unit=None):
    c = {"id": cid, "label": label, "values": [str(v) for v in values], "labels": labels,
         "sets": {param: list(values)}, "default": str(default)}
    if unit is not None:
        c["unit"] = unit
    return c


_COIL = _sel("cl", T("Coil"), ["562_14", "562_15"], [COIL_LABELS["562_14"], COIL_LABELS["562_15"]], "coil", "562_15")
_CORE3 = _sel("cr", T("Coil's core"), ["none", "closed", "open"], [CORE_LABELS[c] for c in ("none", "closed", "open")], "core",
              "none")
_CORE2 = _sel("cr", T("Coil's core"), ["none", "closed"], [CORE_LABELS[c] for c in ("none", "closed")], "core", "none")
_C3 = _sel("cap", T("Capacitor"), [0.1, 1.0, 10.0], [T("{c} µF", c=c) for c in ("0.1", "1", "10")], "C_uF", 1.0)
_R2 = _sel("res", T("Resistor"), [0.0, 47.0], [T("none (a lead)"), T("47 Ω")], "R", 0.0)
_V2 = _sel("chg", T("Charge"), [2.0, 10.0], [T("2 V"), T("10 V")], "V", 10.0)
_VPP = _sel("amp", T("Generator's amplitude"), [1.0, 10.0], [T("1 Vpp"), T("10 Vpp")], "Vpp", 10.0)
_PRI = _sel("pri", T("Primary coil"), list(kit.PRIMARIES), [COIL_LABELS[k] for k in kit.PRIMARIES], "primary", "562_13")
_SEC = _sel("sec", T("Secondary coil"), list(kit.COIL_KEYS), [COIL_LABELS[k] for k in kit.COIL_KEYS], "secondary",
            "562_13")
_LOAD5 = _sel("ld", T("Load"), list(LOAD_LABELS), [LOAD_LABELS[k] for k in LOAD_LABELS], "load", "r10")
_LOAD4 = _sel("ld", T("Load"), ["open", "r100", "r10", "r1"], [LOAD_LABELS[k] for k in ("open", "r100", "r10", "r1")],
              "load", "open")
_LOAD3 = _sel("ld", T("Load"), ["r100", "r10", "r1"], [LOAD_LABELS[k] for k in ("r100", "r10", "r1")], "load", "r1")
_TRANS = _sel("tr", T("Transmission"), list(TRANS_LABELS), list(TRANS_LABELS.values()), "transmission", "direct")
_RLINE = _sel("rl", T("Resistor in each line conductor"), list(RLINE_LABELS), list(RLINE_LABELS.values()), "R_line",
              47.0)
_USET = _sel("us", T("Supply"), list(USET_LABELS), list(USET_LABELS.values()), "U_set", 8.0)

INSTRUMENTS = {
    "vm": {"kind": "readout", "label": T("Voltmeter: a Fluke 87V on AC volts (error: the manual's accuracy)"),
           "unit": "V", "division": 0.001, "reads": "U_vm", "sigma": "U_vm_err",
           "error_note": T("the manual's accuracy for the range and the frequency (none below 3 % of the range or "
                           "outside its bands)")},
    "am": {"kind": "readout", "label": T("Ammeter: a Fluke 87V on AC amperes, mA input (error: the manual's accuracy)"),
           "unit": "A", "division": 0.00001, "reads": "I_am", "sigma": "I_am_err",
           "error_note": T("the manual's accuracy, specified from 45 Hz to 2 kHz and from 5 % of the 400 mA range "
                           "(3 % of the 60 mA range)")},
    "pp1": {"kind": "readout", "label": T("Oscilloscope's Pk-Pk measurement of CH1 (error: the manual's delta-volts "
                                          "figure)"), "unit": "V", "division": 0.001, "reads": "pp1", "sigma": "pp1_err",
            "error_note": T("the manual's delta-volts accuracy: ±(3 % of the reading + 0.05 division)")},
    "pp2": {"kind": "readout", "label": T("Oscilloscope's Pk-Pk measurement of CH2 (error: the manual's delta-volts "
                                          "figure)"), "unit": "V", "division": 0.001, "reads": "pp2", "sigma": "pp2_err",
            "error_note": T("the manual's delta-volts accuracy: ±(3 % of the reading + 0.05 division)")},
    "fset": {"kind": "readout", "label": T("Generator's frequency setting"), "unit": "Hz", "division": 0.1,
             "error": 0.0, "error_note": T("the AFG1022 sets its frequency to ±1 ppm: exact at this division"),
             "reads": "f_set"},
    "cur_dt": {"kind": "readout", "label": T("Oscilloscope's cursors on two successive peaks: Δt (error: one record "
                                             "point)"), "unit": "s", "division": 1e-6, "reads": "dt", "sigma": "dt_err",
               "error_note": T("one point of the scope's 2500-point record: the cursors stop on its points")},
    "cur_dt5": {"kind": "readout", "label": T("Oscilloscope's cursors five peaks apart: Δt over five periods (error: one "
                                              "record point)"), "unit": "s", "division": 1e-6, "reads": "dt5",
                "sigma": "dt_err",
                "error_note": T("one point of the scope's 2500-point record: the cursors stop on its points")},
    "cur_u": {"kind": "readout", "label": T("Oscilloscope CH1 at cursor 1 (error: the manual's DC measurement "
                                            "accuracy)"), "unit": "V", "division": 0.001, "reads": "U_pk",
              "sigma": "U_pk_err",
              "error_note": T("the manual's DC measurement accuracy: ±(3 % of the reading + 0.1 division + 1 mV)")},
    "npk": {"kind": "counter", "label": T("The peak's number since the switch"), "unit": "", "error": 0,
            "reads": "n_peak"},
    "cap": {"kind": "readout", "label": T("The capacitor's marking, in microfarads (error: its tolerance, ±20 %)"),
            "unit": "µF", "division": 0.01, "reads": "C_mark", "sigma": "C_tol",
            "error_note": T("the marking's tolerance code M: ±20 %")},
    "vm1": {"kind": "readout", "label": T("Voltmeter 1 on the primary: a Fluke 87V on AC volts (error: the manual's "
                                          "accuracy)"), "unit": "V", "division": 0.001, "reads": "U1_vm",
            "sigma": "U1_vm_err",
            "error_note": T("the manual's accuracy for the range and the frequency (none below 3 % of the range)")},
    "vm2": {"kind": "readout", "label": T("Voltmeter 2 on the secondary: a Fluke 87V on AC volts (error: the manual's "
                                          "accuracy)"), "unit": "V", "division": 0.001, "reads": "U2_vm",
            "sigma": "U2_vm_err",
            "error_note": T("the manual's accuracy for the range and the frequency (none below 3 % of the range)")},
    "am1": {"kind": "readout", "label": T("Ammeter 1 in the primary: a Fluke 87V on AC amperes, A input (error: the "
                                          "manual's accuracy)"), "unit": "A", "division": 0.001, "reads": "I1_am",
            "sigma": "I1_am_err",
            "error_note": T("the manual's accuracy, specified from 45 Hz to 2 kHz and from 15 % of the 10 A range (3 % of the 6 A range)")},
    "am2": {"kind": "readout", "label": T("Ammeter 2 in the secondary: a Fluke 87V on AC amperes, A input (error: the "
                                          "manual's accuracy)"), "unit": "A", "division": 0.001, "reads": "I2_am",
            "sigma": "I2_am_err",
            "error_note": T("the manual's accuracy, specified from 45 Hz to 2 kHz and from 15 % of the 10 A range (3 % of the 6 A range)")},
    "n1": {"kind": "counter", "label": T("The primary's turns, printed on the coil"), "unit": "", "error": 0,
           "reads": "N1"},
    "n2": {"kind": "counter", "label": T("The secondary's turns, printed on the coil"), "unit": "", "error": 0,
           "reads": "N2"},
}

# The texts of STEPS and WORKSHEET (titles, goals, hints, the FRP names, the task sheet's goal, bench, procedure, record
# and variants) and their translations in locales/ are Site Materials: CC BY-NC-SA 4.0 (LICENSE.md §1 item 8, §9). The
# code and the other data around them stay under LicenseRef-lfphys-Research-1.0.
STEPS = [
    {"id": "rlc", "title": T("Alternating current in a series RLC circuit"),
     "goal": T("The generator drives a resistor, the coil 562 15 (no core) and a capacitor in series. Measure the "
               "current and the voltages across the parts at each frequency; find the resonance and compare the sum of "
               "the voltages with the generator's."),
     "hint": T("the voltmeter shows rms values; the scope's CH1 is the generator's output, CH2's tip on the coil's near "
               "end with its reference clip where you put it — both instruments are earthed. The 87V's AC amperes are "
               "specified from 45 Hz to 2 kHz: with 0.1 µF the resonance lies beyond"),
     "preset": "rlc", "fixed": {},
     "controls": [_sel("cap", T("Capacitor"), [0.1, 1.0], [T("{c} µF", c="0.1"), T("{c} µF", c="1")], "C_uF", 1.0),
                  _sel("res", T("Resistor"), [10.0, 47.0], [T("10 Ω"), T("47 Ω")], "R", 10.0),
                  _sel("vmp", T("Voltmeter"), list(VM_LABELS), [VM_LABELS[k] for k in VM_LABELS], "vm", "all"),
                  _sel("clp", T("CH2's reference clip"), list(CLIP_LABELS), [CLIP_LABELS[k] for k in CLIP_LABELS],
                       "clip", "return")],
     "time": "axis", "axis": {"label": T("Generator's frequency"), "unit": T("Hz"), "measurable": "f"},
     "stop": {"frames": "all"}, "quantize": {"scope.s": "u16:col"},
     "instruments": ["fset", "vm", "am", "pp1", "pp2"],
     "columns": [{"id": "f", "label": T("f, Hz"), "from": "fset"},
                 {"id": "U", "label": T("U (voltmeter), V"), "from": "vm"},
                 {"id": "I", "label": T("I (ammeter), A"), "from": "am"},
                 {"id": "p1", "label": T("CH1 Pk-Pk, V"), "from": "pp1"},
                 {"id": "p2", "label": T("CH2 Pk-Pk, V"), "from": "pp2"},
                 {"id": "Z", "label": T("U / I, Ω"), "expr": "U / I"},
                 {"id": "Ug", "label": T("CH1 rms = Pk-Pk/(2√2), V"), "expr": "p1 / (2 * sqrt(2))"}],
     "plot": {"x": "f", "y": "I", "fit": "quadratic", "fits": ["line0", "line", "quadratic"]},
     "readouts": ["f", "I", "U_C"]},
    {"id": "period", "title": T("The period of free oscillations"),
     "goal": T("A capacitor charged by the supply is switched onto the coil 562 15. Put the scope's cursors on two "
               "successive peaks and read Δt, for each capacitor, with and without the U-core; plot the period "
               "against √C."),
     "hint": T("move the cursors along the ring: on the air coil every period is the same, on the iron not; the "
               "charge's voltage changes the swing"),
     "preset": "period", "fixed": {},
     "controls": [_sel("cap", T("Capacitor"), C_ALL, [T("{c} µF", c=f"{c:g}") for c in C_ALL], "C_uF", 1.0),
                  _CORE2, _V2],
     "time": "axis", "axis": {"label": T("Cursor 1 on the peak at"), "unit": T("s"), "measurable": "t_s"},
     "stop": {"frames": "all"}, "quantize": {"scope.s": "u16:col"},
     "instruments": ["npk", "cur_dt", "cur_dt5", "cur_u", "cap"],
     "columns": [{"id": "n", "label": T("peak n"), "from": "npk"},
                 {"id": "T", "label": T("T = Δt, s"), "from": "cur_dt"},
                 {"id": "D5", "label": T("Δt over five periods, s"), "from": "cur_dt5"},
                 {"id": "T5", "label": T("T = Δt₅/5, s"), "expr": "D5 / 5"},
                 {"id": "U", "label": T("U at the peak, V"), "from": "cur_u"},
                 {"id": "C", "label": T("C, µF"), "from": "cap"},
                 {"id": "sC", "label": T("√C, √µF"), "of": "C", "op": "sqrt"},
                 {"id": "f", "label": T("f = 1/T, Hz"), "of": "T", "op": "inverse"}],
     "plot": {"x": "sC", "y": "T5", "fit": "line0", "fits": ["line0", "line", "quadratic"]},
     "laws": [{"x": "sC", "y": "T5", "model": "line0", "quantity": "slope", "label": T("slope of T against √C (air coil)"),
               "unit": T("s/√µF"), "reference": "slope_air"}],
     "readouts": ["n_peak", "dt", "dt5"]},
    {"id": "ratio", "title": T("A transformer's ratio"),
     "goal": T("Put two of LD's coils on the U-core with its yoke and feed the primary from the school's supply. Read "
               "both voltages for each pair of coils, with the secondary open and with each load; compare U₂/U₁ with "
               "N₂/N₁."),
     "hint": T("the voltmeter on the primary may sit at the coil's sockets or at the supply's; under load the ratio "
               "is not the turns' ratio"),
     "preset": "ratio", "fixed": {"meters": "volts"},
     "controls": [_PRI, _SEC, _LOAD4, _sel("v1p", T("Primary's voltmeter"), list(VM1_LABELS),
                                          [VM1_LABELS[k] for k in VM1_LABELS], "vm1", "coil")],
     "frame_dt": 0.005, "stop": {"world_s": 0.02}, "quantize": {"scope.s": "u16:col"},
     "instruments": ["n1", "n2", "vm1", "vm2"],
     "columns": [{"id": "N1", "label": T("N₁"), "from": "n1"}, {"id": "N2", "label": T("N₂"), "from": "n2"},
                 {"id": "U1", "label": T("U₁, V"), "from": "vm1"}, {"id": "U2", "label": T("U₂, V"), "from": "vm2"},
                 {"id": "n", "label": T("N₂/N₁"), "expr": "N2 / N1"}, {"id": "k", "label": T("U₂/U₁"), "expr": "U2 / U1"}],
     "plot": {"x": "n", "y": "k", "fit": "line0", "fits": ["line0", "line"]},
     "laws": [{"x": "n", "y": "k", "model": "line0", "quantity": "slope",
               "label": T("U₂/U₁ over N₂/N₁ (ideal transformer)"), "unit": "", "reference": "ratio_open"}],
     "readouts": ["U1", "U2", "I1", "I2", "ratio"]},
    {"id": "currents", "title": T("A transformer's currents"),
     "goal": T("The same transformer under load, now with an 87V on AC amperes (A input) in each winding's circuit "
               "beside the two voltmeters: compare I₁/I₂ with N₂/N₁, and the power given to the load with the power "
               "taken from the supply."),
     "hint": T("the A input's 6 A range is specified from 3 % of it, 0.18 A: a smaller current (a light load, the "
               "magnetising current) gives no reading with an accuracy here"),
     "preset": "currents", "fixed": {"meters": "lab", "vm1": "coil"},
     # the primaries 562 18 and 562 13: the 500-turn 562 14 takes less than the A input's 0.18 A at every load but 1 Ω
     "controls": [_sel("pri", T("Primary coil"), ["562_18", "562_13"], [COIL_LABELS[k] for k in ("562_18", "562_13")],
                       "primary", "562_13"), _SEC, _LOAD3],
     "frame_dt": 0.005, "stop": {"world_s": 0.02}, "quantize": {"scope.s": "u16:col"},
     "instruments": ["n1", "n2", "vm1", "vm2", "am1", "am2"],
     "columns": [{"id": "N1", "label": T("N₁"), "from": "n1"}, {"id": "N2", "label": T("N₂"), "from": "n2"},
                 {"id": "U1", "label": T("U₁, V"), "from": "vm1"}, {"id": "U2", "label": T("U₂, V"), "from": "vm2"},
                 {"id": "I1", "label": T("I₁, A"), "from": "am1"}, {"id": "I2", "label": T("I₂, A"), "from": "am2"},
                 {"id": "n", "label": T("N₂/N₁"), "expr": "N2 / N1"}, {"id": "kI", "label": T("I₁/I₂"), "expr": "I1 / I2"},
                 {"id": "eta", "label": T("U₂I₂/(U₁I₁)"), "expr": "(U2 * I2) / (U1 * I1)"}],
     "plot": {"x": "n", "y": "kI", "fit": "line0", "fits": ["line0", "line"]},
     "laws": [{"x": "n", "y": "kI", "model": "line0", "quantity": "slope",
               "label": T("I₁/I₂ over N₂/N₁ (ideal transformer)"), "unit": "", "reference": "currents_ideal"}],
     "readouts": ["U1", "U2", "I1", "I2", "ratio"]},
]

WORKSHEET = {
    "frp": [
        {"system": "FRP-SOO-2025-base", "programme": T("Russian federal programme, basic level, grades 10–11 (2025)"),
         "grade": 11, "kind": "lab", "part": "rlc",
         "name": T("“Investigation of alternating current in a circuit of a capacitor, a coil and a resistor in "
                   "series”")},
        {"system": "FRP-SOO-2025-base", "programme": T("Russian federal programme, basic level, grades 10–11 (2025)"),
         "grade": 11, "kind": "demonstration", "part": "period", "name": T("“Free electromagnetic oscillations”")},
        {"system": "FRP-SOO-2025-base", "programme": T("Russian federal programme, basic level, grades 10–11 (2025)"),
         "grade": 11, "kind": "topic", "part": "ratio",
         "name": T("“The transformer. Production, transmission and consumption of electric energy”")},
    ],
    "goal": T("Find how a series RLC circuit answers a generator's frequency, what sets the period of a capacitor's "
              "free oscillation in a coil, and how a transformer's voltages and currents compare with its turns."),
    "bench": [
        T("Part 1: a Tektronix AFG1022 generator (50 Ω output, its amplitude 10 Vpp for High Z), a Fluke 87V on AC "
          "amperes (mA input) in series, a Vishay PR02 resistor (10 or 47 Ω), LD's coil 562 15 (1000 turns, no core) "
          "and a WIMA MKS 4 capacitor (0.1 or 1 µF); a second 87V on AC volts across the part you choose; a Tektronix "
          "TDS2002B with two 10X probes, CH1 on the generator's output, CH2's tip on the coil's near end with its "
          "reference clip at the generator's return or at the coil's far end. The generator's and the scope's returns "
          "are earthed."),
        T("Part 2: an Agilent E3610A supply (2 or 10 V) charges a WIMA MKS 4 capacitor (0.1 to 10 µF) through a "
          "two-way switch for 10 s; the switch then turns it onto the coil 562 15, without core or on LD's U-core "
          "562 11 with its yoke; the scope's CH1 on the capacitor."),
        T("Part 3: the school's AC supply Block VC 10/1/9 (9 V, 50 Hz) on a primary coil (562 18, 562 13 or "
          "562 14) on the U-core with its yoke, a secondary coil (562 18, 13, 14 or 15) on the other leg, its load a "
          "PHYWE slide rheostat (100 Ω; 10 Ω; 10 Ω set to 1 Ω) or nothing; two 87V on AC volts."),
        T("Part 4: the same transformer with a load, and two more 87V on AC amperes (A input), one in each "
          "winding's circuit."),
        T("Every set-up is computed in its steady state (part 2: from the switch); the bench changes nothing "
          "between two readings."),
    ],
    "procedure": [
        T("Part 1: at each frequency read the current and the voltage across R, the coil, C and all three; find the "
          "frequency of the largest current and of the largest U_C; add the three voltages and compare with the "
          "voltage across all three. Then move CH2's reference clip to the coil's far end and read again."),
        T("Part 2: for each capacitor put the cursors on the first two peaks and read Δt; plot Δt against √C. Then "
          "read Δt further along the ring, with the U-core and with the other charge."),
        T("Part 3: for each pair of coils read U₁ and U₂ with the secondary open and with each load; plot U₂/U₁ "
          "against N₂/N₁. Then read U₁ at the supply's sockets instead of the coil's."),
        T("Part 4: for each pair of coils and each load read U₁, U₂, I₁ and I₂; plot I₁/I₂ against N₂/N₁ and compare "
          "U₂I₂ with U₁I₁."),
    ],
    "record": [
        T("the table of each part with every reading and its error"),
        T("the plots: I against f (part 1), T against √C (part 2), U₂/U₁ against N₂/N₁ (part 3), I₁/I₂ against "
          "N₂/N₁ (part 4), with the fits you chose"),
        T("your conclusion for each part: what the readings show, and where they leave the simple formulas"),
    ],
    "record_rows": 15,
    "variants": [
        {"id": "grade11_rlc", "grade": 11, "label": T("Grade 11: resonance in a series circuit"),
         "steps": ["rlc"], "values": {"rlc": {"cap": "1.0", "res": "10.0", "vmp": "all", "clp": "return"}},
         "text": {"goal": T("Find the resonance frequency of a series RLC circuit and compare it with Thomson's "
                            "formula."),
                  "procedure": [T("Read the current at each frequency, plot it against f and find its largest value; "
                                  "compute 1/(2π√(LC)) with L = 36 mH.")],
                  "record": [T("the table and the plot"), T("the resonance frequency measured and computed")]}},
        {"id": "grade11_period", "grade": 11, "label": T("Grade 11: Thomson's formula"),
         "steps": ["period"], "values": {"period": {"cr": "none", "chg": "10.0"}},
         "text": {"goal": T("Check Thomson's formula T = 2π√(LC) on the air coil."),
                  "procedure": [T("For each capacitor read Δt between the first two peaks; plot T against √C and fit a "
                                  "line through the origin.")]}},
        {"id": "grade11_ratio", "grade": 11, "label": T("Grade 11: the transformer"),
         "steps": ["ratio"], "values": {"ratio": {"ld": "open", "v1p": "coil"}},
         "text": {"goal": T("Find how a transformer's voltages depend on its turns."),
                  "procedure": [T("With the secondary open, read U₁ and U₂ for each pair of coils; plot U₂/U₁ against "
                                  "N₂/N₁.")]}},
    ],
}

#: way 8's loaded ratios (U₂/U₁) at the ends of the 3-D leakage's numerical band ``kit.LEAK_BAND`` (review R-S4b T1;
#: tests/test_s46_ci.py computes them)
WAY8_BAND = {("562_13", "562_13", "r10"): (0.659, 0.651), ("562_13", "562_13", "r1"): (0.102, 0.099),
             ("562_13", "562_15", "r100"): (1.996, 1.958)}

#: the Watch's captions' numbers, read off the recordings (tests/test_s46_screens.py checks them against the recordings)
WATCH = {"free": {"f": 838.3, "Q": 18.2, "U1": 4.2, "U10": 0.9, "tau": 6.9},
         "iron": {"T0": 53.2, "T1": 50.9, "eddy": 26, "hyst": 51, "cu": 19, "H": 24},
         "transformer": {"open": 0.968, "r10": 0.655, "r1": 0.101, "I0": 0.070, "I10": 0.640, "I1": 0.905}}

VIZ = {
    "id": "s46_oscillating_circuit",
    "title": T("The oscillating circuit, resonance and the transformer"),
    "summary": T("A capacitor rings in a coil with and without LD's U-core, a series circuit answers a generator's "
                 "frequency, and a demountable transformer feeds a load: on real parts, an oscilloscope and real "
                 "multimeters."),
    "purpose": T("The school laboratory work on a computed bench: the period of free oscillations, the resonance, the "
                 "transformer's ratio; the teacher judges the results."),
    "version": "1.0",
    "schema": SCHEMA,
    "simulation": Simulation,
    "audience": "school",
    "section": "electromagnetism",
    "ui": "school",
    "teaser": T("Energy swings between a capacitor and a coil; iron changes the swing."),
    "curriculum": [{"system": "FRP-SOO-2025-base", "grade": 11}, {"system": "AQA-7408", "section": "3.7.5"}],
    # the four EX4 school worlds with each other (design §1.1; s24, s25, s27 added at I4), and the EX3 circuit worlds
    "related": ["s24_ohms_law", "s25_connections", "s27_emf_internal_resistance", "s32_ac_filter", "s26_lamp_circuit",
                "u45_power_electronics", "u46_electrons_in_wire", "s31_induction"],
    "recordings": [
        {"id": "free", "preset": "free", "seconds": 10, "fps": 30, "speed": 0.005, "seed": 1, "poster": 3,
         "quantize": {"scope.s": "u16:col"},
         "captions": [
             {"at": 0.0, "text": T("A 1 µF capacitor charged to 5 V is switched onto the coil 562 15 without core: the "
                                   "charge swings between them {f:.1f} times a second.", f=WATCH["free"]["f"]),
              "hold": 1.5},
             {"at": 2.0, "text": T("The energy passes from the capacitor's field to the coil's and back; each swing the "
                                   "winding and the capacitor's film take a little: {u1:.1f} V after one period, "
                                   "{u10:.1f} V after ten.", u1=WATCH["free"]["U1"], u10=WATCH["free"]["U10"])},
             {"at": 5.0, "text": T("The swing falls by e in {tau:.1f} ms: the circuit's Q is {q:.1f}.",
                                   tau=WATCH["free"]["tau"], q=WATCH["free"]["Q"])}]},
        {"id": "iron", "preset": "iron", "seconds": 10, "fps": 30, "speed": 0.2, "seed": 1, "poster": 4,
         "quantize": {"scope.s": "u16:col"},
         "captions": [
             {"at": 0.0, "text": T("The same coil on LD's U-core with its yoke, now with 10 µF: the period is {t0:.1f} "
                                   "ms, the iron multiplies the coil's inductance.", t0=WATCH["iron"]["T0"]),
              "hold": 1.5},
             {"at": 3.0, "text": T("As the swing decays the period shortens to {t1:.1f} ms: in the core model the "
                                   "iron's permeability falls with the field. The field stays below {hm:.0f} A/m, "
                                   "where LD's published loop has no data (it begins near 26 A/m): the model's "
                                   "prediction, a hypothesis until the core is measured.", t1=WATCH["iron"]["T1"],
                                   hm=WATCH["iron"]["H"])},
             {"at": 6.0, "text": T("Where did the energy go, by the model? {h:.0f} % to the core's hysteresis (its "
                                   "assumed small-field law), {e:.0f} % to the laminations' eddy currents, {c:.0f} % to "
                                   "the winding.", e=WATCH["iron"]["eddy"], h=WATCH["iron"]["hyst"],
                                   c=WATCH["iron"]["cu"])}]},
        {"id": "transformer", "preset": "xf_open", "seconds": 5.4, "fps": 30, "speed": 0.025, "seed": 1,
         "poster": 1, "quantize": {"scope.s": "u16:col"},
         "script": [
             {"at": 1.8, "cmd": "new_world", "args": {"preset": "transformer", "params": {"load": "r10"}}},
             {"at": 1.8, "cmd": "speed", "args": {"value": 0.025}},
             {"at": 3.6, "cmd": "new_world", "args": {"preset": "transformer", "params": {"load": "r1"}}},
             {"at": 3.6, "cmd": "speed", "args": {"value": 0.025}}],
         "captions": [
             {"at": 0.0, "text": T("Two coils of 250 turns on the U-core, the secondary open: U₂/U₁ = {k:.3f}, the "
                                   "primary takes {i:.3f} A to magnetise the core.", k=WATCH["transformer"]["open"],
                                   i=WATCH["transformer"]["I0"]), "hold": 1.0},
             {"at": 1.8, "text": T("A 10 Ω load: U₂/U₁ falls to {k:.3f}, the primary's current rises to {i:.3f} A.",
                                   k=WATCH["transformer"]["r10"], i=WATCH["transformer"]["I10"])},
             {"at": 3.6, "text": T("A 1 Ω load: U₂/U₁ = {k:.3f}. The flux that misses the other coil (the leakage) "
                                   "and the windings' resistance take the voltage.", k=WATCH["transformer"]["r1"])}]},
    ],
    "screens": [
        {"id": "watch", "kind": "watch", "recording": "free", "more": ["iron", "transformer"]},
        {"id": "explore", "kind": "explore", "label": T("Free oscillations"), "preset": "free10", "fixed": {},
         "controls": [dict(_COIL), dict(_CORE3), dict(_C3), dict(_R2), dict(_V2)],
         "acts": "next", "time": "flight", "fps": 15, "speed": "world",
         "stop": {"events": {"screen_end": 1}, "after_s": 0, "max_world_s": 3.0},
         "quantize": {"scope.s": "u16:col"}, "overlays": ["voltages"], "traces": 0,
         "readouts": ["t_s", "U_C", "I_L", "W_C", "W_L", "Q_cu", "Q_hyst", "Q_eddy", "Q_cap", "Q_R", "T_last",
                      "U_amp"]},
        {"id": "resonance", "kind": "explore", "label": T("Resonance"), "preset": "resonance", "fixed": {},
         "controls": [dict(_COIL), dict(_CORE2), dict(_C3), dict(_R2), dict(_VPP)],
         "acts": "now", "time": "axis", "axis": {"label": T("Generator's frequency"), "unit": T("Hz"), "measurable": "f"},
         "stop": {"frames": "all"}, "quantize": {"scope.s": "u16:col"}, "overlays": ["voltages"], "traces": 0,
         "readouts": ["f", "I", "U_g", "U_R", "U_L", "U_C", "phase"]},
        {"id": "transformer", "kind": "explore", "label": T("Transformer"), "preset": "transformer", "fixed": {},
         "controls": [dict(_PRI), dict(_SEC), {"param": "yoke", "values": [True, False], "default": True,
                                               "label": T("Yoke")}, dict(_LOAD5)],
         "acts": "next", "time": "flight", "fps": 10, "speed": 0.008,
         "stop": {"events": {"screen_end": 1}, "after_s": 0, "max_world_s": 0.1},
         "quantize": {"scope.s": "u16:col"}, "overlays": ["voltages"], "traces": 0,
         "readouts": ["t_s", "U1", "U2", "ratio", "I1", "I2", "I_ratio", "I_mag", "B_hat", "Pcu", "P_hyst", "P_eddy",
                      "eff"]},
        {"id": "line", "kind": "explore", "label": T("Power line"), "preset": "line", "fixed": {},
         "controls": [dict(_TRANS), dict(_RLINE), dict(_USET)],
         "acts": "next", "time": "flight", "fps": 10, "speed": 0.008,
         "stop": {"events": {"screen_end": 1}, "after_s": 0, "max_world_s": 0.1},
         "quantize": {"scope.s": "u16:col"}, "overlays": ["voltages"], "traces": 0,
         "readouts": ["t_s", "U_lamp", "P_rated", "light_pct", "U_high", "I_line", "U_drop", "P_line", "P_xfmr",
                      "P_lamps", "eff", "T_f"]},
        {"id": "lab", "kind": "lab", "instruments": INSTRUMENTS, "steps": STEPS, "worksheet": WORKSHEET},
    ],
}
