# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S12's four benches as worlds (RULES.md §10, «A different simulation per set-up»; ``viz.Simulation`` dispatches by
the parameter ``bench``):

* ``PendulumWorld`` — a bob on a thread released from rest (one pendulum, or two bobs or three amplitudes side by
  side), in time: the engine's swing (``oscillators.Pendulum.release``) computed ahead and revealed as the time reaches
  it: the angle every 1/50 s (``swing``), the light gate's periods (``period`` events, every second crossing of the
  vertical), the turning points, the energy ledger (the bob's drag, the thread's drag);
* ``SpringWorld`` — a mass on one of LD's springs pulled down and released, in time: the coil's modes
  (``oscillators.SpringOscillator.run``), the end's height every 1/60 s (``trace``), the coil's shape in each frame, the
  light gate's periods at the rest position;
* ``ResonanceWorld`` — LD 352 07 with 100 g and a disc in air or in water driven by the motor's eccentric, on an axis
  over the drive's frequency: each position the steady state by the engine's time integration from its harmonic-balance
  state (``SpringOscillator.steady_state``), with the harmonic balance as its second method;
* ``DrivenWorld`` — the same bench in time: the motor switched on at one frequency, the swing building up from rest.

Orchestration only: every motion is the engine's; the worlds sample it, count the gate's crossings and say it.
"""

from __future__ import annotations

import hashlib
import json
import math

import numpy as np
from lfviz.headless import PointRefused
from lfviz.sim import Simulation as BaseSimulation

from lfphys.core.mechanics import Medium
from lfphys.core.mechanics import oscillators as O
from lfphys.i18n import T, text_of
from lfphys.theories.models import drag_cylinder as DC

from . import kit

RATE_P = 50.0       # the pendulum's samples per world second (its plot)
RATE_S = 60.0       # the spring's
CHUNK_S = 0.5       # samples are sent at least every half second of world time (and at the frame's time)
COIL_S = np.linspace(0.0, 1.0, 11)   # the coil's points sent for drawing (fractions of the coil from the top)
#: the swings' relative tolerance: at the engine's default (1e-11) the energy balance of a 40–60 s swing reached
#: 0.8–1.25e-8 on this bench's grid (W12, 2026-12-19: 1.25e-8 at 0.2 m of thread and 5°; the engine states 2e-8 over
#: 100 periods at its default since review R-AB4a-OSC-S04); at 1e-12 it is ≤ 3e-9 there, for about 40 % more CPU
RTOL_P = 1e-12
TOL_ENERGY_P = 1e-8  # the world's own tolerance at RTOL_P (the engine's stated 2e-8 is for its default 1e-11)
TOL_ENERGY_S = 1e-7  # a spring's: its modes at rtol 1e-10 over 20 s (measured ≤ 4e-8 on the bench's grid)
#: the steady state's power balance over its last period: the motor's mean power against the disc's, relative to the
#: disc's (review R-S12, N-1). What is left of the free oscillation the harmonic-balance start excites exchanges energy
#: with the motor: off the peaks, where the disc takes little, the two differ by up to 6.1 % after 40 periods (PA3,
#: 2026-12-21, every frequency of the air's 0.05–0.2 mm and the water's 0.05–0.5 mm points: the worst near 1.52 f₀, the
#: sweep's high end, `response_checks/out/power_balance_sweep.json`; ≤ 10⁻³ at the peaks; relative to the power that
#: swings to and fro ≤ 2·10⁻⁴). The disc's power is the steady state's dissipation shown
TOL_POWER = 1e-1
#: the time integration's first harmonic against the harmonic balance: the quadratic drag's higher harmonics, measured
#: ≤ 4.1e-3 at Q ≈ 3 (water, 10 mm), ≤ 2e-4 at the small drives
TOL_HB = 1e-2
#: the amplitude's change over the last period of a steady state: measured ≤ 2.3e-4 off the resonance at 0.2–2 mm in
#: water (the free oscillation's remainder beats against a small forced swing), ≤ 2.3e-6 in air
TOL_SETTLED = 3e-4
TOL_K = 2e-9         # the period of a swing without drag against 2K(m)/π (the engine's tests: ≤ 1.2e-11 to 120°)
#: a refused drive's run from rest at the resonance, until a coil closes (the air's Q ≈ 170 at 0.5 mm: the swing nears
#: its harmonic balance over 2Q/ω ≈ 40 s)
RES_FROM_REST_S = 400.0
#: Keulegan & Carpenter's plates within this factor of a point's Keulegan–Carpenter number give its band
KC_WINDOW = 1.3


def _r(x, digits: int = 6):
    """A drawn value to 6 significant digits (far below a pixel); None stays None."""
    return None if x is None else float(f"{float(x):.{digits}g}")


def _shown(text):
    """A text whose numbers are only shown: its arguments to 6 significant digits (the atlases' size)."""
    if not isinstance(text, T) or not text.args:
        return text
    return T(text.msgid, **{k: (_r(v) if isinstance(v, float) and math.isfinite(v) else _shown(v))
                            for k, v in text.args.items()})


def real_angle(params: dict, seed: int) -> float:
    """The release's real angle (°): the protractor's mark ``theta0`` plus a setting error drawn uniformly within
    ± ``angle_error_deg``, from a generator seeded by the seed and the set-up together (RULES.md §10: the seed alone would
    give every point of an atlas the same error; as S03's launcher); the mark itself when the bound is 0."""
    err = float(params.get("angle_error_deg", 0.0) or 0.0)
    ang = float(params["theta0"])
    if err <= 0.0:
        return ang
    key = int.from_bytes(hashlib.sha256(json.dumps(params, sort_keys=True, default=str).encode()).digest()[:8], "big")
    return ang + float(np.random.default_rng([int(seed), key]).uniform(-err, err))


def _refuse(exc, hint=None):
    return PointRefused(text_of(exc), hint)


def _band_text(bob_id):
    """The thread's band as words: its light and heavy ends (``kit.THREAD_ENDS``)."""
    if bob_id == "ld":
        return T("0.2 mm or 0.5 mm of steel wire")
    return T("0.2 mm of polyamide or 0.5 mm of cotton")


class _Base(BaseSimulation):
    """What the benches share: messages collected with their times and emitted in time order, checks."""

    def _check(self, out, cid, label, value, ref, unit, note, tol, ok=None, info=False, t=0.0, group=None):
        rel = None
        if ok is None and ref is not None and ref != 0 and value is not None:
            rel = (value - ref) / abs(ref)
        d = {"type": "check", "t": t, "id": cid, "label": label, "value": value, "ref": ref, "unit": unit,
             "rel": rel, "tol": tol, "note": _shown(note)}
        if group is not None:
            d["group"] = group
        if ok is not None:
            d["ok"] = bool(ok)
        if info:
            d["info"] = True
        out.append((t, d, None))

    def _flush(self, out):
        out.sort(key=lambda x: x[0])
        for _t, meta, blobs in out:
            self.emit(meta, blobs)

    def max_step(self):
        return None


# ======================================================================================================================
# the pendulum
# ======================================================================================================================
BOB_TEXT = {"steel": T("steel ball 25.4 mm"), "wood": T("wooden ball 25.4 mm"), "ld": T("LD's ball 346 39, 60 mm")}
BOB_SHORT = {"steel": T("steel"), "wood": T("wood"), "ld": T("LD ball")}


class PendulumWorld(_Base):
    default_speed = 1.0
    speed_range = (0.01, 20.0)

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        p = self.params = dict(params)
        self.place = p["place"]
        self.Lth = float(p["thread_m"])
        self.t_end = float(p["t_end"])
        self.g = kit.g_at(self.place)
        th0 = float(p["theta0"])
        mode = p.get("compare", "none")
        if mode == "bobs":
            specs = [("steel", th0), ("wood", th0)]
        elif mode == "amplitudes":
            specs = [(p["bob"], 5.0), (p["bob"], 45.0), (p["bob"], 90.0)]
        else:
            specs = [(p["bob"], real_angle(p, seed))]
        self.mode = mode
        self.specs = specs
        self.marks = [th0 if mode == "none" else a for _b, a in specs]
        try:
            self.P = [kit.pendulum(b, self.Lth, self.place) for b, _a in specs]
            self.S = [P.release(a, self.t_end, rtol=RTOL_P) for P, (_b, a) in zip(self.P, specs)]
        except ValueError as e:
            raise _refuse(e, T("release from a smaller angle: a thread pulls but cannot push")) from None
        n = int(math.floor(self.t_end * RATE_P)) + 1
        self.ts = np.arange(n) / RATE_P
        self.ang = [np.asarray(s.state(self.ts)["angle"], float) for s in self.S]
        # the light gate under the pivot: every second crossing of the vertical ends a period (the first crossing
        # starts the count); the turning points give the amplitude
        self.cross = [np.array([r["t"] for r in s.events["zero"]]) for s in self.S]
        self.turn = [(np.array([r["t"] for r in s.events["high"]]), np.array([r["theta"] for r in s.events["high"]]))
                     for s in self.S]
        self.sent = [0] * len(self.S)
        self.n_ev = 0           # the main pendulum's periods announced
        self.started = False
        self.ended = False

    # --- the gate and the turning points ----------------------------------------------------------------------------
    def _gate(self, k, t):
        """(n, last period, mean period) by the light gate at t for pendulum k: n full periods counted."""
        c = self.cross[k]
        m = int(np.searchsorted(c, t + 1e-12, side="right"))   # crossings by t
        n = (m - 1) // 2 if m >= 1 else 0
        if n < 1:
            return 0, None, None
        return n, float(c[2 * n] - c[2 * n - 2]), float((c[2 * n] - c[0]) / n)

    def _amp(self, k, t):
        tt, th = self.turn[k]
        j = int(np.searchsorted(tt, t + 1e-12, side="right"))
        return float(th[j - 1]) if j else float(self.specs[k][1])

    def engine_modules(self):
        return ["core.mechanics.oscillators", "theories.models.drag_quadratic", "theories.models.drag_cylinder",
                "core.mechanics.earth_frame", "core.data:air"]

    # --- the header --------------------------------------------------------------------------------------------------
    def header(self):
        P0 = self.P[0]
        pend = []
        for (b, a), P, mark in zip(self.specs, self.P, self.marks):
            pend.append({"bob": b, "label": BOB_TEXT[b], "short": BOB_SHORT[b], "d": P.bob.diameter, "m": P.bob.mass, "l": P.l,
                         "theta0": float(a), "mark": float(mark), "T_simple": P.T_simple, "T_K": P.period(float(a))})
        meas = [{"id": "angle", "label": T("Angle"), "unit": "°"},
                {"id": "amp", "label": T("Amplitude"), "unit": "°"},
                {"id": "T_gate", "label": T("Last period (light gate)"), "unit": "s", "ref": "T_K",
                 "ref_label": T("2K(m)/π without air")},
                {"id": "T_K", "label": T("2K(m)/π at this amplitude, without air"), "unit": "s"},
                {"id": "T_mean", "label": T("Mean period"), "unit": "s", "ref": "T_simple", "ref_label": T("2π√(l/g)")},
                {"id": "T_simple", "label": T("2π√(l/g)"), "unit": "s"},
                {"id": "n_gate", "label": T("Periods counted")},
                {"id": "E_left", "label": T("Energy left"), "unit": "%"},
                {"id": "lost_bob", "label": T("Lost to the bob's drag"), "unit": "%"},
                {"id": "lost_thread", "label": T("Lost to the thread's drag"), "unit": "%"},
                {"id": "d_bob", "label": T("Bob's diameter"), "unit": "mm"}]
        ttl = {"bobs": T("The pendulum: a steel and a wooden bob side by side"),
               "amplitudes": T("The pendulum: three amplitudes side by side")}.get(
                   self.mode, T("The pendulum: {bob} on {L} m of thread", bob=BOB_TEXT[self.specs[0][0]],
                                L=f"{self.Lth:g}"))
        h = {"title": ttl,
             "text": T("A bob hangs on a thread from a fixed pivot and is released from rest. Its swing is computed in "
                       "this run by the engine: the bob a sphere turning with the thread about the pivot, the gravity "
                       "at the bench's place, the air's buoyancy, the air the bob carries along, the bob's drag by the "
                       "measured curve of a sphere and the thread's drag element by element; the light gate under the "
                       "pivot counts the periods, and the energy lost to each drag is carried along the swing."),
             "bench": {"kind": "pendulum", "g": self.g, "place": self.place, "lat": kit.PLACES[self.place],
                       "thread_m": self.Lth, "thread_d": kit.THREAD_D, "thread_mass": P0.suspension.mass,
                       "pendulums": pend, "t_end": self.t_end,
                       "compare": self.mode, "sample_dt": 1.0 / RATE_P},
             "measurables": meas, "units": {"t": T("s")}, "actions": [],
             "approximations": [
                 T("the bob a rigid sphere turning with a straight, inextensible thread of 0.3 mm (an assumption: "
                   "0.2–0.5 mm) whose own mass is uniform along it (polyamide, 1140 kg/m³, assumed; LD's ball on its "
                   "steel wire); the pivot fixed and without friction"),
                 T("the drags quasi-steady: the bob's by the measured curve of a smooth sphere, the thread's by Sucker "
                   "& Brauer's cylinder correlation, each at its instantaneous Reynolds number; no history force (its "
                   "bound in the checks); the air at rest at every instant (the wake the bob meets again on each "
                   "return is not modelled), C_A = ½")]}
        return h, {}

    # --- time ------------------------------------------------------------------------------------------------------
    def _first_checks(self, out):
        for k, (P, S) in enumerate(zip(self.P, self.S)):
            grp = BOB_TEXT[self.specs[k][0]] if len(self.S) > 1 else None
            sfx = "" if k == 0 else f".{k}"
            a0 = float(self.specs[k][1])
            bal = S.energy_balance(2001)
            self._check(out, "energy" + sfx, T("energy balance E_k + E_p + losses = E₀ along the swing"), bal, None, "",
                        T("the largest deviation along the computed swing, relative to E₀: the work of the bob's drag, "
                          "the thread's drag, the buoyancy and the air carried along is carried in the run; this "
                          "world's tolerance {tol:.0e} at rtol 10⁻¹² (the engine states 2·10⁻⁸ at its default 10⁻¹¹)",
                          tol=TOL_ENERGY_P), TOL_ENERGY_P,
                        ok=bal <= TOL_ENERGY_P, group=grp)
            if k == 0:
                # the second method: the same pendulum without drag, its first period by the gate against 2K(m)/π
                Pn = kit.pendulum(self.specs[k][0], self.Lth, self.place, drag=False)
                sn = Pn.release(a0, 2.2 * Pn.period(a0))
                per = sn.periods("zero")
                Tn = float(per["T"][0])
                self._check(out, "closed" + sfx, T("period without drag (the engine's swing)"), Tn, Pn.period(a0), "s",
                            T("the same pendulum with every drag removed (the buoyancy and the air carried along kept), "
                              "its first period by the gate, against the closed form T₀·2K(m)/π, m = sin²(θ₀/2), "
                              "with T₀ from the bob's and the thread's moments of inertia, the buoyancy and the air "
                              "carried along"),
                            TOL_K, group=grp)
                d = O.double_pendulum_correction(P.l, P.bob.diameter, P.g)
                self._check(out, "rigid", T("the bob turning with the thread"), d["ratio_minus_1"], None, "",
                            T("the bob is taken as fixed to its thread; hung by a flexible point it would be a second "
                              "pendulum of length r, and the period would change by {d:.1e} (computed)",
                              d=d["ratio_minus_1"]), None, info=True)
                # the thread's own mass (review R-S12, S-1): the small swing's period against a massless thread, at
                # the bench's thread and at its band's light and heavy ends (closed forms of the drag-free model)
                bid = self.specs[k][0]

                def t0(d=kit.THREAD_D, rho=None, _b=bid):
                    return kit.pendulum(_b, self.Lth, self.place, thread_d=d, thread_rho=rho, drag=False).T0
                ppm = [1e6 * (1.0 - t0(d, r) / t0(d, 0.0)) for d, r in ((kit.THREAD_D, None),) + kit.THREAD_ENDS[bid]]
                self._check(out, "thread_mass", T("the thread's own mass"), P.suspension.mass, None, "kg",
                            T("the thread's own mass, {m:.3g} g, shortens the small swing's period by {p:.0f} ppm (a "
                              "uniform thread from the pivot to the knot turning with the bob); over the thread's band "
                              "({band}) by {a:.0f} to {b:.0f} ppm", m=1e3 * P.suspension.mass, p=ppm[0],
                              band=_band_text(bid), a=ppm[1], b=ppm[2]), None, info=True)
                st = O.stokes_sphere(P.bob.diameter, 2 * math.pi / P.T0, P.medium.rho, P.medium.mu)
                Ps = O.Pendulum(P.bob, P.l, suspension=P.suspension, medium=Medium(
                    rho=P.medium.rho, added_mass=st["added_mass_fraction"], mu=P.medium.mu), g=P.g)
                self._check(out, "added_mass", T("the air carried along: Stokes's band"), Ps.T0 / P.T0 - 1.0, None, "",
                            T("the bob carries C_A = ½ of the air it displaces; Stokes's theory of a small oscillation "
                              "gives C_A = {c:.2f} at this period, which would lengthen the period by {d:.1e}; the "
                              "buoyancy and C_A = ½ lengthen it by {b:.1e} against vacuum", c=st["added_mass_fraction"],
                              d=Ps.T0 / P.T0 - 1.0,
                              b=P.T0 / O.Pendulum(P.bob, P.l, suspension=P.suspension, g=P.g).T0 - 1.0), None,
                            info=True)
                if self.specs[k][0] == "wood":
                    lo, hi = (kit.pendulum("wood", self.Lth, self.place, wood_density=w, drag=False).T0 / P.T0 - 1.0
                              for w in kit.WOOD_BAND)
                    self._check(out, "wood", T("the wood's density: a band"), 0.0, None, "",
                                T("the wooden bob is taken at 700 kg/m³ (an assumption); at 600 or 800 kg/m³ its "
                                  "period would differ by {a:+.1e} or {b:+.1e}", a=lo, b=hi), None, info=True)

    def _end_checks(self, out, t):
        """At the end of the run: the drags' ranges and the history force's bound (computed once the swing is over)."""
        P, S = self.P[0], self.S[0]
        sh = S.drag_share_outside("line", DC.RE_CROSS)
        rb = S.drag_share_outside("bob", (0.0, 1e6))
        self._check(out, "ranges", T("the drag laws cover this swing"), sh["share"], None, "",
                    T("the bob's Reynolds number up to {b:.4g} (the sphere's curve holds to 10⁶); the thread's "
                      "elements up to {r:.3g}, and {s:.1e} of its drag's work is done below Re 0.1, where Sucker & "
                      "Brauer's correlation is used as it stands", b=rb["re_range_met"][1], r=sh["re_range_met"][1],
                      s=sh["share"]), None, info=True, t=t)
        hb = S.history_bound(1500)
        self._check(out, "history", T("the history force's bound"), hb["bound_over_drag"], None, "",
                    T("the force of the air's unsteady flow is not part of the swing (no established law at these "
                      "Reynolds numbers); Basset's kernel would do {b:.0f} % of the drags' work and bounds any smaller "
                      "kernel's by {u:.1f} times it: the damping shown is the quasi-steady drag's (a hypothesis to "
                      "compare with a measured decay)", b=100.0 * abs(hb["W_basset"]) / max(hb["drag_lost"], 1e-300),
                      u=hb["bound_over_drag"]), None, info=True, t=t)
        amps = []
        bid = self.specs[0][0]
        for dth, rho in kit.THREAD_ENDS[bid]:
            Pb = kit.pendulum(bid, self.Lth, self.place, thread_d=dth, thread_rho=rho)
            # (an info value shown to two decimals: integrated at rtol 1e-8, a third of the CPU of the shown swing's)
            amps.append(float(Pb.release(float(self.specs[0][1]), self.t_end, rtol=1e-8).state(self.t_end)["theta"]))
        a_now = float(S.state(self.t_end)["theta"])
        self._check(out, "thread", T("the thread's thickness and material: a band"), a_now, None, "°",
                    T("the thread is taken as 0.3 mm of {mat} (an assumption); after {t:.0f} s the swing reaches "
                      "{a:.2f}° now, {lo:.2f}° with the band's lightest thread and {hi:.2f}° with its heaviest "
                      "({band})", mat=T("steel wire") if bid == "ld" else T("polyamide"), t=self.t_end, a=a_now,
                      lo=amps[0], hi=amps[1], band=_band_text(bid)), None, info=True, t=t)

    def _samples(self, out, t_target, final=False):
        for k in range(len(self.S)):
            m = int(np.searchsorted(self.ts, t_target + 1e-9, side="right"))
            if m <= self.sent[k]:
                continue
            if not final and (self.ts[m - 1] - self.ts[self.sent[k]]) < CHUNK_S and t_target < self.t_end:
                continue
            s = np.column_stack([self.ts[self.sent[k]:m], self.ang[k][self.sent[k]:m]]).astype(np.float64)
            out.append((float(self.ts[m - 1]), {"type": "swing", "t": float(self.ts[m - 1]), "p": k,
                                                "i0": self.sent[k], "n": m - self.sent[k]}, {"s": s}))
            self.sent[k] = m

    def advance(self, t_target):
        out = []
        asked = float(t_target)
        t_target = min(asked, self.t_end)      # the run's computed span; the world's clock goes on past it
        if not self.started:
            self.started = True
            P = self.P[0]
            for k, ((b, a), Pk) in enumerate(zip(self.specs, self.P)):
                out.append((0.0, {"type": "event", "kind": "release", "t": 0.0,
                                  "text": _shown(T("{bob} released from {a:.1f}°: the thread {L:.3f} m to the knot, "
                                                   "l = {l:.4f} m to the bob's centre", bob=BOB_TEXT[b], a=a,
                                                   L=self.Lth, l=Pk.l)),
                                  "data": {"p": k, "theta0": a, "l": Pk.l}}, None))
            self._first_checks(out)
            del P
        c = self.cross[0]
        while 2 * (self.n_ev + 1) < c.size and c[2 * (self.n_ev + 1)] <= t_target + 1e-12:
            self.n_ev += 1
            te = float(c[2 * self.n_ev])
            Tn = float(c[2 * self.n_ev] - c[2 * self.n_ev - 2])
            out.append((te, {"type": "event", "kind": "period", "t": te,
                             "text": _shown(T("the light gate: period {n} lasted {T:.4f} s", n=self.n_ev, T=Tn)),
                             "data": {"n": self.n_ev, "T": Tn}}, None))
        self._samples(out, t_target)
        if not self.ended and t_target >= self.t_end * (1 - 1e-12):
            self.ended = True
            self._samples(out, self.t_end, final=True)
            self._end_checks(out, self.t_end)
        self._flush(out)
        self.t = max(self.t, asked)

    def next_event_time(self):
        c = self.cross[0]
        j = 2 * (self.n_ev + 1)
        nxt = [float(c[j])] if j < c.size else []
        if not self.ended:
            nxt.append(self.t_end)
        nxt = [x for x in nxt if x > self.t]
        return min(nxt) if nxt else None

    def frame(self):
        t = min(self.t, self.t_end)
        st = [s.state(t) for s in self.S]
        led = self.S[0].ledger(t)
        E0 = led["E0"]
        n, Tl, Tm = self._gate(0, t)
        amp = self._amp(0, t)
        P = self.P[0]
        meas = {"angle": _r(st[0]["angle"]), "amp": amp, "T_gate": Tl, "T_K": P.period(amp), "T_mean": Tm,
                "T_simple": P.T_simple, "n_gate": n, "E_left": _r(100.0 * led["E"] / E0, 7),
                "lost_bob": _r(100.0 * led["lost_bob_drag"] / E0, 7),
                "lost_thread": _r(100.0 * led["lost_line_drag"] / E0, 7), "d_bob": 1e3 * P.bob.diameter}
        d = {"ang": [_r(s["angle"]) for s in st], "meas": meas}
        if len(self.S) > 1:
            pend = []
            for k in range(len(self.S)):
                nk, Tk, _ = self._gate(k, t)
                pend.append({"amp": _r(self._amp(k, t)), "T": _r(Tk, 7) if Tk else None, "n": nk})
            d["pend"] = pend
        return d, {}


# ======================================================================================================================
# the spring
# ======================================================================================================================
SPRING_TEXT = {"352_10": T("LD 352 10 (3 N/m)"), "352_07": T("LD 352 07 (10 N/m)"), "352_08": T("LD 352 08 (25 N/m)")}


def _max_hint(sid, what):
    """The hint of a load over the spring's max. load: LD's printed value, «approx.» where LD prints it (N-7)."""
    sp = kit.SPRINGS[sid]
    if sp["approx"]:
        return T("{what}: LD prints this spring's max. load as approx. {m:g} N, and the bench takes it as printed",
                 what=what, m=sp["max"])
    return T("{what}: LD prints this spring's max. load as {m:g} N", what=what, m=sp["max"])


def _closing_hint(sid, what):
    """The hint of a run in which the spring's tension falls to its initial tension (a close-wound coil's coils close)
    or to zero (an open coil, hung by its ends, would push)."""
    if kit.SPRINGS[sid]["wound"] == "open":
        return T("{what}: on the way up the open coil's tension would fall to zero, and hung by its ends it cannot push",
                 what=what)
    return T("{what}: on the way up the tension at the spring's end would fall to its initial tension and the "
             "close-wound coils would close", what=what)


def _spring_approx(sid):
    """The spring's stated idealisation: its coil's own mass and initial tension (review R-S12, S-2)."""
    if kit.SPRINGS[sid]["wound"] == "open":
        return T("LD prints neither the coil's own mass nor how it is wound: its photograph shows an open coil (no "
                 "initial tension) of about 40 turns, {m:.1f} g by the coil's rate k = Gd⁴/(8D³N) (35–45 turns: "
                 "{m1:.1f}–{m2:.1f} g); its free length taken as the printed length", m=1e3 * kit.COILS[sid]["mass"],
                 m1=1e3 * kit.COILS[sid]["mass_band"][0], m2=1e3 * kit.COILS[sid]["mass_band"][1])
    return T("LD prints neither the coil's own mass nor its initial tension: the coil close-wound (LD's photograph), "
             "{m:.1f} g by the coil's rate k = Gd⁴/(8D³N) with its closed length {L:.1f} cm from LD's measured unloaded "
             "length (up to {mt:.1f} g), without an initial tension (LD's measured line through the origin; at most "
             "{f:.2f} N); the hook and the eye straight wire ({h:.1f} cm together) without mass",
             m=1e3 * kit.COILS[sid]["mass"], L=1e2 * kit.COILS[sid]["closed_length"],
             mt=1e3 * kit.COILS[sid]["mass_band"][1], f=kit.COILS[sid]["tension_band"][1],
             h=1e2 * kit.COILS[sid]["hooks"])


class SpringWorld(_Base):
    default_speed = 1.0
    speed_range = (0.01, 10.0)

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        p = self.params = dict(params)
        self.sid, self.place = p["spring"], p["place"]
        self.m = float(p["mass_g"]) * 1e-3
        self.pull = float(p["pull_cm"]) * 1e-2
        self.t_end = float(p["t_end"])
        sp = kit.SPRINGS[self.sid]
        try:
            self.o = kit.oscillator(self.sid, self.m, self.place)
        except ValueError as e:
            raise _refuse(e, _max_hint(self.sid, T("take a smaller mass"))) from None
        o = self.o
        try:
            self.run = o.run(self.t_end, displacement=-self.pull)
        except ValueError as e:
            if getattr(e, "code", "") == "oscillator.max_load":
                hint = _max_hint(self.sid, T("pull it down less, or take a smaller mass"))
            else:
                hint = _closing_hint(self.sid, T("pull it down less, or hang a larger mass"))
            raise _refuse(e, hint) from None
        self.T1 = o.period
        n = int(math.floor(self.t_end * RATE_S)) + 1
        self.ts = np.arange(n) / RATE_S
        self.z = np.asarray(self.run.state(self.ts)["z"], float)
        self.cross = kit.down_crossings(lambda t: self.run.state(t)["z"], 0.0, self.t_end, self.T1 / 50.0)
        self.x_static = o.static_stretch                     # beyond the closed (or free) length: for the drawing
        self.x_self = o.spring.self_stretch(o.g)            # the unloaded spring's own stretch
        self.x_rule = self.x_static - self.x_self           # what the ruler reads: from the unloaded spring's end
        self.e_st = o.static_profile(COIL_S)
        self.sent = 0
        self.n_ev = 0
        self.started = False
        self.ended = False

    def engine_modules(self):
        return ["core.mechanics.oscillators", "core.mechanics.earth_frame"]

    def _gate(self, t):
        c = self.cross
        m = int(np.searchsorted(c, t + 1e-12, side="right"))
        n = m - 1 if m >= 2 else 0
        if n < 1:
            return 0, None, None
        return n, float(c[m - 1] - c[m - 2]), float((c[m - 1] - c[0]) / n)

    def header(self):
        o, sp = self.o, kit.SPRINGS[self.sid]
        zmax = 1e3 * float(np.max(np.abs(self.z)))      # mm
        meas = [{"id": "z", "label": T("Height above the rest position"), "unit": "mm"},
                {"id": "x_static", "label": T("Stretch at rest, from the unloaded spring"), "unit": "m"},
                {"id": "T_gate", "label": T("Last period (light gate)"), "unit": "s", "ref": "T_fund",
                 "ref_label": T("the coil's fundamental")},
                {"id": "T_fund", "label": T("The coil's fundamental, 2π/ω₁"), "unit": "s"},
                {"id": "T_mean", "label": T("Mean period"), "unit": "s"},
                {"id": "n_gate", "label": T("Periods counted")},
                {"id": "T_rule", "label": T("2π√((m + m_s/3)/k)"), "unit": "s"},
                {"id": "T_ideal", "label": T("2π√(m/k)"), "unit": "s"},
                {"id": "F_end", "label": T("Force on the spring's end"), "unit": "N"},
                {"id": "m_load", "label": T("Mass hung"), "unit": "g"},
                {"id": "m_spring", "label": T("Spring's own mass"), "unit": "g"}]
        h = {"title": T("A mass on a spring: {s}, {m} g", s=SPRING_TEXT[self.sid], m=f"{1e3 * self.m:g}"),
             "text": T("A mass hangs on one of LD's helical springs; pulled down and released, it oscillates. The "
                       "motion is computed in this run by the engine from the coil's own modes: the spring has its "
                       "own mass, the maker's max. load is a limit, and a run in which the spring's tension would fall "
                       "to its initial tension (its coils close) is refused. The light gate at the rest position "
                       "counts the periods."),
             "bench": {"kind": "spring", "spring": self.sid, "k": sp["k"], "max": sp["max"],
                       "L0": kit.COILS[self.sid]["free_length"], "hooks": kit.COILS[self.sid]["hooks"],
                       "D": sp["diameter"], "m": self.m, "m_s": o.spring.mass, "F0": o.spring.initial_tension,
                       "wound": sp["wound"], "g": o.g, "place": self.place, "x_static": self.x_static,
                       "x_self": self.x_self, "pull": self.pull, "zmax": zmax,
                       "coil_s": [float(x) for x in COIL_S], "t_end": self.t_end, "sample_dt": 1.0 / RATE_S},
             "measurables": meas, "units": {"t": T("s")}, "actions": [],
             "approximations": [_spring_approx(self.sid),
                 T("a uniform linear coil in vertical motion only, its first six modes; no internal damping, no air "
                   "drag on the coil or the masses (its size in the checks); the coils' contact not modelled: a run "
                   "in which a coil would close is refused")]}
        return h, {}

    def _first_checks(self, out):
        o, run = self.o, self.run
        bal = run.energy_balance(801)
        self._check(out, "energy", T("energy balance of the coil and the mass"), bal, None, "",
                    T("the largest deviation of the energy in the support's frame along the run, relative to the "
                      "largest energy: no force does work here but the springs' and the weight's"), TOL_ENERGY_S,
                    ok=bal <= TOL_ENERGY_S)
        fN = o.chain(400).frequencies(1)[0]
        f2N = o.chain(200).frequencies(1)[0]
        rich = (4.0 * fN - f2N) / 3.0
        self._check(out, "fund", T("the coil's fundamental (the second method)"), float(o.omega[0]), float(rich),
                    "rad/s", T("the root of x·tan x = m_s/M against a chain of 400 and 200 point masses with Richardson "
                               "extrapolation"), 1e-8)
        self._check(out, "rule", T("the m_s/3 rule"), o.period_rule, o.period, "s",
                    T("the textbook period 2π√((m + m_s/3)/k) against the coil's exact fundamental: {d:+.1e}; "
                      "without the spring's own mass, 2π√(m/k) = {t0:.4f} s ({d0:+.1e})",
                      d=o.period_rule / o.period - 1.0, t0=2 * math.pi * math.sqrt(self.m / o.spring.k),
                      d0=2 * math.pi * math.sqrt(self.m / o.spring.k) / o.period - 1.0), None, info=True)
        c = 0.5 * kit.air().rho * DC.CD_DISC * math.pi * kit.SLOTTED_D ** 2 / 4.0
        loss = O.quadratic_damping_loss(c, self.pull, o.M)
        self._check(out, "air", T("the air's drag on the masses (left out)"), loss, None, "",
                    T("the slotted masses (about {d:.0f} mm across) would lose about {l:.1e} of their energy per period "
                      "to the air's drag (a disc's C_D = 1.17 at this swing, the first harmonic): {n:.0f} periods in "
                      "this run, about {p:.1f} % of the amplitude", d=1e3 * kit.SLOTTED_D, l=loss,
                      n=self.t_end / o.period, p=50.0 * loss * self.t_end / o.period), None, info=True)
        Fmax = float(np.max(self.run.state(self.ts)["tension_end"]))
        self._check(out, "load", T("the largest force on the spring's end"), Fmax, kit.SPRINGS[self.sid]["max"], "N",
                    T("the end force along the run against LD's printed max. load (a run above it is refused)"), None,
                    info=True)
        self._band_check(out)

    def _band_check(self, out):
        """The coil's own mass and initial tension (LD prints neither): the period over their bands and k = F/x from
        this one load (review R-S12, S-2)."""
        o, c, sid = self.o, kit.COILS[self.sid], self.sid
        Ts = [kit.oscillator(sid, self.m, self.place, spring_mass=m).period for m in c["mass_band"]]
        k = kit.SPRINGS[sid]["k"]
        if kit.SPRINGS[sid]["wound"] == "open":
            self._check(out, "coil", T("the coil's own mass: a band"), o.spring.mass, None, "kg",
                        T("LD prints neither the coil's own mass nor how it is wound: its photograph shows the turns "
                          "apart, an open coil without an initial tension, about {n:.0f} turns of {d:.2f} mm wire, "
                          "{m:.1f} g ({n1:.0f}–{n2:.0f} turns: {m1:.1f}–{m2:.1f} g); over this band the period here is "
                          "{T1:.4f}–{T2:.4f} s (shown {T:.4f} s)", n=c["turns"], d=1e3 * c["wire"],
                          m=1e3 * o.spring.mass, n1=kit.SPRINGS[sid]["turns_band"][0],
                          n2=kit.SPRINGS[sid]["turns_band"][1], m1=1e3 * c["mass_band"][0],
                          m2=1e3 * c["mass_band"][1], T1=min(Ts), T2=max(Ts), T=o.period), None, info=True)
            return
        f_max = c["tension_band"][1]
        ob = kit.oscillator(sid, self.m, self.place, initial_tension=f_max)
        xb = ob.static_stretch - ob.spring.self_stretch(ob.g)
        e = 100.0 * (self.m * o.g / xb / k - 1.0) if xb > 0 else float("nan")
        self._check(out, "coil", T("the coil's own mass and initial tension: bands"), o.spring.mass, None, "kg",
                    T("LD prints neither the coil's own mass nor its initial tension. The coil is close-wound, {m:.1f} g "
                      "of {d:.2f} mm wire (from k, the diameter and the unloaded length of LD's measuring example; "
                      "{mt:.1f} g if the printed length were the closed coil), without an initial tension (LD's line of "
                      "the force against the stretch passes through the origin; at most {f:.2f} N): over the mass's "
                      "band the period here is {T1:.4f}–{T2:.4f} s (shown {T:.4f} s), and k = F/x from this one load is "
                      "exact without an initial tension, {e:+.1f} % with {f:.2f} N", m=1e3 * o.spring.mass,
                      d=1e3 * c["wire"], mt=1e3 * c["mass_band"][1], f=f_max, T1=min(Ts), T2=max(Ts), T=o.period,
                      e=e), None, info=True)

    def advance(self, t_target):
        out = []
        asked = float(t_target)
        t_target = min(asked, self.t_end)      # the run's computed span; the world's clock goes on past it
        if not self.started:
            self.started = True
            out.append((0.0, {"type": "event", "kind": "release", "t": 0.0,
                              "text": _shown(T("the mass pulled down {p:.1f} cm below its rest position and released; "
                                               "at rest the spring is stretched {x:.2f} cm", p=1e2 * self.pull,
                                               x=1e2 * self.x_static)), "data": {"pull": self.pull}}, None))
            self._first_checks(out)
        c = self.cross
        while self.n_ev + 1 < len(c) and c[self.n_ev + 1] <= t_target + 1e-12:
            self.n_ev += 1
            te = float(c[self.n_ev])
            Tn = float(c[self.n_ev] - c[self.n_ev - 1])
            out.append((te, {"type": "event", "kind": "period", "t": te,
                             "text": _shown(T("the light gate: period {n} lasted {T:.4f} s", n=self.n_ev, T=Tn)),
                             "data": {"n": self.n_ev, "T": Tn}}, None))
        m = int(np.searchsorted(self.ts, t_target + 1e-9, side="right"))
        if m > self.sent and ((self.ts[m - 1] - self.ts[self.sent]) >= CHUNK_S or t_target >= self.t_end):
            s = np.column_stack([self.ts[self.sent:m], 1e3 * self.z[self.sent:m]]).astype(np.float64)
            out.append((float(self.ts[m - 1]), {"type": "trace", "t": float(self.ts[m - 1]), "i0": self.sent,
                                                "n": m - self.sent}, {"s": s}))
            self.sent = m
        if t_target >= self.t_end * (1 - 1e-12):
            self.ended = True
        self._flush(out)
        self.t = max(self.t, asked)

    def next_event_time(self):
        c = self.cross
        nxt = [float(c[self.n_ev + 1])] if self.n_ev + 1 < len(c) else []
        if not self.ended:
            nxt.append(self.t_end)
        nxt = [x for x in nxt if x > self.t]
        return min(nxt) if nxt else None

    def frame(self):
        t = min(self.t, self.t_end)
        o, sp = self.o, kit.SPRINGS[self.sid]
        st = self.run.state(t)
        prof = self.run.profile(t, COIL_S)
        coil = kit.COILS[self.sid]["free_length"] * COIL_S + self.e_st + prof   # each coil point below its top (m)
        n, Tl, Tm = self._gate(t)
        meas = {"z": _r(1e3 * float(st["z"])), "x_static": self.x_rule, "T_gate": Tl, "T_fund": o.period,
                "T_mean": Tm, "n_gate": n, "T_rule": o.period_rule,
                "T_ideal": 2 * math.pi * math.sqrt(self.m / sp["k"]), "F_end": _r(float(st["tension_end"])),
                "m_load": 1e3 * self.m, "m_spring": 1e3 * o.spring.mass}
        return {"z": _r(1e3 * float(st["z"])), "coil": [_r(x, 5) for x in coil], "meas": meas}, {}


# ======================================================================================================================
# the forced oscillations
# ======================================================================================================================
DAMPER_TEXT = {"air": T("a 10 cm disc in air"), "water": T("a 5 cm disc in water")}


class _Forced(_Base):
    def _setup(self, p):
        self.damper, self.place = p["damper"], p.get("place", "moscow")
        self.Y = float(p["drive_mm"]) * 1e-3
        self.o = kit.resonance_oscillator(self.damper, self.place)
        self.disc = self.o.dampers[0]
        self.sp = kit.SPRINGS[kit.RES_SPRING]
        self.Xc = (self.o.W_end - self.o.spring.initial_tension) / self.sp["k"]
        self.e_st = self.o.static_profile(COIL_S)
        self.L0 = kit.COILS[kit.RES_SPRING]["free_length"]

    def engine_modules(self):
        mods = ["core.mechanics.oscillators", "theories.models.drag_cylinder", "core.mechanics.earth_frame",
                "core.data:air"]
        if self.damper == "water":
            mods.append("core.data:water")
        return mods

    def _bench(self):
        o = self.o
        return {"spring": kit.RES_SPRING, "k": self.sp["k"], "max": self.sp["max"], "L0": self.L0,
                "hooks": kit.COILS[kit.RES_SPRING]["hooks"], "tank_d": kit.TANK_D, "tank_clear": kit.TANK_CLEAR,
                "D": self.sp["diameter"], "m": kit.RES_MASS, "m_s": o.spring.mass, "F0": o.spring.initial_tension,
                "g": o.g, "place": self.place, "x_static": o.static_stretch, "damper": self.damper,
                "disc_d": self.disc.diameter, "Y": self.Y, "f0": float(o.omega[0]) / (2 * math.pi),
                "added_mass": self.disc.added_mass, "X_close": self.Xc, "coil_s": [float(x) for x in COIL_S]}

    def _approx(self):
        out = [_spring_approx(kit.RES_SPRING),
               T("the coil in vertical motion only, its first four modes, no internal damping; the coils' contact not "
                 "modelled: a set-up in which a coil would close is refused"),
               T("the disc's drag ½ρC_D·A·|v|v with the measured steady value C_D = 1.17 of a disc broadside at "
                 "Re ≥ 10⁴, used here in oscillating flow (Keulegan–Carpenter number in the readouts) and below "
                 "Re 10⁴: a stated model, whose band from flat plates in oscillating flow is in the checks; its added "
                 "mass 8ρa³/3 (Lamb); the motor's eccentric a pure Y·cos ωt, its frequency held exactly")]
        if self.damper == "water":
            out.append(T("the water unbounded: a tank {D:.0f} cm across, the disc at least {c:.0f} cm from its surface and "
                         "its bottom (drawn cut off); there the walls would raise the drag by about {w:.1f} % (the "
                         "water's speed through the ring round the disc) and the added mass by about {a:.0e}, the "
                         "surface's waves would take about {r:.0e} of the disc's damping", D=1e2 * kit.TANK_D,
                         c=1e2 * kit.TANK_CLEAR, w=100.0 * self._tank()["walls"], a=self._tank()["image"],
                         r=self._tank()["waves"]))
        return out

    def _tank(self):
        """Estimates (not a flow computation) of the tank's effects at its size (review R-S12, S-5): the walls' speed-up of
        the water through the ring round the disc, (1 − (a/R)²)⁻² − 1 on a quadratic drag; the image dipoles of the walls
        and of the surface and the bottom at the distance h, about (a/R)³ and (a/2h)³ of the added mass; the surface's
        waves: by Haskind's relation in deep water, B = k·ω·|X|²/(2ρg²) with the heave force of a wave of unit height
        on the disc |X| = m_a·ω²·exp(−kh) (its inertia in the wave's acceleration; the disc's own volume ~ 0), so
        B = ρ·ω·k³·(m_a/ρ)²·exp(−2kh)/2, k = ω²/g, against the drag's equivalent damping (8/3π)·c·ω·X at the peak."""
        a, R, h = 0.5 * self.disc.diameter, 0.5 * kit.TANK_D, kit.TANK_CLEAR
        walls = (1.0 - (a / R) ** 2) ** -2 - 1.0
        image = (a / R) ** 3 + (a / (2 * h)) ** 3
        w = float(self.o.omega[0])
        kw = w * w / self.o.g
        rho = self.disc.medium.rho
        ma = self.disc.added_mass
        b_rad = 0.5 * rho * w * kw ** 3 * (ma / rho) ** 2 * math.exp(-2 * kw * h)
        X = self.pk["X_peak"] if hasattr(self, "pk") else self.hb["X"]
        b_drag = 8.0 / (3.0 * math.pi) * self.disc.c * w * X
        return {"walls": walls, "image": image, "waves": b_rad / b_drag}


class ResonanceWorld(_Forced):
    default_speed = 1.0

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        p = self.params = dict(params)
        self._setup(p)
        o, Y = self.o, self.Y
        self.pk = kit.hb_peak(o, Y)
        # the disc's drag in oscillating flow: the band of Keulegan & Carpenter's flat plates at this point's peak
        # (review R-S12, S-4): the peak and Q_eff by harmonic balance with the disc's C_D so raised
        kc = 2.0 * math.pi * self.pk["X_peak"] / self.disc.diameter
        band = DC.plate_drag_ratio(kc / KC_WINDOW, kc * KC_WINDOW) if kc >= DC.KC_PLATES_RANGE[0] else None
        below = band is None
        if below:
            band = DC.plate_drag_ratio(DC.KC_PLATES_RANGE[0], 2.2)
        pks = [kit.hb_peak(kit.resonance_oscillator(self.damper, self.place, cd_factor=band[x]), Y)
               for x in ("hi", "lo")]
        # (with the drag so raised a broad resonance may have no half-power point below its peak: no Q_eff, said so)
        self.band = {"kc": kc, "below": below, "ratio": (band["lo"], band["hi"]), "kc_plates": band["kc"],
                     "X": tuple(1e3 * q["X_peak"] for q in pks), "Q": tuple(q["Q"] for q in pks)}
        try:   # the engine's own verdict at the peak: does a coil close? (the steady state from its HB state)
            kit.steady(o, self.pk["f_peak"], Y, settle=2, samples=64)
        except ValueError as e:
            # the refusal says the time of the bench (review R-S12, N-2): the motor started at the resonance with the
            # mass at rest, the engine's run until the coil closes (the HB start's time is no time of the bench)
            err = e
            try:
                o.run(RES_FROM_REST_S, drive=O.Eccentric(Y, 2.0 * math.pi * self.pk["f_peak"]))
            except ValueError as e2:
                err = e2
            b = self.band
            raise _refuse(err, T("the motor started at {f:.4f} Hz (the resonance by the harmonic balance) with the mass "
                                 "at rest: the swing builds up towards {X:.0f} mm, but every coil of the hanging spring "
                                 "stays open only while the swing is below about {c:.0f} mm (the load less the initial "
                                 "tension, over k): take a smaller drive, or the disc in water. (With the disc's drag "
                                 "raised as flat plates' in oscillating flow, {lo:.1f}–{hi:.1f} times, the peak would be "
                                 "{X1:.0f}–{X2:.0f} mm: this refusal is the steady C_D model's.)",
                                 X=1e3 * self.pk["X_peak"], f=self.pk["f_peak"], c=1e3 * self.Xc, lo=b["ratio"][0],
                                 hi=b["ratio"][1], X1=b["X"][0], X2=b["X"][1])) from None
        self.positions = kit.sweep_frequencies(self.pk)
        self.f_shown = None
        self.ss = None
        self.done = set()

    def axis_values(self):
        return list(self.positions)

    def header(self):
        pk = self.pk
        meas = [{"id": "f", "label": T("Drive's frequency"), "unit": "Hz"},
                {"id": "X", "label": T("End's amplitude"), "unit": "mm", "ref": "X_hb",
                 "ref_label": T("harmonic balance")},
                {"id": "X_hb", "label": T("End's amplitude by harmonic balance"), "unit": "mm"},
                {"id": "ratio", "label": T("Amplitude over the drive's")},
                {"id": "lag", "label": T("The mass lags the drive by"), "unit": "°"},
                {"id": "P", "label": T("Power the disc takes (mean)"), "unit": "mW"},
                {"id": "KC", "label": T("Keulegan–Carpenter number")},
                {"id": "Y", "label": T("Drive's amplitude"), "unit": "mm"},
                {"id": "f_peak", "label": T("Resonance (harmonic balance)"), "unit": "Hz"},
                {"id": "Q", "label": T("Q_eff = f / width")}]
        h = {"title": T("Forced oscillations: LD 352 07 with 100 g and {d}, driven by {y} mm",
                        d=DAMPER_TEXT[self.damper], y=f"{1e3 * self.Y:g}"),
             "text": T("A motor's eccentric moves the spring's support up and down by Y·cos ωt. At each frequency the "
                       "steady state is computed in this run by the engine: the coil's modes integrated in time from "
                       "the harmonic-balance state over {n} periods, with the disc's drag, its added mass and the "
                       "buoyancy; the harmonic balance is the second method.", n=kit.SETTLE),
             "bench": {"kind": "resonance", **self._bench(), "f_peak": pk["f_peak"], "X_peak": pk["X_peak"],
                       "zmax": 1e3 * pk["X_peak"],
                       "f_lo": pk["f_lo"], "f_hi": pk["f_hi"], "Q": pk["Q"], "freqs": list(self.positions)},
             "measurables": meas, "units": {"t": T("s")}, "actions": [], "approximations": self._approx()}
        return h, {}

    def advance(self, t_target):
        f = min(self.positions, key=lambda x: abs(x - t_target))
        self.t = float(t_target)      # the position asked for (headless: exactly one of the positions; a live run's
        if f == self.f_shown:         # step asks a time beyond it: the world must reach it, showing the nearest)
            return
        o, Y = self.o, self.Y
        ss = kit.steady(o, f, Y)
        self.ss, self.f_shown = ss, f
        Tp = 1.0 / f
        run = ss["run"]
        t1 = run.t_end
        tt = t1 - 2.0 * Tp + 2.0 * Tp * np.arange(129) / 128.0
        st = run.state(tt)
        rows = np.column_stack([tt - tt[0], 1e3 * st["y"], 1e3 * st["z"]]).astype(np.float64)
        # the coil's shape at eight phases of the last period: each point's depth below the coil's top (m), in the
        # support's frame as DrivenWorld sends it (review R-S12, E-1: the view adds the support's height, ysup)
        ph = t1 - Tp + Tp * np.arange(8) / 8.0
        prof = np.array([self.L0 * COIL_S + self.e_st + run.profile(x, COIL_S) for x in ph])
        ymov = np.array([float(run.state(x)["y"]) for x in ph])
        out = [(f, {"type": "cycle", "t": f, "f": f, "replace": True},
                {"s": rows, "prof": prof.astype(np.float64), "ysup": (1e3 * ymov).astype(np.float64)})]
        hb = ss["hb"]["X"]
        self._check(out, "hb", T("steady amplitude against the harmonic balance"), ss["X"], hb, "m",
                    T("the first harmonic of the time integration's last period against the engine's harmonic "
                      "balance (the second method; it keeps the first harmonic only: the quadratic drag's third "
                      "harmonic moves the amplitude by up to a few 10⁻³ at Q ≈ 3)"), TOL_HB, t=f)
        self._check(out, "settled", T("the steady state has settled"), ss["settling"], None, "",
                    T("the change of the amplitude from the period before, after {n} periods from the "
                      "harmonic-balance state (what is left of the free oscillation it starts)", n=kit.SETTLE),
                    TOL_SETTLED, ok=ss["settling"] <= TOL_SETTLED, t=f)
        P_s, P_d = ss["P_support"], -ss["P_drag"]
        dP = abs(P_s - P_d) / abs(P_d)
        self._check(out, "power", T("the motor's power against the disc's"), dP, None, "",
                    T("over the last period the motor's mean power, {a:.4g} mW, against the mean power the disc gives to "
                      "the fluid, {b:.4g} mW (equal in a steady state), relative to the disc's: what is left of the free "
                      "oscillation the harmonic-balance start excites still exchanges energy with the motor off the "
                      "peaks", a=1e3 * P_s, b=1e3 * P_d), TOL_POWER, ok=dP <= TOL_POWER, t=f)
        sh = run.damper_share_outside()["disc"]
        self._check(out, "re", T("the disc's drag outside its measured range"), sh["share"], None, "",
                    T("the disc's C_D = 1.17 is measured at Re ≥ 10⁴ in steady flow: here Re ≤ {r:.0f} and the "
                      "Keulegan–Carpenter number is {kc:.1f}, so {s:.0f} % of its drag's work is done outside that "
                      "range (a stated model)", r=sh["re_max"], kc=ss["kc"]["disc"], s=100.0 * sh["share"]), None, info=True,
                    t=f)
        b = self.band
        if None in b["Q"]:
            txt = T("the disc's drag is its steady C_D = 1.17 (a stated model); flat plates in oscillating flow "
                    "(Keulegan & Carpenter 1958) at U_mT/D {k1:.1f}–{k2:.1f} had {lo:.1f}–{hi:.1f} times their steady "
                    "drag (this point's peak: KC {kc:.2f}): with the disc's C_D so raised the peak would be "
                    "{X1:.3g}–{X2:.3g} mm (shown {X:.3g}), a resonance so broad that its amplitude does not fall to "
                    "1/√2 of the peak below it (no Q_eff; shown {Q:.3g})", k1=b["kc_plates"][0],
                    k2=b["kc_plates"][1], lo=b["ratio"][0], hi=b["ratio"][1], kc=b["kc"], X1=b["X"][0],
                    X2=b["X"][1], X=1e3 * self.pk["X_peak"], Q=self.pk["Q"])
        elif b["below"]:
            txt = T("the disc's drag is its steady C_D = 1.17 (a stated model); this point's peak is at KC {kc:.2f}, below "
                    "the smallest at which flat plates in oscillating flow were measured (Keulegan & Carpenter 1958: "
                    "U_mT/D 1.7–2.2, where they had {lo:.1f}–{hi:.1f} times their steady drag, and more as it fell): "
                    "with at least that the peak would be {X1:.3g}–{X2:.3g} mm (shown {X:.3g}) and Q_eff "
                    "{Q1:.3g}–{Q2:.3g} (shown {Q:.3g})", kc=b["kc"], lo=b["ratio"][0], hi=b["ratio"][1], X1=b["X"][0],
                    X2=b["X"][1], X=1e3 * self.pk["X_peak"], Q1=b["Q"][0], Q2=b["Q"][1], Q=self.pk["Q"])
        else:
            txt = T("the disc's drag is its steady C_D = 1.17 (a stated model); flat plates in oscillating flow "
                    "(Keulegan & Carpenter 1958) at U_mT/D {k1:.1f}–{k2:.1f} had {lo:.1f}–{hi:.1f} times their steady "
                    "drag (this point's peak: KC {kc:.1f}): with the disc's C_D so raised the peak would be "
                    "{X1:.3g}–{X2:.3g} mm (shown {X:.3g}) and Q_eff {Q1:.3g}–{Q2:.3g} (shown {Q:.3g})",
                    k1=b["kc_plates"][0], k2=b["kc_plates"][1], lo=b["ratio"][0], hi=b["ratio"][1], kc=b["kc"],
                    X1=b["X"][0], X2=b["X"][1], X=1e3 * self.pk["X_peak"], Q1=b["Q"][0], Q2=b["Q"][1], Q=self.pk["Q"])
        self._check(out, "cd_band", T("the disc's drag in oscillating flow: a band"), b["ratio"][1], None, "", txt,
                    None, info=True, t=f)
        self._flush(out)

    def frame(self):
        ss, f = self.ss, self.f_shown
        if ss is None:
            return {"meas": {"f": None}}, {}
        X = 1e3 * ss["peak"]
        lag = math.degrees(ss["lag"])
        meas = {"f": f, "X": X, "X_hb": 1e3 * ss["hb"]["X"], "ratio": ss["peak"] / self.Y, "lag": lag,
                "P": -1e3 * ss["P_drag"], "KC": ss["kc"]["disc"], "Y": 1e3 * self.Y, "f_peak": self.pk["f_peak"],
                "Q": self.pk["Q"]}
        return {"f": f, "meas": meas}, {}


class DrivenWorld(_Forced):
    default_speed = 1.0
    speed_range = (0.01, 10.0)

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        p = self.params = dict(params)
        self._setup(p)
        self.f = float(p["f_Hz"])
        self.t_end = float(p["t_end"])
        o = self.o
        try:
            self.run = o.run(self.t_end, drive=O.Eccentric(self.Y, 2.0 * math.pi * self.f))
        except ValueError as e:
            raise _refuse(e, T("take a smaller drive, or the disc in water")) from None
        self.hb = o.harmonic_balance(2.0 * math.pi * self.f, self.Y)
        n = int(math.floor(self.t_end * RATE_S)) + 1
        self.ts = np.arange(n) / RATE_S
        st = self.run.state(self.ts)
        self.y = 1e3 * np.asarray(st["y"], float)
        self.z = 1e3 * np.asarray(st["z"], float)
        self.sent = 0
        self.started = False

    def header(self):
        meas = [{"id": "f", "label": T("Drive's frequency"), "unit": "Hz"},
                {"id": "z", "label": T("Height above the rest position"), "unit": "mm"},
                {"id": "X_now", "label": T("Swing now (half of the last top to bottom)"), "unit": "mm", "ref": "X_hb",
                 "ref_label": T("steady, harmonic balance")},
                {"id": "X_hb", "label": T("Steady amplitude by harmonic balance"), "unit": "mm"},
                {"id": "Y", "label": T("Drive's amplitude"), "unit": "mm"}]
        zmax = float(max(np.max(np.abs(self.z)), np.max(np.abs(self.y))))
        h = {"title": T("Forced oscillations in time: {d}, {f} Hz", d=DAMPER_TEXT[self.damper], f=f"{self.f:g}"),
             "text": T("The motor is switched on at one frequency with the mass at rest: the swing builds up until the "
                       "disc's drag takes as much energy each period as the motor gives. Computed in this run by the "
                       "engine from the coil's modes."),
             "bench": {"kind": "driven", **self._bench(), "f": self.f, "zmax": zmax, "t_end": self.t_end,
                       "sample_dt": 1.0 / RATE_S},
             "measurables": meas, "units": {"t": T("s")}, "actions": [], "approximations": self._approx()}
        return h, {}

    def _swing_now(self, t):
        """Half of the last top-to-bottom of the end's samples up to t (one period back), mm."""
        k = int(np.searchsorted(self.ts, t + 1e-9, side="right"))
        n = int(round(RATE_S / self.f)) + 1
        if k < n:
            return None
        w = self.z[k - n:k]
        return 0.5 * float(w.max() - w.min())

    def advance(self, t_target):
        out = []
        asked = float(t_target)
        t_target = min(asked, self.t_end)      # the run's computed span; the world's clock goes on past it
        if not self.started:
            self.started = True
            out.append((0.0, {"type": "event", "kind": "start", "t": 0.0,
                              "text": _shown(T("the motor starts at {f:.4f} Hz with the mass at rest; the steady swing "
                                               "would be {X:.1f} mm (harmonic balance)", f=self.f,
                                               X=1e3 * self.hb["X"])), "data": {"f": self.f}}, None))
            bal = self.run.energy_balance(801)
            self._check(out, "energy", T("energy balance of the driven coil"), bal, None, "",
                        T("the energy in the support's frame against the work of the disc's drag and of the frame's "
                          "inertial force along the run, relative to the largest energy"), TOL_ENERGY_S,
                        ok=bal <= TOL_ENERGY_S)
        m = int(np.searchsorted(self.ts, t_target + 1e-9, side="right"))
        if m > self.sent and ((self.ts[m - 1] - self.ts[self.sent]) >= CHUNK_S or t_target >= self.t_end):
            s = np.column_stack([self.ts[self.sent:m], self.y[self.sent:m], self.z[self.sent:m]]).astype(np.float64)
            out.append((float(self.ts[m - 1]), {"type": "trace", "t": float(self.ts[m - 1]), "i0": self.sent,
                                                "n": m - self.sent}, {"s": s}))
            self.sent = m
        self._flush(out)
        self.t = max(self.t, asked)

    def frame(self):
        t = min(self.t, self.t_end)
        st = self.run.state(t)
        y = float(st["y"])
        prof = self.L0 * COIL_S + self.e_st + self.run.profile(t, COIL_S)
        meas = {"f": self.f, "z": _r(1e3 * float(st["z"])), "X_now": self._swing_now(t), "X_hb": 1e3 * self.hb["X"],
                "Y": 1e3 * self.Y}
        return {"y": _r(1e3 * y), "z": _r(1e3 * float(st["z"])), "coil": [_r(x, 5) for x in prof], "meas": meas}, {}
