# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""A compass needle on a pivot with dry friction, in any horizontal field (AB3 design S29 §4.3, step E-MAG-C). SI units: m,
T, s, kg, A/m; angles in radians, from north (+y) towards east (+x), z up: the frame of
``core.em.geomagnetic.lab_vector`` with x to the east.

**The needle** (``Needle(length)``): a thin flat rhombus, uniformly magnetised along its length L. Its magnetic charge is
spread evenly over each half, ±4m/L² per metre, so near a wire its poles feel another field than its centre: at 3 cm from
a wire a 50 mm needle turns less than the tangent rule says (1–5 A: by 4–19 % of B), a 100 mm one by 13–41 %. Every torque
is given per unit of the needle's moment, in T: the moment itself, which no maker prints, leaves the deflection and stays
only in the time (m/I = 24M/ρL²).

**The pivot** (``Pivot(torque_per_moment)``): one dry torque, the same at every place, at rest and in motion. Where the
field's torque is smaller the needle stays: in a horizontal field H within asin(τ/H) of the meridian
(``Pivot.dead_band``).

**The functions.** ``torque(needle, field)`` gives the field's torque against the angle as a Fourier series, once, to
round-off (the functions below take it in place of a field). ``deflections``: every equilibrium with its stability.
``rests``: every band of angles in which the pivot can hold the needle. ``tapped``: where the needle goes from a place when
light taps take the friction away. ``swing``: its motion in time, by pieces between its stops: at each stop it either stays
(the torque is below the pivot's) or turns back.

    earth = Uniform((0, 16.65e-6, 0));  wire = Filament([(0, -0.2, 0.03), (0, 0.2, 0.03)], 3.0)
    run = swing(Needle(0.050), Field([earth, wire]), 0.0, Pivot.holding(math.radians(1.3), 16.65e-6))
    run.at(np.arange(0, 120, 0.05)), run.rest, run.rest_time

**The same on another machine.** Where the needle comes to rest is decided at its stops and at the tops it swings over.
``Swing.margin`` says how far the closest of these decisions was from a tie, in units of the largest torque; the integration is
good to 10⁻⁸ of it. A table of rests is safe to compute anywhere if its smallest margin is well above that (the bench's 544
points: 4·10⁻⁴); angles are compared to 10⁻⁶ rad.

**Idealisations.** The needle stays horizontal: it is balanced for its place (the vertical field, 50 µT in Moscow, 37 µT
in Nicosia, would dip it); its width is left out (a tenth of the length adds 1 % to the inertia); the dry torque is
constant and equal at rest and in motion; its own field moves nothing else (no iron near it). ``viscous``: a damping rate in
the air, 0 by default.

Design: lfphys/sources/explore_AB3_2026-12-25_design.md, S29 §3, §4.3, §5.3; prototype s29_oersted.py in
lfphys/sources/explore_AB3_2026-12-25/. Checks and numbers: lfphys/sources/permanent_magnet_2026-12-26.md."""

from __future__ import annotations

import math
from dataclasses import dataclass, field as _dc_field

import numpy as np
from scipy.integrate import solve_ivp

from ...codes import coded
from ...core.em import magnetic_field as mf
from ...i18n import T

__all__ = ["Needle", "Pivot", "Torque", "torque", "Equilibrium", "deflections", "Rest", "rests", "tapped", "Swing", "swing"]

ABOUT = {
    "layer": "theories", "kind": "model",
    "title": T("A compass needle on a pivot with dry friction"),
    "statement": T("A thin, uniformly magnetised rhombic needle turns about the vertical in any horizontal field: the torque "
                   "of the field on its two charged halves, I φ″ = m(τ(φ) ∓ τ_pivot) − k I φ′; all its equilibria, the bands "
                   "in which the pivot's friction can hold it, its swings until it stays."),
    "validity": T("a needle that stays horizontal (balanced for its place), thin, with uniform magnetisation and a constant "
                  "dry torque in the pivot; the magnetisation decides the period, not the deflection; the needle's own field "
                  "acts on nothing"),
    "basis": ["J. D. Jackson, Classical Electrodynamics, 3rd ed. (1999), §5.7, §5.9 (torque on a moment, magnetic charges; "
              "named, not read)",
              T("PHYWE: compass needles 06314-01 and 06314-02 (lengths)"),
              T("University of Jyväskylä: Coupled compass oscillations, instructor's sheet (how many swings a needle should "
                "make)")],
    "conflicts": [T("the tangent rule B = H tan φ, which takes the needle for a point: for a 50 mm needle 3 cm from a wire it "
                    "reads the wire's field 4–19 % low, for a 100 mm needle 13–41 % low"),
                  T("a real needle: its magnetisation is not uniform, its pivot's friction depends on wear and load, it dips "
                    "away from the place it was balanced for")],
}

_SAME = 1e-12                    # of the largest torque: a torque this small is none


def _bad(text, **data):
    return coded(ValueError(text), "needle.bad_input", **data)


def _positive(name, v):
    return mf._number(name, v, positive=True)


class Needle:
    """A flat rhombic needle of the ``length`` L (m), the magnetisation ``M`` (A/m) along it, the steel's ``density``
    (kg/m³). ``M`` is an assumption for every school needle (0.30 MA/m, band 0.15–0.50): it sets the period only."""

    def __init__(self, length: float, M: float = 0.30e6, density: float = 7850.0):
        self.length = _positive(T("a needle's length"), length)
        self.M, self.density = _positive(T("the magnetisation"), M), _positive(T("the density"), density)
        #: moment over inertia (A/kg = 1/(T s²)): m = MV, I = ρVL²/24
        self.ratio = 24.0 * self.M / (self.density * self.length ** 2)

    def period(self, B: float) -> float:
        """The period (s) of small free swings in a uniform horizontal field B (T)."""
        return 2 * math.pi / math.sqrt(self.ratio * _positive(T("a uniform field"), B))


class Pivot:
    """A pivot's dry torque over the needle's moment, ``torque_per_moment`` (T, ≥ 0)."""

    def __init__(self, torque_per_moment: float = 0.0):
        self.torque_per_moment = mf._number(T("the pivot's torque"), torque_per_moment)
        if self.torque_per_moment < 0:
            raise _bad(T("a needle's pivot: its torque must not be negative"))

    @classmethod
    def holding(cls, angle: float, B: float) -> "Pivot":
        """The pivot that can hold a needle up to ``angle`` (rad) off a uniform horizontal field B (T): τ = B sin(angle)."""
        angle = mf._number(T("the angle held"), angle)
        if not 0 <= angle <= 0.5 * math.pi:
            raise _bad(T("a needle's pivot: the angle held lies between 0 and a right angle"))
        return cls(_positive(T("a uniform field"), B) * math.sin(angle))

    def dead_band(self, B: float) -> float:
        """The largest angle (rad) off a uniform horizontal field B (T) at which it holds: asin(τ/B); π if τ ≥ B (it holds
        everywhere)."""
        s = self.torque_per_moment / _positive(T("a uniform field"), B)
        return math.asin(s) if s < 1 else math.pi


# ======================================================================================================================
# the torque against the angle
# ======================================================================================================================

class Torque:
    """The field's torque about the vertical per unit of the needle's moment (T; > 0: towards the east) as a Fourier series
    in the angle, Re Σ c_k e^{ikφ}. Call it with an angle or an array. ``largest``: its largest modulus."""

    def __init__(self, needle: Needle, c):
        self.needle = needle
        self.c = np.array(c, complex)
        self._k = np.arange(len(self.c), dtype=float)
        self._ik = 1j * self._k
        n = max(2048, 16 * len(self.c))
        self._grid = 2 * math.pi * np.arange(n) / n - math.pi
        self._values = self._on_grid(self.c)
        self.largest = float(np.max(np.abs(self._values)))

    def _on_grid(self, c):
        n = len(self._grid)
        full = np.zeros(n // 2 + 1, complex)
        full[:len(c)] = c * (-1.0) ** self._k * np.where(self._k == 0, n, 0.5 * n)       # the grid begins at −π
        return np.fft.irfft(full, n)

    def _series(self, c, phi):
        if type(phi) is float:
            return float((c @ np.exp(self._ik * phi)).real)
        phi = np.asarray(phi, float)
        v = (np.exp(1j * phi[..., None] * self._k) @ c).real
        return v if v.ndim else float(v)

    def __call__(self, phi):
        return self._series(self.c, phi)

    def slope(self, phi):
        """dτ/dφ (T/rad): below 0 at a stable equilibrium."""
        return self._series(self._ik * self.c, phi)

    def work(self, a: float, b: float) -> float:
        """∫τ dφ from a to b (T·rad): the field's work on the turning needle per unit of its moment."""
        k, c = self._k[1:], self.c[1:]
        return float(self.c[0].real * (b - a) + ((np.exp(1j * k * b) - np.exp(1j * k * a)) @ (c / (1j * k))).real)

    def _zeros(self, level=0.0, slope=False):
        """The angles in (−π, π] where τ = ``level`` (or dτ/dφ = 0), rising order. Between two neighbouring extrema τ runs one
        way: at most one root each."""
        f = self.slope if slope else (lambda x: self(x) - level)
        if slope:
            edge = np.append(self._grid, math.pi)
            v = self._on_grid(self._ik * self.c)
            v = np.append(v, v[0])
        else:
            edge = self._extrema()
            if not len(edge):
                return np.empty(0)
            edge = np.append(edge, edge[0] + 2 * math.pi)
            v = f(edge)
        v = np.where(np.abs(v) <= _SAME * (self.largest if not slope else np.max(np.abs(v))), 0.0, v)
        i = np.nonzero((v[:-1] < 0) & (v[1:] > 0) | (v[:-1] > 0) & (v[1:] < 0))[0]
        lo, hi, up = edge[i], edge[i + 1], v[i] < 0
        for _ in range(60):
            mid = 0.5 * (lo + hi)
            below = (f(mid) < 0) == up
            lo, hi = np.where(below, mid, lo), np.where(below, hi, mid)
        x = np.concatenate([0.5 * (lo + hi), edge[:-1][v[:-1] == 0]])
        x = math.pi - np.mod(math.pi - x, 2 * math.pi)                      # into (−π, π], a rounded −π to π
        return np.sort(np.where(x < 1e-9 - math.pi, x + 2 * math.pi, x))

    def _extrema(self):
        if not hasattr(self, "_ext"):
            self._ext = self._zeros(slope=True) if self.largest > 0 else np.empty(0)
        return self._ext


def torque(needle: Needle, field, at=(0.0, 0.0, 0.0)) -> Torque:
    """The torque of ``field`` (a source of ``core.em.magnetic_field``: the Earth's and the currents') on ``needle`` whose
    pivot stands at ``at``, against the angle: the charges ±4m/L² per metre by Gauss's rule on each half, at enough angles for the
    Fourier series to reach round-off (both are doubled until nothing changes). Refused: a wire or a magnet in the needle's
    way (its own refusal) or so near it that 4096 angles do not do (``needle.no_convergence``)."""
    if not isinstance(needle, Needle):
        raise _bad(T("a needle's torque needs a Needle"))
    if isinstance(field, Torque):
        if field.needle is not needle:
            raise _bad(T("a needle's torque was made for another needle"))
        return field
    mf._is_field(field)
    at = mf._vector(T("a centre"), at)
    L = needle.length

    def samples(m, n):
        phi = 2 * math.pi * np.arange(n) / n
        u = np.stack([np.sin(phi), np.cos(phi), np.zeros(n)], -1)
        x, w = mf._unit(m)
        s, q = 0.5 * L * x, 0.5 * L * w * 4 / L ** 2                        # one half; the other is it at φ + π
        B = field.B(at + s[:, None, None] * u)
        c = u[:, 1] * B[..., 0], u[:, 0] * B[..., 1], np.roll(B, -(n // 2), axis=1)
        # torque about z: −(u × B)_z towards the east; the south half: B at −s, the charge and the arm both reversed
        t = c[0] - c[1] + u[:, 1] * c[2][..., 0] - u[:, 0] * c[2][..., 1]
        return (q * s) @ t, float(np.max(np.linalg.norm(B, axis=-1)))

    m, n = 16, 64
    v, size = samples(m, n)
    while True:
        better, size = samples(2 * m, n)
        if np.max(np.abs(better - v)) <= 1e-13 * size:
            break
        m, v = 2 * m, better
        if m > 512:
            raise _too_near()
    while True:
        c = np.fft.rfft(v) / n
        if np.max(np.abs(c[-(n // 8):])) <= 1e-15 * size or n >= 4096:
            break
        n *= 2
        v, size = samples(m, n)
    if np.max(np.abs(c[-(n // 8):])) > 1e-13 * size:
        raise _too_near()
    c[1:] *= 2
    keep = np.nonzero(np.abs(c) > 1e-16 * size)[0]
    return Torque(needle, c[:keep[-1] + 1] if len(keep) else np.zeros(2))


def _too_near():
    return coded(RuntimeError(T("a needle's torque: a wire or a magnet stands too near the circle of the needle's ends")),
                 "needle.no_convergence")


# ======================================================================================================================
# at rest
# ======================================================================================================================

@dataclass(frozen=True)
class Equilibrium:
    """An angle (rad, in (−π, π]) where the field's torque vanishes; ``stiffness`` = −dτ/dφ (T/rad); stable when it is
    above 0."""
    angle: float
    stiffness: float

    @property
    def stable(self) -> bool:
        return self.stiffness > 0


def deflections(needle: Needle, field, at=(0.0, 0.0, 0.0)) -> list[Equilibrium]:
    """All the equilibria of the needle in ``field`` without friction, by rising angle; an empty list without a field."""
    t = torque(needle, field, at)
    return [Equilibrium(float(x), -float(t.slope(float(x)))) for x in t._zeros()]


@dataclass(frozen=True)
class Rest:
    """A band of angles, from ``lo`` to ``hi`` (rad; ``hi`` may pass π), in which the pivot can hold the needle, and the
    equilibria in it."""
    lo: float
    hi: float
    equilibria: tuple = ()

    @property
    def stable(self) -> bool:
        """Whether a needle tapped in the middle of the band stays near it (it holds a stable equilibrium)."""
        return any(e.stable for e in self.equilibria)


def rests(needle: Needle, field, pivot: Pivot, at=(0.0, 0.0, 0.0)) -> list[Rest]:
    """Every band where the field's torque is not above the pivot's, by rising angle. Without friction: the stable
    equilibria themselves."""
    t = torque(needle, field, at)
    q = _pivot(pivot)
    found = [Equilibrium(float(x), -float(t.slope(float(x)))) for x in t._zeros()]
    if q >= t.largest:
        return [Rest(-math.pi, math.pi, tuple(found))]
    if q == 0:
        return [Rest(e.angle, e.angle, (e,)) for e in found if e.stable]
    edge = np.sort(np.concatenate([t._zeros(q), t._zeros(-q)]))
    out = []
    for a, b in zip(edge, np.append(edge[1:], edge[0] + 2 * math.pi)):
        if b > a and abs(t(0.5 * float(a + b))) < q:
            out.append(Rest(float(a), float(b), tuple(e for e in found if (e.angle - a) % (2 * math.pi) <= b - a)))
    return out


def _pivot(p):
    if p is None:
        return 0.0
    if not isinstance(p, Pivot):
        raise _bad(T("a needle's pivot must be a Pivot"))
    return p.torque_per_moment


def tapped(needle: Needle, field, start: float = 0.0, at=(0.0, 0.0, 0.0)) -> float:
    """The stable equilibrium (rad, reached without a full turn: it may lie beyond ±π) to which the needle creeps from the
    angle ``start`` when light taps on the table take the friction away. Exactly at an unstable equilibrium, where a real
    needle goes either way, it is sent towards the east (*a convention*). Without a field: ``start``."""
    t = torque(needle, field, at)
    x = mf._number(T("the starting angle"), start)
    q = t(x)
    if abs(q) <= _SAME * t.largest:
        if t.largest == 0 or t.slope(x) < 0:
            return x
        q = 1.0
    stable = np.array([e.angle for e in deflections(needle, t) if e.stable])
    if not len(stable):
        raise coded(ValueError(T("a needle: this field has no place where the needle could stay")), "needle.bad_input")
    d = np.mod(math.copysign(1.0, q) * (stable - x), 2 * math.pi)
    return x + math.copysign(float(np.min(d)), q)


# ======================================================================================================================
# in time
# ======================================================================================================================

@dataclass(frozen=True)
class Swing:
    """A needle's motion from t = 0. ``turns``: its stops (time s, angle rad), the last one where it stays, if it does;
    ``rest``: the angle where it stays (None: it still moves at the end of the run), ``rest_time``; ``end``: the run's
    length (s); ``margin``: the distance of its closest decision from a tie, over the largest torque (at a stop:
    ||τ| − τ_pivot|; over a top: the energy left there; 0 where it was let go without friction exactly at an unstable
    equilibrium and stays; infinite if nothing was to decide); ``at(t)``: the angle at any times."""
    start: float
    turns: tuple
    rest: float | None
    rest_time: float | None
    end: float
    margin: float
    _pieces: tuple = _dc_field(repr=False)

    def at(self, t, rate: bool = False):
        """The angle (rad) at the times t (s, 0 … ``end``; an array or one number); ``rate``: also the rate (rad/s)."""
        s = mf._numbers(t)
        if s.size and not (np.min(s) >= 0 and np.max(s) <= self.end * (1 + 1e-12)):
            raise _bad(T("a needle's swing: times lie between 0 and the end {end:.6g} s of the run", end=self.end))
        x = s.reshape(-1)
        out = np.zeros((2, len(x)))
        out[0] = self.start if self.rest is None else self.rest
        for t0, t1, sol in self._pieces:
            m = (x >= t0) & (x < t1) if t1 < self.end else x >= t0
            if m.any():
                out[:, m] = sol(x[m])
        out = out.reshape(2, *s.shape)
        phi, w = (out if s.ndim else map(float, out))
        return (phi, w) if rate else phi


def swing(needle: Needle, field, phi0: float = 0.0, pivot: Pivot | None = None, viscous: float = 0.0, *,
          duration: float = 120.0, rate0: float = 0.0, at=(0.0, 0.0, 0.0), rtol: float = 1e-10) -> Swing:
    """The needle let go at the angle ``phi0`` (rad) with the rate ``rate0`` (rad/s) in the steady ``field``, for at most
    ``duration`` (s): φ″ = (m/I)(τ(φ) ∓ τ_pivot) − ``viscous`` φ′, the friction against the motion; DOP853 from stop to stop.
    At a stop it stays if |τ| ≤ τ_pivot."""
    tau = torque(needle, field, at)
    q, k = _pivot(pivot), mf._number(T("the damping rate"), viscous)
    x, w = mf._number(T("the starting angle"), phi0), mf._number(T("the starting rate"), rate0)
    end = _positive(T("the run's length"), duration)
    if k < 0:
        raise _bad(T("a needle's swing: the damping rate must not be negative"))
    if not 1e-13 <= mf._number(T("the relative tolerance"), rtol) <= 1e-3:
        raise _bad(T("a needle's swing: the relative tolerance must lie between 1e-13 and 1e-3"))
    ratio, big = needle.ratio, tau.largest
    c, ik = tau.c, tau._ik
    hold = max(q, _SAME * big)
    slow = 2 * math.pi / math.sqrt(ratio * max(big, 1e-300))               # no step longer than a quarter of the fastest swing
    t, turns, pieces, margin = 0.0, [], [], math.inf
    start = x
    while True:
        if w == 0.0:
            pull = tau(x)
            if big > 0 and (q or abs(pull) > hold):
                margin = min(margin, abs(abs(pull) - q) / big)
            elif big > 0 and tau.slope(x) >= 0:                            # no friction, balanced on an unstable place: a tie
                margin = 0.0
            if t > 0 or abs(pull) <= hold:
                turns.append((t, x))
            if abs(pull) <= hold:
                return Swing(start, tuple(turns), x, t, end, margin, tuple(pieces))
            s = math.copysign(1.0, pull)
        else:
            s = math.copysign(1.0, w)
        sq = s * q

        def f(_, y):
            return y[1], ratio * (float((c @ np.exp(ik * y[0])).real) - sq) - k * y[1]

        def stop(_, y):
            return y[1] * s
        stop.terminal, stop.direction = True, -1
        r = solve_ivp(f, (t, end), (x, w), method="DOP853", rtol=rtol, atol=1e-2 * rtol, events=stop, max_step=0.25 * slow,
                      dense_output=True)
        if not r.success:
            raise coded(RuntimeError(T("a needle's swing could not be integrated")), "needle.no_convergence")
        K = np.abs(r.y[1])
        dip = (K[1:-1] < K[:-2]) & (K[1:-1] <= K[2:])                       # it slowed down and passed over a top
        for i in np.nonzero(dip)[0]:
            fine = r.sol(np.linspace(r.t[i], r.t[i + 2], 60))[1]
            margin = min(margin, 0.5 * float(np.min(fine ** 2)) / (ratio * big))
        pieces.append((t, float(r.t[-1]), r.sol))
        t, x = float(r.t[-1]), float(r.y[0, -1])
        if r.status != 1:
            return Swing(start, tuple(turns), None, None, end, margin, tuple(pieces))
        w = 0.0
