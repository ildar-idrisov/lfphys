# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Field lines as a drawing takes them: cut to the picture's window, thinned to 0.05 mm, packed as whole hundredths of a
millimetre. The lines themselves are ``core.em.magnetic_field.field_line``'s."""

from __future__ import annotations

import numpy as np

#: a drawn line's points are whole multiples of this (m), and it leaves the computed one by no more than this
UNIT, THIN = 1e-5, 5e-5


def thin(P, tol: float = THIN):
    """The points of the polyline P (n, 2) that keep it within ``tol`` (Douglas and Peucker)."""
    keep = np.zeros(len(P), bool)
    keep[[0, -1]] = True
    todo = [(0, len(P) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2:
            continue
        d, q = P[b] - P[a], P[a + 1:b] - P[a]
        l2 = float(d @ d)
        t = np.clip(q @ d / l2, 0.0, 1.0) if l2 > 0 else np.zeros(len(q))
        e = np.hypot(*(q - t[:, None] * d).T)
        k = int(np.argmax(e))
        if e[k] > tol:
            k += a + 1
            keep[k] = True
            todo += [(a, k), (k, b)]
    return P[keep]


def rounded(ln, field, turn: float = 0.05):
    """The points (n, 3) of ``field_line``'s line with more of them where it bends: between two neighbours, whose places and
    directions (B's) are known, the cubic through both (Hermite's, in the line's own length); pieces turning by less than ``turn``
    (rad) stay as they are."""
    X, s = ln.X, ln.s
    B = field.B(X, "nan")
    with np.errstate(invalid="ignore", divide="ignore"):
        U = B / np.linalg.norm(B, axis=1)[:, None]
    out = [X[:1]]
    for a, b, u, v, h in zip(X[:-1], X[1:], U[:-1], U[1:], np.diff(s)):
        c = float(u @ v) if np.all(np.isfinite(u)) and np.all(np.isfinite(v)) else 1.0
        m = max(1, int(np.ceil(np.arccos(np.clip(c, -1.0, 1.0)) / turn))) if c > 0 else 1
        t = (np.arange(1, m + 1) / m)[:, None]
        out.append(b[None] if m == 1 else (1 + 2 * t) * (1 - t) ** 2 * a + t * (1 - t) ** 2 * h * u + t * t * (3 - 2 * t) * b
                   + t * t * (t - 1) * h * v)
    return np.concatenate(out)


def cut(P, half):
    """The pieces of the polyline P (n, 2) inside |x| ≤ half[0], |y| ≤ half[1], each ended on the window's edge."""
    h = np.asarray(half, float)
    out, now = [], []
    inside = np.all(np.abs(P) <= h, axis=1)

    def edge(p, q):  # p inside, q outside: where the way leaves the window
        d = q - p
        with np.errstate(divide="ignore", invalid="ignore"):
            t = np.where(d > 0, (h - p) / d, np.where(d < 0, (-h - p) / d, np.inf))
        return p + min(1.0, float(np.min(t))) * d
    for k in range(len(P)):
        if inside[k]:
            if not now and k:
                now = [edge(P[k], P[k - 1])]
            now.append(P[k])
        elif now:
            now.append(edge(now[-1], P[k]))
            out.append(np.array(now))
            now = []
    if len(now) > 1:
        out.append(np.array(now))
    return out


def pack(polylines) -> dict:
    """{first: where each line begins (n + 1), xy: whole hundredths of a millimetre} of the polylines [(m, 2)], in m."""
    pts = [thin(np.asarray(p, float)) for p in polylines if len(p) > 1]
    first = np.concatenate([[0], np.cumsum([len(p) for p in pts])]).astype(np.int32)
    xy = np.concatenate(pts) if pts else np.zeros((0, 2))
    return {"first": first, "xy": np.round(xy / UNIT).astype(np.int16)}


def to_null(ln, field, room: float = 2e-3, deep: float = 0.01):
    """``field_line``'s line from its seed (s = 0) to where B vanishes, if it meets such a place: half-way between two like poles
    the line along the axis arrives there, and where it goes on, only the rounding of the last digits decides. B vanishes
    where |B| is below ``deep`` of its values ``room`` (m) before and after, both: 20 µm off the place at most. (The lines beside
    the axis pass it at millimetres and keep more than half.)"""
    b, s = np.linalg.norm(field.B(ln.X, "nan"), axis=1), ln.s
    k = np.nonzero(b < deep * np.minimum(np.interp(s - room, s, b), np.interp(s + room, s, b)))[0]
    i, j = max(k[s[k] < 0], default=0), min(k[s[k] > 0], default=len(s) - 1)
    return type(ln)(ln.X[i:j + 1], s[i:j + 1], "null" if i else ln.start, "null" if j < len(s) - 1 else ln.end)


def drawn(lines, field, half) -> list:
    """The pieces of ``field_line``'s lines inside the window ``half``, seen along z, each as far as B has a direction."""
    return [q for ln in lines for q in cut(rounded(to_null(ln, field), field)[:, :2], half)]
