# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Real passive parts of the school benches from their makers' data (EX4 design §2.3, §2.5; step E-D4, 2026-12-07):
a power metal film resistor (Vishay PR02), metallised polyester film capacitors (WIMA MKS 4) and slide rheostats
(PHYWE 06110-03 … 06118-03; 3B Scientific 1003066).

**A part and an individual.** A data sheet does not describe one part: it bounds every part of its type (a tolerance,
a temperature coefficient of either sign, a maximum dissipation factor, a minimum insulation resistance). A part here
is therefore an *individual*: its nominal (marked) values, the band the sheet allows, and where in that band this one
lies (``deviation`` in [−1, 1] of the tolerance, the TCR, …). The world decides: it passes the individual's values, or
a ``seed`` from which they are drawn uniformly over the band (a stated choice: the sheets print bounds, not
distributions), and states which. ``band()`` gives the sheet's bounds, ``describe()`` the individual.

**The resistor** (``PR02``). R(T) = R₂₀·(1 + α·(T − 20 °C)) with T the film's hot-spot temperature T = T_a + R_th·P
(the sheet's straight hot-spot curve, 75 K/W with copper leads); R₂₀ = R_nom·(1 + u·tol). The steady state at a
given current or voltage in closed form (``steady``; linear in R for a current, a quadratic for a voltage); the
same law as a circuit element (``SelfHeatedResistor``: quasi-static, i = v/R(v), for DC and slow changes — the
sheet prints no thermal time constant), which marks by events where a run leaves the sheet (hot spot, derated power,
voltage limit) and refuses where the sheet ends (the film at 250 °C; past a negative TCR's thermal runaway no
resistance exists), with ``check`` for a DC operating point; the derated power and the voltage limit (``limits``).
The whole film is taken at its hot-spot temperature: the film's mean is cooler, so the computed drift is an upper
bound. Long-term drift (the sheet's drift nomograms), the pulse load curves and the fusing behaviour are not
modelled.

**The capacitor** (``MKS4``). The sheet prints maxima of tan δ at 1, 10 and 100 kHz by capacitance class. A measured
tan δ is the dielectric's loss plus the series resistance's (electrodes and contacts) 2πf·C·R_s; R_s is read from
the sheet's own impedance curves (their minima at self-resonance, an upper bound) and subtracted (review R-E4a P3).
A lossy dielectric whose tan δ changes with frequency is, by Kramers and Kronig, also a capacitance that changes with
frequency, and in a transient it relaxes. The dielectric is therefore a Debye network: C∞ in parallel with series
R_k–C_k branches of relaxation times τ_k = R_k·C_k, with the non-negative ΔC_k fitted (NNLS) so that tan δ(f) =
C''/C' follows the dielectric's values (log–log between them) and C'(1 kHz) is the part's capacitance; below 1 kHz,
where the sheet prints nothing, the frequency law of polyester film itself (DuPont Teijin's Mylar, Table 1: tan δ
0.0025 at 50 Hz, 0.005 at 1 kHz, typical, 25 °C) continued down to 5 Hz (a stated extrapolation); and slow branches
of 1 s to 10⁴ s that carry the film's dielectric absorption, fitted to WIMA's printed 0.20–0.25 % by WIMA's own
method (``DA_DELTA``). The losses are the world's choice (``losses``): the sheet's bounds (maximum tan δ, minimum
insulation resistance; the default) or WIMA's typical general guides for the film. In parallel the insulation
resistance; in series R_s and, for AC only, the inductance from the sheet's self-resonance (its «general guide»
impedance curves, read from the vector drawing). Each branch is a circuit element (``elements``): the network is
passive and causal by construction, its complex impedance is the closed form ``impedance``. The capacitance's
dispersion that the losses imply (Kramers–Kronig, ``describe()["dispersion"]``): from 1 to 100 kHz C' falls 4.0 %
(0.1 µF, the sheet's bounds) or 2.3 % (typical; WIMA's capacitance guide: 2.4 %), from 1 kHz down to 50 Hz it rises
1.0–1.3 % (bounds) or 0.6 % (typical).

**The rheostat** (``Rheostat``). A uniformly wound constantan slide resistor: three terminals (the two ends a, b and
the wiper w), R_aw = x·R, R_wb = (1 − x)·R for the slider at x ∈ [0, 1]; each section an MNA branch with its own
current (so x = 0 or 1, a section of zero resistance, is exact); the rated current and the source's maximum current
(``check``). The number of turns is not printed (the slider is continuous here; a real one steps by a turn), nor the
wiper's contact resistance (zero here), nor a thermal resistance (no self-heating).

**Sources** (each downloaded 2026-12-07 with a generic client name; sha256 of the file read; every «…» was searched
in the text extracted from it, the glyphs µ, δ and ≤ that the extraction loses restored; Mylar's Table 1 is an
image, read from the page):

* Vishay BCcomponents, PR01, PR02, PR03 Power Metal Film Leaded Resistors, Document Number 28729, revision
  08-Jul-2025 (https://www.vishay.com/docs/28729/pr010203.pdf, sha256 1b65216400497850…).
* Vishay Dale, Standard Electronic Decade Value Tables, Document Number 31001, revision 04-Oct-06
  (https://www.vishay.com/docs/31001/dectable.pdf, sha256 4f95b883b667801c…): the E24 and E96 series.
* WIMA MKS 4, Metallized Polyester (PET) Capacitors, catalogue pages 40–45 and 131–135, edition 03.26
  (https://www.wima.de/wp-content/uploads/media/e_WIMA_MKS_4.pdf, sha256 26b7a4345799fcc0…).
* WIMA, «Typical Characteristics and Graphs of the Polyester (PET) Film» (https://www.wima.de/en/?p=6776, sha256
  aaef05cb9ab99826…, downloaded 2026-12-08, its graphs polyester3/4/5.png) and the knowledge base's «Basic technical
  data of capacitors» (the dielectric absorption's measuring method): ``WIMA_PET``.
* DuPont Teijin Films, «Mylar® - Electrical Properties» (a distributor's copy, 2023:
  https://converting-tasm.pl/wp-content/uploads/2024/01/info-mylar-a-electrical-properties_ekotech_2023.pdf, sha256
  92790f6f7a459f3f…), Table 1 (an image, read from the page).
* PHYWE, Operating instructions for the slide resistors of 10 Ω to 1000 Ω, 06110-03 / 1726
  (https://phywe-itemservice.s3.eu-central-1.amazonaws.com/sites/DMS-Phywe/PROD/de-DE/item/phy_operatingmanuals/06/
  06110-03/0611003e.pdf, sha256 e363911818ef16a6…).
* 3B Scientific, product page «Sliding Rheostat, 100 Ohm, 320 W», 1003066 [U17354] (sha256 of the copy read
  f0807bd448631630…).
* Isabellenhütte, ISOTAN data sheet (sha256 cd514615eb9817b8…): constantan's TCR per DIN 17471.
"""

from __future__ import annotations

import math

import numpy as np
from scipy.optimize import nnls

from lfphys.codes import coded
from lfphys.core.data_alloys import ISOTAN as _ISOTAN
from lfphys.i18n import T
from lfphys.theories.approx import circuits_elements as K

__all__ = ["E24", "E96", "e_series", "PR02", "PR02Resistor", "SelfHeatedResistor", "MKS4", "MKS4_PARTS",
           "MKS4Capacitor", "RHEOSTATS", "Rheostat", "PARTS"]

ABOUT = {
    "layer": "theories", "kind": "model",
    "title": T("Real passive parts: Vishay PR02 resistors, WIMA MKS 4 film capacitors, slide rheostats"),
    "statement": T("Each part an individual within its data sheet's bounds: a PR02 power metal film resistor with "
                   "its tolerance, a temperature coefficient of either sign up to 250 ppm/K at its hot-spot "
                   "temperature (75 K/W), its derating and voltage limit, refused where the sheet ends; an MKS 4 "
                   "polyester capacitor with the sheet's bounds or the maker's typical losses: a series resistance "
                   "and a Debye network fitted to the dielectric's dissipation factors (frequency-dependent "
                   "capacitance, dielectric relaxation and absorption), its insulation resistance and its "
                   "self-resonance inductance; a constantan slide rheostat with three terminals, its tolerance and "
                   "rated current."),
    "validity": T("the resistor: steady (quasi-static) self-heating, no thermal time constant (none printed), no "
                  "long-term drift, no pulse or fusing behaviour; the TCR tested only from −55 to 155 °C; the whole "
                  "film at its hot-spot temperature, so the self-heating drift is an upper bound (the film's mean is "
                  "cooler); a run is refused where the film reaches 250 °C; the capacitor: the losses the sheet's "
                  "bounds (maximum dissipation factors, minimum insulation resistance) or WIMA's typical general "
                  "guides for the film (the guide's 0.1 µF example taken for every capacitance), as the world "
                  "chooses; the series resistance an upper bound read from the sheet's impedance curves; below 1 "
                  "kHz the polyester film's typical frequency law, below 50 Hz an extrapolation; the dielectric "
                  "absorption fitted to one printed value with an assumed log-uniform spectrum from 1 s to 10⁴ s; "
                  "no dependence on temperature or humidity, the inductance read from a general guide; the "
                  "rheostat: uniform winding, a continuous slider, no contact resistance, no self-heating"),
    "basis": ["Vishay PR01, PR02, PR03 data sheet, Document Number 28729, rev. 08-Jul-2025",
              "Vishay Dale, Standard Electronic Decade Value Tables, Document Number 31001",
              "WIMA MKS 4 data sheet, edition 03.26",
              "DuPont Teijin Films, Mylar® - Electrical Properties, Table 1",
              T("WIMA: typical characteristics and graphs of the polyester film; knowledge base, the dielectric "
                "absorption's measuring method (MIL-C-19978)"),
              T("PHYWE operating instructions, slide resistors 06110-03 to 06118-03 (06110-03 / 1726)"),
              T("3B Scientific product page, sliding rheostat 100 Ω, 1003066"),
              T("Isabellenhütte ISOTAN data sheet (DIN 17471)"),
              "Debye, Polar Molecules (1929); Kramers–Kronig relations (the network is causal by construction)"],
    "conflicts": [T("PHYWE's operating instructions print «Do not exceed the maximum rated current (0.95 A)» "
                    "beside a table of 4 A to 0.4 A by resistance (1.25 A for 100 Ω, which 160 W gives): the "
                    "table is used and a current above 0.95 A is reported"),
                  T("the PR02's derating curve reaches zero at 200 °C while the sheet allows a hot-spot "
                    "temperature of 220 °C: both are reported, the curve sets the derated power"),
                  T("WIMA's insulation-resistance guide gives R_ins·C = 7.6·10⁴ s for the polyester film at 20 °C, "
                    "its table comparing dielectrics 10 000 MΩ·µF at 25 °C: the guide is used for the typical "
                    "individual")],
}


def _bad(msg, **kw):
    return coded(ValueError(msg), "device.bad_parameter", **kw)


def _rng(seed):
    return np.random.default_rng(seed)


# ------------------------------------------------------------------------------------------------------------------
# E series (Vishay Dale, Document Number 31001): «± 2 % and ± 5 % utilize the E24 Series, ± 1 % uses E96»; the values
# of one decade ×10 (E24) and ×100 (E96), as printed in its table

E24 = (10, 11, 12, 13, 15, 16, 18, 20, 22, 24, 27, 30, 33, 36, 39, 43, 47, 51, 56, 62, 68, 75, 82, 91)
E96 = (100, 102, 105, 107, 110, 113, 115, 118, 121, 124, 127, 130, 133, 137, 140, 143, 147, 150, 154, 158, 162, 165,
       169, 174, 178, 182, 187, 191, 196, 200, 205, 210, 215, 221, 226, 232, 237, 243, 249, 255, 261, 267, 274, 280,
       287, 294, 301, 309, 316, 324, 332, 340, 348, 357, 365, 374, 383, 392, 402, 412, 422, 432, 442, 453, 464, 475,
       487, 499, 511, 523, 536, 549, 562, 576, 590, 604, 619, 634, 649, 665, 681, 698, 715, 732, 750, 768, 787, 806,
       825, 845, 866, 887, 909, 931, 953, 976)


def e_series(value: float) -> set:
    """The E series ("E24", "E96") that contain the value (any decade), by its three-digit mantissa."""
    v = float(value)
    if not (v > 0.0 and math.isfinite(v)):
        return set()
    k = math.floor(math.log10(v)) - 2
    m = v / 10.0 ** k
    if m >= 999.5:                       # a value just below a power of ten by rounding
        m /= 10.0
    mi = round(m)
    if abs(m - mi) > 1e-6 * m:
        return set()
    out = set()
    if mi % 10 == 0 and mi // 10 in E24:
        out.add("E24")
    if mi in E96:
        out.add("E96")
    return out


# ------------------------------------------------------------------------------------------------------------------
# Vishay PR02 (Document Number 28729, rev. 08-Jul-2025). TECHNICAL SPECIFICATIONS, column «PR02 Cu-LEAD»: «Resistance
# range (1) … 0.33 Ω to 1 MΩ», «Resistance tolerance (2) … ± 1 %; ± 5 %», «Temperature coefficient … ± 250 ppm/K»,
# «Rated dissipation, P70 1Ω≤R … 2W», «R<1Ω … 1.2 W», «Thermal resistance (Rth) … 75 K/W», «Operating voltage, Umax.
# AC/DC … 500 V», «E-series E24, E96 (± 1 %); E24 (± 5 %)», «(2) 1 % tolerance is available for R -range from 1 Ω
# upwards»; «The maximum permissible hot-spot temperature is 205 °C for PR01, 220 °C for PR02 and 250 °C for PR03.»;
# «Applied maximum film temperature, ϑF max. 250 °C»; the test table: «Temperature coefficient At (20 / -55 / 20) °C
# and (20 / 155 / 20) °C ≤ ± 250 ppm/K»; «Endurance U = P 70 x R or U = Umax.» (at 70 °C; the root sign is drawn);
# «A climatic category LCT / UCT / 56 is applied, defined by the lower category temperature (LCT = -55 °C), the upper
# category temperature (UCT = 155 °C)». Read from the vector drawings (step E-D4): «Derating» — 100 % from −55.0 °C to
# 70 °C (the knee at 70.3 °C within the stroke, the dashed line at 70.0 °C), then a straight line to 0 at 200.0 °C;
# «PR02 Hot-spot temperature rise (ΔT) as a function of dissipated power», Ø 0.78 mm Cu-leads: a straight line from
# the origin to 149.09 K at 1.998 W (74.62 K/W, the printed R_th within 0.5 %).

PR02 = {
    "R_min": 0.33, "R_max": 1e6, "tolerances": (0.01, 0.05), "tcr": 250e-6, "P70": 2.0, "P70_below_1ohm": 1.2,
    "R_th": 75.0, "U_max": 500.0, "T_hot_spot_max": 220.0, "T_film_max": 250.0, "T_ref": 20.0,
    "tcr_tested": (-55.0, 155.0), "derating": ((-55.0, 1.0), (70.0, 1.0), (200.0, 0.0)),
    "hot_spot_curve_K_per_W": 74.62,
    "basis": "Vishay PR01, PR02, PR03, Document Number 28729, rev. 08-Jul-2025 (sha256 1b65216400497850…)",
}


def _derating(T_amb: float) -> float:
    (t0, _), (t1, _), (t2, _) = PR02["derating"]
    if T_amb < t0:
        raise coded(ValueError(T("the resistor's derating curve begins at {lo:.4g} °C, got {x:.4g} °C", lo=t0,
                                 x=float(T_amb))), "data.out_of_range")
    if T_amb <= t1:
        return 1.0
    return max(0.0, (t2 - T_amb) / (t2 - t1))


class PR02Resistor:
    """One Vishay PR02 resistor (copper leads): its marked value and tolerance, and this individual's deviation u
    (R₂₀ = R_nom·(1 + u·tol)) and temperature coefficient α (K⁻¹, within ±250 ppm/K). Values not given are drawn
    from ``seed`` uniformly over the band; with neither, the marked value and α = 0 (the band's middle)."""

    def __init__(self, R_nom: float, tolerance: float = 0.05, *, deviation: float | None = None,
                 tcr: float | None = None, seed=None):
        R = float(R_nom)
        if not (PR02["R_min"] <= R <= PR02["R_max"]):
            raise _bad(T("PR02: {r:.6g} Ω is outside its range 0.33 Ω to 1 MΩ", r=R))
        if tolerance not in PR02["tolerances"]:
            raise _bad(T("PR02: the tolerance is ±1 % or ±5 %, got {t:.4g}", t=float(tolerance)))
        series = e_series(R)
        if tolerance == 0.01 and (R < 1.0 or not series & {"E24", "E96"}):
            raise _bad(T("PR02 ±1 %: {r:.6g} Ω is not an E24 or E96 value of 1 Ω or more", r=R))
        if tolerance == 0.05 and "E24" not in series:
            raise _bad(T("PR02 ±5 %: {r:.6g} Ω is not an E24 value", r=R))
        rng = _rng(seed) if seed is not None else None
        if deviation is None:
            deviation = float(rng.uniform(-1.0, 1.0)) if rng is not None else 0.0
        if tcr is None:
            tcr = float(rng.uniform(-PR02["tcr"], PR02["tcr"])) if rng is not None else 0.0
        if not (-1.0 <= deviation <= 1.0):
            raise _bad(T("a part's deviation within its tolerance is in [−1, 1], got {x:.4g}", x=float(deviation)))
        if not (abs(tcr) <= PR02["tcr"] * (1 + 1e-12)):
            raise _bad(T("PR02: the temperature coefficient is within ±250 ppm/K, got {x:.4g} ppm/K",
                         x=float(tcr) * 1e6))
        self.R_nom, self.tolerance, self.deviation, self.tcr = R, float(tolerance), float(deviation), float(tcr)
        self.seed = seed
        self.R20 = R * (1.0 + self.deviation * self.tolerance)
        self.P70 = PR02["P70"] if R >= 1.0 else PR02["P70_below_1ohm"]
        self.R_th = PR02["R_th"]

    # --- the band and the individual
    def band(self) -> dict:
        """The sheet's bounds for this marked value: R at 20 °C and the TCR."""
        tol = self.tolerance
        return {"R20": (self.R_nom * (1 - tol), self.R_nom * (1 + tol)), "tcr": (-PR02["tcr"], PR02["tcr"])}

    def describe(self) -> dict:
        return {"part": "PR02", "R_nom": self.R_nom, "tolerance": self.tolerance, "deviation": self.deviation,
                "tcr": self.tcr, "R20": self.R20, "seed": self.seed, "band": self.band(), "P70": self.P70,
                "R_th": self.R_th, "U_max": PR02["U_max"], "basis": PR02["basis"],
                "title": T("Vishay PR02 {r:.4g} Ω ±{t:.4g} %", r=self.R_nom, t=self.tolerance * 100)}

    # --- the law
    def resistance(self, T_film: float) -> float:
        """R at the film's temperature (°C)."""
        T_f = float(T_film)
        if not (PR02["tcr_tested"][0] <= T_f <= PR02["T_film_max"]):
            raise coded(ValueError(T("PR02: a film temperature of {x:.4g} °C is outside −55 to 250 °C (the "
                                     "category's lower limit and the sheet's maximum film temperature)",
                                     x=T_f)), "data.out_of_range")
        return self.R20 * (1.0 + self.tcr * (T_f - PR02["T_ref"]))

    def hot_spot(self, P: float, T_amb: float = 20.0) -> float:
        return float(T_amb) + self.R_th * float(P)

    def steady(self, *, I: float | None = None, U: float | None = None, T_amb: float = 20.0) -> dict:
        """The steady state at a current I (A) or a voltage U (V) across the part: R = a/(1 − c·I²) or
        R = (a + √(a² + 4c·U²))/2 with a = R₂₀(1 + α(T_a − 20 °C)), c = α·R₂₀·R_th (closed forms of
        R = R₂₀(1 + α(T_a + R_th·P − 20 °C)) with P = I²R or U²/R). Flags: ``over_P`` (above the derated power),
        ``over_U`` (above the voltage limit), ``over_hot_spot`` (above 220 °C), ``tcr_extrapolated`` (the film
        above 155 °C, where the TCR is not tested)."""
        if (I is None) == (U is None):
            raise _bad(T("give either a current or a voltage"))
        a = self.R20 * (1.0 + self.tcr * (float(T_amb) - PR02["T_ref"]))
        c = self.tcr * self.R20 * self.R_th
        if I is not None:
            I = float(I)
            den = 1.0 - c * I * I
            R = a / den if den > 0 else math.inf
            P = I * I * R
            U_ = I * R
        else:
            U_ = float(U)
            disc = a * a + 4.0 * c * U_ * U_
            R = 0.5 * (a + math.sqrt(disc)) if disc >= 0 else math.inf
            P = U_ * U_ / R
            I = U_ / R
        T_f = self.hot_spot(P, T_amb) if math.isfinite(R) else math.inf
        if not (T_f <= PR02["T_film_max"]):
            raise coded(ValueError(T("PR02: the film would exceed its maximum of 250 °C ({p:.4g} W at {t:.4g} °C "
                                     "ambient)", p=float(P) if math.isfinite(P) else -1.0, t=float(T_amb))),
                        "data.out_of_range")
        lim = self.limits(T_amb)
        return {"R": R, "I": I, "U": U_, "P": P, "T_film": T_f, "over_P": P > lim["P_max"],
                "over_U": abs(U_) > lim["U_max"], "over_hot_spot": T_f > PR02["T_hot_spot_max"],
                "tcr_extrapolated": T_f > PR02["tcr_tested"][1]}

    def drift_band(self, P: float, T_amb: float = 20.0) -> tuple:
        """The range of R over the whole band (tolerance and TCR of either sign) with the film at T_a + R_th·P."""
        dT = self.hot_spot(P, T_amb) - PR02["T_ref"]
        tol, a = self.tolerance, PR02["tcr"]
        ends = [self.R_nom * (1 + s * tol) * (1 + t * a * dT) for s in (-1, 1) for t in (-1, 1)]
        return min(ends), max(ends)

    def limits(self, T_amb: float = 20.0) -> dict:
        """The derated power at the ambient temperature and the voltage limit min(√(P70·R), U_max)."""
        return {"P_max": self.P70 * _derating(T_amb), "U_max": min(math.sqrt(self.P70 * self.R_nom), PR02["U_max"]),
                "P70": self.P70}

    def element(self, name, a, b, T_film: float = 20.0) -> K.Resistor:
        """A fixed resistor of this individual at a film temperature (°C)."""
        return K.Resistor(name, a, b, self.resistance(T_film))

    def self_heated(self, name, a, b, T_amb: float = 20.0) -> "SelfHeatedResistor":
        return SelfHeatedResistor(name, a, b, self, T_amb)


class SelfHeatedResistor(K.Element):
    """A PR02 individual whose film is at its steady temperature for the voltage across it: i = v/R(v),
    R(v) = (a + √(a² + 4c·v²))/2 (``PR02Resistor.steady``). Quasi-static: for DC operating points and changes
    slower than the part's thermal time (not printed); for AC use the rms power's resistance.

    **Outside the sheet** (review R-E4a P1). The element computes only where the sheet's law holds, as ``steady``:

    * In a transient, four events mark where the run leaves the sheet (``EVENTS``; recorded, no restart; the flags
      ``flags`` stay set): ``over_hot_spot`` (the film above 220 °C), ``over_P`` (above the derated power at the
      ambient temperature), ``over_U`` (above the voltage limit min(√(P70·R), 500 V)) and ``film_max``, the film
      reaching the sheet's maximum of 250 °C, where R(T) ends: that event **refuses** the run (``data.out_of_range``, at
      the located time), as ``steady`` and ``resistance`` refuse.
    * A DC operating point carries no events: ``check(v)`` (the voltage across the element, from the solution) gives the
      same flags and refuses above 250 °C; a world calls it on its operating point.
    * With a negative TCR the quadratic has no root above v = a/(2√|c|), the thermal runaway (the film there at
      T_a + 1/(2|α|), about 2000 °C): no resistance exists. A Newton iterate past it gets the value at the runaway
      (R = a/2, so that the iteration can return); a solution past it is refused (``data.out_of_range``) wherever the
      solver evaluates a state without limiting (its reports, its steps' bookkeeping)."""

    linear = False
    #: the event functions, in this order (each ≥ 0 beyond its limit)
    EVENTS = ("over_hot_spot", "over_P", "over_U", "film_max")

    def __init__(self, name, a, b, part: PR02Resistor, T_amb: float = 20.0):
        super().__init__(name, a, b)
        self.part, self.T_amb = part, float(T_amb)
        self._a = part.R20 * (1.0 + part.tcr * (self.T_amb - PR02["T_ref"]))
        self._c = part.tcr * part.R20 * part.R_th
        lim = part.limits(self.T_amb)
        self._P_max, self._U_max = lim["P_max"], lim["U_max"]
        self.flags = {k: False for k in self.EVENTS}

    def v_runaway(self) -> float:
        """The voltage above which no steady film temperature exists (V): a/(2√|c|) for a negative TCR, else ∞."""
        return 0.5 * self._a / math.sqrt(-self._c) if self._c < 0 else math.inf

    def _iv(self, v: float, refuse: bool = True):
        """(i, di/dv) at the voltage v; past the runaway: refused, or (``refuse=False``, a Newton iterate) the value at
        the runaway's resistance a/2 with its conductance (no derivative exists there)."""
        a, c = self._a, self._c
        disc = a * a + 4.0 * c * v * v
        if disc <= 0.0:
            if refuse:
                raise coded(ValueError(T("PR02 {name}: at {v:.4g} V the film has no steady temperature (thermal "
                                         "runaway of a negative temperature coefficient, beyond {vr:.4g} V): no "
                                         "resistance",
                                         name=self.name, v=float(v), vr=self.v_runaway())), "data.out_of_range",
                            element=self.name)
            return 2.0 * v / a, 2.0 / a
        s = math.sqrt(disc)
        R = 0.5 * (a + s)
        dR = 2.0 * c * v / s
        return v / R, 1.0 / R - v * dR / (R * R)

    def state(self, v: float, refuse: bool = True) -> dict:
        """R, P and the film's temperature at the voltage v (closed form, ``_iv``'s law)."""
        i, _ = self._iv(float(v), refuse)
        R = float(v) / i if i != 0.0 else self._a
        P = float(v) * i
        return {"R": R, "P": P, "T_film": self.T_amb + self.part.R_th * P}

    def evaluate(self, x, t, ctx):
        i, g = self._iv(float(x[0] - x[1]), refuse=ctx is None or ctx.nolimit)
        return (np.zeros(2), np.array([i, -i]), np.zeros((2, 2)), np.array([[g, -g], [-g, g]]))

    def dissipated(self, x, t, left=False):
        v = float(x[0] - x[1])
        return self._iv(v)[0] * v

    # --- outside the sheet
    def events(self, x, t):
        v = float(x[0] - x[1])
        s = self.state(v, refuse=False)
        return (s["T_film"] - PR02["T_hot_spot_max"], s["P"] - self._P_max, abs(v) - self._U_max,
                s["T_film"] - PR02["T_film_max"])

    def fire(self, k, t):
        name = self.EVENTS[k]
        self.flags[name] = True
        if name == "film_max":
            raise coded(ValueError(T("PR02 {name}: the film reaches the sheet's maximum of 250 °C at t = {t:.6g} s; "
                                     "beyond it the sheet gives no resistance", name=self.name, t=float(t))),
                        "data.out_of_range", element=self.name, t=float(t))
        return {"kind": name, "restart": False}

    def check(self, v: float) -> dict:
        """The sheet's conditions at a DC operating point with the voltage v across the element: ``steady``'s dict
        (R, I, U, P, T_film, over_P, over_U, over_hot_spot, tcr_extrapolated); refused (``data.out_of_range``) with
        the film above 250 °C or past the runaway."""
        self.state(v)                       # the runaway's refusal, with this element's name
        return self.part.steady(U=float(v), T_amb=self.T_amb)


# ------------------------------------------------------------------------------------------------------------------
# WIMA MKS 4 (edition 03.26). «Capacitance tolerances: ± 20%, ± 10% ± 5%»; «Tolerance: 20 % =M 10 % =K 5 % =J»;
# «Insulation resistance at +20° C: Ur Utest C ≤ 0.33 µF 0.33 µF < C ≤ 220 µF 63 VDC 50 V 1 x 10⁴ MΩ 3000 sec (MΩ x
# µF)»; «Measuring time: 1 min.»; «Dissipation factors at + 20° C: tan δ at f C ≤ 0.1 µF 0.1 µF < C ≤ 1.0 µF C > 1.0
# µF 1 kHz 8 x 10-3 8 x 10-3 10 x 10-3 10 kHz 15 x 10-3 15 x 10-3 – 100 kHz 30 x 10-3 – –»; «Rated voltages: 63 VDC»;
# «63 VDC/40 VAC*», «* AC voltages: f ≤ 50 Hz; 1.4 x Urms + UDC ≤ Ur»; «Operating temperature range: –55° C to +125°
# C»; «A voltage derating factor of 1.25 % per K must be applied from +85° C for DC voltages and from +75° C for AC
# voltages.» The parts (63 VDC, the first size the table lists for each value): (part number, W, H, L, PCM in mm).
# «Impedance change with frequency (general guide).», read from the vector drawing (step E-D4): the series-resonance
# minimum of the largest capacitance drawn per pin spacing — PCM 7.5: 0.68 µF at 2.538 MHz, 0.0500 Ω (ESL 5.78 nH);
# PCM 10: 0.33 µF at 4.338 MHz, 0.0397 Ω (4.08 nH); PCM 15: 10 µF at 574 kHz, 0.0583 Ω (7.69 nH).

MKS4 = {
    "V_dc": 63.0, "V_ac": 40.0, "f_ac_rating": 50.0, "tolerances": {"M": 0.20, "K": 0.10, "J": 0.05},
    # tan δ maxima by class (C ≤ 0.1 µF, ≤ 1.0 µF, above) at 1, 10, 100 kHz
    "tan_delta": (((1e3, 8e-3), (1e4, 15e-3), (1e5, 30e-3)), ((1e3, 8e-3), (1e4, 15e-3)), ((1e3, 10e-3),)),
    "r_ins_small": 1e4 * 1e6, "r_ins_tau": 3000.0, "r_ins_C_split": 0.33e-6, "U_test": 50.0, "t_measure": 60.0,
    "T_range": (-55.0, 125.0),
    "esl": {7.5: 5.78e-9, 10.0: 4.08e-9, 15.0: 7.69e-9},
    "self_resonance": {7.5: (0.68e-6, 2.538e6, 0.0500), 10.0: (0.33e-6, 4.338e6, 0.0397),
                       15.0: (10e-6, 5.74e5, 0.0583)},
    "basis": "WIMA MKS 4, edition 03.26 (sha256 26b7a4345799fcc0…)",
}
MKS4_PARTS = {
    0.10e-6: ("MKS4C031002A", 2.5, 7.0, 10.0, 7.5), 0.15e-6: ("MKS4C031502A", 2.5, 7.0, 10.0, 7.5),
    0.22e-6: ("MKS4C032202B", 3.0, 8.5, 10.0, 7.5), 0.33e-6: ("MKS4C033302C", 4.0, 9.0, 10.0, 7.5),
    0.47e-6: ("MKS4C034702C", 4.0, 9.0, 10.0, 7.5), 0.68e-6: ("MKS4C036802E", 5.0, 10.5, 10.3, 7.5),
    1.0e-6: ("MKS4C041002E", 5.0, 10.5, 10.3, 7.5), 1.5e-6: ("MKS4C041502F", 5.7, 12.5, 10.3, 7.5),
    2.2e-6: ("MKS4C042203F", 5.0, 11.0, 13.0, 10.0), 3.3e-6: ("MKS4C043303G", 6.0, 12.0, 13.0, 10.0),
    4.7e-6: ("MKS4C044704D", 7.0, 14.0, 18.0, 15.0), 6.8e-6: ("MKS4C046804F", 8.0, 15.0, 18.0, 15.0),
    10e-6: ("MKS4C051004J", 9.0, 16.0, 18.0, 15.0),
}
#: DuPont Teijin Films, «Mylar® - Electrical Properties», Table 1 «Typical Electrical Properties of Mylar® Polyester
#: Film» (an image, read): «Dissipation Factor 25°C - 50Hz 0.0025», «25°C - 1KHz 0.005» (ASTM D150)
MYLAR_TAN_DELTA = ((50.0, 0.0025), (1e3, 0.005))
F_FIT_LO = 5.0          # the lowest frequency of the fit (Hz): below 50 Hz an extrapolation of the film's law

#: The series resistance (review R-E4a P3). The sheet's «Impedance change with frequency (general guide).» (p. 45),
#: read from the vector drawing by ``sources/explore_EX4_2026-12-07/ed4_wima_minima.py``: the series-resonance minima
#: (C, f_r in Hz, |Z|_min in Ω) of the curves whose capacitance the drawing names, per pin spacing. At f_r the
#: reactances cancel and |Z|_min is the series resistance plus the dielectric's share tan δ/(ω_r C) there (beyond
#: the sheet's frequencies; about a tenth if tan δ(f_r) ≈ 0.03), so |Z|_min is taken as R_s, an upper bound. Between two
#: drawn capacitances of a pin spacing R_s is interpolated log–log (it falls with C in every drawn pair); outside them
#: it is held at the nearer one's: an upper bound above the largest drawn, a lower bound below the only one of PCM 15.
MKS4_Z_MIN = {7.5: ((0.015e-6, 2.885e7, 0.1775), (0.68e-6, 2.538e6, 0.0500)),
              10.0: ((1.5e-9, 8.587e7, 0.3728), (0.33e-6, 4.338e6, 0.0397)),
              15.0: ((10e-6, 5.74e5, 0.0583),)}

#: WIMA's general guides for its polyester (PET) film (review R-E4a P2, P3): the page «Typical Characteristics and
#: Graphs of the Polyester (PET) Film» (https://www.wima.de/en/?p=6776, sha256 aaef05cb9ab99826…, 2026-12-08) and the
#: knowledge base's «Basic technical data of capacitors» (https://www.wima.de/en/service/knowledge-base/
#: basic-technical-data-of-capacitors/). The graphs are rasters, read by ``sources/explore_EX4_2026-12-07/
#: ed4_wima_pet_graphs.py`` (±1.5 px): «Dissipation factor change versus frequency. Example: MKS 4, 0.1µF/400VDC
#: (general guide)» (polyester4.png, sha256 7062d1e4db45…) as (f in Hz, tan δ); «Capacitance change versus frequency (general
#: guide)» (polyester5.png, fc8619b911de…), the full (metallized) line, as (f in Hz, ΔC/C against 1 kHz);
#: «Insulation resistance change versus temperature (general guide)» (polyester3.png, 8c8412a2a097…), the full line at
#: 20 °C, R_ins·C in s. The page: «Dielectric absorption in % at +23°C: 0.20 to 0.25»; the knowledge base: «The
#: standard MIL-C-19978 describes the measuring method of the dielectric absorption.», «The capacitor Cx is charged for
#: 15 minutes on a reference DC voltage, e.g. up to the rated DC voltage of the capacitor. The initial current surge may
#: not exceed 50 mA.», «… discharged over a resistance of 50 Ω. The discharging resistance is removed from the capacitor
#: after 10 sec.», «The "regained voltage" is measured after a period of 15 minutes with a high ohmic (Ri > 10000 MΩ)
#: millivoltmeter.», and that the effect «is largely independent of the capacitance of the capacitor and the thickness
#: of the dielectric».
WIMA_PET = {
    "tan_delta_guide": ((1e3, 44.1e-4), (2e3, 51.7e-4), (5e3, 61.9e-4), (1e4, 75.9e-4), (2e4, 94.7e-4),
                        (5e4, 123.7e-4), (1e5, 161.9e-4), (2e5, 212.5e-4), (3e5, 251.1e-4), (4e5, 297.5e-4)),
    "tan_delta_guide_C": 0.1e-6,
    "dC_guide": ((100.0, 0.32e-2), (200.0, 0.30e-2), (500.0, 0.20e-2), (1e3, 0.02e-2), (2e3, -0.21e-2),
                 (5e3, -0.57e-2), (1e4, -0.96e-2), (2e4, -1.31e-2), (5e4, -1.89e-2), (1e5, -2.40e-2)),
    "r_ins_tau_guide": 7.58e4,
    "absorption": (0.20e-2, 0.25e-2),
    "absorption_method": {"t_charge": 900.0, "I_surge": 0.05, "R_discharge": 50.0, "t_discharge": 10.0,
                          "t_open": 900.0, "R_meter": 1e10},
    "basis": "WIMA, «Typical Characteristics and Graphs of the Polyester (PET) Film» (wima.de/en/?p=6776, sha256 "
             "aaef05cb9ab99826…) and knowledge base «Basic technical data of capacitors» (MIL-C-19978's method)",
}
#: The guide's example is a 400 V part, not one of these 63 V parts; its own series resistance R_s,ex is not printed.
#: Its share 2πf·C·R_s,ex is taken as zero (the whole guide up to 100 kHz, where the dielectric fit ends, as the film's
#: dielectric loss). The second guide, the capacitance change, decides it only weakly (``ed4_typical_fit.txt``): over
#: the R_s,ex the tan δ guide's own slope above 300 kHz allows (0 to 0.074 Ω), the fitted network's C'(1 kHz) −
#: C'(100 kHz) goes from 2.26 % to 2.14 % (the guide: 2.42 %) and the rms deviation from the guide at 100 Hz–100 kHz
#: from 0.130 % to 0.151 % (its reading: ±0.05 %): zero agrees best. The two guides themselves differ by up to 0.21 %
#: (at 50 kHz, −1.68 % against −1.89 %; 0.19 % at 10 kHz): a general guide each, of different parts.
TYPICAL_R_S_EXAMPLE = 0.0

#: Dielectric absorption (review R-E4a P2): slow relaxation branches with time constants 1 s … 10⁴ s, two per decade,
#: each with the same ΔC = DA_DELTA·C(1 kHz) (a log-uniform spectrum of relaxation times: a frequency-independent loss
#: π·DA_DELTA/ln 10 = 9.5·10⁻⁴ below 0.1 Hz; ΣΔC 0.62 % of C). DA_DELTA is **fitted**: WIMA's method above (63 V,
#: charged 15 min, 50 Ω for 10 s, open 15 min), simulated in closed form (``MKS4Capacitor.absorption``) on the typical
#: 1 µF individual with a meter that does not load it (the method's «Ri > 10000 MΩ» is a lower bound), gives the middle
#: of WIMA's printed 0.20–0.25 % (``sources/explore_EX4_2026-12-07/ed4_absorption_fit.py``/``.txt``: 6.938·10⁻⁴; the
#: band's ends 6.16·10⁻⁴ and 7.71·10⁻⁴). One number fitted to one datum; the spectrum's shape (log-uniform, its ends)
#: is an assumption, stated. By the method as printed (a 10 GΩ meter across, which discharges a small part: 10 GΩ ×
#: 0.1 µF = 1000 s) the typical parts give 0.11 % (0.1 µF) to 0.22 % (10 µF), the sheet's bounds (minimum insulation
#: resistance) 0.06 % to 0.18 %.
DA_TAU = tuple(10.0 ** (k / 2) for k in range(9))
DA_DELTA = 6.938e-4


def _mks4_class(C: float) -> int:
    return 0 if C <= 0.1e-6 * (1 + 1e-9) else (1 if C <= 1.0e-6 * (1 + 1e-9) else 2)


def _key(C):
    for k in MKS4_PARTS:
        if abs(k - C) <= 1e-9 * k:
            return k
    return None


def mks4_series_resistance(C: float, pcm: float) -> float:
    """R_s (Ω) of an MKS 4 part of capacitance C (F) and pin spacing pcm (mm) from the sheet's impedance minima
    (``MKS4_Z_MIN``: log–log between two drawn capacitances, held outside them)."""
    pts = MKS4_Z_MIN[pcm]
    lc = [math.log(p[0]) for p in pts]
    lz = [math.log(p[2]) for p in pts]
    return float(math.exp(np.interp(math.log(C), lc, lz)))


class MKS4Capacitor:
    """One WIMA MKS 4 capacitor (63 VDC): its marked capacitance and tolerance code (M, K, J), this individual's
    deviation u (C(1 kHz) = C_nom·(1 + u·tol); drawn from ``seed`` when not given), and its losses, which the world
    chooses (``losses``):

    * ``"sheet"`` (the default): the sheet's bounds — its maxima of tan δ, its minimum insulation resistance (1 minute,
      20 °C) — the worst individual the sheet allows;
    * ``"typical"``: WIMA's general guides for the PET film — the tan δ of the guide's example (0.1 µF) as the
      film's dielectric loss for every capacitance, and R_ins·C = 7.58·10⁴ s.

    ``tan_delta_fraction`` scales the dielectric loss (in (0, 1]: an individual better than the choice), and
    ``r_ins_factor`` gives the insulation resistance as a multiple of the sheet's minimum (≥ 1; default 1 for "sheet",
    the guide's value for "typical"). The series resistance R_s (``mks4_series_resistance``), the inductance and the
    dielectric absorption (``DA_DELTA``) are the same for both."""

    def __init__(self, C_nom: float, tolerance: str = "M", *, losses: str = "sheet", deviation: float | None = None,
                 tan_delta_fraction: float = 1.0, r_ins_factor: float | None = None, seed=None):
        k = _key(float(C_nom))
        if k is None:
            raise _bad(T("WIMA MKS 4 63 VDC: no part of {c:.4g} µF in this catalogue", c=float(C_nom) * 1e6))
        if tolerance not in MKS4["tolerances"]:
            raise _bad(T("WIMA MKS 4: the tolerance code is M, K or J"))
        if losses not in ("sheet", "typical"):
            raise _bad(T("a capacitor's losses are the sheet's bounds (\"sheet\") or the maker's typical values "
                         "(\"typical\")"))
        if deviation is None:
            deviation = float(_rng(seed).uniform(-1.0, 1.0)) if seed is not None else 0.0
        if not (-1.0 <= deviation <= 1.0):
            raise _bad(T("a part's deviation within its tolerance is in [−1, 1], got {x:.4g}", x=float(deviation)))
        if not (0.0 < tan_delta_fraction <= 1.0):
            raise _bad(T("the dielectric loss's fraction of the chosen losses is in (0, 1], got {x:.4g}",
                         x=float(tan_delta_fraction)))
        self.C_nom, self.code, self.losses = k, tolerance, losses
        self.tolerance = MKS4["tolerances"][tolerance]
        self.part, self.W, self.H, self.L, self.pcm = MKS4_PARTS[k]
        r_min = MKS4["r_ins_small"] if k <= MKS4["r_ins_C_split"] * (1 + 1e-9) else MKS4["r_ins_tau"] / k
        if r_ins_factor is None:
            r_ins_factor = 1.0 if losses == "sheet" else WIMA_PET["r_ins_tau_guide"] / k / r_min
        if not (r_ins_factor >= 1.0 and math.isfinite(r_ins_factor)):
            raise _bad(T("the insulation resistance is at least the sheet's minimum (a factor ≥ 1), got {x:.4g}",
                         x=float(r_ins_factor)))
        self.deviation, self.tan_delta_fraction, self.r_ins_factor = float(deviation), float(tan_delta_fraction), \
            float(r_ins_factor)
        self.seed = seed
        self.C = k * (1.0 + self.deviation * self.tolerance)        # at 1 kHz
        self.cls = _mks4_class(k)
        self.r_ins_min = r_min
        self.r_ins = r_min * self.r_ins_factor
        self.esl = MKS4["esl"][self.pcm]
        self.R_s = mks4_series_resistance(k, self.pcm)
        f_hi = MKS4["tan_delta"][self.cls][-1][0] if losses == "sheet" else 1e5
        self.f_data = (MYLAR_TAN_DELTA[0][0], f_hi)                 # data-backed range
        self._fit()

    # --- the target and the fit
    def _dielectric_points(self):
        """(f, tan δ of the dielectric) at the source's frequencies: the printed total less the series resistance's
        share 2πf·C·R_s (the sheet: this part's; the guide: its example's, ``TYPICAL_R_S_EXAMPLE``)."""
        if self.losses == "sheet":
            pts, C, Rs = MKS4["tan_delta"][self.cls], self.C, self.R_s
        else:
            pts = [p for p in WIMA_PET["tan_delta_guide"] if p[0] <= self.f_data[1] * (1 + 1e-12)]
            C, Rs = WIMA_PET["tan_delta_guide_C"], TYPICAL_R_S_EXAMPLE
        out = [(f, td - 2 * math.pi * f * C * Rs) for f, td in pts]
        if any(d <= 0.0 for _, d in out):
            raise _bad(T("WIMA MKS 4: the series resistance alone exceeds the printed dissipation factor"))
        return out

    def dielectric_target(self, f) -> np.ndarray:
        """The dielectric's tan δ the network is fitted to: the source's values (``_dielectric_points``) log–log between
        its frequencies, below 1 kHz the Mylar film's 50 Hz–1 kHz power law scaled to the 1 kHz value; × the
        fraction."""
        f = np.atleast_1d(np.asarray(f, float))
        pts = self._dielectric_points()
        lf = np.log([p[0] for p in pts])
        lt = np.log([p[1] for p in pts])
        (f50, t50), (f1k, t1k) = MYLAR_TAN_DELTA
        s = math.log(t1k / t50) / math.log(f1k / f50)
        out = np.where(f < f1k, pts[0][1] * (f / f1k) ** s,
                       np.exp(np.interp(np.log(np.maximum(f, f1k)), lf, lt)) if len(pts) > 1 else pts[0][1])
        return out * self.tan_delta_fraction

    def tan_delta_target(self, f) -> np.ndarray:
        """The total tan δ (a bridge's series model) the part is made to have: the dielectric's + 2πf·C·R_s (at the
        sheet's frequencies with ``losses="sheet"`` and fraction 1: the sheet's maxima)."""
        f = np.atleast_1d(np.asarray(f, float))
        return self.dielectric_target(f) + 2 * math.pi * f * self.C * self.R_s

    def _fit(self):
        f_hi = self.f_data[1]
        f = np.logspace(math.log10(F_FIT_LO), math.log10(f_hi), int(40 * math.log10(f_hi / F_FIT_LO)) + 1)
        tau = 1.0 / (2 * math.pi * np.logspace(math.log10(F_FIT_LO) - 1.0, math.log10(f_hi) + 1.0,
                                               int(3 * (math.log10(f_hi / F_FIT_LO) + 2.0)) + 1))
        tda = np.asarray(DA_TAU, float)
        dda = np.full(tda.size, DA_DELTA)              # relative to C(1 kHz) = 1
        w = 2 * math.pi * f[:, None]

        def cols(tt):
            wt = w * tt[None, :]
            return 1.0 / (1.0 + wt * wt), wt / (1.0 + wt * wt)       # C', C'' per unit ΔC

        cp, cpp = cols(tau)
        cpd, cppd = cols(tda)
        tgt = self.dielectric_target(f)[:, None]
        A = np.hstack([-tgt, cpp - tgt * cp]) / tgt       # unknowns [C∞, ΔC_k], relative residual of C'' − tanδ·C'
        fixed = ((cppd - tgt * cpd) @ dda) / tgt[:, 0]    # the absorption branches' share (fixed)
        w1k = 2 * math.pi * 1e3
        row = np.concatenate([[1.0], 1.0 / (1.0 + (w1k * tau) ** 2)])
        row_da = float((1.0 / (1.0 + (w1k * tda) ** 2)) @ dda)
        A = np.vstack([A, 1e3 * row])
        b = np.concatenate([-fixed, [1e3 * (1.0 - row_da)]])
        x, _ = nnls(A, b, maxiter=50 * A.shape[1])
        scale = self.C / float(row @ x + row_da)
        x = x * scale
        keep = x[1:] > 1e-12 * self.C
        self.C_inf = float(x[0])
        self.dC = np.concatenate([x[1:][keep], dda * scale])
        self.tau = np.concatenate([tau[keep], tda])
        self.n_absorption = int(tda.size)
        self.fit_residual = float(np.max(np.abs(self.tan_delta(f) / self.dielectric_target(f) - 1.0)))

    # --- the closed forms
    def _cprime(self, f):
        w = 2 * math.pi * np.atleast_1d(np.asarray(f, float))[:, None]
        wt = w * self.tau[None, :]
        cp = self.C_inf + (self.dC / (1 + wt * wt)).sum(axis=1)
        cpp = (self.dC * wt / (1 + wt * wt)).sum(axis=1)
        return cp, cpp

    def capacitance(self, f) -> np.ndarray:
        """C'(f) of the dielectric network (F)."""
        return self._cprime(f)[0]

    def tan_delta(self, f, *, with_leakage: bool = False) -> np.ndarray:
        """C''/C' of the dielectric network; with the insulation resistance, + 1/(ωC'R_ins)."""
        f = np.atleast_1d(np.asarray(f, float))
        cp, cpp = self._cprime(f)
        td = cpp / cp
        return td + (1.0 / (2 * math.pi * f * cp * self.r_ins) if with_leakage else 0.0)

    def tan_delta_total(self, f, *, with_leakage: bool = False) -> np.ndarray:
        """Re Z/(−Im Z) of the part without its inductance: the dielectric's, the series resistance's (and the
        leakage's) — what a bridge's series model measures."""
        z = self.impedance(f, esl=False, leakage=with_leakage)
        return z.real / -z.imag

    def impedance(self, f, *, esl: bool = True, rs: bool = True, leakage: bool = True) -> np.ndarray:
        """The closed-form complex impedance: R_s + jωL_s + 1/(jω(C∞ + Σ ΔC_k/(1 + jωτ_k)) + 1/R_ins)."""
        f = np.atleast_1d(np.asarray(f, float))
        s = 2j * math.pi * f
        Y = s * self.C_inf + (s[:, None] * self.dC / (1 + s[:, None] * self.tau)).sum(axis=1) \
            + (1.0 / self.r_ins if leakage else 0.0)
        return 1.0 / Y + (s * self.esl if esl else 0.0) + (self.R_s if rs else 0.0)

    def esr(self, f) -> np.ndarray:
        """Re Z (Ω) at f: the series resistance and the dielectric loss as one equivalent series resistance in a
        sinusoidal steady state."""
        return np.real(self.impedance(f, esl=False))

    def absorption(self, U: float | None = None, **method) -> float:
        """The dielectric absorption (fraction) by WIMA's method (``WIMA_PET["absorption_method"]``, any item
        overridable): charged t_charge through U/I_surge from U (default the rated 63 V), discharged t_discharge
        through R_discharge, then open with R_meter across for t_open: the regained voltage over U. Closed form: the
        network's linear equations (with the insulation resistance) integrated exactly by matrix exponentials."""
        from scipy.linalg import expm
        m = {**WIMA_PET["absorption_method"], **method}
        U = MKS4["V_dc"] if U is None else float(U)
        Rk = self.tau / self.dC
        n = 1 + self.dC.size
        caps = np.concatenate([[self.C_inf], self.dC])

        def phase(G_ext, src, t, u):
            M = np.zeros((n + 1, n + 1))
            g = np.zeros((n, n))
            g[0, 0] = 1.0 / self.r_ins + G_ext
            for k, r in enumerate(Rk):
                g[0, 0] += 1.0 / r
                g[0, k + 1] = g[k + 1, 0] = -1.0 / r
                g[k + 1, k + 1] = 1.0 / r
            M[:n, :n] = -g / caps[:, None]
            M[0, n] = G_ext * src / caps[0]
            return (expm(M * t) @ np.append(u, 1.0))[:n]

        u = np.zeros(n)
        u = phase(m["I_surge"] / U, U, m["t_charge"], u)
        u = phase(1.0 / m["R_discharge"], 0.0, m["t_discharge"], u)
        u = phase(1.0 / m["R_meter"], 0.0, m["t_open"], u)
        return float(u[0] / U)

    # --- the circuit
    def elements(self, name, a, b, *, esl: bool = False, rs: bool = False) -> list:
        """The network as circuit elements: C∞ ∥ R_ins between m and b, each branch m —R_k— (name.d<k>) —ΔC_k— b;
        with ``rs`` the series resistance a —R_s— (and with ``esl`` then the inductance) before m (nodes name.s,
        name.m). Both are off by default: the inductance's reactance is below 10⁻⁴ of the capacitor's up to
        f = 0.01/(2π√(L_sC)) (a few kHz for these parts), R_s (0.04–0.18 Ω) matters only against a comparable outer
        resistance; each adds a stiff mode (R_s·C∞ below a microsecond, the MHz resonance) to a transient."""
        out = []
        m = a
        if rs:
            nxt = f"{name}.s" if esl else f"{name}.m"
            out.append(K.Resistor(f"{name}.Rs", a, nxt, self.R_s))
            m = nxt
        if esl:
            out.append(K.Inductor(f"{name}.L", m, f"{name}.m", self.esl))
            m = f"{name}.m"
        out.append(K.Capacitor(f"{name}.C", m, b, self.C_inf, r_leak=self.r_ins))
        for k, (dc, tau) in enumerate(zip(self.dC, self.tau)):
            n = f"{name}.d{k}"
            out.append(K.Resistor(f"{name}.R{k}", m, n, tau / dc))
            out.append(K.Capacitor(f"{name}.C{k}", n, b, dc))
        return out

    # --- ratings
    def check(self, *, U_dc: float = 0.0, U_ac_rms: float = 0.0, f: float = 0.0, temperature: float = 20.0) -> dict:
        """The sheet's conditions: |U_DC| + 1.4·U_rms ≤ U_r (stated for f ≤ 50 Hz; above 50 Hz the sheet's
        «Permissible AC voltage in relation to frequency» guide applies, not read: ``ac_above_rating_frequency``),
        U_r derated by 1.25 %/K above 85 °C (DC) and 75 °C (AC); the operating range −55 to +125 °C."""
        Tc = float(temperature)
        if not (MKS4["T_range"][0] <= Tc <= MKS4["T_range"][1]):
            raise coded(ValueError(T("WIMA MKS 4: {x:.4g} °C is outside its operating range −55 to +125 °C",
                                     x=Tc)), "data.out_of_range")
        Ur = MKS4["V_dc"]
        knee = 75.0 if U_ac_rms > 0 else 85.0
        Ur_T = Ur * (1.0 - 0.0125 * max(0.0, Tc - knee))
        peak = abs(float(U_dc)) + 1.4 * float(U_ac_rms)
        return {"U_peak": peak, "U_rated": Ur_T, "over_U": peak > Ur_T,
                "ac_above_rating_frequency": U_ac_rms > 0 and f > MKS4["f_ac_rating"]}

    def band(self) -> dict:
        return {"C": (self.C_nom * (1 - self.tolerance), self.C_nom * (1 + self.tolerance)),
                "tan_delta_max": dict(MKS4["tan_delta"][self.cls]), "r_ins_min": self.r_ins_min}

    def describe(self) -> dict:
        f_lo, f_hi = self.f_data
        c1k = float(self.capacitance(1e3)[0])
        return {"part": self.part + "00" + self.code + "S", "C_nom": self.C_nom, "code": self.code,
                "tolerance": self.tolerance, "deviation": self.deviation, "C": self.C, "seed": self.seed,
                "losses": self.losses,
                "losses_title": (T("the sheet's bounds: its maximum dissipation factors and minimum insulation "
                                   "resistance") if self.losses == "sheet" else
                                 T("typical: WIMA's general guides for the polyester film")),
                "tan_delta_fraction": self.tan_delta_fraction, "r_ins": self.r_ins, "r_ins_min": self.r_ins_min,
                "R_s": self.R_s, "esl": self.esl, "pcm": self.pcm, "size_mm": (self.W, self.H, self.L),
                "band": self.band(), "f_data": self.f_data, "fit_residual": self.fit_residual,
                "branches": int(self.dC.size), "absorption_branches": self.n_absorption,
                "dispersion": {"C(50 Hz)/C(1 kHz) - 1": float(self.capacitance(f_lo)[0]) / c1k - 1.0,
                               "C(f_hi)/C(1 kHz) - 1": float(self.capacitance(f_hi)[0]) / c1k - 1.0},
                "basis": MKS4["basis"],
                "title": T("WIMA MKS 4 {c:.4g} µF 63 V ±{t:.4g} %", c=self.C_nom * 1e6, t=self.tolerance * 100)}


# ------------------------------------------------------------------------------------------------------------------
# Rheostats. PHYWE, Operating instructions «Slide resistor» 06110-03 / 1726: «Resistance element: Oxidized Constantan
# wire, uniformly wound around a cylindrical tube.», «1.) 1 red socket: Variable terminal (slider/wiper)», «2.) 2 black
# sockets: Fixed terminals at both ends of the resistance track», «Resistance tolerance +/- 10 %», «Permissible power
# (continuous operation): 160 W», «short-time load (max. 15 min) 200 W (max. 320 W)», «10 Ohm 4A 40 V», «33 Ohm 2.2 A
# 72.6 V», «100 Ohm 1.25 A 125 V», «330 Ohm 0.7 A 231 V», «1000 Ohm 0.4 A 400 V»; and, in its safety precautions, «Do
# not exceed the maximum rated current (0.95 A).» 3B Scientific's page «Sliding Rheostat, 100 Ohm, 320 W», 1003066:
# «Resistance: 100 Ω», «Resistance tolerance: 10% from nominal value», «Max. permissible power: 320 W (continuous
# operation), 640 W (max. 15 min)», «Max. permissible current: 1.8 A (continuous operation), 2.5 A (max. 15 min)»,
# «Max. permissible voltage: 600 V AC/DC». Constantan's TCR (Isabellenhütte ISOTAN data sheet): «DIN 17471 permits a
# TC = -80 to +40 ppm/K in the temperature range from +20 to +105°C».

_PHYWE = "PHYWE operating instructions «Slide resistor» 06110-03 / 1726 (sha256 e363911818ef16a6…)"
RHEOSTATS = {
    "phywe_06110_03": {"R": 10.0, "tol": 0.10, "I_max": 4.0, "U_max": 40.0, "P_cont": 160.0, "basis": _PHYWE,
                       "I_safety": 0.95, "winding": "constantan"},
    "phywe_06112_03": {"R": 33.0, "tol": 0.10, "I_max": 2.2, "U_max": 72.6, "P_cont": 160.0, "basis": _PHYWE,
                       "I_safety": 0.95, "winding": "constantan"},
    "phywe_06114_03": {"R": 100.0, "tol": 0.10, "I_max": 1.25, "U_max": 125.0, "P_cont": 160.0, "basis": _PHYWE,
                       "I_safety": 0.95, "winding": "constantan"},
    "phywe_06116_03": {"R": 330.0, "tol": 0.10, "I_max": 0.7, "U_max": 231.0, "P_cont": 160.0, "basis": _PHYWE,
                       "I_safety": 0.95, "winding": "constantan"},
    "phywe_06118_03": {"R": 1000.0, "tol": 0.10, "I_max": 0.4, "U_max": 400.0, "P_cont": 160.0, "basis": _PHYWE,
                       "I_safety": 0.95, "winding": "constantan"},
    "3b_1003066": {"R": 100.0, "tol": 0.10, "I_max": 1.8, "U_max": 600.0, "P_cont": 320.0, "I_15min": 2.5,
                   "basis": "3B Scientific product page 1003066 [U17354] (sha256 f0807bd448631630…)",
                   "winding": None},
}
CONSTANTAN_TCR = _ISOTAN["tcr_din"]    # DIN 17471, +20 to +105 °C (ISOTAN data sheet; core.data_alloys, EX4 E-W)


class Rheostat(K.Element):
    """A slide rheostat between its ends a and b with the wiper w at x ∈ [0, 1] from a: R_aw = x·R, R_wb = (1 − x)·R,
    R = R_nom·(1 + u·tol) of this individual (u from ``seed`` when not given), at 20 °C; ``temperature`` (°C) applies
    constantan's TCR ``tcr`` (K⁻¹, within DIN 17471's −80 … +40 ppm/K; default 0) for a winding at another
    temperature. Unknowns: the currents "<name>.i1" (a → w) and "<name>.i2" (w → b)."""

    internal = (("i1", "i", None), ("i2", "i", None))

    def __init__(self, name, a, w, b, key: str = "phywe_06114_03", x: float = 0.5, *, deviation: float | None = None,
                 tcr: float = 0.0, temperature: float = 20.0, seed=None):
        super().__init__(name, a, w, b)
        if key not in RHEOSTATS:
            raise _bad(T("unknown rheostat {key}", key=str(key)))
        d = RHEOSTATS[key]
        if not (0.0 <= float(x) <= 1.0):
            raise _bad(T("a rheostat's slider position is in [0, 1], got {x:.4g}", x=float(x)))
        if deviation is None:
            deviation = float(_rng(seed).uniform(-1.0, 1.0)) if seed is not None else 0.0
        if not (-1.0 <= deviation <= 1.0):
            raise _bad(T("a part's deviation within its tolerance is in [−1, 1], got {x:.4g}", x=float(deviation)))
        if d["winding"] != "constantan" and tcr != 0.0:
            raise _bad(T("the rheostat's winding is not stated by its maker: no temperature coefficient"))
        if not (CONSTANTAN_TCR[0] <= tcr <= CONSTANTAN_TCR[1]):
            raise _bad(T("constantan's temperature coefficient is within −80 … +40 ppm/K, got {x:.4g} ppm/K",
                         x=float(tcr) * 1e6))
        self.key, self.data, self.x = key, d, float(x)
        self.deviation, self.tcr, self.temperature, self.seed = float(deviation), float(tcr), float(temperature), seed
        self.R = d["R"] * (1.0 + self.deviation * d["tol"]) * (1.0 + self.tcr * (self.temperature - 20.0))
        self.R1, self.R2 = self.x * self.R, (1.0 - self.x) * self.R

    def matrices(self):
        C, G = np.zeros((5, 5)), np.zeros((5, 5))
        G[0, 3], G[1, 3] = 1.0, -1.0                 # i1 leaves a into the winding, arrives at w
        G[1, 4], G[2, 4] = 1.0, -1.0                 # i2 leaves w, arrives at b
        G[3, 0], G[3, 1], G[3, 3] = -1.0, 1.0, self.R1     # −(v_a − v_w) + R1·i1 = 0
        G[4, 1], G[4, 2], G[4, 4] = -1.0, 1.0, self.R2     # −(v_w − v_b) + R2·i2 = 0
        return C, G

    def dissipated(self, x, t, left=False):
        return self.R1 * x[3] ** 2 + self.R2 * x[4] ** 2

    def links(self):
        short = [p for p, r in (((0, 1), self.R1), ((1, 2), self.R2)) if r == 0.0]
        return {"dc": [(0, 1), (1, 2)], "short": short, "vsrc": [], "cap": [], "any": [(0, 1), (1, 2), (0, 2)]}

    def check(self, i1: float, i2: float) -> dict:
        """The winding's currents against the rated current (and PHYWE's safety note's 0.95 A, see ``ABOUT``)."""
        imax = max(abs(float(i1)), abs(float(i2)))
        out = {"I_max_winding": imax, "I_rated": self.data["I_max"], "over_I": imax > self.data["I_max"]}
        if "I_safety" in self.data:
            out["over_safety_note"] = imax > self.data["I_safety"]
        return out

    def band(self) -> dict:
        d = self.data
        return {"R": (d["R"] * (1 - d["tol"]), d["R"] * (1 + d["tol"])),
                "tcr": CONSTANTAN_TCR if d["winding"] == "constantan" else None}

    def describe(self) -> dict:
        d = self.data
        return {"part": self.key, "R_nom": d["R"], "tolerance": d["tol"], "deviation": self.deviation, "R": self.R,
                "x": self.x, "R_aw": self.R1, "R_wb": self.R2, "I_rated": d["I_max"], "U_max": d["U_max"],
                "seed": self.seed, "band": self.band(), "basis": d["basis"],
                "title": T("Slide rheostat {r:.4g} Ω ({maker})", r=d["R"],
                           maker="PHYWE" if self.key.startswith("phywe") else "3B Scientific")}


# ------------------------------------------------------------------------------------------------------------------
# the catalogue (the form of circuit_devices.DEVICES)

PARTS = {
    "pr02": {"kind": "resistor", "make": PR02Resistor,
             "title": T("Power metal film resistor Vishay PR02 (2 W)"),
             "values": T("0.33 Ω to 1 MΩ (E24 ±5 %; E24 and E96 ±1 % from 1 Ω); ±250 ppm/K; P70 2 W (1.2 W below "
                         "1 Ω), derated linearly from 70 °C to 0 at 200 °C; thermal resistance 75 K/W (copper "
                         "leads); hot-spot at most 220 °C; U_max 500 V"),
             "basis": PR02["basis"]},
}
for _c, _p in MKS4_PARTS.items():
    PARTS["wima_mks4_" + _p[0].lower()] = {
        "kind": "capacitor", "make": (lambda tolerance="M", _c=_c, **kw: MKS4Capacitor(_c, tolerance, **kw)),
        "title": T("Film capacitor {c:.4g} µF 63 V (WIMA MKS 4)", c=_c * 1e6),
        "values": T("metallised polyester; ±20, ±10 or ±5 %; tan δ at most {t:.4g} at 1 kHz; insulation resistance "
                    "at least {r:.4g} MΩ (1 minute, 50 V, 20 °C); 63 V DC, 40 V AC at 50 Hz; pin spacing {p:.4g} mm",
                    t=MKS4["tan_delta"][_mks4_class(_c)][0][1],
                    r=(MKS4["r_ins_small"] if _c <= MKS4["r_ins_C_split"] * (1 + 1e-9) else MKS4["r_ins_tau"] / _c)
                    * 1e-6, p=_p[4]),
        "basis": MKS4["basis"]}
for _k, _d in RHEOSTATS.items():
    PARTS["rheostat_" + _k] = {
        "kind": "rheostat", "make": (lambda name, a, w, b, x=0.5, _k=_k, **kw: Rheostat(name, a, w, b, _k, x, **kw)),
        "title": T("Slide rheostat {r:.4g} Ω ({maker})", r=_d["R"],
                   maker="PHYWE" if _k.startswith("phywe") else "3B Scientific"),
        "values": T("{r:.4g} Ω ±10 %; rated current {i:.4g} A (continuous), {u:.4g} V", r=_d["R"], i=_d["I_max"],
                    u=_d["U_max"]),
        "basis": _d["basis"]}
del _c, _p, _k, _d
