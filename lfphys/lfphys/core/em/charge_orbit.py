# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The path of a point charge in given static fields (AB3 design S30 §4.3, step E-LOR), SI units: the beam of a
fine-beam tube, a charge between plates, a charge in a magnet's stray field.

**Equations.** With u = γv (m/s; γ = √(1 + u²/c²), v = u/γ) and the laboratory time t

    dr/dt = u/γ,     du/dt = (q/m) [E(r) + (u/γ) × B(r)]

(Jackson, Classical Electrodynamics, 3rd ed., §12.1: dp/dt = q(E + v × B), p = m u), relativistic at any speed. ``B``
and ``E`` are callables of positions shaped (..., 3) in m that return T and V/m of the same shape; they do not depend on
time. The charge feels them and does not change them.

**The integrator** is scipy's DOP853 (order 8 with a dense output of order 7), stepped here so that every accepted
step is searched for events: a surface's signed distance is sampled at ``SAMPLES`` points of the dense output of each
step, every sign change is located by Brent's method, and an extremum of the distance between two samples of the same
sign is refined first, so that two crossings between samples (a grazing pass) are found too. A surface the charge
starts on (to 10⁻⁹ of the path's scale) is no event while the path leaves it, except where it cannot leave: into a
coil's winding (refused, as a start inside it) and out through a terminal sphere, the bulb's wall, where the path ends at
t = 0. The error control is relative (``rtol``) to the coordinates and speeds plus the same fraction of the path's scale
(the gyroradius at the start, or the straight path if that is shorter) and of the starting speed.

**What is not in it**: radiation (a 300 eV electron in 1.2 mT loses about 2·10⁻¹⁴ of its energy per turn by Larmor's
formula, ``lfphys.core.em.charges``), collisions with a gas, the charges' own field (space charge), fields that change
in time. A field confined to a small region can be stepped over: ``max_step`` bounds the step (default ``t_end``/50).

**Second methods** (tests): ``lfphys.core.spin_transport.charge_motion`` (the matrix exponential in proper time) in
uniform magnetic, electric and crossed fields; |u| constant in a purely magnetic field; the canonical angular momentum
(x p_y − y p_x) + q ρ A_φ in the field of circular coils (``lfphys.core.em.induction.loop_A``); γmc² + qφ in an
electric field.

Design: lfphys/sources/explore_AB3_2026-12-25_design.md, S30 §4.3, §6.5; its prototype: s30_beam.py in
lfphys/sources/explore_AB3_2026-12-25/.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
from scipy import constants as sc
from scipy.integrate import DOP853, OdeSolution
from scipy.optimize import brentq, minimize_scalar

from lfphys.codes import coded
from lfphys.i18n import T

ABOUT = {
    "layer": "core", "kind": "numerical solution",
    "title": T("The path of a charge in given static electric and magnetic fields (relativistic)"),
    "statement": T("The Lorentz force dp/dt = q(E + v × B) with p = γmv, integrated in the laboratory's time by an "
                   "adaptive Runge–Kutta method of order 8 with dense output, in fields given as functions of the "
                   "position; the starting speed from an accelerating voltage; the crossings of planes, spheres and "
                   "coil windings located on the dense output (grazing passes included)."),
    "validity": T("one point charge in static fields given from outside: no radiation, no collisions, no space "
                  "charge, no time-dependent fields; a field confined to a region smaller than the step can be "
                  "missed (the step's limit is a parameter)"),
    "basis": ["Jackson, Classical Electrodynamics, 3rd ed. (1999), §12.1–12.3 (named, not read)",
              "Hairer, Nørsett & Wanner, Solving Ordinary Differential Equations I (DOP853, in scipy.integrate)"],
    "conflicts": [],
}

C = sc.c
SAMPLES = 9            # points of the dense output per step at which the events' distances are looked at
MAX_STEPS = 100_000    # accepted steps after which a run is refused


def _bad(msg, **kw):
    return coded(ValueError(msg), "charge_orbit.bad_input", **kw)


def _direction(d):
    if d not in (-1, 0, 1):
        raise _bad(T("a surface's direction is −1, 0 or 1"))


def _vec3(x, what):
    a = np.asarray(x, float)
    if a.shape != (3,) or not np.all(np.isfinite(a)):
        raise _bad(T("{what} must be three finite numbers", what=what))
    return a


# ------------------------------------------------------------------------------------------------------------------
# surfaces a path can meet

@dataclass(frozen=True)
class Plane:
    """The plane through ``point`` with the normal ``normal`` (any length). ``direction``: +1 counts crossings along
    the normal, −1 against it, 0 both; ``terminal``: the path ends there."""
    point: tuple
    normal: tuple
    direction: int = 0
    terminal: bool = False
    name: str = "plane"

    def __post_init__(self):
        n = _vec3(self.normal, T("a plane's normal"))
        _vec3(self.point, T("a plane's point"))
        _direction(self.direction)
        if not np.linalg.norm(n) > 0:
            raise _bad(T("a plane's normal must not be zero"))

    def distance(self, r):
        n = np.asarray(self.normal, float)
        return (np.asarray(r, float) - np.asarray(self.point, float)) @ (n / np.linalg.norm(n))


@dataclass(frozen=True)
class Sphere:
    """The sphere of ``radius`` round ``centre`` (a tube's bulb). ``direction``: +1 leaving, −1 entering, 0 both. A path that
    starts on a terminal sphere and goes out (``direction`` −1: in) ends there at t = 0."""
    centre: tuple
    radius: float
    direction: int = 0
    terminal: bool = True
    name: str = "sphere"

    def __post_init__(self):
        _vec3(self.centre, T("a sphere's centre"))
        _direction(self.direction)
        if not (math.isfinite(self.radius) and self.radius > 0):
            raise _bad(T("a sphere's radius must be > 0"))

    def distance(self, r):
        return np.linalg.norm(np.asarray(r, float) - np.asarray(self.centre, float), axis=-1) - self.radius


@dataclass(frozen=True)
class Winding:
    """A coil's winding as a solid body: the ring between the radii ``r_in`` and ``r_out``, ``width`` long along
    ``axis``, centred at ``centre``. A path cannot start inside it, nor on its surface going in
    (``charge_orbit.start_inside``)."""
    centre: tuple
    axis: tuple
    r_in: float
    r_out: float
    width: float
    direction: int = -1
    terminal: bool = True
    name: str = "winding"
    solid: bool = field(default=True, init=False)

    def __post_init__(self):
        _vec3(self.centre, T("a winding's centre"))
        _direction(self.direction)
        if not np.linalg.norm(_vec3(self.axis, T("a winding's axis"))) > 0:
            raise _bad(T("a winding's axis must not be zero"))
        if not (0 <= self.r_in < self.r_out and self.width > 0 and math.isfinite(self.r_out + self.width)):
            raise _bad(T("a winding needs 0 ≤ inner radius < outer radius and a width > 0"))

    def distance(self, r):
        a = np.asarray(self.axis, float) / np.linalg.norm(self.axis)
        d = np.asarray(r, float) - np.asarray(self.centre, float)
        z = d @ a
        rho = np.linalg.norm(d - np.multiply.outer(z, a), axis=-1)
        return np.maximum(np.abs(rho - 0.5 * (self.r_in + self.r_out)) - 0.5 * (self.r_out - self.r_in),
                          np.abs(z) - 0.5 * self.width)


@dataclass(frozen=True)
class Crossing:
    """One surface met: its ``name``, the time ``t`` (s), the place ``r`` (m), u = γv there (m/s) and the ``sense``
    (+1: the signed distance grew)."""
    name: str
    t: float
    r: np.ndarray
    u: np.ndarray
    sense: int


@dataclass
class Orbit:
    """A path: the accepted steps' times ``t`` (n,), positions ``r`` (n, 3) and u = γv (n, 3); ``events`` in the order
    of time; ``stopped``: the terminal surface's name, or None when ``t_end`` was reached. ``at(t)``: (r, u) at any
    times of the run, from the dense output."""
    t: np.ndarray
    r: np.ndarray
    u: np.ndarray
    events: list
    stopped: str | None
    dense: OdeSolution
    nfev: int

    def at(self, t):
        t = np.asarray(t, float)
        if np.any(t < self.t[0]) or np.any(t > self.t[-1]):
            raise _bad(T("a time outside the run"))
        y = np.moveaxis(self.dense(t), 0, -1)
        return y[..., :3], y[..., 3:]

    def named(self, name):
        """The crossings of the surface ``name``."""
        return [e for e in self.events if e.name == name]


# ------------------------------------------------------------------------------------------------------------------

def gamma(u):
    """γ = √(1 + u²/c²) of u = γv (..., 3)."""
    u = np.asarray(u, float)
    return np.sqrt(1.0 + np.sum(u * u, axis=-1) / C ** 2)


def velocity(u):
    """v = u/γ (m/s)."""
    u = np.asarray(u, float)
    return u / gamma(u)[..., None]


def _check_charge(q, m):
    if not (math.isfinite(q) and q != 0.0):
        raise _bad(T("the charge must be a finite number other than 0"))
    if not (math.isfinite(m) and m > 0.0):
        raise _bad(T("the mass must be > 0"))


def kinetic_start(q: float, m: float, U: float, direction) -> np.ndarray:
    """u₀ = γv (m/s) along ``direction`` of a charge ``q`` (C) of mass ``m`` (kg) that has fallen from rest through the
    accelerating voltage ``U`` > 0 (V): with k = |q|U/(mc²) = γ − 1, |u₀| = c√(k(k + 2)) (no cancellation at small k:
    the classical √(2|q|U/m) for k → 0). Refuses U ≤ 0."""
    _check_charge(q, m)
    if not (math.isfinite(U) and U > 0.0):
        raise _bad(T("the accelerating voltage must be > 0 (it is {U:.4g} V)", U=float(U)))
    d = _vec3(direction, T("a direction"))
    n = np.linalg.norm(d)
    if not n > 0:
        raise _bad(T("a direction must not be zero"))
    k = abs(q) * U / (m * C * C)
    return C * math.sqrt(k * (k + 2.0)) * d / n


def gyration(q: float, m: float, u_perp: float, B: float) -> tuple[float, float]:
    """(radius m u⊥/(|q|B), period 2πγm/(|q|B)) of the circle in a uniform field ``B`` (T) for u⊥ = γv⊥ (m/s) and no
    velocity along the field."""
    _check_charge(q, m)
    if not (B > 0.0 and u_perp >= 0.0):
        raise _bad(T("a gyration needs B > 0 and a speed ≥ 0"))
    w = abs(q) * B / m
    return u_perp / w, 2.0 * math.pi * math.sqrt(1.0 + (u_perp / C) ** 2) / w


def _field(f, r, what):
    v = np.asarray(f(r), float)
    if v.shape != (3,) or not np.all(np.isfinite(v)):
        raise coded(ValueError(T("{what} has no finite value at ({x:.4g}, {y:.4g}, {z:.4g}) m", what=what,
                                 x=float(r[0]), y=float(r[1]), z=float(r[2]))), "charge_orbit.field")
    return v


def _departure(ev, den, a, b, tiny):
    """A path that is on the surface ``ev`` at a: (the first moment of the step [a, b] at which it is more than ``tiny`` off
    it, the side: the sign of the distance), looked for at times that double; None: it stays on it for the whole step."""
    for t in a + (b - a) * 2.0 ** np.arange(-40, 1):
        d = float(ev.distance(den(t)[:3]))
        if abs(d) > tiny:
            return float(t), int(np.sign(d))
    return None


def _crossings(ev, den, a, b):
    """The crossings of the surface ``ev`` in [a, b], a step or a part of it, with the dense output ``den``."""
    ts = np.linspace(a, b, SAMPLES)
    P = den(ts)[:3].T
    g = np.array(ev.distance(P), float)

    def dist(t):
        return float(ev.distance(den(t)[:3]))

    # an extremum of the distance next to a sample, near enough for the path to reach the surface: look there too
    reach = 2.0 * float(np.max(np.linalg.norm(np.diff(P, axis=0), axis=1)))
    knots = [(t, v) for t, v in zip(ts, g)]
    for i in range(SAMPLES):
        lo, hi = max(i - 1, 0), min(i + 1, SAMPLES - 1)
        s = np.sign(g[i])
        if s == 0.0 or abs(g[i]) > reach or np.any(s * g[lo:hi + 1] < abs(g[i])):
            continue
        m = minimize_scalar(lambda t: s * dist(t), bounds=(ts[lo], ts[hi]), method="bounded",
                            options={"xatol": 1e-9 * (b - a)})
        if m.fun < 0.0:
            knots.append((float(m.x), s * float(m.fun)))
    knots.sort(key=lambda p: p[0])
    out = []
    for (t0, g0), (t1, g1) in zip(knots, knots[1:]):
        if g0 < 0.0 <= g1:
            sense = 1
        elif g0 > 0.0 >= g1:
            sense = -1
        else:
            continue
        if ev.direction and ev.direction != sense:
            continue
        t = t1 if g1 == 0.0 else brentq(dist, t0, t1, xtol=1e-15 * max(abs(t1), b - a), rtol=8.9e-16)
        y = den(t)
        out.append(Crossing(ev.name, float(t), y[:3].copy(), y[3:].copy(), sense))
    return out


def _cross(a, b):
    return np.array([a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]])


def trace(q: float, m: float, r0, u0, B, E=None, *, t_end: float, events=(), rtol: float = 1e-11,
          max_step: float | None = None, max_steps: int = MAX_STEPS) -> Orbit:
    """The path of a charge ``q`` (C), mass ``m`` (kg), from ``r0`` (m) with u₀ = γv (``kinetic_start``) in the static
    fields ``B(r)`` (T) and ``E(r)`` (V/m; None: none; ``B`` may be None too), to ``t_end`` (s) or the first terminal
    event.

    ``events``: surfaces (``Plane``, ``Sphere``, ``Winding``). ``max_step`` (s): the largest step, default ``t_end``/50
    (smaller where a field is confined to a short stretch of the path).

    Refuses (``charge_orbit.*``) a zero charge, a mass ≤ 0, a start inside a ``Winding`` or on its surface going in, a field
    without a finite value on the way and a run of more than ``max_steps`` steps; a refusal of the field's own source passes
    through (an integrator's trial point can lie one step beyond a terminal surface: a tabulated field must cover
    it)."""
    _check_charge(q, m)
    r0, u0 = _vec3(r0, T("the starting point")), _vec3(u0, T("the starting speed"))
    if not (math.isfinite(t_end) and t_end > 0.0):
        raise _bad(T("the run's duration must be > 0"))
    if not 1e-13 <= rtol <= 1e-3:
        raise _bad(T("the relative tolerance must lie between 1e-13 and 1e-3"))
    if max_step is not None and not max_step > 0.0:
        raise _bad(T("the largest step must be > 0"))
    events = tuple(events)
    qm = q / m

    def inside(ev):
        return coded(ValueError(T("the path starts inside the body {name}", name=ev.name)), "charge_orbit.start_inside")

    # deep inside a body: before the field is asked there (its surface: below, with the path's scale)
    straight = float(np.linalg.norm(velocity(u0))) * t_end
    for ev in events:
        if getattr(ev, "solid", False) and ev.distance(r0) < -1e-9 * straight:
            raise inside(ev)

    def rhs(t, y):
        u = y[3:]
        v = u / math.sqrt(1.0 + float(u @ u) / (C * C))
        a = np.zeros(3)
        if B is not None:
            a += _cross(v, _field(B, y[:3], T("the magnetic field")))
        if E is not None:
            a += _field(E, y[:3], T("the electric field"))
        return np.concatenate([v, qm * a])

    # scales of the absolute tolerance: the speed (or what the electric field gives it) and the path
    y0 = np.concatenate([r0, u0])
    d0 = rhs(0.0, y0)
    un, acc = float(np.linalg.norm(u0)), float(np.linalg.norm(d0[3:]))
    us = max(un, acc * t_end if un == 0.0 else 0.0) or 1.0
    vs = us / math.sqrt(1.0 + (us / C) ** 2)
    ls = vs * t_end
    if acc > 0.0 and un > 0.0:
        ls = min(ls, vs * un / acc)
    atol = rtol * np.array([ls] * 3 + [us] * 3)
    h_max = t_end / 50.0 if max_step is None else float(max_step)

    solver = DOP853(rhs, 0.0, y0, t_end, rtol=rtol, atol=atol, max_step=h_max)
    ts, ys, dens, found = [0.0], [y0], [], []
    tiny = 1e-9 * ls                          # a start closer to a surface than this is on it
    start = [float(ev.distance(r0)) for ev in events]
    for ev, d in zip(events, start):
        if getattr(ev, "solid", False) and d < -tiny:
            raise inside(ev)
    on = [abs(d) <= tiny for d in start]      # until the path has left it
    stopped = None
    while solver.status == "running":
        if len(dens) >= max_steps:
            raise coded(ValueError(T("the path was not finished after {n:d} steps (it reached {t:.4g} s of {t_end:.4g} "
                                     "s)", n=int(max_steps), t=float(solver.t), t_end=float(t_end))),
                        "charge_orbit.max_steps")
        solver.step()
        if solver.status == "failed":
            raise coded(ValueError(T("the path's integration stopped at {t:.4g} s: the step became too small",
                                     t=float(solver.t))), "charge_orbit.field")
        den = solver.dense_output()
        a, b = float(solver.t_old), float(solver.t)
        got = []
        for k, ev in enumerate(events):
            t = a
            if on[k]:
                left = _departure(ev, den, a, b, tiny)
                if left is None:
                    continue
                on[k] = False
                t, side = left
                if getattr(ev, "solid", False) and side < 0:
                    raise inside(ev)
                if isinstance(ev, Sphere) and ev.terminal and side == (ev.direction or 1):
                    y = den(a)
                    got.append((Crossing(ev.name, a, y[:3].copy(), y[3:].copy(), side), ev))
                    continue
            got += [(e, ev) for e in _crossings(ev, den, t, b)]
        cut = None
        for e, ev in sorted(got, key=lambda p: p[0].t):
            found.append(e)
            if ev.terminal:
                stopped, cut = ev.name, e
                break
        dens.append(den)
        if stopped is not None:
            ts.append(cut.t)
            ys.append(np.concatenate([cut.r, cut.u]))
            break
        ts.append(b)
        ys.append(solver.y.copy())
    Y = np.array(ys)
    tt = np.array(ts)
    brk = tt.copy()
    if stopped is not None:
        brk[-1] = dens[-1].t                    # the interpolant's own end; at() is limited to the stop
    return Orbit(tt, Y[:, :3], Y[:, 3:], found, stopped, OdeSolution(brk, dens), solver.nfev)
