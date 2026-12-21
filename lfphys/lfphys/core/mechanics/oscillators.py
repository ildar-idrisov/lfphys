# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Oscillators of the school bench: a sphere on a thread or a rod (the plane, spherical and conical pendulum) and a
helical spring with its own mass, driven or free, with dampers (AB4 design
``lfphys/sources/explore_AB4_2026-12-19_design.md`` §2.1, step E-OSC; the sources and checks:
``lfphys/sources/oscillators_2026-12-19.md``).

**The pendulum** (``Pendulum``). A sphere (``Bob``: diameter d = 2r, mass m) whose centre is at the distance l from a
fixed pivot, held by a suspension (``Suspension``) from the pivot to the bob's top, of length L = l - r: a thread
(massless, taut while its tension is positive) or a rigid rod (its own mass m_r, uniform, which may push). The bob is
taken as fixed to the suspension (it turns with it, as on a knot that holds it or on a rod); its spin about the
suspension's axis is zero and stays zero (no force has a moment about that axis). The configuration is the unit vector
u from the pivot to the bob's centre, in the engine's 3-D coordinates (x, z, y) with the vertical y LAST, upwards
(``core.mechanics.particle``); the motion is the angular velocity w (perpendicular to u). The bob and the suspension
form a body symmetric about u with the moment of inertia about the pivot, for axes perpendicular to u,

    I = m (l^2 + 2 r^2 / 5) + m_r L^2 / 3,

and since its spin about u is zero its angular momentum about the pivot is I w, so that (exactly, for any motion: the
plane, the spherical and the conical pendulum alike)

    du/dt = w x u,      (I + I_A) dw/dt = tau,

tau the moment about the pivot of the gravity, the buoyancy and the drag, I_A the fluid's added moment of inertia. A
fluid at rest around the pendulum (``particle.Medium``: density rho_f, the bob's added-mass coefficient C_A, the
viscosity mu) adds, as for ``particle.fly``: the buoyancy rho_f V g (exact for a fluid at rest) and the added mass C_A
rho_f V of the bob (its centre's translation; I_A gets C_A m_f l^2; a sphere turning about its centre carries no ideal
fluid with it); a rod with a mass adds its own buoyancy and the added mass of a circular cylinder in cross-flow, the
displaced mass per unit length (H. Lamb, Hydrodynamics, 4th ed., 1916, Art. 68: «the whole effect of the presence of
the fluid may be represented by an addition M' to the inertia per unit length of the cylinder», M' = pi a^2 rho),
I_A += m_rf L^2 / 3. A massless thread has neither (its mass and its displaced fluid are both neglected: stated).
The drags are declared laws (they are models, outside the core): the bob's F = -(1/2) rho_f C_d(Re) A |v| v at its
centre's speed v = l |w| (``bob_cd``: a function of Re = rho_f v d / mu, e.g. Morrison's sphere curve
``theories.models.drag_quadratic.cd_standard``), and the suspension's, element by element at its own speed s |w| (s
from the pivot; every element moves normal to the suspension, in cross-flow), F' = -(1/2) rho_f C_d(Re_s) d_s (s |w|)^2
per unit length (``line_cd``: e.g. ``theories.models.drag_cylinder.cd_cross``), so that

    tau_bob = -(1/2) rho_f C_d A l^3 |w| w,     tau_line = -(1/2) rho_f d_s |w| w int_0^L C_d(s |w| d_s / nu) s^3 ds,

the integral by Gauss-Legendre quadrature on ``nodes`` points (48 by default; against adaptive quadrature within 1e-6
for the correlations of the bench: tests). The gravity's moment is -G (u x e_y) with G = (m - m_f) g l + (m_r - m_rf)
g L / 2 (g a number, or ``earth_frame.normal_gravity`` at a latitude, passed by the caller).

**The tension** in the suspension at the bob (the force along u that it exerts, positive when it pulls), from the
bob's own equation of motion along u:

    T = (m + C_A m_f) l |w|^2 + (m - m_f) g cos(theta),     cos(theta) = -u_y.

A thread whose tension falls to zero goes slack: the run is refused there (``oscillator.slack``; a rod may push).

**The energy ledger.** The work of every force is carried in the state (as ``particle.fly``): the bob's drag, the
suspension's drag, the buoyancy and the added mass, so that E_k + E_p - W = E_0, E_k = I |w|^2 / 2 (the bob's
rotation included), E_p = g (m l + m_r L / 2)(u_y + 1) (zero at the lowest position), is a running check of the
integration (``Swing.energy_balance``, ``Swing.ledger``).

**Integration**: DOP853 with dense output (rtol 1e-11 by default, atol from the run's scales), events located by the
integrator: the highest points of the bob's path (``high``: the turning points of a swing; none on a level circle,
where they would be round-off), the lowest (``low``), the
crossings of the vertical plane through the pivot normal to the start's direction (``zero``: a light gate under the
pivot; ``top``: the same plane above the pivot, a pendulum going over the top) and full turns about the vertical
(``lap``: a conical or spherical pendulum, counted in the sense of its start). **Closed forms** (the references of the
checks, without drag): the period at the amplitude theta_0, T = (2 pi / omega_0) 2 K(m) / pi, m = sin^2(theta_0 / 2),
omega_0^2 = G / (I + I_A) (``core.elliptic``); the conical pendulum's rate phi'^2 = G / ((I + I_A) cos theta) and
tension; for a point bob in vacuum T = 2 pi sqrt(h / g), the tension m g L / h.

**Not in the model (stated):** the thread's stretch, sag and curvature under its own drag (a straight suspension;
an estimate: the drag's load turns a 0.3 mm thread's end by about 1e-4 rad at a 10° swing of 1 m, 1e-3 at 90°), its
twist, the pivot's friction and
recoil; the bob turning with the thread: on a flexible point attachment the bob is a second pendulum of length r whose
slow mode's period differs by about 0.08 (r / l)^3 (``double_pendulum_correction``, computed: 1.6e-7 for a 25.4 mm bob
at 1 m, 2.4e-4 for a 60 mm ball at 0.2 m); the quasi-steady drag
(the steady C_d(Re) at the instantaneous Re, no history force: its size bounded along a run by Basset's kernel,
``Swing.history_bound``, as ``core.mechanics.drag.history_bound``); the added mass's coefficient C_A = 1/2 (Magnaudet,
Rivero & Fabre 1995, as ``particle``): Stokes's theory of a sphere oscillating with an amplitude small against its
radius gives instead the fraction 1/2 + 9/(4 beta a) of the displaced mass and a viscous force (Lamb 1916, Art. 356,
eq. (26), beta^2 = sigma / 2 nu: ``stokes_sphere``), a band for a world to show; the fluid's motion set up by the
bob's earlier passes (the fluid is at rest at every instant: its wake met again on a plane swing's return, the swirl a
conical pendulum builds up along its circle, are not followed; they change the bob's speed through the fluid after its
first pass, and so the drag).

**Held at rest** (``Pendulum.static_pull``): the force that holds the pendulum at rest at a polar angle, applied at
the bob's centre in the suspension's vertical plane at a given angle above the horizontal, from the balance of the
moments about the pivot, G sin(theta) = F l cos(theta - alpha), and the tension at the bob from the bob's balance along
u, T = (m - m_f) g cos(theta) + F sin(theta - alpha) (a school dynamometer pulling the bob sideways).

**The spring** (``Spring``, ``SpringOscillator``). A uniform helical spring of stiffness k, own mass m_s (uniform
along the coil) and initial tension F_0 (a close-wound spring does not extend under F <= F_0), hung from a support at
its top s = 0 (s the fraction of the coil), an end mass m at s = 1 with dampers (``Disc``: the added mass and the
buoyancy of each come with it). In the support's frame (the support moving up by y(t), ``Eccentric``) the extension w(s,
t) obeys the wave equation with a uniform inertial force, the tension being F_0 + k dw/ds:

    m_s w_tt = k w_ss + m_s (g + y''),    M w_tt(1) = -F_0 - k w_s(1) + (m - m_f) g + M y'' + F_d(V),

M = m + sum m_A the end's inertia (the dampers' added masses), V the end's velocity in the fluid. The modes with a fixed
top are sin(x_n s), omega_n = x_n sqrt(k / m_s), x_n tan x_n = m_s / M (x_n in ((n - 1) pi, (n - 1) pi + pi / 2)),
orthogonal with the weight m_s on (0, 1) and M at s = 1; the motion is their sum about the static state (the
fundamental from x tan x = m_s/M and the higher ones, so a jerked start shows them), each mode driven by the
projection of the inertial force and of the dampers' forces. The second method is a chain of N point masses (N springs
of stiffness N k, masses m_s/N, the end node m_s/(2N) + M), integrated in time (``SpringChain``), whose frequencies
and motion converge to the continuum's as N^-2 (Richardson). The static state: the tension F(s) = W' + m_s g (1 - s),
W' = (m - m_f) g, the end's extension (W' - F_0 + m_s g / 2) / k while every coil is open (W' > F_0); a coil closes
where the tension falls to F_0, which a run refuses (``oscillator.coils_closed``): the closed coils' contact is not
modelled. The maker's max. load is a refusal (``oscillator.max_load``): the static end force above it, or the end
force during a run (``check_load``). An open coil (``Spring.wound`` "open": its turns apart, F_0 = 0) hung by its ends
cannot push: a run refuses a tension that falls to zero (``oscillator.spring_slack``; its compression is not modelled).
The static extension along the coil (``static_profile``) and the spring's own extension hung without a load
(``Spring.self_stretch``, (m_s g - F_0)^+^2 / (2 m_s g k): what a ruler adds to the closed length before a load is
hung) are closed forms of the same static state.

**The coil's wire and mass** (``helical_coil``), for a spring whose maker prints only k and its size: the classical
rate of a closely coiled helical spring, k = G d^4 / (8 D^3 N), solved for the wire d of a close-wound coil of a given
closed length (N d = L_c) or of an open coil of N turns, the mass rho (pi d^2 / 4) pi D N (Ilijic, Babic, Ivrlac &
DeBenedictis, arXiv:2510.16960 (2025), eq. (34), the thin-wire approximation; spring steel G ~ 80 GPa). A quadratic
damper's energy loss per period of a harmonic motion, (16/3) c X / M (``quadratic_damping_loss``), sizes a drag left
out.

**The driven steady state.** The first-harmonic balance of the continuum (``harmonic_balance``): with the support's
motion Y cos(omega t) and the dampers' quadratic forces replaced by the equivalent linear coefficient b = (8 / 3 pi) c
omega X (c = (1/2) rho C_d A, X the end's amplitude; the first Fourier coefficient of c |v| v), the end's amplitude is

    X = Y k beta / |k beta cos(beta) - (M omega^2 - i omega b) sin(beta)|,      beta = omega sqrt(m_s / k),

solved for X (Brent); the time integration to the steady state (``steady_state``) is the second method (tests: within
1e-5 of the amplitude for a disc in air, measured 1.5e-7-9e-7; within 1e-3 at Q ~ 7, a disc in water, measured
1.8e-4, where the higher harmonics count). A quadratic damper's resonance width depends on the drive's amplitude.

**Dampers** (``Disc``): a thin disc moving broadside, F = -(1/2) rho C_d A |V| V with a declared C_d (a measured
constant: ``theories.models.drag_cylinder.CD_DISC``), its added mass (8/3) rho a^3 (Lamb 1916, Art. 102, eq. (20):
«2T = 8/3 ρa³U²», «The effective addition to the inertia of the disk is therefore 2/π (= ·6366) times the mass of a
spherical portion of the fluid, of the same radius»: exact in potential flow) and its buoyancy rho V g (its volume from
its thickness). The disc is fixed to the end mass; its own mass is part of m.

**Not in the spring's model (stated):** the coil's own air drag and internal damping; the coil's torsion and sideways
motion (a vertical motion only); the eccentric's motion as pure Y cos(omega t) (a Scotch yoke: a crank with a
connecting rod adds harmonics of order Y / l_rod); the motor's own dynamics (the motion is imposed); the disc's drag in
oscillating flow taken as quasi-steady (the run reports the Keulegan-Carpenter number 2 pi X / D); the surface forces
where a disc's rod crosses a water surface.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from scipy import integrate, linalg, optimize

from lfphys.codes import coded
from lfphys.i18n import T

from .. import elliptic
from .drag import basset_integral
from .earth_frame import normal_gravity
from .particle import G_STANDARD, Medium

ABOUT = {
    "layer": "core", "kind": "numerical solution",
    "title": T("Oscillators: the pendulum on a thread or a rod, the spring with its own mass, dampers"),
    "statement": T("A sphere on a thread or a rigid rod about a fixed pivot, in any motion (plane, spherical, "
                   "conical): du/dt = w × u, (I + I_A)·dw/dt = τ, with I = m(l² + 2r²/5) + m_r·L²/3, the gravity at "
                   "a given g (e.g. the WGS 84 normal gravity at a latitude), the buoyancy and the added mass of a "
                   "fluid at rest, the bob's drag ½ρC_d(Re)A|v|v and the suspension's drag element by element "
                   "(declared drag laws), the tension at the bob computed and a slack thread refused; DOP853 with "
                   "events (the turning points, the crossings of the vertical, full turns) and the work of every "
                   "force carried, E_k + E_p − W = E₀ checked; the closed forms 2K(m)/π and the conical pendulum's "
                   "rate and tension as references. A uniform helical spring with its own mass, an initial tension "
                   "and the maker's max. load, an end mass, a support driven by an eccentric, dampers (a disc "
                   "broadside with its added mass 8ρa³/3): the motion by the continuum's modes (x·tan x = m_s/M and "
                   "the higher ones), a chain of N masses as the second method, the driven steady state by harmonic "
                   "balance and by time integration."),
    "validity": T("rigid-body pendulum: the bob turns with its suspension (a flexible point attachment makes it a "
                  "second pendulum of length r: its period differs by about 0.08·(r/l)³, computed: 1.6·10⁻⁷ for a "
                  "25.4 mm bob at 1 m), no spin about the suspension, a straight inextensible suspension (no "
                  "stretch, sag or curvature under its drag), "
                  "a massless thread has no buoyancy or added mass, a fixed frictionless pivot; a fluid at rest at "
                  "every instant (the fluid's motion set up by the bob's earlier passes, its wake met again and a "
                  "swirl built up along a circle, is not modelled: it changes the bob's speed through the fluid, and "
                  "so the drag, after the first pass): the "
                  "buoyancy exact, the added mass with the given C_A (½ for a sphere; Stokes's small-amplitude theory "
                  "gives ½ + 9/(4βa), a band), the drag quasi-steady with the declared C_d(Re) at the instantaneous "
                  "Re (no history force: its size bounded by Basset's kernel along a run); the spring: a uniform "
                  "linear coil in vertical motion only, no internal damping or coil drag, the coils' contact not "
                  "modelled (refused), the support's motion imposed as Y·cos ωt; the dampers' drag quasi-steady (the "
                  "Keulegan–Carpenter number reported); harmonic balance keeps the first harmonic only; numerical "
                  "error at the default tolerances (tests): the periods from the events within 2·10⁻⁹ of 2K(m)/π, "
                  "the energy balance within 2·10⁻⁸ of E₀ over 100 periods with drag; the modal series truncated at "
                  "the stated number of modes (its error measured against the chain of masses)"),
    "basis": ["Newton, Philosophiae Naturalis Principia Mathematica (1687); Euler's equations of a rigid body",
              T("the pendulum's period by the complete elliptic integral K(m), m = sin²(θ₀/2): NIST DLMF §19.2, §22 "
                "(core.elliptic)"),
              T("H. Lamb, Hydrodynamics, 4th ed. (Cambridge 1916): Art. 68 (the added mass of a circular cylinder), "
                "Art. 102 eq. (20) (the added mass 8ρa³/3 of a disc moving broadside), Art. 356 eq. (26) (Stokes's "
                "oscillating sphere)"),
              T("the added mass of a sphere, C_A = ½, also at finite Reynolds numbers: Magnaudet, Rivero & Fabre, "
                "J. Fluid Mech. 284, 97 (1995)"),
              T("a uniform spring with an end mass: the wave equation of its extension and its modes x·tan x = m_s/M "
                "(derived for this engine; checked against a chain of N masses with Richardson extrapolation)"),
              T("harmonic balance with the equivalent linear damping 8cωX/(3π) of a quadratic damper (the first "
                "Fourier coefficient of c|v|v), checked against the time integration"),
              T("DOP853: Hairer, Nørsett, Wanner, Solving Ordinary Differential Equations I, 2nd ed. (Springer 1993), "
                "section II.10 (scipy.integrate.solve_ivp)")],
    "conflicts": [],
}

RTOL = 1e-11
#: the fluid's added mass per unit length of a circular cylinder in cross-flow, in displaced masses (Lamb 1916, Art. 68)
C_A_CYLINDER = 1.0
_EY = np.array([0.0, 0.0, 1.0])  # the vertical (x, z, y): y last, upwards


def _fin(*xs) -> bool:
    return all(np.all(np.isfinite(np.asarray(x, float))) for x in xs)


def _bad(text):
    return coded(ValueError(text), "oscillator.bad_input")


# ======================================================================================================================
# the pendulum
# ======================================================================================================================
@dataclass(frozen=True)
class Bob:
    """A spherical bob: its diameter (m, > 0) and mass (kg, > 0); ``Bob.sphere(d, density)`` from a density."""
    diameter: float
    mass: float
    name: str = "bob"

    def __post_init__(self):
        if not (_fin(self.diameter, self.mass) and self.diameter > 0 and self.mass > 0):
            raise _bad(T("a bob needs a finite diameter > 0 and a mass > 0 (given {d} m, {m} kg)",
                         d=float(self.diameter), m=float(self.mass)))

    @classmethod
    def sphere(cls, diameter: float, density: float, name: str = "bob") -> "Bob":
        """A solid sphere of the given diameter (m) and density (kg/m^3)."""
        if not (_fin(diameter, density) and density > 0 and diameter > 0):
            raise _bad(T("a bob needs a finite diameter > 0 and a density > 0"))
        return cls(float(diameter), float(density) * math.pi * diameter ** 3 / 6.0, name)

    @property
    def radius(self) -> float:
        return 0.5 * self.diameter

    @property
    def volume(self) -> float:
        return math.pi * self.diameter ** 3 / 6.0

    @property
    def area(self) -> float:
        return math.pi * self.diameter ** 2 / 4.0

    @property
    def density(self) -> float:
        return self.mass / self.volume


@dataclass(frozen=True)
class Suspension:
    """What holds the bob from the pivot to the bob's top: a thread (``rigid`` False: massless unless a mass is given,
    refused when slack) or a rod (``rigid`` True: may push). ``diameter`` (m, >= 0) for its drag and, with a mass, its
    buoyancy and added mass; ``mass`` (kg, >= 0) uniform along it."""
    diameter: float = 0.0
    mass: float = 0.0
    rigid: bool = False
    name: str = "thread"

    def __post_init__(self):
        if not (_fin(self.diameter, self.mass) and self.diameter >= 0 and self.mass >= 0):
            raise _bad(T("a suspension needs a finite diameter ≥ 0 and a mass ≥ 0"))

    @classmethod
    def thread(cls, diameter: float = 0.0, mass: float = 0.0) -> "Suspension":
        return cls(float(diameter), float(mass), False, "thread")

    @classmethod
    def rod(cls, diameter: float, mass: float) -> "Suspension":
        return cls(float(diameter), float(mass), True, "rod")


def stokes_sphere(diameter: float, omega: float, rho: float, mu: float) -> dict:
    """Stokes's sphere oscillating with a small amplitude at the angular frequency omega in a viscous fluid (Lamb
    1916, Art. 356, eq. (26)): X = -(4/3) pi rho a^3 (1/2 + 9/(4 beta a)) dU/dt - 3 pi rho a^3 sigma (1/(beta a) +
    1/(beta^2 a^2)) U, beta^2 = sigma / (2 nu). Returns the added-mass fraction of the displaced mass, the linear
    friction coefficient (kg/s), beta a and the Stokes layer's thickness 1/beta (m)."""
    if not (_fin(diameter, omega, rho, mu) and diameter > 0 and omega > 0 and rho > 0 and mu > 0):
        raise _bad(T("Stokes's oscillating sphere needs a diameter, a frequency, a density and a viscosity > 0"))
    a = 0.5 * diameter
    beta = math.sqrt(omega * rho / (2.0 * mu))
    return {"added_mass_fraction": 0.5 + 9.0 / (4.0 * beta * a),
            "friction": 3.0 * math.pi * rho * a * a * omega * (1.0 / beta + 1.0 / (beta * beta * a)),
            "beta_a": beta * a, "layer": 1.0 / beta}


def double_pendulum_correction(length: float, diameter: float, g: float = G_STANDARD) -> dict:
    """The size of the «bob turns with the thread» idealisation: a point-attached sphere (radius r, I_c = 2 m r^2 / 5)
    on a massless thread of length l - r is a double pendulum; its slow small-oscillation frequency (the eigenproblem
    K q = omega^2 M q, solved exactly) against the rigid one's omega^2 = g l / (l^2 + 2 r^2 / 5). Returns both periods,
    their ratio - 1, and the bob's tilt against the thread in the slow mode (theta_bob / theta_thread)."""
    if not (_fin(length, diameter, g) and diameter > 0 and length > 0.5 * diameter and g > 0):
        raise _bad(T("the length must exceed the bob's radius, the diameter and g must be > 0"))
    r = 0.5 * diameter
    L1 = length - r
    Mm = np.array([[L1 * L1, L1 * r], [L1 * r, r * r + 0.4 * r * r]])  # per unit mass
    Kk = np.array([[g * L1, 0.0], [0.0, g * r]])
    ev, vec = np.linalg.eig(np.linalg.solve(Mm, Kk))
    i = int(np.argmin(ev.real))
    w_slow = math.sqrt(float(ev[i].real))
    w_rigid = math.sqrt(g * length / (length * length + 0.4 * r * r))
    v = vec[:, i].real
    return {"T_double": 2 * math.pi / w_slow, "T_rigid": 2 * math.pi / w_rigid,
            "ratio_minus_1": w_rigid / w_slow - 1.0, "tilt": float(v[1] / v[0])}


class Pendulum:
    """A sphere on a thread or a rod about a fixed pivot (module docstring). ``length``: the pivot to the bob's centre
    (m); ``suspension``: ``Suspension`` (default a massless thread without drag); ``g`` (m/s^2); ``medium``: a fluid at
    rest (``particle.Medium``; None: vacuum); ``bob_cd``, ``line_cd``: drag laws C_d(Re) of the bob and of the
    suspension (functions of the Reynolds number, declared by the caller; they need the medium's viscosity);
    ``nodes``: the quadrature points along the suspension; ``latitude`` (degrees): g = the WGS 84 normal gravity
    there (``earth_frame.normal_gravity``) instead of ``g``. Refusals: ``oscillator.bad_input``."""

    def __init__(self, bob: Bob, length: float, *, suspension: Suspension | None = None, g: float = G_STANDARD,
                 medium: Medium | None = None, bob_cd=None, line_cd=None, nodes: int = 48,
                 latitude: float | None = None):
        if latitude is not None:
            g = normal_gravity(latitude)
        if not isinstance(bob, Bob):
            raise TypeError("bob must be an oscillators.Bob")
        sus = Suspension.thread() if suspension is None else suspension
        if not isinstance(sus, Suspension):
            raise TypeError("suspension must be an oscillators.Suspension")
        if medium is not None and not isinstance(medium, Medium):
            raise TypeError("medium must be a lfphys.core.mechanics.Medium")
        if not (_fin(length, g) and length > bob.radius and g > 0):
            raise _bad(T("the length to the bob's centre ({l} m) must exceed the bob's radius ({r} m), and g must be "
                         "> 0", l=float(length), r=bob.radius))
        if (bob_cd is not None or line_cd is not None) and (medium is None or medium.mu is None):
            raise _bad(T("a drag law needs a medium with its viscosity"))
        if line_cd is not None and not sus.diameter > 0:
            raise _bad(T("a suspension's drag law needs the suspension's diameter > 0"))
        if not (isinstance(nodes, int) and 4 <= nodes <= 1000):
            raise _bad(T("the quadrature along the suspension needs 4 to 1000 nodes"))
        self.bob, self.suspension, self.medium = bob, sus, medium
        self.l, self.g = float(length), float(g)
        self.L = self.l - bob.radius
        self.bob_cd, self.line_cd = bob_cd, line_cd
        rho = medium.rho if medium is not None else 0.0
        ca = medium.added_mass if medium is not None else 0.0
        self.rho = float(rho)
        self.nu = float(medium.mu / medium.rho) if (medium is not None and medium.mu and medium.rho > 0) else None
        m, l, L = bob.mass, self.l, self.L
        self.m_f = rho * bob.volume                        # the bob's displaced mass
        has_rod_fluid = sus.mass > 0 and sus.diameter > 0
        self.m_rf = rho * math.pi * sus.diameter ** 2 / 4.0 * L if has_rod_fluid else 0.0
        self.I_mech = m * (l * l + 0.4 * bob.radius ** 2) + sus.mass * L * L / 3.0
        self.I_add = ca * self.m_f * l * l + C_A_CYLINDER * self.m_rf * L * L / 3.0
        self.I_eff = self.I_mech + self.I_add
        self.Gm = g * (m * l + sus.mass * L / 2.0)          # the gravity's moment coefficient
        self.Bf = g * (self.m_f * l + self.m_rf * L / 2.0)  # the buoyancy's
        self.G = self.Gm - self.Bf
        self.C_A = ca
        if not self.G > 0:
            raise _bad(T("the pendulum floats in this medium (its weight does not exceed the buoyancy)"))
        x, wq = np.polynomial.legendre.leggauss(nodes)
        self._s = 0.5 * L * (x + 1.0)
        self._sw = 0.5 * L * wq * self._s ** 3          # weights of s^3 ds
        self._kb = 0.5 * rho * bob.area * l ** 3          # tau_bob = -kb Cd |w| w
        self._kl = 0.5 * rho * sus.diameter               # tau_line = -kl |w| w sum(Cd s^3 ds)

    # --- closed forms (the drag-free model) ---------------------------------------------------------------------------
    @property
    def omega0(self) -> float:
        """sqrt(G / (I + I_A)), rad/s: the small-amplitude angular frequency of the drag-free model."""
        return math.sqrt(self.G / self.I_eff)

    @property
    def T0(self) -> float:
        """2 pi / omega0, s."""
        return 2.0 * math.pi / self.omega0

    @property
    def T_simple(self) -> float:
        """2 pi sqrt(l / g), s: the point bob's small-amplitude period in vacuum."""
        return 2.0 * math.pi * math.sqrt(self.l / self.g)

    def period(self, theta0_deg: float) -> float:
        """The drag-free model's period at the amplitude theta0 (degrees, 0 < theta0 < 180): T0 2 K(m) / pi, m =
        sin^2(theta0 / 2)."""
        if not (_fin(theta0_deg) and 0.0 <= theta0_deg < 180.0):
            raise _bad(T("the amplitude must be between 0° and 180° (given {a}°)", a=float(theta0_deg)))
        mm = math.sin(math.radians(theta0_deg) / 2.0) ** 2
        return self.T0 * 2.0 * float(elliptic.ellipk(mm)) / math.pi

    def conical_rate(self, theta_deg: float) -> float:
        """phi' (rad/s) of the steady conical motion at the polar angle theta (0 < theta < 90°): phi'^2 = G / ((I +
        I_A) cos theta), the drag-free model."""
        th = self._theta_conical(theta_deg)
        return math.sqrt(self.G / (self.I_eff * math.cos(th)))

    def conical_period(self, theta_deg: float) -> float:
        """2 pi / phi'; for a point bob in vacuum 2 pi sqrt(h / g), h = l cos theta."""
        return 2.0 * math.pi / self.conical_rate(theta_deg)

    def conical_tension(self, theta_deg: float) -> float:
        """The tension (N) in steady conical motion: (m + C_A m_f) l phi'^2 sin^2 theta + (m - m_f) g cos theta; for a
        point bob in vacuum m g L / h."""
        th = self._theta_conical(theta_deg)
        w2 = (self.conical_rate(theta_deg) * math.sin(th)) ** 2
        return self._tension(w2, math.cos(th))

    def static_pull(self, theta_deg: float, *, angle_deg: float = 0.0) -> dict:
        """The pull that holds the pendulum at rest at the polar angle theta (degrees, 0 <= theta < 180): a force F
        (N) at the bob's centre in the suspension's vertical plane, pointing away from the vertical at ``angle_deg``
        above the horizontal (0: a horizontal pull, as a dynamometer held level; theta: across the suspension, the
        least pull). The balance of the moments about the pivot of the weight, the buoyancy and the pull (exact at
        rest): G sin(theta) = F l cos(theta - angle); the tension at the bob from the bob's own balance along u:
        T = (m - m_f) g cos(theta) + F sin(theta - angle). Returns {F, tension}. Refused: a pull without a moment
        against the weight's (cos(theta - angle) <= 0, ``oscillator.bad_input``); a thread whose tension would not be
        positive (``oscillator.slack``)."""
        if not (_fin(theta_deg, angle_deg) and 0.0 <= theta_deg < 180.0):
            raise _bad(T("the amplitude must be between 0° and 180° (given {a}°)", a=float(theta_deg)))
        th, al = math.radians(theta_deg), math.radians(angle_deg)
        arm = self.l * math.cos(th - al)
        if not arm > 1e-12 * self.l:
            raise _bad(T("a pull at {a}° above the horizontal has no moment about the pivot against the weight's at "
                         "θ = {theta}°", a=float(angle_deg), theta=float(theta_deg)))
        F = self.G * math.sin(th) / arm
        tension = (self.bob.mass - self.m_f) * self.g * math.cos(th) + F * math.sin(th - al)
        if not self.suspension.rigid and not tension > 0:
            raise coded(ValueError(T("the thread is slack when the bob is held so: its tension {F:.3g} N is not "
                                     "positive (a thread cannot push)", F=tension)), "oscillator.slack",
                        theta=float(theta_deg))
        return {"F": F, "tension": tension}

    def _theta_conical(self, theta_deg):
        if not (_fin(theta_deg) and 0.0 < theta_deg < 90.0):
            raise _bad(T("a conical pendulum needs a polar angle between 0° and 90° (given {a}°)", a=float(theta_deg)))
        return math.radians(theta_deg)

    def _tension(self, w2, cos_th):
        return (self.bob.mass + self.C_A * self.m_f) * self.l * w2 + (self.bob.mass - self.m_f) * self.g * cos_th

    # --- the drag laws ------------------------------------------------------------------------------------------------
    def bob_reynolds(self, omega):
        """The bob's Reynolds number at the angular speed |w| (rad/s): l |w| d / nu."""
        if self.nu is None:
            raise _bad(T("the Reynolds number needs the medium's viscosity"))
        return self.l * np.abs(np.asarray(omega, float)) * self.bob.diameter / self.nu

    def line_torque_factor(self, omega: float) -> float:
        """sum_j C_d(Re_j) s_j^3 ds_j (m^4): the quadrature of int_0^L C_d(s |w| d_s / nu) s^3 ds at |w| = omega."""
        if self.line_cd is None or omega <= 0.0:
            return 0.0
        re = self._s * omega * self.suspension.diameter / self.nu
        return float(np.dot(self._sw, np.asarray(self.line_cd(re), float)))

    # --- starts -------------------------------------------------------------------------------------------------------
    def release(self, theta0_deg: float, t_end: float, *, azimuth_deg: float = 0.0, speed: float = 0.0,
                rtol: float = RTOL) -> "Swing":
        """Released at the polar angle theta0 (degrees, 0 <= theta0 < 180) in the vertical plane of the azimuth (from
        the x axis towards z), with the bob's speed ``speed`` (m/s) in that plane towards the vertical (0: from rest);
        integrated over [0, t_end]."""
        if not (_fin(theta0_deg, azimuth_deg, speed) and 0.0 <= theta0_deg < 180.0):
            raise _bad(T("the amplitude must be between 0° and 180° (given {a}°)", a=float(theta0_deg)))
        th, ph = math.radians(theta0_deg), math.radians(azimuth_deg)
        e0 = np.array([math.cos(ph), math.sin(ph), 0.0])
        u0 = math.sin(th) * e0 - math.cos(th) * _EY
        tang = -(math.cos(th) * e0 + math.sin(th) * _EY)  # du/dtheta: towards the vertical for theta > 0
        return self.run(u0, speed * tang, t_end, rtol=rtol, e0=e0)

    def conical(self, theta_deg: float | None = None, *, t_end: float, radius: float | None = None,
                azimuth_deg: float = 0.0, sense: int = 1, rtol: float = RTOL) -> "Swing":
        """Started on the circle of the polar angle theta (degrees) or of the bob centre's ``radius`` (m) with this
        pendulum's own steady conical speed (``conical_rate``: exact without drag), counterclockwise seen from above
        for ``sense`` +1 (from x towards z), else clockwise."""
        if radius is not None:
            if not (_fin(radius) and 0.0 < radius < self.l):
                raise _bad(T("the circle's radius must be between 0 and the length ({l} m)", l=self.l))
            theta_deg = math.degrees(math.asin(radius / self.l))
        th = self._theta_conical(theta_deg)
        ph = math.radians(azimuth_deg)
        e0 = np.array([math.cos(ph), math.sin(ph), 0.0])
        ep = np.array([-math.sin(ph), math.cos(ph), 0.0]) * (1.0 if sense >= 0 else -1.0)
        u0 = math.sin(th) * e0 - math.cos(th) * _EY
        v0 = self.l * math.sin(th) * self.conical_rate(theta_deg) * ep
        return self.run(u0, v0, t_end, rtol=rtol, e0=e0)

    def run(self, u0, v0, t_end: float, *, rtol: float = RTOL, e0=None) -> "Swing":
        """The general start: u0 the direction from the pivot to the bob's centre (normalised), v0 the centre's
        velocity (m/s; its part along u0 is removed: the suspension is inextensible), integrated over [0, t_end].
        ``e0``: the horizontal direction whose normal plane through the pivot is the «zero» plane (default: u0's
        horizontal direction, else v0's)."""
        u0 = np.asarray(u0, float)
        v0 = np.asarray(v0, float)
        if u0.shape != (3,) or v0.shape != (3,) or not _fin(u0, v0, t_end, rtol) or np.linalg.norm(u0) == 0:
            raise _bad(T("the start needs a direction and a velocity of three finite components each"))
        if not (t_end > 0 and 0 < rtol < 1e-3):
            raise _bad(T("the run needs a duration > 0 and a tolerance in (0, 1e-3)"))
        u0 = u0 / np.linalg.norm(u0)
        v0 = v0 - (v0 @ u0) * u0
        w0 = np.cross(u0, v0) / self.l
        return Swing(self, u0, w0, float(t_end), float(rtol), e0)


class Swing:
    """An integrated run of a ``Pendulum`` (module docstring). State columns: u (3), w (3), the work of the bob's drag,
    of the suspension's drag, of the buoyancy and of the added mass. ``events``: {name: [record, ...]}."""

    PARTS = ("bob_drag", "line_drag", "buoyancy", "added_mass")

    def __init__(self, p: Pendulum, u0, w0, t_end, rtol, e0):
        self.p, self.u0, self.w0, self.t_end, self.rtol = p, u0, w0, t_end, rtol
        h = np.array([u0[0], u0[1], 0.0])
        v0 = p.l * np.cross(w0, u0)
        vh = np.array([v0[0], v0[1], 0.0])
        if e0 is None:
            e0 = h if np.linalg.norm(h) > 1e-12 else (vh if np.linalg.norm(vh) > 0 else np.array([1.0, 0.0, 0.0]))
        e0 = np.asarray(e0, float)
        self.e0 = e0 / np.linalg.norm(e0)
        perp = vh - (vh @ self.e0) * self.e0
        self.planar = bool(np.linalg.norm(perp) <= 1e-12 * max(1.0, np.linalg.norm(vh)))
        self.e_perp = None if self.planar else perp / np.linalg.norm(perp)
        E0 = 0.5 * p.I_mech * float(w0 @ w0) + p.Gm * (float(u0[2]) + 1.0)
        self.E0 = E0
        T0 = p._tension(float(w0 @ w0), -float(u0[2]))
        if not p.suspension.rigid and not T0 > 0:
            raise coded(ValueError(T("the thread is slack at the start: its tension {F:.3g} N is not positive "
                                     "(a thread cannot push; use a rod)", F=T0)), "oscillator.slack",
                        t=0.0, theta=math.degrees(math.acos(max(-1.0, min(1.0, -float(u0[2]))))))
        Ws = max(float(np.linalg.norm(w0)), math.sqrt(2.0 * max(E0, 0.0) / p.I_mech), 1e-9 * p.omega0)
        Es = max(E0, 1e-12 * p.Gm)
        As = min(1.0, max(math.sqrt(2.0 * max(E0, 0.0) / p.Gm), 1e-6))   # the angular amplitude's scale
        atol = np.concatenate([np.full(3, rtol * As), np.full(3, rtol * Ws), np.full(4, rtol * Es)])
        rhs = self._rhs
        ev = [self._ev_high, self._ev_low, self._ev_plane]
        names = ["high", "low", "plane"]
        if not self.planar:
            ev.append(self._ev_lap)
            names.append("lap")
        if not p.suspension.rigid:
            ev.append(self._ev_slack)
            names.append("slack")
        Y0 = np.concatenate([u0, w0, np.zeros(4)])
        sol = integrate.solve_ivp(rhs, (0.0, t_end), Y0, method="DOP853", rtol=rtol, atol=atol, dense_output=True,
                                  events=ev)
        if sol.status < 0:
            raise RuntimeError(T("the integration failed: {msg}", msg=str(sol.message)))
        self.sol = sol.sol
        self.nfev = int(sol.nfev)
        tmin = 1e-12 * max(t_end, p.T0)
        self.events = {"high": [], "low": [], "zero": [], "top": [], "lap": []}
        for name, te in zip(names, sol.t_events):
            for t in te:
                if t <= tmin:
                    continue
                rec = self.record(t)
                if name == "plane":
                    self.events["zero" if rec["r"][2] < 0 else "top"].append(rec)
                elif name == "lap":
                    if float(np.asarray(rec["u"]) @ self.e0) > 0:
                        self.events["lap"].append(rec)
                elif name == "slack":
                    raise coded(ValueError(T("the thread goes slack at t = {t:.4g} s (θ = {theta:.4g}°): its tension "
                                             "falls to zero; a thread cannot push", t=float(t),
                                             theta=rec["theta"])), "oscillator.slack")
                elif abs(self._height_curvature(t)) > 1e-9 * p.omega0 ** 2:
                    self.events[name].append(rec)   # an extreme of the height, not round-off on a level circle
        for k in self.events:
            self.events[k].sort(key=lambda r: r["t"])

    # --- equations of motion ------------------------------------------------------------------------------------------
    def _accel(self, u, w):
        """(dw/dt, the torques of the bob's drag, of the line's drag, of the buoyancy) at the state."""
        p = self.p
        uh = u / math.sqrt(float(u @ u))
        c = np.cross(uh, _EY)
        wn = math.sqrt(float(w @ w))
        tD = np.zeros(3)
        tL = np.zeros(3)
        if wn > 0.0:
            if p.bob_cd is not None:
                re = p.l * wn * p.bob.diameter / p.nu
                tD = -p._kb * float(p.bob_cd(re)) * wn * w
            if p.line_cd is not None:
                tL = -p._kl * wn * p.line_torque_factor(wn) * w
        tB = p.Bf * c
        tau = -p.Gm * c + tB + tD + tL
        tau = tau - (tau @ uh) * uh
        return tau / p.I_eff, tD, tL, tB

    def _rhs(self, t, Y):
        u, w = Y[:3], Y[3:6]
        wd, tD, tL, tB = self._accel(u, w)
        dY = np.empty(10)
        dY[:3] = np.cross(w, u)
        dY[3:6] = wd
        dY[6] = tD @ w
        dY[7] = tL @ w
        dY[8] = tB @ w
        dY[9] = -self.p.I_add * float(wd @ w)
        return dY

    def _height_curvature(self, t):
        """d^2 u_y / dt^2 at t (1/s^2): zero on a level circle, where the events «high» and «low» are round-off."""
        Y = self.sol(float(t))
        u, w = Y[:3], Y[3:6]
        wd = self._accel(u, w)[0]
        return float((np.cross(wd, u) + np.cross(w, np.cross(w, u)))[2])

    def _ev_high(self, t, Y):
        return float(np.cross(Y[3:6], Y[:3])[2])
    _ev_high.direction = -1

    def _ev_low(self, t, Y):
        return float(np.cross(Y[3:6], Y[:3])[2])
    _ev_low.direction = 1

    def _ev_plane(self, t, Y):
        return float(Y[:3] @ self.e0)
    _ev_plane.direction = 0

    def _ev_lap(self, t, Y):
        return float(Y[:3] @ self.e_perp)
    _ev_lap.direction = 1

    def _ev_slack(self, t, Y):
        u, w = Y[:3], Y[3:6]
        return self.p._tension(float(w @ w), -float(u[2]) / math.sqrt(float(u @ u)))
    _ev_slack.direction = -1
    _ev_slack.terminal = True

    # --- the state ----------------------------------------------------------------------------------------------------
    def _Y(self, t):
        t = np.asarray(t, float)
        if np.any(t < 0) or np.any(t > self.t_end * (1 + 1e-15) + 1e-300):
            raise ValueError(T("time {t} s is outside the run [0, {end}] s", t=float(np.max(np.abs(t))),
                               end=float(self.t_end)))
        return np.asarray(self.sol(np.clip(t, 0.0, self.t_end)))

    def state(self, t) -> dict:
        """At time(s) t: u (the unit vector to the bob's centre), w (rad/s), r = l u (the bob's centre, m; (x, z, y)
        with y up), v (m/s), theta (degrees from the downward vertical), angle (degrees: the signed angle in the
        start's vertical plane, positive towards e0), phi (the azimuth, degrees), omega |w|, the tension (N), W (the
        work of each part, J: ``PARTS``), E_k, E_p (J)."""
        Y = self._Y(t)
        one = Y.ndim == 1
        Y = Y[:, None] if one else Y
        u = Y[:3].T
        u = u / np.linalg.norm(u, axis=1)[:, None]
        w = Y[3:6].T
        p = self.p
        v = p.l * np.cross(w, u)
        w2 = np.einsum("ij,ij->i", w, w)
        cos_th = -u[:, 2]
        out = {"t": np.asarray(t, float), "u": u, "w": w, "r": p.l * u, "v": v,
               "theta": np.degrees(np.arccos(np.clip(cos_th, -1.0, 1.0))),
               "angle": np.degrees(np.arctan2(u @ self.e0, -u[:, 2])),
               "phi": np.degrees(np.arctan2(u[:, 1], u[:, 0])), "omega": np.sqrt(w2),
               "tension": p._tension(w2, cos_th), "W": Y[6:10].T,
               "E_k": 0.5 * p.I_mech * w2, "E_p": p.Gm * (u[:, 2] + 1.0)}
        if one:
            out = {k: (val[0] if (isinstance(val, np.ndarray) and val.ndim >= 1 and k != "t") else val)
                   for k, val in out.items()}
        return out

    def record(self, t: float) -> dict:
        """The state at t as plain numbers."""
        s = self.state(float(t))
        return {"t": float(t), "u": [float(c) for c in s["u"]], "r": [float(c) for c in s["r"]],
                "v": [float(c) for c in s["v"]], "theta": float(s["theta"]), "angle": float(s["angle"]),
                "phi": float(s["phi"]), "omega": float(s["omega"]), "tension": float(s["tension"]),
                "radius": float(math.hypot(s["r"][0], s["r"][1]))}

    def sample(self, rate: float = 120.0, include_end: bool = False) -> dict:
        """``state`` at t_k = k / rate (k = 0, 1, ...; with the end if ``include_end``)."""
        if not (_fin(rate) and rate > 0):
            raise ValueError(T("the sampling rate must be > 0 per second"))
        n = int(math.floor(self.t_end * rate * (1 + 1e-15))) + 1
        t = np.arange(n) / float(rate)
        t = t[t <= self.t_end]
        if include_end and t[-1] < self.t_end:
            t = np.append(t, self.t_end)
        return self.state(t)

    def ledger(self, t=None) -> dict:
        """The energy at t (default the end): E_k, E_p, E = E_k + E_p, E0, the energy lost to each part (-W: the bob's
        drag, the suspension's drag; the buoyancy's and the added mass's work, which are returned when the motion
        returns), and the residual E - W - E0 (the running check)."""
        t = self.t_end if t is None else float(t)
        s = self.state(t)
        W = s["W"]
        E = float(s["E_k"] + s["E_p"])
        out = {"t": t, "E_k": float(s["E_k"]), "E_p": float(s["E_p"]), "E": E, "E0": self.E0,
               "lost_bob_drag": -float(W[0]), "lost_line_drag": -float(W[1]), "W_buoyancy": float(W[2]),
               "W_added_mass": float(W[3])}
        out["residual"] = E - float(np.sum(W)) - self.E0
        return out

    def energy_balance(self, n: int = 2001) -> float:
        """The largest |E_k + E_p - W - E_0| / E_0 over n equally spaced times and the events."""
        tt = np.unique(np.concatenate([np.linspace(0.0, self.t_end, n),
                                       [r["t"] for recs in self.events.values() for r in recs]]))
        s = self.state(tt)
        res = s["E_k"] + s["E_p"] - s["W"].sum(axis=1) - self.E0
        return float(np.max(np.abs(res)) / max(self.E0, 1e-300))

    # --- computed results ---------------------------------------------------------------------------------------------
    def periods(self, kind: str = "zero") -> dict:
        """Full periods from the events: ``zero`` (the light gate: every second crossing of the vertical, the same
        direction) or ``high`` (every second turning point, the same side) or ``lap`` (successive full turns). Returns
        t (the end of each period), T (s) and the mean over all of them."""
        if kind not in ("zero", "high", "lap"):
            raise ValueError(T("the periods are counted from «zero», «high» or «lap» events"))
        ts = np.array([r["t"] for r in self.events[kind]])
        step = 1 if kind == "lap" else 2
        if kind == "lap":
            ts = np.concatenate([[0.0], ts])
        if ts.size <= step:
            return {"t": np.array([]), "T": np.array([]), "mean": float("nan"), "n": 0}
        Ts = ts[step:] - ts[:-step]
        n = (ts.size - 1) // step
        return {"t": ts[step:], "T": Ts, "mean": float((ts[n * step] - ts[0]) / n), "n": int(n)}

    def amplitudes(self) -> dict:
        """The polar angle (degrees) at each turning point (``high`` events) and its time."""
        return {"t": np.array([r["t"] for r in self.events["high"]]),
                "theta": np.array([r["theta"] for r in self.events["high"]])}

    def reynolds(self, t=None) -> np.ndarray:
        """The bob's Reynolds number at times t (default 2001 equally spaced)."""
        t = np.linspace(0.0, self.t_end, 2001) if t is None else np.asarray(t, float)
        return self.p.bob_reynolds(self.state(t)["omega"])

    def drag_share_outside(self, part: str, re_range, n: int = 4001) -> dict:
        """The share of a drag's dissipated work done at Reynolds numbers outside ``re_range`` (lo, hi), by the
        trapezoidal rule on n equally spaced times: ``part`` "bob" (the bob's Re) or "line" (every element of the
        suspension at its own Re). Returns the share, the work (J) and the Re range met."""
        p = self.p
        lo, hi = float(re_range[0]), float(re_range[1])
        t = np.linspace(0.0, self.t_end, int(n))
        om = self.state(t)["omega"]
        if part == "bob":
            if p.bob_cd is None:
                raise ValueError(T("this pendulum has no drag law for this part"))
            re = p.bob_reynolds(om)
            pw = np.array([p._kb * float(p.bob_cd(r)) * o ** 3 if o > 0 else 0.0 for r, o in zip(re, om)])
            out_pw = np.where((re < lo) | (re > hi), pw, 0.0)
            rem = (float(re.min()), float(re.max()))
        elif part == "line":
            if p.line_cd is None:
                raise ValueError(T("this pendulum has no drag law for this part"))
            pw = np.zeros_like(om)
            out_pw = np.zeros_like(om)
            rmax = 0.0
            for i, o in enumerate(om):
                if o <= 0:
                    continue
                re = p._s * o * p.suspension.diameter / p.nu
                pj = p._kl * o ** 3 * p._sw * np.asarray(p.line_cd(re), float)
                pw[i] = pj.sum()
                out_pw[i] = pj[(re < lo) | (re > hi)].sum()
                rmax = max(rmax, float(re.max()))
            rem = (0.0, rmax)
        else:
            raise ValueError(T("the part is «bob» or «line»"))
        Wt = float(np.trapezoid(pw, t))
        return {"share": float(np.trapezoid(out_pw, t) / Wt) if Wt > 0 else 0.0, "work": Wt, "re_range_met": rem}

    def acceleration(self, t) -> np.ndarray:
        """The bob centre's acceleration (m/s^2) at times t, (n, 3): l (dw/dt x u + w x (w x u))."""
        t = np.atleast_1d(np.asarray(t, float))
        Y = self._Y(t).reshape(10, -1)
        out = np.empty((t.size, 3))
        for k in range(t.size):
            u, w = Y[:3, k], Y[3:6, k]
            wd = self._accel(u, w)[0]
            out[k] = self.p.l * (np.cross(wd, u) + np.cross(w, np.cross(w, u)))
        return out

    def history_bound(self, n: int = 4000) -> dict:
        """Basset's history force along the swing (the bob a sphere in the medium, the fluid at rest, the history
        before t = 0 steady: ``core.mechanics.drag``) and its bound B(t) >= |F_H| for every positive kernel below
        Basset's, on a uniform grid of n steps: the work Basset's own force would do, the bound int B |v| dt on the
        work of any such history force, and both against the drags' work. Needs a medium with a viscosity."""
        p = self.p
        if p.medium is None or p.nu is None:
            raise ValueError(T("the Reynolds number needs the fluid's density, viscosity and the diameter"))
        a_r = p.bob.radius
        K = 6.0 * a_r * a_r * math.sqrt(math.pi * p.medium.mu * p.rho)
        t = np.linspace(0.0, self.t_end, int(n) + 1)
        acc = self.acceleration(t)
        F = -K * basset_integral(t, acc)
        B = K * basset_integral(t, np.linalg.norm(acc, axis=1))
        v = self.state(t)["v"]
        W_basset = float(np.trapezoid(np.einsum("ij,ij->i", F, v), t))
        W_bound = float(np.trapezoid(B * np.linalg.norm(v, axis=1), t))
        led = self.ledger()
        drag = led["lost_bob_drag"] + led["lost_line_drag"]
        return {"t": t, "F": F, "B": B, "K": K, "W_basset": W_basset, "W_bound": W_bound, "drag_lost": drag,
                "bound_over_drag": W_bound / drag if drag > 0 else float("inf"),
                "B_over_weight": float(np.max(B)) / (p.bob.mass * p.g)}


# ======================================================================================================================
# the spring
# ======================================================================================================================
@dataclass(frozen=True)
class Spring:
    """A uniform helical extension spring: the stiffness ``k`` (N/m, the slope of F(x) once it extends), its own mass
    ``mass`` (kg), the ``initial_tension`` F_0 (N; a close-wound spring does not extend under F <= F_0), the maker's
    ``max_load`` (N; None: not given), its unloaded ``length`` (m; for drawing) and how it is ``wound``: "close" (its
    coils touch at F <= F_0: a run refuses a coil that closes, ``oscillator.coils_closed``) or "open" (an open coil,
    no initial tension: hung by its ends it cannot push, so a run refuses a tension that falls to zero,
    ``oscillator.spring_slack``; its compression is not modelled)."""
    k: float
    mass: float = 0.0
    initial_tension: float = 0.0
    max_load: float | None = None
    length: float = 0.0
    name: str = "spring"
    wound: str = "close"

    def __post_init__(self):
        if not (_fin(self.k, self.mass, self.initial_tension, self.length) and self.k > 0 and self.mass >= 0
                and self.initial_tension >= 0 and self.length >= 0) or \
                (self.max_load is not None and not (_fin(self.max_load) and self.max_load > 0)):
            raise _bad(T("a spring needs k > 0, a mass ≥ 0, an initial tension ≥ 0, a length ≥ 0 and a max. "
                         "load > 0"))
        if self.wound not in ("close", "open") or (self.wound == "open" and self.initial_tension != 0.0):
            raise _bad(T("a spring is wound «close» or «open», and an open coil has no initial tension"))

    def self_stretch(self, g: float = G_STANDARD) -> float:
        """The extension (m) of the spring hung by its top under its own weight alone (no end load): the integral of
        (F(s) - F_0)^+ / k over the coil with F(s) = m_s g (1 - s), that is (m_s g - F_0)^+^2 / (2 m_s g k): the
        length a ruler reads from the unloaded hanging spring is the closed (or free) length plus this."""
        if not (_fin(g) and g > 0):
            raise _bad(T("the end mass and g must be > 0"))
        w = self.mass * g
        if w <= self.initial_tension or w == 0.0:
            return 0.0
        return (w - self.initial_tension) ** 2 / (2.0 * w * self.k)


#: the shear modulus (Pa) and density (kg/m^3) of spring steel for ``helical_coil``: G ~ 80 GPa (Ilijic, Babic, Ivrlac &
#: DeBenedictis, arXiv:2510.16960 (2025): «G ∼ 80 GPa», their four steel springs measured «G = (82 ± 3) GPa»), the density
#: of the engine's nominal steel
STEEL_SHEAR_MODULUS = 80.0e9
STEEL_DENSITY = 7850.0


def helical_coil(k: float, outer_diameter: float, *, closed_length: float | None = None, turns: float | None = None,
                 shear_modulus: float = STEEL_SHEAR_MODULUS, density: float = STEEL_DENSITY) -> dict:
    """The wire and the mass of a helical spring of round wire from its stiffness and its outer diameter, by the
    classical rate of a closely coiled helical spring in the thin-wire approximation, k = G d^4 / (8 D^3 N) (d the
    wire's diameter, D = D_out - d the coil's mean diameter, N the active turns; Ilijic et al., arXiv:2510.16960, eq. (34)
    with chi_0 = 0: k = G d^4 pi^3 N^2 / (8 L^3), L = pi D N the wire's length, «in accord with Sommerfeld's equation
    (43.7) ... and with other classical texts»). Either ``closed_length`` (m): a close-wound coil, N d = the closed
    length, so d = (8 k D^3 L_c / G)^(1/5); or ``turns``: an open coil of N turns, d = (8 k D^3 N / G)^(1/4) (both
    solved with D = D_out - d by fixed-point iteration). Returns the wire's diameter, the mean diameter, the turns, the
    wire's length pi D N and the coil's mass rho (pi d^2 / 4) pi D N (kg; the ends' hooks or loops not included)."""
    if not (_fin(k, outer_diameter, shear_modulus, density) and k > 0 and outer_diameter > 0 and shear_modulus > 0
            and density > 0) or (closed_length is None) == (turns is None):
        raise _bad(T("a helical coil needs k > 0, an outer diameter > 0, a modulus and a density > 0, and either its "
                     "closed length or its number of turns"))
    if closed_length is not None and not (_fin(closed_length) and closed_length > 0):
        raise _bad(T("a helical coil needs k > 0, an outer diameter > 0, a modulus and a density > 0, and either its "
                     "closed length or its number of turns"))
    if turns is not None and not (_fin(turns) and turns > 0):
        raise _bad(T("a helical coil needs k > 0, an outer diameter > 0, a modulus and a density > 0, and either its "
                     "closed length or its number of turns"))
    d = 0.02 * outer_diameter
    for _ in range(200):
        D = outer_diameter - d
        if closed_length is not None:
            dn = (8.0 * k * D ** 3 * closed_length / shear_modulus) ** 0.2
        else:
            dn = (8.0 * k * D ** 3 * turns / shear_modulus) ** 0.25
        if not 0.0 < dn < 0.5 * outer_diameter:
            raise _bad(T("no helical coil of this stiffness fits this outer diameter"))
        if abs(dn - d) <= 1e-15 * outer_diameter:
            d = dn
            break
        d = dn
    D = outer_diameter - d
    N = closed_length / d if closed_length is not None else float(turns)
    wire = math.pi * D * N
    return {"wire": d, "mean_diameter": D, "turns": N, "wire_length": wire,
            "mass": density * math.pi * d * d / 4.0 * wire, "index": D / d}


def quadratic_damping_loss(c: float, amplitude: float, mass: float) -> float:
    """The fraction of its energy a body of ``mass`` (kg) in harmonic motion of ``amplitude`` X (m) loses in one period
    to a quadratic drag F = -c |v| v (c in kg/m), to first order: the work c X^3 w^3 int |sin|^3 dt = (8/3) c X^3 w^2
    against E = M w^2 X^2 / 2, that is (16/3) c X / M (independent of the frequency)."""
    if not (_fin(c, amplitude, mass) and c >= 0 and amplitude >= 0 and mass > 0):
        raise _bad(T("the drag's coefficient and the amplitude must be ≥ 0, the mass > 0"))
    return 16.0 / 3.0 * c * amplitude / mass


@dataclass(frozen=True)
class Disc:
    """A thin disc moving broadside, fixed to the spring's end mass: its ``diameter`` (m), drag coefficient ``cd``
    (declared: e.g. ``theories.models.drag_cylinder.CD_DISC``), the fluid ``medium`` (``particle.Medium``, with a
    viscosity for the Reynolds number), its ``thickness`` (m; its volume for the buoyancy) and the Reynolds range
    ``re_range`` where its cd is a measured value (a run reports the share of the work done outside it)."""
    diameter: float
    cd: float
    medium: Medium
    thickness: float = 0.0
    re_range: tuple = (0.0, math.inf)
    name: str = "disc"

    def __post_init__(self):
        if not isinstance(self.medium, Medium):
            raise TypeError("medium must be a lfphys.core.mechanics.Medium")
        if not (_fin(self.diameter, self.cd, self.thickness) and self.diameter > 0 and self.cd > 0
                and self.thickness >= 0):
            raise _bad(T("a disc needs a diameter > 0, a drag coefficient > 0 and a thickness ≥ 0"))

    @property
    def area(self) -> float:
        return math.pi * self.diameter ** 2 / 4.0

    @property
    def added_mass(self) -> float:
        """(8/3) rho a^3 (Lamb 1916, Art. 102, eq. (20)), kg."""
        return 8.0 / 3.0 * self.medium.rho * (0.5 * self.diameter) ** 3

    @property
    def displaced_mass(self) -> float:
        return self.medium.rho * self.area * self.thickness

    @property
    def c(self) -> float:
        """(1/2) rho C_d A, kg/m: F = -c |V| V."""
        return 0.5 * self.medium.rho * self.cd * self.area

    def force(self, V: float) -> float:
        """The drag (N) along the vertical at the disc's vertical velocity V (m/s)."""
        return -self.c * abs(V) * V

    def reynolds(self, V):
        if self.medium.mu is None:
            raise _bad(T("the Reynolds number needs the medium's viscosity"))
        return self.medium.rho * np.abs(np.asarray(V, float)) * self.diameter / self.medium.mu


@dataclass(frozen=True)
class Eccentric:
    """The support driven by a motor's eccentric: its upward displacement y(t) = Y cos(omega t + phase) (m) about
    its mean position (a Scotch yoke: pure harmonic motion)."""
    amplitude: float
    omega: float
    phase: float = 0.0

    def __post_init__(self):
        if not (_fin(self.amplitude, self.omega, self.phase) and self.amplitude >= 0 and self.omega > 0):
            raise _bad(T("an eccentric needs an amplitude ≥ 0 and an angular frequency > 0"))

    def y(self, t):
        return self.amplitude * np.cos(self.omega * np.asarray(t, float) + self.phase)

    def yd(self, t):
        return -self.amplitude * self.omega * np.sin(self.omega * np.asarray(t, float) + self.phase)

    def ydd(self, t):
        return -self.amplitude * self.omega ** 2 * np.cos(self.omega * np.asarray(t, float) + self.phase)


def _modes_x(mu: float, n: int) -> np.ndarray:
    """The roots of x tan x = mu (> 0) in ((j - 1) pi, (j - 1) pi + pi/2), j = 1..n, by Brent's method on x sin x -
    mu cos x."""
    out = np.empty(n)
    for j in range(n):
        lo, hi = j * math.pi, j * math.pi + 0.5 * math.pi
        f = (lambda x: x * math.sin(x) - mu * math.cos(x))
        a = lo + 1e-15 * max(1.0, lo) if j else 0.0
        out[j] = optimize.brentq(f, a, hi, xtol=1e-15, rtol=4 * np.finfo(float).eps, maxiter=200)
    return out


class SpringOscillator:
    """A spring (``Spring``) with an end mass ``mass`` (kg) and dampers fixed to it (``Disc``), hung from a support,
    by the continuum's ``modes`` (module docstring). ``g`` (m/s^2), or ``latitude`` (degrees: the WGS 84 normal
    gravity). ``check_load``: refuse a run whose end force exceeds the maker's max. load at any time (the static load
    is refused always)."""

    def __init__(self, spring: Spring, mass: float, *, g: float = G_STANDARD, dampers=(), modes: int = 12,
                 check_load: bool = True, latitude: float | None = None):
        if latitude is not None:
            g = normal_gravity(latitude)
        if not isinstance(spring, Spring):
            raise TypeError("spring must be an oscillators.Spring")
        if not (_fin(mass, g) and mass > 0 and g > 0):
            raise _bad(T("the end mass and g must be > 0"))
        if not (isinstance(modes, int) and 1 <= modes <= 400):
            raise _bad(T("the modal series needs 1 to 400 modes"))
        self.spring, self.m, self.g = spring, float(mass), float(g)
        self.dampers = tuple(dampers)
        for d in self.dampers:
            if not isinstance(d, Disc):
                raise TypeError("a damper must be an oscillators.Disc")
        self.check_load = bool(check_load)
        self.M = self.m + sum(d.added_mass for d in self.dampers)
        self.W_end = (self.m - sum(d.displaced_mass for d in self.dampers)) * self.g   # W'
        k, ms = spring.k, spring.mass
        if spring.max_load is not None and self.W_end > spring.max_load:
            raise coded(ValueError(T("the load {F:.4g} N exceeds the spring's max. load {max:.4g} N (the maker's "
                                     "sheet)", F=self.W_end, max=spring.max_load)), "oscillator.max_load",
                        when="static")
        if ms > 0:
            self.n = modes
            self.x = _modes_x(ms / self.M, modes)
            self.omega = self.x * math.sqrt(k / ms)
            sx, cx = np.sin(self.x), np.cos(self.x)
            self.phi1 = sx                                            # phi_n(1)
            self.N = ms * (0.5 - np.sin(2 * self.x) / (4 * self.x)) + self.M * sx * sx
            self.cint = (1.0 - cx) / self.x                           # int_0^1 phi_n ds
        else:
            self.n = 1
            self.x = np.array([0.0])
            self.omega = np.array([math.sqrt(k / self.M)])
            self.phi1 = np.array([1.0])                               # phi(s) = s
            self.N = np.array([self.M])
            self.cint = np.array([0.5])
        self.b = ms * self.cint + self.M * self.phi1                  # the projection of a uniform inertial force
        self._sgrid = np.linspace(0.0, 1.0, 33)

    # --- modes and statics --------------------------------------------------------------------------------------------
    def phi(self, s):
        """The mode shapes at s (array): (n, len(s))."""
        s = np.atleast_1d(np.asarray(s, float))
        if self.spring.mass > 0:
            return np.sin(np.outer(self.x, s))
        return s[None, :]

    def dphi(self, s):
        """d phi_n / ds at s: (n, len(s))."""
        s = np.atleast_1d(np.asarray(s, float))
        if self.spring.mass > 0:
            return self.x[:, None] * np.cos(np.outer(self.x, s))
        return np.ones((1, s.size))

    def static_tension(self, s):
        """The tension F(s) = W' + m_s g (1 - s) in the static state (N)."""
        return self.W_end + self.spring.mass * self.g * (1.0 - np.asarray(s, float))

    @property
    def static_stretch(self) -> float:
        """The end's static extension beyond the closed length (m): the integral of (F(s) - F_0)^+ / k over the coil
        (the coils closed where F <= F_0; while every coil is open, (W' - F_0 + m_s g / 2) / k)."""
        k, F0, ms, g = self.spring.k, self.spring.initial_tension, self.spring.mass, self.g
        if ms == 0:
            return max(self.W_end - F0, 0.0) / k
        a, b = self.W_end - F0, self.W_end - F0 + ms * g   # F - F0 at s = 1 and s = 0 (linear in s)
        if a >= 0:
            return 0.5 * (a + b) / k
        if b <= 0:
            return 0.0
        return 0.5 * b * (b / (b - a)) / k                 # the open part s < s* only

    def static_profile(self, s):
        """The coil's static extension (m) from its top to the fraction s (array), beyond the closed length: the
        integral over (0, s) of (F(sigma) - F_0)^+ / k, F(sigma) = W' + m_s g (1 - sigma) (``static_tension``); at s = 1
        it is ``static_stretch`` (the coils closed where F <= F_0 add nothing)."""
        s = np.clip(np.asarray(s, float), 0.0, 1.0)
        k, F0, ms, g = self.spring.k, self.spring.initial_tension, self.spring.mass, self.g
        A = self.W_end - F0 + ms * g             # F - F_0 at the top (s = 0); it falls by B per unit of s
        B = ms * g
        if A <= 0.0:
            return np.zeros_like(s)
        u = np.minimum(s, A / B) if B > 0 else s
        return (A * u - 0.5 * B * u * u) / k

    @property
    def period(self) -> float:
        """The fundamental's period 2 pi / omega_1 (s)."""
        return 2.0 * math.pi / float(self.omega[0])

    @property
    def period_rule(self) -> float:
        """2 pi sqrt((M + m_s / 3) / k): the textbook rule with a third of the spring's mass."""
        return 2.0 * math.pi * math.sqrt((self.M + self.spring.mass / 3.0) / self.spring.k)

    def _check_open(self):
        if self.spring.wound == "open" and not self.W_end > 0.0:
            raise coded(ValueError(T("the open coil is not stretched: the load {F:.4g} N does not pull it (hung by its "
                                     "ends it cannot push)", F=self.W_end)), "oscillator.spring_slack", t=0.0)
        if not self.W_end > self.spring.initial_tension:
            raise coded(ValueError(T("the coils at the spring's end stay closed: the load {F:.4g} N does not exceed "
                                     "the initial tension {F0:.4g} N", F=self.W_end,
                                     F0=self.spring.initial_tension)), "oscillator.coils_closed", t=0.0)

    # --- projections --------------------------------------------------------------------------------------------------
    def project(self, f, f1: float | None = None) -> np.ndarray:
        """The modal coordinates of an extension field f(s) (a function of s, m), with the end's value f(1) (or
        ``f1``), by the weighted inner product m_s int f phi_n ds + M f(1) phi_n(1), divided by N_n (Gauss-Legendre
        on 128 points)."""
        x, wq = np.polynomial.legendre.leggauss(128)
        s = 0.5 * (x + 1.0)
        fs = np.asarray(f(s), float)
        e = float(f(np.array([1.0]))[0]) if f1 is None else float(f1)
        return (self.spring.mass * (self.phi(s) @ (0.5 * wq * fs)) + self.M * e * self.phi1) / self.N

    # --- runs ---------------------------------------------------------------------------------------------------------
    def run(self, t_end: float, *, displacement: float = 0.0, velocity: float = 0.0, drive: Eccentric | None = None,
            start=None, rtol: float = 1e-10) -> "SpringRun":
        """Integrate over [0, t_end] from the static state with the end displaced by ``displacement`` (m, upwards
        positive; quasi-statically, the extra stretch shared evenly by the coil) and given the ``velocity`` (m/s,
        upwards; a blow to the end mass, the coil at rest), or from modal coordinates ``start`` = (q, q'); the support
        still or moved by ``drive``."""
        if not (_fin(t_end, displacement, velocity, rtol) and t_end > 0 and 0 < rtol < 1e-3):
            raise _bad(T("the run needs a duration > 0, finite start values and a tolerance in (0, 1e-3)"))
        self._check_open()
        if start is not None:
            q0, qd0 = (np.asarray(a, float).reshape(self.n) for a in start)
        else:
            q0 = self.project(lambda s: -displacement * np.asarray(s, float))   # extension downwards
            qd0 = -velocity * self.M * self.phi1 / self.N
        return SpringRun(self, q0, qd0, drive, float(t_end), float(rtol))

    # --- the driven steady state --------------------------------------------------------------------------------------
    def _c_total(self) -> float:
        return sum(d.c for d in self.dampers)

    def _hb_den(self, omega: float, b: float) -> complex:
        """D / beta = k cos(beta) - (M omega^2 - i omega b) sin(beta) / beta (beta = omega sqrt(m_s / k))."""
        k, ms = self.spring.k, self.spring.mass
        beta = omega * math.sqrt(ms / k)
        sinc = math.sin(beta) / beta if beta > 0 else 1.0
        return k * math.cos(beta) - (self.M * omega * omega - 1j * omega * b) * sinc

    def harmonic_balance(self, omega: float, Y: float) -> dict:
        """The first-harmonic steady state at the support's motion Y cos(omega t) (module docstring): the end's
        amplitude X (m), its phase lag behind the support (radians, 0..pi), the equivalent linear damping b (kg/s),
        the ratio X / Y and the end mass's complex amplitude (upwards, relative to the support's)."""
        if not (_fin(omega, Y) and omega > 0 and Y >= 0):
            raise _bad(T("an eccentric needs an amplitude ≥ 0 and an angular frequency > 0"))
        k = self.spring.k
        c = self._c_total()
        if Y == 0:
            return {"X": 0.0, "lag": 0.0, "b": 0.0, "ratio": 0.0, "H": complex(k / self._hb_den(omega, 0.0))}

        def f(X):
            b = 8.0 / (3.0 * math.pi) * c * omega * X
            return X * abs(self._hb_den(omega, b)) - k * Y

        if c == 0.0:
            D0 = abs(self._hb_den(omega, 0.0))
            if not D0 > 1e-9 * k:
                raise coded(ValueError(T("no steady state: without damping the amplitude grows without bound at "
                                         "{f:.6g} Hz", f=omega / (2 * math.pi))), "oscillator.no_steady_state")
            X = k * Y / D0
        else:
            hi = 10.0 * Y
            while f(hi) < 0:
                hi *= 2.0
            X = optimize.brentq(f, 0.0, hi, xtol=1e-16 * max(Y, 1e-300), rtol=4 * np.finfo(float).eps,
                                maxiter=500)
        b = 8.0 / (3.0 * math.pi) * c * omega * X
        H = k / self._hb_den(omega, b)                  # the end's up-motion over the support's (complex)
        lag = -math.atan2(H.imag, H.real)
        return {"X": X, "lag": lag % (2 * math.pi) if lag < 0 else lag, "b": b, "ratio": X / Y, "H": complex(H)}

    def _hb_start(self, drive: Eccentric) -> tuple:
        """The modal state at t = 0 of the harmonic-balance solution (the field in the support's frame)."""
        om, Y = drive.omega, drive.amplitude
        hb = self.harmonic_balance(om, Y)
        k, ms = self.spring.k, self.spring.mass
        b = hb["b"]
        beta = om * math.sqrt(ms / k)
        A = -Y * np.exp(1j * drive.phase)               # the top's downward complex amplitude
        Dd = (-self.M * om * om + 1j * om * b)
        if beta > 0:
            B = -A * (Dd * math.cos(beta) - k * beta * math.sin(beta)) / \
                (Dd * math.sin(beta) + k * beta * math.cos(beta))

            def U(s):
                s = np.asarray(s, float)
                return A * np.cos(beta * s) + B * np.sin(beta * s)
        else:
            U1 = A * k / (k + Dd)

            def U(s):
                s = np.asarray(s, float)
                return A + (U1 - A) * s
        ycos = Y * math.cos(drive.phase)
        q0 = self.project(lambda s: np.real(U(s)) + ycos)              # w = U + y
        qd0 = self.project(lambda s: np.real(1j * om * U(s)) + float(drive.yd(0.0)))
        return q0, qd0, hb

    def steady_state(self, drive: Eccentric, *, settle: int = 60, samples: int = 512, rtol: float = 1e-10) -> dict:
        """The steady state at the drive by time integration (the second method of ``harmonic_balance``): started from
        the harmonic-balance state and integrated over ``settle`` + 1 periods; over the last period: the end's
        first-harmonic amplitude and phase lag, its peak amplitude (half of max - min), the power given by the support
        and taken by the dampers (W), and the change of the amplitude from the period before (the settling's check)."""
        if not (isinstance(settle, int) and settle >= 1 and isinstance(samples, int) and samples >= 16):
            raise _bad(T("the steady state needs at least one period to settle and 16 samples a period"))
        q0, qd0, hb = self._hb_start(drive)
        Tp = 2.0 * math.pi / drive.omega
        run = self.run((settle + 1) * Tp, start=(q0, qd0), drive=drive, rtol=rtol)

        def period_stats(j):
            t = j * Tp + Tp * np.arange(samples) / samples
            z = run.state(t)["z"]
            c1 = 2.0 * np.mean(z * np.cos(drive.omega * t + drive.phase))
            s1 = 2.0 * np.mean(z * np.sin(drive.omega * t + drive.phase))
            return t, z, math.hypot(c1, s1), math.atan2(s1, c1)

        _, z1, A1, ph1 = period_stats(settle)
        _, z0, A0, _ = period_stats(settle - 1)
        led1 = run.ledger(settle * Tp)
        led2 = run.ledger((settle + 1) * Tp)
        P_drag = (led2["W_drag"] - led1["W_drag"]) / Tp
        P_support = (led2["W_support"] - led1["W_support"]) / Tp
        V = drive.omega * A1
        kc = {d.name: 2 * math.pi * A1 / d.diameter for d in self.dampers}
        return {"X": A1, "lag": ph1 % (2 * math.pi), "peak": 0.5 * float(z1.max() - z1.min()),
                "settling": abs(A1 - A0) / max(A1, 1e-300), "P_drag": P_drag, "P_support": P_support,
                "hb": hb, "run": run, "V": V, "kc": kc}

    def chain(self, N: int) -> "SpringChain":
        """The second method: a chain of N point masses (``SpringChain``)."""
        return SpringChain(self, N)


class SpringRun:
    """An integrated run of a ``SpringOscillator``: modal coordinates q (n), q' (n), then the work of each damper's
    drag (absolute frame), the frame's work (the inertial force's and the drag's on the support's motion) and the
    support's work (the tension at the top times the support's velocity), so that the frame's energy E' = sum N_n (q'^2
    + omega_n^2 q^2) / 2 obeys E' - W_drag - W_frame = E'_0 (``energy_balance``)."""

    def __init__(self, o: SpringOscillator, q0, qd0, drive, t_end, rtol):
        self.o, self.drive, self.t_end, self.rtol = o, drive, t_end, rtol
        n, nd = o.n, len(o.dampers)
        self.nd = nd
        k = o.spring.k
        om2 = o.omega ** 2
        F0 = o.spring.initial_tension
        Fs = o.static_tension(o._sgrid)
        dph = o.dphi(o._sgrid)
        dph0 = o.dphi(np.array([0.0]))[:, 0]
        dph1 = o.dphi(np.array([1.0]))[:, 0]
        Fs0, Fs1 = float(o.static_tension(0.0)), float(o.static_tension(1.0))
        dr = drive

        def rhs(t, Yv):
            q, qd = Yv[:n], Yv[n:2 * n]
            ydd = float(dr.ydd(t)) if dr is not None else 0.0
            yd = float(dr.yd(t)) if dr is not None else 0.0
            w1d = float(qd @ o.phi1)
            Vdown = w1d - yd                               # the end's downward velocity in the fluid
            Fd = [d.force(Vdown) for d in o.dampers]
            Fsum = sum(Fd)
            Q = ydd * o.b + Fsum * o.phi1
            dY = np.empty_like(Yv)
            dY[:n] = qd
            dY[n:2 * n] = Q / o.N - om2 * q
            for i, f in enumerate(Fd):
                dY[2 * n + i] = f * Vdown
            P = float(o.b @ qd)
            dY[2 * n + nd] = ydd * P + Fsum * yd
            dY[2 * n + nd + 1] = (Fs0 + k * float(q @ dph0)) * yd
            return dY

        def ev_closed(t, Yv):
            return float(np.min(Fs + k * (Yv[:n] @ dph))) - F0
        ev_closed.terminal, ev_closed.direction = True, -1

        def ev_load(t, Yv):
            return o.spring.max_load - (Fs1 + k * float(Yv[:n] @ dph1))
        ev_load.terminal, ev_load.direction = True, -1

        Tmin = float(np.min(Fs + k * (q0 @ dph)))
        is_open = o.spring.wound == "open"
        if Tmin <= F0:
            if is_open:
                raise coded(ValueError(T("the open coil's tension falls to zero at the start: hung by its ends it "
                                         "cannot push (its compression is not modelled)")), "oscillator.spring_slack",
                            t=0.0)
            raise coded(ValueError(T("a coil of the spring closes at the start: its tension falls to the initial "
                                     "tension {F0:.4g} N", F0=F0)), "oscillator.coils_closed", t=0.0)
        events = [ev_closed]
        check = o.check_load and o.spring.max_load is not None
        if check:
            F1 = Fs1 + k * float(q0 @ dph1)
            if F1 > o.spring.max_load:
                raise coded(ValueError(T("the end force {F:.4g} N exceeds the spring's max. load {max:.4g} N (the "
                                         "maker's sheet) at t = {t:.4g} s", F=F1, max=o.spring.max_load, t=0.0)),
                            "oscillator.max_load", when="dynamic")
            events.append(ev_load)
        E0 = 0.5 * float(o.N @ (qd0 ** 2 + om2 * q0 ** 2))
        self.E0 = E0
        Xs = max(float(np.max(np.abs(q0))), float(np.max(np.abs(qd0 / o.omega))),
                 dr.amplitude if dr is not None else 0.0, 1e-12)
        Es = max(E0, 0.5 * k * Xs * Xs, 1e-300)
        atol = np.concatenate([np.full(n, rtol * Xs), rtol * Xs * o.omega, np.full(nd + 2, rtol * Es)])
        Y0 = np.concatenate([q0, qd0, np.zeros(nd + 2)])
        sol = integrate.solve_ivp(rhs, (0.0, t_end), Y0, method="DOP853", rtol=rtol, atol=atol, dense_output=True,
                                  events=events)
        if sol.status < 0:
            raise RuntimeError(T("the integration failed: {msg}", msg=str(sol.message)))
        self.sol, self.nfev, self.rhs = sol.sol, int(sol.nfev), rhs
        if len(sol.t_events[0]):
            t = float(sol.t_events[0][0])
            if is_open:
                raise coded(ValueError(T("the open coil's tension falls to zero at t = {t:.4g} s: hung by its ends it "
                                         "cannot push (its compression is not modelled)", t=t)),
                            "oscillator.spring_slack", t=t)
            raise coded(ValueError(T("a coil of the spring closes at t = {t:.4g} s: its tension falls to the initial "
                                     "tension {F0:.4g} N (the coils' contact is not modelled)", t=t, F0=F0)),
                        "oscillator.coils_closed", t=t)
        if check and len(sol.t_events[1]):
            t = float(sol.t_events[1][0])
            raise coded(ValueError(T("the end force {F:.4g} N exceeds the spring's max. load {max:.4g} N (the "
                                     "maker's sheet) at t = {t:.4g} s", F=o.spring.max_load, max=o.spring.max_load,
                                     t=t)), "oscillator.max_load", when="dynamic")

    def _Y(self, t):
        t = np.asarray(t, float)
        if np.any(t < 0) or np.any(t > self.t_end * (1 + 1e-15) + 1e-300):
            raise ValueError(T("time {t} s is outside the run [0, {end}] s", t=float(np.max(np.abs(t))),
                               end=float(self.t_end)))
        return np.asarray(self.sol(np.clip(t, 0.0, self.t_end)))

    def state(self, t) -> dict:
        """At time(s) t: ``z`` the end's upward displacement (m) from its static position with the support at its
        mean, ``vz`` its velocity, ``y`` the support's displacement, ``q``, ``qd`` the modal coordinates, the tension at
        the end and at the top (N), E' (the frame's energy, J)."""
        o = self.o
        Yv = self._Y(t)
        n = o.n
        q, qd = Yv[:n], Yv[n:2 * n]
        y = self.drive.y(t) if self.drive is not None else np.zeros_like(np.asarray(t, float))
        yd = self.drive.yd(t) if self.drive is not None else np.zeros_like(np.asarray(t, float))
        w1 = o.phi1 @ q
        w1d = o.phi1 @ qd
        k = o.spring.k
        dph0 = o.dphi(np.array([0.0]))[:, 0]
        dph1 = o.dphi(np.array([1.0]))[:, 0]
        om2 = (o.omega ** 2).reshape((n,) + (1,) * (q.ndim - 1))
        E = 0.5 * np.tensordot(o.N, qd ** 2 + om2 * q ** 2, axes=(0, 0))
        return {"t": np.asarray(t, float), "z": y - w1,
                "vz": yd - w1d, "y": y, "q": q, "qd": qd,
                "tension_end": float(o.static_tension(1.0)) + k * (dph1 @ q),
                "tension_top": float(o.static_tension(0.0)) + k * (dph0 @ q), "E": E}

    def profile(self, t: float, s) -> np.ndarray:
        """The coil's downward extension from its static state at the fractions s (m) at time t."""
        q = self._Y(float(t))[:self.o.n]
        return q @ self.o.phi(s)

    def ledger(self, t=None) -> dict:
        """At t (default the end): E' and E'_0, the dampers' absolute work (W_drag, the sum; W_dampers each), the
        frame's work W_frame, the support's absolute work W_support, and the residual E' - W_drag - W_frame - E'_0."""
        t = self.t_end if t is None else float(t)
        Yv = self._Y(t)
        n, nd = self.o.n, self.nd
        s = self.state(t)
        Wd = Yv[2 * n:2 * n + nd]
        out = {"t": t, "E": float(s["E"]), "E0": self.E0, "W_dampers": [float(v) for v in Wd],
               "W_drag": float(np.sum(Wd)), "W_frame": float(Yv[2 * n + nd]), "W_support": float(Yv[2 * n + nd + 1])}
        out["residual"] = out["E"] - out["W_drag"] - out["W_frame"] - self.E0
        return out

    def energy_balance(self, n: int = 2001) -> float:
        """The largest |residual| over n equally spaced times, relative to max(E'_0, the largest E')."""
        tt = np.linspace(0.0, self.t_end, n)
        res, emax = [], self.E0
        for t in tt:
            led = self.ledger(t)
            res.append(abs(led["residual"]))
            emax = max(emax, led["E"])
        return float(max(res) / max(emax, 1e-300))

    def damper_share_outside(self, n: int = 4001) -> dict:
        """For each damper: the share of its drag's work done at Reynolds numbers outside its ``re_range`` (the
        trapezoidal rule on n times) and the largest Reynolds number met."""
        t = np.linspace(0.0, self.t_end, int(n))
        s = self.state(t)
        V = -s["vz"]
        out = {}
        for d in self.o.dampers:
            re = d.reynolds(V)
            pw = d.c * np.abs(V) ** 3
            lo, hi = d.re_range
            W = float(np.trapezoid(pw, t))
            out[d.name] = {"share": float(np.trapezoid(np.where((re < lo) | (re > hi), pw, 0.0), t) / W) if W > 0
                           else 0.0, "re_max": float(re.max()), "work": W}
        return out


class SpringChain:
    """The second method: the spring as N springs of stiffness N k between N + 1 nodes, the top node on the support,
    the inner nodes of mass m_s / N, the end node m_s / (2N) + M with the dampers (``SpringOscillator``'s), in the
    support's frame about the chain's static state; ``frequencies`` (the eigenvalues of the chain), ``run`` (DOP853 in
    time). Its frequencies and motion converge to the continuum's as N^-2."""

    def __init__(self, o: SpringOscillator, N: int):
        if not (isinstance(N, int) and 1 <= N <= 5000):
            raise _bad(T("a chain needs 1 to 5000 springs"))
        self.o, self.N = o, N
        ms, k = o.spring.mass, o.spring.k
        mass = np.full(N, ms / N)
        mass[-1] = ms / (2 * N) + o.M
        self.mass = mass
        kk = N * k
        self.K_diag = np.full(N, 2.0 * kk)
        self.K_diag[-1] = kk                    # the end node has one spring
        self.K_off = np.full(N - 1, -kk)

    def frequencies(self, n: int = 1) -> np.ndarray:
        """The lowest n angular frequencies (rad/s): the eigenvalues of the symmetric tridiagonal M^-1/2 K M^-1/2."""
        mi = 1.0 / np.sqrt(self.mass)
        if self.N == 1:
            return np.sqrt(self.K_diag * mi * mi)[:n]
        ev = linalg.eigh_tridiagonal(self.K_diag * mi * mi, self.K_off * mi[:-1] * mi[1:], eigvals_only=True,
                                     select="i", select_range=(0, min(n, self.N) - 1))
        return np.sqrt(ev)

    def run(self, t_end: float, *, displacement: float = 0.0, velocity: float = 0.0, drive: Eccentric | None = None,
            rtol: float = 1e-11) -> dict:
        """The chain's end displacement (upwards, m) as a function of time (``z(t)``) from the same starts as
        ``SpringOscillator.run``: the extra stretch shared evenly (node i displaced by -displacement i / N), the end
        node given ``velocity``."""
        o, N = self.o, self.N
        idx = np.arange(1, N + 1) / N
        x0 = -displacement * idx
        v0 = np.zeros(N)
        v0[-1] = -velocity
        mass = self.mass
        inert = mass.copy()   # the frame's inertial force m_i y'' (the end node with M)

        kk = N * o.spring.k

        def rhs(t, Yv):
            x, v = Yv[:N], Yv[N:]
            ydd = float(drive.ydd(t)) if drive is not None else 0.0
            yd = float(drive.yd(t)) if drive is not None else 0.0
            ext = kk * np.diff(np.concatenate(([0.0], x)))      # the springs' extra tensions (K x, tridiagonal)
            F = np.append(ext[1:], 0.0) - ext + inert * ydd
            Vdown = v[-1] - yd
            F[-1] += sum(d.force(Vdown) for d in o.dampers)
            return np.concatenate([v, F / mass])

        Xs = max(abs(displacement), abs(velocity) / float(o.omega[0]), drive.amplitude if drive else 0.0, 1e-12)
        sol = integrate.solve_ivp(rhs, (0.0, t_end), np.concatenate([x0, v0]), method="DOP853", rtol=rtol,
                                  atol=rtol * Xs, dense_output=True)
        def z(t):
            Yv = sol.sol(np.asarray(t, float))
            y = drive.y(t) if drive is not None else 0.0
            return y - Yv[N - 1]
        return {"z": z, "sol": sol.sol, "nfev": int(sol.nfev)}
