# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S04: motion in a circle, the conical pendulum (school, FRP grades 9 and 10; AB4 design
``lfphys/sources/explore_AB4_2026-12-19_design.md`` §2.3, step W04).

What the run computes (README.md of this folder has the model in full):
* a ball on a thread from a stand, started on a circle of radius r₀ under the pivot with the steady speed of this
  pendulum without air drag, then circling in the air: the engine's pendulum (``engine/bench.py`` over
  ``lfphys.core.mechanics.oscillators``): a rigid body about the pivot (the ball's own size), the air's buoyancy and the
  air carried along, the ball's drag by the measured sphere curve and the thread's by a cylinder correlation, the
  tension at the ball, the work of every force; computed ahead and revealed as the world's time reaches it: the path's
  samples every 1/60 s (``path``), each return of the ball to its start's azimuth (``lap``) with the turn's time, the
  light gate's interruptions and the passes that miss its beam (``gate``: a vertical beam through the ball's start
  position, ``engine/bench.py Gate``), and, on the lab's bench, the end of the turns the student times (``timed``);
* optionally the thread cut when the ball passes a mark of the paper circle: the ball then flies on in the air
  (``core.mechanics.fly``) until it lands on the paper (``cut``, ``landing``);
* the run's measurements: the last turn's time, the light gate's last period (or why it has none), the speed, the
  radius and the cone's height h now, the tension, the force m·4π²r/T² of the last turn against m·g·r/h, the pull that
  holds the ball at rest on the circle (the engine's ``Pendulum.static_pull``);
* checks: the same pendulum without air drag keeps its circle (one turn against the closed form 2π/φ̇), the energy
  balance along the run, the drag laws' ranges; the cut flight against its second method and the line of its velocity;
  stated beside them: the point-ball formula 2π√(h/g), the air's losses (the ball's and the thread's), the history
  force's bound, the Earth's rotation, the ball's attachment and the added mass's band.

The screens: Watch (``turns``, with ``wood`` and ``cut`` under «More recordings»), Explore «Conical pendulum» (length ×
radius/length × ball) and «Cut the thread» (radius × mark × ball), Lab work (part 1 «Centripetal force»: length × radius
× ball × turns timed; part 2 «The dynamometer» on the conical pendulum's atlas), with a task sheet the teacher may
change. No law parameter (school: no modified physics, rule 4).
"""

from __future__ import annotations

import math

import numpy as np
from lfviz.errors import Refusal
from lfviz.params import Param, Schema
from lfviz.sim import Simulation as BaseSimulation

from lfphys.core.mechanics import Medium
from lfphys.core.mechanics import oscillators as O
from lfphys.core.mechanics.earth_frame import OMEGA_EARTH
from lfphys.i18n import T, text_of
from lfphys.theories.models import drag_cylinder as DC
from lfphys.theories.models.drag_quadratic import RE_CURVE_MAX

from .engine import bench as B


def _r(x: float, digits: int = 6) -> float:
    """A value that is only drawn, to 6 significant digits by default: a position to 5 (a 1 m bench to 10 µm, far
    below a pixel), a velocity to 4, an acceleration to 3 (arrows)."""
    return float(f"{float(x):.{digits}g}")


def _m(x, digits: int = 7):
    """A measurable sent with a frame, to 7 significant digits (6 for those that change every frame: the readouts show
    at most 5, the instruments read to 1 mm, 1 ms and 0.02 N): the atlases do not carry 17 digits per number; None
    stays None."""
    return None if x is None else float(f"{float(x):.{digits}g}")


def _shown(text):
    """A text whose numbers are only shown (a check's note, an event's sentence): its arguments to 10 significant digits,
    beyond every format it is shown with (at most 9 decimals of a value near 1), so that the atlases do not carry 17
    digits per number (the checks' and the events' values themselves stay in full)."""
    if not isinstance(text, T) or not text.args:
        return text
    return T(text.msgid, **{k: (_r(v, 10) if isinstance(v, float) and math.isfinite(v) else _shown(v))
                            for k, v in text.args.items()})


#: the path's samples are sent in chunks of at least 3 (0.05 s of world time), or at an event
CHUNK = 3
TOL = 1e-9          # the engine's stated error: relative, a turn's time against its closed form; the cut flight
TOL_LEDGER = 2e-8   # the pendulum's energy balance: the engine's stated error over 100 periods with drag (validity)

BALL_LABELS = {"steel": T("steel ball, 25.4 mm, 67.4 g"), "wood": T("wooden ball, 25.4 mm, 6.0 g")}
BALL_SHORT = {"steel": T("steel"), "wood": T("wood")}

SCHEMA = Schema([
    Param("bob", T("The ball"), "select", "steel", options=list(BALL_LABELS.items()),
          help=T("A steel bearing ball of 25.4 mm (67.4 g) or a wooden ball of the same size (6.0 g; its density, "
                 "700 kg/m³, is an assumption).")),
    Param("l_m", T("Length to the ball's centre"), "float", 0.5, unit=T("m"), min=0.15, max=2.0,
          help=T("From the pivot to the ball's centre: the thread and the ball's radius.")),
    Param("r_m", T("Radius of the circle"), "float", 0.0, unit=T("m"), min=0.0, max=1.8,
          help=T("The radius of the circle on the paper, from the vertical through the pivot to the ball's centre. 0: "
                 "given as a fraction of the length instead.")),
    Param("r_rel", T("Radius / length"), "float", 0.4, min=0.0, max=0.9,
          help=T("The circle's radius as a fraction of the length (when the radius is not given in metres).")),
    Param("n_turns", T("Turns timed"), "int", 0, min=0, max=40,
          help=T("How many turns the student times on the lab's bench: the run marks the end of the last of them. 0: "
                 "none.")),
    Param("cut", T("Cut the thread"), "bool", False,
          help=T("The thread is cut at once when the ball passes the mark during its first turn; the ball then flies on "
                 "in the air until it lands on the paper.")),
    Param("mark_deg", T("Mark"), "int", 90, unit="°", min=0, max=359,
          help=T("Where the thread is cut: degrees from the light gate along the circle, in the sense of the motion.")),
], presets={
    "cone": {"label": T("A steel ball circling on a 0.5 m thread"),
             "params": {"bob": "steel", "l_m": 0.5, "r_m": 0.0, "r_rel": 0.4, "n_turns": 0, "cut": False}},
    "turns": {"label": T("Twenty turns of the steel ball at r = 0.20 m"),
              "params": {"bob": "steel", "l_m": 0.5, "r_m": 0.2, "r_rel": 0.0, "n_turns": 20, "cut": False}},
    "wood": {"label": T("Twenty turns of the wooden ball at r = 0.20 m"),
             "params": {"bob": "wood", "l_m": 0.5, "r_m": 0.2, "r_rel": 0.0, "n_turns": 20, "cut": False}},
    "bench": {"label": T("The lab's bench: a ball circling over a paper circle"),
              "params": {"bob": "steel", "l_m": 0.5, "r_m": 0.2, "r_rel": 0.0, "n_turns": 10, "cut": False}},
    "cut": {"label": T("The thread is cut at the 90° mark"),
            "params": {"bob": "steel", "l_m": 0.5, "r_m": 0.2, "r_rel": 0.0, "n_turns": 0, "cut": True,
                       "mark_deg": 90}},
})

GROUPS = {"circle": T("The circle"), "cut": T("The cut")}


def radius_of(params: dict) -> float:
    """The circle's radius, m: ``r_m``, or ``r_rel`` × the length when ``r_m`` is 0."""
    r = float(params.get("r_m") or 0.0)
    return r if r > 0.0 else float(params.get("r_rel") or 0.0) * float(params["l_m"])


class Simulation(BaseSimulation):
    default_speed = 1.0
    speed_range = (0.01, 10.0)

    @classmethod
    def check_params(cls, params):
        l, rm, rr = float(params["l_m"]), float(params.get("r_m") or 0.0), float(params.get("r_rel") or 0.0)
        if (rm > 0.0) == (rr > 0.0):
            raise Refusal(T("The circle needs its radius either in metres or as a fraction of the length, not both or "
                            "neither"), T("set one of them to 0"))
        r = radius_of(params)
        if not r < 0.9 * l:
            raise Refusal(T("A circle of radius {r:.3g} m does not fit a thread of {l:.3g} m: the radius must stay below "
                            "0.9 of the length", r=r, l=l),
                          T("make the circle smaller or the thread longer"))
        if not r >= 0.02:
            raise Refusal(T("A circle of {r:.3g} m is too small to see on the paper", r=r),
                          T("make the circle at least 2 cm"))

    # --- the bench's computed values (Lab work's «Computed for this bench») ----------------------------------------------
    @classmethod
    def lab_reference(cls, step_id, fixed, values, reference=None):
        """The world's computed values for a lab step, computed when the step's atlas is built: part 1 ``slope_point``
        (formula: 1 for a point ball without air) and ``slope_bench`` (the engine: each set-up's first period of the
        light gate, the second turn, where the gate gives one); part 2 ``pull_slope`` (formula: the buoyancy's
        1 − ρ_air/ρ_ball)."""
        ref = reference or {"force": "slope_point", "dyn": "pull_slope"}.get(step_id)
        if step_id == "force" and ref == "slope_point":
            return {"value": 1.0, "unit": "", "label": T("slope of m·4π²r/T² against m·g·r/h"),
                    "how": T("the formula of a point ball circling steadily without air: tan θ = r/h and T = 2π√(h/g), so "
                             "m·4π²r/T² = m·g·r/h and the line through the origin has the slope 1"),
                    "kind": "closed form"}
        if step_id == "force" and ref == "slope_bench":
            ls = values.get("l_m") or [fixed.get("l_m", 0.5)]
            rs = values.get("r_m") or [fixed.get("r_m", 0.2)]
            balls = values.get("ball") or values.get("bob") or ["steel"]
            xs, ys, n_all = [], [], 0
            for kind in balls:
                for l in ls:
                    for r in rs:
                        n_all += 1
                        sp = B.Spiral(kind, float(l), float(r), first_s=2.3 * B.pendulum(
                            kind, float(l), drag=False).conical_period(math.degrees(math.asin(float(r) / float(l)))))
                        p2 = B.Gate(sp).passes_until(sp.lap(2))[1]
                        if p2["T"] is None:
                            continue   # the ball's second pass misses the beam: the gate gives no period
                        t1 = p2["T"]
                        st = sp.state(p2["t"])
                        m = sp.p.bob.mass
                        xs.append(m * B.G * float(r) / -float(st["r"][2]))
                        ys.append(m * 4.0 * math.pi ** 2 * float(r) / t1 ** 2)
            xs, ys = np.array(xs), np.array(ys)
            k = float(xs @ ys / (xs @ xs))
            q = ys / xs
            return {"value": k, "unit": "", "label": T("slope on this bench (the first turns)"),
                    "how": T("computed by the engine: the light gate's first period (the second turn) on {n:d} of the "
                             "{N:d} set-ups (on the others the ball's second pass misses the beam), with r the paper "
                             "circle's radius and h the cone's height when the gate reads: the line through the origin "
                             "has the slope {k:.5f}; the set-ups' own ratios lie between {a:.5f} and {b:.5f} (the ball's "
                             "size, the air's buoyancy and the air it carries along, the drag during the turns)",
                             n=len(xs), N=n_all, k=k, a=float(q.min()), b=float(q.max())),
                    "kind": "engine"}
        if step_id == "dyn" and ref == "pull_slope":
            rho = Medium.air(B.AIR_T_C).rho
            return {"value": 1.0, "unit": "", "label": T("slope of the pull against m·g·r/h"),
                    "how": T("the formula of the ball held at rest on the circle: the pull is (m − m_air)·g·r/h, so "
                             "against m·g·r/h the slope is 1 − ρ_air/ρ_ball: {s:.5f} for the steel ball, {w:.5f} for the "
                             "wooden one (the air's buoyancy); 1 without air", s=1.0 - rho / B.DENSITY["steel"],
                             w=1.0 - rho / B.DENSITY["wood"]),
                    "kind": "closed form"}
        raise ValueError(T("no law {ref} for the step {step}", ref=str(ref), step=step_id))

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        p = self.params = dict(params)
        self.check_params(p)
        self.kind = p["bob"]
        self.l = float(p["l_m"])
        self.r0 = radius_of(p)
        self.n_timed = int(p.get("n_turns") or 0)
        self.cutting = bool(p.get("cut"))
        self.mark = int(p.get("mark_deg") or 0) % 360
        try:
            free = B.pendulum(self.kind, self.l, drag=False)
            self.theta0 = math.degrees(math.asin(self.r0 / self.l))
            self.T_c = free.conical_period(self.theta0)
            # the first segment: the cut's one turn, the timed turns and two more (the lab), or SEG_TURNS turns
            first = 1.3 * self.T_c if self.cutting else ((self.n_timed + 2) * 1.05 * self.T_c if self.n_timed
                                                         else None)
            self.sp = B.Spiral(self.kind, self.l, self.r0, first_s=first)
            self.free = free
            self.cutter = B.Cut(self.sp, self.mark) if self.cutting else None
            self.gate = B.Gate(self.sp)
            # the dynamometer's pull holding the ball at rest on the circle, level: the engine's moment balance
            self.F_hold = self.sp.p.static_pull(self.theta0)["F"]
        except ValueError as e:
            raise Refusal(text_of(e)) from e
        b = self.sp.p.bob
        self.m = b.mass
        self.rb = b.radius
        self.H = B.paper_depth(self.l)
        self.h0 = math.sqrt(self.l ** 2 - self.r0 ** 2)
        self.sent = 0           # path samples of the swing sent
        self.sent_cut = 0       # path samples of the flight sent
        self.flight_t = self.cutter.t_cut if self.cutter else 0.0  # the flight's samples sent up to this time
        self.k_lap = 0          # returns to the start's azimuth revealed
        self.k_gate = 0         # the light gate's passes revealed
        self.res_max = 0.0      # the largest energy residual of the samples so far
        self.done = {"start": False, "free": False, "first": False, "history": False, "timed": False, "ready": False,
                     "cut": False, "landing": False}

    def engine_modules(self):
        return ["core.mechanics.oscillators", "core.mechanics.particle", "core.mechanics.earth_frame",
                "core.mechanics.drag", "theories.models.drag_quadratic", "theories.models.drag_cylinder",
                "core.data:air"]

    # --- messages -----------------------------------------------------------------------------------------------------
    def _check(self, out, cid, label, value, ref, unit, note, *, tol=TOL, ok=None, info=False, t=0.0,
               group="circle"):
        rel = None
        if ok is None and ref is not None and ref != 0 and value is not None:
            rel = (value - ref) / abs(ref)
        d = {"type": "check", "t": t, "id": f"{group}.{cid}", "label": label, "value": value, "ref": ref,
             "unit": unit, "rel": rel, "tol": tol, "group": GROUPS[group], "note": _shown(note)}
        if ok is not None:
            d["ok"] = bool(ok)
        if info:
            d["info"] = True
        out.append((t, d, None))

    def _event(self, out, t, kind, text, data=None):
        out.append((t, {"type": "event", "kind": kind, "t": t, "text": _shown(text), "data": data or {}}, None))

    def _start(self, out):
        st = self.sp.state(0.0)
        v = float(np.linalg.norm(st["v"]))
        self._event(out, 0.0, "start",
                    T("the ball starts on the circle r₀ = {r:.3f} m at {v:.4f} m/s: the steady speed of this pendulum "
                      "without air drag", r=self.r0, v=v), {"r0": self.r0, "v0": v, "theta0": self.theta0})
        h0, g = self.h0, B.G
        T_point = 2.0 * math.pi * math.sqrt(h0 / g)
        self._check(out, "point", T("the point ball's formula 2π√(h/g)"), self.T_c, T_point, "s",
                    T("this pendulum's circle without air drag takes {a:.6f} s a turn (closed form 2π/φ̇ with the ball's "
                      "own moment of inertia, the air's buoyancy and the air it carries along); a point ball without "
                      "air would take 2π√(h/g) = {b:.6f} s ({d:+.4f} %)", a=self.T_c, b=T_point,
                      d=100.0 * (self.T_c / T_point - 1.0)), info=True)
        phidot = 2.0 * math.pi / self.T_c
        om = OMEGA_EARTH * math.sin(math.radians(B.LATITUDE))
        self._check(out, "earth", T("the Earth's rotation (left out)"), om / phidot, None, "",
                    T("at {lat:.2f}° N the Coriolis force turns a swing's plane at Ω·sin φ = {o:.2e} rad/s; on the "
                      "circle it changes the rate φ̇ = {w:.3f} rad/s by about that much, {r:.1e} of it, in opposite "
                      "senses for the two directions of motion (an estimate: not computed)", lat=B.LATITUDE, o=om,
                      w=phidot, r=om / phidot), info=True)
        dp = O.double_pendulum_correction(self.l, B.DIAMETER, g)
        self._check(out, "attach", T("the ball fixed to the thread"), dp["ratio_minus_1"], None, "",
                    T("the ball turns with the thread, as on a knot that holds it; on a point attachment it would be a "
                      "second pendulum of {r:.1f} mm, and a plane swing's period would differ by {d:.1e} (computed by "
                      "the engine)", r=1e3 * self.rb, d=dp["ratio_minus_1"]), info=True)
        air = B.air()
        st_ca = O.stokes_sphere(B.DIAMETER, phidot, air.rho, air.mu)["added_mass_fraction"]
        alt = O.Pendulum(self.sp.p.bob, self.l, suspension=O.Suspension.thread(B.THREAD_D), g=g,
                         medium=Medium(rho=air.rho, added_mass=st_ca, mu=air.mu, name="air"))
        dT = alt.conical_period(self.theta0) / self.T_c - 1.0
        self._check(out, "added_mass", T("the air carried along: its coefficient's band"), dT, None, "",
                    T("C_A = ½, the steady value for a sphere; Stokes's theory of a sphere oscillating at this rate "
                      "gives C_A = {c:.2f}, which would make the turn longer by {d:.1e} (closed form)", c=st_ca, d=dT),
                    info=True)

    def _free_turn(self, out, t):
        """The same pendulum without air drag, one turn by the integrator, against the closed form."""
        sw = self.free.conical(radius=self.r0, t_end=1.1 * self.T_c)
        laps = sw.events["lap"]
        t1 = laps[0]["t"] if laps else float("nan")
        r1 = laps[0]["radius"] if laps else float("nan")
        self._check(out, "free_turn", T("a turn without air drag"), t1, self.T_c, "s",
                    T("the same pendulum without the air's drag, integrated for one turn: {a:.9f} s, its radius back "
                      "over the start's mark {r:.9f} m (started at {r0:.9f} m); the closed form 2π/φ̇ = {b:.9f} s", a=t1,
                      r=r1,
                      r0=self.r0, b=self.T_c), t=t)

    def _first_turn(self, out, t1):
        """At the ball's first return to its start's azimuth: the drag laws' ranges over the first turn (a run of that
        turn)."""
        T1 = t1
        self._check(out, "first", T("the first turn"), T1, self.T_c, "s",
                    T("the ball's centre is back over its start's mark after {a:.6f} s, {d:+.4f} % against the circle "
                      "without air drag ({b:.6f} s): the air slows the ball and the circle shrinks", a=T1,
                      d=100.0 * (T1 / self.T_c - 1.0), b=self.T_c),
                    info=True, t=t1)
        one = self.sp.p.conical(radius=self.r0, t_end=t1)
        re = one.reynolds(np.linspace(0.0, t1, 401))
        self._check(out, "re_ball", T("the drag curve covers the ball"), float(re.max()), None, "",
                    T("Reynolds numbers {a:.4g}–{b:.4g} over the first turn; the measured drag curve of a smooth sphere "
                      "(Morrison 2016) holds up to {m:.0e}", a=float(re.min()), b=float(re.max()), m=RE_CURVE_MAX),
                    ok=float(re.max()) <= RE_CURVE_MAX, t=t1)
        sh = one.drag_share_outside("line", DC.RE_CROSS, n=801)
        self._check(out, "re_thread", T("the thread's drag correlation"), sh["share"], None, "",
                    T("the thread ({d:.1f} mm, an assumption) moves at Reynolds numbers up to {m:.3g}; Sucker & Brauer's "
                      "correlation holds from 0.1 to 10⁵: the elements nearer the pivot than that take {s:.1e} of the "
                      "thread's loss", d=1e3 * B.THREAD_D, m=sh["re_range_met"][1], s=sh["share"]),
                    info=True, t=t1)

    def _lap(self, out, k, t):
        laps = self.sp.laps_until(t)
        prev = laps[k - 2] if k >= 2 else 0.0
        st = self.sp.state(t)
        r = float(math.hypot(st["r"][0], st["r"][1]))
        Tk = t - prev
        self._event(out, t, "lap", T("turn {k:d}: {T:.4f} s (the ball's centre back over the start's mark); r = {r:.4f} "
                                     "m", k=k, T=Tk, r=r),
                    {"k": k, "T": Tk, "r": r, "h": -float(st["r"][2])})
        if self.n_timed and k == self.n_timed and not self.done["timed"]:
            self.done["timed"] = True
            self._event(out, t, "timed", T("{n:d} turns timed: {t:.3f} s from the start", n=k, t=t), {"n": k, "t": t})
        # the energy balance and the losses so far (updated at every pass)
        W = np.asarray(st["W"], float)
        res = max(self.res_max, self.sp.residual(st))
        self.res_max = res
        self._check(out, "ledger", T("energy balance E_k + E_p + Q = E₀ along the run"), res, None, "",
                    T("the largest deviation of the samples so far, relative to E₀; Q is the heat given to the air by the "
                      "ball's and the thread's drag, the work of the buoyancy and of the air carried along is counted "
                      "too; the engine's stated error is {tol:.0e}", tol=TOL_LEDGER), ok=res <= TOL_LEDGER, t=t)
        lb, lt = -float(W[0]), -float(W[1])
        self._check(out, "losses", T("energy given to the air"), 1e3 * (lb + lt), None, "mJ",
                    T("after {n:d} turns: the ball's drag {b:.3f} mJ, the thread's {t:.3f} mJ ({s:.0f} % of the loss); the "
                      "circle's radius {r:.4f} m ({d:+.2f} %), the cone's height {h:.4f} m (h₀ = {h0:.4f} m)", n=k,
                      b=1e3 * lb, t=1e3 * lt, s=100.0 * lt / (lb + lt) if lb + lt > 0 else 0.0, r=r,
                      d=100.0 * (r / self.r0 - 1.0), h=-float(st["r"][2]), h0=self.h0), info=True, t=t)
        if k == 1:
            self._first_turn(out, t)
        if k == 10 and not self.done["history"]:
            self.done["history"] = True
            seg = self.sp.segs[0]
            if t <= seg.t_use:
                hb = B.history_over(seg.swing, t)
                self._check(out, "history", T("the history force's upper bound"), hb["ratio"], None, "",
                            T("the force of the air's unsteady flow around the ball is not part of the motion (no "
                              "established law at these Reynolds numbers); Basset's kernel bounds its work over the first "
                              "10 turns by {w:.2f} mJ, {r:.2f} times the drags' loss; the bound is at most {b:.1e} of the "
                              "weight", w=1e3 * hb["W_bound"], r=hb["ratio"], b=hb["B_over_weight"]), info=True, t=t)

    def _gate(self, out, t_target):
        """The light gate's passes due by t_target (not on a cut's run): an interruption of its beam with its timer's new
        period, or a pass that misses the beam (the timer keeps its last period)."""
        if self.cutter is not None:
            return
        due = self.gate.due(t_target)
        while self.k_gate < len(due):
            p = due[self.k_gate]
            self.k_gate += 1
            if not p["hit"] and p["k"] > 1 and not due[p["k"] - 2]["hit"]:
                continue   # the ball still passes clear of the beam: said once, when it first missed
            if not p["hit"]:
                text = T("pass {k:d} misses the light gate: the ball's centre passes {d:.1f} mm from the beam, farther "
                         "than the ball's radius ({rb:.1f} mm); the timer keeps its last period", k=p["k"],
                         d=1e3 * p["d_min"], rb=1e3 * self.gate.rb)
            elif p["T"] is None:
                text = T("the ball interrupts the light gate's beam (pass {k:d}): the timer starts", k=p["k"])
            elif p["turns"] == 1:
                text = T("the light gate: {T:.4f} s since its last interruption (turn {k:d})", T=p["T"], k=p["k"])
            else:
                text = T("the light gate: {T:.4f} s since its last interruption, {n:d} passes ago (pass {k:d})",
                         T=p["T"], n=p["turns"], k=p["k"])
            self._event(out, p["t"], "gate", text, {"k": p["k"], "hit": p["hit"], "T": p["T"], "turns": p["turns"],
                                                    "d": p["d_min"]})

    def _ready(self, out, t_target):
        """The lab's bench is ready to read (the event its points stop after): the turns are timed and the light gate's
        display is settled, its first period shown or the ball gone from its beam before it had one (the ball starts in
        the beam, so a one-turn point waits for the gate's second interruption)."""
        if self.cutter is not None or not self.n_timed or self.done["ready"] or not self.done["timed"]:
            return
        settled = next((p for p in self.gate.due(t_target) if p["T"] is not None or not p["hit"]), None)
        if settled is None:
            return
        self.done["ready"] = True
        tr = max(self.sp.lap(self.n_timed), settled["t"])
        self._event(out, tr, "ready",
                    T("the turns are timed and the light gate shows its first period: the bench can be read")
                    if settled["hit"] else
                    T("the turns are timed; the light gate will show no period: the ball has passed between its beam "
                      "and the axis"), {"t": tr})

    def _cut_event(self, out):
        c = self.cutter
        v = float(np.linalg.norm(c.v_cut))
        self._event(out, c.t_cut, "cut",
                    T("the thread is cut at the {m:d}° mark: the ball moves at {v:.4f} m/s", m=self.mark, v=v),
                    {"mark": self.mark, "v": v, "x": float(c.r_cut[0]), "z": float(c.r_cut[1]),
                     "y": float(c.r_cut[2]), "vx": float(c.v_cut[0]), "vz": float(c.v_cut[1])})

    def _landing(self, out):
        c = self.cutter
        res = c.results
        sm = c.second_method
        t = c.t_land
        self._event(out, t, "landing",
                    T("the ball lands on the paper {d:.4f} m from the point under the cut, at {a:.3f}° to the radius",
                      d=res["flown"], a=res["angle_radius"]),
                    {"x": float(c.r_land[0]), "z": float(c.r_land[1]), "flown": res["flown"],
                     "angle": res["angle_radius"], "T": res["T"]})
        self._check(out, "line", T("the landing on the line of the velocity at the cut"), res["off_line"], 0.0, "m",
                    T("the ball flies in the vertical plane of its velocity at the cut: no force has a part across it "
                      "(the drag lies along the velocity, the weight and the buoyancy are vertical). The landing lies "
                      "{o:.1e} m from that line", o=res["off_line"]),
                    ok=res["off_line"] <= TOL * max(res["flown"], 1e-3), t=t, group="cut")
        how = T("second method: the flight's equations in its velocity's angle, assembled on their own from the same "
                "forces (no integration in time)")
        self._check(out, "T", T("flight time from the cut"), res["T"], sm["T"], "s", how, t=t, group="cut")
        self._check(out, "L", T("distance flown"), res["flown"], sm["L"], "m", how, t=t, group="cut")
        e = c.flight.energy_balance()
        self._check(out, "energy", T("energy balance of the flight"), e, None, "",
                    T("the largest deviation along the flight, relative to E₀; the drag's heat, the buoyancy's and the "
                      "air carried along's work counted; the engine's stated error is {tol:.0e}", tol=TOL),
                    ok=e <= TOL, t=t, group="cut")
        self._check(out, "tangent", T("the velocity at the cut against the circle's tangent"), res["v_vs_tangent"], 0.0,
                    "°", T("at the cut the velocity points {a:+.4f}° from the tangent of the paper circle (minus: "
                           "inwards): the ball does not keep its circle exactly, it spirals in, and a start at the "
                           "circle's speed without drag makes it sway about the spiral", a=res["v_vs_tangent"]),
                    info=True, t=t, group="cut")

    def _path(self, out, t_target, final=False):
        """The swing's samples up to t_target (or the cut), in chunks."""
        stop = min(t_target, self.cutter.t_cut) if self.cutter else t_target
        s = self.sp.samples(-1.0 if self.sent == 0 else (self.sent - 1) / B.RATE, stop)
        n = s["t"].size
        if n == 0:
            return
        if n < CHUNK and not final and not (self.cutter and t_target >= self.cutter.t_cut):
            return
        self.res_max = max(self.res_max, self.sp.residual(s))
        rows = np.column_stack([s["t"], s["r"]])
        out.append((float(s["t"][-1]), {"type": "path", "t": float(s["t"][-1]), "body": "swing", "i0": self.sent,
                                        "n": n}, {"s": rows}))
        self.sent += n

    def _flight_path(self, out, t_target):
        """The flight's samples after the cut up to t_target, and its landing point, in chunks."""
        c = self.cutter
        if self.done["landing"]:
            return
        s = c.samples(self.flight_t, min(t_target, c.t_land))
        rows = [np.column_stack([s["t"], s["r"]])] if s["t"].size else []
        landed = t_target >= c.t_land
        if landed:
            rows.append(np.array([[c.t_land, *c.r_land]]))
        if not rows:
            return
        rows = np.concatenate(rows)
        if rows.shape[0] < CHUNK and not landed:
            return
        out.append((float(rows[-1, 0]), {"type": "path", "t": float(rows[-1, 0]), "body": "flight",
                                         "i0": self.sent_cut, "n": int(rows.shape[0])}, {"s": rows}))
        self.sent_cut += int(rows.shape[0])
        self.flight_t = float(rows[-1, 0])

    def advance(self, t_target):
        out = []
        if not self.done["start"]:
            self.done["start"] = True
            self._start(out)
        # the returns to the start's azimuth up to now (before the cut)
        t_swing = min(t_target, self.cutter.t_cut) if self.cutter else t_target
        laps = self.sp.laps_until(t_swing)
        if self.cutter:
            laps = [x for x in laps if x < self.cutter.t_cut - 1e-12 or (self.mark == 0 and x <= self.cutter.t_cut)]
        while self.k_lap < len(laps):
            self.k_lap += 1
            tk = laps[self.k_lap - 1]
            self._path(out, tk, final=True)
            if not self.done["free"]:
                self.done["free"] = True
                self._free_turn(out, tk)
            self._lap(out, self.k_lap, tk)
        self._gate(out, t_target)
        self._ready(out, t_target)
        self._path(out, t_swing)
        if self.cutter and t_target >= self.cutter.t_cut:
            if not self.done["cut"]:
                self.done["cut"] = True
                self._path(out, self.cutter.t_cut, final=True)
                self._cut_event(out)
            self._flight_path(out, t_target)
            if t_target >= self.cutter.t_land and not self.done["landing"]:
                self.done["landing"] = True
                self._landing(out)
        out.sort(key=lambda x: x[0])
        for _t, meta, blobs in out:
            self.emit(meta, blobs)
        self.t = max(self.t, t_target)

    def next_event_time(self):
        c = self.cutter
        if c is None:  # the next return to the start's azimuth, or the gate's interruption before it
            nxt = self.sp.lap(self.k_lap + 1)
            ps = self.gate.passes_until(nxt + self.gate.window)
            ahead = [p["t"] for i, p in enumerate(ps) if p["t"] > self.t + 1e-12 and (p["hit"] or i == 0
                                                                                     or ps[i - 1]["hit"])]
            return min([nxt] + ahead)
        ts = [x for x in self.sp.laps_until(c.t_cut) if x <= c.t_cut]
        if not self.done["cut"]:
            ts.append(c.t_cut)
        if not self.done["landing"]:
            ts.append(c.t_land)
        ts = [x for x in ts if x > self.t]
        return min(ts) if ts else None

    def frame(self):
        """The state now. What is only drawn (the ball's position, velocity, acceleration) is rounded (``_r``); the
        measurables to 6 or 7 significant digits (``_m``), null until the run reaches them."""
        t = self.t
        c = self.cutter
        laps = self.sp.laps_until(min(t, c.t_cut) if c else t)
        if c is not None:
            laps = [x for x in laps if x < c.t_cut - 1e-12 or (self.mark == 0 and x <= c.t_cut)]
        k = len(laps)
        meas = {"turns": k, "r0": _m(self.r0), "h0": _m(self.h0), "H": _m(self.H), "m_kg": _m(self.m),
                "F_hold": _m(self.F_hold)}
        if c is not None and t >= c.t_cut:
            st = c.state(t)
            r, v = st["r"], st["v"]
            # the flight's own acceleration (the weight, the buoyancy, the drag, the air carried along); at rest after
            acc = np.asarray(c.flight.acceleration(t - c.t_cut), float) if t < c.t_land else np.zeros(3)
            tension = 0.0
            res = c.results
            meas.update({"v_cut": _m(res["speed"]), "flown": _m(res["flown"]) if t >= c.t_land else None,
                         "angle_r": _m(res["angle_radius"]) if t >= c.t_land else None})
        else:
            st = self.sp.state(t)
            r, v = np.asarray(st["r"], float), np.asarray(st["v"], float)
            acc = self.sp.acceleration(t)
            tension = float(st["tension"])
            if c is not None:
                meas.update({"v_cut": None, "flown": None, "angle_r": None})
        rad = float(math.hypot(r[0], r[1]))
        h = -float(r[2])
        meas.update({"v": _m(float(np.linalg.norm(v)), 6), "r": _m(rad, 6), "h": _m(h, 6), "tension": _m(tension, 6)})
        notes = {}
        if c is None:  # the light gate's timer: its last period, or why it shows none
            Tg, _gp = self.gate.reading(t)
            meas["T_gate"] = _m(Tg)
            if Tg is None and any(not x["hit"] for x in self.gate.due(t)):
                # a reading the bench gives: no number, and why; before the gate's second interruption the null is
                # «not reached yet» (the ball starts in the beam: the timer's first period is the second turn)
                notes["T_gate"] = T("no period: the ball has passed between the beam and the axis")
        if k:
            prev = laps[k - 2] if k >= 2 else 0.0
            Tk = laps[k - 1] - prev
            sl = self.sp.state(laps[k - 1])
            rk = float(math.hypot(sl["r"][0], sl["r"][1]))
            hk = -float(sl["r"][2])
            meas.update({"T_turn": _m(Tk), "F_turn": _m(self.m * 4.0 * math.pi ** 2 * rk / Tk ** 2),
                         "F_cone": _m(self.m * B.G * rk / hk)})
        else:
            meas.update({"T_turn": None, "F_turn": None, "F_cone": None})
        d = {"x": _r(r[0], 5), "z": _r(r[1], 5), "y": _r(r[2], 5), "vx": _r(v[0], 4), "vz": _r(v[1], 4),
             "vy": _r(v[2], 4), "ax": _r(acc[0], 3), "az": _r(acc[1], 3), "ay": _r(acc[2], 3), "T": _r(tension, 4),
             "meas": meas}
        if c is not None:
            d["cut"], d["landed"] = bool(t >= c.t_cut), bool(t >= c.t_land)
        if notes:
            d["meas_note"] = notes
        return d, {}

    def max_step(self):
        return None

    def header(self):
        meas = [{"id": "T_turn", "label": T("Turn T"), "unit": "s"},
                {"id": "turns", "label": T("Turns")},
                {"id": "v", "label": T("Speed v"), "unit": "m/s"},
                {"id": "r", "label": T("Radius r"), "unit": "m"},
                {"id": "h", "label": T("Height h"), "unit": "m"},
                {"id": "tension", "label": T("Tension"), "unit": "N"},
                {"id": "F_turn", "label": T("m·4π²r/T²"), "unit": "N", "ref": "F_cone", "ref_label": T("m·g·r/h")},
                {"id": "F_cone", "label": T("m·g·r/h"), "unit": "N"},
                {"id": "F_hold", "label": T("Pull holding the ball at rest on the circle"), "unit": "N"},
                {"id": "r0", "label": T("Radius of the paper circle"), "unit": "m"},
                {"id": "h0", "label": T("Height of the cone at the start"), "unit": "m"},
                {"id": "H", "label": T("Pivot above the paper"), "unit": "m"},
                {"id": "m_kg", "label": T("Mass of the ball"), "unit": "kg"}]
        if self.cutter is None:
            meas.insert(2, {"id": "T_gate", "label": T("Light gate: its timer's last period"), "unit": "s"})
        if self.cutter is not None:
            meas += [{"id": "v_cut", "label": T("v at the cut"), "unit": "m/s"},
                     {"id": "flown", "label": T("Flown"), "unit": "m"},
                     {"id": "angle_r", "label": T("Angle to the radius"), "unit": "°"}]
        b = self.sp.p.bob
        R = max(self.r0, 0.05)
        h = {
            "title": T("Conical pendulum: {ball}, {l:.2f} m, r = {r:.2f} m", ball=BALL_LABELS[self.kind], l=self.l,
                       r=self.r0),
            "text": T("A ball on a thread from a stand is started on a circle under the pivot and circles in the air. Its "
                      "motion is computed in this run by the engine from the laws of a rigid body turning about the "
                      "pivot, with the ball's weight, the thread's tension, the air's buoyancy and drag and the air the "
                      "ball carries along; it is shown as the time reaches it. The turns' times, the radius, the cone's "
                      "height and the tension are the run's measurements; the closed forms of a steady circle are only "
                      "the references of the checks."),
            "scene": {"l": self.l, "r0": self.r0, "H": self.H, "rb": b.radius, "h0": self.h0, "R": R,
                      "gate": [float(self.sp.e0[0]), float(self.sp.e0[1])],
                      "gate_y": [self.gate.y_lo, self.gate.y_hi],
                      "sense": [float(self.sp.e_perp[0]), float(self.sp.e_perp[1])]},
            "ball": {"id": self.kind, "d": b.diameter, "m": b.mass, "label": BALL_LABELS[self.kind]},
            "g": B.G, "weight": b.mass * B.G, "T_c": self.T_c, "theta0": self.theta0, "sample_dt": 1.0 / B.RATE,
            "cut": {"mark": self.mark} if self.cutter is not None else None, "n_timed": self.n_timed,
            "measurables": meas, "units": {"x": T("m"), "t": T("s")}, "actions": [],
            "approximations": [
                T("the ball is started on the circle at the steady speed of this pendulum without air drag, along the "
                  "circle (a hand start is never so exact)"),
                T("the thread: massless, straight and inextensible, 0.3 mm thick (an assumption), its drag by a cylinder "
                  "correlation element by element; the ball fixed to it"),
                T("air: the measured drag curve of a smooth sphere, the buoyancy and the air carried along (C_A = ½); "
                  "the history force left out (its upper bound in the checks); the Earth's rotation left out"),
                T("still air: the air around the circle is taken at rest at every turn; the ball's own wake, met again "
                  "a turn later at the same place, and the swirl the turns build up are not modelled. Moving with the "
                  "ball, they would lower its drag after the first turn, so the shrinking shown after many turns is "
                  "this model's (probably an upper value), not a prediction to its digits; a rough estimate (a "
                  "hypothesis, not computed): 6–50 % less drag after 20 turns of the steel ball on the 0.5 m thread"),
                T("the light gate (an assumption of the bench): a vertical beam, taken as a line, through the ball "
                  "centre's start position, from the paper up to a receiver held from outside the circle halfway to "
                  "the pivot; it is interrupted when the ball's sphere touches it, and its timer shows the time between "
                  "the last two interruptions"),
            ],
        }
        if self.cutter is not None:
            h["approximations"].append(T("the cut: the thread parts at once; the ball's spin is not followed (its "
                                         "Magnus force would move the landing by less than 0.02 mm, computed); it "
                                         "stops where it lands (its bounce and roll are not computed)"))
        return h, {}


# --- the screens (AB4 design §2.3) -------------------------------------------------------------------------------------
BALL = {"id": "ball", "label": T("Ball"), "values": ["steel", "wood"], "labels": [T("steel"), T("wood")],
        "sets": {"bob": ["steel", "wood"]}, "default": "steel"}

INSTRUMENTS = {
    "ruler_r": {"kind": "readout", "label": T("Ruler: the paper circle's radius"), "unit": "m", "division": 0.001,
                "error": 0.0005, "reads": "r0"},
    "ruler_hp": {"kind": "readout", "label": T("Ruler: the pivot above the paper"), "unit": "m", "division": 0.001,
                "error": 0.0005, "reads": "H"},
    # the ball moves: its centre is sighted against a vertical ruler at the moment of reading (it sinks as the circle
    # shrinks), within about a division
    "ruler_h": {"kind": "readout", "label": T("Ruler: the pivot above the ball's centre"), "unit": "m",
                "division": 0.001, "error": 0.001, "reads": "h",
                "error_note": T("the centre of a moving ball sighted against the ruler: about one division")},
    "ruler_h0": {"kind": "readout", "label": T("Ruler: the pivot above the ball's centre, the ball held on the circle"),
                 "unit": "m", "division": 0.001, "error": 0.0005, "reads": "h0"},
    "turns_n": {"kind": "readout", "label": T("Turns timed"), "unit": "", "division": 1, "error": 0.0,
                "reads": "control:n_turns", "error_note": T("the number of turns you time: you count them")},
    # the error of a start and a stop by hand: Faux & Godolphin, Am. J. Phys. 87, 110 (2019), as S03's stopwatch
    "stopwatch": {"kind": "stopwatch", "label": T("Stopwatch"), "unit": "s", "division": 0.01, "error": 0.1,
                  "manual": True,
                  "error_note": T("your reaction: a start and a stop by hand scatter by about 0.1 s")},
    "gate": {"kind": "readout", "label": T("Light gate: its timer's last period"), "unit": "s", "division": 0.001,
             "error": 0.0005, "reads": "T_gate",
             "error_note": T("the time between the last two interruptions of its beam, to 1 ms: a vertical beam through "
                             "the ball's start position, interrupted when the ball touches it (the first period is the "
                             "second turn: the ball starts in the beam); when the ball no longer reaches the beam, the "
                             "timer keeps its last period")},
    "balance": {"kind": "readout", "label": T("Balance"), "unit": "kg", "division": 0.00001, "error": 0.00001,
                "reads": "m_kg", "error_note": T("an electronic balance with 0.01 g divisions (an assumption)")},
    "dyn_pull": {"kind": "readout", "label": T("Dynamometer pulling the ball sideways, the ball at rest on the circle"),
                 "unit": "N", "division": 0.02, "error": 0.01, "reads": "F_hold",
                 "error_note": T("a school dynamometer of 1 N with 0.02 N divisions (an assumption); held horizontally")},
    "dyn_thread": {"kind": "readout", "label": T("Dynamometer in the thread"), "unit": "N", "division": 0.02,
                   "error": 0.01, "reads": "tension",
                   "error_note": T("the same dynamometer tied into the thread above the ball: it reads the thread's "
                                   "tension while the ball circles (its own mass and stretch are left out)")},
}

#: g at the bench, written into the lab's formulas (the WGS 84 normal gravity at 55.75° N: 9.81571 m/s²)
G_TEXT = f"{B.G:.4f}"

# The texts of STEPS and WORKSHEET (titles, goals, hints, the FRP names, the task sheet's goal, bench, procedure, record
# and variants) and their translations in locales/ are Site Materials: CC BY-NC-SA 4.0 (LICENSE.md §1 item 8, §9). The
# code and the other data around them stay under LicenseRef-lfphys-Research-1.0.
STEPS = [
    {"id": "force", "title": T("Centripetal force"),
     "goal": T("A ball on a thread circles over a circle drawn on paper. Find the force that keeps it on the circle in two "
               "ways: from the motion, m·4π²r/T², and from the cone, m·g·r/h, and compare them."),
     "hint": T("time the turns with the stopwatch or read the light gate (its first period is the second turn); h is the "
               "height of the pivot above the ball's centre, H its height above the paper; a light ball loses its circle "
               "fast: compare 1, 10 and 20 turns, and watch whether it still passes through the gate's beam"),
     "preset": "bench", "fixed": {},
     # the paper circle's radius first: the control a student turns most (and the one demo_screens.mjs moves: from
     # 0.20 m to 0.25 m on the 0.5 m thread, ten turns 13.2 s, well within its 20 s for a point played after the
     # stopwatch's check; moving the length to 1.0 m made it 19.9 s)
     "controls": [{"param": "r_m", "values": [0.1, 0.15, 0.2, 0.25], "default": 0.2},
                  {"param": "l_m", "values": [0.5, 1.0], "default": 0.5},
                  dict(BALL),
                  {"param": "n_turns", "values": [1, 10, 20], "default": 10}],
     "instruments": ["ruler_r", "ruler_hp", "ruler_h", "turns_n", "stopwatch", "gate", "balance"],
     "columns": [{"id": "r", "label": T("r, m"), "from": "ruler_r"},
                 {"id": "Hp", "label": T("H, m"), "from": "ruler_hp"},
                 {"id": "h", "label": T("h, m"), "from": "ruler_h"},
                 {"id": "n", "label": T("n"), "from": "turns_n"},
                 {"id": "tn", "label": T("t, s"), "from": "stopwatch"},
                 {"id": "Ts", "label": T("T = t / n, s"), "expr": "tn / n"},
                 {"id": "Tg", "label": T("T (light gate), s"), "from": "gate"},
                 {"id": "m", "label": T("m, kg"), "from": "balance"},
                 {"id": "Fs", "label": T("m·4π²r/T² (stopwatch), N"), "expr": "m * 4 * pi^2 * r / Ts^2"},
                 {"id": "Fg", "label": T("m·4π²r/T² (light gate), N"), "expr": "m * 4 * pi^2 * r / Tg^2"},
                 {"id": "Fh", "label": T("m·g·r/h, N"), "expr": f"m * {G_TEXT} * r / h"},
                 {"id": "FHp", "label": T("m·g·r/H, N"), "expr": f"m * {G_TEXT} * r / Hp"}],
     "plot": {"x": "Fh", "y": "Fg", "fit": "line0", "fits": ["line0", "line"]},
     "laws": [{"x": "Fh", "y": "Fg", "model": "line0", "quantity": "slope",
               "label": T("slope of m·4π²r/T² against m·g·r/h"), "unit": "", "reference": "slope_point"},
              {"x": "Fh", "y": "Fg", "model": "line0", "quantity": "slope",
               "label": T("slope on this bench (the first turns)"), "unit": "", "reference": "slope_bench"}],
     # the run ends 0.5 s after the bench is ready to read (the world's event «ready»: the turns timed and the light
     # gate's first period shown, which a one-turn point reaches at the gate's second interruption)
     "frame_dt": 1 / 20, "stop": {"event": "ready", "after_s": 0.5, "max_world_s": 60.0},
     "quantize": {"path.s": "u16"}},
    {"id": "dyn", "title": T("The dynamometer"),
     "goal": T("Pull the ball sideways with a dynamometer until it rests over the circle, and read it; then read the same "
               "dynamometer tied into the thread while the ball circles. Which reading is the force m·g·r/h?"),
     "hint": T("the pull that holds the ball at rest on the circle is the horizontal force the circle needs; the thread's "
               "tension is larger: its horizontal part is that force, its vertical part carries the weight"),
     "atlas": "cone",
     "instruments": ["ruler_r", "ruler_h0", "balance", "dyn_pull", "dyn_thread"],
     "columns": [{"id": "r", "label": T("r, m"), "from": "ruler_r"},
                 {"id": "h", "label": T("h, m"), "from": "ruler_h0"},
                 {"id": "m", "label": T("m, kg"), "from": "balance"},
                 {"id": "Fp", "label": T("F, pulling sideways, N"), "from": "dyn_pull"},
                 {"id": "Ft", "label": T("F, in the thread, N"), "from": "dyn_thread"},
                 {"id": "Fh", "label": T("m·g·r/h, N"), "expr": f"m * {G_TEXT} * r / h"}],
     "plot": {"x": "Fh", "y": "Fp", "fit": "line0", "fits": ["line0", "line"]},
     "laws": [{"x": "Fh", "y": "Fp", "model": "line0", "quantity": "slope", "label": T("slope of the pull against m·g·r/h"),
               "unit": "", "reference": "pull_slope"}]},
]
DEFAULT_LAW = {st["id"]: st["laws"][0]["reference"] for st in STEPS}

WORKSHEET = {
    "frp": [
        {"system": "FRP-OOO-2025-base", "programme": T("Russian federal programme, basic level, grades 7–9 (2025)"),
         "grade": 9, "kind": "demonstration", "part": "force",
         "name": T("“Observing the motion of a body in a circle”")},
        {"system": "FRP-SOO-2025-base", "programme": T("Russian federal programme, basic level, grades 10–11 (2025)"),
         "grade": 10, "kind": "demonstration",
         "name": T("“The direction of the velocity in motion in a circle”")},
    ],
    "goal": T("Study a ball moving in a circle: the force that keeps it on the circle, measured from its motion, from the "
              "cone of its thread and with a dynamometer."),
    "bench": [
        T("A steel ball (25.4 mm, 67.4 g) or a wooden ball of the same size (6.0 g) on a thread from a stand; the thread "
          "is 0.5 m or 1.0 m long to the ball's centre. A circle of radius 0.10–0.25 m is drawn on a paper under the "
          "pivot; the ball, started over the circle at the right speed, circles above it. The stand is set so that the "
          "ball hanging at rest is 10 mm above the paper."),
        T("A ruler (1 mm divisions), a stopwatch, a light gate at the start of the circle (its beam is vertical, "
          "through the ball's start position; its timer shows the time between the ball's last two interruptions of "
          "the beam, to 1 ms), a balance (0.01 g) and a school dynamometer (0.02 N). The bench stands at 55.75° N, "
          "where g = 9.8157 m/s²; the air takes the ball's energy, so the circle slowly shrinks, faster for the light "
          "ball."),
    ],
    "procedure": [
        T("Part 1: measure the paper circle's radius r and the height H of the pivot above the paper. Launch the ball, "
          "time the chosen number of turns with the stopwatch (it starts with the launch) and read the light gate; "
          "measure the height h of the pivot above the ball's centre. Compare m·4π²r/T² with m·g·r/h: plot one against "
          "the other with a line through the origin."),
        T("Part 1, other ways: use H instead of h; time 1, 10 and 20 turns; take the wooden ball. Compare the slopes."),
        T("Part 2: read the dynamometer that holds the ball at rest over the circle (pulled sideways), and the same "
          "dynamometer in the thread while the ball circles; plot each against m·g·r/h."),
    ],
    "record": [
        T("the table of each part with every reading and its error"),
        T("each plot with its fit: the model, the points used, the slope with its error"),
        T("your conclusion: which way of measuring gives m·4π²r/T² = m·g·r/h, and why the others do not"),
    ],
    "record_rows": 16,
    # the teacher's tasks, computed in the atlases (each value on its control's grid): «&variant=<id>» preselects them
    "variants": [
        {"id": "grade9", "grade": 9, "label": T("Grade 9: the period and the radius of a steel ball's circle"),
         "steps": ["force"], "values": {"force": {"ball": "steel", "l_m": 0.5, "n_turns": 10}},
         "text": {"goal": T("Find how the time of one turn of a ball moving in a circle depends on the circle's radius, "
                            "and the speed and the centripetal acceleration on each circle."),
                  "procedure": [T("For each radius time 10 turns with the stopwatch and read the light gate. Compute "
                                  "T = t / 10, the speed 2πr/T and the acceleration 4π²r/T².")],
                  "record": [T("the table of r, t, T with their errors"),
                             T("the speeds and the accelerations on each circle")]}},
        {"id": "light", "grade": 10, "label": T("Grade 10: the light ball loses its circle"),
         "steps": ["force"], "values": {"force": {"ball": "wood", "l_m": 0.5, "r_m": 0.2}},
         "text": {"goal": T("Measure the wooden ball's turns over 1, 10 and 20 turns and find why the force from its "
                            "motion falls short of m·g·r/h.")}},
    ],
}

VIZ = {
    "id": "s04_circular_motion",
    "title": T("Motion in a circle: the conical pendulum"),
    "summary": T("A ball on a thread circling under a stand: the time of a turn, the speed, the centripetal force from the "
                 "motion and from the cone, a dynamometer, the air that makes the circle shrink, and the cut thread: "
                 "the ball flies off along the tangent."),
    "purpose": T("The school demonstration and laboratory work on a computed bench: set it up, measure, fill the table "
                 "and plot it; the teacher judges the results."),
    "version": "1.0",
    "schema": SCHEMA,
    "simulation": Simulation,
    "audience": "school",
    "section": "mechanics",
    "ui": "school",
    "teaser": T("Cut the thread and the ball flies off along the tangent, not outwards."),
    "curriculum": [{"system": "FRP-OOO-2025-base", "grade": 9}, {"system": "FRP-SOO-2025-base", "grade": 10},
                   {"system": "AP1", "unit": 2}, {"system": "IB-2025", "topic": "A.2"},
                   {"system": "AQA-7408", "section": "3.6.1.1"}],
    # the same topic at the bench of oscillations (AB4 design §1.1, §9 Q7: S12 ↔ S04): the planned id until
    # s12_oscillations lands (the integrator then names its folder here and in s12's own list)
    "related": ["S12", "s12_oscillations", "s30_ampere_force"],
    # Watch: «turns» (the steel ball's 20 turns), «wood» (the same with the wooden ball) and «cut» (the thread cut at
    # the four marks, one world each). The captions' numbers are the recordings' own (tests/test_s04_circular_motion.py)
    "recordings": [
        {"id": "turns", "preset": "turns", "seconds": 29, "fps": 20, "seed": 1, "poster": 14,
         "captions": [
             {"at": 0.0, "text": T("A steel ball on a thread of {l:g} m is started on a circle of {r:.2f} m at the speed "
                                   "of a steady circle.", l=0.5, r=0.2), "hold": 2.5},
             {"at": 1.4, "text": T("One turn: {T:.4f} s. Its thread pulls it towards the axis: the tension's horizontal "
                                   "part is the centripetal force.", T=1.3581)},
             {"at": 14.0, "text": T("The air takes the ball's energy: the circle shrinks, the ball sinks lower and turns "
                                    "a little slower.")},
             {"at": 27.3, "text": T("After 20 turns in still air (the model's): r = {r:.4f} m ({d:+.2f} %); the thread "
                                    "took {s:.0f} % of the energy lost.", r=0.1936, d=-3.22, s=26)}],
         "quantize": {"path.s": "u16"}},
        {"id": "wood", "preset": "wood", "seconds": 29, "fps": 20, "seed": 1, "poster": 20,
         "captions": [
             {"at": 0.0, "text": T("The same circle with a wooden ball of the same size: {m:.1f} g instead of 67.4 g.",
                                   m=6.0), "hold": 2.5},
             {"at": 14.0, "text": T("The air pushes with the same force on a ball of the same size at the same speed, but "
                                    "this one is eleven times lighter: each turn takes eleven times as large a share of "
                                    "its speed ({w:+.1f} % in the first turn, the steel ball's {s:+.2f} %), and its "
                                    "circle shrinks fast.", w=-1.9, s=-0.17)},
             {"at": 27.6, "text": T("After 20 turns in still air (the model's): r = {r:.3f} m ({d:+.1f} %): a light ball "
                                    "keeps its circle for a few turns only.", r=0.144, d=-28.0)}],
         "quantize": {"path.s": "u16"}},
        {"id": "cut", "preset": "cut", "seconds": 28, "fps": 30, "speed": 0.25, "seed": 1, "poster": 6,
         "script": [
             {"at": 7.0, "cmd": "new_world", "args": {"preset": "cut", "params": {"mark_deg": 180}}},
             {"at": 7.0, "cmd": "speed", "args": {"value": 0.25}},
             {"at": 14.0, "cmd": "new_world", "args": {"preset": "cut", "params": {"mark_deg": 270}}},
             {"at": 14.0, "cmd": "speed", "args": {"value": 0.25}},
             {"at": 21.0, "cmd": "new_world", "args": {"preset": "cut", "params": {"mark_deg": 0}}},
             {"at": 21.0, "cmd": "speed", "args": {"value": 0.25}}],
         "captions": [
             {"at": 0.0, "text": T("The thread is cut as the ball passes the 90° mark (slow motion ×¼)."), "hold": 2.0},
             {"at": 2.0, "text": T("The ball flies off along the tangent, not outwards: {d:.1f} cm before it lands, at "
                                   "{a:.2f}° to the radius.", d=9.5, a=90.03)},
             {"at": 7.0, "text": T("Cut at 180°, 270° and at the gate: each time along the tangent at the cut.")}],
         "quantize": {"path.s": "u16"}},
    ],
    "screens": [
        {"id": "watch", "kind": "watch", "recording": "turns", "more": ["wood", "cut"]},
        {"id": "cone", "kind": "explore", "label": T("Conical pendulum"), "preset": "cone", "fixed": {},
         "controls": [{"param": "l_m", "values": [0.3, 0.5, 1.0], "default": 0.5},
                      {"param": "r_rel", "values": [0.2, 0.4, 0.6], "default": 0.4},
                      dict(BALL)],
         "acts": "next", "time": "flight", "frame_dt": 1 / 20, "stop": {"world_s": 30.0},
         "quantize": {"path.s": "u16"},
         "overlays": ["path", "cone", "velocity", "forces", "top", "graph"], "traces": 2,
         "readouts": ["T_turn", "v", "r", "h", "tension", "F_turn"]},
        {"id": "cut", "kind": "explore", "label": T("Cut the thread"), "preset": "cut", "fixed": {},
         "controls": [{"param": "r_m", "values": [0.1, 0.2], "default": 0.2},
                      {"param": "mark_deg", "values": [0, 90, 180, 270], "default": 90, "unit": "°"},
                      dict(BALL)],
         "acts": "next", "time": "flight", "frame_dt": 1 / 120, "speed": 0.25,
         "stop": {"event": "landing", "after_s": 0.25, "max_world_s": 3.0},
         "quantize": {"path.s": "u16"},
         "overlays": ["path", "velocity", "top"], "traces": 3,
         "readouts": ["v_cut", "flown", "angle_r", "v"]},
        {"id": "lab", "kind": "lab", "instruments": INSTRUMENTS, "steps": STEPS, "worksheet": WORKSHEET},
    ],
}
