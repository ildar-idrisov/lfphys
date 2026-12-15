# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""lfphys.core.quantum.run_family (RB1 design §4 C4): one end time for a family of runs that are differenced, by two
passes with a resume that is the uninterrupted run bit for bit, and the leftover check that flags a truncated run; the
margin is a tenth of the slowest run's duration from the family's start, whatever the clock's origin, and members that
enter later (branched from another run's state) keep the family's start (review R-E1, E1-4)."""

from __future__ import annotations

import math

import numpy as np
import pytest

from lfphys.core.quantum import run_family as RF
from lfphys.core.quantum import schrodinger_nd as S

G = S.Grid((96, 96), 0.25)
W = sum(S.absorbing_layer(G, a, s, 3.0, 5.0) for a in (0, 1) for s in ("low", "high"))
TUBE = S.flux_tube(2 * math.pi, (-2.0, 0.0), 0.5)


def _member(kind: str, k0: float = 3.0, name: str = "") -> RF.WaveRun:
    """A packet (sigma 1.2, wavenumber k0 along z, from z = -4) in a window with absorbers on every face, a flux tube
    at (-2, 0): no flux, half a quantum held, or half a quantum switched on at t = 0.53 (inside a step); the current
    through the plane z = 1 recorded."""
    c = (0.0, -4.0)
    psi = G.gaussian(c, (0.0, k0), (1.2, 1.2))
    base = S.Hamiltonian(G, W=W)
    if kind == "none":
        H = base
    elif kind == "static":
        H = S.DrivenHamiltonian(base, A_terms=[(TUBE, S.constant(0.5))])
        psi = psi * np.exp(1j * 0.5 * TUBE.gauge(G, c))
    else:
        H = S.DrivenHamiltonian(base, A_terms=[(TUBE, S.switch(0.53, 0.0, 0.5))])
    op = S.SplitOperator(H, 0.01, track_absorbed=True, force_cpu=True, why="test")
    iz = int(np.argmin(np.abs(G.axes[1] - 1.0)))
    return RF.WaveRun(op, psi, planes=[(1, iz)], order=16, name=name or kind)


def _family():
    return [_member("none"), _member("static"), _member("switch"), _member("none", 2.2, "slow")]


def test_common_end_and_a_resume_equal_to_the_uninterrupted_run():
    """Pass 1 stops each run at its own time to norm < tol; the end is 1.1 x the slowest one's; pass 2 resumes each
    from its checkpoint. Every run then equals the same run made in one go, bit for bit (wave, absorbed record,
    current through the plane); a checkpoint restored into a freshly built member continues identically too."""
    runs = _family()
    res = RF.common_end(runs, tol=1e-4, t_max=50.0, chunk=7)
    slow = max(r["t_tol"] for r in res["runs"])
    assert res["t_end"] == pytest.approx(1.1 * slow) and res["runs"][3]["t_tol"] == slow
    assert res["runs"][0]["t_tol"] < 0.8 * slow   # the slow member sets the end
    for r, info in zip(runs, res["runs"]):
        assert info["reached"] and r.t >= res["t_end"] - 1e-12 and r.t < res["t_end"] + r.dt
        assert info["leftover"] <= 1e-4 and info["leftover"] == r.norm()
        fresh = _member(*({"none": ("none",), "static": ("static",), "switch": ("switch",),
                           "slow": ("none", 2.2, "slow")}[info["name"]]))
        fresh.advance(r.op.n)
        assert fresh.op.n == r.op.n
        assert np.array_equal(fresh.psi, r.psi) and np.array_equal(fresh.op.acc, r.op.acc)
        assert np.array_equal(fresh.flux[0], r.flux[0])
    a = _member("switch")
    a.advance(40)
    st = a.checkpoint()
    b = _member("switch")
    b.restore(st)
    a.advance(60)
    b.advance(60)
    c = _member("switch")
    c.advance(100)
    for x in (a, b):
        assert np.array_equal(x.psi, c.psi) and np.array_equal(x.op.acc, c.op.acc)
        assert np.array_equal(x.flux[0], c.flux[0])
        assert x.op.t == c.op.t


def test_the_leftover_check_flags_a_truncated_run():
    """A family whose t_max stops the slow member before its norm falls below tol: that run is not reached and is
    flagged; the others pass. A limit below a run's leftover flags it too."""
    ok = RF.common_end(_family(), tol=1e-4, t_max=50.0, chunk=7)
    assert all(c["ok"] for c in RF.check_leftover(ok, 1e-4))
    slow_t = max(r["t_tol"] for r in ok["runs"])
    fast_t = ok["runs"][0]["t_tol"]
    tmax = 0.5 * (fast_t + slow_t)
    cut = RF.common_end(_family(), tol=1e-4, t_max=tmax, chunk=7)
    flags = {c["name"]: c for c in RF.check_leftover(cut, 1e-4)}
    assert not flags["slow"]["ok"] and not flags["slow"]["reached"] and flags["slow"]["leftover"] > 1e-4
    assert flags["none"]["ok"] and flags["static"]["ok"] and flags["switch"]["ok"]
    tight = RF.check_leftover(ok, 1e-3 * min(r["leftover"] for r in ok["runs"]))
    assert not any(c["ok"] for c in tight)
    with pytest.raises(ValueError):
        RF.common_end(_family(), tol=0.0, t_max=10.0)


def _static(t0: float, k0: float, name: str) -> RF.WaveRun:
    """A packet in the window with absorbers on every face, no flux, the operator's clock started at ``t0``."""
    op = S.SplitOperator(S.Hamiltonian(G, W=W), 0.01, track_absorbed=True, force_cpu=True, why="test", t0=t0)
    return RF.WaveRun(op, G.gaussian((0.0, -4.0), (0.0, k0), (1.2, 1.2)), name=name)


def test_the_margin_is_a_tenth_of_the_duration_whatever_the_clock():
    """The same family (static runs: only the clock's origin differs) from t0 = 0, 40 and -3 ends 1.1 x the slowest
    run's duration after its start, with the same margin and the same steps (before review R-E1's E1-4 the end was
    1.1 x the absolute time: margins 4.06, 8.06, 3.76 for the review's family)."""
    out = {}
    for t0 in (0.0, 40.0, -3.0):
        res = RF.common_end([_static(t0, 3.0, "fast"), _static(t0, 2.2, "slow")], tol=1e-3, t_max=t0 + 50.0, chunk=7)
        slow = max(r["t_tol"] for r in res["runs"])
        assert res["t_start"] == t0 and all(r["t_start"] == t0 and r["reached"] for r in res["runs"])
        assert abs((res["t_end"] - t0) - 1.1 * (slow - t0)) < 1e-9
        out[t0] = (slow - t0, res["t_end"] - slow, [r["steps"] for r in res["runs"]])
    dur, margin, steps = out[0.0]
    assert margin == pytest.approx(0.1 * dur, abs=1e-12) and margin > 1.0
    for t0 in (40.0, -3.0):
        assert abs(out[t0][0] - dur) < 1e-9 and abs(out[t0][1] - margin) < 1e-9 and out[t0][2] == steps, out


class _Declared:
    """A member without an operator (duck-typed) that declares its start: a ``WaveRun``'s interface, ``op`` hidden."""

    def __init__(self, run: RF.WaveRun, t_start: float):
        self._r, self.name, self.t_start = run, run.name, t_start

    t = property(lambda self: self._r.t)
    dt = property(lambda self: self._r.dt)

    def advance(self, n=1):
        self._r.advance(n)

    def norm(self):
        return self._r.norm()

    def checkpoint(self):
        return self._r.checkpoint()

    def restore(self, st):
        self._r.restore(st)


def test_members_that_enter_later_keep_the_familys_start():
    """R01's world branches each switched run from the no-flux run's state at the last step boundary before its switch
    (the same run from t = 0, its identical steps skipped), so the members enter at different times. Their start is
    the family's: the operator's clock (``op.t0``, kept by the restore) or a declared ``t_start``. The end and every
    run then equal those of the unbranched family bit for bit. A start after the time on entry is refused."""
    ref = _family()
    plain = RF.common_end(ref, tol=1e-4, t_max=50.0, chunk=7)
    base = _member("none")
    base.advance(50)                        # the switch is at t = 0.53: step 50 ends before it
    switched = _member("switch")
    switched.restore(base.checkpoint())     # a switched run branched from the no-flux run at step 50
    base.advance(3)                         # the no-flux run itself enters later still
    slow = _Declared(_member("none", 2.2, "slow"), 0.0)
    slow.advance(21)                        # no operator to ask: its declared start counts (21: the chunks align)
    runs = [base, _member("static"), switched, slow]
    assert [round(r.t, 9) for r in runs] == [0.53, 0.0, 0.5, 0.21]
    res = RF.common_end(runs, tol=1e-4, t_max=50.0, chunk=7)
    assert res["t_start"] == 0.0 and res["t_end"] == plain["t_end"]
    for r, q in zip(runs, ref):
        r = getattr(r, "_r", r)
        assert r.op.n == q.op.n and np.array_equal(r.psi, q.psi) and np.array_equal(r.op.acc, q.op.acc)
        assert np.array_equal(r.flux[0], q.flux[0])
    late = _Declared(_member("none"), 0.3)
    with pytest.raises(ValueError):
        RF.common_end([late], tol=1e-4, t_max=5.0)
    with pytest.raises(ValueError):
        RF.common_end([], tol=1e-4, t_max=5.0)
