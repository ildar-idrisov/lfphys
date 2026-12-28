# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Real electrical instruments from their manuals: meters, an oscilloscope with its probe, supplies and a generator
(EX3 electricity design §2.2 rows «sources» and «meters», §3.2, §3.3, §8 decision 3).

An instrument is two things here: **what it puts into the circuit** (elements of ``lfphys.theories.approx.circuits``:
a voltmeter's input resistance and capacitance, an ammeter's burden resistance and its fuse, an ohmmeter's test
source, a probe's resistance and capacitance, a supply's EMF, output resistance and current limit, a transformer's
winding impedance, a generator's 50 Ω) and **what it shows** for the computed waveform (a multimeter's display: its
conversion, range, resolution, overload and the manual's accuracy; an oscilloscope's trace: the probe's attenuation and
the setting, the bandwidth, AC coupling and the record). So a wrong connection gives the wrong reading a bench gives.

**The parts** (``INSTRUMENTS`` quotes every value with its source):

* Multimeters **Fluke 87V** (true-rms) and **Fluke 83V** (average responding, rms indicating), from Fluke's «83V and
  87V Detailed Specifications» and the «80 Series V Users Manual»: voltage input 10 MΩ in parallel with < 100 pF (the
  bound used as the value); the current inputs' typical burden 100 µV/µA, 1.8 mV/mA and 0.03 V/A as a series
  resistance (100 Ω, 1.8 Ω, 0.03 Ω); the mA/µA input fused by 0.44 A and the A input by 11 A (1000 V FAST); the ohms
  function's typical short-circuit current per range with its open-circuit test voltage (< 7.3 V) as a current source
  with that compliance; 6000 counts; AC conversions ac-coupled, true-rms (87V) or the rectified mean times π/(2√2)
  (83V); accuracy ±(% of reading + counts) per range and frequency band, «add −(2 % Rdg + 2 % full scale) typical»
  for non-sinusoidal waveforms, crest factor up to 3 at full scale; the display's response as one pole reaching 80 %
  of a step in the printed nominal response (100 ms DC; 120 ms AC for the 87V).
* The meters' fuses **Bussmann DMM-B-44/100** and **DMM-B-11A**: their total-clearing time–current curves, digitised
  from the data sheet's 300 dpi scan (``FUSE_CURVES``), drive a damage integral D = ∫ dt / t_c(|i|) that opens the
  fuse at D = 1 (``TimeCurrentFuse``). A fuse's melting is not an I²t constant over this range: the 0.44 A fuse
  clears in 10 ms at 2.30 A (I²t = 0.053 A²s) and in 1 s at 1.55 A (2.4 A²s).
* Oscilloscope **Tektronix TDS2002B** with the **P2220** probe (TDS1000B/TDS2000B data sheet and user manual, P2220
  data sheet, P2221 instructions): the system input 10 MΩ ∥ 17.0 pF (10X) or 1 MΩ ∥ 110 pF (1X) at the probe tip;
  the scope's own 1 MΩ ∥ 20 pF at its BNC; the bandwidth 60 MHz at 10X (20 MHz limit selectable) and 6 MHz at 1X,
  as one pole; AC coupling's lower limit (≤ 10 Hz at the BNC, ≤ 1 Hz with a 10X probe; the bound used) as one pole;
  the record of 2500 points over 10 divisions, the sample rate min(250/(s/div), 1 GS/s) (the manual's table); DC gain
  accuracy ±3 %.
* Laboratory supply **Agilent E3610A** (0–8 V at 0–3 A or 0–15 V at 0–2 A): the EMF, the current limit as the
  constant-voltage/constant-current crossover, and the output resistance bounded by the load regulation
  (< 0.01 % + 2 mV from full load to no load: the bound used as the value).
* School AC supply: the safety transformer **Block VC 10/1/9** (230 V to 9 V, 10 VA): the secondary's EMF and its
  series resistance and leakage inductance from the data sheet's efficiency, no-load loss and short-circuit voltage,
  as a T-network with the core loss (the no-load loss) at its midpoint and a typical winding capacitance (Hagerman
  1994) across its terminals.
* Function generator **Tektronix AFG1022**: 50 Ω output; the amplitude shown is the voltage across the load setting
  (50 Ω by default), so the EMF is the shown amplitude × (R_set + 50 Ω)/R_set.

**Added in EX4** (design ``lfphys/sources/explore_EX4_2026-12-07_design.md`` §2.4, step E-M4):

* **The meters' placements as parts** (``MeterPart``, ``chain_nodes``, ``in_series``, ``Display``): an ammeter or a
  voltmeter between two nodes, what it measures from a run, its display through a run delivered in chunks, its
  reading — the parts ``s26_lamp_circuit``'s bench built by hand, so that the DC benches share one tested placement.
* **«No specified accuracy»**: an AC reading at a frequency outside the manual's bands for its range, or an 87V reading
  below its range's valid fraction (3 %; 5 % on 400 mA, 15 % on 10 A), carries no error and a note
  (``Multimeter.note``). The 87V's AC volts table is the bordered
  one of Fluke's Calibration Manual Supplement (``_ACV``).
* **The bench's earth** (``RETURNS``, ``return_kind``, ``earth_bonds``): the AFG1022's signal ground and the
  TDS2002B's probe reference are tied to the mains protective earth (their documents quoted), the E3610A, the Fluke
  meters and the school's safety transformer float; ``earth_bonds`` puts the earth paths into the circuit, so a probe's
  reference clip away from the generator's return shorts what lies between.
* **A micrometer** (``Micrometer``, the Mitutoyo 103-137): a diameter read to its 0.01 mm graduation; its band is
  the ±2 µm maximum permissible error plus half a graduation (±7 µm).

**Added in AB3** (design ``lfphys/sources/explore_AB3_2026-12-25_design.md``, S30 §3, step E-LOR): 3B Scientific's
**1003308** (0–500 V, 50 mA, with floating outputs of 50 V/50 mA, 8 V/3 A and 12 V/4 A: the supply of the fine beam tube)
and **1003312** (0–20 V, 0–5 A), as ``LabSupply``. Their sheets print a «stability at full load», used as the E3610A's
load regulation is. The 1003308 has a current limiter without a regulator: it limits at the outputs' maxima, which stand
beside its lamps on the front panel («50 mA», «50 mA», «3 A», «4 A» in the sheet's picture and its Figs. 1 and 2). No setting
above the rating is printed for either: refused. ``LabSupply.display``: what their own meters show. The 1003308 has four
pointer voltmeters and no ammeters; the sheet contradicts itself on their class: «Displays: analogue, class 2» in the
technical data, «CLASS 2.5» on all four dials in Figs. 1 and 2. Taken: 2.5, the mark on the instrument itself and the wider
of the two (±12.5 V on the 500 V dial; class 2 would be ±10 V).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from lfphys.codes import coded
from lfphys.i18n import T
from lfphys.theories.approx import circuits as K

__all__ = ["ABOUT", "INSTRUMENTS", "FUSE_CURVES", "TimeCurrentFuse", "Multimeter", "Reading", "Oscilloscope",
           "LabSupply", "FunctionGenerator", "school_ac_supply", "transformer_equivalent", "transformer_t_equivalent", "first_order",
           "window_stats", "clearing_time", "curve_end", "AVG_TO_RMS", "MeterPart", "chain_nodes", "in_series",
           "Display", "RETURNS", "return_kind", "earth_bonds", "Micrometer"]

ABOUT = {
    "layer": "theories", "kind": "model",
    "title": T("Real electrical instruments: multimeters, an oscilloscope, supplies, a generator"),
    "statement": T("Instruments from their manuals, each both in the circuit and on its display: a multimeter's 10 MΩ "
                   "voltage input, its current inputs' burden resistance and fuses (cleared along the fuse maker's "
                   "time–current curve), its ohmmeter's test current, its true-rms or average-responding AC "
                   "conversion, ranges, counts, accuracy and response; an oscilloscope probe's 10 MΩ ∥ 17 pF or "
                   "1 MΩ ∥ 110 pF at the tip, the scope's bandwidth, AC coupling, attenuation setting and record; a "
                   "laboratory supply's current limit, its output resistance from the printed load regulation and its "
                   "own meters; a school transformer's winding impedance; a generator's 50 Ω "
                   "output and its amplitude setting for a load."),
    "validity": T("the printed values of one model each (typical values as given, bounds used as values where the "
                  "manual gives only a bound); a meter's input as a constant resistance and capacitance (no "
                  "frequency dependence beyond them, the AC voltage input's coupling capacitor not modelled); the "
                  "display's response and the oscilloscope's bandwidth as single poles with the printed 80 % time "
                  "and −3 dB frequency; a fuse's clearing by a damage integral over its total-clearing curve "
                  "(Miner's rule), adiabatic (constant I²t) above the curve's 10 ms point, and below the curve's lowest "
                  "current (where the sheet gives no clearing time) not clearing, an assumption; the supply's output capacitor and control loop and the transformer's "
                  "magnetising inductance and copper temperature not modelled, its core loss a constant resistance "
                  "(the no-load loss) and its winding capacitance a typical value of its class (Hagerman 1994); the "
                  "generator's 12 ns edges not modelled"),
    "basis": [T("Fluke 83V and 87V Detailed Specifications (Rev B, 4/2005) and 80 Series V Users Manual (Rev. 1, "
                "8/04)"),
              T("Bussmann DMM-B fast-acting ferrule fuses, BIF Doc #1047 (1-17-01): total-clearing time–current "
                "curves, digitised from the 300 dpi scan"),
              T("Tektronix TDS1000B and TDS2000B Series: data sheet (3GW-19558-2, 2009) and User Manual "
                "(071-1817-02), Appendix A; P2220/P2221 data sheet (51W-17984-4, 2023); P2221 instructions"),
              T("Agilent E3610A/E3611A/E3612A Operating and Service Manual; E3600 Series data sheet"),
              T("3B Scientific, instruction sheets of the DC power supplies 1003308 (04/12) and 1003312 (08/22)"),
              T("LD Didactic, page of the DC power supply 726 890; Manson HCS-3400 series data sheet (a supply of the same "
                "ratings: that it is the same device is inferred)"),
              T("Block VC 10/1/9 safety isolating transformer: data sheet and product page"),
              T("Tektronix AFG1000 Series data sheet (75W-60160-3, 2022)"),
              T("Fluke 80 Series V Calibration Manual Supplement (PN 2102915, Issue 4, 11/08): Table 2, the Model 87 "
                "AC voltage specifications"),
              T("Tektronix AFG1022 Quick Start User Manual (077-1097-00); TDS1000B and TDS2000B User Manual "
                "(071-1817-02), its safety summary: the instruments' returns and the protective earth"),
              T("Mitutoyo Outside Micrometers Series 103 data sheet: the 103-137 (0 to 25 mm)")],
    "conflicts": [T("lfphys.theories.approx.circuits: an instrument is a few lumped elements, not its circuit (no "
                    "input protection, no converter dynamics beyond one pole, no ground loops or common-mode paths); "
                    "the display shows the conversion of the computed waveform, with the manual's accuracy as a "
                    "stated band, not as a random error"),
                  T("a fuse's real clearing under a varying current depends on its heat flow; the damage integral "
                    "reproduces the printed curve for a constant current and the I²t limit for short pulses, and "
                    "between them is an approximation"),
                  T("the mains protective earth that joins an earthed generator's and oscilloscope's returns is a "
                    "lumped resistance and inductance per instrument, the bench's stated values (no document gives "
                    "them); the earth's own impedance between outlets and any current in it from other equipment are "
                    "not modelled"),
                  T("a multimeter outside its specified AC band or, for the 87V, below the valid fraction of its "
                    "range (3 %; 5 % on 400 mA, 15 % on 10 A) shows its reading with no accuracy, as the manual gives "
                    "none; the micrometer's reading is the nearest graduation with its maximum permissible error and "
                    "half a graduation as its band, the wire's flattening under the measuring force and the "
                    "temperatures not modelled")],
}

AVG_TO_RMS = math.pi / (2.0 * math.sqrt(2.0))   # an average-responding meter's scale: the rms of a sine / its mean |·|


def _bad(msg):
    return coded(ValueError(msg), "instrument.bad_setting")


# ------------------------------------------------------------------------------------------------------------------
# the fuses: total-clearing curves (t in s, I in A) digitised from Bussmann BIF Doc #1047 page 2

FUSE_CURVES = {
    "dmm_b_44_100": {
        "rated": 0.44,
        "points": ((0.01, 2.296), (0.02, 2.155), (0.03, 2.076), (0.05, 1.973), (0.1, 1.851), (0.2, 1.743),
                   (0.3, 1.684), (0.5, 1.620), (1.0, 1.547), (2.0, 1.489), (3.0, 1.472), (5.0, 1.431),
                   (10.0, 1.387), (20.0, 1.349), (30.0, 1.324), (50.0, 1.297), (100.0, 1.266), (200.0, 1.243),
                   (293.3, 1.2354)),
    },
    "dmm_b_11a": {
        "rated": 11.0,
        "points": ((0.01, 159.2), (0.02, 139.9), (0.03, 128.8), (0.05, 116.8), (0.1, 103.3), (0.2, 92.42),
                   (0.3, 87.06), (0.5, 79.51), (1.0, 70.43), (2.0, 61.54), (3.0, 56.89), (5.0, 51.12),
                   (10.0, 43.54), (20.0, 37.02), (30.0, 33.88), (50.0, 30.02), (100.0, 25.71), (200.0, 21.97),
                   (243.4, 21.06)),
    },
}
# the curve's reading error: the scan's grid lines located to ±1 pixel (0.002 decade, 0.5 % in current), the curve's
# centre line to ±1 pixel; the spread of the rows within ±0.02 decade of each time is below 0.005 decade (1.2 %)


class _Curve:
    """t_c(I) of a total-clearing curve: log–log interpolation between the points; above the curve's largest current
    (its 10 ms point) t_c = I²t₁₀/I² (adiabatic melting: a constant I²t); below the smallest current (the curve's end,
    1.235 A at 293 s for the 0.44 A fuse) the sheet gives no clearing time, and the model does not clear there
    (t_c = ∞: an assumption, ``curve_end``). [error in earlier] (review EX3-circuits E10) this was said as a fact,
    «the meter's fuse carries its rating indefinitely», and read as «never clears» for 100–280 % of the rating."""

    def __init__(self, key):
        d = FUSE_CURVES[key]
        pts = sorted(d["points"], key=lambda p: p[1])        # by current, ascending
        self.lnI = np.log([p[1] for p in pts])
        self.lnt = np.log([p[0] for p in pts])
        if np.any(np.diff(self.lnI) <= 0) or np.any(np.diff(self.lnt) >= 0):
            raise _bad(T("a fuse curve must fall with the current"))
        self.I_min, self.I_max = float(pts[0][1]), float(pts[-1][1])
        self.i2t_top = self.I_max ** 2 * float(pts[-1][0])
        self.rated = float(d["rated"])

    def time(self, I: float) -> float:
        I = abs(float(I))
        if I < self.I_min:
            return math.inf
        if I >= self.I_max:
            return self.i2t_top / (I * I)
        return float(np.exp(np.interp(math.log(I), self.lnI, self.lnt)))

    def rate(self, I: float) -> tuple[float, float]:
        """1/t_c(|I|) and its derivative with respect to I."""
        a = abs(float(I))
        if a < self.I_min or a == 0.0:
            return 0.0, 0.0
        s = 1.0 if I >= 0 else -1.0
        if a >= self.I_max:
            r = a * a / self.i2t_top
            return r, s * 2.0 * a / self.i2t_top
        x = math.log(a)
        k = int(np.searchsorted(self.lnI, x, side="right")) - 1
        k = min(max(k, 0), len(self.lnI) - 2)
        slope = (self.lnt[k + 1] - self.lnt[k]) / (self.lnI[k + 1] - self.lnI[k])    # d ln t / d ln I
        lnt = self.lnt[k] + slope * (x - self.lnI[k])
        r = math.exp(-lnt)
        return r, s * (-slope) * r / a


def clearing_time(key: str, current: float) -> float:
    """The total-clearing time of a fuse of ``FUSE_CURVES`` at a constant current (s; ``math.inf`` below its curve:
    not given by the sheet, ``curve_end``)."""
    if key not in FUSE_CURVES:
        raise _bad(T("unknown fuse {key}", key=str(key)))
    return _Curve(key).time(current)


def curve_end(key: str) -> tuple:
    """(I, t) of a fuse curve's last point (its smallest current and longest time): below I the sheet gives no clearing
    time, so a clearing time there is unknown, not infinite."""
    if key not in FUSE_CURVES:
        raise _bad(T("unknown fuse {key}", key=str(key)))
    t, i = min(FUSE_CURVES[key]["points"], key=lambda p: p[1])
    return float(i), float(t)


class TimeCurrentFuse(K.Element):
    """A fuse with its series resistance ``r`` (a meter's whole burden) that opens when the damage
    D = ∫ dt / t_c(|i|) (state "<name>.d") reaches 1, t_c the fuse's total-clearing curve (``FUSE_CURVES``): for a
    constant current it clears at the printed time; for pulses shorter than the curve's 10 ms point at a constant I²t.
    After clearing it is an open circuit of ``r_open`` (an event "blown"; the arc not modelled). At a DC operating
    point D is held at ``d0``."""

    linear = False

    def __init__(self, name, a, b, *, r: float, curve: str, r_open: float = 1e12, d0: float = 0.0):
        super().__init__(name, a, b)
        if not (r > 0 and math.isfinite(r)) or not (r_open > r and math.isfinite(r_open)):
            raise _bad(T("a fuse needs 0 < r < r_open < ∞"))
        if curve not in FUSE_CURVES:
            raise _bad(T("unknown fuse {key}", key=str(curve)))
        self.r, self.r_open, self.curve_key = float(r), float(r_open), curve
        self.curve = _Curve(curve)
        self.d0 = float(d0)
        self.blown = False
        self.internal = (("d", "x", 1e-9),)

    def _g(self):
        return 1.0 / (self.r_open if self.blown else self.r)

    def evaluate(self, x, t, ctx):
        g = self._g()
        i = g * (x[0] - x[1])
        f = np.array([i, -i, 0.0])
        Jf = np.zeros((3, 3))
        Jf[0, :2], Jf[1, :2] = [g, -g], [-g, g]
        if ctx.mode == "dc":
            f[2] = x[2] - self.d0
            Jf[2, 2] = 1.0
        elif not self.blown:
            rate, drate = self.curve.rate(i)
            f[2] = -rate
            Jf[2, :2] = [-drate * g, drate * g]
        Jq = np.zeros((3, 3))
        Jq[2, 2] = 1.0
        return np.array([0.0, 0.0, x[2]]), f, Jq, Jf

    def events(self, x, t):
        return () if self.blown else (x[2] - 1.0,)

    def fire(self, k, t):
        self.blown = True
        return {"kind": "blown"}

    def dissipated(self, x, t, left=False):
        return self._g() * (x[0] - x[1]) ** 2


# ------------------------------------------------------------------------------------------------------------------
# signal helpers: an exact one-pole filter of a piecewise-linear signal, and window statistics

def _phi(u):
    """u − (1 − e^(−u)) without cancellation."""
    return u * u * (0.5 - u / 6.0 + u * u / 24.0 - u ** 3 / 120.0) if u < 1e-3 else u + math.expm1(-u)


def first_order(t, x, tau: float, y0: float | None = None) -> np.ndarray:
    """The response y of τ dy/dt = x − y to the piecewise-linear signal x(t) through the samples (exact on every
    segment: y_{k+1} = e y_k + (1 − e) x_k + s τ φ(h/τ), e = e^(−h/τ), s the segment's slope, φ(u) = u − 1 + e^(−u));
    y(t₀) = ``y0`` (default x(t₀))."""
    t = np.asarray(t, float)
    x = np.asarray(x, float)
    if t.ndim != 1 or t.shape != x.shape or t.size < 1 or np.any(np.diff(t) < 0):
        raise _bad(T("a signal needs increasing times and one value per time"))
    if not (tau > 0 and math.isfinite(tau)):
        raise _bad(T("a time constant must be finite and positive"))
    y = np.empty_like(x)
    y[0] = x[0] if y0 is None else float(y0)
    for k in range(x.size - 1):
        h = t[k + 1] - t[k]
        if h == 0.0:
            y[k + 1] = y[k]
            continue
        u = h / tau
        e = math.exp(-u)
        s = (x[k + 1] - x[k]) / h
        y[k + 1] = e * y[k] + (-math.expm1(-u)) * x[k] + s * tau * _phi(u)
    return y


def _clip(t, x, t0, t1):
    t = np.asarray(t, float)
    x = np.asarray(x, float)
    if not (t[0] <= t0 < t1 <= t[-1]):
        raise _bad(T("the window {t0:.6g} s to {t1:.6g} s lies outside the signal", t0=float(t0), t1=float(t1)))
    inside = (t > t0) & (t < t1)
    tt = np.concatenate(([t0], t[inside], [t1]))
    xx = np.concatenate(([np.interp(t0, t, x)], x[inside], [np.interp(t1, t, x)]))
    return tt, xx


def window_stats(t, x, t0: float, t1: float) -> dict:
    """Exact statistics of the piecewise-linear signal through the samples over [t0, t1]: mean, rms, the ac-coupled
    rms (√(mean square − mean²)), the mean of |x − mean| (each segment split at its zero), the peak |x − mean|, min,
    max."""
    tt, xx = _clip(t, x, t0, t1)
    h = np.diff(tt)
    T_ = t1 - t0
    a, b = xx[:-1], xx[1:]
    ms = float(np.sum(h * (a * a + a * b + b * b)) / 3.0 / T_)
    x0 = float(xx[0])                                     # deviations from the first sample: exact for a constant
    md = float(np.sum(h * ((a - x0) + (b - x0))) / 2.0 / T_)
    mean = x0 + md
    ya, yb = (a - x0) - md, (b - x0) - md
    # the ac-coupled mean square from the deviations themselves: [error in earlier] ms − mean² of a constant signal
    # left ~1e-8 V of rounding as its «AC rms» (with a mean |x − mean| of exactly 0: read_ac divided by zero)
    ac2 = float(np.sum(h * (ya * ya + ya * yb + yb * yb)) / 3.0 / T_)
    same = ya * yb >= 0                                   # no zero inside the segment
    denom = np.where(same, 1.0, np.abs(yb - ya))
    absint = np.where(same, h * np.abs(ya + yb) / 2.0, h * (ya * ya + yb * yb) / (2.0 * denom))
    return {"mean": mean, "rms": math.sqrt(ms), "ac_rms": math.sqrt(ac2),
            "mean_abs_ac": float(np.sum(absint) / T_), "peak_ac": float(np.max(np.abs(xx - mean))),
            "min": float(np.min(xx)), "max": float(np.max(xx))}


# ------------------------------------------------------------------------------------------------------------------
# the catalogue

_FLUKE_BASIS = ("Fluke 83V and 87V Detailed Specifications, 2161164 D-US-N Rev B 4/2005 (Farnell copy 2830418.pdf, "
                "sha256 aedf14fbacb85735…); 80 Series V Users Manual, May 2004 Rev. 1 8/04 (sha256 e85a96fd4f299767…)")
_FUSE_BASIS = ("Bussmann DMM-B, Form No. DMM-B, BIF Doc #1047, 1-17-01 (sha256 13d6fd2e8799e566…), page 2 "
               "digitised; Fluke 943121 and 803293 are the 80 Series V's fuses (Users Manual, Table 8); DMM-B-44/100 "
               "as the replacement of 943121 is a distributors' cross-reference (same rating, 10 × 35 mm)")
_TEK_BASIS = ("Tektronix TDS1000B/TDS2000B data sheet 3GW-19558-2 (13 Oct 2009, sha256 ef681176e6c0f1db…); TDS1000B "
              "and TDS2000B User Manual 071-1817-02 (sha256 136ee7c8fc292e98…), Appendix A Tables 2 and 3 and the "
              "sample-rate table; P2220/P2221 data sheet 51W-17984-4 (25 Jan 2023, sha256 0594e228a529af2f…); P2221 "
              "instructions Table 1 (sha256 69a7e9642fc4f098…)")

# (percent of reading, counts) per range (full scale) for each function of the two Fluke meters
_DCV = {"fluke_87v": {0.6: (0.1, 1), 6.0: (0.05, 1), 60.0: (0.05, 1), 600.0: (0.05, 1), 1000.0: (0.05, 1)},
        "fluke_83v": {0.6: (0.3, 1), 6.0: (0.1, 1), 60.0: (0.1, 1), 600.0: (0.1, 1), 1000.0: (0.1, 1)}}
_DCA = {"fluke_87v": {600e-6: (0.2, 4), 6000e-6: (0.2, 2), 0.06: (0.2, 4), 0.4: (0.2, 2), 6.0: (0.2, 4),
                      10.0: (0.2, 2)},
        "fluke_83v": {600e-6: (0.4, 4), 6000e-6: (0.4, 2), 0.06: (0.4, 4), 0.4: (0.4, 2), 6.0: (0.4, 4),
                      10.0: (0.4, 2)}}
_ACA = {"fluke_87v": (1.0, 2), "fluke_83v": (1.2, 2)}            # 45 Hz to 2 kHz, every range
# the fraction of range from which the 87V's AC readings are valid (review R-E4a M1): the Users Manual's footnote 2 to
# its AC current table (80 Series V Users Manual, May 2004 Rev. 1 8/04, sha256 e85a96fd4f299767…): «AC conversions for
# Model 87 are ac coupled, true rms responding, and valid from 3 % to 100 % of range, except 400 mA range (5 % to 100 %
# of range) and 10 A range (15 % to 100 % or range).» (the AC volts table's footnote: «valid from 3 % to 100 % of
# range»); the 83V specifies its readings below 200 counts by its own footnote, so it has none. [error in earlier]
# (R-E4a M1) 3 % was applied on every range.
_AC_VALID = {"fluke_87v": {"V": 0.03, "A": 0.03, ("A", 0.4): 0.05, ("A", 10.0): 0.15}}
_OHM = {"fluke_87v": {600.0: (0.2, 2), 6e3: (0.2, 1), 60e3: (0.2, 1), 600e3: (0.6, 1), 6e6: (0.6, 1),
                      50e6: (1.0, 3)},
        "fluke_83v": {600.0: (0.4, 2), 6e3: (0.4, 1), 60e3: (0.4, 1), 600e3: (0.7, 1), 6e6: (0.7, 1),
                      50e6: (1.0, 3)}}
# AC voltage: bands (f_lo, f_hi, {range: (%, counts)}) in the order of the table; the first band containing f is used.
# The 87V's from the 80 Series V Calibration Manual Supplement (PN 2102915, Issue 4, 11/08, Change #3: «replace Table
# 2», a table with every cell bordered): 45–65 Hz 600 mV ±(0.7 % + 4), 6 V to 1000 V ±(0.7 % + 2); 30 Hz–1 kHz
# ±(1.0 % + 4) on all five ranges; 1–5 kHz ±(2.0 % + 4) on 600 mV, 6 V and 60 V, on 600 V the same with «[3] Frequency
# range: 1 kHz to 2.5 kHz», 1000 V «unspecified»; 5–20 kHz ±(2.0 % + 20) on 600 mV, 6 V and 60 V, «unspecified» on
# 600 V and 1000 V; the band's footnote «[1] Below 10 % of range, add 12 counts.» (``_ACV_LOW``). The Users Manual's
# bordered Table 10 (2004) agrees. [error in earlier] (EX4 E-M4) the table was read from the unbordered Detailed
# Specifications (2005), where the 60 V row's cells are not marked: the 60 V range ended at 2.5 kHz here, the 1000 V
# range had no accuracy at 45 Hz–1 kHz, and «add 6 counts» below 10 % of range was applied at every frequency.
_ACV = {
    "fluke_87v": [(45.0, 65.0, {0.6: (0.7, 4), 6.0: (0.7, 2), 60.0: (0.7, 2), 600.0: (0.7, 2), 1000.0: (0.7, 2)}),
                  (30.0, 1000.0, {0.6: (1.0, 4), 6.0: (1.0, 4), 60.0: (1.0, 4), 600.0: (1.0, 4), 1000.0: (1.0, 4)}),
                  (1000.0, 2500.0, {0.6: (2.0, 4), 6.0: (2.0, 4), 60.0: (2.0, 4), 600.0: (2.0, 4)}),
                  (2500.0, 5000.0, {0.6: (2.0, 4), 6.0: (2.0, 4), 60.0: (2.0, 4)}),
                  (5000.0, 20000.0, {0.6: (2.0, 20), 6.0: (2.0, 20), 60.0: (2.0, 20)})],
    "fluke_83v": [(50.0, 60.0, {0.6: (0.5, 4), 6.0: (0.5, 2), 60.0: (0.5, 2), 600.0: (0.5, 2), 1000.0: (0.5, 2)}),
                  (30.0, 1000.0, {0.6: (1.0, 4), 6.0: (1.0, 4), 60.0: (1.0, 4), 600.0: (1.0, 4), 1000.0: (1.0, 4)}),
                  (1000.0, 2500.0, {0.6: (2.0, 4), 6.0: (2.0, 4), 60.0: (2.0, 4), 600.0: (2.0, 4)}),
                  (2500.0, 5000.0, {0.6: (2.0, 4), 6.0: (2.0, 4), 60.0: (2.0, 4)})],
}
# the counts added below 10 % of range, per meter: (the band it applies in, counts); the 87V's footnote [1] stands on
# the 5–20 kHz column only (12 counts in the Users Manual and the Calibration Supplement; the 2005 Detailed
# Specifications print 6: the later documents are used)
_ACV_LOW = {"fluke_87v": ((5000.0, 20000.0), 12)}
# the frequency span in which a range's AC volts or amperes are specified (for the «no specified accuracy» note)
_ACA_BAND = (45.0, 2000.0)
# resolution per range: volts (600.0 mV … 1000 V) and amperes (600.0 µA … 10.00 A; 6.000 A and 6.000 V share 0.001)
_RES = {0.6: 1e-4, 6.0: 1e-3, 60.0: 1e-2, 600.0: 0.1, 1000.0: 1.0,
        600e-6: 1e-7, 6000e-6: 1e-6, 0.06: 1e-5, 0.4: 1e-4, 10.0: 1e-2}
_OHM_RES = {600.0: 0.1, 6e3: 1.0, 60e3: 10.0, 600e3: 100.0, 6e6: 1e3, 50e6: 1e4}
_OHM_ISC = {600.0: 1e-3, 6e3: 100e-6, 60e3: 10e-6, 600e3: 1e-6, 6e6: 1e-6, 50e6: 0.5e-6}

INSTRUMENTS = {
    "fluke_87v": {
        "kind": "multimeter", "conversion": "true_rms",
        "title": T("Digital multimeter Fluke 87V (true-rms)"),
        "values": T("voltage input 10 MΩ in parallel with < 100 pF; burden 100 µV/µA, 1.8 mV/mA (60 and 400 mA "
                    "ranges), 0.03 V/A (6 and 10 A); fuses 0.44 A (mA/µA input) and 11 A (A input), 1000 V FAST; "
                    "6000 counts, 4 updates a second; DC volts ±(0.05 % + 1) (600 mV: ±(0.1 % + 1)); AC volts "
                    "true-rms, ac-coupled, ±(0.7 % + 2) at 45–65 Hz (600 mV: + 4), valid from 3 % to 100 % of "
                    "range, crest factor up to 3 at full scale; non-sinusoidal: add −(2 % Rdg + 2 % full scale); "
                    "ohms: open-circuit test voltage < 7.3 V, short-circuit current 1 mA on 600 Ω; response 100 ms "
                    "to 80 % (DC), 120 ms (AC); Peak MIN MAX records extremes lasting longer than 250 µs, ±100 "
                    "counts"),
        "basis": _FLUKE_BASIS,
        "data": {"R_in": 10e6, "C_in": 100e-12, "counts": 6000, "updates_per_s": 4.0,
                 "burden": {"uA": 100.0, "mA": 1.8, "A": 0.03}, "fuse": {"uA": "dmm_b_44_100", "mA": "dmm_b_44_100",
                                                                       "A": "dmm_b_11a"},
                 "response_80": {"dc": 0.100, "ac": 0.120}, "ohm_v_oc": 7.3, "crest_full_scale": 3.0,
                 "peak": 250e-6, "return": "floating"},
    },
    "fluke_83v": {
        "kind": "multimeter", "conversion": "average",
        "title": T("Digital multimeter Fluke 83V (average responding, rms indicating)"),
        "values": T("as the 87V in the circuit (10 MΩ ∥ < 100 pF; 1.8 mV/mA, 0.03 V/A, 100 µV/µA; fuses 0.44 A and "
                    "11 A); AC conversion ac-coupled and calibrated to the rms value of a sine wave input; AC volts "
                    "±(0.5 % + 2) at 50–60 Hz (600 mV: + 4), below 200 counts add 10; DC volts ±(0.1 % + 1); "
                    "response 100 ms to 80 %"),
        "basis": _FLUKE_BASIS,
        "data": {"R_in": 10e6, "C_in": 100e-12, "counts": 6000, "updates_per_s": 4.0,
                 "burden": {"uA": 100.0, "mA": 1.8, "A": 0.03}, "fuse": {"uA": "dmm_b_44_100", "mA": "dmm_b_44_100",
                                                                       "A": "dmm_b_11a"},
                 "response_80": {"dc": 0.100, "ac": 0.100}, "ohm_v_oc": 7.3, "crest_full_scale": 3.0,
                 "peak": None, "return": "floating"},
    },
    "fuse_dmm_b_44_100": {
        "kind": "fuse", "curve": "dmm_b_44_100",
        "title": T("Fuse Bussmann DMM-B-44/100 (0.44 A, 1000 V, fast-acting)"),
        "values": T("total clearing at 2.296 A in 10 ms, 1.851 A in 0.1 s, 1.547 A in 1 s, 1.387 A in 10 s, 1.266 A "
                    "in 100 s; the curve ends at 293 s and 1.235 A (no clearing time given below 1.235 A)"),
        "basis": _FUSE_BASIS,
    },
    "fuse_dmm_b_11a": {
        "kind": "fuse", "curve": "dmm_b_11a",
        "title": T("Fuse Bussmann DMM-B-11A (11 A, 1000 V, fast-acting)"),
        "values": T("total clearing at 159.2 A in 10 ms, 103.3 A in 0.1 s, 70.43 A in 1 s, 43.54 A in 10 s, 25.71 A "
                    "in 100 s; the curve ends at 243 s and 21.06 A (no clearing time given below 21.06 A)"),
        "basis": _FUSE_BASIS,
    },
    "tek_tds2002b": {
        "kind": "oscilloscope",
        "title": T("Oscilloscope Tektronix TDS2002B"),
        "values": T("input 1 MΩ ± 2 % in parallel with 20 pF ± 3 pF; 60 MHz bandwidth (20 MHz limit selectable; "
                    "6 MHz with a 1X probe); rise time < 5.8 ns; 1.0 GS/s, 2500 points per record; 8 bits; 2 mV to "
                    "5 V per division; DC gain accuracy ±3 %; AC coupling's lower limit ≤ 10 Hz at the BNC, ≤ 1 Hz "
                    "with a 10X passive probe"),
        "basis": _TEK_BASIS,
        "data": {"R_in": 1e6, "C_in": 20e-12, "bandwidth": 60e6, "bw_limit": 20e6, "bandwidth_1x": 6e6,
                 "rise": 5.8e-9, "fs_max": 1e9, "record": 2500, "hdiv": 10, "dc_gain": 0.03,
                 "f_low_ac": {"bnc": 10.0, "x10": 1.0}, "volts_div": (2e-3, 5.0), "return": "earth"},
    },
    "tek_p2220": {
        "kind": "probe",
        "title": T("Passive probe Tektronix P2220 (1X/10X)"),
        "values": T("10X: 10 MΩ and 17.0 pF at the tip (the system with the scope), DC to 200 MHz, attenuation "
                    "10:1 ± 2 %; 1X: 1 MΩ and 110 pF, DC to 6 MHz; compensation range 15 to 25 pF"),
        "basis": _TEK_BASIS,
        "data": {10: {"R": 10e6, "C": 17.0e-12, "bandwidth": 200e6}, 1: {"R": 1e6, "C": 110e-12, "bandwidth": 6e6}},
    },
    # LD DIDACTIC 726 890 (AB3 S29, step E-MAG-B; its page ld-didactic.de, sha256 e07a8afe36a8d94b…): «Output: 1...32 V / 0...20
    # A, max. 640 W via 4 mm safety sockets (max 5 A on the front, 20 A on the rear)», «Residual ripple at full load: 5 mV»,
    # «Two 3-digit digital displays for electric current and voltage», constant voltage or constant current, 230 V, 2.6 kg. No
    # regulation and no error of the displays is printed. Assumed: those of a supply with the same printed output, ripple,
    # displays and mass, Manson HCS-3402 (HCS-3400 series data sheet, sha256 6c93388e452063c3…): voltage regulation «Load (10 -
    # 100% Load) 50mV», so 50 mV over 18 A (``load_span``), 2.8 mΩ; current regulation «Load (10 - 90% Rated Voltage) … 100mA»;
    # both meters «3 Digit LED Display ±(0.2% +3counts)»: from 10 A on a count of three digits is 0.1 A, so ±0.34 A at 20 A: a
    # current set by the display alone is known to 1.7 % there, which a bench must say (``LabSupply.display``); «Isolated ground».
    # That the two are one device is a hypothesis, printed by neither.
    "ld_726890": {
        "kind": "supply",
        "title": T("LD Didactic DC power supply 726 890, 1 to 32 V, 0 to 20 A"),
        "values": T("1 to 32 V at 0 to 20 A, 640 W; constant voltage or constant current; at most 5 A from the front "
                    "sockets, 20 A from the rear ones; ripple 5 mV at full load; two displays of 3 digits; not printed, "
                    "assumed from a supply of the same ratings: load regulation 50 mV, in constant current 100 mA, the "
                    "displays' error ±(0.2 % + 3 counts)"),
        "basis": ("LD Didactic, page of 726 890 (sha256 e07a8afe36a8d94b…, read 2026-12-26); Manson HCS-3400 series data sheet "
                  "(sha256 6c93388e452063c3…) for the assumed regulations and the displays' error"),
        "data": {"ranges": {"32V": (32.0, 20.0)}, "load_reg": (0.0, 0.05), "load_span": 0.9, "load_reg_assumed": True, "over": 0.0,
                 "V_min": 1.0, "I_front": 5.0, "ripple": {"32V": 5e-3}, "I_reg_assumed": 0.1,
                 "display": {"digits": 3, "shows": ("V", "A"), "error_assumed": (0.002, 3)}, "return": "floating"},
    },
    "agilent_e3610a": {
        "kind": "supply",
        "title": T("Laboratory supply Agilent E3610A"),
        "values": T("0 to 8 V at 0 to 3 A, or 0 to 15 V at 0 to 2 A; constant voltage with an adjustable current "
                    "limit (constant current); load regulation less than 0.01 % plus 2 mV from full load to no "
                    "load; recovery within 10 mV in less than 50 µs; settings to 5 % above the rating"),
        "basis": ("Agilent E3610A/E3611A/E3612A Operating and Service Manual, Specifications and Supplemental "
                  "Characteristics (sha256 42083c378705df7c…); Agilent E3600 Series data sheet (sha256 "
                  "3997bc9595288b2e…)"),
        "data": {"ranges": {"8V": (8.0, 3.0), "15V": (15.0, 2.0)}, "load_reg": (1e-4, 2e-3), "over": 0.05,
                 "return": "floating"},
    },
    "threeb_1003308": {
        "kind": "supply",
        "title": T("DC power supply 3B Scientific 1003308, 0 to 500 V"),
        "values": T("four floating outputs: 0 to 500 V at up to 50 mA (stability at full load 0.01 % ± 100 mV, ripple "
                    "20 mV), 0 to 50 V at up to 50 mA (0.1 % ± 30 mV, ripple 5 mV), 0 to 8 V at up to 3 A and 0 to 12 V at up "
                    "to 4 A (0.1 % ± 30 mV); short-circuit proof, a current limiter that cannot be set (50 mA, 50 mA, 3 A, "
                    "4 A); four pointer voltmeters to 500, 50, 8 and 12 V, class 2.5 on their dials (class 2 in the "
                    "technical data), a division 20, 2, 0.4 and 0.6 V"),
        "basis": ("3B Scientific, DC Power Supply 0 – 500 V, 1003307 (115 V) and 1003308 (230 V), instruction sheet 04/12 "
                  "ALF (3bscientific.com/product-manual/1003308_EN.pdf, sha256 fe43baa17b555560…, read 2026-12-25)"),
        "data": {"ranges": {"500V": (500.0, 0.05), "50V": (50.0, 0.05), "8V": (8.0, 3.0), "12V": (12.0, 4.0)},
                 "load_reg": {"500V": (1e-4, 0.1), "50V": (1e-3, 0.03), "8V": (1e-3, 0.03), "12V": (1e-3, 0.03)},
                 "over": 0.0, "limit": "fixed", "ripple": {"500V": 20e-3, "50V": 5e-3},
                 # the dials of Figs. 1 and 2 (p. 3, drawings: not in the sheet's extracted text): «CLASS 2.5», the scales'
                 # ends, five divisions between two numbers
                 "display": {"class": 2.5, "class_in_text": 2.0, "shows": ("V",),
                             "full": {"500V": 500.0, "50V": 50.0, "8V": 8.0, "12V": 12.0},
                             "division": {"500V": 20.0, "50V": 2.0, "8V": 0.4, "12V": 0.6}}, "return": "floating"},
    },
    "threeb_1003312": {
        "kind": "supply",
        "title": T("DC power supply 3B Scientific 1003312, 0 to 20 V, 0 to 5 A"),
        "values": T("0 to 20 V at 0 to 5 A, 100 W; constant voltage with an adjustable current limit, or constant "
                    "current; stability at full load 0.01 % + 5 mV and 0.2 % + 5 mA; ripple 1 mV, 3 mA; two displays of "
                    "3 digits"),
        "basis": ("3B Scientific, DC Power Supply 0 – 20 V, 0 – 5 A, 1003311 (115 V) and 1003312 (230 V), instruction sheet "
                  "08/22 HJB (3bscientific.com/product-manual/1003312_EN.pdf, sha256 6b709d5fd68bcffb…, read "
                  "2026-12-25)"),
        "data": {"ranges": {"20V": (20.0, 5.0)}, "load_reg": (1e-4, 5e-3), "current_reg": (2e-3, 5e-3), "over": 0.0,
                 "ripple": {"20V": 1e-3}, "display": {"digits": 3, "shows": ("V", "A")}, "return": "floating"},
    },
    "block_vc_10_1_9": {
        "kind": "transformer",
        "title": T("Safety isolating transformer Block VC 10/1/9 (230 V to 9 V, 10 VA)"),
        "values": T("rated output 9 V at 10 VA (1.11 A); no-load voltage about 1.25 times the rated; no-load loss "
                    "1.60 W typical (the product page: 1.8 W); efficiency 74.0 %; short-circuit voltage uk 24 %; not "
                    "short-circuit proof; 50–60 Hz"),
        "basis": ("Block VC 10/1/9 data sheet (block.eu, sha256 6ca989197117fbab…); product page block.eu/en_EN/"
                  "productversion/vc-1019 (uk, output current; read 2026-11-29)"),
        "data": {"V_N": 9.0, "S_N": 10.0, "eta": 0.74, "P0": 1.60, "uk": 0.24, "noload_factor": 1.25,
                 # winding capacitance: no value of this transformer is published; Hagerman's measured small 50/60 Hz
                 # transformer of the same size (12.6 V AC, 1 A) as the class's typical value (EX3 E-D2; see
                 # school_ac_supply): «a secondary leakage inductance of 0.133mH and an inter-winding capacitance of
                 # 550pF» (J. Hagerman, «Calculating Optimum Snubbers», Hagerman Technology, 12 December 1994;
                 # sha256 38e2b37a891bce80…)
                 "C_w": 550e-12, "C_w_basis": "typical (Hagerman 1994, a 12.6 V AC 1 A transformer)",
                 "return": "floating"},
    },
    "tek_afg1022": {
        "kind": "generator",
        "title": T("Function generator Tektronix AFG1022"),
        "values": T("output impedance 50 Ω typical; the displayed amplitude is for the selected load setting (50 Ω, "
                    "1 Ω to 10 kΩ, or High Z); 1 mVp-p to 10 Vp-p into 50 Ω; amplitude accuracy ±(1 % of setting "
                    "+ 1 mVp-p); square-wave rise and fall time < 12 ns typical"),
        "basis": "Tektronix AFG1000 Series data sheet 75W-60160-3 (24 Feb 2022, sha256 873a74d054c964b1…)",
        "data": {"r_out": 50.0, "vpp_max_50": 10.0, "rise": 12e-9, "return": "earth"},
    },
    "mitutoyo_103_137": {
        "kind": "micrometer",
        "title": T("Outside micrometer Mitutoyo 103-137 (0 to 25 mm, graduation 0.01 mm)"),
        "values": T("range 0 - 25 mm; graduation 0.01 mm; maximum permissible error ±2 µm (J MPE, JIS B 7502: 2016 "
                    "after ISO 3611: 2010); measuring force 5 - 10 N with the ratchet stop; flatness 0.6 µm; "
                    "parallelism 2 µm; carbide-tipped measuring faces"),
        "basis": ("Mitutoyo, Outside Micrometers Series 103, data sheet (Micrometer 02, the copy "
                  "Mitutoyo_Series-103-Outside-Micrometers_DataSheet_0925.pdf of TestEquity, created 2024-09-27, "
                  "sha256 1485a8a7851f25a5…), the metric table «With ratchet stop», row 103-137"),
        "data": {"range": (0.0, 25e-3), "graduation": 0.01e-3, "mpe": 2e-6, "force": (5.0, 10.0),
                 "flatness": 0.6e-6, "parallelism": 2e-6},
    },
}

# Where an instrument's return (its COM, the generator's output shell, the probe's reference lead) is connected:
# "earth" — to the mains protective earth through the power cord; "floating" — to nothing outside the bench. Each as
# its document prints it (downloaded and searched 2026-12-07, EX4 E-M4):
RETURNS = {
    "tek_afg1022": ("earth", "Tektronix AFG1000 Series data sheet 75W-60160-3 (sha256 873a74d054c964b1…), row «Isolation»: «No "
                             "floating ground, signal ground connected to chassis ground»; AFG1022 Quick Start User "
                             "Manual 077-1097-00 (sha256 93dcb94252ed8cd0…): the power cord's «other end into a "
                             "properly grounded power outlet». (Not the AFG3000's floating outputs: a different "
                             "series.)"),
    "tek_tds2002b": ("earth", "TDS1000B and TDS2000B User Manual 071-1817-02 (sha256 136ee7c8fc292e98…): «This "
                              "product is grounded through the grounding conductor of the power cord.», «Connect the "
                              "probe reference lead to earth ground only.», «Class 1 – grounded "
                              "product.», «… you can use to take ground-referenced measurements.»; the P2220's row «Maximum "
                              "Voltage Between the Reference Lead and Earth Ground»: «30 V»"),
    "ld_726890": ("floating", "LD Didactic 726 890 (sha256 e07a8afe36a8d94b…): safety sockets and «external voltage-proof»: that the "
                              "output floats is inferred from these, not quoted (Manson's HCS-3402, of the same ratings, "
                              "prints «Isolated ground»)"),
    "agilent_e3610a": ("floating", "E3610A/E3611A/E3612A Operating and Service Manual (sha256 42083c378705df7c…): "
                                   "«The output of the supply is isolated from earth ground. Either output terminal "
                                   "may be grounded or the output can be floated up to 240 volts off ground.»"),
    "threeb_1003308": ("floating", "3B Scientific 1003308, instruction sheet 04/12 (sha256 fe43baa17b555560…): «The DC "
                                   "voltages are stabilized and regulated, floating and galvanically isolated from one "
                                   "another, short circuit proof …» (a separate earthing socket)"),
    "threeb_1003312": ("floating", "3B Scientific 1003312, instruction sheet 08/22 (sha256 6b709d5fd68bcffb…): «Caution: "
                                   "the low-voltage output of the power supply is not surge-proof if exposed to "
                                   "external voltages of more than 100 V with respect to earth.» and an «Earthing "
                                   "socket» beside the output: that the output floats is inferred from these, not "
                                   "quoted"),
    "fluke_87v": ("floating", "80 Series V Users Manual: «Battery Type: 9 V zinc, NEDA 1604 or 6F22 or 006P» (a "
                              "battery-powered meter, no earth connection)"),
    "fluke_83v": ("floating", "80 Series V Users Manual: «Battery Type: 9 V zinc, NEDA 1604 or 6F22 or 006P»"),
    "block_vc_10_1_9": ("floating", "its catalogue title «Safety isolating transformer» (EX3); its "
                                    "secondary's isolation from the mains and the earth is inferred from that type, "
                                    "not quoted"),
}


# ------------------------------------------------------------------------------------------------------------------
# the multimeter

@dataclass
class Reading:
    """What a multimeter shows: ``value`` (its conversion of the signal, unrounded), ``shown`` (rounded to the range's
    resolution; None when the display reads OL), ``text``, ``unit``, ``range`` (full scale), ``resolution``, the
    manual's accuracy as ``err_low``/``err_high`` (the reading may lie that far below/above the true conversion; None
    where the manual leaves it unspecified) and ``flags`` ("overload", "below_valid_fraction", "unspecified",
    "crest_factor", "non_sinusoidal", "above_rating")."""

    value: float
    shown: float | None
    text: str
    unit: str
    range: float
    resolution: float
    err_low: float | None
    err_high: float | None
    flags: tuple = field(default_factory=tuple)


def _fmt(x, res):
    nd = max(0, -int(math.floor(math.log10(res) + 1e-9)))
    return f"{x:.{nd}f}"


class Multimeter:
    """A Fluke 87V or 83V (``INSTRUMENTS``): its elements for each function and its readings. Terminal "a" of each
    element is the red lead (V or the current input), "b" is COM; a reading is positive when "a" is positive or the
    current enters at "a"."""

    def __init__(self, key: str = "fluke_87v"):
        if key not in INSTRUMENTS or INSTRUMENTS[key]["kind"] != "multimeter":
            raise _bad(T("unknown multimeter {key}", key=str(key)))
        self.key = key
        self.spec = INSTRUMENTS[key]
        self.d = self.spec["data"]

    # --- in the circuit
    def voltmeter(self, name, a, b, *, capacitance: bool = True) -> list:
        """The voltage input: 10 MΩ in parallel with 100 pF (the manual's bound «< 100 pF»), for DC and AC."""
        out = [K.Resistor(f"{name}", a, b, self.d["R_in"])]
        if capacitance:
            out.append(K.Capacitor(f"{name}.C", a, b, self.d["C_in"]))
        return out

    def ammeter(self, name, a, b, *, terminal: str = "mA") -> list:
        """A current input ("uA", "mA" or "A"): its typical burden as a series resistance in its fuse."""
        if terminal not in self.d["burden"]:
            raise _bad(T("a current input is uA, mA or A, not {t}", t=str(terminal)))
        return [TimeCurrentFuse(name, a, b, r=self.d["burden"][terminal], curve=self.d["fuse"][terminal])]

    def ohmmeter(self, name, a, b, *, range: float = 600.0) -> list:
        """The ohms function on a range: a source of the range's typical short-circuit current with the open-circuit
        test voltage (< 7.3 V, the bound used) as its compliance (a voltage source with that current limit)."""
        rng = self._ohm_range(range)
        return [K.VSource(name, a, b, K.DC(self.d["ohm_v_oc"]), r_out=0.0, i_limit=_OHM_ISC[rng])]

    # --- ranges
    @staticmethod
    def _ohm_range(r):
        r = float(r)
        if r not in _OHM_ISC:
            raise _bad(T("unknown ohms range {r:.6g}", r=r))
        return r

    def _ranges(self, quantity, terminal):
        if quantity == "V":
            return [0.6, 6.0, 60.0, 600.0, 1000.0]
        if quantity == "A":
            return {"uA": [600e-6, 6000e-6], "mA": [0.06, 0.4], "A": [6.0, 10.0]}[terminal]
        if quantity == "ohm":
            return sorted(_OHM_ISC)
        raise _bad(T("a quantity is V, A or ohm, not {q}", q=str(quantity)))

    def _res(self, quantity, rng):
        if quantity == "ohm":
            return _OHM_RES[rng]
        return _RES[rng]

    def _pick(self, quantity, terminal, value, range):
        ranges = self._ranges(quantity, terminal)
        if range == "auto":
            for rng in ranges:
                if abs(value) < self.d["counts"] * self._res(quantity, rng):
                    return rng
            return ranges[-1]
        rng = float(range)
        if rng not in ranges:
            raise _bad(T("range {r:.6g} is not one of this function's ranges", r=rng))
        return rng

    def _reading(self, value, quantity, rng, spec, flags, unit, extra=None):
        res = self._res(quantity, rng)
        counts = round(abs(value) / res)
        flags = list(flags)
        if counts > self.d["counts"]:
            flags.append("overload")
            return Reading(value, None, "OL", unit, rng, res, None, None, tuple(flags))
        nd = max(0, -int(math.floor(math.log10(res) + 1e-9)))
        shown = math.copysign(round(counts * res, nd), value) if counts else 0.0
        if abs(value) > rng * (1 + 1e-12):
            flags.append("above_rating")
        if spec is None:
            flags.append("unspecified")
            lo = hi = None
        else:
            pct, cnt = spec
            e = abs(value) * pct / 100.0 + cnt * res
            lo = hi = e
            if extra is not None:
                lo += extra
        return Reading(value, shown, _fmt(shown, res), unit, rng, res, lo, hi, tuple(flags))

    # --- readings
    def response_tau(self, mode: str = "dc") -> float:
        """The display's time constant: one pole that reaches 80 % of a step in the printed nominal response."""
        return self.d["response_80"][mode] / math.log(5.0)

    def read_dc(self, t, y, *, at: float | None = None, quantity: str = "V", terminal: str = "mA",
                range="auto", response: bool = True, y0: float | None = None) -> Reading:
        """The DC reading of the signal y(t) (a voltage between the leads or the current through the ammeter) at
        the moment ``at`` (default the last time): the display's one-pole response from y0 (default y(t₀)) when
        ``response``, else the value itself; the range (``"auto"``: the smallest that holds the value in 6000
        counts) and the manual's accuracy."""
        t = np.asarray(t, float)
        y = np.asarray(y, float)
        at = float(t[-1]) if at is None else float(at)
        if not (t[0] <= at <= t[-1]):
            raise _bad(T("the moment {at:.6g} s lies outside the signal", at=at))
        if response and at > t[0]:
            tt, yy = (t, y) if at == t[-1] else _clip(t, y, t[0], at)
            v = float(first_order(tt, yy, self.response_tau("dc"), y0)[-1])
        elif response:
            v = float(y[0]) if y0 is None else float(y0)
        else:
            v = float(np.interp(at, t, y))
        if quantity == "V":
            rng = self._pick("V", None, v, range)
            return self._reading(v, "V", rng, _DCV[self.key][rng], (), "V")
        if quantity == "A":
            rng = self._pick("A", terminal, v, range)
            return self._reading(v, "A", rng, _DCA[self.key][rng], (), "A")
        raise _bad(T("a quantity is V, A or ohm, not {q}", q=str(quantity)))

    def read_peak(self, t, y, t0: float, t1: float, *, quantity: str = "A", terminal: str = "mA",
                  range="auto") -> tuple:
        """The 87V's Peak MIN MAX over [t0, t1]: the extremes of the signal lasting at least 250 µs, taken as the
        largest and smallest mean of y over any 250 µs interval inside the window (the detector's own shape is not
        printed); accuracy ±100 counts (+ 100 above 6000 counts). Returns (Reading of the maximum, Reading of the
        minimum)."""
        if self.d.get("peak") is None:
            raise _bad(T("this meter has no peak recording"))
        w = self.d["peak"]
        tt, yy = _clip(t, y, t0, t1)
        if t1 - t0 < w:
            raise _bad(T("the window is shorter than the peak detector's {w:.3g} s", w=w))
        cum = np.concatenate(([0.0], np.cumsum(np.diff(tt) * (yy[:-1] + yy[1:]) / 2.0)))
        grid = np.unique(np.concatenate((tt[tt <= t1 - w], tt[tt >= t0 + w] - w)))

        def integral(x):                                    # ∫ from t0 to x of the piecewise-linear signal
            k = np.clip(np.searchsorted(tt, x, side="right") - 1, 0, tt.size - 2)
            h = x - tt[k]
            s = (yy[k + 1] - yy[k]) / np.where(tt[k + 1] > tt[k], tt[k + 1] - tt[k], 1.0)
            return cum[k] + h * (yy[k] + 0.5 * s * h)

        means = (integral(grid + w) - integral(grid)) / w
        out = []
        for v in (float(np.max(means)), float(np.min(means))):
            q = "V" if quantity == "V" else "A"
            rng = self._pick(q, terminal if q == "A" else None, v, range)
            res = self._res(q, rng)
            cnt = 100 + (100 if abs(v) / res > self.d["counts"] else 0)
            out.append(self._reading(v, q, rng, (0.0, cnt), ("peak",), q))
        return tuple(out)

    def convert_ac(self, t, y, t0: float, t1: float) -> float:
        """The meter's AC conversion over [t0, t1] (a whole number of periods): ac-coupled true rms (87V) or the
        ac-coupled rectified mean × π/(2√2) (83V)."""
        s = window_stats(t, y, t0, t1)
        return s["ac_rms"] if self.spec["conversion"] == "true_rms" else AVG_TO_RMS * s["mean_abs_ac"]

    def valid_fraction(self, quantity: str, rng: float) -> float | None:
        """The fraction of a range from which the manual specifies an AC reading (the 87V: 3 %, its 400 mA range 5 %,
        its 10 A range 15 %; None where no such limit is printed)."""
        v = _AC_VALID.get(self.key)
        if v is None:
            return None
        return v.get((quantity, float(rng)), v.get(quantity))

    def read_ac(self, t, y, t0: float, t1: float, *, frequency: float, quantity: str = "V", terminal: str = "mA",
                range="auto") -> Reading:
        """The AC reading over the window [t0, t1] (whole periods, the steady display) of a signal of the frequency
        ``frequency`` (Hz; required: the accuracy depends on it, and the window's length is not the signal's period —
        [error in earlier] (R-E4a M3) it defaulted to 1/(t1 − t0), so five 50 Hz periods were read as 10 Hz): the
        conversion, the range, the accuracy of the band containing the frequency, the crest-factor limit (peak up to 3
        times full scale), the «non-sinusoidal» addition when the waveform's form factor is not a sine's, the lower
        limit of the specification (``valid_fraction``). Where the manual gives no accuracy — a frequency outside the
        range's bands (flag "outside_band"), or an 87V reading below its range's valid fraction (flag
        "below_valid_fraction") — the reading carries no error (``err_low``/``err_high`` None, flag "unspecified") and
        ``note`` says why: no error is invented."""
        if frequency is None or not float(frequency) > 0:
            raise _bad(T("an AC reading needs the signal's frequency in Hz (the accuracy depends on it), not {f}",
                         f=str(frequency)))
        s = window_stats(t, y, t0, t1)
        v = s["ac_rms"] if self.spec["conversion"] == "true_rms" else AVG_TO_RMS * s["mean_abs_ac"]
        f = float(frequency)
        flags = []
        band = None
        if quantity == "V":
            rng = self._pick("V", None, v, range)
            spec = None
            for lo, hi, table in _ACV[self.key]:
                if lo <= f <= hi:
                    spec = table.get(rng)
                    band = (lo, hi)
                    break
        elif quantity == "A":
            rng = self._pick("A", terminal, v, range)
            spec = _ACA[self.key] if _ACA_BAND[0] <= f <= _ACA_BAND[1] else None
        else:
            raise _bad(T("a quantity is V, A or ohm, not {q}", q=str(quantity)))
        res = self._res(quantity, rng)
        if spec is None:
            flags.append("outside_band")                        # the manual gives no accuracy at this frequency
        else:
            pct, cnt = spec
            low = _ACV_LOW.get(self.key)
            if quantity == "V" and low is not None and band == low[0] and abs(v) < 0.1 * rng:
                cnt += low[1]                                   # «[1] Below 10 % of range, add 12 counts.»
            if self.key == "fluke_83v" and abs(v) / res < 200:
                cnt += 10                                       # «Below a reading of 200 counts, add 10 counts»
            spec = (pct, cnt)
        frac = self.valid_fraction(quantity, rng)
        if frac is not None and abs(v) < frac * rng:
            # ``_AC_VALID``: below the range's valid fraction the 87V's manual gives no accuracy (the 83V's own footnote
            # specifies its readings below 200 counts, so its accuracy is kept there). [error in earlier] (EX4 E-M4)
            # the 87V's accuracy was given below 3 % of range; (R-E4a M1) 3 % on its 400 mA and 10 A ranges too.
            flags.append("below_valid_fraction")
            spec = None
        if s["peak_ac"] > self.d["crest_full_scale"] * rng:
            flags.append("crest_factor")
        extra = None
        if s["ac_rms"] > 0 and s["mean_abs_ac"] > 0 and abs(s["ac_rms"] / (AVG_TO_RMS * s["mean_abs_ac"]) - 1.0) > 1e-3:
            flags.append("non_sinusoidal")
            extra = 0.02 * abs(v) + 0.02 * rng                 # «add -(2 % Rdg + 2 % full scale) typical»
        return self._reading(v, quantity, rng, spec, flags, "V" if quantity == "V" else "A", extra)

    def read_ohms(self, v_ab: float, i: float, *, range: float = 600.0) -> Reading:
        """The resistance the ohms function shows: the voltage between its leads over its test current (``i`` the
        current out of its red lead into the circuit), on the range whose source was in the circuit."""
        rng = self._ohm_range(range)
        r = math.inf if i == 0 else float(v_ab) / float(i)
        if not math.isfinite(r) or r < 0:
            return Reading(r, None, "OL", "Ω", rng, _OHM_RES[rng], None, None, ("overload",))
        return self._reading(r, "ohm", rng, _OHM[self.key][rng], (), "Ω")

    def ac_span(self, quantity: str, rng: float) -> tuple | None:
        """(f_lo, f_hi) in Hz over which the manual specifies the AC accuracy of a range (the union of its bands:
        the 87V's 6 V range 30 Hz to 20 kHz, its 600 V range 30 Hz to 2.5 kHz; amperes 45 Hz to 2 kHz), None when no
        band specifies the range."""
        if quantity == "A":
            return _ACA_BAND
        if quantity != "V":
            raise _bad(T("a quantity is V, A or ohm, not {q}", q=str(quantity)))
        spans = [(lo, hi) for lo, hi, table in _ACV[self.key] if float(rng) in table]
        return (min(s[0] for s in spans), max(s[1] for s in spans)) if spans else None

    def note(self, r: Reading, frequency: float | None = None):
        """The reason a reading has no stated accuracy, for a bench's ``meas_note`` (None when it has one or reads
        «OL», which the display itself says): «no specified accuracy» below an 87V's AC range's valid fraction
        (``valid_fraction``), or at a frequency (``frequency``, Hz) outside the range's specified span (``ac_span``)."""
        if "unspecified" not in r.flags or "overload" in r.flags:
            return None
        if "outside_band" in r.flags:
            q = "V" if r.unit == "V" else "A"
            span = self.ac_span(q, r.range)
            if span is None:
                return T("no specified accuracy: the manual gives none for this AC range at any frequency")
            if frequency is None:
                return T("no specified accuracy: the frequency lies outside {lo:.4g} Hz to {hi:.4g} Hz, where the "
                         "manual specifies this AC range", lo=span[0], hi=span[1])
            return T("no specified accuracy: {f:.4g} Hz lies outside {lo:.4g} Hz to {hi:.4g} Hz, where the manual "
                     "specifies this AC range", f=float(frequency), lo=span[0], hi=span[1])
        if "below_valid_fraction" in r.flags:
            q = "V" if r.unit == "V" else "A"
            return T("no specified accuracy: the reading is below {p:.3g} % of its range (the manual specifies this "
                     "AC range from {p:.3g} % to 100 % of range)", p=100.0 * self.valid_fraction(q, r.range))
        return T("no specified accuracy")


# ------------------------------------------------------------------------------------------------------------------
# the meters' placements as parts of a bench (EX4 design §2.4)

class MeterPart:
    """One multimeter placed on a bench: an **ammeter** (a current input, ``terminal`` "uA", "mA" or "A": its burden
    resistance in its fuse, ``Multimeter.ammeter``) or a **voltmeter** (its voltage input, 10 MΩ, with its < 100 pF when
    ``capacitance``, ``Multimeter.voltmeter``) between the nodes ``a`` (the red lead) and ``b`` (COM). Where it is placed
    is the bench's: an ammeter in series in a branch reads the branch's current, across an element it shorts it; a
    voltmeter across an element reads its voltage, in series it passes almost nothing — the same part, the circuit
    decides. ``signal`` takes the quantity the meter sees from a run's results, ``reading`` what its display shows for
    a value. ``r`` is the resistance it puts between a and b (the burden or the input resistance)."""

    def __init__(self, meter: Multimeter, name: str, a: str, b: str, *, role: str, terminal: str = "mA",
                 capacitance: bool = False):
        if role not in ("ammeter", "voltmeter"):
            raise _bad(T("a meter's role is ammeter or voltmeter, not {r}", r=str(role)))
        if role == "ammeter" and terminal not in meter.d["burden"]:
            raise _bad(T("a current input is uA, mA or A, not {t}", t=str(terminal)))
        self.meter, self.name, self.a, self.b, self.role = meter, str(name), str(a), str(b), role
        self.terminal, self.capacitance = str(terminal), bool(capacitance)

    @property
    def quantity(self) -> str:
        return "A" if self.role == "ammeter" else "V"

    @property
    def r(self) -> float:
        return float(self.meter.d["burden"][self.terminal] if self.role == "ammeter" else self.meter.d["R_in"])

    def elements(self) -> list:
        if self.role == "ammeter":
            return self.meter.ammeter(self.name, self.a, self.b, terminal=self.terminal)
        return self.meter.voltmeter(self.name, self.a, self.b, capacitance=self.capacitance)

    def signal(self, v: dict, i: dict) -> np.ndarray:
        """What the meter measures from a run's node voltages ``v`` and element currents ``i`` (a chunk of
        ``Transient.advance`` or a whole run): the current into its red lead, or v_a − v_b (node "0" is 0 V)."""
        if self.role == "ammeter":
            x = np.asarray(i[self.name], float)
            return x.reshape(x.shape[0], -1)[:, 0] if x.ndim > 1 else x
        va = np.asarray(v[self.a], float)
        return va - (np.asarray(v[self.b], float) if self.b != "0" else 0.0)

    def reading(self, y: float, range="auto") -> Reading:
        """The display's reading of a settled value ``y`` (no response; the range, counts, «OL» and accuracy)."""
        y = float(y)
        return self.meter.read_dc([0.0, 1.0], [y, y], quantity=self.quantity, terminal=self.terminal,
                                  range=range, response=False)


def chain_nodes(first: str, last: str, n: int, prefix: str = "c") -> list:
    """The nodes of n parts in series from ``first`` to ``last``: [first, prefix1, …, prefix(n−1), last] for n ≥ 1
    (part k between nodes k and k + 1), [last] for n = 0 (the chain is empty: whatever leads into it meets ``last``)."""
    n = int(n)
    if n < 0:
        raise _bad(T("a chain has n ≥ 0 parts"))
    return [str(first)] + [f"{prefix}{k}" for k in range(1, n)] + [str(last)] if n else [str(last)]


def in_series(meter: Multimeter, chain: list, first: str, last: str, prefix: str = "c") -> tuple:
    """Meters in series between ``first`` and ``last`` in the given order: ``chain`` a list of (name, role, options)
    (options as ``MeterPart``'s keywords). Returns (the parts, the chain's nodes from ``chain_nodes``)."""
    nodes = chain_nodes(first, last, len(chain), prefix)
    parts = [MeterPart(meter, nm, nodes[k], nodes[k + 1], role=role, **dict(opts or {}))
             for k, (nm, role, opts) in enumerate(chain)]
    return parts, nodes


class Display:
    """A multimeter's display following its input through a run delivered in chunks: one pole of time constant
    ``tau`` (``Multimeter.response_tau``), exact on the piecewise-linear signal through the samples (``first_order``).
    The first chunk starts at its own first value (the meter was on long before); each later chunk continues from the
    previous chunk's last time, signal and display, so the result does not depend on how the run was cut."""

    def __init__(self, tau: float):
        if not (tau > 0 and math.isfinite(tau)):
            raise _bad(T("a time constant must be finite and positive"))
        self.tau = float(tau)
        self.y = np.zeros(0)
        self._t = None
        self._x = None

    def push(self, ts, sig) -> np.ndarray:
        """Feed a chunk (times ``ts``, the meter's signal ``sig``); returns the display at those times."""
        ts = np.asarray(ts, float)
        sig = np.asarray(sig, float)
        if ts.size == 0:
            return np.zeros(0)
        if self._t is None:
            y = first_order(ts, sig, self.tau)
        else:
            tt = np.concatenate(([self._t], ts))
            ss = np.concatenate(([self._x], sig))
            y = first_order(tt, ss, self.tau, y0=float(self.y[-1]))[1:]
        self.y = np.concatenate((self.y, y))
        self._t, self._x = float(ts[-1]), float(sig[-1])
        return y


# ------------------------------------------------------------------------------------------------------------------
# the oscilloscope and its probe

class Oscilloscope:
    """A Tektronix TDS2002B with P2220 probes (``INSTRUMENTS``)."""

    def __init__(self, key: str = "tek_tds2002b", probe: str = "tek_p2220"):
        if key not in INSTRUMENTS or INSTRUMENTS[key]["kind"] != "oscilloscope":
            raise _bad(T("unknown oscilloscope {key}", key=str(key)))
        if probe not in INSTRUMENTS or INSTRUMENTS[probe]["kind"] != "probe":
            raise _bad(T("unknown probe {key}", key=str(probe)))
        self.d = INSTRUMENTS[key]["data"]
        self.p = INSTRUMENTS[probe]["data"]

    def probe(self, name, tip, ground="0", *, attenuation: int = 10) -> list:
        """The probe at the tip as the circuit sees it (the system with the scope): 10X 10 MΩ ∥ 17.0 pF, 1X 1 MΩ ∥
        110 pF; attenuation 0 means the scope's BNC directly (1 MΩ ∥ 20 pF; a cable's capacitance not included)."""
        if attenuation == 0:
            R, C = self.d["R_in"], self.d["C_in"]
        elif attenuation in self.p:
            R, C = self.p[attenuation]["R"], self.p[attenuation]["C"]
        else:
            raise _bad(T("a probe's attenuation is 1 or 10 (0: the BNC), not {a}", a=str(attenuation)))
        return [K.Resistor(name, tip, ground, R), K.Capacitor(f"{name}.C", tip, ground, C)]

    def bandwidth(self, attenuation: int = 10, bw_limit: bool = False) -> float:
        """The system's −3 dB bandwidth: 60 MHz at the BNC or with the 10X probe, 6 MHz with the 1X probe; the
        20 MHz limit when selected."""
        bw = self.d["bandwidth_1x"] if attenuation == 1 else self.d["bandwidth"]
        return min(bw, self.d["bw_limit"]) if bw_limit else bw

    def sample_rate(self, s_div: float) -> float:
        """Samples per second at a time base: 2500 points over 10 divisions, at most 1 GS/s (the manual's table)."""
        if not (s_div > 0):
            raise _bad(T("a time base must be positive"))
        return min(self.d["record"] / (self.d["hdiv"] * s_div), self.d["fs_max"])

    def trace(self, t, v_tip, *, attenuation: int = 10, setting: int | None = None, coupling: str = "dc",
              bw_limit: bool = False, s_div: float | None = None, t_start: float | None = None,
              f_low: float | None = None) -> dict:
        """The displayed voltage for the computed tip voltage v_tip(t): the probe's attenuation undone by the scope's
        probe setting (``setting`` ≠ ``attenuation``: the trace is scaled by setting/attenuation), the bandwidth as
        one pole, AC coupling as one pole at ``f_low`` (default the printed bound: 10 Hz at the BNC, 1 Hz with the
        10X probe); the record of 2500 samples from ``t_start`` at the time base ``s_div`` (without ``s_div``, the
        display at the signal's own times). Returns t, v, bandwidth, sample_rate, gain_error (±3 %)."""
        t = np.asarray(t, float)
        v = np.asarray(v_tip, float)
        att = 1 if attenuation in (0, 1) else int(attenuation)
        setting = att if setting is None else int(setting)
        bw = self.bandwidth(attenuation, bw_limit)
        tb = 1.0 / (2.0 * math.pi * bw)
        y = first_order(t, v, tb)
        if coupling == "ac":
            fl = (self.d["f_low_ac"]["x10"] if attenuation == 10 else self.d["f_low_ac"]["bnc"]) if f_low is None \
                else float(f_low)
            th = 1.0 / (2.0 * math.pi * fl)
            if not th > tb:
                raise _bad(T("the AC coupling's corner must lie below the bandwidth"))
            # the high-pass after the low-pass, each exact on the piecewise-linear input: HP(LP x) = LP_b x −
            # LP_h(LP_b x), and LP_h LP_b = (τ_h LP_h − τ_b LP_b)/(τ_h − τ_b) (partial fractions)
            y = y - (th * first_order(t, v, th) - tb * y) / (th - tb)
        elif coupling != "dc":
            raise _bad(T("coupling is dc or ac, not {c}", c=str(coupling)))
        y = y * (setting / att)
        out = {"bandwidth": bw, "gain_error": self.d["dc_gain"]}
        if s_div is None:
            out.update(t=t, v=y, sample_rate=None)
            return out
        fs = self.sample_rate(s_div)
        t0 = float(t[0]) if t_start is None else float(t_start)
        ts = t0 + np.arange(self.d["record"]) / fs
        if ts[-1] > t[-1] * (1 + 1e-12) or t0 < t[0]:
            raise _bad(T("the record reaches beyond the computed signal"))
        out.update(t=ts, v=np.interp(ts, t, y), sample_rate=fs)
        return out


# ------------------------------------------------------------------------------------------------------------------
# the sources

class LabSupply:
    """A laboratory supply (``INSTRUMENTS``) on one of its ranges or outputs: the Agilent E3610A ("8V", 3 A, the default,
    or "15V", 2 A), 3B Scientific's 1003308 ("500V", "50V", "8V", "12V": four outputs isolated from one another, one object
    each) and 1003312 ("20V", 5 A), LD Didactic's 726 890 ("32V", 20 A). ``range``: None for a supply's only range (the E3610A: "8V")."""

    def __init__(self, key: str = "agilent_e3610a", range: str | None = None):
        if key not in INSTRUMENTS or INSTRUMENTS[key]["kind"] != "supply":
            raise _bad(T("unknown supply {key}", key=str(key)))
        d = INSTRUMENTS[key]["data"]
        if range is None and (key == "agilent_e3610a" or len(d["ranges"]) == 1):
            range = next(iter(d["ranges"]))
        if range is None:
            raise _bad(T("this supply has several outputs: name one of {names}", names=", ".join(d["ranges"])))
        if range not in d["ranges"]:
            raise _bad(T("unknown supply range {r}", r=str(range)))
        self.V_max, self.I_max = d["ranges"][range]
        self.d, self.key, self.range = d, key, range
        self.load_reg = d["load_reg"][range] if isinstance(d["load_reg"], dict) else d["load_reg"]

    @property
    def adjustable(self) -> bool:
        """Whether the current limit has a regulator."""
        return self.d.get("limit") != "fixed"

    def r_out(self, v_set: float) -> float:
        """The output resistance bounded by the load regulation: (0.01 % of the voltage + 2 mV; for 3B's supplies the
        printed «stability at full load») over the range's full current (the bound used as the value); ``load_span``: the
        part of the full current the regulation is printed for."""
        a, b = self.load_reg
        return (a * abs(v_set) + b) / (self.I_max * self.d.get("load_span", 1.0))

    def display(self, value: float, quantity: str = "V") -> dict:
        """What the supply's own meter shows of its output's ``value`` (V, or A with ``quantity`` = "A"): {"shown", "step"
        (the display's last digit, or a pointer scale's division), "error" (±, from the instrument's class; None where the
        sheet prints no accuracy and none is assumed)}. LD's 726 890 prints none either: its error is the ``error_assumed``
        of its data, a share of the value plus counts of the last digit (±0.34 A at 20 A). A pointer instrument's class is a percentage of its scale's end; its value is not
        rounded: how finely a division is read is the eye's part. The 1003312's sheet prints «2 x 3 digit LED» only: that its
        displays keep 0.1 V and 0.01 A over the whole range (one decimal point, set by the range's maximum) is an
        assumption."""
        show = self.d.get("display")
        if show is None:
            raise _bad(T("this supply's own display is not in the catalogue"))
        if quantity not in show["shows"]:
            raise _bad(T("this supply's own display does not show {q}", q=str(quantity)))
        if "class" in show:
            return {"shown": float(value), "step": show["division"][self.range],
                    "error": show["class"] / 100.0 * show["full"][self.range]}
        full = self.V_max if quantity == "V" else self.I_max
        k = show["digits"] - 1 - math.floor(math.log10(full))
        step, assumed = 10.0 ** -k, show.get("error_assumed")
        return {"shown": round(float(value), k), "step": step,
                "error": None if assumed is None else assumed[0] * abs(float(value)) + assumed[1] * step}

    def elements(self, name, plus, minus, *, v_set: float, i_limit: float | None = None, waveform=None) -> list:
        """The supply as an EMF ``v_set`` (or a waveform scaled to it, e.g. a ``Step`` for switching on) behind its
        output resistance, with the current limit ``i_limit`` (the constant-current crossover). A supply whose limiter
        cannot be set (the 1003308) limits at its output's printed maximum: ``i_limit`` None or that value."""
        if not self.adjustable:
            if i_limit is not None and float(i_limit) != self.I_max:
                raise _bad(T("this supply's current limit cannot be set: it limits at {i:.4g} A", i=self.I_max))
            i_limit = self.I_max
        if i_limit is None:
            raise _bad(T("this supply needs its current limit set"))
        over = 1.0 + self.d["over"]
        if not (0 <= v_set <= self.V_max * over):
            raise _bad(T("the supply's voltage {v:.4g} V is outside 0 to {m:.4g} V", v=float(v_set),
                         m=self.V_max * over))
        if v_set < self.d.get("V_min", 0.0):
            raise _bad(T("this supply cannot be set below {m:.4g} V", m=self.d["V_min"]))
        if not (0 < i_limit <= self.I_max * over):
            raise _bad(T("the supply's current limit {i:.4g} A is outside 0 to {m:.4g} A", i=float(i_limit),
                         m=self.I_max * over))
        w = K.DC(v_set) if waveform is None else waveform
        return [K.VSource(name, plus, minus, w, r_out=self.r_out(v_set), i_limit=float(i_limit))]


def transformer_equivalent(key: str = "block_vc_10_1_9", f: float = 50.0) -> dict:
    """A safety transformer's secondary as an EMF behind R_k + jX_k from its data sheet: the rated current
    I_N = S_N/V_N; the copper loss at the rated load P_cu = S_N/η − S_N − P₀ (η the efficiency at the rated load, P₀
    the no-load loss), R_k = P_cu/I_N²; the short-circuit voltage gives |Z_k| = u_k V₂₀/I_N (V₂₀ the no-load
    secondary voltage); the rated point on a resistive load, V₂₀² = (V_N + I_N R_k)² + (I_N X_k)², then gives
    V₂₀ = √((V_N² + 2 V_N I_N R_k)/(1 − u_k²)) and X_k. Returns V20, R_k, X_k, L_k, Z_k, I_N and the no-load factor
    V₂₀/V_N (to compare with the sheet's approximate one)."""
    if key not in INSTRUMENTS or INSTRUMENTS[key]["kind"] != "transformer":
        raise _bad(T("unknown transformer {key}", key=str(key)))
    d = INSTRUMENTS[key]["data"]
    V, S, eta, P0, uk = d["V_N"], d["S_N"], d["eta"], d["P0"], d["uk"]
    I = S / V
    Pcu = S / eta - S - P0
    R = Pcu / (I * I)
    V20 = math.sqrt((V * V + 2.0 * V * I * R) / (1.0 - uk * uk))
    Z = uk * V20 / I
    X = math.sqrt(Z * Z - R * R)
    return {"V20": V20, "R_k": R, "X_k": X, "L_k": X / (2.0 * math.pi * f), "Z_k": Z, "I_N": I, "P_cu": Pcu,
            "noload_factor": V20 / V, "noload_factor_sheet": d["noload_factor"], "f": f}


def transformer_t_equivalent(key: str = "block_vc_10_1_9", f: float = 50.0) -> dict:
    """The transformer as a T-network referred to its secondary, with the same Thevenin equivalent at f as
    ``transformer_equivalent`` (so V₂₀, the rated point and u_k are unchanged) and the core loss as a resistance
    R_fe = V₂₀²/P₀ (the no-load loss at the no-load voltage) between equal series halves Z = R + jωL: Z_th = Z +
    Z R_fe/(Z + R_fe) = Z_k gives Z² + (2R_fe − Z_k) Z − Z_k R_fe = 0 (the root with Re Z > 0), and the EMF
    E = V₂₀ (Z + R_fe)/R_fe (its magnitude and phase lead). The winding capacitance C_w across the terminals (a typical
    value, ``INSTRUMENTS[key]["data"]["C_w"]``). Returns R_half, L_half, R_fe, C_w, E_rms, E_phase_deg and the
    Thevenin check."""
    e = transformer_equivalent(key, f)
    d = INSTRUMENTS[key]["data"]
    Rfe = e["V20"] ** 2 / d["P0"]
    Zk = complex(e["R_k"], e["X_k"])
    bq = 2.0 * Rfe - Zk
    roots = [(-bq + sgn * np.sqrt(bq * bq + 4.0 * Zk * Rfe)) / 2.0 for sgn in (1.0, -1.0)]
    Z = complex([r for r in roots if r.real > 0][0])
    E = e["V20"] * (Z + Rfe) / Rfe
    w = 2.0 * math.pi * f
    zth = Z + Z * Rfe / (Z + Rfe)
    return {"R_half": Z.real, "L_half": Z.imag / w, "R_fe": Rfe, "C_w": d["C_w"], "E_rms": abs(E),
            "E_phase_deg": math.degrees(math.atan2(E.imag, E.real)), "Z_th": zth, "V20": e["V20"], "Z_k": Zk}


def school_ac_supply(name, a, b, *, key: str = "block_vc_10_1_9", f: float = 50.0, phase_deg: float = 0.0) -> list:
    """The school AC supply: the transformer's secondary between a and b as a T-network (``transformer_t_equivalent``):
    an EMF behind R and L (half the series impedance), the core-loss resistance R_fe to b at the midpoint "<name>.m",
    the other half to a, and the winding capacitance C_w from a to b. At f its Thevenin equivalent is that of
    ``transformer_equivalent`` (V₂₀ behind R_k + jX_k) with the open-circuit voltage at ``phase_deg``; above f the core
    loss and the winding capacitance damp the ringing of the leakage inductance with a rectifier's junction
    capacitance after the diode's recovery (without them, Q ≈ 10⁴ at 0.6 MHz; EX3 E-D2). Internal nodes "<name>.n",
    "<name>.m". [The core-loss resistance is the 50 Hz no-load loss taken as frequency-independent (classical eddy
    currents give a constant shunt resistance; the laminations' skin effect at hundreds of kHz is not modelled), the
    magnetising inductance (no no-load current printed) is left out, the leakage split equally between the windings.]"""
    t = transformer_t_equivalent(key, f)
    n, m = f"{name}.n", f"{name}.m"
    return [K.VSource(name, n, b, K.Sine(f, rms=t["E_rms"], phase_deg=phase_deg + t["E_phase_deg"]), r_out=t["R_half"]),
            K.Inductor(f"{name}.L1", n, m, t["L_half"]),
            K.Resistor(f"{name}.Rfe", m, b, t["R_fe"]),
            K.Inductor(f"{name}.L2", m, a, t["L_half"], dcr=t["R_half"]),
            K.Capacitor(f"{name}.Cw", a, b, t["C_w"])]


class _Scaled(K.Waveform):
    def __init__(self, w, k):
        self.w, self.k = K.as_waveform(w), float(k)

    def value(self, t, left=False):
        return self.k * self.w.value(t, left)

    def next_break(self, t):
        return self.w.next_break(t)

    def slope(self, t, h):
        return self.k * self.w.slope(t, h)


class FunctionGenerator:
    """A Tektronix AFG1022 (``INSTRUMENTS``)."""

    def __init__(self, key: str = "tek_afg1022"):
        if key not in INSTRUMENTS or INSTRUMENTS[key]["kind"] != "generator":
            raise _bad(T("unknown generator {key}", key=str(key)))
        self.d = INSTRUMENTS[key]["data"]

    def emf_factor(self, load_setting) -> float:
        """EMF / displayed amplitude: (R_set + 50 Ω)/R_set for a load setting R_set in ohms, 1 for "highz"."""
        if load_setting == "highz":
            return 1.0
        r = float(load_setting)
        if not (1.0 <= r <= 10e3):
            raise _bad(T("a load setting is 1 Ω to 10 kΩ or highz, not {r:.6g}", r=r))
        return (r + self.d["r_out"]) / r

    def elements(self, name, out, ground="0", *, waveform, load_setting=50.0) -> list:
        """The output: the waveform as displayed (its amplitude for ``load_setting``) times ``emf_factor`` behind
        50 Ω."""
        return [K.VSource(name, out, ground, _Scaled(waveform, self.emf_factor(load_setting)),
                          r_out=self.d["r_out"])]


# ------------------------------------------------------------------------------------------------------------------
# the bench's earth (EX4 design §2.4): the returns that the mains protective earth joins

def return_kind(key: str) -> str:
    """"earth" when the instrument's return is tied to the mains protective earth, "floating" when it is not
    (``RETURNS``, each from its document)."""
    if key not in RETURNS:
        raise _bad(T("unknown instrument {key}", key=str(key)))
    return RETURNS[key][0]


def earth_bonds(name: str, returns: dict, *, r, inductance=0.0, earth: str = "pe") -> list:
    """The protective earth as part of the circuit: for each instrument of ``returns`` ({instrument key: the node its
    return is clipped to}, e.g. {"tek_afg1022": "0", "tek_tds2002b": "n"}) whose return is earthed (``return_kind``),
    a path of resistance ``r`` (Ω; a number, or {key: Ω}) and ``inductance`` (H; the same forms) from that node to the
    earth node ``earth`` — the return lead, the instrument's chassis bond and its power cord's protective conductor to
    the outlets' common earth. Two earthed returns on different nodes so join those nodes through the earth: a
    probe's reference clip on a node other than the generator's return shorts whatever lies between them. Floating
    instruments add nothing. The path's values are the bench's (no document gives them); with them the earth current
    is computed like any other. ``returns`` may also be a list of (key, node) pairs, for one instrument's several
    returns (the two probes' reference leads of one oscilloscope); its paths are named "<name>.<index>.<key>"."""
    pairs = list(returns.items()) if isinstance(returns, dict) else [tuple(x) for x in returns]
    out = []
    for j, (key, node) in enumerate(pairs):
        if return_kind(key) != "earth":
            continue
        rk = float(r[key] if isinstance(r, dict) else r)
        lk = float(inductance[key] if isinstance(inductance, dict) else inductance)
        if not (rk > 0 and math.isfinite(rk)) or not (lk >= 0 and math.isfinite(lk)):
            raise _bad(T("an earth path needs a finite resistance > 0 and an inductance ≥ 0"))
        nm = f"{name}.{key}" if isinstance(returns, dict) else f"{name}.{j}.{key}"
        out.append(K.Inductor(nm, str(node), earth, lk, dcr=rk) if lk > 0 else K.Resistor(nm, str(node), earth, rk))
    return out


# ------------------------------------------------------------------------------------------------------------------
# the micrometer (AQA required practical 5: the wire's diameter)

class Micrometer:
    """An outside micrometer (``INSTRUMENTS``, the Mitutoyo 103-137): the reading of a diameter to the nearest
    graduation (0.01 mm; reading between the lines by eye is the student's, not modelled). The reading's band is the
    maximum permissible error of the indication (±2 µm, J MPE of JIS B 7502 / ISO 3611) plus half a graduation (the
    rounding to the line read), ±7 µm, the worst-case sum of two bounded errors, so the true diameter always lies inside
    it. [error in earlier] (R-E4a M2) The band was the MPE alone: a true 0.3549 mm read «0.35 mm ± 0.002 mm», 2.9 µm
    outside. The numbers of a
    ``Reading`` are in metres, its ``text`` in millimetres as the thimble reads (``unit`` "mm"). [The wire's elastic
    flattening under the 5–10 N ratchet force and the temperature of the frame and the wire are not modelled.]"""

    def __init__(self, key: str = "mitutoyo_103_137"):
        if key not in INSTRUMENTS or INSTRUMENTS[key]["kind"] != "micrometer":
            raise _bad(T("unknown micrometer {key}", key=str(key)))
        self.key = key
        self.d = INSTRUMENTS[key]["data"]

    def read(self, diameter: float) -> Reading:
        """The micrometer's reading of a true diameter (m)."""
        x = float(diameter)
        lo, hi = self.d["range"]
        if not (lo <= x <= hi):
            raise _bad(T("a diameter of {d:.4g} mm lies outside the micrometer's {lo:.4g} to {hi:.4g} mm",
                         d=x * 1e3, lo=lo * 1e3, hi=hi * 1e3))
        g = self.d["graduation"]
        n = math.floor(x / g + 0.5)
        shown = n * g
        e = self.d["mpe"] + 0.5 * g          # the indication's MPE plus the rounding to the graduation (R-E4a M2)
        return Reading(x, shown, _fmt(n * g * 1e3, g * 1e3), "mm", hi, g, e, e, ())
