# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Real circuit parts from their manufacturers' data (EX3 electricity design §2.2, §2.7, §8 items 3 and 4).

**The element interface** (the design's charge–flux form, §2.1: d/dt q(x, t) + f(x, t) = 0). A device has terminals
(``terminals``, node names in its own order) and internal unknowns (``internal``: an internal node's voltage, a
filament's temperature, a winding's current, a core's flux). Its unknowns are ``x = [v_terminal..., internal...]``;
``evaluate(x, t)`` returns ``(f, q, df_dx, dq_dx)`` with one row per unknown:

* a terminal row is the current flowing *into the device* at that terminal, ``i = f + dq/dt`` (the solver adds it to the
  node's Kirchhoff current law: the sum of the currents leaving a node into its devices is 0);
* an internal row is an equation of the device's own, ``f + dq/dt = 0``.

Summed over all rows, f and q vanish for every device that conserves charge (each row's units: A for nodes and winding
currents' rows in V, W for a temperature: the internal rows are not summed). ``limit(x_new, x_old)`` limits a Newton
step (SPICE's ``pnjlim`` on a junction, at its internal node behind the series resistance or, without one, at the
anode's terminal; a filament's temperature step); ``event_values(x, t)`` gives functions whose zero crossing is an event
(``burnt``: a filament at tungsten's melting point; ``saturation``: a core's flux density leaving its measured curve),
``on_event`` applies it. ``terminal_currents(x, xdot)`` and ``power(x, xdot)`` (Σ v·i into the device: Tellegen's terms)
serve the solver's checks. The devices do not depend on the solver (``lfphys.theories.approx.circuits``); every model is
tested here on its own against its data sheet and closed forms (``lfphys/tests/test_circuit_devices.py``).

**The devices** (``DEVICES`` quotes every value with its source):

* ``Diode``: the Berkeley SPICE level-1 diode (Shockley's law with emission coefficient N and saturation current IS
  scaled with the temperature by EG and XTI, the series resistance RS on an internal node, the depletion charge with
  CJO, VJ, M and FC's linear continuation, the diffusion charge TT·I, the breakdown current IBV at −BV); the 1N4007 from
  Vishay's model file; the closed form of the static I(V) through RS by Lambert's W; the charge-control reverse
  recovery (Q_rr, t_rr, I_rrm at a given I_F and di/dt).
* ``Filament``: a straight tungsten filament in vacuum, R(T) = ρ(T)/(l/l₀)·4l₀/(πd₀²) (White and Minges, the
  resistivity corrected for expansion referred back to the room-temperature dimensions), m·c_p(T)·dT/dt =
  i²R − ε_h(T)σπd₀l₀(T⁴ − T_a⁴) (Cezairliyan and McClure's emittance, defined on the room-temperature area), its
  enthalpy as the state's charge; the geometry from a rating and an operating temperature (or a measured cold
  resistance); burn-out at 3695 K; the visible and luminous output from Planck's law, the 650 nm emittance (grey across
  the visible) and the CIE photopic V(λ); tungsten's free evaporation (Szwarc, Plante and Diamond's vapour pressure by
  Langmuir's relation) and from it an order-of-magnitude estimate of the filament's life (a stated fraction of its
  diameter lost at a held temperature).
* ``Mosfet``: a switch-level superjunction MOSFET from Infineon's data sheets: the channel I = I_sat tanh(v_DS·G/I_sat)
  with I_sat(v_GS) from the transfer characteristic at V_DS = 20 V and the on-conductance G(v_GS) fitted to the
  output characteristics up to 6 V and 1/R_DS(on) from 10 V, scaled with R_DS(on)(T_j); the capacitances as charges from the sheet's own C_oss, C_rss and C_iss curves (digitised from its
  vector diagrams), C_oss below and above its knee scaled by two factors so that the printed Co(tr) and E_oss at 400 V
  hold exactly; the gate resistance R_G; the body diode as a SPICE diode fitted to the sheet's forward curve, its
  transit time from the printed Q_rr.
* ``Transformer``: windings (turns, resistance, leakage inductance) on one core, the core either linear (a measured
  magnetising inductance) or a ferrite core shape with its material's measured magnetisation curve (the SIFERRIT N87
  mean curve at 25–100 °C) and air gap; the core loss by the improved generalised Steinmetz equation (iGSE) from the
  flux waveform (``igse_loss_density``) with the material's local Steinmetz parameters read from its loss curves
  (``n87_steinmetz_local``; a single law through the four printed points misses the curves by up to a factor 3.7).
* Passive parts' data (``DEVICES``): Nichicon UPW aluminium electrolytic capacitors (C, tan δ, impedance, leakage),
  WIMA MKS 2 film capacitors (C, tan δ, insulation resistance), AN201709's resonant inductor and output choke; the
  school benches' parts of ``theories.models.circuit_parts`` (Vishay PR02 resistors, WIMA MKS 4 capacitors, slide
  rheostats; EX4).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from scipy import constants as sc

from lfphys.codes import coded
from lfphys.core import data as D
from lfphys.i18n import T
from lfphys.theories.approx.circuits_elements import Element

ABOUT = {
    "layer": "theories", "kind": "model",
    "title": T("Real circuit parts: a diode, a filament lamp, power MOSFETs, transformers"),
    "statement": T("Device models with their manufacturers' parameters and measured material data: the SPICE diode "
                   "(1N4007, Vishay's model file), a tungsten filament from measured resistivity, heat capacity, "
                   "expansion and emittance (it heats, radiates, glows and burns out), superjunction MOSFETs "
                   "(IPP60R180P7, IPA60R280CFD7) with the capacitances, transfer characteristic and body diode of "
                   "their data sheets, transformers with a measured module or a ferrite core (ETD 39 in N87) whose "
                   "magnetisation curve saturates and whose loss follows the iGSE; each in the charge–flux form of "
                   "the circuit solver."),
    "validity": T("the diode: SPICE level 1 with the vendor's fitted parameters (no high-injection knee beyond RS, a "
                  "single-time-constant recovery; the data sheet's maxima are limits, not typical values); the "
                  "filament: straight, uncoiled, in vacuum, no heat to the leads, the total emittance extrapolated "
                  "below 2300 K and the visible emittance grey at its 650 nm value, the school lamp's operating "
                  "temperature an assumption (2500 K) because no published filament data of a miniature lamp were "
                  "found; the MOSFET: switch level, junction temperature a parameter (no self-heating), the channel's "
                  "knee a tanh law with its conductance fitted to the 25 °C output characteristics (scaled with "
                  "R_DS(on) at other temperatures), no package or board inductance; the transformer: a single-valued magnetisation curve (the mean of the "
                  "measured loop), the loss computed from the flux waveform (iGSE over one period, the major loop) "
                  "and not fed back into the circuit"),
    "basis": [T("Vishay: 1N4007 SPICE model (Thomatronik) and the 1N4001–1N4007 data sheet (rev. 29-Apr-2020)"),
              "Nagel, SPICE2 (ERL-M520, Berkeley 1975): junction limiting",
              T("Infineon: IPP60R180P7 (rev. 2.1, 2017-02-17) and IPA60R280CFD7 (rev. 2.2, 2020-01-30) data sheets; "
                "the curves digitised from their vector diagrams"),
              T("Infineon AN201709, 800 W ZVS phase shift full bridge evaluation board (rev. 1.1, 2025-11-28): the "
                "transformer module, the resonant inductor and the output choke"),
              T("TDK: SIFERRIT N87 (June 2025) and ETD 39/20/13 (October 2022) data sheets"),
              "Venkatachalam, Sullivan, Abdallah, Tacca, IEEE COMPEL 2002 (iGSE); Mühlethaler et al., IEEE TPEL 27, "
              "964 (2012), eqs. (1)–(3)",
              T("tungsten: White and Minges (1997) through Tolias (2017), Cezairliyan and McClure (1971) "
                "(lfphys.core.data)"),
              "Nimeroff, Colorimetry, NBS Monograph 104 (1968), Table 1(a): the 1931 CIE standard observer's ȳ(λ) = V(λ)",
              T("Nichicon UPW series aluminium electrolytic capacitors (CAT.8100N)"),
              "WIMA MKS 2 data sheet (metallised polyester capacitors)"],
    "conflicts": [T("Kirchhoff's lumped description underneath every model (lfphys.theories.approx.circuits): no "
                    "propagation inside a part; the filament's light is grey-body radiation (the true spectral "
                    "emittance of tungsten falls towards the red: the visible share is underestimated by a few per "
                    "cent); a real filament is coiled (it shades itself and radiates from a smaller effective area) "
                    "and fails at a hot spot before the whole wire reaches the melting point; below 2300 K the total "
                    "emittance is Cezairliyan and McClure's law extrapolated, about three times electropolished "
                    "tungsten's measured value at 1000 K (0.290 against 0.0992, Verret and Ramanathan 1978), and with "
                    "no heat to the leads radiation is the only loss in a steady state: the steady temperature and "
                    "resistance at low voltage follow from it (the school lamp at 0.25 V: 935 K and 4.07 Ω; with the "
                    "emittance halved or quartered below 2300 K 4.77 or 5.59 Ω; at 1 V 7.67 Ω against 8.98 or 10.49 "
                    "Ω), and radiation is 22 % of the input power 20 ms into a warm-up at 3.5 V"),
                  T("the MOSFET's capacitances are the data sheet's small-signal curves (250 kHz) adjusted to the "
                    "large-signal Co(tr) and E_oss: the curve's own integral differs from the printed values by "
                    "3–6 %; the channel in reverse conduction is the forward law mirrored; the Miller charge "
                    "Q_gd comes out within 10 % of the printed value but 21–27 % below the sheet's own gate-charge "
                    "curve; the body diode's "
                    "temperature law is SPICE's default (EG 1.11 eV, XTI 3) with RS's linear coefficient fitted to "
                    "the 125 °C curve"),
                  T("the transformer module's leakage is put on its primary and its core's material and size are "
                    "not published (no saturation for it); the ferrite's loop is replaced by its mean curve, so "
                    "hysteresis appears only as the iGSE loss, and minor loops are not separated")],
}

KB_Q = sc.k / sc.e                       # V/K
SIGMA_SB = sc.Stefan_Boltzmann
MU0 = sc.mu_0


# ------------------------------------------------------------------------------------------------------------------
# helpers

def _bad(msg, **kw):
    return coded(ValueError(msg), "device.bad_parameter", **kw)


def lambert_w0(x: float) -> float:
    """The principal branch W₀(x) for x ≥ 0 (Halley's iteration, relative accuracy ~1e-15); for x > 1e300 from
    the asymptotic start. The engine's own Lambert W (tests compare with scipy.special.lambertw)."""
    if not (x >= 0.0) or math.isnan(x):
        raise _bad(T("Lambert W: x must be ≥ 0 and finite, got {x:.4g}", x=float(x)))
    if x == 0.0:
        return 0.0
    w = math.log1p(x) if x < 3.0 else math.log(x) - math.log(math.log(x))
    for _ in range(60):
        ew = math.exp(w)
        f = w * ew - x
        wp1 = w + 1.0
        dw = f / (ew * wp1 - (w + 2.0) * f / (2.0 * wp1))
        w -= dw
        if abs(dw) <= 1e-16 * max(1.0, abs(w)):
            break
    return w


def lambert_w0_exp(y: float) -> float:
    """W₀(e^y) for any real y, without forming e^y (it overflows for a diode at a high current)."""
    if y < 700.0:
        return lambert_w0(math.exp(y))
    w = y - math.log(y)
    for _ in range(60):                  # solve w + ln w = y (Newton)
        dw = (w + math.log(w) - y) / (1.0 + 1.0 / w)
        w -= dw
        if abs(dw) <= 1e-16 * w:
            break
    return w


class Pchip:
    """A monotone piecewise cubic Hermite interpolant (Fritsch and Carlson's slopes, Fritsch and Butland's harmonic
    mean): value and derivative, evaluated with numpy. Beyond the ends: the end value continued linearly with the end
    slope (``extrapolate='linear'``) or held (``'hold'``)."""

    def __init__(self, x, y, extrapolate: str = "linear"):
        x = np.asarray(x, float)
        y = np.asarray(y, float)
        if x.ndim != 1 or x.size < 2 or np.any(np.diff(x) <= 0):
            raise _bad(T("an interpolation table needs at least two strictly increasing abscissae"))
        h = np.diff(x)
        delta = np.diff(y) / h
        d = np.zeros_like(y)
        if x.size == 2:
            d[:] = delta[0]
        else:
            for k in range(1, x.size - 1):
                if delta[k - 1] * delta[k] > 0:
                    w1 = 2 * h[k] + h[k - 1]
                    w2 = h[k] + 2 * h[k - 1]
                    d[k] = (w1 + w2) / (w1 / delta[k - 1] + w2 / delta[k])
            for k0, k1, hh0, hh1 in ((0, 1, h[0], h[1]), (-1, -2, h[-1], h[-2])):
                dd = ((2 * hh0 + hh1) * delta[k0] - hh0 * delta[k1]) / (hh0 + hh1)
                if np.sign(dd) != np.sign(delta[k0]):
                    dd = 0.0
                elif np.sign(delta[k0]) != np.sign(delta[k1]) and abs(dd) > abs(3 * delta[k0]):
                    dd = 3 * delta[k0]
                d[0 if k0 == 0 else -1] = dd
        self.x, self.y, self.d, self.extrapolate = x, y, d, extrapolate

    def __call__(self, xq, nu: int = 0):
        xq = np.asarray(xq, float)
        x, y, d = self.x, self.y, self.d
        i = np.clip(np.searchsorted(x, xq, side="right") - 1, 0, x.size - 2)
        h = x[i + 1] - x[i]
        t = (xq - x[i]) / h
        y0, y1, d0, d1 = y[i], y[i + 1], d[i], d[i + 1]
        if nu == 0:
            h00 = (1 + 2 * t) * (1 - t) ** 2
            h10 = t * (1 - t) ** 2
            h01 = t * t * (3 - 2 * t)
            h11 = t * t * (t - 1)
            v = h00 * y0 + h10 * h * d0 + h01 * y1 + h11 * h * d1
        else:
            dh00 = 6 * t * t - 6 * t
            dh10 = 3 * t * t - 4 * t + 1
            dh01 = -6 * t * t + 6 * t
            dh11 = 3 * t * t - 2 * t
            v = (dh00 * y0 + dh01 * y1) / h + dh10 * d0 + dh11 * d1
        lo, hi = xq < x[0], xq > x[-1]
        if np.any(lo) or np.any(hi):
            hold = self.extrapolate == "hold"
            if nu == 0:
                v = np.where(lo, y[0] + (0.0 if hold else d[0]) * (xq - x[0]), v)
                v = np.where(hi, y[-1] + (0.0 if hold else d[-1]) * (xq - x[-1]), v)
            else:
                v = np.where(lo, 0.0 if hold else d[0], v)
                v = np.where(hi, 0.0 if hold else d[-1], v)
        return float(v) if np.ndim(v) == 0 else v

    def integral(self, xq: float) -> float:
        """∫ from x[0] to xq of the interpolant (exact: the cubic Hermite pieces integrated in closed form; beyond the
        ends the continuation of ``extrapolate``)."""
        x, y, d = self.x, self.y, self.d
        xq = float(xq)
        hold = self.extrapolate == "hold"
        if xq <= x[0]:
            s = xq - x[0]
            return y[0] * s + (0.0 if hold else d[0] * s * s / 2.0)
        h = np.diff(x)
        full = h * ((y[:-1] + y[1:]) / 2.0 + h * (d[:-1] - d[1:]) / 12.0)
        if xq >= x[-1]:
            s = xq - x[-1]
            return float(np.sum(full)) + y[-1] * s + (0.0 if hold else d[-1] * s * s / 2.0)
        i = int(np.searchsorted(x, xq, side="right") - 1)
        hh = h[i]
        t = (xq - x[i]) / hh
        t2, t3, t4 = t * t, t ** 3, t ** 4
        part = hh * (y[i] * (t - t3 + t4 / 2.0) + hh * d[i] * (t2 / 2.0 - 2.0 * t3 / 3.0 + t4 / 4.0)
                     + y[i + 1] * (t3 - t4 / 2.0) + hh * d[i + 1] * (t4 / 4.0 - t3 / 3.0))
        return float(np.sum(full[:i])) + part


class Device:
    """The element interface (module docstring): terminals, internal unknowns, ``evaluate``."""
    terminals: tuple = ()
    internal: tuple = ()

    @property
    def size(self) -> int:
        return len(self.terminals) + len(self.internal)

    def initial_internal(self) -> np.ndarray:
        return np.zeros(len(self.internal))

    def evaluate(self, x, t: float = 0.0):
        raise NotImplementedError

    def limit(self, x_new, x_old):
        return np.asarray(x_new, float)

    def event_values(self, x, t: float = 0.0) -> dict:
        return {}

    def event_names(self) -> tuple:
        """The names of ``event_values``'s entries in their order (without evaluating them)."""
        return ()

    def on_event(self, name: str, x=None, t: float = 0.0) -> None:
        return None

    def terminal_currents(self, x, xdot) -> np.ndarray:
        f, q, jf, jq = self.evaluate(x)
        n = len(self.terminals)
        return f[:n] + jq[:n] @ np.asarray(xdot, float)

    def power(self, x, xdot) -> float:
        """Σ v·i over the terminals: the power the device takes from the circuit (W)."""
        n = len(self.terminals)
        return float(np.dot(np.asarray(x, float)[:n], self.terminal_currents(x, xdot)))

    # energy (the circuit's ledger): a device that describes its energy returns the energy of its charges and fluxes
    # E(x) = ∫ Σ_rows v dq (a state function: every charge and flux here is a function of x) and the power its
    # conductive laws dissipate, Σ_rows v·f; with them Σ v·(f + q̇) = dissipated + dE/dt holds exactly
    def describes_energy(self) -> bool:
        return False

    def links(self) -> dict | None:
        """The terminal pairs for the solver's topology refusals (``circuits_elements.Element.links``: "dc", "short",
        "vsrc", "cap", "any"; local terminal indices); None: every terminal DC-connected to the first (the element's
        default)."""
        return None

    def stored_energy(self, x) -> float:
        return 0.0

    def dissipated_power(self, x, t: float = 0.0) -> float:
        return 0.0


# ------------------------------------------------------------------------------------------------------------------
# the SPICE level-1 diode

@dataclass(frozen=True)
class DiodeModel:
    """SPICE diode parameters (SI units; TNOM in K)."""
    IS: float
    N: float = 1.0
    RS: float = 0.0
    CJO: float = 0.0
    VJ: float = 1.0
    M: float = 0.5
    FC: float = 0.5
    TT: float = 0.0
    BV: float = math.inf
    IBV: float = 1e-3
    EG: float = 1.11
    XTI: float = 3.0
    TNOM: float = 300.15
    TRS1: float = 0.0       # 1/K: RS(T) = RS (1 + TRS1 (T − TNOM)) (PSpice's linear coefficient; 0 in SPICE level 1)

    def __post_init__(self):
        ok = (self.IS > 0 and self.N > 0 and self.RS >= 0 and self.CJO >= 0 and self.VJ > 0 and 0 < self.M < 1
              and 0 <= self.FC < 1 and self.TT >= 0 and self.BV > 0 and self.IBV > 0 and self.TNOM > 0)
        if not ok:
            raise _bad(T("a diode's SPICE parameters are out of range (IS, N, VJ, BV, IBV > 0; RS, CJO, TT ≥ 0; "
                         "0 < M < 1; 0 ≤ FC < 1)"))


#: Vishay's 1N4007 model file (© Thomatronik GmbH; https://www.vishay.com/docs/89789/1n4007.txt, sha256
#: 00aa704a24609b18…): «.model d1n4007 d is = 1.43733E-008 n = 1.80829 rs = 0.0414712 + eg = 1.11 xti = 3 tnom = 27
#: + cjo = 2.8119E-011 vj = 0.700053 m = 0.346714 fc = 0.5 + tt = 4.10886E-006 bv = 1100 ibv = 10 af = 1 kf = 0»
D1N4007 = DiodeModel(IS=1.43733e-8, N=1.80829, RS=0.0414712, EG=1.11, XTI=3.0, TNOM=27.0 + 273.15,
                     CJO=2.8119e-11, VJ=0.700053, M=0.346714, FC=0.5, TT=4.10886e-6, BV=1100.0, IBV=10.0)

_EXP_CAP = 80.0     # exp(x) continued linearly above x = 80 (a C¹ guard against overflow inside Newton iterations)


def _exp_lin(x):
    x = np.asarray(x, float)
    e = np.exp(np.minimum(x, _EXP_CAP))
    return np.where(x > _EXP_CAP, e * (1.0 + x - _EXP_CAP), e), e


class Diode(Device):
    """The SPICE level-1 diode between ``anode`` and ``cathode`` at junction temperature ``T_K`` (K). With RS > 0 the
    junction sits behind an internal node ``j`` (anode –RS– j –junction– cathode)."""

    def __init__(self, model: DiodeModel = D1N4007, T_K: float = 300.15):
        if not (150.0 <= T_K <= 500.0):
            raise _bad(T("a diode's temperature must lie in 150–500 K, got {x:.6g} K", x=float(T_K)))
        self.model, self.T_K = model, float(T_K)
        self.vt = KB_Q * self.T_K
        self.nvt = model.N * self.vt
        r = self.T_K / model.TNOM
        self.IS = model.IS * r ** (model.XTI / model.N) * math.exp((r - 1.0) * model.EG / self.nvt)
        self.rs = model.RS * (1.0 + model.TRS1 * (self.T_K - model.TNOM))
        self.terminals = ("anode", "cathode")
        self.internal = ("j",) if model.RS > 0 else ()
        self.internal_kinds = (("j", "v", None),) if model.RS > 0 else ()
        self.vcrit = self.nvt * math.log(self.nvt / (math.sqrt(2.0) * self.IS))
        m = model
        self._f1 = m.VJ / (1 - m.M) * (1 - (1 - m.FC) ** (1 - m.M))
        self._f2 = (1 - m.FC) ** (1 + m.M)
        self._f3 = 1 - m.FC * (1 + m.M)

    # junction laws ------------------------------------------------------------------------------------------------
    def junction_current(self, v):
        """I(v) and dI/dv of the junction (A): IS(e^{v/NVt} − 1) − IBV e^{−(BV + v)/NVt} (the breakdown term)."""
        m = self.model
        ef, ef_d = _exp_lin(np.asarray(v, float) / self.nvt)
        i = self.IS * (ef - 1.0)
        g = self.IS * np.where(np.asarray(v) / self.nvt > _EXP_CAP, ef_d, ef) / self.nvt
        if math.isfinite(m.BV):
            eb, eb_d = _exp_lin(-(m.BV + np.asarray(v, float)) / self.nvt)
            i = i - m.IBV * eb
            g = g + m.IBV * np.where(-(m.BV + np.asarray(v)) / self.nvt > _EXP_CAP, eb_d, eb) / self.nvt
        return i, g

    def depletion_charge(self, v):
        """Q_j(v) and C_j(v) = dQ/dv (SPICE: CJO·VJ/(1 − M)·(1 − (1 − v/VJ)^{1−M}) below FC·VJ, its linear-capacitance
        continuation above)."""
        m = self.model
        v = np.asarray(v, float)
        if m.CJO == 0.0:
            return np.zeros_like(v), np.zeros_like(v)
        vfc = m.FC * m.VJ
        vl = np.minimum(v, vfc)
        arg = 1.0 - vl / m.VJ
        q_lo = m.CJO * m.VJ / (1 - m.M) * (1 - arg ** (1 - m.M))
        c_lo = m.CJO * arg ** (-m.M)
        q_hi = m.CJO * (self._f1 + (self._f3 * (v - vfc) + m.M / (2 * m.VJ) * (v * v - vfc * vfc)) / self._f2)
        c_hi = m.CJO * (self._f3 + m.M * v / m.VJ) / self._f2
        lo = v < vfc
        return np.where(lo, q_lo, q_hi), np.where(lo, c_lo, c_hi)

    def junction_capacitance(self, v):
        """The small-signal capacitance at a reverse or small forward bias: depletion + TT·dI/dv (F)."""
        _, cj = self.depletion_charge(v)
        _, g = self.junction_current(v)
        r = cj + self.model.TT * g
        return float(r) if np.ndim(r) == 0 else r

    def _charge(self, vd):
        qj, cj = self.depletion_charge(vd)
        i, g = self.junction_current(vd)
        return qj + self.model.TT * i, cj + self.model.TT * g

    def _scalar(self, vd: float):
        """(I, dI/dv, Q, dQ/dv) of the junction at one voltage: ``junction_current`` and ``_charge`` in scalar
        arithmetic, the same operations in the same order (math's exp and pow in place of numpy's: equal to within a
        few units in the last place of each term; numpy's SIMD kernels need not round as libm does, so the equality
        is not bit-for-bit on every host: ``tests/test_circuit_devices.py`` bounds it). [EX3 s32] the arrays'
        overhead made a 1N4007's evaluation ~90 µs, most of a rectifier's run."""
        m, nvt = self.model, self.nvt
        x = vd / nvt
        e = math.exp(min(x, _EXP_CAP))
        ef = e * (1.0 + x - _EXP_CAP) if x > _EXP_CAP else e
        i = self.IS * (ef - 1.0)
        g = self.IS * e / nvt
        if math.isfinite(m.BV):
            xb = -(m.BV + vd) / nvt
            eb = math.exp(min(xb, _EXP_CAP))
            i = i - m.IBV * (eb * (1.0 + xb - _EXP_CAP) if xb > _EXP_CAP else eb)
            g = g + m.IBV * eb / nvt
        if m.CJO == 0.0:
            qj = cj = 0.0
        else:
            vfc = m.FC * m.VJ
            if vd < vfc:
                arg = 1.0 - vd / m.VJ
                qj = m.CJO * m.VJ / (1 - m.M) * (1 - arg ** (1 - m.M))
                cj = m.CJO * arg ** (-m.M)
            else:
                qj = m.CJO * (self._f1 + (self._f3 * (vd - vfc) + m.M / (2 * m.VJ) * (vd * vd - vfc * vfc)) / self._f2)
                cj = m.CJO * (self._f3 + m.M * vd / m.VJ) / self._f2
        return i, g, qj + m.TT * i, cj + m.TT * g

    # the element interface ------------------------------------------------------------------------------------------
    def evaluate(self, x, t: float = 0.0):
        x = np.asarray(x, float)
        rs = self.rs
        if rs > 0:
            va, vk, vj = (float(v) for v in x)
            vd = vj - vk
            i, g, q, c = self._scalar(vd)
            f = np.array([(va - vj) / rs, -i, i - (va - vj) / rs])
            qv = np.array([0.0, -q, q])
            jf = np.array([[1 / rs, 0.0, -1 / rs], [0.0, g, -g], [-1 / rs, -g, g + 1 / rs]])
            jq = np.array([[0.0, 0.0, 0.0], [0.0, c, -c], [0.0, -c, c]])
        else:
            va, vk = (float(v) for v in x)
            vd = va - vk
            i, g, q, c = self._scalar(vd)
            f = np.array([i, -i])
            qv = np.array([q, -q])
            jf = np.array([[g, -g], [-g, g]])
            jq = np.array([[c, -c], [-c, c]])
        return f, qv, jf, jq

    def pnjlim(self, vnew: float, vold: float) -> float:
        """SPICE's junction limiting (Nagel 1975): a step above V_crit = NVt ln(NVt/(√2 IS)) larger than 2NVt is
        replaced by the step of the logarithm."""
        nvt = self.nvt
        if vnew > self.vcrit and abs(vnew - vold) > 2 * nvt:
            if vold > 0:
                arg = 1 + (vnew - vold) / nvt
                vnew = vold + nvt * math.log(arg) if arg > 0 else self.vcrit
            else:
                vnew = nvt * math.log(vnew / nvt)
        return vnew

    def limit(self, x_new, x_old):
        """pnjlim on the junction: its anode (the internal node behind RS, the terminal without one) moved only when the
        junction voltage was limited (an iterate left alone is returned exactly: rebuilding it as v_k + (v_j − v_k)
        would differ by rounding and flag every iteration as limited). [error in earlier] (found processing the seventh
        round of review circuit-newton) A junction without RS was not limited: a step thrown to +3.6 V came down the
        exponential by N·V_t an iteration, and no step of a circuit that turned it on converged."""
        x_new = np.array(x_new, float)
        j = 2 if self.model.RS > 0 else 0
        vk = x_new[1]
        vd = x_new[j] - vk
        vl = self.pnjlim(vd, x_old[j] - x_old[1])
        if vl != vd:
            x_new[j] = vk + vl
        return x_new

    # energy -----------------------------------------------------------------------------------------------------------
    def _f_exp_lin(self, x: float) -> float:
        """∫ e_lin from 0 to x (e_lin the exponential continued linearly above ``_EXP_CAP``, as ``_scalar`` uses it)."""
        if x <= _EXP_CAP:
            return math.expm1(x)
        u = x - _EXP_CAP
        e = math.exp(_EXP_CAP)
        return e - 1.0 + e * (u + u * u / 2.0)

    def charge_energy(self, vd: float) -> float:
        """E(v) = ∫₀^v u dq(u) of the junction's charge q = Q_j(v) + TT·I(v) (J): the depletion part in closed form below
        FC·VJ and on its linear-capacitance continuation above, the diffusion part TT·(v·I(v) − ∫₀^v I), I with its
        breakdown term (so dE/dv = v·dq/dv exactly)."""
        m, nvt = self.model, self.nvt
        vd = float(vd)
        e = 0.0
        if m.CJO > 0.0:
            K = m.CJO * m.VJ / (1 - m.M)
            vfc = m.FC * m.VJ

            def low(v):
                a = 1.0 - v / m.VJ
                q = K * (1.0 - a ** (1 - m.M))
                iq = K * (v + m.VJ / (2 - m.M) * (a ** (2 - m.M) - 1.0))
                return v * q - iq
            if vd < vfc:
                e += low(vd)
            else:
                e += low(vfc) + m.CJO / self._f2 * (self._f3 * (vd * vd - vfc * vfc) / 2.0
                                                    + m.M / (3.0 * m.VJ) * (vd ** 3 - vfc ** 3))
        if m.TT > 0.0:
            i = self._scalar(vd)[0]
            integral = self.IS * (nvt * self._f_exp_lin(vd / nvt) - vd)
            if math.isfinite(m.BV):
                y, y0 = -(m.BV + vd) / nvt, -m.BV / nvt
                integral += m.IBV * nvt * (self._f_exp_lin(y) - self._f_exp_lin(y0))
            e += m.TT * (vd * i - integral)
        return e

    def describes_energy(self) -> bool:
        return True

    def stored_energy(self, x) -> float:
        x = np.asarray(x, float)
        return self.charge_energy(float(x[2] - x[1]) if self.rs > 0 else float(x[0] - x[1]))

    def dissipated_power(self, x, t: float = 0.0) -> float:
        """i²·RS + i_j·v_j: the series resistance and the junction's static current (≥ 0: Shockley's law and the
        breakdown term have the sign of v)."""
        x = np.asarray(x, float)
        if self.rs > 0:
            va, vk, vj = (float(v) for v in x)
            vd = vj - vk
            return (va - vj) ** 2 / self.rs + self._scalar(vd)[0] * vd
        vd = float(x[0] - x[1])
        return self._scalar(vd)[0] * vd

    # closed forms ------------------------------------------------------------------------------------------------
    def current(self, v: float) -> float:
        """The static current at a total voltage v across the diode with its RS, without breakdown: the exact solution
        of I = IS(e^{(v − I RS)/NVt} − 1) by Lambert's W: I = (NVt/RS)·W((IS RS/NVt) e^{(v + IS RS)/NVt}) − IS."""
        rs, nvt, isat = self.rs, self.nvt, self.IS
        if rs == 0:
            return isat * math.expm1(v / nvt)
        y = math.log(isat * rs / nvt) + (v + isat * rs) / nvt
        return nvt / rs * lambert_w0_exp(y) - isat

    def forward_voltage(self, i: float) -> float:
        """V at a forward current i > −IS (no breakdown): NVt ln(1 + i/IS) + i RS."""
        if not i > -self.IS:
            raise _bad(T("a diode's current must exceed −IS, got {x:.4g} A", x=float(i)))
        return self.nvt * math.log1p(i / self.IS) + i * self.rs

    def recovery(self, i_f: float, didt: float) -> dict:
        """Reverse recovery in the charge-control model of the diffusion charge (q = TT·I in the steady state,
        dq/dt = i − q/TT): the current forced down from I_F at the rate di/dt (A/s) through zero until the stored charge
        is gone (then the junction blocks at once: the model's recovery is abrupt). Returns the time of the zero
        crossing t0, the end t1, Q_rr = (di/dt)(t1 − t0)²/2, I_rrm = (di/dt)(t1 − t0), t_rr = t1 − t0 (no soft tail)."""
        tt = self.model.TT
        if not (i_f > 0 and didt > 0 and tt > 0):
            raise _bad(T("a recovery needs I_F > 0, di/dt > 0 and TT > 0"))
        t0 = i_f / didt

        def q(t):
            return tt * (i_f - didt * t) + didt * tt * tt * (1.0 - math.exp(-t / tt))
        lo, hi = t0, t0 + 1.0
        while q(hi) > 0:
            hi = t0 + 2 * (hi - t0)
        for _ in range(200):
            mid = 0.5 * (lo + hi)
            lo, hi = (mid, hi) if q(mid) > 0 else (lo, mid)
        t1 = 0.5 * (lo + hi)
        return {"t0": t0, "t1": t1, "Qrr": didt * (t1 - t0) ** 2 / 2, "Irrm": didt * (t1 - t0), "trr": t1 - t0}


def tt_from_qrr(model: DiodeModel, qrr: float, i_f: float, didt: float, T_K: float = 298.15) -> float:
    """The transit time TT for which the charge-control recovery gives the measured Q_rr at (I_F, di/dt)."""
    lo, hi = 1e-12, 1e-3
    for _ in range(200):
        mid = math.sqrt(lo * hi)
        d = Diode(DiodeModel(**{**model.__dict__, "TT": mid}), T_K)
        if d.recovery(i_f, didt)["Qrr"] < qrr:
            lo = mid
        else:
            hi = mid
    return math.sqrt(lo * hi)


# ------------------------------------------------------------------------------------------------------------------
# the tungsten filament

#: The spectral luminous efficiency for photopic vision V(λ) at 380, 385, …, 780 nm: the 1931 CIE standard observer's
#: ȳ(λ) (which is V(λ), CIE 1924) as printed to four decimals in «Table 1(a). The 1931 CIE standard observer (2°)» of
#: I. Nimeroff, Colorimetry, NBS Monograph 104 (National Bureau of Standards, 1968; a US-government publication,
#: nvlpubs.nist.gov/nistpubs/Legacy/MONO/nbsmonograph104.pdf, sha256 1370407f359d7572…, read from the page image), its
#: column total «21.3714» reproduced by the 81 values. The table's rounding differs from the CIE's six-digit values by
#: at most 2·10⁻⁴ (ȳ(555 nm) printed 1.0002, ȳ(740 nm) 0.0003). K_m = 683 lm/W.
V_LAMBDA_380_780_5NM = (
    0.0, 0.0001, 0.0001, 0.0002, 0.0004, 0.0006, 0.0012, 0.0022, 0.004, 0.0073, 0.0116, 0.0168, 0.023, 0.0298,
    0.038, 0.048, 0.06, 0.0739, 0.091, 0.1126, 0.139, 0.1693, 0.208, 0.2586, 0.323, 0.4073, 0.503, 0.6082, 0.71,
    0.7932, 0.862, 0.9149, 0.954, 0.9803, 0.995, 1.0002, 0.995, 0.9786, 0.952, 0.9154, 0.87, 0.8163, 0.757, 0.6949,
    0.631, 0.5668, 0.503, 0.4412, 0.381, 0.321, 0.265, 0.217, 0.175, 0.1382, 0.107, 0.0816, 0.061, 0.0446, 0.032,
    0.0232, 0.017, 0.0119, 0.0082, 0.0057, 0.0041, 0.0029, 0.0021, 0.0015, 0.001, 0.0007, 0.0005, 0.0004, 0.0003,
    0.0002, 0.0001, 0.0001, 0.0001, 0.0, 0.0, 0.0, 0.0)
K_M = 683.0


def planck_exitance_band(T_K: float, lam_lo: float, lam_hi: float, n: int = 801) -> float:
    """∫ π B_λ(T) dλ over [λ_lo, λ_hi] (m): a black body's spectral exitance integrated (W/m²), Simpson's rule."""
    lam = np.linspace(lam_lo, lam_hi, n if n % 2 else n + 1)
    c1, c2 = 2 * math.pi * sc.h * sc.c ** 2, sc.h * sc.c / sc.k
    m = c1 / lam ** 5 / np.expm1(c2 / (lam * T_K))
    h = lam[1] - lam[0]
    return float(h / 3 * (m[0] + m[-1] + 4 * m[1:-1:2].sum() + 2 * m[2:-1:2].sum()))


class Filament(Device):
    """A straight tungsten filament of room-temperature diameter ``d`` and length ``l`` (m) between ``a`` and ``b``,
    its temperature ``T`` (K) the internal unknown, in vacuum at ambient ``T_ambient`` (K, ≥ 293.15)."""

    T_MELT = D.TUNGSTEN["T_melt"]
    G_OPEN = 1e-12      # S: a burnt filament is an open circuit (this conductance keeps the node defined)

    def __init__(self, d: float, l: float, T_ambient: float = 293.15, name: str = "", basis=None):
        if not (d > 0 and l > 0 and 293.15 <= T_ambient <= 400.0):
            raise _bad(T("a filament needs d > 0, l > 0 and an ambient temperature of 293.15–400 K"))
        self.d, self.l, self.Ta = float(d), float(l), float(T_ambient)
        self.k_geo = 4.0 * self.l / (math.pi * self.d ** 2)       # R = ρ_room(T) · k_geo
        self.area = math.pi * self.d * self.l                      # room-temperature surface (Cezairliyan's)
        self.mass = D.TUNGSTEN["density"] * math.pi * self.d ** 2 / 4 * self.l
        self.name, self.basis = name, basis
        self.terminals = ("a", "b")
        self.internal = ("T",)
        self.internal_kinds = (("T", "x", 1e-6),)
        self.burnt = False

    # construction from a rating --------------------------------------------------------------------------------
    @staticmethod
    def geometry(V: float, P: float, T_op: float, T_ambient: float = 293.15):
        """(d, l) of a filament that draws P at V in the steady state at T_op: R(T_op) = V²/P and
        P = ε_h(T_op) σ π d l (T_op⁴ − T_a⁴), solved exactly (l/d² from the first, d·l from the second)."""
        if not (V > 0 and P > 0 and T_ambient + 100.0 < T_op < D.TUNGSTEN["T_melt"]):
            raise _bad(T("a filament's rating needs V > 0, P > 0 and an operating temperature between the ambient "
                         "and the melting point"))
        R = V * V / P
        dl = P / (D.tungsten_emittance_total(T_op) * SIGMA_SB * math.pi * (T_op ** 4 - T_ambient ** 4))
        l_over_d2 = R * math.pi / (4.0 * D.tungsten_resistivity_room_dims(T_op))
        d = (dl / l_over_d2) ** (1.0 / 3.0)
        return d, dl / d

    @classmethod
    def from_rating(cls, V: float, P: float, T_op: float, T_ambient: float = 293.15, name: str = "", basis=None):
        d, l = cls.geometry(V, P, T_op, T_ambient)
        f = cls(d, l, T_ambient, name, basis)
        f.rating = (float(V), float(P), float(T_op))
        return f

    @staticmethod
    def operating_temperature(V: float, P: float, R_cold: float, T_cold: float = 293.15) -> float:
        """T_op from a measured cold resistance: ρ_room(T_op)/ρ_room(T_cold) = (V²/P)/R_cold (bisection)."""
        target = V * V / P / R_cold * D.tungsten_resistivity_room_dims(T_cold)
        lo, hi = T_cold, D.TUNGSTEN["T_melt"]
        if not (D.tungsten_resistivity_room_dims(lo) < target < D.tungsten_resistivity_room_dims(hi)):
            raise _bad(T("the hot-to-cold resistance ratio admits no temperature below the melting point"))
        for _ in range(200):
            mid = 0.5 * (lo + hi)
            lo, hi = (mid, hi) if D.tungsten_resistivity_room_dims(mid) < target else (lo, mid)
        return 0.5 * (lo + hi)

    # properties ------------------------------------------------------------------------------------------------
    def _clip(self, T):
        return min(max(float(T), D.TUNGSTEN["T0"]), D.TUNGSTEN["T_melt"])

    def resistance(self, T_K):
        """R(T) = ρ(T)/(l/l₀)·4l₀/(πd₀²) (Ω)."""
        r = D.tungsten_resistivity_room_dims(T_K) * self.k_geo
        return float(r) if np.ndim(r) == 0 else r

    def _dR(self, T):
        # analytic: d/dT [ρ/λ] = ρ'/λ − ρλ'/λ²
        c = D.TUNGSTEN["rho_coef"]
        rho = D.tungsten_resistivity(T)
        drho = (c[1] + T * (2 * c[2] + T * (3 * c[3] + T * 4 * c[4]))) * 1e-8
        lam = D.tungsten_length_ratio(T)
        x = T - D.TUNGSTEN["T0"]
        a, b, cc = D.TUNGSTEN["len_coef"]
        dlam = a + x * (2 * b + x * 3 * cc)
        return (drho / lam - rho * dlam / lam ** 2) * self.k_geo

    def radiated_power(self, T_K):
        """ε_h(T) σ A₀ (T⁴ − T_a⁴) (W)."""
        r = D.tungsten_emittance_total(T_K) * SIGMA_SB * self.area * (np.asarray(T_K) ** 4 - self.Ta ** 4)
        return float(r) if np.ndim(r) == 0 else r

    def _dP(self, T):
        a, b = D.CEZAIRLIYAN["eps_h"]
        return SIGMA_SB * self.area * (b * (T ** 4 - self.Ta ** 4) + (a + b * T) * 4 * T ** 3)

    def heat(self, T_K):
        """The enthalpy m·[h(T) − h(T_a)] (J): the state's charge."""
        return self.mass * (D.tungsten_enthalpy(T_K) - D.tungsten_enthalpy(self.Ta))

    def steady_temperature(self, U: float) -> float:
        """The steady temperature at a constant voltage U: U²/R(T) = P_rad(T) (bisection); the melting point if the
        balance lies above it (the filament burns out)."""
        if U == 0:
            return self.Ta
        lo, hi = self.Ta, D.TUNGSTEN["T_melt"]
        bal = lambda T: U * U / self.resistance(T) - self.radiated_power(T)
        if bal(hi) > 0:
            return hi
        for _ in range(200):
            mid = 0.5 * (lo + hi)
            lo, hi = (mid, hi) if bal(mid) > 0 else (lo, mid)
        return 0.5 * (lo + hi)

    def light(self, T_K: float) -> dict:
        """The visible (380–780 nm) radiant power (W) and the luminous flux (lm) of the filament at T: Planck's law ×
        the normal spectral emittance at 650 nm (grey across the visible: an idealisation) × the room-temperature
        area, V(λ) at its 5 nm values (Simpson's rule on the 5 nm grid)."""
        eps = D.tungsten_emittance_650(T_K)
        lam = np.arange(380, 781, 5) * 1e-9
        c1, c2 = 2 * math.pi * sc.h * sc.c ** 2, sc.h * sc.c / sc.k
        m = c1 / lam ** 5 / np.expm1(c2 / (lam * T_K)) * eps * self.area
        w = np.ones(lam.size)
        w[1:-1:2], w[2:-1:2] = 4, 2
        h = 5e-9
        vis = float(h / 3 * np.dot(w, m))
        lum = float(K_M * h / 3 * np.dot(w, m * np.asarray(V_LAMBDA_380_780_5NM)))
        return {"visible_W": vis, "lumens": lum}

    # the element interface ------------------------------------------------------------------------------------------
    def initial_internal(self) -> np.ndarray:
        return np.array([self.Ta])

    def evaluate(self, x, t: float = 0.0):
        va, vb, T = (float(v) for v in x)
        v = va - vb
        Tc = self._clip(T)
        # beyond the data (only inside Newton's iterations or past the burn-out event): continued linearly
        dR, dP = self._dR(Tc), self._dP(Tc)
        R = max(self.resistance(Tc) + dR * (T - Tc), 1e-3 * self.resistance(D.TUNGSTEN["T0"]))
        P = self.radiated_power(Tc) + dP * (T - Tc)
        H = self.heat(Tc) + (T - Tc) * self.mass * D.tungsten_cp(Tc)
        C = self.mass * D.tungsten_cp(Tc)
        if self.burnt:
            g = self.G_OPEN
            f = np.array([g * v, -g * v, P])
            jf = np.array([[g, -g, 0.0], [-g, g, 0.0], [0.0, 0.0, dP]])
        else:
            i = v / R
            di_dT = -v * dR / R ** 2
            f = np.array([i, -i, P - v * i])
            jf = np.array([[1 / R, -1 / R, di_dT], [-1 / R, 1 / R, -di_dT],
                           [-2 * i, 2 * i, dP - v * di_dT]])
        q = np.array([0.0, 0.0, H])
        jq = np.zeros((3, 3))
        jq[2, 2] = C
        return f, q, jf, jq

    def describes_energy(self) -> bool:
        return True

    def dissipated_power(self, x, t: float = 0.0) -> float:
        """The electric power the filament takes, v·i (it heats the filament, which radiates it: the circuit's view;
        the heat is the internal row's, not a node charge)."""
        x = np.asarray(x, float)
        f = self.evaluate(x)[0]
        return float((x[0] - x[1]) * f[0])

    def limit(self, x_new, x_old):
        x_new = np.array(x_new, float)
        dT = x_new[2] - x_old[2]
        if abs(dT) > 300.0:
            x_new[2] = x_old[2] + math.copysign(300.0, dT)
        return x_new

    def event_values(self, x, t: float = 0.0) -> dict:
        return {} if self.burnt else {"burnt": float(x[2]) - self.T_MELT}

    def event_names(self) -> tuple:
        return () if self.burnt else ("burnt",)

    def on_event(self, name: str, x=None, t: float = 0.0) -> None:
        if name == "burnt":
            self.burnt = True

    # evaporation and life (step W46c, the owner's choice of 2026-12-13 after review R-S4d P1; review R-E4c) --------
    #: the fraction of the diameter whose uniform loss is taken as the end of the life: an assumption (no source gives
    #: one number; 0.05 and 0.20 are the stated sensitivity, the life is proportional to it)
    LIFE_F = 0.10
    #: the largest fraction accepted: a linear thinning far beyond it has no meaning for a filament (review R-E4c N1)
    LIFE_F_MAX = 0.5

    def evaporation_rate(self, T_K):
        """Tungsten's free evaporation from the filament (kg s⁻¹ per m² of its room-temperature surface): the rate per
        actual area (``data.tungsten_evaporation_rate``) times the surface's growth by thermal expansion, (l/l₀)²."""
        r = D.tungsten_evaporation_rate(T_K) * D.tungsten_length_ratio(T_K) ** 2
        return float(r) if np.ndim(r) == 0 else r

    def life_bound(self, T_samples, f: float | None = None, t=None) -> float:
        """An order-of-magnitude estimate of the filament's evaporation life (s) at the temperatures ``T_samples``: a
        straight filament in vacuum thinning uniformly as d(t) = d₀ − 2Γ̄t/ρ at its present temperature (m ∝ d² and the
        surface ∝ d, so the diameter falls linearly), Γ̄ the mean rate over the samples; the life ends when the
        fraction ``f`` of d₀ is gone (``LIFE_F`` by default, at most ``LIFE_F_MAX``): t = f·d₀·ρ/(2Γ̄).

        The samples: equally spaced over one period of a periodic state, its end sample (a repeat of its start)
        left out, or one steady temperature; with ``t`` (their times, one period from first to last) the mean is the
        trapezoid rule's instead. Not a bound in either direction (review R-E4c P2): the temperature is held, while
        a uniformly thinning wire across a fixed voltage cools and lives about 1.4–1.5 × longer, behind a resistance or
        at a fixed current it heats and lives shorter; coiling (atoms landing on the next turn) and a gas fill lengthen a
        real lamp's life, hot spots, thermal cycling and recrystallisation shorten it. A burnt filament has no life to
        estimate (refused)."""
        if self.burnt:
            raise _bad(T("a burnt filament has no life to estimate"))
        a = np.asarray(T_samples)
        f = self.LIFE_F if f is None else float(f)
        if a.dtype.kind not in "fiu" or a.ndim > 1 or a.size == 0 or not 0.0 < f <= self.LIFE_F_MAX:
            raise _bad(T("a filament's life needs a list of temperatures (numbers) and a fraction of its diameter "
                         "above 0 and at most 0.5"))
        G = self.evaporation_rate(a.astype(float).ravel())
        if t is None:
            Gm = float(np.mean(G))
        else:
            tt = np.asarray(t, float).ravel()
            if tt.shape != np.shape(G) or tt.size < 2 or not np.all(np.diff(tt) > 0):
                raise _bad(T("a filament's life needs increasing times, one for each temperature"))
            Gm = float(np.trapezoid(G, tt) / (tt[-1] - tt[0]))
        return math.inf if Gm <= 0.0 else f * self.d * D.TUNGSTEN["density"] / (2.0 * Gm)

    def life_at_rating(self, f: float | None = None) -> float:
        """``life_bound`` in the steady state at the rated voltage (a filament made by ``from_rating``); set by the
        operating temperature the rating was sized at (for a bulb whose maker prints no life, an assumption)."""
        if not getattr(self, "rating", None):
            raise _bad(T("a filament's life at its rating needs a filament made from its rating"))
        return self.life_bound([self.steady_temperature(self.rating[0])], f)

    def life_ratio(self, T_samples, t=None) -> float:
        """``life_bound`` over ``life_at_rating``: independent of the fraction f (both are proportional to it), and far
        less dependent on the assumed operating temperature than either life."""
        return self.life_bound(T_samples, t=t) / self.life_at_rating()

    def describe(self) -> dict:
        """The numbers a world's drawer shows: d, l, mass, R_cold, the rating's R_hot and their ratio."""
        out = {"d": self.d, "l": self.l, "mass": self.mass, "R_cold": self.resistance(self.Ta)}
        if getattr(self, "rating", None):
            V, P, Top = self.rating
            out.update({"R_hot": V * V / P, "T_op": Top, "ratio": V * V / P / out["R_cold"], "inrush": V / out["R_cold"],
                        "rated_current": P / V})
        return out


# ------------------------------------------------------------------------------------------------------------------
# MOSFETs from the data sheets' curves

class PiecewiseExpCapacitance:
    """C(v) log-linear between the table's points (a straight line on the data sheet's logarithmic axis), constant
    beyond its ends; its charge Q(v) = ∫₀^v C and energy ∫₀^v u C(u) du exactly (closed forms per segment)."""

    def __init__(self, v, c):
        v = np.asarray(v, float)
        c = np.asarray(c, float)
        if v[0] != 0.0 or np.any(np.diff(v) <= 0) or np.any(c <= 0):
            raise _bad(T("a capacitance table must start at 0 V with increasing voltages and positive values"))
        self.v, self.c = v, c
        self.a = np.diff(np.log(c)) / np.diff(v)
        seg_q, seg_e = [], []
        for k in range(v.size - 1):
            q, e = self._seg(k, v[k + 1])
            seg_q.append(q)
            seg_e.append(e)
        self.Q = np.concatenate([[0.0], np.cumsum(seg_q)])
        self.E = np.concatenate([[0.0], np.cumsum(seg_e)])

    def _seg(self, k, x):
        """∫_{v_k}^{x} C and ∫_{v_k}^{x} u C(u) du on segment k (v_k ≤ x ≤ v_{k+1})."""
        a, c0, v0 = self.a[k], self.c[k], self.v[k]
        s = x - v0
        if abs(a * s) < 1e-8:
            q = c0 * (s + a * s * s / 2)
            e = c0 * (v0 * s + s * s / 2 + a * (v0 * s * s / 2 + s ** 3 / 3))
            return q, e
        ea = math.exp(a * s)
        q = c0 * (ea - 1.0) / a
        # ∫ u c0 e^{a(u−v0)} du = c0 [ (u/a − 1/a²) e^{a(u−v0)} ] from v0 to x
        e = c0 * ((x / a - 1 / a ** 2) * ea - (v0 / a - 1 / a ** 2))
        return q, e

    def C(self, v):
        v = np.asarray(v, float)
        r = np.exp(np.interp(v, self.v, np.log(self.c)))
        return float(r) if r.ndim == 0 else r

    def charge(self, v: float) -> float:
        v = float(v)
        if not math.isfinite(v):
            # [error in earlier] NaN (a diverged Newton iterate) fell through every comparison and indexed past the
            # table (IndexError); NaN now reaches the solver as a non-finite residual (non-convergence)
            return math.nan
        if v <= 0.0:
            return self.c[0] * v
        if v >= self.v[-1]:
            return float(self.Q[-1] + self.c[-1] * (v - self.v[-1]))
        k = int(np.searchsorted(self.v, v, side="right") - 1)
        return float(self.Q[k] + self._seg(k, v)[0])

    def energy(self, v: float) -> float:
        v = float(v)
        if not math.isfinite(v):
            return math.nan
        if v <= 0.0:
            return self.c[0] * v * v / 2
        if v >= self.v[-1]:
            return float(self.E[-1] + self.c[-1] * (v * v - self.v[-1] ** 2) / 2)
        k = int(np.searchsorted(self.v, v, side="right") - 1)
        return float(self.E[k] + self._seg(k, v)[1])


def honour_coss(cap: PiecewiseExpCapacitance, cotr: float, eoss: float, V: float = 400.0):
    """The sheet's small-signal C_oss curve adjusted to the printed large-signal values: its part below the knee (the
    segment of the steepest fall of ln C, where the superjunction's columns deplete) scaled by s₁, the part above by
    s₂, so that Q(V) = Co(tr)·V and E(V) = E_oss hold exactly (two linear equations). Returns (the adjusted
    curve, s₁, s₂, the knee voltage). The values s₁, s₂ show how far the small-signal curve is from the printed
    integrals."""
    k = int(np.argmin(np.diff(np.log(cap.c))))      # the largest fall of ln C over one segment: v[k] to v[k+1]
    vk = cap.v[k + 1]
    q_lo, e_lo = cap.charge(vk), cap.energy(vk)
    q_hi, e_hi = cap.charge(V) - q_lo, cap.energy(V) - e_lo
    A = np.array([[q_lo, q_hi], [e_lo, e_hi]])
    s1, s2 = np.linalg.solve(A, [cotr * V, eoss])
    delta = 1e-6                                    # V: the step of C between the two parts at the knee

    def build(a, b):
        v = np.concatenate([cap.v[:k + 2], [vk + delta], cap.v[k + 2:]])
        c = np.concatenate([cap.c[:k + 2] * a, [cap.c[k + 1] * b], cap.c[k + 2:] * b])
        return PiecewiseExpCapacitance(v, c)
    target = np.array([cotr * V, eoss])
    for _ in range(8):                              # the δ segment makes Q, E very slightly nonlinear in s₁, s₂
        if not (s1 > 0 and s2 > 0):
            raise _bad(T("the printed Co(tr) and E_oss cannot be met by scaling the C_oss curve"))
        cur = build(s1, s2)
        r = target - np.array([cur.charge(V), cur.energy(V)])
        if np.all(np.abs(r) <= 1e-14 * np.abs(target)):
            break
        s1, s2 = np.array([s1, s2]) + np.linalg.solve(A, r)
    return build(s1, s2), float(s1), float(s2), float(vk)


def fit_output_conductance(curves: dict, transfer, v_max: float = 6.0, g_max: float = 50.0):
    """(V_GS, G) fitted to a data sheet's output characteristics: for each drawn curve I_D(V_DS) at V_GS ≤ v_max, the
    G (golden-section search in ln G, 1e-3…g_max S) for which I_sat tanh(V_DS G/I_sat), with I_sat set by the curve's
    own current at 20 V, has the least squares against the drawn points; a curve whose best G is at the search's end
    (saturated before its first point, so G is not determined) is left out."""
    out = []
    for vg in sorted(curves):
        if vg > v_max:
            continue
        pts = np.asarray(curves[vg], float)
        v, i = pts[:, 0], pts[:, 1]
        i20 = float(np.interp(19.9, v, i))
        if i20 <= 0:
            continue

        def isat_of(g):
            lo, hi = i20, 1e3 * i20
            for _ in range(80):
                mid = 0.5 * (lo + hi)
                lo, hi = (lo, mid) if mid * math.tanh(20.0 * g / mid) >= i20 else (mid, hi)
            return 0.5 * (lo + hi)

        def err(lg):
            g = math.exp(lg)
            s_ = isat_of(g)
            return float(np.sum((s_ * np.tanh(v * g / s_) - i) ** 2))
        a, b = math.log(1e-3), math.log(g_max)
        r = (math.sqrt(5.0) - 1.0) / 2.0
        for _ in range(80):
            c1, c2 = b - r * (b - a), a + r * (b - a)
            if err(c1) < err(c2):
                b = c2
            else:
                a = c1
        g = math.exp(0.5 * (a + b))
        if g < 0.99 * g_max:
            out.append((float(vg), g))
    return tuple(out)


@dataclass
class MosfetData:
    """A MOSFET's printed values (``printed``) and digitised curves (``curves``)."""
    key: str
    printed: dict
    curves: dict
    title: object = None
    basis: str = ""


class Mosfet(Device):
    """A switch-level MOSFET between ``d``, ``g`` and ``s`` (the module docstring), at junction temperature ``T_j``
    (°C, 25–150: the transfer curve and R_DS(on) interpolated linearly between the sheet's two temperatures). Internal
    unknowns: the gate behind R_G (``gi``) and the body diode's junction node behind its RS (``bi``)."""

    def __init__(self, data: MosfetData, T_j: float = 25.0):
        if not (25.0 <= T_j <= 150.0):
            raise _bad(T("a MOSFET's junction temperature must lie in 25–150 °C, got {x:.6g} °C", x=float(T_j)))
        self.data, self.T_j = data, float(T_j)
        p, cv = data.printed, data.curves
        w = (self.T_j - 25.0) / 125.0
        self.R_on = (1 - w) * p["Rds_on_25"] + w * p["Rds_on_150"]
        self.R_G = p["Rg"]
        self.G_off = p["Idss_max"] / p["Vds_idss"]
        # capacitances
        coss = PiecewiseExpCapacitance([v for v, _ in cv["coss"]], [c * 1e-12 for _, c in cv["coss"]])
        crss = PiecewiseExpCapacitance([v for v, _ in cv["crss"]], [c * 1e-12 for _, c in cv["crss"]])
        self.coss, self.s_low, self.s_high, self.v_knee = honour_coss(coss, p["Co_tr"], p["Eoss_400"])
        self.crss = crss
        vg = np.union1d(self.coss.v, self.crss.v)
        cds = self.coss.C(vg) - self.crss.C(vg)
        if np.any(cds <= 0):
            raise _bad(T("C_oss − C_rss is not positive on the adjusted curves"))
        self.cds = PiecewiseExpCapacitance(vg, cds)
        self.C_gs = p["Ciss_400"] - self.crss.C(400.0)
        # channel: the transfer curve at V_DS = 20 V, both temperatures
        vgs = np.union1d([v for v, _ in cv["transfer_25C"]], [v for v, _ in cv["transfer_150C"]])
        vgs = np.union1d(np.clip(vgs, 0.0, 12.0), [0.0, 10.0, 12.0])     # the knots of both curves
        i25 = np.maximum(np.interp(vgs, *zip(*cv["transfer_25C"])), 0.0)
        i150 = np.maximum(np.interp(vgs, *zip(*cv["transfer_150C"])), 0.0)
        i20 = (1 - w) * i25 + w * i150
        i20 = np.where(i20 < p["transfer_floor"], 0.0, i20)          # the drawing's line width near zero
        i20 = np.maximum.accumulate(i20)
        # the on-conductance G(v_GS): fitted to the output characteristics (Diagram 5, 25 °C) where they show the
        # channel's knee (V_GS ≤ 6 V; a curve saturated before its first drawn point is left out), 1/R_DS(on) at
        # 10 V and above (the printed value), monotone cubic between; scaled by R_DS(on)(25 °C)/R_DS(on)(T_j)
        self.G_fits = fit_output_conductance(cv["output_25C"], cv["transfer_25C"], v_max=6.0)
        kv = [v for v, g in self.G_fits] + [10.0, 12.0]
        kg = [g for v, g in self.G_fits] + [1.0 / p["Rds_on_25"]] * 2
        G = Pchip(kv, kg, "hold")(vgs) * p["Rds_on_25"] / self.R_on
        isat = np.zeros_like(i20)
        for n, (iv, gv) in enumerate(zip(i20, G)):                     # I_sat tanh(20 G/I_sat) = I(20 V)
            if iv <= 0:
                continue
            lo, hi = iv, 1e3 * iv
            for _ in range(100):
                mid = 0.5 * (lo + hi)
                lo, hi = (lo, mid) if mid * math.tanh(20.0 * gv / mid) >= iv else (mid, hi)
            isat[n] = 0.5 * (lo + hi)
        self._isat = Pchip(vgs, isat, "hold")
        self._G = Pchip(vgs, G, "hold")
        self._isat.d[0] = 0.0                     # off below the curve's start: held at 0 with a zero slope (C¹)
        # body diode: SPICE diode fitted to the forward curve, TT from Q_rr, no depletion charge (it is in C_oss)
        bd = p["body_diode"]
        base = DiodeModel(IS=bd["IS"], N=bd["N"], RS=bd["RS"], CJO=0.0, TNOM=298.15, TRS1=bd["TRS1"])
        tt = tt_from_qrr(base, p["Qrr"], p["Qrr_IF"], p["Qrr_didt"])
        self.body = Diode(DiodeModel(**{**base.__dict__, "TT": tt}), self.T_j + 273.15)
        self.terminals = ("d", "g", "s")
        self.internal = ("gi", "bi")
        self.internal_kinds = (("gi", "v", None), ("bi", "v", None))

    def channel(self, vgs: float, vds: float):
        """I_ch and its derivatives (∂/∂v_GS, ∂/∂v_DS): I_sat tanh(v_DS G/I_sat) + G_off v_DS, G(v_GS) from the
        output characteristics (``fit_output_conductance``) and R_DS(on)."""
        isat, disat = self._isat(vgs), self._isat(vgs, 1)
        G, dG = self._G(vgs), self._G(vgs, 1)
        if isat <= 1e-15:                         # no channel: |I| ≤ I_sat = 0
            return self.G_off * vds, disat * math.copysign(1.0, vds), self.G_off
        z = vds * G / isat
        th = math.tanh(z)
        sech2 = 1.0 - th * th
        i = isat * th
        di_dvds = G * sech2
        dz_dvgs = vds * (dG * isat - G * disat) / isat ** 2
        di_dvgs = disat * th + isat * sech2 * dz_dvgs
        return i + self.G_off * vds, di_dvgs, di_dvds + self.G_off

    def evaluate(self, x, t: float = 0.0):
        vd, vg, vs, vgi, vbi = (float(v) for v in x)
        rg, rs = self.R_G, self.body.rs
        ich, gm, gds = self.channel(vgi - vs, vd - vs)
        ij, gj, qj, cj = self.body._scalar(vbi - vd)
        qds, cds = self.cds.charge(vd - vs), self.cds.C(max(vd - vs, 0.0))
        qgd, cgd = self.crss.charge(vd - vgi), self.crss.C(max(vd - vgi, 0.0))
        qgs, cgs = self.C_gs * (vgi - vs), self.C_gs
        # rows: d, g, s, gi, bi; columns: vd, vg, vs, vgi, vbi
        f = np.array([ich - ij, (vg - vgi) / rg, -ich + (vs - vbi) / rs, -(vg - vgi) / rg, -(vs - vbi) / rs + ij])
        q = np.array([qds + qgd - qj, 0.0, -qgs - qds, qgs - qgd, qj])
        jf = np.zeros((5, 5))
        jf[0] = [gds + gj, 0.0, -gds - gm, gm, -gj]
        jf[1] = [0.0, 1 / rg, 0.0, -1 / rg, 0.0]
        jf[2] = [-gds, 0.0, gds + gm + 1 / rs, -gm, -1 / rs]
        jf[3] = [0.0, -1 / rg, 0.0, 1 / rg, 0.0]
        jf[4] = [-gj, 0.0, -1 / rs, 0.0, gj + 1 / rs]
        jq = np.zeros((5, 5))
        jq[0] = [cds + cgd + cj, 0.0, -cds, -cgd, -cj]
        jq[2] = [-cds, 0.0, cds + cgs, -cgs, 0.0]
        jq[3] = [-cgd, 0.0, -cgs, cgs + cgd, 0.0]
        jq[4] = [-cj, 0.0, 0.0, 0.0, cj]
        return f, q, jf, jq

    def initial_internal(self) -> np.ndarray:
        return np.zeros(2)

    def describes_energy(self) -> bool:
        return True

    def links(self) -> dict:
        """d–s a DC path (the channel's leakage, the body diode); the gate only capacitive (to d and s): a gate driven
        by nothing has no DC voltage."""
        return {"dc": [(0, 2)], "short": [], "vsrc": [], "cap": [], "any": [(0, 2), (1, 2), (0, 1)]}

    def stored_energy(self, x) -> float:
        """The capacitances' energies ∫ v dq (C_ds and C_gd from their curves' closed forms, C_gs constant) and the body
        diode's junction charge (``Diode.charge_energy``)."""
        vd, vg, vs, vgi, vbi = (float(v) for v in x)
        return (self.cds.energy(vd - vs) + self.crss.energy(vd - vgi) + 0.5 * self.C_gs * (vgi - vs) ** 2
                + self.body.charge_energy(vbi - vd))

    def dissipated_power(self, x, t: float = 0.0) -> float:
        """The channel's I·v_DS, the gate resistance's and the body diode's RS's i²R, the body junction's static i·v."""
        vd, vg, vs, vgi, vbi = (float(v) for v in x)
        ich = self.channel(vgi - vs, vd - vs)[0]
        ij = self.body._scalar(vbi - vd)[0]
        return ich * (vd - vs) + (vg - vgi) ** 2 / self.R_G + (vs - vbi) ** 2 / self.body.rs + ij * (vbi - vd)

    def limit(self, x_new, x_old):
        x_new = np.array(x_new, float)
        vd = x_new[0]
        vj = x_new[4] - vd
        vl = self.body.pnjlim(vj, x_old[4] - x_old[0])
        if vl != vj:                         # moved only when limited (see Diode.limit)
            x_new[4] = vd + vl
        return x_new

    # data-sheet checks -------------------------------------------------------------------------------------------
    def qoss(self, v: float) -> float:
        """Q_oss(v) = ∫₀^v C_oss (C)."""
        return self.coss.charge(v)

    def eoss(self, v: float) -> float:
        """E_oss(v) = ∫₀^v u C_oss(u) du (J)."""
        return self.coss.energy(v)

    def gate_charge(self, V_DD: float, I_D: float, vgs_end: float = 10.0, n: int = 4001) -> dict:
        """The quasi-static gate charge of the data sheet's test (a constant gate current; the drain held at V_DD by a
        clamped inductive load carrying I_D until the channel takes it all; then the gate voltage that keeps the channel
        at I_D while the drain falls): Q_G against V_GS from C_gs, the C_rss charge and the channel. The plateau starts
        where the channel takes I_D at V_DD; its end is taken where V_GS has risen 0.1 V above it (the knee of the
        curve). Returns the path (q, vgs, vds) and the plateau voltage, Q_gs, Q_gd (on the plateau), Q_g (to
        ``vgs_end``)."""
        def vgs_for(vds):
            lo, hi = 0.0, 30.0
            for _ in range(100):
                mid = 0.5 * (lo + hi)
                lo, hi = (mid, hi) if self.channel(mid, vds)[0] < I_D else (lo, mid)
            return 0.5 * (lo + hi)
        vp = vgs_for(V_DD)
        qrss_dd = self.crss.charge(V_DD)

        def q_of(vgs, vds):
            return self.C_gs * vgs + qrss_dd - self.crss.charge(vds - vgs)
        v1 = np.linspace(0.0, vp, n // 4)
        path = [(q_of(v, V_DD), v, V_DD) for v in v1]
        for vds in V_DD * np.geomspace(1.0, 1e-5, n)[1:]:
            v = vgs_for(vds)
            if v >= vgs_end:
                break
            path.append((q_of(v, vds), v, vds))
        # the last stretch: v_GS to vgs_end with the channel at I_D (v_DS from the channel's law)
        lo, hi = 0.0, path[-1][2]
        for _ in range(200):
            mid = 0.5 * (lo + hi)
            lo, hi = (mid, hi) if self.channel(vgs_end, mid)[0] < I_D else (lo, mid)
        path.append((q_of(vgs_end, 0.5 * (lo + hi)), vgs_end, 0.5 * (lo + hi)))
        q, vgs, vds = (np.array(c) for c in zip(*path))
        k_end = int(np.argmax(vgs >= vp + 0.1))
        q_gs = float(q_of(vp, V_DD))
        return {"q": q, "vgs": vgs, "vds": vds, "V_plateau": vp, "Q_gs": q_gs, "Q_gd": float(q[k_end] - q_gs),
                "Q_g": float(q[-1])}


# the data sheets' values (Infineon), quoted from their tables (Final Data Sheet, Table 2, 4, 5, 6, 7)
_P7_PRINTED = {
    # «RDS(on) … 0.145 0.180 … VGS=10V,ID=5.6A,Tj=25°C», «0.341 … Tj=150°C»; «RG … 11 … Ω f=1MHz,opendrain»
    "Rds_on_25": 0.145, "Rds_on_150": 0.341, "Rds_on_max_25": 0.180, "Rg": 11.0,
    # «IDSS … 1 µA VDS=600,VGS=0V,Tj=25°C» (a maximum, used as the off-state leakage)
    "Idss_max": 1e-6, "Vds_idss": 600.0,
    # «Ciss … 1081 pF VGS=0V,VDS=400V,f=250kHz», «Coss … 19», «Co(er) … 33», «Co(tr) … 314», Table 1 «Eoss@400V 2.6 µJ»
    "Ciss_400": 1081e-12, "Coss_400": 19e-12, "Co_er": 33e-12, "Co_tr": 314e-12, "Eoss_400": 2.6e-6,
    # Table 6: «Qgs 6», «Qgd 8», «Qg 25» nC, «Vplateau 5.2 V» at «VDD=400V,ID=5.6A,VGS=0to10V»
    "Qgs": 6e-9, "Qgd": 8e-9, "Qg": 25e-9, "Vplateau": 5.2, "Qg_VDD": 400.0, "Qg_ID": 5.6,
    "Vth": (3.0, 3.5, 4.0),
    # Table 7: «VSD 0.9 V VGS=0V,IF=5.6A,Tj=25°C»; «trr 175 ns», «Qrr 1.3 µC», «Irrm 15 A» at «VR=400V,IF=2A,diF/dt=100A/µs»
    "Vsd": 0.9, "Vsd_IF": 5.6, "trr": 175e-9, "Qrr": 1.3e-6, "Irrm": 15.0, "Qrr_IF": 2.0, "Qrr_didt": 100e6,
    "transfer_floor": 2e-3,
    # body diode: IS, N, RS fitted to Diagram 11 at 25 °C (the curve is met to < 0.1 mV: test_circuit_devices); with
    # SPICE's default temperature law (EG 1.11, XTI 3) the 125 °C curve is met at low current; TRS1 fitted to it
    "body_diode": {"IS": 1.81943e-12, "N": 1.08467, "RS": 0.012561, "TRS1": 1.077e-3},
}
_CFD7_PRINTED = {
    "Rds_on_25": 0.237, "Rds_on_150": 0.54, "Rds_on_max_25": 0.280, "Rg": 11.0,
    "Idss_max": 1e-6, "Vds_idss": 600.0,
    "Ciss_400": 807e-12, "Coss_400": 14e-12, "Co_er": 25e-12, "Co_tr": 249e-12, "Eoss_400": 2.0e-6,
    "Qgs": 5e-9, "Qgd": 5e-9, "Qg": 18e-9, "Vplateau": 5.8, "Qg_VDD": 400.0, "Qg_ID": 5.0,
    "Vth": (3.5, 4.0, 4.5),
    "Vsd": 1.0, "Vsd_IF": 3.6, "trr": 77e-9, "Qrr": 0.29e-6, "Irrm": 6.8, "Qrr_IF": 5.0, "Qrr_didt": 100e6,
    "transfer_floor": 2e-3,
    "body_diode": {"IS": 1.07599e-12, "N": 1.15568, "RS": 0.0459709, "TRS1": 2.257e-5},
}

# Curves digitised 2026-11-29 from the vector paths of the data sheets' diagrams (pdftocairo -svg; the curves are stroked
# polylines, the gridlines thin images whose positions calibrate the axes); reduced by Ramer-Douglas-Peucker in the
# plotted scale (the reduced C_oss and C_rss keep Q(400 V) and E(400 V) of the full curves within 1 %).
_CURVES_P7 = {  # IPP60R180P7: digitised from the data sheet's vector diagrams
    # Diagram 14: C_oss (V_DS in V, pF)
    "coss": (
        (0.0, 14820.0), (0.085152, 13930.0), (0.69156, 12620.0), (3.9408, 7906.0), (7.0452, 5432.0), (9.6247, 4177.0),
        (12.385, 3311.0), (13.679, 3020.0), (15.091, 2765.0), (16.639, 2545.0), (18.295, 2359.0), (19.173, 2278.0),
        (21.02, 2140.0), (23.979, 415.8), (26.215, 245.9), (28.957, 179.5), (30.604, 140.1), (32.27, 118.7),
        (34.098, 101.3), (38.777, 79.39), (45.013, 58.47), (62.436, 41.91), (81.633, 33.13), (112.31, 28.55),
        (148.17, 25.53), (198.01, 23.22), (261.98, 21.26), (363.54, 19.69), (468.98, 18.97), (499.54, 18.99),
    ),
    # Diagram 14: C_rss (V_DS in V, pF)
    "crss": (
        (0.0, 1030.0), (0.085152, 832.2), (3.443, 153.5), (5.045, 80.28), (5.9863, 59.5), (6.6832, 49.85),
        (7.4344, 42.84), (8.249, 37.9), (9.145, 34.56), (9.6247, 33.34), (10.656, 31.61), (11.779, 30.57),
        (12.385, 30.23), (13.679, 29.78), (15.852, 29.42), (16.639, 28.9), (17.454, 27.73), (18.295, 26.04),
        (19.173, 23.88), (20.087, 21.3), (21.02, 18.42), (23.979, 16.92), (28.957, 1.569), (30.604, 1.951),
        (32.27, 2.114), (34.098, 2.122), (38.777, 2.265), (45.013, 2.238), (62.436, 2.363), (81.633, 2.188),
        (112.31, 2.273), (148.17, 2.614), (198.01, 3.071), (261.98, 3.647), (363.54, 4.57), (468.98, 5.451),
        (499.54, 5.692),
    ),
    # Diagram 14: C_iss (V_DS in V, pF)
    "ciss": (
        (0.0, 2106.0), (0.085152, 1908.0), (0.22996, 1845.0), (1.0264, 1582.0), (1.9315, 1393.0), (2.5379, 1311.0),
        (3.2077, 1247.0), (4.2033, 1187.0), (5.045, 1156.0), (5.6604, 1141.0), (6.6832, 1126.0), (8.6925, 1112.0),
        (11.2, 1107.0), (16.639, 1105.0), (21.02, 1094.0), (23.979, 1093.0), (26.215, 1082.0), (28.957, 1078.0),
        (499.54, 1082.0),
    ),
    # Diagram 15: E_oss (V_DS in V, µJ)
    "eoss": (
        (0.0, 0.0), (2.328, 0.04385), (5.35, 0.1447), (21.02, 0.801), (23.98, 0.8293), (28.95, 0.8572),
        (34.1, 0.8766), (81.63, 0.9915), (112.3, 1.077), (148.2, 1.196), (198.0, 1.397), (262.0, 1.711),
        (363.5, 2.337), (469.0, 3.171), (499.4, 3.473), (499.5, 3.483),
    ),
    # Diagram 9: I_D at V_DS = 20 V, T_j = 25 °C (V_GS in V, A)
    "transfer_25C": (
        (0.0, 0.0004663), (3.989, 0.01216), (4.389, 0.1941), (4.589, 0.771), (4.789, 2.03), (4.989, 3.88),
        (5.189, 6.318), (5.389, 9.338), (5.589, 12.93), (5.789, 17.1), (6.189, 27.14), (6.389, 33.0),
        (6.789, 46.34), (6.989, 51.41), (7.189, 54.24), (7.389, 55.93), (7.589, 57.04), (7.789, 57.81),
        (7.989, 58.38), (8.389, 59.15), (8.789, 59.65), (9.389, 60.14), (9.989, 60.45), (11.99, 60.97),
    ),
    # Diagram 9: the same at T_j = 150 °C
    "transfer_150C": (
        (0.0, 0.0004663), (3.389, 0.03815), (3.789, 0.2733), (3.989, 0.7294), (4.189, 1.77), (4.389, 3.299),
        (4.589, 5.297), (4.789, 7.759), (4.989, 10.68), (5.189, 14.07), (5.389, 17.9), (5.789, 26.91),
        (5.989, 29.85), (6.189, 31.3), (6.389, 32.16), (6.589, 32.73), (6.989, 33.45), (7.389, 33.87),
        (7.989, 34.26), (9.589, 34.73), (11.99, 34.99),
    ),
    # Diagram 10: V_GS against Q_gate at V_DD = 400 V (nC, V)
    "gatecharge_400V": (
        (0.0, 6.995e-05), (0.0, 0.03652), (4.399, 4.107), (5.483, 5.149), (5.603, 5.162), (5.713, 5.15),
        (6.988, 5.165), (13.36, 5.159), (14.14, 5.214), (14.87, 5.372), (15.47, 5.569), (16.08, 5.8),
        (18.06, 6.646), (29.87, 12.02),
    ),
    # Diagram 10: the same at V_DD = 120 V
    "gatecharge_120V": (
        (0.0, 0.01761), (5.407, 5.09), (5.572, 5.177), (5.692, 5.148), (6.008, 5.164), (12.43, 5.159),
        (12.91, 5.185), (13.21, 5.223), (13.95, 5.391), (14.47, 5.564), (15.17, 5.831), (17.16, 6.688),
        (28.89, 12.02),
    ),
    # Diagram 11: body diode, T_j = 25 °C (V_SD in V, I_F in A)
    "diode_25C": (
        (0.6901, 0.09883), (0.7483, 0.6293), (0.7683, 1.061), (0.7983, 2.021), (0.8183, 2.851), (0.8483, 4.317),
        (0.8783, 5.982), (0.9183, 8.411), (0.9683, 11.67), (1.018, 15.08), (1.078, 19.31), (1.138, 23.63),
        (1.218, 29.51), (1.298, 35.47), (1.388, 42.25), (1.498, 50.61),
    ),
    # Diagram 11: the same at T_j = 125 °C
    "diode_125C": (
        (0.5199, 0.09902), (0.5883, 0.5303), (0.6183, 0.9969), (0.6483, 1.71), (0.6783, 2.672), (0.7183, 4.283),
        (0.7583, 6.177), (0.7983, 8.27), (0.8483, 11.08), (0.9084, 14.64), (0.9783, 18.98), (1.058, 24.09),
        (1.148, 29.97), (1.248, 36.62), (1.368, 44.7), (1.498, 53.56),
    ),
}
_CURVES_CF = {  # IPA60R280CFD7: digitised from the data sheet's vector diagrams
    # Diagram 14: C_oss (V_DS in V, pF)
    "coss": (
        (0.0, 11390.0), (0.037017, 10520.0), (3.3062, 6588.0), (6.2603, 4638.0), (9.4209, 3405.0), (12.234, 2739.0),
        (13.363, 2546.0), (15.003, 2323.0), (16.513, 2164.0), (17.838, 2053.0), (19.532, 1942.0), (21.216, 1858.0),
        (21.324, 1752.0), (21.672, 347.5), (21.889, 277.1), (22.563, 252.5), (28.189, 133.9), (29.97, 111.5),
        (32.153, 90.98), (34.89, 72.75), (38.344, 57.5), (42.688, 45.65), (48.021, 37.25), (54.298, 31.68),
        (61.38, 28.02), (69.167, 25.5), (77.563, 23.67), (86.469, 22.29), (95.842, 21.2), (105.62, 20.31),
        (115.77, 19.57), (126.26, 18.93), (148.19, 17.87), (159.6, 17.41), (183.25, 16.61), (195.47, 16.25),
        (220.66, 15.63), (233.6, 15.35), (260.11, 14.87), (287.36, 14.49), (329.34, 14.07), (372.25, 13.81),
        (401.18, 13.72), (444.75, 13.67), (488.29, 13.71), (545.9, 13.86), (599.44, 14.08),
    ),
    # Diagram 14: C_rss (V_DS in V, pF)
    "crss": (
        (0.0, 701.2), (0.004434, 551.6), (1.6119, 242.5), (3.3062, 112.5), (5.1308, 58.59), (6.1735, 44.27),
        (7.4985, 33.68), (9.019, 26.51), (12.169, 17.38), (13.689, 13.81), (15.351, 10.21), (16.893, 7.208),
        (18.131, 5.075), (19.337, 3.333), (21.216, 1.384), (21.324, 1.335), (21.672, 1.411), (22.106, 0.8962),
        (22.563, 0.7086), (22.954, 0.6337), (23.529, 0.6126), (24.463, 0.6424), (25.452, 0.6446), (26.712, 0.6517),
        (32.153, 0.6636), (34.89, 0.668), (38.344, 0.6708), (42.688, 0.6701), (48.021, 0.6647), (61.38, 0.6464),
        (69.167, 0.6392), (77.563, 0.6741), (86.469, 0.7493), (95.842, 0.8176), (105.62, 0.8876), (115.77, 0.9608),
        (126.26, 1.036), (137.07, 1.115), (148.19, 1.196), (159.6, 1.279), (171.29, 1.364), (183.25, 1.451),
        (195.47, 1.54), (207.95, 1.631), (233.6, 1.817), (246.75, 1.913), (273.65, 2.108), (301.22, 2.307),
        (315.22, 2.408), (343.57, 2.613), (372.25, 2.819), (415.69, 3.133), (459.28, 3.447), (502.75, 3.76),
        (545.9, 4.071), (599.44, 4.464),
    ),
    # Diagram 14: C_iss (V_DS in V, pF)
    "ciss": (
        (0.0, 1505.0), (0.037017, 1345.0), (0.79729, 1168.0), (1.4924, 1061.0), (2.698, 950.3), (3.4908, 908.6),
        (4.338, 880.1), (5.0222, 864.8), (5.9671, 850.8), (7.1184, 840.4), (8.5303, 832.7), (14.58, 816.0),
        (20.89, 805.8), (599.44, 808.7),
    ),
    # Diagram 15: E_oss (V_DS in V, µJ)
    "eoss": (
        (0.0, 0.0), (2.369, 0.03696), (6.746, 0.1602), (21.67, 0.6868), (29.97, 0.7235), (42.69, 0.7521),
        (77.56, 0.8108), (105.6, 0.8656), (137.1, 0.9381), (171.3, 1.03), (207.9, 1.143), (246.8, 1.279),
        (301.2, 1.497), (329.3, 1.622), (357.9, 1.759), (386.7, 1.907), (415.7, 2.067), (444.7, 2.238),
        (473.8, 2.421), (502.7, 2.615), (531.6, 2.821), (560.2, 3.038), (599.4, 3.361),
    ),
    # Diagram 9: I_D at V_DS = 20 V, T_j = 25 °C (V_GS in V, A)
    "transfer_25C": (
        (0.0, 0.0002914), (4.589, 0.02547), (4.789, 0.09531), (4.989, 0.3487), (5.189, 1.027), (5.389, 2.07),
        (5.589, 3.47), (5.789, 5.224), (5.989, 7.327), (6.389, 12.57), (6.589, 15.71), (6.989, 22.98),
        (7.589, 35.94), (7.789, 37.75), (7.989, 38.61), (8.189, 39.13), (8.589, 39.73), (8.989, 40.07),
        (10.19, 40.57), (11.99, 40.85),
    ),
    # Diagram 9: the same at T_j = 150 °C
    "transfer_150C": (
        (0.0, 0.0002914), (3.789, 0.02871), (4.189, 0.179), (4.389, 0.4478), (4.589, 1.047), (4.789, 1.928),
        (4.989, 3.073), (5.189, 4.48), (5.589, 8.073), (5.989, 12.69), (6.589, 20.88), (6.789, 21.84),
        (6.989, 22.34), (7.389, 22.88), (8.389, 23.42), (9.789, 23.69), (11.99, 23.85),
    ),
    # Diagram 10: V_GS against Q_gate at V_DD = 400 V (nC, V)
    "gatecharge_400V": (
        (0.0, 5.829e-05), (0.4538, 0.5961), (3.493, 4.361), (4.576, 5.742), (4.691, 5.802), (5.117, 5.789),
        (10.18, 5.789), (10.52, 5.812), (10.86, 5.89), (11.25, 6.04), (11.68, 6.258), (12.27, 6.588),
        (14.06, 7.697), (17.68, 10.01),
    ),
    # Diagram 10: the same at V_DD = 120 V
    "gatecharge_120V": (
        (0.0, 5.829e-05), (0.4672, 0.614), (3.505, 4.387), (4.564, 5.745), (4.642, 5.817), (4.726, 5.779),
        (5.004, 5.793), (9.668, 5.789), (10.08, 5.832), (10.36, 5.91), (10.65, 6.022), (11.1, 6.243),
        (12.36, 6.983), (17.1, 10.0),
    ),
    # Diagram 11: body diode, T_j = 25 °C (V_SD in V, I_F in A)
    "diode_25C": (
        (0.7541, 0.09853), (0.7883, 0.2496), (0.8083, 0.3919), (0.8483, 0.7998), (0.8783, 1.193), (0.9084, 1.64),
        (0.9383, 2.125), (0.9683, 2.637), (0.9983, 3.171), (1.038, 3.906), (1.078, 4.662), (1.128, 5.628),
        (1.178, 6.612), (1.228, 7.609), (1.288, 8.82), (1.358, 10.25), (1.498, 13.13),
    ),
    # Diagram 11: the same at T_j = 125 °C
    "diode_125C": (
        (0.6038, 0.09868), (0.6583, 0.3067), (0.6883, 0.5131), (0.7183, 0.7906), (0.7483, 1.132), (0.7783, 1.525),
        (0.8083, 1.959), (0.8383, 2.426), (0.8683, 2.918), (0.9084, 3.603), (0.9483, 4.316), (0.9983, 5.235),
        (1.048, 6.177), (1.098, 7.137), (1.158, 8.308), (1.218, 9.495), (1.288, 10.9), (1.358, 12.31),
        (1.498, 15.17),
    ),
}

# Diagram 5 «Typ. output characteristics» (I_D = f(V_DS), T_j = 25 °C, parameter V_GS), digitised from the vector drawing like
# the other diagrams (the curves are polylines through points 0.8 V apart; Ramer–Douglas–Peucker reduced); V_GS by the
# labels of the drawing (each curve's current at 20 V is the transfer curve's at its V_GS). The CFD7's 7 V curve is broken
# at its label in the drawing and is not used.
_OUTPUT_P7 = {  # Diagram 5: I_D against V_DS at T_j = 25 °C for each V_GS (V, A)
    5.0: ((0.0, 0.0), (0.7813, 2.908), (1.581, 3.867), (19.98, 3.88)),
    4.5: ((0.0, 0.0), (0.7813, 0.389), (19.98, 0.389)),
    6.0: (
        (0.0, 0.0), (0.7813, 4.43), (1.581, 8.21), (2.382, 11.4), (3.182, 14.06), (3.981, 16.26), (4.781,
        18.05), (5.582, 19.47), (6.382, 20.54), (7.181, 21.28), (7.981, 21.71), (8.782, 21.84), (19.98, 21.84)),
    5.5: (
        (0.0, 0.0), (0.7813, 3.984), (1.581, 6.923), (2.382, 8.984), (3.182, 10.29), (3.981, 10.95), (4.781,
        11.06), (19.98, 11.06)),
    8.0: (
        (0.0, 0.0), (0.7813, 4.961), (1.581, 9.678), (2.382, 14.1), (3.182, 18.21), (3.981, 22.0), (4.781,
        25.49), (5.582, 28.7), (6.382, 31.64), (7.181, 34.35), (7.981, 36.84), (8.782, 39.13), (9.582, 41.24),
        (10.38, 43.2), (11.18, 45.0), (11.98, 46.68), (13.58, 49.69), (15.18, 52.3), (16.78, 54.59), (18.38,
        56.6), (19.98, 58.38)),
    7.0: (
        (0.0, 0.0), (0.7813, 4.804), (1.581, 9.256), (2.382, 13.34), (3.182, 17.07), (3.981, 20.46), (4.781,
        23.54), (5.582, 26.36), (6.382, 28.92), (7.181, 31.27), (7.981, 33.42), (8.782, 35.4), (9.582, 37.22),
        (10.38, 38.89), (11.98, 41.87), (13.58, 44.42), (15.18, 46.61), (16.78, 48.49), (18.38, 50.08), (19.98,
        51.41)),
    20.0: (
        (0.0, 0.0), (0.7813, 5.247), (1.581, 10.37), (2.382, 15.26), (3.182, 19.86), (3.981, 24.12), (4.781,
        28.04), (5.582, 31.6), (6.382, 34.84), (7.181, 37.77), (7.981, 40.43), (8.782, 42.84), (9.582, 45.03),
        (10.38, 47.02), (11.18, 48.84), (11.98, 50.49), (12.78, 52.01), (14.38, 54.7), (15.98, 56.98), (17.58,
        58.95), (19.98, 61.43)),
    10.0: (
        (0.0, 0.0), (0.7813, 5.1), (1.581, 10.03), (2.382, 14.71), (3.182, 19.1), (3.981, 23.17), (4.781,
        26.91), (5.582, 30.35), (6.382, 33.49), (7.181, 36.36), (7.981, 38.98), (8.782, 41.37), (9.582, 43.56),
        (10.38, 45.56), (11.18, 47.4), (11.98, 49.09), (13.58, 52.08), (15.18, 54.64), (16.78, 56.85), (18.38,
        58.77), (19.98, 60.45)),
}
_OUTPUT_CF = {  # Diagram 5: I_D against V_DS at T_j = 25 °C for each V_GS (V, A)
    5.0: ((0.0, 0.0), (0.8085, 0.3609), (19.98, 0.3487)),
    4.5: ((0.0, 0.0), (19.98, 0.01328)),
    6.0: (
        (0.0, 0.0), (0.01671, 0.1221), (0.7878, 2.812), (1.581, 4.961), (2.382, 6.463), (3.182, 7.238), (3.981,
        7.327), (19.98, 7.327)),
    5.5: ((0.0, 0.0), (0.8135, 2.229), (1.581, 2.726), (19.98, 2.726)),
    8.0: (
        (0.0, 0.0), (0.01237, 0.1278), (0.7868, 3.319), (1.581, 6.443), (2.382, 9.395), (3.182, 12.14), (3.981,
        14.67), (4.781, 16.99), (5.582, 19.13), (6.382, 21.08), (7.181, 22.87), (7.981, 24.52), (8.782, 26.03),
        (9.582, 27.42), (10.38, 28.7), (11.18, 29.89), (11.98, 30.98), (13.58, 32.95), (15.18, 34.65), (16.78,
        36.14), (18.38, 37.45), (19.98, 38.61)),
    10.0: (
        (0.0, 0.0), (0.01345, 0.1262), (0.8117, 3.288), (1.581, 6.697), (2.382, 9.834), (3.182, 12.78), (3.981,
        15.51), (4.781, 18.03), (5.582, 20.34), (6.382, 22.45), (7.181, 24.38), (7.981, 26.14), (8.782, 27.75),
        (9.582, 29.22), (10.38, 30.56), (11.18, 31.79), (11.98, 32.92), (12.78, 33.97), (13.58, 34.93), (14.38,
        35.82), (15.98, 37.4), (17.58, 38.78), (19.18, 39.97), (19.98, 40.5)),
    20.0: (
        (0.0, 0.0), (0.01092, 0.1294), (0.8088, 3.622), (1.581, 6.921), (2.382, 10.19), (3.182, 13.27), (3.981,
        16.12), (4.781, 18.74), (5.582, 21.13), (6.382, 23.3), (7.181, 25.26), (7.981, 27.04), (8.782, 28.66),
        (9.582, 30.13), (10.38, 31.46), (11.18, 32.68), (11.98, 33.79), (12.78, 34.81), (14.38, 36.61), (15.98,
        38.14), (17.58, 39.46), (19.18, 40.61), (19.98, 41.11)),
}
_CURVES_P7["output_25C"] = _OUTPUT_P7
_CURVES_CF["output_25C"] = _OUTPUT_CF

MOSFETS = {
    "ipp60r180p7": MosfetData(
        "ipp60r180p7", _P7_PRINTED, _CURVES_P7, T("Infineon IPP60R180P7 (600 V CoolMOS P7)"),
        "Infineon IPP60R180P7 Final Data Sheet Rev. 2.1, 2017-02-17 (sha256 2a49ff2ac484e2fe…): Tables 2, 4–7, "
        "Diagrams 9, 10, 11, 14, 15"),
    "ipa60r280cfd7": MosfetData(
        "ipa60r280cfd7", _CFD7_PRINTED, _CURVES_CF, T("Infineon IPA60R280CFD7 (600 V CoolMOS CFD7)"),
        "Infineon IPA60R280CFD7 Final Data Sheet Rev. 2.2, 2020-01-30 (sha256 82be75aecbb62a56…): Tables 1, 4–7, "
        "Diagrams 9, 10, 11, 14, 15"),
}


# ------------------------------------------------------------------------------------------------------------------
# magnetic cores, the iGSE, transformers

@dataclass(frozen=True)
class CoreShape:
    """A ferrite core set's effective parameters (SI units) as its data sheet prints them."""
    key: str
    le: float
    Ae: float
    Amin: float
    Ve: float
    AL: float               # ungapped A_L (H per turn²), nominal
    mu_e: float
    gapped: tuple           # ((air gap m, A_L H), ...)
    gap_formula: tuple      # (K1, K2, s_min, s_max): A_L = K1·s^K2 nH with the gap s in mm (TDK), at 25 °C
    l_turn: float           # mean length of a turn on the coil former (m)
    A_window: float         # the coil former's winding cross-section (m²)
    material: str
    basis: str


#: TDK ETD 39/20/13 (B66363, B66364; October 2022, sha256 0ebca254f0485d5b…): «l/A = 0.74 mm–1», «le = 92.2 mm»,
#: «Ae = 125 mm2», «Amin = 123 mm2», «Ve = 11500 mm3»; N87 ungapped «2700 +30/–20%» nH, µe «1600», «< 6.00 (200 mT,
#: 100 kHz, 100 °C)» W/set; gapped N87 (approx.): g 0.20 mm 639 nH, 0.50 mm 326 nH, 1.00 mm 196 nH, 2.00 mm 115 nH;
#: «Relationship between air gap – AL value» N87: «K1 (25 °C) 196», «K2 (25 °C) –0.734», «Validity range: K1, K2: 0.10 mm
#: < s < 3.00 mm» (A_L = K1·s^K2 in nH, s in mm, «E cores: general information»); coil former: «AN 178» mm², «lN 69» mm.
ETD39_20_13 = CoreShape("etd39_20_13", le=92.2e-3, Ae=125e-6, Amin=123e-6, Ve=11500e-9, AL=2700e-9, mu_e=1600.0,
                        gapped=((0.20e-3, 639e-9), (0.50e-3, 326e-9), (1.00e-3, 196e-9), (2.00e-3, 115e-9)),
                        gap_formula=(196.0, -0.734, 0.10e-3, 3.00e-3), l_turn=69e-3, A_window=178e-6, material="n87",
                        basis="TDK Electronics, ETD 39/20/13, B66363/B66364, October 2022")


class FerriteCore:
    """A core set of ``shape`` in N87 at T_C (25–100 °C) with an air gap ``gap`` (m): the material's mean
    magnetisation curve (lfphys.core.data, digitised; B(H) interpolated linearly in T between 25 and 100 °C), beyond
    the drawn curve the polarisation held (B = B_end + µ₀(H − H_end): the ferrite saturated), and the set's residual
    gap g₀ chosen so that the ungapped set has its printed A_L: 1/A_L = l_e/(µ₀µ_c A_e) + g₀/(µ₀A_e), µ_c the curve's
    initial slope. A gapped set's effective gap g (fringing included) follows from the maker's relation A_L = K1·s^K2
    for the mechanical gap s. The magnetomotive force of a flux Φ is F(Φ) = H(Φ/A_e)·l_e + (Φ/A_e)(g + g₀)/µ₀."""

    def __init__(self, shape: CoreShape = ETD39_20_13, gap: float = 0.0, T_C: float = 25.0):
        if not (25.0 <= T_C <= 100.0):
            raise coded(ValueError(T("the N87 magnetisation curves are given at 25–100 °C, got {x:.6g} °C",
                                     x=float(T_C))), "data.out_of_range")
        if not gap >= 0.0:
            raise _bad(T("an air gap must be ≥ 0"))
        self.shape, self.gap, self.T_C = shape, float(gap), float(T_C)
        w = (self.T_C - 25.0) / 75.0
        h25, b25 = (np.array(v, float) for v in zip(*D.N87_BH_25C))
        h100, b100 = (np.array(v, float) for v in zip(*D.N87_BH_100C))
        b25, b100 = b25 * 1e-3, b100 * 1e-3

        def b_of(h, hh, bb):
            return np.where(h <= hh[-1], np.interp(h, hh, bb), bb[-1] + MU0 * (h - hh[-1]))
        hg = np.union1d(h25, h100)
        bg = (1 - w) * b_of(hg, h25, b25) + w * b_of(hg, h100, b100)
        keep = np.concatenate([[True], np.diff(bg) > 1e-9])
        self.H_tab, self.B_tab = hg[keep], bg[keep]
        self.H_end = min(h25[-1], h100[-1]) if w not in (0.0, 1.0) else (h25[-1] if w == 0.0 else h100[-1])
        self.B_end = float(np.interp(self.H_end, self.H_tab, self.B_tab))
        self._H_of_B = Pchip(self.B_tab, self.H_tab, "linear")
        self.mu_c = (self.B_tab[1] / self.H_tab[1]) / MU0
        g0 = MU0 * shape.Ae / shape.AL - shape.le / self.mu_c
        self.g_res = max(g0, 0.0)
        # a gapped set: the effective gap (fringing included) from the maker's A_L(s) relation
        self.g_eff = 0.0
        if self.gap > 0:
            K1, K2, smin, smax = shape.gap_formula
            if not (smin <= self.gap <= smax):
                raise _bad(T("the air gap must be 0 or within the A_L relation's range {lo:.4g}–{hi:.4g} mm",
                             lo=smin * 1e3, hi=smax * 1e3))
            al = K1 * (self.gap * 1e3) ** K2 * 1e-9
            self.g_eff = MU0 * shape.Ae / al - shape.le / self.mu_c - self.g_res

    def H_of_B(self, B):
        """H (A/m) of the material at B (T), odd in B; beyond the drawn curve H_end + (|B| − B_end)/µ₀."""
        Bq = np.asarray(B, float)
        a = np.abs(Bq)
        Bt = self.B_tab[-1]
        h = np.where(a <= Bt, self._H_of_B(np.minimum(a, Bt)), self.H_tab[-1] + (a - Bt) / MU0)
        dh = np.where(a <= Bt, self._H_of_B(np.minimum(a, Bt), 1), 1.0 / MU0)
        h = np.sign(Bq) * h
        return (float(h), float(dh)) if h.ndim == 0 else (h, dh)

    def mmf(self, phi: float):
        """F(Φ) (A·turns) and dF/dΦ for a flux Φ (Wb) through the core."""
        sh = self.shape
        B = phi / sh.Ae
        h, dh = self.H_of_B(B)
        g = self.g_eff + self.g_res
        return h * sh.le + B * g / MU0, (dh * sh.le + g / MU0) / sh.Ae

    def energy(self, phi: float) -> float:
        """The magnetic energy ∫₀^Φ F dφ (J) on the single-valued curve: A_e l_e ∫₀^|B| H dB (the monotone cubic's
        closed-form integral, the saturated tail's H_end + (B − B_end)/µ₀) + (g + g₀) A_e B²/(2µ₀)."""
        sh = self.shape
        B = abs(float(phi)) / sh.Ae
        Bt = float(self.B_tab[-1])
        if B <= Bt:
            ih = self._H_of_B.integral(B) - self._H_of_B.integral(0.0)
        else:
            s = B - Bt
            ih = (self._H_of_B.integral(Bt) - self._H_of_B.integral(0.0)) + float(self.H_tab[-1]) * s + s * s / (2 * MU0)
        return sh.Ae * sh.le * ih + (self.g_eff + self.g_res) * sh.Ae * B * B / (2 * MU0)

    def AL(self) -> float:
        """The small-signal A_L of the set with its gap (H/turn²)."""
        sh = self.shape
        return 1.0 / (sh.le / (MU0 * self.mu_c * sh.Ae) + (self.g_eff + self.g_res) / (MU0 * sh.Ae))


def steinmetz_fit(points):
    """k, α, β of P_V = k f^α B̂^β (SI: Hz, T, W/m³) by least squares in log over the (f, B̂, P_V) points, and each
    point's relative residual P_fit/P − 1."""
    pts = np.asarray(points, float)
    A = np.column_stack([np.ones(len(pts)), np.log(pts[:, 0]), np.log(pts[:, 1])])
    sol, *_ = np.linalg.lstsq(A, np.log(pts[:, 2]), rcond=None)
    k, a, b = math.exp(sol[0]), sol[1], sol[2]
    res = k * pts[:, 0] ** a * pts[:, 1] ** b / pts[:, 2] - 1.0
    return k, a, b, res


def igse_ki(k: float, alpha: float, beta: float) -> float:
    """k_i = k / ((2π)^{α−1} ∫₀^{2π} |cos θ|^α 2^{β−α} dθ) (Mühlethaler et al. 2012, eq. (3)); the integral in closed
    form, ∫₀^{2π}|cos θ|^α dθ = 2√π Γ((α+1)/2)/Γ(α/2 + 1)."""
    integral = 2 * math.sqrt(math.pi) * math.gamma((alpha + 1) / 2) / math.gamma(alpha / 2 + 1)
    return k / ((2 * math.pi) ** (alpha - 1) * integral * 2 ** (beta - alpha))


def igse_loss_density(t, B, k: float, alpha: float, beta: float) -> float:
    """P_V = (1/T)∫₀^T k_i |dB/dt|^α (ΔB)^{β−α} dt (Mühlethaler et al. 2012, eq. (2)) over one period given by samples
    (t, B) with B piecewise linear between them (exact for such a waveform); ΔB the peak-to-peak flux density of the
    period (the major loop: minor loops are not separated)."""
    t = np.asarray(t, float)
    B = np.asarray(B, float)
    if t.size < 2 or np.any(np.diff(t) <= 0):
        raise _bad(T("a flux waveform needs at least two samples at increasing times"))
    dB = B.max() - B.min()
    if dB == 0:
        return 0.0
    dt = np.diff(t)
    rate = np.abs(np.diff(B)) / dt
    ki = igse_ki(k, alpha, beta)
    return float(ki * dB ** (beta - alpha) * np.sum(rate ** alpha * dt) / (t[-1] - t[0]))


#: N87's Steinmetz parameters fitted to the four printed points at 100 °C (lfphys.core.data.N87["PV_points"]): one law
#: over 25–500 kHz and 50–200 mT; it misses the sheet's own P_V(f) curves by up to a factor 3.7 (at 50 mT and 100 kHz
#: the curves give β ≈ 2.8 from 50 to 200 mT, the four points β ≈ 1.9), so the core loss uses the local parameters below
N87_STEINMETZ = steinmetz_fit([(f, b, p) for f, b, _, p in D.N87["PV_points"]])
_N87_B_CURVES = (25, 50, 100, 200)


def _n87_lnp(lnf: float, B_mT: int):
    """ln P_V (W/m³) and its slope in ln f on the digitised P_V(f) curve of B̂ at 100 °C (linear in log–log between
    the points, continued by the end segment's slope beyond the drawn range)."""
    fs, ps = (np.log(np.array(v) * c) for v, c in zip(zip(*D.N87_PV_F[(B_mT, 100)]), (1e3, 1e3)))
    k = int(np.clip(np.searchsorted(fs, lnf) - 1, 0, fs.size - 2))
    a = (ps[k + 1] - ps[k]) / (fs[k + 1] - fs[k])
    return ps[k] + a * (lnf - fs[k]), a, bool(lnf < fs[0] or lnf > fs[-1])


def n87_steinmetz_local(f: float, B_hat: float) -> dict:
    """The local Steinmetz parameters of N87 at 100 °C at (f, B̂) from the sheet's P_V(f) curves (digitised, 25–200 mT):
    ln P_V interpolated linearly in ln B̂ between the curves, α = ∂ln P/∂ln f, β = ∂ln P/∂ln B̂, k = P/(f^α B̂^β).
    ``extrapolated`` is true outside the drawn range (f beyond a curve's ends, B̂ outside 25–200 mT)."""
    if not (f > 0 and B_hat > 0):
        raise _bad(T("the loss needs f > 0 and B̂ > 0"))
    lnf, lnb = math.log(f), math.log(B_hat * 1e3)
    lb = np.log(np.array(_N87_B_CURVES, float))
    j = int(np.clip(np.searchsorted(lb, lnb) - 1, 0, lb.size - 2))
    p0, a0, x0 = _n87_lnp(lnf, _N87_B_CURVES[j])
    p1, a1, x1 = _n87_lnp(lnf, _N87_B_CURVES[j + 1])
    w = (lnb - lb[j]) / (lb[j + 1] - lb[j])
    lnp = (1 - w) * p0 + w * p1
    alpha = (1 - w) * a0 + w * a1
    beta = (p1 - p0) / (lb[j + 1] - lb[j])
    pv = math.exp(lnp)
    return {"P_V": pv, "alpha": alpha, "beta": beta, "k": pv / (f ** alpha * B_hat ** beta),
            "extrapolated": x0 or x1 or not (0 <= w <= 1)}


def n87_temperature_factor(T_C: float, B_hat: float) -> float:
    """P_V(T)/P_V(100 °C) of N87 at 100 kHz from the sheet's «Relative core losses versus temperature» (digitised),
    log-interpolated in B̂ between its 25, 50, 100 and 200 mT curves (B̂ held inside that range) and linear in T
    (25–115 °C); the same factor used at other frequencies (an approximation, stated)."""
    if not (25.0 <= T_C <= 115.0):
        raise coded(ValueError(T("the N87 loss curves are given at 25–115 °C, got {x:.6g} °C", x=float(T_C))),
                    "data.out_of_range")
    Tg = np.asarray(D.N87_PV_T_GRID_C)
    Bs = np.array([25.0, 50.0, 100.0, 200.0])
    ratios = np.array([np.interp(T_C, Tg, D.N87_PV_T_100KHZ[int(b)]) / np.interp(100.0, Tg, D.N87_PV_T_100KHZ[int(b)])
                       for b in Bs])
    lb = math.log(min(max(B_hat * 1e3, 25.0), 200.0))
    return float(np.exp(np.interp(lb, np.log(Bs), np.log(ratios))))


class Transformer(Device):
    """Windings k = 1…W on one core: terminals (a_k, b_k), turns N_k, resistance R_k, leakage inductance L_σk; internal
    unknowns the winding currents i_k (A) and the flux Φ (Wb) through the core. Equations: v_ak − v_bk = R_k i_k +
    d/dt(L_σk i_k + N_k Φ) for every winding, and the core's magnetomotive force F(Φ) = Σ N_k i_k, F(Φ) = Φ·N₁²/L_m
    for a linear core (``L_m`` referred to winding 1) or that of a ``FerriteCore``."""

    def __init__(self, turns, resistances, leakages, core: FerriteCore | None = None, L_m: float | None = None,
                 title=None):
        turns = tuple(float(n) for n in turns)
        W = len(turns)
        if W < 1 or len(resistances) != W or len(leakages) != W or any(n <= 0 for n in turns) \
                or any(r < 0 for r in resistances) or any(l_ < 0 for l_ in leakages) \
                or (core is None) == (L_m is None) or (L_m is not None and not L_m > 0):
            raise _bad(T("a transformer needs turns > 0, resistances and leakages ≥ 0 for every winding and either "
                         "a core or a magnetising inductance > 0"))
        self.N, self.R, self.Ls = turns, tuple(map(float, resistances)), tuple(map(float, leakages))
        self.core, self.L_m, self.title = core, L_m, title
        self.terminals = tuple(f"{s}{k + 1}" for k in range(W) for s in ("a", "b"))
        self.internal = tuple(f"i{k + 1}" for k in range(W)) + ("phi",)
        self.internal_kinds = tuple((f"i{k + 1}", "i", None) for k in range(W)) + (("phi", "x", 1e-15),)
        self.saturated = False

    def mmf(self, phi: float):
        if self.core is None:
            rel = self.N[0] ** 2 / self.L_m
            return phi * rel, rel
        return self.core.mmf(phi)

    def evaluate(self, x, t: float = 0.0):
        x = np.asarray(x, float)
        W = len(self.N)
        n = 2 * W + W + 1
        f, q = np.zeros(n), np.zeros(n)
        jf, jq = np.zeros((n, n)), np.zeros((n, n))
        phi = x[3 * W]
        F, dF = self.mmf(phi)
        for k in range(W):
            ia, ib, ii = 2 * k, 2 * k + 1, 2 * W + k
            cur = x[ii]
            f[ia], f[ib] = cur, -cur
            jf[ia, ii], jf[ib, ii] = 1.0, -1.0
            f[ii] = self.R[k] * cur - (x[ia] - x[ib])
            jf[ii, ii], jf[ii, ia], jf[ii, ib] = self.R[k], -1.0, 1.0
            q[ii] = self.Ls[k] * cur + self.N[k] * phi
            jq[ii, ii], jq[ii, 3 * W] = self.Ls[k], self.N[k]
        f[3 * W] = F - sum(self.N[k] * x[2 * W + k] for k in range(W))
        jf[3 * W, 3 * W] = dF
        for k in range(W):
            jf[3 * W, 2 * W + k] = -self.N[k]
        return f, q, jf, jq

    def describes_energy(self) -> bool:
        return self.core is None or hasattr(self.core, "energy")

    def links(self) -> dict:
        """One DC path per winding (a_k–b_k), a short at DC where the winding has no resistance; the windings are
        coupled only magnetically, so a winding whose nodes reach ground only through another winding floats (as
        ``Coupled`` declares)."""
        dc = [(2 * k, 2 * k + 1) for k in range(len(self.N))]
        return {"dc": dc, "short": [p for k, p in enumerate(dc) if self.R[k] == 0.0], "vsrc": [], "cap": [],
                "any": dc}

    def stored_energy(self, x) -> float:
        """½ Σ L_σk i_k² + the core's ∫ F dΦ (Φ²N₁²/(2L_m) for a linear core, ``FerriteCore.energy`` otherwise)."""
        x = np.asarray(x, float)
        W = len(self.N)
        cur = x[2 * W:3 * W]
        phi = float(x[3 * W])
        e = float(sum(0.5 * self.Ls[k] * cur[k] ** 2 for k in range(W)))
        if self.core is None:
            return e + 0.5 * phi * phi * self.N[0] ** 2 / self.L_m
        return e + float(self.core.energy(phi))

    def dissipated_power(self, x, t: float = 0.0) -> float:
        x = np.asarray(x, float)
        W = len(self.N)
        return float(sum(self.R[k] * x[2 * W + k] ** 2 for k in range(W)))

    #: events that change no equation (the solver records them without a re-initialisation)
    events_without_restart = ("saturation", "desaturation")

    def event_values(self, x, t: float = 0.0) -> dict:
        if self.core is None:
            return {}
        B = float(x[3 * len(self.N)]) / self.core.shape.Ae
        return {"saturation": abs(B) - self.core.B_end, "desaturation": self.core.B_end - abs(B)}

    def event_names(self) -> tuple:
        return () if self.core is None else ("saturation", "desaturation")

    def on_event(self, name: str, x=None, t: float = 0.0) -> None:
        """[error in earlier] (review EX3-circuits E9) the flag was toggled at each «saturation» event, but events fire
        only on entering, so it read False during a second saturation; now «saturation» (|B| rising through the curve's
        end) sets it and «desaturation» (|B| falling back) clears it; neither re-initialises the run (the magnetisation
        law is continuous there: each had restarted the run and cut the step tenfold)."""
        if name == "saturation":
            self.saturated = True
        elif name == "desaturation":
            self.saturated = False

    def core_loss(self, t, phi) -> float:
        """The core loss (W) over one period of the flux Φ(t) by the iGSE with N87's local Steinmetz parameters at the
        period's frequency and the waveform's B̂ (``n87_steinmetz_local``), its temperature factor and the core's
        effective volume."""
        if self.core is None:
            raise _bad(T("the module's core loss is not computable: its core is not published"))
        sh = self.core.shape
        t = np.asarray(t, float)
        B = np.asarray(phi, float) / sh.Ae
        b_hat = (B.max() - B.min()) / 2
        if b_hat == 0:
            return 0.0
        loc = n87_steinmetz_local(1.0 / (t[-1] - t[0]), b_hat)
        pv = igse_loss_density(t, B, loc["k"], loc["alpha"], loc["beta"])
        return pv * sh.Ve * n87_temperature_factor(min(max(self.core.T_C, 25.0), 115.0), b_hat)


#: Infineon AN201709 rev. 1.1, §3.3.1 «Main transformer», «Electrical specifications at 25°C ±5°C»: «Magnetizing
#: inductance 2–10 2.1 mH +/- 20% @ 100 kHz, 0.5 Vrms», «Leakage inductance 2–10 (11–15 shorted) 4.3 μH nominal @ 100 kHz,
#: 0.5 Vrms», «Inductor inductance 1–2 21 μH +/- 15% @ 100 kHz, 0.5 Vrms», «DCR 1–10 280 mΩ max.», «11–15 0.6 mΩ max.»,
#: «TR 2–10:11–13 22», «2–10:13–15 22»; «Losses at full power (800 W): 11 W nominal magnetic module losses. Losses
#: breakdown: 3 W core losses, 8 W copper losses. 9.5 W losses on the transformer, 1.5 W on the leakage inductor.»
AN201709_MODULE = {"L_m": 2.1e-3, "L_lk": 4.3e-6, "L_r": 21e-6, "DCR_1_10": 0.280, "DCR_11_15": 0.6e-3, "n": 22.0,
                   "core_loss": 3.0, "copper_loss": 8.0, "transformer_loss": 9.5, "inductor_loss": 1.5}


def an201709_transformer() -> Transformer:
    """The module as measured: a primary (2–10) and two secondary halves (11–13, 13–15) of ratio 22 each; turns 22 : 1
    : 1 (only the ratios are known); the measured leakage on the primary, the secondary halves perfectly coupled; the
    open-circuit inductance 2.1 mH = L_σ + L_m; the DCR of 1–10 (resonant inductor and primary, a maximum) on the
    primary, that of 11–15 split equally between the halves."""
    m = AN201709_MODULE
    return Transformer((22.0, 1.0, 1.0), (m["DCR_1_10"], m["DCR_11_15"] / 2, m["DCR_11_15"] / 2),
                       (m["L_lk"], 0.0, 0.0), L_m=m["L_m"] - m["L_lk"],
                       title=T("AN201709 transformer module (measured values)"))


def etd39_transformer(N1: int = 44, N2: int = 2, gap: float = 0.0, T_C: float = 25.0, wire_area1: float = 0.5e-6,
                      wire_area2: float = 4e-6, leakage: float = 0.0) -> Transformer:
    """A two-winding transformer on an ETD 39/20/13 set in N87: the winding resistances from the coil former's mean
    turn length and standard annealed copper (lfphys.core.data), the core from the material's curve. The leakage
    inductance is a parameter: it depends on the winding arrangement, which no data sheet gives (0 by default)."""
    sh = ETD39_20_13
    R1 = D.copper_wire_resistance(N1 * sh.l_turn, wire_area1, T_C)
    R2 = D.copper_wire_resistance(N2 * sh.l_turn, wire_area2, T_C)
    return Transformer((N1, N2), (R1, R2), (leakage, 0.0), core=FerriteCore(sh, gap, T_C),
                       title=T("Transformer on an ETD 39 core in N87"))


# ------------------------------------------------------------------------------------------------------------------
# passive parts' data

#: Nichicon UPW (CAT.8100N; e-upw.pdf, sha256 8be66d99933e7589…), radial aluminium electrolytic capacitors: «Leakage
#: Current … not more than 0.03CV(µA)», «Capacitance Tolerance ± 20% at 120Hz, 20˚C»; the rows (C µF, case, tan δ max at
#: 120 Hz, leakage µA max after 1 minute, impedance Ω max at 20 °C/100 kHz, ripple mA rms at 105 °C/100 kHz, part):
UPW_PARTS = {
    "UPW1J470MPD": (47e-6, 63.0, "8×11.5", 0.09, 88.83e-6, 0.342, 0.405),
    "UPW1V101MPD": (100e-6, 35.0, "8×11.5", 0.12, 105e-6, 0.117, 0.555),
    "UPW1V221MPD": (220e-6, 35.0, "10×12.5", 0.12, 231e-6, 0.090, 0.760),
    "UPW1V471MPD": (470e-6, 35.0, "10×20", 0.12, 493.5e-6, 0.052, 1.220),
    "UPW1V102MHD": (1000e-6, 35.0, "12.5×25", 0.12, 1050e-6, 0.030, 1.950),
    "UPW1V222MHD": (2200e-6, 35.0, "16×30.5", 0.14, 2310e-6, 0.018, 3.010),
}


def electrolytic(part: str, f: float = 100.0) -> dict:
    """An electrolytic capacitor's circuit values for a band around the frequency f (Hz): C; the equivalent series
    resistance interpolated log–log between tan δ/(2π·120 Hz·C) (the 120 Hz maximum) and the 100 kHz impedance
    maximum (where the reactance of C is negligible against it); the leakage as a parallel resistance V_R/I_leak
    (from the maximum leakage: a lower bound on the resistance). Maxima of the sheet, used as values (stated)."""
    if part not in UPW_PARTS:
        raise _bad(T("unknown capacitor part {part}", part=str(part)))
    if not (1.0 <= f <= 1e5):
        raise _bad(T("the capacitor's data cover 1 Hz–100 kHz, got {x:.4g} Hz", x=float(f)))
    C, VR, case, tand, ileak, z100k, ripple = UPW_PARTS[part]
    esr120 = tand / (2 * math.pi * 120.0 * C)
    if f <= 120.0:
        esr = esr120
    else:
        w = math.log(f / 120.0) / math.log(1e5 / 120.0)
        esr = math.exp((1 - w) * math.log(esr120) + w * math.log(z100k))
    return {"C": C, "esr": esr, "r_leak": VR / ileak, "V_rated": VR, "esr_120Hz": esr120, "z_100kHz": z100k,
            "case": case, "ripple_A": ripple}


#: WIMA MKS 2 (metallised polyester, e_WIMA_MKS_2.pdf, sha256 2a64392db00b639b…), 63 VDC: «Dissipation factors at
#: + 20° C: tan δ» at 1 kHz 8·10⁻³ (C ≤ 1.0 µF), at 10 kHz 15·10⁻³ (C ≤ 1.0 µF), at 100 kHz 30·10⁻³ (C ≤ 0.1 µF);
#: «Insulation resistance at +20° C» at 63 VDC: 1·10⁴ MΩ for C ≤ 0.33 µF, 1250 s (MΩ × µF) above; tolerances ±20, ±10,
#: ±5 %. Parts: (C, rated V, tan δ at 1, 10, 100 kHz or None, insulation resistance Ω):
WIMA_MKS2_PARTS = {
    "MKS2C031001A00": (0.1e-6, 63.0, (8e-3, 15e-3, 30e-3), 1e4 * 1e6),
    "MKS2C041001F00": (1.0e-6, 63.0, (8e-3, 15e-3, None), 1250.0 / 1.0e-6),
}


def film(part: str, f: float | None = None) -> dict:
    """A film capacitor's values: C, the insulation resistance as a parallel resistance ``r_leak`` (a minimum: the
    sheet's value), the rated voltage and the sheet's tan δ (``tan_delta_table``, maxima at 1, 10, 100 kHz).

    With a frequency f (Hz) inside the printed ones (1 kHz to the last printed): ``tan_delta`` interpolated log–log and
    ``esr_ac`` = tan δ/(2πfC), the loss as a series resistance in a sinusoidal steady state at f only. It is not a
    circuit element for a transient: the polyester's loss is mostly the dielectric's own (a relaxation whose tan δ
    changes with frequency, a dielectric absorption in time), not a resistance in series with the plates. [error in
    earlier] (EX3 s32) ``esr`` = tan δ/(2πfC) was returned as if it were one: at an RC bench's fundamental 1/(10RC) it
    would have lengthened τ by 1.3 %, a loss the step response does not have in that form; and f was asked even for
    C and the insulation resistance, refused below 1 Hz, with tan δ held from 1 kHz down to 1 Hz and beyond the last
    printed frequency (an extrapolation the sheet does not give). The dielectric absorption is not modelled (stated)."""
    if part not in WIMA_MKS2_PARTS:
        raise _bad(T("unknown capacitor part {part}", part=str(part)))
    C, VR, tand, r_ins = WIMA_MKS2_PARTS[part]
    table = {fk: t for fk, t in zip((1e3, 1e4, 1e5), tand) if t is not None}
    out = {"C": C, "r_leak": r_ins, "V_rated": VR, "tan_delta_table": table}
    if f is None:
        return out
    fs, ts = list(table), list(table.values())
    if not (fs[0] <= f <= fs[-1]):
        raise _bad(T("the sheet prints tan δ from {lo:.4g} Hz to {hi:.4g} Hz, got {x:.4g} Hz", lo=fs[0], hi=fs[-1],
                     x=float(f)))
    td = float(np.exp(np.interp(math.log(f), np.log(fs), np.log(ts))))
    out.update({"f": float(f), "tan_delta": td, "esr_ac": td / (2 * math.pi * f * C)})
    return out


#: AN201709 §3.3.2, Figure 22 «Output choke specification sheet» (an image, read): «Core Part Number: Magnetics
#: 58930-A2 or CSC CH270125 or equivalent», «Permeability: 125», «Inductance Factor: 157 mH/1000 Turns», «Core Area: 0.661
#: sq cm», «Path Length: 6.54 cm», «Turns: 6», «DC Resistance: 0.001 Ohms», «Inductance (full load): 2.05 µH»,
#: «Inductance (no load): 5.65 µH», «Core Losses: 811.2 mW», «Copper Losses: 4894.0 mW».
AN201709_CHOKE = {"AL": 157e-9, "mu": 125.0, "Ae": 0.661e-4, "le": 6.54e-2, "turns": 6, "dcr": 1e-3,
                  "L_full_load": 2.05e-6, "L_no_load": 5.65e-6, "core_loss": 0.8112, "copper_loss": 4.894}


# ------------------------------------------------------------------------------------------------------------------
# filament lamps

#: The school lamp МН 3,5-0,26 (rated 3.5 V, 0.26 A by its designation); its operating temperature 2500 K is an
#: assumption (EX3 design §8 item 3): no published filament data (dimensions or cold resistance) of a miniature lamp
#: were found (searched 2026-11-29: manufacturers' catalogues, e.g. GE's miniature lamp catalogue, define «Average Cold
#: Resistance» but print no values for these lamps). The research bench's 12 V 5 W lamp at 2700 K (design §5.2).
LAMPS = {
    "mn_3_5_0_26": {"V": 3.5, "P": 3.5 * 0.26, "T_op": 2500.0, "assumed_T_op": True,
                    "title": T("Miniature lamp MN 3.5-0.26 (3.5 V, 0.26 A)")},
    "lamp_12v_5w": {"V": 12.0, "P": 5.0, "T_op": 2700.0, "assumed_T_op": True,
                    "title": T("Lamp 12 V, 5 W")},
}


def lamp(key: str, T_ambient: float = 293.15) -> Filament:
    """A fresh filament of a lamp of ``LAMPS`` (a new object each call: a filament's burn-out is its own state)."""
    if key not in LAMPS:
        raise _bad(T("unknown lamp {key}", key=str(key)))
    e = LAMPS[key]
    return Filament.from_rating(e["V"], e["P"], e["T_op"], T_ambient, name=key)


# ------------------------------------------------------------------------------------------------------------------
# the catalogue

DEVICES = {
    "1n4007": {"kind": "diode", "make": lambda T_K=300.15: Diode(D1N4007, T_K),
               "title": T("Rectifier diode 1N4007 (Vishay)"),
               "values": T("SPICE model: IS 1.43733·10⁻⁸ A, N 1.80829, RS 0.0414712 Ω, EG 1.11 eV, XTI 3, TNOM 27 °C, "
                           "CJO 28.119 pF, VJ 0.700053 V, M 0.346714, FC 0.5, TT 4.10886 µs, BV 1100 V, IBV 10 A; data "
                           "sheet: V_F at most 1.1 V at 1.0 A, I_R at most 5.0 µA at 1000 V (25 °C), C_J typically 15 pF "
                           "at 4.0 V and 1 MHz, I_F(AV) 1.0 A, I_FSM 30 A, I²t 3.7 A²s"),
               "basis": "Vishay 1n4007.txt (© Thomatronik; sha256 00aa704a24609b18…); Vishay 1N4001–1N4007 data "
                        "sheet, Document Number 88503, rev. 29-Apr-2020 (sha256 56a77c6615c90c11…)",
               "sheet": {"VF_max_1A": 1.1, "IR_max_25C": 5e-6, "IR_max_125C": 50e-6, "VRRM": 1000.0, "CJ_4V": 15e-12,
                         "IF_AV": 1.0, "IFSM": 30.0, "I2t": 3.7}},
    "ipp60r180p7": {"kind": "mosfet", "make": lambda T_j=25.0: Mosfet(MOSFETS["ipp60r180p7"], T_j),
                    "title": MOSFETS["ipp60r180p7"].title,
                    "values": T("R_DS(on) 0.145 Ω typical, 0.180 Ω at most (25 °C), 0.341 Ω (150 °C); C_iss 1081 pF, "
                                "C_oss 19 pF at 400 V; Co(er) 33 pF, Co(tr) 314 pF; E_oss 2.6 µJ at 400 V; Q_gs 6, Q_gd "
                                "8, Q_g 25 nC, plateau 5.2 V; R_G 11 Ω; V_SD 0.9 V at 5.6 A; t_rr 175 ns, Q_rr 1.3 µC, "
                                "I_rrm 15 A at 2 A, 100 A/µs"),
                    "basis": MOSFETS["ipp60r180p7"].basis},
    "ipa60r280cfd7": {"kind": "mosfet", "make": lambda T_j=25.0: Mosfet(MOSFETS["ipa60r280cfd7"], T_j),
                      "title": MOSFETS["ipa60r280cfd7"].title,
                      "values": T("R_DS(on) 0.237 Ω typical, 0.28 Ω at most (25 °C), 0.54 Ω (150 °C); C_iss 807 pF, "
                                  "C_oss 14 pF at 400 V; Co(er) 25 pF, Co(tr) 249 pF; E_oss 2.0 µJ at 400 V; Q_gs 5, "
                                  "Q_gd 5, Q_g 18 nC, plateau 5.8 V; R_G 11 Ω; V_SD 1.0 V at 3.6 A; t_rr 77 ns, Q_rr "
                                  "0.29 µC, I_rrm 6.8 A at 5 A, 100 A/µs"),
                      "basis": MOSFETS["ipa60r280cfd7"].basis},
    "an201709_transformer": {"kind": "transformer", "make": an201709_transformer,
                             "title": T("AN201709 transformer module (measured values)"),
                             "values": T("magnetising inductance 2.1 mH ± 20 %, leakage 4.3 µH (secondary shorted), "
                                         "both at 100 kHz and 0.5 V rms; turns ratio 22 to each secondary half; DCR "
                                         "280 mΩ (terminals 1–10, at most) and 0.6 mΩ (11–15, at most); 3 W core and "
                                         "8 W copper losses at 800 W"),
                             "basis": "Infineon AN201709 rev. 1.1 (2025-11-28; sha256 ede1029d2cf3bfd9…), §3.3.1"},
    "an201709_resonant_inductor": {"kind": "inductor", "L": 21e-6, "tolerance": 0.15,
                                   "title": T("AN201709 resonant inductor"),
                                   "values": T("21 µH ± 15 % at 100 kHz and 0.5 V rms (terminals 1–2 of the module)"),
                                   "basis": "Infineon AN201709 rev. 1.1, §3.3.1"},
    "an201709_output_choke": {"kind": "inductor", "data": AN201709_CHOKE,
                              "title": T("AN201709 output choke"),
                              "values": T("6 turns on a powder core of permeability 125 (A_L 157 nH/turn²): 5.65 µH "
                                          "with no load, 2.05 µH at full load; 1 mΩ; 0.81 W core and 4.89 W copper "
                                          "losses (its DC-bias curve is the core maker's, not read)"),
                              "basis": "Infineon AN201709 rev. 1.1, §3.3.2, Figure 22"},
    "etd39_n87": {"kind": "transformer", "make": etd39_transformer,
                  "title": T("Transformer on an ETD 39 core in N87"),
                  "values": T("core set ETD 39/20/13: l_e 92.2 mm, A_e 125 mm², A_min 123 mm², V_e 11 500 mm³, A_L "
                              "2700 nH (+30/−20 %), µ_e 1600; coil former: winding area 178 mm², mean turn 69 mm; "
                              "N87: the magnetisation curves and losses of lfphys.core.data"),
                  "basis": ETD39_20_13.basis + "; TDK SIFERRIT N87 (June 2025)"},
}
for _k, _e in UPW_PARTS.items():
    DEVICES["nichicon_" + _k.lower()] = {
        "kind": "capacitor", "make": (lambda f=100.0, _p=_k: electrolytic(_p, f)),
        "title": T("Electrolytic capacitor {c:.4g} µF {v:.4g} V (Nichicon UPW)", c=_e[0] * 1e6, v=_e[1]),
        "values": T("tan δ at most {t:.4g} at 120 Hz; leakage at most {i:.4g} µA after 1 minute; impedance at most "
                    "{z:.4g} Ω at 100 kHz and 20 °C; ripple current {r:.4g} A rms at 105 °C and 100 kHz",
                    t=_e[3], i=_e[4] * 1e6, z=_e[5], r=_e[6]),
        "basis": "Nichicon UPW series, CAT.8100N (sha256 8be66d99933e7589…)"}
for _k, _e in WIMA_MKS2_PARTS.items():
    DEVICES["wima_" + _k.lower()] = {
        "kind": "capacitor", "make": (lambda f=None, _p=_k: film(_p, f)),
        "title": T("Film capacitor {c:.4g} µF {v:.4g} V (WIMA MKS 2)", c=_e[0] * 1e6, v=_e[1]),
        "values": T("metallised polyester; tan δ at most 8·10⁻³ at 1 kHz, 15·10⁻³ at 10 kHz (30·10⁻³ at 100 kHz up to "
                    "0.1 µF); insulation resistance {r:.4g} MΩ at 20 °C", r=_e[3] * 1e-6),
        "basis": "WIMA MKS 2 data sheet (sha256 2a64392db00b639b…)"}
for _k, _e in LAMPS.items():
    DEVICES[_k] = {"kind": "lamp", "make": (lambda T_ambient=293.15, _key=_k: lamp(_key, T_ambient)),
                   "title": _e["title"],
                   "values": T("rated {v:.4g} V, {p:.4g} W; operating temperature {t:.0f} K assumed (no published "
                               "filament data); a straight tungsten filament whose diameter and length follow from the "
                               "rating and that temperature", v=_e["V"], p=_e["P"], t=_e["T_op"]),
                   "basis": "EX3 electricity design §2.2, §2.7, §8 item 3"}
del _k, _e

# EX4 E-D4: the school benches' passive parts (Vishay PR02, WIMA MKS 4, slide rheostats) live in their own module; the
# catalogue names them here too (``circuit_parts`` imports ``circuits_elements`` and ``core.data_alloys``, not this
# module: no cycle)
from lfphys.theories.models import circuit_parts as _CP  # noqa: E402

DEVICES.update(_CP.PARTS)


# ------------------------------------------------------------------------------------------------------------------
# the adapter to the circuit solver

def as_element(device: Device, name: str, *nodes):
    """The device as an element of ``lfphys.theories.approx.circuits`` (its ``Element`` interface: ``evaluate(x, t,
    ctx) -> (q, f, dq/dx, df/dx)``, ``internal`` as (suffix, kind, abstol), ``events``/``fire``, the energy terms).
    Newton steps are limited by the device's ``limit`` against the previous iterate unless ``ctx.first`` or
    ``ctx.nolimit``; ``ctx.limited`` is set when the step changed."""
    if len(nodes) != len(device.terminals):
        raise _bad(T("a device needs one node per terminal"))
    return DeviceElement(device, name, *nodes)


class DeviceElement(Element):
    """A device as a circuit element (made by ``as_element``); a module-level class, so a circuit holding it can be
    pickled (checkpoints). A device that declares ``uses_mode = True`` gets the solver's analysis as
    ``evaluate(x, t, mode=...)`` ("dc", "tran" or "ac"; the cell of ``theories.models.cell`` holds its state of charge at
    the DC operating point). As for the solver's own elements (the fuse), a mode may change only the device's internal
    rows: the solver's reports (currents, powers, the DC balance check) evaluate the terminal rows without a mode."""
    linear = False

    def __init__(self, device: Device, name: str, *nodes):
        super().__init__(name, *nodes)
        self.device = device
        # [error in earlier] (review EX3-circuits E2) the diode, the MOSFET and the ferrite transformer did not describe
        # their energy, so the ledger put all of it in «unaccounted» and checked only the linear elements
        self.energy_accounted = bool(device.describes_energy())
        self.internal = tuple(device.internal_kinds)
        self._x_prev = None

    def evaluate(self, x, t, ctx):
        x = np.asarray(x, float)
        xl = x
        if self._x_prev is not None and not ctx.first and not ctx.nolimit and x.shape == self._x_prev.shape:
            xl = self.device.limit(x, self._x_prev)
            if not np.array_equal(xl, x):
                ctx.limited = True
        if not ctx.nolimit:
            self._x_prev = xl.copy()
        if getattr(self.device, "uses_mode", False):
            # a device whose law depends on the analysis ("dc", "tran", "ac"): the cell's DC operating point holds its
            # state of charge (EX4 E-Cell)
            f, q, jf, jq = self.device.evaluate(xl, t, mode=ctx.mode)
        else:
            f, q, jf, jq = self.device.evaluate(xl, t)
        if xl is not x and not np.array_equal(xl, x):
            # SPICE's companion: the laws linearised at the limited iterate, evaluated at the solver's x, so that
            # the residual Newton sees belongs to the x it holds
            dx = x - xl
            f, q = f + jf @ dx, q + jq @ dx
        return q, f, jq, jf

    def links(self):
        """The device's own pairs (``Device.links``). [error in earlier] (review EX3-circuits E7) the element's default
        declared a DC path from the first terminal to every other one, so a transformer's isolated secondary or a
        MOSFET's undriven gate counted as connected and the refusal was the generic ``circuit.no_dc``."""
        own = self.device.links()
        return super().links() if own is None else own

    def events(self, x, t):
        return tuple(self.device.event_values(x, t).values())

    def fire(self, k, t):
        names = self.device.event_names()
        nm = names[k] if k < len(names) else "event"
        self.device.on_event(nm, None, t)
        rec = {"kind": nm}
        if nm in getattr(self.device, "events_without_restart", ()):
            rec["restart"] = False
        return rec

    def stored(self, x):
        return float(self.device.stored_energy(np.asarray(x, float))) if self.energy_accounted else 0.0

    def dissipated(self, x, t, left=False):
        return float(self.device.dissipated_power(np.asarray(x, float), t)) if self.energy_accounted else 0.0

