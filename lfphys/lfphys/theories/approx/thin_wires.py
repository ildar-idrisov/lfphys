# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Thin wires in the Laplace domain and in time: two parallel wires with a source and a load, the antenna (common)
mode with the transmission-line mode, from nanoseconds to the DC limit (EX3 design
``sources/explore_EX3_electricity_2026-11-29_design.md`` §5, §8 item 5; step E-W).

**The model (thin wires).** Each wire, radius a, carries an axial current I(x) spread uniformly round its surface (a
tube current) and has the internal impedance per metre Z_int(s) of an isolated round wire (Schelkunoff 1934, eq. (65),
``tline.wire_internal_impedance``: DC resistance, internal inductance, skin effect). On its surface the axial field of
all currents equals Z_int I, except in a gap where an applied field drives it: a source's EMF and a load's voltage
−Z I_gap, spread over the gap with a profile p(x) of unit integral; the gap's current is the current weighted with the
same p (Galerkin). Validity: a ≪ D (the proximity effect inside the metal and the charges' crowding, O((a/D)²), are
neglected), a ≪ the shortest wavelength of the run, the wires straight in vacuum; lumped elements linear (a filament
whose temperature hardly changes is a resistor; the run says how much it warms).

**Infinite parallel wires: the spectral solution** (``ParallelWires``, ``TwoWireBench``). Two wires along x, axes D
apart, the gaps at x = 0. With the axial Fourier transform Ĩ(ζ) = ∫ I(x) e^(−iζx) dx, κ = √(s²/c² + ζ²) (Re κ ≥ 0) and
the tube's exact kernel (the vector potential of a tube current averaged over a tube's surface: its own I₀(κa)K₀(κa),
the other's I₀(κa)²K₀(κD) by Graf's addition theorem), the integral equations are algebraic for each ζ:

    (κ²/(2π ε₀ s)) [G_s Ĩ_j + G_m Ĩ_k] + Z_int Ĩ_j = P(ζ) (V_j − Z_j I_j),    G_s = I₀K₀(κa), G_m = I₀(κa)² K₀(κD),

(the Lorenz gauge: E_x = −(c²κ²/s) A_x), so that the common mode (Ĩ₁ + Ĩ₂)/2 and the differential mode (Ĩ₁ − Ĩ₂)/2
decouple: m_c,d = (κ²/(2π ε₀ s))(G_s ± G_m) + Z_int, and the gaps' currents are I = Y (V − Z I) with

    Y = ½ [[y_c + y_d, y_c − y_d], [y_c − y_d, y_c + y_d]],    y_c,d(s) = (1/π) ∫₀^∞ P(ζ)² / m_c,d(ζ, s) dζ.

This is the treatment of two parallel wires by Marin (Sensor and Simulation Note 173, 1973: the modes A±(p) =
[K₀(pa) ± K₀(pd)]⁻¹ for a delta gap and a filament) and of the infinite tubular antenna with the exact kernel
(Wu's and King's, as restated in arXiv:2001.09281), here with the tube's kernel on both wires, the wire's internal
impedance and a finite gap. y_d is the TEM line's 1/Z_c (two half-lines in series) up to the radiation and the gap's
capacitance; y_c is the antenna's admittance, which no line theory has. The gap's profile is a Gaussian of rms width
b/√12 (that of a uniform gap of width b: an FDTD cell), P(ζ) = exp(−ζ²b²/24); a delta gap has an infinite admittance
with the exact kernel (SSN 73: «the input admittance of an antenna with an excitation gap of zero width is
infinite»), and the uniform gap's sinc² decays too slowly for an efficient quadrature (a Gaussian has no tail). The ζ
integral: composite Gauss–Legendre panels in ln ζ (``per_decade`` per decade, 8 nodes each) from 10⁻³ of the smallest
scale of the integrand (|s|/c, the diffusion scale √(2πε₀|s||Z_int|/10)) to 6.5 √12/b, with the scales |s|/c,
|Im s|/c, 1/D as panel edges. Valid until the wires' far ends can act at the gaps: a wave front returns attenuated by
e^(−2 Re γ L) and a diffusing charge by about e^(−L²R′C′/t); the run states the estimate (``far_end_estimate``,
``LongCircuit.common_far_end_exponent``).

**Time** by the inverse Laplace transform on the Bromwich line (no analytic continuation of y(s) is needed, so the
finite gap's profile, which grows off the real ζ axis, is allowed): de Hoog, Knight & Stokes's accelerated Fourier
series (the quotient-difference continued fraction with the improved remainder, written here in numpy from the
description in mpmath's ``inverselaplace`` (BSD), whose author also wrote the review Kuhlman, Numer. Algorithms 63, 339
(2013), arXiv:1204.4754), in windows of half a decade (T = 2 t_max, 2M + 1 abscissae γ + iπk/T, γ = −ln(tol)/(2T));
Abate & Whitt's Euler algorithm (INFORMS J. Comput. 18, 408 (2006), eq. (36)) is the second method. No time stepping:
no late-time instability of a marching scheme can arise (the known failure of marching-on-in-time); the inversion's
error is measured instead (two orders M, the two methods, closed forms).

**A finite loop of wires: the method of moments** (``WireMoM``, ``FiniteLoop``). For the far ends (the light-second
circuit: the wires joined by 1 m at x = ±L), the mixed-potential integral equation in the Laplace domain with the
reduced kernel g = e^(−sR/c)/(4πR), R = √(|r − r′|² + a²) (the current on the axis, the field on the surface: valid for
segments longer than about 8a, the NEC-2 user's guide's «Delta/a must be greater than about 8 for errors of less than
1%»), rooftop currents and Galerkin testing: Z_mn = s µ₀ ∫∫ Λ_m Λ_n t̂·t̂′ g + (1/(s ε₀)) Σ (±)(1/Δ Δ′) ∫∫ g +
Z_int ∫ Λ_m Λ_n; the lumped elements at nodes (a delta gap between two segments). The static part 1/(4πR) of pairs of
parallel segments that are near is integrated exactly (the overlap density of the two linear weights, a cubic per piece,
against the antiderivatives of vᵏ/√(v² + d²)); other pairs by Gauss–Legendre, the dynamic part (e^(−sR/c) − 1)/(4πR),
smooth, by 2 × 2 points (3 × 3 where |s|Δ/c ≥ 0.1). The loop's mirror symmetry x → −x (the current along the
path even) halves the system. A closed wire is solved by its loop current and its charges apart (a loop–tree split,
``WireMoM._solve_loop_charge``): the constant current is in the null space of the scalar potential's term P/(s ε₀),
which grows as 1/s, so that term's loop parts are taken as their exact value, zero, and the EFIE's low-frequency
breakdown does not arise (review EX3-lines E3: solved whole, the matrix's condition grew as 1/s² and its rounding
swamped the loop below |s| ~ 10⁻⁴ s⁻¹).

**Measured** (``tests/test_thin_wires.py``, 2026-12-04). The ζ quadrature converges to 1e-10 (4 against 8 panels per
decade); y_d Z_c − 1 = 1.4e-7 at low |s| (ln(D/a) against acosh(D/2a), (a/D)²/ln(D/a)), the gap's capacitance above;
the power balance at real frequencies (load + wires + far-field radiation = source) to 1e-4; de Hoog's inversion
against closed forms to 2e-8, M = 20 against 26 to 1e-8 on the spectral bench (from 18 ns on) and 7e-6 on the
finite loop, Abate & Whitt's Euler inversion within 1e-7–1e-6 of it. Within a few rise times of the signal's arrival
at the lamp (D/c = 3.3 ns, a 1.7 ns rise) both inversions converge slowly: at 10 ns de Hoog's M = 20 and 26 differ by
4e-5 and Euler (M = 15) by 5e-5–8e-5 (EX3 I, 2026-12-05); quote the inversions there to 1e-4; the engine's FDTD on the same bench (1 mm thin
wires, a hard source, a lumped lamp) within 0.5 % from 13 ns on (dx 5 and 10 cm; the currents 1 m along the wires
too); a dipole (length 1, radius 0.001) within 0.6 % of Hallén's equation with the exact kernel; the dipole's
far-field power against its input power to 2e-3; a long loop against the infinite wires at s = 10⁶ s⁻¹ to 2.4e-4 and,
on the light-second circuit at 10 s, the lamp's current to 2e-5. The light-second loop in the Laplace domain (review
EX3-lines, 2026-12-06): from s = 10⁻⁵ to 10⁻⁹ s⁻¹ its lamp current differs from the line theory's in proportion to s
(the common mode's charging), and at 10⁻¹² it is the DC loop's (the far ends' 2 × 1 m of wire included) to 1e-9; a
random 10⁻¹⁵ change of the matrices' entries moves it by 10⁻⁷–4·10⁻⁶ at |s| = 10⁻³ … 10 (the graded mesh's charges,
spanning 5 cm to 10⁷ m) and by less below. In time, at 10³–10⁴ s, that rounding is multiplied by de Hoog's e^(γt) (up
to 316 at a window's last time): the loop agrees with the line theory and the DC limit to its rounding floor, about
1e-4 (measured 1e-5–6e-5 across meshes, 1.8e-4 with the 10⁻¹⁵ change); at 10⁵ and 10⁶ s to 3e-7 and 9e-8.
"""

from __future__ import annotations

import math

import numpy as np
from scipy import constants as sc

from lfphys.codes import coded
from lfphys.i18n import T

from .tline import Line, bessel_ik_scaled, wire_internal_impedance

__all__ = ["C0", "EPS0", "MU0", "ETA0", "k0_scaled", "i0_scaled", "RampStep", "dehoog_nodes", "dehoog", "invert",
           "euler", "ParallelWires", "TwoWireBench", "WireMoM", "half_mesh", "FiniteLoop", "LongCircuit"]

ABOUT = {
    "layer": "theories", "kind": "approximation",
    "title": T("Thin wires: the antenna mode and the line mode of two parallel wires in time"),
    "statement": T("Two parallel thin wires with a source in one and a load in the other, solved in the Laplace "
                   "domain: for infinitely long wires exactly by the axial Fourier transform (the tube's exact "
                   "kernel, the wires' internal impedance with the skin effect, a finite gap), the common "
                   "(antenna) and differential (line) modes decoupled; for a finite loop of wires (the far ends "
                   "joined) by the method of moments with the reduced kernel; the currents and the load's voltage "
                   "in time by de Hoog's inversion on the Bromwich line, with Abate and Whitt's Euler inversion as "
                   "the second method."),
    "validity": T("thin wires: the radius much smaller than the spacing and than the shortest wavelength of the run, "
                  "the current uniform round each wire (the proximity effect neglected, O((a/D)²)), an isolated "
                  "wire's internal impedance; straight wires in vacuum; linear lumped elements at the gaps (a lamp "
                  "whose temperature barely changes); infinite wires until the far ends can act (an estimate is "
                  "stated); the method of moments with segments longer than 8 radii"),
    "basis": ["Marin, Sensor and Simulation Note 173 (1973): two parallel wires by the Fourier transform, the modes",
              "Mavrogordatos, Mystilidis, Papakanellos & Fikioris, arXiv:2001.09281 (2020): the exact and reduced "
              "kernels of the tubular antenna",
              "Latham & Lee, Sensor and Simulation Note 89 (1969); Sensor and Simulation Note 73: the infinite "
              "antenna in time, the delta gap's infinite admittance",
              "Schelkunoff, Bell Syst. Tech. J. 13, 532 (1934), eq. (65) (via lfphys.theories.approx.tline)",
              "de Hoog, Knight & Stokes, SIAM J. Sci. Stat. Comput. 3, 357 (1982) (as described in mpmath's "
              "inverselaplace and in Kuhlman, Numer. Algorithms 63, 339 (2013))",
              "Abate & Whitt, INFORMS J. Comput. 18, 408 (2006), eq. (36)",
              "Burke & Poggio, NEC-2 Part III, user's guide (1981): the thin-wire kernel's segment rules",
              "NIST DLMF §10.32 (K₀ as an integral, rotated for complex arguments)"],
    "conflicts": [T("lfphys.theories.approx.tline: the line theory has the differential mode only; here the common "
                    "(antenna) mode of the same wires is computed and subtracts from the load's current"),
                  T("lfphys.core.em.fdtd: Maxwell's equations on a grid resolve the gap and the fields; this module "
                    "replaces each wire by its thin-wire kernel and each gap by a smooth profile; on the same bench "
                    "they agree within 0.5 % from 13 ns on, and within about 2 % before, where the two gaps differ")],
}

C0 = sc.c
EPS0 = sc.epsilon_0
MU0 = sc.mu_0
ETA0 = math.sqrt(MU0 / EPS0)

_GL8X, _GL8W = np.polynomial.legendre.leggauss(8)
_GL2X, _GL2W = np.polynomial.legendre.leggauss(2)
_GL3X, _GL3W = np.polynomial.legendre.leggauss(3)
_GL6X, _GL6W = np.polynomial.legendre.leggauss(6)
_GL10X, _GL10W = np.polynomial.legendre.leggauss(10)


def _bad(what, value, rule):
    return coded(ValueError(T("thin wires: {what} = {value:.6g} must be {rule}", what=what, value=float(value),
                              rule=rule)), "thin_wires.bad_geometry", what=what, value=float(value))


def _pos(what, value):
    v = float(value)
    if not (math.isfinite(v) and v > 0):
        raise _bad(what, v, "> 0")
    return v


# ------------------------------------------------------------------------------------------------ Bessel functions
def k0_scaled(z) -> np.ndarray:
    """e^z K₀(z) for Re z ≥ 0, z ≠ 0. ``tline.bessel_ik_scaled`` (series, integrals, asymptotic series), and for
    2 < |z| ≤ 20 at any phase the integral K₀(z) = ∫₁^∞ e^(−zt)(t² − 1)^(−1/2) dt (DLMF 10.32.8) on the rotated path
    t = 1 + v² e^(−iφ), φ = ph z: e^z K₀(z) = 2 e^(−iφ/2) ∫₀^∞ e^(−|z|v²) (2 + v² e^(−iφ))^(−1/2) dv, an even,
    analytic integrand, by the trapezoidal rule (h = 0.04; geometric convergence). Near the imaginary axis tline's
    asymptotic series is not accurate at moderate |z|; this is."""
    z = np.atleast_1d(np.asarray(z, complex))
    shape = z.shape
    z = z.ravel()
    _, _, ke0, _ = bessel_ik_scaled(z)
    r = np.abs(z)
    mid = (r > 2.0) & (r <= 20.0)
    if np.any(mid):
        zm = z[mid]
        phi = np.angle(zm)
        h = 0.04
        v = np.arange(0.0, 4.6, h)
        w = np.full(v.size, h)
        w[0] = h / 2
        E = np.exp(-np.abs(zm)[:, None] * v * v) / np.sqrt(2.0 + v * v * np.exp(-1j * phi)[:, None])
        ke0[mid] = 2.0 * np.exp(-0.5j * phi) * (E @ w)
    return ke0.reshape(shape)


def i0_scaled(z) -> np.ndarray:
    """e^(−z) I₀(z) for Re z ≥ 0 (``tline.bessel_ik_scaled``)."""
    ie0, _, _, _ = bessel_ik_scaled(z)
    return ie0


# ------------------------------------------------------------------------------------------------ the source
class RampStep:
    """An EMF stepping from 0 to ``V`` with a raised-cosine rise of ``rise`` seconds (0: an ideal step):
    v(t) = (V/2)(1 − cos(πt/rise)) for 0 ≤ t ≤ rise. Laplace transform V(1 + e^(−s rise)) Ω²/(2s(s² + Ω²)),
    Ω = π/rise (derived by integrating the rise in closed form)."""

    def __init__(self, V: float = 1.0, rise: float = 0.0):
        self.V = float(V)
        self.rise = float(rise)
        if not (math.isfinite(self.rise) and self.rise >= 0):
            raise _bad("rise", self.rise, "≥ 0")

    def laplace(self, s):
        s = np.asarray(s, complex)
        if self.rise == 0:
            return self.V / s
        Om = math.pi / self.rise
        return self.V * (1 + np.exp(-s * self.rise)) * Om * Om / (2 * s * (s * s + Om * Om))

    def __call__(self, t):
        t = np.asarray(t, float)
        if self.rise == 0:
            return np.where(t > 0, self.V, 0.0)
        x = np.clip(t / self.rise, 0.0, 1.0)
        return np.where(t > 0, 0.5 * self.V * (1 - np.cos(math.pi * x)), 0.0)


# ------------------------------------------------------------------------------------------------ inversion
def dehoog_nodes(t_max: float, M: int = 20, tol: float = 1e-10):
    """The 2M + 1 abscissae p_k = γ + iπk/T of de Hoog's method for times up to t_max: T = 2 t_max,
    γ = −ln(tol)/(2T). Returns (p, T, γ)."""
    T_ = 2.0 * float(t_max)
    gamma = -math.log(tol) / (2.0 * T_)
    return gamma + 1j * math.pi * np.arange(2 * M + 1) / T_, T_, gamma


def dehoog(fp, t, T_: float, gamma: float, M: int) -> np.ndarray:
    """f(t) from the transform's values ``fp`` (shape (2M + 1, ...)) at ``dehoog_nodes``: the quotient-difference
    table, the continued fraction's coefficients d, the recurrences A_{n+1} = A_n + d_n z A_{n−1} (and B),
    z = e^(iπt/T), the improved remainder h(√(1 + d_{2M} z/h) − 1), h = (1 + (d_{2M−1} − d_{2M}) z)/2, and
    f = e^(γt)/T Re(A/B). Returns shape (len(t), ...).

    A transform that falls below the smallest doubles (a far wire's current before a signal can reach it: e^(−γx)),
    at every abscissa or from some k on, breaks the quotient–difference table (0/0, or quotients that underflow).
    [error in earlier] It gave NaN with numpy's warnings. Such a column's Fourier series has converged without
    acceleration: where the terms from the first zero (or the last three) are below 1e-15 of the largest, it is
    summed directly, f = (e^(γt)/T) Re[F(γ)/2 + Σ F(p_k) e^(iπkt/T)] (0 if F is 0 everywhere), the error the
    method's discretisation error ``tol``. A breakdown with a tail that has not decayed is refused
    (``thin_wires.inversion_failed``)."""
    fp = np.asarray(fp, complex)
    extra = fp.shape[1:]
    fp = fp.reshape(fp.shape[0], -1)
    npt = 2 * M + 1
    if fp.shape[0] != npt:
        raise _bad("len(fp)", fp.shape[0], f"2M + 1 = {npt}")
    t = np.atleast_1d(np.asarray(t, float))
    n = fp.shape[1]
    out = np.full((t.size, n), np.nan)
    full = np.all(fp != 0, axis=0)
    if np.any(full):
        with np.errstate(divide="ignore", invalid="ignore", over="ignore", under="ignore"):
            out[:, full] = _dehoog_table(fp[:, full], t, T_, gamma, M)
    z = None
    for j in np.nonzero(~np.all(np.isfinite(out), axis=0))[0]:
        a = np.abs(fp[:, j])
        big = float(a.max())
        zeros = np.nonzero(a == 0)[0]
        k0 = int(zeros[0]) if zeros.size else npt - 3
        if big > 0 and not float(a[k0:].max()) <= 1e-15 * big:
            raise coded(RuntimeError(T("thin wires: de Hoog's inversion broke down (a zero divisor in the "
                                       "quotient–difference table) where the transform has not decayed")),
                        "thin_wires.inversion_failed")
        if z is None:
            z = np.exp(1j * math.pi * np.outer(t, np.arange(npt)) / T_)
        w = fp[:, j].copy()
        w[0] *= 0.5
        out[:, j] = np.exp(gamma * t) / T_ * (z @ w).real
    return out.reshape((t.size,) + extra)


def _dehoog_table(fp, t, T_: float, gamma: float, M: int) -> np.ndarray:
    n = fp.shape[1]
    npt = 2 * M + 1
    e = np.zeros((npt, M + 1, n), complex)
    q = np.zeros((2 * M, M, n), complex)
    q[0, 0] = fp[1] / (fp[0] / 2)
    q[1:, 0] = fp[2:npt] / fp[1:npt - 1]
    for r in range(1, M + 1):
        mr = 2 * (M - r) + 1
        e[0:mr, r] = q[1:mr + 1, r - 1] - q[0:mr, r - 1] + e[1:mr + 1, r - 1]
        if r != M:
            mq = 2 * (M - r)
            q[0:mq, r] = q[1:mq + 1, r - 1] * e[1:mq + 1, r] / e[0:mq, r]
    d = np.zeros((npt, n), complex)
    d[0] = fp[0] / 2
    for r in range(1, M + 1):
        d[2 * r - 1] = -q[0, r - 1]
        d[2 * r] = -e[0, r]
    z = np.exp(1j * math.pi * t / T_)[:, None]
    A0 = np.zeros((t.size, n), complex)
    A1 = np.broadcast_to(d[0], (t.size, n)).astype(complex)
    B0 = np.ones((t.size, n), complex)
    B1 = np.ones((t.size, n), complex)
    for i in range(1, 2 * M):
        A0, A1 = A1, A1 + d[i] * A0 * z
        B0, B1 = B1, B1 + d[i] * B0 * z
    h = (1 + (d[2 * M - 1] - d[2 * M]) * z) / 2
    rem = h * (np.sqrt(1 + d[2 * M] * z / h) - 1)
    return np.exp(gamma * t)[:, None] / T_ * ((A1 + rem * A0) / (B1 + rem * B0)).real


def invert(F, t, *, M: int = 20, tol: float = 1e-10, per_window: float = 10 ** 0.5, F_many=None):
    """f(t) for every t > 0 by ``dehoog`` in windows (t_max/per_window, t_max]: F(s) → array (any shape) at one s,
    or ``F_many(p)`` → array (len(p), ...) for a window's abscissae (a solver may choose its discretisation per
    window). Returns shape (len(t), ...)."""
    t = np.atleast_1d(np.asarray(t, float))
    if np.any(~np.isfinite(t)) or np.any(t <= 0):
        raise coded(ValueError(T("thin wires: the times of an inversion must be finite and positive")),
                    "thin_wires.bad_time")
    order = np.argsort(t)
    ts = t[order]
    out = None
    k = 0
    while k < ts.size:
        t_max = ts[k] * per_window * (1 - 1e-12)
        sel = (ts >= ts[k]) & (ts <= t_max)
        t_max = float(ts[sel].max())
        p, T_, g = dehoog_nodes(t_max, M, tol)
        vals = np.asarray(F_many(p)) if F_many is not None else np.array([F(pk) for pk in p])
        f = dehoog(vals, ts[sel], T_, g, M)
        if out is None:
            out = np.zeros((ts.size,) + f.shape[1:])
        out[sel] = f
        k = int(np.nonzero(sel)[0][-1]) + 1
    res = np.empty_like(out)
    res[order] = out
    return res


def euler(F, t, M: int = 15) -> np.ndarray:
    """Abate & Whitt's Euler inversion (INFORMS J. Comput. 18, 408 (2006), eq. (36)):
    f(t) ≈ (10^(M/3)/t) Σ_{k=0}^{2M} η_k Re F(β_k/t), β_k = M ln 10/3 + iπk, η_k = (−1)^k ξ_k, ξ₀ = ½,
    ξ_k = 1 (1 ≤ k ≤ M), ξ_{2M} = 2^(−M), ξ_{2M−k} = ξ_{2M−k+1} + 2^(−M) C(M, k); about 0.6 M significant digits
    in exact arithmetic, fewer in double precision (the factor 10^(M/3))."""
    xi = np.zeros(2 * M + 1)
    xi[0] = 0.5
    xi[1:M + 1] = 1.0
    xi[2 * M] = 2.0 ** -M
    for k in range(1, M):
        xi[2 * M - k] = xi[2 * M - k + 1] + 2.0 ** -M * math.comb(M, k)
    eta = (-1.0) ** np.arange(2 * M + 1) * xi
    beta = M * math.log(10) / 3 + 1j * math.pi * np.arange(2 * M + 1)
    out = []
    for tt in np.atleast_1d(np.asarray(t, float)):
        vals = np.array([np.asarray(F(b / tt)) for b in beta])
        out.append(10 ** (M / 3) / tt * np.tensordot(eta, vals.real, axes=(0, 0)))
    return np.array(out)


# ------------------------------------------------------------------------------------------------ infinite wires
class ParallelWires:
    """Two infinitely long parallel round wires, radius ``a``, axes ``D`` apart, of ``resistivity`` (None: perfect
    conductors), with gaps of width ``gap`` at x = 0 (the Gaussian profile of the same rms width)."""

    def __init__(self, a: float, D: float, *, resistivity: float | None = None, mu_r: float = 1.0,
                 gap: float = 0.05, per_decade: int = 4):
        self.a, self.D, self.gap = _pos("a", a), _pos("D", D), _pos("gap", gap)
        if not D > 2 * a:
            raise _bad("D/a", D / a, "> 2")
        self.resistivity = None if resistivity is None else _pos("resistivity", resistivity)
        self.mu_r = float(mu_r)
        self.w = self.gap / math.sqrt(12.0)
        self.per_decade = int(per_decade)

    def z_int(self, s) -> np.ndarray:
        s = np.asarray(s, complex)
        if self.resistivity is None:
            return np.zeros(s.shape, complex)
        return wire_internal_impedance(s, self.a, self.resistivity, self.mu_r)

    def profile(self, zeta) -> np.ndarray:
        """P(ζ) of the gap (unit integral): exp(−ζ² b²/24)."""
        return np.exp(-0.5 * (np.asarray(zeta) * self.w) ** 2)

    def kernel(self, kappa):
        """(G_s, G_m) = (I₀K₀(κa), I₀(κa)² K₀(κD)) for Re κ ≥ 0."""
        x, y = kappa * self.a, kappa * self.D
        i0 = i0_scaled(x)
        return i0 * k0_scaled(x), i0 * i0 * k0_scaled(y) * np.exp(2 * x - y)

    def _nodes(self, s: complex, zi: complex, zmax: float, more=()):
        scales = [abs(s) / C0, abs(s.imag) / C0, 1.0 / self.D]
        if zi != 0:
            scales.append(math.sqrt(2 * math.pi * EPS0 * abs(s) * abs(zi) / 10.0))
        zlo = 1e-3 * min(x for x in scales if x > 0)
        nd = max(1, int(math.ceil(math.log10(zmax / zlo) * self.per_decade)))
        e = np.exp(np.linspace(math.log(zlo), math.log(zmax), nd + 1))
        extra = [x for x in scales if zlo < x < zmax]
        zb = abs(s.imag) / C0
        if zb > 0:              # the branch point (and the TEM pole) at ζ = ±is/c: panels clustered round |Im s|/c
            off = max(abs(s.real) / C0, 1e-9 * zb) * 0.5
            while off < 0.9 * zb:
                extra += [zb - off, zb + off]
                off *= 2.0
        e = np.unique(np.concatenate([e, [x for x in extra if zlo < x < zmax], [x for x in more if zlo < x < zmax]]))
        a, b = np.concatenate([[0.0], e[:-1]]), e
        x = (0.5 * (b - a))[:, None] * _GL8X + (0.5 * (a + b))[:, None]
        w = (0.5 * (b - a))[:, None] * _GL8W
        return x.ravel(), w.ravel()

    def mode_denominators(self, zeta, s: complex, zi: complex | None = None):
        """(m_c, m_d)(ζ, s) in Ω/m."""
        s = complex(s)
        if zi is None:
            zi = complex(self.z_int(np.array([s]))[0])
        kap = np.sqrt((s / C0) ** 2 + np.asarray(zeta, complex) ** 2)
        gs, gm = self.kernel(kap)
        f = kap * kap / (2 * math.pi * EPS0 * s)
        return f * (gs + gm) + zi, f * (gs - gm) + zi

    def modal_admittance(self, s: complex):
        """(y_c, y_d) in siemens at one s (Re s > 0, or on the imaginary axis for lossy wires)."""
        s = complex(s)
        zi = complex(self.z_int(np.array([s]))[0])
        z, w = self._nodes(s, zi, 6.5 / self.w)
        mc, md = self.mode_denominators(z, s, zi)
        P2 = self.profile(z) ** 2
        return complex(np.sum(w * P2 / mc) / math.pi), complex(np.sum(w * P2 / md) / math.pi)

    @staticmethod
    def port_matrix(yc, yd) -> np.ndarray:
        return 0.5 * np.array([[yc + yd, yc - yd], [yc - yd, yc + yd]])

    def spectrum(self, zeta, s: complex, drive) -> tuple[np.ndarray, np.ndarray]:
        """Ĩ₁(ζ), Ĩ₂(ζ) for the gaps' net drives (V_j − Z_j I_j) = ``drive`` (2,)."""
        mc, md = self.mode_denominators(zeta, s)
        P = self.profile(zeta)
        dc, dd = 0.5 * (drive[0] + drive[1]), 0.5 * (drive[0] - drive[1])
        ic, id_ = P * dc / mc, P * dd / md
        return ic + id_, ic - id_

    def current_at(self, x: float, s: complex, drive) -> np.ndarray:
        """I₁(x), I₂(x) = (1/π) ∫₀^∞ cos(ζx) Ĩ(ζ) dζ (the panels of ``modal_admittance`` and, above 1/x, edges
        every half period of cos(ζx), to 9.5 √12/b). The cost grows with x/b."""
        x = abs(float(x))
        s = complex(s)
        zi = complex(self.z_int(np.array([s]))[0])
        zmax = 9.5 / self.w
        more = np.linspace(1.0 / x, zmax, int(math.ceil((zmax - 1.0 / x) * x / math.pi)) + 1) if x * zmax > 1 else ()
        z, w = self._nodes(s, zi, zmax, more)
        i1, i2 = self.spectrum(z, s, drive)
        c = np.cos(z * x) * w / math.pi
        return np.array([np.sum(c * i1), np.sum(c * i2)])

    def far_end_estimate(self, t: float, L: float) -> float:
        """An estimate of the far ends' relative effect at the gaps at time t for wires of length L each way: 0
        before a wave front can return (2L/c); for lossy wires the reflected diffusion of the differential mode,
        e^(−(2L)²/(4 D_d t)), D_d = 1/(R′_loop C′) = 1/(2R′ πε₀/acosh(D/2a)). The common mode diffuses faster
        (``LongCircuit.common_far_end_exponent``)."""
        if t < 2 * L / C0:
            return 0.0
        if self.resistivity is None:
            return 1.0
        Rp = self.resistivity / (math.pi * self.a ** 2)
        Cd = math.pi * EPS0 / math.acosh(self.D / (2 * self.a))
        return math.exp(-L * L * 2 * Rp * Cd / t)

    def power_balance(self, omega: float, V: float, Z_source: complex, Z_load: complex, n_theta: int = 400) -> dict:
        """At s = iω (lossy wires: Z_int > 0, so that every current decays along x), the power the source delivers
        ½ Re(V I₁*) − ½ Re Z_s |I₁|², against the load's ½ Re Z_L |I₂|², the wires' ½ Re Z_int (1/2π)∫(|Ĩ₁|²+|Ĩ₂|²)dζ
        and the radiated power from the far field of the two line currents (independent of the kernel):
        (η₀k²/16π) ∫₀^π sin³θ [|A|² + |B|² + 2 Re(A*B) J₀(kD sin θ)] dθ, A, B = Ĩ₁,₂(k cos θ)."""
        if self.resistivity is None:
            raise _bad("resistivity", 0.0, "> 0 for a power balance at real frequencies")
        s = 1j * float(omega)
        yc, yd = self.modal_admittance(s)
        Y = self.port_matrix(yc, yd)
        Z = np.diag([Z_source, Z_load])
        I = np.linalg.solve(np.eye(2) + Y @ Z, Y @ np.array([V, 0.0]))
        drive = np.array([V, 0.0]) - Z @ I
        zi = complex(self.z_int(np.array([s]))[0])
        z, w = self._nodes(s, zi, 9.5 / self.w)
        i1, i2 = self.spectrum(z, s, drive)
        p_ohm = 0.5 * zi.real * np.sum(w * (abs(i1) ** 2 + abs(i2) ** 2)) * 2 / (2 * math.pi)
        k = omega / C0
        gx, gw = np.polynomial.legendre.leggauss(n_theta)
        th, wth = 0.5 * math.pi * (gx + 1), 0.5 * math.pi * gw
        A, B = self.spectrum(k * np.cos(th), s, drive)
        bD = np.maximum(k * self.D * np.sin(th), 1e-12)
        J0 = (i0_scaled(1j * bD) * np.exp(1j * bD)).real          # J₀(x) = I₀(ix)
        integrand = np.sin(th) ** 3 * (abs(A) ** 2 + abs(B) ** 2 + 2 * (np.conj(A) * B).real * J0)
        p_rad = ETA0 * k * k / (16 * math.pi) * float(np.sum(wth * integrand))
        p_in = 0.5 * (V * np.conj(I[0])).real - 0.5 * np.real(Z_source) * abs(I[0]) ** 2
        p_load = 0.5 * np.real(Z_load) * abs(I[1]) ** 2
        return {"source": float(p_in), "load": float(p_load), "wires": float(p_ohm), "radiated": float(p_rad),
                "currents": I}


class TwoWireBench:
    """The light-second circuit's centre on infinite wires: a source (``source``: an EMF ``RampStep`` behind
    ``r_source``) in the gap of wire 1, a load ``r_load`` (the lamp) in the gap of wire 2, both at x = 0. Currents
    along +x on both wires; the load's voltage is r_load times its current's magnitude in the loop's sense
    (−I₂)."""

    def __init__(self, wires: ParallelWires, source: RampStep, r_source: float = 0.0, r_load: float = 1.0):
        self.wires, self.source = wires, source
        self.r_source, self.r_load = float(r_source), float(r_load)

    def laplace(self, s: complex) -> np.ndarray:
        """[I₁, I₂, y_c V, y_d V] at the gaps (A·s)."""
        yc, yd = self.wires.modal_admittance(s)
        V = complex(self.source.laplace(s))
        Y = self.wires.port_matrix(yc, yd)
        I = np.linalg.solve(np.eye(2) + Y @ np.diag([self.r_source, self.r_load]), Y @ np.array([V, 0.0]))
        return np.array([I[0], I[1], yc * V, yd * V])

    def currents_at_laplace(self, x: float, s: complex) -> np.ndarray:
        """[I₁(x), I₂(x)] along +x at a distance x from the gaps (``ParallelWires.current_at``)."""
        I = self.laplace(s)[:2]
        V = complex(self.source.laplace(s))
        drive = np.array([V - self.r_source * I[0], -self.r_load * I[1]])
        return self.wires.current_at(x, s, drive)

    def currents_at(self, x: float, t, **kw) -> dict:
        """I₁, I₂ and the common and differential currents at distance x from the gaps, in time."""
        f = invert(lambda s: self.currents_at_laplace(x, s), t, **kw)
        return {"I1": f[:, 0], "I2": f[:, 1], "I_common": 0.5 * (f[:, 0] + f[:, 1]),
                "I_differential": 0.5 * (f[:, 0] - f[:, 1])}

    def tem_laplace(self, s: complex) -> complex:
        """The line theory's load current (the loop's sense): V/(R_s + R_L + 2 Z_c), Z_c of ``tline.Line``."""
        w = self.wires
        line = Line.two_wire(w.D, w.a, 1.0, resistivity=w.resistivity) if w.resistivity else Line.two_wire(w.D, w.a,
                                                                                                         1.0)
        zc = complex(line.zc(np.array([complex(s)]))[0])
        return complex(self.source.laplace(s)) / (self.r_source + self.r_load + 2 * zc)

    def response(self, t, **kw) -> dict:
        """Time histories at the gaps: I_source (wire 1), I_load (the lamp, loop sense), V_load, I_common,
        I_differential (at the gaps, (I₁ ± I₂)/2), I_tem (the line theory's lamp current), the ratio."""
        f = invert(lambda s: np.concatenate([self.laplace(s), [self.tem_laplace(s)]]), t, **kw)
        I1, I2 = f[:, 0], f[:, 1]
        return {"t": np.atleast_1d(np.asarray(t, float)), "I_source": I1, "I_load": -I2, "V_load": -I2 * self.r_load,
                "I_common": 0.5 * (I1 + I2), "I_differential": 0.5 * (I1 - I2), "I_tem": f[:, 4]}


# ------------------------------------------------------------------------------------------------ method of moments
def _antider(v, d):
    """K_k(v), k = 0..3: antiderivatives of v^k/√(v² + d²)."""
    r = np.sqrt(v * v + d * d)
    k0 = np.arcsinh(v / d)
    return np.array([k0, r, 0.5 * (v * r - d * d * k0), r ** 3 / 3.0 - d * d * r])


def parallel_static(A1: float, A2: float, B1: float, B2: float, d: float) -> np.ndarray:
    """Exactly ∫∫ f_α(u) f_β(u′) /√((x − x′)² + d²) dx dx′ (α, β = 0: 1 − u, 1: u) for a segment on [A1, A2]
    (x = A1 + u(A2 − A1)) and a parallel one from B1 to B2 on the same axis (x′ = B1 + u′(B2 − B1)), offset d: the
    overlap density W(v) = ∫ f_α f_β dx at fixed v = x − x′ is a cubic on each of the three pieces between the
    breakpoints (computed exactly at four Chebyshev nodes by 2-point Gauss in x), integrated against the closed-form
    moments ∫ vᵏ/√(v² + d²) dv; a piece far from v = 0 compared with its length by 10-point Gauss in v instead."""
    dk = A2 - A1
    lo, hi = min(B1, B2), max(B1, B2)
    scale = max(dk, hi - lo)

    def Wv(v):
        x0, x1 = max(A1, lo + v), min(A2, hi + v)
        r = np.zeros((2, 2))
        if x1 <= x0:
            return r
        xm, xh = 0.5 * (x0 + x1), 0.5 * (x1 - x0)
        for gx, gw in zip(_GL2X, _GL2W):
            x = xm + xh * gx
            u = (x - A1) / dk
            up = (x - v - B1) / (B2 - B1)
            r += gw * xh * np.outer((1 - u, u), (1 - up, up))
        return r

    br = sorted([A1 - hi, A1 - lo, A2 - hi, A2 - lo])
    out = np.zeros((2, 2))
    for p0, p1 in zip(br[:-1], br[1:]):
        if p1 - p0 <= 1e-9 * scale:
            continue
        c, hl = 0.5 * (p0 + p1), 0.5 * (p1 - p0)
        if math.hypot(max(0.0, abs(c) - hl), d) > 2.0 * hl:
            for gx, gw in zip(_GL10X, _GL10W):
                v = c + hl * gx
                out += gw * hl * Wv(v) / math.sqrt(v * v + d * d)
            continue
        tau = hl * np.cos(np.pi * (np.arange(4) + 0.5) / 4)
        coef = np.linalg.solve(np.vander(tau / hl, 4, increasing=True),
                               np.array([Wv(c + tv) for tv in tau]).reshape(4, 4))
        mom = _antider(p1, d) - _antider(p0, d)
        mt = np.array([sum(math.comb(k, m) * (-c) ** (k - m) * mom[m] for m in range(k + 1)) / hl ** k
                       for k in range(4)])
        out += (mt @ coef).reshape(2, 2)
    return out


class WireMoM:
    """A thin wire along a polyline of nodes ``P`` (n × 3), open (the current zero at both ends) or closed (a loop),
    radius ``a``: the Laplace-domain Galerkin system Z(s) I = V − Z_lumped I for the node currents (rooftops, along
    the path). ``mirror``: an optional node map n → n′ of a symmetry under which the path current is even
    (I(n′) = I(n)); the system is then solved for one half. Segments shorter than 8a are refused
    (``thin_wires.segment_short``)."""

    def __init__(self, P, a: float, *, closed: bool, mirror=None, check_segments: bool = True):
        self.P = np.asarray(P, float)
        self.a = _pos("a", a)
        self.closed = bool(closed)
        self.S = self.P if closed else self.P[:-1]
        self.E = np.roll(self.P, -1, axis=0) if closed else self.P[1:]
        self.dl = np.linalg.norm(self.E - self.S, axis=1)
        if check_segments and np.min(self.dl) < 8 * self.a:
            raise coded(ValueError(T("thin wires: a segment of {dl:.4g} m is shorter than 8 radii ({lim:.4g} m): the "
                                     "reduced kernel is not accurate there", dl=float(np.min(self.dl)),
                                     lim=8 * self.a)), "thin_wires.segment_short")
        self.t = (self.E - self.S) / self.dl[:, None]
        self.N = len(self.dl)
        nn = len(self.P)
        # unknown nodes: closed: all; open: 1 .. n-2
        self.nodes = np.arange(nn) if closed else np.arange(1, nn - 1)
        if mirror is None:
            self.rows = self.nodes
            self.fold = None
        else:
            mirror = np.asarray(mirror, int)
            self.rows = np.array([n for n in self.nodes if n <= mirror[n]])
            self.fold = mirror
        # segments touched by the rows' rooftops: seg n-1 (rising) and seg n (falling)
        rs = set()
        for n in self.rows:
            for k in ((n - 1) % self.N if closed else n - 1, n % self.N if closed else n):
                if 0 <= k < self.N:
                    rs.add(k)
        self.seg_rows = np.array(sorted(rs))
        self._static()

    def _gauss(self, X, W):
        u = 0.5 * (X + 1)
        pts = self.S[:, None, :] + u[None, :, None] * (self.E - self.S)[:, None, :]
        return pts, u, 0.5 * W[None, :] * self.dl[:, None]

    def _pairs(self, X, W, kern, segs=None):
        """W[α, β, k, j] for k in ``segs`` (default ``seg_rows``), all j, by Gauss product with ``kern(R)`` (each k's
        block computed alone: a subset gives the same numbers as the whole)."""
        segs = self.seg_rows if segs is None else segs
        pts, u, w = self._gauss(X, W)
        fa = np.stack([1 - u, u])
        out = None
        for i, k in enumerate(segs):
            R = np.sqrt(((pts[k][:, None, None, :] - pts[None, :, :, :]) ** 2).sum(-1) + self.a ** 2)
            g = kern(R)
            t1 = np.einsum("g,ag,gjh->ajh", w[k], fa, g)
            blk = np.einsum("ajh,jh,bh->abj", t1, w, fa)
            if out is None:
                out = np.zeros((2, 2, len(segs), self.N), blk.dtype)
            out[:, :, i, :] = blk
        return out

    def _static(self):
        Wst = self._pairs(_GL6X, _GL6W, lambda R: 1.0 / (4 * math.pi * R))
        cen = 0.5 * (self.S + self.E)
        for i, k in enumerate(self.seg_rows):
            dist = np.linalg.norm(cen - cen[k], axis=1) - 0.5 * (self.dl + self.dl[k])
            for j in np.nonzero(dist < 2.0 * np.maximum(self.dl, self.dl[k]))[0]:
                if abs(float(self.t[k] @ self.t[j])) > 1 - 1e-12:
                    tk = self.t[k]
                    B1 = float((self.S[j] - self.S[k]) @ tk)
                    B2 = float((self.E[j] - self.S[k]) @ tk)
                    off = (self.S[j] - self.S[k]) - B1 * tk
                    d = math.sqrt(float(off @ off) + self.a ** 2)
                    Wst[:, :, i, j] = parallel_static(0.0, self.dl[k], B1, B2, d) / (4 * math.pi)
                else:
                    Wst[:, :, i, j] = self._sub_gauss(k, j)
        self.Wst = Wst

    def _sub_gauss(self, k, j, nsub=8):
        X = np.concatenate([(-1 + (2 * i + 1 + _GL6X) / nsub) for i in range(nsub)])
        u = 0.5 * (X + 1)
        Wt = np.tile(_GL6W, nsub) / nsub
        pk = self.S[k] + u[:, None] * (self.E[k] - self.S[k])
        pj = self.S[j] + u[:, None] * (self.E[j] - self.S[j])
        g = 1 / (4 * math.pi * np.sqrt(((pk[:, None] - pj[None]) ** 2).sum(-1) + self.a ** 2))
        fa = np.stack([1 - u, u])
        return np.einsum("ag,g,gh,h,bh->ab", fa, 0.5 * Wt * self.dl[k], g, 0.5 * Wt * self.dl[j], fa)

    def _dynamic(self, s: complex, segs=None):
        X, W = (_GL2X, _GL2W) if abs(s) * float(np.max(self.dl)) / C0 < 0.1 else (_GL3X, _GL3W)

        def kern(R):
            x = s * R / C0
            return np.where(np.abs(x) < 1e-4, -s / C0 * (1 - x / 2 + x * x / 6),
                            np.expm1(-x) / np.where(R > 0, R, 1.0)) / (4 * math.pi)
        return self._pairs(X, W, kern, segs)

    def matrix(self, s: complex, z_int: complex = 0.0) -> np.ndarray:
        """Z(s) rows ``rows`` × columns ``nodes`` (folded by the mirror when given)."""
        za, zq = self.matrix_parts(s, z_int)
        return za + zq

    def multiplicity(self) -> np.ndarray:
        """Per row, the number of nodes it stands for: 2 for a node and its mirror image, 1 for a node on the mirror
        (1 everywhere without a mirror). The folded system's rows times these are the Galerkin tests of the even
        currents (the full system's rows of both nodes added)."""
        if self.fold is None:
            return np.ones(len(self.rows))
        return np.array([1.0 if int(self.fold[n]) == int(n) else 2.0 for n in self.rows])

    def matrix_parts(self, s: complex, z_int: complex = 0.0) -> tuple[np.ndarray, np.ndarray]:
        """(Z_a, Z_q), Z(s) = Z_a + Z_q: Z_a = s µ₀ A + Z_int G (the vector potential and the wires' impedance), Z_q =
        P/(s ε₀) (the scalar potential of the charges), rows ``rows`` × columns ``nodes`` (folded by the mirror when
        given). On a closed wire a constant current carries no charge: Z_q's rows and columns sum to zero (exactly in
        theory; ``solve`` uses that, not Z_q's rounded sums).

        Assembled ``ROW_CHUNK`` rows at a time: the kernel of only those rows' segments (2 × 2 × their number × N
        complex) and their unfolded rows (× the node count) are held at once, each element computed by the same
        operations in the same order as for the whole matrix, so the result is the same to the bit (r14's «Gap and
        wire», 0.5 mm wires: the whole kernel was 3.4 GB and the point's peak 10 GiB; review EX3-lines, CI 2026-12-08)."""
        s = complex(s)
        N, nn = self.N, len(self.P)
        pos = {int(k): i for i, k in enumerate(self.seg_rows)}
        rows = self.rows
        za = zq = None
        for r0 in range(0, len(rows), self.ROW_CHUNK):
            chunk = rows[r0:r0 + self.ROW_CHUNK]
            segs = sorted({k for n in chunk for k, _ in self._row_segments(n)})
            loc = {k: j for j, k in enumerate(segs)}
            W = self.Wst[:, :, [pos[k] for k in segs]] + self._dynamic(s, segs)
            TT = self.t[segs] @ self.t.T
            P = W.sum(axis=(0, 1)) / np.outer(self.dl[segs], self.dl)
            A = np.zeros((len(chunk), nn), complex)
            Ps = np.zeros((len(chunk), nn), complex)
            G = np.zeros((len(chunk), nn))
            for r, n in enumerate(chunk):
                for k, a_ in self._row_segments(n):
                    i = loc[k]
                    for b_, shift in ((0, 0), (1, 1)):      # basis node m = j (falling on seg j) or j + 1 (rising)
                        cols = (np.arange(N) + shift) % nn if self.closed else np.arange(N) + shift
                        np.add.at(A[r], cols, TT[i] * W[a_, b_, i])
                    # scalar: (B^T P~ B)[n, m] = sum_k B_kn sum_j P~_kj B_jm, B_kn = +1 (n = k+1), -1 (n = k)
                    Bkn = 1.0 if a_ == 1 else -1.0
                    np.add.at(Ps[r], (np.arange(N) + 1) % nn if self.closed else np.arange(N) + 1, Bkn * P[i])
                    np.add.at(Ps[r], np.arange(N), -Bkn * P[i])
                    # Gram of the rooftops (only shared segments)
                    G[r, n] += self.dl[k] / 3
                    other = k if a_ == 1 else (k + 1) % nn if self.closed else k + 1
                    G[r, other] += self.dl[k] / 6
            del W, P, TT
            ca = self._fold(s * MU0 * A + z_int * G)
            del A, G
            cq = self._fold(Ps / (s * EPS0))
            del Ps
            if za is None:
                za = np.empty((len(rows), ca.shape[1]), complex)
                zq = np.empty((len(rows), cq.shape[1]), complex)
            za[r0:r0 + len(chunk)] = ca
            zq[r0:r0 + len(chunk)] = cq
        return za, zq

    #: rows assembled at a time by ``matrix_parts`` (the memory of a chunk: about 70·ROW_CHUNK·N bytes)
    ROW_CHUNK = 256

    def _row_segments(self, n):
        """The (segment, α) pairs of row node n's rooftop: the rising segment (α = 1) and the falling one (α = 0)."""
        N = self.N
        out = []
        for k, a_ in (((n - 1) % N if self.closed else n - 1, 1), ((n % N) if self.closed else n, 0)):
            if not (0 <= k < N) or (not self.closed and (k == n - 1 and n == 0)):
                continue
            out.append((k, a_))
        return out

    def _fold(self, Z):
        Z = Z[:, self.nodes]
        if self.fold is not None:
            rid = {int(n): c for c, n in enumerate(self.rows)}
            Zf = np.zeros((Z.shape[0], len(self.rows)), complex)
            for c, n in enumerate(self.nodes):
                Zf[:, rid[int(min(n, self.fold[n]))]] += Z[:, c]
            Z = Zf
        return Z

    def solve(self, s: complex, sources: dict, loads: dict, z_int: complex = 0.0) -> dict:
        """Node currents (along the path) for EMFs ``sources`` {node: V} (driving the path's direction) and lumped
        impedances ``loads`` {node: Z} (on nodes of the solved half); returns {node: I} for every node (under a mirror
        the other half by the symmetry). A closed wire is solved by its loop and its charges apart
        (``_solve_loop_charge``); an open one directly."""
        za, zq = self.matrix_parts(s, z_int)
        rid = {int(n): c for c, n in enumerate(self.rows)}
        rhs = np.zeros(len(self.rows), complex)
        for n, V in sources.items():
            rhs[rid[n]] += V
        for n, Zl in loads.items():
            za[rid[n], rid[n]] += Zl
        I = self._solve_loop_charge(za, zq, rhs, overwrite=True) if self.closed else np.linalg.solve(za + zq, rhs)
        out = {int(n): I[c] for c, n in enumerate(self.rows)}
        if self.fold is not None:
            for n in self.nodes:
                out.setdefault(int(n), out[int(min(n, self.fold[n]))])
        return out


    def _solve_loop_charge(self, za, zq, rhs, overwrite: bool = False) -> np.ndarray:
        """(Z_a + Z_q) I = rhs for a closed wire, with the loop current apart from the charges (a loop–tree split,
        which removes the EFIE's low-frequency breakdown): I = c 1 + E y, 1 the constant current (the loop) and
        E = (e₁ … e_{n−1}) the others, tested by 1ᵀD and EᵀD (D the rows' ``multiplicity``). Z_q (≈ 1/s) has the loop
        in its null space on both sides, so its loop terms are set to their exact value, zero, not to Z_q's rounded
        sums; the charges' block Z_ss = Eᵀ D (Z_a + Z_q) E is solved first and the loop current from its Schur
        complement, c = (1ᵀD rhs − Z_ls Z_ss⁻¹ EᵀD rhs)/(Z_ll − Z_ls Z_ss⁻¹ Z_sl), in which no 1/s term appears.
        [error in earlier] (review EX3-lines E3) The whole Z was solved at once: Z_q's rounding, of order 10⁻¹⁶/s
        of its size, swamped the loop's s µ₀ A + Z_int G below |s| ~ 10⁻⁴ s⁻¹ (cond Z ≈ 1/s²; a 10⁻¹⁵ perturbation
        of Z changed the lamp's current by 1.5·10⁻⁴ at s = 10⁻⁴ and 0.6 at 10⁻⁹)."""
        d = self.multiplicity()
        if overwrite:                       # (``solve``) the same operations into za and zq: two matrices fewer
            A = np.multiply(d[:, None], za, out=za)
            Q = np.multiply(d[:, None], zq, out=zq)
            Zss = np.add(A[1:, 1:], Q[1:, 1:], out=Q[1:, 1:])
        else:
            A = d[:, None] * za
            Q = d[:, None] * zq
            Zss = A[1:, 1:] + Q[1:, 1:]
        b = d * rhs
        X = np.linalg.solve(Zss, np.column_stack([b[1:], A[1:, :].sum(axis=1)]))
        Zls = A[:, 1:].sum(axis=0)
        c = (b.sum() - Zls @ X[:, 0]) / (A.sum() - Zls @ X[:, 1])
        return np.concatenate([[c], c + (X[:, 0] - X[:, 1] * c)])


def half_mesh(L: float, d0: float, d1: float, r: float, cap, growth: float = 0.05) -> np.ndarray:
    """Node positions 0 … L with Δ(x) = min(d0 + (r − 1)x, d1 + (r − 1)(L − x), cap(x)): fine at the gap (x = 0)
    and at the far end, growing geometrically, at most cap(x) (a number, or (Δ_hi, x_hi, Δ_lo): Δ_hi up to x_hi,
    then growing by ``growth`` per metre to Δ_lo)."""
    if np.isscalar(cap):
        capf = lambda x: cap
    else:
        dh, xh, dlo = cap
        capf = lambda x: dh if x < xh else min(dh + growth * (x - xh), max(dh, dlo))
    xs, x = [0.0], 0.0
    while True:
        dx = min(d0 + (r - 1) * x, d1 + (r - 1) * (L - x), capf(x))
        if x + dx >= L - 0.5 * min(dx, d1):
            break
        x += dx
        xs.append(x)
    xs.append(L)
    return np.array(xs)


class FiniteLoop:
    """The light-second circuit as wires of finite length: two parallel wires from x = −L to L, axes D apart,
    joined at both ends by straight wires of length D; a source (``RampStep`` behind ``r_source``) in the bottom
    wire at x = 0, a load ``r_load`` in the top wire at x = 0. Solved by ``WireMoM`` with the mirror symmetry; the
    mesh (``half_mesh``: d0 at the gaps, d1 at the corners, ratio r, at most ``cap``) is chosen per inversion window
    so that the largest |s| of the window is resolved: cap = min(c/(10|s|), ℓ/n_per_length), ℓ = 1/|√(s R′C′)| the
    differential mode's diffusion (decay) length (the common mode's is longer)."""

    def __init__(self, L: float, D: float, a: float, *, resistivity: float | None, source: RampStep,
                 r_source: float = 0.0, r_load: float = 1.0, d0: float = 0.05, d1: float = 0.2, ratio: float = 1.2,
                 n_per_length: float = 8.0):
        self.L, self.D, self.a = _pos("L", L), _pos("D", D), _pos("a", a)
        self.resistivity = None if resistivity is None else _pos("resistivity", resistivity)
        self.source, self.r_source, self.r_load = source, float(r_source), float(r_load)
        self.d0, self.d1, self.ratio, self.npl = float(d0), float(d1), float(ratio), float(n_per_length)
        self._cache = {}

    def z_int(self, s):
        s = np.asarray(s, complex)
        if self.resistivity is None:
            return np.zeros(s.shape, complex)
        return wire_internal_impedance(s, self.a, self.resistivity)

    def _length(self, s_abs: float) -> float:
        """The differential mode's decay length 1/|√(s R′C′)| at |s| (∞ for perfect wires)."""
        if self.resistivity is None:
            return math.inf
        Rp = self.resistivity / (math.pi * self.a ** 2)
        Cd = math.pi * EPS0 / math.acosh(self.D / (2 * self.a))
        return 1.0 / math.sqrt(s_abs * 2 * Rp * Cd)

    def cap_for(self, s_lo: float, s_hi: float):
        """(Δ_hi, x_hi, Δ_lo): Δ resolving the largest |s| (c/(10|s|) and ℓ/n) up to 30 ℓ(|s|_max) (where those
        components have decayed; the common mode's length is about 2.5 ℓ), then growing to ℓ(|s|_min)/n."""
        dh = min(C0 / (10 * s_hi), self._length(s_hi) / self.npl, self.L / 4)
        dl = min(C0 / (10 * s_lo), self._length(s_lo) / self.npl, self.L / 4)
        return (dh, 30 * self._length(s_hi), max(dh, dl))

    def mesh(self, cap):
        """(WireMoM, bottom centre node, top centre node) for a given cap (``half_mesh``; cached)."""
        key = tuple(round(math.log(c), 6) if math.isfinite(c) and c > 0 else c for c in np.atleast_1d(cap))
        if key in self._cache:
            return self._cache[key]
        # one mesh kept: a window's mesh is not used by the next (each has its own cap), and the finest holds its
        # static kernel (2 × 2 × N/2 × N doubles, 1.7 GB for 0.5 mm wires); a rebuilt mesh is the same to the bit
        self._cache.clear()
        h = half_mesh(self.L, self.d0, self.d1, self.ratio, cap)
        xb = np.concatenate([-h[::-1], h[1:]])
        nc = max(2, int(round(self.D / self.d1)))
        yc = np.linspace(0.0, self.D, nc + 1)
        pts = [(x, 0.0, 0.0) for x in xb[:-1]] + [(self.L, y, 0.0) for y in yc[:-1]]
        pts += [(x, self.D, 0.0) for x in xb[::-1][:-1]] + [(-self.L, y, 0.0) for y in yc[::-1][:-1]]
        P = np.array(pts)
        key_of = {(round(p[0] / self.L, 12), round(p[1] / self.D, 12)): i for i, p in enumerate(P)}
        mirror = np.array([key_of[(round(-p[0] / self.L, 12) + 0.0, round(p[1] / self.D, 12))] for p in P])
        nb = len(xb) - 1
        ib = nb // 2
        it = nb + nc + nb // 2
        if abs(P[ib][0]) > 1e-9 or abs(P[it][0]) > 1e-9:
            raise RuntimeError("mesh: centre nodes not at x = 0")
        out = (WireMoM(P, self.a, closed=True, mirror=mirror), ib, it)
        self._cache[key] = out
        return out

    def laplace_many(self, p, x_monitors=()) -> np.ndarray:
        """[I_bottom(0), I_top(0), then I_bottom(x), I_top(x) at the node nearest to each x ≥ 0 of ``x_monitors``]
        along +x at the window's abscissae p (one mesh for the window)."""
        p = np.atleast_1d(np.asarray(p, complex))
        w, ib, it = self.mesh(self.cap_for(float(np.min(np.abs(p))), float(np.max(np.abs(p)))))
        mons = []
        for x in x_monitors:
            bot = np.nonzero((w.P[:, 1] == 0.0) & (w.P[:, 0] >= 0) & (np.abs(w.P[:, 0]) < self.L))[0]
            top = np.nonzero((w.P[:, 1] == self.D) & (w.P[:, 0] >= 0) & (np.abs(w.P[:, 0]) < self.L))[0]
            mons.append((int(bot[np.argmin(np.abs(w.P[bot, 0] - x))]), int(top[np.argmin(np.abs(w.P[top, 0] - x))])))
        self.monitor_nodes = [(float(w.P[a, 0]), float(w.P[b, 0])) for a, b in mons]
        out = []
        for s in p:
            V = complex(self.source.laplace(s))
            zi = complex(self.z_int(np.array([s]))[0])
            I = w.solve(s, {ib: V}, {ib: self.r_source, it: self.r_load}, zi)
            row = [I[ib], -I[it]]                        # the top path runs along −x
            for a, b in mons:
                row += [I[a], -I[b]]
            out.append(row)
        return np.array(out)

    def response(self, t, x_monitors=(), **kw) -> dict:
        """Time histories at the gaps (as ``TwoWireBench.response``) and, for ``x_monitors``, the wires' currents at
        the nodes nearest to those distances (``monitor_nodes`` holds their x)."""
        f = invert(None, t, F_many=lambda p: self.laplace_many(p, x_monitors), **kw)
        I1, I2 = f[:, 0], f[:, 1]
        out = {"t": np.atleast_1d(np.asarray(t, float)), "I_source": I1, "I_load": -I2, "V_load": -I2 * self.r_load,
               "I_common": 0.5 * (I1 + I2), "I_differential": 0.5 * (I1 - I2)}
        if len(x_monitors):
            out["I_bottom_at"] = f[:, 2::2]
            out["I_top_at"] = f[:, 3::2]
        return out

    def tem_laplace(self, s: complex) -> complex:
        """The line theory's load current for the same loop (two lines of length L, far ends shorted)."""
        line = Line.two_wire(self.D, self.a, self.L, resistivity=self.resistivity) if self.resistivity else \
            Line.two_wire(self.D, self.a, self.L)
        zin = complex(line.input_impedance(np.array([complex(s)]), far="short")[0])
        return complex(self.source.laplace(s)) / (self.r_source + self.r_load + 2 * zin)


class LongCircuit:
    """The whole history of the light-second circuit's centre (design §5.5, stage 2 with the antenna mode): the
    spectral solution of infinite wires (``TwoWireBench``) up to ``t_switch``, the finite loop (``FiniteLoop``) after
    it, and the line theory's lamp current (``FiniteLoop.tem_laplace``: the same loop as two shorted lossy lines)
    throughout. ``overlap`` times are computed by both methods (the hand-over's check, shown in the drawer). Measured
    on the light-second circuit (copper, 1 mm, 1 m): the hand-over at 1.5 and 3 s to 1.6e-5; the inversion to 7e-6
    (M 20 → 26); from 10³ to 10⁴ s the loop agrees with the line theory and the DC limit only to the rounding floor of
    the inversion, about 1e-4 (the module's «Measured»: 1e-5–6e-5 across n_per_length 8, 16, 32, the mesh's ratio 1.1
    and a gap's element of 2.5 cm, scattered in sign, not converging, and 1.8e-4 with the matrices' entries changed by
    a random 10⁻¹⁵); at 10⁵ and 10⁶ s to 3e-7 and 9e-8 (the loop–charge split). ``n_per_length`` sets the elements
    per diffusion length up to the mesh's cap; it does not refine the gaps' and the corners' mesh (``d0``, ``d1``,
    ``ratio``), which alone sets the mesh at the latest windows (762 nodes for 8, 16 and 32 at |s| ≤ 10⁻³).
    [error in earlier] (twice) The late loss was put first on the inversion at small |s|, then on the mesh («the loop
    against the line theory 7.2e-5 at 10⁴ s with n_per_length 8, 2.3e-6 with 16»); it was neither: below |s| ~ 10⁻⁴
    the whole matrix's rounding (the EFIE's low-frequency breakdown, now removed), and at 10³–10⁴ s the rounding
    floor above, so the n_per_length 8 → 16 difference was noise (review EX3-lines E3, E4). A point from 1 ns to 10⁴ s
    (105 times): about 450 s of one CPU core and 1 GB.

    ``t_switch`` (default None: 2L/c). Until 2L/c the far ends cannot act at the gaps (the thin-wire kernel
    e^(−sR/c)/R is causal): the infinite wires are then exact for any wire, thick or thin. [error in earlier] The
    diffusion estimates (``far_end_estimate``, ``common_far_end_exponent``) were read before 2L/c as if the far ends
    acted then (EX3 r14: «5 mm copper reaches e^(−6) by 1 s», the hand-over moved to 0.24 s); measured, 5 mm copper
    0.5 m apart: the infinite wires and the finite loop agree to 2.6e-6, 4.9e-6 and 1.2e-5 at 0.9, 0.97 and 1 s (the
    loop's own error, 1.4e-5 at 0.3 s). A later ``t_switch`` is accepted only where both estimates exceed
    ``FAR_END_EXPONENT_MIN`` (the far ends' effect below e^(−25) ≈ 1e-11): 1 mm copper 1 m apart up to 6 s."""

    #: the smallest diffusion exponent at which the infinite wires may stand for the finite loop after 2L/c
    FAR_END_EXPONENT_MIN = 25.0

    def __init__(self, *, a: float = 1e-3, D: float = 1.0, L: float = C0 / 2, resistivity: float | None,
                 source: RampStep, r_source: float = 0.0, r_load: float = 1.0, gap: float = 0.05,
                 t_switch: float | None = None, mom: dict | None = None):
        self.wires = ParallelWires(a, D, resistivity=resistivity, gap=gap)
        self.bench = TwoWireBench(self.wires, source, r_source, r_load)
        self.loop = FiniteLoop(L, D, a, resistivity=resistivity, source=source, r_source=r_source, r_load=r_load,
                               **(mom or {}))
        self.L = float(L)
        self.t_switch = self.t_return if t_switch is None else _pos("t_switch", t_switch)

    @property
    def t_return(self) -> float:
        """2L/c: the earliest time the far ends can act at the gaps."""
        return 2.0 * self.L / C0

    @property
    def t_switch(self) -> float:
        return self._t_switch

    @t_switch.setter
    def t_switch(self, value: float):
        """Up to 2L/c any time; later only where the far ends' estimated effect is below e^(−25) (refused,
        ``thin_wires.bad_geometry``, otherwise)."""
        v = _pos("t_switch", value)
        if v > self.t_return:
            x = min(self.common_far_end_exponent(v),
                    -math.log(max(self.wires.far_end_estimate(v, self.L), 1e-300)))
            if not x >= self.FAR_END_EXPONENT_MIN:
                raise _bad("t_switch", v, T("at most 2L/c = {t:.6g} s, or where the far ends' diffusion exponent is at "
                                            "least {m:.3g} (here {x:.3g})", t=self.t_return,
                                            m=self.FAR_END_EXPONENT_MIN, x=x))
        self._t_switch = v

    def common_far_end_exponent(self, t: float) -> float:
        """L² R′ C′_c/t, C′_c = 2πε₀/(2 ln(2L/√(aD))) per wire (the common mode's capacitance per length of a wire
        pair 2L long, held at one potential): the far ends' relative effect on the common current, a diffusion
        reflected over 2L, is about e^(−this) after 2L/c (an estimate: the log's argument is the pair's length;
        measured, the spectral and the finite solutions agree to 2e-5 at 10 s, where this is 15); ∞ before 2L/c
        (no effect: causality)."""
        w = self.wires
        if t < self.t_return:
            return math.inf
        if w.resistivity is None:
            return 0.0
        Rp = w.resistivity / (math.pi * w.a ** 2)
        Cc = 2 * math.pi * EPS0 / (2 * math.log(2 * self.L / math.sqrt(w.a * w.D)))
        return self.L ** 2 * Rp * Cc / t

    def response(self, t, overlap=(), **kw) -> dict:
        t = np.atleast_1d(np.asarray(t, float))
        early, late = t[t <= self.t_switch], t[t > self.t_switch]
        keys = ("I_source", "I_load", "V_load", "I_common", "I_differential")
        out = {k: np.full(t.size, np.nan) for k in keys}
        if early.size:
            r = self.bench.response(early, **kw)
            for k in keys:
                out[k][t <= self.t_switch] = r[k]
        if late.size:
            r = self.loop.response(late, **kw)
            for k in keys:
                out[k][t > self.t_switch] = r[k]
        out["t"] = t
        out["method"] = np.where(t <= self.t_switch, "infinite wires (spectral)", "finite loop (moments)")
        out["I_tem"] = invert(self.loop.tem_laplace, t, **kw)
        out["far_end_exponent"] = np.array([self.common_far_end_exponent(x) for x in t])
        if len(overlap):
            ov = np.atleast_1d(np.asarray(overlap, float))
            a_, b_ = self.bench.response(ov, **kw), self.loop.response(ov, **kw)
            out["overlap"] = {"t": ov, "spectral": a_["I_load"], "moments": b_["I_load"],
                              "spectral_common": a_["I_common"], "moments_common": b_["I_common"],
                              "max_rel": float(np.max(np.abs(b_["I_load"] / a_["I_load"] - 1)))}
        return out
