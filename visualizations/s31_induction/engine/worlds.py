# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S31's four benches as worlds (RULES.md §10, «A different simulation per set-up»; ``viz.Simulation`` dispatches by
the parameter ``bench``):

* ``CoilWorld`` — a magnet moved along the axis of one of LD's coils by a hand at a constant speed (pushed through,
  pushed in, pulled out, in and out again) or dropped through it from rest, in time: the magnet, the coil's current
  and the circuit in one ODE (``core.em.induction.move``), the circuit open on the scope and the Fluke 87V's volts or
  closed through the 87V's mA input; the scope's record, the 87V's display (its response, its four updates a second,
  its MIN MAX and Peak MIN MAX recordings), the energy ledger;
* ``RingWorld`` — Lenz's rings: the magnet pushed into a ring on the pivoted bar or pulled out of it by a hand, the
  bar's turning computed from the ring's current (``move_ring_on_bar``);
* ``PipeWorld`` — a magnet falling through a copper, an aluminium or a plastic tube (one, or copper and plastic side
  by side), its eddy braking (``wall_drag`` of the finite tube) and the light gates at the tube's ends;
* ``GeneratorWorld`` — the diametric magnet spun by a motor before a coil, the coil open, on 10 Ω or shorted through
  the 87V, the circuit by ``theories.approx.circuits`` with the coil as ``induction_circuit.MagnetCoil`` and the meter's
  own elements; the scope, the 87V's AC reading and the motor's torque.

Each run is computed when the world is built and revealed as the time reaches it (RULES.md §2): nothing is
recomputed and no state is kept but arrays (the world is checkpointed).
"""

from __future__ import annotations

import math

import numpy as np
from lfviz.headless import PointRefused
from lfviz.sim import Simulation as BaseSimulation
from scipy.interpolate import CubicSpline
from scipy.optimize import minimize_scalar

from lfphys.core.em import induction as ind
from lfphys.i18n import T
from lfphys.theories.models import instruments_electric as M

from . import kit
from .table_data import TABLES

#: the meters and the scope (EX3, EX4's engine instruments)
METER = M.Multimeter("fluke_87v")
SCOPE = M.Oscilloscope("tek_tds2002b", "tek_p2220")
R_METER_V = METER.d["R_in"]                   # 10 MΩ
R_PROBE = SCOPE.p[10]["R"]                    # 10 MΩ (10X)
R_IN_OPEN = 1.0 / (1.0 / R_METER_V + 1.0 / R_PROBE)
BURDEN = METER.d["burden"]                    # µA, mA, A inputs (Ω)
TAU_DISPLAY = METER.response_tau("dc")        # 62.1 ms: 80 % in 100 ms
UPDATE_S = 1.0 / METER.d["updates_per_s"]     # 0.25 s
PEAK_W = METER.d["peak"]                      # 250 µs
FUSE_MA = 0.44
N_REC = 2500                                  # the scope's record
TIME_BASES = (0.05, 0.1, 0.25, 0.5)           # s/div used (the 1–2.5–5 steps of the TDS2002B)
V_DIVS = (0.002, 0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1.0, 2.0)
RTOL = 1e-10
TOL_LEDGER = 1e-8
TOL_FLUX = 1e-5        # ∫ε dt against −ΔΨ, relative to Ψ's scale (trapezoids on the run's own samples)


def _r(x, digits: int = 7):
    if x is None:
        return None
    x = float(x)
    if not math.isfinite(x):
        return None
    return 0.0 if abs(x) < 1e-30 else float(f"{x:.{digits}g}")


def _z(x, floor, digits: int = 7):
    """A shown value, 0 below its display's floor (the rounding of a decaying current, a probe's nanoamperes)."""
    if x is None:
        return None
    return 0.0 if abs(float(x)) < floor else _r(x, digits)


def _shown(text):
    if not isinstance(text, T) or not text.args:
        return text
    return T(text.msgid, **{k: (_r(v, 6) if isinstance(v, float) and math.isfinite(v) else _shown(v))
                            for k, v in text.args.items()})


# --- the engine's tables (engine/tables.py) ----------------------------------------------------------------------------
def _lin(g):
    return np.linspace(g[0], g[1], int(g[2]))


Z = _lin(TABLES["grids"]["z"])


def coil_table(cid: str, sign: float = 1.0, Br: float = kit.BR) -> ind.LinkageTable:
    """Ψ(z) of the coil for the Ø15 × 30 magnet with its north pole along +z (``sign`` −1: along −z), scaled to B_r."""
    d = TABLES["coils"][cid]
    k = sign * Br / TABLES["Br"]
    return ind.LinkageTable("z", Z, k * np.asarray(d["psi"]), k * np.asarray(d["dpsi"]),
                            error=dict(d["error"]), meta={"coil": cid, "sign": sign})


def steepest(tab: ind.LinkageTable) -> float:
    """|dΨ/dz|max (Wb/m) of the coil's table: the interpolant's own largest slope, between its nodes."""
    k = int(np.clip(np.argmax(np.abs(tab.dpsi)), 1, tab.s.size - 2))
    r = minimize_scalar(lambda z: -abs(float(tab(z, 1))), bounds=(float(tab.s[k - 1]), float(tab.s[k + 1])),
                        method="bounded", options={"xatol": 1e-9})
    return max(float(-r.fun), float(np.abs(tab.dpsi[k])))


def ring_table() -> ind.BarRingTable:
    d = TABLES["ring"]
    return ind.BarRingTable(_lin(TABLES["grids"]["ring_alpha"]), _lin(TABLES["grids"]["ring_y"]), np.asarray(d["phi"]),
                            error=dict(d["error"]))


END_D = _lin(TABLES["grids"]["end_d"])


def wall_key(mid: str, tid: str) -> str:
    return f"{mid}/{round(2000 * kit.TUBES[tid]['r_in'])}"


def tube_drag(mid: str, tid: str, z_lo: float = 0.0, z_hi: float = kit.TUBE_LENGTH):
    """K(s) (N s/m) of the tube from z_lo to z_hi for the magnet's centre at s: K_∞ [f(s − z_lo) + f(z_hi − s) − 1],
    f the wall's end profile (``tables.wall_profiles``, every 2 mm, a cubic spline between; 1 deep inside, 0 far
    outside)."""
    tb = kit.TUBES[tid]
    w = TABLES["walls"][wall_key(mid, tid)]
    kinf = w["k_inf"] * tb["sigma"]
    f = CubicSpline(END_D, np.asarray(w["f"]))

    def prof(d):
        if d >= END_D[-1]:
            return 1.0
        if d <= END_D[0]:
            return 0.0
        return float(f(d))
    return kinf, (lambda s: kinf * max(0.0, prof(s - z_lo) + prof(z_hi - s) - 1.0))


def _hermite(t, ts, s, v):
    """s at t by cubic Hermite through the samples (s, v = ds/dt) — the run's own derivative."""
    k = int(np.clip(np.searchsorted(ts, t, side="right") - 1, 0, ts.size - 2))
    h = ts[k + 1] - ts[k]
    u = (t - ts[k]) / h
    return float((2 * u ** 3 - 3 * u ** 2 + 1) * s[k] + (u ** 3 - 2 * u ** 2 + u) * h * v[k]
                 + (-2 * u ** 3 + 3 * u ** 2) * s[k + 1] + (u ** 3 - u ** 2) * h * v[k + 1])


def _interp(t, ts, y):
    return float(np.interp(t, ts, y))


def pick_div(peak: float, divs=V_DIVS, room: float = 3.6) -> float:
    for d in divs:
        if abs(peak) <= room * d:
            return d
    return divs[-1]


def scope_error(v: float, per_div: float) -> float:
    """The TDS2002B's DC measurement accuracy, ±(3 % of the reading + 0.1 division + 1 mV) (its manual, as S32)."""
    return 0.03 * abs(v) + 0.1 * per_div + 1e-3


def _meter_err(value: float, closed: bool, peak: bool = False):
    """The 87V's accuracy for a recorded value (mA on the mA input, or V): the manual's ±(% + counts) of its auto range,
    ±100 counts for Peak MIN MAX."""
    q = "A" if closed else "V"
    x = value / 1e3 if closed else value
    rng = METER._pick(q, "mA" if closed else None, x, "auto")
    if peak:
        r = METER._reading(x, q, rng, (0.0, 100), ("peak",), q)
    else:
        r = METER.read_dc([0.0, 1.0], [x, x], quantity=q, terminal="mA", response=False)
    e = r.err_high
    if e is None:
        return None
    return _r(e * (1e3 if closed else 1.0), 3)


def display_text(rd, ac=False) -> str:
    """The 87V's display as its own digits read: «OL», or the shown value with its unit; a current below 0.6 A (its
    µA and mA ranges, 600 µA … 400 mA) in mA, as the meter writes it."""
    if rd.shown is None:
        return "OL"
    tail = " ~" if ac else ""
    if rd.unit == "A" and rd.range <= 0.4 + 1e-12:
        nd = max(0, -int(math.floor(math.log10(rd.resolution * 1e3) + 1e-9)))
        return f"{rd.shown * 1e3:.{nd}f} mA{tail}"
    return f"{rd.text} {rd.unit}{tail}"


class _Base(BaseSimulation):
    default_speed = 1.0
    speed_range = (0.001, 20.0)

    def _check(self, out, cid, label, value, ref, unit, note, tol, ok=None, info=False, t=0.0):
        rel = None
        if ok is None and ref is not None and ref != 0 and value is not None:
            rel = (value - ref) / abs(ref)
        d = {"type": "check", "t": t, "id": cid, "label": label, "value": None if value is None else float(value),
             "ref": None if ref is None else float(ref), "unit": unit, "rel": rel, "tol": tol, "note": _shown(note)}
        if ok is not None:
            d["ok"] = bool(ok)
        if info:
            d["info"] = True
        out.append((t, d, None))

    def _event(self, out, t, kind, text, data=None):
        out.append((t, {"type": "event", "kind": kind, "t": float(t), "text": _shown(text), "data": data or {}}, None))

    def _flush(self, out):
        out.sort(key=lambda x: x[0])
        for _t, meta, blobs in out:
            self.emit(meta, blobs)

    def max_step(self):
        return None

    def _reveal(self, t_target):
        """The prepared messages up to t_target, in time order."""
        out = []
        while self._k < len(self._pending) and self._pending[self._k][0] <= t_target + 1e-12:
            out.append(self._pending[self._k])
            self._k += 1
        return out

    def _scope_upto(self, t):
        """The scope's samples not yet sent up to the time t (each sample at or before t; RULES §2: none ahead)."""
        ts = self.ts
        k = int(np.searchsorted(ts, t + 1e-9 * (ts[1] - ts[0]), side="right"))
        sent = getattr(self, "_k_scope", 0)
        if k > sent:
            rows = np.column_stack([ts[sent:k], self.ch1[sent:k]]).astype(np.float64)
            self.emit({"type": "scope", "t": float(ts[k - 1]), "n": int(k - sent)}, {"s": rows})
            self._k_scope = k

    def next_event_time(self):
        for tt, meta, _b in self._pending[self._k:]:
            if meta.get("type") == "event" and tt > self.t:
                return tt
        return None


# ======================================================================================================================
# the magnet and the coil
# ======================================================================================================================
COIL_TEXT = {"562_13": T("LD 562 13 (250 turns)"), "562_14": T("LD 562 14 (500 turns)"),
             "562_15": T("LD 562 15 (1000 turns)")}
MOTION_TEXT = {"push": T("pushed through the coil"), "in": T("pushed into the coil"), "out": T("pulled out of the coil"),
               "inout": T("pushed in and pulled out"), "drop": T("dropped through the coil")}
Z_FAR = -0.25          # the hand's start, the table's end (m from the coil's centre)
HOLD_S = 1.0           # «in and out»: held at the centre
EPS = 1e-9            # a sample this fraction of the run after a sudden stop
HEAVY = 1e6           # kg: the second method's body that the coil's force cannot slow


class CoilWorld(_Base):
    """The magnet Ø15 × 30 mm (ALB-D15x30mm) and one of LD's coils."""

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        p = self.params = dict(params)
        self.cid = p["coil"]
        self.motion = p["motion"]
        self.v = float(p["v"])
        self.h = float(p["h"])
        self.pole = p["pole"]
        self.circuit = p["circuit"]
        self.ground = p.get("ground", "t1")
        cd = kit.coil_data(self.cid)
        self.cd = cd
        m = kit.MAGNETS["d15x30"]["mass"]
        self.mass = m
        drop = self.motion == "drop"
        # the table's sign: the pole that faces the coil leads along +z (pushes) or down, along −z (a drop: +z up)
        if drop:
            sign = 1.0 if self.pole == "S" else -1.0
        else:
            sign = 1.0 if self.pole == "N" else -1.0
        self.sign = sign
        self.tab = coil_table(self.cid, sign)
        closed = self.circuit == "closed"
        R = cd["R"] + (BURDEN["mA"] if closed else R_IN_OPEN)
        L = cd["L"] if closed else 0.0      # open: τ = L/R ≈ 7 ns, the current follows at once
        self.R_loop, self.L_loop = R, L
        # the hand's path (constant speed; its starts and stops sudden) or the drop from rest
        if drop:
            z0, v0 = self.h, 0.0
            t_fall = math.sqrt(2 * (self.h - Z_FAR) / kit.G)           # without braking: the run is shorter than this
            span = 1.25 * t_fall
            legs = None
        else:
            if self.motion == "push":
                legs = [(Z_FAR, -Z_FAR)]
            elif self.motion == "in":
                legs = [(Z_FAR, 0.0)]
            elif self.motion == "out":
                legs = [(0.0, Z_FAR)]
            else:
                legs = [(Z_FAR, 0.0), None, (0.0, Z_FAR)]
            z0 = legs[0][0]
            v0 = math.copysign(self.v, legs[0][1] - legs[0][0])
            span = sum(HOLD_S if leg is None else abs(leg[1] - leg[0]) / self.v for leg in legs)
        self.legs = legs
        # the scope's time base: the run on its ten divisions, the record 2500 points
        self.tdiv = next(d for d in TIME_BASES if 10 * d >= span * (1 - 1e-9))
        self.t_end = 10 * self.tdiv
        ts = np.arange(N_REC + 1) * (self.t_end / N_REC)
        self.ts = ts
        if drop:
            r = ind.move(m, z0, v0, self.t_end, table=self.tab, R=R, L=L, g=-kit.G, t_eval=None, rtol=RTOL,
                         atol=1e-14, stop=lambda t, s, v: s - Z_FAR, max_step=self.t_end / N_REC)
            self.t_land = float(r["t"][-1])
            self._from_run(r, ts, landed=True)
        else:
            self._push(ts, R, L)
        self.default_speed = self.t_end / 5.0       # the run in about 5 played seconds
        self._derived()
        self._prepare()

    # --- the runs --------------------------------------------------------------------------------------------------------
    def _push(self, ts, R, L):
        """The hand's legs one after another, each by ``move`` with the coil's force cancelled by the hand (a body of
        the magnet's mass held at its speed: the hand's force is −iΨ', its work the ledger's external work)."""
        tt, ss, vv, ii, ee, fh = [], [], [], [], [], []
        t0 = 0.0
        i0 = 0.0
        legs = self.legs
        for leg in legs:
            if leg is None:     # held at the centre: no motion, the current decays (L/R)
                n = max(2, int(HOLD_S / (self.t_end / N_REC)))
                tl = np.linspace(2 * EPS * self.t_end, HOLD_S, n)
                il = i0 * np.exp(-R * tl / L) if L > 0 else np.zeros_like(tl)
                tt.append(t0 + tl); ss.append(np.full(n, 0.0)); vv.append(np.zeros(n)); ii.append(il)
                ee.append(np.zeros(n)); fh.append(np.zeros(n))
                i0 = float(il[-1])
                t0 += HOLD_S
                continue
            a, b = leg
            v = math.copysign(self.v, b - a)
            T_leg = abs(b - a) / self.v
            tab = self.tab
            # at the hand's constant speed the current obeys L di/dt + R i = −Ψ'(a + v t) v (computed below); the
            # second method: core.em.induction.move with the magnet's coordinate free, a body of 10⁶ kg that the
            # coil's force (≤ 0.2 N) slows by less than 10⁻⁷ of v over the leg
            r = ind.move(HEAVY, a, v, T_leg, table=tab, R=R, L=L, i0=i0, t_eval=None, rtol=RTOL, atol=1e-14,
                         max_step=T_leg / 400)
            tl = np.unique(np.concatenate([np.linspace(0.0, T_leg, 801), r["t"]]))
            il = self._leg_current(a, v, tl, R, L, i0)
            sl = a + v * tl
            dps = np.array([float(tab(x, 1)) for x in sl])
            tt.append(t0 + tl); ss.append(sl); vv.append(np.full(tl.size, v)); ii.append(il)
            ee.append(-dps * v); fh.append(il * dps)        # the coil's force on the magnet, iΨ'
            self._leg_second = getattr(self, "_leg_second", [])
            # (compared where the free magnet is inside the table: move() takes Ψ' = 0 beyond its ends, where a run
            # landing a rounding past z = ±0.25 m puts its last sample)
            lo_, hi_ = tab.range
            inside = (r["s"] > lo_) & (r["s"] < hi_)
            self._leg_second.append(float(np.max(np.abs(np.interp(r["t"][inside], tl, il) - r["i"][inside])))
                                    / max(1e-30, float(np.max(np.abs(il)))))
            i0 = float(il[-1])
            t0 += T_leg
            # the hand stops: the EMF and the force end at once (a sample just after, so no interpolation spans it)
            te = t0 + EPS * self.t_end
            tt.append(np.array([te])); ss.append(np.array([b])); vv.append(np.zeros(1)); ii.append(np.array([i0]))
            ee.append(np.zeros(1)); fh.append(np.zeros(1))
        t = np.concatenate(tt)
        keep = np.concatenate([[True], np.diff(t) > 1e-12])
        self.rt, self.rs, self.rv, self.ri = t[keep], np.concatenate(ss)[keep], np.concatenate(vv)[keep], np.concatenate(ii)[keep]
        self.remf, self.rF = np.concatenate(ee)[keep], np.concatenate(fh)[keep]
        if self.rt[-1] < self.t_end:      # at rest after the hand's last leg: the current decays (L/R)
            tr = np.linspace(self.rt[-1], self.t_end, 41)[1:]
            dec = np.exp(-R * (tr - self.rt[-1]) / L) if L > 0 else np.zeros(tr.size)
            self.ri = np.append(self.ri, self.ri[-1] * dec); self.rt = np.append(self.rt, tr)
            self.rs = np.append(self.rs, np.full(tr.size, self.rs[-1])); self.rv = np.append(self.rv, np.zeros(tr.size))
            self.remf = np.append(self.remf, np.zeros(tr.size)); self.rF = np.append(self.rF, np.zeros(tr.size))
        self.t_land = None

    def _leg_current(self, a, v, tl, R, L, i0):
        """L di/dt + R i = −Ψ'(a + v t) v by DOP853 (L = 0: i = −Ψ'v/R)."""
        from scipy.integrate import solve_ivp
        tab = self.tab
        if L == 0:
            return np.array([-float(tab(a + v * x, 1)) * v / R for x in tl])
        sol = solve_ivp(lambda t, y: [(-float(tab(a + v * t, 1)) * v - R * y[0]) / L], (tl[0], tl[-1]), [i0],
                        method="DOP853", rtol=RTOL, atol=1e-15, t_eval=tl, max_step=(tl[-1] - tl[0]) / 400)
        return sol.y[0]

    def _from_run(self, r, ts, landed=False):
        t, s, v, i = r["t"], r["s"], r["v"], r["i"]
        self.rt, self.rs, self.rv, self.ri = t, s, v, i
        self.remf = r["emf"]
        self.rF = r["F_coil"]
        self.run = r
        if landed and t[-1] < self.t_end:     # on the pad: at rest, no EMF from the landing on
            te = t[-1] + EPS * self.t_end
            tail = (np.exp(-self.R_loop * (np.array([te, self.t_end]) - t[-1]) / self.L_loop) if self.L_loop > 0
                    else np.zeros(2)) * i[-1]
            self.rt = np.append(t, [te, self.t_end]); self.rs = np.append(s, [s[-1], s[-1]])
            self.rv = np.append(v, [0.0, 0.0]); self.ri = np.append(i, tail)
            self.remf = np.append(self.remf, [0.0, 0.0]); self.rF = np.append(self.rF, [0.0, 0.0])

    # --- what the instruments show ---------------------------------------------------------------------------------------
    def _derived(self):
        ts = self.ts
        closed = self.circuit == "closed"
        self.emf_s = np.interp(ts, self.rt, self.remf)
        self.i_s = np.interp(ts, self.rt, self.ri)
        # the coil's terminals: v_b − v_a = ε·R_in/(R_in + R_c) open (i = ε/(R_c + R_in)); closed: the meter's burden
        # between them, v_b − v_a = 1.8 Ω · i (the coil's own R and L inside)
        vba = self.i_s * (BURDEN["mA"] if closed else R_IN_OPEN)
        self.v_ba = vba
        tip = vba if self.ground == "t1" else -vba       # the probe's tip on terminal 2 and its clip on 1, or swapped
        tr = SCOPE.trace(ts, tip, attenuation=10, coupling="dc")
        self.ch1 = tr["v"]
        y = self.i_s * 1e3 if closed else vba            # the 87V: mA (red lead on terminal 2) or V
        self.meter_in = y
        disp = M.first_order(ts, y, TAU_DISPLAY)
        self.disp = disp
        # the display's updates: every 0.25 s (from the run's start) it shows the response then
        self.upd = np.arange(0.0, self.t_end + 1e-12, UPDATE_S)
        self.disp_upd = np.interp(self.upd, ts, disp)
        self.mm_max = np.maximum.accumulate(disp)
        self.mm_min = np.minimum.accumulate(disp)
        # Peak MIN MAX: the means over 250 µs windows ending at each sample, their running extremes (the engine's
        # read_peak over the whole run is the second method, a check)
        cum = np.concatenate(([0.0], np.cumsum(np.diff(ts) * (y[:-1] + y[1:]) / 2)))

        def integral(x):                 # ∫ of the piecewise-linear signal from 0 to x
            k = np.clip(np.searchsorted(ts, x, side="right") - 1, 0, ts.size - 2)
            h = x - ts[k]
            sl = (y[k + 1] - y[k]) / (ts[k + 1] - ts[k])
            return cum[k] + h * (y[k] + 0.5 * sl * h)
        starts = np.unique(np.concatenate((ts[ts <= ts[-1] - PEAK_W], ts[ts >= PEAK_W] - PEAK_W)))
        ends = starts + PEAK_W
        means = (integral(ends) - integral(starts)) / PEAK_W
        order = np.argsort(ends)
        ends, means = ends[order], means[order]
        cmax, cmin = np.maximum.accumulate(means), np.minimum.accumulate(means)
        j = np.searchsorted(ends, ts * (1 + 1e-12) + 1e-15, side="right") - 1
        self.pk_max = np.where(j >= 0, cmax[np.maximum(j, 0)], np.nan)
        self.pk_min = np.where(j >= 0, cmin[np.maximum(j, 0)], np.nan)
        # the first lobe's peak on CH1: the earlier of the trace's two extremes (a readout from the moment it is reached)
        kx, kn = int(np.argmax(self.ch1)), int(np.argmin(self.ch1))
        self.k_lobe1 = min(kx, kn)
        # the scope's settings: the trace's largest swing within ±3.6 divisions
        self.vdiv = pick_div(max(np.max(np.abs(self.ch1)), 1e-6))
        # the scope's Max/Min measurements over the record so far, and the saved record's integrals of each sign
        self.ch_max = np.maximum.accumulate(self.ch1)
        self.ch_min = np.minimum.accumulate(self.ch1)
        dts = np.diff(ts)
        pos = np.clip(self.ch1, 0, None)
        neg = np.clip(self.ch1, None, 0)
        self.s_pos = np.concatenate(([0.0], np.cumsum(dts * (pos[1:] + pos[:-1]) / 2)))
        self.s_neg = np.concatenate(([0.0], np.cumsum(dts * (neg[1:] + neg[:-1]) / 2)))
        # the ledger: the hand's work (pushes) or the drop's lost energy, the coil's heat
        R, L = self.R_loop, self.L_loop
        it = self.ri
        p_heat = (self.cd["R"] + (BURDEN["mA"] if closed else R_IN_OPEN)) * it ** 2
        self.heat = np.concatenate(([0.0], np.cumsum(np.diff(self.rt) * (p_heat[1:] + p_heat[:-1]) / 2)))
        ph = -self.rF * self.rv                       # the power against the coil's force (the hand's, or the fall's)
        self.work = np.concatenate(([0.0], np.cumsum(np.diff(self.rt) * (ph[1:] + ph[:-1]) / 2)))

    def _prepare(self):
        """Every message of the run with its time (revealed by ``advance``)."""
        out = []
        self._event(out, 0.0, "start", T("{mag} {how}: {coil}, {circ}", mag=T("the magnet Ø15 × 30 mm"),
                                         how=MOTION_TEXT[self.motion], coil=COIL_TEXT[self.cid],
                                         circ=CIRCUIT_TEXT[self.circuit]))
        self._checks(out)
        # the lobes' extremes as events (the times the scope's trace turns)
        e = self.emf_s
        for k in (int(np.argmax(e)), int(np.argmin(e))):
            if abs(e[k]) > 1e-3 * max(np.max(np.abs(e)), 1e-30):
                self._event(out, float(self.ts[k]), "peak", T("the EMF's extreme {e:.4g} V with the magnet's centre at "
                                                             "{z:.1f} mm", e=float(e[k]),
                                                             z=1e3 * _hermite(float(self.ts[k]), self.rt, self.rs, self.rv)))
        if self.t_land is not None:
            self._event(out, self.t_land, "landed", T("the magnet lands on the pad 25 cm below the coil's centre at "
                                                      "{v:.3f} m/s", v=abs(float(self.run["v"][-1]))))
        if self.legs is not None:
            tl = 0.0
            for leg in self.legs:
                tl += HOLD_S if leg is None else abs(leg[1] - leg[0]) / self.v
                self._event(out, tl, "hand", T("the hand stops: the magnet's centre at {z:.0f} mm",
                                              z=1e3 * float(np.interp(tl, self.rt, self.rs))))
        self._event(out, self.t_end, "end", T("the scope's screen is full ({t:g} s)", t=self.t_end))
        out.sort(key=lambda x: x[0])
        self._pending = out
        self._k = 0

    def _checks(self, out):
        tab = self.tab
        # ∫ε dt = −(Ψ(end) − Ψ(start)) (the table's Ψ at the ends; the trapezoids of the run's own samples)
        integ = float(np.sum(np.diff(self.rt) * (self.remf[1:] + self.remf[:-1]) / 2))
        lo, hi = tab.range
        s0, s1 = float(self.rs[0]), float(self.rs[-1])
        dpsi = float(tab(min(max(s1, lo), hi))) - float(tab(min(max(s0, lo), hi)))
        scale = float(np.max(np.abs(tab.psi)))
        self._check(out, "flux", T("∫ε dt over the run against −ΔΨ"), integ, -dpsi, "Wb",
                    T("the EMF the run computed, integrated over the magnet's whole motion, against the change of the "
                      "coil's flux linkage between its start and its end (Faraday's law: N ΔΦ); the run's trapezoids "
                      "on its own samples, relative to Ψ's largest value {s:.5g} Wb", s=scale), TOL_FLUX,
                    ok=abs(integ + dpsi) <= TOL_FLUX * scale)
        if self.motion == "drop":
            r = self.run
            led = float(np.max(np.abs(r["residual"])) / r["scale"])
            self._check(out, "ledger", T("energy ledger: kinetic + potential + magnetic + heat"), led, None, "",
                        T("the largest change of the sum along the fall, relative to its largest term: the magnet's "
                          "lost energy is the coil's heat and the field's energy"), TOL_LEDGER, ok=led <= TOL_LEDGER)
            zc = 0.0
            k = int(np.searchsorted(-self.rs, -zc))
            if 0 < k < self.rs.size:
                vc = float(np.interp(-zc, -self.rs, self.rv))
                if self.circuit == "open":
                    self._check(out, "freefall", T("the speed at the coil's centre against free fall"), abs(vc),
                                math.sqrt(2 * kit.G * self.h), "m/s",
                                T("open, the coil carries {i:.2g} µA at most: the magnet falls freely, √(2gh) at the "
                                  "centre, g = {g:.5f} m/s² (WGS 84, Moscow)", i=1e6 * float(np.max(np.abs(self.ri))),
                                  g=kit.G), 1e-6)
                else:
                    self._check(out, "braking", T("the speed at the coil's centre against free fall"), abs(vc),
                                math.sqrt(2 * kit.G * self.h), "m/s",
                                T("closed through the 87V the coil's current brakes the fall: the speed at the "
                                  "centre is lower than √(2gh) (an expected difference)"), None, info=True)
        else:
            dmax = steepest(tab)
            emax = float(np.max(np.abs(self.remf)))
            self._check(out, "peak", T("the EMF's largest value against |dΨ/dz|max · v"), emax, dmax * self.v, "V",
                        T("at a constant speed the EMF is −Ψ'(z) v: its extreme is the table's steepest slope {d:.6g} "
                          "Wb/m times the hand's {v:g} m/s", d=dmax, v=self.v), 1e-4)
            if getattr(self, "_leg_second", None):
                worst = max(self._leg_second)
                self._check(out, "second", T("the hand's legs: the circuit's equation against the engine's move()"),
                            worst, None, "",
                            T("the current of L di/dt + R i = −Ψ'v at the hand's exact speed against core.em.induction."
                              "move with the magnet's coordinate free (a body of 10⁶ kg, slowed by the coil's force by "
                              "less than 10⁻⁷ of v), relative to the largest current"), 1e-4, ok=worst <= 1e-4)
            if self.circuit == "closed":
                Wh = float(self.work[-1]); Q = float(self.heat[-1])
                mag = 0.5 * self.L_loop * float(self.ri[-1]) ** 2
                rel = abs(Wh - Q - mag) / max(abs(Wh), 1e-30)
                self._check(out, "ledger", T("energy ledger: the hand's work = the heat + ½Li²"), rel, None, "",
                            T("the hand's work against the coil's force {w:.4g} mJ, the coil's and the meter's heat "
                              "{q:.4g} mJ (the samples' trapezoids)", w=1e3 * Wh, q=1e3 * Q), 1e-3, ok=rel <= 1e-3)
        err = tab.error
        self._check(out, "table", T("the coil's linkage table: its measured errors"), err["quadrature_dpsi"] /
                    err["dpsi_scale"], None, "",
                    T("Ψ(z) every 1 mm by the engine, wound turns of LD's coil: quadrature (all orders doubled) "
                      "{q:.1e} of Ψ and {qd:.1e} of Ψ', interpolation between the nodes {ip:.1e} and {idp:.1e}",
                      q=err["quadrature_psi"] / err["psi_scale"], qd=err["quadrature_dpsi"] / err["dpsi_scale"],
                      ip=err["interpolation_psi"] / err["psi_scale"], idp=err["interpolation_dpsi"] / err["dpsi_scale"]),
                    1e-4, ok=err["quadrature_dpsi"] <= 1e-4 * err["dpsi_scale"])
        lo_, hi_ = kit.BR_BAND
        self._check(out, "br", T("the magnet's remanence: a band"), kit.BR, None, "T",
                    T("N42 at {b:.2f} T (sellers' band {lo:.2f}–{hi:.2f} T): every EMF and current here scales with "
                      "B_r, from {a:+.1f} % to {c:+.1f} %", b=kit.BR, lo=lo_, hi=hi_, a=100 * (lo_ / kit.BR - 1),
                      c=100 * (hi_ / kit.BR - 1)), None, info=True)
        if self.circuit == "closed":
            imax = 1e3 * float(np.max(np.abs(self.ri)))
            self._check(out, "fuse", T("the meter's 0.44 A fuse"), imax, None, "mA",
                        T("the largest current {i:.4g} mA is below the mA input's 440 mA fuse", i=imax), None,
                        ok=imax < 1e3 * FUSE_MA)
        # the 87V's Peak MIN MAX at the end by the engine's read_peak (the second method of the running extremes)
        if self.t_end > PEAK_W:
            q = "A" if self.circuit == "closed" else "V"
            y = self.meter_in / (1e3 if q == "A" else 1.0)
            hi, lo = METER.read_peak(self.ts, y, 0.0, self.t_end, quantity=q, terminal="mA")
            mine = float(self.pk_max[-1]) / (1e3 if q == "A" else 1.0)
            self._check(out, "peakrec", T("the 87V's Peak MAX against the engine's read_peak"), mine, hi.value,
                        q, T("the largest 250 µs mean of the meter's input over the run"), 1e-9)

    # --- time and frames -------------------------------------------------------------------------------------------------
    def header(self):
        cd = self.cd
        meas = with_units(MEASURABLES_COIL, METER_IDS, "mA" if self.circuit == "closed" else "V")
        h = {"title": T("Faraday's experiment: the magnet {how}, {coil}", how=MOTION_TEXT[self.motion],
                        coil=COIL_TEXT[self.cid]),
             "text": T("A magnet Ø15 × 30 mm (NdFeB N42) is moved along the axis of one of LD's coils. The engine "
                       "computes in this run the coil's flux linkage from the magnet's surface currents, the EMF "
                       "−dΨ/dt, the current the circuit lets flow and its force on the magnet; the oscilloscope and "
                       "the multimeter show what their inputs make of it."),
             "bench": {"kind": "coil", "coil": self.cid, "turns": cd["turns"], "R": cd["R"], "L": cd["L"],
                       "bore": 2 * cd["p"], "outer": 2 * (cd["p"] + cd["t"]), "length": cd["length"],
                       "casing": 2 * kit.CASING_HALF, "motion": self.motion, "v": self.v, "h": self.h,
                       "pole": self.pole, "circuit": self.circuit, "ground": self.ground, "t_end": self.t_end,
                       "magnet": {"d": 0.015, "l": 0.030, "mass": self.mass, "item": "ALB-D15x30mm"},
                       "vertical": self.motion == "drop", "travel": [Z_FAR, max(-Z_FAR if self.motion == "push" else 0.0,
                                                                                self.h if self.motion == "drop" else 0.0)]},
             "circuit": {"netlist": self._netlist(), "slots": {"circuit": self.circuit, "ground": self.ground},
                         "probes": {}},
             "scope": {"bench": "coil", "timeDiv": self.tdiv, "dt": self.t_end / N_REC, "mode": "fixed",
                       "channels": [{"id": "CH1", "probe": "10:1", "coupling": "dc", "perDiv": self.vdiv,
                                     "offsetDiv": 0.0}]},
             "measurables": meas, "units": {"t": T("s")}, "actions": [],
             "approximations": APPROX_COIL}
        return h, {}

    def _netlist(self):
        meter = "AM" if self.circuit == "closed" else "VM"
        tip, clip = ("b", "a") if self.ground == "t1" else ("a", "b")
        return {"L": ["a", "b"], meter: ["b", "a"], "P1": [tip, clip]}

    def engine_modules(self):
        return ["core.em.induction", "theories.models.instruments_electric", "theories.models.iron_core",
                "core.data_alloys:ndfebn42"]

    def advance(self, t_target):
        asked = float(t_target)
        self._flush(self._reveal(min(asked, self.t_end)))
        self._scope_upto(min(asked, self.t_end))
        self.t = max(self.t, asked)

    def frame(self):
        t = min(self.t, self.t_end)
        ts = self.ts
        k = int(np.clip(np.searchsorted(ts, t + 1e-9 * (ts[1] - ts[0]), side="right") - 1, 0, ts.size - 1))
        z = _hermite(t, self.rt, self.rs, self.rv)
        v = _interp(t, self.rt, self.rv)
        i = _interp(t, self.rt, self.ri)
        emf = _interp(t, self.rt, self.remf)
        closed = self.circuit == "closed"
        vba = i * (BURDEN["mA"] if closed else R_IN_OPEN)
        # the display shows its last update (every 0.25 s)
        j = int(np.searchsorted(self.upd, t + 1e-12, side="right") - 1)
        shown = float(self.disp_upd[max(j, 0)])
        q = "A" if closed else "V"
        rd = METER.read_dc([0.0, 1.0], [shown / (1e3 if closed else 1.0)] * 2, quantity=q, terminal="mA",
                           response=False)
        reading = display_text(rd)
        ip = vba / R_PROBE
        if abs(i) < 1e-12:                  # below a picoampere: no current drawn
            i, vba, ip = 0.0, 0.0, 0.0
        cur = {"L": _r(i, 9), "P1": _r(ip if self.ground == "t1" else -ip, 9)}
        if closed:
            cur["AM"] = _r(i - ip, 9)
        else:
            cur["VM"] = _r(vba / R_METER_V, 9)
        # the circuit's state at the frame's time; its time stamp the scope's sample there (the cursor's)
        circ = {"i": cur, "v": {"a": 0.0, "b": _r(vba, 9)}, "t": float(ts[k])}
        meas = {"t_s": _r(t, 9), "z": _r(1e2 * z, 7), "v": _r(v, 7), "emf": _z(emf, 1e-9), "V1": _z(float(self.ch1[k]), 1e-9),
                "Vmax": _r(float(self.ch_max[k]), 7), "Vmin": _r(float(self.ch_min[k]), 7),
                "Spos": _r(1e3 * float(self.s_pos[k]), 7), "Sneg": _r(1e3 * float(self.s_neg[k]), 7),
                "I": _z(1e3 * i, 1e-9) if closed else None,
                "D": None if rd.shown is None else _r(rd.shown * (1e3 if closed else 1.0), 7),
                "D_err": _r(rd.err_high * (1e3 if closed else 1.0), 3) if rd.err_high is not None else None,
                "Dmax": _r(float(self.mm_max[k]), 6), "Dmin": _r(float(self.mm_min[k]), 6),
                "Pmax": None if not np.isfinite(self.pk_max[k]) else _r(float(self.pk_max[k]), 6),
                "Pmin": None if not np.isfinite(self.pk_min[k]) else _r(float(self.pk_min[k]), 6),
                "F": _r(1e3 * _interp(t, self.rt, self.rF), 6),
                "W": _r(1e3 * _interp(t, self.rt, self.work), 6), "Q": _r(1e3 * _interp(t, self.rt, self.heat), 6),
                "N": float(self.cd["turns"]), "h_rel": _r(1e2 * self.h, 6) if self.motion == "drop" else None,
                "v_set": self.v if self.motion != "drop" else None}
        if k >= self.k_lobe1:
            meas["lobe1"] = _r(float(self.ch1[self.k_lobe1]), 7)
            meas["lobe1_err"] = _r(scope_error(meas["lobe1"], self.vdiv), 3)
        for key, src in (("Dmax", self.mm_max), ("Dmin", self.mm_min)):
            meas[key + "_err"] = _meter_err(float(src[k]), closed)
        for key in ("Pmax", "Pmin"):
            if meas[key] is not None:
                meas[key + "_err"] = _meter_err(meas[key], closed, peak=True)
        for key in ("Vmax", "Vmin"):
            meas[key + "_err"] = _r(scope_error(meas[key], self.vdiv), 3)
        for key in ("Spos", "Sneg"):
            meas[key + "_err"] = _r(0.03 * abs(meas[key]), 3)
        meta = {"circuit": circ, "bodies": {"M": {"z": _r(z, 7), "v": _r(v, 6)}},
                "readings": {"AM" if closed else "VM": reading},
                "meas": {kk: vv for kk, vv in meas.items() if vv is not None}}
        return meta, {}


#: the readings of the 87V: their unit is the input's in use (mA, A or V), set per point in the header
METER_IDS = ("D", "D_err", "Dmax", "Dmax_err", "Dmin", "Dmin_err", "Pmax", "Pmax_err", "Pmin", "Pmin_err")


def with_units(measurables, ids, unit):
    return [{**m, "unit": unit} if m["id"] in ids else m for m in measurables]


CIRCUIT_TEXT = {"open": T("open: the scope and the 87V's volts across the coil"),
                "closed": T("closed through the 87V's mA input")}
MEASURABLES_COIL = [
    {"id": "t_s", "label": T("Time"), "unit": "s"},
    {"id": "lobe1", "label": T("Scope: the first lobe's peak"), "unit": "V", "sigma": "lobe1_err"},
    {"id": "lobe1_err", "label": T("its accuracy"), "unit": "V"},
    {"id": "z", "label": T("Magnet's centre from the coil's centre"), "unit": "cm"},
    {"id": "v", "label": T("Magnet's speed along the axis"), "unit": "m/s"},
    {"id": "emf", "label": T("EMF in the turns"), "unit": "V"},
    {"id": "V1", "label": T("Scope CH1"), "unit": "V"},
    {"id": "Vmax", "label": T("Scope: Max of CH1"), "unit": "V", "sigma": "Vmax_err"},
    {"id": "Vmax_err", "label": T("its accuracy"), "unit": "V"},
    {"id": "Vmin", "label": T("Scope: Min of CH1"), "unit": "V", "sigma": "Vmin_err"},
    {"id": "Vmin_err", "label": T("its accuracy"), "unit": "V"},
    {"id": "Spos", "label": T("Saved record: area above zero"), "unit": "mV·s", "sigma": "Spos_err"},
    {"id": "Spos_err", "label": T("its accuracy"), "unit": "mV·s"},
    {"id": "Sneg", "label": T("Saved record: area below zero"), "unit": "mV·s", "sigma": "Sneg_err"},
    {"id": "Sneg_err", "label": T("its accuracy"), "unit": "mV·s"},
    {"id": "I", "label": T("Current"), "unit": "mA"},
    {"id": "D", "label": T("87V display"), "sigma": "D_err"},
    {"id": "D_err", "label": T("87V display's accuracy")},
    {"id": "Dmax", "label": T("87V MIN MAX: MAX"), "sigma": "Dmax_err"},
    {"id": "Dmax_err", "label": T("its accuracy")},
    {"id": "Dmin", "label": T("87V MIN MAX: MIN"), "sigma": "Dmin_err"},
    {"id": "Dmin_err", "label": T("its accuracy")},
    {"id": "Pmax", "label": T("87V Peak MIN MAX: MAX"), "sigma": "Pmax_err"},
    {"id": "Pmax_err", "label": T("its accuracy")},
    {"id": "Pmin", "label": T("87V Peak MIN MAX: MIN"), "sigma": "Pmin_err"},
    {"id": "Pmin_err", "label": T("its accuracy")},
    {"id": "F", "label": T("Coil's force on the magnet"), "unit": "mN"},
    {"id": "W", "label": T("Work against the coil's force"), "unit": "mJ"},
    {"id": "Q", "label": T("Heat in the coil and the meter"), "unit": "mJ"},
    {"id": "N", "label": T("Turns of the coil")},
    {"id": "h_rel", "label": T("Released above the coil's centre"), "unit": "cm"},
    {"id": "v_set", "label": T("Hand's speed"), "unit": "m/s"},
]
APPROX_COIL = [
    T("the magnet uniformly magnetised, µ₀M = B_r = 1.30 T (N42: 1.29–1.33 T; its own demagnetising field and recoil "
      "permeability neglected, about 1–2 % of B_r); quasi-static fields"),
    T("LD's coil as wound turns on a square former (its winding's size assumed from its printed resistance), its "
      "current uniform over the winding; its printed R and L, unchanged by the magnet"),
    T("the hand at a constant speed, its starts and stops sudden; the coil for a drop held on a stand with its axis "
      "vertical, a pad 25 cm below its centre; the magnet coaxial with the coil and not turning"),
    T("the instruments as their manuals print them: the scope's 10X probe and the 87V's volts each 10 MΩ (their "
      "capacitances, ≤ 117 pF, act through the coil's few ohms in nanoseconds: left out), the 87V's mA input 1.8 Ω; "
      "the 87V's display one pole reaching 80 % in 100 ms, updated four times a second, its MIN MAX recording the "
      "response's extremes, its Peak MIN MAX the extremes of 250 µs means; the scope's 8 bits not modelled"),
]


# ======================================================================================================================
# Lenz's rings
# ======================================================================================================================
RING_Y0 = -0.15          # the hand's far point: the magnet's centre 15 cm before the ring's centre
RING_AFTER = 10.0        # s, the run after the hand stops: the bar coasts, braked by the ring's own current, nearly to rest


class RingWorld(_Base):
    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        p = self.params = dict(params)
        self.ring = p["ring"]
        self.move = p["ring_move"]
        self.v = float(p["ring_v"])
        tab = ring_table()
        self.tab = tab
        y0, y1 = (RING_Y0, 0.0) if self.move == "in" else (0.0, RING_Y0)
        self.y0, self.y1 = y0, y1
        sgn = 1.0 if y1 > y0 else -1.0
        T1 = abs(y1 - y0) / self.v
        self.T1 = T1
        self.t_end = T1 + RING_AFTER
        v = self.v
        path = _RingPath(y0, sgn * v, T1)
        R = kit.ring_R() if self.ring == "closed" else math.inf
        self.R = R
        self.I = kit.bar_inertia()
        self.path = path
        # the hand's motion every T1/1000 (the ring's pulse lasts a few hundredths of a second), the first second of the
        # coasting every 1 ms (a bar pulled after the magnet reaches the table's end in it), the rest every 10 ms
        te = np.unique(np.concatenate([np.linspace(0.0, T1, 1001), np.linspace(T1, T1 + 0.01, 21),
                                       np.linspace(T1 + 0.01, T1 + 1.0, 991), np.linspace(T1 + 1.0, self.t_end, 901)]))
        r = ind.move_ring_on_bar(tab, self.I, path, self.t_end, R=R, L=kit.ring_L(), t_eval=te,
                                 max_step=min(1e-3, T1 / 400), rtol=RTOL)
        self.r = {k: np.asarray(r[k]) for k in ("t", "alpha", "omega", "i", "y", "v", "emf", "torque",
                                                 "force_magnet", "hand_power", "kinetic", "heat_ring", "work_hand",
                                                 "residual")}
        self.scale = float(r["scale"])
        self.left = list(r["left_table"])
        self.t_stop = float(r["t"][-1])
        self.default_speed = 0.5
        self.stopped = self.T1 <= self.t_stop          # did the hand stop within the run (the table's range)?
        self._prepare()

    def _angle(self, t):
        r = self.r
        return _hermite(t, r["t"], r["alpha"], r["omega"])

    def _prepare(self):
        out = []
        r = self.r
        a_end, w_end = math.degrees(float(r["alpha"][-1])), float(r["omega"][-1])
        a_stop = math.degrees(self._angle(self.T1)) if self.stopped else None
        self._event(out, 0.0, "start", T("the magnet {how} at {v:g} m/s", how=RING_PHRASE[(self.move, self.ring)],
                                         v=self.v))
        if self.stopped and self.ring == "closed":
            self._event(out, self.T1, "hand",
                        T("the hand stops: the magnet's centre {y:.0f} mm from the ring's centre; the bar has turned "
                          "{a:.2f}° and turns on", y=1e3 * abs(self.y1), a=a_stop))
        elif self.stopped:
            self._event(out, self.T1, "hand", T("the hand stops: the magnet's centre {y:.0f} mm from the ring's centre",
                                                y=1e3 * abs(self.y1)))
        self._event(out, self.t_stop, "end", T("the run ends at {t:.3g} s", t=self.t_stop))
        if self.left:
            self._event(out, self.t_stop, "left", T("the bar has turned {a:.1f}° toward the magnet's path: the "
                                                    "computed table ends here (the bar turns on)", a=a_end))
        # checks
        led = float(np.max(np.abs(r["residual"]))) / self.scale if self.scale > 0 else 0.0
        self._check(out, "ledger", T("energy ledger: the hand's work = the bar's kinetic energy + the ring's heat + "
                                     "½Li²"), led, None, "",
                    T("the largest change of the sum along the run, relative to its largest term (the lab frame)"),
                    1e-8, ok=led <= 1e-8)
        if self.ring == "cut":
            mx = float(np.max(np.abs(r["alpha"])))
            self._check(out, "cut", T("the cut ring carries no current and stays"), mx, None, "rad",
                        T("a ring with a slit is not a closed loop: no current, no force (its gap's capacitance "
                          "neglected)"), 0.0, ok=mx == 0.0)
        else:
            # the angular momentum the bar takes while the hand moves, against the heavy-bar impulse (ℓ/R)∫Φ_y² dy
            # (valid while the bar has hardly moved; shown, not asserted)
            w = 2 * np.pi * self.v / (2 * kit.RING_A)
            delta = kit.skin_depth(w, kit.RING_SIGMA)
            self._check(out, "skin", T("the ring's skin depth against its wall"), 1e3 * delta, None, "mm",
                        T("the hand's speed sweeps the field over the ring's diameter in {t:.3g} s: at ω = πv/a the "
                          "skin depth is {d:.1f} mm, far beyond the 1 mm wall (the current uniform over its section)", t=2 * kit.RING_A / self.v, d=1e3 * delta), None,
                        ok=delta > 10 * kit.RING["wall"])
            tau = kit.ring_L() / kit.ring_R()
            self._check(out, "tau", T("the ring's L/R"), 1e3 * tau, None, "ms",
                        T("R = {R:.4g} mΩ (2πa/(σA), σ = {s:.1f} MS/m, the middle of 31–38 MS/m), L = {L:.4g} nH: "
                          "the current lags the EMF by {t:.3g} ms", R=1e3 * kit.ring_R(), s=1e-6 * kit.RING_SIGMA,
                          L=1e9 * kit.ring_L(), t=1e3 * tau), None, info=True)
            # the bar's turn where the run ends, and what it rests on (its size a hypothesis: no real bar was weighed)
            build = {"I": 1e7 * self.I, "a": 1e3 * kit.ARM, "b": 1e3 * kit.ARM_BAND[1]}
            if self.left:
                self._check(out, "swing", T("the bar's turn where the computed table ends"), a_end, None, "°",
                            T("far from the magnet nothing brakes the frictionless bar: it still turns at {w:.3g} rad/s. "
                              "The bar with its rings: I = {I:.4g} g·cm², arm {a:.1f} mm (the seller's photograph; "
                              "another device read: {b:.0f} mm). The size of the turn is a hypothesis until a real bar "
                              "is weighed", w=abs(w_end), **build), None, info=True)
            else:
                wmax = float(np.max(np.abs(r["omega"])))
                self._check(out, "swing", T("the bar's turn {t:g} s after the hand stops", t=RING_AFTER), a_end, None,
                            "°",
                            T("the bar has turned {s:.3g}° when the hand stops and coasts on, braked by the current of "
                              "its own motion: at the end of the run it still turns at {w:.2g} rad/s, {p:.2g} % of its "
                              "largest rate. The bar with its rings: I = {I:.4g} g·cm², arm {a:.1f} mm (the seller's "
                              "photograph; another device read: {b:.0f} mm); the needle without friction. The size of "
                              "the turn is a hypothesis until a real bar is weighed",
                              s=a_stop, w=abs(w_end), p=100 * abs(w_end) / wmax, **build), None, info=True)
        err = self.tab.error
        self._check(out, "table", T("the ring's flux table: its measured errors"),
                    err["interpolation_phi"] / err["phi_scale"], None, "",
                    T("Φ(α, y) through the ring of real section on its bar, every 0.025 rad and 2.5 mm: the spline "
                      "against direct values {p:.1e} of Φ's largest, its derivatives against differences {a:.2g} and "
                      "{y:.2g} Wb per rad and per m, quadrature {q:.1e}", p=err["interpolation_phi"] / err["phi_scale"],
                      a=err["interpolation_dalpha"], y=err["interpolation_dy"], q=err["quadrature_phi"] / err["phi_scale"]),
                    1e-4, ok=err["interpolation_phi"] <= 1e-4 * err["phi_scale"])
        out.sort(key=lambda x: x[0])
        self._pending = out
        self._k = 0

    def header(self):
        h = {"title": T("Lenz's rings: the magnet {how}", how=RING_PHRASE[(self.move, self.ring)]),
             "text": T("Two aluminium rings, one closed and one cut, are the curled ends of one light strip turning "
                       "on a needle. A hand moves the magnet along a ring's axis and stops; the bar turns on. The "
                       "engine computes in this run the ring's flux, its current, and the bar's turning by the "
                       "current's force, all in one."),
             "bench": {"kind": "rings", "ring": self.ring, "move": self.move, "v": self.v, "arm": kit.ARM,
                       "ring_d": kit.RING["d_out"], "band": kit.RING["width"], "wall": kit.RING["wall"],
                       "gap": kit.RING["gap"], "bar": kit.BAR, "I": self.I,
                       "magnet": {"d": kit.MAGNETS["d15x30"]["d"], "l": kit.MAGNETS["d15x30"]["l"]}, "R": None if math.isinf(self.R) else self.R,
                       "L": kit.ring_L(), "t_end": self.t_end, "t_stop": self.t_stop,
                       "alpha_range": list(self.tab.range[0]), "y_range": list(self.tab.range[1])},
             "circuit": {"netlist": {}, "slots": {}, "probes": {}},
             "measurables": MEASURABLES_RING, "units": {"t": T("s")}, "actions": [], "approximations": APPROX_RING}
        return h, {}

    def engine_modules(self):
        return ["core.em.induction", "core.data_alloys:al_6060", "core.data_alloys:ndfebn42"]

    def advance(self, t_target):
        asked = float(t_target)
        self._flush(self._reveal(min(asked, self.t_end)))
        self.t = max(self.t, asked)

    def frame(self):
        r = self.r
        t = min(self.t, self.t_stop)
        a = self._angle(t)
        w = _interp(t, r["t"], r["omega"])
        i = _interp(t, r["t"], r["i"])
        y, vm = self.path(t)            # the hand's own path
        meas = {"t_s": _r(t, 9), "alpha": _r(math.degrees(a), 7), "omega": _r(w, 6), "i": _r(i, 6),
                "y": _r(1e2 * y, 7), "vm": _r(vm, 6), "torque": _r(1e6 * _interp(t, r["t"], r["torque"]), 6),
                "Fm": _r(1e3 * _interp(t, r["t"], r["force_magnet"]), 6),
                "Wh": _r(1e6 * _interp(t, r["t"], r["work_hand"]), 6),
                "Ek": _r(1e6 * _interp(t, r["t"], r["kinetic"]), 6),
                "Qr": _r(1e6 * _interp(t, r["t"], r["heat_ring"]), 6)}
        if self.stopped and self.t >= self.T1 - 1e-12:
            meas["a_stop"] = _r(math.degrees(self._angle(self.T1)), 7)
        ring_i = [i, 0.0] if self.ring == "closed" else [0.0, 0.0]
        meta = {"bodies": {"Rb": {"theta": _r(a, 7), "i": [_r(x, 6) for x in ring_i]}, "M": {"z": _r(y, 7), "v": _r(vm, 6)}},
                "circuit": {"i": {}, "v": {}, "t": float(self.t)}, "meas": meas}
        return meta, {}


class _RingPath:
    """The hand's path (picklable): from y0 at the speed v until T1, then held."""

    def __init__(self, y0, v, T1):
        self.y0, self.v, self.T1 = float(y0), float(v), float(T1)

    def __call__(self, t):
        if t < self.T1:
            return self.y0 + self.v * t, self.v
        return self.y0 + self.v * self.T1, 0.0


RING_PHRASE = {("in", "closed"): T("pushed into the closed ring"), ("out", "closed"): T("pulled out of the closed ring"),
               ("in", "cut"): T("pushed into the cut ring"), ("out", "cut"): T("pulled out of the cut ring")}
MEASURABLES_RING = [
    {"id": "t_s", "label": T("Time"), "unit": "s"},
    {"id": "a_stop", "label": T("Bar's turn when the hand stops"), "unit": "°"},
    {"id": "alpha", "label": T("Bar's turn"), "unit": "°"},
    {"id": "omega", "label": T("Bar's angular velocity"), "unit": "rad/s"},
    {"id": "i", "label": T("Ring's current"), "unit": "A"},
    {"id": "y", "label": T("Magnet's centre from the ring's centre"), "unit": "cm"},
    {"id": "vm", "label": T("Magnet's speed"), "unit": "m/s"},
    {"id": "torque", "label": T("Torque on the bar"), "unit": "µN·m"},
    {"id": "Fm", "label": T("Ring's force on the magnet"), "unit": "mN"},
    {"id": "Wh", "label": T("Hand's work against the ring"), "unit": "µJ"},
    {"id": "Ek", "label": T("Bar's kinetic energy"), "unit": "µJ"},
    {"id": "Qr", "label": T("Heat in the ring"), "unit": "µJ"},
]
APPROX_RING = [
    T("the magnet Ø15 × 30 mm uniformly magnetised (B_r 1.30 T), moved by a hand at a constant speed along the ring's "
      "axis line, its start and stop sudden"),
    T("Labbox's device (order 838, item 2.14.84) at its printed minimums: rings 55 mm outside, 17 mm wide, 1 mm thick, "
      "160 mm; its build from the seller's photograph: one strip whose ends are curled into the rings under it, the 160 "
      "mm read as the overall length (the rings' centres 52.5 mm from the needle; another device read: 75 mm); the "
      "aluminium unnamed (31–38 MS/m, 34.5 taken); the needle without friction and the air's drag on the bar left out: "
      "the size of the turn is a hypothesis until a real bar is weighed"),
    T("the ring's current uniform over its section (its skin depth checked), its self-inductance to first order in "
      "its section; the cut ring carries no current; the bar's turning tilts the ring exactly (no small-angle "
      "approximation)"),
]


# ======================================================================================================================
# the pipe
# ======================================================================================================================
PIPE_T = 20.0
MAG_TEXT = {"d12x12": T("Ø12 × 12 mm"), "d10x20": T("Ø10 × 20 mm")}
TUBE_TEXT = {"cu10": T("copper 15 × 1.0"), "cu15": T("copper 15 × 1.5"), "al10": T("aluminium 15 × 1.0"),
             "pmma": T("acrylic 22 × 16")}


class PipeWorld(_Base):
    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        p = self.params = dict(params)
        self.mid = p["magnet"]
        tubes = [p["tube"]] + (["pmma"] if p.get("compare") == "plastic" and p["tube"] != "pmma" else [])
        self.tubes = tubes
        for tid in tubes:
            if not kit.fits(self.mid, tid):
                raise PointRefused(T("the magnet {m} does not pass the tube {t}: its bore is {b:.1f} mm",
                                     m=MAG_TEXT[self.mid], t=TUBE_TEXT[tid], b=2e3 * kit.TUBES[tid]["r_in"]),
                                   T("choose the other magnet or a tube with a wider bore"))
        self.mass = kit.MAGNETS[self.mid]["mass"]
        self.l = kit.MAGNETS[self.mid]["l"]
        self.runs = [self._fall(tid) for tid in tubes]
        self.t_end = PIPE_T
        main = self.runs[0]
        # a story of about 8–20 played seconds: the fastest fall's
        self.default_speed = 2.5 if main["t_out"] > 4.0 else 0.05   # (×2.5 and slow ×0.625: the labels differ)
        self._prepare()

    def _fall(self, tid):
        tb = kit.TUBES[tid]
        s0 = kit.TUBE_LENGTH + kit.RELEASE_ABOVE
        stop_s = -0.05          # the magnet's centre 5 cm below the tube's bottom: the run ends (a pad)
        if tb["sigma"] > 0:
            kinf, K = tube_drag(self.mid, tid)
        else:
            kinf, K = 0.0, None
        r = ind.move(self.mass, s0, 0.0, PIPE_T, g=-kit.G, drag=K, rtol=RTOL, atol=1e-14,
                     stop=lambda t, s, v: s - stop_s, max_step=0.01)
        t, s, v = r["t"], r["s"], r["v"]
        # the light gates at the tube's ends: the magnet's lower face passing each (Hermite on the run's own v)
        face = s - self.l / 2

        def cross(level):
            k = int(np.argmax(face < level))
            lo, hi = float(t[k - 1]), float(t[k])
            for _ in range(80):
                mid = 0.5 * (lo + hi)
                if _hermite(mid, t, face, v) > level:
                    lo = mid
                else:
                    hi = mid
            return 0.5 * (lo + hi)
        t_top, t_bot = cross(kit.TUBE_LENGTH), cross(0.0)
        # the largest speed inside, the entry included: the solver's steps there (10 ms) are finer resampled
        tq = np.unique(np.concatenate([t, np.linspace(0.0, min(0.3, float(t[-1])), 1501)]))
        sq = np.array([_hermite(x, t, s, v) for x in tq])
        inside = (sq >= 0.0) & (sq <= kit.TUBE_LENGTH)
        vmax = float(np.max(np.abs(np.interp(tq, t, v)[inside]))) if np.any(inside) else 0.0
        out = {"tid": tid, "r": {k: np.asarray(r[k]) for k in ("t", "s", "v", "heat_wall", "kinetic", "potential",
                                                               "residual")},
               "scale": float(r["scale"]), "t_top": t_top, "t_bot": t_bot, "t_out": float(t[-1]), "k_inf": kinf,
               "v_mid": float(np.interp(-kit.TUBE_LENGTH / 2, -s, v)), "vmax": vmax,
               "Rm": ind.magnetic_reynolds(tb["sigma"], vmax, tb["r_out"] - tb["r_in"]) if tb["sigma"] > 0 else 0.0}
        return out

    def _prepare(self):
        out = []
        for k, R in enumerate(self.runs):
            tid = R["tid"]
            tag = TUBE_TEXT[tid]
            self._event(out, 0.0, "release", T("the magnet {m} released above the tube ({t})", m=MAG_TEXT[self.mid],
                                               t=tag), {"tube": k})
            self._event(out, R["t_top"], "gate_top", T("the top gate: the magnet enters the tube ({t})", t=tag),
                        {"tube": k})
            self._event(out, R["t_bot"], "gate_bottom", T("the bottom gate: the magnet leaves the tube ({t}) after "
                                                          "{d:.3f} s between the gates", t=tag,
                                                          d=R["t_bot"] - R["t_top"]), {"tube": k})
            r = R["r"]
            led = float(np.max(np.abs(r["residual"]))) / R["scale"]
            self._check(out, "ledger" + ("" if k == 0 else ".1"), T("energy ledger: kinetic + potential + the wall's "
                                                                    "heat"), led, None, "",
                        T("the largest change of the sum along the fall, relative to its largest term"), TOL_LEDGER,
                        ok=led <= TOL_LEDGER)
            tb = kit.TUBES[tid]
            if tb["sigma"] > 0:
                vt = self.mass * kit.G / R["k_inf"]
                self._check(out, "terminal" + ("" if k == 0 else ".1"), T("the speed mid-tube against m g / K"),
                            abs(R["v_mid"]), vt, "m/s",
                            T("the engine's eddy drag of an infinite wall K = σ∫∫2πr B_r² dr dz = {K:.5g} N s/m "
                              "({t}, σ {s:.1f} MS/m): the terminal speed, reached within about 3 cm of the tube's top "
                              "(0.1–0.2 s)", K=R["k_inf"],
                              t=TUBE_TEXT[tid], s=1e-6 * tb["sigma"]), 1e-6)
                lo, hi = tb["band"]
                self._check(out, "sigma" + ("" if k == 0 else ".1"), T("the tube's conductivity: a band"),
                            1e-6 * tb["sigma"], None, "MS/m",
                            T("{t}: {s:.2f} MS/m taken (sheets: {lo:.1f}–{hi:.1f} MS/m; the speed ∝ 1/σ: "
                              "{a:.3f}–{b:.3f} cm/s mid-tube)", t=TUBE_TEXT[tid], s=1e-6 * tb["sigma"], lo=1e-6 * lo,
                              hi=1e-6 * hi, a=1e2 * vt * tb["sigma"] / hi, b=1e2 * vt * tb["sigma"] / lo), None,
                            info=True)
                rmt = ind.magnetic_reynolds(tb["sigma"], R["v_mid"], tb["r_out"] - tb["r_in"])
                self._check(out, "rm" + ("" if k == 0 else ".1"), T("magnetic Reynolds number µ₀σvw"), R["Rm"], None,
                            "", T("the eddy currents' own field against the magnet's, ≪ 1 for the quasi-static model "
                                  "without their reaction: {a:.2g} at the largest speed inside the tube (as the magnet "
                                  "enters it, braked within 0.1–0.2 s), {b:.2g} at the terminal speed",
                                  a=R["Rm"], b=rmt), 0.1, ok=R["Rm"] < 0.1)
                kd = ind.dipole_wall_drag(kit.moment(self.mid), tb["r_in"], tb["r_out"], tb["sigma"])
                self._check(out, "dipole" + ("" if k == 0 else ".1"), T("the point dipole's terminal speed"),
                            1e2 * self.mass * kit.G / kd, None, "cm/s",
                            T("the dipole formula K = 45µ₀²m²σ(r_in⁻³ − r_out⁻³)/3072 with m = B_r V/µ₀ gives "
                              "{d:.3f} cm/s against the finite magnet's {f:.3f} cm/s: a dipole overestimates the "
                              "braking of a long magnet in a close tube", d=1e2 * self.mass * kit.G / kd,
                              f=1e2 * vt), None, info=True)
            else:
                # free fall: the gates' times by the closed form s0 − g t²/2
                s0 = kit.TUBE_LENGTH + kit.RELEASE_ABOVE
                tt = math.sqrt(2 * (s0 - self.l / 2) / kit.G) - math.sqrt(2 * (s0 - self.l / 2 - kit.TUBE_LENGTH) / kit.G)
                self._check(out, "free" + ("" if k == 0 else ".1"), T("the time between the gates against free fall"),
                            R["t_bot"] - R["t_top"], tt, "s",
                            T("an insulator carries no current: the magnet falls freely, s = s₀ − g t²/2 (released "
                              "{a:.0f} mm above the tube's top; the air's drag neglected: an estimate of 2 % of the "
                              "weight at the bottom)", a=1e3 * kit.RELEASE_ABOVE), 1e-8)
        out.sort(key=lambda x: x[0])
        self._pending = out
        self._k = 0

    def header(self):
        tubes = [{"id": R["tid"], "material": kit.TUBES[R["tid"]]["material"], "bore": 2 * kit.TUBES[R["tid"]]["r_in"],
                  "wall": kit.TUBES[R["tid"]]["r_out"] - kit.TUBES[R["tid"]]["r_in"], "name": kit.TUBES[R["tid"]]["name"],
                  "sigma": kit.TUBES[R["tid"]]["sigma"]} for R in self.runs]
        h = {"title": T("Magnetic braking: the magnet {m} through {t}", m=MAG_TEXT[self.mid],
                        t=TUBE_TEXT[self.tubes[0]] if len(self.tubes) == 1 else T("copper and plastic side by side")),
             "text": T("A magnet is released above an upright tube 1 m long and falls through it. In a metal tube the "
                       "moving field drives currents round the wall that brake the magnet; the engine computes this "
                       "eddy drag from the magnet's field and the wall's conductivity in this run, with the fall."),
             "bench": {"kind": "pipe", "magnet": self.mid, "d": kit.MAGNETS[self.mid]["d"], "l": self.l,
                       "mass": self.mass, "Br": kit.BR, "tubes": tubes, "length": kit.TUBE_LENGTH,
                       "release": kit.RELEASE_ABOVE, "g": kit.G},
             "circuit": {"netlist": {}, "slots": {}, "probes": {}},
             "measurables": MEASURABLES_PIPE, "units": {"t": T("s")}, "actions": [], "approximations": APPROX_PIPE}
        return h, {}

    def engine_modules(self):
        return ["core.em.induction", "core.data_alloys:cu_dhp", "core.data_alloys:al_6060", "core.data_alloys:ndfebn42",
                "core.mechanics.earth_frame"]

    def advance(self, t_target):
        asked = float(t_target)
        self._flush(self._reveal(min(asked, self.t_end)))
        self.t = max(self.t, asked)

    def frame(self):
        t = min(self.t, self.t_end)
        bodies = {}
        meas = {"t_s": _r(t, 9)}
        for k, R in enumerate(self.runs):
            r = R["r"]
            tt = min(t, R["t_out"])
            s = _hermite(tt, r["t"], r["s"], r["v"])
            v = 0.0 if t >= R["t_out"] else _interp(tt, r["t"], r["v"])
            bodies[f"M{k}"] = {"z": _r(kit.TUBE_LENGTH / 2 - s, 7), "v": _r(-v, 6)}
            sfx = "" if k == 0 else "2"
            meas["h" + sfx] = _r(1e2 * s, 7)
            meas["v" + sfx] = _r(1e2 * -v, 7)
            meas["gate" + sfx] = _r(R["t_bot"] - R["t_top"], 9) if t >= R["t_bot"] else None
            meas["Q" + sfx] = _r(1e3 * _interp(tt, r["t"], r["heat_wall"]), 6)
        meas["gate_top"] = _r(self.runs[0]["t_top"], 9) if t >= self.runs[0]["t_top"] else None
        meas["m_g"] = _r(1e3 * self.mass, 7)
        meas["d_mm"] = 1e3 * kit.MAGNETS[self.mid]["d"]
        meas["l_mm"] = 1e3 * self.l
        tb = kit.TUBES[self.tubes[0]]
        meas["bore"] = _r(2e3 * tb["r_in"], 6)
        meas["wall"] = _r(1e3 * (tb["r_out"] - tb["r_in"]), 6)
        meas["sigma"] = _r(1e-6 * tb["sigma"], 6)
        meas["sigma_err"] = _r(0.5e-6 * (tb["band"][1] - tb["band"][0]), 4)
        meas["Br"] = kit.BR
        meas["L_g"] = kit.TUBE_LENGTH
        meta = {"bodies": bodies, "circuit": {"i": {}, "v": {}, "t": float(self.t)},
                "meas": {kk: vv for kk, vv in meas.items() if vv is not None}}
        return meta, {}


MEASURABLES_PIPE = [
    {"id": "t_s", "label": T("Time"), "unit": "s"},
    {"id": "h", "label": T("Magnet's height above the tube's bottom"), "unit": "cm"},
    {"id": "v", "label": T("Magnet's speed"), "unit": "cm/s"},
    {"id": "gate", "label": T("Time between the gates"), "unit": "s"},
    {"id": "Q", "label": T("Heat in the wall"), "unit": "mJ"},
    {"id": "h2", "label": T("Height in the plastic tube"), "unit": "cm"},
    {"id": "v2", "label": T("Speed in the plastic tube"), "unit": "cm/s"},
    {"id": "gate2", "label": T("Time between the gates, plastic tube"), "unit": "s"},
    {"id": "Q2", "label": T("Heat in the plastic tube's wall"), "unit": "mJ"},
    {"id": "gate_top", "label": T("Top gate passed at"), "unit": "s"},
    {"id": "m_g", "label": T("Magnet's mass"), "unit": "g"},
    {"id": "d_mm", "label": T("Magnet's diameter"), "unit": "mm"},
    {"id": "l_mm", "label": T("Magnet's length"), "unit": "mm"},
    {"id": "bore", "label": T("Tube's bore"), "unit": "mm"},
    {"id": "wall", "label": T("Tube's wall"), "unit": "mm"},
    {"id": "sigma", "label": T("Tube's conductivity (sheet)"), "unit": "MS/m", "sigma": "sigma_err"},
    {"id": "sigma_err", "label": T("its band's half-width"), "unit": "MS/m"},
    {"id": "Br", "label": T("Magnet's remanence (seller's sheet)"), "unit": "T"},
    {"id": "L_g", "label": T("Distance between the gates"), "unit": "m"},
]
APPROX_PIPE = [
    T("the magnet uniformly magnetised (B_r 1.30 T), falling coaxially without turning, rattling or rubbing; the "
      "tube perfectly round, 1 m long, its conductivity uniform (the sheets' band shown)"),
    T("the wall's eddy currents without their own field (the magnetic Reynolds number µ₀σvw checked ≪ 1); the drag of "
      "a finite tube from the infinite wall's end profile, a sum along the axis (the profile every 2 mm, a cubic "
      "spline between)"),
    T("the air's drag neglected (in the plastic tube, where the magnet falls fastest, an estimate of 2 % of its weight "
      "at the bottom, the air pushed through the gap); g the WGS 84 normal gravity in Moscow"),
]


# ======================================================================================================================
# the generator
# ======================================================================================================================
GEN_PERIODS_SHOWN = 4      # the scope's screen: four turns
GEN_RUNIN = 0.25           # s before the shown turns (the circuit's own transient, L/R ≤ 5 ms, long over)
LOAD_TEXT = {"open": T("open (the scope and the 87V's volts)"), "r10": T("10 Ω and the 87V's mA input"),
             "short": T("shorted through the 87V's A input")}


class GeneratorWorld(_Base):
    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        from lfphys.theories.approx import circuits as C
        from lfphys.theories.approx.circuits_elements import Resistor
        from lfphys.theories.approx.induction_circuit import MagnetCoil
        p = self.params = dict(params)
        self.cid = p["gen_coil"]
        self.f = float(p["rate"])
        self.load = p["load"]
        cd = kit.coil_data(self.cid)
        self.cd = cd
        g = TABLES["generator"][self.cid]
        th = 2 * np.pi * np.arange(len(g["psi"])) / len(g["psi"])
        tab = ind.LinkageTable("theta", th, np.asarray(g["psi"]), np.zeros(th.size), error=dict(g["error"]))
        tab.dpsi = tab(th, 1)
        self.tab = tab
        w = 2 * np.pi * self.f
        self.w = w
        T_per = 1.0 / self.f
        self.t_show0 = GEN_RUNIN
        self.t_end = GEN_RUNIN + GEN_PERIODS_SHOWN * T_per
        ckt = C.Circuit()
        el = MagnetCoil("G", "a", "b", tab, L=cd["L"], R=cd["R"], motion=_Spin(w))
        ckt.add(el)
        if self.load == "open":
            ckt.add(*METER.voltmeter("VM", "b", "a", capacitance=False))
            ckt.add(Resistor("P1", "b", "a", R_PROBE))
        else:
            term = "mA" if self.load == "r10" else "A"
            if self.load == "r10":
                ckt.add(Resistor("RL", "b", "c", kit.R_LOAD))
                ckt.add(*METER.ammeter("AM", "c", "a", terminal=term))
            else:
                ckt.add(*METER.ammeter("AM", "b", "a", terminal=term))
            ckt.add(Resistor("P1", "b", "a", R_PROBE))
        ckt.add(Resistor("gnd", "a", "0", 1e-3))      # the floating coil tied to the scope's earth (no current)
        n = int(round(GEN_PERIODS_SHOWN * 500))
        self.ts = np.arange(n + 1) * (T_per / 500)            # the shown turns' samples (the scope's grid)
        tp = np.concatenate([np.linspace(0.0, GEN_RUNIN, 101)[:-1], GEN_RUNIN + self.ts])
        tr = ckt.transient(self.t_end, start="zero", reltol=1e-8, iabstol=1e-12, t_points=tp,
                           hmax=T_per / 200)
        res = tr.run()
        x = res["x"]
        self.tt = np.asarray(res["t"])
        self.i = x[:, ckt.node("G.i")]
        self.vba = np.asarray(res["v"]["b"]) - np.asarray(res["v"]["a"])
        self.theta = w * self.tt
        self.emf = np.array([el.emf(np.r_[0, 0, ii], t) for ii, t in zip(self.i, self.tt)])
        self.torque = np.array([el.drive_force(np.r_[0, 0, ii], t) for ii, t in zip(self.i, self.tt)])
        self.energy = tr.energy()
        self.tellegen = float(tr.tellegen)
        # the shown turns: the scope's record and the meter's AC reading over them
        sel = self.tt >= GEN_RUNIN - 1e-12
        assert int(np.sum(sel)) == self.ts.size
        tip = self.vba[sel]
        trc = SCOPE.trace(self.ts, tip, attenuation=10, coupling="dc")
        self.ch1 = trc["v"]
        self.tdiv = GEN_PERIODS_SHOWN * T_per / 10
        self.vdiv = pick_div(float(np.max(np.abs(self.ch1))) + 1e-9, V_DIVS + (5.0,))
        isel = self.i[sel]
        ts = self.ts
        if self.load == "open":
            self.rd = METER.read_ac(ts, tip, 0.0, ts[-1], frequency=self.f, quantity="V")
        else:
            self.rd = METER.read_ac(ts, isel, 0.0, ts[-1], frequency=self.f, quantity="A",
                                    terminal="mA" if self.load == "r10" else "A")
        # the display's value in the unit of the input in use, as the meter writes it
        self.unit, self.k_meter = {"open": ("V", 1.0), "r10": ("mA", 1e3), "short": ("A", 1.0)}[self.load]
        # the motor's mean torque over the shown turns (whole periods) and the mean power into the circuit's heat
        tq = self.torque[sel]
        self.tq_mean = float(np.sum(np.diff(ts) * (tq[1:] + tq[:-1]) / 2) / ts[-1])
        Rt = cd["R"] + (kit.R_LOAD + BURDEN["mA"] if self.load == "r10" else BURDEN["A"] if self.load == "short" else
                        R_IN_OPEN)
        self.R_tot = Rt
        self.default_speed = float(self.ts[-1]) / 5.0
        p_heat = Rt * isel ** 2
        self.p_mean = float(np.sum(np.diff(ts) * (p_heat[1:] + p_heat[:-1]) / 2) / ts[-1])
        self._prepare()

    def _prepare(self):
        out = []
        cd = self.cd
        self._event(out, 0.0, "start", T("the motor spins the magnet at {f:g} rev/s before {coil}, {load}", f=self.f,
                                         coil=COIL_TEXT[self.cid], load=LOAD_TEXT[self.load]))
        psi0 = float(self.tab.psi[0])
        # the steady sinusoid: amplitude Ψ₀ω/|R + jωL| (the circuit's closed form), the EMF Ψ₀ω
        amp_i = psi0 * self.w / abs(self.R_tot + 1j * self.w * cd["L"])
        k0 = self.tt >= GEN_RUNIN - 1e-12
        imax = float(np.max(np.abs(self.i[k0])))
        self._check(out, "amp", T("the current's amplitude against Ψ₀ω/|R + jωL|"), imax, amp_i, "A",
                    T("the circuit's steady sinusoid (Ψ(θ) = Ψ₀ cos θ, Ψ₀ = {p:.6g} mWb, R = {R:.6g} Ω with the "
                      "meter's and the load's, L = {L:g} mH printed), after {t:g} s of run-in",
                      p=1e3 * psi0, R=self.R_tot, L=1e3 * cd["L"], t=GEN_RUNIN), 2e-3)
        emax = float(np.max(np.abs(self.emf)))
        self._check(out, "emf", T("the EMF's amplitude against Ψ₀ω"), emax, psi0 * self.w, "V",
                    T("the spinning diametric magnet's EMF −dΨ/dt = Ψ₀ω sin ωt"), 1e-4)
        rel = abs(self.tq_mean * self.w - self.p_mean) / max(self.p_mean, 1e-30)
        self._check(out, "power", T("the motor's mean power against the circuit's heat"), rel, None, "",
                    T("⟨torque⟩·ω = {a:.5g} mW against ⟨R i²⟩ = {b:.5g} mW over the shown turns",
                      a=1e3 * self.tq_mean * self.w, b=1e3 * self.p_mean), 2e-3, ok=rel <= 2e-3)
        self._check(out, "tellegen", T("the solver's consistency: Kirchhoff's laws (Tellegen)"), self.tellegen, None,
                    "", T("the largest |Σp| over the run's largest |p|"), 1e-6, ok=self.tellegen <= 1e-6)
        err = self.tab.error
        self._check(out, "table", T("the generator's linkage table: its measured errors"),
                    err["interpolation_psi"] / err["psi_scale"], None, "",
                    T("Ψ(θ) of the diametric magnet spinning about its own axis, 16 angles: interpolation {i:.1e}, "
                      "quadrature {q:.1e} of Ψ₀; Ψ(θ) = Ψ₀ cos θ (the engine's test: to 10⁻¹⁰)",
                      i=err["interpolation_psi"] / err["psi_scale"], q=err["quadrature_psi"] / err["psi_scale"]),
                    1e-8, ok=err["interpolation_psi"] <= 1e-8 * err["psi_scale"])
        if self.load != "open":
            fuse = FUSE_MA if self.load == "r10" else 11.0
            self._check(out, "fuse", T("the meter's fuse"), imax, None, "A",
                        T("the current's peak {i:.4g} A against the input's {f:g} A fuse", i=imax, f=fuse), None,
                        ok=imax < fuse)
        why = METER.note(self.rd, self.f)
        if why is not None:
            self._check(out, "meter", T("the 87V's AC reading: the rms, its accuracy not specified"),
                        self.rd.shown * self.k_meter, None, self.unit, why, None, info=True)
        self._event(out, float(self.ts[-1]), "end", T("{n} turns shown", n=GEN_PERIODS_SHOWN))
        out.sort(key=lambda x: x[0])
        self._pending = out
        self._k = 0

    def header(self):
        cd = self.cd
        rd = self.rd
        h = {"title": T("The generator: the magnet spun at {f:g} rev/s before {coil}", f=self.f,
                        coil=COIL_TEXT[self.cid]),
             "text": T("A diametrically magnetised NdFeB magnet (ALB-D8X0DIA, 12.7 × 25.4 mm) spins about its own axis "
                       "10 mm before the face of LD's coil, driven by a motor. The engine computes in this run the "
                       "coil's flux linkage at each angle, the alternating EMF, the current the load lets flow and the "
                       "torque the motor must give."),
             "bench": {"kind": "generator", "coil": self.cid, "turns": cd["turns"], "R": cd["R"], "L": cd["L"],
                       "bore": 2 * cd["p"], "outer": 2 * (cd["p"] + cd["t"]), "length": cd["length"],
                       "casing": 2 * kit.CASING_HALF, "f": self.f, "load": self.load, "centre": kit.GEN_CENTRE,
                       "magnet": {"d": kit.MAGNETS["d8x0dia"]["d"], "l": kit.MAGNETS["d8x0dia"]["l"],
                                  "item": "ALB-D8X0DIA"}, "t_end": self.t_end - GEN_RUNIN},
             "circuit": {"netlist": self._netlist(), "slots": {"load": self.load}, "probes": {}},
             "scope": {"bench": "generator", "timeDiv": self.tdiv, "dt": float(self.ts[1] - self.ts[0]),
                       "mode": "fixed", "channels": [{"id": "CH1", "probe": "10:1", "coupling": "dc",
                                                      "perDiv": self.vdiv, "offsetDiv": 0.0}]},
             "measurables": with_units(MEASURABLES_GEN, METER_IDS, self.unit), "units": {"t": T("s")}, "actions": [],
             "approximations": APPROX_GEN,
             "reading": {"text": display_text(rd, ac=True)}}
        return h, {}

    def _netlist(self):
        if self.load == "open":
            return {"G": ["a", "b"], "VM": ["b", "a"], "P1": ["b", "a"]}
        if self.load == "r10":
            return {"G": ["a", "b"], "RL": ["b", "c"], "AM": ["c", "a"], "P1": ["b", "a"]}
        return {"G": ["a", "b"], "AM": ["b", "a"], "P1": ["b", "a"]}

    def engine_modules(self):
        return ["core.em.induction", "theories.approx.induction_circuit", "theories.approx.circuits",
                "theories.models.instruments_electric", "core.data_alloys:ndfebn42"]

    def advance(self, t_target):
        asked = float(t_target)
        self._flush(self._reveal(min(asked, self.ts[-1])))
        self._scope_upto(min(asked, float(self.ts[-1])))
        self.t = max(self.t, asked)

    def frame(self):
        t = min(self.t, float(self.ts[-1]))
        tg = t + GEN_RUNIN
        i = _interp(tg, self.tt, self.i)
        vba = _interp(tg, self.tt, self.vba)
        k = int(np.clip(np.searchsorted(self.ts, t + 1e-9 * (self.ts[1] - self.ts[0]), side="right") - 1, 0,
                        self.ts.size - 1))
        th = self.w * tg
        rd = self.rd
        cur = {"G": _r(i, 9), "P1": _r(vba / R_PROBE, 9)}
        if self.load == "open":
            cur["VM"] = _r(vba / R_METER_V, 9)
        else:
            cur["AM"] = _r(i - vba / R_PROBE, 9)
            if self.load == "r10":
                cur["RL"] = cur["AM"]
        circ = {"i": cur, "v": {"a": 0.0, "b": _r(vba, 9)}, "t": float(self.ts[k])}
        if self.load == "r10":
            circ["v"]["c"] = _r(vba - kit.R_LOAD * i, 9)
        meas = {"t_s": _r(t, 9), "theta": _r(math.degrees(th % (2 * math.pi)), 6), "emf": _z(_interp(tg, self.tt, self.emf), 1e-9),
                "V1": _r(float(self.ch1[k]), 7), "I": _r(1e3 * i, 7) if self.load != "open" else None,
                "D": None if rd.shown is None else _r(rd.shown * self.k_meter, 7),
                "D_err": _r(rd.err_high * self.k_meter, 3) if rd.err_high is not None else None,
                "torque": _z(1e3 * _interp(tg, self.tt, self.torque), 1e-9, 6), "f": self.f}
        done = self.t >= float(self.ts[-1]) - 1e-12
        if done:
            meas["tq_mean"] = _r(1e3 * self.tq_mean, 6)
            meas["P"] = _r(1e3 * self.p_mean, 6)
        meta = {"circuit": circ, "bodies": {"M": {"phi": _r(th % (2 * math.pi), 7)}},
                "readings": {("VM" if self.load == "open" else "AM"): display_text(rd, ac=True)},
                "meas": {kk: vv for kk, vv in meas.items() if vv is not None}}
        why = METER.note(rd, self.f)
        if why is not None:                 # the reason the reading has no accuracy, shown in the accuracy's place
            meta["meas_note"] = {"D_err": why}
        return meta, {}


class _Spin:
    """The motor: θ = ωt (picklable)."""

    def __init__(self, w):
        self.w = float(w)

    def __call__(self, t):
        return self.w * t, self.w


MEASURABLES_GEN = [
    {"id": "t_s", "label": T("Time on the screen"), "unit": "s"},
    {"id": "theta", "label": T("Magnet's angle"), "unit": "°"},
    {"id": "emf", "label": T("EMF in the turns"), "unit": "V"},
    {"id": "V1", "label": T("Scope CH1"), "unit": "V"},
    {"id": "I", "label": T("Current"), "unit": "mA"},
    # (at the motor's 5–20 Hz the manual gives the AC reading no accuracy: the reading declares no σ, D_err is null in
    # every frame and the frame's meas_note says why in its place)
    {"id": "D", "label": T("87V display (AC): the rms")},
    {"id": "D_err", "label": T("87V display's accuracy")},
    {"id": "torque", "label": T("Torque the motor gives"), "unit": "mN·m"},
    {"id": "tq_mean", "label": T("Motor's mean torque"), "unit": "mN·m"},
    {"id": "P", "label": T("Mean power into heat"), "unit": "mW"},
    {"id": "f", "label": T("Motor's rate"), "unit": T("rev/s")},
]
APPROX_GEN = [
    T("ALB-D8X0DIA (N42, 12.7 × 25.4 mm, diametric) uniformly magnetised across its axis (B_r 1.30 T), spinning at a "
      "constant rate about its own axis, 10 mm from the winding's face, its axis along a side of the square turns"),
    T("LD's coil with its printed R and L; the circuit lumped (Kirchhoff's laws); the 87V's inputs as printed (mA 1.8 "
      "Ω, A 0.03 Ω, volts 10 MΩ); the scope's 10X probe 10 MΩ"),
    T("the 87V's AC reading is the rms over the shown turns: its manual specifies AC volts from 30 Hz and amperes from "
      "45 Hz, the magnet turns 5–20 times a second, so what a real 87V would show there is not known from the manual"),
    T("the shown turns after 0.25 s of run-in (the circuit's own transient, L/R ≤ 5 ms, long over)"),
]
