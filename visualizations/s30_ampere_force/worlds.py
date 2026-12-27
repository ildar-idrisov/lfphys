# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S30's benches as simulations (``viz.Simulation`` returns the one of the set-up's ``bench``: RULES §10, «A different
simulation per set-up»):

* ``ForceSimulation`` — a wire, a thin wire or a short loop between the magnets of a yoke on a balance (Explore «Force on
  a wire», Lab part 1): one state;
* ``CoilSimulation`` — the model motor's coil held at every angle (Explore «Coil between poles», Lab part 2): an axis;
  ``StartSimulation`` — the same coil let go (Lab part 3, Watch «The model motor starts»): in time;
* ``HoistSimulation`` — a motor lifts a weight (Explore, Lab part 4): in time;
* ``BeamSimulation`` — the electron beam in a pair of coils (Explore, Lab part 5): one state; ``SweepSimulation`` — the same
  beam while the coils' current is raised (Watch): in time;
* ``WiresSimulation`` — two parallel wires (Explore, Lab part 6): one state;
* ``SwingSimulation`` — the conductor swing (Watch «The wire swings»): in time.

Every number shown is the engine's; the textbook formula (F = I B L, N I A B sin θ, the field of an endless wire) stands beside
it as a comparison and is never what is drawn.
"""

from __future__ import annotations

import math

import numpy as np

from lfphys.i18n import T
from lfphys.theories.models.instruments_electric import LabSupply, Multimeter
from lfviz.errors import Refusal
from lfviz.sim import Simulation as BaseSimulation

from .engine import beam as E
from .engine import force as F
from .engine import hoist as H
from .engine import kit as K
from .engine import motor as C
from .engine import swing as S
from .engine import wires as W

MM = Multimeter("fluke_87v")
MU = "mN"
# the engine's modules a bench's physics comes from (the panel «Physics of this world»)
FIELD, SOLVED = "core.em.magnetic_field", "core.em.magnetostatics"          # SOLVED: the stored tables of the magnets' fields
ELECTRIC, BALANCE = "theories.models.instruments_electric", "theories.models.instruments_mechanical"
GRAVITY, COPPER, MOTOR = "core.mechanics.earth_frame", "core.data:copper_iacs", "theories.approx.dc_motor"
BEAM = ("core.em.charge_orbit", FIELD, "core.em.induction", "core.em.geomagnetic", ELECTRIC)


def _r(x, digits: int = 7):
    """A value only drawn or shown, to ``digits`` significant digits; None for no value."""
    if x is None or not math.isfinite(float(x)):
        return None
    return float(f"{float(x):.{digits}g}") + 0.0


def _nil(x, largest: float):
    """The value x, or 0 where it is nothing beside the bench's largest one: what is left there is the rounding of a sum."""
    return np.where(np.abs(x) < 1e-9 * abs(largest), 0.0, x) + 0.0


def _list(a, digits: int = 5):
    return [_r(v, digits) for v in np.asarray(a, float).ravel()]


def _pairs(P, scale: float = 1e3, places: int = 2):
    """Points in mm for the drawing."""
    return [[round(scale * float(a), places) + 0.0, round(scale * float(b), places) + 0.0] for a, b in P]


#: the readings' errors as measurables of their own (the drawer, the CSV, the lab's instruments)
ERRORS = {"m_err": T("The balance's error"), "I_err": T("The ammeter's error"),
          "U_err": T("The voltmeter's error"), "U87_err": T("The Fluke 87V's error")}


def ammeter(current: float):
    """The Fluke 87V's settled reading of a steady current on its 10 A input: (shown, ±)."""
    r = MM.read_dc([0.0, 1.0], [current, current], quantity="A", terminal="A", response=False)
    return r.shown, r.err_high


class _Base(BaseSimulation):
    """What the benches share: the checks, one state shown at every moment."""

    default_speed = 1.0
    speed_range = (0.001, 20.0)
    MODULES: tuple = ()

    def engine_modules(self):
        return list(self.MODULES)

    @classmethod
    def check_params(cls, params):
        return None

    @classmethod
    def estimate_bytes(cls, params):
        return None

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        self.params = dict(params)
        self.check_params(self.params)

    def _check(self, cid, label, value, ref, unit, note, tol=None, ok=None, info=False):
        rel = None
        if ref is not None and value is not None and ref != 0 and ok is None:
            rel = (value - ref) / abs(ref)
        d = {"type": "check", "t": self.t, "id": cid, "label": label, "value": value, "ref": ref, "unit": unit,
             "rel": rel, "tol": tol, "group": "", "note": note}
        if ok is not None:
            d["ok"] = bool(ok)
        if info:
            d["info"] = True
        self.emit(d)

    def advance(self, t_target):
        self.t = float(t_target)

    def max_step(self):
        return None

    def _head(self, title, text, bench, measurables, approximations):
        measurables = [*measurables, *({"id": m["sigma"], "label": ERRORS[m["sigma"]], "unit": m["unit"]} for m in measurables
                                       if m.get("sigma"))]
        return {"title": title, "text": text, "bench": bench, "measurables": measurables,
                "units": {"t": "s"}, "approximations": approximations, "actions": []}, {}


class _Static(_Base):
    """One state: the frame does not change with the time."""

    out: dict = {}

    def frame(self):
        return self.out, {}


class _Stepped(_Base):
    """A bench of one state shown at the steps of one setting (an axis): Lab work's current knobs. The frame carries, beside the
    state, the part of the header's bench that changes with the step (``bench``)."""

    KIND, PARAM, VARIES = _Static, "", ()

    @classmethod
    def check_params(cls, params):
        return cls.KIND.check_params({**params, cls.PARAM: cls.steps(params)[-1]})

    @classmethod
    def steps(cls, params) -> list:
        raise NotImplementedError

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        self.xs = self.steps(self.params)
        self.runs = [self.KIND({**self.params, self.PARAM: v}, seed, emit) for v in self.xs]
        heads = [r.header()[0]["bench"] for r in self.runs]
        self.vary = [{k: h[k] for k in self.VARIES if k in h} for h in heads]

    def axis_values(self):
        return list(self.xs)

    def frame(self):
        k = int(np.argmin(np.abs(np.asarray(self.xs) - self.t)))
        return {"k": k, **self.runs[k].out, "bench": self.vary[k]}, {}

    def header(self):
        return self.runs[-1].header()

    def after_header(self):
        self.runs[-1].after_header()

    def engine_modules(self):
        return self.runs[-1].engine_modules()


# --- A: the wire on the balance ---------------------------------------------------------------------------------------------
MAGNETS_TEXT = {"2x40": T("two magnets a side, 40 mm along the wire"), "2x25": T("two magnets a side, 25 mm along the wire"),
                "1x40": T("one magnet a side, 40 mm along the wire"), "1x25": T("one magnet a side, 25 mm along the wire")}
YOKE_APPROX = [
    T("the magnets' field: solved in three dimensions with the iron yoke (permeability 1000, no saturation: the iron "
      "carries about {b:.0f} T at the most), the magnets evenly magnetised", b=1.0),
    T("the magnets' remanence is chosen, not printed: {a:.2f} T, with the sources leaving {lo:.2f}–{hi:.2f} T open; every "
      "force here is proportional to it", a=K.BR, lo=K.BR_BAND[0], hi=K.BR_BAND[1])]


class ForceSimulation(_Static):
    """A conductor between the magnets, its force, and what the balance under the magnets shows."""

    MODULES = (FIELD, SOLVED, GRAVITY, BALANCE, ELECTRIC)

    def engine_modules(self):
        thin = [COPPER, "core.data_alloys", "theories.approx.clamped_wire", "theories.models.resistance_wire"]
        return [*self.MODULES, *(thin if self.kind == "thin" else [])]

    @classmethod
    def check_params(cls, params):
        if params.get("conductor") == "loop" and float(params.get("height_mm", 0.0)) != 0.0:
            raise Refusal(T("the loop is computed in the magnets' middle only"), T("set its height to 0"))

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        p = self.params
        self.yid, self.kind = f"{int(p['sides'])}x{p['along']}", p["conductor"]
        sign = 1.0 if p["way"] == "into" else -1.0
        self.current = float(p["current"])
        self.i = sign * self.current + 0.0                       # > 0: into the screen (along +y)
        self.z = float(p["height_mm"]) if self.kind == "wire" else 0.0
        self.angle, self.side = float(p["angle"]), str(p["side"])
        n, along = K.YOKES[self.yid]
        self.along = along
        self.bow = None
        if self.kind == "loop":
            self.S = float(_nil(F.loop_per_ampere(self.yid, self.side, self.angle), F.loop_per_ampere(self.yid, self.side, 90.0)))
            self.F = -self.i * self.S + 0.0
        elif self.kind == "thin":
            self.bow = F.thin(self.yid, self.i)
            self.F = self.bow["F"] + 0.0
            self.S = abs(self.F / self.i) if self.i else F.per_ampere(self.yid)
        else:
            self.F = F.force(self.yid, self.i, self.z) + 0.0
            self.S = F.per_ampere(self.yid, self.z)
        # B where the wire's middle is: the thin one has bowed away from the magnets'
        self.B0 = F.middle(self.yid, self.z) if self.bow is None else F.middle(self.yid, 1e3 * float(np.interp(0.0, self.bow["x"], self.bow["w"])))
        self.reading = F.balance(self.yid, self.F, float(p["drift_g"]))
        self.out = self._frame(n)

    def _frame(self, n):
        i, f = self.current, self.F
        a, da = ammeter(-self.i)                                  # + for a current out of the screen, which lifts the wire
        meas = {"cur": i, "I_A": a + 0.0, "I_err": _r(da, 3), "F": _r(1e3 * f), "m": _r(self.reading.shown, 6),
                "m_err": _r(self.reading.err_high, 3), "B0": _r(1e3 * self.B0), "L": 1e3 * self.along, "angle": 90.0, "z": self.z}
        notes = {}
        none = T("no current: nothing to divide by")
        bodies = {"B": {"m_g": _r(self.reading.shown, 6)}, "Fm": {"v": [0.0, _r(-f)]}}
        L = 1e-3 * float(self.side) if self.kind == "loop" else self.along
        sin = math.sin(math.radians(self.angle)) if self.kind == "loop" else 1.0
        share = self.S / F.loop_per_ampere(self.yid, self.side, 90.0) if self.kind == "loop" else 1.0
        meas |= {"L": 1e3 * L, "sin": _r(sin), "share": _r(share), "S": _r(1e3 * self.S), "Leff": _r(1e3 * self.S / self.B0),
                 "Bm": _r(1e3 * abs(f) / (i * L)) if i else None}
        if not i:
            notes["Bm"] = none
        bodies["Fw"] = {"v": [0.0, _r(f)]}
        if self.kind == "loop":
            phi = math.radians(self.angle)
            meas["angle"] = self.angle
            bodies |= {"Lp": {"phi": _r(phi, 9), "i": self.i}, "La": {"phi": _r(phi, 9), "i": self.i}, "Bv": {"v": [_r(self.B0), 0.0]}}
        else:
            bodies["W"] = {"i": self.i}
        if self.kind == "thin":
            straight = F.force(self.yid, self.i)
            k = int(np.argmax(np.abs(self.bow["w"])))
            meas |= {"bow": _r(1e3 * float(self.bow["w"][k])), "rise": _r(self.bow["rise"], 4),
                     "short": _r(100.0 * (f / straight - 1.0), 4) if i else None}
            if not i:
                notes["short"] = none
            bodies["W"] = {"i": self.i, "d": [0.0, _r(self.bow["w"][k])]}
        out = {"meas": meas, "bodies": bodies}
        if notes:
            out["meas_note"] = notes
        return out

    def header(self):
        n, along = K.YOKES[self.yid]
        up = K.MAGNADUR["a"] + K.MAGNADUR["b"] - along
        loop, thin = self.kind == "loop", self.kind == "thin"
        bench = {"kind": "force", "conductor": self.kind, "magnets": n, "along": along, "up": up, "thick": K.MAGNADUR["thick"],
                 "gap": _r(K.YOKE["inner"] - 2 * n * K.MAGNADUR["thick"]), "yoke": K.YOKE, "i": self.i, "z": 1e-3 * self.z,
                 "B0": _r(self.B0), "S": _r(self.S), "lines": K.yoke_lines(self.yid),
                 "d": (K.THIN if thin else K.WIRE)["d"], "half": K.WIRE["half"], "F_max": 0.018}
        meas = [{"id": "cur", "label": T("Current"), "unit": "A"},
                {"id": "F", "label": T("Force on the loop's lower side (+ up)") if loop else T("Force on the wire (+ up)"),
                 "unit": MU},
                {"id": "m", "label": T("The balance (+: the magnets are pushed down)"), "unit": "g", "sigma": "m_err"}]
        if loop:
            bench |= {"side": 1e-3 * float(self.side), "angle": self.angle}
            a = np.arange(0.0, 90.1, 5.0)
            s90 = F.loop_per_ampere(self.yid, self.side, 90.0)
            bench["turn"] = {"angle": _list(a), "share": _list([F.loop_per_ampere(self.yid, self.side, x) / s90 for x in a])}
        else:
            y, b = F.profile(self.yid, self.z)
            if thin:
                xs, ws = self.bow["x"], self.bow["w"]
                P = np.stack([0 * y, y, np.interp(y, xs, ws)], -1)
                b = F.field(self.yid).B(P)[:, 0]
                bench["bow"] = {"x": _list(xs[::4], 4), "w": _list(ws[::4], 4)}
            bench["profile"] = {"y": _list(1e3 * y, 4), "B": _list(1e3 * b, 4)}
        meas += [{"id": "S", "label": T("B across the loop's side added up along it (∫B dl)") if loop else
                  T("B added up along the wire (∫B dl)"), "unit": T("mT·m")},
                 {"id": "Leff", "label": T("Effective length: ∫B dl over the middle's B"), "unit": "mm"},
                 {"id": "L", "label": T("The loop's lower side") if loop else T("The magnets' length along the wire"), "unit": "mm"},
                 {"id": "Bm", "label": T("F/(I·L) with the side's length L") if loop else T("F/(I·L) with the magnets' length L"),
                  "unit": "mT"},
                 {"id": "angle", "label": T("Angle between the current and the field"), "unit": "°"},
                 {"id": "sin", "label": T("sin of the angle")},
                 {"id": "share", "label": T("Force, as a share of that at 90°")},
                 {"id": "z", "label": T("The loop's side above the magnets' middle") if loop else
                  T("The wire above the magnets' middle"), "unit": "mm"}]
        meas += [{"id": "B0", "label": T("B at the middle of the loop's side") if loop else T("B at the wire's middle"), "unit": "mT"},
                 {"id": "I_A", "label": T("Ammeter (+: towards you)"), "unit": "A", "sigma": "I_err"}]
        if thin:
            meas += [{"id": "bow", "label": T("The wire's bow (+ up)"), "unit": "mm"},
                     {"id": "rise", "label": T("The wire's mean temperature over the room's"), "unit": T("K")},
                     {"id": "short", "label": T("Force against a straight wire's"), "unit": "%"}]
        text = (T("A short loop between the magnets of a yoke that stands on a balance; its lower side makes {a:.0f}° with the "
                  "field.", a=self.angle) if loop else
                T("A wire between the magnets of a yoke that stands on a balance."))
        ap = [*YOKE_APPROX]
        if loop:
            ap.append(T("the loop: only its lower side feels a vertical force; its leads, twisted together above it, add none"))
        elif thin:
            ap.append(T("the thin wire (0.376 mm, 28 swg): an elastic copper wire between rigid clamps at the room's temperature, "
                        "without slack (a school's clamps give way: the computed bow is an upper bound; soft copper also yields)"))
        else:
            ap.append(T("the wire (1.63 mm): straight and rigid, 20 cm between its clamps; it warms by {k:.0f} K at 6 A and "
                        "stays straight", k=_wire_rise()))
        ap.append(T("the balance: a step of 0.01 g and ±0.03 g of linearity, as its maker prints; the yoke's stray field on it "
                    "does not change and is tared away"))
        return self._head(MAGNETS_TEXT[self.yid], text, bench, meas, ap)

    def after_header(self):
        if self.kind == "loop":
            L = 1e-3 * float(self.side)
            x, w = np.polynomial.legendre.leggauss(48)
            a = math.radians(self.angle)
            P = 0.5 * L * np.stack([x * math.cos(a), x * math.sin(a), 0 * x], -1)
            b = F.field(self.yid, "loop").B(P)
            ref = -self.i * 0.5 * L * float(w @ (b[:, 0] * math.sin(a) - b[:, 1] * math.cos(a)))
            note = T("the force on the current in the solved field against a quadrature of I dl × B over the lower side")
        else:
            z = self.bow["w"] if self.kind == "thin" else 0.0
            y = np.linspace(-K.WIRE["half"], K.WIRE["half"], 4001)
            zz = np.interp(y, self.bow["x"], z) if self.kind == "thin" else 0 * y + 1e-3 * self.z
            ref = -self.i * float(np.trapezoid(F.field(self.yid).B(np.stack([0 * y, y, zz], -1))[:, 0], y))
            note = T("the force on the current in the solved field against the sum of I B dl over 4000 pieces of the wire")
        # beside the largest force of the bench: at 0 A and along the field both are nothing
        self._check("path", T("the force by a second sum"), _r(1e3 * self.F), _r(1e3 * ref), MU, note,
                    ok=abs(self.F - ref) <= 1e-4 * abs(ref) + 1e-9)
        g = 1e-3 * (self.reading.shown - float(self.params["drift_g"])) * K.G
        self._check("reaction", T("the balance against the wire: action and reaction"), _r(1e3 * g), _r(1e3 * self.F), MU,
                    T("the reading times g is the force on the magnets, opposite to that on the wire; the difference is the "
                      "display's rounding"), ok=abs(g - self.F) <= 0.5001e-5 * K.G)
        if self.kind == "wire":
            self._check("middle", T("B from the force over the magnets' length"), _r(1e3 * self.S / self.along),
                        _r(1e3 * self.B0), "mT",
                        T("F/(I·L) against B at the wire's middle: the field reaches beyond the magnets' ends, so the magnets' "
                          "length is not the wire's length in the field"), info=True)


class ForceSteps(_Stepped):
    """The same at 1 to 6 A."""

    KIND, PARAM, VARIES = ForceSimulation, "current", ("i", "S", "B0", "bow", "profile")

    @classmethod
    def steps(cls, params):
        return [1.0, 2.0, 3.0, 4.0, 5.0, 6.0]


def _wire_rise() -> float:
    from lfphys.theories.models.resistance_wire import ResistanceWire  # noqa: PLC0415
    return ResistanceWire("copper", K.WIRE["d"], 2 * K.WIRE["half"]).steady(I=6.0)["T"] - 293.15


# --- C: the coil between the poles ------------------------------------------------------------------------------------------
SHAFT_TEXT = {"40": T("magnets 40 mm along the shaft, 25 mm high"), "25": T("magnets 25 mm along the shaft, 40 mm high")}
COIL_APPROX = [
    *YOKE_APPROX,
    T("the coil: 10 turns in the grooves of a 44 × 30 × 12 mm former, 27 × 41 mm, in five layers over 10 mm (where the turns "
      "lie is assumed); the supply holds the current"),
    T("the forces drawn are those on the coil's two long sides; its ends, where the field spreads past the magnets, turn it back a "
      "little: they take about a ninth off the sides' torque at 90°"),
    T("the commutator: no contact within 15° of its dead point, where the coil's plane is across the field (assumed); the iron "
      "yoke and the magnets stay as they are (the coil's own field is left out)")]
STEP = 5
#: why the coil let go at rest does not run from any angle (``motor.starting``): the word in place of the angle, short enough for a
#: phone's line (three of them in two lines each push the controls under the time bar), and the reason in the drawer
SAY = {"weak": T("does not move"), "stops": T("moves, then stops"), "back": T("turns back"), "fro": T("to and fro"), "other": T("the other way")}
WHY = {"weak": T("does not move: the friction is larger than the torque at every angle"), "stops": T("moves, but stops before a whole turn"),
       "back": T("does not run: it turns back"), "fro": T("does not run: to and fro"), "other": T("is driven the other way")}


class CoilSimulation(_Base):
    """The coil held at every angle: its torque, the forces on its sides, the balance under a 50 mm arm."""

    default_speed = 30.0
    MODULES = (FIELD, SOLVED, GRAVITY, COPPER, "core.data_alloys", MOTOR, BALANCE)

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        p = self.params
        self.mag, self.feed = str(p["along"]), p["feed"]
        self.current = float(p["coil_current"])
        self.xs = [float(a) for a in range(0, 361, STEP)]
        self.ct, self.com = C.torque(self.mag), C.commutator(self.feed)
        th = np.radians(self.xs)
        self.s = np.array([1.0 if self.com is None else self.com.sign(a) for a in th])
        self.peak = self.current * self.ct.peak()
        self.Ti = _nil(self.current * self.ct.dPsi(th), self.peak)  # with the current right-handed about the normal
        self.T = self.s * self.Ti + 0.0
        self.Tu = _nil(self.s * C.uniform(self.mag, self.current, th), self.peak)
        self.mean = float(_nil(C.DM.mean_torque(self.ct, self.current, self.com), self.peak))
        self.start = [C.starting(self.mag, self.current, self.feed, f) for f in C.FRICTIONS]

    def axis_values(self):
        return list(self.xs)

    def frame(self):
        k = max(0, min(len(self.xs) - 1, int(round(self.t / STEP))))
        a, s, T_ = self.xs[k], float(self.s[k]), float(self.T[k])
        i = s * self.current + 0.0
        f0, f1 = C.side_forces(self.mag, a % 360.0)
        rd = C.arm_reading(T_)
        amp, da = ammeter(self.current)
        meas = {"theta": a, "I": self.current, "I_A": amp, "I_err": _r(da, 3), "i": i, "T": _r(1e3 * T_), "Tu": _r(1e3 * self.Tu[k]),
                "m": _r(rd.shown, 6), "m_err": _r(rd.err_high, 3), "mean": _r(1e3 * self.mean), "peak": _r(1e3 * self.peak),
                "arm": 1e3 * C.ARM, **{key: _r(s0["first"], 4) for key, s0 in zip(("s1", "s2", "s4"), self.start)},
                "warm": _r(C.time_to(70.0, self.current), 3)}
        notes = {key: SAY[s0["why"]] for key, s0 in zip(("s1", "s2", "s4"), self.start) if s0["why"]}
        th = _r(math.radians(a), 9)
        out = {"k": k, "meas": meas,
               "bodies": {"Ar": {"theta": th, "i": i}, "Cm": {"theta": th},
                          "F0": {"v": [_r(i * f0[0]), _r(i * f0[1])]}, "F1": {"v": [_r(i * f1[0]), _r(i * f1[1])]}}}
        if notes:
            out["meas_note"] = notes
        return out, {}

    def header(self):
        b = FEED_TEXT[self.feed]
        n, along = K.YOKES[C.YOKE_OF[self.mag]]
        bench = {"kind": "coil", **_coil_bench(self.mag), "feed": self.feed, "brush": C.FEEDS[self.feed],
                 "curve": {"theta": self.xs, "T": _list(1e3 * self.T), "Tu": _list(1e3 * self.Tu)}, "mean": _r(1e3 * self.mean)}
        meas = [{"id": "theta", "label": T("Angle of the coil's normal from the field"), "unit": "°"},
                {"id": "T", "label": T("Torque on the coil (+ counterclockwise)"), "unit": T("mN·m")},
                {"id": "Tu", "label": T("The same coil in a uniform field, −N I A B sin θ"), "unit": T("mN·m")},
                {"id": "mean", "label": T("Mean torque over a turn"), "unit": T("mN·m")},
                {"id": "peak", "label": T("Largest torque"), "unit": T("mN·m")},
                {"id": "m", "label": T("The balance under the 50 mm arm"), "unit": "g", "sigma": "m_err"},
                {"id": "i", "label": T("Current in the coil (+ right-handed about the normal)"), "unit": "A"},
                {"id": "I_A", "label": T("Ammeter"), "unit": "A", "sigma": "I_err"},
                {"id": "arm", "label": T("The arm on the balance"), "unit": "mm"},
                {"id": "s1", "label": T("Starts by itself from, friction 0.1 mN·m"), "unit": "°"},
                {"id": "s2", "label": T("Starts by itself from, friction 0.2 mN·m"), "unit": "°"},
                {"id": "s4", "label": T("Starts by itself from, friction 0.4 mN·m"), "unit": "°"},
                {"id": "warm", "label": T("Held at this current, the winding is at 70 °C after"), "unit": "s"}]
        ap = [*COIL_APPROX,
              T("the angles of starting: against a friction of 0.1, 0.2 and 0.4 mN·m (assumed), counted from the dead point; the winding's "
                "warming: no cooling")]
        ap += [T("against {f:.1f} mN·m there is no such angle: the coil {why}", f=1e3 * f, why=WHY[s0["why"]]) if s0["why"] else
               T("against {f:.1f} mN·m the coil let go at rest runs from the angle shown up to {a:.0f}°", f=1e3 * f, a=s0["last"])
               for f, s0 in zip(C.FRICTIONS, self.start)]
        if any(s0["last"] for s0 in self.start):
            ap.append(T("let go beyond it, the coil gathers too little speed for the next dead point and stops there"))
        return self._head(b, T("The coil of a model motor held at an angle in the yoke with one magnet a side; {m}.",
                               m=SHAFT_TEXT[self.mag]), bench, meas, ap)

    def after_header(self):
        a = np.radians([90.0, 60.0, 30.0])
        f = K.yoke_map(C.YOKE_OF[self.mag], "coil").B
        q = max(abs(C.COIL.torque_path(f, float(x), self.current) - self.current * float(self.ct.dPsi(x))) for x in a)
        self._check("path", T("the torque by the forces on the wires"), _r(100 * q / self.peak, 3), None, "%",
                    T("∮ r × (I dl × B) over the turns against I dΨ/dθ at 90°, 60° and 30°: the largest difference as a share of the "
                      "peak"), ok=q < 0.01 * self.peak)
        sums = float(np.mean(self.ct.dPsi(2 * math.pi * np.arange(360) / 360)))
        self._check("turn", T("without a commutator, over a whole turn"), _r(1e3 * self.current * sums, 3), None, "mN·m",
                    T("the torque of a constant current adds up to nothing over a turn"),
                    ok=abs(self.current * sums) < 1e-9 * self.peak)
        self._check("emf", T("the EMF the turning coil would have at 1500 turns a minute"),
                    _r(1500 * math.pi / 30 * self.ct.peak(), 3), None, "V",
                    T("small beside a 2 V supply: this motor's speed is set by its friction, which no maker prints, so no speed is "
                      "offered here"), info=True)


FEED_TEXT = {"leads": T("Flexible leads: the current keeps its sense"), "commutator": T("The commutator, its brushes right"),
             "brush45": T("The brushes turned by 45°"), "brush90": T("The brushes turned by 90°"),
             "brush180": T("The brushes turned by 180°")}


def _coil_bench(mag: str) -> dict:
    n, along = K.YOKES[C.YOKE_OF[mag]]
    a = C.ARMATURE
    return {"yoke": K.YOKE, "along": along, "up": K.MAGNADUR["a"] + K.MAGNADUR["b"] - along, "thick": K.MAGNADUR["thick"],
            "magnets": n, "width": a["width"], "block": a["thick"], "side_r": C.HALF_WIDTH, "layers": 2 * max(C.OFFSETS), "dead": 15.0,
            "lines": K.yoke_lines(C.YOKE_OF[mag]), "F_max": 0.055}


class StartSimulation(_Base):
    """The coil let go: from rest or flicked, with friction."""

    default_speed = 0.02
    speed_range = (0.002, 1.0)
    MODULES = (FIELD, SOLVED, COPPER, MOTOR)

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        p = self.params
        self.mag, self.feed, self.current = str(p["along"]), p["feed"], float(p["coil_current"])
        self.friction, self.from_, self.rpm = 1e-3 * float(p["friction"]), float(p["release"]), float(p["flick"])
        self.end = float(p["run_s"])
        self.ct, self.com = C.torque(self.mag), C.commutator(self.feed)
        self.run = C.run(self.mag, self.current, self.feed, self.friction, math.radians(self.from_), self.rpm * C.DM.RPM, self.end)
        th0 = math.radians(self.from_)
        self.half, self.turn = self.run.time_at(th0 + math.pi), self.run.time_at(th0 + 2 * math.pi)
        last = self.run.rest["theta"] if self.run.rest else float(self.run.theta[-1])
        self.rest = None if self.run.rest is None else float(self.run.t[-1])
        self.turns = (last - th0) / (2 * math.pi)
        ev = [(self.half, "half", T("half a turn")), (self.turn, "turn", T("a whole turn")),
              (self.rest, "rest", T("it stands still")), (self.end, "end", T("the end of the run"))]
        self._events = sorted((e for e in ev if e[0] is not None and e[0] <= self.end + 1e-12), key=lambda e: e[0])
        self._k = 0

    def advance(self, t_target):
        self.t = float(t_target)
        while self._k < len(self._events) and self._events[self._k][0] <= self.t + 1e-9:
            t, kind, text = self._events[self._k]
            self.emit({"type": "event", "kind": kind, "t": float(t), "text": text, "data": {}})
            self._k += 1

    def next_event_time(self):
        return self._events[self._k][0] if self._k < len(self._events) else None

    def frame(self):
        t = min(self.t, self.end)
        if self.rest is not None and t >= self.rest:
            th, w = self.run.rest["theta"], 0.0
        else:
            a, b = self.run.at([t])
            th, w = float(a[0]), float(b[0])
        s = 1.0 if self.com is None else float(self.com.sign(th))
        i = s * self.current + 0.0
        deg = math.degrees(th)
        f0, f1 = _side_forces(self.mag, deg)
        T_ = i * float(self.ct.dPsi(th))
        meas = {"release": self.from_, "flick": self.rpm, "brush": C.FEEDS[self.feed] or 0.0, "theta": _r(deg, 6), "turned": _r((deg - self.from_) / 360.0, 5),
                "rpm": _r(w / C.DM.RPM, 5), "T": _r(1e3 * T_), "i": i,
                "t_half": _r(1e3 * self.half, 5) if self.half is not None and t >= self.half else None,
                "t_turn": _r(1e3 * self.turn, 5) if self.turn is not None and t >= self.turn else None,
                "turns": _r(self.turns, 4) if t >= self.end - 1e-9 or (self.rest is not None and t >= self.rest) else None}
        notes = {}
        for key, x in (("t_half", self.half), ("t_turn", self.turn)):
            if meas[key] is None:
                notes[key] = T("not reached") if x is None else T("not yet")
        if meas["turns"] is None:
            notes["turns"] = T("the run is not over")
        q = _r(th, 9)
        out = {"meas": meas, "bodies": {"Ar": {"theta": q, "i": i}, "Cm": {"theta": q},
                                        "F0": {"v": [_r(i * f0[0]), _r(i * f0[1])]}, "F1": {"v": [_r(i * f1[0]), _r(i * f1[1])]}}}
        if notes:
            out["meas_note"] = notes
        return out, {}

    def header(self):
        t = np.linspace(0.0, self.end, 201)
        if self.rest is not None:
            t = t[t <= self.rest]
        th, w = self.run.at(t)
        bench = {"kind": "start", **_coil_bench(self.mag), "feed": self.feed, "brush": C.FEEDS[self.feed],
                 "trace": {"t": _list(1e3 * t, 5), "turned": _list((np.degrees(th) - self.from_) / 360.0, 5)}, "end": 1e3 * self.end}
        meas = [{"id": "release", "label": T("Let go at an angle of"), "unit": "°"},
                {"id": "flick", "label": T("Flicked with"), "unit": "rpm"},
                {"id": "brush", "label": T("Brushes turned by"), "unit": "°"},
                {"id": "theta", "label": T("Angle of the coil's normal from the field"), "unit": "°"},
                {"id": "turned", "label": T("Turned since the start"), "unit": ""},
                {"id": "T", "label": T("Torque on the coil (+ counterclockwise)"), "unit": T("mN·m")},
                {"id": "i", "label": T("Current in the coil (+ right-handed about the normal)"), "unit": "A"},
                {"id": "t_half", "label": T("The first half turn took"), "unit": "ms"},
                {"id": "t_turn", "label": T("The first turn took"), "unit": "ms"},
                {"id": "turns", "label": T("Turns made in the whole run"), "unit": ""}]
        ap = [*COIL_APPROX,
              T("the armature: a block of 10 g with its copper, {j:.1f} g·cm²; a friction of {f:.1f} mN·m (assumed): how fast the "
                "motor finally runs hangs on it, so no speed is offered", j=1e7 * C.inertia(), f=1e3 * self.friction)]
        return self._head(FEED_TEXT[self.feed], T("The coil let go at {a:.0f}° from the dead point; {c:g} A.", a=self.from_,
                                                  c=self.current), bench, meas, ap)

    def after_header(self):
        led = self.run.ledger
        scale = max(abs(led["work"]), abs(led["friction"]), 1e-9)
        self._check("ledger", T("the work of the forces accounted for"), _r(led["residual"] / scale, 3), None, "",
                    T("the magnetic forces' work less the coil's motion and the friction, as a share of the largest of them"),
                    ok=abs(led["residual"]) < 1e-6 * scale)


def _side_forces(mag, deg):
    """The side forces per ampere between the computed angles (every 5°), linearly: they are only drawn as arrows; the torque of a
    run is ``CoilTorque``'s."""
    a = deg % 360.0
    k = math.floor(a / STEP)
    u = a / STEP - k
    p, q = (np.array(C.side_forces(mag, float((STEP * j) % 360))) for j in (k, k + 1))
    v = (1 - u) * p + u * q
    return v[0], v[1]


# --- D: the motor lifts a weight --------------------------------------------------------------------------------------------
class HoistSimulation(_Base):
    """The motor switched on at t = 0 lifts the weight by 0.80 m."""

    STALL = 2.0                                                    # s shown of a motor that does not turn
    MODULES = (GRAVITY, MOTOR, ELECTRIC)

    @classmethod
    def check_params(cls, params):
        if int(params.get("mass_g", 100)) not in H.DISCS:
            raise Refusal(T("the kit has no such set of slotted weights"), T("choose the mass from the list"))

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        p = self.params
        self.V, self.mass, self.warm = float(p["voltage"]), int(p["mass_g"]), float(p["warmer"])
        self.run = r = H.lift(self.V, self.mass, self.warm)
        self.motor = H.motor(self.warm)
        self.end = self.STALL if r.stalled else float(r.time)
        self.default_speed = 1.0 if self.end >= 2.0 else 0.25
        self.shown = [] if r.stalled else H.displays(r, self.V)
        if r.stalled:
            a = MM.read_dc([0.0, 1.0], [self.V / self.motor.R] * 2, quantity="A", terminal="A", response=False)
            b = MM.read_dc([0.0, 1.0], [self.V] * 2, quantity="V", response=False)
            self.shown = [(0.25 * k, a, b) for k in range(1, 9)]
        self.band, self.rband = H.eta_band(self.V, self.mass), H.radius_band(self.V, self.mass)
        self.eta = H.steady_eta(self.motor, self.V, self.mass)
        ev = [(self.end, "end", T("the motor stands: the weight is too heavy for it") if r.stalled else T("the weight is up"))]
        if not r.stalled:
            ev.append((float(r.t_start), "off", T("the weight leaves the table")))
        self._events = sorted(ev, key=lambda e: e[0])
        self._k = 0

    advance = StartSimulation.advance
    next_event_time = StartSimulation.next_event_time

    def _at(self, t):
        if self.run.stalled:
            q = float(self.run.t[-1])
            i = float(self.run.at(t)[0]) if t < q else self.V / self.motor.R
            return i, 0.0, 0.0
        i, w, x = self.run.at(min(t, self.end))
        return float(i), float(w), float(x)

    def frame(self):
        t = min(self.t, self.end)
        i, w, x = self._at(t)
        k = sum(1 for d in self.shown if d[0] <= t + 1e-9)
        a, u = (self.shown[k - 1][1], self.shown[k - 1][2]) if k else (None, None)
        done = t >= self.end - 1e-9
        h, r = H.HEIGHT, H.RADIUS
        lifted = 1e-3 * self.mass * K.G * x
        meas = {"U_set": self.V, "mass": float(self.mass), "t": _r(t, 5), "x": _r(100 * x, 5), "v": _r(100 * w * r, 5), "I": _r(i, 5),
                "I_A": None if a is None else a.shown, "I_err": None if a is None else _r(a.err_high, 3),
                "U_V": None if u is None else u.shown, "U_err": None if u is None else _r(u.err_high, 3),
                "eta_s": _r(100 * self.eta, 4), "eta_lo": _r(100 * self.band[0], 4), "eta_hi": _r(100 * self.band[1], 4),
                "eta_r9": _r(100 * self.rband[0], 4), "eta_r5": _r(100 * self.rband[1], 4),
                "eta": _r(100 * self.run.eta, 4) if done and not self.run.stalled else (0.0 if done else None),
                "time": _r(self.end, 5) if done and not self.run.stalled else None, "h": 100 * h if not self.run.stalled else 0.0,
                "W": _r(lifted, 5), "E": _r(self._electrical(t), 5)}
        notes = {}
        for q in ("I_A", "I_err", "U_V", "U_err"):
            if meas[q] is None:
                notes[q] = T("the meter's first display comes after a quarter of a second")
        if self.run.stalled:                                       # on the way up the stopwatch has no reading yet: «—»
            notes["time"] = T("stays on the table")
        if meas["eta"] is None:
            notes["eta"] = T("not yet up")
        ang = -x / r                                               # the thread hangs at the drum's left edge: clockwise winds it up
        im = _r(i, 5)
        iv = round(self.V / MM.d["R_in"], 9)                       # the voltmeter's own current, so that the drawn currents add up
        ia = round(im + iv, 9)
        out = {"meas": meas, "bodies": {"W": {"d": [0.0, _r(x, 6)]}, "D": {"phi": _r(math.fmod(ang, 2 * math.pi), 6)},
                                        "Di": {"phi": _r(math.fmod(ang, 2 * math.pi), 6)}},
               "circuit": {"i": {"GS": -ia, "M": im, "AM": ia, "VM": iv}, "v": {}, "t": t},
               "readings": {"AM": "—" if a is None else f"{a.text} A", "VM": "—" if u is None else f"{u.text} V"}}
        if notes:
            out["meas_note"] = notes
        return out, {}

    def _electrical(self, t):
        """V∫I dt up to t (J)."""
        if t <= 0:
            return 0.0
        if self.run.stalled:
            return self.V * self.V / self.motor.R * t
        s = np.unique(np.concatenate([np.linspace(0, t, 400), self.run.t[self.run.t < t], [t]]))
        return self.V * float(np.trapezoid(self.run.at(s)[0], s))

    def header(self):
        r = self.run
        t = np.linspace(0.0, self.end, 161)
        if not r.stalled:
            t = np.unique(np.concatenate([t, np.linspace(0, min(self.end, 0.15), 60)]))
        s = [self._at(x) for x in t]
        ln = H.lines(self.V, self.warm)
        led = r.ledger
        if r.stalled:
            e = self.V * self.V / self.motor.R * self.end
            led = {"electrical": e, "heat": e, "friction": 0.0, "lifted": 0.0, "kinetic": 0.0}
        bench = {"kind": "hoist", "V": self.V, "mass": self.mass, "hanger": 10, "discs": list(H.DISCS[self.mass]), "radius": H.RADIUS,
                 "height": H.HEIGHT, "stalled": r.stalled, "end": self.end,
                 "trace": {"t": _list(t, 5), "I": _list([q[0] for q in s], 4), "x": _list([q[2] for q in s], 4)},
                 "shown": [[_r(a, 4), b.shown] for a, b, _ in self.shown],
                 "lines": {"m": _list(ln["m"], 4), "I": _list(ln["I"], 4), "v": _list(100 * ln["v"], 4), "eta": _list(100 * ln["eta"], 4)},
                 "steady": None if r.steady is None else {"I": _r(r.steady.I, 5), "v": _r(100 * r.steady.omega * H.RADIUS, 5),
                                                          "eta": _r(100 * self.eta, 5)},
                 "ledger": {k: _r(led[k], 5) for k in ("electrical", "heat", "friction", "lifted", "kinetic")},
                 "band": [_r(100 * x, 4) for x in self.band], "greatest": _r(H.greatest_mass(self.V, self.warm), 4)}
        net = {"GS": ["p", "0"], "M": ["p", "q"], "AM": ["q", "0"], "VM": ["p", "q"]}
        meas = [{"id": "x", "label": T("Height of the weight"), "unit": "cm"},
                {"id": "v", "label": T("Its speed"), "unit": "cm/s"},
                {"id": "I", "label": T("Current"), "unit": "A"},
                {"id": "I_A", "label": T("Ammeter"), "unit": "A", "sigma": "I_err"},
                {"id": "U_V", "label": T("Voltmeter"), "unit": "V", "sigma": "U_err"},
                {"id": "t", "label": T("Time after the switch is closed"), "unit": "s"},
                {"id": "time", "label": T("The lift took"), "unit": "s"},
                {"id": "eta", "label": T("Efficiency of the whole lift"), "unit": "%"},
                {"id": "eta_s", "label": T("Efficiency in steady motion"), "unit": "%"},
                {"id": "eta_lo", "label": T("Least steady efficiency by the sheet"), "unit": "%"},
                {"id": "eta_hi", "label": T("Most steady efficiency by the sheet"), "unit": "%"},
                {"id": "eta_r9", "label": T("Steady efficiency, drum radius 9 mm"), "unit": "%"},
                {"id": "eta_r5", "label": T("Steady efficiency, drum radius 5 mm"), "unit": "%"},
                {"id": "W", "label": T("Work done on the weight"), "unit": "J"},
                {"id": "E", "label": T("Work of the current"), "unit": "J"},
                {"id": "U_set", "label": T("Voltage set on the supply"), "unit": "V"},
                {"id": "mass", "label": T("The weight with its holder"), "unit": "g"},
                {"id": "h", "label": T("Ruler: the height of the lift"), "unit": "cm"}]
        lo, hi = H.r_band()
        ap = [T("the motor: from two printed lines of its sheet (12 V: 5800 turns a minute at 0.08 A without a load; 4750 at 0.35 A), "
                "a constant friction; the sheet's rounding and a friction that grows with the speed leave the efficiency open "
                "within the band shown"),
              T("assumed, not printed: the drum's radius, 7 mm (from the maker's photograph, 5–9 mm), and the winding's resistance, "
                "{r:.2f} Ω, which the sheet's rounding leaves open within {lo:.2f}–{hi:.2f} Ω", r=H.motor().R, lo=lo, hi=hi),
              T("a thread without weight or stretch; the winding does not warm during a lift; the rotor's inertia, {j:.0f} g·cm², "
                "and its inductance, 3 mH, are assumed (with twice the inertia a lift takes up to {p:d} % longer; the steady motion does "
                "not depend on either)", j=1e7 * H.J, p=9),
              T("the maker's experiment runs this motor at 4 to 6 V, «otherwise the weight plate is pulled up too quickly»; the "
                "motor's own page prints 6 to 24 V: below 6 V the experiment's page is what these runs rest on")]
        h = self._head(T("{v:g} V, {m:d} g", v=self.V, m=self.mass),
                       T("A 12 V motor winds up a thread and lifts a weight by 0.80 m from the table."), bench, meas, ap)
        h[0]["circuit"] = {"netlist": net, "slots": {}}
        return h

    def after_header(self):
        led = self.run.ledger
        self._check("ledger", T("the energy accounted for"), _r(led["residual"] / led["electrical"], 3), None, "",
                    T("the current's work less the heat, the friction, the weight's energy and what still moves, as a share of the "
                      "current's work"), ok=abs(led["residual"]) < 1e-7 * led["electrical"])
        m = H.motor()
        q = m.predict()
        self._check("sheet", T("the motor's torque at its best point"), _r(1e3 * q["torque"]["model"], 4), 1e3 * H.SHEET["torque"], "mN·m",
                    T("computed from the sheet's speeds and currents, against the torque it prints"), tol=0.02)
        if self.run.steady is not None:
            M = 1e-3 * self.mass * K.G * H.RADIUS
            I = (M + m.with_loss("constant").dry) / m.k if self.warm == 0 else self.run.steady.I
            self._check("current", T("the steady current"), _r(self.run.steady.I, 5), _r(I, 5), "A",
                        T("the torque of the weight and the friction over the motor's constant: it does not depend on the voltage"),
                        tol=1e-9)


# --- E: the electron beam ---------------------------------------------------------------------------------------------------
SET_TEXT = {"north": T("the coils' axis to the north"), "south": T("the coils' axis to the south"),
            "reversed": T("the coils' current reversed"), "opposed": T("one coil the wrong way round")}
BEAM_APPROX = [
    T("the field of the two wound coils ({n:d} turns each, radii 143.5–155.5 mm, 150 mm apart) and the Earth's field in Moscow "
      "({h:.1f} µT along the ground, {z:.1f} µT down), the coils' axis on the magnetic meridian", n=E.COILS["turns"],
      h=1e6 * E.earth()[0], z=1e6 * E.earth()[1]),
    T("the electrons: all with the energy of the accelerating voltage, leaving the gun straight; no collisions, no field inside the "
      "gun; the gun 60 mm below the coils' centre (assumed)"),
    T("the beam is drawn evenly bright: how bright it is, is not computed; beyond the bulb's wall there is no beam"),
    T("the positive charge for comparison: +e, with the electron's mass and speed")]
OPPOSED_APPROX = T("one coil the wrong way round: the coils' fields cancel in the middle only; at the gun, 60 mm off the axis, a field "
                   "along the radius is left, and it pushes the beam out of the picture's plane")


def _beam_meas(p, U, current, arrangement):
    """The readings of one state of the beam and their reasons."""
    d = p["diameter"]
    e = LabSupply("threeb_1003308", "500V").display(U)
    a, da = ammeter(current)
    v87 = MM.read_dc([0.0, 1.0], [U, U], quantity="V", response=False)
    meas = {"U": U, "U_err": e["error"], "U87": v87.shown, "U87_err": _r(v87.err_high, 3), "cur": current,
            "I_A": a, "I_err": _r(da, 3), "v": _r(1e-6 * p["v"], 5), "B": _r(1e3 * p["B"], 5),
            "d": _r(1e3 * d, 6) if d is not None else None, "T": _r(1e9 * p["turn"], 5) if p["turn"] else None,
            "F": _r(1e15 * float(np.linalg.norm(p["F"])), 4), "zg": _r(1e3 * float(p["hit"][2]), 3) if p["hit"] is not None else None,
            "drift": p["drift"]}
    notes = {}
    if d is None:
        notes["d"] = T("it meets the glass first")
    if meas["zg"] is None:
        notes["zg"] = T("it does not meet the glass")
    if meas["T"] is None:
        notes["T"] = T("no whole turn")
    return meas, notes


def _beam_drawn(p, every: int = 1, places: int = 2):
    """What the picture takes of one path: its points and its end (mm); at one place of it the velocity (10⁶ m/s) and the force
    (10⁻¹⁵ N), each [right, up, towards the viewer]."""
    return {"p": _pairs(p["r"][::every, :2], places=places), "closed": p["closed"],
            "hit": None if p["hit"] is None else _pairs([p["hit"][:2]], places=places)[0],
            "at": _pairs([p["at"][:2]])[0], "v": _list(1e-6 * p["vel"], 4), "F": _list(1e15 * _nil(p["F"], np.linalg.norm(p["F"])), 4)}


class BeamSimulation(_Static):
    """The beam at one voltage and one coil current."""

    MODULES = BEAM

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        p = self.params
        self.U, self.set = float(p["anode"]), p["coils"]
        # a mark is set in Lab work only: Explore has no control of it
        self.mark, self.current = float(p["mark_mm"]) if p["bench"] == "beam_steps" else 0.0, float(p["beam_current"])
        self.p = E.path(self.U, self.current, self.set)
        meas, notes = _beam_meas(self.p, self.U, self.current, self.set)
        if self.mark:
            d = meas["d"]
            meas |= {"mark": self.mark, "r": self.mark / 2, "off": _r(d - self.mark, 5) if d is not None else None}
            if d is None:
                notes["off"] = notes["d"]
        q = E.path(self.U, self.current, self.set, positive=True)
        self.out = {"meas": meas, **({"meas_note": notes} if notes else {}),
                    "beam": {**_beam_drawn(self.p), "pos": {k: v for k, v in _beam_drawn(q, 2, 1).items() if k in ("p", "hit")}}}

    def header(self):
        s, north = E.SETS[self.set]
        bench = {"kind": "beam", "U": self.U, "i": self.current, "signs": list(s), "north": north, "gun": 1e3 * E.GUN_Y,
                 "bulb": 1e3 * E.BULB, "marks": [1e3 * m for m in E.MARKS], "coil_r": 149.5, "mark": self.mark}
        meas = _beam_table()
        if self.mark:
            meas += [{"id": "off", "label": T("The beam above the mark"), "unit": "mm"},
                     {"id": "mark", "label": T("The mark: the circle's width"), "unit": "mm"},
                     {"id": "r", "label": T("The circle's radius at the mark"), "unit": "mm"}]
        return self._head(SET_TEXT[self.set], T("Electrons from a gun of {u:g} V in a bulb between two coils; a trace of gas shows "
                                                "their path.", u=self.U), bench, meas, _beam_approx(self.set))

    def after_header(self):
        p = self.p
        self._check("speed", T("the electrons' speed along the path"), p["drift"], None, "",
                    T("the largest change of the speed over the path, as a share: a magnetic force does no work"), ok=p["drift"] < 1e-7)
        if p["diameter"] is not None and self.set in ("north", "south") and p["closed"]:
            v, B = p["v"], p["B"]
            g = 1 / math.sqrt(1 - (v / 299792458.0) ** 2)
            self._check("circle", T("the circle's width in an even field"), _r(1e3 * p["diameter"], 5),
                        _r(2e3 * g * v / (E.EM * B), 5), "mm",
                        T("the computed path against 2mv/(eB) with B in the middle: the real field falls off towards the bulb's wall"),
                        info=True)


class BeamSteps(_Stepped):
    """The same at the steps of the current's knob, 0.02 A each, on both sides of where the beam passes the mark."""

    KIND, PARAM, VARIES = BeamSimulation, "beam_current", ("i",)

    @classmethod
    def steps(cls, params):
        mid = round(E.crossing(float(params["anode"]), 1e-3 * float(params["mark_mm"])) / 0.02)
        return [round(0.02 * (mid + k), 2) for k in range(-5, 6)]


def _beam_approx(arrangement):
    return [*BEAM_APPROX, OPPOSED_APPROX] if arrangement == "opposed" else BEAM_APPROX


def _beam_table():
    return [{"id": "d", "label": T("The circle's width above the gun"), "unit": "mm"},
            {"id": "v", "label": T("The electrons' speed (constant along the path)"), "unit": T("thousand km/s")},
            {"id": "F", "label": T("Force on the electron, at the arrow"), "unit": T("10⁻¹⁵ N")},
            {"id": "T", "label": T("Time of one turn"), "unit": "ns"},
            {"id": "B", "label": T("B in the middle, with the Earth's"), "unit": "mT"},
            {"id": "zg", "label": T("Out of the picture's plane by the glass (+ towards you)"), "unit": "mm"},
            {"id": "cur", "label": T("Coil current"), "unit": "A"},
            {"id": "I_A", "label": T("Ammeter: the coil current"), "unit": "A", "sigma": "I_err"},
            {"id": "U", "label": T("Accelerating voltage, the supply's own voltmeter"), "unit": "V", "sigma": "U_err"},
            {"id": "U87", "label": T("Accelerating voltage, Fluke 87V"), "unit": "V", "sigma": "U87_err"}]


class SweepSimulation(_Base):
    """The beam at 300 V while the coil current rises evenly (the recording «The beam closes into a circle»)."""

    I_END, T_END = 2.70, 27.0
    MODULES = BEAM

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        self.U, self.set = float(self.params["anode"]), self.params["coils"]

    def frame(self):
        i = round(min(self.I_END, self.I_END * self.t / self.T_END), 6)
        p = E.path(self.U, i, self.set)
        meas, notes = _beam_meas(p, self.U, i, self.set)
        out = {"meas": meas, "beam": {**_beam_drawn(p, 2, 1), "i": _r(i, 4)}}
        if notes:
            out["meas_note"] = notes
        return out, {}

    def header(self):
        s, north = E.SETS[self.set]
        bench = {"kind": "beam", "U": self.U, "i": 0.0, "signs": list(s), "north": north, "gun": 1e3 * E.GUN_Y, "bulb": 1e3 * E.BULB,
                 "marks": [1e3 * m for m in E.MARKS], "coil_r": 149.5, "mark": 0.0, "sweep": True}
        return self._head(T("The coil current is raised"), T("Electrons from a gun of {u:g} V in a bulb between two coils; a trace "
                                                            "of gas shows their path.", u=self.U), bench, _beam_table(),
                          _beam_approx(self.set))


# --- F: two wires -----------------------------------------------------------------------------------------------------------
class WiresSimulation(_Static):
    """Two parallel wires, the lower one on a force sensor."""

    MODULES = (FIELD, ELECTRIC)

    @classmethod
    def check_params(cls, params):
        if float(params.get("distance_mm", 5.0)) <= 1e3 * K.WIRES["d"]:
            raise Refusal(T("the wires would touch: they are 2 mm thick"), T("set them more than 2 mm apart, centre to centre"))

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        p = self.params
        self.I, self.r = float(p["wire_current"]), 1e-3 * float(p["distance_mm"])
        self.zero = 1e-3 * float(p["zero_mm"])                     # the scale's zero set this much too high
        s1, s2 = {"same": (1, 1), "back": (-1, -1), "opposite": (1, -1)}[p["currents"]]
        self.i1, self.i2 = s1 * self.I, s2 * self.I                # the upper, the lower wire; + into the screen (east)
        self.lab = bool(p["on_sensor"])
        self.Fw = W.force(self.i1, self.i2, self.r)
        self.Fe = W.earth(self.i2) if self.lab else 0.0
        self.Fi = W.infinite(self.i1, self.i2, self.r)
        rd = W.sensor(self.Fw + self.Fe)
        f = 1e3 * self.Fw
        scale = 1e3 * self.r - 1e3 * K.WIRES["d"] - 1e3 * self.zero
        self.out = {
            "meas": {"cur": self.I, "I_err": _r(W.supply_error(self.I), 3), "r": 1e3 * self.r, "scale": _r(scale, 5), "dia": 1e3 * K.WIRES["d"],
                     "F": _r(f), "Fi": _r(1e3 * self.Fi), "ratio": _r(self.Fw / self.Fi, 5), "Fs": _r(1e3 * rd["shown"], 5), "Fe": _r(1e3 * self.Fe, 4)},
            "bodies": {"A": {"i": self.i1}, "Bw": {"i": self.i2}, "FA": {"v": [0.0, _r(-self.Fw)]},
                       "FB": {"v": [0.0, _r(self.Fw)]}, "As": {"i": self.i1}, "Bs": {"i": self.i2}}}

    def header(self):
        view = 0.026
        rs = np.linspace(3e-3, 22e-3, 39)
        bench = {"kind": "wires", "curve": {"r": _list(1e3 * rs, 4), "F": _list([1e3 * W.force(self.i1, self.i2, x) for x in rs]),
                                            "Fi": _list([1e3 * W.infinite(self.i1, self.i2, x) for x in rs])}, "r": self.r, "d": K.WIRES["d"], "L": K.WIRES["L"], "i": [self.i1, self.i2], "view": view, "F_max": 0.0065,
                 "lines": _thin_lines(self.i1, self.i2, self.r, view), "lab": self.lab}
        meas = [{"id": "F", "label": T("Force on the lower wire (+ towards the other)"), "unit": MU},
                {"id": "Fi", "label": T("The same stretch of endless wires"), "unit": MU},
                {"id": "ratio", "label": T("The first over the second")},
                {"id": "Fs", "label": T("Force sensor (+ up)"), "unit": MU},
                {"id": "cur", "label": T("Current in each wire"), "unit": "A", "sigma": "I_err"},
                {"id": "r", "label": T("Distance of the wires' centres"), "unit": "mm"},
                {"id": "scale", "label": T("The stand's scale (0 where the wires touch)"), "unit": "mm"},
                {"id": "dia", "label": T("Micrometer: the wire's diameter"), "unit": "mm"}]
        if self.lab:
            meas.append({"id": "Fe", "label": T("The Earth's field alone would give (+ up)"), "unit": MU})
        ap = [T("two straight wires of 0.30 m, the currents along their axes; the wires that lead the current to the upper one are left out "
                "(0.2 m straight up from its ends they would take 5 % off at 5 mm and 13 % at 20 mm)"),
              T("the supply holds the current; its own display, all that a set-up without another ammeter has, is known to ±0.34 A at "
                "20 A (assumed from a supply of the same ratings: the maker prints none)")]
        if self.lab:
            ap.append(T("the wires lie east–west in Moscow, the current one way going east: the Earth's field ({h:.1f} µT along the "
                        "ground) pushes the lower wire up or down as well", h=1e6 * E.earth()[0]))
        else:
            ap.append(T("the Earth's field is left out here; Lab work has it"))
        return self._head(WAYS_TEXT[self.params["currents"]],
                          T("Two parallel wires, {r:g} mm between their centres, {i:g} A in each.", r=1e3 * self.r, i=self.I), bench, meas, ap)

    def after_header(self):
        from lfphys.core.em import magnetic_field as mf  # noqa: PLC0415
        w = mf.Filament([(0.0, -W.L / 2, 0.0), (0.0, W.L / 2, 0.0)], self.i2)
        up = mf.Filament([(0.0, -W.L / 2, self.r), (0.0, W.L / 2, self.r)], self.i1)
        q = float(mf.force_on_current(w, up).F[2])
        self._check("path", T("the force by the other wire's field"), _r(1e3 * self.Fw), _r(1e3 * q), MU,
                    T("the closed form for two finite wires against I dl × B over the lower one in the field of the upper"), tol=1e-7)


class WiresSteps(_Stepped):
    """The same at 4 to 20 A."""

    KIND, PARAM, VARIES = WiresSimulation, "wire_current", ("i",)

    @classmethod
    def steps(cls, params):
        return [4.0, 8.0, 12.0, 16.0, 20.0]


WAYS_TEXT = {"same": T("Both currents one way"), "back": T("Both currents reversed"), "opposite": T("The currents opposite")}


def _thin_lines(i1, i2, r, view):
    """The section's field lines in mm, their points thinned for the drawing (a chord within 0.03 mm of the curve)."""
    from .engine.tables import _simplify  # noqa: PLC0415
    out = []
    for X in W.section_lines(i1, i2, r, view):
        if len(X) > 2:
            h = len(X) // 2                                        # a closed line has no two ends to draw a chord between
            X = np.concatenate([_simplify(X[:h + 1], 3e-5), _simplify(X[h:], 3e-5)[1:]])
        out.append(_pairs(X if i1 > 0 else X[::-1]))               # the points follow B, for the arrowheads
    return out


# --- B: the conductor swing -------------------------------------------------------------------------------------------------
class SwingSimulation(_Base):
    """3B's swing: the current on, larger, reversed (the recording «The wire swings»)."""

    MODULES = (FIELD, SOLVED, GRAVITY)

    # each step 0.2 s before its caption (viz.RECORDINGS): a picture stopped at a caption shows the current it names
    STEPS = ((1.8, 0.5), (6.8, 1.0), (11.8, 2.0), (16.8, 6.0), (21.8, -1.0))
    T_END = 27.0

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        self.sol, self.current = S.run(self.STEPS, self.T_END + 0.5)
        self.rest = [(t, i, S.rest(i)) for t, i in self.STEPS]
        self._k = 0

    def advance(self, t_target):
        self.t = float(t_target)
        while self._k < len(self.STEPS) and self.STEPS[self._k][0] <= self.t + 1e-9:
            t, i = self.STEPS[self._k]
            self.emit({"type": "event", "kind": "current", "t": t, "text": T("the current: {i:g} A", i=i), "data": {"i": i}})
            self._k += 1

    def frame(self):
        t = min(self.t, self.T_END)
        th = float(self.sol(t)[0])
        i = float(self.current(t))
        f = i * float(S.per_ampere(th))
        x = K.SWING["s"] * math.sin(th)
        tau = (math.cos(th), math.sin(th))                          # along the arc: to the right, up
        near = float(S.per_ampere(th) / S.per_ampere(0.0))
        return {"meas": {"I": _r(i, 5), "x": _r(1e3 * x, 5), "F": _r(1e3 * f, 5), "field": _r(100 * near, 4)},
                "bodies": {"W": {"theta": round(th, 7) + 0.0, "i": _r(i, 5)}, "F": {"v": [_r(f * tau[0]), _r(f * tau[1])]}}}, {}

    def header(self):
        k = K.MAGNET_3B
        bench = {"kind": "swing", "s": K.SWING["s"], "gap": k["gap"], "pole": [k["pole"][1], k["pole_thick"]], "ndfeb": [k["ndfeb_d"], k["ndfeb_l"]],
                 "inner": k["inner"], "iron": k["iron"], "base": k["base"], "wide": k["wide"], "F_max": 0.012, "x_max": 0.030,
                 "lines": K.tables()["swing"]["50"]["lines"]}
        meas = [{"id": "I", "label": T("Current (+ away from you)"), "unit": "A"},
                {"id": "x", "label": T("The wire's deflection (+ out of the magnet)"), "unit": "mm"},
                {"id": "F", "label": T("Force along its path"), "unit": MU},
                {"id": "field", "label": T("Force per ampere, of that in the middle"), "unit": "%"}]
        lo, hi = K.BR_3B_BAND
        ap = [T("the magnet's field: solved in three dimensions with its iron and its pole pieces (50 mm along the wire); the remanence, "
                "{b:.2f} T, is set to the force the maker measured and lies in the maker's {lo:.1f}–{hi:.1f} T", b=K.br_3b(), lo=lo, hi=hi),
              T("the swing: a wire of 6.23 g on strands of 200 mm without weight, as the maker's sheet takes it; how fast it settles is "
                "assumed")]
        return self._head(T("A wire on two strands in the gap of a magnet"),
                          T("The wire is seen along itself, between the pole pieces; the field in the gap points up."), bench, meas, ap)

    def after_header(self):
        for pole, slope in ((50, K.sheet_slope(50)), (20, K.sheet_slope(20))):
            self._check(f"sheet{pole}", T("the force per ampere, pole pieces {p:d} mm wide", p=pole), _r(1e3 * float(S.per_ampere(0.0, pole)), 5),
                        _r(1e3 * slope, 5), "mN/A",
                        T("the solved field at one remanence against the maker's table (it was set at 50 mm: only 20 mm is a check)"),
                        tol=0.05, info=pole == 50)
