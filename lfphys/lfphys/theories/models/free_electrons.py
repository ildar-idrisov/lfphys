# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The conduction electrons of a metal in the Drude–Sommerfeld model (EX3 electricity design §2.6, §4.2): every number
from the metal's measured data (``METALS``: copper from NBS Handbook 100 and CIAAW), the constants from CODATA 2022
(``scipy.constants``).

The model (SI units throughout):
* the density of conduction electrons n = z ρ_m N_A / M (z conduction electrons per atom, ρ_m the mass density, M the
  molar mass A_r·M_u);
* Sommerfeld's degenerate gas at T = 0: k_F = (3π²n)^{1/3}, v_F = ħk_F/m, E_F = ħ²k_F²/(2m), T_F = E_F/k_B (the
  density of states at E_F is g = 3n/(2E_F)); at room temperature the Fermi sphere's edge is smeared by k_B T ≪ E_F,
  which changes v_F by a relative (k_B T/E_F)² ~ 10⁻⁵ (not computed);
* Drude's relaxation time from the measured resistivity, τ = m/(n e² ρ) (σ = n e²τ/m, the time between collisions of
  the electrons at the Fermi surface), the mean free path ℓ = v_F τ, the mobility µ = eτ/m, the diffusion constant
  D = v_F²τ/3 (Einstein's relation σ = e² g D holds with it);
* a current I in a cross-section A: the current density J = I/A, the drift velocity v = I/(n q A) (q = −e: the
  electrons drift against the current), the field in the wire E = ρJ;
* **a tagged electron** (a classical thought experiment: the electrons are indistinguishable; a simplification of the
  Sommerfeld gas, whose electrons' speeds fill 0 … v_F (mean ¾ v_F) and of which only those within about k_BT of the
  Fermi energy can scatter: the tagged electron is a Fermi-surface electron, the one whose diffusion constant
  v_F²τ/3 enters the conductivity, σ = e²g(E_F)D; review 2026-12-06 U9): collisions form a
  Poisson process of rate 1/τ; after each, the electron leaves at v_F in an isotropic random direction and is
  accelerated by a = qE/m (so v_d = aτ). Started in the stationary state (its velocity at t = 0 is v_F û + a·A₀, the
  age A₀ since the last collision exponential with mean τ), its displacement along the field has exactly the mean
  v_d t and the variance 2τ²(t/τ − 1 + e^{−t/τ})(v_F²/3 + v_d²); across the field the variance without v_d²
  (``displacement_moments``; derived from the velocity's correlation (v_F²/3)e^{−|s|/τ} and the age's covariance
  τ²e^{−|s|/τ}). For t ≫ τ it is normal (the central limit over t/τ flights), with the variance → 2Dt; its excess
  kurtosis without the field is exactly 1.2(4J₁ − 10J₂)/h², h = s − 1 + e^{−s}, J₁ = s − 3 + e^{−s}(3 + 2s + s²/2),
  J₂ = s/2 − 5/4 + e^{−s}(1 + s) + e^{−2s}/4, s = t/τ (from the velocity's fourth cumulant
  (µ₄ − σ⁴)e^{−(s₄−s₁)/τ} − 2σ⁴e^{−(s₄−s₁+s₃−s₂)/τ} for ordered times, µ₄ = v_F⁴/5, σ² = v_F²/3): −1.2 at t → 0 (one
  flight, a uniform cos θ) and −1.2τ/t for t ≫ τ (the flights' durations add up to t, so a compound-Poisson estimate
  would be wrong even in sign). ``flights`` computes the exact flights (the second method);
* **the current's noise** is the Johnson–Nyquist noise of the whole conductor in equilibrium: the one-sided spectral
  density 4k_BT/R of the short-circuit current (4k_BTR of the open-circuit voltage). A count of independent electrons
  crossing a plane both ways at v_F (Poisson statistics) gives e²nv_FA instead, larger by m v_F L/(4k_BTτ)
  ((E_F/(2k_BT))·(L/ℓ)): the degenerate gas fluctuates only within k_BT of E_F, and the crossings are correlated over
  ℓ; ``crossing_count_psd`` is that wrong model, kept for the comparison;
* **the Hall effect**: for current along x and the field B along z, the transverse field E_y = R_H J_x B_z with the
  free-electron R_H = 1/(nq) = −1/(ne) at every field (one carrier type, one τ: ρ_xx does not depend on B); the Hall
  voltage across a strip of thickness d along B, V_H = E_y w = R_H I B/d (the potential of the −y edge minus that of
  the +y edge; positive R_H I B/d means the +y edge is the lower), and the density read back from it, n = IB/(q d V_H).
  A measured R_H of a real metal is a data value (step E-D) that the functions take as an argument.

Sources of the formulas, read for this module: σ = ne²τ_F/m and the drift δv = −eτE/m (King Saud University, Physics
lecture notes «The Free Electron Model», lecture 3, eqs. (11)–(13)); N = V(2mE_F/ħ²)^{3/2}/(3π²) (ibid., lecture 2,
eq. (11)); ℓ = τv (ibid., lecture 1); E_y = R_H j_x B_z, E_y = j_x B_z/(nq), V_H = R_H I_x B_z/d (Wikipedia, «Hall
effect», retrieved 2026-11-29); the Johnson–Nyquist densities 4k_BTR and I_rms = √(4k_BTΔf/R) (Wikipedia,
«Johnson–Nyquist noise», retrieved 2026-11-29; Johnson 1928, Nyquist 1928). The textbook form of all of them is
Ashcroft & Mermin, ch. 1–2 (not re-read for this module: not open). The tagged electron's moments and kurtosis are
derived here and tested against ``flights``.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from scipy import constants as sc

from lfphys.codes import coded
from lfphys.core import data as D
from lfphys.i18n import T

ABOUT = {
    "layer": "theories", "kind": "model",
    "title": T("Free electrons in a metal (Drude–Sommerfeld)"),
    "statement": T("The conduction electrons of a metal from its measured data: n = zρ_mN_A/M, the Fermi speed "
                   "v_F = ħ(3π²n)^{1/3}/m, the relaxation time τ = m/(ne²ρ) from the measured resistivity, the mean "
                   "free path v_Fτ, the diffusion constant v_F²τ/3; the drift v = I/(nqA) and the field ρJ of a "
                   "current; a tagged electron's displacement (exact mean v_dt and variance, normal for t ≫ τ) and "
                   "its exact flights; the Johnson–Nyquist noise 4k_BT/R; the Hall coefficient 1/(nq) and the Hall "
                   "voltage R_H·I·B/d."),
    "validity": T("a spherical Fermi surface, one isotropic relaxation time of the electrons at the Fermi surface, z "
                  "conduction electrons per atom (one for copper); T ≪ T_F (the thermal smearing of the Fermi sphere "
                  "not computed); the resistivity at its stated temperature; the normal law of a tagged electron for "
                  "t ≥ 1000τ (excess kurtosis −1.2τ/t); the Hall coefficient of the free-electron gas is independent "
                  "of B; the local Ohm's law needs the wire far wider than the mean free path"),
    "basis": [T("Drude–Sommerfeld conduction: σ = ne²τ_F/m and the drift −eτE/m (King Saud University, lecture "
                "notes «The Free Electron Model», lecture 3, eqs. (11)–(13)); the Fermi sphere "
                "N = V(2mE_F/ħ²)^{3/2}/(3π²) (lecture 2, eq. (11)); Ashcroft & Mermin, Solid State Physics (1976), "
                "ch. 1–2"),
              T("copper: «Volume resistivity of annealed copper at 20 °C=100/58=1.7241 microhm-cm», «Density of "
                "copper at 20 °C=8.89 g/cm3» (NBS Handbook 100, Copper Wire Tables, 1966); A_r(Cu) = 63.546(3) "
                "(CIAAW)"),
              T("the Hall coefficient E_y = R_H j_x B_z, R_H = 1/(nq) for one carrier type (Hall 1879); the thermal "
                "noise 4k_BTR (Johnson 1928, Nyquist 1928)"),
              "CODATA 2022 (scipy.constants)",
              "Drude, Ann. Phys. 306, 566 (1900); Sommerfeld, Z. Phys. 47, 1 (1928)",
              "Hall, Am. J. Math. 2, 287 (1879); Johnson, Phys. Rev. 32, 97 (1928); Nyquist, Phys. Rev. 32, 110 "
              "(1928)"],
    "conflicts": [T("real metals: the Fermi surface is not a sphere and τ depends on the direction and the energy, so "
                    "the measured Hall coefficient of copper departs from −1/(ne) and depends on the temperature and "
                    "the field (a data value, compared on the u46 bench); the electrons are indistinguishable, so a "
                    "tagged electron is a thought experiment; the shot noise of independent electrons, 2eI, is "
                    "absent in a wire much longer than the electrons' inelastic length (not modelled; the noise is "
                    "Johnson–Nyquist's)"),
                  T("Drude's classical gas gives the electrons the thermal speed √(3k_BT/m), 1.15·10⁵ m/s at 293 K, "
                    "13.6 times below the Fermi speed of copper, and so a mean free path 13.6 times too short; "
                    "Sommerfeld's degenerate gas replaces it (``classical_thermal_speed`` is that wrong "
                    "value, kept for the comparison)")],
}

E = sc.e                      # elementary charge, C (exact)
M_E = sc.m_e                  # electron mass, kg
HBAR = sc.hbar                # J s (exact)
K_B = sc.k                    # J/K (exact)
N_A = sc.N_A                  # 1/mol (exact)
M_U = sc.physical_constants["molar mass constant"][0]    # kg/mol: 1.00000000105e-3 (CODATA 2022, scipy ≥ 1.15)

#: the normal law of a tagged electron's displacement is used from this many mean free times on
MIN_COLLISIONS = 1000.0
#: the largest number of exact flights ``flights`` computes in one call
MAX_FLIGHTS = 50_000_000
#: the largest number of displacements ``sample_displacements`` draws in one call
MAX_SAMPLES = 10_000_000


@dataclass(frozen=True)
class Metal:
    """A metal's data (SI): mass density (kg/m³), molar mass (kg/mol), conduction electrons per atom, resistivity
    (Ω m) at the temperature (K) it was measured at; ``title`` and ``source`` translatable texts."""
    key: str
    density: float
    molar_mass: float
    valence: int
    resistivity: float
    temperature: float
    title: object
    source: object


#: metals with every value quoted from its source (``source``)
METALS = {
    "copper": Metal(
        key="copper", density=D.COPPER_IACS["density"], molar_mass=D.COPPER_IACS["A_r"] * M_U, valence=1,
        resistivity=D.COPPER_IACS["rho20"], temperature=293.15,     # the one source: lfphys.core.data.COPPER_IACS
        title=T("annealed copper at 20 °C (the international standard)"),
        source=T("NBS Handbook 100 (1966), Copper Wire Tables: «Volume resistivity of annealed copper at 20 "
                 "°C=100/58=1.7241 microhm-cm», «Density of copper at 20 °C=8.89 g/cm3»; CIAAW: «A r (Cu) = "
                 "63.546(3)»; one conduction electron per atom (the 4s electron)")),
}


def _positive(name: str, x) -> np.ndarray:
    a = np.asarray(x, dtype=float)
    if not np.all(np.isfinite(a) & (a > 0.0)):
        raise ValueError(T("{name} must be finite and larger than 0", name=name))
    return a


def _out(a):
    return float(a) if np.ndim(a) == 0 else a


# ------------------------------------------------------------------------------------------------ the electron gas
def electron_density(metal: Metal) -> float:
    """n = z ρ_m N_A / M, conduction electrons per m³."""
    return metal.valence * metal.density * N_A / metal.molar_mass


def fermi_wavevector(n):
    """k_F = (3π²n)^{1/3}, 1/m."""
    return _out(np.cbrt(3.0 * math.pi ** 2 * _positive("n", n)))


def fermi_speed(n):
    """v_F = ħk_F/m, m/s."""
    return _out(HBAR * np.asarray(fermi_wavevector(n)) / M_E)


def fermi_energy(n):
    """E_F = ħ²k_F²/(2m), J."""
    k = np.asarray(fermi_wavevector(n))
    return _out(HBAR ** 2 * k * k / (2.0 * M_E))


def fermi_temperature(n):
    """T_F = E_F/k_B, K."""
    return _out(np.asarray(fermi_energy(n)) / K_B)


def relaxation_time(n, resistivity):
    """Drude's τ = m/(n e² ρ), s: the measured resistivity read as σ = ne²τ/m."""
    return _out(M_E / (_positive("n", n) * E * E * _positive("resistivity", resistivity)))


def mean_free_path(n, resistivity):
    """ℓ = v_F τ, m."""
    return _out(np.asarray(fermi_speed(n)) * np.asarray(relaxation_time(n, resistivity)))


def mobility(n, resistivity):
    """µ = eτ/m = 1/(neρ), m²/(V s)."""
    return _out(E * np.asarray(relaxation_time(n, resistivity)) / M_E)


def diffusion_constant(n, resistivity):
    """D = v_F² τ/3, m²/s (a tagged electron's 〈Δx²〉 → 2Dt along any axis)."""
    v = np.asarray(fermi_speed(n))
    return _out(v * v * np.asarray(relaxation_time(n, resistivity)) / 3.0)


def classical_thermal_speed(temperature):
    """Drude's classical r.m.s. speed √(3k_BT/m), m/s: the wrong speed of the conduction electrons (``ABOUT``)."""
    return _out(np.sqrt(3.0 * K_B * _positive("temperature", temperature) / M_E))


# ------------------------------------------------------------------------------------------------ a current in a wire
def drift_velocity(current, area, n, q: float = -E):
    """v = I/(n q A), m/s, signed along the current's direction (negative for electrons: they drift against it)."""
    return _out(np.asarray(current, dtype=float) / (_positive("n", n) * q * _positive("area", area)))


def field_in_wire(current, area, resistivity):
    """E = ρ J = ρ I/A, V/m (along the current)."""
    return _out(_positive("resistivity", resistivity) * np.asarray(current, dtype=float) / _positive("area", area))


def wire_numbers(metal: Metal, current: float, area: float) -> dict:
    """Everything the u46 bench reads out for a current in a wire of the metal (SI): n, k_F, v_F, E_F (J and eV), T_F,
    τ, ℓ, µ, D, the drift v_d (signed), |v_d|/v_F, J, the field E, the electrons and their charge per metre, the
    electrons through a cross-section per second, the classical thermal speed at the metal's temperature."""
    n = electron_density(metal)
    rho = metal.resistivity
    vf = fermi_speed(n)
    vd = drift_velocity(current, area, n)
    ef = fermi_energy(n)
    return {
        "n": n, "k_F": fermi_wavevector(n), "v_F": vf, "E_F": ef, "E_F_eV": ef / E, "T_F": fermi_temperature(n),
        "tau": relaxation_time(n, rho), "mean_free_path": mean_free_path(n, rho), "mobility": mobility(n, rho),
        "D": diffusion_constant(n, rho), "v_d": vd, "v_d_over_v_F": abs(vd) / vf, "J": current / area,
        "field": field_in_wire(current, area, rho), "electrons_per_metre": n * area,
        "charge_per_metre": n * area * E, "electrons_per_second": abs(current) / E,
        "classical_thermal_speed": classical_thermal_speed(metal.temperature),
    }


# ------------------------------------------------------------------------------------------------ a tagged electron
def displacement_moments(t, tau: float, v_f: float, v_d: float = 0.0) -> dict:
    """Exact mean and variances of a tagged electron's displacement in a time t (stationary start, the field along the
    axis ``parallel``): mean v_d t; var_parallel = 2τ²(t/τ − 1 + e^{−t/τ})(v_F²/3 + v_d²); var_perp the same with
    v_F²/3 only (each transverse axis); ``excess_kurtosis``: the exact excess kurtosis of either component without the
    field (the module's docstring; −1.2τ/t for t ≫ τ; the field changes it by a relative order (v_d/v_F)²)."""
    t = np.asarray(t, dtype=float)
    if np.any(~np.isfinite(t) | (t < 0.0)):
        raise ValueError(T("{name} must be finite and not negative", name="t"))
    tau = float(_positive("tau", tau))
    v_f = float(_positive("v_f", v_f))
    s = t / tau
    g = 2.0 * tau * tau * _h(s)                     # 2τ²(t/τ − 1 + e^{−t/τ})
    kurt = _excess_kurtosis(s)
    return {"mean": _out(v_d * t), "var_parallel": _out(g * (v_f * v_f / 3.0 + v_d * v_d)),
            "var_perp": _out(g * v_f * v_f / 3.0), "excess_kurtosis": _out(kurt)}


def _h(s):
    """s − 1 + e^{−s} without cancellation: its Taylor series Σ_{k≥2} (−s)^k/k! below s = 0.1 (truncated after k = 13,
    a relative error below 1e-17), the closed form above."""
    s = np.asarray(s, dtype=float)
    small = s < 0.1
    x = np.where(small, s, 0.0)
    term = x * x / 2.0
    ser = term.copy()
    for k in range(3, 14):
        term = -term * x / k
        ser = ser + term
    return np.where(small, ser, s + np.expm1(-s))


def _excess_kurtosis(s):
    """1.2(4J₁ − 10J₂)/h² of the module's docstring; below s = 1 by the Taylor series of J₁, J₂ and h (to k = 40,
    relative error below 1e-16), above by the closed forms; −1.2 at s = 0."""
    s = np.asarray(s, dtype=float)
    small = s < 1.0
    x = np.where(small, s, 0.0)
    j1 = np.zeros_like(x)
    j2 = np.zeros_like(x)
    fac = 1.0                           # (−1)^k/k!
    for k in range(0, 40):
        if k:
            fac = -fac / k
        j1 = j1 + fac * x ** (k + 4) / (2.0 * (k + 3) * (k + 4))
    for m in range(2, 42):              # e^{−S}(S − 1) + e^{−2S} = Σ c_m S^m
        c = ((-1.0) ** (m - 1) / math.factorial(m - 1) - (-1.0) ** m / math.factorial(m)
             + (-2.0) ** m / math.factorial(m))
        j2 = j2 + c * x ** (m + 2) / ((m + 1) * (m + 2))
    y = np.where(small, 1.0, s)
    j1 = np.where(small, j1, y - 3.0 + np.exp(-y) * (3.0 + 2.0 * y + 0.5 * y * y))
    j2 = np.where(small, j2, 0.5 * y - 1.25 + np.exp(-y) * (1.0 + y) + 0.25 * np.exp(-2.0 * y))
    h = _h(s)
    with np.errstate(divide="ignore", invalid="ignore"):
        ok = h * h > 0.0                # s = 0 or h² below the smallest double: the one-flight limit
        k4 = np.where(ok, 1.2 * (4.0 * j1 - 10.0 * j2) / np.where(ok, h * h, 1.0), -1.2)
    return k4


def _check_diffusive(t: float, tau: float):
    if not t >= MIN_COLLISIONS * tau:
        raise coded(ValueError(T("the normal law of a tagged electron needs a time of at least {k:.4g} mean free "
                                 "times; {t:.4g} s is {r:.4g} of them",
                                 k=MIN_COLLISIONS, t=float(t), r=float(t / tau))),
                    "electrons.not_diffusive")


def sample_displacements(t: float, n_electrons: int, tau: float, v_f: float, v_d: float, rng) -> np.ndarray:
    """Displacements along the wire of ``n_electrons`` independent tagged electrons in a time t ≥ 1000 τ, drawn from
    the normal law with the exact mean and variance of ``displacement_moments``, m."""
    _check_diffusive(t, tau)
    n_electrons = int(n_electrons)
    if n_electrons < 1 or n_electrons > MAX_SAMPLES:
        raise coded(ValueError(T("displacements asked: {n:d}; between 1 and {max:d} are drawn in one call (draw the "
                                 "mean of more with sample_mean_displacement)", n=n_electrons, max=MAX_SAMPLES)),
                    "electrons.sample_budget")
    m = displacement_moments(t, tau, v_f, v_d)
    return rng.normal(m["mean"], math.sqrt(m["var_parallel"]), n_electrons)


def sample_mean_displacement(t: float, n_electrons: float, tau: float, v_f: float, v_d: float, rng) -> float:
    """The mean displacement of ``n_electrons`` (any number, e.g. 1e10) independent tagged electrons, drawn from its
    exact law under the normal approximation: normal with mean v_d t and variance var_parallel/N, m."""
    _check_diffusive(t, tau)
    n = float(_positive("n_electrons", n_electrons))
    m = displacement_moments(t, tau, v_f, v_d)
    return float(rng.normal(m["mean"], math.sqrt(m["var_parallel"] / n)))


def flights(t: float, n_electrons: int, tau: float, v_f: float, accel: float, rng) -> np.ndarray:
    """Exact flights of ``n_electrons`` tagged electrons for a time t (the second method): a Poisson clock of mean τ,
    each flight leaving at v_f in an isotropic direction, accelerated by ``accel`` (signed, along x: qE/m); the first
    flight starts in the stationary state (age A₀ ~ Exp(τ), velocity v_F û + accel·A₀). Returns the displacements,
    shape (n_electrons, 3), m."""
    tau = float(_positive("tau", tau))
    v_f = float(_positive("v_f", v_f))
    t = float(_positive("t", t))
    n_electrons = int(n_electrons)
    expected = n_electrons * (t / tau + 1.0)
    if n_electrons < 1 or expected > MAX_FLIGHTS:
        raise coded(ValueError(T("flights expected: {n:.4g}; at most {max:d} are computed in one call",
                                 n=float(expected), max=MAX_FLIGHTS)), "electrons.flight_budget")

    def directions(k):
        c = rng.uniform(-1.0, 1.0, k)
        phi = rng.uniform(0.0, 2.0 * math.pi, k)
        s = np.sqrt(1.0 - c * c)
        return np.stack((c, s * np.cos(phi), s * np.sin(phi)), axis=1)     # x first: along the field

    out = np.zeros((n_electrons, 3))
    idx = np.arange(n_electrons)
    rem = np.full(n_electrons, t)
    x = np.zeros((n_electrons, 3))
    v0 = v_f * directions(n_electrons)
    v0[:, 0] += accel * rng.exponential(tau, n_electrons)
    while idx.size:
        dt = rng.exponential(tau, idx.size)
        last = dt >= rem
        dt = np.where(last, rem, dt)
        x += v0 * dt[:, None]
        x[:, 0] += 0.5 * accel * dt * dt
        rem = rem - dt
        if last.any():
            out[idx[last]] = x[last]
            keep = ~last
            idx, x, rem = idx[keep], x[keep], rem[keep]
        v0 = v_f * directions(idx.size)
    return out


# ------------------------------------------------------------------------------------------------ noise
def johnson_current_psd(resistance, temperature):
    """The one-sided spectral density of the short-circuit current's thermal noise, 4k_BT/R, A²/Hz."""
    return _out(4.0 * K_B * _positive("temperature", temperature) / _positive("resistance", resistance))


def johnson_voltage_psd(resistance, temperature):
    """The one-sided spectral density of the open-circuit voltage's thermal noise, 4k_BTR, V²/Hz."""
    return _out(4.0 * K_B * _positive("temperature", temperature) * _positive("resistance", resistance))


def crossing_count_psd(n, area, v_f=None):
    """The wrong model of the current's noise (``ABOUT``): independent electrons crossing a cross-section both ways at
    v_F with Poisson statistics, the flux n v_F/4 per unit area each way; the one-sided density 2e²(n v_F A/2) =
    e² n v_F A, A²/Hz."""
    n = _positive("n", n)
    vf = np.asarray(fermi_speed(n)) if v_f is None else _positive("v_f", v_f)
    return _out(E * E * n * vf * _positive("area", area))


# ------------------------------------------------------------------------------------------------ the Hall effect
def hall_coefficient(n, q: float = -E):
    """The free-electron Hall coefficient R_H = 1/(nq), m³/C (−1/(ne) for electrons)."""
    return _out(1.0 / (_positive("n", n) * q))


def hall_field(current_density, b_field, r_h):
    """E_y = R_H J_x B_z, V/m (current along x, field along z)."""
    return _out(np.asarray(r_h, dtype=float) * np.asarray(current_density, dtype=float)
                * np.asarray(b_field, dtype=float))


def hall_voltage(current, b_field, thickness, r_h):
    """V_H = E_y w = R_H I B/d across a strip of thickness d along B (the potential of the −y edge minus that of the
    +y edge), V."""
    return _out(np.asarray(r_h, dtype=float) * np.asarray(current, dtype=float) * np.asarray(b_field, dtype=float)
                / _positive("thickness", thickness))


def density_from_hall(v_hall, current, b_field, thickness, q: float = -E):
    """The carrier density read from a Hall voltage with R_H = 1/(nq): n = I B/(q d V_H), 1/m³ (negative when the
    voltage's sign belongs to carriers of the other sign)."""
    return _out(np.asarray(current, dtype=float) * np.asarray(b_field, dtype=float)
                / (q * _positive("thickness", thickness) * np.asarray(v_hall, dtype=float)))


def cyclotron_parameter(b_field, tau):
    """ω_c τ = eBτ/m: below 1 an electron is scattered before it turns (the weak-field regime of the Hall bench)."""
    return _out(E * np.abs(np.asarray(b_field, dtype=float)) * _positive("tau", tau) / M_E)


def drude_resistivity_tensor(n, tau, b_field, q: float = -E) -> np.ndarray:
    """The in-plane resistivity tensor ρ (E = ρJ, axes x, y; B along z) from Drude's steady state
    m v/τ = q(E + v × B): ρ = (m/(nq²τ)) [[1, −qBτ/m], [qBτ/m, 1]] in closed form, so ρ_xx = m/(ne²τ) at every B and
    ρ_yx = B/(nq) = R_H B."""
    n = float(_positive("n", n))
    tau = float(_positive("tau", tau))
    w = q * float(b_field) * tau / M_E
    return (M_E / (n * q * q * tau)) * np.array([[1.0, -w], [w, 1.0]])
