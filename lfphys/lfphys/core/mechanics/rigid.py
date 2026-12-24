# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Rigid bodies of the school bench with dry friction: a lever on a pivot, ropes over pulleys, a block or a cart on an
incline pulled through a spring (AB4 design ``lfphys/sources/explore_AB4_2026-12-19_design.md`` §4.1 second bullet,
step E-RIG; the sources and checks: ``lfphys/sources/rigid_2026-12-23.md``).

Everything is planar, in the vertical plane of the bench: the coordinates (x, y) with y upwards (this module's own
2-D frame), angles counter-clockwise, g = ``particle.G_STANDARD`` unless given.

**Dry friction** (``Friction``) is Coulomb's (Amontons–Coulomb): a contact at rest holds while the tangential force
it must carry is at most mu_s N, and a sliding contact carries mu_k N against its sliding, 0 <= mu_k <= mu_s, the
coefficients a pair of surfaces' declared values (a band of a handbook, not a law of nature: stated). Equilibrium is
therefore a band, not a point, and a motion stops where the static band holds it.

**A pivot** (``Pivot``): a pin of radius r turning in a bearing. Its friction torque is the reaction's magnitude |R|
times the radius of the friction circle rho, plus a constant ``threshold`` (a ball bearing's starting torque as a
maker prints it): tau_f = tau_0 + rho |R|. A pin with clearance touching its hole along one line (``contact`` "line")
carries the reaction at the friction angle phi = atan(mu) to the normal, so rho = r sin(phi) = r mu / sqrt(1 + mu^2)
(exact for that contact); a run-in bearing with the pressure p ~ cos(theta) over a half circle (``contact`` "worn")
has rho = (4/pi) r mu / sqrt(1 + mu^2) (its normal resultant p_0 r pi/2, its friction resultant mu p_0 r pi/2 at
right angles to it and the friction's moment 2 mu p_0 r^2); a fitted pin with a uniform pressure over the half circle
(``contact`` "fitted") has rho = (pi/2) r mu / sqrt(1 + mu^2) (normal resultant 2 p r, friction resultant 2 mu p r,
moment pi mu p r^2). These are three idealisations of the contact, not bounds of a real pin: a pin pressed in with
interference carries a torque that does not depend on the load as well (the ``threshold``), so the upper end of a real
pin's band is an assumption of the set-up (a world states it). mu_s holds a body at rest, mu_k acts while it turns.

**The lever** (``Bar``, ``Weight``, ``Pull``, ``Lever``): a rigid bar on a fixed horizontal axis, its own mass and
centre of mass anywhere (``Bar.com`` in the bar's frame: along it and across it, from the pivot; a centre below the
pivot makes a stable lever, on it a neutral one), its moment of inertia; loads hanging from holes (a weight's line
of action is the vertical through its hole at every angle) and pulls of fixed magnitude and direction in the room (a
hand with a dynamometer) at points of the bar. Statics: the moment tau(theta) = sum of r x F about the pivot, the
reaction R = -sum F, the bar at rest while |tau| <= tau_0 + rho_s |R| (``Lever.at_rest``); the band of a load's arm or
of a pull's force over which a lever stays at rest at an angle (``Lever.band``: the roots of |tau(p)| = tau_f(p) on
either side of the frictionless balance, by Brent's method). For loads hung vertically the band of the second load's
arm is, in closed form, x* +- (tau_0 + rho_s W_total) / (W_2 cos theta) (the tests). Dynamics (``Lever.release``):
I_p theta'' = tau(theta) - s (tau_0 + rho_k |R|), s the sign of theta', with the reaction from the bodies'
accelerations, R = sum m_j a_j - sum F_j (a fixed point in theta'', contracting since rho m |r| << I_p, iterated to
round-off), the hung weights as point masses fixed at their holes (their own swing on the thread not followed:
stated); DOP853 with events: the bar stops where theta' = 0 and the static band holds it (so the bar of LD's sheet
«will not be completely regained» its horizontal position), or turns back; the end stops of the bar (``stops``, given
by the caller: without them the bar turns freely through any angle, e.g. over the top from an unstable equilibrium);
at a stop the bar comes to rest and its kinetic energy is lost in the impact (an inelastic stop, stated). The ledger:
the kinetic energy, the potential energy of the masses, the pulls' work, the pivot's heat int tau_f |theta'| dt
carried in the state and the energy lost at a stop, E_k + E_p - W_pull + Q + E_impact = E_0 a running check.

**Pulleys and ropes** (``Sheave``, ``Tackle``, ``Atwood``): a sheave of radius R, mass m and moment of inertia I (a
uniform disc m R^2 / 2 unless given) on a ``Pivot``; a rope inextensible, massless and perfectly flexible (no bending
stiffness: stated), not slipping on the sheave. For the rope moving over the sheave from its «in» side to its «out»
side (``sense`` +1) the moment balance about the axle is

    (T_out - T_in) R - sense (tau_0 + rho |A|) = I a_rope / R,

A = m a_axle - T_in e_in - T_out e_out - m g the force of the axle on the sheave (e the unit vectors along the two
rope segments, pointing away from the sheave), so the bearing carries the ropes' pull and the sheave's own weight;
solved for T_out exactly by Brent's method (``Sheave.tension_out``; the residual's slope is at least R - rho > 0).
``Tackle``: one rope from a dead end over moving and fixed sheaves taken in turn (m1, f1, m2, f2, ...), every segment
vertical but the last one pulled: a fixed pulley alone (the load on the rope's end, the pull at an angle from the
vertical), a movable pulley (the dead end above, the pull upwards), the movable pulley with a fixed one, block and
tackle n + n (2n segments hold the movable block); the pull needed to lift the load slowly (mu_k), the band of pulls
that hold it at rest (mu_s), the efficiency W_load / (n F) (the useful work lifts the load only: the movable block's
own weight is lifted too, and costs), each sheave's bearing load and friction heat. A rope travels over the j-th
sheave (counted from the dead end, from 0) by (j + 1) h relative to its axle when the load rises by h, so the hand's
work n F h = W_load h + W_block h + sum tau_f,j (j + 1) h / R_j: the energy ledger, which the force balance satisfies
exactly (a check: the tests). ``Atwood``: two bodies on a rope over one fixed sheave, the acceleration from the same
moment balance with I a / R (whether it starts at all from the static band), the tensions, the ledger of a fall.

**The incline and the spring pull** (``Block``, ``Incline``, ``Slide``): a block (or a cart) on a plane at the angle
alpha, its normal force N = m g cos(alpha), Coulomb friction (a cart's rolling resistance C_rr N as a friction of the
same form, mu_s = mu_k = C_rr, and its wheels' equivalent mass as extra inertia: stated); the steady pull at an angle
beta above the plane, F = W (sin alpha + mu cos alpha) / (cos beta + mu sin beta), and the incline's efficiency W sin
alpha / (F cos beta) (= sin alpha / (sin alpha + mu cos alpha) along the plane), to start (mu_s) or to drag (mu_k), and
the least pull that holds the block (None where no pull along beta does it). ``Incline.drag``: the block pulled up the
plane through a spring (stiffness k, a dynamometer's: massless, its moving parts riding with the block: their inertia
``moving_mass`` m_i along the plane, the weight of ``moving_weight`` m_w along the spring's axis loading the spring,
the rest of their weight carried by the hand; they stay on the block while the thread is slack, stated) whose far end
the hand moves parallel to the board at a constant speed V from t = 0, the spring along the board or at ``pull_angle``
beta above it (held at that angle; its change over the slide neglected); a thread that goes slack (extension < 0) pulls
with zero force. The motion is event-driven (``Slide``'s docstring gives the equations): at rest the block sticks until
the force along the plane leaves the static band [-mu_s N, mu_s N] (to a relative 10^-12: a block set at the edge of
its band, as the default start on a plane where it slides by itself, is not moved by round-off; the stick phase in
closed form), sliding by DOP853 until x' = 0 (an event), then sticks or slides on (in either direction); a slanted pull
that would lift the block off the plane ends the run with the event "lift". At beta = 0 the slip is M x'' = k u^+ -
W_t - s mu_k N, W_t = (m + m_w) g sin(alpha). So the dynamometer's reading jumps at the start (static friction) and
wavers (stick-slip). The closed form of the stick-slip cycle along the board (``stick_slip_cycle``; the reference of
the tests): with Delta = (mu_s - mu_k) N / k and omega = sqrt(k / M), the slip lasts (pi + 2 atan(V / (omega Delta)))
/ omega and the stick 2 Delta / V; the spring's force starts the slip at W_t + mu_s N, swings harmonically about W_t +
mu_k N with the amplitude k A, A = sqrt(Delta^2 + V^2 / omega^2), so its peak lies k (A - Delta) above the slip's start
(the hand still stretches the spring while the block gets going) and k A above W_t + mu_k N, and ends it at W_t + (2
mu_k - mu_s) N (the thread stays taut while the trough W_t + mu_k N - k A is positive). The ledger: the hand's work int
k u^+ V cos(beta) dt, the spring's energy, the kinetic energy (m + m_extra + m_i cos^2 beta) v^2 / 2, the potential
energy W_t x, the friction heat int mu_k N |x'| dt, a running check. Over whole cycles along the board the hand's mean
force is W_t + mu_k N exactly, so the mean reading gives the efficiency with mu_k, and the reading at the slip's start
(not the jump's peak) the one with mu_s.

**Not in the model (stated):** the rope's stretch, mass and bending stiffness; slip on a sheave; a sheave's or a
pin's elastic deformation; the bearing's lubrication, its velocity dependence and creep; mu_k independent of the speed
and of the time at rest (real wood shows both: the stick-slip's details depend on it, its jump and mean do not);
the dynamometer's spring massless here (its mass enters through ``moving_mass`` and ``moving_weight``: the
instruments add m_s / 3 to the inertia, Rayleigh's, a stated approximation, and m_s / 2 to the weight, the static
share, exact); the hand's speed as imposed; the block's tipping and the incline's flexing; the
hung weights' swing.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
from scipy import integrate, optimize

from lfphys.codes import coded
from lfphys.i18n import T

from .particle import G_STANDARD

ABOUT = {
    "layer": "core", "kind": "numerical solution",
    "title": T("Rigid bodies with dry friction: the lever, pulleys and ropes, the incline and the spring pull"),
    "statement": T("Planar rigid bodies with Coulomb's dry friction (static μ_s, kinetic μ_k): a lever on a pivot "
                   "with its own mass and centre of mass, loads hung from holes and pulls at angles, the pivot's "
                   "friction torque τ₀ + ρ|R| (the friction circle of a pin, ρ = r·μ/√(1+μ²), or of a run-in "
                   "bearing), so that equilibrium is a band; its motion I·θ″ = τ − s·τ_f with the reaction from the "
                   "accelerations, stopping where the static band holds it; ropes over sheaves with their mass, "
                   "inertia and axle friction, (T_out − T_in)·R − s·(τ₀ + ρ|A|) = I·a/R: the fixed and the movable "
                   "pulley and the block and tackle, their pull, holding band, efficiency and heat, the Atwood "
                   "machine; a block or a cart on an incline, its steady pull and efficiency sin α/(sin α + μ cos α), "
                   "dragged through a dynamometer's spring by a hand at a constant speed: stick and slip as events "
                   "(DOP853), the start's jump and the stick–slip cycle against its closed form; the energy ledger "
                   "(the hand's work, the useful work, the friction heat) as a running check."),
    "validity": T("Coulomb friction with one μ_s and one μ_k per pair of surfaces (declared values; real surfaces "
                  "spread over a band, and μ_k depends somewhat on the speed and μ_s on the time at rest: not "
                  "modelled); a pin's friction circle exact for each of three idealised contacts — a single line, a "
                  "run-in bearing's cosine pressure (×4/π), a fitted pin's uniform pressure (×π/2) — none of them a "
                  "bound of a real pin (a pin with interference adds a load-independent torque: the threshold); rigid "
                  "bars and sheaves; ropes inextensible, massless, perfectly flexible and not slipping; a "
                  "dynamometer's spring massless with its moving parts riding with the block (their weight along the "
                  "dynamometer's axis with the static share m_h + m_s/2, their inertia with Rayleigh's m_h + m_s/3; "
                  "the rest of their weight carried by the hand; they stay on the block while the thread is slack); "
                  "a pull at an angle above the board held at a fixed angle (its change over the slide neglected); "
                  "hung weights fixed at their holes in a motion (their swing not followed); the hand's motion "
                  "imposed; numerical error at the default tolerances (tests): the stick–slip period within 10⁻⁸ "
                  "of the closed form, the energy ledger within 10⁻⁹ of the work done"),
    "basis": ["Newton, Philosophiae Naturalis Principia Mathematica (1687); Euler's laws of a rigid body",
              T("Coulomb, Théorie des machines simples (Mémoires de mathématique et de physique, 1785): dry friction "
                "proportional to the normal force, static and kinetic"),
              T("the friction circle of a journal: W. J. M. Rankine, A Manual of Applied Mechanics (1858), and "
                "every text on machine friction (the reaction tangent to the circle of radius r·sin φ)"),
              T("the stick–slip cycle of a block pulled through a spring at a constant speed: the piecewise "
                "harmonic solution (derived for this engine; checked against the event-driven integration)"),
              T("DOP853: Hairer, Nørsett, Wanner, Solving Ordinary Differential Equations I, 2nd ed. (Springer 1993), "
                "section II.10 (scipy.integrate.solve_ivp)")],
    "conflicts": [],
}

RTOL = 1e-11
_MAX_SEGMENTS = 100000


def _fin(*xs) -> bool:
    return all(np.all(np.isfinite(np.asarray(x, float))) for x in xs)


def _bad(text):
    return coded(ValueError(text), "rigid.bad_input")


def _unit(angle_deg: float) -> np.ndarray:
    a = math.radians(angle_deg)
    return np.array([math.sin(a), math.cos(a)])


# ======================================================================================================================
# friction
# ======================================================================================================================
@dataclass(frozen=True)
class Friction:
    """Coulomb's dry friction of a pair of surfaces: ``mu_s`` (static) and ``mu_k`` (kinetic, <= mu_s; None: equal to
    mu_s). ``mu(moving)`` the one that acts."""
    mu_s: float = 0.0
    mu_k: float | None = None

    def __post_init__(self):
        if self.mu_k is None:
            object.__setattr__(self, "mu_k", float(self.mu_s))
        if not (_fin(self.mu_s, self.mu_k) and 0.0 <= self.mu_k <= self.mu_s):
            raise _bad(T("friction needs 0 ≤ μ_k ≤ μ_s (given μ_s = {s}, μ_k = {k})", s=float(self.mu_s),
                         k=float(self.mu_k)))

    def mu(self, moving: bool) -> float:
        return float(self.mu_k if moving else self.mu_s)


#: the friction circle of each contact over the line contact's: a run-in bearing's cosine pressure 4/pi, a fitted pin's
#: uniform pressure pi/2 (module docstring)
_CONTACT = {"line": 1.0, "worn": 4.0 / math.pi, "fitted": math.pi / 2.0}


@dataclass(frozen=True)
class Pivot:
    """An axle: a pin of ``radius`` r (m) with ``friction`` in its bearing, its ``contact`` "line" (a pin with
    clearance: rho = r mu / sqrt(1 + mu^2)), "worn" (a run-in bearing, cosine pressure: rho = (4/pi) r mu /
    sqrt(1 + mu^2)) or "fitted" (a fitted pin, uniform pressure over a half circle: rho = (pi/2) r mu / sqrt(1 + mu^2)),
    and a constant ``threshold`` torque tau_0 (N m, a ball bearing's printed starting torque, or a tight pin's
    load-independent torque). The friction torque is tau_0 + rho |R| for a reaction R (``limit``). The three contacts
    are idealisations, not bounds of a real pin (module docstring)."""
    radius: float = 0.0
    friction: Friction = field(default_factory=Friction)
    threshold: float = 0.0
    contact: str = "line"

    def __post_init__(self):
        if not (_fin(self.radius, self.threshold) and self.radius >= 0 and self.threshold >= 0
                and isinstance(self.friction, Friction) and self.contact in _CONTACT):
            raise _bad(T("a pivot needs a radius ≥ 0, a threshold torque ≥ 0, a Friction and a contact «line», «worn» "
                         "or «fitted»"))

    def rho(self, moving: bool) -> float:
        """The radius of the friction circle (m)."""
        mu = self.friction.mu(moving)
        rho = self.radius * mu / math.sqrt(1.0 + mu * mu)
        return rho if self.contact == "line" else _CONTACT[self.contact] * rho

    def limit(self, load: float, moving: bool) -> float:
        """The friction torque (N m) at a reaction of magnitude ``load`` (N): the most it holds at rest (moving
        False) or what it takes while turning (moving True)."""
        return self.threshold + self.rho(moving) * abs(load)


# ======================================================================================================================
# the lever
# ======================================================================================================================
@dataclass(frozen=True)
class Bar:
    """A rigid bar: its ``mass`` (kg), ``length`` (m; for drawing and the default inertia), its centre of mass ``com``
    (m, in the bar's frame from the pivot: (along, across), across positive upwards when the bar is level) and its
    moment of inertia about the centre of mass ``inertia_c`` (kg m^2; None: a thin uniform rod m L^2 / 12)."""
    mass: float
    length: float
    com: tuple = (0.0, 0.0)
    inertia_c: float | None = None
    name: str = "lever"

    def __post_init__(self):
        if not (_fin(self.mass, self.length, *self.com) and self.mass >= 0 and self.length > 0
                and len(self.com) == 2) or (self.inertia_c is not None and not (_fin(self.inertia_c)
                                                                                and self.inertia_c >= 0)):
            raise _bad(T("a bar needs a mass ≥ 0, a length > 0, a centre of mass (along, across) and an inertia ≥ 0"))

    @property
    def i_c(self) -> float:
        return self.mass * self.length ** 2 / 12.0 if self.inertia_c is None else float(self.inertia_c)


@dataclass(frozen=True)
class Weight:
    """A load hung from a hole of the bar: at ``x`` along the bar (m from the pivot; negative to the left), ``y``
    across it (m), of ``mass`` (kg). Its line of action is the vertical through the hole."""
    x: float
    mass: float
    y: float = 0.0
    name: str = "weight"

    def __post_init__(self):
        if not (_fin(self.x, self.y, self.mass) and self.mass >= 0):
            raise _bad(T("a load needs a finite position and a mass ≥ 0"))


@dataclass(frozen=True)
class Pull:
    """A force of fixed magnitude ``force`` (N, >= 0) and fixed direction in the room on the bar's point (``x``,
    ``y``): ``direction`` in degrees from the upward vertical, positive towards +x (0 straight up, 180 straight down,
    a dynamometer held at an angle phi from the vertical pulls up at +-phi)."""
    x: float
    force: float
    direction: float = 0.0
    y: float = 0.0
    name: str = "pull"

    def __post_init__(self):
        if not (_fin(self.x, self.y, self.force, self.direction) and self.force >= 0):
            raise _bad(T("a pull needs a finite position and direction and a force ≥ 0"))

    @property
    def vector(self) -> np.ndarray:
        return self.force * _unit(self.direction)


def _rot(theta, p):
    c, s = math.cos(theta), math.sin(theta)
    return np.array([c * p[0] - s * p[1], s * p[0] + c * p[1]])


class Lever:
    """A bar on a fixed horizontal axis with hung weights and pulls (module docstring). ``loads``: ``Weight`` and
    ``Pull`` objects; the bar's angle theta (rad, counter-clockwise, 0 level)."""

    def __init__(self, bar: Bar, pivot: Pivot | None = None, loads=(), *, g: float = G_STANDARD):
        if not isinstance(bar, Bar):
            raise TypeError("bar must be a rigid.Bar")
        if not (_fin(g) and g > 0):
            raise _bad(T("g must be > 0"))
        self.bar, self.pivot, self.g = bar, (Pivot() if pivot is None else pivot), float(g)
        self.loads = tuple(loads)
        for ld in self.loads:
            if not isinstance(ld, (Weight, Pull)):
                raise TypeError("a load must be a rigid.Weight or a rigid.Pull")

    def with_load(self, index: int, **changes) -> "Lever":
        """The same lever with one load changed (``dataclasses.replace`` of loads[index])."""
        from dataclasses import replace
        loads = list(self.loads)
        loads[index] = replace(loads[index], **changes)
        return Lever(self.bar, self.pivot, loads, g=self.g)

    # masses: (mass, point in the bar's frame)
    def _masses(self):
        out = [(self.bar.mass, np.asarray(self.bar.com, float))]
        out += [(w.mass, np.array([w.x, w.y])) for w in self.loads if isinstance(w, Weight)]
        return out

    @property
    def inertia(self) -> float:
        """The moment of inertia about the pivot (kg m^2), the hung weights as point masses at their holes."""
        return self.bar.i_c + sum(m * float(p @ p) for m, p in self._masses())

    def torque(self, theta: float) -> float:
        """The moment (N m, counter-clockwise +) of the weights, the bar's own weight and the pulls about the pivot."""
        tau = 0.0
        for m, p in self._masses():
            tau -= m * self.g * _rot(theta, p)[0]
        for pl in self.loads:
            if isinstance(pl, Pull):
                r = _rot(theta, (pl.x, pl.y))
                F = pl.vector
                tau += r[0] * F[1] - r[1] * F[0]
        return float(tau)

    def external(self) -> np.ndarray:
        """The sum of the external forces but the pivot's (N)."""
        F = np.array([0.0, -self.g * sum(m for m, _ in self._masses())])
        for pl in self.loads:
            if isinstance(pl, Pull):
                F = F + pl.vector
        return F

    def reaction(self, theta: float, omega: float = 0.0, alpha: float = 0.0) -> np.ndarray:
        """The pivot's force on the lever (N): sum m_j a_j - sum F_j."""
        ma = np.zeros(2)
        for m, p in self._masses():
            r = _rot(theta, p)
            ma += m * (alpha * np.array([-r[1], r[0]]) - omega * omega * r)
        return ma - self.external()

    def at_rest(self, theta: float = 0.0) -> dict:
        """Whether the lever stays at rest at the angle theta: the moment, the static friction's limit, ``holds``."""
        tau = self.torque(theta)
        lim = self.pivot.limit(float(np.hypot(*self.reaction(theta))), False)
        return {"torque": tau, "limit": lim, "holds": abs(tau) <= lim, "reaction": self.reaction(theta)}

    def band(self, index: int, what: str = "x", theta: float = 0.0) -> dict:
        """The band of one load's parameter over which the lever stays at rest at the angle theta: ``what`` "x" (the
        arm of a Weight or a Pull, m) or "force" (a Pull's force, N). Returns the frictionless balance ``balance`` and
        the band ``lo``, ``hi`` (static friction), or None where the parameter cannot balance the lever."""
        ld = self.loads[index]
        if what not in ("x", "force") or (what == "force" and not isinstance(ld, Pull)):
            raise _bad(T("a band is of a load's arm «x» or of a pull's «force»"))

        def lev(p):
            return self.with_load(index, **{what: p})

        def torque(p):
            return lev(p).torque(theta)

        p0 = float(getattr(ld, what))
        # the torque is affine in the parameter: its slope from two points
        d = 1.0 if what == "force" else max(1.0, abs(p0))
        slope = (torque(p0 + d) - torque(p0)) / d
        if slope == 0.0:
            return {"balance": None, "lo": None, "hi": None}
        pstar = p0 - torque(p0) / slope
        if what == "force" and pstar < 0:
            return {"balance": None, "lo": None, "hi": None}

        def g_(p, side):   # the torque is affine in p: slope (p - p*) is exact where the computed sum is round-off
            lv = lev(p)
            return slope * (p - pstar) - side * lv.pivot.limit(float(np.hypot(*lv.reaction(theta))), False)

        out = {"balance": pstar}
        scale = max(abs(pstar), 1e-3)
        for side, key in ((+1, None), (-1, None)):
            # tau(p) = +- limit(p): on the side where the torque has that sign
            direction = side if slope > 0 else -side
            step = scale * 1e-3 + 1e-9
            a = pstar
            ga = g_(a, side)
            # a pull's force cannot go below 0: if the lever still holds with no pull, the band starts at 0 (the
            # search would otherwise ask for a negative force, which a Pull refuses)
            floor = what == "force" and direction < 0
            if floor and np.sign(g_(0.0, side)) == np.sign(ga):
                out["lo"] = 0.0
                continue
            b = max(pstar + direction * step, 0.0) if floor else pstar + direction * step
            k = 0
            while np.sign(g_(b, side)) == np.sign(ga) and k < 200:
                step *= 2.0
                b = max(pstar + direction * step, 0.0) if floor else pstar + direction * step
                k += 1
            root = optimize.brentq(lambda p: g_(p, side), min(a, b), max(a, b), xtol=1e-15 * scale + 1e-300,
                                   rtol=4 * np.finfo(float).eps, maxiter=500) if k < 200 else None
            if direction > 0:
                out["hi"] = root
            else:
                out["lo"] = root
        return out

    # ------------------------------------------------------------------------------------------------------------------
    def _alpha(self, theta, omega, s):
        I = self.inertia
        tau = self.torque(theta)
        rho = self.pivot.rho(True)
        alpha = (tau - s * self.pivot.threshold) / I
        for _ in range(100):
            R = float(np.hypot(*self.reaction(theta, omega, alpha)))
            new = (tau - s * (self.pivot.threshold + rho * R)) / I
            if abs(new - alpha) <= 1e-15 * (abs(new) + abs(tau) / I + 1e-300):
                alpha = new
                break
            alpha = new
        R = float(np.hypot(*self.reaction(theta, omega, alpha)))
        return alpha, self.pivot.threshold + rho * R

    def potential(self, theta: float) -> float:
        """The potential energy of the bar and the weights (J; zero at the pivot's height)."""
        return float(sum(m * self.g * _rot(theta, p)[1] for m, p in self._masses()))

    def pulls_work(self, theta0: float, theta: float) -> float:
        """The work of the constant pulls from theta0 to theta (J)."""
        W = 0.0
        for pl in self.loads:
            if isinstance(pl, Pull):
                W += float(pl.vector @ (_rot(theta, (pl.x, pl.y)) - _rot(theta0, (pl.x, pl.y))))
        return W

    def release(self, theta0: float, t_end: float, *, omega0: float = 0.0, stops: tuple | None = None,
                rtol: float = RTOL) -> "LeverRun":
        """The lever released at the angle theta0 (rad) with the rate omega0 (rad/s) and followed to t_end (s) or
        until it comes to rest in its static band or meets a stop (``stops``: (lo, hi) angles, rad; None: no stops,
        the bar turns through any angle). At a stop the bar rests and its kinetic energy goes into the impact
        (``LeverRun.impact``, a term of the ledger)."""
        if not (_fin(theta0, t_end, omega0, rtol) and t_end > 0 and rtol > 0):
            raise _bad(T("a release needs a finite angle and rate, a duration > 0 and a tolerance > 0"))
        lo, hi = (-math.inf, math.inf) if stops is None else (float(stops[0]), float(stops[1]))
        if not lo < theta0 < hi:
            raise _bad(T("the lever starts outside its stops"))
        impact = None
        segs, events = [], []
        t, th, om, Q = 0.0, float(theta0), float(omega0), 0.0
        rest = None
        for _ in range(10000):
            if om == 0.0:
                st = self.at_rest(th)
                if st["holds"]:
                    rest = th
                    events.append(("rest", t, th))
                    break
                s = 1.0 if st["torque"] > 0 else -1.0
            else:
                s = 1.0 if om > 0 else -1.0

            def rhs(_t, y, s=s):
                a, tf = self._alpha(y[0], y[1], s)
                return [y[1], a, tf * (s * y[1])]   # s ω, not |ω|: smooth past the segment's end (``Slide._run``)

            def ev_stop(_t, y, s=s):
                return y[1]
            ev_stop.terminal, ev_stop.direction = True, -s

            def ev_lo(_t, y):
                return y[0] - lo
            ev_lo.terminal, ev_lo.direction = True, -1

            def ev_hi(_t, y):
                return y[0] - hi
            ev_hi.terminal, ev_hi.direction = True, 1
            scale = max(abs(om), math.sqrt(abs(self.torque(th)) / self.inertia + 1e-30), 1e-9)
            sol = integrate.solve_ivp(rhs, (t, t_end), [th, om, Q], method="DOP853", rtol=rtol,
                                      atol=[rtol * 1e-3, rtol * scale * 1e-3, rtol * 1e-12], dense_output=True,
                                      events=(ev_stop,) if stops is None else (ev_stop, ev_lo, ev_hi))
            segs.append(sol)
            t = float(sol.t[-1])
            th, om, Q = (float(v) for v in sol.y[:, -1])
            if sol.status != 1:
                break
            if stops is not None and (len(sol.t_events[1]) or len(sol.t_events[2])):
                events.append(("stop", t, th))
                impact = (t, 0.5 * self.inertia * om * om)
                om = 0.0
                break
            om = 0.0
            events.append(("turn", t, th))
        return LeverRun(self, theta0, omega0, segs, events, rest, t_end, impact)


class LeverRun:
    """A lever's motion: ``at(t)`` the state (theta, omega, heat), ``events`` (kind, t, theta): "turn" (it stopped and
    turned back), "rest" (held by the static band), "stop" (met an end stop); ``rest`` the angle it rests at (None if
    still moving); ``impact`` (t, J): the kinetic energy lost at an end stop (None without one); ``ledger(t)``."""

    def __init__(self, lever, theta0, omega0, segs, events, rest, t_end, impact=None):
        self.lever, self.theta0, self.omega0 = lever, theta0, omega0
        self.segs, self.events, self.rest, self.t_end = segs, events, rest, t_end
        self.impact = impact

    def at(self, t: float) -> np.ndarray:
        if not self.segs:
            return np.array([self.theta0, self.omega0, 0.0])
        for sol in self.segs:
            if t <= sol.t[-1]:
                return sol.sol(max(t, sol.t[0]))
        y = self.segs[-1].y[:, -1].copy()
        y[1] = 0.0
        return y

    def ledger(self, t: float) -> dict:
        th, om, Q = self.at(t)
        L = self.lever
        Ek = 0.5 * L.inertia * om * om
        Ek0 = 0.5 * L.inertia * self.omega0 ** 2
        dEp = L.potential(th) - L.potential(self.theta0)
        W = L.pulls_work(self.theta0, th)
        Ei = self.impact[1] if self.impact is not None and t > self.impact[0] else 0.0
        return {"E_k": Ek, "dE_p": dEp, "W_pull": W, "heat": Q, "impact": Ei,
                "balance": Ek + dEp + Q + Ei - W - Ek0}


# ======================================================================================================================
# pulleys
# ======================================================================================================================
@dataclass(frozen=True)
class Sheave:
    """A pulley's sheave: ``radius`` R (m, to the rope's axis), ``mass`` (kg), its axle ``pivot``, ``inertia`` (kg m^2;
    None: a uniform disc m R^2 / 2)."""
    radius: float
    mass: float = 0.0
    pivot: Pivot = field(default_factory=Pivot)
    inertia: float | None = None
    name: str = "pulley"

    def __post_init__(self):
        if not (_fin(self.radius, self.mass) and self.radius > 0 and self.mass >= 0 and isinstance(self.pivot, Pivot)) \
                or (self.inertia is not None and not (_fin(self.inertia) and self.inertia >= 0)):
            raise _bad(T("a sheave needs a radius > 0, a mass ≥ 0, a Pivot and an inertia ≥ 0"))
        if self.pivot.rho(False) >= self.radius:
            raise _bad(T("the friction circle of the axle must be smaller than the sheave"))

    @property
    def I(self) -> float:
        return 0.5 * self.mass * self.radius ** 2 if self.inertia is None else float(self.inertia)

    def bearing(self, t_in, t_out, e_in, e_out, *, axle_accel=(0.0, 0.0), g: float = G_STANDARD) -> float:
        """The magnitude of the axle's force on the sheave (N)."""
        A = self.mass * np.asarray(axle_accel, float) - t_in * np.asarray(e_in, float) \
            - t_out * np.asarray(e_out, float) + np.array([0.0, self.mass * g])
        return float(np.hypot(*A))

    def tension_out(self, t_in: float, e_in, e_out, *, sense: int = 1, moving: bool = True, rope_accel: float = 0.0,
                    axle_accel=(0.0, 0.0), g: float = G_STANDARD) -> float:
        """The tension of the «out» segment (N) for the tension ``t_in`` of the «in» one, the rope moving towards
        «out» (``sense`` +1) or towards «in» (-1), turning (``moving``: mu_k) or about to (mu_s), the rope's
        acceleration towards «out» relative to the axle ``rope_accel`` (m/s^2) and the axle's acceleration. A
        negative result means the rope would have to push (the caller refuses it)."""
        if sense not in (1, -1):
            raise _bad(T("the rope's sense is +1 or −1"))
        R, piv, I = self.radius, self.pivot, self.I

        def f(T_):
            return (T_ - t_in) * R - sense * piv.limit(self.bearing(t_in, T_, e_in, e_out, axle_accel=axle_accel,
                                                                    g=g), moving) - I * rope_accel / R
        f0 = f(t_in)
        if f0 == 0.0:
            return float(t_in)
        d = abs(f0) / (R - piv.rho(moving)) * (1.0 + 1e-9) + 1e-300
        return float(optimize.brentq(f, t_in - d, t_in + d, xtol=1e-16 * (abs(t_in) + d), rtol=4 * np.finfo(float).eps,
                                     maxiter=500))


def _slack(segment, T_):
    return coded(ValueError(T("the rope would have to push in its segment {i} from the dead end: its tension {F:.4g} N "
                              "is not positive (a rope cannot push)", i=int(segment), F=float(T_))), "rigid.slack")


_UP = np.array([0.0, 1.0])
_DOWN = np.array([0.0, -1.0])


class Tackle:
    """One rope over ``moving`` and ``fixed`` sheaves taken in turn from its dead end (m1, f1, m2, f2, ...; module
    docstring): no moving sheave and one fixed one is a fixed pulley (the load on the rope's end); n moving and n - 1
    fixed sheaves end with the pull upwards from the last moving one; n and n end with the pull from the last fixed
    one at ``pull_angle`` (degrees from the downward vertical, for a fixed pulley alone or the last fixed one).
    A single movable pulley (one moving sheave, no fixed one) may be pulled at ``pull_angle`` degrees from the upward
    vertical (0 <= angle < 90; a dynamometer held slanted): the pulley then hangs where its two segments and the load
    balance, the dead end's segment leaning to the other side at the angle the balance gives (``pull``'s
    ``dead_end_angle``; frictionless, both lean by the same angle and F = W / (2 cos angle)); the bearing carries the
    load and the frame, (T_out - T_in) R = s (tau_0 + rho (W_load + W_frame)) exactly, solved in closed form.
    For the slanted pull ``pull``'s ``ideal`` is W / (2 cos angle) and its ``efficiency`` W / (2 F), the ratio a lab
    computes from the read force (not an energy's efficiency; ``lift_ledger`` refuses this case).
    ``block_mass``: the movable block's frame and hook (kg, its sheaves' own masses added); ``max_load``: a maker's
    max. load (N) on the load hook, refused above (``rigid.max_load``)."""

    def __init__(self, moving=(), fixed=(), *, block_mass: float = 0.0, pull_angle: float = 0.0,
                 max_load: float | None = None, g: float = G_STANDARD):
        self.moving, self.fixed = tuple(moving), tuple(fixed)
        nm, nf = len(self.moving), len(self.fixed)
        if not ((nm == 0 and nf == 1) or (nm >= 1 and nf in (nm - 1, nm))):
            raise _bad(T("a tackle is one fixed pulley, or n movable pulleys with n − 1 or n fixed ones"))
        if not all(isinstance(s, Sheave) for s in self.moving + self.fixed):
            raise TypeError("sheaves must be rigid.Sheave")
        if not (_fin(block_mass, pull_angle, g) and block_mass >= 0 and g > 0 and 0.0 <= pull_angle <= 150.0) or \
                (max_load is not None and not (_fin(max_load) and max_load > 0)):
            raise _bad(T("a tackle needs a block mass ≥ 0, a pull angle of 0–150° from the downward vertical, g > 0 "
                         "and a max. load > 0"))
        if nf < nm and pull_angle != 0.0 and not (nm == 1 and pull_angle < 90.0):
            raise _bad(T("a slanted pull from a movable pulley is modelled for a single movable pulley at less than "
                         "90° from the upward vertical (the angle of a block and tackle applies to its last fixed "
                         "pulley)"))
        self.slanted = nf < nm and pull_angle != 0.0
        self.block_mass, self.pull_angle, self.max_load, self.g = float(block_mass), float(pull_angle), max_load, \
            float(g)
        order = []
        for i in range(max(nm, nf)):
            if i < nm:
                order.append(("moving", self.moving[i]))
            if i < nf:
                order.append(("fixed", self.fixed[i]))
        self.order = order
        self.n = 1 if nm == 0 else 2 * nm          # rope pulled per unit rise of the load

    def _directions(self, j, kind):
        last = j == len(self.order) - 1
        if kind == "moving":
            return _UP, _UP
        e_out = np.array([math.sin(math.radians(self.pull_angle)), -math.cos(math.radians(self.pull_angle))]) \
            if last else _DOWN
        return _DOWN, e_out

    def _chain(self, t0, sense, moving):
        Ts = [t0]
        for j, (kind, sh) in enumerate(self.order):
            e_in, e_out = self._directions(j, kind)
            Ts.append(sh.tension_out(Ts[-1], e_in, e_out, sense=sense, moving=moving, g=self.g))
        return Ts

    def pull(self, load_mass: float, *, sense: int = 1, moving: bool = True) -> dict:
        """The pull F (N) for a load of ``load_mass`` (kg): lifting slowly (``sense`` +1) or lowering slowly (-1), the
        sheaves turning (``moving``: mu_k) or about to (mu_s). Returns F, the tensions of the segments from the dead
        end, the ideal pull (no friction, massless sheaves), the efficiency W_load / (n F) and each sheave's bearing
        load and friction torque."""
        if not (_fin(load_mass) and load_mass >= 0):
            raise _bad(T("a load's mass must be ≥ 0"))
        W = load_mass * self.g
        if self.max_load is not None and W > self.max_load:
            raise coded(ValueError(T("the load {F:.4g} N exceeds the tackle's max. load {max:.4g} N (the maker's)",
                                     F=W, max=float(self.max_load))), "rigid.max_load")
        if self.slanted:
            return self._pull_slanted(load_mass, sense, moving)
        if not self.moving:
            Ts = self._chain(W, sense, moving)
        else:
            Wt = (load_mass + self.block_mass + sum(s.mass for s in self.moving)) * self.g
            nsup = 2 * len(self.moving)

            def h(t0):
                Ts = self._chain(t0, sense, moving)
                return sum(Ts[:nsup]) - Wt
            a, b = 0.0, Wt
            while h(b) < 0:
                b *= 2.0
            t0 = optimize.brentq(h, a, b, xtol=1e-16 * Wt + 1e-300, rtol=4 * np.finfo(float).eps, maxiter=500) \
                if h(a) < 0 else 0.0
            Ts = self._chain(t0, sense, moving)
        for i, T_ in enumerate(Ts):
            if T_ < 0.0 or (T_ == 0.0 and W > 0.0):
                raise _slack(i, T_)
        F = Ts[-1]
        bear, torq = [], []
        for j, (kind, sh) in enumerate(self.order):
            e_in, e_out = self._directions(j, kind)
            b = sh.bearing(Ts[j], Ts[j + 1], e_in, e_out, g=self.g)
            bear.append(b)
            torq.append(sh.pivot.limit(b, moving))
        ideal = W / self.n
        return {"F": F, "tensions": Ts, "ideal": ideal, "n": self.n,
                "efficiency": W / (self.n * F) if F > 0 else float("nan"),
                "bearing": bear, "friction_torque": torq}

    def _pull_slanted(self, load_mass, sense, moving):
        """A single movable pulley pulled at ``pull_angle`` phi from the upward vertical (class docstring). With D =
        s (tau_0 + rho W_b) / R (W_b = (m_load + m_frame) g, the bearing's load: the frame and the load hang on the
        axle, the ropes carry the whole block W = W_b + m_sheave g) the balance T0 sin(phi0) = T1 sin(phi),
        T0 cos(phi0) + T1 cos(phi) = W, T1 - T0 = D gives T0 = (W^2 + D^2 - 2 W D cos(phi)) / (2 (W cos(phi) - D))."""
        sh = self.moving[0]
        g = self.g
        Wb = (load_mass + self.block_mass) * g
        Wtot = Wb + sh.mass * g
        D = sense * sh.pivot.limit(Wb, moving) / sh.radius
        phi = math.radians(self.pull_angle)
        c = math.cos(phi)
        den = 2.0 * (Wtot * c - D)
        if not den > 0.0:
            raise _bad(T("a movable pulley pulled at {a:.4g}° from the vertical cannot lift this load (the axle's "
                         "friction exceeds the pull's vertical share)", a=self.pull_angle))
        T0 = (Wtot * Wtot + D * D - 2.0 * Wtot * D * c) / den
        T1 = T0 + D
        for i, T_ in enumerate((T0, T1)):
            if T_ < 0.0 or (T_ == 0.0 and Wtot > 0.0):
                raise _slack(i, T_)
        phi0 = math.atan2(T1 * math.sin(phi), Wtot - T1 * c)
        e_in = np.array([-math.sin(phi0), math.cos(phi0)])
        e_out = np.array([math.sin(phi), c])
        b = sh.bearing(T0, T1, e_in, e_out, g=g)
        W = load_mass * g
        return {"F": T1, "tensions": [T0, T1], "ideal": W / (2.0 * c), "n": 2,
                "efficiency": W / (2.0 * T1) if T1 > 0 else float("nan"),
                "bearing": [b], "friction_torque": [sh.pivot.limit(b, moving)],
                "dead_end_angle": math.degrees(phi0)}

    def band(self, load_mass: float) -> dict:
        """The pulls that hold the load at rest (static friction): from ``lower`` (below it the load descends) to
        ``upper`` (above it the load rises); ``lowering`` and ``lifting`` the pulls of a slow motion (mu_k)."""
        up = self.pull(load_mass, sense=1, moving=False)["F"]
        try:
            lo = self.pull(load_mass, sense=-1, moving=False)["F"]
        except ValueError:
            lo = 0.0
        return {"lower": lo, "upper": up, "lifting": self.pull(load_mass, sense=1)["F"],
                "lowering": self.pull(load_mass, sense=-1)["F"] if lo > 0 else 0.0}

    def lift_ledger(self, load_mass: float, height: float) -> dict:
        """The energy of lifting the load slowly by ``height`` (m): the hand's work n F h, the useful work W_load h,
        the movable block's potential energy and each sheave's heat tau_f,j (j + 1) h / R_j; ``balance`` the
        difference (zero but for round-off: the force balance satisfies the energy balance). Not for a slanted
        movable pulley (the rope it takes per rise depends on where the hand and the dead end are)."""
        if self.slanted:
            raise _bad(T("the lift's ledger of a slanted movable pulley depends on the geometry of the hand and the "
                         "dead end, which the tackle does not hold"))
        p = self.pull(load_mass)
        hand = self.n * p["F"] * height
        useful = load_mass * self.g * height
        block = (self.block_mass + sum(s.mass for s in self.moving)) * self.g * height
        heat = [tq * (j + 1) * height / sh.radius for j, ((_, sh), tq) in enumerate(zip(self.order,
                                                                                         p["friction_torque"]))]
        return {"hand": hand, "useful": useful, "block": block, "heat": heat, "efficiency": useful / hand,
                "balance": hand - useful - block - sum(heat)}


class Atwood:
    """Two bodies ``m1``, ``m2`` (kg) on a rope over one fixed ``sheave``, both segments vertical. ``motion()``: whether
    it starts from rest (the static band of the axle), the acceleration of m1 downwards (or of the heavier side) and
    the tensions; ``fall(h)`` the time, speed and energy ledger over a descent h."""

    def __init__(self, m1: float, m2: float, sheave: Sheave, *, g: float = G_STANDARD):
        if not (_fin(m1, m2, g) and m1 > 0 and m2 > 0 and g > 0) or not isinstance(sheave, Sheave):
            raise _bad(T("an Atwood machine needs two masses > 0, a Sheave and g > 0"))
        self.m1, self.m2, self.sheave, self.g = float(m1), float(m2), sheave, float(g)

    def motion(self) -> dict:
        """``starts`` (the heavier side overcomes the axle's static friction), ``a`` (m/s^2, the heavier body's
        acceleration downwards; 0 when it does not start), ``T_heavy``, ``T_light`` (N), ``friction_torque``."""
        heavy, light = (self.m1, self.m2) if self.m1 >= self.m2 else (self.m2, self.m1)
        sh, g = self.sheave, self.g
        need = sh.tension_out(light * g, _DOWN, _DOWN, sense=1, moving=False, g=g)
        if heavy * g <= need:
            return {"starts": False, "a": 0.0, "T_heavy": heavy * g, "T_light": light * g,
                    "friction_torque": None, "heavy": "m1" if heavy == self.m1 else "m2"}

        def r(a):
            return sh.tension_out(light * (g + a), _DOWN, _DOWN, sense=1, moving=True, rope_accel=a, g=g) \
                - heavy * (g - a)
        a = optimize.brentq(r, 0.0, g, xtol=1e-16 * g, rtol=4 * np.finfo(float).eps, maxiter=500)
        Tl, Th = light * (g + a), heavy * (g - a)
        tf = sh.pivot.limit(sh.bearing(Tl, Th, _DOWN, _DOWN, g=g), True)
        return {"starts": True, "a": a, "T_heavy": Th, "T_light": Tl, "friction_torque": tf,
                "heavy": "m1" if heavy == self.m1 else "m2"}

    def fall(self, height: float) -> dict:
        """The heavier body's descent by ``height`` (m) from rest: the time, the speed, the ledger (the potential
        energy released, the kinetic energy of the bodies and of the sheave, the axle's heat) and its balance."""
        if not (_fin(height) and height > 0):
            raise _bad(T("a fall needs a height > 0"))
        mo = self.motion()
        if not mo["starts"]:
            return {**mo, "t": float("inf"), "v": 0.0}
        a = mo["a"]
        t = math.sqrt(2.0 * height / a)
        v = a * t
        heavy, light = (self.m1, self.m2) if mo["heavy"] == "m1" else (self.m2, self.m1)
        released = (heavy - light) * self.g * height
        kin = 0.5 * (heavy + light) * v * v + 0.5 * self.sheave.I * (v / self.sheave.radius) ** 2
        heat = mo["friction_torque"] * height / self.sheave.radius
        return {**mo, "t": t, "v": v, "released": released, "kinetic": kin, "heat": heat,
                "balance": released - kin - heat}


# ======================================================================================================================
# the incline
# ======================================================================================================================
@dataclass(frozen=True)
class Block:
    """A body that slides (a wooden block) or rolls (a cart): its ``mass`` (kg), its ``friction`` on the surface (a
    cart: mu_s = mu_k = C_rr, the rolling resistance) and ``inertia_extra`` (kg: the wheels' equivalent mass, I/r^2
    summed; inertia only)."""
    mass: float
    friction: Friction = field(default_factory=Friction)
    inertia_extra: float = 0.0
    name: str = "block"

    def __post_init__(self):
        if not (_fin(self.mass, self.inertia_extra) and self.mass > 0 and self.inertia_extra >= 0
                and isinstance(self.friction, Friction)):
            raise _bad(T("a block needs a mass > 0, a Friction and an extra inertia ≥ 0"))


@dataclass(frozen=True)
class Incline:
    """A plane at ``angle`` (degrees, 0 <= angle < 90) to the horizontal."""
    angle: float
    g: float = G_STANDARD

    def __post_init__(self):
        if not (_fin(self.angle, self.g) and 0.0 <= self.angle < 90.0 and self.g > 0):
            raise _bad(T("an incline needs an angle of 0–90° (not 90) and g > 0"))

    @property
    def sin(self) -> float:
        return math.sin(math.radians(self.angle))

    @property
    def cos(self) -> float:
        return math.cos(math.radians(self.angle))

    def steady_pull(self, block: Block, pull_angle: float = 0.0) -> dict:
        """The pulls along a direction ``pull_angle`` (degrees above the plane, 0 <= beta < 90) on a block: ``start``
        (to start it up the plane: mu_s), ``drag`` (to drag it up at a constant speed: mu_k), ``hold`` (the least pull
        that keeps it from sliding down: mu_s; 0 if it stays by itself), ``lower`` (letting it slide down at a constant
        speed: mu_k; 0 if it does not slide by itself) and the efficiencies W sin(alpha) / (F cos(beta)) of the drag and
        of the start. A value is None where no pull along that direction does it: the pull would lift the block off
        the plane (N < 0), or, for ``hold`` and ``lower``, cos(beta) - mu sin(beta) <= 0 (pulling harder unloads the
        friction faster than it pulls); ``normal`` is the normal force while dragged (None with the drag)."""
        if not (_fin(pull_angle) and 0.0 <= pull_angle < 90.0):
            raise _bad(T("a pull's angle above the plane must lie in 0–90° (not 90)"))
        W = block.mass * self.g
        b = math.radians(pull_angle)
        cb, sb = math.cos(b), math.sin(b)
        out = {}
        for key, mu, sgn in (("start", block.friction.mu_s, 1), ("drag", block.friction.mu_k, 1),
                             ("hold", block.friction.mu_s, -1), ("lower", block.friction.mu_k, -1)):
            num = self.sin + sgn * mu * self.cos
            if sgn < 0 and num <= 0.0:
                out[key] = 0.0                       # it stays (hold) or does not slide (lower) by itself
                continue
            den = cb + sgn * mu * sb
            if not den > 0.0:
                out[key] = None
                continue
            F = W * num / den
            out[key] = F if W * self.cos - F * sb >= 0.0 else None
        d, st = out["drag"], out["start"]
        out["efficiency"] = W * self.sin / (d * cb) if d is not None and d > 0 else float("nan")
        out["efficiency_start"] = W * self.sin / (st * cb) if st is not None and st > 0 else float("nan")
        out["normal"] = W * self.cos - d * sb if d is not None else None
        return out

    def drag(self, block: Block, k: float, speed: float, t_end: float, *, moving_mass: float = 0.0,
             moving_weight: float | None = None, pull_angle: float = 0.0, extension0: float | None = None,
             rtol: float = RTOL) -> "Slide":
        """The block pulled up the plane through a spring of stiffness ``k`` (N/m; 0: no spring, the block left to
        itself) whose far end the hand moves up the plane at ``speed`` V (m/s, parallel to the board) from t = 0,
        followed to ``t_end`` (s); the spring along ``pull_angle`` beta (degrees above the plane, 0 <= beta < 90),
        held at that angle (its change over the slide neglected: the extension changes by (V t - x) cos(beta)); the
        dynamometer's moving parts ride with the block: ``moving_mass`` (kg) their inertia, ``moving_weight`` (kg; None:
        ``moving_mass``) the mass whose weight's component along the spring's axis loads it (the rest of their weight
        is carried by the hand); ``extension0`` the spring's extension at t = 0 (m; None: the least that holds the block
        at rest, 0 if it stays by itself; refused where no pull along beta holds it). Module docstring."""
        mw = moving_mass if moving_weight is None else moving_weight
        if not (_fin(k, speed, t_end, moving_mass, mw, pull_angle, rtol) and k >= 0 and speed >= 0 and t_end > 0
                and moving_mass >= 0 and mw >= 0 and 0.0 <= pull_angle < 90.0 and rtol > 0) or \
                (extension0 is not None and not _fin(extension0)):
            raise _bad(T("a drag needs a stiffness ≥ 0, a speed ≥ 0, a duration > 0, moving masses ≥ 0 and a pull "
                         "angle of 0–90° (not 90) above the plane"))
        return Slide(self, block, float(k), float(speed), float(t_end), float(moving_mass), extension0, float(rtol),
                     m_weight=float(mw), beta=float(pull_angle))


def stick_slip_cycle(mass: float, k: float, speed: float, normal: float, mu_s: float, mu_k: float,
                     weight_along: float = 0.0) -> dict:
    """The closed form of the stick-slip limit cycle of a body of ``mass`` M (kg, every moving mass) pulled through a
    spring ``k`` (N/m) whose end moves at ``speed`` V (m/s), its normal force ``normal`` N (N), Coulomb's mu_s and mu_k,
    and its weight along the plane ``weight_along`` W_t (N): Delta = (mu_s - mu_k) N / k, omega = sqrt(k / M); the
    slip lasts (pi + 2 atan(V / (omega Delta))) / omega, the stick 2 Delta / V; the spring's force is ``F_start`` =
    W_t + mu_s N at the slip's start, ``F_end`` = W_t + (2 mu_k - mu_s) N at its end, and in between W_t + mu_k N + k z
    with z = Delta cos(omega t) + (V / omega) sin(omega t): its ``F_peak`` and ``F_trough`` W_t + mu_k N +- k A, A =
    sqrt(Delta^2 + V^2 / omega^2); ``taut``: the trough positive (else the thread goes slack during the slip and this
    form does not hold); ``F_mean`` over a whole cycle W_t + mu_k N; the slide per cycle V times the period."""
    if not (_fin(mass, k, speed, normal, mu_s, mu_k, weight_along) and mass > 0 and k > 0 and speed > 0
            and normal >= 0 and 0 <= mu_k < mu_s):
        raise _bad(T("a stick–slip cycle needs a mass, a stiffness and a speed > 0, a normal force ≥ 0 and "
                     "0 ≤ μ_k < μ_s"))
    w = math.sqrt(k / mass)
    D = (mu_s - mu_k) * normal / k
    t_slip = (math.pi + 2.0 * math.atan2(speed / w, D)) / w
    t_stick = 2.0 * D / speed
    Fm = weight_along + mu_k * normal
    kA = k * math.hypot(D, speed / w)
    return {"period": t_slip + t_stick, "slip": t_slip, "stick": t_stick,
            "F_start": weight_along + mu_s * normal, "F_end": weight_along + (2.0 * mu_k - mu_s) * normal,
            "F_peak": Fm + kA, "F_trough": Fm - kA, "F_mean": Fm, "taut": Fm - kA > 0,
            "advance": speed * (t_slip + t_stick), "omega": w, "delta": D}


class Slide:
    """The run of ``Incline.drag``: ``at(t)`` the state (x up the plane from the start, m; v, m/s; the hand's work,
    J; the friction heat, J), ``extension(t)`` (m), ``spring_force(t)`` (N), ``normal(t)`` (N, the block's normal
    force), ``phases`` [(t0, t1, "stick" | "slip", sign)], ``events`` (kind, t): "slip" (it starts sliding), "stick"
    (it stops and holds), "turn" (it stops and slides back), "lift" (a pull at an angle lifts the block off the plane:
    the run ends there), ``ledger(t)``. One slip may be several phases in a row: it is split where the thread goes slack
    or taut, and after each period 2 pi / omega.

    With q = k u^+ the spring's force, P_w = m_w g sin(alpha + beta) the moving parts' weight along its axis, the
    thread pulls the block with T = q - P_w - m_i x'' cos(beta), so that along the plane F_net = q cos(beta) - W_t
    (W_t = m g sin(alpha) + P_w cos(beta)) and the normal force N = m g cos(alpha) - T sin(beta); at rest the block
    holds while |F_net| <= mu_s N (to a relative 10^-12, so that a set-up at the band's edge is not decided by
    round-off), and sliding with the sign s, (m + m_extra + m_i cos(beta) (cos(beta) + s mu_k sin(beta))) x'' =
    F_net - s mu_k (m g cos(alpha) - (q - P_w) sin(beta)). At beta = 0: M x'' = k u^+ - W_t - s mu_k N."""

    def __init__(self, incline, block, k, V, t_end, m_mov, u0, rtol, *, m_weight=None, beta=0.0):
        self.incline, self.block, self.k, self.V, self.t_end = incline, block, k, V, t_end
        self.m_mov = m_mov
        self.m_weight = m_mov if m_weight is None else m_weight
        self.beta = beta
        g = incline.g
        m = block.mass
        self.N = m * g * incline.cos                     # the block's normal force without a pull
        b = math.radians(beta)
        self.cb, self.sb = (1.0, 0.0) if beta == 0.0 else (math.cos(b), math.sin(b))
        if beta == 0.0:
            self.Pw = self.m_weight * g * incline.sin
            self.Wt = (m + self.m_weight) * g * incline.sin
        else:
            self.Pw = self.m_weight * g * math.sin(math.radians(incline.angle + beta))
            self.Wt = m * g * incline.sin + self.Pw * self.cb
        self.Nq0 = self.N + self.Pw * self.sb              # N = Nq0 - q sin(beta) at rest
        self.M = block.mass + block.inertia_extra + m_mov  # the inertia along the plane at beta = 0
        self.M_E = block.mass + block.inertia_extra + m_mov * (self.cb * self.cb)   # the ledger's kinetic mass
        fr = block.friction
        self.mu_s, self.mu_k = fr.mu_s, fr.mu_k
        self.Fs, self.Fk = fr.mu_s * self.N, fr.mu_k * self.N
        self.q_up = (self.Wt + self.mu_s * self.Nq0) / (self.cb + self.mu_s * self.sb)   # the upper static limit
        if u0 is None:
            if k > 0:
                need = self.Wt - self.mu_s * self.Nq0
                den = self.cb - self.mu_s * self.sb
                if need > 0.0 and not den > 0.0:
                    raise _bad(T("no pull at {b:.4g}° above the plane holds the block at rest (cos β ≤ μ_s sin β)",
                                 b=beta))
                u0 = need / den / k if need > 0.0 else 0.0
            else:
                u0 = 0.0
        self.u0 = float(u0)
        self.rtol = rtol
        self.segments = []     # (t0, t1, kind, sign, payload)
        self.events = []
        self._run()

    def _u(self, t, x):
        if self.beta == 0.0:
            return self.u0 + self.V * t - x
        return self.u0 + (self.V * t - x) * self.cb

    def _force(self, t, x):
        return self.k * max(self._u(t, x), 0.0)

    def _net(self, q):
        """The force along the plane on the block at rest and its normal force (static) for a spring force q."""
        return q * self.cb - self.Wt, self.Nq0 - q * self.sb

    def _holds(self, q):
        Fn, Nn = self._net(q)
        tol = 1e-12 * (abs(q) + abs(self.Wt) + self.mu_s * abs(Nn))
        return Nn >= 0.0 and abs(Fn) <= self.mu_s * Nn + tol

    def _stick_end(self, t0, x0):
        """The time at which a block at rest at x0 from t0 starts to slide (inf: never within the run) and why:
        "slip" (the spring reaches the upper static limit) or "lift" (a slanted pull unloads the plane first)."""
        if self.k == 0.0 or self.V == 0.0:
            return math.inf, "slip"
        q_end, why = self.q_up, "slip"
        if self.sb > 0.0 and self.Nq0 / self.sb < q_end:
            q_end, why = self.Nq0 / self.sb, "lift"
        u_need = q_end / self.k
        t1 = t0 + (u_need - self._u(t0, x0)) / (self.V * self.cb)
        return max(t0, t1), why

    def _run(self):
        t, x, v, W, Q = 0.0, 0.0, 0.0, 0.0, 0.0
        state = "rest"
        sign = 0
        slack = None      # the thread within a slip: True slack, False taut, None to be told by its extension
        cb, sb, mk = self.cb, self.sb, self.mu_k
        for _ in range(_MAX_SEGMENTS):
            if t >= self.t_end:
                break
            if state == "rest":
                q = self._force(t, x)
                if not self._holds(q):
                    Fn, Nn = self._net(q)
                    if Nn < 0.0:
                        self.events.append(("lift", t))
                        break
                    sign = 1 if Fn > 0 else -1
                    state = "slip"
                    self.events.append(("slip", t))
                    continue
                t_s, why = self._stick_end(t, x)
                t1 = min(t_s, self.t_end)
                # the hand's work while the block rests: k V cos(beta) int u^+ dt, u linear in t
                Wst = self._stick_work(t, t1, x)
                self.segments.append((t, t1, "stick", 0, (x, W, Q)))
                W += Wst
                t = t1
                if t1 < self.t_end:      # the spring reached the upper static limit (or lifts the block)
                    if why == "lift":
                        self.events.append(("lift", t))
                        break
                    sign = 1
                    state = "slip"
                    self.events.append(("slip", t))
                continue
            # slip with the sign `sign`
            s = sign
            Ms = (self.block.mass + self.block.inertia_extra) + self.m_mov * (cb * (cb + s * mk * sb))
            if not Ms > 0.0:
                raise _bad(T("the moving mass is too heavy for this pull angle and friction (μ_k sin β > cos β): Coulomb's "
                             "friction gives the slide down no consistent acceleration"))

            # Within a segment the block moves with the sign s and the thread is taut or slack; the heat's rate and the
            # spring's force go on smoothly past the segment's end (s v and k u, not |v| and k u^+): the solver's last
            # step reaches past the event that ends the segment, and a kink inside that step costs it its order (up to
            # 2e-6 of the energy at rtol 1e-11, more or less as the last step falls: found on 2026-12-24 by a test
            # that passed on one processor and failed on another).
            if slack is None:
                slack = self._u(t, x) < 0.0
            k_seg = 0.0 if slack else self.k

            def rhs(tt, y, s=s, Ms=Ms, k_seg=k_seg):
                F = k_seg * self._u(tt, y[0])
                Fn = F * cb - self.Wt
                Nn = self.Nq0 - F * sb
                a = (Fn - s * (mk * Nn)) / Ms
                Nr = Nn + self.m_mov * a * cb * sb if sb else Nn
                return [y[1], a, F * self.V * cb, mk * Nr * (s * y[1])]

            def ev_v(tt, y, s=s):
                return y[1]
            ev_v.terminal, ev_v.direction = True, -s

            def ev_u(tt, y):
                return self._u(tt, y[0])

            def ev_n(tt, y, s=s, Ms=Ms, k_seg=k_seg):
                F = k_seg * self._u(tt, y[0])
                Nn = self.Nq0 - F * sb
                a = (F * cb - self.Wt - s * (mk * Nn)) / Ms
                return Nn + self.m_mov * a * cb * sb
            ev_n.terminal, ev_n.direction = True, -1
            if sb > 0.0 and ev_n(t, [x, v]) < -1e-12 * (abs(self.Nq0) + abs(self._force(t, x))):
                self.events.append(("lift", t))      # heavy moving parts, sliding down with the block, lift it at once
                break
            # the thread's next change: taut -> slack (u falls through 0) or slack -> taut (u rises through 0). A segment
            # that starts on u = 0 must not end there again: a step may not leap over the whole arc of u to its next
            # zero. Taut, u and v change on the time 1/omega; slack, x'' is constant, so u falls until v = V.
            ev_u.terminal, ev_u.direction = True, (1 if slack else -1)
            max_step = math.sqrt(Ms / self.k) if k_seg > 0.0 else math.inf
            if slack:
                a_s = rhs(t, [x, v, W, Q])[1]
                if v > self.V and a_s < 0.0:
                    max_step = (v - self.V) / -a_s
            # one period at a time: a stop inside a step is found after the integration, which should not run far past it
            window = 2.0 * math.pi * max_step if k_seg > 0.0 else math.inf
            if v == 0.0 and s < 0 and k_seg > 0.0 and self.V > 0.0:
                # it slides back for 2 |a| Ms / (k V cos^2 beta): not leapt over, and one of round-off's size (v only
                # touched 0: mu_s = mu_k) is a rest of that size, after which it is judged anew
                arc = -rhs(t, [x, v, W, Q])[1] * Ms / (self.k * self.V * cb * cb)
                if arc < 1e-9 * max_step:
                    t1 = min(t + 1e-9 * max_step, self.t_end)
                    self.segments.append((t, t1, "stick", 0, (x, W, Q)))
                    W += self._stick_work(t, t1, x)
                    t, state = t1, "rest"
                    continue
                max_step = min(max_step, arc)
            scale_v = max(self.V, abs(v), math.sqrt(max(self.Fs, self.Wt, 1e-12) / self.M * 1e-3), 1e-9)
            ends = [ev_v] + ([ev_u] if self.k > 0 else []) + ([ev_n] if sb > 0.0 else [])

            # On a taut thread the block may stop, the thread go slack or the block lift for less than one step (a hand
            # much faster than omega (mu_s - mu_k) N/k: v dips below 0 by a sliver once a cycle): the ends' functions
            # then have the same sign at both ends of the step and solve_ivp sees nothing. Their extrema are far from
            # one another (half a period), so they are looked at instead: v's at a = 0, u's and N's at v = V, which may
            # lie at or beyond the segment's end (V = 0: at the stop itself), so u and N are looked at there too.
            def ex_a(tt, y, s=s):
                return s * rhs(tt, y)[1]
            ex_a.direction = 1

            def ex_low(tt, y):
                return self.V - y[1]
            ex_low.direction = 1

            def ex_high(tt, y):
                return self.V - y[1]
            ex_high.direction = -1
            dips = []
            if k_seg > 0.0:
                dips = [(0, ex_a, s), (1, ex_low, 1)] + ([(2, ex_high, 1)] if sb > 0.0 else [])
            sol = integrate.solve_ivp(rhs, (t, min(self.t_end, t + window)), [x, v, W, Q], method="DOP853",
                                      rtol=self.rtol, atol=[self.rtol * scale_v * 1e-3, self.rtol * scale_v * 1e-3,
                                                            self.rtol * 1e-9, self.rtol * 1e-9], dense_output=True,
                                      events=ends + [d[1] for d in dips], max_step=max_step)
            t1, end = float(sol.t[-1]), None      # the segment's end and which of ``ends`` made it (None: the window's)
            if sol.status == 1:
                end = next(i for i in range(len(ends)) if len(sol.t_events[i]) and sol.t_events[i][-1] == sol.t[-1])
            for (i, _, sg), tx in zip(dips, sol.t_events[len(ends):]):
                f = ends[i]
                for te in [*tx, t1]:
                    if t < te and (te < t1 or (te == t1 and i != end)) and sg * f(te, sol.sol(te)) < 0.0:
                        lo = max([float(q) for q in sol.t if q < te and sg * f(q, sol.sol(q)) > 0.0], default=None)
                        if lo is not None:
                            t1, end = optimize.brentq(lambda q: f(q, sol.sol(q)), lo, float(te), xtol=1e-16,
                                                      rtol=4 * np.finfo(float).eps), i
                        break
            self.segments.append((t, t1, "slip", s, sol))
            t = t1
            x, v, W, Q = (float(q) for q in sol.sol(t1))
            if end is None:              # the window's or the run's end: the same slip goes on
                continue
            if ends[end] is ev_n:
                self.events.append(("lift", t))
                break
            if ends[end] is ev_v:
                v, slack = 0.0, None
                q = self._force(t, x)
                if self._holds(q):
                    state = "rest"
                    self.events.append(("stick", t))
                else:
                    sign = 1 if self._net(q)[0] > 0 else -1
                    self.events.append(("turn", t))
            else:                        # the thread went slack or taut: the slip goes on with the same sign
                slack = not slack
        else:
            raise coded(RuntimeError(T("the drag stopped advancing at t = {t:.6g} s ({n} segments)", t=t,
                                       n=_MAX_SEGMENTS)), "rigid.bad_input")
        self.t_last = t

    def _stick_work(self, t0, t1, x):
        if self.k == 0.0 or self.V == 0.0 or t1 <= t0:
            return 0.0
        u0, u1 = self._u(t0, x), self._u(t1, x)
        if u1 <= 0:
            return 0.0
        vc = self.V if self.beta == 0.0 else self.V * self.cb      # the extension's rate while the block rests
        if u0 < 0:   # the thread becomes taut at t_c
            t0 = t0 + (-u0) / vc
            u0 = 0.0
        return self.k * vc * (u0 + u1) * 0.5 * (t1 - t0)

    def at(self, t: float) -> np.ndarray:
        """(x, v, the hand's work, the heat) at the time t (after a «lift» the state where the run ended)."""
        if not self.segments:
            return np.zeros(4)
        for t0, t1, kind, s, pay in self.segments:
            if t <= t1:
                if kind == "slip":
                    return pay.sol(max(t, t0))
                x, W, Q = pay
                return np.array([x, 0.0, W + self._stick_work(t0, t, x), Q])
        t0, t1, kind, s, pay = self.segments[-1]
        return self.at(t1)

    def extension(self, t: float) -> float:
        return float(self._u(t, self.at(t)[0]))

    def spring_force(self, t: float) -> float:
        return float(self._force(t, self.at(t)[0]))

    def normal(self, t: float) -> float:
        """The block's normal force (N) at the time t (with the moving parts' inertia in a slanted pull's slip)."""
        x, v = self.at(t)[:2]
        q = self._force(t, x)
        Nn = self.Nq0 - q * self.sb
        for t0, t1, kind, s, _ in self.segments:
            if t <= t1:
                if kind == "slip" and self.sb > 0.0:
                    cb, sb, mk = self.cb, self.sb, self.mu_k
                    Ms = (self.block.mass + self.block.inertia_extra) + self.m_mov * (cb * (cb + s * mk * sb))
                    a = (q * cb - self.Wt - s * (mk * Nn)) / Ms
                    return float(Nn + self.m_mov * a * cb * sb)
                break
        return float(Nn)

    @property
    def phases(self) -> list:
        return [(t0, t1, kind, s) for t0, t1, kind, s, _ in self.segments]

    def ledger(self, t: float) -> dict:
        """The hand's work against the spring's, kinetic and potential energy and the friction heat (J; from t = 0);
        ``balance`` their difference (zero to the integration's tolerance)."""
        x, v, W, Q = self.at(t)
        u = self._u(t, x)
        Es = 0.5 * self.k * max(u, 0.0) ** 2 - 0.5 * self.k * max(self.u0, 0.0) ** 2
        Ek = 0.5 * self.M_E * v * v
        Ep = self.Wt * x
        return {"hand": W, "spring": Es, "kinetic": Ek, "potential": Ep, "heat": Q,
                "balance": W - Es - Ek - Ep - Q}

    def mean_force(self, t0: float, t1: float) -> float:
        """The spring's mean force over [t0, t1] (N): the hand's work over V cos(beta) (t1 - t0)."""
        if self.V == 0.0 or not t1 > t0:
            raise _bad(T("a mean force needs a moving hand and t1 > t0"))
        vc = self.V if self.beta == 0.0 else self.V * self.cb
        return (self.at(t1)[2] - self.at(t0)[2]) / (vc * (t1 - t0))
