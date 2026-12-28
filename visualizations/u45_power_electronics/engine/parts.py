# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The u45 bench's parts that the engine's catalogue (``lfphys.theories.models.circuit_devices``) does not have yet,
from their manufacturers' data, read and digitised by step W45 (2026-12-04), and the bench's drive waveforms. Each is a
candidate for the engine's catalogue (an item for the engine's catalogue); the circuit laws stay the engine's.

* ``SR``: the synchronous rectifier of AN201709's secondary, four Infineon BSC026N08NS5 in parallel (AN201709 Table 3:
  «Q1, Q2, Q3, Q4, Q5, Q6, Q7, Q8 BSC026N08NS5», four per half of the centre-tapped winding). Final Data Sheet Rev. 2.3
  (2022-09-23; infineon.com, sha256 7397c18eb9b07e0b…): «RDS(on) … 2.2 2.6 mΩ VGS=10V,ID=50A», «Qoss 88 nC VDD=40V»,
  «Coss 840 pF VGS=0V,VDS=40V,f=1MHz», «VSD 0.85 V VGS=0V,IF=50A», «trr 56 ns», «Qrr 92 nC VR=40V,IF=50A,
  diF/dt=100A/µs». The channel is a switch of R_DS(on)/4 (typical, 10 V) turned on and off by the controller's timing
  (its gate charge, Q_g 74 nC, is not modelled: the channel changes at once); the body diodes a SPICE diode fitted to
  the sheet's Diagram 12 (25 °C, digitised from the vector drawing: IS 1.1186·10⁻¹¹ A, N 1.0700, RS 0.865 mΩ, largest
  misfit 0.54 mV over 1–736 A; 0.844 V at 50 A against the printed 0.85 V), four in parallel (IS × 4, RS / 4), its
  transit time from the printed Q_rr; the output capacitance the sheet's Diagram 11 C_oss(V_DS) (digitised: its
  charge to 40 V is 88.3 nC against the printed 88 nC) as a charge, × 4.
* ``NonlinearCapacitor``: a capacitance given as a charge q(v) (the circuit solver's charge form: charge is conserved
  exactly), here an SR's C_oss.
* ``PowderChoke``: AN201709's output choke, 6 turns on a Magnetics High Flux 125µ toroid 58930A2 (AN201709 Fig. 22:
  «Core Part Number: Magnetics 58930-A2», «Turns: 6», «DC Resistance: 0.001 Ohms»). The core's data sheet (Magnetics
  C058930A2, revision 12/4/2014; sha256 e13b4214125d86fe…): «AL (nH/T2) 157 ± 8%», «Ae 65.4», «Le 63.5» mm, DC bias
  «80% 34.2», «50% 66.0» A·T/cm, and its «Typical DC Bias Performance» curve A_L(N·I), digitised from the vector
  drawing (83 points to 700 A·T; 81.6 % at 217 A·T and 52.4 % at 419 A·T, the printed 80 % and 50 % within 2–5 %).
  The incremental inductance is N²·A_L(N·I), so the core's flux Φ(F) = ∫₀^F A_L dF' (F = N·i), and the winding is a
  one-winding ``Transformer`` on this core. **[finding]** at full load (67 A: 402 A·T) the curve gives 85.9 nH, 3.09 µH,
  against AN201709 Fig. 22's «Inductance (full load): 2.05 µH» (its «Inductance (no load): 5.65 µH» is 36 × 157 nH):
  the designer's sheet and the core maker's typical curve differ by a third at full load; the bench uses the core
  maker's curve, the part's measured data.
* ``Levels``: a periodic waveform of levels with jumps (the gate drives: AN201709 Fig. 84's pulse transformers give
  +12 V to one gate of a leg and −12 V to the other, 0 V in the dead time).
"""

from __future__ import annotations

import dataclasses
import math

import numpy as np

from lfphys.i18n import T
from lfphys.theories.approx import circuits as K
from lfphys.theories.models import circuit_devices as CD

# --- BSC026N08NS5 --------------------------------------------------------------------------------------------------
#: Diagram 11 «Typ. capacitances», C_oss (pF) against V_DS (V), digitised from the sheet's vector drawing (W45)
BSC026_COSS = (
    (0.0, 5460.7), (3.13, 3854.1), (6.33, 3371.2), (9.53, 3018.2), (12.73, 2739.3), (15.93, 2499.4), (19.13, 2160.7),
    (22.33, 1826.2), (25.53, 1518.8), (28.73, 1255.9), (31.93, 1010.2), (35.13, 921.7), (38.33, 867.4), (41.53, 822.4),
    (44.73, 784.9), (47.93, 753.5), (51.13, 727.4), (54.33, 705.5), (57.53, 687.2), (60.73, 671.8), (63.93, 658.8),
    (67.12, 647.9), (70.33, 638.8), (73.53, 631.1), (76.73, 624.6), (79.92, 619.1),)
#: Diagram 12, 25 °C typical, fitted (W45): IS (A), N, RS (Ω) of one device
BSC026_DIODE = {"IS": 1.1186e-11, "N": 1.0700, "RS": 0.865e-3}
BSC026 = {"R_on": 2.2e-3, "R_on_max": 2.6e-3, "Qoss_40": 88e-9, "Coss_40": 840e-12, "Vsd_50A": 0.85,
          "trr": 56e-9, "Qrr": 92e-9, "Qrr_IF": 50.0, "Qrr_didt": 100e6, "Qg": 74e-9, "parallel": 4,
          "V_DS": 80.0,     # its rating (AN201709 §3.1.3: «OptiMOS™ 5 80 V»; the part's name, …08…: 80 V)
          "basis": "Infineon BSC026N08NS5 Final Data Sheet Rev. 2.3, 2022-09-23 (sha256 7397c18eb9b07e0b…)"}


class NonlinearCapacitor(K.Element):
    """A capacitor between a and b whose charge is ``cap.charge(v)`` × ``k`` (a ``PiecewiseExpCapacitance``; below 0 V
    the capacitance at 0 V)."""

    linear = False

    def __init__(self, name, a, b, cap, k: float = 1.0):
        super().__init__(name, a, b)
        self.cap, self.k = cap, float(k)

    def evaluate(self, x, t, ctx):
        v = float(x[0] - x[1])
        q = self.k * self.cap.charge(v)
        c = self.k * self.cap.C(max(v, 0.0))
        return (np.array([q, -q]), np.zeros(2), np.array([[c, -c], [-c, c]]), np.zeros((2, 2)))

    def stored(self, x):
        return self.k * self.cap.energy(float(x[0] - x[1]))

    def links(self):
        return {"dc": [], "short": [], "vsrc": [], "cap": [(0, 1)], "any": [(0, 1)]}


class GatePath(K.Element):
    """A gate's two paths in parallel from the driver (a) to the gate (b): R_on (AN201709 Fig. 84: R14, 22 Ω) both ways,
    and R_off (R13, 2.2 Ω) through a Schottky diode (BAT165) that conducts only from the gate back to the driver (the
    turn-off). The diode is taken as ideal with a smooth corner of ``eps`` (its forward drop of a few hundred mV is
    not modelled: the BAT165's data were not read): i(a→b) = v/R_on + ½(v − √(v² + ε²))/R_off."""

    linear = False

    def __init__(self, name, a, b, r_on: float, r_off: float, eps: float = 0.01):
        super().__init__(name, a, b)
        self.g_on, self.g_off, self.eps = 1.0 / float(r_on), 1.0 / float(r_off), float(eps)

    def _i(self, v):
        r = math.sqrt(v * v + self.eps * self.eps)
        return self.g_on * v + 0.5 * self.g_off * (v - r), self.g_on + 0.5 * self.g_off * (1.0 - v / r)

    def evaluate(self, x, t, ctx):
        i, g = self._i(float(x[0] - x[1]))
        return (np.zeros(2), np.array([i, -i]), np.zeros((2, 2)), np.array([[g, -g], [-g, g]]))

    def dissipated(self, x, t, left=False):
        v = float(x[0] - x[1])
        return self._i(v)[0] * v


def sr_parts(name: str, d: str, s: str, gate, parallel: int = BSC026["parallel"]):
    """The elements of one synchronous rectifier (``parallel`` × BSC026N08NS5) between drain d and source s, its
    channel's conductance ``gate`` (a ``Ramps`` waveform from 0 to 1) × 1/R_DS(on): [channel, body diode, C_oss]."""
    base = CD.DiodeModel(IS=BSC026_DIODE["IS"] * parallel, N=BSC026_DIODE["N"], RS=BSC026_DIODE["RS"] / parallel,
                         TNOM=298.15)
    # the transit time for the printed Q_rr at the printed test point, per device (the current shared by the four)
    tt = CD.tt_from_qrr(CD.DiodeModel(IS=BSC026_DIODE["IS"], N=BSC026_DIODE["N"], RS=BSC026_DIODE["RS"],
                                      TNOM=298.15), BSC026["Qrr"], BSC026["Qrr_IF"], BSC026["Qrr_didt"])
    diode = CD.Diode(CD.DiodeModel(**{**base.__dict__, "TT": tt}), 298.15)
    coss = CD.PiecewiseExpCapacitance([v for v, _ in BSC026_COSS], [c * 1e-12 for _, c in BSC026_COSS])
    return [RampedChannel(f"{name}.ch", d, s, BSC026["R_on"] / parallel, gate),
            CD.as_element(diode, f"{name}.bd", s, d),
            NonlinearCapacitor(f"{name}.oss", d, s, coss, parallel)]


def sr_coss(parallel: int = BSC026["parallel"]):
    return CD.PiecewiseExpCapacitance([v for v, _ in BSC026_COSS], [c * 1e-12 * parallel for _, c in BSC026_COSS])


# --- STTH3R06U: AN201709's clamp diodes D2, D3 ------------------------------------------------------------------------
#: ST DS3697 Rev 4 (October 2021; st.com, sha256 4d96e1479e266342…) Figure 2 «Forward voltage drop versus forward
#: current», the Tj = 25 °C curve (maximum values: the only 25 °C curve drawn), (V, A), digitised from the vector
#: drawing (review 2026-12-06 U1); Table 3: «VF … IF = 3 A … Tj = 25 °C … 1.7» V max.
STTH3R06_VF25 = (
    (0.975, 0.116), (1.087, 0.244), (1.16, 0.358), (1.26, 0.472), (1.3, 0.602), (1.333, 0.716), (1.361, 0.83),
    (1.411, 0.96), (1.507, 1.544), (1.585, 2.031), (1.647, 2.502), (1.754, 3.575), (1.793, 4.046), (1.838, 4.533),
    (1.877, 5.005), (1.949, 6.077), (1.983, 6.547), (2.017, 7.019), (2.051, 7.62), (2.107, 8.578), (2.14, 9.05),
    (2.162, 9.521), (2.196, 10.122), (2.442, 15.125), (2.65, 20.242), (2.846, 25.245), (3.025, 30.249),
    (3.356, 40.369), (3.512, 45.355), (3.66, 50.026),)
#: Figure 11 «Junction capacitance versus reverse voltage applied (typical values)», F = 1 MHz, Tj = 25 °C, (V, pF),
#: digitised from the vector drawing
STTH3R06_CJ = (
    (1.0, 56.56), (4.62, 29.94), (8.29, 23.25), (11.94, 19.95), (15.44, 17.89), (19.19, 16.38), (26.33, 14.36),
    (33.7, 13.01), (41.1, 11.92), (55.23, 10.45), (70.01, 9.57), (87.91, 8.67), (106.15, 8.03), (138.55, 7.12),
    (172.24, 6.52), (203.71, 6.1), (240.97, 5.66), (274.15, 5.35), (308.46, 5.12), (347.51, 4.85), (394.84, 4.59),
    (444.89, 4.39), (500.49, 4.16), (563.93, 3.98), (598.57, 3.85),)
#: the SPICE fit (``reviews/2026-12-06_internal_EX3-circuits/response_u/stth3r06_fit.py``): IS, N, RS to Figure 2 over
#: 0.1–10 A with IS at most Table 3's «IR … VR = VRRM … Tj = 25 °C … 3» µA (SPICE's reverse current is −IS): misfit at
#: most 0.13 V (8 %; one exponential and RS do not follow a PiN diode's maximum curve closely; the drop is 1–2 V on
#: the 400 V the clamp holds); CJO, VJ (≥ 0.3 V), M to Figure 11 within 6.1 % below 10 V and 1.5 % from 10 to 600 V; TT
#: 87.8 ns from Figure 6's «Qrr» at IF = IF(AV) = 3 A, 10 A/µs, VR = 400 V, Tj = 125 °C (81.4 nC) × Figure 8's 25 °C
#: ratio of Qrr (0.462), both digitised: 37.6 nC at 25 °C
STTH3R06 = {"VRRM": 600.0, "IR_25": 3e-6, "IF_AV": 3.0, "Vf_3A_max": 1.7, "trr_max": 35e-9, "Qrr_125": 81.4e-9,
            "Qrr_ratio_25": 0.462, "Qrr_IF": 3.0, "Qrr_didt": 10e6,
            "IS": 3e-06, "N": 4.04092, "RS": 0.068513, "CJO": 99.67e-12, "VJ": 0.3, "M": 0.4290, "TT": 87.799e-9,
            "basis": "ST STTH3R06 datasheet DS3697 Rev 4, October 2021 (sha256 4d96e1479e266342…)"}


def clamp_diode():
    """One STTH3R06U at 25 °C (the bench's temperature) by the fit above: its forward curve, its junction capacitance
    and its recovery (charge control, TT)."""
    s = STTH3R06
    return CD.Diode(CD.DiodeModel(IS=s["IS"], N=s["N"], RS=s["RS"], CJO=s["CJO"], VJ=s["VJ"], M=s["M"], FC=0.5,
                                  TT=s["TT"], BV=s["VRRM"], TNOM=298.15), 298.15)


# --- the output choke ----------------------------------------------------------------------------------------------
#: Magnetics C058930A2 «Typical DC Bias Performance»: (A·T, A_L nH/T²), digitised from the vector drawing (W45)
C058930A2_DC_BIAS = (
    (0.0, 157.1), (1.7, 157.1), (3.4, 157.1), (5.0, 157.1), (6.3, 157.1), (7.4, 157.1), (8.1, 157.1),
    (8.8, 157.0), (9.5, 157.0), (10.3, 157.0), (11.1, 157.0), (11.9, 157.0), (12.7, 157.0), (13.5, 157.0),
    (14.3, 156.9), (15.1, 156.9), (15.9, 156.9), (16.6, 156.9), (17.3, 156.9), (18.0, 156.9), (19.1, 156.8),
    (20.4, 156.8), (22.0, 156.7), (23.7, 156.7), (25.4, 156.6), (27.0, 156.6), (28.6, 156.5), (30.2, 156.4),
    (31.8, 156.3), (33.2, 156.3), (34.5, 156.2), (36.1, 156.1), (38.1, 156.0), (40.8, 155.8), (44.1, 155.6),
    (47.5, 155.4), (50.8, 155.2), (53.4, 154.9), (56.1, 154.8), (59.4, 154.5), (63.5, 154.1), (70.1, 153.4),
    (78.2, 152.5), (86.9, 151.5), (95.3, 150.5), (103.2, 149.4), (111.1, 148.3), (119.1, 147.1), (127.0, 145.9),
    (135.0, 144.6), (142.9, 143.2), (150.8, 141.8), (158.8, 140.3), (166.0, 139.0), (172.7, 137.7), (180.4, 136.2),
    (190.5, 134.1), (204.2, 131.2), (220.3, 127.6), (237.4, 123.9), (254.0, 120.1), (269.9, 116.5), (285.8, 112.7),
    (301.7, 109.0), (317.6, 105.2), (331.9, 101.8), (345.3, 98.5), (360.7, 94.9), (381.1, 90.3), (409.8, 84.1),
    (444.6, 76.7), (479.3, 69.5), (508.1, 63.6), (528.4, 59.8), (543.8, 57.1), (557.2, 55.0), (571.6, 52.7),
    (586.0, 50.4), (599.4, 48.3), (614.7, 46.2), (635.1, 43.7), (660.9, 41.2), (690.7, 38.7),)
CHOKE = {"turns": 6, "dcr": 1e-3, "Ae": 65.4e-6, "le": 63.5e-3, "AL0": 157e-9,
         "an_full_load": 2.05e-6, "an_no_load": 5.65e-6,
         "basis": "Magnetics C058930A2 data sheet (rev. 12/4/2014, sha256 e13b4214125d86fe…); AN201709 Fig. 22"}


@dataclasses.dataclass(frozen=True)
class CoreShape:
    """The choke core's effective area, as ``circuit_devices.Transformer`` reads ``core.shape.Ae`` (a module-level
    class: a world's checkpoint pickles it; a class made by ``type()`` inside ``__init__`` could not be; EX3 step I)."""
    Ae: float


class PowderCore:
    """The DC-bias curve as a core for ``circuit_devices.Transformer``: Φ(F) = ∫₀^F A_L(F') dF' (exact for A_L linear
    between the digitised points), F(Φ) by its inverse, odd in Φ; beyond 700 A·T the last A_L held (outside the bench's
    use: the bench's choke carries at most ~85 A, 510 A·T)."""

    def __init__(self, table=C058930A2_DC_BIAS):
        F = np.array([a for a, _ in table], float)
        AL = np.array([b for _, b in table], float) * 1e-9
        self.F, self.AL = F, AL
        self.Phi = np.concatenate([[0.0], np.cumsum(0.5 * (AL[1:] + AL[:-1]) * np.diff(F))])
        self.shape = CoreShape(CHOKE["Ae"])
        self.B_end = math.inf
        self.T_C = 25.0

    def _F(self, phi):
        a = abs(phi)
        if not math.isfinite(a):  # a diverged Newton iterate: NaN, as the engine's PiecewiseExpCapacitance (E5), not an IndexError
            return math.nan, math.nan
        if a >= self.Phi[-1]:
            return self.F[-1] + (a - self.Phi[-1]) / self.AL[-1], self.AL[-1]
        k = int(np.searchsorted(self.Phi, a, side="right") - 1)
        # within segment k: Φ = Φ_k + A_k s + ½ (ΔA/ΔF) s², s = F − F_k: solve for s
        A0, dA = self.AL[k], (self.AL[k + 1] - self.AL[k]) / (self.F[k + 1] - self.F[k])
        r = a - self.Phi[k]
        s = r / A0 if abs(dA) < 1e-30 else 2.0 * r / (A0 + math.sqrt(max(A0 * A0 + 2.0 * dA * r, 0.0)))
        return self.F[k] + s, A0 + dA * s

    def mmf(self, phi):
        F, al = self._F(float(phi))
        return math.copysign(F, phi), 1.0 / al

    def inductance(self, i: float, turns: int = CHOKE["turns"]) -> float:
        """The incremental inductance N²·A_L(N·|i|) (H)."""
        return turns ** 2 * float(np.interp(abs(i) * turns, self.F, self.AL))

    def flux_of_current(self, i: float, turns: int = CHOKE["turns"]) -> float:
        """The core's flux Φ (Wb) at the winding current i: Φ(F) of the same quadratic per segment that ``mmf``
        inverts (a linear interpolation of Φ was 0.05 % off at 67 A, a steady state's start 0.035 A off its current)."""
        F = abs(i) * turns
        if F >= self.F[-1]:
            return math.copysign(self.Phi[-1] + (F - self.F[-1]) * self.AL[-1], i)
        k = int(np.searchsorted(self.F, F, side="right") - 1)
        A0, dA = self.AL[k], (self.AL[k + 1] - self.AL[k]) / (self.F[k + 1] - self.F[k])
        s = F - self.F[k]
        return math.copysign(float(self.Phi[k] + A0 * s + 0.5 * dA * s * s), i)


def choke(name: str, a: str, b: str):
    """AN201709's output choke between a and b: a one-winding ``Transformer`` (6 turns, 1 mΩ) on ``PowderCore``."""
    tr = CD.Transformer((CHOKE["turns"],), (CHOKE["dcr"],), (0.0,), core=PowderCore(),
                        title=T("AN201709 output choke"))
    return CD.as_element(tr, name, a, b), tr


# --- waveforms ---------------------------------------------------------------------------------------------------------
class Levels(K.Waveform):
    """A periodic waveform of period ``T``: ``levels`` [(t_k, v_k), …] with 0 ≤ t_0 < t_1 < … < T: v_k from t_k to the
    next t (the last to t_0 + T); each t_k a jump (a breakpoint of the solver)."""

    def __init__(self, period: float, levels):
        self.T = float(period)
        self.ts = np.array([float(t) % self.T for t, _ in levels])
        self.vs = np.array([float(v) for _, v in levels])
        o = np.argsort(self.ts)
        self.ts, self.vs = self.ts[o], self.vs[o]

    def value(self, t, left=False):
        """The level just after t (``left``: just before); a jump within 10⁻⁹ of the period of t counts as at t (the
        times a solver lands on are sums of floating-point periods)."""
        tol = 1e-9 * self.T
        k = math.floor((t + tol) / self.T)
        u = t - k * self.T
        if left:
            i = int(np.searchsorted(self.ts, u - tol, side="left")) - 1
        else:
            i = int(np.searchsorted(self.ts, u + tol, side="right")) - 1
        return float(self.vs[i])          # i = −1: the last level (wrapping)

    def next_break(self, t):
        """The first jump strictly after t (a jump that rounds to t itself is skipped)."""
        k = math.floor(t / self.T) - 1
        tol = 1e-9 * self.T
        while True:
            for tk in self.ts:
                c = k * self.T + float(tk)
                if c > t + tol:
                    return c
            k += 1


#: Infineon 2EDN752x/2EDN852x data sheet Rev. 2.7 (sha256 7c5fb55e807593ec…): «Rise Time tRISE – 5.3 10 ns CLOAD= 1.8 nF,
#: VVDD= 12 V», «Fall Time tFAll – 4.5 10 ns» (10–90 %)
DRIVER = {"t_rise": 5.3e-9, "t_fall": 4.5e-9, "V": 12.0,
          "basis": "Infineon 2EDN752x/2EDN852x data sheet Rev. 2.7 (sha256 7c5fb55e807593ec…)"}


class Ramps(K.Waveform):
    """A periodic drive of period ``T``: ``levels`` [(t_k, v_k), …] reached by linear ramps starting at t_k, rising ones
    over ``t_rise``/0.8 and falling ones over ``t_fall``/0.8 (the driver's 10–90 % times as a linear ramp). It has no
    jumps, so it declares no breakpoints (a jump makes the solver re-initialise the state, which this bench's circuit
    does not always survive; an engine item for STATUS); ``corners(t0, t1)`` gives the ramps' corners, which the bench passes
    to the transient as times to land on, so that no step crosses a corner."""

    def __init__(self, period: float, levels, t_rise: float = DRIVER["t_rise"], t_fall: float = DRIVER["t_fall"]):
        self.T = float(period)
        lv = sorted(((float(t) % self.T, float(v)) for t, v in levels))
        self.ts = np.array([t for t, _ in lv])
        self.vs = np.array([v for _, v in lv])
        prev = np.roll(self.vs, 1)
        self.dur = np.where(self.vs >= prev, t_rise / 0.8, t_fall / 0.8)
        self.prev = prev

    def value(self, t, left=False):
        k = math.floor(t / self.T)
        u = t - k * self.T
        i = int(np.searchsorted(self.ts, u, side="right")) - 1
        t_start = self.ts[i] if i >= 0 else self.ts[-1] - self.T
        s = (u - t_start) / self.dur[i]
        if s >= 1.0:
            return float(self.vs[i])
        return float(self.prev[i] + (self.vs[i] - self.prev[i]) * max(s, 0.0))

    def corners(self, t0: float, t1: float):
        out = []
        k0, k1 = math.floor(t0 / self.T) - 1, math.floor(t1 / self.T) + 1
        for k in range(k0, k1 + 1):
            for t, d in zip(self.ts, self.dur):
                for c in (k * self.T + t, k * self.T + t + d):
                    if t0 < c < t1:
                        out.append(c)
        return out


class RampedChannel(K.Element):
    """A synchronous rectifier's channel: a conductance G_on·w(t) between d and s, w a ``Ramps`` waveform from 0 (off) to 1
    (on) changing over the driver's edge times (the channel changes as the driver's edge; its own gate charge is not
    modelled); no jump, so no re-initialisation of the solver."""

    linear = False

    def __init__(self, name, a, b, r_on: float, gate):
        super().__init__(name, a, b)
        self.G, self.w = 1.0 / float(r_on), gate

    def evaluate(self, x, t, ctx):
        g = self.G * self.w.value(t, ctx.left)
        i = g * float(x[0] - x[1])
        return (np.zeros(2), np.array([i, -i]), np.zeros((2, 2)), np.array([[g, -g], [-g, g]]))

    def dissipated(self, x, t, left=False):
        return self.G * self.w.value(t, left) * float(x[0] - x[1]) ** 2


# --- a MOSFET with a prescribed gate (the inverter's switch level) ----------------------------------------------------
class GateRC(K.Waveform):
    """A gate's voltage driven through a resistance into C_iss: from each edge (t, on) the gate charges towards V
    with τ_on or discharges towards 0 with τ_off (one RC each way; the Miller plateau, the gate held while the drain
    swings, is not modelled). ``edges``: [(t, on), …] in time order, the gate at 0 before the first. No jumps (the
    gate is continuous), so no breakpoints; ``corners`` gives the edges for the transient to land on."""

    def __init__(self, edges, V: float, tau_on: float, tau_off: float):
        self.t = np.array([float(t) for t, _ in edges])
        self.on = np.array([bool(o) for _, o in edges])
        self.V, self.ton, self.toff = float(V), float(tau_on), float(tau_off)
        v0 = np.zeros(self.t.size)
        v = 0.0
        for k in range(self.t.size):
            v0[k] = v
            if k + 1 < self.t.size:
                v = self._at(k, v, self.t[k + 1])
        self.v0 = v0

    def _at(self, k, v0, t):
        dt = t - self.t[k]
        if self.on[k]:
            return self.V - (self.V - v0) * math.exp(-dt / self.ton)
        return v0 * math.exp(-dt / self.toff)

    def value(self, t, left=False):
        k = int(np.searchsorted(self.t, t, side="left" if left else "right")) - 1
        if k < 0:
            return 0.0
        return self._at(k, self.v0[k], t)

    def corners(self, t0, t1):
        return [float(t) for t in self.t if t0 < t < t1]


class PrescribedChannel(K.Element):
    """A MOSFET's channel at a prescribed gate voltage v_GS(t): the engine's channel law
    (``circuit_devices.Mosfet.channel``: I_sat(v_GS) tanh(v_DS·G(v_GS)/I_sat) from the data sheet's curves)."""

    linear = False

    def __init__(self, name, d, s, mosfet, gate):
        super().__init__(name, d, s)
        self.m, self.w = mosfet, gate

    def evaluate(self, x, t, ctx):
        i, _gm, gds = self.m.channel(self.w.value(t, ctx.left), float(x[0] - x[1]))
        return (np.zeros(2), np.array([i, -i]), np.zeros((2, 2)), np.array([[gds, -gds], [-gds, gds]]))

    def dissipated(self, x, t, left=False):
        v = float(x[0] - x[1])
        return self.m.channel(self.w.value(t, left), v)[0] * v


def switch_level_mosfet(name, d, s, mosfet, gate):
    """A MOSFET at the switch level: its channel at a prescribed gate (``PrescribedChannel``), its body diode (the
    engine's fit to the sheet, with its recovery) and its C_oss (the engine's curve adjusted to the printed Co(tr) and
    E_oss) as a charge between drain and source."""
    # the body diode without its transit time: with it (a reverse-biased junction's diffusion charge beside C_oss) the
    # engine's transient fails at its first step (an engine item for STATUS); its reverse recovery
    # (Q_rr) is therefore not in the switch-level inverter (stated)
    body = CD.Diode(dataclasses.replace(mosfet.body.model, TT=0.0), mosfet.body.T_K)
    return [PrescribedChannel(f"{name}.ch", d, s, mosfet, gate),
            CD.as_element(body, f"{name}.bd", s, d),
            NonlinearCapacitor(f"{name}.oss", d, s, mosfet.coss)]


def merge_times(*lists, gap: float = 1e-12) -> list:
    """The times of several lists in order, a time within ``gap`` of the one before it dropped: a reported time a
    rounding away from a drive's corner is reached by a step of femtoseconds, whose q̇ = Δq/h is rounding (a per-sample
    Tellegen residual up to 2·10⁻³; the residual of 1 once put down to this was the engine's Newton [error in earlier],
    STATUS V61 (cl))."""
    out = []
    for t in sorted(float(x) for lst in lists for x in lst):
        if not out or t - out[-1] > gap:
            out.append(t)
    return out
