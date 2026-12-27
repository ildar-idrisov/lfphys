# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S29's iron: ``CoreBench`` — what an electromagnet pulls while its current goes up, down and backwards, an axis screen (Explore
«Electromagnet»); ``LetsGoBench`` — the yoke that stays when the current is off, in time (Watch); ``CoilMagnetBench`` — a coil over
a magnet on a balance, an axis screen over the current (Lab work part 5)."""

from __future__ import annotations

import math

from lfphys.i18n import T
from lfphys.theories.models import iron_core as ic
from lfviz.errors import Refusal

from .b_magnets import GRADE, STATES, jumped, weigh
from .base import Bench, fixed, r_
from .engine import core as C
from .engine import kit as K

MT, NEWTON = T("mT"), T("N")
ENGINE = ["theories.models.iron_core", "core.em.magnetostatics"]
CORE_NAMES = {"g0": T("the U-core and its yoke, in contact"), "g0.1": T("a sheet of paper between them, 0.1 mm"),
              "g0.5": T("a card between them, 0.5 mm"), "g1": T("1 mm of card"), "g2": T("2 mm of card"), "g5": T("5 mm of card"),
              "bar": T("the coil with a straight iron bar in it"), "air": T("the coil alone")}
GAP = {"g0": 0.0, "g0.1": 0.1, "g0.5": 0.5, "g1": 1.0, "g2": 2.0, "g5": 5.0}
SETUP_NAMES = {"n42": T("the N42 cylinder fastened, centres 60 mm apart"), "lower": T("the same, the coil 1 mm lower"),
               "higher": T("the same, the coil 10 mm higher"), "loose": T("the cylinder only stood on the block"),
               "alnico": T("the AlNiCo bar instead, fastened"),
               "iron30": T("an iron bar left in the coil, its end 30 mm above the magnet"),
               "iron20": T("the iron bar's end 20 mm above the magnet"), "iron10": T("the iron bar's end 10 mm above the magnet")}
COIL_NAMES = {"562_13": T("250 turns, up to 5 A"), "562_14": T("500 turns, up to 2.5 A"), "562_15": T("1000 turns, up to 1.25 A")}
POLE_NAMES = {"n": T("north"), "s": T("south")}
IRON = T("the iron: LD's own hysteresis loop of its core, carried on beyond its end at 0.99 T by the fitted model; laminated, slow "
         "currents")
JOINT = T("at contact the joint is an ideal one: whatever gap a real one has is inside LD's loop, which was measured through it")


class CoreBench(Bench):
    default_speed = 0.6

    @classmethod
    def check_params(cls, params):
        if params.get("core") not in CORE_NAMES:
            raise Refusal(T("the kit has no such core"), T("choose it from the list"))

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        self.check_params(params)
        self.kind = params["core"]
        self.xs, self.I = C.way()
        self.rows, self.gap = [], GAP.get(self.kind)
        for k, I in enumerate(self.I):
            branch = 0 if k == 0 or self.I[k] > self.I[k - 1] else 1 if I >= 0 else 2
            meas, notes = {"amp": I, "branch": branch}, {}
            if self.gap is None:  # (a point names only the readings its set-up has: B is then the one in front of the end)
                meas.update(B=r_(1e3 * C.before_end(self.kind == "bar", I), 4), alone=r_(1e3 * C.before_end(False, I), 4))
            else:
                B, F, (lo, hi), _ = C.pulls(self.gap)[k]
                meas.update(B=r_(B, 4), pull=r_(F, 4), lo=r_(lo, 3), hi=r_(hi, 3), mass=r_(F / K.G, 4), weight=round(C.YOKE_WEIGHT, 3))
                if self.gap == 0 and I == 0:  # H = 0 in the iron, however long its path: the band shuts and says nothing
                    meas["lo"] = meas["hi"] = None
                    notes = {n: T("the path plays no part without a current") for n in ("lo", "hi")}
            self.rows.append((meas, notes))
        self.beyond = [] if self.gap is None else [int(e) for *_, e in C.pulls(self.gap)]
        self.t = 0.0

    def engine_modules(self):
        return ENGINE

    def header(self):
        app = [T("the coil: 500 turns, 70 mm long (assumed: LD does not print it), up to 2.5 A"), IRON]
        if self.gap is None:
            app += [T("the bar in the coil: LD's yoke, 4 × 4 × 15 cm, computed in 3-D for eleven currents with the iron's curve without its "
                      "remanence, which leaves 0.05–0.2 mT there when the current is off; between them interpolated")]
            app += [T("B is taken on the axis 10 mm in front of the bar's end, 5 cm beyond the coil's; without the bar at the same place")]
        else:
            app += [JOINT if self.gap == 0 else
                    T("the pull through a gap: the magnetic circuit with the iron's state, times a factor from 3-D solutions"),
                    T("“from … to” is what LD's sheet leaves open in the length of the iron's path, {a:.0f}–{b:.0f} mm, and no bound of the "
                      "error: with the current off after {i:g} A the fitted iron holds with {m:.0f} N at contact, LD's own drawn loop with "
                      "{d:.0f} N; a rough or rusty joint holds less", a=1e3 * ic.LD_PATH_BAND[0], b=1e3 * ic.LD_PATH_BAND[1], i=C.LOOP_END,
                      m=C.after_loop(), d=C.drawn_loop()),
                    T("the yoke is held in place all the way: the pull is what it takes to tear it off at this current; LD's yoke itself "
                      "weighs {W:.1f} N", W=C.YOKE_WEIGHT)]
        return {"title": T("The electromagnet"),
                "text": T("LD's U-core with a coil of 500 turns and its yoke, or the same coil alone and with a straight iron bar. The "
                          "current goes up to 2.5 A, back to zero and then backwards: the iron does not come back the way it went."),
                "mode": "core", "bench": {"kind": "core", "core": self.kind, "gap": None if self.gap is None else 1e-3 * self.gap,
                                          "weight": round(C.YOKE_WEIGHT, 3), "currents": self.I, "beyond": self.beyond,
                                          "curve": [r["pull" if self.gap is not None else "B"] for r, _ in self.rows],
                                          "alone": [r["alone"] for r, _ in self.rows] if self.gap is None else None},
                "measurables": [
                    {"id": "amp", "label": T("Current"), "unit": T("A")},
                    {"id": "branch", "label": T("0: rising, 1: falling, 2: backwards"), "unit": ""},
                    *([{"id": "B", "label": T("B in the iron"), "unit": T("T")},
                       {"id": "pull", "label": T("Pull on the yoke"), "unit": NEWTON, "ref": "weight", "ref_label": T("the yoke's weight")},
                       {"id": "lo", "label": T("… by the length of the iron's path from"), "unit": NEWTON},
                       {"id": "hi", "label": T("… to"), "unit": NEWTON},
                       {"id": "mass", "label": T("The mass it can hold"), "unit": T("kg")},
                       {"id": "weight", "label": T("The yoke's weight"), "unit": NEWTON}] if self.gap is not None else
                      [{"id": "B", "label": T("B 10 mm in front of the end"), "unit": MT, "ref": "alone", "ref_label": T("the coil alone")},
                       {"id": "alone", "label": T("… of the coil alone"), "unit": MT}])],
                "units": {"t": T("A"), "x": T("mm")}, "approximations": app, "actions": []}, {}

    def after_header(self):
        if self.gap is not None:
            # the pull at contact is B²A/µ₀: k = 1; through a gap the check is the circuit's own balance
            core = ic.GappedCore(gap=1e-3 * self.gap)
            core.advance(C.TURNS * 1.0)
            le = core.shape.le
            self._check("ampere", T("H·l + 2gB/µ₀ in the circuit at 1 A"), core.H * le + 2 * core.gap * core.B / ic.MU0, 500.0, T("A"),
                        T("Ampère's law round the core, against the ampere-turns"), tol=1e-9)
        else:
            t = C.TABLES
            a, b = (t[k]["bar" if self.kind == "bar" else "air"][len(t["rising"]) // 2 - 1][0] for k in ("in_coil", "in_coil_coarse"))
            self._check("grid", T("B 10 mm in front of the end at 1 A"), 1e3 * a, 1e3 * b, MT, T("on a finer and on a coarser grid"), tol=0.05)


def _loop(gap: float) -> dict:
    """The pull along the current's whole way, as the graph draws it."""
    p = C.pulls(1e3 * gap)
    return {"currents": C.way()[1], "curve": [r_(F, 4) for _, F, _, _ in p], "beyond": [int(e) for *_, e in p]}


class LetsGoBench(Bench):
    """The yoke under the U-core: at contact, through a sheet of paper, through a card of 0.5 mm. In every stage the iron begins
    demagnetised, the yoke lies on its stand against the core; the current rises to 2.5 A, the stand goes down, the current goes
    back to zero and, if the yoke still hangs, slowly backwards until it falls."""

    default_speed = 1.0
    #: s: rest, rise, hold with the stand going down, fall of the current, off; A/s backwards; m the yoke falls; s after
    REST, RISE, HOLD, DOWN, OFF = 1.5, 4.0, 2.0, 5.0, 4.0
    BACK_RATE, DROP, AFTER = 0.010, 0.040, 3.0
    GAPS = (0.0, 1e-4, 5e-4)  # m

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        self.stages, t = [], 0.0
        for gap in self.GAPS:
            I, band = C.lets_go(1e3 * gap)
            up = self.REST + self.RISE + self.HOLD
            go = up + (C.I_MAX - I) / C.I_MAX * self.DOWN if I > 0 else up + self.DOWN + self.OFF - I / self.BACK_RATE
            land = math.sqrt(2 * self.DROP / K.G)
            self.stages.append({"gap": gap, "t0": t, "falls": go, "end": go + self.AFTER, "I": I, "band": band, "land": land})
            t += go + self.AFTER
        self.stop = t
        self.k, self.core = -1, None
        self.off = {}
        self._stage(0)

    def _stage(self, k):
        self.k, self.core, self.fallen = k, ic.GappedCore(gap=self.stages[k]["gap"]), False

    def current(self, s, t) -> float:
        """The current at the time t of the stage s; half a second after the yoke has fallen it is switched off."""
        a, b, c = self.REST, self.REST + self.RISE, self.REST + self.RISE + self.HOLD
        if t >= s["falls"]:
            return s["I"] if t < s["falls"] + 0.5 else 0.0
        if t < a:
            return 0.0
        if t < b:
            return C.I_MAX * (t - a) / self.RISE
        if t < c:
            return C.I_MAX
        d = c + self.DOWN
        return C.I_MAX * (d - t) / self.DOWN if t < d else 0.0 if t < d + self.OFF else -self.BACK_RATE * (t - d - self.OFF)

    def engine_modules(self):
        return ENGINE

    def advance(self, t_target):
        t1 = min(float(t_target), self.stop)
        while True:
            s = self.stages[self.k]
            t = min(t1, s["t0"] + s["end"]) - s["t0"]
            if not self.fallen:  # through the corners of the current's course: every way between them is monotone
                corner = self.REST + self.RISE
                if self.t - s["t0"] < corner < t:
                    self.core.advance(C.TURNS * C.I_MAX)
                self.core.advance(C.TURNS * self.current(s, min(t, s["falls"])))
                if t >= s["falls"]:
                    self.fallen = True
                    self.emit({"type": "event", "t": s["t0"] + s["falls"], "kind": "falls",
                               "text": T("the yoke falls at {i:.0f} mA", i=1e3 * s["I"]), "data": {}})
            self.t = s["t0"] + t
            if t1 <= s["t0"] + s["end"] or self.k == len(self.stages) - 1:
                self.t = float(t_target)
                return
            self._stage(self.k + 1)

    def header(self):
        return {"title": T("The electromagnet lets go"),
                "text": T("LD's U-core with a coil of 500 turns holds its yoke of 1.88 kg. The current goes up to 2.5 A, back to zero and "
                          "backwards, with nothing, a sheet of paper and a card between the core and the yoke."),
                "mode": "lets_go", "bench": {"kind": "core", "core": "g0", "gap": 0.0, "weight": round(C.YOKE_WEIGHT, 3), "drop": self.DROP,
                                             "stages": [{**{k: r_(s[k], 9) for k in ("gap", "t0", "falls", "end", "I", "land")},
                                                         **_loop(s["gap"])} for s in self.stages]},
                "measurables": [{"id": "amp", "label": T("Current"), "unit": T("A")}, {"id": "B", "label": T("B in the iron"), "unit": T("T")},
                                {"id": "pull", "label": T("Pull on the yoke"), "unit": NEWTON, "ref": "weight",
                                 "ref_label": T("the yoke's weight")},
                                {"id": "weight", "label": T("The yoke's weight"), "unit": NEWTON}],
                "units": {"t": T("s"), "x": T("mm")},
                "approximations": [IRON, JOINT, T("before every stage the core is demagnetised"),
                                   T("the yoke's fall of 4 cm on to its stand is drawn as a free one: the pull is gone within the first tenths of a "
                                     "millimetre"),
                                   T("a real yoke has a rough face or rust: it lets go earlier")], "actions": []}, {}

    def after_header(self):
        c = ic.GappedCore()
        c.advance(C.TURNS * C.I_MAX)
        c.advance(C.TURNS * C.lets_go(0.0)[0])
        self._check("falls", T("the pull at the current at which the yoke falls"), c.pull(), C.YOKE_WEIGHT, NEWTON,
                    T("taken there anew from 2.5 A, against the yoke's weight"), tol=1e-6)

    def frame(self):
        s, t = self.stages[self.k], self.t - self.stages[self.k]["t0"]
        I = self.current(s, t)
        W = round(C.YOKE_WEIGHT, 3)
        stand = t < self.REST + self.RISE + 0.5 * self.HOLD
        drop = min(0.5 * K.G * max(0.0, t - s["falls"]) ** 2, self.DROP)
        out = {"stage": self.k, "I": fixed(I, 4), "drop": fixed(drop, 4), "stand": stand}
        if self.fallen:
            why = T("the yoke has fallen")
            out["meas"], out["meas_note"] = {"amp": fixed(I, 4), "B": None, "pull": None, "weight": W}, {"B": why, "pull": why}
        else:
            out["meas"] = {"amp": fixed(I, 4), "B": r_(self.core.B, 4), "pull": r_(self.core.pull(), 4), "weight": W}
        return out, {}


class CoilMagnetBench(Bench):
    default_speed = 0.5

    @classmethod
    def check_params(cls, params):
        if params.get("setup") not in SETUP_NAMES or params.get("coil") not in COIL_NAMES or params.get("pole") not in POLE_NAMES:
            raise Refusal(T("the kit has no such coil or magnet"), T("choose them from the lists"))

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        self.check_params(params)
        self.setup, self.coil, self.pole = params["setup"], params["coil"], params["pole"]
        magnet, self.z, fastened, self.end = C.SETUPS[self.setup]
        self.magnet_mass = K.BAR_MASS["alnico"] if magnet == "alnico" else K.CYLINDER["mass"]
        self.load = K.BLOCK_MASS + K.BALLAST_MASS + self.magnet_mass
        self.magnet, self.loose = magnet, None if fastened else self.magnet_mass
        d = C.on_magnet(self.setup, self.coil, self.pole == "n")
        self.xs, self.rows, self.lift = C.currents(self.coil), [], []
        turns = K.COILS[self.coil]["turns"]
        for k, I in enumerate(self.xs):
            shown, state = weigh(self.load, -d["F"][k], self.loose)
            notes = {} if shown is not None else {"shown": T("overload")}
            if state == "jumped":
                notes["force"] = jumped(d["F"][k])
            self.lift.append(r_(d["F"][k], 3) if state == "jumped" else None)
            meas = {"amp": I, "shown": shown, "force": None if state == "jumped" else r_(d["F"][k], 4), "state": STATES.index(state), "turns": turns,
                    "band": None, "left": None}
            if self.end is None:
                notes["band"] = T("no iron")
            else:
                meas["band"] = r_(d["band"][k], 2)
            if d["left"] is None:
                notes["left"] = T("only for AlNiCo")
            else:
                meas["left"] = r_(100 * d["left"][k], 4)
            self.rows.append((meas, notes))
        self.t = self.xs[0]

    def engine_modules(self):
        return ["core.em.induction", *ENGINE, "theories.models.permanent_magnet", "theories.models.instruments_mechanical"]

    def header(self):
        w = K.winding(self.coil)
        app = [T("the coil's winding is taken 70 mm long: LD does not print it. With 60 or 78 mm the force would be 10 % smaller or 8 % larger, "
                 "so a school's own slope may differ by a tenth; the straight line through zero does not hang on it"),
               T("the balance KERN EMB 2000-2 (2000 g, 0.01 g, ±0.05 g); wooden block 250 g, brass ballast 550 g (assumed)")]
        if self.end is not None:
            app.append(T("the iron bar: LD's yoke, 4 × 4 × 15 cm, computed in 3-D for eleven currents without its remanence; the force on "
                         "the magnet is read from the field in two ways, their mean is shown. How far they lie from it is no bound of the "
                         "error: both share the grid's, and with the current off the charges on the iron's surface give about 3 % more"))
        if self.magnet == "alnico":
            app += [GRADE["alnico"], T("the current goes from its largest value backwards up to the largest one forwards: the bar "
                                       "remembers the field against it")]
        return {"title": T("A coil over a magnet"),
                "text": T("A magnet stands on a wooden block on the balance, a coil hangs above it on a stand. The current pulls the magnet up "
                          "(−) or pushes it down (+); 1 g on the display is 9.81 mN."),
                "mode": "coil_magnet",
                "bench": {"kind": "coil_magnet", "setup": self.setup, "coil": self.coil, "pole": self.pole, "magnet": self.magnet, "z": self.z,
                          "end": None if self.end is None else 1e-3 * self.end, "bar": list(K.BAR),
                          "cylinder": [2 * K.CYLINDER["radius"], K.CYLINDER["length"]], "coil_length": w.length, "fastened": self.loose is None,
                          "turns": K.COILS[self.coil]["turns"], "I_max": K.COILS[self.coil]["I_max"], "lift": self.lift},
                "measurables": [{"id": "amp", "label": T("Current"), "unit": T("A")},
                                {"id": "shown", "label": T("The balance shows"), "unit": T("g")},
                                {"id": "force", "label": T("Force on the magnet, + towards the coil"), "unit": NEWTON},
                                {"id": "band", "label": T("… its two readings lie off it by ±"), "unit": NEWTON},
                                {"id": "state", "label": T("0: the magnet stands; 1: it has jumped up; 2: overload"), "unit": ""},
                                {"id": "turns", "label": T("Turns of the coil"), "unit": ""},
                                {"id": "left", "label": T("The AlNiCo bar keeps, of its moment"), "unit": "%"}],
                "units": {"t": T("A"), "x": T("mm")}, "approximations": app, "actions": []}, {}

    def after_header(self):
        from lfphys.core.em import magnetic_field as mf  # noqa: PLC0415

        a = C.per_ampere(self.coil, self.z)
        b = float(mf.force_on_magnet(mf.Magnet(K.cylinder(), (0, 0, -self.z)), mf.Coil(K.winding(self.coil), 1.0)).F[2])
        self._check("reciprocity", T("the coil's pull on the N42 cylinder at 1 A"), a, b, NEWTON,
                    T("I·dΨ/dz of the magnet's flux through the coil, against its pole charges in the coil's field"), tol=2e-4)
