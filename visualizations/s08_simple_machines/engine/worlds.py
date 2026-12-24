# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S08's three benches as worlds (RULES.md §10, «A different simulation per set-up»; ``viz.Simulation`` dispatches by
the parameter ``bench``):

* ``LeverWorld`` — 3B Scientific's lever 1008539 on its ball bearing at the middle hole or at the last one, a load
  hung from a hole and the school dynamometer 5 N at the arm's right end holding it level, pulled up at an angle from
  the vertical; static (Explore), or an axis over the dynamometer's angle (Lab work). The pull's band is the engine's
  ``rigid.Lever.band`` (the bearing's starting torque), the reading the dynamometer's (``Dynamometer.read``: its own
  weight held at that angle);
* ``PulleyWorld`` — LD's pulleys 340 911 as a fixed pulley, a movable one or a 2 + 2 tackle lifting a load slowly
  through the dynamometer: the pull and the holding band by ``rigid.Tackle``, the hand's work and the heat by its
  ledger; static (Explore), or an axis over the load's rise (Lab work);
* ``InclineWorld`` — PASCO's block on a board, dragged up it through the school dynamometer 4 N by a hand at a constant
  speed, in time: the start's jump and the stick–slip by ``rigid.Incline.drag`` (``Dynamometer.drag``), the pointer's
  indication by ``Dynamometer.trace``.

Orchestration only: every force, band and motion is the engine's; the worlds read it, sample it and say it.
"""

from __future__ import annotations

import math

import numpy as np
from scipy import optimize
from lfviz.headless import PointRefused
from lfviz.sim import Simulation as BaseSimulation

from lfphys.core.mechanics import rigid as RB
from lfphys.i18n import T, text_of

from . import kit

#: the lever's angles of the dynamometer from the vertical in Lab work (degrees): the axis's positions
LAB_PHI = (0.0, 10.0, 20.0, 30.0, 40.0)
#: the load's rise in Lab work's pulleys (m): the axis's positions, every one during the slow lift
LAB_RISE = (0.02, 0.04, 0.06, 0.08, 0.10)
#: the rise shown on the static Explore screen (m)
EXPLORE_RISE = 0.05
RATE = 250.0          # the incline's pointer samples per world second (its plot), sent with every step of the run: the
#                       plot reaches the moment shown (review R-W08 F-2: half-second chunks left it up to 0.5 s behind)
MID_WINDOW = 1.0      # «the middle of the pointer's swing»: over the last second (s)
#: the tolerances of the checks: closed forms against the engine (relative)
TOL_CF = 1e-9
TOL_LEDGER = 1e-9
TOL_CYCLE = 1e-6
#: the drag's integration tolerance: at the engine's default 1e-11 one slip's last step of the bench's 96 runs (20°, wood,
#: 110 g) left the energy ledger 8.1e-8 of the hand's work out (W08, 2026-12-23: the others ≤ 6.3e-9); at 1e-12 every run
#: was within 7.9e-9 (20°, felt, 110 g the largest). With the start of review R-W08 F-4 (the spring carrying the
#: dynamometer's parts where the block holds by itself) 1e-12 left 4.4e-8 at 10°, felt, 110 g (P-08, 2026-12-23); at
#: 1e-13 every set-up of the bench is within 8.8e-12, for about 14 % more CPU than 1e-12 (0.17 s a run). The cause (kinks
#: of |v| and k u^+ inside the last step of a slip) is gone from the engine since 2026-12-24 (STATUS V60 (af)); the
#: tolerance is kept
RTOL_DRAG = 1e-13


def _r(x, digits: int = 6):
    return None if x is None else float(f"{float(x):.{digits}g}")


def _shown(text):
    if not isinstance(text, T) or not text.args:
        return text
    return T(text.msgid, **{k: (_r(v) if isinstance(v, float) and math.isfinite(v) else _shown(v))
                            for k, v in text.args.items()})


def _refuse(exc, hint=None):
    return PointRefused(text_of(exc), hint)


class _Base(BaseSimulation):
    default_speed = 1.0
    speed_range = (0.05, 10.0)

    def _check(self, cid, label, value, ref, unit, note, tol, ok=None, info=False, t=0.0):
        rel = None
        if ok is None and ref is not None and ref != 0 and value is not None:
            rel = (value - ref) / abs(ref)
        d = {"type": "check", "t": t, "id": cid, "label": label, "value": value, "ref": ref, "unit": unit, "rel": rel,
             "tol": tol, "note": _shown(note)}
        if ok is not None:
            d["ok"] = bool(ok)
        if info:
            d["info"] = True
        self.emit(d)

    def max_step(self):
        return None


def _dyn_data(d):
    return {"key": d.key, "range": d.range, "division": d.division, "error": d.error, "k": d.k, "w": d.w,
            "scale_length": d.scale_length, "moving_mass": d.moving_mass, "spring_mass": d.spring_mass,
            "zero_tilt": d.zero_tilt}


ZERO_TEXT = {"used": T("zeroed as it is used"), "hanging": T("zeroed hanging")}


# ======================================================================================================================
# the lever
# ======================================================================================================================
class LeverWorld(_Base):
    """The lever held level by the dynamometer (module docstring). Static, or with ``positions`` "angles" an axis over
    the dynamometer's angle from the vertical (``LAB_PHI``)."""

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        p = self.params = dict(params)
        self.pivot = p["pivot"]
        self.arm = float(p["arm_m"])
        self.m = float(p["load_g"]) * 1e-3
        self.steps = p.get("positions", "one") == "angles"
        self.phis = list(LAB_PHI) if self.steps else [float(p["phi_deg"])]
        xp = kit.PIVOTS[self.pivot]
        hole = xp + self.arm
        if not any(abs(hole - h) < 1e-9 for h in kit.HOLES) or not 0.0 < self.arm < kit.DYN_HOLE - xp - 1e-9:
            raise PointRefused(T("the load hangs from a hole of the arm between the pivot and the dynamometer: {a} m "
                                 "from the pivot is no such hole", a=f"{self.arm:g}"),
                               T("take an arm of 0.05 … {m} m in steps of 0.05 m", m=f"{kit.DYN_HOLE - xp - 0.05:g}"))
        self.dyn = kit.dynamometer(kit.DYN_LEVER, "hanging")
        self.st = {}
        for phi in self.phis:
            pl = kit.lever_pull(self.pivot, self.arm, self.m, phi)
            r = self.dyn.read(pl["hi"], phi)
            if "overload" in r.flags:
                raise PointRefused(T("the dynamometer would have to pull {F:.2f} N, beyond its range of {r:g} N",
                                     F=pl["hi"], r=self.dyn.range),
                                   T("take a smaller load or a shorter arm"))
            self.st[phi] = {**pl, "ind": self.dyn.indicated(pl["hi"], phi), "shown": r.shown,
                            "offset": self.dyn.offset(phi)}
        self.shown_phi = None

    def axis_values(self):
        return list(self.phis)

    def engine_modules(self):
        return ["core.mechanics.rigid", "theories.models.instruments_mechanical"]

    def header(self):
        meas = [{"id": "F", "label": T("Dynamometer"), "unit": "N"},
                {"id": "F_div", "label": T("Dynamometer, read to its division, with its error"), "unit": "N",
                 "sigma": "F_err"},
                {"id": "F_err", "label": T("Dynamometer's error"), "unit": "N"},
                {"id": "F_pull", "label": T("The pull that lifts the arm level"), "unit": "N", "ref": "F_cf",
                 "ref_label": T("(W·a + M·g·d)/(l·cos φ)")},
                {"id": "F_cf", "label": T("(W·a + M·g·d)/(l·cos φ)"), "unit": "N"},
                {"id": "F_lo", "label": T("The band's lower end (the arm sinks below it)"), "unit": "N"},
                {"id": "F_hi", "label": T("The band's upper end (the arm rises above it)"), "unit": "N"},
                {"id": "F_naive", "label": T("W·a/l: the arm's own weight left out"), "unit": "N"},
                {"id": "M_load", "label": T("Load's moment W·a"), "unit": T("N·m")},
                {"id": "M_bar", "label": T("Arm's own moment M·g·d"), "unit": T("N·m")},
                {"id": "M_F", "label": T("Dynamometer's moment F·l (its reading)"), "unit": T("N·m")},
                {"id": "phi", "label": T("Dynamometer's angle from the vertical"), "unit": "°"},
                {"id": "arm", "label": T("Load's arm from the pivot"), "unit": "m"},
                {"id": "l_dyn", "label": T("Dynamometer's arm from the pivot"), "unit": "m"},
                {"id": "m_load", "label": T("The load"), "unit": T("g")}]
        xp = kit.PIVOTS[self.pivot]
        h = {"title": T("The lever: the pivot {where}, {m} g at {a} m", where=PIVOT_TEXT[self.pivot],
                        m=f"{1e3 * self.m:g}", a=f"{self.arm:g}"),
             "text": T("3B Scientific's lever arm (1 m, 0.458 kg, 21 holes 50 mm apart) turns on a ball bearing fixed in "
                       "its middle hole or in its last one. A load of 50 g weights hangs from a hole; the school "
                       "dynamometer 5 N, hooked into the arm's right end, holds the arm level. The engine computes the "
                       "moments of the load, of the arm's own weight and of the pull about the pivot, and the band of "
                       "pulls the bearing's friction holds: the pull read is the one that lifts the arm slowly to "
                       "level, as the dynamometer shows it held at its angle."),
             "bench": {"kind": "lever", "pivot": self.pivot, "pivot_x": xp, "holes": list(kit.HOLES),
                       "arm": self.arm, "load_kg": self.m, "n_weights": int(round(self.m / kit.WEIGHT)),
                       "l": kit.DYN_HOLE - xp, "lever": dict(kit.LEVER), "dyn": _dyn_data(self.dyn),
                       "phis": list(self.phis), "tau0": kit.TAU0[0]},
             "measurables": meas, "units": {"t": T("s")}, "actions": [],
             "approximations": [
                 T("the arm rigid, its centre of mass at its middle hole on the holes' line (the balance weight set "
                   "with the pivot in the middle, as 3B's sheet asks); the weights hang at the holes' centres"),
                 T("the ball bearing as a starting torque τ₀ = 2 mN·m independent of the load (3B prints none: "
                   "assumed after LD's ball-bearing lever 342 60, «approx. 0.2 N/cm»; band 0–5 mN·m), so the pulls "
                   "that hold the arm level are a band"),
                 T("the dynamometer: FIPI's school 5 N (division 0.1 N, ±0.05 N), zeroed hanging, its scale's length "
                   "and its moving parts' mass assumed (100 mm, 6 g and a 2 g spring); held at the angle φ its own "
                   "parts weigh on its spring by w·cos φ"),
                 T("g = 9.806 65 m/s² (standard); the dynamometer's pull at a fixed angle in the room")]}
        return h, {}

    def _send(self, phi, t):
        s = self.st[phi]
        g = kit.G
        self._check("balance", T("pull without friction against the moments' closed form"), s["balance"], s["cf"],
                    "N", T("the engine's balance of the moments about the pivot (the load, the arm's own weight and "
                           "the pull at {phi:.0f}° from the vertical) against (W·a + M·g·d)/(l·cos φ)", phi=phi),
                    TOL_CF, t=t)
        half = 0.5 * (s["hi"] - s["lo"])
        self._check("band", T("half the band against τ₀/(l·cos φ)"), half, s["cf_band"], "N",
                    T("the bearing's starting torque τ₀ = {t:.3g} N·m holds the arm over a band of pulls {lo:.4f} … "
                      "{hi:.4f} N; with a load-independent torque its half-width is τ₀/(l·cos φ)", t=kit.TAU0[0],
                      lo=s["lo"], hi=s["hi"]), 1e-7, t=t)
        w = self.dyn.w
        self._check("reading", T("the dynamometer held at its angle"), s["offset"], w * (math.cos(math.radians(phi))
                                                                                     - 1.0), "N",
                    T("zeroed hanging, held at φ = {phi:.0f}° its own parts (w = {w:.4f} N, assumed masses) load its "
                      "spring by w·cos φ: it shows the pull plus w·(cos φ − 1)", phi=phi, w=w), TOL_CF, t=t)
        lo_b = kit.lever_pull(self.pivot, self.arm, self.m, phi, kit.TAU0[1])
        hi_b = kit.lever_pull(self.pivot, self.arm, self.m, phi, kit.TAU0[2])
        self._check("tau0", T("the bearing's friction: a band"), s["hi"], None, "N",
                    T("with τ₀ between {a:.3g} and {b:.3g} N·m (assumed) the pull that lifts the arm to level lies "
                      "between {f0:.4f} and {f1:.4f} N: {d:.2f} of a division at most", a=kit.TAU0[1],
                      b=kit.TAU0[2], f0=lo_b["hi"], f1=hi_b["hi"],
                      d=(hi_b["hi"] - lo_b["hi"]) / self.dyn.division), None, info=True, t=t)
        if self.pivot == "end":
            self._check("bar", T("the arm's own weight"), s["moment_bar"], LEVER_SHEET_N * 0.5, T("N·m"),
                        T("the arm's weight, {W:.3f} N (3B's sheet: «0.458 kg corresponds to 4.49 N»), acts at its "
                          "middle, 0.5 m from the pivot: without it W·a/l = {n:.3f} N, not {f:.3f} N",
                          W=kit.LEVER["mass"] * g, n=s["naive"], f=s["hi"]), 3e-3, t=t)

    def advance(self, t_target):
        phi = min(self.phis, key=lambda x: abs(x - t_target)) if self.steps else self.phis[0]
        self.t = float(t_target)
        if phi != self.shown_phi:
            self.shown_phi = phi
            self._send(phi, phi if self.steps else 0.0)

    def after_header(self):
        self.advance(self.phis[0] if self.steps else 0.0)

    def frame(self):
        phi = self.shown_phi if self.shown_phi is not None else self.phis[0]
        s = self.st[phi]
        l = s["l"]
        meas = {"F": _r(s["ind"], 8), "F_div": _r(s["shown"], 8), "F_err": self.dyn.error + 0.5 * self.dyn.division,
                "F_pull": s["hi"], "F_cf": s["cf"], "F_lo": s["lo"], "F_hi": s["hi"],
                "F_naive": s["naive"], "M_load": s["moment_load"], "M_bar": s["moment_bar"],
                "M_F": _r(s["shown"] * l, 8), "phi": phi, "arm": self.arm, "l_dyn": l, "m_load": 1e3 * self.m}
        return {"meas": meas, "phi": phi,
                "bodies": {"Lv": {"theta": 0.0}, "D": {"F": _r(s["ind"], 8),
                                                         "axis_rad": math.pi / 2 - math.radians(phi)}}}, {}


PIVOT_TEXT = {"centre": T("in the middle hole"), "end": T("in the last hole")}
#: 3B's sheet: «0.458 kg corresponds to 4.49 N»
LEVER_SHEET_N = 4.49


# ======================================================================================================================
# the pulleys
# ======================================================================================================================
MACHINE_TEXT = {"fixed": T("a fixed pulley"), "movable": T("a movable pulley"), "tackle": T("a 2 + 2 block and tackle")}


class PulleyWorld(_Base):
    """A load lifted slowly through a pulley system and the dynamometer (module docstring). Static at the rise
    ``EXPLORE_RISE``, or with ``positions`` "lift" an axis over the load's rise (``LAB_RISE``)."""

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        p = self.params = dict(params)
        self.machine = p["machine"]
        self.m = float(p["load_g"]) * 1e-3
        self.mp = float(p["pulley_g"]) * 1e-3
        self.zero = p.get("zero", "used")
        self.steps = p.get("positions", "one") == "lift"
        self.hs = list(LAB_RISE) if self.steps else [EXPLORE_RISE]
        try:
            self.tk = kit.tackle(self.machine, self.mp)
            self.pl = self.tk.pull(self.m)
            self.band = self.tk.band(self.m)
        except ValueError as e:
            raise _refuse(e, T("take a smaller load")) from None
        self.tilt = kit.PULL_TILT[self.machine]
        self.dyn = kit.dynamometer(kit.DYN_PULLEY, self.zero)
        F = self.pl["F"]
        r = self.dyn.read(F, self.tilt)
        if "overload" in r.flags:
            raise PointRefused(T("the dynamometer would have to pull {F:.2f} N, beyond its range of {r:g} N",
                                 F=F, r=self.dyn.range), T("take a smaller load"))
        self.ind, self.shown = self.dyn.indicated(F, self.tilt), r.shown
        self.n = self.tk.n
        self.W = self.m * kit.G
        self.Wb = (sum(s.mass for s in self.tk.moving) + self.tk.block_mass) * kit.G
        self.shown_h = None

    def axis_values(self):
        return list(self.hs)

    def engine_modules(self):
        return ["core.mechanics.rigid", "theories.models.instruments_mechanical"]

    def header(self):
        meas = [{"id": "F", "label": T("Dynamometer"), "unit": "N"},
                {"id": "F_div", "label": T("Dynamometer, read to its division, with its error"), "unit": "N",
                 "sigma": "F_err"},
                {"id": "F_err", "label": T("Dynamometer's error"), "unit": "N"},
                {"id": "F_pull", "label": T("The rope's pull on the hook"), "unit": "N", "ref": "F_ideal",
                 "ref_label": T("W/n")},
                {"id": "F_ideal", "label": T("W/n: no friction, massless pulleys"), "unit": "N"},
                {"id": "F_massless", "label": T("(W + W_movable)/n: no friction"), "unit": "N"},
                {"id": "hold_lo", "label": T("The holding band's lower end (the load sinks below it)"), "unit": "N"},
                {"id": "hold_hi", "label": T("The holding band's upper end (the load rises above it)"), "unit": "N"},
                {"id": "eta", "label": T("Efficiency W·h/(F·s)"), "unit": "%"},
                {"id": "lost_block", "label": T("Hand's work that lifts the movable pulleys"), "unit": "%"},
                {"id": "lost_axle", "label": T("Hand's work lost in the axles"), "unit": "%"},
                {"id": "h", "label": T("Load's rise"), "unit": "m"},
                {"id": "s", "label": T("Hand's travel"), "unit": "m"},
                {"id": "W", "label": T("Load's weight"), "unit": "N"},
                {"id": "A_load", "label": T("Useful work W·h"), "unit": "J"},
                {"id": "A_hand", "label": T("Hand's work F·s"), "unit": "J"},
                {"id": "m_load", "label": T("The load"), "unit": T("g")}]
        h = {"title": T("Pulleys: {what}, {m} g", what=MACHINE_TEXT[self.machine], m=f"{1e3 * self.m:g}"),
             "text": T("LD's pulleys 340 911 (50 mm, a friction bearing on a 4 mm pin) lift a load slowly: a fixed "
                       "pulley, a movable one, or two movable and two fixed in a 2 + 2 block and tackle. The hand "
                       "pulls the rope's end through the school dynamometer 5 N. The engine computes every rope "
                       "segment's tension from the pulleys' own weight and their axles' friction, the band of pulls "
                       "that hold the load, and the energy: the hand's work, the work that lifts the load, the work "
                       "that lifts the movable pulleys and the heat in the axles."),
             "bench": {"kind": "pulleys", "machine": self.machine, "load_kg": self.m, "pulley_kg": self.mp,
                       "n": self.n, "radius": kit.PULLEY["radius"], "zero": self.zero, "tilt": self.tilt,
                       "sheave_kg": self.tk.moving[0].mass if self.tk.moving else self.tk.fixed[0].mass,
                       "frame_kg": self.tk.block_mass,
                       "dyn": _dyn_data(self.dyn), "hs": list(self.hs), "tensions": [float(x) for x in self.pl["tensions"]]},
             "measurables": meas, "units": {"t": T("s")}, "actions": [],
             "approximations": [
                 T("the pulleys' masses and their axles: LD prints neither; each pulley 20 or 50 g with its share of "
                   "the bridge and the hook, of it the turning sheave 10 g (assumed, band 5–20 g) and the rest the "
                   "frame: a movable block's frame hangs on the sheave's axle with the load, a fixed pulley's from the "
                   "stand; the 4 mm plug pin taken as the journal (radius 2 mm), plastic on steel μ = 0.3 (band "
                   "0.2–0.4), a line contact (rigid.Pivot)"),
                 T("the rope inextensible, massless and perfectly flexible, not slipping; every segment vertical; the "
                   "load lifted so slowly that nothing accelerates"),
                 T("the 2 + 2 block and tackle of four 340 911 (LD's set 342 23 has two 50 mm and two 100 mm "
                   "pulleys); LD's max. load 5 N"),
                 T("the dynamometer: FIPI's school 5 N, its scale's length and moving parts assumed (100 mm, 6 g and "
                   "a 2 g spring); pulled down over a fixed pulley it hangs hook upwards")]}
        return h, {}

    def _send(self, hgt, t):
        led = self.tk.lift_ledger(self.m, hgt)
        self._check("ledger", T("energy: the hand's work against the useful work, the pulleys' lift and the heat"),
                    led["hand"], led["useful"] + led["block"] + sum(led["heat"]), "J",
                    T("n·F·h = W·h + W_movable·h + Σ τ_f·(j + 1)·h/R: the force balance of every sheave and the "
                      "energy agree (rigid.Tackle.lift_ledger)"), TOL_LEDGER, t=t)
        tk0 = kit.tackle(self.machine, self.mp, 0.0)
        F0 = tk0.pull(self.m)["F"]
        cf = (self.W + self.Wb) / self.n
        self._check("frictionless", T("without the axles' friction: (W + W_movable)/n"), F0, cf, "N",
                    T("the same pulleys with frictionless axles against the closed form (W + W_movable)/n, n = {n} "
                      "rope segments", n=self.n), TOL_CF, t=t)
        off = self.dyn.offset(self.tilt)
        cf_off = 0.0 if self.zero == "used" else self.dyn.w * (math.cos(math.radians(self.tilt)) - 1.0)
        self._check("reading", T("the dynamometer's zero against the way it is held"), off, cf_off, "N",
                    T("{z}, held hook {how}: it shows the pull plus w·(cos ψ − cos ψ₀), w = {w:.4f} N (assumed "
                      "masses)", z=ZERO_TEXT[self.zero], how=T("upwards") if self.tilt > 90 else T("downwards"),
                      w=self.dyn.w), 1e-12, ok=abs(off - cf_off) <= 1e-12, t=t)
        mus = [kit.tackle(self.machine, self.mp, mu).pull(self.m)["F"] for mu in kit.PULLEY["mu"][1:]]
        self._check("axle", T("the axles' friction: a band"), self.pl["F"], None, "N",
                    T("with the axles' μ between {a:.1f} and {b:.1f} (assumed) the pull lies between {f0:.4f} and "
                      "{f1:.4f} N", a=kit.PULLEY["mu"][1], b=kit.PULLEY["mu"][2], f0=mus[0], f1=mus[1]), None,
                    info=True, t=t)
        shs = [kit.tackle(self.machine, self.mp, kit.PULLEY["mu"][0], m).pull(self.m)["F"] for m in kit.SHEAVE[1:]]
        sh0, sh1 = (min(m, self.mp) for m in kit.SHEAVE[1:])
        self._check("sheave", T("the sheave's share of the pulley's mass: a band"), self.pl["F"], None, "N",
                    T("of each pulley's {m:.0f} g the turning sheave is taken as {s:.0f} g, the rest its frame; with "
                      "the sheave between {a:.0f} and {b:.0f} g (assumed) the pull lies between {f0:.4f} and {f1:.4f} N",
                      m=1e3 * self.mp, s=1e3 * kit.split(self.mp)[0], a=1e3 * sh0, b=1e3 * sh1, f0=shs[0],
                      f1=shs[1]), None, info=True, t=t)

    def advance(self, t_target):
        hgt = min(self.hs, key=lambda x: abs(x - t_target)) if self.steps else self.hs[0]
        self.t = float(t_target)
        if hgt != self.shown_h:
            self.shown_h = hgt
            self._send(hgt, hgt if self.steps else 0.0)

    def after_header(self):
        self.advance(self.hs[0] if self.steps else 0.0)

    def frame(self):
        hgt = self.shown_h if self.shown_h is not None else self.hs[0]
        led = self.tk.lift_ledger(self.m, hgt)
        F = self.pl["F"]
        s = self.n * hgt
        meas = {"F": _r(self.ind, 8), "F_div": _r(self.shown, 8), "F_err": self.dyn.error + 0.5 * self.dyn.division,
                "F_pull": F, "F_ideal": self.pl["ideal"], "F_massless": (self.W + self.Wb) / self.n,
                "hold_lo": self.band["lower"], "hold_hi": self.band["upper"], "eta": 100.0 * led["efficiency"],
                "lost_block": 100.0 * led["block"] / led["hand"], "lost_axle": 100.0 * sum(led["heat"]) / led["hand"],
                "h": hgt, "s": s, "W": self.W, "A_load": led["useful"], "A_hand": led["hand"],
                "m_load": 1e3 * self.m}
        # the drawing: the load (and the movable block) rises by h, the dynamometer's handle moves by s along the pull
        hand = [0.0, -s] if self.tilt > 90 else [0.0, s]
        bodies = {"D": {"F": _r(self.ind, 8), "d": hand}}   # the pointer stands on the reading (meas F)
        if self.machine == "fixed":
            bodies["W"] = {"d": [0.0, hgt]}
        else:
            bodies["Mv"] = {"d": [0.0, hgt]}
        return {"meas": meas, "h": hgt, "bodies": bodies}, {}


# ======================================================================================================================
# the incline
# ======================================================================================================================
SURFACE_TEXT = {"wood": T("wood on wood"), "felt": T("wood on felt")}


class InclineWorld(_Base):
    """The block dragged up the board through the dynamometer at a constant speed, in time (module docstring)."""
    default_speed = 1.0
    speed_range = (0.05, 4.0)

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        p = self.params = dict(params)
        self.angle = float(p["angle_deg"])
        self.surface = p["surface"]
        self.load = float(p["block_load_g"]) * 1e-3
        self.zero = p.get("zero", "used")
        self.V = float(p.get("speed_cm_s", 5.0)) * 1e-2
        self.t_end = float(p.get("t_end", kit.T_END))
        self.inc = RB.Incline(self.angle, g=kit.G)
        self.block = kit.block(self.surface, self.load)
        self.dyn = kit.dynamometer(kit.DYN_INCLINE, self.zero)
        # the start (review R-W08 F-4): the spring's extension at t = 0 is the least that holds the block at rest
        # (Incline.drag's default: μ_s·N short of the weights along the board, the dynamometer's moving parts with it),
        # but at least what carries the dynamometer's own moving parts along the board: a thread cannot push, so where
        # the block holds by itself (μ_s ≥ tan α) the hook slides down until the spring holds it, the thread just taut
        # (elsewhere the default is more than that, and the engine's own default is kept bit for bit)
        self.holds_itself = self.block.friction.mu_s * self.inc.cos >= self.inc.sin
        self.u0 = self.dyn.w * self.inc.sin / self.dyn.k if self.holds_itself else None
        try:
            self.sl = self.dyn.drag(self.inc, self.block, self.V, self.t_end, rtol=RTOL_DRAG, extension0=self.u0)
        except ValueError as e:
            raise _refuse(e) from None
        if self.sl.events and self.sl.events[-1][0] == "lift":
            raise PointRefused(T("the pull would lift the block off the board"), None)
        n = int(math.floor(self.t_end * RATE)) + 1
        self.ts = np.arange(n) / RATE
        self.ind = self.dyn.trace(self.sl, self.ts)
        self.ptr = np.clip(self.ind, 0.0, self.dyn.range)      # the pointer: on its stops below zero and beyond range
        if np.any(self.ind > self.dyn.range):
            raise PointRefused(T("the dynamometer would have to pull {F:.2f} N, beyond its range of {r:g} N",
                                 F=float(self.ind.max()), r=self.dyn.range), T("take a smaller load"))
        self.slips = [t for k, t in self.sl.events if k == "slip"]
        if not self.slips:
            raise PointRefused(T("the block does not start within the run"), None)
        self.t_slip = self.slips[0]
        sl = self.sl
        self.cyc = RB.stick_slip_cycle(sl.M, sl.k, self.V, sl.N, sl.mu_s, sl.mu_k, sl.Wt) if sl.mu_s > sl.mu_k else None
        psi0 = self.dyn.tilt_of(sl) if self.dyn.zero_tilt is None else self.dyn.zero_tilt
        self.zero_off = self.dyn.w * math.cos(math.radians(psi0)) + self.dyn.zero_offset
        # the jump's peak: the highest indication over the first slip (the engine's dense solution, finely sampled)
        sticks = [t for k, t in sl.events if k in ("stick", "turn")]
        t1 = sticks[0] if sticks else min(self.t_end, self.t_slip + 1.0)
        tt = np.linspace(self.t_slip, t1, 2001)
        tr = self.dyn.trace(sl, tt)
        j = int(np.argmax(tr))
        a, b = float(tt[max(j - 1, 0)]), float(tt[min(j + 1, tt.size - 1)])
        if b > a:   # the peak refined on the engine's dense solution
            r = optimize.minimize_scalar(lambda q: -float(self.dyn.trace(sl, [q])[0]), bounds=(a, b), method="bounded",
                                         options={"xatol": 1e-13})
            j_t, j_f = float(r.x), -float(r.fun)
            if j_f < float(tr[j]):
                j_t, j_f = float(tt[j]), float(tr[j])
        else:
            j_t, j_f = float(tt[j]), float(tr[j])
        self.t_peak, self.F_peak = j_t, j_f
        self.F_start = float(self.dyn.trace(sl, [self.t_slip])[0])
        self.W = (kit.BLOCK["mass"] + self.load) * kit.G
        self.H_end = kit.BOARD["length"] * self.inc.sin + kit.BOARD["thick"] * self.inc.cos
        self.sent = 0
        self.started = False
        self.n_sent_slip = 0
        self.ended = False

    def engine_modules(self):
        return ["core.mechanics.rigid", "core.data_friction", "theories.models.instruments_mechanical",
                "core.mechanics.oscillators"]

    def header(self):
        meas = [{"id": "F", "label": T("Dynamometer"), "unit": "N"},
                {"id": "F_max", "label": T("Dynamometer: the highest so far (the jerk at the start)"), "unit": "N"},
                {"id": "F_mid", "label": T("Dynamometer: the middle of its swing over the last second"), "unit": "N"},
                {"id": "F_start", "label": T("Dynamometer as the block starts"), "unit": "N", "ref": "F_start_cf",
                 "ref_label": T("μ_s·N + W·sin α (the static closed form)")},
                {"id": "F_start_cf", "label": T("μ_s·N + W·sin α (the static closed form)"), "unit": "N"},
                {"id": "F_peak", "label": T("Dynamometer's peak in the start's jerk"), "unit": "N"},
                {"id": "F_mean", "label": T("Dynamometer's mean over whole cycles"), "unit": "N", "ref": "F_mean_cf",
                 "ref_label": T("μ_k·N + W·sin α")},
                {"id": "F_mean_cf", "label": T("μ_k·N + W·sin α"), "unit": "N"},
                {"id": "F_mean_zh", "label": T("μ_k·N + W·sin α − w·(1 − sin α): what a dynamometer zeroed hanging "
                                               "reads, held along the board"), "unit": "N"},
                {"id": "eta", "label": T("Efficiency by the mean reading"), "unit": "%", "ref": "eta_cf",
                 "ref_label": T("sin α/(sin α + μ_k·cos α)")},
                {"id": "eta_cf", "label": T("sin α/(sin α + μ_k·cos α)"), "unit": "%"},
                {"id": "eta_start", "label": T("Efficiency by the start's reading"), "unit": "%"},
                {"id": "s", "label": T("Block's travel along the board"), "unit": "m"},
                {"id": "h", "label": T("Block's rise"), "unit": "m"},
                {"id": "v", "label": T("Block's speed"), "unit": T("m/s")},
                {"id": "W", "label": T("Block's weight"), "unit": "N"},
                {"id": "L", "label": T("Board's length"), "unit": "m"},
                {"id": "H_end", "label": T("Board's upper end above the table"), "unit": "m"},
                {"id": "alpha", "label": T("Board's angle"), "unit": "°"}]
        fr = self.block.friction
        h = {"title": T("The incline: {a}°, {surf}, {m} g", a=f"{self.angle:g}", surf=SURFACE_TEXT[self.surface],
                        m=f"{1e3 * (kit.BLOCK['mass'] + self.load):.0f}"),
             "text": T("PASCO's wooden block (110 g, with loads of 100 g on it) lies on a 1 m board at an angle; a hand "
                       "drags it up the board at 5 cm/s through the school dynamometer 4 N held along the board. The "
                       "engine computes the block's motion with Coulomb's friction, static and kinetic, and the "
                       "dynamometer's own spring and moving parts: the block holds until the spring's pull reaches "
                       "the static friction's limit, then jumps, slows, sticks and slips again (stick–slip); the "
                       "pointer shows the spring's pull as the dynamometer was zeroed."),
             "bench": {"kind": "incline", "angle": self.angle, "surface": self.surface, "load_kg": self.load,
                       "block": dict(kit.BLOCK), "board": dict(kit.BOARD), "s0": kit.S0, "V": self.V,
                       "t_end": self.t_end, "zero": self.zero, "dyn": _dyn_data(self.dyn), "mu_s": fr.mu_s,
                       "mu_k": fr.mu_k, "n_loads": int(round(self.load / kit.LOAD)), "sample_dt": 1.0 / RATE,
                       "plot_max": float(self.ptr.max()),
                       "travel": [kit.S0, kit.S0 + self.V * self.t_end]},
             "measurables": meas, "units": {"t": T("s")}, "actions": [],
             "approximations": [
                 T("Coulomb friction with one μ_s and one μ_k: {surf} {s:.2f} / {k:.2f}, one class's measurement (no "
                   "method or spread printed); every value read for wood spreads over μ_s 0.25–0.62, μ_k 0.17–0.48, "
                   "and felt's band is assumed (μ_s 0.26–0.64, μ_k 0.22–0.62); μ_k independent of the speed and μ_s "
                   "of the time at rest (the stick–slip's period and swing depend on them, its start and its mean do "
                   "not)", surf=SURFACE_TEXT[self.surface], s=fr.mu_s, k=fr.mu_k),
                 T("the dynamometer: FIPI's school 4 N (division 0.1 N, ±0.05 N), its scale 100 mm long (k = 40 N/m; "
                   "band 60–120 mm), its moving parts 6 g and its spring 2 g (assumed): their inertia rides with the "
                   "block, their weight loads the spring along the board; its housing's friction not modelled"),
                 T("the hand moves the dynamometer at exactly 5 cm/s along the board from t = 0 (an assumption: "
                   "2–10 cm/s); the thread inextensible; the block does not tip; the board 1.0 m long and 20 mm "
                   "thick (assumed), the felt a strip on it"),
                 T("g = 9.806 65 m/s² (standard)")]}
        return h, {}

    # --- readings ----------------------------------------------------------------------------------------------------
    def _mean_whole(self, t):
        """The mean indication over the whole cycles since the second slip, up to t (None before two cycles)."""
        s = [x for x in self.slips[1:] if x <= t + 1e-12]
        if len(s) < 3:
            return None
        return float(self.sl.mean_force(s[0], s[-1]) - self.zero_off)

    def _mid(self, t):
        a = int(np.searchsorted(self.ts, t - MID_WINDOW - 1e-12))
        b = int(np.searchsorted(self.ts, t + 1e-12, side="right"))
        if b - a < 2:
            return None
        seg = self.ptr[a:b]
        return 0.5 * (float(seg.max()) + float(seg.min()))

    def _checks(self, t):
        sl, cyc = self.sl, self.cyc
        tilt = self.dyn.tilt_of(sl)
        off = self.dyn.offset(tilt)
        cf_off = 0.0 if self.zero == "used" else self.dyn.w * (self.inc.sin - 1.0)
        self._check("reading", T("the dynamometer's zero against the way it is held"), off, cf_off, "N",
                    T("{z}, held along the board at {a:.0f}°: it shows the spring's pull less its moving parts' weight "
                      "along the board plus w·(sin α − cos ψ₀) = {d:.4f} N, w = {w:.4f} N (assumed masses)",
                      z=ZERO_TEXT[self.zero], a=self.angle, d=cf_off, w=self.dyn.w), 1e-12,
                    ok=abs(off - cf_off) <= 1e-12, t=t)
        F_cf = sl.Wt + sl.mu_s * sl.N
        self._check("start", T("the pull at the start against μ_s·N + W_t"), self.F_start + self.zero_off, F_cf, "N",
                    T("the spring's pull when the block starts, from the engine's run, against the static limit "
                      "μ_s·N + W_t (W_t the weight's share along the board, with the dynamometer's moving parts)"),
                    TOL_CF, t=t)
        if cyc is not None and cyc["taut"] and len(self.slips) >= 4:
            per = float(np.mean(np.diff(self.slips[1:])))
            self._check("period", T("the stick–slip period against its closed form"), per, cyc["period"], "s",
                        T("the mean time between the slips after the first, against (π + 2·atan(V/(ωΔ)))/ω + 2Δ/V, "
                          "ω = √(k/M), Δ = (μ_s − μ_k)·N/k"), TOL_CYCLE, t=t)
            self._check("peak", T("the start's peak against k·(A − Δ) above the start"), self.F_peak - self.F_start,
                        cyc["F_peak"] - cyc["F_start"], "N",
                        T("the pull's peak in the first slip lies k·(A − Δ) = {d:.4f} N above its value at the start, "
                          "A = √(Δ² + V²/ω²): the hand stretches the spring while the block gets going",
                          d=cyc["F_peak"] - cyc["F_start"]), 1e-8, t=t)
            m = self._mean_whole(self.t_end)
            if m is not None:
                self._check("mean", T("the mean pull over whole cycles against μ_k·N + W_t"), m + self.zero_off,
                            cyc["F_mean"], "N",
                            T("over whole stick–slip cycles the hand's mean pull is exactly W_t + μ_k·N"), TOL_CYCLE,
                            t=t)
        elif cyc is not None:
            self._check("slack", T("the thread goes slack in the slip"), cyc["F_trough"], None, "N",
                        T("the slip's harmonic trough W_t + μ_k·N − k·A = {f:.4f} N is below zero: the thread goes "
                          "slack, and the closed form of the cycle does not hold (the run follows it)",
                          f=cyc["F_trough"]), None, info=True, t=t)
        led = sl.ledger(self.t_end)
        self._check("ledger", T("energy: the hand's work against the spring, the motion, the lift and the heat"),
                    led["hand"], led["spring"] + led["kinetic"] + led["potential"] + led["heat"], "J",
                    T("the hand's work ∫k·u·V dt against the spring's energy, the kinetic and potential energy and the "
                      "friction's heat μ_k·N·∫|v| dt along the run"), 1e-8, t=t)
        fs = [RB.stick_slip_cycle(sl.M, sl.k, v, sl.N, sl.mu_s, sl.mu_k, sl.Wt)["F_peak"] -
              RB.stick_slip_cycle(sl.M, sl.k, v, sl.N, sl.mu_s, sl.mu_k, sl.Wt)["F_start"] for v in kit.SPEED[1:]] \
            if sl.mu_s > sl.mu_k else [0.0, 0.0]
        self._check("speed", T("the hand's speed: a band"), self.F_peak - self.F_start, None, "N",
                    T("the start's peak lies {d:.3f} N above the start's reading at 5 cm/s; at 2 and 10 cm/s "
                      "(assumed band) {a:.3f} and {b:.3f} N; the start's reading and the mean do not depend on it",
                      d=self.F_peak - self.F_start, a=fs[0], b=fs[1]), None, info=True, t=t)
        lo, hi = (kit.friction(self.surface, w) for w in ("low", "high"))
        etas = [100 * self.inc.sin / (self.inc.sin + f.mu_k * self.inc.cos) for f in (hi, lo)]
        self._check("friction", T("the friction coefficients: a band"), self.block.friction.mu_k, None, "",
                    T("{surf}: μ_s {s:.2f}, μ_k {k:.2f} (one class's measurement); over the band μ_k {k0:.2f}–{k1:.2f} "
                      "({why}) the efficiency at {a:.0f}° would be {e0:.1f}–{e1:.1f} %",
                      surf=SURFACE_TEXT[self.surface], s=self.block.friction.mu_s, k=self.block.friction.mu_k,
                      k0=lo.mu_k, k1=hi.mu_k, a=self.angle, e0=etas[0], e1=etas[1],
                      why=T("every value read") if self.surface == "wood" else T("assumed")), None, info=True, t=t)

    def _samples(self, t_target):
        """The pointer's samples up to t_target not sent yet, sent with every step (the plot reaches the moment)."""
        m = int(np.searchsorted(self.ts, t_target + 1e-9, side="right"))
        if m <= self.sent:
            return
        s = np.column_stack([self.ts[self.sent:m], self.ptr[self.sent:m]]).astype(np.float64)
        self.emit({"type": "trace", "t": float(self.ts[m - 1]), "i0": self.sent, "n": m - self.sent}, {"s": s})
        self.sent = m

    def advance(self, t_target):
        asked = float(t_target)
        tt = min(asked, self.t_end)
        if not self.started:
            self.started = True
            v, F, i = 100 * self.V, float(self.ptr[0]), float(self.ind[0])
            stop = i < -1e-12          # zeroed hanging, the indication below zero: the pointer on its stop
            if not self.holds_itself and not stop:
                text = T("the hand starts pulling at {v:.0f} cm/s; the dynamometer reads {F:.2f} N (the spring holds "
                         "the block)", v=v, F=F)
            elif not self.holds_itself:
                text = T("the hand starts pulling at {v:.0f} cm/s; the spring holds the block, but zeroed hanging the "
                         "pointer rests on its stop at {F:.2f} N (it would show {i:.3f} N)", v=v, F=F, i=i)
            elif not stop:
                text = T("the hand starts pulling at {v:.0f} cm/s; the block holds by itself, the thread just taut: "
                         "the spring carries only the dynamometer's own moving parts, and it reads {F:.2f} N", v=v, F=F)
            else:
                text = T("the hand starts pulling at {v:.0f} cm/s; the block holds by itself, the thread just taut: "
                         "zeroed hanging, the pointer rests on its stop at {F:.2f} N (it would show {i:.3f} N)", v=v,
                         F=F, i=i)
            self.emit({"type": "event", "kind": "pull", "t": 0.0, "text": _shown(text), "data": {}})
        while self.n_sent_slip < len(self.slips) and self.slips[self.n_sent_slip] <= tt + 1e-12:
            ts = self.slips[self.n_sent_slip]
            if self.n_sent_slip == 0:
                self.emit({"type": "event", "kind": "start", "t": ts,
                           "text": _shown(T("the block starts at {t:.3f} s: the dynamometer reads {F:.3f} N, and "
                                            "{d:.3f} N more at {tp:.3f} s as it jerks forward", t=ts, F=self.F_start,
                                            d=self.F_peak - self.F_start, tp=self.t_peak)),
                           "data": {"F": self.F_start, "F_peak": self.F_peak}})
            self.n_sent_slip += 1
        self._samples(tt)
        if not self.ended and tt >= self.t_end * (1 - 1e-12):
            self.ended = True
            self._samples(self.t_end)
            self._checks(self.t_end)
            self.emit({"type": "event", "kind": "stop", "t": self.t_end,
                       "text": _shown(T("the hand stops after {t:.0f} s: the block has moved {s:.3f} m",
                                        t=self.t_end, s=float(self.sl.at(self.t_end)[0]))), "data": {}})
        self.t = max(self.t, asked)

    def next_event_time(self):
        nxt = [self.slips[self.n_sent_slip]] if self.n_sent_slip < len(self.slips) else []
        if not self.ended:
            nxt.append(self.t_end)
        nxt = [x for x in nxt if x > self.t]
        return min(nxt) if nxt else None

    def max_step(self):
        return 0.05

    def frame(self):
        t = min(self.t, self.t_end)
        x, v = (float(q) for q in self.sl.at(t)[:2])
        ind = float(self.dyn.trace(self.sl, [t])[0])
        ptr = min(max(ind, 0.0), self.dyn.range)
        k = int(np.searchsorted(self.ts, t + 1e-12, side="right"))
        fmax = float(self.ptr[:max(k, 1)].max())
        started = t >= self.t_slip - 1e-12
        mean = self._mean_whole(t)
        sa, ca = self.inc.sin, self.inc.cos
        Wb = self.W
        meas = {"F": _r(ptr, 8), "F_max": _r(fmax, 8), "F_mid": _r(self._mid(t), 8),
                "F_start": _r(self.F_start, 8) if started else None,
                "F_start_cf": _r(Wb * sa + self.sl.mu_s * self.sl.N, 8),
                "F_peak": _r(self.F_peak, 8) if t >= self.t_peak - 1e-12 else None,
                "F_mean": _r(mean, 8),
                "F_mean_cf": _r(Wb * sa + self.sl.mu_k * self.sl.N, 8),
                "F_mean_zh": _r(Wb * sa + self.sl.mu_k * self.sl.N - self.dyn.w * (1.0 - sa), 8),
                "eta": _r(100.0 * Wb * sa / mean, 7) if mean and mean > 0 else None,
                "eta_cf": _r(100.0 * sa / (sa + self.block.friction.mu_k * ca), 7) if sa > 0 else None,
                "eta_start": _r(100.0 * Wb * sa / self.F_start, 7) if started and self.F_start > 0 else None,
                "s": _r(x, 8), "h": _r(x * sa, 8), "v": _r(v, 6), "W": self.W, "L": kit.BOARD["length"],
                "H_end": self.H_end, "alpha": self.angle}
        return {"meas": meas, "bodies": {"B": {"s": _r(kit.S0 + x, 8), "v": _r(v, 6)}, "D": {"F": _r(ind, 8)}}}, {}
