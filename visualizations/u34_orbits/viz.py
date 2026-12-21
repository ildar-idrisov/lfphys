# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""u34: orbits and clocks - a test body around a central mass in general relativity and in Newton's gravity.

What the run computes (README.md of this folder has the model in full):
* the body's orbit from its initial data: in GR the exact Schwarzschild geodesic (lfphys.core.gravity.orbit_stream:
  the Binet equation with coordinate and proper time, events located by the integrator), in a Newton world the
  Newtonian orbit (lfphys.theories.approx.newton.integrate_body);
* the orbit is computed ahead in chunks and revealed as the world's coordinate time reaches it; a live change of the
  initial data or an action (a boost, a new launch) starts a new segment at the current moment and withdraws the
  computed future;
* the body's clock (proper time) next to the distant observer's coordinate time, and its rate dtau/dt;
* the run's own measurements: periapses and apoapses, the advance of the periapsis per orbit (the angle between
  successive periapses), periods, the conservation of e and l, the fall through the horizon;
* checks against closed forms: the exact elliptic integral of the advance, the weak-field formula 6 pi M/p (leading
  order), dtau/dt = sqrt(1 - 3M/r) and Kepler's period on circular orbits, the cycloid of a radial fall, the
  impact speed, an independent second integration scheme; in a Newton world energy, angular momentum, Kepler's
  period and the closed ellipse;
* around a spinning hole (spin a > 0; EX2b design lfphys/sources/explore_EX2b_2026-11-27_design.md §4): the equatorial
  Kerr geodesic launched in the ring frame (lfphys.core.gravity.kerr_orbit_stream), prograde or retrograde, checked
  against KerrOrbit's closed-form advance and radial period, the roots of R(r), the circular orbits' closed forms and the
  proper time to the horizon by quadrature; the twin (the same launch the other way round) as a ghost;
* a body of mass ratio q > 0 (EX2b §5): the adiabatic inspiral by the leading-order fluxes, the transition and the
  plunge (lfphys.theories.approx.inspiral), its osculating elements checked against a second integration of the
  averaged rates, the size of the next post-Newtonian orders stated at every point.
"""

from __future__ import annotations

import math

import numpy as np
from lfviz.errors import Refusal
from lfviz.params import Param, Schema
from lfviz.sim import Simulation as BaseSimulation

from lfphys.core.constants import AU, C, DAY, GM_SUN, R_SUN
from lfphys.core.gravity import kerr, kerr_orbits, orbit_stream, orbits
from lfphys.i18n import T, text_of
from lfphys.theories.approx import inspiral, peters_mathews, ppn

from .engine.body import GRTrack, InspiralTrack, KerrTrack, NewtonTrack

# Mercury: NASA NSSDCA Mercury Fact Sheet, J2000 mean elements (a = 0.38709893 AU, e = 0.20563069); the GR perihelion
# advance 42.98"/century: Will, Living Rev. Relativ. 17, 4 (2014), Eq. (65) with gamma = beta = 1 and no solar J2.
# Both checked against the source texts: lfphys/sources/verification_2026-10-23.md, items 1 and 2.
MERCURY_A_AU = 0.38709893
MERCURY_ECC = 0.20563069
MERCURY_GR_ARCSEC_PER_CENTURY = 42.98
M_SUN_LEN = GM_SUN / C**2
MERCURY_R0 = MERCURY_A_AU * (1.0 - MERCURY_ECC) * AU / M_SUN_LEN   # perihelion in units of GM_sun/c^2
MERCURY_K = math.sqrt(1.0 + MERCURY_ECC)  # perihelion speed / circular speed (vis-viva; GR differs by O(M/r) ~ 3e-8)
CENTURY_S = 36525.0 * DAY
GHOST_SLICE_S = 0.03  # wall seconds of ghost catch-up per world step (review V4-16)
# the apsis of an orbit with relative spread s = (r_apo - r_peri)/r_peri is located to ~APSIS_PHASE/s rad (du/dphi
# ~ s at its zero; the integration error of du/dphi ~1e-15); measured in tests, used in the tolerances
APSIS_PHASE = 1e-14
APSIS_PHASE_NEWTON = 2e-13  # Newton: the apsis direction ~ (integration error ~1e-12 relative)/eccentricity
ARCSEC = math.pi / 180.0 / 3600.0

LAWS = [("GR", T("GR (Schwarzschild)")), ("newton", T("Newton (approximation)"))]
LIVE_INIT = ("r0", "speed", "angle", "direction")
G_LAWS, G_BODY, G_LAUNCH, G_VIEW = T("Laws"), T("Central body"), T("Launch of the body"), T("Display")
G_SMALL = T("Orbiting body")
SPIN_MAX = 0.999   # the schema's largest spin (the extremal hole a = M is excluded: kerr.spin)
INSPIRAL_PLAYED_S = 25.0  # «pace: inspiral»: the whole inspiral in this many played seconds (EX2b §5.5)
# the osculating p of a circular inspiral against the quadrature: measured ≤ 1.3·10⁻¹³ of p over Explore's circles (to
# 6 706 turns) and ≤ 4·10⁻¹⁵ over Lab part 4's points from 48 ulp-perturbed starts (W34b's CI fix, 2026-11-27)
OSC_P_TOL = 1e-11
FAR_R0 = 10.0      # an unbound orbit's event «far»: beyond FAR_R0 × r₀ (a screen's stop: the escape itself is at 1000 r₀)
DIRECTIONS = [("prograde", T("prograde (with the hole's spin)")), ("retrograde", T("retrograde (against the spin)"))]


def _p(*a, **k):
    return Param(*a, **k)


def _join(items, sep="; "):
    """Several texts as one (a nested T: each part stays translatable)."""
    items = [x for x in items if x]
    if not items:
        return None
    out = items[0]
    for x in items[1:]:
        out = T("{a}; {b}", a=out, b=x) if sep == "; " else T("{a}, {b}", a=out, b=x)
    return out


SCHEMA = Schema([
    _p("gravity", T("Law of gravitation"), "select", "GR", group=G_LAWS, options=LAWS, standard="GR",
       help=T("GR is the accepted theory. Newtonian gravity is the approximation of a weak field and low speeds; a "
              "world with it is flagged as modified physics.")),
    _p("mass_msun", T("Mass of the central body, M☉"), "float", 10.0, group=G_BODY, min=1.0, max=1e9,
       log=True, help=T("The length GM/c² (the unit M) and the time GM/c³ follow from this mass; GM☉ is the IAU 2015 "
                        "B3 nominal value.")),
    _p("radius_km", T("Radius of the body, km (0: a black hole)"), "float", 0.0, group=G_BODY, min=0.0, max=1e8,
       help=T("In GR the radius must be larger than 2M (otherwise the body is a black hole: set 0). The exterior "
              "field of any spherical body is the Schwarzschild solution (Birkhoff's theorem).")),
    _p("spin", T("Spin of the black hole a/M"), "float", 0.0, group=G_BODY, min=0.0, max=SPIN_MAX,
       help=T("The hole's angular momentum J = aMc, 0 ≤ a < M (0: Schwarzschild's hole). A spinning hole drags the "
              "space around it with its rotation (Kerr's solution); the body moves in its equatorial plane. A property "
              "of the hole, not a modification of physics; only a black hole (radius 0) in GR spins here.")),
    _p("r0", T("Initial radius r₀, M (GM/c²)"), "float", 20.0, group=G_LAUNCH, min=2.1, max=1e8, log=True,
       live=True, help=T("The starting radius in units of M = GM/c². A change applies at once: the body is launched "
                         "again at the world's current moment, from its current direction to the centre.")),
    _p("speed", T("Speed, fraction of the circular speed"), "float", 1.2, group=G_LAUNCH, min=0.0, max=1.6,
       live=True,
       help=T("The speed measured by a static observer at the starting point, as a fraction of the circular-orbit "
              "speed there: √(M/(r−2M)) in GR, √(GM/r) for Newton. Below 3M there are no circular orbits: there it "
              "is a fraction of the speed of light. Around a spinning hole the speed is measured in the ring frame "
              "(the zero-angular-momentum frame, the only local frame that exists down to the horizon), as a fraction "
              "of the circular speed of the chosen direction; at a = 0 the ring frame is the static observer's.")),
    _p("angle", T("Direction of the velocity, ° from the tangent (+ outward)"), "float", 0.0, group=G_LAUNCH,
       min=-90.0, max=90.0, live=True, help=T("0: along the tangent (anticlockwise for a prograde launch), +90: "
                                              "straight away from the centre, −90: straight towards the centre.")),
    _p("direction", T("Direction of the orbit"), "select", "prograde", group=G_LAUNCH, live=True, options=DIRECTIONS,
       help=T("Prograde: the body goes round with the hole's spin (anticlockwise on the picture); retrograde: against "
              "it (clockwise). Around a hole without spin the two are mirror images.")),
    _p("q", T("Mass ratio of the body q = m/M (0: a test body)"), "float", 0.0, group=G_SMALL, min=0.0, max=0.1,
       help=T("A body of mass m = qM radiates gravitational waves and spirals in (radiation reaction, general "
              "relativity's own: no modified physics). Computed to first order in q with the leading-order "
              "(quadrupole) fluxes of Peters and Mathews; the drawer gives the size of the next orders. Around a "
              "black hole without spin only.")),
    _p("ghost", T("Ghost of the other theory"), "bool", False, group=G_VIEW, live=True,
       help=T("The orbit from the same initial data (the same r₀ and speed) under the other theory: Newton in a GR "
              "world, GR in a Newton world. Dashed; it does not affect the world.")),
    _p("ghost_kind", T("What the ghost is"), "select", "theory", group=G_VIEW, live=True,
       options=[("theory", T("the other theory (Newton ↔ GR)")),
                ("twin", T("the twin: the same launch the other way round"))],
       help=T("The other theory's orbit from the same initial data, or the twin: the same world's orbit from the "
              "same r₀, speed and angle in the other direction (around a spinning hole one goes with the spin and "
              "one against it). Dashed; it does not affect the world.")),
    _p("time_units", T("Time on the panels"), "select", "si", group=G_VIEW, live=True,
       options=[("si", T("seconds (hours, days, years)")), ("geo", T("units of GM/c³"))]),
    _p("pace", T("Playback pace"), "select", "orbit", group=G_VIEW,
       options=[("orbit", T("one orbit in 8 played seconds")),
                ("inspiral", T("a radiating body's whole inspiral in 25 played seconds"))],
       help=T("How fast the world plays by default: an orbit's radial period (a circle's turn) in 8 seconds, or the whole "
              "inspiral of a radiating body in 25 (its time by the averaged rates: a display scale, not a measurement)")),
], presets={
    "default": {"label": T("Black hole {m} M☉: a rosette (periapsis {rp}M)", m=10, rp=20), "params": {}},
    # Watch's story (EX2 §2.1): the rosette beside Newton's closed ellipse from the same start
    "story": {"label": T("Black hole {m} M☉: a rosette beside Newton's closed ellipse", m=10),
              "params": {"r0": 20.0, "speed": 1.1, "angle": 0.0, "ghost": True}},
    "mercury": {"label": T("Mercury at the Sun (weak field, {adv}″ per century)", adv=43),
                "params": {"gravity": "GR", "mass_msun": 1.0, "radius_km": R_SUN / 1e3, "r0": MERCURY_R0,
                           "speed": MERCURY_K, "angle": 0.0},
                "note": T("a = {a:.8g} au, e = {e:.8g} (NASA NSSDCA, J2000), the start at the perihelion; the GR "
                          "reference {adv}″ per century: Will 2014, Living Rev. Relativ. 17, 4, Eq. (65)",
                          a=MERCURY_A_AU, e=MERCURY_ECC, adv=MERCURY_GR_ARCSEC_PER_CENTURY)},
    "neutron_star": {"label": T("Neutron star: strong precession"),
                     "params": {"gravity": "GR", "mass_msun": 1.4, "radius_km": 12.0, "r0": 10.0, "speed": 1.12,
                                "angle": 0.0},
                     "note": T("illustrative: {m} M☉, R = {r} km ≈ {rm}M; periapsis {rp}M", m=1.4, r=12, rm=5.8,
                               rp=10)},
    "bh_isco": {"label": T("Black hole: a circular orbit near the ISCO ({r}M)", r=6.2),
                "params": {"gravity": "GR", "mass_msun": 10.0, "radius_km": 0.0, "r0": 6.2, "speed": 1.0,
                           "angle": 0.0}},
    "plunge": {"label": T("Plunge inside the ISCO ({r}M, speed −{dv} %)", r=5.5, dv=0.5),
               "params": {"gravity": "GR", "mass_msun": 10.0, "radius_km": 0.0, "r0": 5.5, "speed": 0.995,
                          "angle": 0.0}},
    "radial": {"label": T("Radial fall from rest at {r}M (cycloid)", r=20),
               "params": {"gravity": "GR", "mass_msun": 10.0, "radius_km": 0.0, "r0": 20.0, "speed": 0.0,
                          "angle": 0.0}},
    "newton_ellipse": {"label": T("Newton: a closed ellipse (ghost: GR)"),
                       "params": {"gravity": "newton", "mass_msun": 10.0, "radius_km": 0.0, "r0": 20.0,
                                  "speed": 1.2, "angle": 0.0, "ghost": True}},
})

KIND_TEXT = {"bound": T("bound (an ellipse with precession)"), "circular": T("circular"),
             "plunge": T("a plunge into the centre"), "escape": T("escape to infinity"),
             "radial_fall": T("radial: a fall"), "radial_escape": T("radial: escape"),
             "inspiral": T("an inspiral (radiation reaction)")}
KIND_TEXT_NEWTON = {**KIND_TEXT, "bound": T("bound (a Kepler ellipse)")}
LAW_SHORT = {"GR": T("GR"), "newton": T("Newton")}


def _kind_text(kind, law):
    return (KIND_TEXT if law == "GR" else KIND_TEXT_NEWTON).get(kind, kind)


# the run's own measurements, per frame (``meas``) and declared in the header (EX2 §2.6, §5 F4, F7): what the screens'
# readouts and the lab's instruments read. Times in GM/c³ whatever the mass (the bench's numbers do not depend on it),
# lengths in M, angles in degrees. Each value is the run's own measurement from its revealed events (null before them);
# a reference (``ref``) is the closed form or quadrature the run's checks compare it with.
GEO = "GM/c³"
MEASURABLES = [
    {"id": "n_lap", "label": T("Turns in φ")},
    {"id": "t_lap", "label": T("Distant observer's clock at the latest turn"), "unit": GEO},
    {"id": "tau_lap", "label": T("Body's clock at the latest turn"), "unit": GEO},
    {"id": "n_peri", "label": T("Periapses passed")},
    {"id": "t_peri", "label": T("Distant observer's clock from the first periapsis to the latest"), "unit": GEO},
    {"id": "r_peri", "label": T("Radius of the latest periapsis"), "unit": "M"},
    {"id": "r_apo", "label": T("Radius of the latest apoapsis"), "unit": "M"},
    {"id": "peri_shift", "label": T("Turn of the periapsis since the first"), "unit": "°"},
    {"id": "ghost_peri_shift", "label": T("Turn of Newton's periapsis since the first"), "unit": "°"},
    {"id": "adv_deg", "label": T("Advance per orbit"), "unit": "°", "ref": "adv_ref_deg",
     "ref_label": T("exact formula")},
    {"id": "adv_ref_deg", "label": T("Advance per orbit by the exact elliptic integral"), "unit": "°"},
    {"id": "T_r", "label": T("Radial period"), "unit": GEO, "ref": "T_r_ref", "ref_label": T("quadrature")},
    {"id": "T_r_ref", "label": T("Radial period by the quadrature"), "unit": GEO},
    {"id": "tau_over_t", "label": T("τ/t since the launch")},
    # the clock's mean rate over whole periods (turns of a circle, radial periods of an ellipse): what has a reference
    # without the integrator, √(1 − 3M/r) on a circle, the quadratures' τ_r/t_r of one radial period on an ellipse
    {"id": "rate_mean", "label": T("τ/t over whole periods"), "ref": "rate_mean_ref", "ref_label": T("without the integrator")},
    {"id": "rate_mean_ref", "label": T("τ/t over whole periods without the integrator")},
    {"id": "tau_centre", "label": T("Body's clock at r = 0"), "unit": GEO, "ref": "tau_centre_ref",
     "ref_label": T("without the integrator")},
    {"id": "tau_centre_ref", "label": T("Body's clock at r = 0 without the integrator"), "unit": GEO},
    {"id": "dtau_inside", "label": T("Body's time inside the horizon"), "unit": GEO},
    # turns as a clock of the orbit (EX2b §5.5: the inspiral's period of a turn shrinks)
    {"id": "P_turn", "label": T("Period of the latest turn"), "unit": GEO},
    {"id": "P_first", "label": T("Period of the first turn"), "unit": GEO},
    {"id": "t_first", "label": T("Distant observer's clock at the first turn"), "unit": GEO},
    # a spinning hole (EX2b §4.5): the launch's own frame and the twin launched the other way round
    {"id": "isco_this", "label": T("ISCO of this direction"), "unit": "M"},
    {"id": "v_ring_launch", "label": T("Launch speed in the ring frame"), "unit": "c"},
    {"id": "twin_peri_shift", "label": T("Turn of the twin's periapsis since its first"), "unit": "°"},
    {"id": "twin_r_peri", "label": T("Radius of the twin's latest periapsis"), "unit": "M"},
    {"id": "twin_r_apo", "label": T("Radius of the twin's latest apoapsis"), "unit": "M"},
    {"id": "turn_ten", "label": T("Turn of the periapsis after ten orbits"), "unit": "°"},
    {"id": "twin_turn_ten", "label": T("Turn of the twin's periapsis after ten orbits"), "unit": "°"},
    # a radiating body (EX2b §5.5): the osculating geodesic, the size of the next orders of the flux, the separatrix
    {"id": "p_osc", "label": T("Osculating semi-latus rectum p"), "unit": "M"},
    {"id": "e_osc", "label": T("Osculating eccentricity e")},
    {"id": "flux_ratio_pn", "label": T("3.5PN flux ÷ leading-order flux at this p")},
    {"id": "t_separatrix", "label": T("Distant observer's clock at the separatrix"), "unit": GEO},
]
MEAS_IDS = [m["id"] for m in MEASURABLES]
#: Buchdahl's bound: no static spherical star (a perfect fluid whose density does not grow outward) has R <= 9M/4
BUCHDAHL = 9.0 / 4.0


END_TEXT = {"horizon": T("a fall through the horizon"), "surface": T("an impact on the body's surface"),
            "center": T("a fall into the centre"), "escape": T("escape to infinity")}
STAGE_TEXT = {"transition": T("the adiabatic inspiral ends: the transition to the plunge begins"),
              "separatrix": T("the body crosses the separatrix p = 6 + 2e: no stable orbit is left"),
              "plunge": T("the plunge on the last geodesic begins")}


def _counted(n: int) -> bool:
    """Which periapses and turns of a circle are events of their own (the screens' stop rules count them, EX2 §2.6): the
    first twelve, then every 100th (a long live run keeps the record small)."""
    return n <= 12 or n % 100 == 0


def _counted_sparse(n: int) -> bool:
    """An inspiral's events of its own (10⁴ turns): the first twelve, then every 1000th."""
    return n <= 12 or n % 1000 == 0


def _due(n: int) -> bool:
    """Which periapsis / turn numbers refresh the checks (all early ones, then sparsely: the record stays small)."""
    return n <= 4 or n in (6, 11, 21, 51) or (n - 1) % 100 == 0


def _due_inspiral(n: int) -> bool:
    """The turns of an inspiral at which its elements are checked (10⁴ turns: a few, logarithmically)."""
    return n in (1, 2, 3, 5, 11, 21, 51, 101, 201, 501, 1001, 2001, 5001, 10001)


def _same(a, b):
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool):
        return math.isclose(float(a), float(b), rel_tol=1e-12, abs_tol=0.0)
    return a == b


def _val(k, v):
    """A parameter's value as the change log shows it: yes/no, a select by its option's label, a number as a
    number (formatted by the viewer's language)."""
    if isinstance(v, bool):
        return T("yes") if v else T("no")
    p = SCHEMA.by_id[k]
    if p.type == "select":
        return dict((o[0], o[1]) for o in p.options).get(v, v)
    return v


def _angle_text(rad: float):
    a = abs(rad)
    if a < math.radians(1.0):
        return T("{v:.6g}″", v=rad / ARCSEC)
    return T("{v:.6g}°", v=math.degrees(rad))


def _kerr_leg(a, em1, L, W, r_lo, r_hi, root_lo=False, root_hi=False):
    """∫ r² dr/√R(r) from r_lo to r_hi on the Kerr equator (dτ = r² dλ, (dr/dλ)² = R(r) = (E² − 1)r⁴ + 2r³ +
    (a²(E² − 1) − L²)r² + 2(L − aE)²r): the proper time of a monotonic radial leg, without the integrator. With
    r = r_lo + h(1 − cos θ) (h = (r_hi − r_lo)/2) and R divided by its root at a turning end (R = (r − r_t)·Q(r), Q by
    synthetic division), the integrand is smooth at a simple turning point and R is never formed where it cancels;
    Gauss–Kronrod (scipy.integrate.quad), relative 1e-12."""
    from scipy import integrate as _int
    c = [em1, 2.0, a * a * em1 - L * L, 2.0 * W * W, 0.0]  # R's coefficients, the highest power first

    def deflate(rt):
        q = [c[0]]
        for ck in c[1:-1]:
            q.append(ck + rt * q[-1])
        return q

    def ev(q, r):
        v = 0.0
        for ck in q:
            v = v * r + ck
        return v

    qlo, qhi = (deflate(r_lo) if root_lo else None), (deflate(r_hi) if root_hi else None)
    h = 0.5 * (r_hi - r_lo)
    sq = math.sqrt(2.0 * h)

    def g(th):
        r = r_lo + h * (1.0 - math.cos(th))
        if qlo is not None:
            w = sq * math.cos(0.5 * th) / math.sqrt(ev(qlo, r))
        elif qhi is not None:
            w = sq * math.sin(0.5 * th) / math.sqrt(-ev(qhi, r))
        else:
            w = h * math.sin(th) / math.sqrt(ev(c, r))
        return r * r * w

    val, _err = _int.quad(g, 0.0, math.pi, epsabs=0.0, epsrel=1e-12, limit=400)
    return float(val)


class Simulation(BaseSimulation):
    speed_range = (1e-10, 1e18)

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        self.params = dict(params)
        p = self.params
        self.law = p["gravity"]
        self.msun = float(p["mass_msun"])
        self.gm = self.msun * GM_SUN
        self.M_m = self.gm / C**2   # metres per M
        self.T_s = self.M_m / C     # seconds per GM/c^3
        self.R = p["radius_km"] * 1e3 / self.M_m  # body radius in M; 0 = black hole (GR) / point mass (Newton)
        self.spin = float(p.get("spin", 0.0) or 0.0)  # a/M of the hole (EX2b §4); 0: Schwarzschild's
        self.q = float(p.get("q", 0.0) or 0.0)        # the body's mass ratio m/M (EX2b §5); 0: a test body
        self.check_params(p)
        # special radii of the Schwarzschild geometry (the Kerr closed forms at zero spin); a spinning hole's for both
        # directions (the prograde ones under the old names), its equatorial ergosphere r = 2M
        a = self.spin
        self.special = {"horizon": kerr.horizons(a)[0], "photon": kerr.photon_orbit(a),
                        "mb": kerr.marginally_bound(a), "isco": kerr.isco(a)}
        if a > 0.0:
            self.special.update(spin=a, ergo=2.0, photon_retro=kerr.photon_orbit(a, False),
                                mb_retro=kerr.marginally_bound(a, False), isco_retro=kerr.isco(a, False))
        self._buf = []
        self.seg = -1
        self.track = self.ghost = None
        self.t_launch = 0.0
        self._wbuf = {}  # the windowed trails of an inspiral, sent with the next frame (EX2b §5.5)
        init = self._launch_data(p, 0.0)
        self._start_segment(init, T("launch of the body"), launch=True, ghost_on=bool(p["ghost"]))
        dyn = self._period_estimate(self.track) or self.track.dyn
        if p.get("pace") == "inspiral" and self.info["kind"] == "inspiral":
            dyn = 8.0 * self._inspiral_time_estimate() / INSPIRAL_PLAYED_S  # the whole inspiral in 25 played seconds
        self.default_speed = float(min(max(dyn * self.T_s / 8.0, self.speed_range[0]), self.speed_range[1]))

    @classmethod
    def check_params(cls, params):
        """A central body that GR does not allow (EX2 §11 item 13): R ≤ 2M is a black hole; 2M < R ≤ 9M/4 is no
        static star (Buchdahl 1959: a static spherical perfect-fluid star whose density does not grow outward has
        R > 9M/4, or its central pressure would be infinite). Refused before anything is built. A spin and a mass ratio
        are general relativity's and a black hole's (EX2b §4, §5): Newton's gravity has neither frame dragging nor
        gravitational waves, the exterior of a spinning star is not Kerr's solution, and an inspiral around a spinning
        hole is not modelled (EX2b §12 item 2: no published Kerr inspiral was read to test one against)."""
        spin, q = float(params.get("spin", 0.0) or 0.0), float(params.get("q", 0.0) or 0.0)
        newton_world = params.get("gravity", "GR") != "GR"
        if spin > 0.0 and newton_world:
            raise Refusal(T("a spinning central body needs general relativity: Newton's gravity has no frame dragging"),
                          hint=T("set the spin to 0, or the law of gravitation to GR"))
        if q > 0.0 and newton_world:
            raise Refusal(T("radiation reaction needs general relativity: Newton's gravity emits no gravitational waves"),
                          hint=T("set the mass ratio to 0, or the law of gravitation to GR"))
        if spin > 0.0 and float(params.get("radius_km", 0.0)) > 0.0:
            raise Refusal(T("only a black hole spins here: the exterior of a spinning star is not Kerr's solution"),
                          hint=T("set the radius to 0 (a black hole) or the spin to 0"))
        if q > 0.0 and float(params.get("radius_km", 0.0)) > 0.0:
            raise Refusal(T("the inspiral is computed into a black hole: set the radius to 0"),
                          hint=T("set the radius to 0 (a black hole) or the mass ratio to 0"))
        if q > 0.0 and spin > 0.0:
            raise Refusal(T("an inspiral around a spinning hole is not modelled: the mass ratio needs a hole without "
                            "spin"), hint=T("set the spin or the mass ratio to 0"))
        if newton_world:
            return
        M_m = float(params["mass_msun"]) * GM_SUN / C**2
        R = float(params["radius_km"]) * 1e3 / M_m
        if 0.0 < R <= 2.0:
            raise Refusal(T("radius {r:.6g} km is not larger than 2M = {rs:.6g} km: such a body is a black hole",
                            r=params["radius_km"], rs=2 * M_m / 1e3),
                          hint=T("set the radius to 0 (a black hole) or larger than {rs:.6g} km", rs=2 * M_m / 1e3))
        if 2.0 < R <= BUCHDAHL:
            raise Refusal(T("radius {r:.6g} km is not larger than 9M/4 = {rb:.6g} km: no static star is that compact "
                            "(Buchdahl's limit: its central pressure would be infinite)", r=params["radius_km"],
                            rb=BUCHDAHL * M_m / 1e3),
                          hint=T("set the radius to 0 (a black hole) or larger than {rb:.6g} km",
                                 rb=BUCHDAHL * M_m / 1e3))

    @classmethod
    def lab_reference(cls, step_id, fixed, values, reference=None):
        """The world's computed values for the bench (Lab work's «Computed for this bench», EX2 §2.3, §5 F6 (d)): what a
        measurement done the right way comes to, from the engine's closed forms and series, never beside the student's
        fit. ``fixed``: the step's parameters; ``values``: the grid's values of each control."""
        if step_id == "periods":
            if reference == "kepler":
                return {"value": 1.5, "unit": "", "label": T("exponent of T against r₀ on circular orbits"),
                        "how": T("exact: a circular geodesic of Schwarzschild turns once in the distant observer's time "
                                 "T = 2π√(r³/GM), Kepler's third law (the run's check «Orbital period (t)»)"),
                        "kind": "closed form"}
            if reference in ("clock_intercept", "clock_slope"):
                one = reference == "clock_intercept"
                return {"value": 1.0 if one else -3.0, "unit": "",
                        "label": T("intercept of (τ/T)² against M/r on circular orbits") if one
                        else T("slope of (τ/T)² against M/r on circular orbits"),
                        "how": T("exact: on a circular geodesic dτ/dt = √(1 − 3M/r), so (τ/T)² = 1 − 3M/r (the run's "
                                 "check «dτ/dt on a circular orbit»); Newton's absolute time gives 1 and 0"),
                        "kind": "closed form"}
        if step_id == "advance":
            M_m = float(fixed.get("mass_msun", 10.0)) * GM_SUN / C**2
            if reference in ("leading", "intercept"):
                # 6πM/p per orbit (PPN, γ = β = 1) divided by M/p: on any weak orbit of the engine's formula
                a, ecc = 1e6, 0.21
                p_m = a * (1.0 - ecc * ecc) * M_m
                value = ppn.periapsis_advance(GM_SUN * float(fixed.get("mass_msun", 10.0)), a * M_m, ecc) / (M_m / p_m)
                return {"value": float(value), "unit": "",
                        "label": T("slope of Δφ against M/p through the origin") if reference == "leading"
                        else T("intercept of Δφ·p/M against M/p"),
                        "how": T("Einstein's leading order Δφ = 6πM/p per orbit (lfphys.theories.approx.ppn, γ = β = 1; "
                                 "Exploring Black Holes, ch. 10, eq. (23))"), "kind": "closed form"}
            if reference == "next":
                # ε of the bench's weak-field orbits (M/p ≤ 0.003, where the series converges: r₀ from 300 M at 1.1)
                k = float(fixed.get("speed", 1.1))
                eps2 = []
                for r0 in values.get("r0") or [fixed.get("r0", 300.0)]:
                    r0 = float(r0)
                    v = k * math.sqrt(1.0 / (r0 - 2.0))
                    c = orbit_stream.local_velocity_to_constants(r0, 0.0, v)
                    el = orbits.elements(c["e"], abs(c["l"]), c["em1"])
                    if 1.0 / el["p"] <= 0.003:
                        eps2.append(float(el["ecc"]) ** 2)
                e2 = sum(eps2) / len(eps2) if eps2 else 0.0441
                c2 = (orbits.advance_series(1e3, math.sqrt(e2), 2) - orbits.advance_series(1e3, math.sqrt(e2), 1)) \
                    * 1e6
                return {"value": float(c2), "unit": "", "label": T("slope of Δφ·p/M against M/p"),
                        "how": T("the next order of the advance, 6π(18 + ε²)/4 · (M/p)² per orbit, with ε² = {e2:.4f} "
                                 "the mean over the orbits with M/p ≤ 0.003 (lfphys.core.gravity.orbits.advance_series, "
                                 "verified against the exact elliptic integral; in a strong field the series' third "
                                 "term bends the line)", e2=e2), "kind": "engine"}
            if reference == "newton":
                return {"value": 0.0, "unit": "", "label": T("slope of Newton's Δφ against M/p"),
                        "how": T("Newton's orbit around one point mass is a closed ellipse: its radial and angular "
                                 "frequencies are equal"), "kind": "closed form"}
        if step_id == "dragging":
            a = max(float(v) for v in (values.get("spin") or [fixed.get("spin", 0.9)]))
            if reference in ("drag", "drag_slope"):
                return {"value": 16.0 * math.pi * a, "unit": "",
                        "label": T("intercept of Δ·p̄^{3/2} against M/p̄ (a = {a:g})", a=a) if reference == "drag"
                        else T("slope of Δ against p̄^{−3/2} (a = {a:g})", a=a),
                        "how": T("16πa: the retrograde minus the prograde advance per orbit to leading order (Stella, Vietri "
                                 "& Morsink 1999, eqs. (1), (2))"),
                        "kind": "closed form"}
            if reference == "mean":
                return {"value": 6.0 * math.pi, "unit": "", "label": T("intercept of Σ·p̄ against M/p̄"),
                        "how": T("6π: the spin cancels in the mean of the two directions (to leading order)"), "kind": "closed form"}
        if step_id == "inspiral":
            q = max(float(v) for v in (values.get("q") or [fixed.get("q", 0.01)]))
            peters = -192.0 * math.pi / 5.0 * q
            if reference in ("peters", "peters_y"):
                return {"value": peters, "unit": "",
                        "label": (T("slope of dP/dt against r₀^(−5/2) (q = {q:g})", q=q) if reference == "peters"
                                  else T("intercept of dP/dt · r₀^(5/2) against M/r₀ (q = {q:g})", q=q)),
                        "how": T("Peters's law: dP/dt = −(192π/5)q(M/r)^(5/2) on a circle (inspiral.circular_pdot, weak "
                                 "field)"),
                        "kind": "closed form"}
            if reference == "gr_next":
                return {"value": 1.5 * peters, "unit": "",
                        "label": T("slope of dP/dt · r₀^(5/2) against M/r₀ (q = {q:g})", q=q),
                        "how": T("the exact circular rate −(192π/5)q p^(−5/2)(1 + 3M/(2p) + …): 3/2 of the intercept "
                                 "(inspiral.circular_pdot)"), "kind": "closed form"}
        raise ValueError(T("no computed value {ref} for the step {step}", ref=str(reference), step=str(step_id)))

    # --- engine modules of this world ------------------------------------------------------------------------
    def engine_modules(self):
        gr = ["core.gravity.orbit_stream", "core.gravity.orbits", "core.gravity.kerr"]
        if self.spin > 0.0:
            gr = ["core.gravity.kerr_orbit_stream", "core.gravity.kerr_orbits", "core.gravity.kerr"]
        if self.q > 0.0:
            gr = gr + ["theories.approx.inspiral", "theories.approx.peters_mathews"]
        if self.law == "GR":
            mods = ["core.constants"] + gr + ["theories.approx.ppn"]
            if self.params["ghost"]:
                mods.append("theories.approx.newton")
        else:
            mods = ["core.constants", "theories.approx.newton"]
            if self.params["ghost"]:
                mods += gr
        return mods

    # --- initial data ------------------------------------------------------------------------------------------
    def _v_ref(self, r, law, prograde=True):
        """The reference speed of the 'speed' parameter: the local circular speed (GR: sqrt(M/(r - 2M)), measured by
        the static observer; below 3M, where there is no circular orbit, c) or Newton's sqrt(GM/r). Around a spinning
        hole the circular orbit's speed of that direction in the ring frame (``kerr_orbits.circular_ring_speed``), c
        inside that direction's circular photon orbit (EX2b §4.5)."""
        if law == "GR":
            if self.spin > 0.0:
                if r > kerr.photon_orbit(self.spin, prograde):
                    return abs(kerr_orbits.circular_ring_speed(self.spin, r, prograde))
                return 1.0
            return min(math.sqrt(1.0 / (r - 2.0)), 1.0)
        return math.sqrt(1.0 / r)

    def _launch_data(self, p, phi0):
        r0 = float(p["r0"])
        if self.R > 0 and r0 <= self.R:
            raise Refusal(T("r₀ = {r0:.6g}M is inside the body (radius {R:.6g}M)", r0=r0, R=self.R),
                          hint=T("set r₀ larger than {R:.6g}M", R=self.R))
        if self.law == "GR" and r0 <= 2.0:
            raise Refusal(T("r₀ is inside the horizon"), hint=T("set r₀ larger than 2M"))
        prograde = p.get("direction", "prograde") != "retrograde"
        k, alpha = float(p["speed"]), math.radians(float(p["angle"]))
        v = k * self._v_ref(r0, self.law, prograde)
        if self.law == "GR" and v >= 1.0:
            raise Refusal(T("the local speed {v:.6g} c is not below the speed of light", v=v),
                          hint=T("lower the speed"))
        v_r, v_phi = v * math.sin(alpha), v * math.cos(alpha)
        if abs(v_phi) <= 1e-12 * v:
            v_phi = 0.0  # radial launch (cos 90 deg is not exactly zero in floating point)
        if not prograde:
            v_phi = -v_phi  # against the spin: clockwise on the picture
        return {"r0": r0, "phi0": float(phi0), "v_r": v_r, "v_phi": v_phi, "v": v, "k": k,
                "alpha": float(p["angle"]), "how": "launch", "prograde": prograde}

    def _make_track(self, law, init, t0, tau0):
        r_stop = self.R if self.R > 0 else (2.0 if law == "GR" else 0.0)
        args = (init["r0"], init["phi0"], init["v_r"], init["v_phi"])
        if law == "GR":
            if math.hypot(init["v_r"], init["v_phi"]) >= 1.0:
                raise Refusal(T("in GR the local speed must be below c"))
            if init["r0"] <= 2.0:
                raise Refusal(T("the start is inside the horizon"))
            try:  # the engine's refusals of a launch (an unbound start of a radiating body: pn.unbound)
                if self.spin > 0.0:
                    return KerrTrack(self.spin, *args, t0=t0, tau0=tau0)
                if self.q > 0.0:
                    return InspiralTrack(self.q, *args, t0=t0, tau0=tau0)
            except ValueError as e:
                if isinstance(e, Refusal):
                    raise
                raise Refusal(text_of(e)) from e
            return GRTrack(*args, t0=t0, tau0=tau0, r_stop=r_stop)
        return NewtonTrack(*args, t0=t0, tau0=tau0, r_stop=r_stop)

    def _other(self):
        return "newton" if self.law == "GR" else "GR"

    def _twin_on(self, params=None):
        return (params or self.params).get("ghost_kind", "theory") == "twin"

    def _make_ghost(self, init, t0, tau0, params=None):
        """The ghost of a segment: the other theory's orbit from the same initial data, or the twin (EX2b §4.5): this
        world's orbit launched the other way round, from the same r₀, speed (of its own direction's circular speed)
        and angle; a push's state mirrored."""
        params = params or self.params
        if not self._twin_on(params):
            return self._make_track(self._other(), init, t0, tau0)
        if init["how"] == "launch":
            other = "prograde" if params.get("direction", "prograde") == "retrograde" else "retrograde"
            mir = self._launch_data({**params, "r0": init["r0"], "direction": other}, init["phi0"])
        else:
            mir = {**init, "v_phi": -init["v_phi"], "prograde": not init.get("prograde", True)}
        g = self._make_track(self.law, mir, t0, tau0)
        g.twin, g.init = True, mir
        return g

    # --- segments -------------------------------------------------------------------------------------------------
    def _start_segment(self, init, reason, launch, ghost_on):
        """Build the tracks first (may raise: then nothing changes), then commit the new segment at the current t."""
        tg = self.t / self.T_s
        if launch:
            tau0 = 0.0
        else:
            tau0 = self.track.state(tg, exact=True)["tau"]
        track = self._make_track(self.law, init, tg, tau0)
        ghost, ghost_note = None, None
        if ghost_on:
            try:
                ghost = self._make_ghost(init, tg, tau0)
            except ValueError as e:
                ghost_note = T("the ghost is not built: {why}", why=text_of(e))
        # commit
        self.seg += 1
        if launch:
            self.t_launch = self.t
        self.track, self.ghost, self.init = track, ghost, dict(init)
        self.seg_t0, self.seg_tau0 = self.t, tau0
        self.S = {"peri": [], "apo": [], "laps": [], "second": None, "notes": set(), "maxdev": 0.0,
                  "ghost_ends": set(), "gperi": [], "gapo": [], "interior": None, "end": None, "ten": None,
                  "far": None, "stages": {}, "osc": None}
        self._wbuf = {}
        info = self._orbit_info(track, init)
        self.info = info
        p_est = self._period_estimate(track, init) or track.dyn
        self._msg({"type": "segment", "t": self.t, "seg": self.seg, "reason": reason, "launch": launch,
                   "law": self.law, "init": init, **info, "t_window": 4.0 * p_est * self.T_s,
                   "ghost": self._ghost_info(ghost) if ghost else None})
        self._msg({"type": "event", "t": self.t, "kind": "segment", "text": self._segment_text(reason, init, info)})
        if ghost_note:
            self._msg({"type": "notice", "t": self.t, "text": ghost_note})
        if info["kind"] == "circular" and self.law == "GR" and init["r0"] < self._isco():
            self._msg({"type": "notice", "t": self.t,
                       "text": T("The circular orbit at r₀ = {r0:.6g}M < ISCO = {isco:.6g}M is unstable: rounding "
                                 "errors (~10⁻¹⁶) grow, and the body will leave it.",
                                 r0=init["r0"], isco=self._isco())})
        if isinstance(track, InspiralTrack):
            self._notes_inspiral(track)
        self.advance(self.t)  # what happens at the launch instant itself (e.g. a start at a turning point)

    def _isco(self, init=None):
        """The ISCO of the segment's direction (Schwarzschild's 6M; a spinning hole's prograde or retrograde one)."""
        init = init or getattr(self, "init", None) or {}
        if self.spin > 0.0 and not init.get("prograde", True):
            return self.special["isco_retro"]
        return self.special["isco"]

    def _orbit_info(self, track, init):
        """Kind of orbit and the closed-form references for this segment (the run's checks compare with them)."""
        kind = track.info["kind"]
        if isinstance(track, InspiralTrack) and track.info.get("radiation") == "inspiral":
            kind = "inspiral"
        ti = track.info
        d = {"kind": kind, "kind_text": _kind_text(kind, self.law), "r_peri": ti.get("r_peri"),
             "r_apo": ti.get("r_apo"), "e": None, "l": None, "em1": None, "elements": None,
             "adv_exact": None, "adv_ppn": None, "adv_series2": None, "period_ref": None, "period_t_ref": None,
             "rate_circ": None, "spread": ti.get("spread"), "moving": ti.get("moving"),
             "start_turning": ti.get("start_turning"), "double_root": ti.get("double_root"),
             "nearest_root": ti.get("nearest_root"), "u_cond": None, "u_sens": None,
             "isco": self._isco(init) if self.law == "GR" else None}
        if self.law == "GR" and isinstance(track, KerrTrack):
            return self._kerr_info(d, track, init)
        if self.law == "GR" and isinstance(track, InspiralTrack):
            return self._inspiral_info(d, track, init)
        if self.law == "GR":
            d.update(e=track.e, l=track.l, em1=track.em1)
            if kind == "bound":
                try:  # references from e^2 - 1 itself (no cancellation; review V4-7)
                    el = orbits.elements(track.e, abs(track.l), track.em1)
                    d["elements"] = {k: float(v) for k, v in el.items()}
                    d["elements"]["a"] = el["p"] / (1.0 - el["ecc"] ** 2)
                    d["adv_exact"] = orbits.periapsis_advance(track.e, abs(track.l), track.em1)
                    a_m = d["elements"]["a"] * self.M_m
                    d["adv_ppn"] = ppn.periapsis_advance(self.gm, a_m, el["ecc"])
                    d["adv_series2"] = orbits.advance_series(el["p"], el["ecc"], 2)
                    rp = orbits.radial_period(track.e, abs(track.l), track.em1)
                    d["period_t_ref"] = rp["t"] * self.T_s
                    d["rate_r_ref"] = rp["tau"] / rp["t"]  # the clock's mean rate over one radial period
                    cond = orbits.turning_conditioning(track.e, abs(track.l), track.em1)
                    d["u_cond"] = {"apo": float(cond[0]), "peri": float(cond[1])}
                    # how a relative change of e^2 - 1 moves each turning point: |e^2-1| / (l^2 |f'(u)| u)
                    u = orbits.turning_points(track.e, abs(track.l), track.em1)
                    l2 = track.l * track.l
                    fp = [2.0 * (u[i] - u[(i + 1) % 3]) * (u[i] - u[(i + 2) % 3]) for i in (0, 1)]
                    d["u_sens"] = {"apo": abs(track.em1) / (l2 * abs(fp[0]) * u[0]),
                                   "peri": abs(track.em1) / (l2 * abs(fp[1]) * u[1])}
                except ValueError:
                    pass
            if kind == "circular":
                r = init["r0"]
                d["rate_circ"] = math.sqrt(1.0 - 3.0 / r)
                d["period_ref"] = 2.0 * math.pi * r**1.5 * self.T_s
        else:
            ti = track.info
            if ti.get("a"):
                d["elements"] = {"a": ti["a"], "ecc": ti["ecc"], "r_peri": ti["r_peri"], "r_apo": ti["r_apo"],
                                 "p": ti["a"] * (1 - ti["ecc"] ** 2)}
                d["period_ref"] = ti["period"] * self.T_s
                d["adv_exact"] = 0.0
            d["E"] = track.E0  # specific energy in c^2 (v^2/2 - GM/r)
            d["h"] = track.h0  # specific angular momentum in M c
        return d

    def _kerr_info(self, d, track, init):
        """A spinning hole's segment (EX2b §4): the launch's constants and the engine's closed-form references
        (``kerr_orbits.equatorial_launch``: KerrOrbit's advance per radial period 2π(|Υ_φ|/Υ_r − 1) and radial period
        2πΓ/Υ_r; the circular orbit's period 2π(r^{3/2} ± a) and clock rate)."""
        L = track.launch
        kind = d["kind"]
        d.update(e=track.e, l=track.l, em1=track.em1, spin=self.spin, prograde=bool(L["prograde"]),
                 photon=float(L["photon"]), frame="ring")
        if kind == "bound" and L.get("p"):
            p, ecc = float(L["p"]), float(L["e"])
            d["elements"] = {"p": p, "ecc": ecc, "r_peri": float(L["r_peri"]), "r_apo": float(L["r_apo"]),
                             "a": p / (1.0 - ecc * ecc)}
            if L.get("advance") is not None:
                d["adv_exact"] = float(L["advance"])
                d["period_t_ref"] = float(L["period_r"]) * self.T_s
        if kind == "circular":
            r, a = init["r0"], self.spin
            sg = 1.0 if L["prograde"] else -1.0
            # Bardeen, Press & Teukolsky 1972: u^t = (r^{3/2} ± a)/(r^{3/4} √(r^{3/2} − 3r^{1/2} ± 2a)); Ω = ±1/(r^{3/2} ± a)
            d["rate_circ"] = r ** 0.75 * math.sqrt(r ** 1.5 - 3.0 * math.sqrt(r) + 2.0 * sg * a) / (r ** 1.5 + sg * a)
            d["period_ref"] = 2.0 * math.pi * (r ** 1.5 + sg * a) * self.T_s
            d["stable"] = bool(L.get("stable"))
        return d

    def _inspiral_info(self, d, track, init):
        """A radiating body's segment (EX2b §5): the launch's geodesic, its osculating (p, e) at the start, the
        separatrix parameter at the start and the size of the next post-Newtonian orders of the flux there."""
        s = track.s
        d.update(e=track.e, l=track.l, em1=track.em1, q=self.q, radiation=s.info.get("radiation"),
                 eps_sep_start=s.diagnostics.get("eps_sep_start"))
        if d["kind"] == "inspiral":
            p, ecc = track.p0, track.e0
            d["elements"] = {"p": p, "ecc": ecc, "r_peri": p / (1.0 + ecc), "r_apo": p / (1.0 - ecc),
                             "a": p / (1.0 - ecc * ecc)}
            d["flux_ratio0"] = float(peters_mathews.pn_flux_ratio(1.0 / p)) if p >= 6.0 else None
        return d

    def _inspiral_time_estimate(self):
        """A display scale (the screen's speed, EX2b §5.5: the whole inspiral in 25 played seconds), not a measured or
        reference quantity: the time to the separatrix by the averaged rates, ``inspiral.adiabatic_rates`` integrated
        in t from the start's (p, e) (the transition and the plunge add about 1 % to it)."""
        from scipy import integrate as _int
        el = self.info.get("elements") or {}
        p0, e0 = el.get("p"), el.get("ecc") or 0.0
        if not p0 or p0 <= 6.0 + 2.0 * e0:
            return self.track.dyn

        def rhs(t, y):
            p, ecc = y[0], max(y[1], 0.0)
            if not p > 6.0 + 2.0 * ecc + 1e-6:  # a trial step past the separatrix (the event stops before it)
                return [-1.0, 0.0]
            return list(inspiral.adiabatic_rates(p, ecc, self.q))

        def near(t, y):
            return y[0] - 6.0 - 2.0 * max(y[1], 0.0) - 0.05
        near.terminal = True
        sol = _int.solve_ivp(rhs, (0.0, 1e15), [p0, e0], rtol=1e-6, events=near)
        return float(sol.t[-1])

    def _notes_inspiral(self, track):
        """What the drawer says about an inspiral at its start (EX2b §5.1, E34R): the leading-order flux against the
        3.5PN test-mass flux at p₀; the separatrix parameter at the start."""
        info = self.info
        if info["kind"] != "inspiral":
            return
        p0 = info["elements"]["p"]
        fr = info.get("flux_ratio0")
        if fr is not None:
            self._check("pn", T("The radiated flux: the 3.5PN test-mass flux of a circular orbit at p = {p:.4g}M ÷ the "
                                "leading order used here", p=p0), fr, None, "", info=True,
                        note=T("lfphys.theories.approx.peters_mathews.pn_flux_ratio (Blanchet 2024, eq. (480), ν → 0): "
                               "the bench's leading-order (Peters–Mathews) fluxes are {d:.2g} % too large here, so the "
                               "inspiral is about that much too fast; the exact (Teukolsky) fluxes and the conservative "
                               "self-force are not computed (exact for circular orbits only)", d=100.0 * (1.0 / fr - 1.0)))
        eps = info.get("eps_sep_start")
        if eps is not None:
            self._check("eps0", T("Separatrix parameter at the start ε = T_r·|dΔ/dt|/Δ (Δ = p − 6 − 2e)"), eps, None, "",
                        info=True,
                        note=T("the adiabatic (orbit-averaged) stage ends where ε reaches κ = {k:g}, the onset of the "
                               "transition region of width O(q^(2/5)) (Ori & Thorne 2000); from ε ≥ κ the transition "
                               "starts at once (lfphys.theories.approx.inspiral.separatrix_parameter)",
                               k=inspiral.SEP_KAPPA))

    def _ghost_info(self, g):
        i = dict(g.info)
        i["law"] = g.theory
        i["kind_text"] = _kind_text(i["kind"], g.theory)
        if getattr(g, "twin", False):
            i["twin"] = True
            i["prograde"] = bool(g.init.get("prograde", True))
        i = {k: v for k, v in i.items() if k not in ("orbit", "frequencies")}
        return {k: (float(v) if isinstance(v, (np.floating,)) else v) for k, v in i.items()}

    def _segment_text(self, reason, init, info):
        s = T("{reason:cap}: r = {r:.6g}M, speed {v:.6g} c ({k:.4g} of the circular speed), angle {a:.4g}°. {law}: "
              "the orbit is {kind}", reason=reason, r=init["r0"], v=init["v"], k=init["k"], a=init["alpha"],
              law=LAW_SHORT[self.law], kind=info["kind_text"])
        if info.get("r_peri") and (info["kind"] == "bound" or (info["kind"] == "escape" and (info.get("moving") or 0) <= 0)):
            s = T("{a}, periapsis {r:.6g}M", a=s, r=info["r_peri"])  # (an outward escape never passes the periapsis behind it)
        if info.get("r_apo") and info["kind"] in ("bound", "plunge", "radial_fall"):
            s = T("{a}, apoapsis {r:.6g}M", a=s, r=info["r_apo"])
        if info.get("adv_exact"):
            s = T("{a}; periapsis advance per orbit (exact formula) {adv}", a=s, adv=_angle_text(info["adv_exact"]))
        return s

    def _period_estimate(self, track, init=None):
        """A time scale of the orbit (M units) for the default speed and the plot window: the radial period of a bound
        GR orbit (the engine's quadrature, ``orbits.radial_period``: in a strong field up to several Kepler periods, so
        that every orbit's periapsis comes back in the same played time: EX2's screens stop after a number of radial
        periods), else 2 pi a^{3/2} (bound), 2 pi r^{3/2} (circular); None otherwise. A display scale, not a measured or
        reference quantity."""
        i = track.info
        info = getattr(self, "info", None) or {}
        if track is self.track and self.law == "GR" and i.get("kind") == "bound" and info.get("period_t_ref"):
            return info["period_t_ref"] / self.T_s
        if track is self.track and self.spin > 0.0 and info.get("kind") == "circular" and info.get("period_ref"):
            return info["period_ref"] / self.T_s  # a spinning hole's circle: 2π(r^{3/2} ± a)
        if i.get("kind") == "bound" and i.get("r_apo"):
            a = 0.5 * (i["r_peri"] + i["r_apo"])
            return 2 * math.pi * a**1.5
        if i.get("kind") == "circular":
            return 2 * math.pi * (init or self.init)["r0"] ** 1.5
        return None

    # --- live parameters ----------------------------------------------------------------------------------------
    def live_values(self):
        return {k: self.params[k] for k in SCHEMA.live_ids()}

    def set_live(self, values):
        new, errors = SCHEMA.coerce_live(self.params, values)
        if errors:
            raise Refusal(_join(errors))
        changed = [k for k in SCHEMA.live_ids() if not _same(new[k], self.params[k])]
        if not changed:
            return T("no change")
        desc = _join([T("{label}: {old} → {new}", label=SCHEMA.by_id[k].label, old=_val(k, self.params[k]),
                        new=_val(k, new[k])) for k in changed])
        if any(k in LIVE_INIT for k in changed):
            init = self._launch_data(new, self._phi_now())
            ghost_on = bool(new["ghost"])
            old = self.params
            self.params = new  # _start_segment reads only init and ghost_on; restored if it raises
            try:
                self._start_segment(init, T("new initial data ({what})", what=desc), launch=True, ghost_on=ghost_on)
            except ValueError:
                self.params = old
                raise
            return desc
        if "ghost" in changed or ("ghost_kind" in changed and new["ghost"]):
            if new["ghost"]:
                st = self.init
                try:  # the other theory (or the twin) from this segment's initial data, from the segment's start
                    self.ghost = self._make_ghost(st, self.seg_t0 / self.T_s, self.seg_tau0, params=new)
                    self.S["gperi"], self.S["gapo"], self.S["ten"] = [], [], None
                except ValueError as e:
                    raise Refusal(T("the ghost is not built: {why}", why=text_of(e))) from e
                self._msg({"type": "ghost", "t": self.t, "seg": self.seg, "info": self._ghost_info(self.ghost)})
                # its past up to now (a computation about the other theory), in slices: a late switch must not block
                # the worker (review V4-16); what is not computed now follows in the next steps of the world
                self._reveal_ghost(self.t / self.T_s, budget=GHOST_SLICE_S)
            else:
                self.ghost = None
                self._msg({"type": "ghost", "t": self.t, "seg": self.seg, "info": None})
        self.params = new
        return desc

    def _phi_now(self):
        st = self.track.state(self.t / self.T_s) if self.track else None
        return float(st["phi"]) if st else 0.0

    # --- actions ------------------------------------------------------------------------------------------------
    def _actions(self):
        return [
            {"name": "boost", "label": T("Push"), "button": T("push"),
             "help": T("An instantaneous change of the speed along the motion (in the frame of the static observer "
                       "at this point): a fraction of the current speed, negative to brake. The body's clock keeps "
                       "running."),
             "args": [{"id": "dv", "label": T("Δv, fraction of the speed"), "type": "float", "default": 0.05,
                       "min": -1.0, "max": 1.0}]},
            {"name": "relaunch", "label": T("New launch of the body"),
             "help": T("The body is launched again from the initial data of the panel “Launch of the body” (r₀, "
                       "speed, angle) at the current moment, from its current direction to the centre; the body's "
                       "clock starts from zero."), "args": []},
        ]

    def action(self, name, args):
        tg = self.t / self.T_s
        if name == "relaunch":
            init = self._launch_data(self.params, self._phi_now())
            self._start_segment(init, T("a new launch of the body"), launch=True, ghost_on=bool(self.params["ghost"]))
            return T("the body is launched again")
        if name == "boost":
            dv = float(args.get("dv", 0.05))
            if not -1.0 <= dv <= 1.0:
                raise Refusal(T("Δv is a fraction of the speed from −1 to 1"))
            if isinstance(self.track, InspiralTrack):
                raise Refusal(T("a push is not offered to a radiating body: its orbit is an inspiral, not one "
                                "geodesic"), hint=T("set the mass ratio to 0, or launch the body again"))
            if self.track.ended(tg):
                raise Refusal(T("the body is no longer on its orbit ({end})",
                                end=END_TEXT.get(self.track.end_event["kind"], "")))
            st = self.track.state(tg, exact=True)
            vr, vp = st["v_r"], st["v_phi"]
            if vr is None:
                raise Refusal(T("the body's state at this moment was not found"))
            v = math.hypot(vr, vp)
            if v == 0.0:
                raise Refusal(T("the body is at rest relative to the static observer: the direction of motion is "
                                "undefined"))
            f = 1.0 + dv
            vr, vp = vr * f, vp * f
            if abs(vp) <= 1e-12 * abs(vr):
                vp = 0.0
            if abs(vr) <= 1e-12 * abs(vp):
                vr = 0.0  # the dense-output state of a circular orbit has v_r ~ 1e-17: rounding (review V4-1)
            if self.law == "GR" and math.hypot(vr, vp) >= 1.0:
                raise Refusal(T("after the push the speed would be {v:.6g} c, not below c", v=math.hypot(vr, vp)),
                              hint=T("take a smaller Δv"))
            r = st["r"]
            prograde = vp > 0.0 if vp else self.init.get("prograde", True)
            vref = self._v_ref(r, self.law, prograde)
            init = {"r0": r, "phi0": st["phi"], "v_r": vr, "v_phi": vp, "v": math.hypot(vr, vp),
                    "k": math.hypot(vr, vp) / vref, "alpha": math.degrees(math.atan2(vr, abs(vp))) if vp or vr else 0.0,
                    "how": "boost", "prograde": prograde}
            self._start_segment(init, T("a push Δv = {dv:+.4g} of the speed", dv=dv), launch=False,
                                ghost_on=bool(self.params["ghost"]))
            return T("push: speed {v0:.6g} c → {v1:.6g} c at r = {r:.6g}M", v0=v, v1=math.hypot(vr, vp), r=r)
        raise Refusal(T("unknown action {name}", name=str(name)))

    # --- messages and checks --------------------------------------------------------------------------------------
    def _msg(self, meta, blobs=None):
        if self._buf is not None:
            self._buf.append((meta, blobs))
        else:
            self.emit(meta, blobs)

    def after_header(self):
        buf, self._buf = self._buf, None
        for meta, blobs in buf:
            self.emit(meta, blobs)

    def _check(self, cid, label, value, ref, unit="", note="", tol=1e-9, ok=None, info=False):
        rel = None
        if ref is not None and value is not None and ref != 0 and math.isfinite(value):
            rel = (value - ref) / abs(ref)
        d = {"type": "check", "t": self.t, "id": f"s{self.seg}.{cid}", "label": label, "value": value, "ref": ref,
             "unit": unit, "rel": rel, "group": self._group(), "note": note, "tol": tol}
        if ok is not None:
            d["ok"] = bool(ok)
        if info:
            d["info"] = True
        self._msg(d)

    def _group(self):
        return T("Segment {seg:d} ({law}, {kind})", seg=self.seg, law=LAW_SHORT[self.law], kind=self.info["kind_text"])

    # --- time ---------------------------------------------------------------------------------------------------
    def max_step(self):
        if self._windowed():  # an inspiral of 10⁴ turns: long steps (its trail is sent with the frames)
            return 64.0 * self.track.dyn * self.T_s
        return 0.5 * self.track.dyn * self.T_s

    def _windowed(self):
        """An inspiral's trail is windowed (EX2b §5.5): the last two turns are drawn, sent with each frame."""
        return self.info["kind"] == "inspiral"

    def advance(self, t_target):
        tg = t_target / self.T_s
        self.t = max(self.t, t_target)  # checks and messages carry the time they are revealed at
        out, evs = self.track.take(tg)
        if out is not None:
            if self._windowed():
                self._window_add("trail", out)
            else:
                self._trail("trail", out, rate=True)
            if self.info["kind"] == "circular":  # the largest departure from r0 seen so far (circle checks)
                r0 = self.init["r0"]
                self.S["maxdev"] = max(self.S["maxdev"], float(np.max(np.abs(out["r"] - r0))) / r0)
            if self.info["kind"] in ("escape", "radial_escape") and self.S["far"] is None:
                self._far(out)
        for e in evs:
            self._on_event(e)
        # the twin keeps pace with the body once it has caught up (an atlas's frames must not depend on the CPU's speed)
        twin = self.ghost is not None and getattr(self.ghost, "twin", False) and self.ghost.caught_up
        self._reveal_ghost(tg, budget=None if twin else GHOST_SLICE_S)
        self.t = t_target

    def _far(self, out):
        """An unbound orbit passes FAR_R0 × r₀ (EX2b §4.5: the screens stop there; the escape itself, at 1000 r₀, can
        be 10⁴ M later): an event at the first revealed sample beyond, its time interpolated between the samples."""
        rf = FAR_R0 * self.init["r0"]
        k = np.nonzero(out["r"] >= rf)[0]
        if not k.size:
            return
        i = int(k[0])
        t_e = float(out["t"][i])
        if i > 0 and out["r"][i] > out["r"][i - 1]:
            w = (rf - out["r"][i - 1]) / (out["r"][i] - out["r"][i - 1])
            t_e = float(out["t"][i - 1] + w * (out["t"][i] - out["t"][i - 1]))
        st = self.track.state(t_e, exact=True)
        self.S["far"] = {"t": t_e, "r": st["r"], "tau": st["tau"]}
        self._msg({"type": "event", "t": t_e * self.T_s, "kind": "far",
                   "text": T("The body is beyond {k:g} r₀ = {r:.6g}M on an orbit that does not come back (no turning "
                             "point outward): it escapes", k=FAR_R0, r=st["r"])})
        self._checks_far()

    def _reveal_ghost(self, tg, budget=None):
        if self.ghost is not None:
            gout, gevs = self.ghost.take(tg, budget=budget)
            if not self.ghost.caught_up and "ghost_lag" not in self.S["notes"]:
                self.S["notes"].add("ghost_lag")
                self._msg({"type": "notice", "t": self.t,
                           "text": T("The ghost is being computed from the start of the segment in parts while the "
                                     "world runs; until then its trace is shorter.")})
            twin = getattr(self.ghost, "twin", False)
            if gout is not None:
                if self._windowed():
                    self._window_add("gtrail", gout)
                else:
                    self._trail("gtrail", gout, rate=False)
            for e in gevs:
                if e["kind"] in END_TEXT:
                    key = (e["kind"], round(e["t"], 6))
                    if key in self.S["ghost_ends"]:
                        continue  # the ghost was rebuilt after a toggle: its end is not reported twice (V4-14)
                    self.S["ghost_ends"].add(key)
                    txt = (T("Twin: {end} at r = {r:.6g}M", end=END_TEXT[e["kind"]], r=e["r"]) if twin else
                           T("Ghost ({law}): {end} at r = {r:.6g}M", law=LAW_SHORT[self.ghost.theory],
                             end=END_TEXT[e["kind"]], r=e["r"]))
                    self._msg({"type": "event", "t": e["t"] * self.T_s, "kind": "ghost", "text": txt})
                elif e["kind"] == "peri":
                    self.S["gperi"].append(e)  # its periapses (their swept angle) for the protractor on the ghost
                    if not (self._windowed() and len(self.S["gperi"]) > 12):
                        self._msg({"type": "gapsis", "t": e["t"] * self.T_s, "seg": self.seg,
                                   "x": e["x"], "y": e["y"], "r": e["r"]})
                    if twin:
                        self._ten_orbits()
                elif e["kind"] == "apo":
                    self.S["gapo"].append(e)

    def _ten_orbits(self):
        """Lab «Frame dragging» (EX2b §4.5): the body's and the twin's turn of the periapsis after ten orbits each
        (each latched at its own eleventh periapsis, the launch's counted); once both are, the event «ten orbits»."""
        S = self.S
        P, G = S["peri"], S["gperi"]
        if S["ten"] is not None or len(P) < 11 or len(G) < 11:
            return
        S["ten"] = max(P[10]["t"], G[10]["t"])
        self._msg({"type": "event", "t": S["ten"] * self.T_s, "kind": "ten_orbits",
                   "text": T("Both bodies have made ten orbits: the turn of the periapsis {a:.6g}° (this body), "
                             "{b:.6g}° (the twin)", a=math.degrees(P[10]["psi"] - P[0]["psi"] - 20.0 * math.pi),
                             b=math.degrees(G[10]["psi"] - G[0]["psi"] - 20.0 * math.pi))})

    # --- an inspiral's windowed trail (EX2b §5.5: the last two turns, sent with each frame) ----------------------------
    WINDOW_TURNS = 2.0
    WINDOW_SAMPLES = 32  # samples per turn sent (the stream's 240 per turn thinned: drawing only; EX2b §8's budget)

    def _window_add(self, typ, out):
        b = self._wbuf.get(typ)
        cols = ("t", "x", "y", "r", "p", "e") if "p" in out else ("t", "x", "y", "r")
        if b is None:
            b = self._wbuf[typ] = {k: np.zeros(0) for k in cols}
            b["sent"] = -math.inf
        for k in cols:
            b[k] = np.concatenate([b[k], np.asarray(out[k], float)])
        self._window_trim(b)

    def _window_span(self):
        """The time of the last two turns: from the body's turns (the latest two intervals), else from r: 2·2πr^{3/2}."""
        L = self.S["laps"]
        if len(L) >= 3:
            return float(L[-1]["t"] - L[-3]["t"])
        r = self.track.last["r"] if self.track.last else self.init["r0"]
        return self.WINDOW_TURNS * 2.0 * math.pi * r ** 1.5

    def _window_trim(self, b):
        if not len(b["t"]):
            return
        lo = max(b["sent"], float(b["t"][-1]) - 1.05 * self._window_span())
        k = int(np.searchsorted(b["t"], lo, side="right"))
        if k:
            for key in [x for x in b if x != "sent"]:
                b[key] = b[key][k:]

    def _window_flush(self):
        """Send what the windows hold (the newest two turns, thinned to WINDOW_SAMPLES per turn), once: the next
        flush sends only later samples, so a trail's samples stay in time order."""
        for typ, b in self._wbuf.items():
            n = len(b["t"])
            if not n:
                continue
            k = max(1, int(round(240 / self.WINDOW_SAMPLES)))
            idx = np.unique(np.concatenate([np.arange(0, n, k), [n - 1]]))
            blobs = {c: b[c][idx] * (self.T_s if c == "t" else 1.0) for c in ("t", "x", "y")}  # (r: drawn from x, y)
            meta = {"type": typ, "t": float(b["t"][-1]) * self.T_s, "seg": self.seg, "n": int(len(idx)),
                    "win": self._window_span() * self.T_s}
            if "p" in b:
                p, e = float(b["p"][-1]), float(b["e"][-1])
                meta["p"] = p if math.isfinite(p) else None
                meta["e"] = e if (math.isfinite(e) and math.isfinite(p)) else None
            self._msg(meta, blobs)
            b["sent"] = float(b["t"][-1])
            for key in [x for x in b if x != "sent"]:
                b[key] = b[key][:0]

    def _trail(self, typ, out, rate):
        """Send revealed samples. A step that reveals more than ~3 turns (high speed) keeps the newest two turns at
        full resolution and every 4th sample (at most 1500) of the rest: drawing only, the record stays small."""
        n = len(out["t"])
        idx = np.arange(n)
        full = 480
        if n > 720:
            k = max(4, int(math.ceil((n - full) / 1500)))
            idx = np.concatenate([np.arange(0, n - full, k), np.arange(n - full, n)])
        blobs = {"t": out["t"][idx] * self.T_s, "x": out["x"][idx], "y": out["y"][idx], "r": out["r"][idx]}
        if rate:
            blobs["lag"] = out["lag"][idx]  # 1 - dtau/dt in double precision (Mercury: 6e-8)
        self._msg({"type": typ, "t": float(out["t"][-1]) * self.T_s, "seg": self.seg, "n": int(len(idx))}, blobs)

    def _on_event(self, e):
        k = e["kind"]
        te = e["t"] * self.T_s
        S = self.S
        if k in ("peri", "apo"):
            lst = S[k]
            lst.append(e)
            n = len(lst)
            adv = (lst[-1]["psi"] - lst[-2]["psi"] - 2 * math.pi) if n >= 2 else None
            shift = (lst[-1]["psi"] - lst[0]["psi"] - 2 * math.pi * (n - 1)) if n >= 2 else 0.0
            if not self._windowed():  # (an inspiral's 10⁴ apsides are not drawn: its turns' events say where it is)
                self._msg({"type": "apsis", "t": te, "seg": self.seg, "kind": k, "n": n, "x": e["x"], "y": e["y"],
                           "r": e["r"], "phi": e["phi"], "adv": adv, "shift": shift,
                           "dt": (lst[-1]["t"] - lst[-2]["t"]) * self.T_s if n >= 2 else None})
            if k == "peri" and (_counted_sparse(n) if self._windowed() else _counted(n)):
                txt = T("Periapsis no. {k:d}: r = {r:.8g}M, φ = {phi:.6g}°", k=n, r=e["r"],
                        phi=math.degrees(e["phi"]) % 360)
                if adv is not None:
                    txt = T("{a}; advance per orbit {adv}", a=txt, adv=_angle_text(adv))
                self._msg({"type": "event", "t": te, "kind": "periapsis", "text": txt})
            kerr_track = isinstance(self.track, KerrTrack)
            if k == "peri" and n >= 2 and _due(n):
                self._checks_advance_kerr() if kerr_track else self._checks_advance()
            if k == "apo" and _due(n):
                self._checks_turning_kerr(e, "apo") if kerr_track else self._checks_turning(e, "apo")
            if k == "peri" and _due(n):
                self._checks_turning_kerr(e, "peri") if kerr_track else self._checks_turning(e, "peri")
            if k == "peri" and self.ghost is not None and getattr(self.ghost, "twin", False):
                self._ten_orbits()
            if self._mercury() and S["peri"] and S["apo"] and "merc" not in S["notes"]:
                S["notes"].add("merc")
                rp, ra = S["peri"][0]["r"], S["apo"][0]["r"]
                self._check("merc_a", T("Semi-major axis (r_p + r_a)/2 from the orbit's events ↔ Mercury"),
                            0.5 * (rp + ra) * self.M_m / AU, MERCURY_A_AU, T("au"), tol=1e-6,
                            note=T("measured: the first periapsis and apoapsis of this run; reference: NASA NSSDCA "
                                   "Mercury Fact Sheet (J2000); the difference O(M/r) ~ 3·10⁻⁸ is GR's contribution "
                                   "to the initial data"))
                self._check("merc_e", T("Eccentricity (r_a − r_p)/(r_a + r_p) from the orbit's events ↔ Mercury"),
                            (ra - rp) / (ra + rp), MERCURY_ECC, "", tol=1e-6,
                            note=T("measured: the first periapsis and apoapsis of this run; reference: NASA NSSDCA "
                                   "(J2000)"))
        elif k == "lap":
            S["laps"].append(e)
            n = len(S["laps"])
            if self.info["kind"] == "circular" and _counted(n):  # a turn of a circle: the stop rules count them
                self._msg({"type": "event", "t": te, "kind": "turn",
                           "text": T("Turn no. {k:d} of the circular orbit: the distant clock {t:.8g} GM/c³ and the "
                                     "body's clock {tau:.8g} GM/c³ since the start", k=n,
                                     t=e["t"] - self.seg_t0 / self.T_s, tau=e["tau"] - self.seg_tau0)})
            if self.info["kind"] == "inspiral" and _counted_sparse(n):  # an inspiral's turns: Lab part 4 counts them
                txt = T("Turn no. {k:d}: the distant clock {t:.8g} GM/c³ since the start", k=n,
                        t=e["t"] - self.seg_t0 / self.T_s)
                if e.get("p") is not None and math.isfinite(e["p"]):
                    txt = T("{a}; the osculating orbit p = {p:.8g}M, e = {e:.4g}", a=txt, p=e["p"], e=e["e"])
                self._msg({"type": "event", "t": te, "kind": "turn", "text": txt})
            if self.info["kind"] == "circular" and _due(n):
                self._checks_circular()
            if self.info["kind"] == "inspiral" and _due_inspiral(n):
                self._checks_inspiral(e, n)
        elif k == "reverse":
            self._msg({"type": "event", "t": te, "kind": "reverse",
                       "text": T("Dragged round by the hole: the retrograde body's angle φ stops and turns with the "
                                 "spin (dφ/dt = 0 at r = {r:.8g}M = 2M + 2aE/|L|; inside, every orbit turns with the "
                                 "hole)", r=e["r"])})
        elif k in STAGE_TEXT:
            S["stages"][k] = e
            txt = T("{what:cap}: r = {r:.8g}M at the distant clock {t:.8g} GM/c³", what=STAGE_TEXT[k], r=e["r"],
                    t=e["t"] - self.seg_t0 / self.T_s)
            if e.get("p") is not None and math.isfinite(e["p"]) and k == "transition":
                txt = T("{a}; the osculating orbit p = {p:.6g}M, e = {e:.4g}", a=txt, p=e["p"], e=e["e"])
            self._msg({"type": "event", "t": te, "kind": k, "text": txt})
            self._checks_stage(e, k)
        elif k in END_TEXT:
            S["end"] = e
            v = math.hypot(e.get("v_r") or 0.0, e.get("v_phi") or 0.0)
            tau = e["tau"] * self.T_s  # the body's clock since its launch
            txt = T("{end:cap}: r = {r:.8g}M, the body's proper time τ = {tau:.6g} s", end=END_TEXT[k], r=e["r"],
                    tau=tau)
            if k == "horizon":
                txt = T("{a} (a distant observer sees the body only approach r = 2M asymptotically; here the "
                        "computation stops at r − 2M = 2·10⁻⁶ M)", a=txt)
                I = self._interior()
                if I is not None:
                    txt = T("{a}. The body's own clock goes on: it crosses r = 2M at τ = {th:.6g} s and reaches r = 0 "
                            "at τ = {t0:.6g} s, {din:.4g} s after the horizon (by quadrature past the stop)", a=txt,
                            th=I["tau_horizon"] * self.T_s, t0=I["tau_centre"] * self.T_s,
                            din=I["dtau_inside"] * self.T_s)
            if k == "surface":
                txt = T("{a}, impact speed {v:.6g} c (a static observer at the surface)", a=txt, v=v)
            self._msg({"type": "event", "t": te, "kind": k, "text": txt})
            self._checks_end(e)
            self._check_outcome(k)

    # --- checks ---------------------------------------------------------------------------------------------------
    def _adv_unit(self, adv):
        return ("″", ARCSEC) if abs(adv) < math.radians(1.0) else ("°", math.pi / 180.0)

    def _apsis_tol(self, adv):
        """Relative tolerance of a measured advance: the integrator's phase floor (~1e-12 rad per orbit) and the
        location of apsides on a nearly circular orbit (APSIS_PHASE/spread)."""
        s = self.info.get("spread") or 1.0
        return max(1e-8, (2e-11 + APSIS_PHASE / s) / abs(adv)) if adv else None

    def _checks_advance(self):
        P = self.S["peri"]
        n = len(P)
        info = self.info
        mean = (P[-1]["psi"] - P[0]["psi"]) / (n - 1) - 2 * math.pi
        period = (P[-1]["t"] - P[0]["t"]) / (n - 1) * self.T_s
        orbits_n = n - 1
        spread = info.get("spread") or 1.0
        if self.law == "GR":
            ref = info["adv_exact"]
            if ref is None:
                return
            unit, sc = self._adv_unit(ref)
            tol = self._apsis_tol(ref)
            self._check("adv", T("Periapsis advance per orbit: measured on the orbit ↔ the exact elliptic integral"),
                        mean / sc, ref / sc, unit, tol=tol,
                        note=T("the angle between successive periapses (zeros of du/dφ in the integrator's output) "
                               "minus 360°, the mean over the orbits observed ({turns:d}); reference: "
                               "lfphys.core.gravity.orbits.periapsis_advance (4K(m)/√(2(u₃−u₁)) − 2π) from e² − 1 "
                               "without loss of precision", turns=orbits_n))
            el = info["elements"]
            mp = 1.0 / el["p"]
            ecc = el["ecc"]
            c2 = (18.0 + ecc * ecc) / 4.0 * mp
            c3 = 5.0 / 12.0 * (54.0 + 9.0 * ecc * ecc) * mp * mp
            if mp <= 0.02:
                self._check("ppn", T("The same ↔ 6πM/p·[1 + (18 + ε²)/4·M/p] (weak field: PPN and the next order)"),
                            mean / sc, info["adv_series2"] / sc, unit, tol=1.5 * c3 + tol,
                            note=T("M/p = {mp:.3g}; the first term 6πM/p = {first:.10g}{unit}: "
                                   "lfphys.theories.approx.ppn (γ = β = 1); the second-order correction {c2:.3g} "
                                   "relative and the third term (5/12)(54 + 9ε²)(M/p)² = {c3:.3g}: "
                                   "lfphys.core.gravity.orbits.advance_series, verified against the exact integral "
                                   "(lfphys/tests/test_relativity_gravity.py); tolerance 1.5× the third term + the "
                                   "numerical one", mp=mp, first=info["adv_ppn"] / sc, unit=unit, c2=c2, c3=c3))
            else:
                ratio = mean / info["adv_ppn"]
                self._check("ppn", T("6πM/p (PPN, first order): here M/p = {mp:.3g}, outside its domain of validity",
                                     mp=mp),
                            info["adv_ppn"] / sc, None, unit,
                            note=T("the measured advance is {n:.4g} times larger: the expansion in M/p does not work "
                                   "in a strong field (the next-order correction ≈ {c2:.3g})", n=ratio, c2=c2))
            cent = mean * CENTURY_S / period / ARCSEC
            if mp > 0.02:
                pass  # per century only means something in a weak field
            elif self._mercury():
                self._check("century", T("Mercury's perihelion advance per Julian century (measured)"), cent,
                            MERCURY_GR_ARCSEC_PER_CENTURY, T("″/century"), tol=2e-4,
                            note=T("measured: the advance per orbit × ({days} days / the run's radial period); "
                                   "reference {ref}″ per century: Will 2014, Living Rev. Relativ. 17, 4, Eq. (65), "
                                   "γ = β = 1, without the Sun's J2 (+{j2}″); tolerance: the precision of the reference "
                                   "as quoted ({prec}″)", days=36525, ref=MERCURY_GR_ARCSEC_PER_CENTURY, j2=0.03,
                                   prec=0.01))
            else:
                self._check("century", T("Periapsis advance per Julian century (measured)"), cent, None,
                            T("″/century"), note=T("the advance per orbit × ({days} days / the radial period)",
                                                   days=36525))
            ref_t = info.get("period_t_ref")
            self._check("period", T("Radial period (t), measured ↔ the quadrature 2∫e dr/((1 − 2M/r)√R)"), period,
                        ref_t, T("s"), tol=1e-9 + 2.0 * APSIS_PHASE / spread,
                        note=T("the time between periapses; a reference without differential equations: "
                               "lfphys.core.gravity.orbits.radial_period (a smooth χ quadrature over the turning "
                               "points)"))
            if self.S["second"] is None:
                self._second_scheme_bound()
        else:
            ref_p = info["period_ref"]
            tol_a = 1e-9 + APSIS_PHASE_NEWTON / spread
            self._check("adv", T("Periapsis advance per orbit (Newton) ↔ 0: the ellipse is closed"), mean / ARCSEC,
                        0.0, "″", tol=tol_a / ARCSEC, ok=abs(mean) <= tol_a,
                        note=T("the angle between periapses (zeros of r·v) minus 360°, the mean over the orbits "
                               "observed ({turns:d}); tolerance {tol:.2g} rad (the precision of locating the "
                               "periapses)", turns=orbits_n, tol=tol_a))
            if ref_p:
                dE = self.track.drift["E"]
                self._check("period", T("Period (the time between periapses) ↔ Kepler's law 2π√(a³/GM)"), period,
                            ref_p, T("s"), tol=1e-8 + 2.0 * dE + 2.0 * APSIS_PHASE_NEWTON / spread,
                            note=T("a = −GM/(2E) from the initial data; tolerance 10⁻⁸ + 2× the measured energy drift "
                                   "({dE:.2g}: the period of the integrated orbit changes by 1.5 δE/E)", dE=dE))
            self._checks_newton_conservation()

    def _checks_turning(self, e, which):
        info = self.info
        if self.law != "GR" or info["kind"] != "bound" or not info.get("elements"):
            return
        el = info["elements"]
        ref = el["r_peri"] if which == "peri" else el["r_apo"]
        lab = (T("Periapsis: r at the event du/dφ = 0 on the orbit ↔ the root of f(u) (a turning point)")
               if which == "peri" else
               T("Apoapsis: r at the event du/dφ = 0 on the orbit ↔ the root of f(u) (a turning point)"))
        # the reference is computed from e^2 - 1 itself (review V4-7), its roots at 30 digits; what remains is the
        # rounding of the cubic's coefficients, amplified where two turning points come together (near the ISCO)
        cond = (info.get("u_cond") or {}).get(which) or 1.0
        sens = (info.get("u_sens") or {}).get(which) or 0.0
        drift = abs(e["em1_state"] - info["em1"]) / abs(info["em1"])
        tol = 1e-11 + 4.0 * 2.2e-16 * cond + 2.0 * sens * drift
        self._check("r_" + which, lab, e["r"], ref, "M", tol=tol,
                    note=T("reference: lfphys.core.gravity.orbits.elements from e² − 1 (without loss of precision), "
                           "the roots of the cubic to 30 significant digits; tolerance 10⁻¹¹ + 4ε·κ + 2·s·δ: κ = "
                           "Σ|terms of f|/(|f′(u)|·u) = {cond:.3g} (the root's conditioning), δ = {drift:.2g} the "
                           "measured drift of e² − 1 at this event (the row below), s = {sens:.3g} how much it moves "
                           "the turning point", cond=cond, drift=drift, sens=sens))
        self._check("em1", T("e² − 1 from the body's state at the turning point ↔ the initial one (the integration "
                             "drift)"),
                    e["em1_state"], info["em1"], "", tol=1e-9,
                    note=T("the first integral e² − 1 = l²(u'² + u² − 2u³) − 2u from the integrator's (u, du/dφ), "
                           "u = M/r"))

    def _second_scheme_bound(self):
        """The same initial data integrated by the independent scheme (geodesic equations in proper time)."""
        P = self.S["peri"]
        init = self.init
        tau_end = (P[1]["tau"] - self.seg_tau0) + 0.25 * (P[1]["tau"] - P[0]["tau"])
        g = orbit_stream.geodesic_tau(init["r0"], init["v_r"], init["v_phi"], tau_end,
                                      r_stop=self.R if self.R > 0 else 2.0)
        self.S["second"] = g
        main = P[1]["psi"] - P[0]["psi"] - 2 * math.pi
        ref = self.info["adv_exact"]
        if len(g["peri_phi"]) >= 2:
            sec = abs(g["peri_phi"][1] - g["peri_phi"][0]) - 2 * math.pi
            unit, sc = self._adv_unit(ref)
            self._check("adv2", T("Advance over the first orbit: the second scheme (geodesic equations in τ) ↔ the "
                                  "main one"),
                        sec / sc, main / sc, unit, tol=2.0 * self._apsis_tol(ref),
                        note=T("lfphys.core.gravity.orbit_stream.geodesic_tau: (t, r, φ) from the Christoffel symbols; "
                               "e, l and the normalisation are not imposed"))
        self._drift_checks(g)

    def _drift_checks(self, g):
        """Drifts of the second scheme. e and the norm are compared with the binding energy |e^2 - 1| (review V4-8:
        in a weak field |e - 1| ~ 1e-8, so a drift of e of 1e-9 relative to e would be 8 % of it); in these variables
        double precision resolves it only to ~eps/|e^2 - 1| per step (measured up to ~30 eps over an eccentric orbit
        from 1e8 M), hence the tolerance max(1e-9, 100 eps/|e^2 - 1|)."""
        floor = g["binding_floor"] or 0.0
        tol = max(1e-9, 100.0 * floor)
        eb, nb = g["e_drift_binding"], g["norm_drift_binding"]
        self._check("drift_e", T("Second scheme: the drift of e² relative to the binding energy |e² − 1|"), eb, None,
                    "", tol=tol, ok=eb is not None and eb <= tol,
                    note=T("the maximum of |e² − e₀²|/|e₀² − 1| over the orbit, |e² − 1| = {em1:.3g}; the precision "
                           "limit of the variables ~{floor:.1g}; tolerance {tol:.2g}", em1=abs(g["em1"]), floor=floor,
                           tol=tol))
        self._check("drift_l", T("Second scheme: the drift of l = r² dφ/dτ"), g["l_drift"], None, "", tol=1e-9,
                    ok=g["l_drift"] <= 1e-9,
                    note=T("relative, the maximum over the orbit; in the main scheme (Binet) l is a parameter of the "
                           "equation"))
        self._check("drift_n", T("Second scheme: the normalisation |u·u + 1| relative to |e² − 1|"), nb, None, "",
                    tol=tol, ok=nb is not None and nb <= tol,
                    note=T("the maximum over the orbit; tolerance {tol:.2g}", tol=tol))

    def _checks_circular(self):
        """Circle checks. «Circular» is granted up to a relative spread s = (r_apo - r_peri)/r_peri of 1e-6; the mean
        rate and the lap time of such an orbit differ from the exact circle by O(s), so the tolerance is 1e-10 + 3 s
        (GR; Newton 1e-8 + 3 s). On an unstable circle (r0 < 6M) rounding grows: laps are checked only while the
        largest departure from r0 seen so far stays below 1.5 s + 2e-11 (the rate moves by ~2M/(r - 2M) of it)
        (review V4-5)."""
        L = self.S["laps"]
        n = len(L)
        e = L[-1]
        r0 = self.init["r0"]
        s = self.info.get("spread") or 0.0
        guard = 1.5 * s + 2e-11
        # (a Newtonian circle is neutrally stable: a departure from r0 is only the integration's own error, bounded by the
        # period and conservation rows; the regularised integration restarts every chunk and drifts ~3e-11 per turn)
        if self.law == "GR" and self.S["maxdev"] > guard:
            if "left" not in self.S["notes"]:
                self.S["notes"].add("left")
                self._msg({"type": "notice", "t": self.t,
                           "text": T("The body is leaving its circular orbit (r deviates by up to {dev:.2g} r₀, "
                                     "orbits completed: {turns:d}; the spread of the turning points {s:.2g}): an "
                                     "instability; the circular-orbit checks stop here.", dev=self.S["maxdev"], turns=n, s=s)})
            return
        dt = e["t"] * self.T_s - self.seg_t0
        dtau = (e["tau"] - self.seg_tau0) * self.T_s

        def note_s(base):
            return T("{a}; the orbit is circular with a spread of the turning points s = {s:.2g}, the tolerance "
                     "includes 3s", a=base, s=s)

        if self.law == "GR" and isinstance(self.track, KerrTrack):
            tol = 1e-10 + 3.0 * s
            self._check("rate", T("dτ/dt on a circular orbit: Δτ/Δt on the orbit ↔ r^{3/4}√(r^{3/2} − 3r^{1/2} ± 2a)/"
                                  "(r^{3/2} ± a)"), dtau / dt, self.info["rate_circ"], "", tol=tol,
                        note=note_s(T("the ratio of the body's proper time to the coordinate time over the orbits "
                                      "observed ({turns:d}); reference: Bardeen, Press & Teukolsky 1972 (u^t of the "
                                      "circular equatorial orbit; + with the spin, − against it)", turns=n)))
            self._check("period", T("Orbital period (t) ↔ 2π(r^{3/2} ± a) (exact for a circular Kerr geodesic)"),
                        dt / n, self.info["period_ref"], T("s"), tol=tol,
                        note=note_s(T("the time of one turn in φ, the mean; reference: Ω = ±1/(r^{3/2} ± a) (Stella, "
                                      "Vietri & Morsink 1999, eq. (1))")))
            self._check_drift_kerr(e)
        elif self.law == "GR":
            tol = 1e-10 + 3.0 * s
            self._check("rate", T("dτ/dt on a circular orbit: Δτ/Δt on the orbit ↔ √(1 − 3M/r)"), dtau / dt,
                        self.info["rate_circ"], "", tol=tol,
                        note=note_s(T("the ratio of the body's proper time to the coordinate time over the orbits "
                                      "observed ({turns:d}); reference: the closed-form expression", turns=n)))
            self._check("period", T("Orbital period (t) ↔ 2π√(r³/GM) (exact for a circular geodesic)"), dt / n,
                        self.info["period_ref"], T("s"), tol=tol,
                        note=note_s(T("the time of one turn in φ, the mean")))
            if self.S["second"] is None:
                g = orbit_stream.geodesic_tau(r0, self.init["v_r"], self.init["v_phi"], dtau / self.T_s,
                                              r_stop=self.R if self.R > 0 else 2.0)
                self.S["second"] = g
                dr = float(np.max(np.abs(g["r"] - r0)) / r0)
                stable = r0 > self.special["isco"]
                lim = (1e-9 if stable else 1e-6) + 1.5 * s
                self._check("circ2", T("Second scheme: the departure of r from r₀ over an orbit"), dr, None, "",
                            tol=lim, ok=dr < lim, note=note_s(T("geodesic equations in τ from the same initial data")))
                self._drift_checks(g)
        else:
            tol = 1e-8 + 3.0 * s
            self._check("period", T("Orbital period ↔ 2π√(r³/GM) (Kepler)"), dt / n,
                        2 * math.pi * r0**1.5 * self.T_s, T("s"), tol=tol,
                        note=note_s(T("the time of one turn in φ, the mean")))
            self._checks_newton_conservation()

    # --- a spinning hole's checks (EX2b §4.4: the engine's closed forms, the roots of R(r), quadratures) ------------
    def _checks_advance_kerr(self):
        P = self.S["peri"]
        n = len(P)
        info = self.info
        ref = info.get("adv_exact")
        if ref is None:
            return
        mean = (P[-1]["psi"] - P[0]["psi"]) / (n - 1) - 2 * math.pi
        period = (P[-1]["t"] - P[0]["t"]) / (n - 1) * self.T_s
        spread = info.get("spread") or 1.0
        unit, sc = self._adv_unit(ref)
        self._check("adv", T("Periapsis advance per orbit: measured on the orbit ↔ the closed form 2π(|Υ_φ|/Υ_r − 1)"),
                    mean / sc, ref / sc, unit, tol=self._apsis_tol(ref),
                    note=T("the angle between successive periapses (zeros of dr/dλ on the integrator's output) minus "
                           "360°, the mean over the orbits observed ({turns:d}); reference: the Mino frequencies of "
                           "the bound Kerr geodesic in closed form (lfphys.core.gravity.kerr_orbits.KerrOrbit."
                           "frequencies, Fujita & Hikida 2009, eq. (21)), from the launch's E and L", turns=n - 1))
        el = info["elements"]
        mp, a = 1.0 / el["p"], self.spin
        sg = 1.0 if info.get("prograde", True) else -1.0
        lead = 6.0 * math.pi * mp - sg * 8.0 * math.pi * a * mp ** 1.5
        self._check("epi", T("The same ↔ 6πM/p ∓ 8πa√M/p^{3/2} (the leading terms: − with the spin, + against it)"),
                    mean / sc, lead / sc, unit, info=True,
                    note=T("the advance of a nearly circular orbit expanded in M/p (Stella, Vietri & Morsink 1999, "
                           "eq. (2), 2π(ν_φ/ν_r − 1)); here M/p = {mp:.3g} and e = {e:.3g}: the higher orders and the "
                           "eccentricity make the difference", mp=mp, e=el["ecc"]))
        self._check("period", T("Radial period (t), measured ↔ the closed form 2πΓ/Υ_r"), period,
                    info.get("period_t_ref"), T("s"), tol=1e-9 + 2.0 * APSIS_PHASE / spread,
                    note=T("the time between periapses; reference: KerrOrbit.frequencies (closed form)"))

    def _checks_turning_kerr(self, e, which):
        info = self.info
        if info["kind"] != "bound" or not info.get("elements"):
            return
        el = info["elements"]
        ref = el["r_peri"] if which == "peri" else el["r_apo"]
        spread = info.get("spread") or 1.0
        lab = (T("Periapsis: r at the event dr/dλ = 0 on the orbit ↔ the root of R(r) (a turning point)")
               if which == "peri" else
               T("Apoapsis: r at the event dr/dλ = 0 on the orbit ↔ the root of R(r) (a turning point)"))
        self._check("r_" + which, lab, e["r"], ref, "M", tol=1e-10 + APSIS_PHASE / spread,
                    note=T("reference: the real roots of R(r) at 30 digits from the launch's E and L "
                           "(lfphys.core.gravity.kerr_orbits.equatorial_launch); tolerance 10⁻¹⁰ + 10⁻¹⁴/s, s = {s:.3g} "
                           "the spread of the turning points", s=spread))
        self._check_drift_kerr(e)

    def _check_drift_kerr(self, e):
        d = abs(float(e.get("drift") or 0.0))
        self._check("drift", T("The first integral (dr/dλ)² = R(r): its drift along the orbit"), d, None, "", tol=1e-10,
                    ok=d <= 1e-10,
                    note=T("((dy/ds)² − G(y)) − (its value at the launch), relative to the sum of the magnitudes of "
                           "G's terms, at this event (lfphys.core.gravity.kerr_orbit_stream); E² − 1 from the state "
                           "{em:.12g} against the launch's {em0:.12g}", em=e.get("em1_state"), em0=self.track.em1))

    def _kerr_tau_ref(self, r_end):
        """The body's proper time from the launch to r_end along the launch's orbit, by quadrature (``_kerr_leg``,
        leg by leg: inward to the periapsis and out, or outward to the apoapsis and in); None from a circle."""
        tr, info, init = self.track, self.info, self.init
        if info.get("double_root") or info["kind"] in ("circular", "bound"):
            return None
        a, em1, L = self.spin, tr.em1, tr.l
        W = L - a * tr.e
        r0 = init["r0"]
        rp, ra, turn = info.get("r_peri"), info.get("r_apo"), bool(info.get("start_turning"))
        inward = (info.get("moving") or 0) < 0 or (turn and ra is not None and abs(ra - r0) <= 1e-12 * r0)
        leg = lambda lo, hi, tl, th: _kerr_leg(a, em1, L, W, lo, hi, tl, th)  # noqa: E731
        if inward:
            if r_end < r0 and (rp is None or rp < r_end):
                return leg(r_end, r0, False, turn)
            if rp is not None:
                return leg(rp, r0, True, turn) + leg(rp, r_end, True, False)
            return None
        if ra is None:
            return leg(r0, r_end, turn, False)
        return leg(r0, ra, turn, True) + leg(r_end, ra, False, True)

    def _checks_far(self):
        """At the event «far» of an unbound orbit: the proper time from the launch by quadrature, the outcome, and the
        integration's own measures (a spinning hole: the first integral; Schwarzschild: the second scheme)."""
        F = self.S["far"]
        if self.law != "GR":  # Newton's escape: the outcome alone (its energy and angular momentum rows stand as they are)
            self._check("outcome", T("Outcome of the orbit: predicted “{pred}”, observed “{seen}”", pred=T("escape"),
                                     seen=T("beyond {k:g} r₀, outward, no turning point", k=FAR_R0)), None, None, "",
                        ok=self.info["kind"] in ("escape", "radial_escape"),
                        note=T("the prediction is from the turning points at the start of the segment"))
            return
        tau = (F["tau"] - self.seg_tau0) * self.T_s
        ref = None
        if isinstance(self.track, KerrTrack):
            ref = self._kerr_tau_ref(F["r"])
            how = T("the quadrature ∫r²dr/√R(r) along the launch's orbit (no differential equation)")
        else:
            init, info = self.init, self.info
            if info.get("start_turning") and info.get("r_peri") and abs(info["r_peri"] - init["r0"]) <= 1e-12 * init["r0"]:
                ref = orbit_stream.proper_time_between(self.track.em1, abs(self.track.l), init["r0"], F["r"])
            elif (info.get("moving") or 0) > 0:
                ref = orbit_stream.proper_time_between(self.track.em1, abs(self.track.l), init["r0"], F["r"])
            how = T("the quadrature ∫dr/√R(r) (lfphys.core.gravity.orbit_stream.proper_time_between)")
        self._check("far_tau", T("Proper time from the launch to r = {r:.8g}M ↔ the quadrature", r=F["r"]), tau,
                    ref * self.T_s if ref is not None else None, T("s"), tol=1e-9,
                    note=T("measured: the run's τ at that radius on the dense output; reference: {how}", how=how))
        ok = self.info["kind"] in ("escape", "radial_escape")
        self._check("outcome", T("Outcome of the orbit: predicted “{pred}”, observed “{seen}”", pred=T("escape"),
                                 seen=T("beyond {k:g} r₀, outward, no turning point", k=FAR_R0)), None, None, "", ok=ok,
                    note=T("the prediction is from the turning points at the start of the segment"))
        if isinstance(self.track, KerrTrack):
            d = float(self.track.s.drift_max)
            self._check("drift", T("The first integral (dr/dλ)² = R(r): the largest drift so far"), d, None, "",
                        tol=1e-10, ok=d <= 1e-10,
                        note=T("relative to the sum of the magnitudes of the terms (lfphys.core.gravity."
                               "kerr_orbit_stream)"))
        elif self.S["second"] is None:
            g = orbit_stream.geodesic_tau(self.init["r0"], self.init["v_r"], self.init["v_phi"],
                                          F["tau"] - self.seg_tau0)
            self.S["second"] = g
            self._check("far2", T("Second scheme: r at the same proper time ↔ the main one"), float(g["r"][-1]), F["r"],
                        "M", tol=1e-8, note=T("lfphys.core.gravity.orbit_stream.geodesic_tau: (t, r, φ) from the "
                                              "Christoffel symbols, from the same initial data"))
            self._drift_checks(g)

    # --- an inspiral's checks (EX2b §5.4) -----------------------------------------------------------------------------
    def _checks_inspiral(self, e, n):
        """At a turn of the adiabatic stage: the osculating (p, e) and the time against a second computation of the
        averaged rates without the stream (a circular orbit: the quadrature t(p) = ∫dp/|dp/dt|; an eccentric one: the
        rates (dp/dt, de/dt) integrated in t by another scheme)."""
        tr = self.track
        if tr.stage0 != "inspiral" or "transition" in self.S["stages"] or not math.isfinite(e.get("p", math.nan)):
            return
        q, p0, e0 = self.q, tr.p0, tr.e0
        t_rel = e["t"] - self.seg_t0 / self.T_s
        from scipy import integrate as _int
        if e0 == 0.0:
            # the reference p at the stream's time t: t = ∫ du/|dp/dt(p₀ − u)| over the decrement u = p₀ − p, solved for
            # u (well conditioned in u). Compared in p, not in t: the time is p's decrement divided by its rate, so an
            # error in p of 10⁻¹⁵ of p becomes (p/Δp)·10⁻¹⁵ in t — 7·10⁻⁹ at the first turn from 200 M with q = 10⁻³
            # (Δp/p = 1.4·10⁻⁷), which a check in t at 10⁻⁹ failed by rounding (CI's AVX-512 runner; ulp-perturbed
            # starts here: up to 3.4 times its tolerance, while p itself agreed to 3.7·10⁻¹⁵)
            def rate(u):
                return 1.0 / abs(inspiral.adiabatic_rates(p0 - u, 0.0, q)[0])

            def gap(u):
                return _int.quad(rate, 0.0, u, epsabs=0.0, epsrel=1e-13, limit=200)[0] - t_rel
            from scipy import optimize as _opt
            u0 = t_rel * abs(inspiral.adiabatic_rates(p0, 0.0, q)[0])
            cap = p0 - 6.0 - 1e-9 * p0  # (the adiabatic stage ends before the separatrix: the root lies below)
            lo, hi = 0.5 * u0, min(1.5 * u0, cap)
            while gap(hi) < 0.0 and hi < cap:
                lo, hi = hi, min(2.0 * hi, cap)
            u = _opt.brentq(gap, lo, hi, xtol=1e-17 * p0, rtol=1e-15, maxiter=200)
            self._check(f"osc_p{n}", T("Turn {k:d}: the osculating p ↔ the quadrature t = ∫dp/|dp/dt| solved for p at "
                                       "the same distant clock", k=n), e["p"], p0 - u, "M", tol=OSC_P_TOL,
                        note=T("measured: the stream's osculating p at this turn (the averaged rates integrated in the "
                               "anomaly χ together with the motion); reference: the circular rate dp/dt = "
                               "−(64/5)q(p − 3)^(3/2)/(p^(7/2)(p − 6)) integrated by quadrature over the decrement "
                               "p₀ − p and solved for it at the stream's time t (lfphys.theories.approx.inspiral."
                               "adiabatic_rates); here the orbit has shrunk by {d:.3g} of p₀", d=u / p0))
            return
        S = self.S
        st = S["osc"] or {"t": 0.0, "y": [p0, e0]}

        def rhs(t, y):
            return list(inspiral.adiabatic_rates(y[0], max(y[1], 0.0), q))
        sol = _int.solve_ivp(rhs, (st["t"], t_rel), st["y"], method="DOP853", rtol=1e-13, atol=[1e-13 * p0, 1e-15])
        y = [float(sol.y[0][-1]), float(sol.y[1][-1])]
        S["osc"] = {"t": t_rel, "y": y}
        note = T("measured: the osculating elements of the stream at this turn (the averaged rates integrated in the "
                 "anomaly χ together with the motion, Glampedakis & Kennefick 2002); reference: the same averaged rates "
                 "(dp/dt, de/dt) integrated in the distant observer's time t by another scheme (scipy DOP853, "
                 "relative 10⁻¹³) from the start's p₀ = {p0:.8g}M, e₀ = {e0:.6g}", p0=p0, e0=e0)
        self._check(f"osc_p{n}", T("Turn {k:d}: the osculating p ↔ a second integration of the averaged rates", k=n),
                    e["p"], y[0], "M", tol=1e-9, note=note)
        self._check(f"osc_e{n}", T("Turn {k:d}: the osculating e ↔ a second integration of the averaged rates", k=n),
                    e["e"], y[1], "", tol=1e-8, note=note)

    def _checks_stage(self, e, k):
        tr = self.track
        if k == "transition" and math.isfinite(e.get("p", math.nan)):
            eps = inspiral.separatrix_parameter(e["p"], e["e"], self.q)
            self._check("eps", T("The end of the adiabatic stage: ε = T_r·|dΔ/dt|/Δ at p = {p:.6g}M, e = {e:.4g} ↔ κ",
                                 p=e["p"], e=e["e"]), eps, inspiral.SEP_KAPPA, "", tol=1e-7,
                        note=T("measured: the separatrix parameter computed anew at the stream's osculating elements "
                               "(lfphys.theories.approx.inspiral.separatrix_parameter); κ = {k:g}: the onset of the "
                               "transition region (Ori & Thorne 2000), where the orbit average stops holding",
                               k=inspiral.SEP_KAPPA))
        if k == "plunge":
            d = tr.s.diagnostics
            dE, dF = d.get("dE_transition"), d.get("dE_flux_transition")
            if dE is not None and dF:
                self._check("ebal", T("The transition: the energy lost (E from the normalisation) ↔ the averaged flux "
                                      "integrated over it"), dE, dF, "", info=True,
                            note=T("the transition is computed with its leading structure (Ori & Thorne 2000: the "
                                   "averaged angular-momentum flux applied to the radial equation), not exactly: the two "
                                   "agree within about 2 % for a circular start and up to 12 % for an eccentric one "
                                   "(E34R); the eccentric transition is the least certain part of the inspiral"))

    def _checks_newton_conservation(self):
        """E and h along every integration sample. The integration keeps a relative tolerance 1e-12 of the local
        terms, so near a deep periapsis the error of E is ~1e-12 of the largest term v^2/2 + GM/r there, which can be
        10^6 |E|: the tolerance is 1e-9 of the largest term seen (review V4-4); the row shows it (V4-13)."""
        d = self.track.drift
        E0 = abs(self.track.E0)
        tol_E = 1e-9 * d["scale"] / E0
        self._check("energy", T("Energy E = v²/2 − GM/r: the drift over the orbit"), d["E"], None, "", tol=tol_E,
                    ok=d["E"] <= tol_E,
                    note=T("relative to |E|, the maximum over all integration points; tolerance 10⁻⁹ of the largest "
                           "term v²/2 + GM/r on the orbit ({n:.3g} times |E|)", n=d["scale"] / E0))
        self._check("angmom", T("Angular momentum h = x·v_y − y·v_x: the drift over the orbit"), d["h"], None, "",
                    tol=1e-9, ok=d["h"] <= 1e-9, note=T("relative, the maximum; tolerance 10⁻⁹"))

    def _checks_end(self, e):
        k = e["kind"]
        init = self.init
        tau = (e["tau"] - self.seg_tau0) * self.T_s
        if self.law != "GR":
            if k in ("center", "surface"):
                self._checks_newton_conservation()
            return
        if isinstance(self.track, KerrTrack):
            if k == "horizon":
                ref = None if self._on_double() else self._kerr_tau_ref(e["r"])
                note = (T("no reference: the start is at an (almost) double root of R(r), on an unstable circular "
                          "orbit; the time to the fall is set by the growth of rounding errors") if self._on_double()
                        else T("a reference without differential equations: ∫r²dr/√R(r) along the launch's orbit, "
                               "R = (E² − 1)r⁴ + 2r³ + (a²(E² − 1) − L²)r² + 2(L − aE)²r"))
                self._check("fall_tau", T("Proper time to r = {r:.10g}M (just above the outer horizon r₊) ↔ the "
                                          "quadrature ∫r²dr/√R(r)", r=e["r"]), tau,
                            ref * self.T_s if ref is not None else None, T("s"), tol=1e-9, note=note)
                self._check_drift_kerr(e)
            if k == "escape":
                self._check_drift_kerr(e)
            return
        if isinstance(self.track, InspiralTrack):
            if k == "horizon":
                self._checks_interior()
            return
        if k in ("horizon", "surface"):
            if init["v"] == 0.0 and init["how"] == "launch":
                r0 = init["r0"]
                rs = e["r"]
                eta = math.acos(2.0 * rs / r0 - 1.0)
                ref = math.sqrt(r0**3 / 8.0) * (eta + math.sin(eta)) * self.T_s
                self._check("fall_tau", T("Proper time of the fall from rest to r = {r:.10g}M ↔ the cycloid", r=rs),
                            tau, ref, T("s"), tol=1e-9,
                            note=T("τ = √(r₀³/8M)(η + sin η), r = r₀(1 + cos η)/2: the exact solution of the radial "
                                   "fall"))
            else:
                ref = None
                nr = self.info.get("nearest_root")
                on_double = bool(self.info.get("double_root")) or (
                    bool(self.info.get("start_turning")) and nr is not None and nr < 1e-6)
                note = T("a reference without differential equations: R = e² − (1 − 2M/r)(1 + l²/r²), "
                         "lfphys.core.gravity.orbit_stream.plunge_proper_time")
                if on_double:
                    note = T("no reference: the start is at an (almost) double root of R(r), on an unstable circular "
                             "orbit; the time to the fall is set by the growth of rounding errors, and the integral "
                             "∫dr/√R diverges")
                else:
                    try:
                        ref = orbit_stream.plunge_proper_time(self.track.em1, self.track.l, init["r0"], init["v_r"],
                                                              e["r"], self.info.get("r_apo")) * self.T_s
                    except ValueError:
                        pass
                self._check("fall_tau", T("Proper time to r = {r:.10g}M ↔ the quadrature ∫dr/√R(r)", r=e["r"]), tau,
                            ref, T("s"), tol=1e-9, note=note)
            if k == "horizon":
                self._checks_interior()
            if k == "surface":
                v = math.hypot(e["v_r"], e["v_phi"])
                ref = orbit_stream.local_speed_from_e(self.R, self.track.e)
                self._check("impact", T("Impact speed (a static observer at the surface) ↔ √(1 − (1 − 2M/R)/e²)"),
                            v, ref, "c", tol=1e-9, note=T("from the integrator's state at r = R"))

    def _on_double(self):
        """The start is at an (almost) double root of R(r): an unstable circle, where ∫dr/√R diverges."""
        nr = self.info.get("nearest_root")
        return bool(self.info.get("double_root")) or (bool(self.info.get("start_turning")) and nr is not None
                                                       and nr < 1e-6)

    def _interior(self):
        """The body's proper time past the horizon stop (EX2 §11 item 34; ``OrbitStream.interior``, E34): the stream
        stops 2·10⁻⁶ M above r = 2M, where the distant observer's time diverges; the body's clock goes on through the
        horizon to r = 0 by the quadrature ∫dr/√R. Returns the stream's own values (M units, from the segment's start:
        ``r_stop``, ``tau_stop``, ``tau_horizon``, ``tau_centre``, ``dtau_inside``), ``tau0`` (the body's clock at the
        segment's start) and ``ref_centre``: τ at r = 0 without the integrator, the cycloid π√(r₀³/8M) for a fall from
        rest, else the quadrature of the whole fall from r₀ (``plunge_proper_time`` to r = 0; none from an unstable
        circle). None unless this segment's orbit stopped at a black hole's horizon."""
        S = self.S
        if S.get("interior") is not None:
            return S["interior"]
        if self.law != "GR" or not isinstance(self.track, GRTrack) or isinstance(self.track, KerrTrack):
            return None  # (a spinning hole's stream stops above r₊: the inner, Cauchy horizon is not modelled)
        I = self.track.s.interior()
        if I is None:
            return None
        init = self.init
        ref, how = None, None
        pl = S["stages"].get("plunge")
        if isinstance(self.track, InspiralTrack) and self.info["kind"] == "inspiral":
            # the plunge on its last geodesic: from where it began, by quadrature (E, L of the plunge)
            info = self.track.s.info
            if pl is not None and info.get("E_plunge"):
                E, L = info["E_plunge"], info["L_plunge"]
                ref = (pl["tau"] - self.track.tau0) + orbit_stream.proper_time_to_centre((E - 1.0) * (E + 1.0), L,
                                                                                          pl["r"], 0.0)
                how = "plunge"
        elif init["v"] == 0.0 and init["how"] == "launch":
            ref, how = orbit_stream.cycloid_proper_time(init["r0"], 0.0), "cycloid"
        elif not self._on_double():
            try:
                ref = orbit_stream.plunge_proper_time(self.track.em1, self.track.l, init["r0"], init["v_r"], 0.0,
                                                      self.info.get("r_apo"))
                how = "quadrature"
            except ValueError:
                ref = None
        out = {**{k: float(v) for k, v in I.items()}, "tau0": float(self.track.tau0), "ref_centre": ref, "how": how}
        S["interior"] = out
        return out

    def _checks_interior(self):
        I = self._interior()
        if I is None:
            return
        T_s = self.T_s
        if I["how"] == "plunge":
            lab = T("Proper time to r = 0, from the start of the plunge ↔ the quadrature ∫dr/√R(r) on the last geodesic")
            note = T("measured: the run's τ at the stop (r − 2M = 2·10⁻⁶ M) plus the quadrature from the stop to r = 0; "
                     "reference: the body's τ where the plunge began plus one quadrature of the whole fall from there "
                     "with the plunge's E and L (lfphys.core.gravity.orbit_stream.proper_time_to_centre)")
        elif I["how"] == "cycloid":
            lab = T("Proper time of the fall from rest to r = 0, inside the horizon ↔ the cycloid π√(r₀³/8M)")
            note = T("measured: the run's τ at the stop (r − 2M = 2·10⁻⁶ M) plus the quadrature ∫dr/√R(r) from the stop "
                     "to r = 0 (lfphys.core.gravity.orbit_stream.interior); reference: τ = √(r₀³/8M)(η + sin η) at η = π, "
                     "the exact radial fall, which holds inside the horizon too")
        else:
            lab = T("Proper time of the fall to r = 0, inside the horizon ↔ the quadrature ∫dr/√R(r) from r₀")
            note = T("measured: the run's τ at the stop (r − 2M = 2·10⁻⁶ M) plus the quadrature from the stop to r = 0 "
                     "(lfphys.core.gravity.orbit_stream.interior); reference: one quadrature of the whole fall from the "
                     "start, without the differential equation (orbit_stream.plunge_proper_time to r = 0); inside the "
                     "horizon R(r) ≥ e² > 0, so the body cannot stop or turn back")
            if I["ref_centre"] is None:
                note = T("no reference: the start is at an (almost) double root of R(r), on an unstable circular orbit")
        self._check("fall_r0", lab, I["tau_centre"] * T_s,
                    I["ref_centre"] * T_s if I["ref_centre"] is not None else None, T("s"), tol=1e-9, note=note)
        self._check("inside", T("Proper time from the horizon to r = 0 ≤ πM (the longest: a fall from rest at r = 2M)"),
                    I["dtau_inside"] * T_s, math.pi * T_s, T("s"), tol=1e-12,
                    ok=I["dtau_inside"] <= math.pi * (1.0 + 1e-12),
                    note=T("inside the horizon r is a time: every future-directed path reaches r = 0, and the longest "
                           "proper time from r = 2M to r = 0 is πM, along the radial fall from rest at the horizon "
                           "(e → 0); here e = {e:.6g}, l = {l:.6g}", e=self.track.e, l=self.track.l))

    def _check_outcome(self, k):
        """The end the run observed against the kind predicted from the turning points at the start of the segment
        (review V4-12: a check that can fail). A circle at r0 < 6M (unstable) may end either way."""
        kind = self.info["kind"]
        r0 = self.init["r0"]
        fall = {"horizon", "surface", "center"}
        expect = {"plunge": fall, "radial_fall": fall, "escape": {"escape"}, "radial_escape": {"escape"},
                  "inspiral": {"horizon"}}.get(kind)
        unstable_circle = kind == "circular" and (self.law == "GR" and r0 < self._isco())
        if unstable_circle:
            expect = fall | {"escape"}
        ok = expect is not None and k in expect
        pred = {"plunge": T("a fall"), "radial_fall": T("a fall"), "escape": T("escape"), "radial_escape": T("escape"),
                "bound": T("bound: no end"), "circular": T("circular"),
                "inspiral": T("an inspiral to the horizon")}.get(kind, kind)
        note = T("the prediction is from the turning points at the start of the segment (lfphys.core.gravity.orbit_stream)")
        if (unstable_circle or (kind == "plunge" and self.law == "GR" and self.special["photon"] < r0 < self._isco())) \
                and self.spin == 0.0:
            note = T("{a}; r₀ = {r0:.4g}M < ISCO = {isco:.6g}M (lfphys.core.gravity.kerr.isco(0)): outside the ISCO the "
                     "same perturbation gives a bound orbit (test u34)", a=note, r0=r0, isco=self.special["isco"])
        elif unstable_circle:
            note = T("{a}; r₀ = {r0:.4g}M < the ISCO of this direction, {isco:.6g}M (lfphys.core.gravity.kerr.isco): "
                     "the circle is unstable and rounding decides the way the body leaves it", a=note, r0=r0,
                     isco=self._isco())
        self._check("outcome", T("Outcome of the orbit: predicted “{pred}”, observed “{seen}”", pred=pred,
                                 seen=END_TEXT.get(k, k)), None, None, "", ok=ok, note=note)

    def _mercury(self):
        """The Mercury reference applies only to its own initial data (preset values, unchanged)."""
        p = self.params
        return (self.law == "GR" and math.isclose(self.msun, 1.0, rel_tol=1e-12) and self.init["how"] == "launch"
                and math.isclose(self.init["r0"], MERCURY_R0, rel_tol=1e-9)
                and math.isclose(self.init["k"], MERCURY_K, rel_tol=1e-9) and self.init["alpha"] == 0.0
                and p["r0"] == self.init["r0"])

    # --- frames ---------------------------------------------------------------------------------------------------
    def frame(self):
        self._window_flush()  # an inspiral's newest turns, with this frame
        tg = self.t / self.T_s
        st = self.track.state(tg)
        d = {"seg": self.seg, "x": st["x"], "y": st["y"], "r": st["r"], "phi": st["phi"], "alive": st["alive"],
             "status": (self.track.end_event["kind"] if not st["alive"] else "orbit"),
             "tau": st["tau"] * self.T_s, "t_launch": self.t_launch, "rate": st["rate"], "deficit": st["lag"],
             "n_peri": len(self.S["peri"]), "n_lap": len(self.S["laps"]), "meas": self._meas(st)}
        vr, vp = st.get("v_r"), st.get("v_phi")
        if self.law == "GR" and isinstance(self.track, KerrTrack):
            # the ring frame: its lapse α = dτ_ring/dt and the body's speed in it, dτ/dt = α·√(1 − v²)
            r = st["r"]
            alpha = kerr_orbits.ring_frame(self.spin, r)[0] if r > self.special["horizon"] else 0.0
            v = math.hypot(vr, vp) if vr is not None else None
            d.update(v=v, grav=alpha, kin=math.sqrt(max(1.0 - v * v, 0.0)) if v is not None else None)
        elif self.law == "GR" and isinstance(self.track, InspiralTrack):
            r = st["r"]
            grav = math.sqrt(max(1.0 - 2.0 / r, 0.0))
            kin = st["rate"] / grav if (st.get("rate") is not None and grav > 0) else None
            v = math.sqrt(max(1.0 - kin * kin, 0.0)) if kin is not None else None
            d.update(v=v, grav=grav, kin=kin)
        elif self.law == "GR":
            r = st["r"]
            v = math.hypot(vr, vp) if vr is not None else orbit_stream.local_speed_from_e(r, self.track.e)
            d.update(v=v, grav=math.sqrt(max(1.0 - 2.0 / r, 0.0)), kin=math.sqrt(max(1.0 - v * v, 0.0)))
        else:
            v = math.hypot(vr, vp) if vr is not None else None
            d.update(v=v, grav=1.0, kin=1.0)
        if self.ghost is not None:
            g = self.ghost.state(tg)
            d["ghost"] = {"x": g["x"], "y": g["y"], "r": g["r"], "alive": g["alive"], "tau": g["tau"] * self.T_s,
                          "rate": g["rate"]}
        # (the frame key "lag" is the runner's flag "the computation cannot keep up"; 1 - dtau/dt is "deficit")
        else:
            d["ghost"] = None
        return d, {}

    def _meas(self, st):
        """The run's own measurements at this moment (``MEASURABLES``): from the current segment's revealed events.
        Times in GM/c³ (distant observer's t and the body's τ from the segment's start), lengths in M, angles in
        degrees; None before the event that makes them."""
        S, T_s, info = self.S, self.T_s, self.info
        m = dict.fromkeys(MEAS_IDS)
        t0 = self.seg_t0 / T_s
        P, A, L, G = S["peri"], S["apo"], S["laps"], S["gperi"]
        m["n_lap"], m["n_peri"] = len(L), len(P)
        if L:
            m["t_lap"] = float(L[-1]["t"] - t0)
            m["tau_lap"] = float(L[-1]["tau"] - self.seg_tau0)
        if P:
            n = len(P)
            m["t_peri"] = float(P[-1]["t"] - P[0]["t"])
            m["peri_shift"] = math.degrees(P[-1]["psi"] - P[0]["psi"] - 2.0 * math.pi * (n - 1))
            m["r_peri"] = float(P[-1]["r"])
            if n >= 2:
                m["adv_deg"] = m["peri_shift"] / (n - 1)
                m["T_r"] = m["t_peri"] / (n - 1)
        if A:
            m["r_apo"] = float(A[-1]["r"])
        twin = self.ghost is not None and getattr(self.ghost, "twin", False)
        if G and twin:
            GA = S["gapo"]
            m["twin_peri_shift"] = math.degrees(G[-1]["psi"] - G[0]["psi"] - 2.0 * math.pi * (len(G) - 1))
            m["twin_r_peri"] = float(G[-1]["r"])
            if GA:
                m["twin_r_apo"] = float(GA[-1]["r"])
            if len(G) >= 11:
                m["twin_turn_ten"] = math.degrees(G[10]["psi"] - G[0]["psi"] - 20.0 * math.pi)
        elif G:
            m["ghost_peri_shift"] = math.degrees(G[-1]["psi"] - G[0]["psi"] - 2.0 * math.pi * (len(G) - 1))
        if len(P) >= 11:
            m["turn_ten"] = math.degrees(P[10]["psi"] - P[0]["psi"] - 20.0 * math.pi)
        if L:  # the turns as a clock: the first turn's period and the latest's
            m["t_first"] = m["P_first"] = float(L[0]["t"] - t0)
            m["P_turn"] = float(L[-1]["t"] - (L[-2]["t"] if len(L) >= 2 else t0))
        if self.law == "GR":
            m["isco_this"] = float(info["isco"]) if info.get("isco") is not None else None
            m["v_ring_launch"] = float(self.init["v"])
        if isinstance(self.track, InspiralTrack):
            p, ecc = st.get("p"), st.get("e")
            if p is not None and ecc is not None:
                m["p_osc"], m["e_osc"] = float(p), float(ecc)
                if p >= 6.0:
                    m["flux_ratio_pn"] = float(peters_mathews.pn_flux_ratio(1.0 / p))
            sep = S["stages"].get("separatrix")
            if sep is not None:
                m["t_separatrix"] = float(sep["t"] - t0)
        if info.get("adv_exact") is not None and info["kind"] == "bound":
            m["adv_ref_deg"] = math.degrees(info["adv_exact"])
        ref_t = info.get("period_t_ref") if self.law == "GR" else info.get("period_ref")
        if ref_t and info["kind"] == "bound":
            m["T_r_ref"] = float(ref_t / T_s)
        # the body's clock against the distant one since the launch; after the end, as of the end
        end = S["end"]
        t_now = (end["t"] if end is not None else self.t / T_s) - self.t_launch / T_s
        tau_now = st["tau"]
        if t_now > 0:
            m["tau_over_t"] = float(tau_now / t_now)
        # over whole periods: the turns of a circle since the start, the radial periods of an ellipse between periapses
        if info["kind"] == "circular" and L:
            m["rate_mean"] = float((L[-1]["tau"] - self.seg_tau0) / (L[-1]["t"] - t0))
            m["rate_mean_ref"] = float(info["rate_circ"]) if self.law == "GR" else 1.0
        elif info["kind"] == "bound" and len(P) >= 2:
            m["rate_mean"] = float((P[-1]["tau"] - P[0]["tau"]) / (P[-1]["t"] - P[0]["t"]))
            ref_r = info.get("rate_r_ref") if self.law == "GR" else 1.0
            m["rate_mean_ref"] = float(ref_r) if ref_r is not None else None
        I = S["interior"]
        if I is not None:
            m["tau_centre"] = I["tau_centre"] + I["tau0"]
            m["dtau_inside"] = I["dtau_inside"]
            if I["ref_centre"] is not None:
                m["tau_centre_ref"] = I["ref_centre"] + I["tau0"]
        return m

    def next_event_time(self):
        kinds = {"peri", "apo", "horizon", "surface", "center", "escape", "reverse", "transition", "separatrix",
                 "plunge"}
        if self.info["kind"] in ("circular", "inspiral"):
            kinds.add("lap")
        te = self.track.next_event_after(self.t / self.T_s, kinds)
        return None if te is None else te * self.T_s

    def header(self):
        body = T("a black hole") if self.R == 0 and self.law == "GR" else (
            T("a point mass") if self.R == 0 else T("a body of radius {r:.6g} km", r=self.params["radius_km"]))
        if self.spin > 0.0:
            body = T("a black hole of spin a = {a:.6g}M", a=self.spin)
        if self.q > 0.0:
            body = T("{b}, a body of mass ratio q = {q:.6g}", b=body, q=self.q)
        return {
            "title": T("Orbits and clocks: {law}, {m:.6g} M☉, {body}", law=LAW_SHORT[self.law], m=self.msun, body=body),
            "text": T("A test body in the equatorial plane of the central body. The orbit is computed in this run from "
                      "the initial data: in GR the exact Schwarzschild geodesic (the orbit equation together with the "
                      "coordinate time t and the body's proper time τ), in a Newton world the Newtonian orbit. The run "
                      "shows the orbit as the world's time t (the clock of a distant static observer) reaches it; the "
                      "periapses, their advance and the body's clock are the run's measurements. GR's closed forms "
                      "are only references in “Checks”. A change of r₀, the speed or the angle launches the body "
                      "again at the current moment; “Push” changes the speed on the fly. Around a spinning hole (spin a > 0) "
                      "the orbit is the equatorial Kerr geodesic, launched in the ring frame with the spin or against "
                      "it; a body of mass ratio q > 0 radiates gravitational waves and spirals in (leading-order fluxes, "
                      "adiabatic, then the transition and the plunge)."),
            "modifications": SCHEMA.modifications(self.params),
            "law": self.law,
            "units": {"M_m": self.M_m, "T_s": self.T_s, "au_m": AU, "gm": self.gm,
                      # the screens' time label in GM/c³ when the panels show it so (Explore, Lab work: EX2 §5 F1)
                      **({"t_show": {"unit": T("GM/c³"), "s": self.T_s}} if self.params["time_units"] == "geo" else {})},
            "measurables": MEASURABLES,
            "body": {"mass_msun": self.msun, "R": self.R, "R_km": self.params["radius_km"], "spin": self.spin,
                     "q": self.q},
            "special": self.special,
            "actions": self._actions(),
        }, {}


# --- the screens (EX2 design lfphys/sources/explore_EX2_2026-11-18_design.md §2) --------------------------------------
_R0 = {"param": "r0", "label": T("Start radius r₀"), "unit": "M"}
_SPEED = {"param": "speed", "label": T("Speed"), "unit": T("× circular")}  # «Speed, × circular»; a trace «Speed 1.1 × circular»
_Q_TRAIL = {"trail.t|x|y|r|lag": "u16", "gtrail.t|x|y|r": "u16"}  # drawn only: the apsides, measurables and checks stay

# The texts of STEPS and WORKSHEET (titles, goals, hints, the instruments' names, the basis, the bench, the procedure,
# what to record, the variants) and their translations in locales/ are Site Materials: CC BY-NC-SA 4.0 (LICENSE.md §1
# item 8, §9). The code and the other data around them stay under LicenseRef-lfphys-Research-1.0.
INSTRUMENTS = {
    "radius": {"kind": "readout", "label": T("Start radius on the console"), "unit": "M", "division": 1, "error": 0,
               "error_note": T("the console sets r₀ exactly"), "reads": "control:r0"},
    "turns": {"kind": "counter", "label": T("Turn counter"), "unit": "", "error": 0, "reads": "n_lap"},
    "clock_far": {"kind": "readout", "label": T("Distant observer's clock, latched at each turn"), "unit": GEO,
                  "division": 0.1, "error": 0.05, "reads": "t_lap"},
    "clock_body": {"kind": "readout", "label": T("Body's clock, latched at each turn"), "unit": GEO, "division": 0.1,
                   "error": 0.05, "reads": "tau_lap"},
    "peri_count": {"kind": "counter", "label": T("Periapsis counter (the launch's included)"), "unit": "", "error": 0,
                   "reads": "n_peri"},
    "clock_radial": {"kind": "readout", "label": T("Distant observer's clock from the first periapsis, latched at each"),
                     "unit": GEO, "division": 0.1, "error": 0.05, "reads": "t_peri"},
    "r_peri_scale": {"kind": "readout", "label": T("Radius scale at the periapsis"), "unit": "M", "division": 1,
                     "error": 0.5, "reads": "r_peri"},
    "r_apo_scale": {"kind": "readout", "label": T("Radius scale at the apoapsis"), "unit": "M", "division": 1,
                    "error": 0.5, "reads": "r_apo"},
    "protractor": {"kind": "readout", "label": T("Protractor on the periapsis rays"), "unit": "°", "division": 0.1,
                   "error": 0.05, "reads": "peri_shift"},
    "fine_scale": {"kind": "readout", "label": T("Fine scale on the periapsis rays"), "unit": "°", "division": 0.01,
                   "error": 0.005, "reads": "peri_shift"},
    "protractor_newton": {"kind": "readout", "label": T("Protractor on the rays of Newton's periapses"), "unit": "°",
                          "division": 0.1, "error": 0.05, "reads": "ghost_peri_shift"},
    # part 3 «Frame dragging» (EX2b §4.5): the body and its twin, each latched after its own ten orbits
    "spin": {"kind": "readout", "label": T("Spin of the hole on the console"), "unit": "", "division": 0.01, "error": 0,
             "error_note": T("the console sets the hole's spin exactly"), "reads": "control:spin"},
    "fine_ten": {"kind": "readout", "label": T("Fine scale on the rays of the 1st and the 11th periapsis (with the spin)"),
                 "unit": "°", "division": 0.01, "error": 0.005, "reads": "turn_ten"},
    "fine_ten_twin": {"kind": "readout",
                      "label": T("Fine scale on the rays of the twin's 1st and 11th periapsis (against the spin)"),
                      "unit": "°", "division": 0.01, "error": 0.005, "reads": "twin_turn_ten"},
    "r_peri_twin": {"kind": "readout", "label": T("Radius scale at the twin's periapsis"), "unit": "M", "division": 1,
                    "error": 0.5, "reads": "twin_r_peri"},
    "r_apo_twin": {"kind": "readout", "label": T("Radius scale at the twin's apoapsis"), "unit": "M", "division": 1,
                   "error": 0.5, "reads": "twin_r_apo"},
    # part 4 «The inspiral» (EX2b §5.5): the periods of the first and of the latest turn, and when they ended
    "q_console": {"kind": "readout", "label": T("Mass ratio of the body on the console"), "unit": "",
                  "division": 0.001, "error": 0, "error_note": T("the console sets the body's mass ratio exactly"),
                  "reads": "control:q"},
    "period_first": {"kind": "readout", "label": T("Turn clock: the first turn's period"), "unit": GEO,
                     "division": 0.001, "error": 0.0005, "reads": "P_first"},
    "period_turn": {"kind": "readout", "label": T("Turn clock: the latest turn's period, latched as the turn ends"),
                    "unit": GEO, "division": 0.001, "error": 0.0005, "reads": "P_turn"},
    "clock_first": {"kind": "readout", "label": T("Distant observer's clock at the end of the first turn"), "unit": GEO,
                    "division": 0.1, "error": 0.05, "reads": "t_first"},
    "period_first_coarse": {"kind": "readout", "label": T("Coarse turn clock: the first turn's period"), "unit": GEO,
                            "division": 0.1, "error": 0.05, "reads": "P_first"},
    "period_turn_coarse": {"kind": "readout", "label": T("Coarse turn clock: the latest turn's period"), "unit": GEO,
                           "division": 0.1, "error": 0.05, "reads": "P_turn"},
}
_FITS = ["line0", "line", "quadratic", "power"]
STEPS = [
    {"id": "periods", "title": T("Periods and clocks"),
     "goal": T("Find how the period of an orbit depends on its size, by the distant observer's clock and by the body's "
               "own clock"),
     "hint": T("Read the clocks when the counter has just counted a turn: they are latched at each turn."),
     "preset": "default", "fixed": {"ghost": False, "angle": 0.0, "time_units": "geo"},
     "controls": [{**_R0, "values": [7.0, 8.0, 10.0, 12.0, 15.0, 20.0, 30.0, 50.0, 100.0], "default": 20.0},
                  {**_SPEED, "values": [1.0, 1.1], "default": 1.0}],
     "fps": 4, "speed": "world", "stop": {"events": {"turn": 4, "periapsis": 5}, "max_world_s": 3.0},
     "quantize": {"trail.t|x|y|r|lag": "u16"},
     "instruments": ["radius", "turns", "clock_far", "clock_body"],
     "columns": [{"id": "r", "label": T("r₀, M"), "from": "radius"},
                 {"id": "n", "label": T("turns n"), "from": "turns"},
                 {"id": "t", "label": T("t, GM/c³"), "from": "clock_far"},
                 {"id": "tau", "label": T("τ, GM/c³"), "from": "clock_body"},
                 {"id": "T", "label": T("T = t/n, GM/c³"), "expr": "t / n"},
                 {"id": "Tb", "label": T("τ/n, GM/c³"), "expr": "tau / n"},
                 {"id": "x", "label": T("M/r₀ = 1/r₀"), "expr": "1 / r"},
                 {"id": "q", "label": T("(τ/t)²"), "expr": "(tau / t)^2"}],
     "plot": {"x": "r", "y": "T", "fit": "power", "fits": _FITS},
     "laws": [{"x": "r", "y": "T", "model": "power", "quantity": "exponent", "label": T("exponent of T against r₀"),
               "unit": "", "reference": "kepler"},
              {"x": "x", "y": "q", "model": "line", "quantity": "intercept",
               "label": T("intercept of (τ/t)² against M/r₀"), "unit": "", "reference": "clock_intercept"},
              {"x": "x", "y": "q", "model": "line", "quantity": "slope", "label": T("slope of (τ/t)² against M/r₀"),
               "unit": "", "reference": "clock_slope"}],
     "overlays": ["radii", "apsides", "plots"], "readouts": ["rate_mean"]},
    {"id": "advance", "title": T("The advance of the periapsis"),
     "goal": T("Measure the advance of the periapsis per orbit and compare it with Einstein's formula 6πM/p"),
     "hint": T("One orbit is one periapsis after the launch's; the protractors read the angle turned since the first "
               "periapsis, all turns included."),
     "preset": "default", "fixed": {"ghost": True, "speed": 1.1, "angle": 0.0, "time_units": "geo"},
     "controls": [{**_R0, "values": [20.0, 30.0, 50.0, 100.0, 150.0, 200.0, 300.0, 500.0, 700.0, 1000.0, 1500.0, 2000.0,
                                     3000.0], "default": 300.0}],
     "fps": 2, "speed": "world", "stop": {"events": {"periapsis": 11}, "max_world_s": 1000.0},
     "quantize": dict(_Q_TRAIL),
     "instruments": ["radius", "peri_count", "protractor", "fine_scale", "protractor_newton", "r_peri_scale",
                     "r_apo_scale", "clock_radial"],
     "columns": [{"id": "r0", "label": T("r₀, M"), "from": "radius"},
                 {"id": "n", "label": T("periapses n"), "from": "peri_count"},
                 {"id": "norb", "label": T("orbits N = n − 1"), "expr": "n - 1"},
                 {"id": "s", "label": T("turn, ° (0.1°)"), "from": "protractor"},
                 {"id": "sf", "label": T("turn, ° (0.01°)"), "from": "fine_scale"},
                 {"id": "sn", "label": T("Newton's turn, °"), "from": "protractor_newton"},
                 {"id": "dphi", "label": T("Δφ = turn·π/180/N, rad"), "expr": "s * pi / 180 / norb"},
                 {"id": "dphif", "label": T("Δφ fine, rad"), "expr": "sf * pi / 180 / norb"},
                 {"id": "dphin", "label": T("Δφ Newton, rad"), "expr": "sn * pi / 180 / norb"},
                 {"id": "rp", "label": T("r_p, M"), "from": "r_peri_scale"},
                 {"id": "ra", "label": T("r_a, M"), "from": "r_apo_scale"},
                 {"id": "x", "label": T("M/p = (r_p + r_a)/(2 r_p r_a)"), "expr": "(rp + ra) / (2 * rp * ra)"},
                 {"id": "y", "label": T("Δφ fine · p/M"), "expr": "dphif / x"},
                 {"id": "tr", "label": T("t from the first periapsis, GM/c³"), "from": "clock_radial"},
                 {"id": "Tr", "label": T("T_r = t/N, GM/c³"), "expr": "tr / norb"},
                 {"id": "a", "label": T("a = (r_p + r_a)/2, M"), "expr": "(rp + ra) / 2"}],
     "plot": {"x": "x", "y": "dphi", "fit": "line0", "fits": _FITS},
     "laws": [{"x": "x", "y": "dphi", "model": "line0", "quantity": "slope", "label": T("slope of Δφ against M/p"),
               "unit": "", "reference": "leading"},
              {"x": "x", "y": "y", "model": "line", "quantity": "intercept",
               "label": T("intercept of Δφ·p/M against M/p"), "unit": "", "reference": "intercept"},
              {"x": "x", "y": "y", "model": "line", "quantity": "slope", "label": T("slope of Δφ·p/M against M/p"),
               "unit": "", "reference": "next"},
              {"x": "x", "y": "dphin", "model": "line0", "quantity": "slope",
               "label": T("slope of Newton's Δφ against M/p"), "unit": "", "reference": "newton"}],
     "overlays": ["newton", "apsides", "plots"], "readouts": ["adv_deg", "T_r"]},
    {"id": "dragging", "title": T("Frame dragging"),
     "goal": T("Measure how the spin of a black hole changes the advance of the periapsis: compare an orbit that goes "
               "round with the spin and its twin launched against it"),
     "hint": T("Each fine scale is latched at its body's eleventh periapsis (ten orbits, the launch's periapsis "
               "counted): read them once both bodies have made ten orbits (the event «ten orbits»)."),
     "preset": "default", "fixed": {"speed": 1.1, "angle": 0.0, "ghost": True, "ghost_kind": "twin",
                                    "direction": "prograde", "time_units": "geo"},
     "controls": [{**_R0, "values": [20.0, 50.0, 100.0, 200.0, 300.0, 500.0, 700.0, 1000.0], "default": 300.0},
                  {"param": "spin", "values": [0.0, 0.9], "default": 0.9, "label": T("Spin a/M")}],
     "fps": 1.2, "speed": "world", "stop": {"events": {"ten_orbits": 1}, "max_world_s": 400.0},
     "quantize": dict(_Q_TRAIL),
     "instruments": ["radius", "spin", "fine_ten", "fine_ten_twin", "r_peri_scale", "r_apo_scale", "r_peri_twin",
                     "r_apo_twin"],
     "columns": [{"id": "r0", "label": T("r₀, M"), "from": "radius"},
                 {"id": "a", "label": T("a/M"), "from": "spin"},
                 {"id": "sp", "label": T("s_pro, ° (ten orbits with the spin)"), "from": "fine_ten"},
                 {"id": "sr", "label": T("s_retro, ° (ten orbits against it)"), "from": "fine_ten_twin"},
                 {"id": "rp", "label": T("r_p, M"), "from": "r_peri_scale"},
                 {"id": "ra", "label": T("r_a, M"), "from": "r_apo_scale"},
                 {"id": "rpt", "label": T("twin's r_p, M"), "from": "r_peri_twin"},
                 {"id": "rat", "label": T("twin's r_a, M"), "from": "r_apo_twin"},
                 {"id": "pp", "label": T("p_pro = 2r_p r_a/(r_p + r_a), M"), "expr": "2 * rp * ra / (rp + ra)"},
                 {"id": "pr", "label": T("p_retro, M"), "expr": "2 * rpt * rat / (rpt + rat)"},
                 {"id": "pm", "label": T("p̄ = (p_pro + p_retro)/2, M"), "expr": "(pp + pr) / 2"},
                 {"id": "D", "label": T("Δ = (s_retro − s_pro)·π/1800, rad per orbit"), "expr": "(sr - sp) * pi / 1800"},
                 {"id": "S", "label": T("Σ = (s_retro + s_pro)·π/3600, rad per orbit"), "expr": "(sr + sp) * pi / 3600"},
                 {"id": "dpro", "label": T("Δφ_pro = s_pro·π/1800, rad per orbit"), "expr": "sp * pi / 1800"},
                 {"id": "x", "label": T("M/p̄"), "expr": "1 / pm"},
                 {"id": "y1", "label": T("Δ·p̄^{3/2}"), "expr": "D * pm^1.5"},
                 {"id": "y2", "label": T("Σ·p̄"), "expr": "S * pm"},
                 {"id": "x3", "label": T("p̄^{−3/2}"), "expr": "1 / pm^1.5"},
                 {"id": "xp", "label": T("M/p_pro"), "expr": "1 / pp"}],
     "plot": {"x": "x", "y": "y1", "fit": "line", "fits": _FITS},
     "laws": [{"x": "x", "y": "y1", "model": "line", "quantity": "intercept",
               "label": T("intercept of Δ·p̄^{3/2} against M/p̄"), "unit": "", "reference": "drag"},
              {"x": "x3", "y": "D", "model": "line0", "quantity": "slope", "label": T("slope of Δ against p̄^{−3/2}"),
               "unit": "", "reference": "drag_slope"},
              {"x": "x", "y": "y2", "model": "line", "quantity": "intercept", "label": T("intercept of Σ·p̄ against M/p̄"),
               "unit": "", "reference": "mean"}],
     "overlays": ["twin", "radii", "apsides", "plots"], "readouts": ["turn_ten", "twin_turn_ten"]},
    {"id": "inspiral", "title": T("The inspiral"),
     "goal": T("Measure how fast the period of a circular orbit shrinks when the orbiting body radiates gravitational "
               "waves, and compare it with Peters's law"),
     "hint": T("Read after the eleventh turn: the turn clock keeps the first turn's period on its own scale and latches "
               "the latest turn's as it ends; the distant observer's clock is latched at the end of each turn."),
     "preset": "default", "fixed": {"speed": 1.0, "angle": 0.0, "ghost": False, "time_units": "geo"},
     "controls": [{**_R0, "values": [20.0, 30.0, 50.0, 100.0, 200.0], "default": 50.0},
                  {"param": "q", "values": [0.0, 0.001, 0.01], "default": 0.01, "label": T("Mass ratio q")}],
     "fps": 2, "speed": "world", "stop": {"events": {"turn": 11}, "max_world_s": 100.0},
     "quantize": {"trail.t|x|y|r|lag": "u16"},
     "instruments": ["radius", "q_console", "turns", "period_first", "period_turn", "clock_first", "clock_far",
                     "period_first_coarse", "period_turn_coarse"],
     "columns": [{"id": "r", "label": T("r₀, M"), "from": "radius"},
                 {"id": "qq", "label": T("q"), "from": "q_console"},
                 {"id": "n", "label": T("turns n"), "from": "turns"},
                 {"id": "P1", "label": T("P₁, GM/c³"), "from": "period_first"},
                 {"id": "Pn", "label": T("P_n, GM/c³ (the latest turn)"), "from": "period_turn"},
                 {"id": "t1", "label": T("t₁, GM/c³"), "from": "clock_first"},
                 {"id": "tn", "label": T("t_n, GM/c³"), "from": "clock_far"},
                 {"id": "Pd", "label": T("dP/dt = (P_n − P₁)/(t_n − t₁)"), "expr": "(Pn - P1) / (tn - t1)"},
                 {"id": "x", "label": T("r₀^(−5/2)"), "expr": "1 / r^2.5"},
                 {"id": "y", "label": T("dP/dt · r₀^(5/2)"), "expr": "Pd * r^2.5"},
                 {"id": "z", "label": T("M/r₀"), "expr": "1 / r"},
                 {"id": "P1c", "label": T("P₁ coarse, GM/c³"), "from": "period_first_coarse"},
                 {"id": "Pnc", "label": T("P_n coarse, GM/c³"), "from": "period_turn_coarse"},
                 {"id": "Pdc", "label": T("dP/dt from the coarse clock"), "expr": "(Pnc - P1c) / (tn - t1)"}],
     "plot": {"x": "x", "y": "Pd", "fit": "line0", "fits": _FITS},
     "laws": [{"x": "x", "y": "Pd", "model": "line0", "quantity": "slope", "label": T("slope of dP/dt against r₀^(−5/2)"),
               "unit": "", "reference": "peters"},
              {"x": "z", "y": "y", "model": "line", "quantity": "intercept",
               "label": T("intercept of dP/dt · r₀^(5/2) against M/r₀"), "unit": "", "reference": "peters_y"},
              {"x": "z", "y": "y", "model": "line", "quantity": "slope", "label": T("slope of dP/dt · r₀^(5/2) against M/r₀"),
               "unit": "", "reference": "gr_next"}],
     "overlays": ["radii", "iplots", "follow"], "readouts": ["P_turn", "p_osc"]},
]
_CLEA = "CLEA, «The Revolution of the Moons of Jupiter», Student Manual v1.1.1, Gettysburg College"
_EBH = ("E. F. Taylor, J. A. Wheeler, E. Bertschinger, Exploring Black Holes, 2nd ed. (draft of 2020-03-31), ch. 10 "
        "«Advance of Mercury's Perihelion»")
_EBH_BOOK = "E. F. Taylor, J. A. Wheeler, E. Bertschinger, Exploring Black Holes, 2nd ed."
WORKSHEET = {
    # the quotations are verbatim (checked in the downloaded texts: EX2 design Appendix B, again by W34 on 2026-11-18)
    "basis": [
        {"text": T("Part 1 follows the CLEA laboratory on Kepler's third law. Here the moons are test bodies around a "
                   "black hole, and the body's own clock is a new instrument."), "source": _CLEA,
         "quote": "Kepler’s Third Law is the one that applies to this lab.", "quote_lang": "en"},
        {"text": T("Every measurement has its error, and different orbits need not agree exactly."), "source": _CLEA,
         "quote": "You will determine Jupiter’s mass using measurements of each of the four moons; there will be errors "
                  "of measurement associated with each moon, and therefore your Jupiter masses may not be exactly the "
                  "same.", "quote_lang": "en"},
        {"text": T("Part 2 follows Exploring Black Holes, ch. 10: the periapsis advances because the body goes round "
                   "faster than it goes in and out; to leading order by 6πM/p per orbit (the chapter's eq. (23))."),
         "source": _EBH + ", §10.6",
         "quote": "According to Einstein, the advance of Mercury’s perihelion springs from the difference between the "
                  "frequency with which the planet sweeps around in its orbit and the frequency with which it "
                  "oscillates in and out in r. In Newton’s analysis these two frequencies are equal (for the "
                  "interaction between Mercury and the Sun).", "quote_lang": "en"},
        {"text": T("Its Query 11 compares the exact advances with the formula, as this bench does."),
         "source": _EBH + ", Query 11",
         "quote": "Compare the JPL-computed advances of the perihelia of Venus, Earth, and Mars in Table 10.1 with "
                  "approximate results calculated using equation (23).", "quote_lang": "en"},
        # parts 3 and 4 (EX2b §4.5, §5.5); the quotations checked in the downloaded texts (EX2b design Appendix B, again
        # by W34b on 2026-11-27)
        {"text": T("Parts 3 and 4: the spinning hole's ring frame (ch. 19) and the inspiral (ch. 16)."),
         "source": _EBH_BOOK + ", ch. 16, 19"},  # (their quotations: README; the sheet keeps to one A4 page)
    ],
    "goal": T("Find how an orbit's period around a black hole depends on its size, by both clocks; measure the advance "
              "of the periapsis (also around a spinning hole) and how a radiating body's period shrinks. The bench is "
              "computed: no laboratory measures orbits near a black hole."),
    "bench": [
        T("Part 1: a test body around a black hole of 10 M☉, launched at r₀ from 7 to 100 M with the circular speed or "
          "1.1 of it; the distant observer's clock and the body's clock, both latched at each turn (division "
          "0.1 GM/c³), a turn counter. Lengths in M = GM/c², times in GM/c³."),
        T("Part 2: the same hole; orbits launched at r₀ from 20 to 3 000 M at 1.1 of the circular speed, followed for "
          "ten orbits; a protractor (0.1°) and a fine scale (0.01°) on the periapsis rays, Newton's orbit from the same "
          "start (dashed) with its own protractor, radius scales at the periapsis and the apoapsis (division 1 M), a "
          "periapsis counter and a clock latched at each periapsis."),
        T("Parts 3 and 4: a body and its twin around a hole of spin 0 or 0.9; a radiating body (q ≤ 10⁻²) on a circle."),
    ],
    "procedure": [
        T("Part 1. For each r₀ launch a circular orbit and read both clocks after four turns. Plot T = t/n against r₀ "
          "on logarithmic axes and fit a power law; do the same for τ/n; then plot (τ/t)² against M/r₀."),
        T("Part 2. For each r₀ from 300 M read the turn of the periapsis after one orbit with the protractor and plot Δφ "
          "against M/p. Then read it after ten orbits with the fine scale and plot again; try Δφ·p/M against M/p."),
    ],
    "record": [
        T("the table of your readings with their errors"),
        T("each fit: the model, the points used, the parameters with their errors, χ² and p"),
        T("your conclusion, and why you chose these orbits and these moments of reading"),
    ],
    "record_rows": 16,
    "variants": [
        {"id": "kepler_circles", "label": T("A: Kepler's law with circular orbits"), "steps": ["periods"],
         "values": {"periods": {"speed": 1.0}},
         "text": {"goal": T("Find the exponent of Kepler's third law with circular orbits, by both clocks")}},
        {"id": "kepler_eccentric", "label": T("B: Kepler's law with eccentric orbits"), "steps": ["periods", "advance"],
         "values": {"periods": {"speed": 1.1}, "advance": {"r0": 20.0}},
         "text": {"goal": T("Find whether Kepler's third law holds for eccentric orbits near a black hole: the time per "
                            "turn in part 1, the radial period T_r against the semi-major axis a in part 2"),
                  "procedure": [T("Part 1 with the speed 1.1 of the circular one: T = t/n against r₀, a power law."),
                                T("Part 2 from 20 M: T_r = t/N against a = (r_p + r_a)/2, a power law; then only the "
                                  "orbits from 300 M.")]}},
        {"id": "advance_weak", "label": T("C: the advance in a weak field"), "steps": ["advance"],
         "values": {"advance": {"r0": 300.0}},
         "text": {"goal": T("Measure the advance of the periapsis from r₀ = 300 M on and compare it with 6πM/p")}},
        {"id": "advance_strong", "label": T("D: the advance from 20 M"), "steps": ["advance"],
         "values": {"advance": {"r0": 20.0}},
         "text": {"goal": T("Measure the advance of the periapsis from r₀ = 20 M on: where does 6πM/p stop "
                            "describing it?")}},
        {"id": "dragging_difference", "label": T("E: frame dragging, the difference of the two directions"),
         "steps": ["dragging"], "values": {"dragging": {"spin": 0.9, "r0": 300.0}},
         "text": {"goal": T("Measure 16πa and 6π from r₀ = 300 M on"), "procedure": [T("Part 3. From 300 M plot the difference of the two advances × p^{3/2}, and their mean × p, against M/p.")]}},
        {"id": "dragging_single", "label": T("F: frame dragging, a single direction"), "steps": ["dragging"],
         "values": {"dragging": {"spin": 0.9, "r0": 300.0}},
         "text": {"goal": T("Measure the advance of the orbit that goes with the spin alone, from r₀ = 300 M on, and "
                            "compare its slope against M/p with Einstein's 6π"),
                  "procedure": [T("Part 3. For each r₀ from 300 M read the turn after ten orbits of the body with the "
                                  "spin and its p; plot Δφ_pro against M/p_pro and fit a line through 0.")]}},
        {"id": "dragging_strong", "label": T("G: frame dragging in the strong field"), "steps": ["dragging"],
         "values": {"dragging": {"spin": 0.9, "r0": 20.0}},
         "text": {"goal": T("Measure the difference of the two advances from r₀ = 20 M on: where does 16πa√M/p^{3/2} "
                            "stop describing it?"), "procedure": [T("Part 3. From 300 M plot the difference of the two advances × p^{3/2}, and their mean × p, against M/p.")]}},
        {"id": "inspiral_peters", "label": T("H: Peters's law"), "steps": ["inspiral"],
         "values": {"inspiral": {"q": 0.01, "r0": 50.0}},
         "text": {"goal": T("Measure dP/dt for q = 10⁻² and find 192π/5"), "procedure": [T("Part 4. Compute dP/dt from the 1st and the 11th turn; plot it against r₀^(−5/2), then × r₀^(5/2) against M/r₀.")]}},
        {"id": "inspiral_strong", "label": T("I: the inspiral in the strong field"), "steps": ["inspiral"],
         "values": {"inspiral": {"q": 0.01, "r0": 20.0}},
         "text": {"goal": T("Measure dP/dt for q = 10⁻² from r₀ = 20 M on: where does Peters's law stop describing "
                            "it?"), "procedure": [T("Part 4. Compute dP/dt from the 1st and the 11th turn; plot it against r₀^(−5/2), then × r₀^(5/2) against M/r₀.")]}},
        {"id": "inspiral_small_q", "label": T("J: a smaller mass ratio"), "steps": ["inspiral"],
         "values": {"inspiral": {"q": 0.001, "r0": 50.0}},
         "text": {"goal": T("Measure dP/dt for q = 10⁻³ and compare it with q = 10⁻²: is it linear in q?"),
                  "procedure": [T("Part 4. Compute dP/dt from the 1st and the 11th turn; plot it against r₀^(−5/2), then × r₀^(5/2) against M/r₀.")]}},
    ],
}
# EX2b (design lfphys/sources/explore_EX2b_2026-11-27_design.md §4.5, §5.5): two more Explore screens
SPIN_DIR = {"id": "spin_dir", "label": T("Spin and direction"),
            "values": ["a0", "a05p", "a05r", "a09p", "a09r", "a099p", "a099r"], "default": "a09p",
            "labels": [T("a = 0"), T("a = {a}, prograde", a=0.5), T("a = {a}, retrograde", a=0.5),
                       T("a = {a}, prograde", a=0.9), T("a = {a}, retrograde", a=0.9),
                       T("a = {a}, prograde", a=0.99), T("a = {a}, retrograde", a=0.99)],
            "sets": {"spin": [0.0, 0.5, 0.5, 0.9, 0.9, 0.99, 0.99],
                     "direction": ["prograde", "prograde", "retrograde", "prograde", "retrograde", "prograde",
                                   "retrograde"]}}
SCREEN_KERR = {
    "id": "kerr", "kind": "explore", "label": T("Spinning hole"), "preset": "default",
    "fixed": {"ghost": True, "ghost_kind": "twin", "angle": 0.0, "time_units": "geo"},
    "controls": [SPIN_DIR, {**_R0, "values": [3.0, 5.0, 7.0, 10.0, 15.0], "default": 10.0},
                 {**_SPEED, "values": [1.0, 1.1], "default": 1.1}],
    "acts": "next", "time": "flight", "fps": 4, "speed": "world",
    "stop": {"events": {"periapsis": 3, "turn": 2, "horizon": 1, "far": 1}, "max_world_s": 1.0},
    "quantize": dict(_Q_TRAIL), "overlays": ["twin", "radii", "apsides", "plots", "follow"], "traces": 3,
    "readouts": ["adv_deg", "T_r", "isco_this", "v_ring_launch"]}
START = {"id": "start", "label": T("Start"), "values": ["c10", "c15", "c20", "e10", "e15", "e20"], "default": "c15",
         "labels": [T("a circle at {r} M", r=10), T("a circle at {r} M", r=15), T("a circle at {r} M", r=20),
                    T("{k} × circular at {r} M", k=1.1, r=10), T("{k} × circular at {r} M", k=1.1, r=15),
                    T("{k} × circular at {r} M", k=1.1, r=20)],
         "sets": {"r0": [10.0, 15.0, 20.0, 10.0, 15.0, 20.0], "speed": [1.0, 1.0, 1.0, 1.1, 1.1, 1.1]}}
SCREEN_INSPIRAL = {
    "id": "inspiral", "kind": "explore", "label": T("Inspiral"), "preset": "default",
    "fixed": {"ghost": False, "angle": 0.0, "time_units": "geo", "pace": "inspiral"},
    "controls": [{"param": "q", "values": [0.001, 0.01, 0.03], "default": 0.01, "label": T("Mass ratio q")}, START],
    "acts": "next", "time": "flight", "fps": 6, "speed": "world",
    "stop": {"events": {"horizon": 1}, "max_world_s": 1000.0},
    "quantize": {"trail.t|x|y": "u16"}, "overlays": ["radii", "iplots", "follow"], "traces": 0,
    "readouts": ["t_separatrix", "p_osc", "e_osc", "flux_ratio_pn"]}
SCREENS = [
    {"id": "watch", "kind": "watch", "recording": "story", "more": ["rosette", "mercury", "plunge"]},
    {"id": "explore", "kind": "explore", "preset": "default", "fixed": {"ghost": True, "angle": 0.0, "time_units": "geo"},
     "controls": [{**_R0, "values": [7.0, 8.0, 10.0, 12.0, 15.0, 20.0, 30.0], "default": 20.0},
                  {**_SPEED, "values": [0.9, 0.95, 1.0, 1.05, 1.1], "default": 1.1}],
     "acts": "next", "time": "flight", "fps": 8, "speed": "world",
     "stop": {"events": {"periapsis": 4, "turn": 3, "horizon": 1}, "max_world_s": 1.0},
     "quantize": dict(_Q_TRAIL), "overlays": ["newton", "radii", "apsides", "plots", "follow"], "traces": 3,
     "readouts": ["adv_deg", "T_r", "rate_mean", "tau_centre"]},
    SCREEN_KERR, SCREEN_INSPIRAL,
    {"id": "lab", "kind": "lab", "instruments": INSTRUMENTS, "steps": STEPS, "worksheet": WORKSHEET},
]

# Watch's story (EX2 §2.1): its captions are timed against the run's own events (tests/test_u34_screens.py)
STORY_SCRIPT = [{"at": 0, "cmd": "speed", "args": {"value": 0.00833}},
                {"at": 19, "cmd": "set", "args": {"values": {"r0": 10.0}}},
                {"at": 29, "cmd": "set", "args": {"values": {"r0": 7.0, "speed": 0.95}}},
                {"at": 29, "cmd": "speed", "args": {"value": 0.00139}}]
STORY_CAPTIONS = [
    {"at": 0, "hold": 3,
     "text": T("A small body is launched from {r0} M (M = GM/c² ≈ {mkm} km for this black hole of {m} M☉) at {k} times "
               "the circular speed. Solid: its orbit by general relativity; dashed: Newton's orbit from the same start.",
               r0=20, mkm=14.8, m=10, k=1.1)},
    {"at": 3.5, "text": T("Watch the closest point, the periapsis (diamond). Newton's ellipse comes back to it after one "
                          "turn and closes on itself.")},
    {"at": 5.5, "text": T("In general relativity the body comes back to its closest point about {a}° further on: the "
                          "orbit turns.", a=52)},
    {"at": 8.5, "text": T("The plot 1 − dτ/dt is the body's clock: how much slower it runs than a distant clock. At the "
                          "periapsis it lags by {p} %, from gravity and speed together.", p=8.4)},
    {"at": 13, "text": T("Each turn adds the same advance: after three turns the periapsis has moved by about {a}°, and "
                         "the orbit draws a rosette.", a=156)},
    {"at": 19, "text": T("Launched again, closer: from {r0} M at the same {k} of the circular speed. The advance grows to "
                         "about {a}° per turn, and at the periapsis the body's clock lags by {p} %.", r0=10, k=1.1,
                         a=120, p=17.6)},
    {"at": 29, "text": T("Now from {r0} M with {dv} % less than the circular speed, played {f} times slower: this orbit "
                         "has no closest point outside the horizon, and the body falls in. Newton's body, from the same "
                         "start, keeps orbiting.", r0=7, dv=5, f=6)},
    {"at": 31.5, "text": T("For a distant observer the body only approaches the horizon (the computation stops {gap} M "
                           "above it). The body's own clock goes on: {ts} ms from {r0} M to there, and {tin} µs more "
                           "through the horizon to r = 0.", gap="2·10⁻⁶", ts=2.59, r0=7, tin=36)},
]
ROSETTE_CAPTIONS = [
    {"at": 0, "text": T("The body is launched from {r0} M at {k} times the circular speed: it swings out to {ra} M and "
                        "comes back.", r0=20, k=1.2, ra=69.7)},
    {"at": 8, "text": T("It returns to its closest point {a}° further on each orbit: the periapsis advances, and the "
                        "orbit draws a rosette.", a=40.9)},
    {"at": 38, "text": T("After five orbits the periapsis has moved by {a}°, more than half a turn.", a=204.5)},
]
MERCURY_CAPTIONS = [
    {"at": 0, "text": T("Mercury around the Sun, from its perihelion (a = {a} au, e = {e}): a weak field, where general "
                        "relativity and Newton almost agree.", a=0.387, e=0.206)},
    {"at": 7, "text": T("Each orbit the perihelion advances by only {a}″, far too little to see on the drawing; the run "
                        "measures it from its own periapses: {c}″ per Julian century, the general-relativistic part of "
                        "Mercury's observed advance (the other planets' pulls add the rest).", a=0.1035, c=42.98)},
    {"at": 30, "text": T("After four orbits the perihelion has moved by {a}″: on the drawing the ray of the latest "
                         "perihelion still lies on the dashed ray of the first.", a=0.414)},
]
PLUNGE_CAPTIONS = [
    {"at": 0, "text": T("A circular orbit at {r0} M lies inside the innermost stable circular orbit, {isco} M: launched "
                        "with {dv} % less than the circular speed, the body cannot stay on it.", r0=5.5, isco=6, dv=0.5)},
    {"at": 6, "text": T("It spirals in. For a distant observer it stops just above the horizon; by its own clock it "
                        "reaches there after {ts} ms and r = 0 after {t0} ms.", ts=3.19, t0=3.23)},
]


VIZ = {
    "id": "u34_orbits",
    "title": T("Orbits and clocks: general relativity and Newton"),
    "summary": T("A body orbiting a star or a black hole: the periapsis precession (Mercury {adv}″ per century, a "
                 "neutron star, the ISCO), the fall through the horizon, the body's proper time against the time of a "
                 "distant observer; a comparison with the Newtonian orbit from the same initial data.", adv=43),
    "purpose": T("To see how GR's equations of motion give the precession, the instability of orbits near the ISCO and "
                 "the slowing of clocks, and how Newton differs; the laws can be deliberately replaced by Newton's."),
    "version": "1.2",
    "schema": SCHEMA,
    "simulation": Simulation,
    "audience": "university",
    "section": "relativity",
    "ui": "standard",
    "teaser": T("An orbit near a black hole turns into a rosette, and the body's clock runs slower than a distant "
                "one."),
    "courses": [
        {"text": T("Hartle, Gravity: An Introduction to Einstein's General Relativity"), "chapters": "9, 10"},
        {"text": T("Taylor, Wheeler & Bertschinger, Exploring Black Holes"), "chapters": ""},
    ],
    "related": ["S11", "s11_satellites", "p01_gravity"],
    "recordings": [
        {"id": "story", "preset": "story", "seconds": 40, "fps": 20, "speed": None, "seed": 1, "script": STORY_SCRIPT,
         "poster": 18, "captions": STORY_CAPTIONS, "quantize": dict(_Q_TRAIL)},
        {"id": "rosette", "preset": "default", "seconds": 60, "fps": 20,
         "speed": None, "seed": 1, "script": [], "poster": 55, "captions": ROSETTE_CAPTIONS},
        {"id": "mercury", "preset": "mercury", "seconds": 40, "fps": 20,
         "speed": None, "seed": 1, "script": [], "poster": 35, "captions": MERCURY_CAPTIONS},
        {"id": "plunge", "preset": "plunge", "seconds": 30, "fps": 20,
         "speed": None, "seed": 1, "script": [], "poster": 25, "captions": PLUNGE_CAPTIONS},
    ],
    "screens": SCREENS,
}
