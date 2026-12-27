# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Iron filings on a card in a magnetic field: independent rods that turn against friction, and what taps on the card do
(AB3 design S29 §5.0, step E-MAG-C). SI units: m, T, s; angles in radians.

**A filing** (``Filing(length, aspect, mu)``) is a soft-iron rod, a prolate ellipsoid with the demagnetising factors N_a
along and N_b across it, that lies on the card. The field magnetises it, more easily along its length, and turns it towards
the field's line with the torque V B²/(2µ₀) (1/N_a − 1/N_b) sin 2θ, B the field in the card's plane, θ the angle from it. The
card's friction holds it with up to µρVgl/4. So:

- **without a tap** a rod turns only where B exceeds a ``threshold`` (1.14 mT for 1 mm, 4 : 1, µ 0.3), and only until sin 2θ
  = (threshold/B)²;
- **a tap** throws it up for the time ``hop``: free, it turns as a pendulum does (closed form, Jacobi's functions), lands,
  loses its turning and slides again if it must. ``spin``: the rate (rms, rad/s) that a tap itself gives the rods at
  random.

**What a tap does is an assumption** (a hypothesis; no source gives it): 20 ms of flight, 0.5 mm high, without spin. The distance
at which filings still show a wire hangs on it (30 taps, 20 A: 43 mm; 22–86 mm for 10–40 ms; 26, 14, 5 mm with a random 10, 20,
50 rad/s), not on the friction. The threshold does not hang on it.

``settle(field, n, taps, …)`` throws n rods on the card at random and gives their places, angles and order.

**Left out.** The rods do not act on one another: real filings chain end to end where the field is strong (from 3–7 mT
on at 1–1.5 mm spacing), so the lines seen near a magnet are chains, not lines of the field; they do not pile up either.
The rods stay flat and in their places. Where a real one would not, the result says so: ``Filings.stands`` (the field's
part across the card would raise it on its end: from √(B∥|B⊥|) ≈ 2 mT on) and ``drag`` (the field's gradient would pull
it along the card). On a card that lies on a school's magnets, 3 mm above their faces, 18 × 12 cm, this is no small part
of the picture: one or the other holds for a sixth of the rods over one ferrite bar, a third over an AlNiCo and two
fifths over an NdFeB one, for a tenth to three quarters over two bars, as far as 5 cm from the nearest bar. Above 2.15 T
· N_a = 0.16 T (4 : 1), a few mm from a strong pole, the iron saturates and the torque grows less than said here: a rod
lies along the field there all the same.

**The same on another machine.** The random numbers are PCG64's raw 64-bit words turned into fractions here, a stream that
numpy keeps; rod i has the same throw whatever the field or the number of taps. The angles are then the same to about 10⁻⁹
rad (rounding in the library's functions), but for a rod that lands within that of the edge between staying and sliding;
compare them to 10⁻⁶ rad, or as they are stored (a 16-bit angle is 5·10⁻⁵ rad).

Design: lfphys/sources/explore_AB3_2026-12-25_design.md, S29 §5.0, §6; prototype s29_card.py in
lfphys/sources/explore_AB3_2026-12-25/. Checks and numbers: lfphys/sources/permanent_magnet_2026-12-26.md."""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from scipy import constants as sc
from scipy.special import elliprf

from ...codes import coded
from ...core.em import magnetic_field as mf
from ...i18n import T

__all__ = ["Filing", "demagnetising_factors", "Filings", "settle", "drag"]

ABOUT = {
    "layer": "theories", "kind": "model",
    "title": T("Iron filings on a card: independent rods with friction, turned by the field when the card is tapped"),
    "statement": T("Each filing is a soft-iron ellipsoid lying on the card: the field turns it along its line with the torque "
                   "of its induced moment against sliding friction; a tap frees it for the time of a small hop, in which it "
                   "turns as a pendulum; rods thrown at random by a seed, their places and angles after any number of taps."),
    "validity": T("rods that do not act on one another (no chains, no piles), stay flat and in their places (marked where a "
                  "real one would stand up; the pull along the card is given apart), one length and shape for all, a field even "
                  "over a rod; iron far from saturation; what a tap does (a hop of 20 ms without spin) is an assumption that "
                  "decides how far from a wire the picture reaches"),
    "basis": ["J. A. Osborn, Phys. Rev. 67, 351 (1945) (the demagnetising factors of an ellipsoid; named, not read)",
              "NIST DLMF §22.19 (the pendulum by Jacobi's elliptic functions), §22.20(ii) (the amplitude by the "
              "arithmetic-geometric mean)"],
    "conflicts": [T("real filings: grains of many shapes and sizes that attract one another and chain; near a magnet they stand "
                    "up and gather at the poles"),
                  T("the usual picture of filings as lines of the field: a rod shows the field's direction at one place only")],
}

MU0 = sc.mu_0


def _bad(text, **data):
    return coded(ValueError(text), "filings.bad_input", **data)


def _least(name, v, least=0.0):
    v = mf._number(name, v)
    if v < least:
        raise _bad(T("iron filings: {name} must be {least:.6g} or more", name=name, least=least))
    return v


def _gravity(g):
    return _least(T("the free-fall acceleration"), g)


def demagnetising_factors(aspect: float) -> tuple[float, float]:
    """(N_a, N_b): along and across a prolate ellipsoid of revolution of the ratio ``aspect`` of its axes (≥ 1): N_a = (q
    arcosh(q)/√(q² − 1) − 1)/(q² − 1), N_a + 2N_b = 1."""
    q = _least(T("the ratio of the axes"), aspect, 1.0)
    e = q * q - 1.0
    if e < 1e-3:                                               # the series about the sphere
        Na = 1 / 3 - 2 * e / 15 + 8 * e * e / 105
    else:
        r = math.sqrt(e)
        Na = (q * math.asinh(r) / r - 1.0) / e
    return Na, 0.5 * (1.0 - Na)


class Filing:
    """A soft-iron rod: ``length`` (m), ``aspect`` (length over thickness, above 1), friction coefficient ``mu`` on the
    card, ``density`` (kg/m³). No maker prints a grain: 0.5–2 mm, 3–8 : 1, µ 0.2–0.5 are the band."""

    def __init__(self, length: float = 1e-3, aspect: float = 4.0, mu: float = 0.3, density: float = 7850.0):
        self.length, self.density = mf._number(T("a filing's length"), length, True), mf._number(T("the density"), density, True)
        self.aspect, self.mu = _least(T("the ratio of the axes"), aspect, 1.0), _least(T("the friction coefficient"), mu)
        self.Na, self.Nb = demagnetising_factors(self.aspect)
        if not self.aspect > 1.0:
            raise _bad(T("iron filings: a round grain has no direction; the ratio of the axes must be above 1"))
        self.volume = math.pi / 6 * self.length ** 3 / self.aspect ** 2
        self._shape = (1 / self.Na - 1 / self.Nb) / MU0        # torque per volume = B² sin 2θ/2 times this

    def threshold(self, g: float = sc.g) -> float:
        """The least field (T) in the card's plane that turns a rod without a tap, at the best angle, 45°: V B²/(2µ₀)(1/N_a −
        1/N_b) = µρVgl/4 (the weight spread evenly along the rod)."""
        return math.sqrt(0.5 * self.mu * self.density * _gravity(g) * self.length / self._shape)

    def rate(self, B):
        """The angular rate (1/s) of small free swings about the field B (T): I = ρVl²(1 + 1/q²)/20."""
        return np.abs(B) * math.sqrt(20.0 * self._shape / (self.density * self.length ** 2 * (1 + self.aspect ** -2)))

    def slide(self, theta, B, g: float = sc.g):
        """The angle from the field's line at which a rod let go at ``theta`` (−π/2 … π/2) on the card comes to rest: where
        |sin 2θ| ≤ (threshold/B)² it stays, else it slides (overdamped) to that edge."""
        with np.errstate(divide="ignore", invalid="ignore"):
            edge = 0.5 * np.arcsin(np.minimum((self.threshold(g) / np.abs(np.asarray(B, float))) ** 2, 1.0))
        a = np.abs(theta)
        return np.where((a > edge) & (a < 0.5 * math.pi - edge), np.copysign(edge, theta), theta)

    def hop(self, theta, B, t: float, rate=0.0):
        """The angle from the field's line (−π/2 … π/2) after a free flight of the time t (s) that begins at ``theta`` with
        the rate ``rate`` (rad/s): θ″ = −(w²/2) sin 2θ, w = ``rate(B)``. With κ² = θ₀′² + w² sin²θ₀: swinging (κ < w)
        sin θ = (κ/w) sin am(wt + u₀, κ/w); turning over (κ > w) θ = am(κt + u₀, w/κ)."""
        th, w, v = np.broadcast_arrays(np.asarray(theta, float), self.rate(B), np.asarray(rate, float))
        s, c2 = np.sin(th), np.cos(th) ** 2
        over = v * v - w * w * c2                              # below 0: it swings
        K2 = v * v + (w * s) ** 2
        swings = over < 0
        fast2 = np.where(swings, w * w, K2)
        with np.errstate(divide="ignore", invalid="ignore"):
            kc2 = np.where(fast2 > 0, np.abs(over) / fast2, 1.0)                           # 1 − k², without a cancellation
            sin0 = np.where(swings, np.where(K2 > 0, w * s / np.sqrt(K2), 0.0), s)         # of the amplitude at the start
            cos2 = np.where(swings, np.where(K2 > 0, v * v / K2, 1.0), c2)
        kc2 = np.clip(kc2, 1e-30, 1.0)
        u0 = sin0 * elliprf(cos2, cos2 + kc2 * sin0 ** 2, 1.0)                             # F(φ₀, k)
        phi = _amplitude(u0 + np.where(v < 0, -1.0, 1.0) * np.sqrt(fast2) * t, kc2)
        k2 = 1.0 - kc2
        return _fold(np.where(swings, np.arctan2(np.sqrt(k2) * np.sin(phi), np.sqrt(kc2 + k2 * np.cos(phi) ** 2)), phi))

    def stands(self, along, across, g: float = sc.g):
        """Whether a rod that lies along the field in the card's plane, ``along`` (T), would be raised on its end by the
        field's part ``across`` the card (T): (V/µ₀)(1/N_a − 1/N_b)|B∥B⊥| > ρVgl/2."""
        return self._shape * np.abs(np.asarray(along) * np.asarray(across)) > 0.5 * self.density * _gravity(g) * self.length


def _amplitude(u, kc2):
    """Jacobi's amplitude am(u, k) for the complementary modulus squared kc² = 1 − k² > 0, by the arithmetic-geometric mean
    and back (DLMF §22.20(ii)). By kc² and not by k² (``core.elliptic.ellipj``): a rod let go nearly across the field, and
    one that a tap nearly turns over, have k² nearer to 1 than a number near 1 can say; ``scipy.special.ellipj`` gives
    no value there."""
    a, b, ratios = np.ones_like(kc2), np.sqrt(kc2), []
    while np.max(np.abs(a - b), initial=0.0) > 1e-16 * np.max(a, initial=0.0) and len(ratios) < 12:
        ratios.append((a - b) / (a + b))
        a, b = 0.5 * (a + b), np.sqrt(a * b)
    phi = 2.0 ** len(ratios) * a * u
    for r in reversed(ratios):
        phi = 0.5 * (phi + np.arcsin(r * np.sin(phi)))
    return phi


def _fold(x):
    """An angle of a rod, which has no front: into (−π/2, π/2]."""
    return 0.5 * math.pi - np.mod(0.5 * math.pi - x, math.pi)


# ======================================================================================================================
# a card of filings
# ======================================================================================================================

def _fractions(entropy, n):
    """n fractions in (0, 1) from PCG64's raw words (53 bits each, their middle): the stream that numpy keeps for good."""
    raw = np.random.PCG64(np.random.SeedSequence(entropy)).random_raw(int(n))
    return ((raw >> np.uint64(11)).astype(float) + 0.5) * 2.0 ** -53


@dataclass(frozen=True)
class Filings:
    """Rods on a card: ``X`` (n, 3) their places (m), ``angle`` (n,) their directions in the card's plane from its first
    axis (rad, −π/2 … π/2), ``B`` (n, 3) the field there (T), ``field_angle`` its direction in the plane; ``stands`` (n,):
    a real rod would stand up here."""
    X: np.ndarray
    angle: np.ndarray
    B: np.ndarray
    field_angle: np.ndarray
    stands: np.ndarray

    @property
    def order(self) -> np.ndarray:
        """cos 2θ of every rod, θ its angle from the field's line: 1 along it, 0 on the average for rods thrown at
        random."""
        return np.cos(2 * (self.angle - self.field_angle))


def _card(size, centre, axes):
    size = mf._numbers(size)
    if size.shape != (2,) or not np.all(size > 0) or not np.all(np.isfinite(size)):
        raise _bad(T("iron filings: a card's size is two numbers above 0"))
    e = mf._numbers(axes)
    if e.shape != (2, 3) or np.max(np.abs(e @ e.T - np.eye(2)), initial=0.0) > 1e-9 or not np.all(np.isfinite(e)):
        raise _bad(T("iron filings: a card's axes are two unit vectors at a right angle"))
    return size, mf._vector(T("a centre"), centre), e


def settle(field, n: int = 1500, taps: int = 0, hop: float = 0.020, spin: float = 0.0, seed: int = 1, *,
           filing: Filing | None = None, size=(0.18, 0.12), centre=(0.0, 0.0, 0.0),
           axes=((1.0, 0.0, 0.0), (0.0, 1.0, 0.0)), g: float = sc.g) -> Filings:
    """``n`` rods (``filing``; None: 1 mm, 4 : 1, µ 0.3) thrown at random by ``seed`` on a horizontal card of the ``size``
    (m) with its middle at ``centre`` and its edges along ``axes``, in ``field`` (a source of ``core.em.magnetic_field``), after
    ``taps`` taps, each a flight of ``hop`` s that begins with a random rate of the rms ``spin`` (rad/s).

    A rod whose centre falls into a wire or a magnet that passes through the card, or on a place without a value, is
    thrown anew (the next of the seed's throws). The field is taken at the rods' centres."""
    f = Filing() if filing is None else filing
    if not isinstance(f, Filing):
        raise _bad(T("iron filings: the rod must be a Filing"))
    mf._is_field(field)
    n, taps, seed = (mf._number(name, v) for name, v in ((T("the number of rods"), n), (T("the number of taps"), taps),
                                                        (T("the seed"), seed)))
    if not (1 <= n <= 1e6 and 0 <= taps <= 1e5 and 0 <= seed < 2 ** 53) or any(v != int(v) for v in (n, taps, seed)):
        raise _bad(T("iron filings: the numbers of rods (1 to a million) and of taps and the seed are whole numbers, not below "
                     "0"))
    n, taps, seed = int(n), int(taps), int(seed)
    hop, spin = _least(T("a hop's time"), hop), _least(T("a tap's spin"), spin)
    size, centre, e = _card(size, centre, axes)

    many = n
    while True:                                                # throws until n of them lie on the card's free part
        u = _fractions([seed, 0], 3 * many).reshape(many, 3)
        X = centre + ((u[:, :2] - 0.5) * size) @ e
        B = field.B(X, "nan")
        free = np.all(np.isfinite(B), axis=1)
        if hasattr(field, "inside"):
            free &= ~field.inside(X)
        if np.sum(free) >= n:
            break
        if many >= 64 * n:
            raise coded(ValueError(T("iron filings: wires and magnets leave no room for the rods on the card")),
                        "filings.no_room")
        many *= 2
    i = np.nonzero(free)[0][:n]
    X, B = X[i], B[i]
    b1, b2, b3 = B @ e[0], B @ e[1], B @ np.cross(e[0], e[1])
    along = np.hypot(b1, b2)
    direction = _fold(np.arctan2(b2, b1))
    th = f.slide(_fold(math.pi * (u[i, 2] - 0.5) - direction), along, g)
    if taps and spin:
        r = _fractions([seed, 1], 2 * n * taps).reshape(taps, 2, n)
        rates = spin * np.sqrt(-2.0 * np.log(r[:, 0])) * np.cos(2 * math.pi * r[:, 1])       # Box and Muller
    for k in range(taps):
        th = f.slide(f.hop(th, along, hop, rates[k] if spin else 0.0), along, g)
    return Filings(X, _fold(direction + th), B, direction, f.stands(along, b3, g))


def drag(field, X, filing: Filing | None = None, axes=((1.0, 0.0, 0.0), (0.0, 1.0, 0.0)), step: float = 1e-5,
         g: float = sc.g) -> np.ndarray:
    """How hard the field's gradient pulls a rod that lies along the field at X (…, 3) along the card, over the friction that
    holds it: |F∥|/(µ(ρVg − F⊥)), F = ∇(V B∥²/2µ₀N_a + V B⊥²/2µ₀N_b), ⊥ upwards across the card. Above 1 a real rod slides
    (``settle`` leaves it); infinite where the field lifts it, and where it pulls at all if nothing holds the rod (µ = 0); 0
    where it does not pull. Central differences over ``step`` (m)."""
    f = Filing() if filing is None else filing
    _, _, e = _card((1.0, 1.0), (0.0, 0.0, 0.0), axes)
    e = np.vstack([e, np.cross(e[0], e[1])])
    Q, shape = mf._points(X)
    h = mf._number(T("the largest step"), step, positive=True)

    def energy(P):
        b = field.B(P) @ e.T
        return ((b[:, 0] ** 2 + b[:, 1] ** 2) / f.Na + b[:, 2] ** 2 / f.Nb) / (2 * MU0)
    F = np.stack([(energy(Q + h * v) - energy(Q - h * v)) / (2 * h) for v in e], -1)
    weight = f.density * _gravity(g)
    pull, held = np.hypot(F[:, 0], F[:, 1]), f.mu * np.maximum(weight - F[:, 2], 0.0)
    with np.errstate(divide="ignore", invalid="ignore"):
        out = np.where(held > 0, pull / held, np.where((pull > 0) | (F[:, 2] > weight), np.inf, 0.0))
    return out.reshape(shape[:-1])
