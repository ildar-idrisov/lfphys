# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""theories.models.free_electrons (EX3 electricity design §2.6, §2.9, §4.2): the Drude–Sommerfeld numbers against
closed forms reached by other routes (1e-12), copper's data read back from its sources, the design's numbers of the
u46 bench, a tagged electron's exact moments against its exact flights (seeded; the samples' 4σ), the Johnson–Nyquist
noise against the crossing count, and the Hall coefficient against Drude's equation of motion integrated in time."""

import math

import numpy as np
import pytest
from scipy import constants as sc
from scipy.integrate import solve_ivp

from lfphys.codes import code_of
from lfphys.i18n import is_t
from lfphys.theories.models import free_electrons as FE

CU = FE.METALS["copper"]
N_CU = FE.electron_density(CU)
RHO = CU.resistivity


def _within(sample_value, exact, se, k=4.0):
    assert abs(sample_value - exact) <= k * se, (sample_value, exact, se, (sample_value - exact) / se)


def _var_se(x):
    """The sample variance and its standard error from the sample's own fourth central moment."""
    d = x - x.mean()
    m2 = np.mean(d * d)
    m4 = np.mean(d ** 4)
    return m2, math.sqrt((m4 - m2 * m2) / x.size)


# ------------------------------------------------------------------------------------------------ data and closed forms
def test_copper_values_read_back_from_their_sources():
    # NBS Handbook 100: «Volume resistivity of annealed copper at 20 °C=100/58=1.7241 microhm-cm»,
    # «Density of copper at 20 °C=8.89 g/cm3»; CIAAW «A r (Cu) = 63.546(3)»
    assert CU.resistivity == pytest.approx(1.7241e-8, rel=3e-5) and CU.resistivity == 100.0 / 58.0 * 1e-8
    assert CU.density == 8890.0 and CU.valence == 1 and CU.temperature == 293.15
    assert CU.molar_mass / sc.physical_constants["molar mass constant"][0] == pytest.approx(63.546, rel=1e-15)
    assert is_t(CU.title) and "1.7241 microhm-cm" in str(CU.source) and "63.546(3)" in str(CU.source)


def test_electron_gas_against_closed_forms_by_other_routes():
    n = N_CU
    # n = ρ_m/(A_r m_u): the atomic mass constant instead of N_A/M_u (CODATA keeps M_u = N_A m_u)
    # (CODATA rounds m_u to 3.1e-10 relative, so the two routes differ by 1.6e-12)
    assert n == pytest.approx(8890.0 / (63.546 * sc.m_u), rel=1e-11)
    # the Fermi sphere holds N = V(2mE_F/ħ²)^{3/2}/(3π²) electrons (two spins): E_F from it, v_F = √(2E_F/m)
    ef = sc.hbar ** 2 / (2 * sc.m_e) * (3 * math.pi ** 2 * n) ** (2 / 3)
    assert FE.fermi_energy(n) == pytest.approx(ef, rel=1e-12)
    assert FE.fermi_speed(n) == pytest.approx(math.sqrt(2 * ef / sc.m_e), rel=1e-12)
    assert FE.fermi_temperature(n) == pytest.approx(ef / sc.k, rel=1e-12)
    kf = FE.fermi_wavevector(n)
    assert n == pytest.approx(kf ** 3 / (3 * math.pi ** 2), rel=1e-12)
    tau = FE.relaxation_time(n, RHO)
    assert n * sc.e ** 2 * tau / sc.m_e * RHO == pytest.approx(1.0, rel=1e-12)       # σ = ne²τ/m = 1/ρ
    assert FE.mean_free_path(n, RHO) == pytest.approx(FE.fermi_speed(n) * tau, rel=1e-12)
    assert FE.mobility(n, RHO) == pytest.approx(1 / (n * sc.e * RHO), rel=1e-12)      # σ = neµ
    # Einstein's relation of the degenerate gas: σ = e² g(E_F) D with g = 3n/(2E_F)
    g = 3 * n / (2 * ef)
    assert FE.diffusion_constant(n, RHO) == pytest.approx(1 / RHO / (sc.e ** 2 * g), rel=1e-12)
    # arrays pass through
    arr = FE.fermi_speed(np.array([n, 8 * n]))
    assert arr[1] / arr[0] == pytest.approx(2.0, rel=1e-14)


def test_design_numbers_of_copper_reproduced():
    """The design's §2.7 and §4.2 (``ex3e_devices.py`` (A)), every printed digit."""
    w = FE.wire_numbers(CU, 1.0, 1e-6)
    assert f"{w['n']:.4e}" == "8.4249e+28"
    assert f"{abs(w['v_d']) * 1e3:.4f}" == "0.0741" and f"{abs(w['v_d']) * 60e3:.2f}" == "4.45"
    assert f"{w['field'] * 1e3:.3f}" == "17.241"
    assert f"{w['v_F']:.4e}" == "1.5701e+06" and f"{w['tau']:.4e}" == "2.4430e-14"
    assert f"{w['mean_free_path'] * 1e9:.2f}" == "38.36" and f"{w['D']:.5f}" == "0.02007"
    assert f"{w['v_d_over_v_F']:.3e}" == "4.719e-11" and f"{w['electrons_per_second']:.4e}" == "6.2415e+18"
    assert f"{w['electrons_per_metre']:.3e}" == "8.425e+22" and f"{w['charge_per_metre']:.4e}" == "1.3498e+04"
    assert f"{math.sqrt(2 * w['D']):.3f}" == "0.200"
    assert f"{abs(FE.drift_velocity(0.26, 0.5e-6, N_CU)) * 1e3:.4f}" == "0.0385"
    assert f"{abs(FE.drift_velocity(10.0, 2.5e-6, N_CU)) * 1e3:.4f}" == "0.2963"
    # the Lab work's ways (§4.2): σ of the mean of N tagged electrons against the drift
    vd = abs(w["v_d"])
    for n_el, t, sig_um, pct in ((1e10, 1.0, "2", "2.7"), (1e8, 60.0, "155", "3.49"), (1e6, 1.0, "200", "270")):
        sig = math.sqrt(FE.displacement_moments(t, w["tau"], w["v_F"], w["v_d"])["var_parallel"] / n_el)
        assert f"{sig * 1e6:.3g}" == sig_um and f"{sig / (vd * t) * 100:.3g}" == pct
    # the diameter taken for the radius: A four times too large, n four times too small; v_F taken for the drift
    n_wrong = 1.0 / (sc.e * vd * (4 * 1e-6))
    assert n_wrong / w["n"] == pytest.approx(0.25, rel=1e-12)
    assert f"{w['v_F'] / vd:.2g}" == "2.1e+10"
    # Fermi energy and temperature of copper in the free-electron model
    assert f"{w['E_F_eV']:.3f}" == "7.008" and f"{w['T_F']:.4g}" == "8.132e+04"


def test_drift_sign_and_i_equals_nqva():
    v = FE.drift_velocity(2.5, 1.5e-6, N_CU)
    assert v < 0                                                     # electrons drift against the current
    assert N_CU * (-sc.e) * v * 1.5e-6 == pytest.approx(2.5, rel=1e-14)
    assert FE.drift_velocity(-2.5, 1.5e-6, N_CU) == pytest.approx(-v, rel=1e-15)
    assert FE.drift_velocity(1.0, 1e-6, 1e24, q=sc.e) > 0           # positive carriers drift with it
    # Drude's drift −eτE/m in the field ρJ is the same velocity
    tau = FE.relaxation_time(N_CU, RHO)
    assert -sc.e * tau * FE.field_in_wire(2.5, 1.5e-6, RHO) / sc.m_e == pytest.approx(v, rel=1e-12)


def test_classical_thermal_speed_is_the_wrong_one():
    v = FE.classical_thermal_speed(293.15)
    assert v == pytest.approx(math.sqrt(3 * sc.k * 293.15 / sc.m_e), rel=1e-15)
    assert f"{v:.3e}" == "1.155e+05" and f"{FE.fermi_speed(N_CU) / v:.1f}" == "13.6"   # the ABOUT's numbers


def test_bad_inputs_are_refused():
    for f, a in ((FE.fermi_speed, (0.0,)), (FE.relaxation_time, (N_CU, -1.0)), (FE.drift_velocity, (1.0, 0.0, N_CU)),
                 (FE.johnson_current_psd, (0.0, 300.0)), (FE.hall_voltage, (1.0, 1.0, 0.0, -7e-11))):
        with pytest.raises(ValueError):
            f(*a)
    with pytest.raises(ValueError):
        FE.displacement_moments(-1.0, 1.0, 1.0)


# ------------------------------------------------------------------------------------------------ a tagged electron
def test_moments_limits():
    m = FE.displacement_moments(np.array([0.0, 1e-9, 1e6]), 1.0, 3.0, 0.5)
    assert m["mean"][0] == 0.0 and m["var_parallel"][0] == 0.0
    # short times: ballistic, var = (v_F²/3 + v_d²) t² (the first flight not yet ended)
    assert m["var_parallel"][1] == pytest.approx((3.0 + 0.25) * 1e-18, rel=1e-8)
    # long times: 2 D t with D = v_F²τ/3 (+ v_d²τ along the field), less the constant 2τ²(...)
    assert m["var_perp"][2] == pytest.approx(2 * 3.0 * (1e6 - 1), rel=1e-14)
    assert m["excess_kurtosis"][2] == pytest.approx(-1.2e-6, rel=1e-5)
    # one flight (t → 0): x = v_F t cos θ, cos θ uniform: excess kurtosis 9/5 − 3 = −1.2
    assert m["excess_kurtosis"][1] == pytest.approx(-1.2, rel=1e-8)
    assert FE.displacement_moments(0.0, 1.0, 1.0)["excess_kurtosis"] == -1.2
    # the series below s = 1 and the closed form above meet
    k = FE.displacement_moments(np.array([1.0 - 1e-12, 1.0 + 1e-12]), 1.0, 1.0)["excess_kurtosis"]
    assert k[0] == pytest.approx(k[1], rel=1e-10)
    h = FE.displacement_moments(np.array([0.1 - 1e-12, 0.1 + 1e-12]), 1.0, 1.0)["var_perp"]
    assert h[0] == pytest.approx(h[1], rel=1e-10)


@pytest.mark.parametrize("t", [0.7, 3.0, 50.0])
def test_flights_without_field_against_exact_moments_and_kurtosis(t):
    """The variance along and across, the mean 0 and the exact excess kurtosis (−0.99, −0.52, −0.025 at 0.7τ, 3τ, 50τ),
    each within the sample's 4σ (the kurtosis's σ from 40 batches); 200 000 electrons, 40 000 at 50τ."""
    rng = np.random.default_rng(int(t * 10))
    n_el = 40_000 if t > 10 else 200_000
    d = FE.flights(t, n_el, 1.0, 1.0, 0.0, rng)
    m = FE.displacement_moments(t, 1.0, 1.0, 0.0)
    for ax, key in ((0, "var_parallel"), (1, "var_perp"), (2, "var_perp")):
        x = d[:, ax]
        _within(x.mean(), 0.0, math.sqrt(m[key] / n_el))
        v, se = _var_se(x)
        _within(v, m[key], se)
    for ax in range(3):
        b = d[:, ax].reshape(40, -1)
        b = b - b.mean(axis=1, keepdims=True)
        ks = np.mean(b ** 4, axis=1) / np.mean(b ** 2, axis=1) ** 2 - 3.0
        _within(ks.mean(), m["excess_kurtosis"], ks.std(ddof=1) / math.sqrt(ks.size))
    if t < 10:      # resolved: not the normal law; at 50τ the kurtosis is already within the sample's noise
        assert m["excess_kurtosis"] < -0.4


@pytest.mark.parametrize("t", [0.5, 20.0])
def test_flights_with_a_field_against_exact_moments(t):
    """An exaggerated field (v_d = 0.3 v_F) so that the drift and its v_d² in the variance are resolved; a time below τ
    and one of 20τ (the finite-time term −1 + e^{−t/τ} matters in both)."""
    rng = np.random.default_rng(2 if t < 1 else 3)
    n_el = 200_000 if t < 1 else 100_000
    a = 0.3
    d = FE.flights(t, n_el, 1.0, 1.0, a, rng)
    m = FE.displacement_moments(t, 1.0, 1.0, a * 1.0)
    _within(d[:, 0].mean(), m["mean"], math.sqrt(m["var_parallel"] / n_el))
    v, se = _var_se(d[:, 0])
    _within(v, m["var_parallel"], se)
    for ax in (1, 2):
        v, se = _var_se(d[:, ax])
        _within(v, m["var_perp"], se)
    # the v_d² term is resolved: the variance without it lies outside the sample's 4σ at 20τ
    if t > 1:
        v, se = _var_se(d[:, 0])
        assert abs(v - m["var_perp"]) > 6 * se


def test_flights_of_real_copper_electrons():
    """Copper's τ and v_F with the real field of 1 A in 1 mm², t = 1000τ: the variance 2τ²(t/τ − 1 + e^{−t/τ})v_F²/3
    within the sample's 4σ; the drift (v_d t = 1.8·10⁻¹⁵ m) far inside the noise, as the bench says."""
    rng = np.random.default_rng(4)
    w = FE.wire_numbers(CU, 1.0, 1e-6)
    tau, vf = w["tau"], w["v_F"]
    accel = -sc.e * w["field"] / sc.m_e
    assert accel * tau == pytest.approx(w["v_d"], rel=1e-12)          # v_d = aτ
    t, n_el = 1000 * tau, 20_000
    d = FE.flights(t, n_el, tau, vf, accel, rng)
    m = FE.displacement_moments(t, tau, vf, w["v_d"])
    v, se = _var_se(d[:, 0])
    _within(v, m["var_parallel"], se)
    assert m["var_parallel"] == pytest.approx(2 * w["D"] * t * (1 - 1e-3), rel=1e-9)
    assert abs(m["mean"]) < 1e-6 * math.sqrt(m["var_parallel"] / n_el)


def test_normal_law_samples():
    rng = np.random.default_rng(5)
    w = FE.wire_numbers(CU, 1.0, 1e-6)
    t = 1.0
    x = FE.sample_displacements(t, 100_000, w["tau"], w["v_F"], w["v_d"], rng)
    m = FE.displacement_moments(t, w["tau"], w["v_F"], w["v_d"])
    _within(x.mean(), m["mean"], math.sqrt(m["var_parallel"] / x.size))
    v, se = _var_se(x)
    _within(v, m["var_parallel"], se)
    means = np.array([FE.sample_mean_displacement(t, 1e10, w["tau"], w["v_F"], w["v_d"], rng) for _ in range(4000)])
    sig = math.sqrt(m["var_parallel"] / 1e10)
    _within(means.mean(), m["mean"], sig / math.sqrt(means.size))
    v, se = _var_se(means)
    _within(v, sig * sig, se)


def test_refusal_codes():
    tau, vf = FE.relaxation_time(N_CU, RHO), FE.fermi_speed(N_CU)
    rng = np.random.default_rng(0)
    for code, f, a in (("electrons.not_diffusive", FE.sample_displacements, (500 * tau, 10, tau, vf, 0.0, rng)),
                       ("electrons.not_diffusive", FE.sample_mean_displacement, (500 * tau, 1e10, tau, vf, 0.0, rng)),
                       ("electrons.sample_budget", FE.sample_displacements,
                        (1.0, FE.MAX_SAMPLES + 1, tau, vf, 0.0, rng)),
                       ("electrons.sample_budget", FE.sample_displacements, (1.0, 0, tau, vf, 0.0, rng)),
                       ("electrons.flight_budget", FE.flights, (1e-6, 10, tau, vf, 0.0, rng))):
        with pytest.raises(ValueError) as e:
            f(*a)
        assert code_of(e.value) == code and is_t(e.value.args[0])
    with pytest.raises(ValueError) as e:
        FE.sample_displacements(500 * tau, 10, tau, vf, 0.0, rng)
    assert e.value.data["r"] == pytest.approx(500.0) and e.value.data["k"] == FE.MIN_COLLISIONS


# ------------------------------------------------------------------------------------------------ noise
def test_johnson_noise_and_the_crossing_count():
    r, temp = 0.5, 300.0
    assert FE.johnson_current_psd(r, temp) == pytest.approx(4 * sc.k * temp / r, rel=1e-15)
    assert FE.johnson_voltage_psd(r, temp) == pytest.approx(FE.johnson_current_psd(r, temp) * r * r, rel=1e-15)
    # a copper wire of 1 m and 1 mm² at 20 °C
    length, area = 1.0, 1e-6
    rw = RHO * length / area
    ratio = FE.crossing_count_psd(N_CU, area) / FE.johnson_current_psd(rw, 293.15)
    tau, vf = FE.relaxation_time(N_CU, RHO), FE.fermi_speed(N_CU)
    assert ratio == pytest.approx(sc.m_e * vf * length / (4 * sc.k * 293.15 * tau), rel=1e-12)
    ef = FE.fermi_energy(N_CU)
    assert ratio == pytest.approx(ef / (2 * sc.k * 293.15) * length / FE.mean_free_path(N_CU, RHO), rel=1e-12)
    assert 1e9 < ratio < 1e10                                         # «by many orders» (§2.6): 3.6·10⁹ in power
    assert FE.crossing_count_psd(N_CU, area, v_f=vf) == pytest.approx(FE.crossing_count_psd(N_CU, area), rel=1e-15)


# ------------------------------------------------------------------------------------------------ the Hall effect
def _resistivity_by_motion(n, tau, b, q=-sc.e):
    """Drude's m dv/dt = q(E + v × B) − m v/τ integrated from rest to 60τ for E along x and along y; σ from the two
    steady currents J = nqv, ρ = σ⁻¹ (the second method)."""
    w = q * b / sc.m_e

    def rhs(_, v, ex, ey):
        return [q / sc.m_e * ex + w * v[1] - v[0] / tau, q / sc.m_e * ey - w * v[0] - v[1] / tau]

    cols = []
    for ex, ey in ((1.0, 0.0), (0.0, 1.0)):
        s = solve_ivp(rhs, (0, 60 * tau), [0.0, 0.0], args=(ex, ey), method="DOP853", rtol=1e-12, atol=1e-30)
        cols.append(n * q * s.y[:, -1])
    return np.linalg.inv(np.array(cols).T)


@pytest.mark.parametrize("b, tau", [(1.0, None), (5.0, None), (1.0, 4e-12)])
def test_hall_coefficient_against_drudes_equation_of_motion(b, tau):
    tau = FE.relaxation_time(N_CU, RHO) if tau is None else tau       # 4e-12 s: ω_cτ = 0.70, the strong-field side
    rho = FE.drude_resistivity_tensor(N_CU, tau, b)
    ref = _resistivity_by_motion(N_CU, tau, b)
    assert np.allclose(rho, ref, rtol=1e-9, atol=1e-9 * abs(rho).max())
    assert rho[1, 0] / b == pytest.approx(FE.hall_coefficient(N_CU), rel=1e-12)
    assert rho[0, 0] == pytest.approx(sc.m_e / (N_CU * sc.e ** 2 * tau), rel=1e-12)       # no magnetoresistance


def test_hall_voltage_sign_and_the_density_read_back():
    rh = FE.hall_coefficient(N_CU)
    assert rh == pytest.approx(-1 / (N_CU * sc.e), rel=1e-15) and f"{rh:.4e}" == "-7.4084e-11"
    # a copper strip 0.1 mm thick, 1 A, 1 T: |V_H| = 0.741 µV; negative: the −y edge is the lower (the electrons,
    # drifting along −x, are pushed by q v × B = (−e)(−v x̂ × B ẑ) = −evB ŷ to the −y edge)
    vh = FE.hall_voltage(1.0, 1.0, 1e-4, rh)
    assert vh < 0 and f"{abs(vh) * 1e6:.3f}" == "0.741"
    v = np.array([FE.drift_velocity(1.0, 1e-6, N_CU), 0.0, 0.0])
    force = -sc.e * np.cross(v, [0.0, 0.0, 1.0])
    assert force[1] < 0
    # E_y = R_H J B and V_H = E_y w for any width
    width = 5e-3
    assert FE.hall_field(1.0 / (width * 1e-4), 1.0, rh) * width == pytest.approx(vh, rel=1e-14)
    assert FE.density_from_hall(vh, 1.0, 1.0, 1e-4) == pytest.approx(N_CU, rel=1e-14)
    # with a measured coefficient R_H,meas the density read through −1/(ne) is n R_H,free/R_H,meas
    rh_meas = 0.75 * rh
    assert FE.density_from_hall(FE.hall_voltage(1.0, 1.0, 1e-4, rh_meas), 1.0, 1.0, 1e-4) == pytest.approx(
        N_CU / 0.75, rel=1e-14)
    assert f"{FE.cyclotron_parameter(1.0, FE.relaxation_time(N_CU, RHO)):.3e}" == "4.297e-03"
