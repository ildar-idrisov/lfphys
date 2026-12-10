# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The school benches' passive parts (EX4 design §2.3, §2.5, §2.7; step E-D4; review R-E4a): the module's values
against lines typed from the downloaded data sheets (``SHEET``; each line is searched in the documents' text by
``sources/explore_EX4_2026-12-07/ed4_quotes_check.py``, which checks the files' sha256), regression locks on the
module's tables, the curves as read from their vector drawings, the resistor's temperature
coefficient against its band and its self-heating against an independent fixed-point iteration and the circuit solver,
the capacitor's Debye network against its closed-form complex impedance (the solver's AC analysis) and its fit against
the sheet's dissipation factors, the rheostat against the closed forms of a series resistor and a divider."""

import math
import re

import numpy as np
import pytest

from lfphys.codes import code_of
from lfphys.i18n import is_t
from lfphys.theories.approx import circuits as K
from lfphys.theories.models import circuit_parts as P


# ------------------------------------------------------------------------------------------------ the E series
def test_e96_is_the_rounded_geometric_series_and_e24_as_printed():
    # second method: E96 = 10^(i/96) to three digits (the decade table's own values agree with it everywhere)
    assert len(P.E96) == 96 and all(P.E96[i] == round(100 * 10 ** (i / 96)) for i in range(96))
    assert P.E24 == (10, 11, 12, 13, 15, 16, 18, 20, 22, 24, 27, 30, 33, 36, 39, 43, 47, 51, 56, 62, 68, 75, 82, 91)


@pytest.mark.parametrize("value,series", [(10.0, {"E24", "E96"}), (4.7, {"E24"}), (47.0, {"E24"}),
                                          (1e6, {"E24", "E96"}), (470e3, {"E24"}), (200e3, {"E24", "E96"}),
                                          (4.99, {"E96"}), (0.51, {"E24"}), (5.0, set()), (0.5, set()), (12.5, set())])
def test_e_series_membership(value, series):
    assert P.e_series(value) == series


# ------------------------------------------------------------------------------------------------ PR02
# Lines of the data sheets as printed (the text extracted from the downloaded PDFs, whitespace collapsed; typed here
# from the documents, not from the module; ``ed4_quotes_check.py`` finds each one in the text). Vishay document 28729,
# rev. 08-Jul-2025 (sha256 1b65216400497850…): «TECHNICAL SPECIFICATIONS» on PDF page 1, columns PR01, PR02 Cu-LEAD,
# PR02 FeCu-LEAD, PR03 Cu-LEAD, PR03 FeCu-LEAD; page 2 «POWER»; page 8. WIMA MKS 4, edition 03.26 (sha256
# 26b7a4345799fcc0…): PDF page 1 (general data), page 2 (the 63 VDC/40 VAC column). PHYWE 06110-03 / 1726 (sha256
# e363911818ef16a6…), page 3.
SHEET = {
    "vishay_p1": ("Resistance range (1) 0.22 Ω to 1 MΩ 0.33 Ω to 1 MΩ 1 Ω to 1 MΩ 0.68 Ω to 1 MΩ 1 Ω to 1 MΩ",
                  "Resistance tolerance (2) ± 1 %; ± 5 % ± 1 %; ± 5 % ± 1 %; ± 5 % ± 1 %; ± 5 % ± 1 %; ± 5 %",
                  "Temperature coefficient ± 250 ppm/K ± 250 ppm/K ± 250 ppm/K ± 250 ppm/K ± 250 ppm/K",
                  "1Ω≤R 1W 2W 1.3 W 3W 2.5 W",
                  "R<1Ω 0.6 W 1.2 W - 1.6 W -",
                  "Thermal resistance (Rth) 135 K/W 75 K/W 115 K/W 60 K/W 75 K/W",
                  "Operating voltage, Umax. AC/DC 350 V 500 V 500 V 750 V 750 V"),
    "vishay_p2": ("Applied maximum film temperature, ϑF max. 250 °C",),
    "vishay_p8": ("The maximum permissible hot-spot temperature is 205 °C for PR01, 220 °C for PR02 and 250 °C for "
                  "PR03.",),
    "wima_p1": ("1 kHz 8x 10-3 8x 10-3 10 x 10-3", "10 kHz 15 x 10-3 15 x 10-3 –", "100 kHz 30 x 10-3 – –",
                "63 VDC 50 V 1 x 104 MΩ 3 000 sec (MΩ x F)", "Measuring time: 1 min."),
    "wima_p2": ("0.1 F 2.5 7 10 7.5 MKS4C031002A", "1.0 F 5 10.5 10.3 7.5 MKS4C041002E",
                "2.2 „ 5 11 13 10 MKS4C042203F", "4.7 „ 7 14 18 15 MKS4C044704D", "10 F 9 16 18 15 MKS4C051004J"),
    "phywe_p3": ("10 Ohm 4A 40 V", "33 Ohm 2.2 A 72.6 V", "100 Ohm 1.25 A 125 V", "330 Ohm 0.7 A 231 V",
                 "1000 Ohm 0.4 A 400 V"),
}


def _num(s):
    return [float(x) for x in re.findall(r"\d+(?:\.\d+)?", s)]


def test_pr02_against_the_sheet_as_printed():
    """Every PR02 Cu-LEAD value of the module against the sheet's lines (the second of five columns)."""
    rng, tol, tcr, p70, p70lo, rth, umax = SHEET["vishay_p1"]
    col = re.findall(r"(\d+(?:\.\d+)?) (m?)Ω to 1 MΩ", rng)[1]
    assert P.PR02["R_min"] == float(col[0]) and P.PR02["R_max"] == 1e6
    assert re.findall(r"± (\d+) %; ± (\d+) %", tol)[1] == ("1", "5") and P.PR02["tolerances"] == (0.01, 0.05)
    assert P.PR02["tcr"] == _num(tcr)[1] * 1e-6
    assert P.PR02["P70"] == _num(p70.split(" ", 1)[1])[1] and P.PR02["P70_below_1ohm"] == _num(p70lo)[2]
    assert P.PR02["R_th"] == _num(rth)[1] and P.PR02["U_max"] == _num(umax)[1]
    assert P.PR02["T_film_max"] == _num(SHEET["vishay_p2"][0])[-1]
    assert P.PR02["T_hot_spot_max"] == _num(SHEET["vishay_p8"][0].split("PR01,")[1])[0]


def test_pr02_values_regression_lock():
    """A lock on the module's PR02 table (the same literals: it catches an accidental edit, not a wrong reading;
    the reading is checked by ``test_pr02_against_the_sheet_as_printed``)."""
    d = P.PR02
    assert (d["R_min"], d["R_max"]) == (0.33, 1e6)
    assert d["tolerances"] == (0.01, 0.05) and d["tcr"] == 250e-6
    assert (d["P70"], d["P70_below_1ohm"], d["R_th"], d["U_max"]) == (2.0, 1.2, 75.0, 500.0)
    assert (d["T_hot_spot_max"], d["T_film_max"], d["tcr_tested"]) == (220.0, 250.0, (-55.0, 155.0))
    # the hot-spot curve read from the drawing: a line through the origin, 74.62 K/W, the printed 75 K/W within 0.6 %
    assert abs(d["hot_spot_curve_K_per_W"] / d["R_th"] - 1) < 0.006
    r = P.PR02Resistor(0.51, 0.05)
    assert r.P70 == 1.2 and P.PR02Resistor(1.0, 0.01).P70 == 2.0


def test_pr02_derating_curve():
    r = P.PR02Resistor(100.0, 0.01)
    assert r.limits(-55.0)["P_max"] == 2.0 and r.limits(70.0)["P_max"] == 2.0
    assert r.limits(135.0)["P_max"] == pytest.approx(1.0, rel=1e-15)
    assert r.limits(200.0)["P_max"] == 0.0 and r.limits(210.0)["P_max"] == 0.0
    with pytest.raises(ValueError) as e:
        r.limits(-60.0)
    assert code_of(e.value) == "data.out_of_range"
    # the voltage limit: √(P70·R), at most 500 V
    assert r.limits()["U_max"] == pytest.approx(math.sqrt(200.0), rel=1e-15)
    assert P.PR02Resistor(1e6, 0.05).limits()["U_max"] == 500.0


@pytest.mark.parametrize("R,tol", [(5.0, 0.05), (0.5, 0.05), (0.51, 0.01), (0.2, 0.05), (2e6, 0.05), (10.0, 0.02)])
def test_pr02_refuses_values_it_is_not_made_in(R, tol):
    with pytest.raises(ValueError) as e:
        P.PR02Resistor(R, tol)
    assert code_of(e.value) == "device.bad_parameter" and is_t(e.value.args[0])


def test_pr02_tcr_against_its_band():
    for s in (-1.0, 1.0):
        r = P.PR02Resistor(47.0, 0.05, deviation=0.3, tcr=s * 250e-6)
        for T_f in (-55.0, 20.0, 100.0, 155.0, 220.0):
            assert r.resistance(T_f) == pytest.approx(47.0 * 1.015 * (1 + s * 250e-6 * (T_f - 20.0)), rel=1e-14)
    with pytest.raises(ValueError):
        P.PR02Resistor(47.0, 0.05, tcr=251e-6)
    with pytest.raises(ValueError) as e:
        P.PR02Resistor(47.0).resistance(260.0)
    assert code_of(e.value) == "data.out_of_range"
    # every individual lies inside the band; at a power its steady resistance inside the drift band
    for seed in range(200):
        r = P.PR02Resistor(10.0, 0.05, seed=seed)
        lo, hi = r.band()["R20"]
        assert lo <= r.R20 <= hi and abs(r.tcr) <= 250e-6
        st = r.steady(I=0.3162, T_amb=25.0)
        dlo, dhi = r.drift_band(st["P"], 25.0)
        assert dlo <= st["R"] <= dhi
    # the design's figure: ±250 ppm/K × 1 W × 75 K/W = ±1.875 %
    r = P.PR02Resistor(10.0, 0.01)
    lo, hi = r.drift_band(1.0, 20.0)
    assert hi / (10.0 * 1.01) - 1 == pytest.approx(0.01875, rel=1e-12)
    assert 1 - lo / (10.0 * 0.99) == pytest.approx(0.01875, rel=1e-12)


def test_seeded_individuals_are_reproducible_and_stated():
    a, b = P.PR02Resistor(20.0, 0.05, seed=7), P.PR02Resistor(20.0, 0.05, seed=7)
    assert (a.R20, a.tcr) == (b.R20, b.tcr) and a.describe()["seed"] == 7
    assert P.PR02Resistor(20.0).R20 == 20.0 and P.PR02Resistor(20.0).tcr == 0.0


def _fixed_point(r, T_amb, I=None, U=None):
    R = r.R20
    for _ in range(200):
        P_ = I * I * R if I is not None else U * U / R
        R = r.R20 * (1 + r.tcr * (T_amb + r.R_th * P_ - 20.0))
    return R


@pytest.mark.parametrize("tcr", [-250e-6, -40e-6, 0.0, 130e-6, 250e-6])
def test_pr02_steady_self_heating_closed_forms(tcr):
    r = P.PR02Resistor(10.0, 0.05, deviation=-0.4, tcr=tcr)
    for I in (0.05, 0.2, 0.4):
        st = r.steady(I=I, T_amb=30.0)
        assert st["R"] == pytest.approx(_fixed_point(r, 30.0, I=I), rel=1e-13)
        assert st["T_film"] == pytest.approx(30.0 + 75.0 * I * I * st["R"], rel=1e-14)
    for U in (0.5, 2.0, 4.0):
        st = r.steady(U=U, T_amb=30.0)
        assert st["R"] == pytest.approx(_fixed_point(r, 30.0, U=U), rel=1e-13)
    st = r.steady(U=4.3, T_amb=20.0)      # about 1.9 W (R near 9.6 Ω): below the rating, hot spot near 165 °C
    assert not st["over_P"] and st["tcr_extrapolated"] and not st["over_hot_spot"]
    assert r.steady(U=4.5, T_amb=80.0)["over_P"]
    with pytest.raises(ValueError) as e:
        r.steady(U=6.0)                   # 3.6 W: the film above 250 °C
    assert code_of(e.value) == "data.out_of_range"


def test_self_heated_resistor_in_a_circuit():
    r = P.PR02Resistor(10.0, 0.05, deviation=0.5, tcr=-210e-6)
    c = K.Circuit()
    c.add(K.VSource("V", "s", "0", 6.0), K.Resistor("Rs", "s", "a", 5.0), r.self_heated("R1", "a", "0", T_amb=25.0))
    op = c.dc(reltol=1e-13)
    v = op["v"]["a"] if "v" in op else op["x"][c.node("a")]
    st = r.steady(U=float(v), T_amb=25.0)
    i = (6.0 - v) / 5.0
    assert i == pytest.approx(st["I"], rel=1e-10)
    # the element's Jacobian against finite differences
    e = c["R1"]
    for vv in (-3.0, 0.1, 4.0):
        g = e.evaluate(np.array([vv, 0.0]), 0.0, None)[3][0, 0]
        h = 1e-6
        fd = (e._iv(vv + h)[0] - e._iv(vv - h)[0]) / (2 * h)
        assert g == pytest.approx(fd, rel=1e-7)


def _ramp_run(V_end, tcr=250e-6):
    """A PR02 10 Ω directly across a source ramped 0 → V_end in 1 s (no other element: v(t) = V_end·t). The steps
    are held below 5 ms, so that each step crosses one event (the three lie 15–120 ms apart; several crossings in one
    step are the solver's matter, review R-E4a S1)."""
    r = P.PR02Resistor(10.0, 0.05, tcr=tcr)
    c = K.Circuit()
    c.add(K.VSource("V", "a", "0", K.Step(0.0, 0.0, V_end, rise=1.0)), r.self_heated("R1", "a", "0"))
    return c, c.transient(1.0, reltol=1e-9, hmax=5e-3)


def test_self_heated_resistor_marks_where_it_leaves_the_sheet():
    """Review R-E4a P1. A transient marks the voltage limit, the derated power and the hot spot by events at the
    times the closed forms give (R = a + c·P: P = 2 W at R = 10.375 Ω, 220 °C at P = 200/75 W and R = 10.5 Ω), and
    is refused (data.out_of_range) where the film reaches 250 °C (P = 230/75 W, R = 10.575 Ω), at that time."""
    c, tr = _ramp_run(5.5)
    out = tr.run()
    ev = [(e["kind"], e["t"]) for e in out["events"] if e["element"] == "R1"]
    want = {"over_U": math.sqrt(20.0) / 5.5, "over_P": math.sqrt(2.0 * 10.375) / 5.5,
            "over_hot_spot": math.sqrt(200.0 / 75.0 * 10.5) / 5.5}
    assert [k for k, _ in ev] == ["over_U", "over_P", "over_hot_spot"]
    for k, t in ev:
        assert t == pytest.approx(want[k], rel=1e-6, abs=1e-9)
    assert c["R1"].flags == {"over_hot_spot": True, "over_P": True, "over_U": True, "film_max": False}
    c, tr = _ramp_run(6.0)
    with pytest.raises(ValueError) as e:
        tr.run()
    assert code_of(e.value) == "data.out_of_range" and is_t(e.value.args[0])
    assert e.value.data["t"] == pytest.approx(math.sqrt(230.0 / 75.0 * 10.575) / 6.0, rel=1e-6)
    assert c["R1"].flags["film_max"]


def test_self_heated_resistor_refuses_past_the_runaway_and_checks_a_dc_point():
    """Review R-E4a P1. With α = −250 ppm/K no steady state exists above v = a/(2√|c|) = 11.547 V (10 Ω): the DC
    operating point at 12 V is refused instead of the earlier floor's R = 5.005 Ω; ``check`` gives the
    sheet's flags at a DC point and refuses with the film above 250 °C, as ``steady`` does."""
    r = P.PR02Resistor(10.0, 0.05, tcr=-250e-6)
    el = r.self_heated("R1", "a", "0")
    assert el.v_runaway() == pytest.approx(0.5 * 10.0 / math.sqrt(250e-6 * 10.0 * 75.0), rel=1e-15)
    c = K.Circuit()
    c.add(K.VSource("V", "a", "0", 12.0), el)
    with pytest.raises(ValueError) as e:
        c.dc()
    assert code_of(e.value) == "data.out_of_range"
    with pytest.raises(ValueError) as e:
        el.check(12.0)
    assert code_of(e.value) == "data.out_of_range"
    with pytest.raises(ValueError) as e:
        el.check(6.0)                                  # 3.9 W: the film near 310 °C
    assert code_of(e.value) == "data.out_of_range"
    st = el.check(4.6)
    assert st["over_P"] and st["over_U"] and not st["over_hot_spot"] and st == r.steady(U=4.6)
    # below the runaway the element is the closed form (a Newton iterate past it is not a solution)
    c = K.Circuit()
    c.add(K.VSource("V", "s", "0", 12.0), K.Resistor("Rs", "s", "a", 20.0), el)
    v = c.dc(reltol=1e-13)["v"]["a"]
    assert (12.0 - v) / 20.0 == pytest.approx(r.steady(U=v)["I"], rel=1e-10)


# ------------------------------------------------------------------------------------------------ MKS 4
def test_mks4_against_the_sheet_as_printed():
    """The tan δ maxima by class, the insulation resistance and the parts' sizes against the sheet's lines."""
    rows = SHEET["wima_p1"]
    t1k = [float(x) for x in re.findall(r"(\d+) ?x 10-3", rows[0])]
    t10k = [float(x) for x in re.findall(r"(\d+) ?x 10-3", rows[1])]
    t100k = [float(x) for x in re.findall(r"(\d+) ?x 10-3", rows[2])]
    want = (((1e3, t1k[0] * 1e-3), (1e4, t10k[0] * 1e-3), (1e5, t100k[0] * 1e-3)),
            ((1e3, t1k[1] * 1e-3), (1e4, t10k[1] * 1e-3)), ((1e3, t1k[2] * 1e-3),))
    assert P.MKS4["tan_delta"] == want
    ins = rows[3]
    assert P.MKS4["U_test"] == _num(ins)[1] and P.MKS4["r_ins_small"] == _num(ins)[2] * 10 ** 4 * 1e6
    assert P.MKS4["r_ins_tau"] == float(ins.split("MΩ ")[1].split(" sec")[0].replace(" ", ""))
    assert P.MKS4["t_measure"] == 60.0 * _num(rows[4])[0]
    for line in SHEET["wima_p2"]:
        v = _num(line.split("MKS4C")[0])
        C = v[0] * 1e-6
        k = min(P.MKS4_PARTS, key=lambda c: abs(c / C - 1))
        assert abs(k / C - 1) < 1e-12
        assert P.MKS4_PARTS[k] == ("MKS4C" + line.split("MKS4C")[1], *v[1:])


def test_mks4_values_regression_lock():
    """A lock on the module's MKS 4 table (the same literals; the reading is checked by
    ``test_mks4_against_the_sheet_as_printed``)."""
    d = P.MKS4
    assert d["tan_delta"] == (((1e3, 8e-3), (1e4, 15e-3), (1e5, 30e-3)), ((1e3, 8e-3), (1e4, 15e-3)), ((1e3, 10e-3),))
    assert d["tolerances"] == {"M": 0.2, "K": 0.1, "J": 0.05} and (d["V_dc"], d["V_ac"]) == (63.0, 40.0)
    assert P.MKS4Capacitor(0.33e-6).r_ins_min == 1e10           # 1·10⁴ MΩ up to 0.33 µF
    assert P.MKS4Capacitor(1e-6).r_ins_min == pytest.approx(3e9, rel=1e-15)   # 3000 s / 1 µF
    assert P.MKS4Capacitor(10e-6).r_ins_min == pytest.approx(3e8, rel=1e-15)
    assert P.MKS4_PARTS[1e-6][0] == "MKS4C041002E" and P.MKS4_PARTS[10e-6][4] == 15.0
    # the series inductance from the digitised resonance minima: ESL = 1/((2π f_r)² C)
    for pcm, (C, fr, _) in d["self_resonance"].items():
        assert d["esl"][pcm] == pytest.approx(1 / ((2 * math.pi * fr) ** 2 * C), rel=2e-3)
    assert P.MYLAR_TAN_DELTA == ((50.0, 0.0025), (1e3, 0.005))


@pytest.mark.parametrize("C", sorted(P.MKS4_PARTS))
def test_mks4_network_fits_the_sheet(C):
    m = P.MKS4Capacitor(C)
    pts = P.MKS4["tan_delta"][P._mks4_class(C)]
    for f, td in pts:
        # the sheet's maxima as a bridge measures them: the dielectric's loss plus 2πf·C'·R_s (C' at f within 4 % of
        # C(1 kHz), which the split used: 0.8 % of the total at most)
        assert m.tan_delta_total(f)[0] == pytest.approx(td, rel=1e-2)
        assert m.tan_delta(f)[0] == pytest.approx(td - 2 * math.pi * f * m.C * m.R_s, rel=5e-3)
    assert m.fit_residual < 5e-3
    assert m.capacitance(1e3)[0] == pytest.approx(m.C, rel=1e-12)     # C at 1 kHz is the part's
    # below 1 kHz: the film's law (Mylar: 0.0025 at 50 Hz against 0.005 at 1 kHz) on the sheet's 1 kHz value
    assert m.tan_delta(50.0)[0] / m.tan_delta(1e3)[0] == pytest.approx(0.5, rel=5e-3)
    # Kramers–Kronig: a loss rising with frequency means a capacitance falling with it (passive, causal network)
    cs = m.capacitance(np.logspace(1, math.log10(m.f_data[1]), 30))
    assert np.all(np.diff(cs) < 0) and np.all(m.dC > 0) and m.C_inf > 0


def test_mks4_fraction_and_individual():
    m = P.MKS4Capacitor(0.47e-6, "K", deviation=-1.0, tan_delta_fraction=0.5, r_ins_factor=10.0)
    assert m.C == pytest.approx(0.47e-6 * 0.9, rel=1e-15) and m.r_ins == pytest.approx(10 * 3000.0 / 0.47e-6, rel=1e-15)
    # the fraction scales the dielectric's loss (the sheet's 15·10⁻³ less the series resistance's share)
    assert m.tan_delta(1e4)[0] == pytest.approx(0.5 * (15e-3 - 2 * math.pi * 1e4 * m.C * m.R_s), rel=5e-3)
    for s in range(50):
        m = P.MKS4Capacitor(1e-6, "J", seed=s)
        lo, hi = m.band()["C"]
        assert lo <= m.C <= hi
    for bad in (dict(C_nom=0.12e-6), dict(C_nom=1e-6, tolerance="H"), dict(C_nom=1e-6, tan_delta_fraction=1.2),
                dict(C_nom=1e-6, r_ins_factor=0.5), dict(C_nom=1e-6, losses="best")):
        with pytest.raises(ValueError) as e:
            P.MKS4Capacitor(**bad)
        assert code_of(e.value) == "device.bad_parameter"


@pytest.mark.parametrize("C,esl", [(0.1e-6, False), (1e-6, True), (10e-6, False), (2.2e-6, True)])
def test_mks4_elements_against_the_closed_form_impedance(C, esl):
    """The network as circuit elements, driven by a 1 A AC current source: the solver's node voltage is Z(f); it
    must be the closed form jωL + 1/(jω(C∞ + Σ ΔC_k/(1 + jωτ_k)) + 1/R_ins)."""
    m = P.MKS4Capacitor(C, deviation=0.37)
    for rs in (False, True):
        c = K.Circuit()
        c.add(K.ISource("I", "0", "a", 0.0, ac=1.0), *m.elements("C1", "a", "0", esl=esl, rs=rs))
        f = np.logspace(0, 5.5, 23)
        z = c.ac(f)["v"]["a"]
        zc = m.impedance(f, esl=esl, rs=rs)
        # 1e-8: the absorption branches' resistances (up to 1.4·10¹⁴ Ω for 0.1 µF) cost the AC solve digits at 1 Hz
        # (measured 4.7e-9 there, 1e-14 at 300 kHz)
        assert np.max(np.abs(z / zc - 1)) < 1e-8
    # ESR and tan δ: Re Z = tan δ/(ωC') for a lossy capacitance (without leakage and inductance), closed form
    zr = m.impedance(f, esl=False, rs=False)
    w = 2 * math.pi * f
    cp, cpp = m._cprime(f)
    Y = 1j * w * cp + w * cpp + 1 / m.r_ins
    assert np.max(np.abs(zr * Y - 1)) < 1e-12
    td = m.tan_delta(f, with_leakage=True)
    assert np.max(np.abs(-zr.real / zr.imag / td - 1)) < 1e-10


def test_mks4_network_transient_against_an_independent_integration():
    """A 5 V step through 1 kΩ into the 1 µF network: the engine's TR-BDF2 against SciPy's Radau on the network's
    own equations (C∞ u̇_m = (V − u_m)/R_s − u_m/R_ins − Σ (u_m − u_k)/R_k, C_k u̇_k = (u_m − u_k)/R_k)."""
    from scipy.integrate import solve_ivp
    m = P.MKS4Capacitor(1e-6)
    Rs, V = 1e3, 5.0
    c = K.Circuit()
    c.add(K.VSource("V", "in", "0", K.Step(0.0, 0.0, V)), K.Resistor("Rs", "in", "a", Rs), *m.elements("C1", "a", "0"))
    ts = np.linspace(0.5e-3, 4e-3, 8)
    out = c.transient(4e-3, t_points=ts, reltol=1e-8, vabstol=1e-10).run()
    Rk = m.tau / m.dC

    def rhs(t, u):
        um, uk = u[0], u[1:]
        ib = (um - uk) / Rk
        return np.concatenate([[((V - um) / Rs - um / m.r_ins - ib.sum()) / m.C_inf], ib / m.dC])

    ref = solve_ivp(rhs, (0.0, 4e-3), np.zeros(1 + m.dC.size), method="Radau", t_eval=ts, rtol=1e-12, atol=1e-15)
    assert np.max(np.abs(out["v"]["a"] - ref.y[0])) < 1e-6 * V    # measured 1.1e-6 V at reltol 1e-8 (9e-8 V at 1e-10)
    # the dielectric's relaxation slows the charging against an ideal 1 µF (the loss is a delay, not an ESR):
    assert np.all(out["v"]["a"] < V * (1 - np.exp(-ts / (Rs * 1e-6))) + 1e-9)


def test_mks4_check():
    m = P.MKS4Capacitor(1e-6)
    assert not m.check(U_dc=10.0)["over_U"] and m.check(U_dc=64.0)["over_U"]
    c = m.check(U_ac_rms=40.0, f=50.0)
    assert c["U_peak"] == pytest.approx(56.0) and not c["over_U"] and not c["ac_above_rating_frequency"]
    assert m.check(U_ac_rms=10.0, f=838.0)["ac_above_rating_frequency"]
    assert m.check(U_dc=60.0, temperature=95.0)["over_U"]           # 63 V × (1 − 0.125) = 55.1 V
    with pytest.raises(ValueError) as e:
        m.check(temperature=130.0)
    assert code_of(e.value) == "data.out_of_range"


def test_mks4_series_resistance_from_the_sheets_impedance_minima():
    """R_s: the impedance curves' minima (C, f_r, |Z|) of the pin spacing, log–log between two, held outside."""
    z = P.MKS4_Z_MIN
    lo, hi = z[7.5]
    expect = lo[2] * (0.1e-6 / lo[0]) ** (math.log(hi[2] / lo[2]) / math.log(hi[0] / lo[0]))
    assert P.MKS4Capacitor(0.1e-6).R_s == pytest.approx(expect, rel=1e-12)
    assert P.MKS4Capacitor(0.68e-6).R_s == pytest.approx(0.0500, rel=1e-12)
    assert P.MKS4Capacitor(1.5e-6).R_s == pytest.approx(0.0500, rel=1e-12)     # held above the largest drawn
    assert P.MKS4Capacitor(3.3e-6).R_s == pytest.approx(0.0397, rel=1e-12)
    assert P.MKS4Capacitor(4.7e-6).R_s == pytest.approx(0.0583, rel=1e-12)
    # the minima are where the drawn reactances cancel: ESL = 1/((2π f_r)² C) as the module's inductances
    for pcm, pts in z.items():
        C, fr, _ = pts[-1]
        assert P.MKS4["esl"][pcm] == pytest.approx(1 / ((2 * math.pi * fr) ** 2 * C), rel=2e-3)


@pytest.mark.parametrize("C", sorted(P.MKS4_PARTS))
def test_mks4_typical_losses_lie_within_the_sheets_bounds(C):
    """Review R-E4a P3. The typical individual (WIMA's general guides) against the sheet's bounds, two sources of one
    maker: its total tan δ (the film's loss + 2πf·C·R_s) at the sheet's frequencies is below the printed maxima, its
    insulation resistance R_ins·C = 7.58·10⁴ s above the printed minimum; both choices are stated in describe()."""
    t = P.MKS4Capacitor(C, losses="typical")
    s = P.MKS4Capacitor(C)
    for f, td in P.MKS4["tan_delta"][P._mks4_class(C)]:
        assert t.tan_delta_total(f)[0] < td
    assert t.r_ins == pytest.approx(7.58e4 / C, rel=1e-12) and t.r_ins > s.r_ins == s.r_ins_min
    assert t.describe()["losses"] == "typical" and s.describe()["losses"] == "sheet"
    assert is_t(t.describe()["losses_title"])
    # the film's own loss is the guide's for every capacitance (the guide's example's series resistance taken as 0)
    for f, td in P.WIMA_PET["tan_delta_guide"]:
        if f <= 1e5:
            assert t.tan_delta(f)[0] == pytest.approx(td, rel=1e-2)


def test_mks4_typical_dispersion_against_wimas_capacitance_guide():
    """Review R-E4a P3. The capacitance change that Kramers and Kronig tie to the typical loss (the network is causal)
    against WIMA's separate guide «Capacitance change versus frequency»: within 0.25 % at 100 Hz–100 kHz (measured: rms
    0.13 %, largest 0.21 % at 50 kHz; the guides' reading ±0.05 %); 1 → 100 kHz −2.26 % (guide −2.42 %). The
    sheet's bounds imply twice the dispersion (0.1 µF: −4.0 %), stated in describe()."""
    m = P.MKS4Capacitor(0.1e-6, losses="typical")
    f = np.array([p[0] for p in P.WIMA_PET["dC_guide"]])
    g = np.array([p[1] for p in P.WIMA_PET["dC_guide"]])
    d = m.capacitance(f) / m.capacitance(1e3)[0] - 1
    assert np.max(np.abs(d - g)) < 2.5e-3
    assert m.describe()["dispersion"]["C(f_hi)/C(1 kHz) - 1"] == pytest.approx(-0.0226, abs=5e-4)
    b = P.MKS4Capacitor(0.1e-6).describe()["dispersion"]
    assert b["C(f_hi)/C(1 kHz) - 1"] == pytest.approx(-0.0404, abs=5e-4)
    assert b["C(50 Hz)/C(1 kHz) - 1"] == pytest.approx(0.0104, abs=5e-4)


def test_mks4_dielectric_absorption_by_wimas_method():
    """Review R-E4a P2. WIMA's method (charged 15 min at 63 V with a surge ≤ 50 mA, 50 Ω for 10 s, open 15 min,
    meter 10 GΩ) run by the circuit solver on the typical 1 µF part, against the closed form (matrix exponentials);
    the regained voltage lies in WIMA's printed 0.20–0.25 % (the fit's datum: with a meter that does not load, the
    middle); the earlier network (no branch slower than 0.32 s) regained 0.000 %."""
    m = P.MKS4Capacitor(1e-6, losses="typical")
    assert m.absorption(R_meter=math.inf) == pytest.approx(0.00225, rel=1e-3)
    da = m.absorption()
    assert 0.0020 <= da <= 0.0025
    U = 63.0
    c = K.Circuit()
    c.add(K.VSource("V", "s", "0", U),
          K.Switch("S1", "s", "a", r_on=U / 0.05, r_off=math.inf, schedule=[(900.0, False)], closed=True),
          K.Switch("S2", "a", "0", r_on=50.0, r_off=math.inf, schedule=[(900.0, True), (910.0, False)], closed=False),
          K.Resistor("Rm", "a", "0", 1e10), *m.elements("C", "a", "0"))
    out = K.Transient(c, 1810.0, start="zero", reltol=1e-6).run()
    v = out["v"]["a"]
    assert v[-1] / U == pytest.approx(da, rel=1e-4)       # measured 3.4e-6 at reltol 1e-6 (2.3e-8 at 1e-9, 84 s)
    # (the circuit keeps the meter across during the charge and the 10 s too: negligible against the source and 50 Ω)
    # the sheet's bounds (minimum insulation resistance: R_ins·C = 3000 s) leak more of it in the 15 minutes
    assert P.MKS4Capacitor(1e-6).absorption() < da


# ------------------------------------------------------------------------------------------------ the rheostat
def test_rheostat_values_against_the_sheet_and_regression_lock():
    d = P.RHEOSTATS
    for line in SHEET["phywe_p3"]:
        R, I, U = _num(line)
        k = next(k for k in d if k.startswith("phywe") and d[k]["R"] == R)
        assert (d[k]["I_max"], d[k]["U_max"]) == (I, U)
    assert [(d[k]["R"], d[k]["I_max"], d[k]["U_max"]) for k in sorted(k for k in d if k.startswith("phywe"))] == [
        (10.0, 4.0, 40.0), (33.0, 2.2, 72.6), (100.0, 1.25, 125.0), (330.0, 0.7, 231.0), (1000.0, 0.4, 400.0)]
    assert all(d[k]["tol"] == 0.10 and d[k]["P_cont"] == 160.0 for k in d if k.startswith("phywe"))
    # the table's current is the continuous power's: I = √(160 W / R) to the printed digits (10 Ω: 4 A, of 4.0)
    for k in ("phywe_06112_03", "phywe_06114_03", "phywe_06116_03", "phywe_06118_03"):
        assert d[k]["I_max"] == pytest.approx(math.sqrt(160.0 / d[k]["R"]), rel=0.03)
        assert d[k]["U_max"] == pytest.approx(d[k]["R"] * d[k]["I_max"], rel=1e-12)
    assert (d["3b_1003066"]["R"], d["3b_1003066"]["I_max"], d["3b_1003066"]["U_max"]) == (100.0, 1.8, 600.0)
    assert P.CONSTANTAN_TCR == (-80e-6, 40e-6)
    from lfphys.core.data_alloys import ISOTAN
    assert P.CONSTANTAN_TCR is ISOTAN["tcr_din"]     # one value: the alloy's data (EX4 E-W), not a copy


def _divider(x, R_L, U=6.0, key="phywe_06114_03", **kw):
    c = K.Circuit()
    rh = P.Rheostat("RH", "s", "w", "0", key, x, **kw)
    c.add(K.VSource("V", "s", "0", U), rh, K.Resistor("RL", "w", "0", R_L))
    op = c.dc(reltol=1e-13)
    return rh, op


@pytest.mark.parametrize("x", [0.0, 0.25, 0.5, 0.9, 1.0])
@pytest.mark.parametrize("R_L", [10.0, 47.0, 1e6])
def test_rheostat_divider_against_the_closed_form(x, R_L):
    rh, op = _divider(x, R_L, deviation=0.4)
    R = 100.0 * 1.04
    assert rh.R == pytest.approx(R, rel=1e-15)
    Rlow = (1 - x) * R * R_L / ((1 - x) * R + R_L)      # the wiper's section to b in parallel with the load
    U_L = 6.0 * Rlow / (x * R + Rlow)
    v = op["v"]["w"]
    assert v == pytest.approx(U_L, rel=1e-12, abs=1e-14)
    # the winding's currents and the check
    i1 = op["x"][list(op["names"]).index("RH.i1")] if "names" in op else None
    if i1 is not None:
        assert i1 * x * R == pytest.approx(6.0 - v, rel=1e-12, abs=1e-12)
        i2 = op["x"][list(op["names"]).index("RH.i2")]
        assert op["p"]["RH"] == pytest.approx(x * R * i1 ** 2 + (1 - x) * R * i2 ** 2, rel=1e-12, abs=1e-15)


@pytest.mark.parametrize("x", [0.0, 0.3, 1.0])
def test_rheostat_as_series_resistor_and_by_its_fixed_ends(x):
    # two terminals a and w: I = U/(x R + R_L); the two fixed ends: the slider changes nothing (the design's way 7)
    for wiring in ("series", "ends"):
        c = K.Circuit()
        if wiring == "series":
            rh = P.Rheostat("RH", "s", "m", "nc", "phywe_06110_03", x)
            c.add(K.VSource("V", "s", "0", 3.0), rh, K.Resistor("RL", "m", "0", 10.0))     # «nc» left open
            i_exp = 3.0 / (x * 10.0 + 10.0)
        else:
            rh = P.Rheostat("RH", "s", "nc", "m", "phywe_06110_03", x)
            c.add(K.VSource("V", "s", "0", 3.0), rh, K.Resistor("RL", "m", "0", 10.0))     # «nc» left open
            i_exp = 3.0 / 20.0
        op = c.dc(reltol=1e-13)
        assert op["v"]["m"] / 10.0 == pytest.approx(i_exp, rel=1e-9)


def test_rheostat_check_and_refusals():
    rh = P.Rheostat("RH", "a", "w", "b", "phywe_06114_03", 0.2)
    c = rh.check(1.1, 0.0)
    assert not c["over_I"] and c["over_safety_note"]
    assert rh.check(-1.3, 0.1)["over_I"]
    assert P.Rheostat("R3", "a", "w", "b", "3b_1003066").check(1.7, 1.7)["over_I"] is False
    rt = P.Rheostat("RT", "a", "w", "b", "phywe_06114_03", 0.5, tcr=-80e-6, temperature=70.0)
    assert rt.R == pytest.approx(100.0 * (1 - 80e-6 * 50.0), rel=1e-15)
    for bad in (dict(key="ld_53734"), dict(x=1.2), dict(tcr=50e-6), dict(key="3b_1003066", tcr=10e-6),
                dict(deviation=-1.5)):
        kw = {"key": "phywe_06114_03", "x": 0.5, **bad}
        with pytest.raises(ValueError) as e:
            P.Rheostat("R", "a", "w", "b", kw.pop("key"), kw.pop("x"), **kw)
        assert code_of(e.value) == "device.bad_parameter"


def test_catalogue_entries():
    assert "pr02" in P.PARTS and "wima_mks4_mks4c041002e" in P.PARTS and "rheostat_phywe_06114_03" in P.PARTS
    for k, e in P.PARTS.items():
        assert is_t(e["title"]) and is_t(e["values"]) and e["basis"]
    m = P.PARTS["wima_mks4_mks4c041002e"]["make"]("K", deviation=0.0)
    assert m.C == 1e-6 and m.code == "K"
    rh = P.PARTS["rheostat_phywe_06114_03"]["make"]("RH", "a", "w", "b", x=0.25)
    assert rh.R1 == pytest.approx(25.0)
    assert set(P.ABOUT) >= {"layer", "kind", "title", "statement", "validity", "basis", "conflicts"}
