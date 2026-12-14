# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The electric materials of lfphys.core.data (EX3 electricity design §2.3): every value read back as quoted from its
source, the laws against closed forms and second sources (NBS Handbook 100: Roeser's table; Desai's fit quoted by
Tolias; Cezairliyan and McClure's Table 2), the digitised N87 diagrams against the sheet's printed values."""

import math

import numpy as np
import pytest
from scipy.integrate import quad

from lfphys.codes import code_of
from lfphys.core import data as D


# ---------------------------------------------------------------------------------------------------- copper
def test_copper_values_as_quoted():
    c = D.COPPER_IACS
    assert c["rho20"] == 100.0 / 58.0 * 1e-8 and round(c["rho20"] * 1e8, 4) == 1.7241
    assert c["alpha20"] == 0.00393 and c["density"] == 8890.0 and c["A_r"] == 63.546
    assert c["rho_per_K"] == pytest.approx(0.00681e-8, rel=1e-12)
    assert D.COPPER_ROESER_R_OVER_R0[0] == (-100.0, 0.557) and D.COPPER_ROESER_R_OVER_R0[-1] == (500.0, 3.210)


def test_copper_wire_resistance_closed_form():
    # 1 m of 0.5 mm² at 20 °C: 1.7241e-8 / 0.5e-6 = 34.48 mΩ; at 70 °C 1 + 0.00393·50 = 1.1965 times that
    assert D.copper_wire_resistance(1.0, 0.5e-6) == pytest.approx(100 / 58 * 1e-8 / 0.5e-6, rel=1e-15)
    assert D.copper_wire_resistance(1.0, 0.5e-6, 70.0) / D.copper_wire_resistance(1.0, 0.5e-6) == \
        pytest.approx(1.1965, rel=1e-14)


def test_copper_linear_law_against_roeser_within_three_percent():
    """The IEC coefficient (measured 10–100 °C) against Roeser's high-purity sample over −100…500 °C (ratios to 0 °C)."""
    r0 = D.copper_resistance_ratio(0.0)
    dev = [D.copper_resistance_ratio(t) / r0 / r - 1.0 for t, r in D.COPPER_ROESER_R_OVER_R0]
    assert max(abs(d) for d in dev) < 0.030
    assert abs(dev[2]) < 0.004                      # 100 °C: inside the measured interval, 0.3 %


def test_copper_refuses_outside_its_data():
    with pytest.raises(ValueError) as e:
        D.copper_resistance_ratio(600.0)
    assert code_of(e.value) == "data.out_of_range"


# ---------------------------------------------------------------------------------------------------- tungsten
def test_tungsten_coefficients_as_quoted():
    W = D.TUNGSTEN
    assert W["rho_coef"] == (-0.9680, 1.9274e-2, 7.8260e-6, -1.8517e-9, 2.0790e-13)
    assert W["cp_wm"] == (21.868372, 8.068661e-3, -3.756196e-6, 1.075862e-9, 1.406637e4)
    assert W["cp_wilthan"] == (11.0, 7.152e-2)
    assert W["len_coef"] == (4.64942e-6, 2.99884e-11, 1.95525e-13)
    assert (W["density"], W["T_melt"], W["A_r"], W["T0"]) == (19250.0, 3695.0, 183.84, 293.15)
    assert D.CEZAIRLIYAN["eps_h"] == (0.2627, 2.770e-5) and D.CEZAIRLIYAN["eps_650"] == (0.3804, -5.060e-7)


def test_heat_capacity_joint_is_toliass_intersection():
    """Tolias: the White–Minges and Wilthan fits meet at «T ≃ 3080 K»; c_p is continuous there."""
    Tj = D.TUNGSTEN["T_cp_joint"]
    assert abs(Tj - 3080.0) < 5.0
    assert D._cp_wm_mass(Tj) == pytest.approx(D._cp_wilthan_mass(Tj), rel=1e-12)
    # Tolias's Wilthan fit in J/(mol K): 2.022 + 1.315e-2 T
    assert D._cp_wilthan_mass(3500.0) * 183.84e-3 == pytest.approx(2.022 + 1.315e-2 * 3500.0, rel=2e-4)


def test_enthalpy_is_the_integral_of_the_heat_capacity():
    for T in (293.15, 800.0, 2500.0, 3078.0, 3200.0, 3695.0):
        ref = quad(D.tungsten_cp, 293.15, T, points=[D.TUNGSTEN["T_cp_joint"]] if T > 3078 else None,
                   epsabs=0, epsrel=1e-13, limit=200)[0]
        assert D.tungsten_enthalpy(T) == pytest.approx(ref, rel=1e-11, abs=1e-9)


#: Desai, Chu, Bodmer, Ho, J. Phys. Chem. Ref. Data 13, 1069 (1984), Table 5 «RECOMMENDED VALUES FOR THE ELECTRICAL
#: RESISTIVITY OF TUNGSTEN» (10⁻⁸ Ω m): T, uncorrected, corrected «for the thermal expansion»
DESAI_TABLE5 = ((300, 5.44, 5.44), (500, 10.34, 10.35), (1000, 24.43, 24.51), (1500, 40.09, 40.33),
                (2000, 56.83, 57.33), (2400, 70.81, 71.63), (3000, 92.66, 94.18), (3400, 107.8, 110.0),
                (3600, 115.6, 118.3))


def test_resistivity_against_desai_both_columns():
    """The second source: Desai's recommended values, uncorrected and corrected. White and Minges's fit is the
    corrected column and, divided by l/l₀, the uncorrected one, within 0.8 % (the fit's own largest deviation from the values it fits is 0.6 %): so the expansion law
    used for the filament is the one that links Desai's two columns."""
    for T, unc, cor in DESAI_TABLE5:
        assert D.tungsten_resistivity(T) * 1e8 == pytest.approx(cor, rel=0.008)
        assert D.tungsten_resistivity_room_dims(T) * 1e8 == pytest.approx(unc, rel=0.008)


def test_resistivity_against_desais_fit():
    """Desai's polynomial (as Tolias quotes it; it fits the uncorrected column: 56.83 at 2000 K) against White and
    Minges's divided by l/l₀: within 0.8 % from 300 to 3600 K."""
    def desai(T):
        if T <= 750:
            c = (-1.06871, 2.06884e-2, 1.27971e-6, 8.53101e-9, -5.14195e-12)
        else:
            c = (-1.72573, 2.14350e-2, 5.74811e-6, -1.13698e-9, 1.1167e-13)
        return sum(ci * T ** i for i, ci in enumerate(c)) * 1e-8
    assert desai(2000.0) * 1e8 == pytest.approx(56.83, abs=0.01)
    for T in np.linspace(300.0, 3600.0, 34):
        assert D.tungsten_resistivity_room_dims(T) == pytest.approx(desai(T), rel=0.008)


def test_resistivity_against_cezairliyan_needs_the_expansion():
    """Cezairliyan and McClure's resistivity is «Based on ambient-temperature (298 K) dimensions»: it is ρ/(l/l₀). The
    expansion-referred White–Minges value meets their Table 2 within 1.5 % from 2000 to 3000 K (their 1 % and the
    fit's 2–3 %) and is closer than the uncorrected one at every row up to 3600 K."""
    for T, cp, rho, eps_h, eps650 in D.CEZAIRLIYAN_TABLE2:
        room = D.tungsten_resistivity_room_dims(T) * 1e8
        true = D.tungsten_resistivity(T) * 1e8
        assert abs(room / rho - 1) < abs(true / rho - 1)
        if T <= 3000:
            assert room == pytest.approx(rho, rel=0.015)
        # their eq. (2) reproduces their table
        a, b = D.CEZAIRLIYAN["rho"]
        assert a + b * T == pytest.approx(rho, abs=0.006)


def test_heat_capacity_and_emittance_against_cezairliyans_table():
    a = D.CEZAIRLIYAN["cp"]
    for T, cp, rho, eps_h, eps650 in D.CEZAIRLIYAN_TABLE2:
        assert sum(c * T ** i for i, c in enumerate(a)) == pytest.approx(cp, abs=0.006)     # their eq. (1)
        if T <= 3000:   # White–Minges against their measurement (2–3 %)
            assert D.tungsten_cp(T) * 183.85e-3 == pytest.approx(cp, rel=0.03)
        if eps_h is not None:
            assert D.tungsten_emittance_total(T) == pytest.approx(eps_h, abs=0.0015)
        if eps650 is not None:
            assert D.tungsten_emittance_650(T) == pytest.approx(eps650, abs=0.0015)


def test_tungsten_evaporation_against_its_tables():
    """Szwarc, Plante and Diamond (J. Res. NBS 69A, 417, 1965), as read from the scan: the recommended log₁₀(P/atm) =
    7.933 − 45087/T; their own Langmuir-method pressures (table 2) lie −17…+14 % about it (measured over line − 1); the
    evaporation rates of Langmuir and of Zwikker as Jones, Langmuir and Mackay reported them, on the 1948 IPTS (tables
    4, 3), −11…+81 % (Langmuir's 3283 K run the highest, the only point above 3183 K; 24 of the 27 above the line); the
    rate is P·√(M/2πRT) (their eq. (1), α = 1) to 10⁻⁹; CRC's equation after Alcock et al. («solid, 298 K to 2350 K», as
    Wikipedia's «Vapor pressures of the elements» quotes it) 1.05–1.12 × the line from 2000 to 2350 K and, extrapolated,
    1.30–1.50 × at 3400–3695 K; Szwarc's second-law line 0.92–0.96 × there: the band ×0.9–1.8 the validity states."""
    assert D.TUNGSTEN_EVAP["logp_atm"] == (7.933, 45087.0) and D.TUNGSTEN_EVAP["alpha"] == 1.0
    assert (2648, 0.00969) in D.TUNGSTEN_EVAP_ZWIKKER and (3283, 30.0) in D.TUNGSTEN_EVAP_LANGMUIR
    dev = [p9 * 1e-9 * 101325.0 / D.tungsten_vapor_pressure(T) - 1 for T, p9 in D.TUNGSTEN_EVAP_SZWARC]
    assert -0.17 <= min(dev) and max(dev) <= 0.15, dev
    dev = [m6 * 1e-5 / D.tungsten_evaporation_rate(T) - 1 for tab in (D.TUNGSTEN_EVAP_LANGMUIR, D.TUNGSTEN_EVAP_ZWIKKER)
           for T, m6 in tab]
    assert -0.12 <= min(dev) and max(dev) <= 0.82 and sum(x > 0 for x in dev) == 24 and len(dev) == 27, dev
    for T in (2600.0, 3000.0, 3500.0):
        m = D.tungsten_vapor_pressure(T) * math.sqrt(0.18384 / (2 * math.pi * 8.314462618 * T))
        assert D.tungsten_evaporation_rate(T) == pytest.approx(m, rel=1e-9)
    crc = lambda T: 10 ** (7.951 - 44094 / T + 1.3677 * math.log10(T))  # noqa: E731
    second = lambda T: 101325.0 * 10 ** (7.790 - 44680 / T)  # noqa: E731
    for T in (2000.0, 2200.0, 2350.0):
        assert 1.05 <= crc(T) / D.tungsten_vapor_pressure(T) <= 1.12, T
    for T in (3400.0, 3550.0, 3695.0):
        assert 1.30 <= crc(T) / D.tungsten_vapor_pressure(T) <= 1.50, T
        assert 0.92 <= second(T) / D.tungsten_vapor_pressure(T) <= 0.96, T
    with pytest.raises(ValueError) as e:
        D.tungsten_evaporation_rate(3700.0)
    assert code_of(e.value) == "data.out_of_range"


def test_tungsten_refuses_outside_its_data():
    for f, x in ((D.tungsten_resistivity, 50.0), (D.tungsten_cp, 3700.0), (D.tungsten_length_ratio, 200.0)):
        with pytest.raises(ValueError) as e:
            f(x)
        assert code_of(e.value) == "data.out_of_range"


# ---------------------------------------------------------------------------------------------------- N87
def test_n87_values_as_quoted():
    n = D.N87
    assert n["mu_i"] == 2200.0 and n["Bs"] == {25.0: 0.490, 100.0: 0.390} and n["Hc"] == {25.0: 21.0, 100.0: 13.0}
    assert n["density"] == 4850.0 and n["H_Bs"] == 1200.0
    assert n["PV_points"] == ((25e3, 0.200, 100.0, 57e3), (100e3, 0.200, 100.0, 375e3), (300e3, 0.100, 100.0, 390e3),
                              (500e3, 0.050, 100.0, 215e3))


def test_n87_magnetisation_curves_reach_the_printed_saturation():
    """The digitised mean curves at H = 1200 A/m against the printed B_S (their ends are at 1161 and 1133 A/m:
    extrapolated by the last segment): 490 mT within 1 %, 390 mT within 2 %."""
    for tab, bs in ((D.N87_BH_25C, 490.0), (D.N87_BH_100C, 390.0)):
        H, B = (np.array(v) for v in zip(*tab))
        assert np.all(np.diff(H) > 0) and np.all(np.diff(B) > 0) and H[0] == 0.0 and B[0] == 0.0
        b1200 = B[-1] + (B[-1] - B[-2]) / (H[-1] - H[-2]) * (1200.0 - H[-1])
        assert b1200 == pytest.approx(bs, rel=0.02)


def test_n87_digitised_losses_against_the_printed_points():
    """The digitised P_V curves at 100 °C against the four printed values: P_V(T) and P_V(f) at 100 kHz, 200 mT
    against 375 kW/m³; P_V(f) at 25 kHz/200 mT, 300 kHz/100 mT, 500 kHz/50 mT against 57, 390, 215 kW/m³."""
    Tg = np.array(D.N87_PV_T_GRID_C)
    assert np.interp(100.0, Tg, D.N87_PV_T_100KHZ[200]) == pytest.approx(375.0, rel=0.02)

    def pvf(B, f):
        fs, ps = (np.array(v) for v in zip(*D.N87_PV_F[(B, 100)]))
        return math.exp(np.interp(math.log(f), np.log(fs), np.log(ps)))
    assert pvf(200, 100.0) == pytest.approx(375.0, rel=0.02)
    assert pvf(200, 25.0) == pytest.approx(57.0, rel=0.06)
    assert pvf(100, 300.0) == pytest.approx(390.0, rel=0.06)
    assert pvf(50, 500.0) == pytest.approx(215.0, rel=0.06)
    # the three digitised diagrams agree with each other at 100 kHz (P_V(B) against P_V(T) at 100 °C)
    bs, ps = (np.array(v) for v in zip(*D.N87_PV_B_100KHZ_100C))
    for B in (50, 100):
        assert math.exp(np.interp(math.log(B), np.log(bs), np.log(ps))) == \
            pytest.approx(np.interp(100.0, Tg, D.N87_PV_T_100KHZ[B]), rel=0.08)


def test_the_datasets_name_their_sources():
    for key in ("copper_iacs", "tungsten_white_minges", "tungsten_cezairliyan", "tungsten_evaporation_szwarc",
                "ferrite_n87"):
        e = D.DATASETS[key]
        assert {"title", "statement", "validity", "basis", "checked"} <= set(e) and e["basis"]


def test_copper_hall_coefficient_as_quoted():
    """PHYWE LEP 5.3.03: R_H = −(0.554 ± 0.004)·10⁻¹⁰ m³/As, and it follows from the printed slope, thickness and field
    (b·d/B = −5.544·10⁻¹¹); 0.75 of the free-electron −1/(ne) of COPPER_IACS (one electron per atom)."""
    h = D.COPPER_HALL_PHYWE
    assert (h["R_H"], h["sigma"], h["thickness"], h["B"]) == (-0.554e-10, 0.004e-10, 18e-6, 0.25)
    assert h["slope_V_per_A"] * h["thickness"] / h["B"] == pytest.approx(h["R_H"], abs=0.001e-10)
    from scipy import constants as sc
    n = D.COPPER_IACS["density"] / (D.COPPER_IACS["A_r"] * sc.physical_constants["molar mass constant"][0]) * sc.N_A
    assert h["R_H"] / (-1.0 / (n * sc.e)) == pytest.approx(0.748, abs=0.002)


def test_free_electrons_read_the_one_copper_source():
    """theories.models.free_electrons builds copper from COPPER_IACS (one source of the numbers), and its molar mass
    constant is scipy's CODATA 2022 value 1.00000000105e-3 kg/mol."""
    import inspect
    from lfphys.theories.models import free_electrons as FE
    cu = FE.METALS["copper"]
    assert "COPPER_IACS" in inspect.getsource(FE)
    assert cu.density == D.COPPER_IACS["density"] and cu.resistivity == D.COPPER_IACS["rho20"]
    assert cu.molar_mass == D.COPPER_IACS["A_r"] * FE.M_U and FE.M_U == 1.00000000105e-3
    assert D.copper_resistance_ratio(20.0) == 1.0 and cu.temperature == 293.15
