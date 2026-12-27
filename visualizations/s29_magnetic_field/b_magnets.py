# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S29's magnet benches: ``MagnetsBench`` — two bar magnets under a card, or one (Explore «Magnets»); ``BalanceBench`` — the
force between them on a balance, an axis screen over the gap (Lab work part 2); ``PiecesBench`` — magnets joined and cut
(Lab work part 3)."""

from __future__ import annotations

import math

import numpy as np

from lfphys.core.em import magnetic_field as mf
from lfphys.i18n import T
from lfphys.theories.models.instruments_mechanical import TopPanBalance
from lfviz.errors import Refusal

from .base import Bench, r_
from .engine import coil as C
from .engine import kit as K
from .engine import lines as LN
from .engine import magnets as G
from .engine import maps as M

MT, NEWTON = T("mT"), T("N")
ENGINE = ["theories.models.permanent_magnet", "core.em.magnetic_field", "theories.models.iron_filings"]
ARRANGEMENT_NAMES = {
    "ns": T("end to end, N to S"), "nn": T("end to end, N to N, brought near for the first time"),
    "nn_after": T("end to end, N to N, after they were pushed together"),
    "alike": T("side by side, like poles together, for the first time"),
    "alike_after": T("side by side, like poles together, after they were pushed together"),
    "opposite": T("side by side, opposite poles together")}
PIECE_NAMES = {
    "one": T("one bar"), "end2": T("two bars end to end, N to S"), "side2": T("two side by side, like poles together"),
    "flat2": T("two flat on flat, like poles together"), "opposite2": T("two side by side, opposite poles together"),
    "half": T("one half of a cut bar"), "halves": T("the two halves put together again"), "quarter": T("one quarter"),
    "taken": T("one bar taken out of a like-poled pair")}
WAYS = {"held": T("fastened to the block, with the ballast"), "no_ballast": T("fastened to the block, no ballast"),
        "loose": T("the bar only stood on the block")}
PAIRS = {"attract": T("N to S"), "repel": T("N to N, for the first time"), "repel_after": T("N to N, after they were pushed together")}
AS_PAIR = {"attract": "ns", "repel": "nn", "repel_after": "nn_after"}
#: where the Hall probe of Lab work part 3 stands (mm beyond the end)
PROBE_AT = (30.0, 35.0, 40.0, 45.0, 50.0, 55.0, 60.0)
LAB_GAPS = (5.0, 6.0, 7.0, 8.0, 10.0, 12.0, 15.0, 20.0, 25.0, 30.0, 40.0, 50.0)

GRADE = {
    "alnico": T("the AlNiCo bar's own curve is not known: it is taken from another maker's typical cast Alnico 5, a hypothesis until "
                "a real bar is measured; beside it stands the same for a sintered Alnico 5"),
    "ferrite": T("a ferrite bar of this size magnetised along its length is made to order: the kits do not sell one; its curve is "
                 "a maker's Y30"),
    "ndfeb": T("a neodymium bar of this size magnetised along its length is made to order: the kits do not sell one; its curve is "
               "a maker's N42, a straight line down to −860 kA/m")}
NO_EARTH = T("the Earth's field is left out here: nearly everywhere on this card the magnets' own field is the stronger one")
NO_EARTH_PULL = T("the Earth's field is left out: over so small a place it is even, and an even field turns a magnet but does not pull it")


def jumped(F: float):
    """What stands in place of the force once the magnet has jumped: it is not the one at that gap any more."""
    return T("not computed after the jump; at this place {F:.3g} N lifted it", F=F)


def across(bars, far: float = G.BEFORE) -> float:
    """B (T) across the bars' axis ``far`` beyond their right end: all there is of it beside a pair with opposite poles together."""
    return abs(float(mf.Field(list(bars)).B((G.east_end(bars) + far, 0.0, 0.0))[1]))


def _bars(bars) -> list:
    """The bars as the view draws them: centre, length, width, which way the north pole looks (mm would lose nothing)."""
    return [{"c": [round(float(v), 6) for v in b.centre], "L": round(float(b.size[2]), 6), "W": round(float(b.size[1]), 6),
             "north": round(math.degrees(math.atan2(b.axis[1], b.axis[0])))} for b in bars]


class _OnTheCard(Bench):
    """What the two screens with a card share."""

    def picture(self, bars):
        m, r = G.card_map(bars), self.rods
        self.emit({"type": "data", "t": self.t, "what": "map"}, M.pack(m["B"][..., 0], m["B"][..., 1], np.zeros(m["B"].shape[:2], bool)))
        self.emit({"type": "data", "t": self.t, "what": "lines"}, LN.pack(G.lines(bars)))
        self.emit({"type": "data", "t": self.t, "what": "places"}, {"xy": np.round(r.X[:, :2] / 1e-5).astype(np.int16)})
        self.emit({"type": "data", "t": self.t, "what": "rods"}, {"angle": M.pack_angles(r.angle)})

    def card(self, bars, **more) -> dict:
        x, _ = G.beyond(bars)
        return {"kind": "magnets", "bars": _bars(bars), "half": list(G.HALF), "step": G.STEP, "rod": 1e-3, "low": M.LOW,
                "decade": M.STEP, "none": M.NONE, "x50": round(x, 6), "above": round(G.card_height(bars), 6), **more}

    def card_approximations(self, material) -> list:
        return [GRADE[material],
                T("a bar is magnetised along its length only, cell by cell, each cell by the material's curve and by the lowest "
                  "field it has met; no temperature, no knocks"),
                NO_EARTH,
                T("the lines run in the bars' middle plane; the filings and the compasses are on a card 3 mm above the bars and show "
                  "the field along the card; so does the probe that is put on the card"),
                T("a line shows the field's direction only: read B on the probe. The lines are drawn outside the bars; they do not end "
                  "there: inside a bar they go on from its south pole to its north pole"),
                T("the filings: 3000 iron rods of 1 × 0.25 mm after {n} taps of 20 ms (assumed), each for itself. Real ones "
                  "attract one another into chains, stand up over the poles and creep to them: here {a:.0f} % of them would stand "
                  "up and {b:.0f} % would stand up or slide", n=G.TAPS, a=100 * self.stand, b=100 * self.move)]


class MagnetsBench(_OnTheCard):
    @classmethod
    def check_params(cls, params):
        mat, arr, gap = params.get("material"), params.get("pair"), float(params.get("gap_mm", 10.0))
        if mat not in K.MATERIALS or arr not in G.ARRANGEMENTS:
            raise Refusal(T("the kit has no such magnet or arrangement"), T("choose them from the lists"))
        if gap != 0 and not 0.5 <= gap <= 100:
            raise Refusal(T("the gap runs from 0.5 to 100 mm; 0 takes the second bar away"), T("choose a gap between them"))
        if G.beyond_curve(mat, arr, gap):
            raise Refusal(T("like poles of two neodymium bars nearer than 2 mm: their field against the magnetisation comes to the "
                            "end of the maker's curve, −860 kA/m, and what the bars keep beyond it no data sheet says"),
                          T("take 5 mm or more, or bars of another material"))

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        self.check_params(params)
        self.material, self.arrangement, self.gap = params["material"], params["pair"], float(params["gap_mm"])
        self.bars = G.pair(self.material, self.arrangement, self.gap)
        self.rods = G.filings(self.bars)
        self.stand, self.move = G.not_flat(self.bars, self.rods)
        # opposite poles together: on the axis beyond the end nothing is left of B along it, all of it lies across
        self.crossed = self.arrangement == "opposite" and self.gap > 0
        one = G.moment(G.fresh(self.material))
        self.meas = {"force": None if self.gap == 0 else r_(G.force(self.bars, self.arrangement), 3), "force2": None,
                     "B50": r_(1e3 * (across(self.bars) if self.crossed else G.beyond(self.bars)[1]), 3), "now": r_(100 * G.moment(self.bars[0]) / one, 3),
                     "left": r_(100 * G.left(self.bars[0]) / one, 3), "left2": None, "move": r_(100 * self.move, 3)}
        self.notes = {k: T("only for AlNiCo") for k in ("force2", "left2")}
        if self.material == "alnico":
            two = G.pair(self.material, self.arrangement, self.gap, K.SINTERED)
            self.meas["left2"] = r_(100 * G.left(two[0]) / G.moment(G.fresh(self.material, K.SINTERED)), 3)
            self.meas["force2"] = None if self.gap == 0 else r_(G.force(two, self.arrangement), 3)
            self.notes = {}
        if self.gap == 0:
            self.notes.update(force=T("one bar"), force2=T("one bar"))
        self.xs = [0.0]

    def engine_modules(self):
        return ENGINE

    def header(self):
        G_ = G.ARRANGEMENTS[self.arrangement]
        pushed = G.near(self.material, self.arrangement) if G_[2] else None
        return {"title": T("Bar magnets under a card"),
                "text": T("School bar magnets of 60 × 15 × 6 mm, alone or in a pair: every part of a bar follows its material's "
                          "curve in the field of both bars, and remembers the strongest field that ever stood against it. See what "
                          "pushing like poles together costs a bar, and which material forgives it."),
                "mode": "magnets", "bench": self.card(self.bars, material=self.material, gap=1e-3 * self.gap, how=G_[1],
                                                      pushed=pushed), "measurables": [
                    {"id": "force", "label": T("Force, + pull, − push apart"), "unit": NEWTON},
                    {"id": "force2", "label": T("… with bars of sintered Alnico"), "unit": NEWTON},
                    {"id": "B50", "unit": MT, "label": T("B 50 mm beyond the right end, across the axis (none along it)") if self.crossed else
                     T("B 50 mm beyond the right end, along the axis")},
                    {"id": "now", "label": T("Each bar's moment now, of a fresh bar's"), "unit": "%"},
                    {"id": "left", "label": T("… and when it is taken away"), "unit": "%"},
                    {"id": "left2", "label": T("… of a sintered Alnico bar"), "unit": "%"},
                    {"id": "move", "label": T("Filings that would stand up or slide"), "unit": "%"}],
                "units": {"t": T("s"), "x": T("mm")}, "approximations": self.card_approximations(self.material), "actions": []}, {}

    def after_header(self):
        self.picture(self.bars)
        if len(self.bars) == 2:
            a, b = (np.linalg.norm(pull) for pull in (_pull(self.bars[0], self.bars[1]), _pull(self.bars[1], self.bars[0])))
            self._check("third", T("the pull on one bar and on the other"), float(a), float(b), NEWTON,
                        T("each computed on its own from the charges of both"), tol=1e-9)
        else:
            _far(self, self.bars)

    def frame(self):
        out = {"meas": self.meas}
        if self.notes:
            out["meas_note"] = self.notes
        return out, {}


def _pull(a, b):
    from lfphys.theories.models.permanent_magnet import pull  # noqa: PLC0415

    return pull(a, b)


def _far(bench, bars):
    """The check of a lone magnet's far field: 2 m off on its axis it is a dipole's."""
    m = G.total(bars)
    b = float(mf.Field(list(bars)).B((2.0, 0.0, 0.0))[0])
    bench._check("dipole", T("B 2 m off on the axis"), 1e9 * b, 1e9 * mf.MU0 * m / (2 * math.pi * 8.0), T("nT"),
                 T("against the dipole of the same moment"), tol=3e-3)


def piece_crossed(piece: str) -> bool:
    """Whether B beyond the end of this set lies across its axis."""
    return piece == "opposite2"


class PiecesBench(_OnTheCard):
    """An axis bench: the probe's distance from the magnet's end."""

    default_speed = 10.0

    @classmethod
    def check_params(cls, params):
        if params.get("material") not in K.MATERIALS or params.get("piece") not in G.PIECES:
            raise Refusal(T("the kit has no such magnet or arrangement"), T("choose them from the lists"))

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        self.check_params(params)
        self.material, self.piece = params["material"], params["piece"]
        self.bars = G.pieces(self.material, self.piece)
        self.rods = G.filings(self.bars)
        self.stand, self.move = G.not_flat(self.bars, self.rods)
        share, length = G.PIECES[self.piece]
        one, probe, field = G.moment(G.fresh(self.material)), C.probe("good"), mf.Field(list(self.bars))
        meas = {"mass": r_(1e3 * share * K.BAR_MASS[self.material], 6), "length": r_(1e3 * length * K.BAR[2], 6),
                "moment": r_(G.total(self.bars) / one, 3), "moment2": None}
        why = {"moment2": T("only for AlNiCo")}
        if self.material == "alnico":
            two = G.pieces(self.material, self.piece, K.SINTERED)
            meas["moment2"], why = r_(G.total(two) / G.moment(G.fresh(self.material, K.SINTERED)), 3), {}
        self.xs, self.rows = list(PROBE_AT), []
        for d in PROBE_AT:
            x, b = G.beyond(self.bars, 1e-3 * d)
            r = probe.read(field.B, (x, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0))
            notes = {**why, **({} if r.shown is not None else {k: T("overload: over ±10 mT") for k in ("shown", "err")})}
            self.rows.append(({"dist": d, "shown": r_(r.shown, 6), "B": r_(1e3 * b, 3), **meas,
                               "err": None if r.shown is None else r_(0.02 * abs(r.shown) + 5e-3 * r.range, 3)}, notes))
        if piece_crossed(self.piece):
            for (m, _), d in zip(self.rows, PROBE_AT):
                m["across"] = r_(1e3 * across(self.bars, 1e-3 * d), 3)
        self.end = G.east_end(self.bars)
        self.t = self.xs[0]

    def engine_modules(self):
        return [*ENGINE, "theories.models.instruments_magnetic"]

    def header(self):
        return {"title": T("Magnets joined and cut"),
                "text": T("The same bars joined in several ways, cut into halves and quarters, put together again: their field "
                          "beyond the end and their moment. A cut bar is two magnets with two poles each; of an AlNiCo bar a short piece keeps "
                          "less than its share."),
                "mode": "pieces", "bench": self.card(self.bars, material=self.material, piece=self.piece, probe=True, end=round(self.end, 6)),
                "measurables": [
                    {"id": "dist", "label": T("The probe from the magnet's end"), "unit": T("mm")},
                    {"id": "mass", "label": T("The magnet on the balance"), "unit": T("g")},
                    {"id": "length", "label": T("Its length"), "unit": T("mm")},
                    {"id": "shown", "label": T("The Hall probe shows"), "unit": MT, "sigma": "err"},
                    {"id": "err", "label": T("The probe's own accuracy, ±2 % ± 0.05 mT"), "unit": MT},
                    {"id": "B", "label": T("B along the axis there"), "unit": MT},
                    *([{"id": "across", "label": T("B across the axis there, which this probe does not feel"), "unit": MT}]
                      if piece_crossed(self.piece) else []),
                    {"id": "moment", "label": T("Moment, in fresh bars"), "unit": ""},
                    {"id": "moment2", "label": T("… with bars of sintered Alnico"), "unit": ""}],
                "units": {"t": T("mm"), "x": T("mm")},
                "approximations": [*self.card_approximations(self.material),
                                   T("a cut takes nothing off the bar and does not heat it"),
                                   T("the Hall probe: LD's sensor 524 0381, axial: it feels the part of B along the magnet's axis only; zeroed far from the "
                                     "magnets, on its range of ±10 mT")],
                "actions": []}, {}

    def after_header(self):
        self.picture(self.bars)
        _far(self, self.bars) if abs(self.rows[0][0]["moment"]) > 1e-6 else self._check(
            "none", T("the moment of the two together"), G.total(self.bars), None, T("A·m²"),
            T("two equal bars with opposite poles together have none"), ok=abs(G.total(self.bars)) < 1e-9)


class BalanceBench(Bench):
    default_speed = 5.0

    @classmethod
    def check_params(cls, params):
        if params.get("material") not in K.MATERIALS or params.get("poles") not in PAIRS or params.get("hold") not in WAYS:
            raise Refusal(T("the kit has no such magnet or arrangement"), T("choose them from the lists"))

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        self.check_params(params)
        self.material, self.poles, self.hold = params["material"], params["poles"], params["hold"]
        arr = AS_PAIR[self.poles]
        self.bar_mass = K.BAR_MASS[self.material]
        self.load = K.BLOCK_MASS + self.bar_mass + (0.0 if self.hold == "no_ballast" else K.BALLAST_MASS)
        self.loose = self.bar_mass if self.hold == "loose" else None
        self.xs, self.rows, self.lift = list(LAB_GAPS), [], []
        for gap in LAB_GAPS:
            F = G.force(G.pair(self.material, arr, gap), arr)
            shown, state = weigh(self.load, -F, self.loose)
            notes = {} if shown is not None else {"shown": T("overload")}
            if state == "jumped":  # the magnets touch now, and the pull between them there is another one
                notes["force"] = jumped(F)
            self.rows.append(({"gap": gap, "shown": shown, "force": None if state == "jumped" else r_(F, 5),
                               "state": STATES.index(state)}, notes))
            self.lift.append(r_(F, 3) if state == "jumped" else None)
        self.t = self.xs[0]

    def engine_modules(self):
        return [*ENGINE[:2], "theories.models.instruments_mechanical"]

    def header(self):
        return {"title": T("Two magnets on a balance"),
                "text": T("One bar magnet stands on a wooden block on the balance, the balance set to zero with it; the other is held "
                          "above it on wooden spacers. A pull upwards takes weight off the pan (−), a push adds to it (+): "
                          "1 g on the display is 9.81 mN."),
                "mode": "balance",
                "bench": {"kind": "balance", "bar": list(K.BAR), "material": self.material, "hold": self.hold, "poles": self.poles,
                          "gaps": list(LAB_GAPS), "ballast": self.hold != "no_ballast", "bar_mass": self.bar_mass, "load": self.load,
                          "lift": self.lift},
                "measurables": [
                    {"id": "gap", "label": T("Gap between the poles"), "unit": T("mm")},
                    {"id": "shown", "label": T("The balance shows"), "unit": T("g")},
                    {"id": "force", "label": T("Force, + pull, − push apart"), "unit": NEWTON},
                    {"id": "state", "label": T("0: the magnets stand; 1: the lower one has jumped up; 2: overload"), "unit": ""}],
                "units": {"t": T("mm"), "x": T("mm")},
                "approximations": [
                    GRADE[self.material], NO_EARTH_PULL,
                    *([T("a bar that only stands on the block would tip over or turn round under a like pole; here it is taken to stand "
                         "upright, so the readings are those of a fastened one")]
                      if self.hold == "loose" and self.poles != "attract" else []),
                    T("every gap is reached from far away, on a wooden spacer; the bars stand exactly over one another"),
                    T("the balance KERN EMB 2000-2 (2000 g, 0.01 g, ±0.05 g) stands 10 cm below the magnet, under the wooden block: iron "
                      "parts inside it would pull too, and the maker does not say if there are any"),
                    T("block 250 g and brass ballast 550 g (assumed)")], "actions": []}, {}

    def after_header(self):
        arr = AS_PAIR[self.poles]
        a, b = G.pair(self.material, arr, LAB_GAPS[0])
        self._check("third", T("the pull on one bar and on the other"), float(np.linalg.norm(_pull(a, b))),
                    float(np.linalg.norm(_pull(b, a))), NEWTON, T("each computed on its own from the charges of both"), tol=1e-9)


STATES = ("stands", "jumped", "overload")


def weigh(load: float, force: float, loose: float | None) -> tuple:
    """(the display (g), the state) of KERN's balance set to zero with ``load`` (kg) on it, then with a further force on the magnet (N, > 0
    down): what the force lifts leaves the pan, and the display then lacks its weight; beyond the range there is no reading."""
    b = TopPanBalance("kern_emb_2000_2")
    b.tare(load)
    try:
        return r_(b.read(load, force, loose).shown, 9), "stands"
    except ValueError as e:
        code = getattr(e, "code", "")
        if code == "instrument.lifted":
            return r_(b.read(load - (load if loose is None else loose)).shown, 9), "jumped"
        if code == "instrument.overload":
            return None, "overload"
        raise
