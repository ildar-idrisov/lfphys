# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""An alkaline cell (Energizer E91, AA/LR6) as a fitted equivalent circuit in the circuit solver's charge–flux form
(EX4 design ``sources/explore_EX4_2026-12-07_design.md`` §2.2, §2.7, §4.3; step E-Cell).

**The law.** Between the cell's terminals p (+) and n (−)

    v_p − v_n = E(Q) − R0(Q, T)·i − v1 − v2 − v3,        C_k dv_k/dt = i − v_k / R_k(Q, T),        dQ/dt = i,

i the current out of the + terminal, Q the charge drawn (the state of charge), E(Q) the rested cell's open-circuit
voltage, R0 everything faster than the published trace resolves (about a millisecond: Energizer's «electronic
resistance», «seen within the first few milliseconds»), and three polarisation branches R_k ∥ C_k (the «ionic» part):
τ1 ≈ 6.5 ms and τ2 ≈ 0.32 s from the dual-pulse trace, τ3 ≈ 2.7 h from the discharge curves (the slow transport whose
relaxation gives a resting cell back part of its capacity). The open-circuit voltage is a nonlinear capacitor: its
charge is Q and its voltage E(Q), so the chemical energy drawn, ∫E·i dt = ∫E dQ, is the decrease of the stored energy
W = −∫_{Q₀}^{Q} E dQ′ (referred to the cell's state at its construction), and the solver's energy ledger accounts for
it with no source term: chemical energy drawn = the losses (R0 i² + Σ v_k²/R_k) + the energy delivered at the
terminals + the change of the branches' ½C_k v_k². The resistances scale with the state of charge by the published
1 s resistance through a discharge, g(Q); the fast ones (R0, R1, R2) with the temperature by the published resistance
of a fresh E91, f(T), the slow one by Arrhenius' law with a fitted activation energy; the capacitances are those of a
fresh cell's time constants at the run's temperature (C_k ∝ 1/f(T): a fresh cell's τ_k do not depend on the
temperature, an assumption, so that fig. 2's 100 ms resistance holds at every temperature) and constant during a run,
so the branches' energies are exact state functions (as the cell discharges, the resistances and with them the time
constants grow).

**Where every number comes from.** The curves were read from the documents' vector drawings by
``sources/explore_EX4_2026-12-07/ecell_digitise.py`` (calibration residuals ≤ 3 mV, ≤ 3 mΩ, ≤ 0.3 ms) and fitted by
``ecell_fit.py`` beside it (its output ``ecell_fit.txt``: every number below and every check):

* Energizer, «Battery Internal Resistance», technical bulletin v1.1.0 (December 2005): fig. 1, «if a 5 mA
  stabilization load is used in combination with a 505 mA pulse, the change in current is 500 mA. If the voltage
  changes from 1.485 to 1.378, the delta voltage would be 0.107 Volts»: its trace fitted with R0 and two RC branches on
  the pulse and the recovery (``E91["fig1_fit"]``: 0.83 mV rms against the drawing's 1.8 mV pixel steps; r(100 ms)
  0.216 Ω against the text's 0.214 Ω); fig. 2, «the total effective resistance of a fresh Energizer E91 AA alkaline
  battery» from −40 to +50 °C: the magnitude at 100 ms (0.1373 Ω at 21 °C) and f(T). The trace's own cell is not said
  to be an AA («approximately 150 to 300 milliohms, depending on size»): only its shape (the ratios and time
  constants) is used, scaled by 0.636 to fig. 2.
* Energizer, «Alkaline Manganese Dioxide Handbook and Application Manual» (2018), AA/LR6: fig. 10 («50mA Discharge Ri
  Test (10mA / 500mA Pulse) at 21C») gives g(Q) (its «1 Sec Ri»: 0.130 Ω fresh to 0.62 Ω at 2.66 A·h) and the
  capacity scale; E(Q), R3(Q) and C3 are fitted to fig. 10 (50 mA, and its first pulse on the fresh cell: 10 mA, then
  500 mA for 1 s), fig. 12 (100 mA), fig. 5 (250 mA at 20 °C) and fig. 14 (capacity to 0.9 V, continuous and «10% duty
  cycle (10 sec. ON / 90 sec. OFF)», 250, 500, 1000 mA); the activation energy to fig. 5 at 0 and −20 °C.
* Energizer E91 product data sheet, form EBC-1102Q (Energizer's own address, data.energizer.com/pdfs/e91.pdf, serves an
  HTML page; the copy read: https://courses.egr.uh.edu/ECE/ECE2100/Archive/Spring%202024%20Honors/E91.pdf, sha256
  9283de2beb50e6dc…; form EBC-1102P, https://www.farnell.com/datasheets/1968873.pdf, sha256 4765c4f70d023d2c…, carries
  the same quotes and drawings): «Nominal IR: 150 to 300 milliohms (fresh)», «Operating Temp: -18°C to 55°C»; its
  curves are the model's checks, not fitted (``ecell_fit.txt`` §5).

**The fresh cell against its published checks** (R-E4a C1; ``ABOUT["conflicts"]``, tested). The handbook's «Testing»:
«the load would be approximately 10 ohms. A fresh (unused) battery will typically test at about 1.5 volts CCV» (one to
two seconds under load). The model reads 1.585 V at 1 s on 10 Ω. The same handbook's curves put a fresh AA there too:
fig. 10's first pulse (1.6044 V at 10 mA, 1.5283 V after 1 s at 500 mA), interpolated to the 0.16 A of 10 Ω, gives
1.581 V; fig. 12's first point (1.604 V at 100 mA after 13 s), shifted to 0.16 A by the model's 0.19 Ω, gives 1.593 V.
«About 1.5 volts» is the round figure for every cylindrical size, not this cell's value. [error in earlier] E-Cell's fit
read 1.611 V: its E(0) = 1.641 V was held by fig. 12's first point alone, 17–35 mV above fig. 10's first pulse; the
pulse is now in the fit, with a knot of E(Q) at 0.02 A·h (E(0) 1.614 V). The
resistance at 1 s, 0.189 Ω, is 45 % above fig. 10's plotted «1 Sec Ri» (0.130 Ω) and 22 % above its own first pulse's
ΔV/ΔI (0.155 Ω): fig. 2's E91 has 0.137 Ω already at 100 ms, and an RC network's r(t) only grows with t, so the
documents cannot all hold for one cell. At 100 ms the model has fig. 2's 0.137 Ω, 8 % below the sheet's «Nominal IR:
150 to 300 milliohms (fresh)», a range the handbook gives for all sizes («approximately 150 to 300 milliohms, depending
on size»).

**What it is not** (``ABOUT``): a phenomenological equivalent circuit of a typical cell, not electrochemistry; linear
in the current at a given state (the published curves show a polarisation that grows less than linearly with the
current, and they disagree with each other by 20–40 mV: the fit cannot follow all of them, its residuals are stated);
currents above the published 2 A (a short circuit through a meter: about 5 A) are a linear extrapolation, flagged by
the event ``beyond_data``; a resting cell's recovery only as far as the fitted branches carry it; no ageing or
self-discharge in storage; the open-circuit voltage independent of the temperature (no published value); no reverse
charging (flagged).

**The DC operating point: a rested cell just connected.** A cell under a steady load has no steady state (it
discharges, and its slowest branch takes hours), so in the solver's DC mode the cell's state is held at its rest
values, as at its construction: the state of charge at the construction's, every polarisation branch at v_k = 0 (held
states, like the state of charge); only E(Q₀) and R0 then set the terminal voltage, U = E(Q₀) − R0·i, the voltage of the
rested cell the instant a load is connected. A run started from this point (``start="dc"``) is the cell connected at
t = 0 (the same as ``start="zero"`` for the cell's own states). [error in earlier] Until R-E4a (C2) the branches were
put at their steady state v_k = R_k·i with the state of charge held: on 10 Ω that read 1.506 V, the voltage of a cell
that had carried the load for many hours (its slow branch, τ ≈ 2.7 h, fully polarised) yet had drawn no charge — a
state no cell has; a 0.03 Ω short present from the start gave 1.77 A instead of the R0-limited 14.5 A. This needs the
solver's mode inside the device: the cell declares ``uses_mode``, and ``circuit_devices.DeviceElement`` passes the
mode to such devices, so ``circuit_devices.as_element`` and ``cell_element`` (``CellElement``) give the same element.
In the transient and AC analyses the full law holds (the AC impedance includes the chemical capacitance 1/(dE/dQ)).
"""

from __future__ import annotations

import math

import numpy as np

from lfphys.codes import coded
from lfphys.i18n import T
from lfphys.theories.models.circuit_devices import Device, DeviceElement, Pchip

ABOUT = {
    "layer": "theories", "kind": "model",
    "title": T("An alkaline cell (Energizer E91, AA): EMF, ohmic and polarisation resistance"),
    "statement": T("The cell as an equivalent circuit fitted to the manufacturer's published curves: the open-circuit "
                   "voltage as a nonlinear capacitor of the charge drawn (its stored energy is the chemical energy), "
                   "an ohmic resistance and three polarisation branches R ∥ C (milliseconds, a third of a second, "
                   "hours), the resistances scaled with the state of charge by the published 1 s resistance through a "
                   "discharge and with the temperature by the published resistance of a fresh E91 (the slow branch by "
                   "Arrhenius' law fitted to the published cold discharges)."),
    "validity": T("fitted to Energizer's published curves of typical cells: the resistance at −40 to +50 °C, the "
                  "discharges at 21 °C (50 to 1000 mA) and at 0 and −20 °C (250 mA); domain −20 to +50 °C and the "
                  "charge drawn up to the 50 mA curve's end; linear in the current (a short circuit's 5 A is an "
                  "extrapolation, flagged); no recovery chemistry beyond the fitted branches, no ageing, no "
                  "self-discharge, no reverse charging (flagged); the open-circuit voltage independent of the "
                  "temperature; a typical cell, not a particular one; the DC operating point is the rested cell "
                  "just connected (the polarisation and the state of charge held at rest: R0 alone limits the "
                  "current)"),
    "basis": [T("Energizer: Battery Internal Resistance, technical bulletin v1.1.0 (December 2005), figs. 1 and 2"),
              T("Energizer: Alkaline Manganese Dioxide Handbook and Application Manual (2018), figs. 5, 10, 12, 14"),
              T("Energizer E91 product data sheet, form EBC-1102Q, the copy at "
                "courses.egr.uh.edu/ECE/ECE2100/Archive/Spring%202024%20Honors/E91.pdf (Energizer's own address serves "
                "no PDF; the model's checks)")],
    "conflicts": [T("electrochemistry (the electrodes' Butler–Volmer kinetics, diffusion in the zinc gel and the "
                    "manganese dioxide, the end of discharge) is replaced by fitted linear branches. The published "
                    "curves disagree with each other: the resistance at 21 °C is 0.137 Ω (bulletin fig. 2, the E91), "
                    "0.148 Ω (handbook fig. 11) and 0.130 Ω at 1 s (handbook fig. 10), against 0.214 Ω of the "
                    "bulletin's example; the capacity at 250 and 500 mA differs by up to 12 % between the "
                    "handbook and the E91 data sheet. The fit's residuals: 8 mV on the first pulse of a fresh cell, "
                    "14, 25 and 46 mV rms on the 50, 100 and 250 mA discharges, 70 and 69 mV at 0 and −20 °C; the E91 "
                    "sheet's capacities at 10 to 100 mA "
                    "within 8 %, at 250 to 1000 mA 21 to 34 % above it, at 1.5 and 2 A 14 and 40 % below it. "
                    "Between 0.03 s and an hour the model rests on the 0.32 s branch, whose time constant the "
                    "published trace fixes only to 28 %: a hypothesis there"),
                  T("the fresh cell's published checks at 21 °C: on about 10 Ω for one to two seconds the handbook "
                    "says «A fresh (unused) battery will typically test at about 1.5 volts CCV»; the model reads "
                    "1.585 V at 1 s on 10 Ω (+0.085 V), as the same handbook's curves do (fig. 10's first pulse "
                    "interpolated to 0.16 A: 1.581 V; fig. 12's first point: 1.593 V): «about 1.5 volts» is a round "
                    "figure for every cylindrical size. The resistance at 1 s, 0.189 Ω, is 45 % above fig. 10's «1 Sec "
                    "Ri» (0.130 Ω) and 22 % above its first pulse (0.155 Ω), but fig. 2 gives this cell 0.137 Ω "
                    "already at 100 ms; at 100 ms the model's 0.137 Ω is 8 % below the data sheet's «Nominal IR: 150 "
                    "to 300 milliohms (fresh)», a range the handbook gives for all sizes. The first pulse of a fresh "
                    "cell, read with the linear model, gives the open-circuit voltage as 1.606 V from its 10 mA level "
                    "and 1.623 V from its 500 mA level (the polarisation grows less than linearly with the current); "
                    "the fit's 1.614 V lies between")],
}

# ------------------------------------------------------------------------------------------------------------------
# the data (the fitted part generated by ecell_fit.py; Q in ampere-hours, T in °C, resistances in ohms, C in farads)

E91 = {
    "title": T("Energizer E91 (AA, alkaline)"),
    "basis": ("Energizer bulletin «Battery Internal Resistance» v1.1.0 (data.energizer.com/pdfs/batteryir.pdf, sha256 "
              "19c8dc9430dd916c…) figs. 1, 2; Alkaline Handbook (2018, data.energizer.com/pdfs/alkaline_appman.pdf, "
              "sha256 03dcd59e7cc2ebb9…) figs. 5, 10, 12, 14; checks: E91 data sheet EBC-1102Q, the copy at "
              "courses.egr.uh.edu/ECE/ECE2100/Archive/Spring%202024%20Honors/E91.pdf (sha256 9283de2beb50e6dc…; "
              "Energizer's own data.energizer.com/pdfs/e91.pdf serves an HTML page; form EBC-1102P, "
              "www.farnell.com/datasheets/1968873.pdf, sha256 4765c4f70d023d2c…, has the same quotes), handbook figs. "
              "11, 13"),
    "T_ref": 21.0,                 # the handbook's discharges' temperature («at 21C»)
    "T_range": (-20.0, 50.0),      # fig. 2 reaches −40 °C, the cold discharges (the slow branch) only −20 °C
    "I_data": 2.0,                 # A: the E91 sheet's «Constant Current Performance» reaches 2000 mA
    "I_reverse": 1e-3,             # A: a reverse current beyond this is recorded as «charging»
    "Q_end": 2.7165,               # A·h: fig. 10's 50 mA curve at its last published point (0.854 V, 53.7 h)
    # fig. 1's trace (its own cell): R0, R1, τ1, R2, τ2 (1σ 0.0008 Ω, 0.0008 Ω, 0.2 ms, 0.025 Ω, 88 ms)
    "fig1_fit": {"R0": 0.130628, "R1": 0.053697, "tau1": 0.006511, "R2": 0.117217, "tau2": 0.317554},
    # the E91 at 21 °C, fresh: fig. 1's shape scaled to fig. 2's 0.1373 Ω at 100 ms
    "fast": {"R0": 0.083036, "R1": 0.034134, "tau1": 0.006511, "R2": 0.074511, "tau2": 0.317554},
    # bulletin fig. 2 (°C, Ω), one point per 2.5 °C band of the drawing's polyline, made non-increasing
    "R_T": ([-39.9, -34.8, -30.0, -24.8, -22.4, -17.7, -10.1, -5.3, -0.2, 9.8, 20.1, 25.3, 30.9, 35.6, 40.0, 43.2, 47.6,
             50.0],
            [0.9038, 0.77078, 0.63776, 0.50405, 0.45111, 0.37103, 0.30022, 0.27377, 0.24733, 0.18513, 0.14076, 0.12288,
             0.11361, 0.105, 0.09643, 0.08712, 0.07855, 0.07855]),
    # handbook fig. 10's «1 Sec Ri» over its start (A·h, ×), the median of each 3 h, made non-decreasing
    "g": ([0.0, 0.0759, 0.2278, 0.3797, 0.5316, 0.6834, 0.8353, 0.9872, 1.1391, 1.2909, 1.4428, 1.5947, 1.7466, 1.8984,
           2.0503, 2.2022, 2.3541, 2.5059, 2.6578],
          [1.0, 1.0, 1.11755, 1.21542, 1.31329, 1.41117, 1.50878, 1.50878, 1.58225, 1.70453, 1.99789, 2.40135, 3.12252,
           3.61163, 3.85618, 3.92643, 4.07617, 4.61713, 4.78507]),
    # fitted: the rested open-circuit voltage (A·h, V). [error in earlier] E-Cell's fit (2026-12-07) held E(0) only by
    # fig. 12's first point and gave 1.64112 V, 17–35 mV above fig. 10's first pulse on the fresh cell, and its
    # first interval (0–0.05 A·h) missed the first points after the start by up to 44 mV; with that pulse in the fit
    # and a knot at 0.02 A·h (R-E4a C1) E(0) is 1.61446 V, the knots from 0.15 A·h on move by ≤ 0.5 mV
    # (ecell_fit.txt §4a, §4; ecell_fit_as_e_cell.txt reproduces E-Cell's literal)
    "E": ([0.0, 0.02, 0.05, 0.15, 0.3, 0.5, 0.8, 1.1, 1.4, 1.7, 2.0, 2.25, 2.45, 2.6, 2.75],
          [1.61446, 1.58069, 1.48696, 1.46729, 1.44066, 1.41533, 1.39117, 1.36528, 1.34662, 1.32596, 1.26621, 1.19545,
           1.11884, 1.06832, 1.01922]),
    # fitted: the slow branch R3(Q) at 21 °C (A·h, Ω), C3 (F), its activation energy (J/mol)
    "slow": [{"Q": [0.0, 0.75, 1.5, 2.0, 2.4, 2.75], "R": [0.7017, 0.88443, 1.1456, 1.84051, 3.2093, 5.51075],
              "C": 13869.0, "Ea": 28244.4}],
    # the fit's residuals (rms, max in V; capacities model, data in mA·h)
    "residuals": {"fig1_rms_V": 0.000834, "fig1_max_V": 0.002464,
                  "fig10_first_pulse_V": (0.008139, 0.00818),
                  "fig10_50mA_V": (0.013798, 0.04073), "fig12_100mA_V": (0.024531, 0.113171),
                  "fig5_250mA_20C_V": (0.046475, 0.079309), "fig5_250mA_0C_V": (0.069812, 0.118747),
                  "fig5_250mA_m20C_V": (0.069208, 0.142047),
                  "fig14_mAh": {"250 continuous": (1864.9, 1776.4), "250 duty": (2361.3, 2283.6),
                                "500 continuous": (1427.1, 1285.2), "500 duty": (1855.2, 1839.9),
                                "1000 continuous": (862.9, 889.0), "1000 duty": (1372.7, 1380.3)}},
}

R_GAS = 8.314462618        # J/(mol K)


def _bad(msg, **kw):
    return coded(ValueError(msg), "device.bad_parameter", **kw)


def _out(msg, **kw):
    return coded(ValueError(msg), "data.out_of_range", **kw)


class Cell(Device):
    """The cell between ``p`` (+) and ``n`` (−); internal unknowns the current ``i`` (A, out of +), the polarisation
    branches' voltages ``v1``…``v3`` (V) and the charge drawn since the construction ``dq`` (C). ``Q0_Ah``: the charge
    already drawn (0: fresh), the cell rested (every branch at 0); ``T_C`` the cell's temperature (constant)."""

    terminals = ("p", "n")
    #: ``evaluate`` takes the solver's mode (the DC operating point holds the state of charge);
    #: ``circuit_devices.DeviceElement`` passes it to devices that declare this
    uses_mode = True

    def __init__(self, data: dict | None = None, *, Q0_Ah: float = 0.0, T_C: float = 21.0, title=None):
        d = E91 if data is None else data
        T_lo, T_hi = d["T_range"]
        if not (T_lo <= float(T_C) <= T_hi):
            raise _out(T("the cell's temperature {t:.4g} °C is outside its published data ({lo:.4g} to {hi:.4g} °C)",
                         t=float(T_C), lo=T_lo, hi=T_hi), t=float(T_C))
        if not (0.0 <= float(Q0_Ah) < d["Q_end"]):
            raise _out(T("the charge drawn {q:.4g} A·h is outside the cell's data (0 to {e:.4g} A·h)",
                         q=float(Q0_Ah), e=d["Q_end"]), q=float(Q0_Ah))
        self.d = d
        self.Q0 = float(Q0_Ah) * 3600.0
        self.T_C = float(T_C)
        self.title = title if title is not None else d["title"]
        self._E = Pchip(d["E"][0], d["E"][1], extrapolate="linear")
        self._g = Pchip(d["g"][0], d["g"][1], extrapolate="hold")
        fT = Pchip(d["R_T"][0], d["R_T"][1], extrapolate="hold")
        self.f_fast = float(fT(self.T_C)) / float(fT(d["T_ref"]))
        f = d["fast"]
        self._Rfast = (f["R0"], f["R1"], f["R2"])
        self._slow, self.f_slow = [], []
        C_slow = []
        for s in d["slow"]:
            fs = math.exp(s["Ea"] / R_GAS * (1.0 / (self.T_C + 273.15) - 1.0 / (d["T_ref"] + 273.15)))
            self._slow.append(Pchip(s["Q"], np.log10(s["R"]), extrapolate="hold"))
            self.f_slow.append(fs)
            C_slow.append(s["C"] / fs)                  # τ3 = R3·C3 independent of the temperature
        # the capacitances: τ/R of a fresh cell at the temperature, so that a fresh cell's time constants do not depend
        # on it (fig. 2's 100 ms value is then reproduced at every temperature); constant during a run (the
        # resistances follow the state of charge, the time constants with them)
        self.C = [f["tau1"] / (f["R1"] * self.f_fast), f["tau2"] / (f["R2"] * self.f_fast)] + C_slow
        nb = len(self.C)
        self.internal = ("i",) + tuple(f"v{k + 1}" for k in range(nb)) + ("dq",)
        self.internal_kinds = ((("i", "i", None),) + tuple((f"v{k + 1}", "x", 1e-9) for k in range(nb))
                               + (("dq", "x", 1e-9),))
        self.flags = {"beyond_data": False, "charging": False, "exhausted": False}

    # ------------------------------------------------------------------------------------------- the laws
    def emf(self, Q_C: float):
        """E(Q) (V) and dE/dQ (V/C) at the charge drawn Q (C)."""
        qa = Q_C / 3600.0
        return float(self._E(qa)), float(self._E(qa, 1)) / 3600.0

    def resistances(self, Q_C: float):
        """[R0, R1, R2, R3] (Ω) at the charge drawn Q (C) and the cell's temperature, and their derivatives dR/dQ."""
        qa = Q_C / 3600.0
        g, dg = float(self._g(qa)), float(self._g(qa, 1)) / 3600.0
        R = [r * self.f_fast * g for r in self._Rfast]
        dR = [r * self.f_fast * dg for r in self._Rfast]
        for P, fs in zip(self._slow, self.f_slow):
            r = fs * 10.0 ** float(P(qa))
            R.append(r)
            dR.append(r * math.log(10.0) * float(P(qa, 1)) / 3600.0)
        return R, dR

    def evaluate(self, x, t: float = 0.0, mode: str = "tran"):
        x = np.asarray(x, float)
        nb = len(self.C)
        n = 3 + nb + 1
        f, q = np.zeros(n), np.zeros(n)
        jf, jq = np.zeros((n, n)), np.zeros((n, n))
        ii, iq = 2, 3 + nb
        cur, dq = x[ii], x[iq]
        E, dE = self.emf(self.Q0 + dq)
        R, dR = self.resistances(self.Q0 + dq)
        v = x[3:3 + nb]
        f[0], f[1] = -cur, cur
        jf[0, ii], jf[1, ii] = -1.0, 1.0
        f[ii] = (x[0] - x[1]) - E + R[0] * cur + float(np.sum(v))
        jf[ii, 0], jf[ii, 1], jf[ii, ii] = 1.0, -1.0, R[0]
        jf[ii, 3:3 + nb] = 1.0
        jf[ii, iq] = -dE + dR[0] * cur
        for k in range(nb):
            r = 3 + k
            Rk = R[k + 1]
            f[r] = v[k] / Rk - cur
            jf[r, r], jf[r, ii] = 1.0 / Rk, -1.0
            jf[r, iq] = -v[k] * dR[k + 1] / (Rk * Rk)
            q[r] = self.C[k] * v[k]
            jq[r, r] = self.C[k]
        if mode == "dc":
            # a rested cell just connected (module docstring): the state of charge and the branches held at rest
            for k in range(nb):
                r = 3 + k
                f[r], q[r] = v[k], 0.0
                jf[r, :] = 0.0
                jq[r, r] = 0.0
                jf[r, r] = 1.0
            f[iq] = dq
            jf[iq, iq] = 1.0
        else:
            f[iq] = -cur
            jf[iq, ii] = -1.0
            q[iq] = dq
            jq[iq, iq] = 1.0
        return f, q, jf, jq

    # ------------------------------------------------------------------------------------------- energy, topology
    def describes_energy(self) -> bool:
        return True

    def chemical_energy(self, dq_C: float) -> float:
        """∫ E dQ from the construction's state over the charge dq (C): the chemical energy drawn (J), exact (the cubic
        Hermite pieces of E(Q) integrated in closed form)."""
        a = self.Q0 / 3600.0
        return 3600.0 * (self._E.integral(a + dq_C / 3600.0) - self._E.integral(a))

    def stored_energy(self, x) -> float:
        """Σ ½ C_k v_k² − ∫_{Q₀}^{Q₀+dq} E dQ (J): the branches' energy and the chemical energy referred to the
        construction's state (it falls as the cell delivers)."""
        x = np.asarray(x, float)
        nb = len(self.C)
        e = sum(0.5 * self.C[k] * x[3 + k] ** 2 for k in range(nb))
        return float(e - self.chemical_energy(float(x[3 + nb])))

    def dissipated_power(self, x, t: float = 0.0) -> float:
        """R0 i² + Σ v_k² / R_k (W)."""
        x = np.asarray(x, float)
        nb = len(self.C)
        R, _ = self.resistances(self.Q0 + float(x[3 + nb]))
        return float(R[0] * x[2] ** 2 + sum(x[3 + k] ** 2 / R[k + 1] for k in range(nb)))

    def links(self) -> dict:
        """A DC path between the terminals (the cell fixes their voltage difference), never a short."""
        return {"dc": [(0, 1)], "short": [], "vsrc": [], "cap": [], "any": [(0, 1)]}

    # ------------------------------------------------------------------------------------------- events (recorded)
    #: events that change no equation: they mark where the run leaves the model's data
    events_without_restart = ("beyond_data", "within_data", "charging", "exhausted")

    def event_values(self, x, t: float = 0.0) -> dict:
        x = np.asarray(x, float)
        cur = float(x[2])
        Q = (self.Q0 + float(x[3 + len(self.C)])) / 3600.0
        I_max = self.d["I_data"]
        return {"beyond_data": abs(cur) - I_max, "within_data": I_max - abs(cur),
                "charging": -cur - self.d["I_reverse"], "exhausted": Q - self.d["Q_end"]}

    def event_names(self) -> tuple:
        return ("beyond_data", "within_data", "charging", "exhausted")

    def on_event(self, name: str, x=None, t: float = 0.0) -> None:
        if name == "beyond_data":
            self.flags["beyond_data"] = True
        elif name == "within_data":
            self.flags["beyond_data"] = False
        elif name in ("charging", "exhausted"):
            self.flags[name] = True

    # ------------------------------------------------------------------------------------------- closed forms
    def open_circuit_voltage(self) -> float:
        """E at the construction's state (V): the rested cell's voltage."""
        return self.emf(self.Q0)[0]

    def effective_resistance(self, t: float) -> float:
        """(E − U(t))/I for a current step from rest at the construction's state, the state of charge frozen (Ω):
        R0 + Σ R_k (1 − e^(−t/τ_k)), τ_k = R_k C_k. Energizer's «total effective resistance» is its value at 0.1 s."""
        R, _ = self.resistances(self.Q0)
        return float(R[0] + sum(R[k + 1] * (1.0 - math.exp(-t / (R[k + 1] * self.C[k]))) for k in range(len(self.C))))

    def time_constants(self) -> list:
        """τ_k = R_k C_k (s) at the construction's state."""
        R, _ = self.resistances(self.Q0)
        return [R[k + 1] * self.C[k] for k in range(len(self.C))]

    def describe(self) -> dict:
        R, _ = self.resistances(self.Q0)
        return {"title": self.title, "Q0_Ah": self.Q0 / 3600.0, "T_C": self.T_C, "E": self.open_circuit_voltage(),
                "R0": R[0], "R_branches": R[1:], "C_branches": list(self.C), "tau": self.time_constants(),
                "R_100ms": self.effective_resistance(0.1), "R_1s": self.effective_resistance(1.0),
                # R_dc: the resistance once every branch has settled (hours), not the DC operating point's (R0)
                "R_60s": self.effective_resistance(60.0), "R_dc": float(sum(R)), "basis": self.d["basis"]}


class CellElement(DeviceElement):
    """The cell as a circuit element (``cell_element``): a ``DeviceElement``, which passes the solver's mode ("dc",
    "tran", "ac") to the cell (``uses_mode``), so that its DC operating point is the rested cell just connected (the
    state of charge and the polarisation held at rest; the module's docstring); kept as a name of its own for the
    worlds that use it."""


def cell_element(cell: Cell, name: str, p: str, n: str) -> CellElement:
    """The cell between the nodes p (+) and n (−) as an element of ``lfphys.theories.approx.circuits``."""
    if not isinstance(cell, Cell):
        raise _bad(T("cell_element needs a Cell"))
    return CellElement(cell, name, p, n)


#: the states the worlds use (the design's §4.3): fresh, and half the charge fig. 10 draws at 50 mA to its end, rested
CELLS = {
    "fresh": {"Q0_Ah": 0.0, "title": T("Energizer E91, fresh")},
    "half": {"Q0_Ah": 0.5 * E91["Q_end"], "title": T("Energizer E91, half discharged")},
}


def e91(state: str = "fresh", T_C: float = 21.0) -> Cell:
    """An Energizer E91 at the temperature T_C (°C) in the state "fresh" or "half" (``CELLS``)."""
    if state not in CELLS:
        raise _bad(T("unknown cell state {s}: one of {k}", s=str(state), k=", ".join(CELLS)))
    c = CELLS[state]
    return Cell(E91, Q0_Ah=c["Q0_Ah"], T_C=T_C, title=c["title"])
