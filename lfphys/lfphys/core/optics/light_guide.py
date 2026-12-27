# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Light in a step-index guide of round section (a fibre), straight or bent, by exact rays (AB3, step E-OPT; design
``sources/explore_AB3_2026-12-25_design.md`` §S35.4). Lengths mm, angles degrees, wavelengths nm.

**The guide** (``Guide``): a core of radius a and index n1, a cladding to the radius b of index n2 < n1, and a row of
``sections`` — ``Straight(length, outer)``, ``Bend(radius, angle, outer, sense)`` — each with its own surroundings: a
medium (air, water) or ``ABSORBER``, a black jacket that takes all the light reaching the cladding's outer wall. "Bare
in the bend, jacketed after it" is ``[Bend(R, 360, AIR), Straight(100, ABSORBER)]``.

**The frame.** A ray is given in the cross-section's own frame: y along the guide's axis, x in the plane of the bends
away from the centre of a bend of sense +1 (a bend of sense -1 has its centre at +x), z normal to that plane. All the
bends lie in one plane. The light goes forwards (d_y > 0) and stays so: no wall turns it back (below).

**A straight section in closed form.** A reflection in a round wall keeps the angle theta_z to the axis and the
caustic's radius r_c = |x d_z - z d_x| / sin theta_z. So the ray meets the core's wall every 2 sqrt(a^2 - r_c^2) / tan
theta_z of the length, always at the incidence cos i = sin theta_z sqrt(1 - (r_c / a)^2) (``cos_wall``), and is
guided, totally reflected at every wall, if cos i <= sqrt(1 - (n2 / n1)^2) (``core_guided``): the rays through the
axis up to the numerical aperture NA = sqrt(n1^2 - n2^2) (``acceptance``), skew rays beyond it too
(``accepted_fraction``). A guided ray's place at any length follows from the turn of pi - 2 asin(r_c / a) per chord.
Under a jacket a core ray that is not guided keeps the share R^N after N reflections (R Fresnel's; the rest goes
through the cladding into the jacket: from a straight wall a refracted ray cannot come back before it meets the outer
one). Light in the cladding, and unguided light in a bare section, is followed from wall to wall.

**A bend.** The walls are tori (``rays.torus_quartic``, the first root ahead by ``numerics.first_root``); the ray is
carried in the frame of the place it has reached, w = rho - R, z and the direction's parts along e_rho, e_phi, e_z, so
that the accuracy does not depend on R (R -> infinity is the straight guide: tests). Every normal lies in the plane of
e_rho and e_z: a reflection keeps J = rho d_phi and a refraction n J. So d_phi never changes its sign, and a core ray
with J >= (R + a) n2/n1 is never let out: every ray that enters at the angle theta to the axis (inside the core) is
kept in the core while (R - a) cos theta >= (R + a) n2 / n1 — skew rays too, since sin i >= J / rho at any wall —
(``bend_limit``).

**What happens at a wall**: total reflection, or Fresnel's R and T (the mean of s and p, ``interfaces``' formulas)
taken as probabilities (one ray stays one ray: a Monte Carlo, ``seed``); in a straight jacketed section the share R^N
instead. Both media absorb by their kappa along the path. Where the light is, ray by ray, is a ``GuideLight``: its
share in the guide (``power``), taken by jackets (``absorbed``), let out into a medium (``escaped``), absorbed in the
glass or plastic (``bulk``), and given up after ``max_hits`` walls in one section (``unfinished``); the five add up to
1 for every ray (``shares``: their sums for any weights of the launched rays, so one run serves many far fields).

**A ray that runs along a wall** (tangent to it, on it, the wall curving into its way) meets the wall without end; no
trace from wall to wall can follow it. A start of this kind is refused (``guide.bad_input``: begin off the wall, by a
thousandth of its radius, say); a ray that comes to run so later (one parallel to the axis at the core's rim passes a
straight part and meets the bend behind it so) is given up at once, ``unfinished`` where it stands. "Along" is a way
that stays within ``ALONG`` = 1e-9 of the wall's radius to the next meeting. Rays just inside creep too: in a turn of
360 degrees at 25 mm a core ray parallel to the axis meets the wall about 500 times from 1e-3 of the radius inside,
16000 times from 1e-6, and runs out of ``max_hits`` from 1e-7.

**Round-off grows from wall to wall** in a bend. A start moved by one unit in the last place (x, 2500 rays within 12
degrees of the axis, a bend of 25 mm) moves a ray's place by at most 1e-11 mm after 90 degrees, 1e-8 mm after 180 and
2e-2 mm after 360. So a single ray after a whole turn, a drawn one too, may come out elsewhere on another processor or
with another library, and nothing should compare such rays point by point; the shares do not depend on it.

**Left out, stated**: waves (V = 2 pi a NA / lambda < 100 is refused, ``guide.few_modes``), tunnelling through a thin
cladding, scattering at rough walls and in the bulk, the change of the index and of the section in a strained bend,
the polarisation between two walls (R's mean of s and p at every wall; the tests measure the difference from
``rays.trace_scene``, which carries both fields), light that has left the guide and would meet it again (it counts as
``escaped``), a coil's pitch (a bend of more than 360 degrees runs through itself), the end faces (``launch`` refracts
into the core; ``straight_transmission`` has both ends' losses).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from lfphys.codes import coded
from lfphys.core import data, numerics
from lfphys.core.constants import C
from lfphys.core.optics import rays
from lfphys.core.optics.rays import AIR, Medium
from lfphys.i18n import T

ABOUT = {
    "layer": "core", "kind": "law",
    "title": T("Light guides: rays in a straight and in a bent fibre"),
    "statement": T("A step-index guide of round section (core, cladding, surroundings) traced by exact rays: total "
                   "internal reflection and Fresnel's equations at every wall, in straight sections in closed form, in "
                   "bends at torus walls; the numerical aperture, the light that skew rays carry beyond it, the bend "
                   "that still keeps every ray; how much light stays in the core, goes into the cladding, into a black "
                   "jacket or out of the guide, how much the material absorbs, the path and the number of reflections."),
    "validity": T("geometrical optics: many modes, V = 2πa·NA/λ ≥ 100 (refused below); no tunnelling through the "
                  "cladding, no scattering at the walls, no change of the index or the section in a bend; unpolarised "
                  "light: the mean of s and p at every wall; a jacket absorbs all the light that reaches it; all bends "
                  "in one plane; Fresnel's partial reflections by chance (a Monte Carlo: the error falls as 1/√N)"),
    "basis": ["Born & Wolf, Principles of Optics, §1.5",
              T("Snell's law and Fresnel's equations at round walls; the invariants of a ray in a straight and in a "
                "bent guide derived in the module's docstring; checked against the non-sequential trace of "
                "core.optics.rays with Fresnel's split and against closed forms")],
    "conflicts": [T("wave optics: a fibre of a few modes, light tunnelling out of a bend, interference of the modes")],
}

#: the surroundings that take all the light reaching the cladding's outer wall (a black jacket)
ABSORBER = "absorber"
#: below this V = 2 pi a NA / lambda rays do not describe a fibre (about V^2 / 2 modes)
V_MIN = 100.0
MAX_HITS = 20000
#: a ray runs along a wall if its way to the next meeting stays within this share of the wall's radius of it
ALONG = 1e-9


def _bad(text) -> ValueError:
    return coded(ValueError(text), "guide.bad_input")


def _wavelength(lam_nm: float) -> float:
    lam = float(lam_nm)
    if not (lam > 0 and math.isfinite(lam)):
        raise _bad(T("a finite wavelength > 0 nm is needed (given: {lam} nm)", lam=lam))
    return lam


def _indices(n1: float, n2: float) -> tuple:
    n1, n2 = float(n1), float(n2)
    if not (math.isfinite(n1) and n2 > 0 and n1 > n2):
        raise coded(ValueError(T("a light guide needs a cladding of a lower index than the core's (core {n1}, cladding "
                                 "{n2}): without it no light is totally reflected", n1=n1, n2=n2)), "guide.index")
    return n1, n2


# --- closed forms ----------------------------------------------------------------------------------------------------
def acceptance(n1: float, n2: float, n0: float = 1.0) -> dict:
    """The acceptance of a straight guide of indices n1 (core), n2 (cladding) in a medium n0 for rays through the
    axis: dict(na = sqrt(n1^2 - n2^2), angle (the largest angle to the axis outside, asin(NA / n0); 90 where NA >= n0:
    every ray that enters the flat end is kept), inside (the same ray's angle in the core, acos(n2 / n1)), critical
    (the critical angle at the wall, asin(n2 / n1))), degrees."""
    n1, n2 = _indices(n1, n2)
    if not (n0 > 0 and math.isfinite(n0)):
        raise _bad(T("the surroundings need a finite index > 0 (given: {n0})", n0=float(n0)))
    na = math.sqrt((n1 - n2) * (n1 + n2))
    return {"na": na, "angle": 90.0 if na >= n0 else math.degrees(math.asin(na / n0)),
            "inside": math.degrees(math.acos(n2 / n1)), "critical": math.degrees(math.asin(n2 / n1))}


def accepted_fraction(theta, na: float, spot: float = 1.0):
    """The share of the light entering a flat end at the angle ``theta`` (degrees, outside, in air; a number or an
    array) that a straight core keeps, when the light fills evenly a spot in the end's middle of ``spot`` times the
    core's radius (0 < spot <= 1; 1: the whole end).

    A ray that enters at the distance x of the axis's plane parallel to its transverse direction has the caustic r_c =
    |x| and is guided if sin theta sqrt(1 - (x / a)^2) <= NA. So all is kept up to NA, beyond it the light with |x| >=
    a u, u^2 = 1 - (NA / sin theta)^2: of an evenly lit circle 1 - (2 / pi) (asin v + v sqrt(1 - v^2)), v = min(u /
    spot, 1)."""
    if not (na > 0 and math.isfinite(na) and 0 < spot <= 1):
        raise _bad(T("a finite numerical aperture > 0 and a spot of 0 to 1 core radii are needed (NA = {na}, spot "
                     "{spot})", na=float(na), spot=float(spot)))
    th = np.asarray(theta, float)
    if np.any(~((th >= 0) & (th <= 90))):
        raise _bad(T("the angle at the entrance runs from 0 to 90° (given: {theta}°)",
                     theta=float(th[~((th >= 0) & (th <= 90))].flat[0])))
    s = np.sin(np.radians(th))
    u = np.sqrt(np.maximum(1.0 - (na / np.maximum(s, na)) ** 2, 0.0))
    v = np.minimum(u / spot, 1.0)
    out = 1.0 - 2.0 / math.pi * (np.arcsin(v) + v * np.sqrt(1.0 - v * v))
    return float(out) if np.ndim(out) == 0 else out


def bend_limit(n1: float, n2: float, a: float, theta: float = 0.0) -> float:
    """The radius of a bend's axis (mm) above which a core of radius ``a`` (mm; or half the thickness of a flat bar)
    keeps every ray that enters the bend at the angle ``theta`` (degrees, in the core) to the axis: a (cos theta + s)
    / (cos theta - s), s = n2 / n1 (module docstring); below it the ray that starts at the inner wall in the bend's
    plane is let out at the outer one. inf where the straight guide already lets it out."""
    n1, n2 = _indices(n1, n2)
    if not (a > 0 and math.isfinite(a) and 0 <= theta <= 90):
        raise _bad(T("a core radius > 0 and an angle of 0 to 90° are needed (a = {a} mm, {theta}°)", a=float(a),
                     theta=float(theta)))
    c, s = math.cos(math.radians(theta)), n2 / n1
    return a * (c + s) / (c - s) if c > s else math.inf


def kappa_of_loss(db_per_km: float, lam_nm: float) -> float:
    """The kappa of a medium that takes ``db_per_km`` of the power along 1 km of path at ``lam_nm``: exp(-4 pi kappa L /
    lambda) = 10^(-dB / 10)."""
    if not (db_per_km >= 0 and math.isfinite(db_per_km)):
        raise _bad(T("a loss is a finite number ≥ 0 dB/km (given: {loss})", loss=float(db_per_km)))
    return db_per_km * math.log(10.0) / 10.0 * 1e-6 * (_wavelength(lam_nm) * 1e-6) / (4.0 * math.pi)


def _fresnel_mean(n1, n2, c1):
    """(R, cos t): Fresnel's reflectance for unpolarised light (the mean of s and p) at the incidence cos c1 from the
    index n1 to n2; R = 1 and cos t = 0 beyond the critical angle, R = 1 at grazing incidence."""
    ct = np.sqrt(np.maximum(1.0 - (n1 / n2) ** 2 * (1.0 - c1 * c1), 0.0))
    ok = ct > 0
    u = np.where(ok, c1, 1.0)
    rs = (n1 * u - n2 * ct) / (n1 * u + n2 * ct)
    rp = (n2 * u - n1 * ct) / (n2 * u + n1 * ct)
    return np.where(ok, 0.5 * (rs * rs + rp * rp), 1.0), ct


def cos_wall(P, D, a: float):
    """cos of the incidence at the straight core's wall of the rays P, D (N, 3; the guide's frame), sin theta_z sqrt(1 -
    (r_c / a)^2): the same at every wall."""
    P, D = np.asarray(P, float), np.asarray(D, float)
    return _cos_wall(P[..., 0], P[..., 2], D[..., 0], D[..., 2], a)


def _cos_wall(x, z, dx, dz, a):
    return np.sqrt(np.maximum(dx * dx + dz * dz - ((x * dz - z * dx) / a) ** 2, 0.0))


def _guided_below(n1, n2):
    """The greatest cos i of a total reflection."""
    return math.sqrt((n1 - n2) * (n1 + n2)) / n1


def core_guided(P, D, a: float, n1: float, n2: float):
    """Whether a straight core of radius ``a`` keeps the rays P, D by total reflection."""
    return cos_wall(P, D, a) <= _guided_below(*_indices(n1, n2))


# --- the guide -------------------------------------------------------------------------------------------------------
def _check_outer(outer):
    if not (isinstance(outer, Medium) or (isinstance(outer, str) and outer == ABSORBER)):
        raise _bad(T("a section's surroundings are a medium or “absorber”"))


@dataclass(frozen=True)
class Straight:
    """A straight section of ``length`` (mm) in the medium ``outer`` (or ``ABSORBER``)."""
    length: float
    outer: object = AIR

    def __post_init__(self):
        if not (self.length > 0 and math.isfinite(self.length)):
            raise _bad(T("a straight section needs a finite length > 0 mm (given: {length})",
                         length=float(self.length)))
        _check_outer(self.outer)

    @property
    def end(self) -> float:
        """The section's end in its own coordinate: mm."""
        return float(self.length)


@dataclass(frozen=True)
class Bend:
    """A bend of the axis's radius ``radius`` (mm) by ``angle`` (degrees) in the medium ``outer`` (or ``ABSORBER``);
    ``sense`` +1: its centre at -x, -1: at +x (an S is two bends of opposite sense)."""
    radius: float
    angle: float
    outer: object = AIR
    sense: int = 1

    def __post_init__(self):
        if not (self.radius > 0 and math.isfinite(self.radius) and self.angle > 0 and math.isfinite(self.angle)
                and self.sense in (1, -1)):
            raise _bad(T("a bend needs a finite radius and angle > 0 and the sense 1 or −1 (given: {radius} mm, "
                         "{angle}°, {sense})", radius=float(self.radius), angle=float(self.angle),
                         sense=float(self.sense)))
        _check_outer(self.outer)

    @property
    def length(self) -> float:
        """The axis's length, mm."""
        return self.radius * math.radians(self.angle)

    @property
    def end(self) -> float:
        """The section's end in its own coordinate: degrees."""
        return float(self.angle)


@dataclass(frozen=True)
class Guide:
    """A step-index guide: ``core_radius``, ``clad_radius`` (mm), the media ``core`` and ``cladding``
    (``rays.Medium``), its ``sections`` in the light's order (``Straight``, ``Bend``)."""
    core_radius: float
    clad_radius: float
    core: Medium
    cladding: Medium
    sections: tuple

    def __post_init__(self):
        object.__setattr__(self, "sections", tuple(self.sections))
        if not (0 < self.core_radius < self.clad_radius and math.isfinite(self.clad_radius)):
            raise _bad(T("a guide needs 0 < core radius < cladding radius (given: {a} and {b} mm)",
                         a=float(self.core_radius), b=float(self.clad_radius)))
        if not (isinstance(self.core, Medium) and isinstance(self.cladding, Medium) and self.sections
                and all(isinstance(s, (Straight, Bend)) for s in self.sections)):
            raise _bad(T("a guide needs the media of its core and cladding and one or more sections"))
        for s in self.sections:
            if isinstance(s, Bend) and not s.radius > self.clad_radius:
                raise coded(ValueError(T("a guide of radius {b} mm cannot be bent to the radius {R} mm: the bend's "
                                         "radius must exceed the cladding's", b=float(self.clad_radius),
                                         R=float(s.radius))), "guide.bend_radius")

    @property
    def length(self) -> float:
        """The axis's length, mm."""
        return float(sum(s.length for s in self.sections))

    def indices(self, lam_nm: float) -> tuple:
        """(n1, n2) at the wavelength; refused where the cladding's is not below the core's (``guide.index``)."""
        lam_nm = _wavelength(lam_nm)
        return _indices(self.core.n(lam_nm), self.cladding.n(lam_nm))

    def na(self, lam_nm: float) -> float:
        """The numerical aperture sqrt(n1^2 - n2^2)."""
        return acceptance(*self.indices(lam_nm))["na"]

    def v_number(self, lam_nm: float) -> float:
        """V = 2 pi a NA / lambda (about V^2 / 2 modes)."""
        return 2.0 * math.pi * self.core_radius * self.na(lam_nm) / (lam_nm * 1e-6)

    def _optics(self, lam_nm: float) -> tuple:
        """(n1, n2, absorption of the core and the cladding per mm) after the check that rays hold."""
        n1, n2 = self.indices(lam_nm)
        v = self.v_number(lam_nm)
        if v < V_MIN:
            raise coded(ValueError(T("ray optics does not hold in this guide: V = 2πa·NA/λ = {v:.3g}, below {vmin:.3g} "
                                     "(a few modes: waves)", v=v, vmin=V_MIN)), "guide.few_modes")
        al = tuple(4.0 * math.pi * m.kappa(lam_nm) / (lam_nm * 1e-6) for m in (self.core, self.cladding))
        return n1, n2, al


# --- the light at one place ------------------------------------------------------------------------------------------
_SHARES = ("power", "absorbed", "escaped", "bulk", "unfinished")
_FIELDS = ("x", "z", "dx", "dy", "dz", "core", *_SHARES, "path_core", "path_cladding", "hits", "lost_section",
           "lost_at")


@dataclass
class GuideLight:
    """The light of N launched rays at one place of a guide (its end, a station): every array has N entries, each ray
    launched with the power 1. ``x``, ``z`` (mm), ``dx``, ``dy``, ``dz``: the ray in the guide's frame there (module
    docstring; for a ray that is gone, where it left); ``core``: in the core (else in the cladding); ``power``: its
    share still in the guide; ``absorbed``, ``escaped``, ``bulk``, ``unfinished``: the shares taken by jackets, let
    out, absorbed in the media, given up (the five add up to 1); ``path_core``, ``path_cladding`` (mm), ``hits`` (the
    walls met); ``lost_section``, ``lost_at``: the section and the place in it (mm or degrees) where a wall let the
    whole ray go, or the ray was given up (-1, NaN: still there; what a jacketed straight part takes from an unguided
    ray by R^N has no one place); ``legs``: how many traces the light has come through (``trace_guide``'s chances)."""
    guide: Guide
    lam: float
    section: int
    at: float
    x: np.ndarray
    z: np.ndarray
    dx: np.ndarray
    dy: np.ndarray
    dz: np.ndarray
    core: np.ndarray
    power: np.ndarray
    absorbed: np.ndarray
    escaped: np.ndarray
    bulk: np.ndarray
    unfinished: np.ndarray
    path_core: np.ndarray
    path_cladding: np.ndarray
    hits: np.ndarray
    lost_section: np.ndarray
    lost_at: np.ndarray
    legs: int = 1

    @property
    def P(self) -> np.ndarray:
        return np.stack([self.x, np.zeros_like(self.x), self.z], axis=1)

    @property
    def D(self) -> np.ndarray:
        return np.stack([self.dx, self.dy, self.dz], axis=1)

    @property
    def guided(self) -> np.ndarray:
        """In the core, and a straight core would keep it from here on (N, bool): with ``power`` just the light that a
        straight jacketed part behind this place lets through, whatever its length (a ray that comes into a straight
        core from the cladding is never guided there). So one trace of a turn with stations gives the loss of every
        smaller turn followed by such a part."""
        n1, n2 = self.guide.indices(self.lam)
        return (self.power > 0) & self.core & (_cos_wall(self.x, self.z, self.dx, self.dz, self.guide.core_radius)
                                               <= _guided_below(n1, n2))

    @property
    def group_path(self) -> np.ndarray:
        """The group path sum n_g L (mm) of every ray: the arrival time is group path / c."""
        return (self.guide.core.group_index(self.lam) * self.path_core
                + self.guide.cladding.group_index(self.lam) * self.path_cladding)

    def shares(self, weights=None) -> dict:
        """The shares of the launched light, the rays weighted by ``weights`` (N,; default all alike): dict(guided (in
        the core and kept by a straight core), core (all the light in it), cladding, absorbed, escaped, bulk,
        unfinished, balance (1 less core, cladding and the four losses: round-off))."""
        w = np.ones(len(self.x)) if weights is None else np.asarray(weights, float)
        if w.shape != self.x.shape or np.any(~(w >= 0)) or not 0 < w.sum() < math.inf:
            raise _bad(T("the weights are one finite number ≥ 0 per ray, not all zero"))
        w = w / w.sum()
        out = {"guided": float(w @ (self.power * self.guided)), "core": float(w @ (self.power * self.core)),
               "cladding": float(w @ (self.power * ~self.core))}
        out.update({k: float(w @ getattr(self, k)) for k in _SHARES[1:]})
        out["balance"] = 1.0 - sum(v for k, v in out.items() if k != "guided")
        return out


@dataclass
class Polyline:
    """One ray's way, for a drawing, point by point: ``s`` (mm along the guide's axis from its start), ``x``, ``z``
    (mm across it, the guide's frame), ``core`` (whether the piece that ends at the point runs in the core), ``wall``
    (the point lies on a wall; else it is the start, a point on a piece's way or a section's end). A straight piece in
    a bend is curved in these coordinates: ``trace_guide(..., pieces=k)`` puts k points on each. ``fate``: "core",
    "cladding", "absorbed", "escaped" or "unfinished"."""
    s: np.ndarray
    x: np.ndarray
    z: np.ndarray
    core: np.ndarray
    wall: np.ndarray
    fate: str


@dataclass
class GuideTrace:
    """``trace_guide``'s result: ``end`` (the light at the guide's end), ``stations`` (at the places asked for, in their
    order), ``polylines`` (of the first rays)."""
    end: GuideLight
    stations: tuple = ()
    polylines: tuple = ()


class _Recorder:
    """The points of the first ``m`` rays' ways."""

    def __init__(self, m: int, pieces: int):
        self.m, self.f = int(m), np.arange(1, int(pieces) + 2) / (int(pieces) + 1)
        self.s0, self.sign, self.rows = 0.0, 1.0, []

    def start(self, S):
        if self.m:
            i = np.arange(self.m)
            self._put(i, np.zeros(self.m), S["x"][i], S["z"][i], S["core"][i], np.zeros(self.m, bool))

    def _put(self, i, s, x, z, core, wall):
        self.rows.append(np.stack([i, self.s0 + s, self.sign * x, z, core, wall]))

    def add(self, k, geo, u, t, g, core, wall):
        """The straight pieces of length t of the rays k from the places u, g = (x, z, dx, dy, dz)."""
        if not self.m or not (k < self.m).any():
            return
        q = np.flatnonzero(k < self.m)
        for f in self.f:
            x, z, _, _, du = geo.advance(f * t[q], *(v[q] for v in g))
            self._put(k[q], geo.mm * (u[q] + du), x, z, core[q], np.full(len(q), wall and f == 1.0))

    def lines(self, S) -> tuple:
        if not self.m:
            return ()
        A = np.concatenate(self.rows, axis=1)
        out = []
        for i in range(self.m):
            r = A[:, A[0] == i]
            gone = [k for k in _SHARES[1:] if k != "bulk" and S[k][i] > 0]
            out.append(Polyline(r[1], r[2], r[3], r[4] > 0, r[5] > 0,
                                gone[0] if gone else ("core" if S["core"][i] else "cladding")))
        return tuple(out)


# --- the walls -------------------------------------------------------------------------------------------------------
class _Tube:
    """A straight section's geometry; its coordinate u is the length along the axis, mm."""
    mm = unit = 1.0
    closed = False  # a ray parallel to the axis meets no wall

    def __init__(self, sec):
        self.end = sec.end

    @staticmethod
    def wall(r, on, leaving, x, z, dx, dy, dz):
        """The distance to the wall of radius r, met from inside (``leaving``) or from outside; inf: not met. 0 for a
        ray on the wall and tangent to it, which leaves the round at once (B and the root both 0)."""
        A, B = dx * dx + dz * dz, x * dx + z * dz
        C = np.where(on, 0.0, x * x + z * z - r * r)
        disc = B * B - A * C
        root = np.sqrt(np.maximum(disc, 0.0))
        with np.errstate(divide="ignore", invalid="ignore"):
            if leaving:
                ahead = np.where(B + root > 0, np.maximum(-C, 0.0) / (B + root), 0.0)
                return np.where(A > 0, np.where(B < 0, (root - B) / A, ahead), np.inf)
            return np.where((disc > 0) & (B < 0) & ~on, np.maximum(C, 0.0) / (root - B), np.inf)

    @staticmethod
    def advance(t, x, z, dx, dy, dz):
        """(x, z, dx, dy) after the distance t and the way along the axis."""
        return x + t * dx, z + t * dz, dx, dy, t * dy

    @staticmethod
    def reach(du, x, dx, dy):
        """The distance after which the ray has gone du along the axis."""
        return du / dy


class _Ring:
    """A bend's geometry; its coordinate u is the angle, radians."""
    unit = 180.0 / math.pi
    closed = True  # no straight line stays within a bend: every ray meets a wall

    def __init__(self, sec):
        self.R = self.mm = float(sec.radius)
        self.end = math.radians(sec.angle)

    def wall(self, r, on, leaving, x, z, dx, dy, dz):
        R = self.R
        rho = R + x
        # a ray that round-off (a section ended on the wall) or a start on the wall puts on the wall's other side stands
        # on it: else it would be followed out there to the wall's next crossing
        m = x * x + z * z - r * r
        on = on | (m >= 0 if leaving else m <= 0)
        c = rays.torus_quartic(R, r, x, z, rho * dx, dz, on)
        b = rho * dx + z * dz
        hi = np.sqrt(np.maximum(b * b + (R + r) ** 2 * (1.0 + 1e-12) - rho * rho - z * z, 0.0)) - b
        t = np.full(len(x), np.nan)
        for sel, low in ((np.flatnonzero(~on), 0), (np.flatnonzero(on), 1)):
            if len(sel):
                t[sel] = numerics.first_root(c[low:, sel], 0.0, hi[sel], leaving)
        # on the wall and through it at once, or along it? p = t (c1 + c2 t + ...), 8 R rho r times the distance from
        # the wall: c1 is the direction through the wall, c2 the wall's curvature against the ray. Where the ray curves
        # back it only touches the wall if it gets less than ALONG of the radius beyond it: c1^2 <= slip |c2|. Below
        # ``flat`` c2 is round-off (parallel to the axis at the top of a bend) and the bend decides: outwards
        slip = 32.0 * ALONG * R * rho * r * r
        flat = r * R * math.sqrt(32.0 * ALONG)
        through, back = (c[1] >= 0, c[2] < -flat) if leaving else (c[1] <= 0, c[2] >= -flat)
        here = on & through & ~(back & (c[1] ** 2 <= slip * np.abs(c[2])))
        return np.where(here, 0.0, np.where(np.isnan(t), np.inf, t))

    def advance(self, t, x, z, dx, dy, dz):
        R, rho = self.R, self.R + x
        X, Y = rho + t * dx, t * dy
        r1 = np.hypot(X, Y)
        c, s = X / r1, Y / r1
        w = (x * (2.0 * R + x) + t * (2.0 * rho * dx + t * (dx * dx + dy * dy))) / (r1 + R)  # rho' - R, no cancellation
        return w, z + t * dz, dx * c + dy * s, dy * c - dx * s, np.arctan2(Y, X)

    def reach(self, du, x, dx, dy):
        s, c = np.sin(du), np.cos(du)
        return (self.R + x) * s / (dy * c - dx * s)


# --- the trace -------------------------------------------------------------------------------------------------------
def _carried(S, k, t, alpha) -> dict:
    """The rays' paths, power and bulk absorption after a further distance t in the medium they are in."""
    core = S["core"][k]
    lost = 0.0
    if alpha[0] > 0 or alpha[1] > 0:
        lost = S["power"][k] * -np.expm1(-np.where(core, alpha[0], alpha[1]) * t)
    return {"path_core": S["path_core"][k] + np.where(core, t, 0.0),
            "path_cladding": S["path_cladding"][k] + np.where(core, 0.0, t),
            "power": S["power"][k] - lost, "bulk": S["bulk"][k] + lost}


def _snap(snaps, m, k, S, new: dict):
    """Write the rays k at their stations m: the state S with the changes ``new``."""
    snaps["seen"][m, k] = True
    for f in _FIELDS:
        snaps[f][m, k] = new[f] if f in new else S[f][k]


def _given_up(S, k, isec, at):
    """The rays k go no further: what they carry is ``unfinished``, lost at the places ``at`` of the section."""
    S["unfinished"][k] += S["power"][k]
    S["power"][k] = 0.0
    S["lost_section"][k], S["lost_at"][k] = isec, at


def _walls(S, k, geo, isec, places, snaps, optics, outer, rng, max_hits, rec, along):
    """Follow the rays k through one section from wall to wall, ``S`` the light's arrays, ``places`` the stations' u.
    ``along`` (one bool per launched ray): set for the rays given up because they run along a wall."""
    a, b, n1, n2, alpha = optics
    u = np.zeros(len(S["x"]))
    on = np.zeros(len(u), np.int8)  # the wall a ray stands on: 0 none, 1 the core's, 2 the cladding's
    nxt = np.zeros(len(u), np.int64)
    stops = np.append(places, [geo.end, np.inf])
    for _ in range(max_hits):
        if not len(k):
            return
        g = tuple(S[f][k] for f in ("x", "z", "dx", "dy", "dz"))
        core = S["core"][k]
        t, inner = np.empty(len(k)), core.copy()
        i = np.flatnonzero(core)
        if len(i):
            t[i] = geo.wall(a, on[k[i]] == 1, True, *(v[i] for v in g))
        i = np.flatnonzero(~core)
        if len(i):
            gi = tuple(v[i] for v in g)
            t_in, t_out = geo.wall(a, on[k[i]] == 1, False, *gi), geo.wall(b, on[k[i]] == 2, True, *gi)
            t[i], inner[i] = np.minimum(t_in, t_out), t_in < t_out
        met = np.isfinite(t)
        way = np.where(met, t, 0.0)
        # along the wall it stands on? A short chord to the same wall gets |cos i| t / 4 deep; where the wall curves
        # away from a ray that only touches it the chord is long: its middle tells
        r = np.where(inner, a, b)
        runs = np.where(inner, on[k] == 1, on[k] == 2) & met
        runs &= np.abs(g[0] * g[2] + g[1] * g[4]) * way <= 4.0 * ALONG * r * r
        i = np.flatnonzero(runs)
        if len(i):
            x, z = geo.advance(0.5 * way[i], *(v[i] for v in g))[:2]
            runs[i] = np.abs(np.hypot(x, z) - r[i]) <= ALONG * r[i]
        if geo.closed:
            runs |= ~met  # no wall found where there is one ahead: never let through as light in the guide
        if runs.any():
            _given_up(S, k[runs], isec, u[k[runs]] * geo.unit)
            along[k[runs]] = True
            k, t, core, inner, met, way = (v[~runs] for v in (k, t, core, inner, met, way))
            g = tuple(v[~runs] for v in g)
        new = geo.advance(way, *g)
        u1 = np.where(met, u[k] + new[4], np.inf)
        # the stations and the section's end that lie before the wall
        last = len(places)
        j = np.flatnonzero(stops[nxt[k]] <= u1)
        while len(j):
            kj, m, gj = k[j], nxt[k[j]], tuple(v[j] for v in g)
            te = geo.reach(stops[m] - u[kj], gj[0], gj[2], gj[3])
            there = dict(zip(("x", "z", "dx", "dy"), geo.advance(te, *gj)), **_carried(S, kj, te, alpha))
            at_end = m == last
            q = np.flatnonzero(~at_end)
            if len(q):
                _snap(snaps, m[q], kj[q], S, {f: v[q] for f, v in there.items()})
            q = np.flatnonzero(at_end)
            if len(q):
                rec.add(kj[q], geo, u[kj[q]], te[q], tuple(v[q] for v in gj), core[j[q]], False)
                for f, v in there.items():
                    S[f][kj[q]] = v[q]
            nxt[kj] += 1
            j = j[(nxt[kj] <= last) & (stops[nxt[kj]] <= u1[j])]
        go = np.flatnonzero(nxt[k] <= last)
        k, t, core, inner, u1, g = k[go], t[go], core[go], inner[go], u1[go], tuple(v[go] for v in g)
        if not len(k):
            return
        rec.add(k, geo, u[k], t, g, core, True)
        x, z, dx, dy = (v[go] for v in new[:4])
        dz = g[4]
        for f, v in _carried(S, k, t, alpha).items():
            S[f][k] = v
        r = np.where(inner, a, b)
        inv = 1.0 / np.hypot(x, z)
        nx, nz = x * inv, z * inv  # the wall's normal, turned along the ray below
        S["x"][k], S["z"][k] = r * nx, r * nz  # on the wall: no drift off it over thousands of reflections
        u[k] = u1
        S["hits"][k] += 1
        cn = dx * nx + dz * nz
        sg = np.where(cn < 0, -1.0, 1.0)
        nx, nz, cn = nx * sg, nz * sg, np.abs(cn)
        na = np.where(core, n1, n2)
        nb = np.where(inner, np.where(core, n2, n1), n2 if outer is None else outer)  # n2: into the jacket, straight on
        Rf, ct = _fresnel_mean(na, nb, cn)
        back = rng.random(len(k)) < Rf
        s0 = np.where(back, 1.0, na / nb)
        s1 = np.where(back, -2.0 * cn, ct - s0 * cn)
        dx, dy, dz = s0 * dx + s1 * nx, s0 * dy, s0 * dz + s1 * nz
        inv = 1.0 / np.sqrt(dx * dx + dy * dy + dz * dz)
        gone = ~back & ~inner
        i = np.flatnonzero(gone)
        if len(i):
            q = k[i]
            S["absorbed" if outer is None else "escaped"][q] += S["power"][q]
            S["power"][q] = 0.0
            S["lost_section"][q], S["lost_at"][q] = isec, u[q] * geo.unit
        S["dx"][k], S["dy"][k], S["dz"][k] = dx * inv, dy * inv, dz * inv
        S["core"][k] = core ^ (inner & ~back)
        on[k] = np.where(inner, 1, 2)
        k = k[~gone]
    _given_up(S, k, isec, u[k] * geo.unit)


def _jumped(S, k, L, optics) -> dict:
    """The core's rays k after a length L of a straight core in closed form (module docstring): a guided ray whole, an
    unguided one with the share R^N left in the core and the rest taken by the jacket."""
    a, b, n1, n2, alpha = optics
    x, z, dx, dy, dz = (S[f][k] for f in ("x", "z", "dx", "dy", "dz"))
    s = np.hypot(dx, dz)
    safe = np.where(s > 0, s, 1.0)
    ux, uz = np.where(s > 0, dx / safe, 1.0), dz / safe
    B, c = x * ux + z * uz, x * uz - z * ux  # the place along the chord from its middle, the signed caustic
    h = np.sqrt(np.maximum(a * a - c * c, (1e-9 * a) ** 2))  # half a chord
    across = L * s / dy
    N = np.maximum(np.floor((across - (h - B)) / (2.0 * h)) + 1.0, 0.0)
    turn = N * np.where(c < 0, -2.0, 2.0) * np.arctan2(h, np.abs(c))
    ct, st = np.cos(turn), np.sin(turn)
    vx, vz = ux * ct - uz * st, ux * st + uz * ct
    tau = B + across - 2.0 * h * N
    path = L / dy
    cw = _cos_wall(x, z, dx, dz, a)
    R = _fresnel_mean(n1, n2, cw)[0]
    p = S["power"][k]
    left = p * R ** N * np.exp(-alpha[0] * path)
    # the jacket's share: (1 - R) of what reaches each wall, a geometric series with the bulk's loss between the walls
    first, step = (h - B) / safe, 2.0 * h / safe
    q = R * np.exp(-alpha[0] * step)
    with np.errstate(divide="ignore", invalid="ignore"):
        series = np.where(q < 1, (1.0 - q ** N) / (1.0 - q), N)
    taken = np.where((R < 1) & (N > 0), p * (1.0 - R) * np.exp(-alpha[0] * first) * series, 0.0)
    return {"x": c * vz + tau * vx, "z": tau * vz - c * vx, "dx": s * vx, "dz": s * vz, "power": left,
            "absorbed": S["absorbed"][k] + taken, "bulk": S["bulk"][k] + (p - left - taken),
            "path_core": S["path_core"][k] + path, "hits": S["hits"][k] + N.astype(np.int64)}


def _launched(guide: Guide, lam: float, P, D, core) -> dict:
    """The arrays of ``GuideLight`` for rays P, D (N, 3) at the guide's start."""
    P, D = np.array(P, float).reshape(-1, 3), np.array(D, float).reshape(-1, 3)
    n = len(P)
    core = np.broadcast_to(np.asarray(True if core is None else core, bool), (n,)).copy()
    r = np.hypot(P[:, 0], P[:, 2])
    inside = np.where(core, r <= guide.core_radius * (1 + 1e-9),
                      (r >= guide.core_radius * (1 - 1e-9)) & (r <= guide.clad_radius * (1 + 1e-9)))
    if n == 0 or P.shape != D.shape or not (np.all(np.isfinite(P)) and np.all(np.isfinite(D)) and np.all(P[:, 1] == 0)
                                            and np.all(D[:, 1] > 0) and np.all(inside)):
        raise _bad(T("the launched rays start in the guide's first cross-section (y = 0), in the core or the cladding "
                     "as declared, and go forwards (d_y > 0)"))
    D = D / np.linalg.norm(D, axis=1)[:, None]
    S = {f: np.zeros(n) for f in _FIELDS}
    S.update(x=P[:, 0].copy(), z=P[:, 2].copy(), dx=D[:, 0].copy(), dy=D[:, 1].copy(), dz=D[:, 2].copy(), core=core,
             power=np.ones(n), hits=np.zeros(n, np.int64), lost_section=np.full(n, -1), lost_at=np.full(n, np.nan))
    return S


def _goes_on(light: GuideLight, guide: Guide, lam: float) -> dict:
    """The arrays of ``light``, which goes on through ``guide``: refused unless it is the same fibre and wavelength."""
    def fibre(g):
        n1, n2, alpha = g._optics(lam)
        return (g.core_radius, g.clad_radius, n1, n2, *alpha, g.core.group_index(lam), g.cladding.group_index(lam))

    same = math.isclose(light.lam, lam, rel_tol=1e-9)
    if not (same and all(math.isclose(p, q, rel_tol=1e-9) for p, q in zip(fibre(light.guide), fibre(guide)))):
        raise _bad(T("light goes on only at its own wavelength, in a guide of the same radii and media: a joint of two "
                     "different fibres is a new start (P, D and core of the rays that enter)"))
    return {f: getattr(light, f).copy() for f in _FIELDS}


def _random(seed, leg=None):
    """The generator for ``seed``: a ``numpy`` Generator as it is; an integer gives ``launch`` (``leg`` None) and
    every trace in a row (``leg`` = 0, 1, ...) streams of their own. The spawn key does it: numpy pads a short seed with
    zeros, so that [1, 0] would be the stream of 1."""
    if isinstance(seed, np.random.Generator):
        return seed
    if not (isinstance(seed, (int, np.integer)) and seed >= 0):
        raise _bad(T("a seed is an integer ≥ 0 or a numpy Generator"))
    return np.random.default_rng(np.random.SeedSequence(int(seed), spawn_key=() if leg is None else (int(leg),)))


def trace_guide(guide: Guide, lam_nm: float, P, D=None, *, core=None, seed=0, max_hits: int = MAX_HITS, at=(),
                polylines: int = 0, pieces: int = 0) -> GuideTrace:
    """Trace the rays ``P``, ``D`` (N, 3; the guide's frame, module docstring: P in the first cross-section, y = 0, in
    the core unless ``core`` (N, bool) says the cladding; ``launch`` makes them) through the guide at ``lam_nm`` (nm),
    or go on with the light ``P`` (a ``GuideLight``: the end or a station of another trace, at the same wavelength in a
    guide of the same radii and media, else refused; its losses are carried on, its section numbers are the other
    guide's).

    ``at``: the stations, [(section, place), ...] (the section's index; mm in a straight section, degrees in a bend):
    the light there, from the same run — so one run of a turn of 360 degrees gives every smaller turn too. ``seed``: an
    integer or a ``numpy`` Generator for Fresnel's partial reflections; the same integer in ``launch``, here and in a
    trace that goes on with a ``GuideLight`` gives independent numbers (rays P, D taken over by hand need a seed of
    their own). ``max_hits``: the most walls a ray meets in one section when it is followed from wall to wall (the rest
    of its power is ``unfinished``: rays that creep along a bend's outer wall; a ray that starts along a wall is
    refused, module docstring). ``polylines``: the ways of the first so many rays, with ``pieces`` points within every
    straight piece.

    A light's loss in a bend that an ordinary fibre follows is that of ``end.guided``: -10 log10 of the shares'
    ``guided``."""
    lam = float(lam_nm)
    n1, n2, alpha = guide._optics(lam)
    optics = (guide.core_radius, guide.clad_radius, n1, n2, alpha)
    on = isinstance(P, GuideLight)
    if on:
        if D is not None or core is not None:
            raise _bad(T("a light that goes on carries its own directions and media"))
        S = _goes_on(P, guide, lam)
    else:
        S = _launched(guide, lam, P, D, core)
    n, legs = len(S["x"]), P.legs if on else 0
    rng = _random(seed, legs)
    max_hits = int(max_hits)
    if max_hits < 1 or polylines < 0 or pieces < 0:
        raise _bad(T("max_hits ≥ 1, polylines ≥ 0 and pieces ≥ 0 are needed"))
    rec = _Recorder(min(int(polylines), n), pieces)
    rec.start(S)
    at = [(int(i), float(v)) for i, v in at]
    for i, v in at:
        if not (0 <= i < len(guide.sections) and 0 <= v <= guide.sections[i].end):
            raise _bad(T("no such place in the guide: section {i}, {place} (mm or degrees)", i=i, place=v))
    stations = [None] * len(at)
    for isec, sec in enumerate(guide.sections):
        bend = isinstance(sec, Bend)
        geo = _Ring(sec) if bend else _Tube(sec)
        mine = sorted((i for i, (k, _) in enumerate(at) if k == isec), key=lambda i: at[i][1])
        places = np.array([at[i][1] for i in mine]) / geo.unit
        snaps = {f: np.empty((len(mine), n), S[f].dtype) for f in _FIELDS} if mine else {}
        snaps["seen"] = np.zeros((len(mine), n), bool)
        flip = -1.0 if bend and sec.sense < 0 else 1.0  # a bend to the other side: the picture mirrored in x
        S["x"], S["dx"] = flip * S["x"], flip * S["dx"]
        rec.sign = flip
        outer = None if isinstance(sec.outer, str) else float(sec.outer.n(lam))
        live = np.flatnonzero(S["power"] > 0)
        if not bend:  # the closed form, except for the drawn rays and for light a bare cladding may give back
            fast = S["core"][live] & (live >= rec.m)
            if outer is not None:
                ci = _cos_wall(*(S[f][live] for f in ("x", "z", "dx", "dz")), guide.core_radius)
                fast &= ci <= _guided_below(n1, n2)
            # a ray along the core's wall (its caustic there) has no countable number of reflections: to the walk
            x, z, dx, dz = (S[f][live] for f in ("x", "z", "dx", "dz"))
            s = np.hypot(dx, dz)
            fast &= (s == 0) | (np.abs(x * dz - z * dx) < (1.0 - ALONG) * guide.core_radius * s)
            k = live[fast]
            if len(k):
                for m, v in enumerate(places):
                    _snap(snaps, np.full(len(k), m), k, S, _jumped(S, k, v, optics))
                for f, v in _jumped(S, k, sec.end, optics).items():
                    S[f][k] = v
            live = live[~fast]
        along = np.zeros(n, bool)
        _walls(S, live, geo, isec, places, snaps, optics, outer, rng, max_hits, rec, along)
        if isec == 0 and not on and np.any(along & (S["hits"] <= 1)):
            raise _bad(T("ray {i} starts on a wall of the guide and runs along it: it would meet the wall without end "
                         "(start it a little off the wall, by a thousandth of its radius, say)",
                         i=int(np.flatnonzero(along & (S["hits"] <= 1))[0])))
        for m, i in enumerate(mine):  # the rays that never came to a station: as they were lost
            gone = ~snaps["seen"][m]
            for f in _FIELDS:
                snaps[f][m, gone] = S[f][gone]
            light = {f: snaps[f][m] for f in _FIELDS}
            light["x"], light["dx"] = flip * light["x"], flip * light["dx"]
            stations[i] = GuideLight(guide, lam, isec, at[i][1], **light, legs=legs + 1)
        S["x"], S["dx"] = flip * S["x"], flip * S["dx"]
        rec.s0 += sec.length
    end = GuideLight(guide, lam, len(guide.sections) - 1, guide.sections[-1].end, **S, legs=legs + 1)
    return GuideTrace(end, tuple(stations), rec.lines(S))


# --- the ends --------------------------------------------------------------------------------------------------------
def launch(guide: Guide, lam_nm: float, n: int, *, na: float | None = None, angle: float | None = None,
           spot: float = 1.0, seed=0, outside: Medium = AIR) -> dict:
    """``n`` random rays that have just entered the flat end of the guide's core: dict(P, D (N, 3; for ``trace_guide``),
    theta (degrees, each ray's angle to the axis outside)). The light fills evenly a circle of ``spot`` times the core's
    radius in the end's middle and comes either from every direction up to the numerical aperture ``na`` with the same
    radiance (a Lambertian source: each ray carries the same power; default the guide's own NA, "the aperture filled
    evenly"), or at one ``angle`` (degrees) to the axis from every side. Another far field is a weight on these rays:
    ``shares(weights)`` with weights f(theta), f the wanted radiance. ``seed``: an integer or a ``numpy`` Generator (the
    same integer in ``trace_guide`` gives other numbers there). Fresnel's loss at the end is not taken here
    (``straight_transmission`` has it)."""
    n1, _ = guide.indices(lam_nm)
    n0 = float(outside.n(lam_nm))
    if na is not None and angle is not None:
        raise _bad(T("give the aperture or the angle, not both"))
    top = (guide.na(lam_nm) if na is None else float(na)) if angle is None else n0 * math.sin(math.radians(angle))
    if not (int(n) >= 1 and 0 < spot <= 1 and 0 <= top <= min(n0, n1) and (angle is None or 0 <= angle <= 90)):
        raise _bad(T("a launch needs one or more rays, a spot of 0 to 1 core radii and a numerical aperture up to the "
                     "smaller of the indices outside and in the core (given: {n}, {spot}, {na})", n=int(n),
                     spot=float(spot), na=float(top)))
    rng = _random(seed)
    n = int(n)
    r = spot * guide.core_radius * np.sqrt(rng.random(n))
    f, g = 2.0 * math.pi * rng.random(n), 2.0 * math.pi * rng.random(n)
    s = np.full(n, top) if angle is not None else top * np.sqrt(rng.random(n))
    si = s / n1
    P = np.stack([r * np.cos(f), np.zeros(n), r * np.sin(f)], axis=1)
    D = np.stack([si * np.cos(g), np.sqrt(1.0 - si * si), si * np.sin(g)], axis=1)
    return {"P": P, "D": D, "theta": np.degrees(np.arcsin(np.minimum(s / n0, 1.0)))}


def straight_transmission(guide: Guide, lam_nm: float, length: float, theta: float, *, spot: float = 1.0,
                          outside: Medium = AIR) -> dict:
    """Parallel light at the angle ``theta`` (degrees, outside) through ``length`` mm of the guide laid straight, its
    two flat ends in the medium ``outside``, in closed form: dict(accepted (``accepted_fraction`` for the evenly lit
    spot of ``spot`` core radii), ends (what Fresnel's reflections at both ends leave, each the mean of s and p), bulk
    (what the core's absorption leaves along the path), power (their product: what comes out, as a share of the light
    falling on the spot), beam (power times cos theta: the same for a beam wider than the fibre, whose light through
    the tilted end falls as cos theta, as a share of what the end takes in at 0 degrees), inside (the angle to the
    axis in the core, degrees), path (mm), reflections (of a ray through the axis), delay_ns (path n_g / c)). Unguided
    light is taken as gone; light reflected twice at the ends (below 0.2 %) and the correlation of the two ends' s and
    p shares are left out."""
    n1, n2, alpha = guide._optics(lam_nm)
    n0 = float(outside.n(lam_nm))
    if not (length > 0 and math.isfinite(length) and 0 <= theta < 90):
        raise _bad(T("a finite length > 0 mm and an angle from 0 to below 90° are needed (given: {length} mm, "
                     "{theta}°)", length=float(length), theta=float(theta)))
    c0 = math.cos(math.radians(theta))
    si = n0 * math.sin(math.radians(theta)) / n1
    if si >= 1.0:  # from a medium denser than the core
        raise coded(ValueError(T("at {alpha}° the light is totally reflected: no refracted ray", alpha=float(theta))),
                    "refraction.total_reflection")
    ci = math.sqrt(1.0 - si * si)
    ends = (1.0 - float(_fresnel_mean(n0, n1, np.float64(c0))[0])) ** 2
    path = length / ci
    bulk = math.exp(-alpha[0] * path)
    acc = accepted_fraction(theta, math.sqrt((n1 - n2) * (n1 + n2)) / n0, spot)
    power = acc * ends * bulk
    return {"accepted": acc, "ends": ends, "bulk": bulk, "power": power, "beam": power * c0,
            "inside": math.degrees(math.asin(si)), "path": path,
            "reflections": length * si / ci / (2.0 * guide.core_radius),
            "delay_ns": path * 1e-3 * guide.core.group_index(lam_nm) / C * 1e9}


# --- a real fibre ----------------------------------------------------------------------------------------------------
@dataclass(frozen=True, repr=False)
class _SheetCore(Medium):
    """A fibre's core from its data sheet: the acrylic's n(lambda) moved by a constant so that it gives the sheet's
    index at the sheet's wavelength (the dispersion is the acrylic's), and the sheet's loss, known at that wavelength
    only."""
    base: Medium
    index: float
    lam0: float
    db_per_km: float
    name: str

    def n(self, lam_nm):
        return self.base.n(lam_nm) + (self.index - self.base.n(self.lam0))

    def dn(self, lam_nm):
        return self.base.dn(lam_nm)

    def kappa(self, lam_nm):
        if self.db_per_km == 0:
            return 0.0
        if abs(lam_nm - self.lam0) > 1e-6:
            raise coded(ValueError(T("{fibre}: the data sheet gives the loss at {lam0} nm only (asked for {lam} nm); "
                                     "without the loss any wavelength of the acrylic's data can be taken",
                                     fibre=self.name, lam0=float(self.lam0), lam=float(lam_nm))),
                        "material.out_of_range")
        return kappa_of_loss(self.db_per_km, lam_nm)


@dataclass(frozen=True, repr=False)
class _SheetCladding(Medium):
    """The cladding of a fibre whose sheet prints the numerical aperture: n2 = sqrt(n1^2 - NA^2), NA taken as the same
    at every wavelength; the core's loss."""
    core: Medium
    na: float
    name: str

    def n(self, lam_nm):
        return math.sqrt(self.core.n(lam_nm) ** 2 - self.na ** 2)

    def dn(self, lam_nm):
        return self.core.n(lam_nm) * self.core.dn(lam_nm) / self.n(lam_nm)

    def kappa(self, lam_nm):
        return self.core.kappa(lam_nm)


def fibre_ck40(sections, *, loss: bool = True) -> Guide:
    """The plastic optical fibre Mitsubishi Eska CK-40 (``core.data.FIBRE_CK40``: core 980 um, cladding 1000 um, n1 =
    1.49, NA 0.5) laid out in ``sections``, with the sheet's greatest loss, 200 dB/km at 650 nm, in both media
    (``loss=False``: none, at any wavelength of the acrylic's data). The sheet prints no wavelength for n1 (taken at
    650 nm), no cladding index (from the NA) and no dispersion (the acrylic's of ``core.data``'s pmma_beadie2015):
    stated assumptions."""
    d = data.FIBRE_CK40
    core = _SheetCore(rays.Material("pmma_beadie2015"), d["core_index"], d["loss_nm"],
                      d["loss_db_per_km"] if loss else 0.0, "CK-40 core")
    return Guide(d["core_diameter_um"][1] / 2000.0, d["cladding_diameter_um"][1] / 2000.0, core,
                 _SheetCladding(core, d["na"], "CK-40 cladding"), tuple(sections))
