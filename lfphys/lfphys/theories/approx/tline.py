# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Transmission lines: TEM lines in the telegrapher's form, exact in the frequency domain and as elements of the
circuit solver ``lfphys.theories.approx.circuits`` (EX3 design ``sources/explore_EX3_electricity_2026-11-29_design.md``
§2.4, §5).

**The law.** A two-conductor line along z carries the TEM (transmission-line) mode: with the voltage V between its
conductors and the current I along them (Laplace variable s),

    dV/dz = −Z(s) I,    dI/dz = −Y(s) V,    Z(s) = s L′ + Z_int(s),    Y(s) = G′ + s C′,

L′ and C′ the external inductance and the capacitance per unit length of the geometry (exact for perfect conductors in
a uniform dielectric), Z_int the conductors' internal impedance per unit length. The characteristic impedance
Z_c = √(Z/Y), the propagation γ = √(Z Y) (both with Re ≥ 0), the propagation function H = e^(−γl) of a line of length
l, and at its ports (currents into the line)

    I₁ = Y_c V₁ − H (Y_c V₂ + I₂),    I₂ = Y_c V₂ − H (Y_c V₁ + I₁),    Y_c = 1/Z_c.

**Geometry.** Two parallel round wires of radius a, centres D apart: L′ = (µ/π) acosh(D/2a), C′ = πε/acosh(D/2a),
Z₀ = (η/π) acosh(D/2a) (exact for perfect conductors: the charges' crowding towards each other included). A coaxial
line, inner radius a, shield's inner radius b: L′ = (µ/2π) ln(b/a), C′ = 2πε/ln(b/a).

**Real conductors** (Schelkunoff, Bell Syst. Tech. J. 13, 532 (1934)). A solid round wire of radius a, resistivity ρ,
permeability µ (the paper's eq. (65)): Z_int = η I₀(ka)/(2πa I₁(ka)), k = √(sµ/ρ) (Re k ≥ 0), η = kρ the intrinsic
impedance of the metal: the DC resistance ρ/(πa²) and internal inductance µ/8π at low frequency, the skin effect at
high. A tube (a coaxial shield) of inner radius b and outer radius c with the return current inside it (the paper's eq. (75),
Z_aa): Z_int = η [I₀(kb)K₁(kc) + K₀(kb)I₁(kc)] / (2πb D), D = I₁(kc)K₁(kb) − I₁(kb)K₁(kc). The modified Bessel
functions are computed here, exponentially scaled, from their power series (DLMF 10.25.2, 10.31.1, 10.31.2), the
integrals I_ν(z) = (1/π)∫₀^π e^(z cos θ) cos νθ dθ and K_ν(z) = ∫₀^∞ e^(−z cosh t) cosh νt dt (DLMF 10.32.3, 10.32.9,
by the trapezoidal rule) and the asymptotic expansions
with both exponentials (DLMF 10.40.2, 10.40.5).

**Time domain, lossless lines** (the method of characteristics, known as Branin's (1967) and Bergeron's; written here
from d'Alembert's solution of the lossless telegrapher's equations, the papers not read): each port is the resistance
Z₀ in series with the wave that left the other port one delay τ ago,

    v₁(t) − Z₀ i₁(t) = v₂(t − τ) + Z₀ i₂(t − τ),    v₂(t) − Z₀ i₂(t) = v₁(t − τ) + Z₀ i₁(t − τ),

exact for any waveform; a corner of the circuit at t_b is a corner at the other port at t_b + τ, so every such time is
a breakpoint of the solver (no step crosses it; the value just before and just after are both kept). Two corners are
one only when they are closer than ``TOL_ULP`` units in the last place of the time (the rounding of t + τ − τ): the
history keeps every feature of the circuit longer than the double's resolution of the time. [error in earlier] (review
EX3-lines E1) The tolerance was 1e-9 τ, 0.5 ns on the light-second line: the 52 ps pieces of r14's 1.67 ns rise were
merged and the current after every round trip ran ahead of the ramp, wrong by up to 1.96 V/(2Z₀ + R) inside those
1.67 ns (outside them exact; r14's samples and its filament were not affected: 0.012 K).

**Time domain, lossy lines** (the universal line model in its single-mode form): Y_c(s) is fitted by a rational
function d + Σ r_n/(s − p_n), and H̃(s) = H(s) e^(sτ) (τ = l√(L′C′), the wave front's delay) by Σ r_n/(s − p_n), by
vector fitting (Gustavsen & Semlyen, IEEE Trans. Power Delivery 14, 1052 (1999): pole relocation with σ(s), its zeros
as the eigenvalues of A − b c̃ᵀ, their eqs. (3)–(8) and Appendices A, B; unstable poles flipped; rows weighted, here,
by 1/|Y_c| for Y_c and uniformly for H̃); the fitted partial fractions are states of the circuit
(ẋ = p x + |p| u), integrated by the solver's own TR-BDF2 (that is the recursive convolution, with the solver's error
control), the delayed incident wave Y_c v + i of the other port taken from the line's history at t − τ (quadratic
interpolation between the accepted steps, never across a corner; every corner is again a breakpoint one delay later;
the step is bounded by τ, so that the delayed values are always in the past). The fit's error is stated per line
(``LossyLine.fit``); its band (ω_min, ω_max) must cover the times of the run (≈ 1/t). The fits are not made passive.

**Frequency domain.** ``Line.input_impedance(s, far)``, ``step_response`` (a step V into a loop of a source, a load and
lines with their far terminations, I(s) = V/(s(R + Σ Z_in)), inverted by the fixed Talbot method of Abate & Valkó,
Int. J. Numer. Meth. Eng. 60, 979 (2004), as given in mpmath's documentation, M nodes; the method needs F analytic to
the right of its contour: fine for lossy lines whose reflections are damped, not for the poles of a nearly lossless
line near the imaginary axis, which ``step_response`` refuses, ``tline.reflections``).

**Common mode.** The TEM model has no common (antenna) mode; a line's far port has no DC path of its own. With
``common="tie"`` (default) the reference conductors of the two ports are one node (b₁ ≡ b₂ in potential, a current
between them allowed: a coax shield or the return wire taken as an equipotential for the common mode); with
``common="free"`` the ports are separate and each needs its own reference (as in SPICE, where Lenz 2025 added 1 MΩ
resistors «to ensure the numerical stability»).
"""

from __future__ import annotations

import bisect
import math

import numpy as np
from scipy import constants as sc

from lfphys.codes import coded
from lfphys.i18n import T

from .circuits import Circuit, Element, Resistor, Step, Transient, VSource, as_waveform

__all__ = ["MU0", "EPS0", "ETA0", "z0_two_wire", "z0_coax", "two_wire_lc", "coax_lc", "bessel_ik_scaled",
           "bessel_i0_over_i1", "wire_internal_impedance", "tube_internal_impedance", "Line", "talbot",
           "step_response", "dc_loop_current", "vector_fit", "RationalFit", "LosslessLine", "LossyLine",
           "LineTransient", "transient", "loop_circuit"]

ABOUT = {
    "layer": "theories", "kind": "approximation",
    "title": T("Transmission lines: the telegrapher's equations with real conductors"),
    "statement": T("TEM lines of two conductors: the exact characteristic impedance, propagation and input impedance "
                   "of two-wire and coaxial lines from their geometry, with the conductors' exact internal impedance "
                   "(Schelkunoff: a solid wire and a tube, the skin effect from DC to high frequency); lossless lines "
                   "in the circuit solver by the method of characteristics (Branin), lossy lines by rational fits of "
                   "the characteristic admittance and the delayed propagation function (vector fitting) integrated "
                   "with the circuit; step responses of a loop of lines by the fixed Talbot inversion."),
    "validity": T("TEM only: the conductors' spacing far below the wavelength, no common (antenna) mode and no "
                  "radiation; a straight uniform line in a uniform lossless dielectric unless G′ is given; the wire's "
                  "internal impedance that of an isolated wire (two wires far apart, D ≫ a: the proximity effect "
                  "inside the metal neglected); constant resistivity (no heating of the wire); a lossy line's fit "
                  "valid within its band, its error stated, not made passive (a fitted loop's stability is the "
                  "fit's); Talbot's inversion needs damped reflections"),
    "basis": ["Schelkunoff, Bell Syst. Tech. J. 13, 532 (1934), eqs. (65), (75)",
              "the method of characteristics for lossless lines (Branin, Proc. IEEE 55, 2012 (1967); cited, not read)",
              "Gustavsen & Semlyen, IEEE Trans. Power Delivery 14, 1052 (1999) (vector fitting)",
              "Abate & Valkó, Int. J. Numer. Meth. Eng. 60, 979 (2004) (the fixed Talbot method, as in mpmath's "
              "documentation)",
              "NIST DLMF §10.25, §10.31, §10.32, §10.40 (modified Bessel functions; checked against mpmath)",
              "Lenz, arXiv:2501.03896 (2025) (the loop of two shorted coaxial cables, its Appendix C)"],
    "conflicts": [T("lfphys.core.em.fdtd: Maxwell's equations on the real geometry give the common (antenna) mode, "
                    "the radiation and the field crossing the gap before a TEM wave forms; the line theory has none "
                    "of them (the light-second circuit r14 shows the difference)"),
                  T("lfphys.theories.approx.circuits: a lumped element is a line much shorter than c times the "
                    "fastest time of the circuit")],
}

MU0 = sc.mu_0
EPS0 = sc.epsilon_0
ETA0 = math.sqrt(MU0 / EPS0)
EULER_GAMMA = 0.57721566490153286061


def _bad(what, value, rule):
    return coded(ValueError(T("transmission line: {what} = {value:.6g} must be {rule}", what=what,
                              value=float(value), rule=rule)), "tline.bad_line", what=what, value=float(value))


def _refuse(text):
    return coded(ValueError(text), "tline.bad_line")


def _pos(what, value, zero=False):
    v = float(value)
    if not (math.isfinite(v) and (v > 0 or (zero and v == 0))):
        raise _bad(what, v, "≥ 0" if zero else "> 0")
    return v


# ------------------------------------------------------------------------------------------------ geometry
def two_wire_lc(D: float, a: float, eps_r: float = 1.0, mu_r: float = 1.0) -> tuple[float, float]:
    """(L′, C′) per metre of two parallel round wires, radius a, centres D apart (D > 2a), in a uniform medium."""
    D, a = _pos("D", D), _pos("a", a)
    if not D > 2 * a:
        raise _bad("D/2a", D / (2 * a), "> 1")
    x = math.acosh(D / (2 * a))
    return MU0 * mu_r / math.pi * x, math.pi * EPS0 * _pos("eps_r", eps_r) / x


def z0_two_wire(D: float, a: float, eps_r: float = 1.0, mu_r: float = 1.0) -> float:
    """Z₀ = (η/π) acosh(D/2a) of two parallel round wires (exact for perfect conductors)."""
    L, C = two_wire_lc(D, a, eps_r, mu_r)
    return math.sqrt(L / C)


def coax_lc(a: float, b: float, eps_r: float = 1.0, mu_r: float = 1.0) -> tuple[float, float]:
    """(L′, C′) per metre of a coaxial line, inner conductor radius a, shield's inner radius b."""
    a, b = _pos("a", a), _pos("b", b)
    if not b > a:
        raise _bad("b/a", b / a, "> 1")
    x = math.log(b / a)
    return MU0 * mu_r / (2 * math.pi) * x, 2 * math.pi * EPS0 * _pos("eps_r", eps_r) / x


def z0_coax(a: float, b: float, eps_r: float = 1.0, mu_r: float = 1.0) -> float:
    """Z₀ = (η/2π) ln(b/a) of a coaxial line."""
    L, C = coax_lc(a, b, eps_r, mu_r)
    return math.sqrt(L / C)


# ------------------------------------------------------------------------------------------------ Bessel functions
def _sqrt_re(z):
    """The square root with Re ≥ 0 (numpy's principal branch)."""
    return np.sqrt(z)


def _i01_series(z):
    """I₀, I₁ by their power series (DLMF 10.25.2), |z| ≤ 20."""
    q = z * z / 4.0
    t0 = np.ones_like(z)
    t1 = z / 2.0
    s0, s1 = t0.copy(), t1.copy()
    for k in range(1, 90):
        t0 = t0 * q / (k * k)
        t1 = t1 * q / (k * (k + 1))
        s0 = s0 + t0
        s1 = s1 + t1
    return s0, s1


def _k01_series(z):
    """K₀, K₁ by DLMF 10.31.2 and 10.31.1 (n = 1), |z| ≤ 2."""
    q = z * z / 4.0
    lg = np.log(z / 2.0)
    i0, i1 = _i01_series(z)
    # K0 = −(ln(z/2) + γ) I0 + Σ_{k≥1} H_k q^k/(k!)²
    t = np.ones_like(z)
    H = 0.0
    s0 = np.zeros_like(z)
    # K1 = 1/z + ln(z/2) I1 − (z/4) Σ_{k≥0} (ψ(k+1) + ψ(k+2)) q^k/(k!(k+1)!)
    u = np.ones_like(z)
    s1 = (2.0 * (-EULER_GAMMA) + 1.0) * u          # k = 0: ψ(1) + ψ(2) = −2γ + 1
    for k in range(1, 40):
        t = t * q / (k * k)
        H += 1.0 / k
        s0 = s0 + H * t
        u = u * q / (k * (k + 1))
        s1 = s1 + (2.0 * (-EULER_GAMMA) + 2.0 * H + 1.0 / (k + 1)) * u
    k0 = -(lg + EULER_GAMMA) * i0 + s0
    k1 = 1.0 / z + lg * i1 - z / 4.0 * s1
    return k0, k1


def _a_coeffs(nu, n):
    a = [1.0]
    for k in range(1, n):
        a.append(a[-1] * (4.0 * nu * nu - (2 * k - 1) ** 2) / (8.0 * k))
    return a


_A0, _A1 = _a_coeffs(0, 32), _a_coeffs(1, 32)


def _asym_sums(z, a):
    """Σ a_k z^−k and Σ (−1)^k a_k z^−k."""
    w = 1.0 / z
    p = np.ones_like(z)
    sp, sm = np.zeros_like(z), np.zeros_like(z)
    for k, ak in enumerate(a):
        sp = sp + ak * p
        sm = sm + (ak if k % 2 == 0 else -ak) * p
        p = p * w
    return sp, sm


def _k01_integral(z):
    """e^z K_ν(z), ν = 0, 1, by the trapezoidal rule on ∫₀^∞ e^(−z(cosh t − 1)) cosh νt dt (DLMF 10.32.9)."""
    h = 0.01
    tmax = float(np.max(np.arccosh(1.0 + 46.0 / np.real(z)))) if z.size else 1.0
    t = np.arange(0.0, tmax + h, h)
    w = np.full(t.size, h)
    w[0] = h / 2
    E = np.exp(-np.outer(z, np.cosh(t) - 1.0))
    return E @ w, E @ (w * np.cosh(t))


def _i01_integral(z):
    """e^−z I_ν(z), ν = 0, 1, by the trapezoidal rule on (1/π)∫₀^π e^(z(cos θ − 1)) cos νθ dθ (DLMF 10.32.3; a smooth
    periodic integrand: the rule converges geometrically), |z| ≤ 20."""
    n = 256
    th = np.linspace(0.0, math.pi, n + 1)
    w = np.full(n + 1, 1.0 / n)
    w[0] = w[-1] = 0.5 / n
    E = np.exp(np.outer(z, np.cos(th) - 1.0))
    return E @ w, E @ (w * np.cos(th))


def bessel_ik_scaled(z) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """(e^−z I₀(z), e^−z I₁(z), e^z K₀(z), e^z K₁(z)) for complex z with Re z ≥ 0 (z ≠ 0): series for |z| ≤ 2,
    the integrals for 2 < |z| ≤ 20 (for K where |ph z| ≤ 75°), the asymptotic expansions with both exponentials for
    large |z| (DLMF 10.40.2, 10.40.5); the relative error is below ~1e-13 where |ph z| ≤ 75° (checked against mpmath in
    the tests), larger only close to the imaginary axis at moderate |z| (the far tail of a Talbot contour)."""
    z = np.atleast_1d(np.asarray(z, complex))
    shape = z.shape
    z = z.ravel()
    ie0, ie1, ke0, ke1 = (np.empty(z.size, complex) for _ in range(4))
    r = np.abs(z)
    small = r <= 20.0
    tiny = r <= 2.0
    if np.any(tiny):
        zs = z[tiny]
        i0, i1 = _i01_series(zs)
        e = np.exp(-zs)
        ie0[tiny], ie1[tiny] = i0 * e, i1 * e
    if np.any(small & ~tiny):
        ie0[small & ~tiny], ie1[small & ~tiny] = _i01_integral(z[small & ~tiny])
    big = ~small
    if np.any(big):
        zb = z[big]
        sp0, sm0 = _asym_sums(zb, _A0)
        sp1, sm1 = _asym_sums(zb, _A1)
        pre = 1.0 / np.sqrt(2.0 * math.pi * zb)
        sgn = np.where(np.imag(zb) >= 0.0, 1.0, -1.0)
        e2 = np.exp(-2.0 * zb)
        # DLMF 10.40.5: ± i e^(±iνπ) e^(−z) ...: ν = 0 → ±i, ν = 1 → ∓i
        ie0[big] = pre * (sm0 + sgn * 1j * e2 * sp0)
        ie1[big] = pre * (sm1 - sgn * 1j * e2 * sp1)
        kp = np.sqrt(math.pi / (2.0 * zb))
        ke0[big], ke1[big] = kp * sp0, kp * sp1
    ks = r <= 2.0
    if np.any(ks):
        zs = z[ks]
        k0, k1 = _k01_series(zs)
        e = np.exp(zs)
        ke0[ks], ke1[ks] = k0 * e, k1 * e
    mid = (r > 2.0) & small
    if np.any(mid):
        zm = z[mid]
        ok = np.real(zm) >= 0.25 * np.abs(zm)
        k0 = np.empty(zm.size, complex)
        k1 = np.empty(zm.size, complex)
        if np.any(ok):
            k0[ok], k1[ok] = _k01_integral(zm[ok])
        if np.any(~ok):
            sp0, _ = _asym_sums(zm[~ok], _A0)
            sp1, _ = _asym_sums(zm[~ok], _A1)
            kp = np.sqrt(math.pi / (2.0 * zm[~ok]))
            k0[~ok], k1[~ok] = kp * sp0, kp * sp1
        ke0[mid], ke1[mid] = k0, k1
    return tuple(a.reshape(shape) for a in (ie0, ie1, ke0, ke1))


def bessel_i0_over_i1(z) -> np.ndarray:
    """I₀(z)/I₁(z) for Re z ≥ 0, z ≠ 0."""
    ie0, ie1, _, _ = bessel_ik_scaled(z)
    return ie0 / ie1


# ------------------------------------------------------------------------------------------------ conductors
def wire_internal_impedance(s, a: float, resistivity: float, mu_r: float = 1.0) -> np.ndarray:
    """Z_int(s) per metre of a solid round wire (Schelkunoff 1934, eq. (65)): η I₀(ka)/(2πa I₁(ka)), k = √(sµ/ρ),
    η = kρ; at s = 0 the DC resistance ρ/(πa²)."""
    a, rho = _pos("a", a), _pos("resistivity", resistivity)
    s = np.asarray(s, complex)
    out = np.full(s.shape, rho / (math.pi * a * a), complex)
    nz = s != 0
    if np.any(nz):
        k = _sqrt_re(s[nz] * MU0 * mu_r / rho)
        out[nz] = k * rho / (2.0 * math.pi * a) * bessel_i0_over_i1(k * a)
    return out


def tube_internal_impedance(s, b: float, c: float, resistivity: float, mu_r: float = 1.0) -> np.ndarray:
    """Z_int(s) per metre of a tube, inner radius b, outer radius c, with the return current inside it (a coaxial
    shield; Schelkunoff 1934, eq. (75), Z_aa): η [I₀(kb)K₁(kc) + K₀(kb)I₁(kc)]/(2πb D), D = I₁(kc)K₁(kb) −
    I₁(kb)K₁(kc) (computed with the scaled functions and e^(−2k(c−b))); at s = 0 the DC resistance ρ/(π(c² − b²))."""
    b, c, rho = _pos("b", b), _pos("c", c), _pos("resistivity", resistivity)
    if not c > b:
        raise _bad("c/b", c / b, "> 1")
    s = np.asarray(s, complex)
    out = np.full(s.shape, rho / (math.pi * (c * c - b * b)), complex)
    nz = s != 0
    if np.any(nz):
        k = _sqrt_re(s[nz] * MU0 * mu_r / rho)
        ib0, ib1, kb0, kb1 = bessel_ik_scaled(k * b)
        ic0, ic1, kc0, kc1 = bessel_ik_scaled(k * c)
        E = np.exp(-2.0 * k * (c - b))
        num = ib0 * kc1 * E + kb0 * ic1
        den = ic1 * kb1 - ib1 * kc1 * E
        out[nz] = k * rho / (2.0 * math.pi * b) * num / den
    return out


# ------------------------------------------------------------------------------------------------ the line
class Line:
    """A uniform two-conductor TEM line: per metre the external inductance ``L`` (H/m), capacitance ``C`` (F/m),
    conductance ``G`` (S/m), the conductors' internal impedances ``z_internal`` (callables s → Ω/m, their sum in series)
    with their DC resistance ``r_dc`` (Ω/m, the loop), and the ``length`` (m). Build it with ``Line.lossless``,
    ``Line.two_wire`` or ``Line.coax``."""

    def __init__(self, *, length: float, L: float, C: float, G: float = 0.0, z_internal=(), r_dc: float = 0.0,
                 kind: str = "line", params: dict | None = None):
        self.length = _pos("length", length)
        self.L, self.C = _pos("L′", L), _pos("C′", C)
        self.G = _pos("G′", G, zero=True)
        self.z_internal = tuple(z_internal)
        self.r_dc = _pos("R′ (DC)", r_dc, zero=True)
        self.kind = kind
        self.params = dict(params or {})

    # constructors
    @classmethod
    def lossless(cls, z0: float, delay: float, length: float = 1.0) -> "Line":
        """A lossless line of impedance z0 and one-way delay ``delay`` (its length only scales L′ and C′)."""
        z0, delay, length = _pos("Z₀", z0), _pos("delay", delay), _pos("length", length)
        v = length / delay
        return cls(length=length, L=z0 / v, C=1.0 / (z0 * v), kind="lossless", params={"z0": z0, "delay": delay})

    @classmethod
    def two_wire(cls, D: float, a: float, length: float, *, resistivity: float | None = None, eps_r: float = 1.0,
                 mu_r: float = 1.0, G: float = 0.0, mu_r_medium: float = 1.0) -> "Line":
        """Two parallel round wires (radius a, centres D apart, in a medium of ε_r and ``mu_r_medium``) of the given
        length; with ``resistivity`` (Ω m) both wires are solid metal of relative permeability ``mu_r`` (in their
        internal impedance, ``wire_internal_impedance`` each), else perfect. [error in earlier] (review EX3-lines E2)
        ``mu_r`` was the only permeability and did not say whose: the medium's was taken as 1 whatever was given."""
        L, C = two_wire_lc(D, a, eps_r, _pos("mu_r_medium", mu_r_medium))
        zi, rdc = (), 0.0
        if resistivity is not None:
            rho = _pos("resistivity", resistivity)
            mu = _pos("mu_r", mu_r)
            zi = (lambda s: 2.0 * wire_internal_impedance(s, a, rho, mu),)
            rdc = 2.0 * rho / (math.pi * a * a)
        return cls(length=length, L=L, C=C, G=G, z_internal=zi, r_dc=rdc, kind="two_wire",
                   params={"D": D, "a": a, "resistivity": resistivity, "eps_r": eps_r, "mu_r": mu_r,
                           "mu_r_medium": mu_r_medium})

    @classmethod
    def coax(cls, a: float, b: float, length: float, *, c: float | None = None, eps_r: float = 1.0,
             resistivity_inner: float | None = None, resistivity_outer: float | None = None, mu_r: float = 1.0,
             G: float = 0.0, mu_r_medium: float = 1.0) -> "Line":
        """A coaxial line: a solid inner conductor of radius a, a dielectric of ε_r and ``mu_r_medium`` out to the
        shield's inner radius b, the shield a tube out to c (needed with ``resistivity_outer``); metals perfect where
        no resistivity is given, else of relative permeability ``mu_r`` (both conductors, in their internal impedance).
        [error in earlier] (review EX3-lines E2) ``mu_r`` was accepted and used nowhere."""
        L, C = coax_lc(a, b, eps_r, _pos("mu_r_medium", mu_r_medium))
        mu = _pos("mu_r", mu_r)
        zi, rdc = [], 0.0
        if resistivity_inner is not None:
            ri = _pos("resistivity_inner", resistivity_inner)
            zi.append(lambda s: wire_internal_impedance(s, a, ri, mu))
            rdc += ri / (math.pi * a * a)
        if resistivity_outer is not None:
            if c is None:
                raise _refuse(T("a coaxial line with a resistive shield needs the shield's outer radius c"))
            ro = _pos("resistivity_outer", resistivity_outer)
            zi.append(lambda s: tube_internal_impedance(s, b, c, ro, mu))
            rdc += ro / (math.pi * (c * c - b * b))
        return cls(length=length, L=L, C=C, G=G, z_internal=tuple(zi), r_dc=rdc, kind="coax",
                   params={"a": a, "b": b, "c": c, "eps_r": eps_r, "resistivity_inner": resistivity_inner,
                           "resistivity_outer": resistivity_outer, "mu_r": mu_r, "mu_r_medium": mu_r_medium})

    # properties
    @property
    def z0(self) -> float:
        """√(L′/C′): the high-frequency characteristic impedance."""
        return math.sqrt(self.L / self.C)

    @property
    def delay(self) -> float:
        """l√(L′C′): the one-way delay of the wave front."""
        return self.length * math.sqrt(self.L * self.C)

    @property
    def lossy(self) -> bool:
        return bool(self.z_internal) or self.G > 0

    @property
    def resistance_dc(self) -> float:
        """The loop's DC resistance of the whole length (both conductors)."""
        return self.r_dc * self.length

    def series_impedance(self, s) -> np.ndarray:
        s = np.asarray(s, complex)
        z = s * self.L
        for f in self.z_internal:
            z = z + f(s)
        return z

    def shunt_admittance(self, s) -> np.ndarray:
        return self.G + np.asarray(s, complex) * self.C

    def gamma(self, s) -> np.ndarray:
        return _sqrt_re(self.series_impedance(s) * self.shunt_admittance(s))

    def zc(self, s) -> np.ndarray:
        """√(Z/Y); for a lossless line Z₀."""
        s = np.asarray(s, complex)
        if not self.lossy:
            return np.full(s.shape, self.z0, complex)
        return _sqrt_re(self.series_impedance(s) / self.shunt_admittance(s))

    def yc(self, s) -> np.ndarray:
        return 1.0 / self.zc(s)

    def propagation(self, s) -> np.ndarray:
        """H = e^(−γl)."""
        return np.exp(-self.gamma(s) * self.length)

    def attenuation(self, s) -> np.ndarray:
        """Re(γ) l in nepers."""
        return np.real(self.gamma(s)) * self.length

    def input_impedance(self, s, far="short") -> np.ndarray:
        """Z_in at port 1 with port 2 terminated by ``far``: "short", "open", a resistance (Ω) or a callable s → Z.
        With e = e^(−2γl): short Z_c (1 − e)/(1 + e), open Z_c (1 + e)/(1 − e), Z_L: Z_c (1 + Γe)/(1 − Γe),
        Γ = (Z_L − Z_c)/(Z_L + Z_c) (no overflow however long the line)."""
        s = np.asarray(s, complex)
        zc = self.zc(s)
        e = np.exp(-2.0 * self.gamma(s) * self.length)
        if isinstance(far, str):
            if far == "short":
                return zc * (1.0 - e) / (1.0 + e)
            if far == "open":
                return zc * (1.0 + e) / (1.0 - e)
            raise _refuse(T("a line's far end is 'short', 'open', a resistance or a function of s"))
        zl = far(s) if callable(far) else np.full(s.shape, float(far), complex)
        g = (zl - zc) / (zl + zc)
        return zc * (1.0 + g * e) / (1.0 - g * e)


# ------------------------------------------------------------------------------------------------ Laplace inversion
def talbot(F, t, M: int = 28) -> np.ndarray:
    """f(t) from its Laplace transform F (a function of an array of complex s) by the fixed Talbot method (Abate &
    Valkó 2004): s_k = (r/t) θ_k (cot θ_k + i), θ_k = kπ/M, r = 2M/5,
    f(t) ≈ (r/(M t)) [½ F(r/t) e^r + Σ_{k=1}^{M−1} Re(e^(t s_k) F(s_k) (1 + i(θ_k(1 + cot²θ_k) − cot θ_k)))].
    In double precision M = 24–28 gives ~1e-8 relative (e^(−t), t^(−1/2), erfc(1/2√t): ≤ 5.5e-9 at M = 28); F must
    be analytic to the right of the contour."""
    t = np.atleast_1d(np.asarray(t, float))
    if np.any(t <= 0):
        raise _bad("t", float(np.min(t)), "> 0")
    M = int(M)
    r = 2.0 * M / 5.0
    th = np.arange(1, M) * math.pi / M
    cot = 1.0 / np.tan(th)
    delta = r * th * (cot + 1j)
    fac = 1.0 + 1j * (th * (1.0 + cot * cot) - cot)
    out = np.empty(t.size)
    for j, tj in enumerate(t):
        s = np.concatenate([[r / tj], delta / tj])
        Fs = np.asarray(F(s), complex)
        acc = 0.5 * math.exp(r) * Fs[0].real + np.sum((np.exp(delta) * Fs[1:] * fac).real)
        out[j] = r / (M * tj) * acc
    return out


def _loop_F(V, load, lines, r_source, far):
    lines = list(lines)
    fars = far if isinstance(far, (list, tuple)) else [far] * len(lines)

    def Z(s):
        z = np.full(np.shape(s), float(load) + float(r_source), complex)
        for ln, fr in zip(lines, fars):
            z = z + ln.input_impedance(s, fr)
        return z
    return lambda s: V / (s * Z(s)), Z


#: the largest round-trip factor |e^(−2γl)| at a line's quarter-wave frequency π/(2τ) for which ``step_response``
#: inverts by Talbot's method (the poles of an undamped line near the imaginary axis lie outside its contour).
#: Measured against de Hoog's inversion (EX3 I, copper two-wire lines, 1e-3 to 100 delays): a factor of 5e-8 gives
#: 1e-10, 6.5e-7 gives 4.4e-9, 1.4e-4 gives 2.6e-6, 7e-4 gives 3.7e-4 and 2.3e-3 gives 5.6e-3. The error is not
#: monotone in the factor, so the limit is kept where every case measured is at Talbot's own 1e-10 (a method limit,
#: refused with ``tline.reflections``; the circuit solver's lines or de Hoog's inversion take such lines).
REFLECTION_LIMIT = 1e-8

#: a line's time tolerance (its corners and its history's samples) in units in the last place of the time: the rounding
#: of t + τ − τ is a few units; corners of the circuit closer than this are one (review EX3-lines E1: it was 1e-9 τ)
TOL_ULP = 8


def step_response(t, lines, load: float, *, V: float = 1.0, r_source: float = 0.0, far="short",
                  M: int = 28) -> dict:
    """A step V (at t = 0) of a source with internal resistance ``r_source`` into a loop of the ``load`` and the
    ``lines`` (each with its far end ``far``: one value or one per line), all at rest before: the loop current
    I(s) = V/(s(R_s + R + Σ Z_in(s))) by Talbot's inversion; returns dict(t, current, load_voltage). Refused
    (``tline.reflections``) for a line whose reflections return with more than ``REFLECTION_LIMIT`` of their amplitude
    (Lenz's cables, a 200 km copper line): its staircase is the circuit solver's (``LosslessLine``, ``LossyLine``)."""
    lines = list(lines)
    for ln in lines:
        w1 = math.pi / (2.0 * ln.delay)
        back = float(np.abs(np.exp(-2.0 * ln.gamma(np.array([1j * w1])) * ln.length))[0])
        if back > REFLECTION_LIMIT:
            raise coded(ValueError(T("Talbot's inversion needs damped reflections: a wave returns from the line's far "
                                     "end with {back:.3g} of its amplitude at its quarter-wave frequency; step the "
                                     "line in the circuit solver instead", back=back)), "tline.reflections",
                        returned=back)
    F, _ = _loop_F(V, load, lines, r_source, far)
    i = talbot(F, t, M)
    return {"t": np.atleast_1d(np.asarray(t, float)), "current": i, "load_voltage": i * float(load)}


def dc_loop_current(lines, load: float, *, V: float = 1.0, r_source: float = 0.0) -> float:
    """The final (DC) current of the loop with every line shorted at its far end: V/(R_s + R + Σ R′l)."""
    return V / (r_source + load + sum(ln.resistance_dc for ln in lines))


# ------------------------------------------------------------------------------------------------ vector fitting
class RationalFit:
    """f(s) ≈ d + Σ r_n/(s − p_n) (complex pairs adjacent, p then p̄), with its error over the fitted samples."""

    def __init__(self, poles, residues, d, *, rms=None, max_abs=None, max_rel=None, band=None):
        self.poles = np.asarray(poles, complex)
        self.residues = np.asarray(residues, complex)
        self.d = float(d)
        self.rms, self.max_abs, self.max_rel, self.band = rms, max_abs, max_rel, band

    def __call__(self, s) -> np.ndarray:
        s = np.asarray(s, complex)
        return self.d + np.sum(self.residues / (s[..., None] - self.poles), axis=-1)

    def state_space(self):
        """A real realisation with states in the units of the input: ẋ = A x + B u, y = c·x + d u; a real pole p:
        ẋ = p x + |p| u, c = r/|p|; a pair p = α + iβ, r = r′ + ir″: x = (Re, Im) of |p|·(the complex state),
        A = [[α, −β], [β, α]], B = (|p|, 0), c = (2r′, −2r″)/|p|."""
        P, R = self.poles, self.residues
        n = P.size
        A = np.zeros((n, n))
        B = np.zeros(n)
        c = np.zeros(n)
        k = 0
        while k < n:
            p, r = P[k], R[k]
            m = abs(p)
            if abs(p.imag) == 0.0:
                A[k, k], B[k], c[k] = p.real, m, r.real / m
                k += 1
            else:
                A[k, k], A[k, k + 1], A[k + 1, k], A[k + 1, k + 1] = p.real, -p.imag, p.imag, p.real
                B[k] = m
                c[k], c[k + 1] = 2.0 * r.real / m, -2.0 * r.imag / m
                k += 2
        return A, B, c, self.d


def _pair_up(p, tol=1e-12):
    """Real poles and complex pairs (p with Im > 0, then p̄), stable (Re < 0: unstable ones flipped)."""
    p = np.asarray(p, complex)
    p = np.where(p.real > 0, -p.real + 1j * p.imag, p)
    re = np.abs(p.imag) <= tol * np.abs(p)
    real = np.sort(p[re].real)
    cpx = p[~re]
    cpx = cpx[cpx.imag > 0]
    out = [complex(x) for x in real]
    for q in sorted(cpx, key=lambda z: abs(z)):
        out += [q, np.conj(q)]
    return np.array(out, complex)


def _basis(s, poles):
    n = poles.size
    Phi = np.empty((s.size, n), complex)
    k = 0
    while k < n:
        p = poles[k]
        if p.imag == 0.0:
            Phi[:, k] = 1.0 / (s - p)
            k += 1
        else:
            a, b = 1.0 / (s - p), 1.0 / (s - np.conj(p))
            Phi[:, k], Phi[:, k + 1] = a + b, 1j * a - 1j * b
            k += 2
    return Phi


def _lstsq_real(A, b, w):
    Ar = np.vstack([(A * w[:, None]).real, (A * w[:, None]).imag])
    br = np.concatenate([(b * w).real, (b * w).imag])
    scale = np.linalg.norm(Ar, axis=0)
    scale[scale == 0] = 1.0
    x = np.linalg.lstsq(Ar / scale, br, rcond=None)[0] / scale
    return x


def _coeffs_to_residues(x, poles):
    n = poles.size
    r = np.empty(n, complex)
    k = 0
    while k < n:
        if poles[k].imag == 0.0:
            r[k] = x[k]
            k += 1
        else:
            r[k] = x[k] + 1j * x[k + 1]
            r[k + 1] = x[k] - 1j * x[k + 1]
            k += 2
    return r


def vector_fit(s, f, poles, *, weight=None, n_iter: int = 10, const: bool = True) -> RationalFit:
    """Fit f(s_k) ≈ d + Σ r_n/(s_k − p_n) by vector fitting (Gustavsen & Semlyen 1999): each iteration solves
    (σf)_fit = σ_fit f (their eq. (4)) for the residues of (σf) and of σ = 1 + Σ c̃_n/(s − a_n) in least squares (real
    and imaginary parts stacked, Appendix A, with complex pairs as in (A.5)–(A.6)), and takes the zeros of σ (the
    eigenvalues of A − b c̃ᵀ, Appendix B, (B.1)–(B.2)) as the new poles, flipping unstable ones; then the residues with
    the final poles (stage #2). ``weight``: the rows' weights (default 1); ``const``: fit d (else d = 0)."""
    s = np.asarray(s, complex).ravel()
    f = np.asarray(f, complex).ravel()
    w = np.ones(s.size) if weight is None else np.asarray(weight, float).ravel()
    poles = _pair_up(poles)
    n = poles.size
    for _ in range(int(n_iter)):
        Phi = _basis(s, poles)
        cols = [Phi] + ([np.ones((s.size, 1))] if const else []) + [-f[:, None] * Phi]
        x = _lstsq_real(np.hstack(cols), f, w)
        ct = x[-n:]
        Ad = np.zeros((n, n))
        bv = np.zeros(n)
        k = 0
        while k < n:
            p = poles[k]
            if p.imag == 0.0:
                Ad[k, k] = p.real
                bv[k] = 1.0
                k += 1
            else:
                Ad[k:k + 2, k:k + 2] = [[p.real, p.imag], [-p.imag, p.real]]
                bv[k], bv[k + 1] = 2.0, 0.0
                k += 2
        Hm = Ad - np.outer(bv, ct)
        new = np.linalg.eigvals(Hm)
        if not np.all(np.isfinite(new)):
            raise coded(RuntimeError(T("vector fitting failed: the relocated poles are not finite")),
                        "tline.fit_failed")
        poles = _pair_up(new)
        n = poles.size
    Phi = _basis(s, poles)
    cols = [Phi] + ([np.ones((s.size, 1))] if const else [])
    x = _lstsq_real(np.hstack(cols), f, w)
    res = _coeffs_to_residues(x[:n], poles)
    d = x[n] if const else 0.0
    fit = RationalFit(poles, res, d)
    err = fit(s) - f
    big = np.max(np.abs(f)) if f.size else 1.0
    fit.rms = float(np.sqrt(np.mean(np.abs(err) ** 2)))
    fit.max_abs = float(np.max(np.abs(err)) / big) if big > 0 else 0.0
    with np.errstate(divide="ignore", invalid="ignore"):
        rel = np.abs(err) / np.abs(f)
    fit.max_rel = float(np.max(rel[np.isfinite(rel)])) if np.any(np.isfinite(rel)) else math.inf
    return fit


def _log_poles(w_min, w_max, n):
    return -np.logspace(math.log10(w_min), math.log10(w_max), n).astype(complex)


# ------------------------------------------------------------------------------------------------ circuit elements
class _History:
    """Samples (t, value) of a line's outgoing waves; a corner kept as two samples at one time (left, then right)."""

    def __init__(self):
        self.t: list[float] = []
        self.v: list[np.ndarray] = []

    def add(self, t, v):
        self.t.append(float(t))
        self.v.append(np.array(v, float))

    def prune(self, t_keep):
        k = bisect.bisect_left(self.t, t_keep) - 2
        if k > 0:
            del self.t[:k]
            del self.v[:k]

    def at(self, s, left, tol):
        ts = self.t
        if s <= ts[0] + tol:
            if abs(s - ts[0]) <= tol and not left:
                j = bisect.bisect_right(ts, ts[0] + tol) - 1
                return self.v[j]
            return self.v[0]
        lo = bisect.bisect_left(ts, s - tol)
        hi = bisect.bisect_right(ts, s + tol)
        if hi > lo:                                 # a sample at s (two at a corner)
            return self.v[lo] if left else self.v[hi - 1]
        if lo >= len(ts):
            return self.v[-1]
        i0, i1 = lo - 1, lo
        t0, t1 = ts[i0], ts[i1]
        # a third sample on the same side of any corner (two samples at one time): quadratic interpolation, so that
        # the delayed wave has no kink at every sample (the step-size control would see one)
        # The third sample's distance δ from the interval (Δ = t1 − t0) sets the conditioning: the quadratic term
        # carries the samples' errors amplified by ≈ Δ/(4δ); a third sample closer than Δ/16 (a step landing just after
        # a long one) is replaced by the other neighbour, or by the linear interpolation if that is no better.
        cand = []
        if i1 + 1 < len(ts) and ts[i1 + 1] - t1 > tol:
            cand.append((i1 + 1, ts[i1 + 1] - t1))
        if i0 - 1 >= 0 and t0 - ts[i0 - 1] > tol:
            cand.append((i0 - 1, t0 - ts[i0 - 1]))
        i2 = None
        for j, dj in cand:
            if 16.0 * dj >= t1 - t0:
                i2 = j
                break
        if i2 is None:
            u = (s - t0) / (t1 - t0)
            return (1.0 - u) * self.v[i0] + u * self.v[i1]
        t2 = ts[i2]
        l0 = (s - t1) * (s - t2) / ((t0 - t1) * (t0 - t2))
        l1 = (s - t0) * (s - t2) / ((t1 - t0) * (t1 - t2))
        l2 = (s - t0) * (s - t1) / ((t2 - t0) * (t2 - t1))
        return l0 * self.v[i0] + l1 * self.v[i1] + l2 * self.v[i2]


class _LineElement(Element):
    """The common part of the line elements: four terminals a1, b1 (port 1), a2, b2 (port 2); unknowns i1, i2 (the
    currents into the line at a1 and a2, out at b1 and b2) and, with ``common="tie"``, icm (from b1 to b2).

    A line is a linear element: constant matrices (``matrices``) and sources (``source``: the waves that left the other
    port a delay ago, from the history). Two sets of matrices: the DC operating point's (``Circuit.dc``: the line's DC
    relations) and the transient's (while a ``LineTransient`` re-initialises and steps; it switches them through
    ``update``). In a plain ``circuits.Transient`` a line refuses at its first step (``tline.no_history``), in an AC
    analysis at once (``tline.no_ac``)."""

    linear = True
    piecewise = True
    energy_accounted = False

    def __init__(self, name, a1, b1, a2, b2, *, common="tie"):
        super().__init__(name, a1, b1, a2, b2)
        if common not in ("tie", "free"):
            raise _refuse(T("a line's common mode is 'tie' or 'free'"))
        self.common = common
        self._owner = None
        self.hist = None
        self._breaks: list[float] = []
        self.mode = "dc"

    def _base_internal(self):
        out = [("i1", "i", None), ("i2", "i", None)]
        if self.common == "tie":
            out.append(("icm", "i", None))
        return out

    @property
    def tau(self) -> float:
        raise NotImplementedError

    def _tol(self, t: float = 0.0) -> float:
        """The time tolerance of the line's corners and history at time t: ``TOL_ULP`` units in the last place of
        max(|t|, τ) (two times closer than that are one; every longer feature is kept)."""
        return TOL_ULP * math.ulp(max(abs(float(t)), self.tau, 1e-300))

    def _kcl(self, G):
        """Terminal rows: +i1 at a1, −i1 (+icm) at b1, +i2 at a2, −i2 (−icm) at b2; the tie's row v_b1 − v_b2 = 0."""
        G[0, 4] += 1.0
        G[1, 4] -= 1.0
        G[2, 5] += 1.0
        G[3, 5] -= 1.0
        if self.common == "tie":
            if self.idx is not None and self.idx[1] == self.idx[3]:
                G[6, 6] = 1.0          # b1 and b2 one node already (or both grounded): no tie current
            else:
                G[1, 6] += 1.0
                G[3, 6] -= 1.0
                G[6, 1], G[6, 3] = 1.0, -1.0

    def links(self):
        allp = [(i, j) for i in range(4) for j in range(i + 1, 4)]
        if self.common == "tie":
            same_b = self.idx is not None and self.idx[1] == self.idx[3]
            dc = [(0, 2)] + ([] if same_b else [(1, 3)])
            short = ([] if same_b else [(1, 3)]) + ([] if self._has_dc_resistance() else [(0, 2)])
        else:
            dc, short = [], []
        return {"dc": dc, "short": short, "vsrc": [], "cap": [], "any": allp}

    def _has_dc_resistance(self) -> bool:
        return False

    # modes
    def update(self, t, left=False) -> bool:
        new = "tran" if (self._owner is not None and self._owner._in_restart) else "dc"
        changed, self.mode = new != self.mode, new
        return changed

    def ac_source(self):
        raise coded(NotImplementedError(T("{name}: a transmission line has no lumped AC stamp; use "
                                          "Line.input_impedance for its exact frequency response", name=self.name)),
                    "tline.no_ac", element=self.name)

    def _no_history(self):
        return coded(RuntimeError(T("{name}: a transmission line needs its history: run the transient with "
                                    "lfphys.theories.approx.tline.transient", name=self.name)),
                     "tline.no_history", element=self.name)

    # history hooks (LineTransient)
    def _waves(self, xl) -> np.ndarray:
        raise NotImplementedError

    def _seed(self, t, xl):
        self.hist = _History()
        self.hist.add(t, self._waves(xl))
        self._breaks = []

    def _record(self, t, xl, restart):
        self.hist.add(t, self._waves(xl))
        self.hist.prune(t - self.tau * 1.5)
        if restart and self._propagates_corners():
            tb = t + self.tau
            tol = self._tol(tb)
            if not any(abs(b - tb) <= tol for b in self._breaks):
                bisect.insort(self._breaks, tb)

    def _propagates_corners(self) -> bool:
        return False

    def next_break(self, t):
        if self._owner is None:
            raise self._no_history()
        tol = self._tol(t) if self._breaks else 0.0
        while self._breaks and self._breaks[0] <= t + tol:
            self._breaks.pop(0)
        return self._breaks[0] if self._breaks else math.inf

    def delayed(self, t, left):
        if self.hist is None:
            raise self._no_history()
        return self.hist.at(t - self.tau, left, self._tol(t))


class LosslessLine(_LineElement):
    """A lossless line of impedance ``z0`` and delay ``delay`` between ports (a1, b1) and (a2, b2), by Branin's
    method of characteristics (see the module's docstring). At DC (an operating point) it is two ideal conductors:
    v₁ = v₂, i₁ = −i₂."""

    def __init__(self, name, a1, b1, a2, b2, *, z0: float, delay: float, common="tie"):
        super().__init__(name, a1, b1, a2, b2, common=common)
        self.z0 = _pos("Z₀", z0)
        self._tau = _pos("delay", delay)
        self.internal = tuple(self._base_internal())

    @classmethod
    def from_line(cls, name, a1, b1, a2, b2, line: Line, common="tie"):
        if line.lossy:
            raise _refuse(T("a LosslessLine needs a line without losses (R′ = 0, G′ = 0); use LossyLine"))
        return cls(name, a1, b1, a2, b2, z0=line.z0, delay=line.delay, common=common)

    @property
    def tau(self):
        return self._tau

    def _propagates_corners(self):
        return True

    def _waves(self, xl):
        v1, v2 = xl[0] - xl[1], xl[2] - xl[3]
        i1, i2 = xl[4], xl[5]
        return (v2 + self.z0 * i2, v1 + self.z0 * i1)     # (the wave arriving at port 1 later, at port 2 later)

    def matrices(self):
        n = 4 + len(self.internal)
        G = np.zeros((n, n))
        self._kcl(G)
        if self.mode == "dc":
            G[4, :4] = [1.0, -1.0, -1.0, 1.0]
            G[5, 4] = G[5, 5] = 1.0
        else:
            G[4, :2], G[4, 4] = [1.0, -1.0], -self.z0
            G[5, 2:4], G[5, 5] = [1.0, -1.0], -self.z0
        return np.zeros((n, n)), G

    def source(self, t, left=False):
        n = 4 + len(self.internal)
        s = np.zeros(n)
        if self.mode != "dc":
            e1, e2 = self.delayed(t, left)
            s[4], s[5] = -e1, -e2
        return s


class LossyLine(_LineElement):
    """A lossy line (``Line`` with resistive conductors) between ports (a1, b1) and (a2, b2): Y_c and the delayed
    propagation function rationally fitted over ``band`` = (ω_min, ω_max) rad/s (``n_yc`` and ``n_h`` poles, vector
    fitting, ``n_iter`` iterations), the fits' partial fractions integrated by the circuit solver as states. ``fit``
    reports the fits' errors (Y_c: largest relative error; H̃: largest absolute error over max|H̃|) on a sample grid
    twice as dense as the fitted one. ``max_fit_error``: refuse (``tline.fit_failed``) above it. At DC: v₁ − v₂ =
    R′l i₁, i₁ = −i₂ (the exact DC limit, not the fits'; a transient started from a DC state that carries current
    begins with the small difference between the two, at the fits' error level). ``fit_delay``: the delay taken out of H before its fit
    (default the wave front's l√(L′C′), the universal line model's choice: causal, the step then at most that delay;
    a shorter positive delay is allowed). The fits are not made passive: the closed loop's stability is that of the
    fitted model (with the wave front's delay the light-second loop's slowest mode decays, at −1.9·10⁻⁸ s⁻¹; without a
    delay its fit gives a growing mode, which is why a delay is required)."""

    def __init__(self, name, a1, b1, a2, b2, line: Line, *, band: tuple[float, float], n_yc: int | None = None,
                 n_h: int | None = None, n_iter: int = 15, samples_per_decade: int = 12, common="tie",
                 max_fit_error: float = 1e-3, h_floor: float = 1e-13, fit_delay: float | None = None):
        super().__init__(name, a1, b1, a2, b2, common=common)
        if not isinstance(line, Line):
            raise TypeError("line must be a tline.Line")
        self.line = line
        w0, w1 = _pos("ω_min", band[0]), _pos("ω_max", band[1])
        if not w1 > w0:
            raise _bad("ω_max/ω_min", w1 / w0, "> 1")
        self._tau = line.delay if fit_delay is None else _pos("fit_delay", fit_delay)
        if self._tau > line.delay * (1.0 + 1e-12):
            raise _bad("fit_delay", self._tau, "≤ l√(L′C′)")
        dec = math.log10(w1 / w0)
        n_yc = int(n_yc or max(6, round(3.0 * dec)))
        ws = np.logspace(math.log10(w0), math.log10(w1), max(40, int(samples_per_decade * dec)))
        s = 1j * ws
        yc = line.yc(s)
        self.fit_yc = vector_fit(s, yc, _log_poles(w0, w1, n_yc), weight=1.0 / np.abs(yc), n_iter=n_iter)
        Ht = line.propagation(s) * np.exp(s * self._tau)
        Ht = np.where(np.abs(Ht) < h_floor, 0.0, Ht)
        self.h_max = float(np.max(np.abs(Ht)))
        if self.h_max > 0.0:
            live = ws[np.abs(Ht) > 0]
            wh1 = min(w1, float(live.max()) * 10.0)
            n_h = int(n_h or max(4, round(3.0 * math.log10(wh1 / w0))))
            self.fit_h = vector_fit(s, Ht, _log_poles(w0, wh1, n_h), n_iter=n_iter, const=False)
        else:
            self.fit_h = None
        # errors on a denser grid
        wt = np.logspace(math.log10(w0), math.log10(w1), 2 * ws.size + 1)
        st = 1j * wt
        y_true = line.yc(st)
        err_yc = float(np.max(np.abs(self.fit_yc(st) - y_true) / np.abs(y_true)))
        if self.fit_h is not None:
            h_true = line.propagation(st) * np.exp(st * self._tau)
            err_h = float(np.max(np.abs(self.fit_h(st) - h_true)) / max(self.h_max, 1e-300))
        else:
            err_h = 0.0
        self.fit = {"band": (w0, w1), "yc_poles": self.fit_yc.poles.size,
                    "h_poles": 0 if self.fit_h is None else self.fit_h.poles.size, "yc_max_rel": err_yc,
                    "h_max_abs": err_h, "h_max": self.h_max, "delay": self._tau}
        worst = max(err_yc, err_h)
        if worst > max_fit_error:
            raise coded(RuntimeError(T("{name}: the line's rational fit is off by {err:.3g} (more than {tol:.3g}); "
                                       "widen the band's sampling or add poles", name=name, err=worst,
                                       tol=max_fit_error)), "tline.fit_failed", element=name, error=worst)
        self.Ay, self.By, self.cy, self.dy = self.fit_yc.state_space()
        ny = self.Ay.shape[0]
        if self.fit_h is not None:
            self.Ah, self.Bh, self.ch, _ = self.fit_h.state_space()
        else:
            self.Ah, self.Bh, self.ch = np.zeros((0, 0)), np.zeros(0), np.zeros(0)
        nh = self.Ah.shape[0]
        base = self._base_internal()
        self._j0 = 4 + len(base)                       # first state
        st = []
        for p in (1, 2):
            st += [(f"y{p}_{k}", "x", 1e-9) for k in range(ny)]
        for p in (1, 2):
            st += [(f"h{p}_{k}", "x", 1e-12) for k in range(nh)]
        self.internal = tuple(base + st)
        self.ny, self.nh = ny, nh

    @property
    def tau(self):
        return self._tau

    def _propagates_corners(self):
        return True

    def _has_dc_resistance(self):
        return self.line.r_dc > 0

    def _slices(self):
        j = self._j0
        ny, nh = self.ny, self.nh
        return (slice(j, j + ny), slice(j + ny, j + 2 * ny), slice(j + 2 * ny, j + 2 * ny + nh),
                slice(j + 2 * ny + nh, j + 2 * ny + 2 * nh))

    def _waves(self, xl):
        """(W₁, W₂): the incident current waves Y_c v_k + i_k of both ports."""
        y1, y2, _, _ = self._slices()
        v1, v2 = xl[0] - xl[1], xl[2] - xl[3]
        w1 = self.dy * v1 + self.cy @ xl[y1] + xl[4]
        w2 = self.dy * v2 + self.cy @ xl[y2] + xl[5]
        return (w1, w2)

    def matrices(self):
        n = 4 + len(self.internal)
        C, G = np.zeros((n, n)), np.zeros((n, n))
        self._kcl(G)
        y1, y2, h1, h2 = self._slices()
        dv = {1: np.array([1.0, -1.0, 0.0, 0.0]), 2: np.array([0.0, 0.0, 1.0, -1.0])}
        eye_y, eye_h = np.eye(self.ny), np.eye(self.nh)
        # Y_c states: d/dt x = A x + B v_k  →  q = x, f = −(A x + B v_k)
        for sl, p in ((y1, 1), (y2, 2)):
            C[sl, sl] = eye_y
            G[sl, sl] = -self.Ay
            G[sl, :4] = -np.outer(self.By, dv[p])
        if self.mode == "dc":
            G[4, :4] = [1.0, -1.0, -1.0, 1.0]
            G[4, 4] = -self.line.resistance_dc
            G[5, 4] = G[5, 5] = 1.0
        else:   # i_k − Y_c v_k + H̃ W_m(t − τ) = 0
            for row, sl_y, sl_h, p in ((4, y1, h1, 1), (5, y2, h2, 2)):
                G[row, row] = 1.0
                G[row, :4] += -self.dy * dv[p]
                G[row, sl_y] = -self.cy
                if self.nh:
                    G[row, sl_h] = self.ch
        if self.nh:
            for sl in (h1, h2):
                C[sl, sl] = eye_h
                G[sl, sl] = -self.Ah
            if self.mode == "dc":     # the steady states driven by the present incident waves
                for sl, sl_y, p_other, i_other in ((h1, y2, 2, 5), (h2, y1, 1, 4)):
                    G[sl, :4] += -np.outer(self.Bh, self.dy * dv[p_other])
                    G[sl, sl_y] += -np.outer(self.Bh, self.cy)
                    G[sl, i_other] += -self.Bh
        return C, G

    def source(self, t, left=False):
        n = 4 + len(self.internal)
        s = np.zeros(n)
        if self.mode != "dc" and self.nh:
            _, _, h1, h2 = self._slices()
            w1, w2 = self.delayed(t, left)
            s[h1] = -self.Bh * w2
            s[h2] = -self.Bh * w1
        return s


# ------------------------------------------------------------------------------------------------ the transient
class LineTransient(Transient):
    """``circuits.Transient`` with the history the line elements need: their outgoing waves recorded at every accepted
    step and at every re-initialisation (the value before a corner and after it), the history before t0 the start
    state, and the step bounded by the shortest delay (the delayed values are then always in the past)."""

    def __init__(self, circuit: Circuit, t_end: float, **kw):
        self._lines = [e for e in circuit.elements if isinstance(e, _LineElement)]
        for e in self._lines:
            e._owner = self
            e.hist = None
        self._seeded = False
        self._in_restart = False
        tau = min((e.tau for e in self._lines if e.tau > 0.0), default=math.inf)
        if math.isfinite(tau):
            kw["hmax"] = min(kw.get("hmax") or tau, tau)
        super().__init__(circuit, t_end, **kw)

    def _xl(self, e, x=None):
        return np.append(self.x if x is None else x, 0.0)[e.idx]

    def _next_stop(self):
        stop, restart = super()._next_stop()
        if not restart and stop < self.t_end:
            # a line's corner within its time tolerance after a stop that is no breakpoint (a reported time, a grid
            # time, a chunk's end): the corner is at this stop. Restart here; else the line's next_break, called at
            # this stop, passes over the corner as already reached and the history gets no corner there.
            # [error in earlier] a reported time 3e-13 s before a corner (EX3 r14: the light-second loop, a Step
            # with a 1.67 ns rise, t_points 8 per decade) lost it; the quadratic interpolation then ran through the
            # 1.67 ns ramp and returned −3e8 V a delay later, and the lamp «burnt» at 1.551 s at ~300 K.
            for e in self._lines:
                tol = e._tol(stop)
                if any(stop < b <= stop + tol for b in e._breaks[:2]):
                    restart = True
                    break
        return stop, restart

    def _restart(self, stall: float = 0.0):
        """The re-initialisation (``Transient._restart``) with the lines' histories told of it. [error in earlier]
        (review circuit-newton, N-3) it took no argument, which a stalled step passes (``Transient._stalled``): a
        diode's reverse recovery behind a line ended in a TypeError."""
        if not self._seeded:
            for e in self._lines:
                e._seed(self.t, self._xl(e))
            self._seeded = True
        self._in_restart = True
        try:
            super()._restart(stall)
        finally:
            self._in_restart = False
        for e in self._lines:
            e._record(self.t, self._xl(e), restart=True)

    def _accept(self, h, res, land_left, out, t1=None):
        super()._accept(h, res, land_left, out, t1)
        for e in self._lines:
            e._record(self.t, self._xl(e), restart=False)


def transient(circuit: Circuit, t_end: float, **kw) -> LineTransient:
    """A transient of a circuit with transmission lines (``LineTransient``; the arguments as ``Circuit.transient``)."""
    tr = LineTransient(circuit, t_end, **kw)
    circuit.last = tr
    return tr


def loop_circuit(V, load, line_left, line_right, *, r_source: float = 0.0, lossy_kw: dict | None = None,
                 load_element=None) -> Circuit:
    """The loop of the light-second circuit and of Lenz's bench: a source (EMF ``V``: a number or a waveform, from
    node "0" to "P", with ``r_source``) in the return conductors and the ``load`` (a resistance, or ``load_element``
    between "L" and "Rt") in the forward ones, between two lines shorted at their far ends: the left line from port
    ("L", "0") to its far end "XL", the right one from ("Rt", "P") to "XR". Lines are ``Line`` objects (lossless:
    ``LosslessLine``; lossy: ``LossyLine`` with ``lossy_kw``, e.g. ``band``). Elements: "V", "load", "line_L",
    "line_R"."""
    c = Circuit()
    c.add(VSource("V", "P", "0", as_waveform(V), r_out=r_source))
    if load_element is not None:
        c.add(load_element)
    else:
        c.add(Resistor("load", "L", "Rt", load))
    for nm, (a1, b1), far, ln in (("line_L", ("L", "0"), "XL", line_left), ("line_R", ("Rt", "P"), "XR", line_right)):
        if ln.lossy:
            c.add(LossyLine(nm, a1, b1, far, far, ln, **(lossy_kw or {})))
        else:
            c.add(LosslessLine.from_line(nm, a1, b1, far, far, ln))
    return c
