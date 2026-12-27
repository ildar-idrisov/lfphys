# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Measured data for a heated resistance wire (EX4 design §2.3, step E-W): the resistance alloys ISOTAN (constantan,
CuNi44) and CuZn37 (brass) as their makers' and the copper institute's data sheets print them, dry air's transport
properties at atmospheric pressure from 250 to 1000 K, and the total emittance of copper-alloy surfaces. Added for
S31 (AB4 step E-IND, ``lfphys/sources/induction_2026-12-23.md``): the NdFeB grade N42 (two sellers' remanence bands, a
named seller's cylinders), copper Cu-DHP (plumbing tubes) and aluminium EN AW-6060, each as a conductivity band.
Added for S30 (AB3 step E-LOR): copper Cu-ETP (wires): density, specific heat, thermal conductivity, expansion, Young's
modulus, and copper's own emittance.

Every number below is transcribed from a downloaded text (the file's sha256 prefix in the comment); digitised curves
say how they were read. The record of the step (downloads, scripts, outputs): the EX4 E-W notes, see
``lfphys/sources/explore_EX4_2026-12-07_design.md`` §2.3 and the integration step's record.

Added for S29 and S30 (AB3 step E-MAG-B, ``lfphys/sources/magnets_2026-12-26.md``): the demagnetisation curves of cast and
sintered Alnico 5 and of the ferrite Y30, beside NdFeB N42 (``magnet_curve``).
"""

from __future__ import annotations

import math

import numpy as np
from scipy import constants as sc

from lfphys import i18n
from lfphys.codes import coded
from lfphys.core import data as D
from lfphys.i18n import T

ABOUT = {
    "layer": "core", "kind": "data",
    "title": T("Resistance alloys and air for a heated wire (with sources)"),
    "statement": T("ISOTAN (constantan, CuNi44; Isabellenhütte's data sheet): resistivity, wire table, the resistance "
                   "against temperature (the sheet's curve digitised from its vector drawing, its reference values, "
                   "the temperature-coefficient band of DIN 17471), density, specific heat, thermal conductivity; "
                   "CuZn37 (brass; the Deutsches Kupferinstitut's data sheet): conductivity, resistivity at 20 and "
                   "200 °C, the temperature coefficient, density, specific heat (true and mean), thermal "
                   "conductivity; dry air at 101 325 Pa from 250 to 1000 K (Lienhard and Lienhard's Table A.6, from "
                   "Lemmon et al.'s reference equations): isobaric heat capacity, viscosity, thermal conductivity; "
                   "the total emittance of brass surfaces from polished to oxidised (their Table 10.1)."),
    "validity": T("ISOTAN's resistance curve from −40 to +300 °C (the sheet's Graphs 1 and 2), its reference values to "
                  "+500 °C (printed to 1 part in 295); CuZn37's temperature coefficient from 0 to 100 °C, its "
                  "resistivity printed at 20 and 200 °C to two digits; the air table from 250 to 1000 K at "
                  "atmospheric pressure (the transport properties independent of pressure as for a dilute gas); "
                  "the emittances are typical values of surfaces, not of a particular wire"),
    "basis": [T("Isabellenhütte: ISOTAN data sheet (issue 04-October-2022)"),
              T("Deutsches Kupferinstitut: Werkstoff-Datenblatt CuZn37 (2005)"),
              "Lienhard and Lienhard, A Heat Transfer Textbook, 6th ed. (v6.00, 2024), Tables A.6 and 10.1",
              "Lemmon, Jacobsen, Penoncello and Friend, J. Phys. Chem. Ref. Data 29, 331 (2000); Lemmon and "
              "Jacobsen, Int. J. Thermophys. 25, 21 (2004)"],
    "conflicts": [],
}

# ------------------------------------------------------------------------------------------------------------------
# ISOTAN (Isabellenhütte, «Data sheet // ISOTAN®», issue 04-October-2022; www.isabellenhuette.com/hubfs/Files/
# Data-sheets/LE/Resistor/ISOTAN.pdf, sha256 cd514615eb9817b8…). Page 1: «Abbreviation CuNi44»; «Temperature
# coefficient of electrical resistance between +20 °C and +105 °C … ppm/K … -80 to +40»; «Electrical resistivity in:
# µΩ x cm (first line) and Ω/CMF (second line) Reference Values»: +20, +100, +200, +300, +400, +500 °C: «49» each (first
# line) and «295 295 294 294 294 296» (second line), «tolerance ±10 %»; «Density at +20 °C … 8.90» g/cm³; «Specific heat
# at +20 °C … 0.41» J/g K; «Thermal conductivity at +20 °C … 23.00» W/m K; «Average linear thermal expansion coefficient
# between +20 °C and +100 °C … 13.50» 10⁻⁶/K; «the maximum working temperature in air is +600 °C»; «also known as
# Konstantan®». Pages 2–3, the wire table «DC Resistance Referred to Length at +20 °C Ω/m Nominal Value … Minimum Value
# Maximum Value»: 0.350 mm «5.09 … 4.84 5.35», 0.500 mm «2.50 … 2.37 2.62», 0.700 mm «1.27 … 1.22 1.32», 1.000 mm «0.624
# … 0.599 0.649» (each nominal value is 49 µΩ cm × 4/(πd²) rounded to three digits: tests). Page 4: «Curve 1 represents
# the ideal curve which can be approximated. Due to the even linear behaviour the TCR between +20 and +60°C is close to
# 2 ppm/K. The straight lines 2a and 2b apply to a TCR = ±40 ppm/K. If not otherwise agreed, normally wires with a
# temperature coefficient within this range are supplied. It should be noted here that DIN 17471 permits a TC = -80 to
# +40 ppm/K in the temperature range from +20 to +105°C. The possible resistance variations in the range from -100 to
# +300°C are shown in graph 2. Graph 1 is an enlarged view of the cut-out.»
#
# The two graphs are vector drawings (the page's two images are only the panels' colour gradients): curve 1 is a filled
# stroke outline (CMYK 0/0.64/1/0); its centre line (the mean of the outline's two sides at each abscissa) was read in
# page coordinates and mapped by the grid lines' centres (thin filled rectangles; nine vertical lines 20 °C apart in
# Graph 1, 50 °C apart in Graph 2, each within 0.04 and 0.09 °C of a straight-line fit; five horizontal lines 0.1 % and
# 0.2 % apart, within 0.0003 %), the axis labels' positions checked against the text layer. The stroke is 1.7–1.9 pt
# thick, 0.007 % of resistance change in Graph 2 (140 pt per %) and 0.003 % in Graph 1. Below, the centre line at whole
# tens of °C (resistance change in %, referred to +20 °C).
ISOTAN_GRAPH2_DIGITISED = (  # (t °C, ΔR/R20 %), curve 1 of Graph 2 (−100 … +300 °C)
    (-90, -0.5056), (-80, -0.4215), (-70, -0.3468), (-60, -0.2807), (-50, -0.2235), (-40, -0.1734), (-30, -0.1305),
    (-20, -0.0942), (-10, -0.0640), (0, -0.0387), (10, -0.0188), (20, -0.0031), (30, 0.0085), (40, 0.0164),
    (50, 0.0210), (60, 0.0223), (70, 0.0218), (80, 0.0184), (90, 0.0128), (100, 0.0061), (110, -0.0026),
    (120, -0.0131), (130, -0.0244), (140, -0.0367), (150, -0.0502), (160, -0.0646), (170, -0.0804), (180, -0.0969),
    (190, -0.1140), (200, -0.1321), (210, -0.1517), (220, -0.1720), (230, -0.1938), (240, -0.2172), (250, -0.2421),
    (260, -0.2681), (270, -0.2966), (280, -0.3275), (290, -0.3610), (300, -0.3921))
ISOTAN_GRAPH1_DIGITISED = (  # (t °C, ΔR/R20 %), curve 1 of Graph 1 («an enlarged view of the cut-out», −40 … +120 °C)
    (-40, -0.0995), (-30, -0.0737), (-20, -0.0497), (-10, -0.0312), (0, -0.0169), (10, -0.0066), (20, 0.0001),
    (30, 0.0039), (40, 0.0054), (50, 0.0060), (60, 0.0054), (70, 0.0033), (80, 0.0001), (90, -0.0046), (100, -0.0098),
    (110, -0.0148), (120, -0.0198))
#: [neutral] the sheet's two drawings of the same curve 1 differ: by 0.074 % at −40 °C and by up to 0.019 % from +20 to
#: +120 °C (Graph 2 lies higher), far more than either drawing's reading (0.007 %, 0.003 %); the curve is a typical
#: («ideal») one, and the band of a supplied wire (±40 ppm/K: ±0.34 % at +105 °C) is twenty times wider.
#: The fit used: ΔR/R20 (%) = Σ c_k u^k, u = (t − 20 °C)/100 K, k = 1…5, least squares (no constant: the curve is
#: referred to +20 °C) on Graph 1's points from −40 to +120 °C (the enlarged view; its mean coefficient from +20 to +60
#: °C, 1.97 ppm/K by the fit, is the text's «close to 2 ppm/K», Graph 2's would be 5.6 ppm/K) and Graph 2's above +120
#: °C; residuals r.m.s. 0.0024 %, at most 0.0072 % (at +130 °C, where the two drawings meet) (tests).
ISOTAN_CURVE_COEF = (0.0610889, -0.125373, 0.0649108, -0.0270528, 0.00383077)
ISOTAN = {
    "name": "ISOTAN (CuNi44)", "rho20": 49e-8, "rho20_tolerance": 0.10, "density": 8900.0, "cp20": 410.0,
    "k20": 23.0, "expansion": 13.5e-6, "T_max_working_C": 600.0,
    "tcr_din": (-80e-6, 40e-6), "tcr_supplied": (-40e-6, 40e-6), "tcr_range_C": (20.0, 105.0),
    "curve_range_C": (-40.0, 300.0),
    # the reference values' second line (Ω/CMF) at +20, +100, …, +500 °C, printed to three digits
    "reference_ohm_cmf": ((20.0, 295.0), (100.0, 295.0), (200.0, 294.0), (300.0, 294.0), (400.0, 294.0),
                          (500.0, 296.0)),
    "data_range_C": (-40.0, 500.0),
    # the wire table at +20 °C: d (m) -> (nominal, minimum, maximum) Ω/m
    "wire_table": {0.35e-3: (5.09, 4.84, 5.35), 0.5e-3: (2.50, 2.37, 2.62), 0.7e-3: (1.27, 1.22, 1.32),
                   1.0e-3: (0.624, 0.599, 0.649)},
}


def _poly_pct(t_C):
    u = (np.asarray(t_C, float) - 20.0) / 100.0
    out = np.zeros_like(u)
    for c in reversed(ISOTAN_CURVE_COEF):
        out = (out + c) * u
    return out


def _dpoly_pct(t_C):
    """d(ΔR/R20 in %)/dt (% per K)."""
    u = (np.asarray(t_C, float) - 20.0) / 100.0
    out = np.zeros_like(u)
    n = len(ISOTAN_CURVE_COEF)
    for k in range(n, 0, -1):
        out = out * u + k * ISOTAN_CURVE_COEF[k - 1]
    return out / 100.0


def _isotan_tail():
    """The nodes above +300 °C: the fitted curve's value at +300 °C, then the reference values at +400 and +500 °C
    (Ω/CMF referred to the 295 printed at +20 °C)."""
    ref = dict(ISOTAN["reference_ohm_cmf"])
    return ((300.0, float(_poly_pct(300.0))), (400.0, 100.0 * (ref[400.0] / ref[20.0] - 1.0)),
            (500.0, 100.0 * (ref[500.0] / ref[20.0] - 1.0)))


def _check(what, x, lo, hi, unit):
    x = np.asarray(x, float)
    if np.any(~np.isfinite(x)) or np.any(x < lo) or np.any(x > hi):
        bad = x[(x < lo) | (x > hi) | ~np.isfinite(x)].flat[0] if x.ndim else x
        raise D._out_of_range(what, float(bad), lo, hi, unit)
    return x


def isotan_resistance_ratio(t_C, tcr="typical", extrapolate: bool = False):
    """R(t)/R(+20 °C) of an ISOTAN wire and its derivative d(R/R20)/dt (1/K). ``tcr``: "typical" — the sheet's curve 1
    (Graphs 1 and 2, fitted, −40 … +300 °C), continued linearly through the reference values at +400 and +500 °C (above
    +300 °C the sheet prints only those, to 1 part in 295); a number α (1/K) — the straight line 1 + α(t − 20 °C) (the
    band's ends: ``ISOTAN["tcr_din"]`` = (−80, +40) ppm/K, DIN 17471, stated for +20 … +105 °C). ``extrapolate``: beyond
    the data the last segment continued (a solver's iterate or a wire past its data, flagged by the caller)."""
    lo, hi = ISOTAN["data_range_C"]
    t = np.asarray(t_C, float) if extrapolate else _check(T("ISOTAN's resistance"), t_C, lo, hi, "°C")
    if tcr != "typical":
        a = float(tcr)
        r, dr = 1.0 + a * (t - 20.0), np.full_like(t, a)
    else:
        nodes = _isotan_tail()
        pct = _poly_pct(np.minimum(np.maximum(t, lo), 300.0))
        dpct = _dpoly_pct(np.minimum(np.maximum(t, lo), 300.0))
        below = t < lo
        pct = np.where(below, pct + dpct * (t - lo), pct)
        for (t0, p0), (t1, p1) in zip(nodes[:-1], nodes[1:]):
            s = (p1 - p0) / (t1 - t0)
            last = t1 == nodes[-1][0]
            m = (t > t0) & ((t <= t1) | last)
            pct = np.where(m, p0 + s * (t - t0), pct)
            dpct = np.where(m, s, dpct)
        r, dr = 1.0 + pct / 100.0, dpct / 100.0
    if r.ndim == 0:
        return float(r), float(dr)
    return r, dr


# ------------------------------------------------------------------------------------------------------------------
# CuZn37 (brass): Deutsches Kupferinstitut, «Werkstoff-Datenblatt CuZn37» (Stand 2005; the copy at cdn.shopify.com/s/
# files/1/0652/7241/4476/files/Datenblatt_CuZn37.pdf, sha256 b1c813926a825e96…): «3.8 Temperaturkoeffizient des elektr.
# Widerstands … 20 [°C] 0,0017 [K-1] Gültig von 0 bis 100 °C.»; «3.7 Spezifischer elektrischer Widerstand … 20 0,066,
# 200 0,083» (Ω·mm²)/m; «3.6 Spezifische elektrische Leitfähigkeit … 20 15, 200 12» MS/m; «3.4 Spezifische
# Wärmekapazität … bei 20 0,377; von 20 bis 300 0,404; von 20 bis 400 0,412; von 20 bis 500 0,427» J/(g·K); «3.1 Dichte
# … 20 8,44» g/cm³; «3.5 Wärmeleitfähigkeit … 20 120, 200 142» W/(m·K); «3.2 Solidustemperatur 902». Second sources:
# Schlenk's CuZn37 sheet (sha256 af2dfc356b4c5d6b…) «Temperaturkoeffizient des elektrischen Widerstandes 1,7·10⁻³/K (bei
# 0 bis 100 °C R300)», «Spezifische Wärmekapazität 0,377 J/g K (bei 20 °C)»; Lamineries Matthey's CuZn37 v22E (sha256
# 5c201e50a110c75e…) «Electrical conductivity MS/m 15», «Electrical resistivity … 6.67», density 8.44; Aurubis's PNA 243
# (sha256 4202404a79f8b583…) conductivity «≥16» MS/m («applies to the soft condition only»), cp 0.377 kJ/kgK.
# [neutral] the DKI's own two resistivities give a mean coefficient (0.083/0.066 − 1)/180 K = 1.43·10⁻³ K⁻¹ from 20 to
# 200 °C: 0.0017 K⁻¹ continued to 200 °C would overstate R(200 °C) by 2.5 %; the law below therefore follows 0.0017 K⁻¹
# to +100 °C (its stated range) and the printed 200 °C value above it. [neutral] whether the coefficient is of the
# resistivity or of a specimen's resistance is not printed; the difference (the expansion, 20.2·10⁻⁶ K⁻¹ by Matthey's
# sheet) is 1.2 % of the coefficient.
CUZN37 = {
    "name": "CuZn37", "sigma20": 15e6, "rho20_band": (1.0 / 16e6, 1.0 / 15e6), "alpha20": 0.0017,
    "alpha_range_C": (0.0, 100.0), "rho_ratio_200": 0.083 / 0.066, "density": 8440.0, "cp20": 377.0,
    "cp_mean": ((300.0, 404.0), (400.0, 412.0), (500.0, 427.0)), "k": ((20.0, 120.0), (200.0, 142.0)),
    "T_solidus_C": 902.0, "data_range_C": (0.0, 200.0),
}
#: The enthalpy h(t) − h(20 °C) = c20 (t − 20) + b (t − 20)² (J/kg): c20 the true specific heat at 20 °C, b by least
#: squares on the three printed mean specific heats (c_mean(t) = c20 + b (t − 20)); residuals +0.7, +2.6, −2.5 J/(kg K)
#: (≤ 0.6 %) (tests). A fitted law (stated); below 20 °C continued.
CUZN37_CP_B = sum((t - 20.0) * (c - 377.0) for t, c in CUZN37["cp_mean"]) / sum((t - 20.0) ** 2
                                                                                   for t, _ in CUZN37["cp_mean"])


def cuzn37_resistance_ratio(t_C, tcr="typical", extrapolate: bool = False):
    """R(t)/R(+20 °C) of a CuZn37 wire and its derivative (1/K). "typical": 1 + 0.0017 (t − 20) from 0 to 100 °C (the
    DKI's coefficient and range), then the straight line to the DKI's resistivity ratio 0.083/0.066 at 200 °C; a number
    α: the line 1 + α (t − 20). ``extrapolate`` as for ISOTAN (the end segments continued)."""
    lo, hi = CUZN37["data_range_C"]
    t = np.asarray(t_C, float) if extrapolate else _check(T("brass's resistance"), t_C, lo, hi, "°C")
    a = CUZN37["alpha20"] if tcr == "typical" else float(tcr)
    r, dr = 1.0 + a * (t - 20.0), np.full_like(t, a)
    if tcr == "typical":
        r100 = 1.0 + a * 80.0
        s = (CUZN37["rho_ratio_200"] - r100) / 100.0
        m = t > 100.0
        r, dr = np.where(m, r100 + s * (t - 100.0), r), np.where(m, s, dr)
    if r.ndim == 0:
        return float(r), float(dr)
    return r, dr


def cuzn37_enthalpy(t_C):
    """h(t) − h(20 °C) (J/kg) and the true specific heat c_p(t) (J/(kg K)) of CuZn37 (the fit above)."""
    x = np.asarray(t_C, float) - 20.0
    h, c = 377.0 * x + CUZN37_CP_B * x * x, 377.0 + 2.0 * CUZN37_CP_B * x
    return (float(h), float(c)) if h.ndim == 0 else (h, c)


def cuzn37_conductivity(t_C):
    """The thermal conductivity (W/(m K)) between the DKI's two printed values (linear; constant outside)."""
    (t0, k0), (t1, k1) = CUZN37["k"]
    return float(np.interp(t_C, (t0, t1), (k0, k1)))


# ------------------------------------------------------------------------------------------------------------------
# Dry air at 101 325 Pa: J. H. Lienhard IV and J. H. Lienhard V, «A Heat Transfer Textbook», 6th edition (version 6.00,
# 2024; ahtt.mit.edu, AHTTv600.pdf, sha256 d318176a9cac997d…), «Table A.6 Thermophysical properties of gases at
# atmospheric pressure (101325 Pa)», Air, the rows 250–1000 K as printed: T (K), ρ (kg/m³), c_p (J/kg·K), µ (10⁻⁵
# kg/m·s), k (W/m·K), Pr. Its Appendix A: «air data are from [A.20, A.30]» (Lemmon and Jacobsen 2004; Lemmon,
# Jacobsen, Penoncello and Friend 2000), «typically, ρ has uncertainties of 0.02–0.2%, cp has uncertainties of 0.2–2%, µ
# has uncertainties of 0.3–3%, and k has uncertainties of 2–5%».
AIR_1ATM = (
    (250, 1.413, 1006, 1.604, 0.0226, 0.715), (260, 1.359, 1006, 1.655, 0.0233, 0.713),
    (270, 1.308, 1006, 1.706, 0.0241, 0.711), (280, 1.261, 1006, 1.756, 0.0249, 0.710),
    (290, 1.218, 1006, 1.805, 0.0256, 0.708), (300, 1.177, 1006, 1.854, 0.0264, 0.707),
    (310, 1.139, 1007, 1.902, 0.0271, 0.706), (320, 1.103, 1007, 1.949, 0.0279, 0.705),
    (330, 1.070, 1008, 1.995, 0.0286, 0.704), (340, 1.038, 1009, 2.041, 0.0293, 0.703),
    (350, 1.009, 1009, 2.087, 0.0300, 0.702), (400, 0.8823, 1014, 2.306, 0.0335, 0.699),
    (450, 0.7842, 1021, 2.512, 0.0368, 0.698), (500, 0.7058, 1030, 2.709, 0.0399, 0.698),
    (550, 0.6416, 1040, 2.897, 0.0430, 0.700), (600, 0.5881, 1051, 3.077, 0.0460, 0.703),
    (650, 0.5429, 1063, 3.250, 0.0489, 0.706), (700, 0.5041, 1075, 3.418, 0.0518, 0.710),
    (750, 0.4705, 1087, 3.580, 0.0545, 0.714), (800, 0.4411, 1099, 3.737, 0.0572, 0.717),
    (850, 0.4151, 1110, 3.890, 0.0599, 0.721), (900, 0.3921, 1121, 4.039, 0.0625, 0.724),
    (950, 0.3715, 1131, 4.185, 0.0651, 0.727), (1000, 0.3529, 1141, 4.328, 0.0677, 0.730))
AIR_RANGE_K = (250.0, 1000.0)


def _pchip_slopes(x, y):
    """Fritsch–Carlson monotone slopes of the cubic Hermite interpolant (the scheme of scipy's PchipInterpolator)."""
    h = np.diff(x)
    d = np.diff(y) / h
    m = np.zeros_like(y)
    for k in range(1, len(x) - 1):
        if d[k - 1] * d[k] > 0:
            w1, w2 = 2 * h[k] + h[k - 1], h[k] + 2 * h[k - 1]
            m[k] = (w1 + w2) / (w1 / d[k - 1] + w2 / d[k])
    # ends: the three-point formula, limited (as scipy)
    def end(h0, h1, d0, d1):
        s = ((2 * h0 + h1) * d0 - h0 * d1) / (h0 + h1)
        if np.sign(s) != np.sign(d0):
            s = 0.0
        elif np.sign(d0) != np.sign(d1) and abs(s) > abs(3 * d0):
            s = 3 * d0
        return s
    m[0] = end(h[0], h[1], d[0], d[1])
    m[-1] = end(h[-1], h[-2], d[-1], d[-2])
    return m


_LNT = np.log(np.array([r[0] for r in AIR_1ATM], float))
_AIR_COLS = {name: np.log(np.array([r[k] for r in AIR_1ATM], float)) for name, k in (("cp", 2), ("mu", 3), ("k", 4))}
_AIR_SLOPES = {name: _pchip_slopes(_LNT, y) for name, y in _AIR_COLS.items()}


def _hermite(xq, x, y, m):
    k = int(np.clip(np.searchsorted(x, xq) - 1, 0, len(x) - 2))
    h = x[k + 1] - x[k]
    s = (xq - x[k]) / h
    h00, h10, h01, h11 = 2 * s ** 3 - 3 * s ** 2 + 1, s ** 3 - 2 * s ** 2 + s, -2 * s ** 3 + 3 * s ** 2, s ** 3 - s ** 2
    return h00 * y[k] + h10 * h * m[k] + h01 * y[k + 1] + h11 * h * m[k + 1]


def air_at(T_K: float, p: float = D.P_ATM) -> dict:
    """Dry air at temperature T (K, 250–1000) and pressure p (Pa): c_p, µ, k interpolated in Table A.6 (monotone cubic
    Hermite in ln T against ln c_p, ln µ, ln k: every printed row reproduced), the density from the ideal gas law with
    the U.S. Standard Atmosphere's constants (``core.data``: the table's densities within 0.11 %), ν = µ/ρ,
    α = k/(ρ c_p),
    Pr = µ c_p/k (the printed Pr within 0.3 %, the rounding of k), β = 1/T (ideal gas)."""
    lo, hi = AIR_RANGE_K
    if not (lo <= T_K <= hi) or not p > 0:
        raise D._out_of_range(T("air's transport properties"), T_K, lo, hi, "K")
    x = math.log(T_K)
    cp, mu, k = (math.exp(_hermite(x, _LNT, _AIR_COLS[n], _AIR_SLOPES[n])) for n in ("cp", "mu", "k"))
    mu *= 1e-5
    rho = p * D.AIR_M0 / (D.AIR_RSTAR * T_K)
    return {"T": float(T_K), "p": float(p), "cp": cp, "mu": mu, "k": k, "rho": rho, "nu": mu / rho,
            "alpha": k / (rho * cp), "Pr": mu * cp / k, "beta": 1.0 / T_K}


# ------------------------------------------------------------------------------------------------------------------
# Emittance. Lienhard and Lienhard (as above), «Table 10.1 Total emittances for a variety of surfaces [10.1]» (Sparrow
# and Cess, Radiation Heat Transfer, 1978): «Brass Highly polished 260 0.03; Dull plate 40−260 0.22; Oxidized 40−260
# 0.46–0.56»; «Copper Highly polished electrolytic 90 0.02; Slightly polished to dull 40 0.12–0.15; Black oxidized 40
# 0.76». No data sheet prints the emittance of a constantan or brass wire, and none was found for constantan
# (searched 2026-12-07): the band below is brass's, from highly polished to oxidised, and is taken for both alloys (an
# assumption, stated).
EMITTANCE_COPPER_ALLOYS = {"low": 0.03, "dull": 0.22, "high": 0.56, "range_C": (40.0, 260.0)}


# ------------------------------------------------------------------------------------------------------------------
# AB4 step E-IND (2026-12-23): a school magnet and the conductors of S31's tubes and rings. Every value transcribed
# from a downloaded text (sha256 prefix given); the texts are kept outside the repository (the step's notes).
#
# NdFeB grade N42, sintered. supermagnete (Webcraft GmbH), «Physical magnet data» (www.supermagnete.de/eng/
# physical-magnet-data, sha256 a6a1a7180e6bf1b4…), the table's row «N42 | 12900-13200 | 1.29-1.32 | 10.8-12.0 | 860-955
# | ≥12 | ≥955 | 40-42 | 318-334 | ≤80» (remanence G and T, coercivity bHc kOe and kA/m, iHc kOe and kA/m, BHmax MGOe
# and kJ/m³, max. working temperature °C). Eclipse Magnetics, «Sintered NdFeB magnets — Characteristic magnetic
# properties at room temperature (20°C)» (PDF of 2011, sha256 815e17f867f00da1…): «N42 1300 1330 870 920 955 318 334
# 80» (B_R min and typ in mT, Hcb min and typ, Hcj min in kA/m, BH(max) min and typ in kJ/m³, max. operating temp. °C),
# «Temp. Coeff. Of Br −0.11%/°C», «Density 7.5/cm³» (sic, g/cm³). The cylinder Ø15 × 30 mm of a named seller: ALB
# Materials Inc, item ALB-D15x30mm (albmaterials.com, sha256 db407a1967213a23…): «D15x30mm Neodymium Magnet, 15 x 30mm
# Cylinder Magnet is made of Grade N42 NdFeB, Nickel Plated. … Axial magnetized. Pull force is approximately 40.47 lbs
# (18.40kg).», «Tolerance +/-0.004"(+/-0.1mm)», «Weight 39.761g»; the same seller's D12x12 (N42, «10.179g», sha256
# af9a7f42c5c403af…) and C-D10H20-N42 (N42, «11.781g», sha256 a5065b962224f676…). The three weights are the nominal
# volumes × 7.50 g/cm³ to the printed digits (tests): computed from the nominal density, not weighed. No seller prints
# a magnet's own magnetisation; B_r's band (1.29–1.33 T over the two sheets) is the band of µ₀M (core.em.induction's
# idealisation: the recoil permeability and the demagnetising field neglected).
NDFEB_N42 = {"Br_band": (1.29, 1.32), "Br_eclipse": (1.300, 1.330), "Br_estimate": 1.30, "Br_tc_per_K": -0.0011,
             "density": 7500.0, "Hcj_min": 955e3, "max_temp_C": 80.0}
NDFEB_N42_CYLINDERS = {  # ALB Materials, grade N42, axial, nickel plated: diameter, length (m), mass (kg), ±0.1 mm
    "ALB-D15x30mm": {"d": 0.015, "l": 0.030, "mass": 39.761e-3, "tol": 1e-4},
    "ALB-D12x12mm": {"d": 0.012, "l": 0.012, "mass": 10.179e-3, "tol": 1e-4},
    "C-D10H20-N42": {"d": 0.010, "l": 0.020, "mass": 11.781e-3, "tol": 1e-4},
}


# ------------------------------------------------------------------------------------------------------------------
# AB3 step E-MAG-B (2026-12-26): permanent-magnet materials of school magnets (S29, S30). The record: downloads, sha256,
# how the figure was read, what is assumed: ``lfphys/sources/magnets_2026-12-26.md``.
#
# Cast Alnico 5. Arnold Magnetic Technologies, «Cast Alnico Permanent Magnets» (brochure 101117, sha256 3a2fab513ad436a6…),
# p. 6.5 (its foot: «p. 6.5 February 2003 Rev. C»), the row of ALNICO 5: «5.50 43.8» ((BH)max, MGOe and kJ/m³), «12500 1250»
# (B_r, G and mT), «640 51» (H_c, Oe and kA/m), recoil permeability «3.7» (G/Oe), at (BH)max «19.0» (B/H) and «1000» mT,
# density «7.31» g/cm³. ``demag``: (H kA/m, B T) read off the drawn curve ALNICO 5 of the same page, «Typical
# Demagnetization Curves» (its vector outline against the figure's own grid lines,
# ``sources/explore_AB3_2026-12-25/emagb_read_alnico.py``: half the line's width is 0.098 kA/m and 0.0025 T; a monotone cubic
# through the points stays within a fifth of that of the drawn line). The points are facts read from a figure; neither the
# figure nor its outline is copied. As read: B_r 1.2454 T, H_c 51.25 kA/m, (BH)max 43.65 kJ/m³ at 1.008 T.
ALNICO5_CAST = {"Br": 1.250, "HcB": 51e3, "BHmax": 43.8e3, "mu_rec": 3.7, "density": 7310.0,
                "demag": ((-51.25, 0.0), (-50.59, 0.2), (-49.83, 0.4), (-48.91, 0.6), (-48.33, 0.7), (-47.57, 0.8), (-46.3, 0.9),
                          (-45.25, 0.95), (-43.63, 1.0), (-42.5, 1.0247), (-40.0, 1.0638), (-37.5, 1.0916), (-35.0, 1.1136),
                          (-30.0, 1.1493), (-25.0, 1.1761), (-20.0, 1.1981), (-15.0, 1.2158), (-10.0, 1.229),
                          (-5.0, 1.2386), (0.0, 1.2454))}

# Sintered Alnico 5. Eclipse Magnetics, «Alnico Magnets» (PDF of 14 June 2013, sha256 ac9ec4ee3c3c3898…), the row «Alnico 5»
# «(Alnico5_FLNG34)»: B_r 1.15 T, H_cB 48 kA/m, H_cJ 50 kA/m, (BH)max 34 kJ/m³; density 6.9–7.3 g/cm³; the temperature
# coefficient of B_r −0.02 %/°C. No recoil permeability and no curve *of this row* are printed, but page 1 has a figure
# «Example Alnico second quadrant demagnetisation BH curve» at nine temperatures, without a grade: ``ALNICO5_EXAMPLE``.
# Assumed (hypothesis): the cast curve scaled in H to H_cB and in B to B_r; its (BH)max is then 37.7 kJ/m³, 11 % above the
# printed 34. The same scaling of the example's far less square shape gives 31.2, 8 % below it: the two shapes bracket the row
# (``magnet_curve``'s ``alnico5_sintered`` and ``alnico5_sintered_low``). µ_rec: the cast grade's 3.7.
ALNICO5_SINTERED = {"Br": 1.15, "HcB": 48e3, "HcJ": 50e3, "BHmax": 34e3, "mu_rec": 3.7, "density_band": (6900.0, 7300.0),
                    "Br_tc_per_K": -0.0002}
#: The line «+20 °C Normal» of that figure as points (H kA/m, B T), read to 0.1 kA/m and 3 mT (a pixel at 600 dpi: 0.05 kA/m, 1.4 mT;
#: from −31 to −8 kA/m, where other lines cover it, from «+20 °C Intrinsic»: B = J + µ₀H) by
#: ``sources/explore_AB3_2026-12-25/emagb_read_eclipse.py``: B_r 1.243 T, H_c 51.8 kA/m, (BH)max 36.4 kJ/m³, no row of the sheet
ALNICO5_EXAMPLE = {"demag": ((-51.8, 0.0), (-51.45, 0.1), (-51.07, 0.2), (-50.64, 0.3), (-50.14, 0.4), (-49.48, 0.5), (-48.48, 0.6),
                             (-47.04, 0.7), (-46.12, 0.75), (-44.75, 0.8), (-42.5, 0.857), (-40.0, 0.904), (-37.5, 0.944),
                             (-34.0, 0.994), (-30.0, 1.038), (-25.0, 1.088), (-20.0, 1.13), (-15.0, 1.169), (-10.0, 1.198),
                             (-5.0, 1.223), (0.0, 1.243))}

# Hard ferrite Y30. Eclipse Magnetics, «Ferrite Magnets / Ceramic Magnets» (PDF of 14 June 2013, sha256 144bd3906f2f3854…): the
# row «Y30» B_r 370–400 mT, H_cB 175–210, H_cJ 180–220 kA/m, (BH)max 26.0–30.0 kJ/m³; the row «C5» 380 mT, 191 and 199 kA/m,
# 27.0 kJ/m³, and «C5 = Feroba2 = Fer2 = Y30 = HF26/18»: C5's single values are taken as the estimate, Y30's ends as its band.
# Density 4.9–5.1 g/cm³; temperature coefficients −0.2 %/°C (B_r) and +0.27 %/°C (H_cJ). No recoil permeability is printed as a
# number, but page 1 has the figure «Example of a BH curve (second quadrant demagnetisation)», without a grade; its lines of
# +20 °C (B_r 0.380 T, H_cB 196, H_cJ 202 kA/m: beside C5) are straight down to −145 kA/m with µ_rec 1.0595 (normal) and 1.0597
# (intrinsic), read by ``sources/explore_AB3_2026-12-25/emagb_read_eclipse.py``. The rows say the same without the figure:
# B_r²/(4µ₀(BH)max) = 1.064 (C5), 1.048 and 1.061 (Y30's ends). So 1.06, band 1.05–1.1. ``example``: (H kA/m, B T) of the
# figure's normal line, ``example_row``: its own numbers.
FERRITE_Y30 = {"Br": 0.380, "HcB": 191e3, "HcJ": 199e3, "BHmax": 27.0e3, "Br_band": (0.370, 0.400), "HcB_band": (175e3, 210e3),
               "HcJ_band": (180e3, 220e3), "BHmax_band": (26.0e3, 30.0e3), "mu_rec": 1.06, "mu_rec_band": (1.05, 1.1),
               "density_band": (4900.0, 5100.0), "Br_tc_per_K": -0.002, "HcJ_tc_per_K": 0.0027,
               "example": ((-195.9, 0.01), (-194.8, 0.05), (-191.4, 0.1), (-180.0, 0.136), (-160.0, 0.166), (-140.0, 0.194),
                           (-120.0, 0.221), (-100.0, 0.247), (-80.0, 0.274), (-60.0, 0.301), (-40.0, 0.327), (-20.0, 0.354)),
               "example_row": {"Br": 0.3804, "HcB": 196.1e3, "HcJ": 201.6e3, "mu_rec": 1.0595}}
#: NdFeB N42's recoil line: µ_rec, not printed on the sheets of ``NDFEB_N42``: assumed (the band: hypothesis); the least normal
#: coercivity they print (A/m): supermagnete's «860-955» kA/m, Eclipse's least 870 (typical 920)
NDFEB_N42_MU_REC = {"mu_rec": 1.05, "mu_rec_band": (1.03, 1.1), "HcB_min": 860e3, "HcB_typical": 920e3}

#: supermagnete (Webcraft GmbH), article EDU-7 (its page's sha256 cc150f5cd18df1cc…): a bar magnet 60 × 15 × 6 mm of AlNiCo5,
#: 37 g, the poles on the 15 × 6 mm faces (the page prints neither the maker of the alloy nor whether it is cast or sintered)
SCHOOL_BAR_EDU7 = {"size": (0.006, 0.015, 0.060), "mass": 0.037, "material": "alnico5"}


def ferrite_curve(Br: float, HcB: float, HcJ: float, mu_rec: float = 1.06):
    """(H A/m, B T) of a sintered ferrite's demagnetisation curve from −H_cJ to 0, straight between the four points returned: the
    recoil line J = B_r + (µ_rec − 1)µ₀H down to a knee, then a straight fall of J to 0 at −H_cJ through J = µ₀H_cB at −H_cB
    (where B = 0: what H_cB means). The printed pair of coercivities places the knee; assumed is the straightness of the fall. The
    maker's example (``FERRITE_Y30["example"]``) lies within 5 mT of this curve of its own four numbers down to −180 kA/m; its
    drawn corner is rounder: 26 mT below this one at −191 kA/m, 14 mT at −195, H_cB being 196. Refused (``data.bad_magnet``):
    values without a knee between H_cB's point and 0."""
    mu0 = sc.mu_0
    c = (mu_rec - 1.0) * mu0
    s = mu0 * HcB / (HcJ - HcB) if HcJ > HcB > 0 else math.nan
    k = (s * HcJ - Br) / (s - c)
    if not (Br > 0 and mu_rec >= 1.0 and s > c and 0.0 < k < HcB):
        raise coded(ValueError(T("a ferrite's curve needs a remanence, a recoil permeability ≥ 1 and coercivities whose knee "
                                 "lies below the normal one")), "data.bad_magnet")
    H = np.array([-HcJ, -HcB, -k, 0.0])
    J = np.array([0.0, mu0 * HcB, Br - c * k, Br])
    return H, J + mu0 * H


def magnet_curve(name: str):
    """(H A/m, B T, µ_rec): the demagnetisation curve of a magnet material, H rising from the coercivity to 0. ``alnico5_cast``
    (20 points: interpolate by a monotone cubic), ``alnico5_sintered`` (the cast curve scaled; assumed), ``alnico5_sintered_low``
    (the maker's example curve scaled the same way: the other end of what the row can mean), ``ferrite_y30``,
    ``ferrite_y30_low``, ``ferrite_y30_high`` (``ferrite_curve``, straight between four points), ``ndfeb_n42``: the recoil line from 0 to
    −860 kA/m, the least H_cB of its sheets. The line may not be used beyond: the polarisation is 0 at −H_cJ, of which the sheets print
    only the least value, 955 kA/m, so the knee lies *before* that. Even up to there the line is the grade's usual shape and no
    guarantee: H_cB ≥ 860 kA/m says B ≥ 0, i.e. J ≥ 1.08 T, there, 13 % less than the line's 1.25 T (a straight fall
    between the two least coercivities would begin at −845 kA/m; with the typical H_cB, 920, at −917)."""
    if name in ("alnico5_cast", "alnico5_sintered", "alnico5_sintered_low"):
        H, B = (np.array(v) for v in zip(*(ALNICO5_EXAMPLE if name == "alnico5_sintered_low" else ALNICO5_CAST)["demag"]))
        H = 1e3 * H
        if name != "alnico5_cast":
            H, B = H * (ALNICO5_SINTERED["HcB"] / -H[0]), B * (ALNICO5_SINTERED["Br"] / B[-1])
        return H, B, ALNICO5_CAST["mu_rec"]
    if name in ("ferrite_y30", "ferrite_y30_low", "ferrite_y30_high"):
        f = FERRITE_Y30
        i = {"ferrite_y30_low": 0, "ferrite_y30_high": 1}.get(name)
        v = [f[k] if i is None else f[k + "_band"][i] for k in ("Br", "HcB", "HcJ")]
        return (*ferrite_curve(*v, f["mu_rec"]), f["mu_rec"])
    if name == "ndfeb_n42":
        Br, m = NDFEB_N42["Br_estimate"], NDFEB_N42_MU_REC["mu_rec"]
        H = np.array([-NDFEB_N42_MU_REC["HcB_min"], 0.0])
        return H, Br + m * sc.mu_0 * H, m
    raise coded(ValueError(T("a magnet's material is one of alnico5_cast, alnico5_sintered, alnico5_sintered_low, ferrite_y30, "
                             "ferrite_y30_low, ferrite_y30_high, ndfeb_n42")), "data.bad_magnet")


# Copper Cu-DHP (CW024A, C12200), the material of plumbing tubes (EN 1057). Deutsches Kupferinstitut, «DKI
# Werkstoff-Datenblätter: Cu-DHP» (2005; kupferinstitut.de, sha256 b4b1d58a0556e5d3…): «3.6 Spezifische elektrische
# Leitfähigkeit» «20 43 0,042» (°C, MS/m, % P), «100 37», «200 30»; «3.7 Spezifischer elektrischer Widerstand» «20 0,022
# 0,024» (Ω mm²/m at 0.024 % P: 45.5 MS/m); «3.8 Temperaturkoeffizient …» «20 0,00275 bis 0,00354 1)» «Gültig von 0 bis
# 100 °C.», «1) je nach Leitfähigkeit»; density «20 8,94»; «Installationsrohre aus Cu-DHP sind speziell in DIN EN 1057
# genormt. Dort werden für Zustände R220, R250 sowie R290 … Maße und Toleranzen angegeben.» Aurubis, «Material Datasheet
# Cu-DHP» PNA 219 (EN_2026_01, sha256 f7cea30b33cb7418…): «≥46 ≥79» (MS/m, % IACS), «Note: The specified conductivity
# applies to the soft condition only.», «A high level of deformation as well as a small grain size decrease the
# conductivity.» Wieland, K19 (06.21, sha256 403130d7ab17793b…): «Electrical conductivity 46 MS/m 79 %IACS»,
# «Coefficient of electrical resistance* 3.4 10-3/K» «* Between 0 and 300 °C», «Density 8.94 g/cm 3». Copper Development
# Association, alloy C12200 (alloys.copper.org, sha256 f6ac9ae75092985f…): «Electrical Conductivity / % IACS at 68°F /
# 85» (49.3 MS/m; temper not stated). Wieland, plumbing tube catalogue (2026, sha256 373c5bcdee89011e…): «15 x 1.0
# 435315101 435215101 82 0.391 0.133» (half-hard R250 and hard R290; kg/m, l/m: bore 13.0 mm), «15 x 1.5 … 0.566 0.113»
# (bore 12.0 mm), «… made from the standardized material Cu-DHP». No sheet prints the conductivity of a half-hard or
# hard tube: the band 43 (DKI, high P) to 49.3 MS/m (CDA) is taken, Wieland's 46 as typical (an assumption, stated).
CU_DHP = {"sigma_band": (43e6, 49.3e6), "sigma_typical": 46e6, "density": 8940.0, "tcr_band": (0.00275, 0.00354),
          "tubes": {"15x1.0": (0.0065, 0.0075), "15x1.5": (0.0060, 0.0075)}}

# Aluminium EN AW-6060 (AlMgSi). Hydro, «Werkstoffdatenblatt … EN AW-6060» (Rev.4 03/2023, sha256 5466142969dd6050…):
# «T6 200 32» (thermal conductivity W/(m K), electrical resistivity nΩm: 31.25 MS/m), density «2,70», «Quelle: MNC
# Handbok nr 12, version 2, SIS, 1989. Typische Eigenschaften bei Raumtemperatur 20°C». thyssenkrupp Materials
# Services, «Werkstoffdatenblatt EN AW-6060» (03.2020, sha256 590597e7b58296f1…): «2,70 34–38 200–220 898 69500 26100»
# (kg/dm³, MS/m, …; no temper named). Aalco, «6060 - T5 Extrusions» (datasheet 144, sha256 0c214f3c0783830a…): «54 %
# IACS», «0.032 x10^-6 Ω .m» (31.3 MS/m). The band 31–38 MS/m (temper unknown), 31.25 MS/m typical for T5/T6.
AL_6060 = {"sigma_band": (31.0e6, 38.0e6), "sigma_typical": 31.25e6, "density": 2700.0}

# Copper Cu-ETP (CW004A, C11000), the copper of wires. Deutsches Kupferinstitut, «DKI Werkstoff-Datenblätter: Cu-ETP»
# (Stand 2005; kupfer.de, Cu-ETP.pdf, sha256 8bcc8ada88ebbf6b…, read 2026-12-26): «3.1 Dichte» «20 8,93» (°C, g/cm³);
# «3.3 Längenausdehnungskoeffizient» «von 20 bis 100 16,8», «von 20 bis 200 17,3», «von 20 bis 300 17,7» (10⁻⁶/K);
# «3.4 Spezifische Wärmekapazität» «-150 0,282», «-50 0,361», «20 0,386», «100 0,393», «200 0,403», «300 0,415» (J/(g K));
# «3.5 Wärmeleitfähigkeit» «-100 435», «20 394», «100 385», «200 381», «300 377» (W/(m K)); «3.9 Elastizitätsmodul» «20 110
# geglüht», «20 130», «100 126», «200 122», «300 116» (kN/mm², «kaltumgeformt»). The resistance is the IACS standard's
# (``core.data.COPPER_IACS``: 1.7241 µΩ cm, 0.00393 K⁻¹ at 20 °C, the sheet's own coefficient, «Gültig von -100 bis 200 °C»):
# the sheet's resistivities are printed to two digits, «20 0,018 geglüht», «100 0,023», «200 0,03» (Ω mm²/m), and agree with
# it. Its «300 0,042» («24» MS/m) does not: the line gives 0.0362 there, Roeser's measurements (``COPPER_ROESER_R_OVER_R0``)
# 0.0365, Matula's recommended values (J. Phys. Chem. Ref. Data 8, 1147 (1979), Table 2: 3.090 and 3.792·10⁻⁸ Ω m at 500 and
# 600 K; srd.nist.gov/JPCRD/jpcrd155.pdf, sha256 37b6cd4c5d41d72c…, read 2026-12-26) 0.0360: the sheet stands alone,
# 15–17 % above them, and the line is kept. The emittance is copper's own row of Lienhard and Lienhard's Table 10.1 (quoted
# above): 0.02 highly polished, 0.12–0.15 slightly polished to dull, 0.76 black oxidised; "dull" is the band's middle.
CU_ETP = {"density": 8930.0, "expansion": 16.8e-6, "expansion_mean": ((100.0, 16.8e-6), (200.0, 17.3e-6), (300.0, 17.7e-6)),
          "cp": ((-150.0, 282.0), (-50.0, 361.0), (20.0, 386.0), (100.0, 393.0), (200.0, 403.0), (300.0, 415.0)),
          "k": ((-100.0, 435.0), (20.0, 394.0), (100.0, 385.0), (200.0, 381.0), (300.0, 377.0)),
          "E_soft": 110e9, "E_hard": 130e9, "data_range_C": (-100.0, 300.0)}
EMITTANCE_COPPER = {"low": 0.02, "dull": 0.135, "high": 0.76, "dull_band": (0.12, 0.15)}


def cu_etp_resistance_ratio(t_C, tcr="typical", extrapolate: bool = False):
    """R(t)/R(+20 °C) of a copper wire and its derivative (1/K): the line 1 + α(t − 20) with the IACS coefficient 0.00393
    ("typical"; accepted from −100 to 500 °C, ``core.data.copper_resistance_ratio``) or a number α. ``extrapolate`` as for
    ISOTAN."""
    lo, hi = D.COPPER_IACS["range_C"]
    t = np.asarray(t_C, float) if extrapolate else _check(T("copper's resistance"), t_C, lo, hi, "°C")
    a = D.COPPER_IACS["alpha20"] if tcr == "typical" else float(tcr)
    r, dr = 1.0 + a * (t - 20.0), np.full_like(t, a)
    return (float(r), float(dr)) if r.ndim == 0 else (r, dr)


def cu_etp_enthalpy(t_C):
    """h(t) − h(20 °C) (J/kg) and the specific heat c_p(t) (J/(kg K)) of Cu-ETP: c_p linear between the printed values, the
    end segments continued."""
    x, c = (np.array(v, float) for v in zip(*CU_ETP["cp"]))
    h = np.concatenate([[0.0], np.cumsum(0.5 * (c[1:] + c[:-1]) * np.diff(x))])
    h -= h[x == 20.0]
    t = np.asarray(t_C, float)
    k = np.clip(np.searchsorted(x, t, side="right") - 1, 0, x.size - 2)
    s = (c[k + 1] - c[k]) / (x[k + 1] - x[k])
    d = t - x[k]
    cp, H = c[k] + s * d, h[k] + d * (c[k] + 0.5 * s * d)
    return (float(H), float(cp)) if t.ndim == 0 else (H, cp)


def cu_etp_conductivity(t_C):
    """The thermal conductivity (W/(m K)) between the printed values (linear; constant outside −100…300 °C)."""
    t, k = zip(*CU_ETP["k"])
    return float(np.interp(t_C, t, k))


DATASETS = {
    "isotan": {
        "title": T("ISOTAN (constantan, CuNi44): resistivity and its temperature dependence, thermal data"),
        "statement": T("Resistivity 49 µΩ cm (±10 %) at +20 °C and the wire table's resistances per metre with their "
                       "limits; the resistance against temperature as the sheet's curve 1 (Graphs 1 and 2, digitised "
                       "from the vector drawing, a fifth-degree polynomial in t − 20 °C, residuals ≤ 0.0072 %), "
                       "continued "
                       "through the reference values at +400 and +500 °C; the temperature-coefficient band of DIN "
                       "17471 (−80 to +40 ppm/K, +20 to +105 °C); density 8.90 g/cm³, specific heat 0.41 J/(g K) and "
                       "thermal conductivity 23 W/(m K) at +20 °C."),
        "validity": T("the curve is the sheet's typical («ideal») one: its two drawings differ by up to 0.07 %, a "
                      "supplied wire lies within ±40 ppm/K of +20 °C (DIN 17471 allows −80 to +40 ppm/K); above +300 "
                      "°C only the reference values (1 part in 295); the specific heat and thermal conductivity are "
                      "printed at +20 °C only and used as constants"),
        "basis": [T("Isabellenhütte: ISOTAN data sheet (issue 04-October-2022)")],
        "checked": T("against the downloaded sheet: every quoted value; the fit against the digitised curve, the "
                     "reference values and the wire table (lfphys/tests/test_resistance_wire.py)"),
    },
    "cuzn37": {
        "title": T("CuZn37 (brass): resistivity, temperature coefficient, thermal data"),
        "statement": T("Conductivity 15 MS/m at 20 °C (16 MS/m or more for soft material by Aurubis), the "
                       "temperature coefficient 0.0017 K⁻¹ from 0 to 100 °C and the resistivity ratio 0.083/0.066 at "
                       "200 °C (Deutsches Kupferinstitut); density 8.44 g/cm³; specific heat 0.377 J/(g K) at 20 °C "
                       "with a fitted rise through the printed mean values to 500 °C; thermal conductivity 120 and "
                       "142 W/(m K) at 20 and 200 °C."),
        "validity": T("the temperature coefficient as printed to two digits and only from 0 to 100 °C; above, the "
                      "line to the 200 °C resistivity (two digits); the brass of a school apparatus is not specified "
                      "beyond «brass»: CuZn37 is an assumption"),
        "basis": [T("Deutsches Kupferinstitut: Werkstoff-Datenblatt CuZn37 (2005)"),
                  "Schlenk; Lamineries Matthey (v22E); Aurubis (PNA 243): CuZn37 data sheets"],
        "checked": T("against the downloaded sheets: every quoted value (lfphys/tests/test_resistance_wire.py)"),
    },
    "air_1atm": {
        "title": T("Dry air at atmospheric pressure, 250–1000 K: heat capacity, viscosity, thermal conductivity"),
        "statement": T("Lienhard and Lienhard's Table A.6 (from the reference equations of Lemmon et al.), "
                       "interpolated by monotone cubic Hermite polynomials in ln T; the density from the ideal gas "
                       "law (core.data's air)."),
        "validity": T("250–1000 K; the table's uncertainties: c_p 0.2–2 %, µ 0.3–3 %, k 2–5 %; the transport "
                      "properties taken independent of pressure (dilute gas)"),
        "basis": ["Lienhard and Lienhard, A Heat Transfer Textbook, 6th ed. (v6.00, 2024), Table A.6",
                  "Lemmon and Jacobsen, Int. J. Thermophys. 25, 21 (2004)"],
        "checked": T("every printed row reproduced; the printed density and Prandtl number recomputed "
                     "(lfphys/tests/test_resistance_wire.py)"),
    },
    "emittance_copper_alloys": {
        "title": T("Total emittance of brass surfaces, polished to oxidised"),
        "statement": T("0.03 (highly polished, 260 °C), 0.22 (dull plate), 0.46–0.56 (oxidised, 40–260 °C); used as "
                       "the band 0.03–0.56 for brass and constantan wires."),
        "validity": T("typical surfaces, not a measured wire; for constantan no value was found and brass's band is "
                      "assumed"),
        "basis": ["Lienhard and Lienhard, A Heat Transfer Textbook, 6th ed., Table 10.1 (Sparrow and Cess 1978)"],
        "checked": T("against the downloaded text (lfphys/tests/test_resistance_wire.py)"),
    },
    "ndfebn42": {
        "title": T("NdFeB grade N42 (sintered): remanence band, density; cylinders of a named seller"),
        "statement": T("Remanence 1.29–1.32 T (supermagnete) and 1.30 T min, 1.33 T typical (Eclipse Magnetics), its "
                       "temperature coefficient −0.11 %/K, density 7.5 g/cm³, max. working temperature 80 °C; ALB "
                       "Materials' axially magnetised N42 cylinders Ø15 × 30, Ø12 × 12 and Ø10 × 20 mm with their "
                       "printed masses 39.761, 10.179 and 11.781 g and ±0.1 mm."),
        "validity": T("a grade's band, not a measured magnet; the printed masses are the nominal volume × 7.50 g/cm³; "
                      "µ₀M of a magnet taken as its remanence (core.em.induction's idealisation)"),
        "basis": [T("supermagnete: physical magnet data (N42 row)"),
                  T("Eclipse Magnetics: sintered NdFeB magnets, characteristic properties (2011)"),
                  T("ALB Materials: cylinder magnets D15x30mm, D12x12mm, C-D10H20-N42")],
        "checked": T("transcribed and searched in the downloaded pages in step E-IND; the test checks the masses "
                     "against the nominal volumes (lfphys/tests/test_induction.py)"),
    },
    "alnico5": {
        "title": T("Alnico 5, cast and sintered: demagnetisation curve, recoil permeability, density"),
        "statement": T("Cast (Arnold): remanence 1.25 T, normal coercivity 51 kA/m, (BH)max 43.8 kJ/m³, recoil permeability "
                       "3.7, density 7.31 g/cm³ as printed, and 20 points of the drawn demagnetisation curve; sintered (Eclipse "
                       "Magnetics): 1.15 T, 48 kA/m, 34 kJ/m³, and 21 points of the sheet's example curve, which names no grade."),
        "validity": T("typical values of a grade, not a measured magnet: which grade a school bar of «AlNiCo5» is, its "
                      "seller does not say. The curve is read to 0.1 kA/m and 2.5 mT (half the drawn line). The sintered grade's "
                      "curve is an assumption between two shapes scaled to its printed remanence and coercivity: the cast "
                      "one (energy product 11 % above the printed one) and the maker's example (8 % below it); so is its "
                      "recoil permeability. Room temperature"),
        "basis": [T("Arnold Magnetic Technologies: Cast Alnico Permanent Magnets (brochure 101117), p. 6.5"),
                  T("Eclipse Magnetics: Alnico Magnets (2013), row Alnico5_FLNG34 and the figure of page 1"),
                  T("supermagnete: article EDU-7 (bar magnet 60 × 15 × 6 mm, AlNiCo5, 37 g)")],
        "checked": T("the curve's own remanence, coercivity and energy product against the printed row "
                     "(lfphys/tests/test_magnet_data.py)"),
    },
    "ferrite_y30": {
        "title": T("Hard ferrite Y30 (C5): remanence, coercivities, their band and the curve they imply"),
        "statement": T("C5: remanence 380 mT, normal and intrinsic coercivity 191 and 199 kA/m, (BH)max 27.0 kJ/m³; Y30: "
                       "370–400 mT, 175–210 and 180–220 kA/m, 26.0–30.0 kJ/m³; density 4.9–5.1 g/cm³; temperature coefficients "
                       "−0.2 %/K and +0.27 %/K (Eclipse Magnetics)."),
        "validity": T("a grade's band, not a measured magnet; the recoil permeability 1.06 (1.05–1.1) is read off the maker's "
                      "example curve, which names no grade, and agrees with the printed energy products; the curve is a "
                      "straight recoil line to a knee and a straight fall of the polarisation, the knee placed by the two printed "
                      "coercivities: the example's corner is rounder"),
        "basis": [T("Eclipse Magnetics: Ferrite Magnets / Ceramic Magnets (2013), rows Y30 and C5 and the figure of page 1")],
        "checked": T("both coercivities and the energy product recomputed from the curve against the printed values "
                     "(lfphys/tests/test_magnet_data.py)"),
    },
    "cu_dhp": {
        "title": T("Copper Cu-DHP (CW024A, C12200), plumbing tube copper: conductivity band, density"),
        "statement": T("Conductivity 43 MS/m at 20 °C (Deutsches Kupferinstitut, 0.042 % P) to 49.3 MS/m (85 % IACS, "
                       "Copper Development Association), 46 MS/m typical (Wieland; Aurubis ≥ 46 MS/m soft); the "
                       "temperature coefficient 0.00275–0.00354 K⁻¹; density 8.94 g/cm³; EN 1057 tubes 15 × 1.0 and "
                       "15 × 1.5 mm (Wieland's catalogue)."),
        "validity": T("no sheet prints a half-hard or hard tube's conductivity (cold work lowers it): the band is the "
                      "sheets' spread, an assumption"),
        "basis": [T("Deutsches Kupferinstitut: Werkstoff-Datenblatt Cu-DHP (2005)"),
                  T("Aurubis PNA 219; Wieland K19 and plumbing tube catalogue; Copper Development Association C12200")],
        "checked": T("transcribed and searched in the downloaded sheets in step E-IND; the test checks the "
                     "derived values' consistency (lfphys/tests/test_induction.py)"),
    },
    "al_6060": {
        "title": T("Aluminium EN AW-6060: conductivity band, density"),
        "statement": T("Resistivity 32 nΩ m in T6 (Hydro: 31.25 MS/m), 54 % IACS in T5 (Aalco), 34–38 MS/m without "
                       "a temper (thyssenkrupp); density 2.70 g/cm³."),
        "validity": T("the band 31–38 MS/m: a tube's temper is not known"),
        "basis": [T("Hydro: Werkstoffdatenblatt EN AW-6060 (Rev.4 2023); thyssenkrupp Materials Services (2020); "
                    "Aalco 6060-T5")],
        "checked": T("transcribed and searched in the downloaded sheets in step E-IND; the test checks the "
                     "derived values' consistency (lfphys/tests/test_induction.py)"),
    },
    "cu_etp": {
        "title": T("Copper Cu-ETP (CW004A), wires: density, thermal and elastic data, emittance"),
        "statement": T("Density 8.93 g/cm³; specific heat 0.386, 0.393, 0.403, 0.415 J/(g K) and thermal conductivity "
                       "394, 385, 381, 377 W/(m K) at 20, 100, 200, 300 °C, 0.361 J/(g K) at −50 °C and 435 W/(m K) at "
                       "−100 °C; linear expansion 16.8·10⁻⁶ K⁻¹ from 20 to "
                       "100 °C; Young's modulus 110 GPa annealed, 130 GPa cold-worked (Deutsches Kupferinstitut); the "
                       "resistance by the annealed copper standard (IACS); total emittance 0.02 highly polished, "
                       "0.12–0.15 slightly polished to dull, 0.76 black oxidised."),
        "validity": T("typical values of a grade; a wire's temper is not known (Young's modulus 110 to 130 GPa) and its "
                      "surface neither; the specific heat linear between the printed values; the sheet's own resistivity "
                      "at 300 °C, 0.042 µΩ m, is not used: the standard's line gives 0.036 there, as Roeser's and "
                      "Matula's values do"),
        "basis": [T("Deutsches Kupferinstitut: Werkstoff-Datenblatt Cu-ETP (2005)"),
                  "Lienhard and Lienhard, A Heat Transfer Textbook, 6th ed., Table 10.1 (Sparrow and Cess 1978)"],
        "checked": T("against the downloaded sheet: every quoted value (lfphys/tests/test_resistance_wire.py)"),
    },
}
