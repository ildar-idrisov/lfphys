# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The kit's bar magnets alone, in pairs, joined and cut (Explore «Magnets», Lab work parts 2 and 3; design Part B §4.1, §5):
every bar with its material's own curve, cell by cell (``theories.models.permanent_magnet``), and with its history. The bars lie
flat, their 6 mm along z, in the plane z = 0; the first to the west, the second to the east of it or north of it. The Earth's
field is left out."""

from __future__ import annotations

import math
from functools import lru_cache

import numpy as np

from lfphys.core.em import magnetic_field as mf
from lfphys.theories.models import iron_filings as fil
from lfphys.theories.models import permanent_magnet as pm

from . import kit
from . import lines as LN
from . import maps as M

#: how the pair lies and what it has been through: the second bar's axis, where it lies, and whether like poles were pushed
#: together first
ARRANGEMENTS = {"ns": (1, "end", False), "nn": (-1, "end", False), "nn_after": (-1, "end", True),
                "alike": (1, "side", False), "alike_after": (1, "side", True), "opposite": (-1, "side", False)}
GAPS = (1.0, 5.0, 10.0, 20.0, 50.0, 100.0)  # mm; 0: the second bar taken away
#: how near like poles end to end were pushed (mm). For NdFeB no nearer than 2 mm: 1 mm apart their field at the end cells reaches
#: the end of the maker's curve (−846 of −860 kA/m on the default cells, −861 on finer ones), and what a bar keeps beyond it no
#: sheet says
NEAR = {"alnico": 1.0, "ferrite": 1.0, "ndfeb": 2.0}
CARD_Z, HALF, STEP = 0.006, (0.12, 0.08), 0.004
RODS, TAPS, HOP, SEED = 3000, 30, 0.020, 1
BEFORE = 0.050


@lru_cache(maxsize=None)
def fresh(material: str, grade: str | None = None) -> pm.BarMagnet:
    """One bar by itself, magnetised to saturation and taken out of the magnetiser, at 0, its north pole to the east."""
    a, = pm.equilibrate(kit.bar(material, axis=(1, 0, 0), side=(0, 0, 1), grade=grade))
    return a


def _places(arrangement: str, gap_mm: float):
    turn, how, _ = ARRANGEMENTS[arrangement]
    g = 1e-3 * gap_mm
    d = 0.5 * (kit.BAR[2] + g) if how == "end" else 0.5 * (kit.BAR[1] + g)
    p = (d, 0.0, 0.0) if how == "end" else (0.0, d, 0.0)
    return tuple(-v for v in p), p, (float(turn), 0.0, 0.0)


def near(material: str, arrangement: str) -> float:
    """How near (mm) the like poles were pushed in the arrangements with a history."""
    return NEAR[material] if ARRANGEMENTS[arrangement][1] == "end" else 1.0


def beyond_curve(material: str, arrangement: str, gap_mm: float) -> bool:
    """Whether the point lies where the maker's curve says nothing (``NEAR``)."""
    turn, how, _ = ARRANGEMENTS[arrangement]
    return how == "end" and turn < 0 and 0 < gap_mm < NEAR[material]


def together(a, b, arrangement: str, gap_mm: float) -> list:
    """The two bars (in the states they have) brought to this arrangement: the state they take there."""
    p, q, axis = _places(arrangement, gap_mm)
    return pm.equilibrate([a.at(p, (1, 0, 0), (0, 0, 1)), b.at(q, axis, (0, 0, 1))])


@lru_cache(maxsize=None)
def pair(material: str, arrangement: str, gap_mm: float, grade: str | None = None) -> tuple:
    """The bars of one point: a pair ``gap_mm`` apart, or (gap 0) the first bar alone after the second was taken away."""
    a = fresh(material, grade)
    if ARRANGEMENTS[arrangement][2]:
        pushed = _pushed(material, arrangement, grade)
        if gap_mm == near(material, arrangement):
            return pushed
        bars = pushed
    else:
        bars = (a, a)
    if gap_mm == 0:
        return tuple(pm.equilibrate(bars[0].at((0, 0, 0)))) if ARRANGEMENTS[arrangement][2] else (a,)
    return tuple(together(*bars, arrangement, gap_mm))


@lru_cache(maxsize=None)
def _pushed(material: str, arrangement: str, grade: str | None = None) -> tuple:
    a = fresh(material, grade)
    return tuple(together(a, a, arrangement, near(material, arrangement)))


# --- pieces: joined and cut (Lab work part 3) ---------------------------------------------------------------------------------
#: what lies on the table: (how many bars' iron it is, its length in bars)
PIECES = {"one": (1.0, 1.0), "end2": (2.0, 2.0), "side2": (2.0, 1.0), "flat2": (2.0, 1.0), "opposite2": (2.0, 1.0),
          "half": (0.5, 0.5), "halves": (1.0, 1.0), "quarter": (0.25, 0.25), "taken": (1.0, 1.0)}


@lru_cache(maxsize=None)
def _cut(material: str, n: int, grade: str | None = None) -> pm.BarMagnet:
    a, = pm.equilibrate(kit.bar(material, axis=(1, 0, 0), side=(0, 0, 1), length=kit.BAR[2] / n, grade=grade))
    return a


@lru_cache(maxsize=None)
def pieces(material: str, piece: str, grade: str | None = None) -> tuple:
    """The magnets on the table, each in the state its history left it in."""
    a = fresh(material, grade)
    t, w, L = kit.BAR
    if piece == "one":
        return (a,)
    if piece in ("half", "quarter"):
        return (_cut(material, 2 if piece == "half" else 4, grade),)
    if piece == "halves":
        c = _cut(material, 2, grade)
        return tuple(pm.equilibrate([c.at((s * 0.25 * L, 0, 0)) for s in (-1, 1)]))
    p, axis = {"end2": ((0.5 * L, 0, 0), 1.0), "side2": ((0, 0.5 * w, 0), 1.0), "flat2": ((0, 0, 0.5 * t), 1.0),
               "opposite2": ((0, 0.5 * w, 0), -1.0), "taken": ((0, 0.5 * w, 0), 1.0)}[piece]
    q = tuple(-v for v in p)
    two = pm.equilibrate([a.at(q), a.at(p, (axis, 0, 0), (0, 0, 1))])
    return tuple(two) if piece != "taken" else tuple(pm.equilibrate(two[0].at((0, 0, 0))))


def total(bars) -> float:
    """The moment of them all along x (A·m²)."""
    return float(sum(b.moment[0] for b in bars))


def force(bars, arrangement: str) -> float | None:
    """The force between two bars (N), > 0 when they attract; None for one bar."""
    if len(bars) < 2:
        return None
    k = 0 if ARRANGEMENTS[arrangement][1] == "end" else 1
    return -float(pm.pull(bars[1], bars[0])[k])


def moment(bar) -> float:
    return float(np.linalg.norm(bar.moment))


def left(bar) -> float:
    """The moment (A·m²) the bar has when it is taken away from everything in its present state."""
    return moment(pm.equilibrate(bar.at((0, 0, 0)))[0])


def east_end(bars) -> float:
    """x (m) of the eastern end of the bars."""
    return max(b.centre[0] + 0.5 * b.size[2] for b in bars)


def beyond(bars, far: float = BEFORE) -> tuple[float, float]:
    """(x (m) of the place, B (T) along x there): ``far`` beyond the eastern end of the bars, on their common middle line."""
    x = east_end(bars) + far
    return x, float(mf.Field(list(bars)).B((x, 0.0, 0.0))[0])


# --- the card -------------------------------------------------------------------------------------------------------------
def card_height(bars) -> float:
    """The card (m above the middle plane): 3 mm above the bars' upper faces."""
    return max(b.centre[2] for b in bars) + CARD_Z


def card_map(bars) -> dict:
    x, y = M.nodes(HALF, STEP)
    X, Y = np.meshgrid(x, y)
    B = mf.Field(list(bars)).B(np.stack([X, Y, np.full_like(X, card_height(bars))], -1))
    return {"x": x, "y": y, "B": B}


def filings(bars) -> fil.Filings:
    return fil.settle(mf.Field(list(bars)), RODS, TAPS, HOP, 0.0, SEED, size=(2 * HALF[0], 2 * HALF[1]), centre=(0, 0, card_height(bars)))


def not_flat(bars, rods) -> tuple[float, float]:
    """The shares of the rods that would stand up on end, and that would stand up or slide to a pole."""
    slide = fil.drag(mf.Field(list(bars)), rods.X) > 1.0
    return float(np.mean(rods.stands)), float(np.mean(rods.stands | slide))


# --- the lines in the bars' middle plane ---------------------------------------------------------------------------------------
def _outline(bar, north: bool, off: float = 2e-4, m: int = 400) -> tuple:
    """Places round the bar's northern (southern) half in the plane z = 0, ``off`` outside it, and the outward normals: along
    one side from its middle, over the pole's face, back along the other side."""
    L, W = 0.5 * bar.size[2] + off, 0.5 * bar.size[1] + off
    u = bar.axis[:2] * (1.0 if north else -1.0)
    v = np.array([-u[1], u[0]])
    corners = [(0.0, -W), (L, -W), (L, W), (0.0, W)]
    pts, nrm = [], []
    for (a, b), k, e in zip(zip(corners[:-1], corners[1:]), (2 * m, m, 2 * m), (-v, u, v)):
        t = 0.5 * (1 - np.cos((np.arange(k) + 0.5) / k * math.pi))  # denser at the edges
        pts.append(np.outer(a[0] + t * (b[0] - a[0]), u) + np.outer(a[1] + t * (b[1] - a[1]), v))
        nrm.append(np.broadcast_to(e, (k, 2)))
    P, N = np.concatenate(pts) + bar.centre[:2], np.concatenate(nrm)
    return P, N


def _seeds(field, bar, north: bool, n: int) -> np.ndarray:
    """``n`` places on that outline with equal flux (per unit depth) between neighbours; the middle one is left out where another
    magnet covers the pole's face: its line runs inside the two, and either edge of the joint would be as good a place for it."""
    P, N = _outline(bar, north)
    B = np.nan_to_num(field.B(np.column_stack([P, np.zeros(len(P))]), "nan"))[:, :2]
    out = np.maximum(np.sum(B * N, 1) * (1.0 if north else -1.0), 0.0)
    out[field.inside(np.column_stack([P, np.zeros(len(P))]))] = 0.0  # where another magnet touches this one
    ds = np.hypot(*np.diff(P, axis=0).T)
    c = np.concatenate([[0.0], np.cumsum(0.5 * (out[1:] + out[:-1]) * ds)])
    want = (np.arange(n) + 0.5) / n * c[-1]
    lo, hi = (np.interp(want + d * c[-1], c, np.arange(len(c))) for d in (-1e-6, 1e-6))
    want = want[hi - lo < 0.5 * len(c) / 5]  # (the face is a fifth of the outline's places)
    return np.stack([np.interp(want, c, P[:, k]) for k in (0, 1)], -1)


def lines(bars, n: int = 13, length: float = 0.7) -> list:
    """The polylines in the middle plane: ``n`` from the northern half of every bar, at equal flux between them (the
    middle one left out where another magnet covers the pole's face: ``_seeds``); and from the southern halves those
    lines that come from outside the picture, so that none is drawn twice."""
    f = mf.Field(list(bars))
    out = []
    for b in bars:
        s = _seeds(f, b, True, n)
        ln = mf.field_line(f, np.column_stack([s, np.zeros(len(s))]), length, tol=1e-5, max_turn=0.2)
        out += LN.drawn(ln, f, HALF)
    for b in bars:
        s = _seeds(f, b, False, n)
        for q in mf.field_line(f, np.column_stack([s, np.zeros(len(s))]), length, both=True, tol=1e-5, max_turn=0.2):
            if q.start != "magnet":
                out += LN.drawn([q], f, HALF)
    return out
