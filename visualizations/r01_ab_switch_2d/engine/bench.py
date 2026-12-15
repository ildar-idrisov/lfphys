# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""r01 bench: r12's double slit with an Aharonov-Bohm flux that changes in time (RB1 design
``lfphys/sources/explore_RB1_2026-12-14_design.md`` §1, R01-E5). No physics of its own: the wave is evolved by
``lfphys.core.quantum.schrodinger_nd`` (a ``DrivenHamiltonian``: the tube's A(r, t) = s(t) A_1(r) with a closed-form
profile s, a knot inside a step splitting it), runs that are compared end at one time
(``lfphys.core.quantum.run_family``), the references are ``lfphys.theories.approx.ab_line_integral`` (the first-order
line integral along the paths and four literal readings of published formulas); the plate, the absorbers, the packet
and the fringe estimator are r12's (``r12_double_slit_2d.engine.apparatus``).

Units of the computation (r12's): lengths in the de Broglie wavelength lambda of the packet's mean momentum, hbar = m =
1, so k0 = 2 pi, v0 = 2 pi, E0 = 2 pi^2, and a time unit is m lambda^2 / hbar of the particle. The flux s(t) is in flux
quanta Phi_0 = h/|q|; the tube's vector potential is A_1 of one flux quantum with the sign of the particle's charge
(r12's convention), q = +1 in the Hamiltonian.

**The passage** t_p = -z_src / v0: the packet's centre crosses the plate's middle plane at the mean speed (a set-up
time, not a consequence of the run). Switch times and ramps are given relative to it in units of d/v0.

**The packet is prepared at t = 0 in the flux present then** (the gauge factor exp(i q s(0) Lambda), Lambda the line
integral of A_1 from the packet's centre): its kinetic momentum is hbar k0 along z whatever the flux. A schedule that
changes before t = 0 is refused (the packet would be prepared in a flux already changing).

**A family** (``Family``) is the runs a screen compares: the switched (or ramped) runs, the run without flux and the
run with the flux static from before the preparation, on the main grid, and on the companion's grid (r12's: 1.2 times
coarser with 2 dt, or 1.2 times finer when the coarser one would not resolve the wall's edges) the run without flux
and some of the switched runs, whose differences estimate the numerical error from above. A run that is switched at
t_s > 0 is, before t_s, the run without flux, bit for bit (the zero flux takes the free kinetic factor, as the static
operator without A): it starts from that run's state at the last step boundary at or before its first knot (a
``branch``), which saves the steps before it and changes no bit (``tests/test_r01_ab_switch_2d.py``). Every run of a family ends
at one common time (``run_family.common_end``: 1.1 × the slowest run's time to a norm below ``END_TOL``) and its
leftover is checked.

**What is measured** (r12's estimator, ``apparatus.fringes``): the fringes near the axis (|x| ≤ 2 periods, Hann
window) of the time-integrated flux through the screen's face, their phase and visibility; F = the phase difference
from the run without flux over the static shift 2 pi s_1 sign(q) (F is defined modulo 1/s_1): the family's runs, in
their order (switch times or ramps increasing), on one continuous branch from the static value 1, as the line
integral's mixture is put, so that the two are compared afterwards and a departure of any size would show (review R-W,
W-12); V/V0 = the visibility over that of the run without flux. The same per arrival-time bin of BIN (the
time-resolved current near the axis, r13's way): F(t_arr), with the line integral on the same arrivals; a bin's F is
taken on the branch nearest the line integral's in that bin (a bin's phase alone has no neighbour to follow).
"""

from __future__ import annotations

import math

import numpy as np

from lfphys.core.quantum import run_family as RF
from lfphys.core.quantum import schrodinger_nd as S
from lfphys.i18n import T
from lfphys.theories.approx import ab_line_integral as LI
from lfviz.errors import Refusal
from r12_double_slit_2d.engine import apparatus as AP

K0, V0_SPEED, E0 = AP.K0, AP.V0_SPEED, AP.E0
DT_E0 = 0.1            # E0 dt = 0.1 rad per step (r12's)
FLUX_ORDER = 32        # the screen's current by a centred difference of this order (r12's; order 8 errs 0.7 % at λ/5)
COMP_GRID = 1.2        # the companion's grid step relative to the run's (r12's rule), its time step 2 dt
END_TOL = 1e-4         # a run's end (run_family pass 1): less than this probability left in the window
END_FACTOR = 1.1       # the family's common end: this times the slowest run's time to END_TOL
LEFTOVER_LIMIT = 1e-4  # every run's leftover at the common end must be below this (F's effect scale ~1e-3)
BIN = 0.1              # arrival-time bins at the screen (units of the computation; D-R01's prototype)
BIN_MIN = 1e-3         # a bin with less than this share of the near-axis arrivals gets no F of its own
LEAD_D = 4.5           # the packet's centre starts at least this many d before the plate: the earliest switch of the
                       # screens, 4 d/v before the passage, then comes after the packet is prepared
PERIODS = 2.0          # the fringe window: |x| <= PERIODS fringe periods (r12's estimator)
SWITCHES_DV = (-4.0, -2.0, -1.0, -0.5, -0.25, 0.0, 0.25, 0.5, 1.0, 2.0, 4.0)  # «Switch time», (t_s - t_p) v/d
RAMPS_DV = (0.25, 1.0, 2.0, 4.0, 8.0)                                          # «Ramp», tau v/d
COMP_SWITCHES_DV = (-1.0, 0.0, 1.0)  # the switched runs that also run on the companion's grid (the steepest part)
COMP_RAMPS_DV = (1.0,)
QUICK_SWITCHES_DV = (-1.0, 0.0, 1.0)  # parameter ``family`` "quick": a quick look (and the framework's tests)
QUICK_RAMPS_DV = (1.0, 4.0)
QUICK_COMP_DV = (0.0,)
CURVE_DV = np.round(np.linspace(-5.0, 5.0, 81), 6)  # the line integral's and the readings' F(t_s), V/V0(t_s) curves


class Geometry(AP.Geometry):
    """r12's geometry (``apparatus.Geometry``) with the packet's centre at least ``lead`` d before the plate (``lead``
    0: r12's own rule, 4.5 sigma_z + w/2 + 1 before the plate's middle, as D-R01's runs)."""

    def __init__(self, a, d, w, L, sigma_x, sigma_z, h, edge=0.2, lead=LEAD_D):
        super().__init__(a, d, w, L, sigma_x, sigma_z, h, edge=edge)
        self.lead = float(lead)
        z = -self.lead * self.d
        if z < self.z_src:
            self.z_src = z
            self.z_min = self.z_src - 4.0 * self.sz - AP.ABS_W

    @property
    def t_pass(self) -> float:
        """The passage: the packet's centre at the plate's middle plane at the mean speed (units of the computation)."""
        return -self.z_src / V0_SPEED

    @property
    def tube_radius(self) -> float:
        """r12's tube: a Gaussian field of radius min(w, (d - a)/2)/6, below e⁻⁹ of its peak at the plate's faces."""
        return min(self.w, 0.5 * (self.d - self.a)) / 6.0

    @property
    def period(self) -> float:
        """The fringe period λL'/d near the axis (L' = L − w/2 from the plate's exit face), lambda = 1."""
        return (self.L - 0.5 * self.w) / self.d

    def t_end_estimate(self) -> float:
        """An upper estimate of the time until the wave has left the window (r12's, from the geometry)."""
        return (abs(self.z_src) + self.L + 4 * self.sz + 2 * self.screen_half) / V0_SPEED


def companion_step(geo: Geometry) -> float:
    """r12's companion grid: 1.2 times coarser, or 1.2 times finer when the coarser one would not resolve the edges."""
    h = geo.h
    return COMP_GRID * h if COMP_GRID * h <= geo.edge * (1 + 1e-9) else h / COMP_GRID


# --- schedules ------------------------------------------------------------------------------------------------------
KINDS = ("switch", "off", "ramp", "static", "none")


def schedule(kind: str, s1: float, geo: Geometry, ts_dv: float = 0.0, tau_dv: float = 1.0,
             shape: str = "linear") -> S.Profile:
    """The flux s(t) in flux quanta: ``switch`` 0 → s1 at t_p + ts_dv d/v; ``off`` s1 → 0 then; ``ramp`` 0 → s1 over
    tau = tau_dv d/v centred on the passage (``shape`` linear or sin²); ``static`` s1 from before the preparation;
    ``none`` no flux."""
    v, t_p, d = V0_SPEED, geo.t_pass, geo.d
    if kind == "static":
        return S.constant(float(s1))
    if kind == "none":
        return S.constant(0.0)
    if kind == "switch":
        return S.switch(t_p + ts_dv * d / v, 0.0, float(s1))
    if kind == "off":
        return S.switch(t_p + ts_dv * d / v, float(s1), 0.0)
    if kind == "ramp":
        tau = float(tau_dv) * d / v
        f = S.sin2_rise if shape == "sin2" else S.ramp
        return f(t_p - 0.5 * tau, tau, 0.0, float(s1))
    raise ValueError(T("unknown schedule of the flux: {k}", k=str(kind)))


def first_knot(p: S.Profile) -> float | None:
    """The profile's first moment of change (None for a constant)."""
    ks = [float(k) for k in p.knots]
    return min(ks) if ks else None


def profile_samples(p: S.Profile, t0: float, t1: float, n: int = 200) -> dict:
    """The schedule sampled for drawing: a uniform grid over [t0, t1] and every knot with a point just before it (the
    set-up the run applies, not a consequence)."""
    ts = set(np.linspace(t0, t1, n).tolist())
    for k in p.knots:
        if t0 <= k <= t1:
            ts.update({float(k), float(k) - 1e-9 * max(1.0, abs(t1 - t0))})
    tt = np.array(sorted(ts))
    return {"t": [float(x) for x in tt], "s": [float(x) for x in np.atleast_1d(p(tt))]}


def check_schedule(p: S.Profile):
    """Refuse a schedule that changes before the packet is prepared (t < 0)."""
    k = first_knot(p)
    if k is not None and k < 0:
        raise Refusal(T("the flux would change {dt:.3g} time units before the packet is prepared: the packet would be "
                        "prepared in a flux already changing", dt=-k),
                      T("choose a later switch time, a shorter ramp, or start the packet farther from the plate "
                        "(“Packet's start before the plate”)"))


# --- one grid's bench -----------------------------------------------------------------------------------------------
class Bench:
    """The plate, the absorbers, the tube and the screen on one grid of step h (the run's or the companion's)."""

    def __init__(self, geo: Geometry, h: float, dt: float, charge_sign: float = -1.0, V0: float = 4.0):
        self.geo, self.dt = geo, float(dt)
        self.g = g = geo.grid(h)
        self.h = float(g.d[0])
        self.W = geo.absorbers(g)
        self.V = float(V0) * E0 * geo.plate(g)
        self.sign = float(np.sign(charge_sign)) or 1.0
        self.A1 = S.flux_tube(2 * math.pi * self.sign, (0.0, 0.0), geo.tube_radius, axes=(0, 1))
        self.base = S.Hamiltonian(g, V=self.V, W=self.W, q=1.0)
        self.iL = int(np.argmin(np.abs(g.axes[1] - geo.L)))
        self.zL = float(g.axes[1][self.iL])
        xs = g.axes[0]
        self.xs = xs
        self.near = np.abs(xs) <= PERIODS * geo.period + 1e-9
        self.x_near = xs[self.near]
        self.regions = geo.regions(g, self.zL)
        self.centre = (0.0, geo.z_src)
        self._gauge = None

    def drive(self, p: S.Profile) -> S.DrivenHamiltonian:
        return S.DrivenHamiltonian(self.base, A_terms=[(self.A1, p)])

    def packet(self, p: S.Profile) -> np.ndarray:
        """r12's Gaussian packet prepared at t = 0 in the flux s(0) (its kinetic momentum hbar k0 along z)."""
        geo, g = self.geo, self.g
        psi = g.gaussian(self.centre, (0.0, K0), (geo.sx, geo.sz))
        s0 = float(p(0.0))
        if s0:
            if self._gauge is None:
                self._gauge = self.A1.gauge(g, self.centre)
            psi = psi * np.exp(1j * s0 * self._gauge)
        return psi


# --- a run of a family ----------------------------------------------------------------------------------------------
class Member:
    """One run of a family (a member for ``run_family.common_end``): the wave on its bench under the schedule ``p``,
    with the time-integrated current through the screen's face (per cell, every x: r12's rectangle rule over the
    steps, the current with A at each step's end) and the current near the axis per arrival-time bin of BIN."""

    def __init__(self, name: str, bench: Bench, p: S.Profile, key=None):
        self.name, self.bench, self.p, self.key = name, bench, p, key
        self.op = S.SplitOperator(bench.drive(p), bench.dt, track_absorbed=True, force_cpu=True)
        self.psi = self.op.put(bench.packet(p))
        self.P = np.zeros(bench.g.shape[0])
        self.bins: dict[int, np.ndarray] = {}
        self.history = [(self.op.t, self.op.norm(self.psi))]
        self.branched_at = 0

    @property
    def t(self) -> float:
        return self.op.t

    @property
    def dt(self) -> float:
        return self.op.dt

    def step(self):
        op, b = self.op, self.bench
        self.psi = op.step(self.psi, 1)
        J = op.flux(self.psi, 1, b.iL, FLUX_ORDER)
        self.P += J * op.dt * b.h
        k = int(op.t / BIN)
        row = self.bins.get(k)
        if row is None:
            row = self.bins[k] = np.zeros(int(b.near.sum()))
        row += J[b.near] * op.dt

    def advance(self, n: int = 1):
        for _ in range(max(0, int(n))):
            self.step()
        self.history.append((self.op.t, self.op.norm(self.psi)))

    def norm(self) -> float:
        return self.op.norm(self.psi)

    def absorbed(self) -> float:
        a = self.op.absorbed()
        return 0.0 if a is None else float(a.sum())

    def checkpoint(self) -> dict:
        return {"psi": np.array(self.op.get(self.psi), copy=True), "op": self.op.state(), "P": self.P.copy(),
                "bins": {k: v.copy() for k, v in self.bins.items()}, "history": list(self.history)}

    def restore(self, st: dict):
        self.psi = self.op.put(np.array(st["psi"], copy=True))
        self.op.set_state(st["op"])
        self.P = st["P"].copy()
        self.bins = {k: v.copy() for k, v in st["bins"].items()}
        self.history = list(st["history"])

    def bin_arrays(self, n_bins: int) -> np.ndarray:
        out = np.zeros((n_bins, int(self.bench.near.sum())))
        for k, v in self.bins.items():
            if 0 <= k < n_bins:
                out[k] = v
        return out


def branch_step(p: S.Profile, dt: float) -> int:
    """The last step boundary n strictly before the profile's first knot k (n dt < k, the time as the operator counts
    it; 0 for a constant or a knot at the start). Strictly: a step that ends exactly at a switch takes its current with
    the flux after the switch (the profile is right-continuous), which the run without flux did not; a knot a sliver
    below a boundary stays inside the run's own steps (review R-W, W-13: the earlier rule floor(k/dt (1 + 1e-12) +
    1e-9) put a knot less than 1e-9 of a step below a boundary after the branch)."""
    k = first_knot(p)
    if k is None or k <= 0:
        return 0
    n = int(math.floor(k / dt))
    while n > 0 and n * dt >= k:
        n -= 1
    while (n + 1) * dt < k:
        n += 1
    return max(n, 0)


def branches_from_none(p: S.Profile) -> bool:
    """Whether a run under ``p`` is the run without flux until its first knot (no flux before it and at the
    preparation): only then can it start from that run's state."""
    k = first_knot(p)
    return k is not None and k > 0 and float(p.before) == 0.0 and float(p(0.0)) == 0.0


def make_branches(base: Member, specs, log=None) -> list[Member]:
    """Members that are the run ``base`` (no flux) until their first knot: ``specs`` = [(name, profile, key)]; each
    starts from ``base``'s state at its branch step. ``base`` is advanced through the branch steps on the way. A
    profile with a flux before its first knot (a switch off, a static flux) is not the run without flux there: its run
    starts at t = 0 on its own (``branches_from_none``)."""
    order = sorted(specs, key=lambda s: branch_step(s[1], base.dt))
    out = {}
    for name, p, key in order:
        if not branches_from_none(p):
            out[name] = Member(name, base.bench, p, key)
            if log:
                log(f"{name}: from the start (a flux before its first change)")
            continue
        n_b = branch_step(p, base.dt)
        while base.op.n < n_b:
            base.step()
        m = Member(name, base.bench, p, key)
        m.restore({"psi": base.op.get(base.psi), "op": base.op.state(), "P": base.P, "bins": base.bins,
                   "history": [(base.op.t, base.op.norm(base.psi))]})
        m.branched_at = n_b
        out[name] = m
        if log:
            log(f"branch {name} at step {n_b} (t = {base.op.t:.4g})")
    base.history.append((base.op.t, base.op.norm(base.psi)))
    return [out[name] for name, _, _ in specs]


# --- the fringes ----------------------------------------------------------------------------------------------------
def fringes(x, P, period: float) -> tuple[float, float]:
    """(visibility, phase) of the fringes near the axis (r12's windowed Fourier estimator)."""
    return AP.fringes(np.asarray(x, float), np.asarray(P, float), period, PERIODS)


def shift(phi: float, phi0: float, s1: float, sign: float, near: float | None = None) -> float:
    """F = (phi - phi0) / (2 pi s1 sign(q)), taken modulo 2 pi in the phase, on the branch nearest ``near`` (F is
    defined modulo 1/s1)."""
    F = math.remainder(phi - phi0, 2 * math.pi) / (2 * math.pi * s1 * sign)
    if near is not None and math.isfinite(near):
        per = 1.0 / abs(s1)
        F += per * round((near - F) / per)
    return F


def continuous_branch(F, s1: float, start: float | None = None) -> np.ndarray:
    """A sequence of shifts F (each defined modulo 1/s1) on one continuous branch (no step larger than half a period),
    anchored at the branch nearest ``start`` for the first value."""
    per = 1.0 / abs(float(s1))
    F = np.asarray(F, float)
    if not len(F):
        return F
    out = np.unwrap(F, period=per)
    if start is not None and math.isfinite(start):
        out = out + per * round((start - out[0]) / per)
    return out


class Family:
    """The runs a screen compares, run to one end and analysed (the module's docstring).

    ``members``: [(name, profile, key)] of the switched or ramped runs; the run without flux ("none") and the run with
    the flux static ("static") are added; ``comp_keys``: the keys of the members that also run on the companion's grid
    (the run without flux always does). ``analyse()`` gives every member's F, V/V0, F per arrival bin, the companion's
    error and the references (the line integral and the literal readings on the run's own arrivals)."""

    def __init__(self, geo: Geometry, s1: float, members, comp_keys=(), charge_sign: float = -1.0, V0: float = 4.0,
                 log=None):
        self.geo, self.s1, self.log = geo, float(s1), log
        self.dt = DT_E0 / E0
        self.main = Bench(geo, geo.h, self.dt, charge_sign, V0)
        self.comp = Bench(geo, companion_step(geo), 2 * self.dt, charge_sign, V0)
        self.sign = self.main.sign
        for _, p, _ in members:
            check_schedule(p)
        self.specs = list(members)
        self.comp_keys = tuple(comp_keys)
        self.result = None
        self.t_max = 3.0 * geo.t_end_estimate()

    def run(self):
        """Every run to the common end (``run_family.common_end``)."""
        none = Member("none", self.main, S.constant(0.0), "none")
        static = Member("static", self.main, S.constant(self.s1), "static")
        switched = make_branches(none, self.specs, self.log)
        none_c = Member("none_c", self.comp, S.constant(0.0), "none")
        cspecs = [(n + "_c", p, k) for n, p, k in self.specs if k in self.comp_keys]
        comp = make_branches(none_c, cspecs, self.log)
        runs = [none, static, *switched, none_c, *comp]
        res = RF.common_end(runs, END_TOL, self.t_max, factor=END_FACTOR)
        self.runs = {r.name: r for r in runs}
        self.end = res
        self.leftover = RF.check_leftover(res, LEFTOVER_LIMIT)
        return res

    # analysis ---------------------------------------------------------------------------------------------------------
    def _pattern(self, m: Member):
        b = m.bench
        return fringes(b.x_near, m.P[b.near] / b.h, self.geo.period)

    def analyse(self) -> dict:
        geo, s1, sign = self.geo, self.s1, self.sign
        R = self.runs
        none, none_c = R["none"], R["none_c"]
        V0n, ph0 = self._pattern(none)
        V0c, ph0c = self._pattern(none_c)
        n_bins = 1 + max(max(m.bins) for m in R.values() if m.bins)
        Jn = none.bin_arrays(n_bins)
        w = np.clip(Jn.sum(axis=1), 0.0, None)
        w = w / w.sum()
        keep = np.flatnonzero(w >= BIN_MIN * w.max())
        t_bins = (np.arange(n_bins) + 0.5) * BIN
        phb0 = np.array([fringes(none.bench.x_near, Jn[i], geo.period)[1] if i in set(keep) else np.nan
                         for i in range(n_bins)])
        Vb0 = np.array([fringes(none.bench.x_near, Jn[i], geo.period)[0] if i in set(keep) else np.nan
                        for i in range(n_bins)])
        paths = LI.bench_paths(geo.d, self.main.zL)
        out = {"t_bins": t_bins[keep], "w": w[keep], "V0": V0n, "phase0": ph0, "members": {}}
        names = ["static"] + [n for n, _, _ in self.specs]
        lis = {n: LI.pattern(R[n].p, t_bins[keep], w[keep], paths, V0_SPEED, s1, t_emit=0.0) for n in names}
        # F is defined modulo 1/s1 (a whole quantum: modulo 1): the line integral's mixture of the family's runs and the
        # runs' own F, each in the runs' order (switch times or ramps increasing), on one continuous branch from the
        # static value 1 (the mixture's own branch jumps where V/V0 is small), the two put there independently and
        # compared afterwards (review R-W, W-12: F taken on the branch nearest the line integral's could not show a
        # departure of more than half a period); the static run on the branch nearest 1
        F_cont = continuous_branch([float(lis[n]["F_mix"]) for n in names[1:]], s1, start=1.0)
        for n, f in zip(names[1:], F_cont):
            lis[n]["F_mix"] = f
        pats = {n: self._pattern(R[n]) for n in names}
        F_runs = continuous_branch([shift(pats[n][1], ph0, s1, sign) for n in names[1:]], s1, start=1.0)
        F_of = {"static": shift(pats["static"][1], ph0, s1, sign, 1.0), **dict(zip(names[1:], F_runs))}
        for name in names:
            m = R[name]
            li = lis[name]
            lit = LI.readings_pattern(m.p, 0.0, t_bins[keep], w[keep], s1)
            V, ph = pats[name]
            F = float(F_of[name])
            J = m.bin_arrays(n_bins)
            Fb, Vb = [], []
            for j, i in enumerate(keep):
                vb, pb = fringes(m.bench.x_near, J[i], geo.period)
                Fb.append(shift(pb, phb0[i], s1, sign, li["F"][j]))
                Vb.append(vb / Vb0[i])
            rec = {"F": F, "V_rel": V / V0n, "V": V, "phase": ph, "F_li": float(li["F_mix"]),
                   "V_li": float(li["V_rel"]), "F_bins": np.array(Fb), "V_bins": np.array(Vb),
                   "F_li_bins": np.asarray(li["F"], float),
                   "readings": {k: {"F": float(v["F_mix"]), "V_rel": float(v["V_rel"])} for k, v in lit.items()},
                   "P_near": m.P[m.bench.near] / m.bench.h}
            mc = R.get(name + "_c")
            if mc is not None:
                Vc, phc = self._pattern(mc)
                Fc = shift(phc, ph0c, s1, sign, F)
                rec["F_comp"], rec["V_rel_comp"] = Fc, Vc / V0c
                rec["F_err"], rec["V_err"] = abs(F - Fc), abs(V / V0n - Vc / V0c)
            out["members"][name] = rec
        errs = [r for r in out["members"].values() if "F_err" in r]
        out["F_err"] = max((r["F_err"] for r in errs), default=float("nan"))
        out["V_err"] = max((r["V_err"] for r in errs), default=float("nan"))
        out["P_none"] = none.P[none.bench.near] / none.bench.h
        out["x_near"] = self.main.x_near
        self.result = out
        return out


# --- real interferometers: the line integral and the literal readings at their scale (closed form) -----------------
#: (id, label, kinetic energy eV, d at the flux m, source → flux m, flux → detector m): D-R01's table
#: (``lfphys/sources/explore_RB1_2026-12-14/r01_scales.py``; design §1.4), every estimated value named in its label
#: (review R-W, W-6); Bach et al.'s d is the published geometry (NJP 15, 033018 (2013): «two 62-nm-wide slits with a
#: center-to-center separation of 272 nm», 600 eV; D-R01's table took the arXiv v1 text's 280 nm)
REAL_SETUPS = [
    ("bach", T("Bach et al. 2013: double slit, 600 eV, d = 272 nm, as a scale only: no flux (distances estimated)"),
     600.0, 272e-9, 0.47, 0.5),
    ("biprism", T("Möllenstedt–Bayh biprism with a 12 µm coil, 40 keV (energy, d and distances estimated)"), 40e3, 30e-6,
     0.3, 0.3),
    ("tonomura", T("Tonomura et al. 1986: toroid, 150 keV (energy, d and distances estimated)"), 150e3, 10e-6, 0.3, 0.5),
    ("becker60", T("Becker et al. 2019: Ni rod, 60 keV (d and distances estimated)"), 60e3, 2e-6, 0.3, 0.5),
    ("becker300", T("Becker et al. 2019: Ni rod, 300 keV (d and distances estimated)"), 300e3, 2e-6, 0.3, 0.5),
    ("point", T("point projection, 100 eV, 1 µm ring (all estimated)"), 100.0, 1e-6, 1e-4, 0.1),
]
#: the switches: (label, rise time s), each a linear ramp of that rise from 0 to the whole flux, held on (a real coil
#: follows its L/R and its driver). The micro-coil: «with the rise time of order of 10 ns» (Pawliszak et al.,
#: arXiv:1406.5901); the photoconductive switch's «Current pulses of up to 20 A and as short as 3 ps» (Wang et al., J.
#: Appl. Phys. 103, 123905 (2008), arXiv:0711.3427) are guided through a coplanar waveguide, not an enclosed flux: the
#: world takes a 3 ps edge as the rise of a flux that then stays on (review R-W, W-6)
REAL_SWITCHES = {
    "coil": (T("micro-coil, 10 ns rise (Pawliszak et al. 2014)"), 10e-9),
    "pulse": (T("photoconductive switch: the 3 ps edge of a current pulse, held on (Wang et al. 2008: in a waveguide, "
                "not an enclosed flux)"), 3e-12),
}
REAL_EVENTS = ("emission", "passage", "detection")
REAL_WIN = 121         # delays drawn per event in a window about it (a window of n merged events: n times as many)
REAL_GAP = 24          # delays drawn inside a compressed stretch between two windows
REAL_SUP = 801         # delays per event (a stretch: 201) where the largest differences of F are taken
REAL_HALF_MARGIN = 20.0  # a window reaches this many d/2v beyond its event (the passage's Lorentzian leaves 1.6 %) ...
REAL_RISE_MARGIN = 0.2   # ... and at least this times the switch's rise


def real_setup(sid: str) -> dict:
    """A real interferometer's scales: the speed (relativistic), the paths from the source past the flux at ±d/2 to the
    detector, the passage t_p and the detection t_d after the emission, d/2v."""
    from lfphys.core.quantum import particles
    for s in REAL_SETUPS:
        if s[0] == sid:
            _, label, ev, d, ls, ld = s
            part = particles.make("electron", "ekin", ev)
            v = part.v
            paths = (LI.Path([(0.0, -ls), (-0.5 * d, 0.0), (0.0, ld)]), LI.Path([(0.0, -ls), (0.5 * d, 0.0), (0.0, ld)]))
            t_p = math.hypot(0.5 * d, ls) / v
            return {"id": sid, "label": label, "E_eV": ev, "d": d, "Ls": ls, "Ld": ld, "v": v, "lam": part.lam,
                    "t_p": t_p, "t_d": paths[0].length / v, "half": d / (2 * v), "paths": paths}
    raise ValueError(T("unknown interferometer: {s}", s=str(sid)))


def real_segments(st: dict, rise: float) -> list[tuple[float, float, str, list[str]]]:
    """Where the curves change, against the delay t0 of the switch's start after the emission: the readings only while
    the ramp crosses the emission (t0 in [−rise, 0]) or the detection ([t_d − rise, t_d]), the line integral while it
    crosses the passage's Lorentzian (half-width d/2v about t_p). A window per event, from rise + m before it to m after
    it (m = max(0.2 rise, 20 d/2v)), merged with the next when the stretch between them is shorter than the next
    window; between two windows a compressed stretch (the readings linear or constant there, the line integral in the
    Lorentzian's slow tail): [(a, b, "window" | "stretch", events)] from the first window's start to the last's end
    (review R-W, W-1: 161 delays uniform over the flight missed the 17 ps between the emission and the passage of the
    point projection)."""
    m = max(REAL_RISE_MARGIN * rise, REAL_HALF_MARGIN * st["half"])
    wins: list[list] = []
    for c, name in sorted([(0.0, "emission"), (st["t_p"], "passage"), (st["t_d"], "detection")]):
        a, b = c - rise - m, c + m
        if wins and a - wins[-1][1] < b - a:
            wins[-1][1] = max(wins[-1][1], b)
            wins[-1][2].append(name)
        else:
            wins.append([a, b, [name]])
    out = []
    for i, (a, b, ev) in enumerate(wins):
        if i:
            out.append((out[-1][1], a, "stretch", []))
        out.append((a, b, "window", ev))
    return out


def _real_kinks(st: dict, rise: float) -> list[float]:
    """The delays where a reading has a corner or a jump: the ramp's end at the emission (the reading «no change» jumps
    there from 1 to 0: both sides), its start at the emission, at the passage and at the detection, and its end there."""
    eps = 1e-9 * rise
    return [-rise, -rise + eps, 0.0, st["t_p"] - rise, st["t_p"], st["t_d"] - rise, st["t_d"]]


def _real_delays(segs, kinks, n_win: int, n_gap: int) -> np.ndarray:
    """Delays uniform in every window (``n_win`` per event), and in every stretch ``n_gap`` spaced geometrically from
    both its ends (the line integral's 1/(t0 − t_p) tail and the linear readings differ most just beyond a window:
    the point projection's flight average 20 ps after its passage window, in a stretch of 17 ns), with the corners."""
    ts = set()
    for i, (a, b, kind, ev) in enumerate(segs):
        if kind == "window":
            ts.update(np.linspace(a, b, n_win * len(ev)).tolist())
        else:
            half = 0.5 * (b - a)
            m = 0.1 * min(segs[i - 1][1] - segs[i - 1][0], segs[i + 1][1] - segs[i + 1][0]) / max(n_win, 1)
            q = np.geomspace(min(m, 0.5 * half), half, max(n_gap // 2, 1))
            ts.update((a + q).tolist())
            ts.update((b - q).tolist())
    lo, hi = segs[0][0], segs[-1][1]
    ts.update(k for k in kinks if lo <= k <= hi)
    return np.array(sorted(ts))


def _real_eval(st: dict, rise: float, delays) -> tuple[np.ndarray, dict]:
    """The engine's line integral (emission at 0, detection at t_d) and the four readings at each delay."""
    li, rd = [], {k: [] for k in LI.READINGS}
    for t0 in delays:
        p = S.ramp(float(t0), rise, 0.0, 1.0)
        li.append(LI.shift(p, st["paths"], st["t_d"], st["v"], 1.0, t_emit=0.0))
        for k in LI.READINGS:
            rd[k].append(LI.reading(k, p, 0.0, st["t_d"], 1.0))
    return np.array(li), {k: np.array(v) for k, v in rd.items()}


def real_curves(sid: str, switch: str) -> dict:
    """F against the delay t0 of the switch's start after the emission, for a linear ramp of the switch's rise: the
    line integral along the two paths from the source past the flux to the detector (straight pieces; the particle
    emitted at 0 and detected at t_d) and the four literal readings (emission at 0, detection at t_d), at the delays of
    ``real_segments`` (dense in the windows, a few in the compressed stretches, and every corner of a reading); the
    largest difference of F between the line integral and each reading over a denser set of delays (``REAL_SUP`` per
    event, with the corners: the reading «no change» jumps at t0 = −rise, where the largest difference is its limit
    from above), with the delay where it is."""
    st = real_setup(sid)
    rise = REAL_SWITCHES[switch][1]
    segs = real_segments(st, rise)
    kinks = _real_kinks(st, rise)
    delays = _real_delays(segs, kinks, REAL_WIN, REAL_GAP)
    li, rd = _real_eval(st, rise, delays)
    dense = _real_delays(segs, kinks, REAL_SUP, REAL_SUP // 4)
    li_s, rd_s = _real_eval(st, rise, dense)
    gaps, at = {}, {}
    for k in LI.READINGS:
        dif = np.abs(li_s - rd_s[k])
        j = int(np.argmax(dif))
        gaps[k], at[k] = float(dif[j]), float(dense[j])
    return {"setup": st, "rise": rise, "delays": delays, "li": li, "readings": rd, "segments": segs, "gaps": gaps,
            "gap_at": at, "n_sup": int(len(dense))}


def li_closed(st: dict, rise: float, t0: float) -> float:
    """F by the line integral along ``st``'s two paths (straight pieces from the source past the flux at ±d/2 to the
    detector, at the speed v from the emission at 0) for a linear ramp of the flux from 0 to 1 over [t0, t0 + rise],
    the flux taken at max(t, 0): exact, by parts on each piece (a second method beside the engine's quadrature in φ;
    review R-W, W-5). On a piece at distance h from the flux, with τ the distance along it from the perpendicular's foot,
    θ = sign κ · atan(τ/h) + const, and ∫ s dθ = [s Θ] − s′ ∫ Θ dt on every interval where s is linear, with ∫ atan(τ/h)
    dτ = τ atan(τ/h) − (h/2) ln(h² + τ²) (dτ = v dt)."""
    v = st["v"]
    rise = float(rise)
    t0 = float(t0)

    def s(t):
        return min(1.0, max(0.0, (max(t, 0.0) - t0) / rise))

    def slope(a, b):
        mid = 0.5 * (a + b)
        return 1.0 / rise if t0 < max(mid, 0.0) < t0 + rise else 0.0

    def piece(P, Q, ta, flux):
        L = math.hypot(Q[0] - P[0], Q[1] - P[1])
        e = ((Q[0] - P[0]) / L, (Q[1] - P[1]) / L)
        kap = P[0] * e[1] - P[1] * e[0]
        h, sg = abs(kap), math.copysign(1.0, kap)
        tb = ta + L / v
        tau_a = P[0] * e[0] + P[1] * e[1]

        def Th(t):
            return sg * math.atan((tau_a + v * (t - ta)) / h)

        def G(t):
            x = tau_a + v * (t - ta)
            return x * math.atan(x / h) - 0.5 * h * math.log(h * h + x * x)

        if not flux:
            return Th(tb) - Th(ta)
        cuts = [ta] + sorted(k for k in (t0, t0 + rise) if ta < k < tb) + [tb]
        tot = 0.0
        for a, b in zip(cuts[:-1], cuts[1:]):
            beta = slope(a, b)
            if beta == 0.0:
                tot += s(0.5 * (a + b)) * (Th(b) - Th(a))
            else:
                tot += s(b) * Th(b) - s(a) * Th(a) - beta * sg / v * (G(b) - G(a))
        return tot

    def path(pts, flux):
        tot, t = 0.0, 0.0
        for P, Q in zip(pts[:-1], pts[1:]):
            tot += piece(P, Q, t, flux)
            t += math.hypot(Q[0] - P[0], Q[1] - P[1]) / v
        return tot

    ls, ld, d = st["Ls"], st["Ld"], st["d"]
    p1 = [(0.0, -ls), (-0.5 * d, 0.0), (0.0, ld)]
    p2 = [(0.0, -ls), (0.5 * d, 0.0), (0.0, ld)]
    return (path(p1, True) - path(p2, True)) / (path(p1, False) - path(p2, False))
