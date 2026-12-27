# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The magnetic field of steady currents and of magnets in open space: its sources, the forces and torques it exerts,
its lines (AB3 designs S29 §4.2 and S30 §4.2, step E-MAG-A). SI units: m, A, T, N, N·m.

**Sources.** Each has ``B(X)``: X (..., 3) in m → B (..., 3) in T, one point or many at once, in the laboratory's frame.

- ``Filament(points, current)``: straight segments (Biot–Savart in closed form, ``induction.segment_B``), open or
  closed; with a ``radius`` a point inside the wire is refused.
- ``Coil(winding, current, centre, axis)``: an ``induction.Winding``. One round turn: elliptic integrals
  (``induction.loop_B``); a round single layer: the current sheet's closed form (``induction.sheet_B``); a square single
  layer: the sides of a magnetised cuboid; LD's «wound» turns (straight sides, round corners): the sides in closed form,
  the corners by Gauss–Legendre in the angle; a thick winding: Gauss–Legendre over its layers, eight of them from two
  thicknesses away, graded towards the point when it is nearer or in the copper (the current is spread evenly over the
  section: *an idealisation* of its turns). ``Coil.of_turns(radius, places, current)``: separate turns.
- ``Magnet(body, centre, axis)``: a rigid uniform magnetisation µ₀M = B_r. ``body``: ``induction.Cylinder`` (also a
  ring), ``induction.Sphere``, ``induction.DiametricCylinder`` or ``Cuboid(size, Br)``, all in closed form, outside and
  inside (B there, not H).
- ``Dipole``, ``Uniform``; ``FieldMap(axes, table, symmetry)``: a table solved elsewhere (iron in
  ``core.em.magnetostatics``), linear or cubic between its nodes; ``Field([...])``: the sum.
- ``near(field, centre, radius)``: the same field as a series of zonal harmonics in a ball that no conductor enters, for
  a caller that asks for one point at a time (an electron's path in the coils of a beam tube: a few µs a call).

**Where a source has no value** ``B`` refuses (``magnetics.on_current``: on a filament or inside its wire, on a current
sheet, on a magnet's side, where B jumps, or on its edge, where it is infinite; ``magnetics.outside_map``), or gives NaN
there with ``singular="nan"`` (a picture's map). On a pole face B is continuous and has a value. ``inside(X)`` tells
the places in a wire, a winding or a magnet, ``skin(X)`` the distance to the nearest surface across which B jumps.

**Digits.** The closed forms are written without the differences that cancel on an axis, beside a wire and far away;
beyond 8 (round bodies) or 12 (the others) circumscribed radii multipoles take over. Checked against 30-digit
quadrature: 10⁻¹³ of |B| or better from 10⁻⁹ of a radius off the axis to 10⁶ radii away, and 10⁻⁹ of a radius off an
edge (a «wound» winding 10⁻¹²). The sides of a closed filament or of square separate turns are summed as they are:
10⁻¹⁶ of |B| times the distance over the size.

**A stored source** is ``as_dict()``: strings, numbers and lists only (JSON); ``source(d)`` gives it back to the bit.

**Forces.** ``force_on_current`` (F = I∮dl × B along a path, with the force per length), ``force_on_coil`` (the same
over a winding's section), ``force_on_magnet`` (∮(M·n)B dS over the pole faces) give F and the torque about a point, by
Gauss–Legendre boxes that are halved across the direction that needs it until their sum is steady (``error``). The field
is the *others'* field: a body that overlaps a source is refused (``magnetics.inside_magnet``,
``magnetics.on_current``; ``_meet`` says how closely it looks), a touch is not. ``force_parallel``: two parallel
straight wires of finite length, in closed form.

**Field lines.** ``field_line``: dx/ds = B/|B| for all the seeds of a picture together (Dormand and Prince's pair 5(4),
each line with a step of its own), stopped at a magnet's face or led on through the magnet, whose inner B holds;
``flux_seeds``: seeds with equal flux between neighbours, in a plane picture or between surfaces of revolution.

**Idealisations.** Steady currents (no induction, no retardation); filaments and even current densities; a magnetisation
that neither a neighbour nor the magnet's own field changes (that is ``theories.models``' business: µ_rec = 1 here);
everything around non-magnetic, but for what a ``FieldMap`` holds.

Design: lfphys/sources/explore_AB3_2026-12-25_design.md, S29 §4.2, §5.0 and S30 §4.2; prototypes emag.py, s30_wires.py
in lfphys/sources/explore_AB3_2026-12-25/. Checks and numbers: lfphys/sources/magnetic_field_2026-12-26.md."""

from __future__ import annotations

import copy
import itertools
import math
from dataclasses import dataclass, field as _dc_field

import numpy as np
from scipy import constants as sc

from ...codes import code_of, coded
from ...i18n import T
from . import induction as ind

__all__ = ["Source", "Filament", "Coil", "Cuboid", "Magnet", "Dipole", "Uniform", "FieldMap", "Field", "source", "near",
           "cuboid_B", "Load", "force_on_current", "force_on_coil", "force_on_magnet", "force_parallel", "Line",
           "field_line", "flux_seeds"]

ABOUT = {
    "layer": "core", "kind": "law",
    "title": T("The magnetic field of steady currents and magnets in open space: forces and field lines"),
    "statement": T("The Biot–Savart law in closed form for straight wires, circular and square turns, current sheets "
                   "and thick windings; uniformly magnetised cylinders, rings, spheres and cuboids inside and outside; "
                   "superposition with dipoles, uniform fields and solved tables; the force F = I∮dl × B on wires and "
                   "coils with its share per length, the force and torque on a magnet from its poles in the others' "
                   "field, two parallel wires of finite length; field lines dx/ds = B/|B| with seeds at equal flux."),
    "validity": T("steady currents (no induction, no retardation); wires as filaments, a winding's current even over "
                  "its section; rigid uniform magnetisation µ₀M = B_r that no neighbour changes; non-magnetic "
                  "surroundings except in a solved table; no value on a current, on a magnet's side or edge or "
                  "outside a table (refused)"),
    "basis": ["Jackson, Classical Electrodynamics, 3rd ed. (1999), §5.2–5.10 (named, not read)",
              "N. Derby, S. Olbert, Am. J. Phys. 78, 229 (2010), arXiv:0909.3880 (the sheet's field by cel)",
              "R. Bulirsch, Numer. Math. 13, 305 (1969) (cel; named, not read)",
              "NIST DLMF §14.10, §18.9, §19.2 (Legendre, Gegenbauer, elliptic integrals)",
              "D. Vokoun, M. Beleggia, L. Heller, P. Šittner, J. Magn. Magn. Mater. 321, 3758 (2009) (contact forces)",
              "J. R. Dormand, P. J. Prince, J. Comput. Appl. Math. 6, 19 (1980) (the pair 5(4); named, not read)"],
    "conflicts": [],
}

MU0 = sc.mu_0
_K = MU0 / (4 * math.pi)
_TINY = 1e-9                  # of a body's size: nearer than this to a surface or a wire counts as on it
_CHUNK = 400_000              # element-point pairs evaluated at once (memory)


def _bad(text, **data):
    return coded(ValueError(text), "magnetics.bad_input", **data)


def _numbers(v):
    """An array of floats; what is not numbers becomes an empty one, which every caller refuses."""
    try:
        return np.array(v, float)
    except (TypeError, ValueError):
        return np.empty(0)


def _number(name, v, positive=False):
    try:
        v = float(v)
    except (TypeError, ValueError):
        v = math.nan
    if not math.isfinite(v) or (positive and not v > 0):
        raise _bad(T("magnetic field: {name} must be a finite number", name=name) if not positive else
                   T("magnetic field: {name} must be a finite number above 0", name=name))
    return v


def _vector(name, v, nonzero=False):
    a = _numbers(v)
    if a.shape != (3,) or not np.all(np.isfinite(a)):
        raise _bad(T("magnetic field: {name} must be three finite numbers", name=name))
    if nonzero and not np.linalg.norm(a) > 0:
        raise _bad(T("magnetic field: {name} must not be zero", name=name))
    a.setflags(write=False)
    return a


def _points(X):
    P = X if type(X) is np.ndarray and X.dtype == float else _numbers(X)
    if P.ndim < 1 or P.shape[-1] != 3:
        raise _bad(T("magnetic field: points must have three coordinates each"))
    if not np.all(np.isfinite(P)):
        raise _bad(T("magnetic field: points must be finite"))
    return P.reshape(-1, 3), P.shape


def _frame(axis, side=None):
    """Rows: a body's own x, y, z (its axis) in the laboratory; ``side``: the direction of its x (its part across the
    axis)."""
    a = _vector(T("an axis"), axis, nonzero=True)
    if side is None:
        return np.stack(ind._basis(a))
    s = _vector(T("a side's direction"), side, nonzero=True)
    e3 = a / np.linalg.norm(a)
    e1 = s - (s @ e3) * e3
    if not np.linalg.norm(e1) > 1e-6 * np.linalg.norm(s):
        raise _bad(T("magnetic field: a side's direction must not lie along the axis"))
    e1 = e1 / np.linalg.norm(e1)
    return np.stack([e1, np.cross(e3, e1), e3])


def _is_field(field):
    if not callable(getattr(field, "B", None)):
        raise _bad(T("magnetic field: a field is a sum of sources with a method B"))
    return field


def _list(a):
    return np.asarray(a).tolist()


# ======================================================================================================================
# quadrature nodes
# ======================================================================================================================

def _unit(n):
    """Gauss–Legendre on (0, 1)."""
    x, w = np.polynomial.legendre.leggauss(n)
    return 0.5 * (x + 1.0), 0.5 * w


def _graded(levels, q=0.2, n=16):
    """Nodes on (0, 1) graded geometrically towards both ends: panels 0, q^levels/2, …, q/2, 1/2 and their mirror; an
    integrand with a logarithm or a jump of slope at an end to q^levels, one whose singularity lies q^levels off the end
    to 10⁻¹³."""
    x, w = _unit(n)
    e = np.concatenate([[0.0], 0.5 * q ** np.arange(levels, -1, -1.0)])
    xs = np.concatenate([a + (b - a) * x for a, b in zip(e[:-1], e[1:])])
    ws = np.concatenate([(b - a) * w for a, b in zip(e[:-1], e[1:])])
    return np.concatenate([xs, 1.0 - xs[::-1]]), np.concatenate([ws, ws[::-1]])


_LEVELS = (2, 5, 9, 14)              # q^14 = 1.6e-10


def _layered(breaks, reach, copper, span, kernel, out, regular=8):
    """out[i] = the mean over a parameter t in ``span`` = (t0, t1) of kernel(i-subset, t (M, J)) → (M, J, 3), for points
    i whose integrand is least smooth at the parameters ``breaks`` (N, b), at the distance ``reach`` (N,) from there (in
    t's unit), and jumps there if the point lies in the ``copper`` (N,). Far points: one Gauss rule; near ones and those
    in the copper: rules graded towards the breaks."""
    t0, t1 = span
    width = t1 - t0
    x, w = _unit(regular)
    todo = (reach >= 2.0 * width) & ~copper
    idx = np.nonzero(todo)[0]
    size = max(1, _CHUNK // (len(x) * 4))
    for k in range(0, len(idx), size):
        i = idx[k:k + size]
        out[i] = np.einsum("mjc,j->mc", kernel(i, np.broadcast_to(t0 + width * x, (len(i), len(x)))), w)
    if todo.all():
        return
    b = np.sort(np.clip(breaks, t0, t1), axis=1)
    b = np.concatenate([np.full((len(b), 1), t0), b, np.full((len(b), 1), t1)], axis=1)
    with np.errstate(divide="ignore"):
        need = np.log(width / np.maximum(reach, 1e-12 * width)) / math.log(5.0)
    lower = -np.inf
    for lev in _LEVELS:
        upper = lev if lev != _LEVELS[-1] else np.inf
        idx = np.nonzero(~todo & (need > lower) & (need <= upper))[0]
        lower = upper
        if not len(idx):
            continue
        x, w = _graded(lev)
        size = max(1, _CHUNK // (len(x) * (b.shape[1] - 1) * 4))
        for k in range(0, len(idx), size):
            i = idx[k:k + size]
            lo, le = b[i, :-1], np.diff(b[i], axis=1)
            t = (lo[..., None] + le[..., None] * x).reshape(len(i), -1)
            wt = (le[..., None] * w).reshape(len(i), -1) / width
            keep = wt > 0
            v = kernel(i, t)
            out[i] = np.sum(np.where(keep[..., None], v, 0.0) * wt[..., None], axis=1)


# ======================================================================================================================
# the cuboid's closed forms
# ======================================================================================================================

def _log_term(y, b, rho2):
    """asinh((y + b)/ρ) − asinh((y − b)/ρ) = ∫dy′/R over |y′| < b, y ≥ 0, without the difference."""
    v0, v1 = y - b, y + b
    R0, R1 = np.sqrt(rho2 + v0 * v0), np.sqrt(rho2 + v1 * v1)
    den = np.where(v0 >= 0, R0 + v0, rho2 / (R0 + np.abs(v0)))
    return np.log1p(2.0 * b * (1.0 + 2.0 * y / (R0 + R1)) / den)


def _corner_angle(u, v, w, R):
    """arctan(uv/(wR)), at w = 0 the limit from w > 0 (0 where uv = 0 too)."""
    return np.arctan2(u * v * np.where(w < 0, -1.0, 1.0), np.abs(w) * R)


_G5 = ind._gl(5)


def cuboid_B(p, half):
    """B/B_r at the points p (..., 3) of its own frame of a cuboid of half-sizes ``half`` (..., 3) magnetised along its
    z, both broadcast (many cuboids at once), inside too: H of the two pole faces' charges ±M (corner sums of
    arctangents and logarithms, taken at |x|, |y|, |z| so that the symmetries hold exactly) plus M inside; beyond 12
    circumscribed radii 5 × 5 × 5 Gauss-weighted dipoles in the volume (10⁻¹³), where the corner sums would cancel. On a
    side face B_z is the mean of its two sides, on the pole faces' edges the result is infinite."""
    p, half = np.asarray(p, float), np.asarray(half, float)
    shape = np.broadcast_shapes(p.shape, half.shape)
    p, half = np.broadcast_to(p, shape), np.broadcast_to(half, shape)
    s2 = np.sum(p * p, -1)
    far = s2 > 144.0 * np.sum(half * half, -1)
    if not far.any():
        return _cuboid_closed(p, half)
    out = np.empty(shape)
    if not far.all():
        out[~far] = _cuboid_closed(p[~far], half[~far])
    x, w = _G5
    f, h = p[far], half[far]
    acc = np.zeros(f.shape)
    for (xi, wi), (xj, wj), (xk, wk) in itertools.product(zip(x, w), repeat=3):
        r = f - h * np.array([xi, xj, xk])
        q2 = np.sum(r * r, -1)
        d = 3.0 * r * (r[..., 2] / q2)[..., None]
        d[..., 2] -= 1.0
        acc += (wi * wj * wk) * d / (q2 * np.sqrt(q2))[..., None]
    out[far] = acc * (np.prod(h, -1) / (4 * math.pi))[..., None]
    return out


def _cuboid_closed(p, half):
    x, y, z = (np.abs(p[..., k]) for k in range(3))
    a, b, c = (half[..., k] for k in range(3))
    us, vs, ws = (x - a, x + a), (y - b, y + b), (z - c, z + c)
    ex, ey, ez = x - a, y - b, z - c
    inner = (ez < 0) * np.where(np.maximum(ex, ey) < 0, 1.0, np.where(np.maximum(ex, ey) == 0, 0.5, 0.0))
    with np.errstate(divide="ignore", invalid="ignore"):
        ang = 0.0
        for (i, u), (j, v), (k, w) in itertools.product(enumerate(us), enumerate(vs), enumerate(ws)):
            t = _corner_angle(u, v, w, np.sqrt(u * u + v * v + w * w))
            ang = ang + (t if (i + j + k) % 2 == 0 else -t)
        uu, vv, ww = ([q * q for q in s] for s in (us, vs, ws))
        hx = ((_log_term(y, b, uu[0] + ww[0]) - _log_term(y, b, uu[1] + ww[0]))
              - (_log_term(y, b, uu[0] + ww[1]) - _log_term(y, b, uu[1] + ww[1])))
        hy = ((_log_term(x, a, vv[0] + ww[0]) - _log_term(x, a, vv[1] + ww[0]))
              - (_log_term(x, a, vv[0] + ww[1]) - _log_term(x, a, vv[1] + ww[1])))
    sz = np.sign(p[..., 2])
    return np.stack([hx * np.sign(p[..., 0]) * sz, hy * np.sign(p[..., 1]) * sz, ang + 4 * math.pi * inner],
                    -1) / (4 * math.pi)


class Cuboid:
    """A cuboid of the full ``size`` (x, y, z) in m, uniformly magnetised along its own z, remanence ``Br`` = µ₀M (T;
    negative: along −z). A body for ``Magnet``."""

    def __init__(self, size, Br: float):
        self.size = _vector(T("a cuboid's size"), size)
        if not np.all(self.size > 0):
            raise _bad(T("magnetic field: a cuboid's sizes must be above 0"))
        self.half = 0.5 * self.size
        self.Br = _number(T("the remanence"), Br)
        self.volume = float(np.prod(self.size))
        self.moment = self.Br / MU0 * self.volume

    def B_local(self, p):
        """B (T, its own frame) at p (..., 3) of that frame, inside too (``cuboid_B``)."""
        return self.Br * cuboid_B(p, self.half)

    def mass(self, density: float) -> float:
        return _number(T("the density"), density, positive=True) * self.volume


# ======================================================================================================================
# the sources
# ======================================================================================================================

class Source:
    """What every source of B has: ``B(X)``; ``inside(X)``, ``skin(X)``; ``as_dict()``. A subclass gives ``_eval(Q)`` →
    (B, the mask of the points without a value or None) for Q (N, 3). ``k * source`` is the same source k times as
    strong (its currents, its magnetisation, its table)."""

    #: a body with a surface where field lines stop unless they are led ``through`` it
    solid = False

    def _eval(self, Q):
        raise NotImplementedError

    def _refusal(self, x):
        return coded(ValueError(T("magnetic field: the point ({x:.6g}, {y:.6g}, {z:.6g}) m lies on a current or inside "
                                  "a wire, where the source has no value", x=float(x[0]), y=float(x[1]),
                                  z=float(x[2]))), "magnetics.on_current")

    def B(self, X, singular: str = "refuse"):
        """B (T) at X (..., 3) m, the same shape. Where the source has no value: refused, or NaN with ``singular`` =
        "nan"."""
        if singular not in ("refuse", "nan"):
            raise _bad(T("magnetic field: singular is refuse or nan"))
        Q, shape = _points(X)
        with np.errstate(divide="ignore", invalid="ignore", over="ignore"):
            out, bad = self._eval(Q)
        if bad is not None and bad.any():
            if singular == "refuse":
                raise self._refusal(Q[bad][0])
            out[bad] = np.nan
        return out.reshape(shape)

    def inside(self, X):
        """True where X lies in the source's matter: a wire, a winding's copper, a magnet."""
        Q, shape = _points(X)
        return self._inside(Q).reshape(shape[:-1])

    def _inside(self, Q):
        return np.zeros(len(Q), bool)

    def skin(self, X):
        """The distance (m) from X to the nearest surface across which B jumps (a magnet's surface, its pole faces
        included; a thin winding's sheet); infinite for a source without one."""
        Q, shape = _points(X)
        return self._skin(Q).reshape(shape[:-1])

    def _skin(self, Q):
        return np.full(len(Q), np.inf)

    def as_dict(self) -> dict:
        raise NotImplementedError

    def __rmul__(self, k):
        return self._scaled(_number(T("a factor"), k))

    def _scaled(self, k):
        raise _bad(T("magnetic field: this source cannot be multiplied"))

    def __add__(self, other):
        return Field([self, other])

    def __eq__(self, other):
        return isinstance(other, Source) and self.as_dict() == other.as_dict()

    __hash__ = None


class Filament(Source):
    """A thin wire: the polyline through ``points`` (n, 3) m carrying ``current`` (A) from the first to the last, back
    to the first when ``closed``. ``radius`` (m): the wire's own; a point inside it is refused (outside a round wire its
    field is the filament's). Segments of length zero are dropped. An open filament stands for a part of a circuit: its
    field alone has a curl along it, only the whole circuit's obeys Ampère's law."""

    def __init__(self, points, current: float = 1.0, closed: bool = False, radius: float = 0.0):
        p = _numbers(points)
        if p.ndim != 2 or p.shape[-1:] != (3,) or len(p) < 2 or not np.all(np.isfinite(p)):
            raise _bad(T("magnetic field: a wire needs two or more points of three finite coordinates"))
        self.points, self.closed = p, bool(closed)
        self.points.setflags(write=False)
        self.current = _number(T("a current"), current)
        self.radius = _number(T("a wire's radius"), radius)
        if self.radius < 0:
            raise _bad(T("magnetic field: a wire's radius must not be negative"))
        ends = np.vstack([p, p[:1]]) if self.closed else p
        d = np.diff(ends, axis=0)
        ell = np.linalg.norm(d, axis=1)
        keep = ell > 0
        if not keep.any():
            raise _bad(T("magnetic field: all the points of a wire coincide"))
        self._a, self._d, self._ell = ends[:-1][keep], d[keep], ell[keep]
        self._b = ends[1:][keep]
        self.length = float(np.sum(self._ell))
        self._near = max(self.radius * (1 - _TINY), 1e-3 * _TINY * self.length)

    def _eval(self, Q):
        out, bad = np.zeros(Q.shape), np.zeros(len(Q), bool)
        n = len(self._a)
        size = max(1, _CHUNK // n)
        for i in range(0, len(Q), size):
            for k in range(0, n, _CHUNK):
                q, s = Q[i:i + size, None, :], slice(k, k + _CHUNK)
                out[i:i + size] += np.sum(ind.segment_B(self._a[s], self._b[s], q), axis=1)
                bad[i:i + size] |= np.min(self._distance(q, s), axis=1) < self._near
        return self.current * out, bad

    def _distance(self, q, s=slice(None)):
        a, d = self._a[s], self._d[s]
        t = np.clip(np.einsum("nsk,sk->ns", q - a, d) / self._ell[s] ** 2, 0.0, 1.0)
        return np.linalg.norm(q - a - t[..., None] * d, axis=-1)

    def _inside(self, Q):
        n = max(1, _CHUNK // len(self._a))
        return np.concatenate([np.min(self._distance(Q[i:i + n, None, :]), axis=1) < self._near
                               for i in range(0, len(Q), n)] or [np.zeros(0, bool)])

    def patches(self):
        return [_Patch(1, lambda U, a=a, d=d: (a + U * d, np.broadcast_to(self.current * d, (len(U), 3))))
                for a, d in zip(self._a, self._d)]

    def _scaled(self, k):
        return Filament(self.points, k * self.current, self.closed, self.radius)

    def as_dict(self):
        return {"kind": "filament", "points": _list(self.points), "current": self.current, "closed": self.closed,
                "radius": self.radius}


class Coil(Source):
    """A winding carrying ``current`` (A), its centre at ``centre``, its axis along ``axis`` (the current goes
    counter-clockwise about it, B inside points along it). ``winding``: ``induction.Winding`` («circle», «square» or
    «wound»; ``turns`` spread evenly over ``thickness`` and ``length``; its ``centre`` shifts it along the axis).
    ``side``: for square turns the direction of a side's normal. ``Coil.of_turns``: separate turns instead of an even
    winding. In the copper of a thick winding B is that of the even current; ``inside`` marks it."""

    def __init__(self, winding: ind.Winding, current: float = 1.0, centre=(0.0, 0.0, 0.0), axis=(0.0, 0.0, 1.0),
                 side=None, places=None, wire_radius: float = 0.0):
        if not isinstance(winding, ind.Winding):
            raise _bad(T("magnetic field: a coil needs an induction.Winding"))
        self.winding = winding
        self.current = _number(T("a current"), current)
        self.centre = _vector(T("a centre"), centre)
        self.axis = _vector(T("an axis"), axis, nonzero=True)
        self.side = None if side is None else _vector(T("a side's direction"), side, nonzero=True)
        self._F = _frame(self.axis, self.side)
        self.wire_radius = _number(T("a wire's radius"), wire_radius)
        self.places = None
        if places is not None:
            z = _numbers(places).reshape(-1)
            if winding.shape == "wound" or winding.thickness or winding.length or len(z) != winding.turns \
                    or not np.all(np.isfinite(z)):
                raise _bad(T("magnetic field: separate turns need a circular or square winding of one turn's section "
                             "and a place for each turn"))
            z.setflags(write=False)
            self.places = z
        elif self.wire_radius:
            raise _bad(T("magnetic field: a wire's radius belongs to separate turns only"))
        w = winding
        self.ampere_turns = self.current * w.turns
        out = w.inner + w.thickness
        reach = 0.5 * w.length if self.places is None else float(np.max(np.abs(self.places)))
        self._size = math.hypot(out * (1.0 if w.shape == "circle" else math.sqrt(2.0)), reach + abs(w.centre))
        self._harmonics = None

    @classmethod
    def of_turns(cls, radius: float, places, current: float = 1.0, centre=(0.0, 0.0, 0.0), axis=(0.0, 0.0, 1.0),
                 shape: str = "circle", side=None, wire_radius: float = 0.0):
        """Separate single turns of ``radius`` (squares: half-side) at the ``places`` (m from ``centre`` along the
        axis)."""
        z = np.atleast_1d(_numbers(places))
        radius = _number(T("a turn's radius"), radius, positive=True)
        return cls(ind.Winding(shape, radius, 0.0, 0.0, max(len(z), 1)), current, centre, axis, side, z, wire_radius)

    # -------------------------------------------------------------------------------------------- B in the coil's frame
    def _eval(self, Q):
        p = (Q - self.centre) @ self._F.T
        w = self.winding
        p[:, 2] -= w.centre
        out = np.empty(p.shape)
        bad = None
        if self.places is not None:
            out[:], bad = self._turns(p)
        elif w.shape == "circle":
            r = np.hypot(p[:, 0], p[:, 1])
            z = p[:, 2]
            Br, Bz = self._round(r, z)
            with np.errstate(divide="ignore", invalid="ignore"):
                k = np.where(r > 0, Br / r, 0.0)
            out[:, 0], out[:, 1], out[:, 2] = k * p[:, 0], k * p[:, 1], Bz
        elif w.shape == "square":
            self._straight(p, out)
        else:
            self._wound(p, out)
        if self.places is None and not (w.thickness and w.length):      # a sheet: of a layer or of a flat spiral
            bad = self._to_section(p) < _TINY * self._size
        return self.ampere_turns * (out @ self._F), bad

    def _turns(self, p):
        w, z = self.winding, self.places
        out, bad = np.zeros(p.shape), np.zeros(len(p), bool)
        lim = max(self.wire_radius * (1 - _TINY), _TINY * w.inner)
        n = max(1, _CHUNK // len(z))
        for i in range(0, len(p), n):
            q = p[i:i + n]
            dz = q[:, 2:3] - z
            r = np.hypot(q[:, 0], q[:, 1])
            if w.shape == "circle":
                Br, Bz = (np.sum(v, axis=1) for v in ind.loop_B(w.inner, r[:, None], dz))
                k = np.where(r > 0, Br / r, 0.0)
                out[i:i + n] = np.stack([k * q[:, 0], k * q[:, 1], Bz], -1)
                d = np.abs(r - w.inner)[:, None]
            else:
                b = np.zeros((len(q), len(z), 3))
                at = np.concatenate([np.repeat(q[:, None, :2], len(z), 1), dz[..., None]], -1)
                self._square_loops(at, w.inner, b)
                out[i:i + n] = b.sum(1)
                d = _square_line(q[:, 0], q[:, 1], w.inner)[:, None]
            bad[i:i + n] = np.min(np.hypot(d, dz), axis=1) < lim
        return out / len(z), bad

    def _round(self, r, z):
        """(B_r, B_z) per ampere-turn of the circular winding."""
        w = self.winding
        if w.thickness == 0.0:
            if w.length == 0.0:
                return ind.loop_B(w.inner, r, z)
            return ind.sheet_B(w.inner, w.length, r, z, 1.0 / w.length)
        far = np.hypot(r, z) > ind._FAR * self._size
        out = np.empty((len(r), 3))
        if far.any():
            if self._harmonics is None:
                R, z0, i = self._loops(12)
                self._harmonics = ind._outer_coefficients(R, z0, i, self._size)
            Br, Bz, _ = ind._outer_field(self._harmonics, self._size, r[far], z[far])
            out[far, 0], out[far, 1] = MU0 * Br, MU0 * Bz
        if not far.all():
            i0 = np.nonzero(~far)[0]
            rn, zn = r[i0], z[i0]
            h = w.length

            def layer(i, R):
                a, b = (ind._sheet_b(R, h, rn[i][:, None], zn[i][:, None]) if h else
                        ind._loop_b(R, rn[i][:, None], zn[i][:, None]))
                return np.stack([a, b, np.zeros_like(a)], -1) * (MU0 / h if h else MU0)

            reach = np.hypot(rn - np.clip(rn, w.inner, w.inner + w.thickness), np.abs(np.abs(zn) - 0.5 * h))
            part = np.empty((len(i0), 3))
            copper = (np.abs(zn) <= 0.5 * h) & (rn > w.inner) & (rn < w.inner + w.thickness)
            _layered(rn[:, None], reach, copper, (w.inner, w.inner + w.thickness), layer, part)
            out[i0] = part
        return out[:, 0], out[:, 1]

    def _loops(self, n):
        """The circular winding as n loops across and n along (places from the winding's middle): radii, places, shares
        of an ampere-turn. Exact for polynomials of degree 2n − 1 in either."""
        w = self.winding
        x, g = _unit(n)
        R, gr = (np.array([w.inner]), np.ones(1)) if w.thickness == 0 else (w.inner + w.thickness * x, g)
        z, gz = (np.zeros(1), np.ones(1)) if w.length == 0 else (w.length * (x - 0.5), g)
        return np.repeat(R, len(z)), np.tile(z, len(R)), np.outer(gr, gz).ravel()

    @staticmethod
    def _square_loops(q, s, out):
        """Adds B per ampere of a square turn of half-side s (broadcast over q's leading axes) in the plane z = 0."""
        s = np.broadcast_to(np.asarray(s, float), q.shape[:-1])
        c = [np.stack([i * s, j * s, 0 * s], -1) for i, j in ((1, -1), (1, 1), (-1, 1), (-1, -1))]
        for k in range(4):
            out += ind.segment_B(c[k], c[(k + 1) % 4], q)

    def _straight(self, p, out):
        """Square turns with sharp corners: a layer is a cuboid's four sides (B of a cuboid magnetised along the
        axis)."""
        w = self.winding
        h = w.length

        def layer(i, s):
            q = np.broadcast_to(p[i][:, None, :], s.shape + (3,))
            if h:
                return cuboid_B(q, np.stack([s, s, np.full(s.shape, 0.5 * h)], -1)) * (MU0 / h)
            v = np.zeros(q.shape)
            self._square_loops(q, s, v)
            return v

        if w.thickness == 0.0:
            out[:] = layer(slice(None), np.full((len(p), 1), w.inner))[:, 0]
            return
        ax, ay = np.abs(p[:, 0]), np.abs(p[:, 1])
        t0, t1 = w.inner, w.inner + w.thickness
        dz = np.abs(np.abs(p[:, 2]) - 0.5 * h)
        brk = np.stack([ax, ay], -1)
        reach = np.min(np.hypot(brk - np.clip(brk, t0, t1), dz[:, None]), axis=1)
        reach = np.maximum(reach, np.maximum(ax, ay) - t1)       # beside the winding both coordinates count
        m = np.maximum(ax, ay)
        copper = (np.abs(p[:, 2]) <= 0.5 * h) & (m > t0) & (m < t1)
        _layered(brk, reach, copper, (t0, t1), layer, out)

    def _wound(self, p, out):
        """LD's turns: straight sides of a square former of half-side p₀ at the offset d, corners of radius d. Beyond 12
        circumscribed radii, where the closed forms' terms cancel (10⁻¹⁶ times the cube of the distance), the winding's
        dipoles."""
        w = self.winding
        h, p0 = w.length, w.inner
        if w.thickness > 0:
            far = np.sum(p * p, axis=1) > (12.0 * self._size) ** 2
            if far.any():
                x, m = self._dipoles()
                f, acc = p[far], np.empty((int(far.sum()), 3))
                size = max(1, _CHUNK // len(x))
                for k in range(0, len(f), size):
                    d = f[k:k + size, None, :] - x
                    q2 = np.sum(d * d, -1)
                    c = m / (q2 * np.sqrt(q2))
                    b = np.einsum("nj,njc->nc", 3.0 * c * d[..., 2] / q2, d)
                    b[:, 2] -= np.sum(c, 1)
                    acc[k:k + size] = _K * b
                out[far] = acc
                if not far.all():
                    near_ = np.empty((int((~far).sum()), 3))
                    self._wound(p[~far], near_)
                    out[~far] = near_
                return
        qx, qy = np.abs(p[:, 0]) - p0, np.abs(p[:, 1]) - p0
        offset = np.where((qx > 0) & (qy > 0), np.hypot(qx, qy), np.maximum(qx, qy))
        dz = np.abs(np.abs(p[:, 2]) - 0.5 * h)

        def layer(i, d):
            q = p[i]
            v = np.zeros(d.shape + (3,))
            for k in range(4):                         # turn the point back by k quarter turns: always the side x > 0
                c, s = ((1, 0), (0, 1), (-1, 0), (0, -1))[k]
                x, y = c * q[:, 0] + s * q[:, 1], -s * q[:, 0] + c * q[:, 1]
                bx, by, bz = _side_and_corner(x[:, None], y[:, None], q[:, 2:3], d, p0, h)
                v[..., 0] += c * bx - s * by
                v[..., 1] += s * bx + c * by
                v[..., 2] += bz
            return v

        if w.thickness == 0.0:                         # d = 0: a square turn with sharp corners
            sq = Coil(ind.Winding("square", p0, 0.0, h, 1.0))
            sq._straight(p, out)
            return
        reach = np.hypot(offset - np.clip(offset, 0.0, w.thickness), dz)
        copper = (np.abs(p[:, 2]) <= 0.5 * h) & (offset > 0) & (offset < w.thickness)
        _layered(offset[:, None], reach, copper, (0.0, w.thickness), layer, out)

    def _dipoles(self):
        """The «wound» winding of one ampere-turn as dipoles along its axis: (places (n, 3), moments (n,)). The turns
        round a place are all of them within the former, the share 1 − d/t at the offset d in the copper."""
        w = self.winding
        p0, t, h = w.inner, w.thickness, w.length
        g, wg = _unit(5)
        e, we = _unit(6)
        a, wa = _unit(8)
        parts = [np.stack(np.broadcast_arrays(p0 * (2 * g[:, None] - 1), p0 * (2 * g - 1),
                                              4 * p0 * p0 * wg[:, None] * wg), -1).reshape(-1, 3)]
        side = np.stack(np.broadcast_arrays(p0 + t * e[:, None], p0 * (2 * g - 1),
                                            2 * p0 * t * (1 - e[:, None]) * we[:, None] * wg), -1).reshape(-1, 3)
        f = 0.5 * math.pi * a
        share = 0.5 * math.pi * t * t * (e * (1 - e) * we)[:, None] * wa
        corner = np.stack(np.broadcast_arrays(p0 + t * e[:, None] * np.cos(f), p0 + t * e[:, None] * np.sin(f), share),
                          -1).reshape(-1, 3)
        for c, s in ((1, 0), (0, 1), (-1, 0), (0, -1)):
            for q in (side, corner):
                parts.append(np.stack([c * q[:, 0] - s * q[:, 1], s * q[:, 0] + c * q[:, 1], q[:, 2]], -1))
        v = np.concatenate(parts)
        z, wz = (h * (g - 0.5), wg) if h else (np.zeros(1), np.ones(1))
        x = np.concatenate([np.stack([v[:, 0], v[:, 1], np.full(len(v), k)], -1) for k in z])
        return x, np.concatenate([v[:, 2] * k for k in wz])

    # ------------------------------------------------------------------------------------------------------- the copper
    def _bare(self):
        """Turns without a section: separate ones, or a single one."""
        return self.places is not None or not (self.winding.thickness or self.winding.length)

    def _offset(self, p):
        """How far p (..., 3; its frame, the winding's middle at the origin) lies outwards of the innermost turn: a
        convex function of the place, whose range 0 … ``thickness`` within ± ``length``/2 is the winding's section."""
        w = self.winding
        if w.shape == "circle":
            return np.hypot(p[..., 0], p[..., 1]) - w.inner
        qx, qy = np.abs(p[..., 0]) - w.inner, np.abs(p[..., 1]) - w.inner
        flat = np.maximum(qx, qy)
        return flat if w.shape == "square" else np.where((qx > 0) & (qy > 0), np.hypot(qx, qy), flat)

    def _to_section(self, p, signed=False):
        """The distance from p (its frame, the winding's middle at the origin) to the winding's section (0 in it;
        ``signed``: minus the depth below its surface)."""
        w = self.winding
        if w.shape == "circle":
            d = np.hypot(p[:, 0], p[:, 1]) - w.inner
        elif w.shape == "square":
            if w.thickness == 0.0:
                d = _square_line(p[:, 0], p[:, 1], w.inner)
            else:                                      # inside the bore: to the inner square; outside: to the outer one
                m = np.max(np.abs(p[:, :2]), axis=1)
                e = np.hypot(*np.maximum(np.abs(p[:, :2]) - w.inner - w.thickness, 0.0).T)
                d = np.where(e > 0, w.thickness + e, m - w.inner)
        else:
            qx, qy = np.abs(p[:, 0]) - w.inner, np.abs(p[:, 1]) - w.inner
            d = np.where((qx > 0) & (qy > 0), np.hypot(qx, qy), np.maximum(qx, qy))
        across, along = np.maximum(d - w.thickness, -d), np.abs(p[:, 2]) - 0.5 * w.length
        out = np.hypot(np.maximum(across, 0.0), np.maximum(along, 0.0))
        return np.where(out > 0, out, np.maximum(across, along)) if signed else out

    def _own(self, Q):
        p = (Q - self.centre) @ self._F.T
        p[:, 2] -= self.winding.centre
        return p

    def _inside(self, Q):
        p = self._own(Q)
        w = self.winding
        if self.places is not None:
            d = (np.hypot(p[:, 0], p[:, 1]) - w.inner if w.shape == "circle"
                 else _square_line(p[:, 0], p[:, 1], w.inner))
            lim = max(self.wire_radius * (1 - _TINY), _TINY * w.inner)
            return np.min(np.hypot(d[:, None], p[:, 2:3] - self.places), axis=1) < lim
        return self._to_section(p) < _TINY * self._size

    def _skin(self, Q):
        w = self.winding
        if self.places is not None or bool(w.thickness) == bool(w.length):       # turns or a full section: no sheet
            return super()._skin(Q)
        return self._to_section(self._own(Q))

    # ------------------------------------------------------------------------------------------ current elements, state
    def patches(self):
        w = self.winding
        A = self.ampere_turns
        dims = [k for k, on in (("z", w.length > 0), ("t", w.thickness > 0)) if on]
        zs = [0.0] if self.places is None else list(self.places)
        A = A / len(zs)

        def pose(x, dl):
            x = x + np.array([0.0, 0.0, w.centre])
            return self.centre + x @ self._F, dl @ self._F

        def split(U):
            u = {"z": 0.0, "t": 0.0}
            for j, k in enumerate(dims):
                u[k] = U[:, 1 + j]
            return U[:, 0], (u["z"] - 0.5) * w.length if "z" in dims else 0.0, u["t"] * w.thickness

        def arc(U, q, z0):
            s, z, t = split(U)
            f = 0.5 * math.pi * (s + q)
            R = w.inner + t if w.shape == "circle" else t
            c, sn = np.cos(f), np.sin(f)
            ox, oy = (0.0, 0.0) if w.shape == "circle" else np.array(((1, 1), (-1, 1), (-1, -1), (1, -1))[q]) * w.inner
            x = np.stack([ox + R * c, oy + R * sn, np.broadcast_to(z0 + z, s.shape)], -1)
            return pose(x, (0.5 * math.pi * A * R)[..., None] * np.stack([-sn, c, 0 * c], -1)
                        if np.ndim(R) else 0.5 * math.pi * A * R * np.stack([-sn, c, 0 * c], -1))

        def side(U, q, z0):
            s, z, t = split(U)
            off = w.inner + t
            half = off if w.shape == "square" else np.full(np.shape(s), w.inner)
            y = half * (2.0 * s - 1.0)
            c, sn = ((1, 0), (0, 1), (-1, 0), (0, -1))[q]
            off = np.broadcast_to(off, s.shape)
            x = np.stack([c * off - sn * y, sn * off + c * y, np.broadcast_to(z0 + z, s.shape)], -1)
            ell = np.broadcast_to(2.0 * A * half, s.shape)
            return pose(x, ell[:, None] * np.array([-sn, c, 0.0]))

        kinds = {"circle": (arc,), "square": (side,), "wound": (side, arc) if w.thickness > 0 else (side,)}[w.shape]
        return [_Patch(1 + len(dims), lambda U, f=f, q=q, z0=z0: f(U, q, z0))
                for f in kinds for q in range(4) for z0 in zs]

    def _scaled(self, k):
        return Coil(self.winding, k * self.current, self.centre, self.axis, self.side, self.places, self.wire_radius)

    def as_dict(self):
        w = self.winding
        return {"kind": "coil", "winding": {k: getattr(w, k) for k in ("shape", "inner", "thickness", "length", "turns",
                                                                       "centre")},
                "current": self.current, "centre": _list(self.centre), "axis": _list(self.axis),
                "side": None if self.side is None else _list(self.side),
                "places": None if self.places is None else _list(self.places), "wire_radius": self.wire_radius}


def _square_line(x, y, s):
    """The signed distance in the plane from the square line of half-side s (< 0 inside it)."""
    qx, qy = np.abs(x) - s, np.abs(y) - s
    return np.where((qx > 0) | (qy > 0), np.hypot(np.maximum(qx, 0.0), np.maximum(qy, 0.0)), np.maximum(qx, qy))


def _side_and_corner(x, y, z, d, p0, h):
    """B per ampere-turn of one side of a wound layer (x = p₀ + d, |y| < p₀, current along +y) and of the corner after
    it (centre (p₀, p₀), radius d), the layer h long along z (0: one turn)."""
    X0 = p0 + d
    if h:
        u = x - X0
        w0, w1 = z - 0.5 * h, z + 0.5 * h
        v0, v1 = y - p0, y + p0
        ay = np.abs(y)
        bx = _log_term(ay, p0, u * u + w0 * w0) - _log_term(ay, p0, u * u + w1 * w1)
        om = 0.0
        for v, w, s in ((v1, w1, 1.0), (v0, w1, -1.0), (v1, w0, -1.0), (v0, w0, 1.0)):
            t = np.arctan2(v * w * np.sign(u), np.abs(u) * np.sqrt(u * u + v * v + w * w))
            om = om + s * np.where(u == 0, 0.0, t)     # in the sheet's own plane: 0, on it the mean of its sides
        bx, bz = _K / h * bx, -_K / h * om
        by = np.zeros_like(bz)
    else:
        q = np.stack(np.broadcast_arrays(x, y, z, X0)[:3], -1)
        a = np.stack([X0, np.full(X0.shape, -p0), np.zeros(X0.shape)], -1)
        b = np.stack([X0, np.full(X0.shape, p0), np.zeros(X0.shape)], -1)
        v = ind.segment_B(a, b, q)
        bx, by, bz = v[..., 0], v[..., 1], v[..., 2]
    # the corner: Gauss–Legendre in the angle, graded towards the point's own when it is near
    cx, cy = x - p0, y - p0
    f0 = np.clip(np.arctan2(cy, cx), 0.0, 0.5 * math.pi)
    f0 = np.where((cx <= 0) & (cy <= 0), 0.25 * math.pi, f0)
    dz = np.maximum(np.abs(z) - 0.5 * h, 0.0) if h else np.abs(z)
    away = np.sqrt((cx - d * np.cos(f0)) ** 2 + (cy - d * np.sin(f0)) ** 2 + dz ** 2)
    lev = 0 if np.all(away >= d) else int(np.clip(np.ceil(np.log(np.max(d / np.maximum(away, 1e-9 * p0)))
                                                         / math.log(5.0)), 1, 9))
    n = max(1, _CHUNK // (d[0].size * 48 * (lev + 1)))                    # so many points at once: the memory
    part = [_corner(cx[k:k + n], cy[k:k + n], z[k:k + n], d[k:k + n], f0[k:k + n], h, lev)
            for k in range(0, len(d), n)]
    cx, cy, cz = (np.concatenate(v) for v in zip(*part))
    return bx + cx, by + cy, bz + cz


def _corner(cx, cy, z, d, f0, h, lev):
    """B per ampere-turn of the quarter turn of the radius d about the origin, h long along z, at (cx, cy, z): Gauss's
    rule in the angle, for ``lev`` > 0 graded towards f0."""
    if lev == 0:
        g, wg = _unit(14)
        f, wf = 0.5 * math.pi * g, 0.5 * math.pi * wg
        f, wf = np.broadcast_to(f, d.shape + f.shape), wf
    else:
        g, wg = _graded(lev, n=12)
        lo = f0[..., None] * g
        hi = f0[..., None] + (0.5 * math.pi - f0)[..., None] * g
        f = np.concatenate(np.broadcast_arrays(lo, hi), -1)
        wf = np.concatenate(np.broadcast_arrays(f0[..., None] * wg, (0.5 * math.pi - f0)[..., None] * wg), -1)
        f, wf = np.broadcast_to(f, d.shape + f.shape[-1:]), np.broadcast_to(wf, d.shape + f.shape[-1:])
    D, Z = d[..., None], np.broadcast_to(z, d.shape)[..., None]
    c, s = np.cos(f), np.sin(f)
    rx, ry = np.broadcast_to(cx, d.shape)[..., None] - D * c, np.broadcast_to(cy, d.shape)[..., None] - D * s
    rho2 = rx * rx + ry * ry
    lx, ly = -s * D * wf, c * D * wf
    if h:
        w0, w1 = Z - 0.5 * h, Z + 0.5 * h
        R0, R1 = np.sqrt(rho2 + w0 * w0), np.sqrt(rho2 + w1 * w1)
        P, G = (1.0 / R0 - 1.0 / R1) / h, (w1 / R1 - w0 / R0) / (rho2 * h)
    else:
        G = (rho2 + Z * Z) ** -1.5
        P = Z * G
    return _K * np.sum(ly * P, -1), -_K * np.sum(lx * P, -1), _K * np.sum((lx * ry - ly * rx) * G, -1)


class Magnet(Source):
    """A rigid magnet: ``body`` (``induction.Cylinder``, ``induction.Sphere``, ``induction.DiametricCylinder``,
    ``Cuboid``) with its centre at ``centre`` and its magnetisation along ``axis`` (its north pole there).
    ``body_axis``: the geometric axis of a ``DiametricCylinder``, normal to ``axis``. ``side``: the direction of a
    ``Cuboid``'s own x."""

    solid = True

    def __init__(self, body, centre=(0.0, 0.0, 0.0), axis=(0.0, 0.0, 1.0), *, side=None, body_axis=None):
        if not isinstance(body, (ind.Cylinder, ind.Sphere, ind.DiametricCylinder, Cuboid)):
            raise _bad(T("magnetic field: a magnet's body is a Cylinder, a Sphere, a DiametricCylinder or a Cuboid"))
        self.body = body
        self.centre = _vector(T("a centre"), centre)
        self.axis = _vector(T("an axis"), axis, nonzero=True)
        self.side = None if side is None else _vector(T("a side's direction"), side, nonzero=True)
        self.body_axis = None if body_axis is None else _vector(T("a body's axis"), body_axis, nonzero=True)
        if isinstance(body, ind.DiametricCylinder):
            self._F = np.stack(ind._diametric_frame(self.axis, self.body_axis))
        else:
            ind._check_body_axis(body, self.axis, self.body_axis)
            self._F = _frame(self.axis, self.side)
        if isinstance(body, Cuboid):
            self._size = float(np.linalg.norm(body.half))
        elif isinstance(body, ind.Sphere):
            self._size = body.R
        else:
            self._size = math.hypot(body.a, 0.5 * body.h)
        m = self._F[0] if isinstance(body, ind.DiametricCylinder) else self._F[2]
        self.moment = body.moment * m
        self.moment.setflags(write=False)

    def _own(self, Q):
        return (Q - self.centre) @ self._F.T

    def _eval(self, Q):
        p = self._own(Q)
        b = self.body
        if isinstance(b, (Cuboid, ind.DiametricCylinder)):
            v = b.B_local(p)
        else:
            r = np.hypot(p[:, 0], p[:, 1])
            Br, Bz = b.B_rz(r, p[:, 2])
            k = np.where(r > 0, Br / np.where(r > 0, r, 1.0), 0.0)
            v = np.stack([k * p[:, 0], k * p[:, 1], Bz], -1)
        tiny = _TINY * self._size
        if isinstance(b, Cuboid):
            q = np.abs(p) - b.half
            side = np.maximum(q[:, 0], q[:, 1])
            bad = (np.abs(side) < tiny) & (q[:, 2] < tiny)
        elif isinstance(b, ind.Cylinder):
            bad = (np.minimum(np.abs(r - b.a), np.abs(r - b.b) if b.b else np.inf) < tiny) \
                & (np.abs(p[:, 2]) - 0.5 * b.h < tiny)
        else:
            bad = self._gap(p) < tiny                  # a sphere, a diametric cylinder: the whole surface
        return v @ self._F, bad

    def _refusal(self, x):
        return coded(ValueError(T("magnetic field: the point ({x:.6g}, {y:.6g}, {z:.6g}) m lies on a magnet's surface "
                                  "or edge, where B jumps or is infinite", x=float(x[0]), y=float(x[1]),
                                  z=float(x[2]))),
                     "magnetics.on_current")

    def _gap(self, p, signed=False):
        """The distance from p (its frame) to the body's surface; ``signed``: negative inside."""
        b = self.body
        if isinstance(b, ind.Sphere):
            d = np.linalg.norm(p, axis=1) - b.R
            return d if signed else np.abs(d)
        if isinstance(b, Cuboid):
            q = np.abs(p) - b.half
        else:
            r = np.hypot(p[:, 0], p[:, 1])
            q = np.stack([np.maximum(r - b.a, b.b - r) if b.b else r - b.a, np.abs(p[:, 2]) - 0.5 * b.h], -1)
        m = np.max(q, axis=1)
        d = np.where(m > 0, np.linalg.norm(np.maximum(q, 0.0), axis=1), m)
        return d if signed else np.abs(d)

    def _inside(self, Q):
        return self._gap(self._own(Q), signed=True) < -_TINY * self._size

    def _skin(self, Q):
        return self._gap(self._own(Q))

    def H(self, X, singular: str = "refuse"):
        """H (A/m) = B/µ₀ − M inside, B/µ₀ outside."""
        B = self.B(X, singular)
        M = self.moment / self.body.volume
        return B / MU0 - np.where(self.inside(X)[..., None], M, 0.0)

    def patches(self):
        """The surface charges M·n dS (A·m), of both signs."""
        b = self.body
        M = b.Br / MU0

        def pose(x, q):
            return self.centre + x @ self._F, q

        if isinstance(b, Cuboid):
            h = b.half

            def face(U, s):
                x = np.stack([h[0] * (2 * U[:, 0] - 1), h[1] * (2 * U[:, 1] - 1), np.full(len(U), s * h[2])], -1)
                return pose(x, np.full(len(U), s * M * 4 * h[0] * h[1]))
            return [_Patch(2, lambda U, s=s: face(U, s)) for s in (1, -1)]

        def quarter(U, q):
            f = 0.5 * math.pi * (U[:, 0] + q)
            return np.cos(f), np.sin(f)

        if isinstance(b, ind.Cylinder):
            def disc(U, s, q):
                c, sn = quarter(U, q)
                r = b.b + (b.a - b.b) * U[:, 1]
                return pose(np.stack([r * c, r * sn, np.full(len(U), 0.5 * s * b.h)], -1),
                            s * M * 0.5 * math.pi * (b.a - b.b) * r)
            return [_Patch(2, lambda U, s=s, q=q: disc(U, s, q)) for s in (1, -1) for q in range(4)]
        if isinstance(b, ind.Sphere):
            def cap(U, q):
                c, sn = quarter(U, q)
                t, r = -np.cos(math.pi * U[:, 1]), np.sin(math.pi * U[:, 1])
                return pose(b.R * np.stack([r * c, r * sn, t], -1), M * t * r * 0.5 * (math.pi * b.R) ** 2)
            return [_Patch(2, lambda U, q=q: cap(U, q)) for q in range(4)]

        def side(U, q):
            c, sn = quarter(U, q)
            return pose(np.stack([b.a * c, b.a * sn, b.h * (U[:, 1] - 0.5)], -1), M * c * 0.5 * math.pi * b.a * b.h)
        return [_Patch(2, lambda U, q=q: side(U, q)) for q in range(4)]

    def _scaled(self, k):
        b = self.body
        if isinstance(b, Cuboid):
            c = Cuboid(b.size, k * b.Br)
        elif k * b.Br == 0:
            c = _demagnetised(b)
        elif isinstance(b, ind.Sphere):
            c = ind.Sphere(b.R, Br=k * b.Br)
        elif isinstance(b, ind.Cylinder):
            c = ind.Cylinder(b.a, b.h, k * b.Br, b.b)
        else:
            c = ind.DiametricCylinder(b.a, b.h, k * b.Br)
        return Magnet(c, self.centre, self.axis, side=self.side, body_axis=self.body_axis)

    def as_dict(self):
        b = self.body
        if isinstance(b, Cuboid):
            d = {"shape": "cuboid", "size": _list(b.size), "Br": b.Br}
        elif isinstance(b, ind.Sphere):
            d = {"shape": "sphere", "radius": b.R, "moment": b.moment}
        elif isinstance(b, ind.Cylinder):
            d = {"shape": "cylinder", "radius": b.a, "length": b.h, "Br": b.Br, "inner_radius": b.b}
        else:
            d = {"shape": "diametric", "radius": b.a, "length": b.h, "Br": b.Br}
        return {"kind": "magnet", "body": d, "centre": _list(self.centre), "axis": _list(self.axis),
                "side": None if self.side is None else _list(self.side),
                "body_axis": None if self.body_axis is None else _list(self.body_axis)}


def _demagnetised(body):
    """The same body of ``induction`` (whose constructors refuse it) without a magnetisation: a magnet times 0."""
    c = copy.copy(body)
    c.Br = c.K = c.moment = 0.0
    return c


class Dipole(Source):
    """A point dipole of the moment ``moment`` (3 numbers, A·m²) at ``centre``."""

    def __init__(self, moment, centre=(0.0, 0.0, 0.0)):
        self.moment, self.centre = _vector(T("a moment"), moment), _vector(T("a centre"), centre)

    def _eval(self, Q):
        r = Q - self.centre
        s = np.linalg.norm(r, axis=1)[:, None]
        n = r / s
        return _K * (3 * n * (n @ self.moment)[:, None] - self.moment) / s ** 3, s[:, 0] == 0.0

    def _refusal(self, x):
        return coded(ValueError(T("magnetic field: the point ({x:.6g}, {y:.6g}, {z:.6g}) m is the place of a point "
                                  "dipole", x=float(x[0]), y=float(x[1]), z=float(x[2]))), "magnetics.on_current")

    def _scaled(self, k):
        return Dipole(k * self.moment, self.centre)

    def as_dict(self):
        return {"kind": "dipole", "moment": _list(self.moment), "centre": _list(self.centre)}


class Uniform(Source):
    """The same B (T) everywhere: the Earth's field over a bench (``core.em.geomagnetic.lab_vector``)."""

    def __init__(self, B):
        self.vector = _vector(T("a uniform field"), B)

    def _eval(self, Q):
        return np.tile(self.vector, (len(Q), 1)), None

    def _scaled(self, k):
        return Uniform(k * self.vector)

    def as_dict(self):
        return {"kind": "uniform", "B": _list(self.vector)}


class FieldMap(Source):
    """B from a table solved elsewhere: ``table`` (nx, ny, nz, 3) in T at the nodes ``axes`` = (x, y, z) in m,
    increasing, in the map's own frame, which stands at ``centre`` with its axes ``frame`` (rows: the map's x, y, z in
    the laboratory; None: the laboratory's).

    ``symmetry``: {"x": "normal"} says that x = 0 is a mirror plane that B crosses at right angles (between the two
    poles of a magnet: B_x is even in x, B_y and B_z odd); {"y": "tangential"} that B lies in the plane y = 0 (B_y odd,
    the others even). The table then holds only the positive side, from 0 or from half a cell on, and the other side is
    its mirror image.

    ``method``: "linear" (between eight nodes) or "cubic" (a tensor spline through the table: for a table that lies
    wholly in one medium; across an iron face, where B jumps, it would swing). ``scale`` multiplies the table. A point
    outside is refused (``magnetics.outside_map``): the table says nothing there."""

    def __init__(self, axes, table, symmetry=None, method: str = "linear", centre=(0.0, 0.0, 0.0), frame=None,
                 scale: float = 1.0):
        if not isinstance(axes, (tuple, list, np.ndarray)) or len(axes) != 3:
            raise _bad(T("magnetic field: a map needs three axes"))
        ax = [_numbers(a).reshape(-1) for a in axes]
        tab = _numbers(table)
        if any(len(a) < 2 or not np.all(np.isfinite(a)) or np.any(np.diff(a) <= 0) for a in ax):
            raise _bad(T("magnetic field: a map's axes must be increasing, two or more nodes each"))
        if tab.shape != tuple(len(a) for a in ax) + (3,) or not np.all(np.isfinite(tab)):
            raise _bad(T("magnetic field: a map's table must hold three finite numbers for every node"))
        if method not in ("linear", "cubic"):
            raise _bad(T("magnetic field: a map's method is linear or cubic"))
        if method == "cubic" and min(len(a) for a in ax) < 4:
            raise _bad(T("magnetic field: a cubic map needs four nodes along each axis"))
        sym = {} if symmetry is None else symmetry
        if not isinstance(sym, dict) or any(k not in ("x", "y", "z") or v not in ("normal", "tangential")
                                            for k, v in sym.items()):
            raise _bad(T("magnetic field: a mirror plane is normal or tangential, across x, y or z"))
        self.axes, self.table, self.symmetry, self.method = tuple(ax), tab, dict(sym), method
        self.centre = _vector(T("a centre"), centre)
        self.frame = np.eye(3) if frame is None else _numbers(frame)
        if self.frame.shape != (3, 3) or np.max(np.abs(self.frame @ self.frame.T - np.eye(3))) > 1e-9 \
                or np.linalg.det(self.frame) < 0:
            raise _bad(T("magnetic field: a map's frame must be three right-handed orthonormal rows"))
        self.scale = _number(T("a factor"), scale)
        self._signs = []
        work, full = [a.copy() for a in ax], tab
        for k, name in enumerate("xyz"):
            kind = sym.get(name)
            if kind is None:
                self._signs.append(None)
                continue
            first = ax[k][0]
            if first < 0 or first > 0.51 * (ax[k][1] - ax[k][0]) * (1 + 1e-9):
                raise _bad(T("magnetic field: a map with a mirror plane starts on the plane or within half a cell of "
                             "it"))
            s = np.full(3, 1.0 if kind == "tangential" else -1.0)
            s[k] = -s[k]                               # B's component along the plane's normal
            self._signs.append(s)
            m = 3 if method == "cubic" else 1          # mirrored nodes, so that the plane is an inner place
            cut = slice(1, m + 1) if first == 0.0 else slice(0, m)
            work[k] = np.concatenate([-ax[k][cut][::-1], ax[k]])
            image = np.flip(np.take(full, np.arange(*cut.indices(len(ax[k]))), axis=k), axis=k) * s
            full = np.concatenate([image, full], axis=k)
            if first == 0.0:                           # what is odd vanishes on the plane
                at = [slice(None)] * 3
                at[k] = m
                full[tuple(at)] *= s > 0
        self._work, self._full = work, full
        self._spline = None
        if method == "cubic":
            from scipy.interpolate import NdBSpline, make_interp_spline
            c, t = full, []
            for k in range(3):
                b = make_interp_spline(work[k], c, k=3, axis=k)
                c = np.moveaxis(b.c, 0, k)             # the coefficients of this axis come first
                t.append(b.t)
            self._spline = NdBSpline(tuple(t), c, k=3)
        for a in (*ax, tab, full, *work, self.frame):
            a.setflags(write=False)

    @classmethod
    def from_solution(cls, solution, lo, hi, symmetry=None, **kw):
        """The box ``lo`` … ``hi`` (m) of a ``core.em.magnetostatics`` solution: B at the centres
        of the cells whose centres lie in it, and of no other, so that a table of air between iron faces does not reach
        into the iron. The table ends at the outermost of these centres, up to a cell short of the box: B is refused
        beyond (``axes`` says where)."""
        g = solution.grid
        B = solution.cell_B()
        ax, cut = [], []
        for k, c in enumerate((g.xc, g.yc, g.zc)):
            i = np.nonzero((c >= lo[k] - 1e-12) & (c <= hi[k] + 1e-12))[0]
            if len(i) < 2:
                raise _bad(T("magnetic field: the box holds fewer than two cells of the solution along an axis"))
            ax.append(c[i])
            cut.append(slice(i[0], i[-1] + 1))
        return cls(ax, B[tuple(cut)], symmetry, **kw)

    def _own(self, Q):
        return (Q - self.centre) @ self.frame.T

    def _eval(self, Q):
        p = self._own(Q)
        sg = np.ones(p.shape)
        for k, s in enumerate(self._signs):
            if s is not None:
                neg = p[:, k] < 0
                sg[neg] *= s
                p[:, k] = np.abs(p[:, k])
        bad = np.zeros(len(p), bool)
        for k, a in enumerate(self._work):
            tol = 1e-9 * (a[-1] - a[0])                # a place on the edge moved out by round-off is on the edge
            bad |= (p[:, k] < a[0] - tol) | (p[:, k] > a[-1] + tol)
            p[:, k] = np.clip(p[:, k], a[0], a[-1])
        if self._spline is not None:
            v = self._spline(p)
        else:
            j, w = [], []
            for k, a in enumerate(self._work):
                i = np.clip(np.searchsorted(a, p[:, k], side="right") - 1, 0, len(a) - 2)
                u = (p[:, k] - a[i]) / (a[i + 1] - a[i])
                shape = (-1,) + tuple(2 if q == k else 1 for q in range(3))
                j.append(np.stack([i, i + 1], 1).reshape(shape))
                w.append(np.stack([1.0 - u, u], 1).reshape(shape))
            v = np.einsum("nijk,nijkc->nc", w[0] * w[1] * w[2], self._full[tuple(j)])
        return self.scale * ((v * sg) @ self.frame), bad

    def _refusal(self, x):
        return coded(ValueError(T("magnetic field: the point ({x:.6g}, {y:.6g}, {z:.6g}) m lies outside the solved "
                                  "table", x=float(x[0]), y=float(x[1]), z=float(x[2]))), "magnetics.outside_map")

    def _scaled(self, k):
        return FieldMap(self.axes, self.table, self.symmetry, self.method, self.centre, self.frame, k * self.scale)

    def as_dict(self):
        return {"kind": "map", "axes": [_list(a) for a in self.axes], "table": _list(self.table),
                "symmetry": dict(self.symmetry), "method": self.method, "centre": _list(self.centre),
                "frame": _list(self.frame), "scale": self.scale}


class Field(Source):
    """The superposition of ``sources`` (a ``Field`` among them is taken apart). A source is anything with ``B(X,
    singular)``; ``inside`` and ``skin`` are used where it has them."""

    def __init__(self, sources):
        self.sources = []
        for s in sources if isinstance(sources, (tuple, list)) else [sources]:
            self.sources += s.sources if isinstance(s, Field) else [_is_field(s)]

    def B(self, X, singular: str = "refuse"):
        out = None
        for s in self.sources:
            b = s.B(X, singular)
            out = b if out is None else out + b
        return np.zeros(_points(X)[1]) if out is None else out

    def _inside(self, Q):
        out = np.zeros(len(Q), bool)
        for s in self.sources:
            if hasattr(s, "inside"):
                out |= s.inside(Q)
        return out

    def _skin(self, Q):
        out = np.full(len(Q), np.inf)
        for s in self.sources:
            if hasattr(s, "skin"):
                out = np.minimum(out, s.skin(Q))
        return out

    def _scaled(self, k):
        return Field([k * s for s in self.sources])

    def as_dict(self):
        return {"kind": "field", "sources": [s.as_dict() for s in self.sources]}


def source(d: dict) -> Source:
    """The source that ``as_dict()`` described (also after JSON): the same numbers, so the same B to the bit. A
    description with a field missing, unknown or of the wrong kind is refused."""
    d = dict(d) if isinstance(d, dict) else {}
    kind = d.pop("kind", None)
    try:
        return _restored(kind, d)
    except (KeyError, TypeError, ValueError, AttributeError) as e:
        if code_of(e):
            raise
        raise _bad(T("magnetic field: the description of a stored source has a field that is missing, unknown or not "
                     "what it should be")) from e


def _restored(kind, d):
    if kind == "filament":
        return Filament(**d)
    if kind == "coil":
        return Coil(ind.Winding(**d.pop("winding")), **d)
    if kind == "magnet":
        b = dict(d.pop("body"))
        make = {"cuboid": Cuboid, "sphere": ind.Sphere, "cylinder": ind.Cylinder,
                "diametric": ind.DiametricCylinder}.get(b.pop("shape", None))
        strength = "moment" if make is ind.Sphere else "Br"
        if make in (ind.Sphere, ind.Cylinder, ind.DiametricCylinder) and b.get(strength) == 0:
            return Magnet(_demagnetised(make(**{**b, strength: 1.0})), **d)
        if make is not None:
            return Magnet(make(**b), **d)
    if kind == "dipole":
        return Dipole(**d)
    if kind == "uniform":
        return Uniform(**d)
    if kind == "map":
        return FieldMap(**d)
    if kind == "field":
        return Field([source(s) for s in d["sources"]])
    if kind == "near":
        return Near(**d)
    raise _bad(T("magnetic field: an unknown kind of source"))


# ======================================================================================================================
# a ball free of currents: zonal harmonics
# ======================================================================================================================

class Near(Source):
    """The field in a ball without currents, on the axis of circular sources, as the gradient of zonal harmonics: about
    ``centre`` with the axis ``axis``

        B_z = Σ a_n (s/R)ⁿ P_n(cos θ),   B_ρ = −Σ a_n/(n + 1) (s/R)ⁿ sin θ P′_n(cos θ),   s ≤ R = ``radius``,

    plus the uniform field ``uniform``. Made by ``near``. Every partial sum is divergence-free and curl-free, so what a
    caller conserves in the exact field it conserves here. One point costs a few µs (two products of a matrix with the
    powers of ρ² and z), many points the same work in one product."""

    def __init__(self, centre, axis, radius, coefficients, uniform=(0.0, 0.0, 0.0)):
        self.centre, self.axis = _vector(T("a centre"), centre), _vector(T("an axis"), axis, nonzero=True)
        self.radius = _number(T("the ball's radius"), radius, positive=True)
        self.coefficients = _numbers(coefficients).reshape(-1)
        if not len(self.coefficients) or not np.all(np.isfinite(self.coefficients)):
            raise _bad(T("magnetic field: a series needs one or more finite coefficients"))
        self.uniform = _vector(T("a uniform field"), uniform)
        a = self.coefficients
        N = len(a)
        # s^n P_n = Σ_j c(n, j) z^{n−2j} ρ^{2j}, c = (−1)^j n!/(4^j j!² (n − 2j)!); B_ρ/ρ from the ρ-derivative of
        # s^{n+1} P_{n+1}/(n + 1)
        J = N // 2 + 1
        Mz, Mr = np.zeros((J, N + 1)), np.zeros((J, N + 1))
        for n in range(N + 1):
            c = 1.0
            for j in range(n // 2 + 1):
                if n < N:
                    Mz[j, n - 2 * j] += a[n] * c
                if n > 0 and j > 0:
                    Mr[j - 1, n - 2 * j] += a[n - 1] / n * 2 * j * c
                c *= -(n - 2 * j) * (n - 2 * j - 1) / (4.0 * (j + 1) ** 2)
        self._M = np.concatenate([Mr, Mz])
        self._J, self._j, self._k = J, np.arange(float(J)), np.arange(N + 1.0)
        self._e = tuple(float(v) for v in self.axis / np.linalg.norm(self.axis))
        self._c = tuple(float(v) for v in self.centre)
        self._u = tuple(float(v) for v in self.uniform)

    def B(self, X, singular: str = "refuse"):
        """B (T) at X (..., 3) m; outside the ball refused (``magnetics.outside_map``) or NaN."""
        X = X if type(X) is np.ndarray and X.dtype == float else _numbers(X)
        if X.shape != (3,):
            return super().B(X, singular)
        px, py, pz = X.tolist()
        (ex, ey, ez), (cx, cy, cz), R = self._e, self._c, self.radius
        px, py, pz = (px - cx) / R, (py - cy) / R, (pz - cz) / R
        s2 = px * px + py * py + pz * pz
        if not s2 <= 1.0 + 1e-12:
            return super().B(X, singular)
        z = px * ex + py * ey + pz * ez
        qx, qy, qz = px - z * ex, py - z * ey, pz - z * ez
        v = self._M @ np.power(z, self._k)
        r = np.power(qx * qx + qy * qy + qz * qz, self._j)
        J = self._J
        br, bz = float(r @ v[:J]), float(r @ v[J:])
        ux, uy, uz = self._u
        return np.array([br * qx + bz * ex + ux, br * qy + bz * ey + uy, br * qz + bz * ez + uz])

    def _eval(self, Q):
        e = np.array(self._e)
        p = (Q - self.centre) / self.radius
        z = p @ e
        q = p - z[:, None] * e
        out = np.empty(Q.shape)
        for i in range(0, len(Q), 20000):
            s = slice(i, i + 20000)
            v = np.power(z[s, None], self._k) @ self._M.T
            r = np.power(np.sum(q[s] ** 2, -1)[:, None], self._j)
            out[s] = np.sum(r * v[:, :self._J], -1)[:, None] * q[s] + np.sum(r * v[:, self._J:], -1)[:, None] * e
        return out + self.uniform, np.sum(p * p, -1) > 1.0 + 1e-12

    def _refusal(self, x):
        return coded(ValueError(T("magnetic field: the point ({x:.6g}, {y:.6g}, {z:.6g}) m lies outside the ball "
                                  "of the series", x=float(x[0]), y=float(x[1]), z=float(x[2]))),
                     "magnetics.outside_map")

    def _scaled(self, k):
        return Near(self.centre, self.axis, self.radius, k * self.coefficients, k * self.uniform)

    def as_dict(self):
        return {"kind": "near", "centre": _list(self.centre), "axis": _list(self.axis), "radius": self.radius,
                "coefficients": _list(self.coefficients), "uniform": _list(self.uniform)}


def near(field, centre, radius: float, rtol: float = 1e-13) -> Near:
    """``field`` in the ball of ``radius`` round ``centre`` as a ``Near`` source: circular coils and axially magnetised
    cylinders whose common axis passes through ``centre``, and uniform fields. The series goes on until its terms fall
    below ``rtol`` of the largest on the ball's surface. Refused: another source, an axis that misses the centre, a ball
    larger than 0.7 of the distance from its centre to the nearest conductor (there the series converges slowly or not
    at all)."""
    c, R = _vector(T("a centre"), centre), _number(T("the ball's radius"), radius, positive=True)
    _tolerance(rtol)
    parts = field.sources if isinstance(field, Field) else [field]
    uniform, axis, rings = np.zeros(3), None, []
    for s in parts:
        if isinstance(s, Uniform):
            uniform = uniform + s.vector
            continue
        body = getattr(s, "body", None)
        round_ = (isinstance(s, Coil) and s.winding.shape == "circle") or isinstance(body, ind.Cylinder)
        if not round_:
            raise _bad(T("magnetic field: the series is for circular coils, axially magnetised cylinders and uniform "
                         "fields"))
        e = s._F[2]
        axis = e if axis is None else axis
        off = s.centre - c
        if np.linalg.norm(np.cross(axis, e)) > 1e-9 or np.linalg.norm(off - (off @ axis) * axis) > 1e-9 * s._size:
            raise _bad(T("magnetic field: the series needs one common axis through the ball's centre"))
        g, z0 = float(np.sign(e @ axis)), float(off @ axis)
        if isinstance(s, Coil):
            w = s.winding
            z0 += g * w.centre
            boxes = ([(w.inner, w.thickness, z0, w.length, g * s.ampere_turns)] if s.places is None else
                     [(w.inner, 0.0, z0 + g * z, 0.0, g * s.current) for z in s.places])
        else:
            boxes = [(a, 0.0, z0, body.h, g * K * body.h) for a, K in body.sheets()]
        rings += boxes
    if not rings:
        return Near(c, (0.0, 0.0, 1.0), R, [0.0], uniform)
    x, w = _unit(24)
    close = min(math.hypot(a, max(abs(z0) - 0.5 * h, 0.0)) for a, t, z0, h, i in rings)
    if not R <= 0.7 * close:
        raise _bad(T("magnetic field: the ball's radius {radius:.4g} m must not exceed 0.7 of the distance "
                     "{distance:.4g} m from its centre to the nearest conductor", radius=R, distance=close),
                   radius=R, distance=close)
    n_max = 90
    a = np.zeros(n_max)
    for a0, t, z0, h, amp in rings:                    # panels no longer than a quarter of the distance to the ring
        def nodes(lo, length):
            if length == 0:
                return np.array([lo]), np.ones(1)
            e = np.linspace(0.0, 1.0, math.ceil(length / (0.25 * close)) + 1)
            return (np.concatenate([lo + length * (p + (q - p) * x) for p, q in zip(e[:-1], e[1:])]),
                    np.concatenate([(q - p) * w for p, q in zip(e[:-1], e[1:])]))
        (rr, wr), (zz, wz) = nodes(a0, t), nodes(z0 - 0.5 * h, h)
        r_, z_ = np.meshgrid(rr, zz, indexing="ij")
        q = np.hypot(r_, z_)                           # ρ₀, from the ball's centre to each loop
        f = 0.5 * MU0 * amp * np.outer(wr, wz) * (r_ / q) ** 2 / q
        x_, t_ = z_ / q, R / q                         # cos α and R/ρ₀
        g0, g1 = np.zeros_like(q), np.ones_like(q)     # C_n^{3/2}(cos α) (R/ρ₀)ⁿ
        for n in range(n_max):
            a[n] += np.sum(f * g1)
            g0, g1 = g1, ((2 * n + 3) * x_ * t_ * g1 - (n + 2) * t_ * t_ * g0) / (n + 1)
    big = np.nonzero(~(np.abs(a) <= rtol * np.max(np.abs(a))))[0]
    return Near(c, axis, R, a[:big[-1] + 1] if len(big) else [0.0], uniform)       # no current: only the uniform part


# ======================================================================================================================
# forces
# ======================================================================================================================

class _Patch:
    """A piece of a body for quadrature: ``f(U)``, U (N, dim) in the unit cube, gives the places (N, 3) and there the
    current element (N, 3) A·m or the charge (N,) A·m, per unit of the cube."""

    def __init__(self, dim, f):
        self.dim, self.f = dim, f


@dataclass(frozen=True)
class Load:
    """The force ``F`` (N) on a body and its torque ``T`` (N·m) about the point asked, with the quadrature's own
    estimate ``error`` (N) of F; unpacks as ``F, T = …``. From ``force_on_current`` with ``density``: the places ``X``
    (n, 3) at the arc lengths ``s`` (m) and the force per length ``f`` (n, 3) N/m there."""
    F: np.ndarray
    T: np.ndarray
    error: float
    s: np.ndarray | None = _dc_field(default=None)
    X: np.ndarray | None = _dc_field(default=None)
    f: np.ndarray | None = _dc_field(default=None)

    def __iter__(self):
        return iter((self.F, self.T))


_ORDER = {1: 12, 2: 8, 3: 5}
_MAX_EVALUATIONS = 6_000_000


def _tolerance(rtol):
    if not (isinstance(rtol, (int, float)) and 1e-13 <= rtol < 1):
        raise _bad(T("magnetic field: the relative tolerance must lie between 1e-13 and 1"))


def _load(patches, field, about, rtol, check=None):
    """Σ over the patches of ∫ w × B (or q B) and of its moment about ``about``: boxes halved along the direction that
    changes their integral most, until no box changes by more than ``rtol``/20 of the sum of the moduli."""
    _tolerance(rtol)
    _is_field(field)
    done, err, used = np.zeros(6), np.zeros(6), 0
    scale = np.zeros(2)
    work = [(p, np.zeros((1, p.dim)), np.ones((1, p.dim)), None) for p in patches]

    def values(p, lo, le):
        """The integrals (n, 6) over the boxes, and Σ of the integrand's moduli."""
        nonlocal used
        n = _ORDER[p.dim]
        x, w = _unit(n)
        G = np.stack([g.ravel() for g in np.meshgrid(*([x] * p.dim), indexing="ij")], -1)
        W = np.prod(np.stack([g.ravel() for g in np.meshgrid(*([w] * p.dim), indexing="ij")], -1), -1)
        U = (lo[:, None, :] + le[:, None, :] * G).reshape(-1, p.dim)
        used += len(U)
        X, q = p.f(U)
        if check is not None:
            check(X)
        b = _beside(field, X)
        f = q[:, None] * b if q.ndim == 1 else ind._cross(q, b)
        m = ind._cross(X - about, f)
        v = np.concatenate([f, m], -1).reshape(len(lo), len(W), 6)
        vol = np.prod(le, -1)[:, None]
        mod = np.stack([np.linalg.norm(v[..., :3], axis=-1), np.linalg.norm(v[..., 3:], axis=-1)], -1)
        return np.einsum("bne,n->be", v, W) * vol, np.sum(np.einsum("bne,n->be", mod, W) * vol, 0)

    first = True
    while work:
        nxt = []
        if first:
            work = [(p, lo, le, values(p, lo, le)) for p, lo, le, _ in work]
            scale = sum(v[1] for *_, v in work)
            work = [(p, lo, le, v[0]) for p, lo, le, v in work]
            first = False
            if not scale[0] > 0:
                break
        lim = 0.05 * rtol * np.repeat(np.maximum(scale, 1e-300), 3)
        for p, lo, le, I in work:
            halves, change = [], []
            for k in range(p.dim):
                l2 = le.copy()
                l2[:, k] *= 0.5
                h2 = lo.copy()
                h2[:, k] += l2[:, k]
                a, _ = values(p, lo, l2)
                b, _ = values(p, h2, l2)
                halves.append((lo, h2, l2, a, b))
                change.append(np.abs(a + b - I))
            rel = np.max(np.array(change) / lim, axis=-1)          # (dim, boxes)
            k = np.argmax(rel, axis=0)
            ok = rel[k, np.arange(len(k))] <= 1.0
            for j in range(p.dim):
                a0, b0, l2, a, b = halves[j]
                sel = ok & (k == j)
                done += np.sum(a[sel] + b[sel], 0)
                err += np.sum(change[j][sel], 0)
                sel = ~ok & (k == j)
                if sel.any():
                    nxt.append((p, np.concatenate([a0[sel], b0[sel]]), np.concatenate([l2[sel], l2[sel]]),
                                np.concatenate([a[sel], b[sel]])))
        work = nxt
        if used > _MAX_EVALUATIONS:
            raise coded(RuntimeError(T("magnetic field: the force's integral does not settle to the relative tolerance "
                                       "{rtol:.1g} (a body touches a source's edge)", rtol=float(rtol))),
                        "magnetics.no_convergence")
    return Load(done[:3], done[3:], float(np.linalg.norm(err[:3])))


def _flat(field):
    """The single sources of a field."""
    return getattr(field, "sources", [field])


_AROUND = np.array([v for v in itertools.product((-1.0, 0.0, 1.0), repeat=3) if any(v)])
_AROUND /= np.linalg.norm(_AROUND, axis=1)[:, None]


def _beside(field, X):
    """B at the nodes X of a body that may touch a source: a node on the source's surface or edge (nearer than 10⁻⁹ of
    its size, where it has no value) takes the value 4·10⁻⁹ of the size off it, outside the source."""
    b = field.B(X, "nan")
    bad = ~np.all(np.isfinite(b), axis=1)
    if not bad.any():
        return b
    parts = _flat(field)
    size = max([getattr(s, "_size", 0.0) for s in parts])
    best = np.full(int(bad.sum()), -np.inf)
    v = np.full((len(best), 3), np.nan)
    for e in _AROUND:
        Y = X[bad] + 4 * _TINY * size * e
        c = field.B(Y, "nan")
        gap = np.min([s.skin(Y) if hasattr(s, "skin") else np.full(len(Y), np.inf) for s in parts], axis=0)
        ok = np.all(np.isfinite(c), axis=1) & (gap > best)
        for s in parts:
            if getattr(s, "solid", False):
                ok &= ~s.inside(Y)
        v[ok], best[ok] = c[ok], gap[ok]
    lost = ~np.all(np.isfinite(v), axis=1)
    if lost.any():
        field.B(X[bad][lost])                          # its own refusal
        raise _overlap(X[bad][lost][0])
    b[bad] = v
    return b


def _apart(body, field):
    """Refuses a body that overlaps a source of the field (``_meet``)."""
    for s in _flat(field):
        x = _meet(body, s)
        if x is not None:
            solid = getattr(s, "solid", False) or getattr(body, "solid", False)
            raise _overlap(x) if solid else getattr(s, "_refusal", Source()._refusal)(x)


def _clear(field):
    """A check of a wire's or a winding's nodes: refuses one inside a magnet or in another conductor (a source of a kind
    that ``_meet`` does not know is looked at here only)."""
    parts = [s for s in _flat(field) if hasattr(s, "inside")]

    def check(X):
        for s in parts:
            hit = s.inside(X)
            if hit.any():
                x = X[hit][0]
                raise _overlap(x) if getattr(s, "solid", False) else getattr(s, "_refusal", Source()._refusal)(x)
    return check


def _overlap(x):
    return coded(ValueError(T("magnetic field: the body overlaps a source of the field near ({x:.6g}, {y:.6g}, "
                              "{z:.6g}) m: its force is defined in the others' field only", x=float(x[0]),
                              y=float(x[1]), z=float(x[2]))), "magnetics.inside_magnet")


def _about(about, default):
    return default if about is None else _vector(T("the point of the torque"), about)


def force_on_current(path: Filament, field, about=None, *, density: int = 0, rtol: float = 1e-10) -> Load:
    """The force on the wire ``path`` (``Filament``) with its current in ``field`` (without the wire's own): F = I∫dl ×
    B and the torque about ``about`` (None: the origin). ``density`` = n > 0: also the force per length I û × B (N/m) at
    n places evenly spread along the wire (arrows of a drawing, the load of an elastic wire).

    Refused: a wire that runs through a magnet (``magnetics.inside_magnet``) or through another conductor
    (``magnetics.on_current``), both wires' radii counted; wires that are joined at their ends may overlap there. A wire
    without a radius may cross a layer of current without thickness: it passes between the turns."""
    if not isinstance(path, Filament):
        raise _bad(T("magnetic field: the force on a current needs a Filament"))
    _apart(path, _is_field(field))
    out = _load(path.patches(), field, _about(about, np.zeros(3)), rtol, _clear(field))
    if density:
        n = int(density)
        s = (np.arange(n) + 0.5) * path.length / n
        end = np.cumsum(path._ell)
        k = np.minimum(np.searchsorted(end, s, side="right"), len(end) - 1)
        u = path._d[k] / path._ell[k][:, None]
        X = path._a[k] + (s - (end - path._ell)[k])[:, None] * u
        out = Load(out.F, out.T, out.error, s, X, path.current * ind._cross(u, _beside(field, X)))
    return out


def force_on_coil(coil: Coil, field, about=None, rtol: float = 1e-9) -> Load:
    """The force on ``coil`` with its current in ``field`` (without the coil's own), ∫J × B over its winding, and the
    torque about ``about`` (None: the coil's centre). A magnet may stand in the bore, not in the copper nor across a
    thin layer (``magnetics.inside_magnet``); another conductor in the copper is refused too
    (``magnetics.on_current``)."""
    if not isinstance(coil, Coil):
        raise _bad(T("magnetic field: the force on a coil needs a Coil"))
    _apart(coil, _is_field(field))
    return _load(coil.patches(), field, _about(about, coil.centre), rtol, _clear(field))


def force_on_magnet(magnet: Magnet, field, about=None, rtol: float = 1e-9) -> Load:
    """The force on a rigid ``magnet`` in ``field`` (without the magnet's own), ∮(M·n)B dS over its surface, and the
    torque about ``about`` (None: the magnet's centre). Equal to ∫(M·∇)B dV and to the force on its surface current
    while no current or magnetisation of another body lies inside it: an overlap is refused
    (``magnetics.inside_magnet``), a touch is not."""
    if not isinstance(magnet, Magnet):
        raise _bad(T("magnetic field: the force on a magnet needs a Magnet"))
    _apart(magnet, _is_field(field))
    return _load(magnet.patches(), field, _about(about, magnet.centre), rtol)


# --------------------------------------------------------------------------------------------- do two bodies overlap?

class _Convex:
    """A convex body: ``to(x)`` the nearest point of it, ``far(g)`` the largest x·g over it. ``dims``: a box's
    half-sides, a ball's radius, a rod's radius and half-length; ``rim``: what a box is wider all round across its z,
    its edges along z rounded (LD's «wound» turns)."""

    def __init__(self, kind, centre, F, dims, rim=0.0):
        self.kind, self.c, self.F, self.d, self.rim = kind, centre, F, dims, rim
        self.r = float(np.linalg.norm(dims)) + rim

    def to(self, x):
        p = self.F @ (x - self.c)
        if self.kind == "box":
            q = np.clip(p, -self.d, self.d)
            if self.rim:
                e = p[:2] - q[:2]
                n = math.hypot(*e)
                q[:2] += e if n <= self.rim else e * (self.rim / n)
        elif self.kind == "ball":
            n = np.linalg.norm(p)
            q = p if n <= self.d[0] else p * (self.d[0] / n)
        else:
            r = math.hypot(p[0], p[1])
            k = 1.0 if r <= self.d[0] else self.d[0] / r
            q = np.array([k * p[0], k * p[1], min(max(p[2], -self.d[1]), self.d[1])])
        return self.c + q @ self.F

    def far(self, g):
        p = self.F @ g
        if self.kind == "box":
            v = np.abs(p) @ self.d + self.rim * math.hypot(p[0], p[1])
        elif self.kind == "ball":
            v = self.d[0] * np.linalg.norm(p)
        else:
            v = self.d[0] * math.hypot(p[0], p[1]) + abs(p[2]) * self.d[1]
        return self.c @ g + v


def _hull(m: Magnet):
    """The magnet's hull, shrunk by 10⁻⁶ of its size."""
    b, k = m.body, 1 - 1e-6
    if isinstance(b, Cuboid):
        return _Convex("box", m.centre, m._F, k * b.half)
    if isinstance(b, ind.Sphere):
        return _Convex("ball", m.centre, m._F, np.array([k * b.R]))
    return _Convex("rod", m.centre, m._F, np.array([k * b.a, k * 0.5 * b.h]))


def _common(A, B, rounds=5000):
    """A point of both convex bodies, or None: projections onto one body and the other in turn, ended by a separating
    plane. On their own they creep where the surfaces cross at a small angle, so every second step goes on to the edge
    in which the two tangent planes meet: it comes no farther from any common point. An overlap shallower than about
    10⁻⁵ of the bodies' size can still pass for a touch."""
    if np.linalg.norm(A.c - B.c) >= A.r + B.r:
        return None
    x = np.array(B.c)
    for k in range(rounds):
        y = A.to(x)
        z = B.to(y)
        g = z - y
        if np.linalg.norm(g) <= 1e-13 * (A.r + B.r):
            return z
        if A.far(g) < -B.far(-g):
            return None
        a, b = x - y, y - z                            # A lies beyond the plane through y, B beyond the one through z
        aa, ab, bb = a @ a, a @ b, b @ b
        det = aa * bb - ab * ab
        if k % 2 and k < 400 and det > 1e-12 * aa * bb:
            s, t = (aa * bb - ab * (ab + bb)) / det, aa * bb / det
            z = B.to(x - s * a - t * b if s >= 0 else x - (ab + bb) / bb * b)
        x = z
    return None


def _meet(a, b):
    """A place where the bodies a and b (sources) overlap, or None. How closely it looks, in shares of a body's size:

    - a wire, or a turn without a section, against anything: 10⁻⁵ (``_run``), against another wire exactly (``_wires``);
    - a winding against a convex magnet: 10⁻⁵ (``_in_section``); two convex magnets: 10⁻⁵ (``_common``);
    - a ring magnet against a magnet or a winding, and two windings: at some 10⁴ places all over each (``_outline``), so
      that an overlap narrower than a hundredth of the bodies can pass."""
    a, b = getattr(a, "_shell", a), getattr(b, "_shell", b)     # a magnet of another module: its rigid outline
    for p, q in ((a, b), (b, a)):
        if isinstance(p, Magnet) and isinstance(q, Dipole):
            return q.centre if p._inside(q.centre[None])[0] else None
    wires = [isinstance(s, Filament) or (isinstance(s, Coil) and s._bare()) for s in (a, b)]
    if isinstance(a, Filament) and isinstance(b, Filament):
        return _wires(a, b)
    if any(wires):
        a, b = (a, b) if wires[0] else (b, a)
        known = isinstance(b, (Filament, Coil)) or (getattr(b, "solid", False) and hasattr(b, "_size"))
        return _run(a, b) if known else None
    if isinstance(a, Magnet) and isinstance(b, Magnet):
        x = _common(_hull(a), _hull(b))
        if x is None or not (_hollow(a) or _hollow(b)):
            return x
    elif isinstance(a, Magnet) and isinstance(b, Coil):
        return _in_section(a, b)
    elif isinstance(a, Coil) and isinstance(b, Magnet):
        return _in_section(b, a)
    elif not (isinstance(a, Coil) and isinstance(b, Coil)):
        return None
    for p, q in ((a, b), (b, a)):
        X = _outline(p)
        hit = q._inside(X)
        if hit.any():
            return X[hit][0]
    return None


def _hollow(m):
    return getattr(m.body, "b", 0.0) > 0


def _pieces(s):
    """A wire or a coil's bare turns as pieces of a line: (the number, their lengths, the places at the shares t (n,) of
    the pieces i (n,), the wire's radius)."""
    if isinstance(s, Filament):
        return len(s._a), s._ell, lambda i, t: s._a[i] + t[:, None] * s._d[i], s.radius
    w = s.winding
    z = np.zeros(1) if s.places is None else s.places
    r = w.inner

    def at(i, t):
        q, z0 = i % 4, z[i // 4] + w.centre
        c, sn = np.array([1, 0, -1, 0])[q], np.array([0, 1, 0, -1])[q]                   # the quarter's turn
        f = 0.5 * math.pi * t
        x, y = (r * np.cos(f), r * np.sin(f)) if w.shape == "circle" else (r, r * (2 * t - 1))
        return s.centre + np.stack([c * x - sn * y, sn * x + c * y, z0], -1) @ s._F
    n = 4 * len(z)
    return n, np.full(n, 0.5 * math.pi * r if w.shape == "circle" else 2 * r), at, s.wire_radius


def _run(wire, s):
    """A place where the ``wire`` (a filament or a coil's bare turns, with its radius) runs into the magnet, the winding
    or the wire ``s``, or None. The distance to s, taken negative inside it, changes along a line no faster than the
    way: a piece whose middle is farther off than half the piece is clear of s, the others are halved. A touch, and an
    overlap shallower than 10⁻⁵ of s, passes."""
    if isinstance(s, Filament):
        wire, s = s, wire
    n, ell, at, radius = _pieces(wire)
    size = s._size
    level = radius - 1e-5 * size
    if isinstance(s, Coil):
        if s._bare() and not s.wire_radius:            # a line without a thickness: the two overlap where they cross
            level = max(level, 4 * _TINY * size)

        def gap(X):
            p = s._own(X)
            if not s._bare():
                return s._to_section(p, signed=True)
            z = np.zeros(1) if s.places is None else s.places
            d = s._offset(p) if s.winding.shape == "circle" else _square_line(p[:, 0], p[:, 1], s.winding.inner)
            m = max(1, _CHUNK // len(z))
            return np.concatenate([np.min(np.hypot(d[k:k + m, None], p[k:k + m, 2:3] - z), axis=1)
                                   for k in range(0, len(p), m)]) - s.wire_radius
    else:
        def gap(X):
            return np.where(s.inside(X), -1.0, 1.0) * s.skin(X)
    i, t, h = np.arange(n), np.full(n, 0.5), 0.5
    while 0 < len(i) <= 300_000:                       # so many pieces along a surface: a touch
        X = at(i, t)
        g = gap(X)
        if np.min(g) < level:
            return X[np.argmin(g)]
        keep = g - h * ell[i] < level
        h *= 0.5
        i, t = np.repeat(i[keep], 2), (t[keep][:, None] + [-h, h]).ravel()
    return None


def _wires(a: Filament, b: Filament):
    """A place where two wires are nearer to each other than their radii together allow (without radii: where they
    cross), or None. Wires joined at their ends, two parts of one circuit, may overlap within four such distances of
    the joint."""
    reach = (a.radius + b.radius) * (1 - 1e-6) or max(a._near, b._near)
    joints = [p for p in a.points[[0, -1]] for q in b.points[[0, -1]]
              if not (a.closed or b.closed) and np.linalg.norm(p - q) <= _TINY * (a.length + b.length)]
    step = max(1, _CHUNK // (4 * len(b._a)))
    for k in range(0, len(a._a), step):
        p, u, l2 = a._a[k:k + step, None], a._d[k:k + step, None], a._ell[k:k + step, None] ** 2
        q, v, m2 = b._a, b._d, b._ell ** 2
        r, uv = p - q, np.sum(u * v, -1)
        ur, vr = np.sum(u * r, -1), np.sum(v * r, -1)
        with np.errstate(divide="ignore", invalid="ignore"):
            t = (uv * vr - m2 * ur) / (l2 * m2 - uv * uv)              # where the two whole lines are nearest
        t = np.where((t > 0) & (t < 1), t, 0.0)
        ends = [(t, (vr + t * uv) / m2), (np.zeros(t.shape), vr / m2), (np.ones(t.shape), (vr + uv) / m2),
                (-ur / l2, np.zeros(t.shape)), ((uv - ur) / l2, np.ones(t.shape))]
        for t, w in ends:                                              # there, or where a segment ends
            x = p + np.clip(t, 0.0, 1.0)[..., None] * u
            y = q + np.clip(w, 0.0, 1.0)[..., None] * v
            hit = np.linalg.norm(x - y, axis=-1) < reach
            for c in joints:
                hit &= np.linalg.norm(x - c, axis=-1) > 4 * reach
            if hit.any():
                return x[hit][0]
    return None


def _in_section(m: Magnet, s):
    """A place where the magnet m overlaps the section of the winding s (with a length, a thickness or both), or None.
    Within the winding's length the magnet's hull is convex, and so is ``_offset``: the hull holds a place of the
    section if and only if the offset falls below the outermost turn's somewhere in it (the hull meets the full body
    that the turns enclose) and rises above the innermost's elsewhere (at a corner of the hull, or where an edge of it
    leaves the winding's length). In a ring magnet, which is not convex, the same is asked of straight lines in its
    matter, and whether it holds one of the winding's places."""
    w, half, eps = s.winding, 0.5 * s.winding.length, 1e-6 * m._size
    if isinstance(m.body, ind.Sphere):                 # the widest circle within the winding's length
        c = s._own(m.centre[None])[0]
        z = min(max(c[2], -half), half)
        r2 = m.body.R ** 2 - (z - c[2]) ** 2
        f = 2 * math.pi * np.arange(720 if r2 > 0 else 0) / 720
        r = math.sqrt(max(r2, 0.0))
        P = np.stack([c[0] + r * np.cos(f), c[1] + r * np.sin(f), np.full(len(f), z)], -1)
    else:
        P = _within(s, _edges(m)).reshape(-1, 3)
    if not len(P) or not np.max(s._offset(P)) > eps:
        return None
    middle = s.centre + w.centre * s._F[2]
    if w.shape == "circle":
        full = _Convex("rod", middle, s._F, np.array([w.inner + w.thickness, half]))
    else:
        p, rim = (w.inner + w.thickness, 0.0) if w.shape == "square" else (w.inner, w.thickness)
        full = _Convex("box", middle, s._F, np.array([p, p, half]), rim)
    x = _common(_hull(m), full)
    if x is None:
        return None

    def reached(x, y):
        """Between two places of the magnet, x short of the outermost turn and y beyond the innermost: one at a turn."""
        if s._offset(x) >= 0:
            return middle + x @ s._F
        lo, hi = 0.0, 1.0
        for _ in range(50):
            mid = 0.5 * (lo + hi)
            lo, hi = (mid, hi) if s._offset(x + mid * (y - x)) < 0 else (lo, mid)
        return middle + (x + hi * (y - x)) @ s._F

    if _hollow(m):
        L = _within(s, _spokes(m))
        o = s._offset(L)
        hit = (np.min(o, axis=1) < w.thickness - eps) & (np.max(o, axis=1) > eps)
        if hit.any():
            return reached(*L[hit][0][np.argsort(o[hit][0])])
        X = _outline(s)
        hit = m._inside(X)
        return X[hit][0] if hit.any() else None
    return reached(s._own(x[None])[0], P[np.argmax(s._offset(P))])


def _within(s, E):
    """The parts of the segments E (n, 2, 3) within the winding's length, in its frame: their ends (m, 2, 3)."""
    half = 0.5 * s.winding.length
    E = s._own(E.reshape(-1, 3)).reshape(E.shape)
    a, d = E[:, 0], E[:, 1] - E[:, 0]
    with np.errstate(divide="ignore", invalid="ignore"):
        cut = np.stack([-half - a[:, 2], half - a[:, 2]], -1) / d[:, 2:3]
    flat = d[:, 2] == 0
    lo = np.where(flat, 0.0, np.maximum(np.min(cut, axis=1), 0.0))
    hi = np.where(flat, np.where(np.abs(a[:, 2]) <= half, 1.0, -1.0), np.minimum(np.max(cut, axis=1), 1.0))
    k = lo <= hi
    return a[k, None] + np.stack([lo[k], hi[k]], 1)[..., None] * d[k, None]


def _edges(m: Magnet):
    """The edges (n, 2, 3) of a cuboid's hull, or of a prism of 720 sides in a cylinder's (10⁻⁵ of its radius within
    it)."""
    b = m.body
    if isinstance(b, Cuboid):
        E = []
        for k in range(3):
            for u, v in itertools.product((-1.0, 1.0), repeat=2):
                e = np.empty((2, 3))
                e[:, k], e[:, k - 1], e[:, k - 2] = (-1.0, 1.0), u, v
                E.append(e)
        E = np.array(E) * b.half
    else:
        f = 2 * math.pi * np.arange(720) / 720
        lower, upper = (np.stack([b.a * np.cos(f), b.a * np.sin(f), np.full(len(f), s * 0.5 * b.h)], -1)
                        for s in (-1, 1))
        E = np.concatenate([np.stack([lower, upper], 1),
                            *(np.stack([r, np.roll(r, -1, 0)], 1) for r in (lower, upper))])
    return m.centre + E @ m._F


def _spokes(m: Magnet):
    """Straight lines (n, 2, 3) in a ring magnet's matter, 10⁻⁶ of it below its surface: along its two sides, and across
    its two faces and its middle."""
    b, k = m.body, 1 - 1e-6
    f = 2 * math.pi * np.arange(720) / 720
    e = np.stack([np.cos(f), np.sin(f), 0 * f], -1)
    z, r = np.array([0.0, 0.0, 0.5 * k * b.h]), (b.b * (2 - k), b.a * k)
    return m.centre + np.concatenate([*(np.stack([q * e - z, q * e + z], 1) for q in r),
                                      *(np.stack([r[0] * e + u * z, r[1] * e + u * z], 1) for u in (-1, 0, 1))]) @ m._F


def _outline(s):
    """Places all over the source's surface (a magnet's, side included) or its winding."""
    if isinstance(s, Coil):
        out = []
        for p in s.patches():
            g = [np.linspace(0.0, 1.0, 60)] + [np.linspace(1e-6, 1 - 1e-6, 12 if p.dim == 3 else 60)] * (p.dim - 1)
            out.append(p.f(np.stack([v.ravel() for v in np.meshgrid(*g, indexing="ij")], -1))[0])
        return np.concatenate(out)
    b, k = s.body, 1 - 1e-6
    f = 2 * math.pi * np.arange(120) / 120
    if isinstance(b, Cuboid):                          # the corners among them
        g = np.linspace(-k, k, 21)
        X = np.stack([v.ravel() for v in np.meshgrid(g, g, g, indexing="ij")], -1)
        return s.centre + (b.half * X[np.max(np.abs(X), axis=1) == k]) @ s._F
    if isinstance(b, ind.Sphere):
        t, f = (v.ravel() for v in np.meshgrid(np.linspace(0.0, math.pi, 61), f, indexing="ij"))
        return s.centre + k * b.R * np.stack([np.sin(t) * np.cos(f), np.sin(t) * np.sin(f), np.cos(t)], -1) @ s._F
    hole = getattr(b, "b", 0.0)
    r = np.linspace(hole * (2 - k), k * b.a, 12)
    z = 0.5 * k * b.h * np.linspace(-1.0, 1.0, 41)
    R, P, Z = np.concatenate([[v.ravel() for v in np.meshgrid(r, f, z[[0, -1]], indexing="ij")],
                              [v.ravel() for v in np.meshgrid(r[[0, -1]], f, z, indexing="ij")]], axis=1)
    return s.centre + np.stack([R * np.cos(P), R * np.sin(P), Z], -1) @ s._F


def force_parallel(I1: float, I2: float, L1: float, L2: float, d: float, x0: float = 0.0,
                   diameter: float = 0.0) -> float:
    """The force (N; > 0: they attract, the currents running the same way) between two parallel straight wires of the
    lengths L1, L2 (m) a distance ``d`` between their axes, their middles shifted by ``x0`` along them: with f(u) = √(u²
    + d²), a = (L1 + L2)/2, b = (L1 − L2)/2

        F = µ₀I₁I₂/(4πd) [f(a + x₀) + f(a − x₀) − f(b + x₀) − f(b − x₀)],

    evaluated as L2 Σ± (L1 ± 2x₀)/(f(a ± x₀) + f(b ± x₀)) for the bracket, which does not cancel for d ≫ L.
    µ₀I₁I₂L2/(2πd) for L1 → ∞. The wires alone, without the leads that close their circuits. Refuses d not above the
    wires' common ``diameter`` (they would touch)."""
    I1, I2, x0 = _number(T("a current"), I1), _number(T("a current"), I2), _number(T("the wires' shift"), x0)
    L1, L2 = _number(T("a wire's length"), L1, True), _number(T("a wire's length"), L2, True)
    d, diameter = _number(T("the wires' distance"), d, True), _number(T("the wires' diameter"), diameter)
    if diameter < 0:
        raise _bad(T("magnetic field: the wires' diameter must not be negative"))
    if d <= diameter:
        raise _bad(T("magnetic field: the wires' distance {d:.4g} m must exceed their diameter {diameter:.4g} m", d=d,
                     diameter=diameter), d=d, diameter=diameter)
    a, b = 0.5 * (L1 + L2), 0.5 * (L1 - L2)
    s = 0.0
    for t in (x0, -x0):
        s += (L1 + 2 * t) / (math.hypot(a + t, d) + math.hypot(b + t, d))
    return _K * I1 * I2 / d * L2 * s


# ======================================================================================================================
# field lines
# ======================================================================================================================

@dataclass(frozen=True)
class Line:
    """A field line: its places ``X`` (n, 3) m in the direction of B, the arc length ``s`` (m) from the seed (negative
    upstream), and why it ends downstream, ``end``, and upstream, ``start`` («seed» if it was not followed that way):
    «length» (the length asked was reached), «closed» (back at its seed), «magnet» (a magnet's surface), «wire» (the
    surface of a wire with a radius, inside which the source gives no B), «map» (the edge of a table), «null» (B
    vanishes there), «source» (a point where B grows without limit: a dipole), «steps» (too many)."""
    X: np.ndarray
    s: np.ndarray
    start: str
    end: str


# Dormand and Prince's pair 5(4)
_DP_A = ((1 / 5,), (3 / 40, 9 / 40), (44 / 45, -56 / 15, 32 / 9),
         (19372 / 6561, -25360 / 2187, 64448 / 6561, -212 / 729),
         (9017 / 3168, -355 / 33, 46732 / 5247, 49 / 176, -5103 / 18656),
         (35 / 384, 0.0, 500 / 1113, 125 / 192, -2187 / 6784, 11 / 84))
_DP_E = (71 / 57600, 0.0, -71 / 16695, 71 / 1920, -17253 / 339200, 22 / 525, -1 / 40)


def field_line(field, seeds, length: float, *, both: bool = False, through: bool = False, tol: float = 1e-9,
               max_turn: float = 0.12, max_step: float | None = None, max_steps: int = 20000,
               null: str = "stop") -> list[Line]:
    """The field lines of ``field`` through ``seeds`` (n, 3), each up to ``length`` (m) along B, with ``both`` against
    it too. All the lines go in one batch, each with its own step: the error of a step below ``tol`` (m; the pair's
    estimate), its turn below ``max_turn`` (rad: the chord of a drawn curve then leaves it by less than 0.0018 of its
    radius), its length below ``max_step`` (default ``length``/20).

    At a magnet's surface a line stops (within 10⁻⁶ of the magnet's size); with ``through`` it goes on inside, where the
    field's B holds as well. On a thin coil's sheet it is refracted and goes on. A line that comes back to its seed is
    closed there: within 1000 ``tol`` of it, but no farther off than a thousandth of its length, so that a loose ``tol``
    does not close a narrow helix. Where B vanishes a line has no direction: it stops («null»), or with ``null`` =
    "refuse" the call is refused (``magnetics.null_point``), as it always is for a seed at such a place. The field's B
    must be defined all along (``FieldMap``: a line ends at its edge)."""
    P, _ = _points(seeds)
    _is_field(field)
    length = _number(T("a line's length"), length, positive=True)
    hmax = length / 20 if max_step is None else _number(T("the largest step"), max_step, positive=True)
    if null not in ("stop", "refuse") or not (tol > 0 and max_turn > 0):
        raise _bad(T("magnetic field: a field line's tolerances must be above 0 and null is stop or refuse"))
    B0 = np.linalg.norm(field.B(P), axis=1)
    if len(P) and np.any(B0 == 0):
        x = P[B0 == 0][0]
        raise _null_point(x)
    fwd = _trace_lines(field, P, length, 1.0, through, tol, max_turn, hmax, max_steps)
    open_ = [i for i, (_, _, end) in enumerate(fwd) if both and end != "closed"]
    back = dict(zip(open_, _trace_lines(field, P[open_], length, -1.0, through, tol, max_turn, hmax, max_steps)))
    out = []
    for i, (X, s, end) in enumerate(fwd):
        start = "closed" if end == "closed" else "seed"
        if i in back:
            Y, u, start = back[i]
            X, s = np.concatenate([Y[:0:-1], X]), np.concatenate([-u[:0:-1], s])
        if null == "refuse" and "null" in (start, end):
            raise _null_point(X[-1] if end == "null" else X[0])
        out.append(Line(X, s, start, end))
    return out


def _null_point(x):
    return coded(ValueError(T("magnetic field: B vanishes at ({x:.6g}, {y:.6g}, {z:.6g}) m: no field line has a "
                              "direction there", x=float(x[0]), y=float(x[1]), z=float(x[2]))), "magnetics.null_point")


def _trace_lines(field, P, length, sign, through, tol, max_turn, hmax, max_steps):
    n = len(P)
    parts = [s for s in _flat(field) if hasattr(s, "skin")]
    solids = [s for s in parts if getattr(s, "solid", False)]
    wires = [s for s in _flat(field) if hasattr(s, "inside") and not getattr(s, "solid", False)]
    sizes = [s._size for s in parts if hasattr(s, "_size")]
    # this near a surface is on it; more than 10⁻⁹ of the largest body, within which its B has no value
    near_ = max(1e-8 * min(sizes + [length]), 3 * _TINY * max(sizes, default=0.0))

    def direction(X):
        """±B/|B| (0 where there is none), |B|, the mask of the places with a direction."""
        b = field.B(X, "nan")
        m = np.linalg.norm(b, axis=1)
        good = np.isfinite(m) & (m > 0)
        k = np.zeros(b.shape)
        k[good] = sign * b[good] / m[good][:, None]
        return k, m, good

    def skin(X):
        return np.min([s.skin(X) for s in parts], axis=0) if parts else np.full(len(X), np.inf)

    def inside(X):
        out = np.zeros(len(X), bool)
        for s in solids:
            out |= s.inside(X)
        return out

    x = P.copy()
    k0 = direction(x)[0]
    t0 = k0.copy()
    s, h = np.zeros(n), np.full(n, min(hmax, 0.01 * length))
    pts, arcs, ends = [[p] for p in P], [[0.0] for _ in range(n)], [""] * n
    live, away = np.ones(n, bool), np.zeros(n, bool)   # away: the line has been behind its seed's plane
    gap = skin(x)
    if not through and n:
        for i in np.nonzero(inside(x + 4 * near_ * k0))[0]:            # it goes into the magnet, or starts there
            ends[i], live[i] = "magnet", False
    for _ in range(max_steps):
        i = np.nonzero(live)[0]
        if not len(i):
            break
        rate = np.zeros(len(i))                        # how fast the line nears the nearest surface, -1 … 1
        close = np.isfinite(gap[i])
        if close.any():
            q = i[close]
            probe = 0.01 * gap[q] + 0.1 * near_
            rate[close] = (gap[q] - skin(x[q] + probe[:, None] * k0[q])) / probe
        toward = rate > 1e-3                           # it nears a surface: B may jump there
        hs = np.minimum(np.minimum(h[i], hmax), length - s[i])
        hop = toward & (gap[i] < near_)                # at the surface: a short straight step across it
        with np.errstate(divide="ignore", invalid="ignore"):
            reach = gap[i] / rate
            hs = np.where(toward, np.minimum(hs, 0.9 * reach), hs)
            hs = np.where(hop, reach + near_ / rate, hs)
        K, fine = [k0[i]], np.ones(len(i), bool)
        for row in _DP_A:
            y = x[i] + hs[:, None] * sum(a * k for a, k in zip(row, K) if a)
            k, m, good = direction(y)
            K.append(k)
            fine &= good
        e = hs * np.linalg.norm(sum(c * k for c, k in zip(_DP_E, K) if c), axis=1)
        turn = np.arccos(np.clip(np.sum(K[0] * K[6], 1), -1.0, 1.0))
        e, turn = np.where(fine, e, np.inf), np.where(fine, turn, np.inf)
        ok = (e <= tol) & (turn <= max_turn)
        with np.errstate(divide="ignore", over="ignore"):
            f = np.minimum(0.9 * (tol / np.maximum(e, 1e-30)) ** 0.2, 0.9 * max_turn / np.maximum(turn, 1e-30))
        f = np.clip(f, 0.1, 4.0)
        if hop.any():
            y[hop] = x[i][hop] + hs[hop, None] * K[0][hop]
            K[6][hop], m[hop], good[hop] = direction(y[hop])
            ok[hop], f[hop] = good[hop], 1.0
        if not through and solids:
            entered = ok & inside(y)
            ok &= ~entered
            f[entered] = 0.5
            for i_ in i[entered & hop]:                # across the surface: it was reached, at however small an angle
                ends[i_], live[i_] = "magnet", False
        f[hop & ~good], h[i[hop & ~good]] = 0.0, 0.0   # no value behind the surface
        h[i] = np.where(hop, h[i], np.where(ok & (hs < h[i]), np.maximum(h[i], hs * f), hs * f))
        j = i[ok]
        old, k_old, h_ok = x[j], k0[j], hs[ok]
        x[j], k0[j] = y[ok], K[6][ok]
        s[j] += h_ok
        gap[j] = skin(x[j])
        d0, d1 = np.sum((old - P[j]) * t0[j], 1), np.sum((x[j] - P[j]) * t0[j], 1)
        away[j] |= d1 < -10 * tol
        for q, i_ in enumerate(j):
            if away[i_] and d0[q] < 0 <= d1[q]:        # through the seed's plane again: at the seed itself?
                u, c = _crossing(old[q], x[i_], k_old[q], k0[i_], h_ok[q], P[i_], t0[i_])
                if np.linalg.norm(c - P[i_]) < min(1e-4 * h_ok[q] + 1e3 * tol, 1e-3 * s[i_]):
                    x[i_], s[i_] = P[i_], s[i_] - (1 - u) * h_ok[q]
                    ends[i_], live[i_] = "closed", False
            pts[i_].append(x[i_].copy())
            arcs[i_].append(float(s[i_]))
            if live[i_] and s[i_] >= length * (1 - 1e-12):
                ends[i_], live[i_] = "length", False
        if not through and solids:
            at = i[live[i] & (gap[i] < near_)]
            for i_ in at[inside(x[at] + 4 * near_ * k0[at])]:
                ends[i_], live[i_] = "magnet", False
        for i_ in i[live[i] & (h[i] < 0.01 * near_)]:  # no step is short enough
            ahead = x[i_] + np.array([[0.0], [4 * h[i_]], [0.1 * near_], [2 * near_]]) * k0[i_]
            b = np.linalg.norm(field.B(ahead, "nan"), axis=1)
            seed = np.linalg.norm(field.B(P[i_]))
            if not through and solids and min(q.skin(x[i_]) for q in solids) < near_:
                ends[i_] = "magnet"                    # it met the side at less than 10⁻³ rad
            elif any(np.any(q.inside(ahead)) for q in wires):
                ends[i_] = "wire"
            else:
                ends[i_] = "map" if not np.all(np.isfinite(b)) else "null" if b[0] < seed else "source"
            live[i_] = False
    for i in np.nonzero(live)[0]:
        ends[i] = "steps"
    return [(np.array(p), np.array(a), e) for p, a, e in zip(pts, arcs, ends)]


def _crossing(x0, x1, k0, k1, h, p, t):
    """Where the cubic through a step's ends and directions crosses the plane through p with the normal t: (the share of
    the step, the place)."""
    def at(u):
        v = 1.0 - u
        return v * v * (1 + 2 * u) * x0 + u * u * (3 - 2 * u) * x1 + h * u * v * (v * k0 - u * k1)
    lo, hi = 0.0, 1.0
    for _ in range(50):
        mid = 0.5 * (lo + hi)
        lo, hi = (mid, hi) if (at(mid) - p) @ t < 0 else (lo, mid)
    return lo, at(lo)


def flux_seeds(field, a, b, n: int, *, plane=None, about=None, ends: bool = True, panels: int = 64):
    """``n`` seeds on the straight line from ``a`` to ``b`` (m) with equal flux between neighbours, and that flux: (X
    (n, 3), step).

    ``plane``: the normal of a plane picture that holds a and b. The flux is ∫|B·ν| ds per unit depth, ν the normal of
    the line in the picture (T·m): where the field does not change along the plane's normal (a long wire, a wire and the
    Earth) the lines' density is then ∝ |B| all over the picture.

    ``about`` = (centre, axis): the flux through the ring that a piece of the line sweeps round the axis, ∫|B·ν| 2πr ds
    (Wb): surfaces of revolution round a coil or a magnet with equal flux between them; in the section the lines'
    density goes as r|B|.

    ``ends``: the first seed at a and the last at b; otherwise n equal parts, a seed in the middle of each. Refuses a
    line without flux through it, and one that crosses a thin wire, beside which the flux grows without limit
    (``magnetics.no_convergence`` or, if a place of the quadrature falls on it, ``magnetics.on_current``)."""
    a, b, n = _vector(T("a point"), a), _vector(T("a point"), b), _number(T("the number of seeds"), n)
    d = b - a
    L = float(np.linalg.norm(d))
    if (plane is None) == (about is None) or n != int(n) or not (2 if ends else 1) <= n <= 100_000 or not L > 0:
        raise _bad(T("magnetic field: seeds need a line of some length, two to 100 000 of them, and either the "
                     "picture's plane or an axis"))
    n = int(n)
    _is_field(field)
    if about is None:
        nrm = np.cross(_vector(T("a plane's normal"), plane, nonzero=True), d)
    else:
        c, ax = about if isinstance(about, (tuple, list)) and len(about) == 2 else (None, None)
        c, ax = _vector(T("a centre"), c), _vector(T("an axis"), ax, nonzero=True)
        ax = ax / np.linalg.norm(ax)
        off = np.stack([a - c, b - c])
        off = off - (off @ ax)[:, None] * ax
        rad = off[np.argmax(np.linalg.norm(off, axis=1))]
        if np.linalg.norm(rad) == 0 or np.linalg.norm(np.cross(off, rad)) > 1e-9 * (rad @ rad + 1e-300):
            raise _bad(T("magnetic field: the seeds' line must lie in a plane with the axis, and not on the axis"))
        nrm = np.cross(np.cross(ax, rad), d)
    if not np.linalg.norm(nrm) > 0:
        raise _bad(T("magnetic field: the seeds' line must lie in the picture's plane"))
    nrm = nrm / np.linalg.norm(nrm)
    x, w = _unit(16)

    def flux(t0, t1):
        """∫ over [t0, t1] of the line's parameter (both (m,)); a node on a magnet's side takes the B beside it."""
        t = t0[:, None] + (t1 - t0)[:, None] * x
        X = a + t[..., None] * d
        f = np.abs(_beside(field, X.reshape(-1, 3)).reshape(X.shape) @ nrm)
        if about is not None:
            r = X - c
            f = f * 2 * math.pi * np.linalg.norm(r - (r @ ax)[..., None] * ax, axis=-1)
        return np.sum(f * w, 1) * (t1 - t0) * L

    e = np.linspace(0.0, 1.0, int(panels) + 1)
    lo, hi = e[:-1], e[1:]
    part = flux(lo, hi)
    todo = np.arange(len(lo))
    for _ in range(40):                                # halve the panels that change: down to 10⁻¹⁴ of the line
        mid = 0.5 * (lo[todo] + hi[todo])
        one, two = flux(lo[todo], mid), flux(mid, hi[todo])
        bad = ~(np.abs(one + two - part[todo]) <= 1e-10 * np.sum(part))
        if not bad.any():
            break
        k, new = todo[bad], len(lo) + np.arange(int(bad.sum()))
        lo, hi = np.concatenate([lo, mid[bad]]), np.concatenate([hi, hi[k]])
        part = np.concatenate([part, two[bad]])
        hi[k], part[k] = mid[bad], one[bad]
        todo = np.concatenate([k, new])
    else:
        x_ = a + lo[todo[0]] * d
        raise coded(RuntimeError(T("magnetic field: the flux through the seeds' line does not settle near ({x:.6g}, "
                                   "{y:.6g}, {z:.6g}) m, where B grows without limit (a wire)", x=float(x_[0]),
                                   y=float(x_[1]), z=float(x_[2]))), "magnetics.no_convergence")
    k = np.argsort(lo)
    e = np.append(lo[k], 1.0)
    cum = np.concatenate([[0.0], np.cumsum(part[k])])
    total = float(cum[-1])
    if not total > 0:
        raise _bad(T("magnetic field: no flux passes through the seeds' line"))
    step = total / (n - 1 if ends else n)
    want = step * (np.arange(n) if ends else np.arange(n) + 0.5)
    k = np.clip(np.searchsorted(cum, want, side="right") - 1, 0, len(e) - 2)
    lo, hi = e[k].copy(), e[k + 1].copy()
    t = lo.copy()
    for _ in range(60):                                # the flux grows with t: halving, sharpened by the secant
        mid = 0.5 * (lo + hi)
        up = cum[k] + flux(e[k], mid) < want
        lo, hi = np.where(up, mid, lo), np.where(up, hi, mid)
    t = 0.5 * (lo + hi)
    if ends:
        t[0], t[-1] = 0.0, 1.0
    return a + t[:, None] * d, step
