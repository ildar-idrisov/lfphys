# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Newtonian gravity of slow bodies: exact Kepler orbits about a central mass (an approximation of general relativity
for v << c and GM/(c^2 r) << 1; the relative corrections are of that order, e.g. the periapsis advance 6 pi GM /
(c^2 p) per orbit).

A body with position r0 and velocity v0 (unbound, E = v^2/2 - mu/r > 0) moves on a hyperbola
    r(theta) = p / (1 + e cos theta),   p = h^2/mu,  e = sqrt(1 + 2 E h^2 / mu^2),
with the time from periapsis  t = sqrt(a^3/mu) (e sinh H - H),  a = mu/(2E),
    tanh(H/2) = sqrt((e-1)/(e+1)) tan(theta/2).
Radial motion (h = 0) is integrated by quadrature of dt = dr / sqrt(2E + 2 mu/r).

``integrate_body`` integrates bound or unbound bodies (DOP853), checked against the exact conic.

**A launch from a spherical, rotating body (Newton's cannon; AB4 design
``lfphys/sources/explore_AB4_2026-12-19_design.md`` §2.1, §2.4, step E-SAT).** The body is a sphere of radius R whose
mass is spherically symmetric, so its field outside is -GM r/r^3 whether or not it rotates; it rotates rigidly at the
rate omega about the z axis. The frame: inertial, centred on the body, coinciding with the body-fixed (ground) frame at
t = 0, z along the rotation (north), x through the launch point's meridian; the launch point at the geocentric latitude
phi and height h, r0 = (R + h)(cos phi, 0, sin phi); its local east (0, 1, 0), north (-sin phi, 0, cos phi), up r0/|r0|.
A ground velocity of speed v at the elevation epsilon above the horizontal and the azimuth A (clockwise from north: 90
deg east, as ``core.mechanics.earth_frame``) is v [cos epsilon (sin A east + cos A north) + sin epsilon up]; the
inertial velocity adds the frame's velocity at the launch point, Omega x r0 = omega (R + h) cos phi east
(``launch_state``): the change of frame is exact (no Coriolis expansion). The ground frame turns by omega t: a point x
of the inertial frame is R_z(-omega t) x in the ground frame, a velocity u is R_z(-omega t)(u - Omega x x).

The closed form (``conic_flight``) from the inertial state: E = v^2/2 - mu/r, h = |r x v|, alpha = 2/r - v^2/mu, e the
length of the eccentricity vector ((v^2 - mu/r) r - (r.v) v)/mu (sqrt(1 + 2 E h^2/mu^2) cancels near a circle), the
periapsis r_p = h^2/(mu (1 + e)) and the apoapsis h^2/(mu (1 - e)) for e < 1/2, mu (1 + e)/(-2E) above (no
cancellation). The body lands when r_p < R and the motion reaches r = R: always when bound (it starts at r0 >= R), when
unbound only moving inward. Otherwise it is an orbit (bound; perigee and apogee) or it escapes (its speed at infinity
sqrt(2E)); a perigee at R to round-off counts as a grazing orbit. At r = R the radial speed is -sqrt(2E + 2mu/R -
h^2/R^2) (falling), computed as -sqrt(v_r0^2 + (r0 - R)/(R r0) (2mu - h^2 (R + r0)/(R r0))) from the start's v_r0 (the
same number without the difference of two numbers of order v^2 that a grazing landing, v_r << v, would lose), and the
transverse h/R; the true anomaly at any state f = atan2(h v_r/mu, h^2/(mu r) - 1) (no division by e), so the arc
travelled is (f1 - f0) mod 2pi. The flight time by the universal Kepler equation (the
universal-variable form of the two-body problem: Battin 1987; Curtis 2014, ch. 3; the code is checked against Kepler's
equation and against the integration, not against these texts):

    sqrt(mu) t = sigma0 chi^2 C(z) + (1 - alpha r0) chi^3 S(z) + r0 chi,    sigma = r.v/sqrt(mu),  z = alpha chi^2,

with C, S Stumpff's functions and chi from the anomalies of the two states: an ellipse chi = (E1 - E0)/sqrt(alpha), E =
atan2(sigma sqrt(alpha), 1 - alpha r) (the eccentric anomaly without e); a hyperbola chi = (H1 - H0)/sqrt(-alpha), H =
atanh(sigma sqrt(-alpha)/(1 - alpha r)); a parabola chi = sigma1 - sigma0. These are smooth through e = 1 and through
the radial (h = 0) fall, where every quantity stays finite. The landing point: r1 = R (cos f r0_hat + sin f (h_hat x
r0_hat)) with the arc f, turned into the ground frame by the flight time; its latitude and longitude (from the launch
meridian), the arc and the distance along the surface from the launch point's foot, the longitude gained eastward
unwrapped (``east_angle``: the inertial longitude grows monotonically along an orbit whose plane does not contain the
axis, by exactly pi per half revolution), and the impact speed and angle below the horizontal in both frames.
``conic_states`` propagates any state by the same equation (chi by Newton's method, safeguarded by bisection: dt/dchi =
r/sqrt(mu) > 0) and Lagrange's f and g.

The second method (``integrate_launch``): DOP853 in the ground frame with the Coriolis and the centrifugal
accelerations, -mu r/r^3 - 2 Omega x v - Omega x (Omega x r), from the ground velocity, stopped at r = R falling (an
event; a caller checking a grazing orbit sets the stopping radius below R by the integration's resolution): it never
uses the change of frame above, so it checks it. Kepler's third law with both masses
(``kepler_period``: T = 2 pi sqrt(a^3/(G(M + m)))), the circular and the escape speed are the closed forms the readouts
show; ``oblate_circular_period`` adds a flattened body's J2 to a circular equatorial orbit (omega^2 r^3 = G(M + m)(1 +
3/2 J2 (R/r)^2)); ``lfphys.core.data`` holds the Earth's, the Moon's and Jupiter's values with their sources.

Light as Newtonian corpuscles (Soldner 1804: half the measured deflection at every impact parameter) is not an
approximation but a refuted alternative: ``lfphys.theories.alternatives.newton_light`` (it uses the Kepler
crossings of this module; review 2026-10-23, E9).
"""

from __future__ import annotations

import math

import numpy as np
from scipy import integrate

from lfphys.i18n import T
from lfphys.codes import coded


ABOUT = {
    "layer": "theories", "kind": "approximation",
    "title": T("Newtonian gravity of slow bodies: Kepler orbits"),
    "statement": T("The motion of a body in the field −GM r/r³: exact Kepler hyperbolas and ellipses, numerical "
                   "integration checked against the conic section. A launch from the surface of a spherical body, "
                   "rotating or not (Newton's cannon): the ground velocity plus the frame's velocity Ω×r at the "
                   "launch point, exactly; where the conic lands (the arc around the body, the distance along the "
                   "surface, the flight time, the impact speed and angle, in the inertial and in the ground frame) "
                   "or, when it does not land, its perigee and apogee or its escape; checked against an integration "
                   "in the rotating frame with the Coriolis and centrifugal forces. Kepler's third law with both "
                   "masses, the circular (first cosmic) and the escape speed; the period of a circular orbit in the "
                   "equatorial plane of an oblate body (its J₂)."),
    "validity": T("weak field and low speeds: corrections of order GM/(c²r) and v²/c² (periapsis shift 6πGM/(c²p) per "
                  "revolution, 43″ per century for Mercury). A launch: the body a sphere with a spherically "
                  "symmetric mass, so its field is −GM r/r³ (the Earth's flattening, J₂ = 1.08263·10⁻³, its "
                  "mountains and gravity anomalies are left out: they turn an inclined low orbit's plane and its "
                  "perigee by degrees a day and shift a long shot's landing), rotating rigidly at a constant rate "
                  "about a fixed axis (no precession or polar motion); no air (no drag, no lift, no wind: a real "
                  "cannonball at orbital speed in the air near the ground would lose half its speed within a "
                  "second, by an estimate with the quadratic drag law and an assumed drag coefficient); no other "
                  "body (the Moon's and the Sun's pull are left out); a point launched by an instantaneous impulse "
                  "from a point at rest on the rotating body at the launch height. Kepler's third law for two point "
                  "masses: a real orbit's mean elements carry its perturbations (the Sun's on the Moon, about 0.14 % "
                  "in the period; on the Galilean moons up to about 0.04 %, most of it for Io and Europa from "
                  "Jupiter's flattening, whose first-order effect on a circular equatorial orbit is computed "
                  "separately), not modelled in the conic"),
    "basis": ["Kepler/Newton",
              "Battin, An Introduction to the Mathematics and Methods of Astrodynamics (AIAA, 1987): the universal "
              "variables of the two-body problem",
              "Curtis, Orbital Mechanics for Engineering Students, 3rd ed. (2014), ch. 3: the universal Kepler "
              "equation, Stumpff's functions, Lagrange's f and g"],
    "conflicts": [T("lfphys.core.gravity.orbits: GR gives periapsis precession and instability inside 6GM/c²")],
}


def _elements(r0, v0, mu):
    r = math.hypot(*r0)
    v2 = float(v0 @ v0)
    h = float(r0[0] * v0[1] - r0[1] * v0[0])
    E = 0.5 * v2 - mu / r
    evec = ((v2 - mu / r) * r0 - float(r0 @ v0) * v0) / mu
    e = math.hypot(*evec)
    return r, h, E, evec, e


def crossings(r0, v0, mu, rT, r_abs):
    """All (t, position) with t > 0 where the orbit reaches radius rT before being absorbed (r < r_abs).
    Orbit must be unbound (E > 0)."""
    r0 = np.asarray(r0, float)
    v0 = np.asarray(v0, float)
    r, h, E, evec, e = _elements(r0, v0, mu)
    if E <= 0:
        raise coded(ValueError(T("the corpuscle's orbit is not bound (E ≥ 0)")), "newton.unbound")
    rdot = float(r0 @ v0) / r
    if abs(h) < 1e-14 * r * math.sqrt(float(v0 @ v0)):
        return _radial(r, rdot, E, mu, rT, r_abs, r0 / r)
    em1 = (2.0 * E * h * h / (mu * mu)) / (e + 1.0)  # e - 1 without cancellation
    if em1 < 1e-3:
        # nearly radial: the conic formulas lose precision as e -> 1 (review probe O); quadrature in r instead
        return _crossings_quad(r0, v0, mu, rT, r_abs, r, rdot, h, E)
    flip = h < 0
    if flip:  # mirror y so that the motion is counter-clockwise
        r0 = r0 * np.array([1.0, -1.0])
        v0 = v0 * np.array([1.0, -1.0])
        evec = evec * np.array([1.0, -1.0])
        h = -h
    p = h * h / mu
    a = mu / (2.0 * E)
    om = math.atan2(evec[1], evec[0])
    th0 = _wrap(math.atan2(r0[1], r0[0]) - om)
    th_inf = math.acos(-1.0 / e)
    k = math.sqrt((e - 1.0) / (e + 1.0))
    n = math.sqrt(a**3 / mu)

    def t_of(th):
        H = 2.0 * math.atanh(k * math.tan(0.5 * th))
        return n * (e * math.sinh(H) - H)

    r_peri = p / (1.0 + e)
    out = []
    c = (p / rT - 1.0) / e
    if abs(c) > 1.0:
        return out
    thT = math.acos(c)
    for th in (-thT, thT):
        if th <= th0 + 1e-10 or abs(th) >= th_inf:
            continue  # behind (or at) the start along the motion
        if th0 < 0 < th and r_peri < r_abs:
            continue  # absorbed at periapsis before reaching it
        dt = t_of(th) - t_of(th0)
        if dt <= 0:
            continue
        ang = th + om
        pos = rT * np.array([math.cos(ang), math.sin(ang)])
        if flip:
            pos = pos * np.array([1.0, -1.0])
        out.append((dt, pos, th > 0))  # th > 0: past periapsis, moving outward
    out.sort(key=lambda x: x[0])
    return out


def _radial(r, rdot, E, mu, rT, r_abs, rhat):
    """Radial unbound motion: outward crossings beyond r, inward crossings above the absorber (review R3: the
    inward case was missing and the quadrature tolerance was refused by scipy)."""
    if rdot >= 0:
        if rT <= r:
            return []
        lo, hi, out = r, rT, True
    else:
        if not (r_abs < rT < r):
            return []
        lo, hi, out = rT, r, False
    dt = integrate.quad(lambda x: 1.0 / math.sqrt(2.0 * E + 2.0 * mu / x), lo, hi, epsabs=0.0, epsrel=1e-13,
                        limit=200)[0]
    return [(dt, rT * rhat, out)]


def _crossings_quad(r0, v0, mu, rT, r_abs, r, rdot, h, E):
    """Crossings of radius rT by quadrature of dt = dr/sqrt(g), dphi = h dr/(r^2 sqrt g), g = 2E + 2mu/r - h^2/r^2,
    with r = r_p + s^2 (r_p periapsis, stable form h^2/(mu + sqrt(mu^2 + 2E h^2))), which keeps the integrands smooth:
    dt = 2 r ds / sqrt(2E (r - r_m)),  dphi = 2 h ds / (r sqrt(2E (r - r_m))),  r_m the negative root."""
    disc = math.sqrt(mu * mu + 2.0 * E * h * h)
    r_p = h * h / (mu + disc)
    r_m = -(mu + disc) / (2.0 * E)
    q = dict(epsabs=0.0, epsrel=1e-12, limit=200)

    def seg(ra, rb):  # ra < rb, both >= r_p
        sa, sb = math.sqrt(max(ra - r_p, 0.0)), math.sqrt(max(rb - r_p, 0.0))
        k = math.sqrt(2.0 * E)
        dt = integrate.quad(lambda x: 2.0 * (r_p + x * x) / (k * math.sqrt(r_p + x * x - r_m)), sa, sb, **q)[0]
        dp = integrate.quad(lambda x: 2.0 * abs(h) / ((r_p + x * x) * k * math.sqrt(r_p + x * x - r_m)), sa, sb, **q)[0]
        return dt, dp

    phi0 = math.atan2(r0[1], r0[0])
    sgn = 1.0 if h > 0 else -1.0
    out = []
    if rdot >= 0:
        if rT > r:
            dt, dp = seg(r, rT)
            out.append((dt, dp, True))
    else:
        if r_abs < rT < r:
            dt, dp = seg(rT, r)
            out.append((dt, dp, False))
        if r_p >= r_abs and rT > r_p:
            dt1, dp1 = seg(r_p, r)
            dt2, dp2 = seg(r_p, rT)
            out.append((dt1 + dt2, dp1 + dp2, True))
    res = []
    for dt, dp, outward in out:
        ang = phi0 + sgn * dp
        res.append((dt, rT * np.array([math.cos(ang), math.sin(ang)]), outward))
    res.sort(key=lambda x: x[0])
    return res


def _wrap(a):
    return (a + math.pi) % (2.0 * math.pi) - math.pi


def integrate_body(r0, v0, gm: float, t_end: float, n_out: int = 2000, r_stop: float = 0.0):
    """A massive body in the Newtonian field -GM r/r^3 (plane), DOP853 with relative tolerance 1e-12; stops at
    r = r_stop (a body's surface). Returns dict(t, x, y, vx, vy, status). The exact conic is the independent check
    (``_elements``)."""
    def rhs(t, y):
        x, yy, vx, vy = y
        r3 = (x * x + yy * yy) ** 1.5
        return [vx, vy, -gm * x / r3, -gm * yy / r3]

    def hit(t, y):
        return math.hypot(y[0], y[1]) - r_stop
    hit.terminal = True
    sol = integrate.solve_ivp(rhs, (0.0, t_end), [r0[0], r0[1], v0[0], v0[1]], method="DOP853", rtol=1e-12,
                              atol=1e-12 * max(1.0, math.hypot(*r0)), dense_output=True,
                              events=hit if r_stop > 0 else None)
    t = np.linspace(0.0, sol.t[-1], n_out)
    Y = sol.sol(t)
    status = "hit" if (r_stop > 0 and sol.t_events[0].size) else "running"
    return {"t": t, "x": Y[0], "y": Y[1], "vx": Y[2], "vy": Y[3], "status": status}


def integrate_body_regularized(r0, v0, gm: float, t_end: float, n_out: int = 2000, r_stop: float = 0.0):
    """``integrate_body`` with the Levi-Civita regularisation (same arguments and result).

    Levi-Civita regularisation (Stiefel & Scheifele, Linear and Regular Celestial Mechanics, 1971): with
    x + iy = u^2 and dt = r dtau the Kepler problem becomes the harmonic oscillator u'' = (E/2) u, E the (conserved)
    energy per mass, smooth through any periapsis (a radial orbit bounces through the centre: the regularised
    collision). Integrated by DOP853 (relative tolerance 1e-12); the output times are found on the dense solution by
    inverting t(tau) (monotonic, dt/dtau = r) with two Newton steps. In coordinate time the energy error at a deep
    periapsis (r_peri ~ 1e-6 a) reached ~1e-5 of |E| (review of v04, 2026-10-23, V4-4); here the energy holds to
    1e-9 of |E| and the periapsis timing to 5e-9 of the period at e = 0.999999 (tests). v04 still uses
    ``integrate_body`` (its checks are tuned to it; STATUS.md V19)."""
    r0 = np.asarray(r0, float)
    v0 = np.asarray(v0, float)
    rn = math.hypot(*r0)
    z0 = complex(r0[0], r0[1])
    u0 = np.sqrt(z0)
    p0 = rn * complex(v0[0], v0[1]) / (2.0 * u0)  # du/dtau = r v / (2 u)
    E = 0.5 * float(v0 @ v0) - gm / rn
    half = 0.5 * E

    def rhs(tau, y):
        return [y[2], y[3], half * y[0], half * y[1], y[0] * y[0] + y[1] * y[1]]

    def done(tau, y):
        return y[4] - t_end
    done.terminal = True

    def hit(tau, y):
        return y[0] * y[0] + y[1] * y[1] - r_stop
    hit.terminal = True
    hit.direction = -1
    _, h, _, _, e = _elements(r0, v0, gm)
    r_min = (-gm / (2 * E)) * (1 - e) if E < 0 else (h * h / (gm * (1 + e)) if h != 0 else 0.0)
    r_floor = max(r_min, r_stop, 1e-12 * rn)
    ut, pt = abs(u0), max(abs(p0), math.sqrt(abs(half)) * abs(u0), 1e-300)
    sol = integrate.solve_ivp(rhs, (0.0, 4.0 * t_end / r_floor + 10.0), [u0.real, u0.imag, p0.real, p0.imag, 0.0],
                              method="DOP853", rtol=1e-12, atol=1e-15 * np.array([ut, ut, pt, pt, max(t_end, 1e-300)]),
                              dense_output=True, events=[done, hit] if r_stop > 0 else [done])
    hit_ = r_stop > 0 and sol.t_events[1].size > 0
    t = np.linspace(0.0, min(t_end, float(sol.y[4, -1])), n_out)
    tg_s = np.linspace(0.0, sol.t[-1], max(20 * len(sol.t), 2000))
    sk = np.interp(t, sol.sol(tg_s)[4], tg_s)
    for _ in range(2):
        Y = sol.sol(sk)
        rk = Y[0] ** 2 + Y[1] ** 2
        sk = np.clip(sk - (Y[4] - t) / np.maximum(rk, 1e-300), 0.0, sol.t[-1])
    Y = sol.sol(sk)
    u = Y[0] + 1j * Y[1]
    pu = Y[2] + 1j * Y[3]
    z = u * u
    v = 2.0 * u * pu / np.maximum(np.abs(u) ** 2, 1e-300)  # dz/dt = (dz/dtau) / r
    return {"t": t, "x": z.real, "y": z.imag, "vx": v.real, "vy": v.imag, "status": "hit" if hit_ else "running"}


# --- a launch from a spherical, rotating body; Kepler's third law (AB4 step E-SAT, 2026-12-19) ----------------------
#: a state within this fraction of the radius from the surface is on it (round-off of R + h)
SURFACE_RTOL = 1e-12


def _value(what, x, lo=-math.inf, hi=math.inf, lo_open=False, domain=None):
    """``x`` as a float, finite and in [lo, hi] (``lo_open``: (lo, hi]); else ``newton.bad_input``."""
    try:
        v = float(x)
    except (TypeError, ValueError):
        v = math.nan
    if not (math.isfinite(v) and (v > lo if lo_open else v >= lo) and v <= hi):
        def num(x):
            return ("∞" if x > 0 else "−∞") if math.isinf(x) else f"{x:g}".replace("-", "−")
        dom = domain or ("(" if lo_open or math.isinf(lo) else "[") + f"{num(lo)}, {num(hi)}" + \
            (")" if math.isinf(hi) else "]")
        raise coded(ValueError(T("{what} must be finite and in {domain}; got {x:.6g}", what=what, domain=dom, x=v)),
                    "newton.bad_input")
    return v


def _vector(what, x):
    a = np.asarray(x, dtype=float)
    if a.shape != (3,) or not np.all(np.isfinite(a)):
        raise coded(ValueError(T("{what} must be three finite components", what=what)), "newton.bad_input")
    return a


def circular_speed(r, gm):
    """The speed of a circular orbit of radius r about a point mass, sqrt(GM/r) (m/s; the first cosmic velocity at
    the radius of the body)."""
    r = _value(T("the radius"), r, 0.0, lo_open=True)
    return math.sqrt(_value(T("the gravitational parameter GM"), gm, 0.0, lo_open=True) / r)


def escape_speed(r, gm):
    """The escape speed at the radius r, sqrt(2 GM/r) (m/s; the second cosmic velocity at the body's radius)."""
    r = _value(T("the radius"), r, 0.0, lo_open=True)
    return math.sqrt(2.0 * _value(T("the gravitational parameter GM"), gm, 0.0, lo_open=True) / r)


def kepler_period(a, gm, gm_body=0.0):
    """Kepler's third law for two point masses: the period (s) of a relative orbit of semi-major axis a (m),
    T = 2 pi sqrt(a^3 / (G M + G m)); ``gm`` the central body's GM, ``gm_body`` the orbiting body's own (0: a test
    body)."""
    a = _value(T("the semi-major axis"), a, 0.0, lo_open=True)
    mu = _value(T("the gravitational parameter GM"), gm, 0.0, lo_open=True) + \
        _value(T("the orbiting body's GM"), gm_body, 0.0)
    return 2.0 * math.pi * math.sqrt(a ** 3 / mu)


def kepler_semi_major_axis(period, gm, gm_body=0.0):
    """The inverse of ``kepler_period``: a = (G(M + m) T^2 / (4 pi^2))^(1/3) (m) for the period T (s)."""
    period = _value(T("the period"), period, 0.0, lo_open=True)
    mu = _value(T("the gravitational parameter GM"), gm, 0.0, lo_open=True) + \
        _value(T("the orbiting body's GM"), gm_body, 0.0)
    return (mu * (period / (2.0 * math.pi)) ** 2) ** (1.0 / 3.0)


def oblate_circular_period(r, gm, j2, radius, gm_body=0.0):
    """The period (s) of a circular orbit of radius r (m) in the equatorial plane of an oblate body whose potential is
    -GM/r [1 - J2 (R/r)^2 P2(sin(latitude))] (``radius`` R its reference radius, J2 its second zonal harmonic): on the
    equator its attraction is GM/r^2 (1 + 3/2 J2 (R/r)^2), so omega^2 r^3 = G(M + m)(1 + 3/2 J2 (R/r)^2) and T =
    2 pi/omega. Exact for this potential (J4 and the higher harmonics left out); to first order in J2 it is
    ``kepler_period`` times 1 - 3/4 J2 (R/r)^2. ``gm_body`` as in ``kepler_period`` (the orbiting body a point mass).
    For a nearly circular orbit of mean distance a it is the first-order effect of the flattening on the period
    (Jupiter's J2 on the Galilean moons: 0.032 % for Io; review R-a S11-6)."""
    r = _value(T("the radius"), r, 0.0, lo_open=True)
    R = _value(T("the body's radius"), radius, 0.0, lo_open=True)
    j2 = _value(T("the second zonal harmonic J₂"), j2, 0.0)
    q = 1.0 + 1.5 * j2 * (R / r) ** 2
    return kepler_period(r, gm, gm_body) / math.sqrt(q)


def launch_state(height, speed, *, radius, elevation_deg=0.0, azimuth_deg=90.0, latitude_deg=0.0, omega=0.0):
    """The inertial state of a launch from a point at rest on a sphere of ``radius`` (m) rotating at ``omega``
    (rad/s, about +z; 0: not rotating), at the ``height`` (m, >= 0) above its surface and the geocentric
    ``latitude_deg``, with the ground ``speed`` (m/s, >= 0) at ``elevation_deg`` above the local horizontal (-90..90)
    and ``azimuth_deg`` clockwise from north (90: east). The frame of the module's docstring (x through the launch
    meridian at t = 0). Returns dict(r, v, v_ground, v_frame, up, east, north: 3-vectors in m and m/s; speed: |v|).
    ``v = v_ground + v_frame`` with v_frame = Omega x r = omega (R + h) cos(latitude) east: exact."""
    R = _value(T("the body's radius"), radius, 0.0, lo_open=True)
    h = _value(T("the launch height"), height)
    if h < 0.0:
        raise coded(ValueError(T("the launch point lies {d:.6g} m below the surface (radius {R:.6g} m)", d=-h, R=R)),
                    "newton.below_surface")
    v0 = _value(T("the launch speed"), speed, 0.0)
    el = math.radians(_value(T("the elevation angle"), elevation_deg, -90.0, 90.0))
    az = math.radians(_value(T("the azimuth"), azimuth_deg))
    lat = math.radians(_value(T("the latitude"), latitude_deg, -90.0, 90.0))
    w = _value(T("the rotation rate"), omega)
    up = np.array([math.cos(lat), 0.0, math.sin(lat)])
    east = np.array([0.0, 1.0, 0.0])
    north = np.array([-math.sin(lat), 0.0, math.cos(lat)])
    r = (R + h) * up
    v_ground = v0 * (math.cos(el) * (math.sin(az) * east + math.cos(az) * north) + math.sin(el) * up)
    v_frame = w * (R + h) * math.cos(lat) * east
    v = v_ground + v_frame
    return {"r": r, "v": v, "v_ground": v_ground, "v_frame": v_frame, "up": up, "east": east, "north": north,
            "speed": float(math.sqrt(v @ v))}


def _stumpff(z):
    """Stumpff's functions C(z) = (1 - cos sqrt z)/z and S(z) = (sqrt z - sin sqrt z)/z^(3/2) (their hyperbolic forms
    for z < 0), by their series for |z| < 1 (no cancellation). Scalars or arrays."""
    z = np.asarray(z, dtype=float)
    c = np.empty_like(z)
    s = np.empty_like(z)
    small = np.abs(z) < 1.0
    if np.any(small):
        zs = z[small]
        cs = np.zeros_like(zs)
        ss = np.zeros_like(zs)
        term_c = np.full_like(zs, 0.5)        # z^k / (2k+2)!
        term_s = np.full_like(zs, 1.0 / 6.0)  # z^k / (2k+3)!
        for k in range(12):
            cs += term_c
            ss += term_s
            term_c = -term_c * zs / ((2 * k + 3) * (2 * k + 4))
            term_s = -term_s * zs / ((2 * k + 4) * (2 * k + 5))
        c[small], s[small] = cs, ss
    pos = (~small) & (z > 0)
    if np.any(pos):
        q = np.sqrt(z[pos])
        c[pos] = (1.0 - np.cos(q)) / z[pos]
        s[pos] = (q - np.sin(q)) / q ** 3
    neg = (~small) & (z < 0)
    if np.any(neg):
        q = np.sqrt(-z[neg])
        c[neg] = (np.cosh(q) - 1.0) / (-z[neg])
        s[neg] = (np.sinh(q) - q) / q ** 3
    return c, s


def _kepler_time(chi, r0, sigma0, alpha, mu):
    """The universal Kepler equation: the time (s) at the universal anomaly chi from a state (r0, sigma0 = r.v/sqrt
    mu)."""
    c, s = _stumpff(alpha * chi * chi)
    return (sigma0 * chi * chi * c + (1.0 - alpha * r0) * chi ** 3 * s + r0 * chi) / math.sqrt(mu)


def _anomaly(r, sigma, alpha):
    """The eccentric (alpha > 0) or hyperbolic (alpha < 0) anomaly of a state, without e: atan2(sigma sqrt(alpha),
    1 - alpha r) or atanh(sigma sqrt(-alpha) / (1 - alpha r))."""
    if alpha > 0:
        return math.atan2(sigma * math.sqrt(alpha), 1.0 - alpha * r)
    return math.atanh(sigma * math.sqrt(-alpha) / (1.0 - alpha * r))


def _rot_z(angle, x):
    """x (..., 3) turned by ``angle`` about +z."""
    ca, sa = np.cos(angle), np.sin(angle)
    x = np.asarray(x, float)
    out = np.empty(np.broadcast(x[..., 0], ca).shape + (3,))
    out[..., 0] = ca * x[..., 0] - sa * x[..., 1]
    out[..., 1] = sa * x[..., 0] + ca * x[..., 1]
    out[..., 2] = x[..., 2]
    return out


def _check_start(r, v, mu, R):
    """The start's refusals: below the surface; on the surface and moving into it at once (a radial speed < 0, or
    horizontal below the circular speed: the start is the apoapsis)."""
    rn = math.sqrt(r @ r)
    if rn < R * (1.0 - SURFACE_RTOL):
        raise coded(ValueError(T("the launch point lies {d:.6g} m below the surface (radius {R:.6g} m)", d=R - rn,
                                 R=R)), "newton.below_surface")
    vr = float(r @ v) / rn
    on_surface = rn <= R * (1.0 + SURFACE_RTOL)
    vt2 = max(float(v @ v) - vr * vr, 0.0)
    if on_surface and abs(vr) <= SURFACE_RTOL * math.sqrt(float(v @ v)):
        vr = 0.0  # a horizontal launch, its radial speed round-off
    if on_surface and (vr < 0.0 or (vr == 0.0 and vt2 < mu / rn)):
        raise coded(ValueError(T("a launch from the surface that goes into the ground at once (radial speed {vr:.6g} "
                                 "m/s; a horizontal launch needs at least the circular speed {vc:.6g} m/s): there is "
                                 "no flight", vr=vr, vc=math.sqrt(mu / rn))), "newton.no_flight")
    return rn, vr


def conic_flight(r, v, gm, radius, *, omega=0.0):
    """Where a body launched from the inertial state (r, v) (m, m/s; |r| >= radius) lands on a sphere of ``radius``
    whose field is -GM r/r^3 and which rotates at ``omega`` about +z (the ground frame coincides with the inertial one
    at t = 0), by the exact conic (the module's docstring). Returns a dict:

    * ``kind``: "lands", "orbit" (bound, its perigee at or above the surface) or "escape" (unbound, not landing);
    * the elements: ``energy`` (J/kg), ``h`` (m^2/s), ``e``, ``a`` (m; inf for a parabola, < 0 for a hyperbola),
      ``p`` (m), ``r_peri``, ``r_apo`` (m; inf when unbound), ``peri_height``, ``apo_height`` (above the surface),
      ``period`` (s; inf when unbound), ``v_inf`` (m/s at infinity; 0 when bound), ``inclination_deg`` (of the orbit's
      plane to the equator; nan for a radial launch);
    * when it lands (else None): ``time`` (s), ``angle`` (the arc around the body in the orbit's plane, rad, 0..2 pi),
      ``range_inertial`` (radius x angle, m), ``landing`` and ``velocity`` (inertial, at impact), ``impact_speed``,
      ``impact_angle`` (rad below the horizontal, inertial); in the ground frame ``landing_ground``,
      ``velocity_ground``, ``impact_speed_ground``, ``impact_angle_ground``, ``landing_lat_deg``,
      ``landing_lon_deg`` (from the launch meridian, -180..180), ``ground_arc`` (rad, the arc from the launch point's
      foot, <= pi), ``ground_range`` (radius x ground_arc, m), ``east_angle`` (the longitude gained eastward in the
      ground frame, rad, unwrapped over whole turns; only wrapped, -pi..pi, when the orbit's plane contains the axis;
      meaningless for a landing at a pole)."""
    mu = _value(T("the gravitational parameter GM"), gm, 0.0, lo_open=True)
    R = _value(T("the body's radius"), radius, 0.0, lo_open=True)
    w = _value(T("the rotation rate"), omega)
    r = _vector(T("the position"), r)
    v = _vector(T("the velocity"), v)
    rn, vr = _check_start(r, v, mu, R)
    hvec = np.cross(r, v)
    h = math.sqrt(hvec @ hvec)
    v2 = float(v @ v)
    E = 0.5 * v2 - mu / rn
    alpha = 2.0 / rn - v2 / mu
    # e from the eccentricity vector ((v^2 - mu/r) r - (r.v) v)/mu: sqrt(1 + 2 E h^2/mu^2) cancels near a circle
    # (a horizontal launch at the circular speed: e ~ 1e-5 was off by 1e-6, the perigee by metres)
    e = float(np.linalg.norm((v2 - mu / rn) * r - float(r @ v) * v)) / mu
    disc = mu * e
    r_peri = h * h / (mu + disc)
    r_apo = (math.inf if E >= 0 else h * h / (mu - disc) if e < 0.5 else (mu + disc) / (-2.0 * E))
    a = 1.0 / alpha if alpha != 0 else math.inf
    out = {"energy": E, "h": h, "e": e, "a": a, "p": h * h / mu, "r_peri": r_peri, "r_apo": r_apo,
           "peri_height": r_peri - R, "apo_height": r_apo - R,
           "period": 2.0 * math.pi * math.sqrt(a ** 3 / mu) if alpha > 0 else math.inf,
           "v_inf": math.sqrt(2.0 * E) if E > 0 else 0.0,
           "inclination_deg": math.degrees(math.acos(max(-1.0, min(1.0, hvec[2] / h)))) if h > 0 else math.nan}
    for k in ("time", "angle", "range_inertial", "landing", "velocity", "impact_speed", "impact_angle",
              "landing_ground", "velocity_ground", "impact_speed_ground", "impact_angle_ground", "landing_lat_deg",
              "landing_lon_deg", "ground_arc", "ground_range", "east_angle"):
        out[k] = None
    grazing = r_peri >= R * (1.0 - SURFACE_RTOL)
    lands = (not grazing) and (alpha > 0 or vr < 0.0)
    out["kind"] = "lands" if lands else ("orbit" if alpha > 0 else "escape")
    if not lands:
        return out
    # the state at r = R, falling. Its radial speed is written from the start's, v_r1^2 = v_r0^2 + (1/R - 1/r0) (2 mu -
    # h^2 (1/R + 1/r0)) with 1/R - 1/r0 = (r0 - R)/(R r0): the same number as 2E + 2 mu/R - h^2/R^2, without its
    # difference of two numbers of order v^2 at a grazing landing (there v_r1 << v; review R-a S11-2: at 1 m and
    # (1 - 1e-7) of the circular speed that difference lost the flight time to 4.5e-4 and the landing point by 3.9 km)
    vt1 = h / R
    v1sq = 2.0 * (E + mu / R)
    vr1sq = vr * vr + (rn - R) / (R * rn) * (2.0 * mu - h * h * (R + rn) / (R * rn))
    vr1 = -math.sqrt(max(vr1sq, 0.0))
    sq = math.sqrt(mu)
    sigma0, sigma1 = rn * vr / sq, R * vr1 / sq
    f0 = math.atan2(h * vr / mu, h * h / (mu * rn) - 1.0)
    f1 = math.atan2(h * vr1 / mu, h * h / (mu * R) - 1.0)
    angle = (f1 - f0) % (2.0 * math.pi)
    if alpha > 0:
        dE = (_anomaly(R, sigma1, alpha) - _anomaly(rn, sigma0, alpha)) % (2.0 * math.pi)
        chi = dE / math.sqrt(alpha)
    elif alpha < 0:
        chi = (_anomaly(R, sigma1, alpha) - _anomaly(rn, sigma0, alpha)) / math.sqrt(-alpha)
    else:
        chi = sigma1 - sigma0
    t = float(_kepler_time(chi, rn, sigma0, alpha, mu))
    rhat0 = r / rn
    if h > 0:
        hhat = hvec / h
        that0 = np.cross(hhat, rhat0)
        rhat1 = math.cos(angle) * rhat0 + math.sin(angle) * that0
        that1 = np.cross(hhat, rhat1)
    else:  # a radial launch comes back along its line
        rhat1, that1 = rhat0, np.zeros(3)
    r1 = R * rhat1
    v1 = vr1 * rhat1 + vt1 * that1
    # the ground frame: turned back by omega t; the frame's velocity Omega x r removed
    rg = _rot_z(-w * t, r1)
    vg = _rot_z(-w * t, v1 - w * np.array([-r1[1], r1[0], 0.0]))
    vgr = float(vg @ rg) / R
    vg_n = math.sqrt(vg @ vg)
    up0 = rhat0
    foot_arc = math.atan2(np.linalg.norm(np.cross(up0, rg / R)), float(up0 @ rg) / R)
    # the inertial longitude gained, unwrapped: monotonic along an orbit whose plane does not contain the axis, pi per
    # half revolution
    if h == 0:  # radial: back to the same inertial point
        dlon = 0.0
    elif abs(hvec[2]) <= 1e-12 * h:  # the plane contains the axis: the ground longitude only wrapped
        dlon = math.atan2(rg[1], rg[0]) + w * t
    else:
        sgn = 1.0 if hvec[2] > 0 else -1.0
        n_half = math.floor(angle / math.pi)
        rest = angle - n_half * math.pi
        u_a = (-1.0) ** n_half * rhat0
        u_b = math.cos(rest) * u_a + math.sin(rest) * np.cross(hhat, u_a)
        d = (math.atan2(u_b[1], u_b[0]) - math.atan2(u_a[1], u_a[0])) * sgn % (2.0 * math.pi)
        if d > math.pi + 1e-9:  # within half a revolution the longitude moves by at most pi
            d -= 2.0 * math.pi
        dlon = sgn * (n_half * math.pi + d)
    out.update({
        "time": t, "angle": angle, "range_inertial": R * angle, "landing": r1, "velocity": v1,
        "impact_speed": math.sqrt(max(v1sq, 0.0)), "impact_angle": math.atan2(-vr1, vt1),
        "landing_ground": rg, "velocity_ground": vg, "impact_speed_ground": vg_n,
        "impact_angle_ground": math.atan2(-vgr, math.sqrt(max(vg_n * vg_n - vgr * vgr, 0.0))),
        "landing_lat_deg": math.degrees(math.asin(max(-1.0, min(1.0, rg[2] / R)))),
        "landing_lon_deg": math.degrees(math.atan2(rg[1], rg[0])),
        "ground_arc": foot_arc, "ground_range": R * foot_arc,
        "east_angle": dlon - w * t,
    })
    return out


def launch(height, speed, *, gm, radius, elevation_deg=0.0, azimuth_deg=90.0, latitude_deg=0.0, omega=0.0):
    """Newton's cannon: ``launch_state`` (the ground speed plus Omega x r, exact) and ``conic_flight`` (where it
    lands, or its orbit) together; the result is ``conic_flight``'s with the launch under ``"launch"``."""
    st = launch_state(height, speed, radius=radius, elevation_deg=elevation_deg, azimuth_deg=azimuth_deg,
                      latitude_deg=latitude_deg, omega=omega)
    out = conic_flight(st["r"], st["v"], gm, radius, omega=omega)
    out["launch"] = st
    return out


def conic_states(r, v, gm, t):
    """The inertial states at the times ``t`` (s, >= 0; an array) of a body moving from (r, v) in the field
    -GM r/r^3 (3-vectors, m and m/s): the universal Kepler equation solved for chi (Newton's method safeguarded by
    bisection, dt/dchi = r/sqrt(mu) > 0) and Lagrange's f and g. Returns (positions (n, 3), velocities (n, 3)). It
    does not stop at a surface: a caller keeps the times before the landing (``conic_flight``'s ``time``)."""
    mu = _value(T("the gravitational parameter GM"), gm, 0.0, lo_open=True)
    r = _vector(T("the position"), r)
    v = _vector(T("the velocity"), v)
    t = np.atleast_1d(np.asarray(t, dtype=float))
    if t.ndim != 1 or not np.all(np.isfinite(t)) or np.any(t < 0):
        raise coded(ValueError(T("{what} must be finite and in {domain}; got {x:.6g}", what=T("the time"),
                                 domain="[0, ∞)", x=float(np.nanmin(t)) if t.size else math.nan)),
                    "newton.bad_input")
    rn = math.sqrt(r @ r)
    if rn == 0.0:
        raise coded(ValueError(T("{what} must be three finite components", what=T("the position"))),
                    "newton.bad_input")
    sq = math.sqrt(mu)
    sigma0 = float(r @ v) / sq
    alpha = 2.0 / rn - float(v @ v) / mu

    def F(chi):
        return _kepler_time(chi, rn, sigma0, alpha, mu) - t

    def radius_at(chi):
        c, s = _stumpff(alpha * chi * chi)
        return chi * chi * c + sigma0 * chi * (1.0 - alpha * chi * chi * s) + rn * (1.0 - alpha * chi * chi * c)

    lo = np.zeros_like(t)
    hi = np.maximum(sq * t / rn, 1e-30)
    for _ in range(200):  # grow the bracket until F(hi) >= 0
        bad = F(hi) < 0
        if not np.any(bad):
            break
        lo = np.where(bad, hi, lo)
        hi = np.where(bad, 2.0 * hi, hi)
    chi = 0.5 * (lo + hi)
    for _ in range(200):
        f = F(chi)
        lo = np.where(f < 0, chi, lo)
        hi = np.where(f > 0, chi, hi)
        step = f * sq / np.maximum(radius_at(chi), 1e-300)
        new = chi - step
        outside = ~((new > lo) & (new < hi))
        new = np.where(outside, 0.5 * (lo + hi), new)
        done = np.abs(new - chi) <= 1e-15 * np.maximum(np.abs(new), 1e-300) + 1e-300
        chi = new
        if np.all(done | (hi - lo <= 4e-16 * np.abs(hi))):
            break
    z = alpha * chi * chi
    c, s = _stumpff(z)
    f_ = 1.0 - chi * chi / rn * c
    g_ = t - chi ** 3 * s / sq
    pos = f_[:, None] * r + g_[:, None] * v
    rr = np.sqrt(np.einsum("ij,ij->i", pos, pos))
    fdot = sq / (rr * rn) * (alpha * chi ** 3 * s - chi)
    gdot = 1.0 - chi * chi / rr * c
    vel = fdot[:, None] * r + gdot[:, None] * v
    return pos, vel


def ground_frame(positions, t, omega, velocities=None):
    """Inertial positions (n, 3) at the times t (n,) in the ground frame that turns at ``omega`` about +z and coincides
    with the inertial one at t = 0: R_z(-omega t) x; with ``velocities`` also R_z(-omega t)(u - Omega x x). Returns the
    positions, or (positions, velocities)."""
    w = _value(T("the rotation rate"), omega)
    x = np.asarray(positions, dtype=float)
    t = np.asarray(t, dtype=float)
    g = _rot_z(-w * t, x)
    if velocities is None:
        return g
    u = np.asarray(velocities, dtype=float)
    frame = np.stack([-w * x[..., 1], w * x[..., 0], np.zeros_like(x[..., 0])], axis=-1)
    return g, _rot_z(-w * t, u - frame)


def integrate_launch(height, speed, *, gm, radius, elevation_deg=0.0, azimuth_deg=90.0, latitude_deg=0.0, omega=0.0,
                     t_end=None, n_out=2001, rtol=1e-12, stop_radius=None):
    """The second method for ``launch``: DOP853 (relative tolerance ``rtol``) in the GROUND frame, which turns at
    ``omega`` about +z, with the field -GM r/r^3 and the Coriolis and centrifugal accelerations -2 Omega x v - Omega x
    (Omega x r), from the ground velocity (the frame change of ``launch_state`` is not used), stopped when the body
    falls to r = ``stop_radius`` (an event; by default the body's radius). A caller that checks an orbit whose perigee
    lies on the surface (a grazing orbit, e.g. a horizontal launch from the ground at or above the circular speed)
    passes a stopping radius below the surface by the integration's own resolution: the integrated path's error alone
    would otherwise take it below the surface there and end it (review R-a S11-3). ``t_end`` (s): by default 1.01 of
    the orbit's period when bound (a landing comes within one), else 50 r0/|v| of the inertial launch. Returns dict(t,
    ground: (n, 3) positions, ground_v (n, 3), inertial: (n, 3) positions turned by +omega t, status "landed" or
    "running", landing: None or dict(time, position, velocity (ground frame), lat_deg, lon_deg, impact_speed_ground,
    impact_angle_ground, east_angle (the ground longitude gained, unwrapped along a fine sampling of the dense
    output))). A landing's time is conditioned by the radial speed there: a position error dr of the integration moves
    it by dr/|v_r|, which a grazing landing (|v_r| << v) makes large."""
    mu = _value(T("the gravitational parameter GM"), gm, 0.0, lo_open=True)
    st = launch_state(height, speed, radius=radius, elevation_deg=elevation_deg, azimuth_deg=azimuth_deg,
                      latitude_deg=latitude_deg, omega=omega)
    R = float(radius)
    R_stop = R if stop_radius is None else _value(T("the stopping radius"), stop_radius, 0.0, R, lo_open=True)
    w = float(omega)
    _check_start(st["r"], st["v"], mu, R)
    r0 = math.sqrt(st["r"] @ st["r"])
    if t_end is None:
        v2 = float(st["v"] @ st["v"])
        alpha = 2.0 / r0 - v2 / mu
        t_end = 1.01 * 2.0 * math.pi * math.sqrt(alpha ** -3 / mu) if alpha > 0 else 50.0 * r0 / math.sqrt(v2)
    t_end = _value(T("the time"), t_end, 0.0, lo_open=True)
    n_out = int(_value(T("the number of samples"), n_out, 2.0))

    def rhs(_t, y):
        x, yy, z, vx, vy, vz = y
        rr = math.sqrt(x * x + yy * yy + z * z)
        k = -mu / rr ** 3
        return [vx, vy, vz, k * x + 2.0 * w * vy + w * w * x, k * yy - 2.0 * w * vx + w * w * yy, k * z]

    def hit(_t, y):
        return math.sqrt(y[0] * y[0] + y[1] * y[1] + y[2] * y[2]) - R_stop
    hit.terminal = True
    hit.direction = -1

    y0 = np.concatenate([st["r"], st["v_ground"]])
    sol = integrate.solve_ivp(rhs, (0.0, t_end), y0, method="DOP853", rtol=rtol,
                              atol=np.array([rtol * r0] * 3 + [rtol * max(1.0, st["speed"])] * 3),
                              dense_output=True, events=hit)
    landed = sol.t_events[0].size > 0
    t_stop = float(sol.t_events[0][0]) if landed else float(sol.t[-1])
    tt = np.linspace(0.0, t_stop, n_out)
    Y = sol.sol(tt)
    ground = Y[:3].T.copy()
    ground_v = Y[3:].T.copy()
    out = {"t": tt, "ground": ground, "ground_v": ground_v, "inertial": _rot_z(w * tt, ground),
           "status": "landed" if landed else "running", "landing": None}
    if landed:
        yl = sol.y_events[0][0]
        pos, vel = yl[:3], yl[3:]
        rl = math.sqrt(pos @ pos)
        vrad = float(pos @ vel) / rl
        sp = math.sqrt(vel @ vel)
        fine = sol.sol(np.linspace(0.0, t_stop, max(20 * len(sol.t), 20001)))
        lon = np.unwrap(np.arctan2(fine[1], fine[0]))
        out["landing"] = {"time": t_stop, "position": pos, "velocity": vel,
                          "lat_deg": math.degrees(math.asin(max(-1.0, min(1.0, pos[2] / rl)))),
                          "lon_deg": math.degrees(math.atan2(pos[1], pos[0])),
                          "impact_speed_ground": sp,
                          "impact_angle_ground": math.atan2(-vrad, math.sqrt(max(sp * sp - vrad * vrad, 0.0))),
                          "east_angle": float(lon[-1] - lon[0])}
    return out
