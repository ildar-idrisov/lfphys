# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The adiabatic inspiral of a small body (mass ratio q = m/M << 1) around a Schwarzschild black hole: the
geodesic's constants drained by the orbit-averaged leading-order (quadrupole) fluxes of Peters and Mathews, the
transition to the plunge, and the plunge on the last geodesic (EX2b design §5).

Units G = c = M = 1 (M the hole's mass, lengths in M, times in GM/c^3); energies and angular momenta per unit mass of
the small body. Everything is first order in q: the fluxes are those of a test body (the reduced mass and the total
mass of the binary differ from m and M by O(q), the order of the second-order self-force, which is not modelled).

**The geodesic in (p, e).** A bound Schwarzschild geodesic with turning points r_p = p/(1 + e), r_a = p/(1 - e) has

    E^2 = ((p - 2)^2 - 4 e^2) / (p (p - 3 - e^2)),   L^2 = p^2 / (p - 3 - e^2)

(Glampedakis & Kennefick 2002, eqs. (5), (7) at a = 0; ``lfphys.core.gravity.kerr_orbits.schmidt_constants`` at
a = 0), stable while p > 6 + 2e (the separatrix, ibid. after eq. (23)). With the relativistic anomaly chi,
r = p/(1 + e cos chi) (ibid. eq. (10)), and with eqs. (16)-(21) there at a = 0:

    dphi/dchi = sqrt(p / (p - 6 - 2e cos chi)),
    dt/dchi   = p^2 sqrt((p - 2)^2 - 4 e^2) / ((1 + e cos chi)^2 (p - 2 - 2e cos chi) sqrt(p - 6 - 2e cos chi)),
    dtau/dchi = p^(3/2) sqrt(p - 3 - e^2) / ((1 + e cos chi)^2 sqrt(p - 6 - 2e cos chi))   (= r^2 (dphi/dchi) / L),

smooth through the turning points; the radial period T_r = t(2 pi) (ibid.), here by the trapezoid rule, which converges
exponentially for the periodic analytic integrand (the number of nodes follows the distance of its nearest complex
singularity, cos chi = (p - 6)/(2e)).

**The fluxes** (Peters & Mathews 1963; Blanchet, Living Rev. Relativ. (2024 edition, arXiv:1310.1528v5), eqs. (9),
(10), (11); ``lfphys.theories.approx.peters_mathews``), with a = p/(1 - e^2) and the body's mass m = qM:

    <dE/dt> = -(32/5) q (1 - e^2)^(3/2) p^-5 (1 + 73 e^2/24 + 37 e^4/96),
    <dL/dt> = -(32/5) q (1 - e^2)^(3/2) p^(-7/2) (1 + 7 e^2/8).

**The rates of (p, e)** follow from (E, L)(p, e) by the Jacobian (Glampedakis & Kennefick 2002, eqs. (120)-(123)),
here in closed form (derived for this module and tested against the Jacobian differentiated at 40 digits): with
D = p - 3 - e^2, N = (p - 2)^2 - 4e^2, S = (p - 6)^2 - 4e^2 = (p - 6 - 2e)(p - 6 + 2e), w = (1 - e^2)^(3/2),
k = (32/5) q, A = 1 + 73e^2/24 + 37e^4/96, B = 1 + 7e^2/8,

    dp/dt = 2 k w sqrt(D) p^(-7/2) [sqrt(N) A - (p - 4)^2 B] / S,
    de/dt = k w sqrt(D) p^(-9/2) e Q2 / S,
    Q2 = (p - 2)(p - 6)(-13/6 - 37e^2/96) - (p^2 - 8p + 8 + 4e^2) B + 2(p - 2) A
         + 4 (p - 6 - 2e^2) A / (sqrt(N) + p - 2):

the Jacobian H = E_p L_e - E_e L_p = -E L e S / (2 p N D) vanishes on the separatrix S = 0 (the rates diverge there)
and at e = 0, where the factor e cancels exactly: a circular orbit stays circular. Circular: dp/dt =
-(64/5) q (p - 3)^(3/2) / (p^(7/2) (p - 6)) (Newton's -(64/5) q / p^3 times (p - 3)^(3/2) / (p^(1/2) (p - 6))), and the
period of a turn P = 2 pi p^(3/2) (exact for the circular geodesic) changes at dP/dt = 3 pi p^(1/2) dp/dt
(``circular_pdot``). With Newton's constants E = -(1 - e^2)/(2p), L = sqrt(p) the same Jacobian gives Peters's
equations exactly (``adiabatic_rates(..., constants="newton")``, the tests' reference).

**The stream** (``InspiralStream``) has three stages:

1. *Adiabatic inspiral*: osculating elements. The body is at every instant on the geodesic (p, e) at the anomaly chi;
   (p, e) change at the averaged rates above while chi, phi, t, tau advance as on that geodesic (the two-timescale
   scheme at adiabatic order: the averages exact, the oscillation within an orbit the geodesic's; the 4-velocity stays
   normalised). Integrated in chi with DOP853 (``rtol`` 1e-12). Apsides are the osculating geodesic's (chi = k pi;
   reported while 2e/(1 - e) exceeds ``orbit_stream.CIRCULAR_SPREAD``, as ``OrbitStream`` does).
2. *Transition* (the adiabatic approximation ends near the separatrix, where the radial period diverges): from the
   point where the distance to the separatrix Delta = p - 6 - 2e changes within one radial period by ``kappa``
   (default 0.1) of itself, eps_sep = T_r |dDelta/dt| / Delta (the onset of the transition region of width
   O(q^(2/5)), Ori & Thorne 2000), the radial motion follows the geodesic's radial acceleration in proper time,
   d^2r/dtau^2 = -(1/2) dV/dr, V = (1 - 2/r)(1 + L^2/r^2), while L is drained at the averaged rate <dL/dt> of the
   osculating (p, e) of the current (E, L) (Ori & Thorne 2000, eqs. (3.5), (3.8), (3.10) without the radial self force;
   there the rate is frozen at the isco, here it follows the orbit until the separatrix is crossed and is frozen from
   then on). E follows from the normalisation, E^2 = (dr/dtau)^2 + V, which the radial equation keeps only so (a force
   along phi: dE = Omega dL, as Ori & Thorne's eq. (3.4)); draining E as well would let the normalisation drift (by
   6e-5 in (dr/dtau)^2, measured, which near the potential's peak is the whole radial velocity). The handoff carries
   the position and the velocity of stage 1 (the drift of the elements included). The energy balance of the stage
   against the averaged energy flux is reported (``diagnostics``: ``dE_transition``, ``dE_flux_transition``: 2 % apart
   for circular starts, up to 12 % for the eccentric ones measured, e ~ 0.2 at the transition). For circular
   inspirals the plunge's times do not depend on ``kappa`` (0.05-0.2: the horizon reached within 0.2 M in 2.5e4 M,
   q = 0.01 from 12 M); for eccentric ones by about 1 % of the transition's duration (31 M of 2 800 M, q = 0.01, start
   at 15 M with 1.1 times the circular speed): the transition of an eccentric orbit is the least certain part.
3. *Plunge*: once the body is inside the peak of the potential and falling, half way from the peak
   r_max(L) = 6/(1 + sqrt(1 - 12/L^2)) (6 when L^2 <= 12) to the horizon, the geodesic plunge of
   ``lfphys.core.gravity.orbit_stream.OrbitStream`` from the current position and velocity, including its proper time
   past the horizon to r = 0 (``interior``); the radiation during the last fall (a fraction of an orbit) is neglected.

A test body (q = 0) is ``OrbitStream`` exactly. A plunging start (no periapsis outside the horizon) plunges on its
geodesic; an unstable circular start (r0 <= 6) starts in stage 2; an unbound start is refused for q > 0
(``pn.unbound``: the orbit average of a fly-by does not exist).

Not modelled (stated in ABOUT): the higher post-Newtonian orders of the flux (``peters_mathews.pn_flux_ratio`` gives
their size: the 3.5PN test-mass flux of a circle is 4-7 % below the leading order at p = 10-50, 2.5 % at 100); the
exact (Teukolsky) fluxes and the flux into the horizon; the conservative self-force (an O(q) change of the orbital
frequencies and of the periapsis advance); the exact transition (here its leading structure); the hole's growth; the
spin of either body.
"""

from __future__ import annotations

import math

import numpy as np
from scipy import integrate, optimize

from lfphys.codes import coded
from lfphys.i18n import T

from ...core.gravity import orbit_stream as _os

ABOUT = {
    "layer": "theories", "kind": "approximation",
    "title": T("The inspiral of a small body into a Schwarzschild black hole (adiabatic, leading-order fluxes)"),
    "statement": T("A body of mass ratio q ≪ 1 on a Schwarzschild geodesic loses energy and angular momentum to "
                   "gravitational waves: the geodesic's p and e change at the orbit-averaged quadrupole fluxes of "
                   "Peters and Mathews through the exact Jacobian of the geodesic's constants (closed form; a circular "
                   "orbit stays circular), while the body moves on the osculating geodesic; near the separatrix "
                   "p = 6 + 2e the transition follows the radial equation with the averaged angular-momentum flux "
                   "applied (Ori and Thorne's leading structure), then the body plunges on its last geodesic. "
                   "Peters's decay time is reproduced exactly with Newton's energy; the period of a circular orbit "
                   "shrinks at dP/dt = −(192π/5) q p^(−5/2) (p − 3)^(3/2)/(p^(1/2)(p − 6))."),
    "validity": T("first order in the mass ratio, 0 ≤ q ≤ 0.1 (the orbit average needs the orbit to change little "
                  "within a radial period); a non-rotating hole, equatorial motion; bound orbits outside the "
                  "separatrix p > 6 + 2e for the adiabatic stage; leading-order (quadrupole) fluxes: the 3.5PN "
                  "test-mass flux of a circular orbit is 4.2 % lower at p = 10, 6.4 % at p = 20, 2.5 % at p = 100 "
                  "(peters_mathews.pn_flux_ratio), so the inspiral is that much too fast"),
    "basis": ["Peters & Mathews, Phys. Rev. 131, 435 (1963)",
              "Blanchet, Living Rev. Relativ. (2024 edition, arXiv:1310.1528v5), eqs. (9)-(11), (480)",
              "Glampedakis & Kennefick, Phys. Rev. D 66, 044002 (2002) (arXiv:gr-qc/0203086v1), eqs. (5), (7), (10), "
              "(16)-(23), (117)-(123)",
              "Ori & Thorne, Phys. Rev. D 62, 124022 (2000) (arXiv:gr-qc/0003032v1), eqs. (3.1)-(3.10)",
              T("the plunge: lfphys.core.gravity.orbit_stream (the Schwarzschild geodesic, its proper time to r = 0)")],
    "conflicts": [T("leading-order flux: the 3.5PN test-mass flux of a circular orbit (Blanchet's eq. (480) with "
                    "ν → 0) is 4–7 % lower at p = 10–50 M, 2.5 % at 100 M; the exact (Teukolsky) fluxes and the flux "
                    "into the horizon are not computed"),
                  T("no conservative self-force: the orbital frequencies and the periapsis advance are the "
                    "geodesic's, without their O(q) corrections"),
                  T("the transition to the plunge is computed with its leading structure (the averaged "
                    "angular-momentum flux applied to the radial equation), not exactly; the hole's growth and spins "
                    "are not modelled")],
}

Q_MAX = 0.1  # the mass ratio above which the orbit average is not offered (inspiral.q_range)
SEP_KAPPA = 0.1  # the end of the adiabatic stage: eps_sep = T_r |dDelta/dt| / Delta reaches this
TWO_PI = 2.0 * math.pi


# --- checks -------------------------------------------------------------------------------------------------------
def _check_q(q: float) -> float:
    q = float(q)
    if not (0.0 <= q <= Q_MAX) or not math.isfinite(q):
        raise coded(ValueError(T("the mass ratio q = {q:.4g} is outside 0 ≤ q ≤ {qmax:.4g}: the orbit average of "
                                 "the radiation reaction does not hold", q=q, qmax=Q_MAX)), "inspiral.q_range")
    return q


def _check_pe(p: float, e: float) -> None:
    if not (0.0 <= e < 1.0) or not (p > 6.0 + 2.0 * e) or not math.isfinite(p):
        raise coded(ValueError(T("no stable bound orbit at p = {p:.6g}, e = {e:.6g}: the separatrix is "
                                 "p = 6 + 2e", p=float(p), e=float(e))), "inspiral.separatrix")


# --- the geodesic in (p, e) ---------------------------------------------------------------------------------------
def constants(p: float, e: float) -> tuple[float, float]:
    """(E, L) per unit mass of the bound Schwarzschild geodesic (p, e) (p > 3 + e^2; stable for p > 6 + 2e)."""
    D = p - 3.0 - e * e
    if not D > 0.0:
        raise coded(ValueError(T("no stable bound orbit at p = {p:.6g}, e = {e:.6g}: the separatrix is "
                                 "p = 6 + 2e", p=float(p), e=float(e))), "inspiral.separatrix")
    return math.sqrt(((p - 2.0) ** 2 - 4.0 * e * e) / (p * D)), p / math.sqrt(D)


def constants_newton(p: float, e: float) -> tuple[float, float]:
    """Newton's (E, L) per unit mass of the Kepler ellipse (p, e) about M = 1: E = -(1 - e^2)/(2p), L = sqrt(p)."""
    return -(1.0 - e * e) / (2.0 * p), math.sqrt(p)


def flux(p: float, e: float, q: float) -> tuple[float, float]:
    """(<dE/dt>, <dL/dt>) per unit mass of the body: the leading-order (Peters-Mathews) fluxes, first order in q."""
    e2 = e * e
    kw = 6.4 * q * (1.0 - e2) ** 1.5
    return (-kw * p ** -5 * (1.0 + 73.0 / 24.0 * e2 + 37.0 / 96.0 * e2 * e2),
            -kw * p ** -3.5 * (1.0 + 0.875 * e2))


def _rates(p: float, e: float, q: float) -> tuple[float, float]:
    """(dp/dt, (de/dt)/e) by the closed forms of the module's docstring (no check; e may be 0)."""
    e2 = e * e
    D = p - 3.0 - e2
    sN = math.sqrt((p - 2.0 - 2.0 * e) * (p - 2.0 + 2.0 * e))
    S = (p - 6.0 - 2.0 * e) * (p - 6.0 + 2.0 * e)
    A = 1.0 + 73.0 / 24.0 * e2 + 37.0 / 96.0 * e2 * e2
    B = 1.0 + 0.875 * e2
    kw = 6.4 * q * (1.0 - e2) ** 1.5 * math.sqrt(D)
    pdot = 2.0 * kw * p ** -3.5 * (sN * A - (p - 4.0) ** 2 * B) / S
    q2 = ((p - 2.0) * (p - 6.0) * (-13.0 / 6.0 - 37.0 / 96.0 * e2) - (p * p - 8.0 * p + 8.0 + 4.0 * e2) * B
          + 2.0 * (p - 2.0) * A + 4.0 * (p - 6.0 - 2.0 * e2) * A / (sN + p - 2.0))
    return pdot, kw * p ** -4.5 * q2 / S


def adiabatic_rates(p: float, e: float, q: float, constants: str = "schwarzschild") -> tuple[float, float]:
    """(dp/dt, de/dt) of the orbit-averaged inspiral at (p, e), in the distant observer's time (M units): the
    Peters-Mathews fluxes through the Jacobian of the geodesic's constants (closed form). ``constants="newton"``:
    Newton's constants E = -(1 - e^2)/(2p), L = sqrt(p) in place of the geodesic's, which gives Peters's equations
    (dp/dt = -(64/5) q (1 - e^2)^(3/2) (1 + 7e^2/8)/p^3, de/dt = -(304/15) q e (1 - e^2)^(3/2) (1 + 121e^2/304)/p^4),
    the weak-field limit. Refusals: q outside [0, 0.1] (inspiral.q_range); p <= 6 + 2e (inspiral.separatrix; for
    Newton's constants p > 0)."""
    q = _check_q(q)
    p, e = float(p), float(e)
    if constants == "newton":
        if not (0.0 <= e < 1.0 and p > 0.0):
            raise coded(ValueError(T("no stable bound orbit at p = {p:.6g}, e = {e:.6g}: the separatrix is "
                                     "p = 6 + 2e", p=p, e=e)), "inspiral.separatrix")
        e2 = e * e
        kw = 6.4 * q * (1.0 - e2) ** 1.5
        return (-2.0 * kw * p ** -3 * (1.0 + 0.875 * e2),
                -19.0 / 6.0 * kw * p ** -4 * e * (1.0 + 121.0 / 304.0 * e2))
    if constants != "schwarzschild":
        raise ValueError("constants: 'schwarzschild' or 'newton'")
    _check_pe(p, e)
    pdot, g = _rates(p, e, q)
    return pdot, g * e


def elements(E: float, L: float) -> tuple[float, float] | None:
    """(p, e) of the bound geodesic with constants (E, L), the body between its two outer turning points; None when
    (E, L) has none (beyond the separatrix, unbound, or below the circular orbit of this L). From the roots of
    (du/dphi)^2 = 2u^3 - u^2 + 2u/L^2 + (E^2 - 1)/L^2 (u = 1/r) by the trigonometric form; u1 <= u2 <= u3, then
    p = 2/(u1 + u2), e = (u2 - u1)/(u1 + u2). Near a double root (circular) e has a relative error ~sqrt(eps)."""
    if not (L > 0.0 and E < 1.0):
        return None
    a2, a1, a0 = -0.5, 1.0 / (L * L), (E * E - 1.0) / (2.0 * L * L)
    P = a1 - a2 * a2 / 3.0
    Qc = 2.0 * a2 ** 3 / 27.0 - a2 * a1 / 3.0 + a0
    if not P < 0.0:
        return None
    m = 2.0 * math.sqrt(-P / 3.0)
    arg = 3.0 * Qc / (P * m)
    if arg > 1.0 or arg < -1.0:
        if arg > 1.0 + 1e-12 or arg < -1.0 - 1e-12:
            return None
        arg = max(-1.0, min(1.0, arg))
    th = math.acos(arg) / 3.0
    u = sorted(m * math.cos(th - TWO_PI * k / 3.0) - a2 / 3.0 for k in range(3))
    u1, u2 = u[0], u[1]
    if not u1 > 0.0:
        return None
    s = u1 + u2
    return 2.0 / s, max(0.0, (u2 - u1) / s)


def _chi_rates(p, e, c):
    """(dphi/dchi, dt/dchi, dtau/dchi) at cos chi = c (scalars or arrays)."""
    ec = e * c
    den = p - 6.0 - 2.0 * ec
    sq = np.sqrt(den)
    g = 1.0 / ((1.0 + ec) ** 2 * sq)
    sN = math.sqrt((p - 2.0 - 2.0 * e) * (p - 2.0 + 2.0 * e))
    return (np.sqrt(p / den), p * p * sN * g / (p - 2.0 - 2.0 * ec),
            p ** 1.5 * math.sqrt(p - 3.0 - e * e) * g)


def radial_period(p: float, e: float) -> dict:
    """Coordinate and proper time of one radial period (and the azimuth swept) of the geodesic (p, e): the integrals
    over chi in [0, 2 pi] by the trapezoid rule (spectral for a periodic analytic integrand; nodes from the nearest
    complex singularity, so that its error is below 1e-15). Closed form at e = 0: t = 2 pi p^2/sqrt(p - 6)."""
    _check_pe(p, e)
    if e == 0.0:
        f = p - 6.0
        return {"t": TWO_PI * p * p / math.sqrt(f), "tau": TWO_PI * p * math.sqrt(p * (p - 3.0) / f),
                "phi": TWO_PI * math.sqrt(p / f)}
    w = min(math.acosh(1.0 + (p - 6.0 - 2.0 * e) / (2.0 * e)), math.acosh(1.0 / e))
    n = int(min(1 << 20, max(32, math.ceil(40.0 / w))))
    n += n % 2
    c = np.cos(np.arange(n) * (TWO_PI / n))
    dphi, dt, dtau = _chi_rates(p, e, c)
    h = TWO_PI / n
    return {"t": float(np.sum(dt)) * h, "tau": float(np.sum(dtau)) * h, "phi": float(np.sum(dphi)) * h}


def separatrix_parameter(p: float, e: float, q: float) -> float:
    """eps_sep = T_r |d(p - 6 - 2e)/dt| / (p - 6 - 2e): the relative change of the distance to the separatrix within
    one radial period. The adiabatic stage of ``InspiralStream`` ends where it reaches ``kappa`` (O(q^(2/5)) from the
    separatrix, the transition region of Ori & Thorne 2000)."""
    q = _check_q(q)
    _check_pe(p, e)
    pdot, g = _rates(p, e, q)
    return radial_period(p, e)["t"] * abs(pdot - 2.0 * g * e) / (p - 6.0 - 2.0 * e)


def circular_pdot(p: float, q: float) -> float:
    """dP/dt of the period of a turn P = 2 pi p^(3/2) of the circular inspiral (dimensionless):
    -(192 pi/5) q p^(-5/2) (p - 3)^(3/2) / (p^(1/2) (p - 6)); Peters's -(192 pi/5) q p^(-5/2) in the weak field."""
    q = _check_q(q)
    _check_pe(p, 0.0)
    return -192.0 * math.pi / 5.0 * q * p ** -2.5 * (p - 3.0) ** 1.5 / (math.sqrt(p) * (p - 6.0))


def _r_max(L: float) -> float:
    """The radius of the potential's peak (the unstable circular orbit) for L; 6 when L^2 <= 12 (no peak)."""
    return 6.0 / (1.0 + math.sqrt(max(0.0, 1.0 - 12.0 / (L * L))))


def _sep_function(E: float, L: float) -> float:
    """> 0 while (E, L) has a stable bound region (outside the separatrix), < 0 beyond it: V_max(L) - E^2 for
    L^2 >= 12, continued by (8/9 - E^2) + (L^2 - 12) below (continuous at L^2 = 12)."""
    if L * L >= 12.0:
        r = _r_max(L)
        return (1.0 - 2.0 / r) * (1.0 + L * L / (r * r)) - E * E
    return 8.0 / 9.0 - E * E + (L * L - 12.0)


def _osculating(E: float, L: float, r: float):
    """``elements(E, L)`` if the body at r is in that geodesic's bound region (r_p <= r <= r_a), else None (e.g. a
    body already inside the potential's peak, falling)."""
    el = elements(E, L)
    if el is None:
        return None
    p, e = el
    return el if p / (1.0 + e) * (1.0 - 1e-9) <= r <= p / max(1.0 - e, 1e-300) * (1.0 + 1e-9) else None


def _invert(sol, k, targets, s0, s1, ts, ys, slope):
    """Points s in [s0, s1] where the monotonically increasing component k of the dense output ``sol`` equals
    ``targets``: linear interpolation between the integrator's steps (ts, ys), then Newton's iterations on the dense
    output with the exact slope ``slope(s, Y)`` of that component (from the equations of motion)."""
    targets = np.atleast_1d(np.asarray(targets, float))
    if targets.size == 0:
        return targets
    s = np.clip(np.interp(targets, ys[k], ts), s0, s1)
    for _ in range(8):
        Y = sol(s)
        ds = (Y[k] - targets) / slope(s, Y)
        s = np.clip(s - ds, s0, s1)
        if np.all(np.abs(ds) <= 1e-14 * np.maximum(np.abs(s), 1.0)):
            break
    return s


class InspiralStream:
    """The inspiral of a body of mass ratio q launched at r0 with the static observer's velocity (v_r, v_phi)
    (fractions of c), advanced in chunks of coordinate time like ``orbit_stream.OrbitStream``: ``advance(t_until,
    max_turns)`` returns the samples (t, tau, r, phi and the osculating p, e: NaN where none) and the events (peri,
    apo, lap, transition, separatrix, plunge, horizon); ``stage`` is "geodesic" (q = 0), "inspiral", "transition" or
    "plunge"; ``done`` as OrbitStream's."""

    def __init__(self, q: float, r0: float, v_r: float, v_phi: float, *, phi0: float = 0.0, rtol: float = 1e-12,
                 n_turn: int = 240, kappa: float = SEP_KAPPA):
        self.q = _check_q(q)
        geo = _os.OrbitStream(r0, v_r, v_phi, phi0=phi0, rtol=rtol, n_turn=n_turn)
        self.r0, self.phi0, self.rtol, self.n_turn, self.kappa = float(r0), float(phi0), float(rtol), int(n_turn), \
            float(kappa)
        self.info = dict(geo.info)
        self.sense = geo.sense
        self.done: str | None = None
        self.n_peri = self.n_apo = self.n_lap = 0
        self.psi = self.t = self.tau = 0.0  # swept angle, coordinate and proper time at the end of the last chunk
        self.chunks: list[dict] = []
        self.diagnostics = {"eps_sep_start": None}
        self._geo = None
        self._geo_off = None  # (psi, t, tau) at the start of the geodesic plunge
        kind = self.info["kind"]
        if self.q == 0.0:
            self.stage, self._geo, self._geo_off = "geodesic", geo, (0.0, 0.0, 0.0)
            self.info["radiation"] = "none"
            return
        if kind in ("escape", "radial_escape"):
            raise coded(ValueError(T("an unbound orbit has no orbit average: the inspiral needs a bound start")),
                        "pn.unbound")
        if kind in ("plunge", "radial_fall"):
            self.stage, self._geo, self._geo_off = "plunge", geo, (0.0, 0.0, 0.0)
            self.info["radiation"] = "plunge"
            return
        self.info["radiation"] = "inspiral"
        if kind == "circular":
            p, e, chi = self.r0, 0.0, 0.0
        else:
            rp, ra = self.info["r_peri"], self.info["r_apo"]
            p, e = 2.0 * rp * ra / (rp + ra), (ra - rp) / (ra + rp)
            if self.info["start_turning"]:
                chi = 0.0 if abs(r0 - rp) <= abs(r0 - ra) else math.pi
            else:
                chi = math.acos(max(-1.0, min(1.0, (p / r0 - 1.0) / e)))
                if v_r < 0:
                    chi = TWO_PI - chi
        if p > 6.0 + 2.0 * e:
            self.stage = "inspiral"
            self.p, self.e, self.chi = p, e, chi
            self.diagnostics["eps_sep_start"] = separatrix_parameter(p, e, self.q)
            if self.diagnostics["eps_sep_start"] >= self.kappa:
                self._to_transition(p, e, chi)
        else:  # an unstable (or marginal) circle: radiation starts the fall off the peak at once
            self.stage = "transition"
            self.Y2 = np.array([self.r0, geo.e * geo.v_r0, abs(geo.l)])
            self._frozen = flux(p, e, self.q)
            self.info["p_transition"], self.info["e_transition"] = p, e

    # --- stage 1 ----------------------------------------------------------------------------------------------
    def _rhs1(self, s, y):
        p, e = y[0], max(y[1], 0.0)
        c = math.cos(self._chi0 + s)
        ec = e * c
        den = p - 6.0 - 2.0 * ec
        if den <= 0.0:
            den = 1e-300
        sq = math.sqrt(den)
        g = 1.0 / ((1.0 + ec) ** 2 * sq)
        sN = math.sqrt(max((p - 2.0) ** 2 - 4.0 * e * e, 0.0))
        dt = p * p * sN * g / (p - 2.0 - 2.0 * ec)
        try:
            pdot, ge = _rates(p, e, self.q)
        except (ValueError, ZeroDivisionError):
            pdot, ge = 0.0, 0.0
        return [pdot * dt, ge * e * dt, math.sqrt(p / den), dt, p ** 1.5 * math.sqrt(max(p - 3.0 - e * e, 0.0)) * g]

    def _slope1(self, s, Y):
        """dpsi/dchi = sqrt(p / (p - 6 - 2e cos chi)) of the stage-1 state (arrays)."""
        p, e = Y[0], np.maximum(Y[1], 0.0)
        return np.sqrt(p / np.maximum(p - 6.0 - 2.0 * e * np.cos(self._chi0 + s), 1e-300))

    @staticmethod
    def _slope2(s, Y):
        """dpsi/dtau = L / r^2 of the stage-2 state (arrays)."""
        return Y[4] / (Y[0] * Y[0])

    def _advance1(self, t_until, max_turns):
        q = self.q
        T_until = t_until - self.t
        self._chi0 = self.chi
        p0, e0 = self.p, self.e
        Tr = radial_period(p0, e0)["t"]
        psi_max = TWO_PI * max_turns

        def ev_time(s, y):
            return y[3] - T_until
        ev_time.terminal, ev_time.direction = True, 1.0

        def ev_turns(s, y):
            return y[2] - psi_max
        ev_turns.terminal, ev_turns.direction = True, 1.0

        def ev_trans(s, y):
            p, e = y[0], max(y[1], 0.0)
            if not p > 6.0 + 2.0 * e:
                return 1.0
            pdot, g = _rates(p, e, q)
            d = p - 6.0 - 2.0 * e
            return math.log(max(radial_period(p, e)["t"] * abs(pdot - 2.0 * g * e) / d, 1e-300) / self.kappa)
        ev_trans.terminal, ev_trans.direction = True, 1.0

        span = TWO_PI * max(1.0, max_turns) * 4.0 + 8.0 * math.pi
        y0 = [p0, e0, 0.0, 0.0, 0.0]
        atol = np.array([p0, 1e-3, 1.0, Tr, Tr]) * self.rtol * 1e-3
        sol = integrate.solve_ivp(self._rhs1, (0.0, span), y0, method="DOP853", rtol=self.rtol, atol=atol,
                                  dense_output=True, events=[ev_time, ev_turns, ev_trans])
        if sol.status < 0:  # pragma: no cover
            raise RuntimeError(f"inspiral: {sol.message}")
        s_end = float(sol.t[-1])
        Y_end = sol.y[:, -1]
        transition = bool(sol.t_events[2].size)
        D = sol.sol
        events = []
        # osculating apsides: chi = k pi in (chi0, chi0 + s_end]
        k0 = math.floor(self._chi0 / math.pi) + 1
        k1 = math.floor((self._chi0 + s_end) / math.pi)
        if not self.chunks and self._chi0 in (0.0, math.pi):
            k0 -= 1  # a start at a turning point is an apsis event, as OrbitStream reports it
        for k in range(k0, k1 + 1):
            s = k * math.pi - self._chi0
            if s < 0.0 or s > s_end:
                continue
            y = D(s)
            e = max(float(y[1]), 0.0)
            if 2.0 * e / (1.0 - e) <= _os.CIRCULAR_SPREAD:
                continue
            events.append(self._event1("peri" if k % 2 == 0 else "apo", s, y))
        # laps: the global swept angle 2 pi n
        n = self.n_lap + 1
        targets = []
        while TWO_PI * n - self.psi <= float(Y_end[2]):
            targets.append(TWO_PI * n - self.psi)
            n += 1
        if targets:
            ss = _invert(D, 2, np.maximum(np.array(targets), 0.0), 0.0, s_end, sol.t, sol.y, self._slope1)
            for j, (s, tg) in enumerate(zip(ss, targets)):
                ev = self._event1("lap", float(s), D(float(s)))
                ev["n"] = self.n_lap + 1 + j
                ev["psi"] = self.psi + tg
                events.append(ev)
        if transition:
            events.append(self._event1("transition", s_end, Y_end))
        # samples: a grid in the global swept angle, n_turn per turn
        h = TWO_PI / self.n_turn
        g0 = math.floor(self.psi / h) + 1
        grid = np.arange(g0, math.floor((self.psi + float(Y_end[2])) / h) + 1) * h - self.psi
        grid = grid[(grid > 0) & (grid < float(Y_end[2]))]
        ss = np.concatenate([_invert(D, 2, grid, 0.0, s_end, sol.t, sol.y, self._slope1), [s_end]])
        Yg = D(ss)
        Yg[:, -1] = Y_end
        chi = self._chi0 + ss
        pp, ee = Yg[0], np.maximum(Yg[1], 0.0)
        out = {"t": self.t + Yg[3], "tau": self.tau + Yg[4], "r": pp / (1.0 + ee * np.cos(chi)),
               "phi": self.phi0 + self.sense * (self.psi + Yg[2]), "p": pp, "e": ee,
               "events": sorted(events, key=lambda d: d["t"])}
        self.chunks.append({"stage": 1, "sol": D, "chi0": self._chi0, "psi": self.psi, "t": self.t, "tau": self.tau,
                            "s_end": s_end, "t_end": self.t + float(Y_end[3])})
        self.chunks = self.chunks[-8:]
        self.psi += float(Y_end[2])
        self.t += float(Y_end[3])
        self.tau += float(Y_end[4])
        chi_end = self._chi0 + s_end
        self.chi = chi_end % TWO_PI
        self.p, self.e = float(Y_end[0]), max(float(Y_end[1]), 0.0)
        for ev in events:
            self._count(ev)
        if transition:
            self._to_transition(self.p, self.e, chi_end)
        return out

    def _event1(self, kind, s, y):
        chi = self._chi0 + s
        p, e = float(y[0]), max(float(y[1]), 0.0)
        return {"kind": kind, "psi": self.psi + float(y[2]), "phi": self.phi0 + self.sense * (self.psi + float(y[2])),
                "t": self.t + float(y[3]), "tau": self.tau + float(y[4]), "r": p / (1.0 + e * math.cos(chi)),
                "p": p, "e": e}

    def _count(self, ev):
        if ev["kind"] == "peri":
            self.n_peri += 1
        elif ev["kind"] == "apo":
            self.n_apo += 1
        elif ev["kind"] == "lap":
            self.n_lap += 1

    def _to_transition(self, p, e, chi):
        """Stage 1 -> 2 at (p, e, chi): the position and the velocity of the trajectory (the elements' drift
        included) carried to the radial equation in proper time."""
        E, L = constants(p, e)
        c, s_ = math.cos(chi), math.sin(chi)
        den = 1.0 + e * c
        r = p / den
        dphi, dt_dchi, _ = _chi_rates(p, e, c)
        pdot, g = _rates(p, e, self.q)
        drdt = (p * e * s_ / den ** 2) / float(dt_dchi) + pdot / den - p * c / den ** 2 * g * e
        rdot = drdt * E / (1.0 - 2.0 / r)  # dr/dtau = (dr/dt)(dt/dtau)
        self.stage = "transition"
        self.Y2 = np.array([r, rdot, L])
        self._frozen = None
        self.info["p_transition"], self.info["e_transition"] = p, e

    # --- stage 2: the radial equation with the angular momentum drained ----------------------------------------
    @staticmethod
    def _energy(r, rd, L):
        """E from the normalisation: E^2 = (dr/dtau)^2 + (1 - 2/r)(1 + L^2/r^2)."""
        return np.sqrt(rd * rd + (1.0 - 2.0 / r) * (1.0 + L * L / (r * r)))

    def _rates2(self, E, L):
        """(<dE/dt>, <dL/dt>) of the osculating geodesic of (E, L) while it is outside the separatrix; frozen after."""
        if self._frozen is not None:
            return self._frozen
        el = elements(E, L)
        if el is None or not el[0] > 6.0 + 2.0 * el[1]:
            return self._last2
        self._last2 = flux(el[0], el[1], self.q)
        return self._last2

    def _rhs2(self, s, y):
        r, rd, L = y[0], y[1], y[4]
        E = math.sqrt(rd * rd + (1.0 - 2.0 / r) * (1.0 + L * L / (r * r)))
        dtdtau = E / (1.0 - 2.0 / r)
        Ed, Ld = self._rates2(E, L)
        L2 = L * L
        return [rd, -1.0 / (r * r) + L2 / r ** 3 - 3.0 * L2 / r ** 4, L / (r * r), dtdtau, Ld * dtdtau, Ed * dtdtau]

    def _advance2(self, t_until, max_turns):
        r, rd, L = (float(v) for v in self.Y2)
        E = float(self._energy(r, rd, L))
        if self._frozen is None:
            el = elements(E, L)
            self._last2 = flux(*(el if el and el[0] > 6.0 + 2.0 * el[1] else (max(r, 6.0), 0.0)), self.q)
        T_until = t_until - self.t
        psi_max = TWO_PI * max_turns
        frozen = self._frozen is not None

        def ev_time(s, y):
            return y[3] - T_until
        ev_time.terminal, ev_time.direction = True, 1.0

        def ev_turns(s, y):
            return y[2] - psi_max
        ev_turns.terminal, ev_turns.direction = True, 1.0

        def ev_sep(s, y):
            return _sep_function(float(self._energy(y[0], y[1], y[4])), y[4]) if not frozen else 1.0
        ev_sep.terminal, ev_sep.direction = True, -1.0

        def ev_plunge(s, y):  # inside the peak, half way to the horizon, falling
            return y[0] - 0.5 * (_r_max(y[4]) + 2.0)
        ev_plunge.terminal, ev_plunge.direction = True, -1.0

        tau_r = TWO_PI * r ** 1.5
        y0 = [r, rd, 0.0, 0.0, L, 0.0]
        atol = np.array([r, 1.0, 1.0, tau_r, L, 1.0]) * self.rtol * 1e-3
        sol = integrate.solve_ivp(self._rhs2, (0.0, 50.0 * tau_r * max(1.0, max_turns)), y0, method="DOP853",
                                  rtol=self.rtol, atol=atol, dense_output=True,
                                  events=[ev_time, ev_turns, ev_sep, ev_plunge])
        if sol.status < 0:  # pragma: no cover
            raise RuntimeError(f"inspiral: {sol.message}")
        s_end = float(sol.t[-1])
        Y_end = sol.y[:, -1]
        D = sol.sol
        events = []
        # apsides of the trajectory itself (dr/dtau = 0)
        grid_s = np.linspace(0.0, s_end, 2 + 64 * max(1, int(math.ceil(s_end / tau_r))))
        rd_s = D(grid_s)[1]
        for i in np.nonzero(np.sign(rd_s[:-1]) * np.sign(rd_s[1:]) < 0)[0]:
            s = optimize.brentq(lambda x: float(D(x)[1]), grid_s[i], grid_s[i + 1], xtol=1e-14 * max(1.0, s_end))
            events.append(self._event2("peri" if rd_s[i] < 0 else "apo", s, D(s)))
        n = self.n_lap + 1
        targets = []
        while TWO_PI * n - self.psi <= float(Y_end[2]):
            targets.append(TWO_PI * n - self.psi)
            n += 1
        if targets:
            ss = _invert(D, 2, np.maximum(np.array(targets), 0.0), 0.0, s_end, sol.t, sol.y, self._slope2)
            for j, (s, tg) in enumerate(zip(ss, targets)):
                ev = self._event2("lap", float(s), D(float(s)))
                ev["n"] = self.n_lap + 1 + j
                ev["psi"] = self.psi + tg
                events.append(ev)
        crossed = bool(sol.t_events[2].size) and not frozen
        plunge = bool(sol.t_events[3].size)
        if crossed:
            events.append(self._event2("separatrix", s_end, Y_end))
        if plunge:
            events.append(self._event2("plunge", s_end, Y_end))
        h = TWO_PI / self.n_turn
        g0 = math.floor(self.psi / h) + 1
        grid = np.arange(g0, math.floor((self.psi + float(Y_end[2])) / h) + 1) * h - self.psi
        grid = grid[(grid > 0) & (grid < float(Y_end[2]))]
        ss = np.concatenate([_invert(D, 2, grid, 0.0, s_end, sol.t, sol.y, self._slope2), [s_end]])
        Yg = D(ss)
        Yg[:, -1] = Y_end
        Eg = self._energy(Yg[0], Yg[1], Yg[4])
        pe = [_osculating(Ei, Li, ri) for Ei, Li, ri in zip(Eg, Yg[4], Yg[0])]
        out = {"t": self.t + Yg[3], "tau": self.tau + ss, "r": Yg[0].copy(),
               "phi": self.phi0 + self.sense * (self.psi + Yg[2]),
               "p": np.array([x[0] if x else np.nan for x in pe]), "e": np.array([x[1] if x else np.nan for x in pe]),
               "events": sorted(events, key=lambda d: d["t"])}
        # the energy balance of the stage: E from the normalisation against the averaged flux integrated
        d = self.diagnostics
        d["dE_transition"] = d.get("dE_transition", 0.0) + float(self._energy(Y_end[0], Y_end[1], Y_end[4])) - E
        d["dE_flux_transition"] = d.get("dE_flux_transition", 0.0) + float(Y_end[5])
        self.chunks.append({"stage": 2, "sol": D, "psi": self.psi, "t": self.t, "tau": self.tau, "s_end": s_end,
                            "t_end": self.t + float(Y_end[3])})
        self.chunks = self.chunks[-8:]
        self.psi += float(Y_end[2])
        self.t += float(Y_end[3])
        self.tau += s_end
        self.Y2 = np.array([Y_end[0], Y_end[1], Y_end[4]])
        for ev in events:
            self._count(ev)
        if crossed:
            self._frozen = self._last2
            self.info["t_separatrix"] = self.t
        if plunge:
            self._to_plunge()
        return out

    def _event2(self, kind, s, y):
        E = float(self._energy(float(y[0]), float(y[1]), float(y[4])))
        el = _osculating(E, float(y[4]), float(y[0]))
        return {"kind": kind, "psi": self.psi + float(y[2]), "phi": self.phi0 + self.sense * (self.psi + float(y[2])),
                "t": self.t + float(y[3]), "tau": self.tau + float(s), "r": float(y[0]),
                "p": el[0] if el else float("nan"), "e": el[1] if el else float("nan")}

    def _to_plunge(self):
        """Stage 2 -> 3: OrbitStream from the current position and velocity (E from the normalisation)."""
        r, rd, L = (float(v) for v in self.Y2)
        E = float(self._energy(r, rd, L))
        f = 1.0 - 2.0 / r
        self._geo = _os.OrbitStream(r, rd / E, self.sense * L * math.sqrt(f) / (E * r),
                                    phi0=self.phi0 + self.sense * self.psi, rtol=self.rtol, n_turn=self.n_turn)
        self._geo_off = (self.psi, self.t, self.tau)
        self.stage = "plunge"
        self.info["plunge_kind"] = self._geo.info["kind"]
        self.info["E_plunge"], self.info["L_plunge"] = E, L

    # --- stage 3 (and q = 0) ----------------------------------------------------------------------------------
    def _advance3(self, t_until, max_turns):
        g = self._geo
        psi0, t0, tau0 = self._geo_off
        out = g.advance(t_until - t0, max_turns)
        if self.stage == "geodesic":
            n = out["t"].size
            out["p"] = np.full(n, np.nan)
            out["e"] = np.full(n, np.nan)
            self.done = g.done
            self.n_peri, self.n_apo, self.n_lap = g.n_peri, g.n_apo, g.n_lap
            self.psi, self.t, self.tau = g.psi, g.t, g.tau
            return out
        events = []
        for ev in out["events"]:
            if ev["kind"] == "lap":
                continue
            ev = dict(ev)
            ev["t"] += t0
            ev["tau"] += tau0
            ev["psi"] += psi0
            ev["p"] = ev["e"] = float("nan")
            events.append(ev)
        # the global laps: psi_global = psi0 + psi_local crosses 2 pi n
        if not g.radial and g.chunks:
            ch = g.chunks[-1]
            lo, hi = ch["psi"], ch["psi"] + ch["p_end"]
            n = self.n_lap + 1
            while TWO_PI * n - psi0 <= hi:
                pl = TWO_PI * n - psi0
                if pl > lo:
                    Y = ch["sol"](pl - lo)
                    y = float(Y[0])
                    events.append({"kind": "lap", "n": n, "psi": TWO_PI * n,
                                   "phi": self.phi0 + self.sense * TWO_PI * n,
                                   "t": t0 + ch["t"] + g.sc * float(Y[2]), "tau": tau0 + ch["tau"] + g.sc * float(Y[3]),
                                   "r": g.r0 / y, "p": float("nan"), "e": float("nan")})
                n += 1
        out = dict(out)
        out["t"] = out["t"] + t0
        out["tau"] = out["tau"] + tau0
        out["p"] = np.full(out["t"].size, np.nan)
        out["e"] = np.full(out["t"].size, np.nan)
        out["events"] = sorted(events, key=lambda d: d["t"])
        for ev in events:
            self._count(ev)
        self.psi, self.t, self.tau = psi0 + g.psi, t0 + g.t, tau0 + g.tau
        self.done = g.done
        return out

    # --- the public interface ---------------------------------------------------------------------------------
    def advance(self, t_until: float, max_turns: float = 2.0) -> dict:
        """One chunk: until the coordinate time t_until (M units, absolute), ``max_turns`` turns, a change of stage or
        a stop. Returns dict(t, tau, r, phi, p, e, events), as ``OrbitStream.advance`` plus the osculating elements
        (NaN in the plunge)."""
        empty = {"t": np.zeros(0), "tau": np.zeros(0), "r": np.zeros(0), "phi": np.zeros(0), "p": np.zeros(0),
                 "e": np.zeros(0), "events": []}
        if self.done:
            return empty
        if self.stage == "inspiral":
            return self._advance1(t_until, max_turns)
        if self.stage == "transition":
            return self._advance2(t_until, max_turns)
        return self._advance3(t_until, max_turns)

    def elements(self) -> dict:
        """The current osculating geodesic: p, e, E, L (stage 1, 2), or the plunge's E, L (stage 3)."""
        if self.stage == "inspiral":
            E, L = constants(self.p, self.e)
            return {"p": self.p, "e": self.e, "E": E, "L": L}
        if self.stage == "transition":
            L = float(self.Y2[2])
            E = float(self._energy(float(self.Y2[0]), float(self.Y2[1]), L))
            el = _osculating(E, L, float(self.Y2[0]))
            return {"p": el[0] if el else float("nan"), "e": el[1] if el else float("nan"), "E": E, "L": L}
        return {"p": float("nan"), "e": float("nan"), "E": self._geo.e, "L": abs(self._geo.l)}

    def interior(self) -> dict | None:
        """The body's proper time past the stop at the horizon to r = 0 (``OrbitStream.interior``, on the plunge's
        geodesic), in this stream's proper time."""
        if self._geo is None or self.done != "horizon":
            return None
        I = self._geo.interior()
        if I is None:
            return None
        tau0 = self._geo_off[2]
        return {**I, "tau_stop": I["tau_stop"] + tau0, "tau_horizon": I["tau_horizon"] + tau0,
                "tau_centre": I["tau_centre"] + tau0}

    def state_at(self, t: float) -> dict | None:
        """The state at coordinate time t (M units) from a kept chunk: r, phi, tau, (p, e) of stages 1 and 2."""
        if self._geo is not None and t >= self._geo_off[1]:
            st = self._geo.state_at(t - self._geo_off[1])
            if st is not None:
                st = dict(st)
                st["t"], st["tau"] = t, st["tau"] + self._geo_off[2]
                return st
        for ch in reversed(self.chunks):
            if ch["t"] <= t <= ch["t_end"]:
                break
        else:
            return None
        D = ch["sol"]
        s = optimize.brentq(lambda x: ch["t"] + float(D(x)[3]) - t, 0.0, ch["s_end"],
                            xtol=1e-14 * max(1.0, ch["s_end"]), rtol=1e-15, maxiter=200) \
            if ch["t"] < t < ch["t_end"] else (0.0 if t <= ch["t"] else ch["s_end"])
        y = D(s)
        if ch["stage"] == 1:
            p, e = float(y[0]), max(float(y[1]), 0.0)
            chi = ch["chi0"] + s
            return {"r": p / (1.0 + e * math.cos(chi)), "phi": self.phi0 + self.sense * (ch["psi"] + float(y[2])),
                    "tau": ch["tau"] + float(y[4]), "t": t, "p": p, "e": e}
        el = _osculating(float(self._energy(float(y[0]), float(y[1]), float(y[4]))), float(y[4]), float(y[0]))
        return {"r": float(y[0]), "phi": self.phi0 + self.sense * (ch["psi"] + float(y[2])), "tau": ch["tau"] + s,
                "t": t, "p": el[0] if el else float("nan"), "e": el[1] if el else float("nan")}
