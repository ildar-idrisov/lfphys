# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The Aharonov-Bohm phase of a flux that changes in time, to first order: the line integral of A along the paths (RB1
design R01-E4), with the literal readings of four published formulas beside it for comparison.

**The line integral.** Two classical paths in the plane (x, z) meet at the detector at the arrival time t_arr; each
point of a path is taken at the time the particle passes it, at a constant speed v. To first order (the paths not
changed by the flux) the phase difference is (q/hbar) [int_1 A(r(t), t) . dr - int_2 A(r(t), t) . dr] (the form of
Rai Choudhury & Mahajan 2019). Outside a thin solenoid A = s(t) (Phi_0 / 2 pi) grad(theta), theta the azimuth about its
axis and s the flux in flux quanta Phi_0 = h/|q|, so (q/hbar) int A . dr = sign(q) int s d theta. The module drops
sign(q) and returns

    phase = int_1 s(t) d theta - int_2 s(t) d theta,        F = phase / phase(s = s_ref),

the phase of a positive charge (a negative one's is its negative); F, the shift as a fraction of the static one, is a
ratio of two phases of the same charge and does not depend on the sign. Along a straight line at distance h from the
axis, theta = phi + const with tan(phi) = tau/h (tau the distance along the line from the foot of the perpendicular), so
the rate of winding is a Lorentzian in time: d theta/dt = v h / (h^2 + v^2 (t - t_foot)^2) (dt/d theta =
(h/v) sec^2 phi). For two straight parallel paths passing the solenoid at +-d/2 at the time t_p, the fraction of the
winding still to come is f = 1/2 - arctan(2 v (t - t_p)/d)/pi and F = int s(t)/s_ref (-df/dt) dt: **a Lorentzian of
half-width d/2v about the passage**, not the flight from the source to the screen. Closed forms: a switch at t_s
leaves F = f(t_s) (1 - F = d/(2 pi D) for a switch a distance D = v (t_p - t_s) >> d before the passage, F = d/(2 pi D)
a distance D after it); a sinusoid s = sin(omega t) is followed with the factor exp(-omega d/2v) and no lag; a ramp
symmetric about t_p gives F = 1/2 whatever its length.

**The emission.** The paths are rays from infinity (``bench_paths``: along the beam up to the slits), but the particle
exists only from its emission time ``t_emit`` on: it is prepared in the flux of that time (as the exact runs prepare
their packet), and every point it passes is passed after it. So with ``t_emit`` the profile is taken at
max(t, t_emit): a change before the emission is a static flux for the whole flight (F = s(t_emit)/s_ref exactly), a
change after it gives the same result as without ``t_emit`` (a source that has existed forever: the closed forms above).

The integrals are computed in phi (so a whole infinite path is a finite interval): cut at the profile's knots,
exactly on pieces where it is constant, elsewhere by 16-point Gauss-Legendre panels at most 0.05 rad wide, at most
half the profile's time scale long and refined geometrically in |t - t_foot| (a panel spans at most a factor 2 in it),
so that a profile slow against the passage (a 10 ns switch against a 0.1 ps passage) is integrated as accurately as a
fast one. Where a varying profile reaches an infinite end of a path (a sinusoid switched on before any time), the last
eps rad of it takes the profile's mean value (``before``, ``late``), eps = min(1e-4, 1e-3 omega h/v) (omega = 1/the
profile's time scale; the tail then starts at least a thousand radians of the profile's phase out). Its error is of
order eps^2 v/(omega h) of the profile's amplitude, at most ~1e-7 (where the profile oscillates many times in the tail;
a profile slow against the passage with a fixed eps = 1e-4 would err by ~eps instead: review R-E1, E1-7); only a profile
so fast that the panels would exceed ``MAX_PANELS`` takes a larger eps (its F is then ~exp(-omega d/2v) ~ 0 anyway).

**The arrival-time mixture.** A screen that integrates over the arrival times sees the patterns of every arrival time
t_b shifted by its own phase: the fringes of the mixture are sum_b w_b exp(i phase_b) (w_b the weights of the
arrivals near the fringes, the run's own); its argument is the time-integrated shift, its modulus the visibility
relative to no flux, V/V0 (a flux that changes during the passage gives the packet's front and back different shifts).

**The literal readings** (``READINGS``), each as a fraction of the static shift: no time-dependent shift, only the
static flux the particle starts in counts — the value of the profile's constant stretch at the emission (a change
completed before the emission counts as static; a change after it does not), or, where the profile is still changing
at the emission (a ramp in progress, a sinusoid), the value of that part before its change (a sinusoid's offset)
(Macdougall & Singleton 2014: «the AB phase shift does not inherit the time dependence of the magnetic flux»;
Macdougall, Singleton & Vagenas 2015; Singleton & Vagenas 2013 for a change on the time scale of the flight: «One would
only have whatever static AB-phase shift existed before the start of any time variation of the magnetic flux» — for a
change slow against the flight their paper gives the shift of the flux of the moment instead, which this reading does
not represent; RB1 design §1.1); the flux at detection (Jing et al. 2017); the flux at emission (Gao 2025; Wakamatsu
2026); the flux averaged uniformly over the flight from emission to detection (Wakamatsu 2025, whose transit average is
over circular paths at a constant angular speed, where it is the line integral; read literally for straight paths it is
not). For profiles made of switches and rectangular pulses the first and the third reading coincide (the design's
table §1.3). The RB1 design (§1.1) compares the exact time-dependent Schroedinger equation with each of them and with
the line integral; every such comparison is a hypothesis until the world's own runs reproduce it.
"""

from __future__ import annotations

import cmath
import math

import numpy as np

from lfphys.i18n import T
from ...core.quantum.schrodinger_nd import Constant, Profile, Scaled, Sum

ABOUT = {
    "layer": "theories", "kind": "approximation",
    "title": T("The Aharonov–Bohm phase of a flux that changes in time: the line integral along the paths (first "
               "order)"),
    "statement": T("Two classical paths meet at the detector; each point of a path is taken at the time the particle "
                   "passes it, and the phase difference is q/ħ times the line integral of A(r, t) along them. Outside a "
                   "thin solenoid this is the integral of the flux s(t) (in flux quanta) over the paths' winding about "
                   "it; for straight paths passing it at ±d/2 the weight in time is a Lorentzian of half-width d/2v "
                   "about the passage. Over a spread of arrival times the fringes mix: the shift of the mixture and its "
                   "visibility relative to no flux. Beside it, four literal readings of published formulas: no "
                   "time-dependent shift, the flux at detection, at emission, and averaged over the flight."),
    "validity": T("first order: the paths are not changed by the flux (the induced field's kick is not fed back), "
                  "classical paths at one speed (no diffraction, no slit width, no spread of speeds), a thin solenoid "
                  "that no path crosses, the quasistatic induced field; the particle is prepared in the flux of its "
                  "emission time, so a change before the emission is a static flux for the whole flight; the "
                  "arrival-time weights are the caller's"),
    "basis": ["Aharonov & Bohm, Phys. Rev. 115, 485 (1959)",
              T("Rai Choudhury & Mahajan, Phys. Lett. A 383, 2467 (2019) — the line integral of A along both "
                "space-time paths, first order"),
              T("RB1 design (2026-12-14), §1.1, §1.3: the readings compared and the Lorentzian of half-width d/2v")],
    "conflicts": [T("lfphys.core.quantum.schrodinger_nd with a flux that changes in time (the exact time-dependent "
                    "Schrödinger equation): on the RB1 design's double slit it departs from the line integral by 1–4 % "
                    "of the static shift at d = 8λ–4λ and by 0.2 % at d = 16λ (design §1.3); the cause is not yet "
                    "attributed (candidates: diffraction at the slits, the transit through the slits' channels, the "
                    "packet's spread of speeds) — a hypothesis until the world's own runs"),
                  T("the literal readings of the published formulas: each departs from the line integral (and from the "
                    "exact solution) where the flux changes while the particle is in flight")],
}

_GL_X, _GL_W = np.polynomial.legendre.leggauss(16)
PANEL_PHI = 0.05          # the widest quadrature panel in phi (rad)
TAIL_EPS = 1e-4           # the end of an infinite path where a varying profile takes its mean value (rad), at most
TAIL_PHASE = 1e-3         # ... and at most this times omega h/v: the tail starts >= 1/TAIL_PHASE rad of the profile out
MAX_PANELS = 200_000      # the oscillating panels of one piece (the tail's cut moves inwards beyond this)
HALF_PI = 0.5 * math.pi


def fraction_left(t, t_p: float, d: float, v: float):
    """f(t) = 1/2 - arctan(2 v (t - t_p)/d)/pi: the fraction of the two straight paths' winding (they pass the
    solenoid at +-d/2 at t_p) still to come."""
    return 0.5 - np.arctan((np.asarray(t, float) - t_p) * 2.0 * v / d) / math.pi


def passage_rate(t, t_p: float, d: float, v: float):
    """-df/dt = (1/pi) (d/2v) / ((t - t_p)^2 + (d/2v)^2): the Lorentzian of half-width d/2v about the passage."""
    a = 0.5 * d / v
    return (a / math.pi) / ((np.asarray(t, float) - t_p) ** 2 + a * a)


class _FromEmission(Profile):
    """s(max(t, t_emit)): the flux as the particle emitted at ``t_emit`` meets it (prepared in the flux of that time,
    right-continuous at a change exactly then; constant before it). Its knots: t_emit and the profile's knots after
    it."""

    def __init__(self, p: Profile, t_emit: float):
        self.p, self.t_emit = p, float(t_emit)
        self.knots = tuple(sorted({self.t_emit} | {float(k) for k in p.knots if k > self.t_emit}))
        self.breaks = tuple(float(k) for k in p.breaks if k > self.t_emit)
        self.before, self.late = p(self.t_emit), p.late
        self.timescale = p.timescale

    def _value(self, a):
        return self.p._value(np.maximum(a, self.t_emit))

    def varies(self, a, b):
        return b > self.t_emit and self.p.varies(max(a, self.t_emit), b)

    def params(self):
        return {"kind": "from_emission", "t_emit": self.t_emit, "profile": self.p.params()}


def _emitted(p: Profile, t_emit, t_arr=None) -> Profile:
    """``p`` as seen by a particle emitted at ``t_emit`` (None: a source that has existed forever)."""
    if t_emit is None:
        return p
    if t_arr is not None and not float(t_arr) > float(t_emit):
        raise ValueError(T("the detection must come after the emission"))
    return _FromEmission(p, t_emit)


def _phi_integral(p: Profile, t_foot: float, Th: float, pa: float, pb: float) -> float:
    """int_{pa}^{pb} s(t_foot + Th tan phi) d phi, -pi/2 <= pa < pb <= pi/2 (the module's quadrature). The pieces
    between the profile's knots are taken in exact times (a knot mapped to phi and back is not trusted to decide on
    which side of it a piece lies)."""
    if not pb > pa:
        return 0.0

    def t_of(phi):
        return t_foot + Th * np.tan(phi)

    def phi_of(t):
        return np.arctan((np.asarray(t, float) - t_foot) / Th)

    ta0 = -math.inf if pa <= -HALF_PI else float(t_of(pa))
    tb0 = math.inf if pb >= HALF_PI else float(t_of(pb))
    inner = sorted({float(k) for k in p.knots if ta0 < k < tb0})
    times = [ta0] + inner + [tb0]
    phis = [pa] + [float(phi_of(k)) for k in inner] + [pb]
    total = 0.0
    for ta, tb, a, b in zip(times[:-1], times[1:], phis[:-1], phis[1:]):
        if not b > a:
            continue
        if not p.varies(ta, tb):
            if math.isfinite(ta) and math.isfinite(tb):
                tm = 0.5 * (ta + tb)
            elif math.isfinite(tb):
                tm = tb - (1.0 + abs(tb))
            elif math.isfinite(ta):
                tm = ta + (1.0 + abs(ta))
            else:
                tm = 0.0
            total += p(tm) * (b - a)
            continue
        lo, hi = a, b
        osc = p.timescale
        # the tail's error ~ eps^2 / (omega Th) of the amplitude (omega = 1/osc) while the profile oscillates many
        # times in it, i.e. while eps << omega Th: so eps <= TAIL_PHASE omega Th (review R-E1, E1-7); a larger eps only
        # where the panels would exceed MAX_PANELS (a profile fast against the passage)
        eps = TAIL_EPS if not math.isfinite(osc) else \
            max(min(TAIL_EPS, TAIL_PHASE * Th / osc), 8.0 * Th / osc / MAX_PANELS)
        if not math.isfinite(ta):  # the far end of an infinite path: the profile's mean value there
            cut = min(eps, 0.25 * (b - a))
            lo = a + cut
            total += p.before * cut
        if not math.isfinite(tb):
            cut = min(eps, 0.25 * (b - a))
            hi = b - cut
            total += p.late * cut
        tlo, thi = float(t_of(lo)), float(t_of(hi))
        e = [lo, hi]
        e.extend(np.linspace(lo, hi, int(math.ceil((hi - lo) / PANEL_PHI)) + 1)[1:-1].tolist())
        span = max(abs(tlo - t_foot), abs(thi - t_foot))
        k = Th
        while k < span:  # geometric in |t - t_foot|: a panel spans at most a factor 2 there
            for tt in (t_foot - k, t_foot + k):
                if tlo < tt < thi:
                    e.append(float(phi_of(tt)))
            k *= 2.0
        if math.isfinite(osc):
            n = int(math.ceil((thi - tlo) / (0.5 * osc)))
            if n > MAX_PANELS:
                raise ValueError(T("the line integral needs more than {n:d} quadrature panels (a profile that "
                                   "changes quickly over a long flight)", n=MAX_PANELS))
            if n > 1:
                e.extend(phi_of(np.linspace(tlo, thi, n + 1)[1:-1]).tolist())
        e = np.unique(np.clip(np.array(e, float), lo, hi))
        mid, half = 0.5 * (e[1:] + e[:-1]), 0.5 * (e[1:] - e[:-1])
        nodes = mid[:, None] + half[:, None] * _GL_X[None, :]
        total += float(np.sum(half[:, None] * _GL_W[None, :] * p(t_of(nodes))))
    return total


class Path:
    """A classical path in the plane (x, z), run at a constant speed: the polyline through ``points`` (the last one the
    detection point); ``ray``: the direction of travel of an incoming straight ray from infinity that ends at the first
    point (None: the path starts there)."""

    def __init__(self, points, ray=None):
        P = np.asarray(points, float).reshape(-1, 2)
        if len(P) < (1 if ray is not None else 2):
            raise ValueError(T("a path needs at least two points, or a point and an incoming ray"))
        self.points = P
        self.ray = None if ray is None else np.asarray(ray, float).reshape(2) / float(np.hypot(*ray))
        self.length = float(np.sum(np.hypot(*np.diff(P, axis=0).T))) if len(P) > 1 else 0.0

    def segments(self):
        """(start or None, end, unit direction, length) of every straight piece, the incoming ray first."""
        out = []
        if self.ray is not None:
            out.append((None, self.points[0], self.ray, math.inf))
        for P, Q in zip(self.points[:-1], self.points[1:]):
            L = float(np.hypot(*(Q - P)))
            if L > 0:
                out.append((P, Q, (Q - P) / L, L))
        return out


def path_phase(p: Profile, path: Path, t_arr: float, v: float, centre=(0.0, 0.0),
               t_emit: float | None = None) -> float:
    """int s(t) d theta along ``path`` (radians per flux quantum's 2 pi), the particle at the path's last point at
    ``t_arr`` and moving at speed v; theta the azimuth about ``centre`` (the solenoid's axis); ``t_emit``: the emission
    time (the profile taken at max(t, t_emit); None: emitted at -infinity)."""
    p = _emitted(p, t_emit, t_arr)
    c = np.asarray(centre, float).reshape(2)
    total, after = 0.0, 0.0  # after: the length of the path still to run from a segment's end
    for P, Q, e, L in reversed(path.segments()):
        tQ = t_arr - after / v
        r = Q - c
        kappa = float(r[0] * e[1] - r[1] * e[0])  # cross(r - c, e): constant along the line, |kappa| = h
        h = abs(kappa)
        scale = max(float(np.hypot(*r)), L if math.isfinite(L) else 0.0, 1e-300)
        if h <= 1e-12 * scale:
            raise ValueError(T("a path passes through the solenoid's axis: its winding is not defined"))
        tauQ = float(r @ e)
        pb = math.atan(tauQ / h)
        pa = -HALF_PI if not math.isfinite(L) else math.atan((tauQ - L) / h)
        total += math.copysign(1.0, kappa) * _phi_integral(p, tQ - tauQ / v, h / v, pa, pb)
        after += L if math.isfinite(L) else 0.0
    return total


def line_integral_phase(p: Profile, paths, t_arr: float, v: float, centre=(0.0, 0.0),
                        t_emit: float | None = None) -> float:
    """The first-order Aharonov-Bohm phase of the flux s(t) (flux quanta) between two paths meeting at t_arr:
    int_1 s d theta - int_2 s d theta (radians; a positive charge), the particle emitted at ``t_emit``."""
    a, b = paths
    return path_phase(p, a, t_arr, v, centre, t_emit) - path_phase(p, b, t_arr, v, centre, t_emit)


def shift(p: Profile, paths, t_arr: float, v: float, s_ref: float = 1.0, centre=(0.0, 0.0),
          t_emit: float | None = None) -> float:
    """F(t_arr): the line integral's shift as a fraction of the static shift of the flux ``s_ref`` on the same paths,
    the particle emitted at ``t_emit`` (None: at -infinity)."""
    return line_integral_phase(p, paths, t_arr, v, centre, t_emit) / line_integral_phase(Constant(s_ref), paths, t_arr,
                                                                                          v, centre)


def shift_straight(p: Profile, t_p: float, d: float, v: float, s_ref: float = 1.0,
                   t_emit: float | None = None) -> float:
    """F for two straight parallel paths through the whole flight, passing the solenoid at +-d/2 at t_p:
    int s(t)/s_ref (-df/dt) dt with the Lorentzian of half-width d/2v (``passage_rate``); the profile taken at
    max(t, t_emit) for a particle emitted at ``t_emit`` (None: at -infinity)."""
    return _phi_integral(_emitted(p, t_emit), t_p, 0.5 * d / v, -HALF_PI, HALF_PI) / (math.pi * float(s_ref))


def bench_paths(d: float, L: float, x_det: float = 0.0) -> tuple[Path, Path]:
    """The paths of the double slit with the solenoid between the slits at the origin (r12's bench, x across, z along
    the beam): each comes along +z from z = -infinity at x = -+d/2 to its slit at z = 0, then straight to the
    detection point (x_det, L)."""
    return (Path([(-0.5 * d, 0.0), (x_det, L)], ray=(0.0, 1.0)),
            Path([(0.5 * d, 0.0), (x_det, L)], ray=(0.0, 1.0)))


def mixture(phases, weights) -> tuple[float, float]:
    """The fringes of a mixture of arrival times: sum_b w_b exp(i phase_b) / sum_b w_b. Returns (its phase, taken on the
    branch nearest the weights' mean phase; its modulus, the visibility relative to no flux V/V0)."""
    ph = np.asarray(phases, float)
    w = np.asarray(weights, float)
    if not (w.ndim == 1 and len(w) == len(ph) and np.all(w >= 0) and w.sum() > 0):
        raise ValueError(T("the arrival-time weights must be non-negative, not all zero, one per arrival time"))
    w = w / w.sum()
    mean = float(np.sum(w * ph))
    acc = complex(np.sum(w * np.exp(1j * (ph - mean))))
    return mean + cmath.phase(acc), abs(acc)


def pattern(p: Profile, t_arr, weights, paths, v: float, s_ref: float = 1.0, centre=(0.0, 0.0),
            t_emit: float | None = None) -> dict:
    """The line integral over a spread of arrival times (the run's own weights w_b at t_b), the particle emitted at
    ``t_emit`` (None: at -infinity; a run that prepares its packet at t = 0 in the flux of that time: 0.0):
    {"F": F(t_b) per arrival time, "F_mix": the shift of the time-integrated fringes, "V_rel": their visibility relative
    to no flux}."""
    t_arr = np.atleast_1d(np.asarray(t_arr, float))
    ph = np.array([line_integral_phase(p, paths, float(t), v, centre, t_emit) for t in t_arr])
    st = np.array([line_integral_phase(Constant(s_ref), paths, float(t), v, centre) for t in t_arr])
    ref = float(np.mean(st))
    F_mix, V = mixture(ph, weights)
    return {"F": ph / st, "F_mix": F_mix / ref, "V_rel": V}


# --- the literal readings of the published formulas (for comparison; RB1 design §1.1) ---------------------------------
def _time_integral(p: Profile, ta: float, tb: float) -> float:
    """int_ta^tb s(t) dt (finite times): exact on pieces where s is constant, else 16-point Gauss-Legendre panels at
    most half its time scale long."""
    if not tb > ta:
        return 0.0
    edges = [ta] + [k for k in p.knots if ta < k < tb] + [tb]
    total = 0.0
    for a, b in zip(edges[:-1], edges[1:]):
        if not p.varies(a, b):
            total += p(0.5 * (a + b)) * (b - a)
            continue
        n = 1 if not math.isfinite(p.timescale) else max(1, int(math.ceil((b - a) / (0.5 * p.timescale))))
        if n > MAX_PANELS:
            raise ValueError(T("the line integral needs more than {n:d} quadrature panels (a profile that changes "
                               "quickly over a long flight)", n=MAX_PANELS))
        e = np.linspace(a, b, n + 1)
        mid, half = 0.5 * (e[1:] + e[:-1]), 0.5 * (e[1:] - e[:-1])
        total += float(np.sum(half[:, None] * _GL_W[None, :] * p(mid[:, None] + half[:, None] * _GL_X[None, :])))
    return total


def static_part(p: Profile, t: float) -> float:
    """The static flux at time ``t``: the value of the constant stretch of ``p`` that contains t (right-continuous: a
    change exactly at t counts); where p is changing at t (a ramp or a sin^2 pulse in progress, a sinusoid running), the
    value of that part before its change (a sinusoid's offset); sums and multiples part by part."""
    if isinstance(p, Sum):
        return float(sum(static_part(q, t) for q in p.parts))
    if isinstance(p, Scaled):
        return p.c * static_part(p.p, t)
    t = float(t)
    a = max([float(k) for k in p.knots if k <= t], default=-math.inf)
    b = min([float(k) for k in p.knots if k > t], default=math.inf)
    return float(p.before) if p.varies(a, b) else float(p(t))


READINGS = {
    "no_change": {
        "label": T("no time-dependent shift: only the static flux the particle starts in (before any change during "
                   "its flight)"),
        "basis": [T("Singleton & Vagenas, Phys. Lett. B 723, 241 (2013) — for a flux that changes on the time scale of "
                    "the flight; for a change slow against the flight they give the shift of the flux of the moment, "
                    "which this reading does not represent"),
                  "Macdougall & Singleton, J. Math. Phys. 55, 042101 (2014)",
                  "Macdougall, Singleton & Vagenas, Phys. Lett. A 379, 1689 (2015)"]},
    "detection": {
        "label": T("the flux at the moment of detection"),
        "basis": ["Jing et al., Phys. Lett. B 774, 87 (2017)"]},
    "emission": {
        "label": T("the flux at the moment of emission"),
        "basis": ["Gao, Found. Phys. 55, 85 (2025)", "Wakamatsu, arXiv:2612.07025 (2026)"]},
    "flight_average": {
        "label": T("the flux averaged uniformly over the flight from emission to detection"),
        "basis": ["Wakamatsu, Ann. Phys. 477, 169984 (2025), arXiv:2406.18046",
                  "Wakamatsu, arXiv:2511.07775 (2025)"]},
}


def reading(name: str, p: Profile, t_emit: float, t_arr: float, s_ref: float = 1.0) -> float:
    """F of the literal reading ``name`` (``READINGS``) for an emission at ``t_emit`` and a detection at ``t_arr``.
    "no_change" is the static flux the particle starts in, ``static_part(p, t_emit)``: a change completed before the
    emission (or exactly at it) is static for the whole flight and counts, a change after it does not; for a profile
    still changing at the emission, its static part (Macdougall & Singleton 2014; the module's note on Singleton &
    Vagenas 2013)."""
    if name == "no_change":
        val = static_part(p, float(t_emit))
    elif name == "detection":
        val = p(float(t_arr))
    elif name == "emission":
        val = p(float(t_emit))
    elif name == "flight_average":
        if not t_arr > t_emit:
            raise ValueError(T("the detection must come after the emission"))
        val = _time_integral(p, float(t_emit), float(t_arr)) / (float(t_arr) - float(t_emit))
    else:
        raise ValueError(T("unknown reading: {name}", name=str(name)))
    return float(val) / float(s_ref)


def readings_pattern(p: Profile, t_emit: float, t_arr, weights, s_ref: float = 1.0) -> dict:
    """Every literal reading over a spread of arrival times, mixed as the line integral (``mixture``):
    {name: {"F": per arrival time, "F_mix", "V_rel"}}."""
    t_arr = np.atleast_1d(np.asarray(t_arr, float))
    out = {}
    for name in READINGS:
        F = np.array([reading(name, p, t_emit, float(t), s_ref) for t in t_arr])
        ph0 = 2.0 * math.pi * float(s_ref)
        F_mix, V = mixture(ph0 * F, weights)
        out[name] = {"F": F, "F_mix": F_mix / ph0, "V_rel": V}
    return out
