# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Iron filings and small compasses on a card round a current (Explore «Field pictures»; design Part B §5.0): LD's straight
wire through the card, its loop of 80 mm and its coil drawn out to 15 cm standing half above and half below it. The card is
horizontal, 18 × 12 cm, x to the east, y to the north; the axes of the loop and the coil lie in it along x."""

from __future__ import annotations

import math
from functools import lru_cache

import numpy as np

from lfphys.core.em import magnetic_field as mf
from lfphys.theories.models import iron_filings as fil

from . import kit
from . import lines as LN
from . import maps as M

SOURCES = ("wire", "loop", "coil")
COIL_LENGTH = 0.15
HALF = (0.09, 0.06)
STEP = 0.003
RODS, HOP, HOP_BAND, SEED = 3000, 0.020, (0.010, 0.040), 1
TURNED = 10.0  # degrees: a rod this near to the field's line counts as turned along it
#: the flux function's step between neighbouring lines of the straight wire (T·m): at 5 A each circle has twice the radius of
#: the one before it
DA = mf.MU0 * 5.0 / (2 * math.pi) * math.log(2.0)
R0 = 0.005


def source(name: str, I: float):
    if name == "wire":
        h = 0.5 * kit.WIRE["length"]
        return mf.Filament([(0, 0, -h), (0, 0, h)], I, radius=0.5 * kit.WIRE["diameter"])
    if name == "loop":
        return mf.Coil.of_turns(0.5 * kit.LOOP["diameter"], [0.0], I, (0, 0, 0), (1, 0, 0), wire_radius=0.5 * kit.LOOP["wire"])
    return kit.stretched(COIL_LENGTH, I)


def field(name: str, I: float, earth: bool) -> mf.Field:
    parts = [source(name, I)]
    if earth:
        parts.append(mf.Uniform((0.0, kit.horizontal("moscow"), 0.0)))
    return mf.Field(parts)


def card_map(f) -> dict:
    """B along the card at the nodes, and which of them lie inside a wire."""
    x, y = M.nodes(HALF, STEP)
    X, Y = np.meshgrid(x, y)
    P = np.stack([X, Y, np.zeros_like(X)], -1)
    B = f.B(P, "nan")
    return {"x": x, "y": y, "B": B, "inside": f.inside(P)}


# --- the filings ---------------------------------------------------------------------------------------------------------
def filings(f, taps: int, hop: float = HOP) -> fil.Filings:
    return fil.settle(f, RODS, taps, hop, 0.0, SEED, size=(2 * HALF[0], 2 * HALF[1]))


def turned(rods: fil.Filings) -> float:
    """The share of the rods within ``TURNED`` degrees of the field's line; thrown at random: 2·TURNED/180."""
    return float(np.mean(rods.order >= math.cos(2 * math.radians(TURNED))))


def order(B: float, taps: int, hop: float = HOP) -> float:
    """⟨cos 2θ⟩ of rods thrown at every angle alike in a uniform field B (T) after ``taps`` taps."""
    f = fil.Filing()
    th = (np.arange(601) + 0.5) / 601 * math.pi - 0.5 * math.pi
    b = np.full_like(th, B)
    th = f.slide(th, b)
    for _ in range(taps):
        th = f.slide(f.hop(th, b, hop), b)
    return float(np.mean(np.cos(2 * th)))


@lru_cache(maxsize=None)
def half_field(taps: int, hop: float = HOP) -> float:
    """The field (T) in which rods reach half of the full order after ``taps`` taps."""
    lo, hi = 1e-6, 0.1
    for _ in range(24):
        mid = math.sqrt(lo * hi)
        lo, hi = (mid, hi) if order(mid, taps, hop) < 0.5 else (lo, mid)
    return math.sqrt(lo * hi)


def reach(I: float, B: float) -> float:
    """The distance (m) from the middle of the straight wire at which its field is B: µ₀I/2πr · h/√(h² + r²), h half its
    length."""
    h, k = 0.5 * kit.WIRE["length"], mf.MU0 * abs(I) / (2 * math.pi * B)
    # r √(h² + r²) = k h: r² = (−h² + √(h⁴ + 4k²h²))/2
    return math.sqrt(0.5 * (math.hypot(h * h, 2 * k * h) - h * h))


def at_surface(I: float) -> float:
    """The straight wire's field (T) at its surface, the largest one on the card."""
    h, r = 0.5 * kit.WIRE["length"], 0.5 * kit.WIRE["diameter"]
    return mf.MU0 * abs(I) / (2 * math.pi * r) * h / math.hypot(h, r)


# --- the lines -------------------------------------------------------------------------------------------------------------
def flux_function(I: float, H: float, x, y=0.0):
    """ψ (T·m) of the straight wire (its middle in the card) and a field H to the north: B = ∇ψ × ẑ in the card."""
    h, r = 0.5 * kit.WIRE["length"], np.hypot(x, y)
    return mf.MU0 * I / (2 * math.pi) * np.arcsinh(h / r) - H * np.asarray(x, float)


def _wire_lines(I: float, H: float) -> list:
    """The level lines of ψ at equal steps ``DA``, one of them the wire's own circle of ``R0``: the lines' density is |B| all
    over the card. Without the Earth they are circles."""
    level0 = float(flux_function(I, 0.0, R0))
    if H == 0.0:
        out, k = [], 0
        ph = np.linspace(0.0, 2 * math.pi, 181) * math.copysign(1.0, I)
        while True:
            u = (level0 - math.copysign(k * DA, I)) / (mf.MU0 * I / (2 * math.pi))
            r = 0.5 * kit.WIRE["length"] / math.sinh(u) if u > 0 else math.inf
            if r > math.hypot(*HALF):
                return out
            out.append(np.stack([r * np.cos(ph), r * np.sin(ph)], -1))
            k += 1
    # every level line crosses the east–west axis through the wire (ψ is even in y): its crossings are the seeds
    span = 0.25
    seeds = []
    for side in (-1.0, 1.0):
        x = side * np.geomspace(R0, span, 4000)
        v = (flux_function(I, H, x) - level0) / DA
        for i in range(len(x) - 1):
            a, b = sorted((v[i], v[i + 1]))
            for k in range(math.ceil(a - 1e-12), math.floor(b - 1e-12) + 1):
                lo, hi, up = x[i], x[i + 1], v[i + 1] > v[i]
                for _ in range(50):
                    mid = 0.5 * (lo + hi)
                    past = float(flux_function(I, H, mid) - level0) / DA > k
                    lo, hi = (lo, mid) if past == up else (mid, hi)
                seeds.append(0.5 * (lo + hi))
    f = field("wire", I, True)
    out, done = [], []
    lines = mf.field_line(f, [(s, 0.0, 0.0) for s in seeds], 1.2, both=True, tol=1e-8)
    for s, ln in zip(seeds, lines):
        if any(abs(s - q) < 1e-6 for q in done):
            continue
        P = ln.X[:, :2]
        i = np.nonzero(P[:-1, 1] * P[1:, 1] <= 0)[0]  # where it crosses the axis: the other seed of a closed line
        t = P[i, 1] / np.where(P[i, 1] == P[i + 1, 1], 1.0, P[i, 1] - P[i + 1, 1])
        cross = P[i, 0] + t * (P[i + 1, 0] - P[i, 0])
        done += [q for q in seeds if len(cross) and np.min(np.abs(cross - q)) < 1e-4]
        out += LN.cut(P, HALF)
    return out


#: a line of the loop and the coil is followed in pieces of CHUNK until it leaves the card, runs into a turn's copper or comes
#: within MEET of a part of itself that lies more than APART back along it; never farther than LONGEST (m)
CHUNK, MEET, APART, LONGEST = 0.05, 1.2e-3, 8e-3, 1.5


def _meets(q, P) -> bool:
    """Whether the point q lies within ``MEET`` of the polyline P (n, 2; its last point the one before q) but for the
    last ``APART`` of it."""
    back = np.cumsum(np.hypot(*np.diff(np.vstack([P, q]), axis=0).T)[::-1])[::-1]  # from q back to every point of P
    m = back[1:] > APART
    A, d = P[:-1][m], (P[1:] - P[:-1])[m]
    if not len(A):
        return False
    t = np.clip(np.sum((q - A) * d, 1) / np.maximum(np.sum(d * d, 1), 1e-30), 0.0, 1.0)
    return float(np.min(np.hypot(*(A + t[:, None] * d - q).T))) < MEET


def followed(ways, p) -> np.ndarray:
    """The line (n, 2) in the card through p, followed along the field and against it. A line of B has no end; but in the
    plane of the card a line of the current's field and the Earth's together does not close round a turn either: it winds round
    it again and again, each time a little farther out. So it is drawn to where it leaves the card, runs into copper or comes
    back to itself. ``ways``: the field and the same field reversed."""
    P = np.array([p], float)
    for f in ways:
        run, on = 0.0, True
        while on and run < LONGEST:
            ln, = mf.field_line(f, P[-1:], CHUNK, tol=1e-6)
            on = ln.end == "length"
            for q in ln.X[1:]:
                met = _meets(q[:2], P[:, :2])
                run += float(np.linalg.norm(q - P[-1]))
                P = np.vstack([P, q])
                if met or np.any(np.abs(q[:2]) > HALF):
                    on = False
                    break
        P = P[::-1]
    return P[:, :2]


def _coil_lines(name: str, I: float, earth: bool) -> list:
    """Lines through the disc of the loop, or of the coil's middle, at equal flux between neighbouring surfaces of revolution
    (of the current's own field). With the Earth's field the lines of the whole field through the same places and through places
    every 15 mm along the card's southern and northern edges, each where no line passes yet."""
    s = source(name, abs(I))
    a = 0.5 * (kit.LOOP if name == "loop" else kit.COIL)["diameter"]
    X, _ = mf.flux_seeds(s, (0.0, 0.0, 0.0), (0.0, 0.9 * a, 0.0), 7, about=((0.0, 0.0, 0.0), (1.0, 0.0, 0.0)))
    seeds = [X[0], *(q for p in zip(X[1:], X[1:] * (1.0, -1.0, 1.0)) for q in p)]
    f = field(name, I, earth)
    if not earth:
        return [q for ln in mf.field_line(f, seeds, 0.45, both=True, tol=1e-7) for q in LN.cut(ln.X[:, :2], HALF)]
    ways, out = (f, mf.Field([source(name, -I), mf.Uniform((0.0, -kit.horizontal("moscow"), 0.0))])), []
    edges = [(x, e * HALF[1], 0.0) for e in (-1.0, 1.0) for x in np.arange(-0.0825, 0.09, 0.015)]
    for places, room in ((seeds, 0.0025), (edges, 0.006)):
        for p in places:
            if all(float(np.min(np.hypot(*(q - np.asarray(p)[:2]).T))) >= room for q in out):
                out += LN.cut(followed(ways, p), HALF)
    return out


@lru_cache(maxsize=None)
def lines(name: str, I: float, earth: bool) -> dict:
    H = kit.horizontal("moscow") if earth else 0.0
    return LN.pack(_wire_lines(I, H) if name == "wire" else _coil_lines(name, I, earth))


# --- one place read against a formula ---------------------------------------------------------------------------------------
def reading(name: str, I: float) -> tuple[float, float]:
    """(|B| (T) of the current alone 20 mm from the wire, in the middle of the loop or of the coil; the formula's: an endless
    wire µ₀I/2πd, a loop µ₀I/2a, a long coil µ₀NI/L)."""
    p = (0.020, 0.0, 0.0) if name == "wire" else (0.0, 0.0, 0.0)
    b = float(np.linalg.norm(source(name, I).B(p)))
    ref = {"wire": mf.MU0 * abs(I) / (2 * math.pi * 0.020), "loop": mf.MU0 * abs(I) / kit.LOOP["diameter"],
           "coil": mf.MU0 * kit.COIL["turns"] * abs(I) / COIL_LENGTH}[name]
    return b, ref
