# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""A card's map of B as a drawing takes it: the part of B along the card at every node of a grid, its size on a logarithmic
scale and its direction, each in 16 bits (the size to 0.011 %, the direction to 0.003°); a node inside a wire or a magnet has
no value. And the filings' angles in 8 bits (to 0.35°)."""

from __future__ import annotations

import numpy as np

#: |B| from 10^LOW T over SPAN decades; the code NONE: no value there
LOW, SPAN, NONE = -7.5, 7.0, 65535
STEP = SPAN / (NONE - 1)


def nodes(half, step: float):
    """The grid's coordinates: (x (nx,), y (ny,)), symmetric about 0, ``half`` a multiple of ``step``."""
    n = [round(h / step) for h in half]
    return tuple(step * np.arange(-k, k + 1) for k in n)


def pack(Bx, By, none=None) -> dict:
    """{lb, dir}: uint16 codes of the fields (T), rows of y, x fastest."""
    b = np.hypot(Bx, By)
    bad = ~np.isfinite(b) if none is None else none | ~np.isfinite(b)
    with np.errstate(divide="ignore"):
        q = np.clip(np.round((np.log10(np.where(bad, 1.0, b)) - LOW) / STEP), 0, NONE - 1)
    d = np.round(np.arctan2(np.where(bad, 0.0, By), np.where(bad, 1.0, Bx)) / (2 * np.pi) * 65536) % 65536
    return {"lb": np.where(bad, NONE, q).astype(np.uint16).ravel(), "dir": np.where(bad, 0, d).astype(np.uint16).ravel()}


def unpack(lb, d):
    """(|B| (T; NaN for no value), the direction from +x (rad)) of the codes."""
    lb = np.asarray(lb, float)
    b = np.where(lb == NONE, np.nan, 10.0 ** (LOW + STEP * lb))
    return b, np.asarray(d, float) * 2 * np.pi / 65536


def pack_angles(angle) -> np.ndarray:
    """A rod's angle in the card (−π/2 … π/2: it has no head) as a byte, 180° over 256 steps."""
    return (np.round(np.asarray(angle) / np.pi * 256) % 256).astype(np.uint8)
