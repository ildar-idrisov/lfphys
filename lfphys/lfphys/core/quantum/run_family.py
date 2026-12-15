# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""One rule for comparing runs (RB1 design §4 C4): a family of time-dependent Schroedinger runs whose results are
differenced (R01: a run with a switched flux against its no-flux and its static-flux references; R03: a plate's eight
closures; R02: a base run against its continuations) ends at one common time, and every run's leftover is recorded.

Why: a pattern or a flux record accumulated up to the time a run happened to stop differs from the complete one by what
was still in the window; two runs stopped at different times differ by that alone, and a difference of runs is only as
good as their common end (RB1 design §3.2: the eight runs of a plate's κ, each stopped at its own norm threshold, gave
a null-test κ of 1.7×10⁻⁹ in the near field and 8×10⁻⁷ in the far field; with one common end time, 3×10⁻¹⁵).

The rule (``common_end``), in two passes:

1. every run is advanced in chunks of steps until its norm (the probability still in the window, the rest absorbed or
   recorded) is below ``tol``, or its time reaches ``t_max``; its time then is its t_tol, and its state is kept
   (``checkpoint``: an exact copy of everything that evolves);
2. the family's end is t_end = t_start + ``factor`` × (the largest t_tol − t_start): 1.1 by default, the slowest
   member's duration with a margin of a tenth of it, whatever the clock's origin (review R-E1, E1-4). t_start is the
   family's start, the earliest of its members' starts: a member's ``t_start`` if it has one, else the time its
   operator's clock started (``op.t0``, which a restore keeps: a run branched from another's state at a later step is
   that run from its start, skipping identical steps), else its time on entry. Every run is resumed from its checkpoint
   (``restore``) and advanced to its first step at or after t_end (members with different time steps end within one
   of their own steps of it).

A resumed run is the uninterrupted run bit for bit (the operator's state is its time and its absorbed record,
``SplitOperator.state``; a driven operator rebuilds its factors from the time, deterministically). ``check_leftover``
compares every run's leftover norm at the end with a limit set by the effect's scale (R03: 10⁻² κ²): a run that was
truncated (stopped before its norm fell, or never reaching ``tol`` before ``t_max``) is flagged, so a comparison is not
read where the runs are incomplete. The leftover's decay is in each run's ``history`` (time, norm) of both passes.

``WaveRun`` is a member for a wave and its ``SplitOperator`` (static or driven), with the time-integrated current
through grid planes (the trapezoid rule over the steps); any object with ``t``, ``dt``, ``advance(n)``, ``norm()``,
``checkpoint()`` and ``restore(state)`` can be a member (optionally ``t_start``, or an ``op`` with ``t0``). This module
is numerics: the end time and the leftover of the core's integrator, no physics of its own.
"""

from __future__ import annotations

import math

import numpy as np

from lfphys.i18n import T

from .. import backend
from . import schrodinger_nd as S

ABOUT = {
    "layer": "core", "kind": "numerics",
    "title": T("Comparing runs: one end time for a family and the probability left in the window"),
    "statement": T("Runs that are compared by their differences end at one common time: from their common start, 1.1 × "
                   "the time the slowest of them takes until less than a set probability is left in the window, "
                   "reached in two passes with an exact (bit-identical) resume; every run's leftover is recorded and "
                   "checked against the effect's scale."),
    "validity": T("numerics: the end time and the leftover of the runs of the time-dependent Schrödinger equation; the "
                  "limit on the leftover (the effect's scale) is the caller's"),
    "basis": [T("RB1 design (2026-12-14), §4 C4 and §3.2: the common end time of R03's runs")],
    "conflicts": [],
}


class WaveRun:
    """A member of a family: a wave ``psi`` evolved by ``op`` (a ``schrodinger_nd.SplitOperator``), with the current
    through grid planes integrated in time by the trapezoid rule over the steps (``planes``: (axis, index) pairs;
    ``flux[k]``: per point of plane k, the integral of j over time, the current with A at each step's time for a driven
    operator). ``history``: (t, norm) after every ``advance``."""

    def __init__(self, op: S.SplitOperator, psi, planes=(), order: int = 8, name: str = ""):
        self.op, self.name, self.order = op, name, int(order)
        self.planes = [(int(a), int(i)) for a, i in planes]
        self.psi = op.put(psi)
        self._J = [op.flux(self.psi, a, i, self.order) for a, i in self.planes]
        self.flux = [np.zeros_like(j) for j in self._J]
        self.history = [(op.t, op.norm(self.psi))]

    @property
    def t(self) -> float:
        return self.op.t

    @property
    def dt(self) -> float:
        return self.op.dt

    @property
    def t_start(self) -> float:
        """The run's start: the time its operator's clock started (kept by ``restore``)."""
        return self.op.t0

    def advance(self, n: int = 1):
        op = self.op
        for _ in range(max(0, int(n))):
            self.psi = op.step(self.psi, 1)
            if self.planes:
                J = [op.flux(self.psi, a, i, self.order) for a, i in self.planes]
                for k in range(len(J)):
                    self.flux[k] += 0.5 * (self._J[k] + J[k]) * op.dt
                self._J = J
        self.history.append((op.t, op.norm(self.psi)))

    def norm(self) -> float:
        return self.op.norm(self.psi)

    def absorbed(self) -> float:
        a = self.op.absorbed()
        return 0.0 if a is None else float(a.sum())

    def checkpoint(self) -> dict:
        """An exact copy of everything that evolves: the wave, the operator's state, the flux records."""
        return {"psi": backend.to_numpy(self.psi).copy(), "op": self.op.state(),
                "flux": [f.copy() for f in self.flux], "J": [j.copy() for j in self._J],
                "history": list(self.history)}

    def restore(self, st: dict):
        self.psi = self.op.put(st["psi"])
        self.op.set_state(st["op"])
        self.flux = [np.array(f) for f in st["flux"]]
        self._J = [np.array(j) for j in st["J"]]
        self.history = list(st["history"])


def start_of(run) -> float:
    """A member's start: its ``t_start``, else its operator's ``t0``, else its time ``t`` now."""
    t = getattr(run, "t_start", None)
    if t is None:
        t = getattr(getattr(run, "op", None), "t0", None)
    return float(run.t if t is None else t)


def common_end(runs, tol: float, t_max: float, factor: float = 1.1, chunk: int = 20) -> dict:
    """The two passes of the module's rule over ``runs`` (members: ``WaveRun`` or alike, each where it enters: at its
    start, or later for a run branched from another's state). Returns {"t_start", "t_end", "tol", "factor", "runs":
    [{"name", "t_start", "t_tol", "reached", "t", "steps", "leftover", "history"}]}, the runs advanced to the common end
    t_end = t_start + factor (max t_tol − t_start), t_start the earliest member's start (``start_of``); "reached": the
    norm fell below ``tol`` before ``t_max`` (else t_tol = the time reached, and ``check_leftover`` flags the run)."""
    if not (tol > 0 and factor >= 1 and chunk >= 1 and math.isfinite(t_max)):
        raise ValueError(T("common end: tol > 0, factor ≥ 1, a chunk of at least one step and a finite t_max"))
    runs = list(runs)
    starts = [start_of(r) for r in runs]
    if not runs or any(not (math.isfinite(t0) and t0 <= r.t) for t0, r in zip(starts, runs)):
        raise ValueError(T("common end: at least one run, each starting (t_start) at or before its time on entry"))
    t_start = min(starts)
    info, saved = [], []
    for r, t0 in zip(runs, starts):  # pass 1
        reached = r.norm() < tol
        while not reached and r.t < t_max:
            r.advance(min(int(chunk), max(1, int(math.ceil((t_max - r.t) / r.dt - 1e-9)))))
            reached = r.norm() < tol
        info.append({"name": getattr(r, "name", ""), "t_start": t0, "t_tol": r.t, "reached": bool(reached)})
        saved.append(r.checkpoint())
    t_end = t_start + factor * (max(i["t_tol"] for i in info) - t_start)
    for r, st, i in zip(runs, saved, info):  # pass 2: resume each run from its checkpoint
        r.restore(st)
        n = int(math.ceil((t_end - r.t) / r.dt - 1e-9))
        while n > 0:
            k = min(int(chunk), n)
            r.advance(k)
            n -= k
        i.update({"t": r.t, "steps": getattr(getattr(r, "op", None), "n", None), "leftover": r.norm(),
                  "history": list(getattr(r, "history", []))})
    return {"t_start": t_start, "t_end": t_end, "tol": tol, "factor": factor, "runs": info}


def check_leftover(result: dict, limit: float) -> list[dict]:
    """Every run's leftover norm against ``limit`` (the effect's scale times the share allowed, e.g. 10⁻² κ²):
    [{"name", "leftover", "limit", "reached", "ok"}]; not ok when the leftover exceeds the limit or the run never
    reached ``tol`` (a truncated run)."""
    out = []
    for i in result["runs"]:
        ok = bool(i["reached"]) and i["leftover"] <= limit
        out.append({"name": i["name"], "leftover": i["leftover"], "limit": float(limit), "reached": i["reached"],
                    "ok": ok})
    return out
