# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Measured data for a heated resistance wire (EX4 design §2.3, step E-W): the resistance alloys ISOTAN (constantan,
CuNi44) and CuZn37 (brass) as their makers' and the copper institute's data sheets print them, dry air's transport
properties at atmospheric pressure from 250 to 1000 K, and the total emittance of copper-alloy surfaces.

Every number below is transcribed from a downloaded text (the file's sha256 prefix in the comment); digitised curves
say how they were read. The record of the step (downloads, scripts, outputs): the EX4 E-W notes, see
``lfphys/sources/explore_EX4_2026-12-07_design.md`` §2.3 and the integration step's record.
"""

from __future__ import annotations

import math

import numpy as np

from lfphys import i18n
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
}
