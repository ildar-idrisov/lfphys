# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S35's benches as simulations (``viz.Simulation`` returns the one of the set-up's ``bench``: RULES §10, «A different
simulation per set-up»):

* ``DiscSimulation`` — the half-cylinder on the graduated disc (Explore «On the disc», Lab parts 1 and 3): an axis over
  the angle of incidence; ``TurntableSimulation`` — the same disc turning in time (Watch «The disc turns»);
* ``FacesSimulation`` — the plate and the prism (Explore «Plate and prism»), an axis over the angle or the prism's
  turn; ``PaperSimulation`` — the block on a sheet of paper (Lab part 2);
* ``WaterSimulation`` — looking into water and glass (Explore), an axis over the direction of view;
* ``BarSimulation``, ``FibreSimulation`` — the light guides (Explore «Light guide», Lab part 4), an axis over the angle
  at the entrance; ``FlashSimulation`` — a flash in the bar, in time (Watch);
* ``BendSimulation`` — one turn of the fibre (Explore «Bent fibre»), an axis over the turn's angle.

Every number shown is the run's (``engine/``); Snell's law, Fresnel's equations and the closed forms are references in
the checks and beside the readings, never in place of the computed values.
"""

from __future__ import annotations

import math

import numpy as np

from lfphys.core.optics import interfaces as IF
from lfphys.core.optics import light_guide as LG
from lfphys.i18n import T
from lfphys.theories.approx import ray_optics as RO
from lfviz.errors import Refusal
from lfviz.sim import Simulation as BaseSimulation

from .engine import bar as B
from .engine import disc as D
from .engine import fibre as F
from .engine import glass as G
from .engine import kit as K
from .engine import water as W

NO_RAY = T("no refracted ray")


def _r(x, digits: int = 7):
    """A value only drawn or shown, to ``digits`` significant digits; None for no value."""
    if x is None or not math.isfinite(float(x)):
        return None
    if abs(float(x)) < 1e-9:  # the rounding of a zero
        return 0.0
    return float(f"{float(x):.{digits}g}")


def _pct(x, digits: int = 6):
    return _r(100.0 * float(x), digits)


def _with_references(meas: list, rows: list) -> list:
    """The readings as this point shows them: one whose reference has no value at any position (a prism's shift, a plate's
    mirror) does without it."""
    return [{k: v for k, v in m.items() if k not in ("ref", "ref_label")}
            if "ref" in m and all(row[m["ref"]] is None for row, _notes in rows) else m for m in meas]


class _Base(BaseSimulation):
    """What the benches share: the check's message, an axis's cursor. An axis bench fills ``self.xs`` (its positions) and
    ``self.rows`` ([(readings, notes)] at them)."""

    default_speed = 10.0
    speed_range = (0.5, 200.0)
    xs: list = ()
    rows: list = ()

    @classmethod
    def check_params(cls, params):
        return None

    @classmethod
    def estimate_bytes(cls, params):
        return None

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

    def _ledger(self, gap: float):
        self._check("ledger", T("light accounted for"), gap, None, "",
                    T("the traces' ledgers: the launched light less what left, was absorbed or was too faint to follow, "
                      "the largest gap as a share of the launched"), ok=gap < 1e-12)

    def advance(self, t_target):
        self.t = float(t_target)

    def max_step(self):
        return None

    def axis_values(self):
        return list(self.xs)

    def _k(self) -> int:
        k = int(np.searchsorted(np.asarray(self.xs), self.t + 1e-9, side="right")) - 1
        return max(0, min(len(self.xs) - 1, k))

    def frame(self):
        k = self._k()
        meas, notes = self.rows[k]
        out = {"k": k, "meas": meas}
        if notes:
            out["meas_note"] = notes
        return out, {}


# --- the disc ---------------------------------------------------------------------------------------------------------
MEAS_DISC = [
    {"id": "alpha", "label": T("Angle of incidence"), "unit": "°"},
    {"id": "alpha_scale", "label": T("Incident light on the scale (its middle)"), "unit": "°"},
    {"id": "refr", "label": T("Refracted light on the scale (its middle)"), "unit": "°"},
    {"id": "refr_near", "label": T("Refracted light on the scale (its edge nearer the normal)"), "unit": "°"},
    {"id": "refr_far", "label": T("Refracted light on the scale (its other edge)"), "unit": "°"},
    {"id": "ratio", "label": T("sin α / sin γ, by the scale")},
    {"id": "refl", "label": T("Reflected light on the scale (its middle)"), "unit": "°"},
    {"id": "P_pass", "label": T("Refracted light behind the block, of the light sent"), "unit": "%"},
    {"id": "P_refl", "label": T("Reflected light, of the light sent"), "unit": "%"},
    {"id": "P_s", "label": T("Reflected light if polarised across the disc"), "unit": "%"},
    {"id": "P_p", "label": T("Reflected light if polarised in the disc's plane"), "unit": "%"},
    {"id": "P_blue", "label": T("Refracted light, blue (440 nm)"), "unit": "%"},
    {"id": "P_green", "label": T("Refracted light, green (560 nm)"), "unit": "%"},
    {"id": "P_red", "label": T("Refracted light, red (680 nm)"), "unit": "%"},
]


def _disc_approx(light: str, block: str, beside: float, back: float | None = None) -> list:
    b = K.BLOCKS[block]
    out = [T("geometrical optics: every ray by the engine's trace (Snell's law, Fresnel's equations at every face, "
             "the polarisation carried); no diffraction, no scattering at the polished faces (the track of a light on "
             "the disc is drawn, not computed)"),
           T("the light is unpolarised; a laser's polarisation is not printed by the makers: the same reflected light "
             "for the two polarisations stands beside it")]
    if light == "lamp":
        out.append(T("the ray box: a slit of 2 mm at the scale's edge, a black body at 2856 K, nine wavelengths "
                     "440–680 nm, weighted by the eye's sensitivity; its light spreads by ±0.5° (assumed: a filament "
                     "of 1.3 mm in the focus of a 75 mm lens; no maker prints it), the filament evenly bright"))
    elif light == "laser":
        out.append(T("the laser: 635 nm, a parallel beam evenly bright over 1 mm (assumed: no maker prints its width; "
                     "with 2 or 3 mm the critical angle of the 45 mm block is read 0.7 or 1.1 % too low in n instead "
                     "of 0.3 %)"))
    else:
        out.append(T("the light: parallel, 2 mm wide, 635 nm (a lamp's yellow-green would read n higher by 0.002)"))
    if b.medium == "acrylic":
        out.append(T("acrylic: the refractive index of Beadie et al. (2015), without absorption (the source gives "
                     "none): the light behind the block is an upper bound; other acrylics have n between 1.485 and "
                     "1.493 (589 nm), so your own block's true n is known no better than that"))
    elif b.medium == "crown":
        out.append(T("the glass: the maker does not name it; SCHOTT N-BK7 stands in"))
    else:
        out.append(T("the cell: water at 20 °C (IAPWS) in walls of 2 mm of acrylic (assumed; they turn the light by "
                     "less than 0.01°)"))
    if block == "exam":
        out.append(T("the printed scale has a radius of 60 mm (assumed)"))
    out.append(T("the faint spread light beside the two rays is what the round face sends back, up to about {p:.0f} % of the "
                 "light here; no reading counts it", p=100.0 * beside))
    if back:
        out.append(T("beyond the critical angle a faint ray still leaves, on the other side of the normal: light that the "
                     "round face sent back to the flat one, at most {p:.1f} % here; the reading of the refracted light "
                     "does not count it", p=100.0 * back))
    out.append(T("drawn: the light's middle and its outermost rays, brighter for more light on a logarithmic scale; "
                 "rays below 0.2 % of the light are left out, and less than 0.05 % behind the block counts as no "
                 "refracted ray"))
    return out


class DiscSimulation(_Base):
    """The half-cylinder on its scale at every angle of incidence of its point (``D.grid``)."""

    default_speed = 10.0  # degrees per second in a live run

    @classmethod
    def check_params(cls, params):
        b = K.BLOCKS.get(params.get("block", "acrylic"))
        if b is None or params.get("light", "lamp") not in K.LIGHTS or params.get("way", "into") not in ("into", "out"):
            raise Refusal(T("the disc has no such block or light"), T("choose them from the lists"))
        off = float(params.get("off_mm", 0.0))
        if not 0.0 <= off <= 0.25 * b.radius:
            raise Refusal(T("the light misses the disc's centre by {off:g} mm, more than a quarter of the block's radius "
                            "({R:g} mm): at a grazing angle it would miss the flat face", off=off, R=b.radius),
                          T("aim nearer to the centre"))

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        p = self.params = dict(params)
        self.check_params(p)
        self.block, self.way, self.light = p["block"], p["way"], p["light"]
        self.span, self.off = p.get("span", "explore"), float(p.get("off_mm", 0.0))
        xs = D.grid(self.block, self.light, self.way, self.span)
        self.res = r = D.measure(self.block, self.way, self.light, xs, self.off, fan=3 if self.span == "lab3" else 5)
        self.keep = np.arange(len(xs))
        if self.span == "lab1" and self.way == "out":  # as far as there is a refracted ray on both sides
            s = r["refr"]["share"]
            there = [a for a, v, u in zip(xs, s, s[::-1]) if a >= 0 and min(v, u) > 0.005]
            last = max(a for a in there if all(b in there for b in xs if 0 <= b <= a))
            self.keep = np.flatnonzero(np.abs(np.asarray(xs)) <= last)
        self.xs = [xs[i] for i in self.keep]
        self.rows = [self._row(i) for i in self.keep]
        self.t = self.xs[0]

    def _row(self, i: int) -> tuple:
        r, b = self.res, K.BLOCKS[self.block]
        a, f, e = r["alphas"][i], r["refr"], r["refl"]
        mid = float(f["mid"][i])
        near, far = float(f["lo"][i]), float(f["hi"][i])
        if abs(near) > abs(far):
            near, far = far, near
        meas = {"alpha": a, "alpha_scale": _r(D.set_on_scale(a, self.way, self.off, b.rho)) if self.off else a,
                "refr": _r(mid), "refr_near": _r(near), "refr_far": _r(far),
                "refl": _r(e["mid"][i]), "P_pass": _pct(f["share"][i]), "P_refl": _pct(e["share"][i]),
                "P_s": _pct(e["s"][i]), "P_p": _pct(e["p"][i]), "ratio": None}
        notes = {}
        if not math.isfinite(mid):
            notes.update({k: NO_RAY for k in ("refr", "refr_near", "refr_far", "ratio")})
        elif a == 0 or abs(mid) < 1e-9:
            notes["ratio"] = T("both angles are 0")
        else:
            meas["ratio"] = _r(math.sin(math.radians(a)) / math.sin(math.radians(mid)))
        for k, j in (("P_blue", 0), ("P_green", 4), ("P_red", 8)):
            if self.light == "lamp":
                meas[k] = _pct(f["by"][i, j])
            else:
                meas[k] = None
                notes[k] = T("the light has one colour")
        return meas, notes

    def engine_modules(self):
        ids = {K.DATA_IDS[K.BLOCKS[self.block].medium]} | ({"pmma_beadie2015"} if self.block == "water" else set())
        return ["core.optics.rays", "core.optics.interfaces", "core.optics.materials", "core.optics.radiation",
                "tools.colour"] + [f"core.data:{d}" for d in sorted(ids)]

    def _bench(self) -> dict:
        b, li = K.BLOCKS[self.block], K.LIGHTS[self.light]
        return {"block": self.block, "name": K.BLOCK_NAMES[self.block], "R": b.radius, "rho": b.rho, "wall": b.wall,
                "medium": b.medium, "turns": b.turns, "way": self.way, "off": self.off, "width": li.width,
                "light": self.light, "white": len(li.lams) > 1, "colours": [[_r(v, 4) for v in c] for c in K.shown_rgb(li)],
                "unit": K.UNIT, "critical": _r(b.critical(li.lam)), "n": _r(b.n(li.lam)), "lam": li.lam,
                "chart": self.span == "explore"}

    def header(self):
        out = self.way == "out"
        h = {"title": T("Refraction: a half-cylinder on a graduated disc"),
             "text": T("Light goes through the round face of the block to its flat face and out into the air. Where the "
                       "refracted and the reflected light cross the scale, and how much light each carries, is computed "
                       "ray by ray; beyond the critical angle nothing is refracted.") if out else
             T("Light meets the flat face of the block and goes on inside it; it leaves through the round face along "
               "its radius, without turning. Where the refracted and the reflected light cross the scale, and how much "
               "light each carries, is computed ray by ray."),
             "mode": "disc", "bench": self._bench(), "measurables": MEAS_DISC, "units": {"t": "°", "x": T("mm")},
             "approximations": _disc_approx(self.light, self.block, D.beside(self.res),
                                            D.sent_back(self.res) if out else None),
             "actions": []}
        return h, {}

    def after_header(self):
        r, n = self.res, len(self.keep)
        pack = r["drawn"].pack(len(r["alphas"]))
        if n < len(r["alphas"]):  # the positions the point keeps
            a, z = pack["first"][self.keep[0]], pack["first"][self.keep[-1] + 1]
            pack = {k: (v[self.keep[0]:self.keep[-1] + 2] - a).astype(np.int32) if k == "first" else
                    v if k == "kinds" else v[a:z] for k, v in pack.items()}  # «kinds» goes by the ways, not the segments
        spots = np.full((n, 2, 7), np.nan, np.float32)
        for q, i in enumerate(self.keep):
            for g, name in enumerate(("refr", "refl")):
                e = r[name]
                rgb = K.rgb_relative(e["by"][i]) if self.light == "lamp" else K.line_rgb(K.LASER)
                if math.isfinite(e["mid"][i]):
                    spots[q, g] = [e["lo"][i], e["mid"][i], e["hi"][i], e["share"][i], *rgb]
        self.emit({"type": "light", "t": self.t, "n": n}, {**pack, "spots": np.round(spots, 5)})
        self._checks()

    def _checks(self):
        r, b, li = self.res, K.BLOCKS[self.block], K.LIGHTS[self.light]
        self._ledger(r["balance"])
        th = r["thin"]
        lams = [li.lams[j] for j in li.shown]
        n = np.array([b.n(x) for x in lams])
        inner, air = np.radians(th["inner"]), np.radians(th["air"])
        there = np.isfinite(air) & np.isfinite(inner)
        dev = float(np.abs(np.sin(air) - n * np.sin(inner))[there].max())
        self._check("snell", T("Snell's law at the flat face: the middle ray"), dev, None, "",
                    T("the traced ray's sin(angle in the air) less n · sin(angle in the block), the largest over the "
                      "angles and the drawn wavelengths; the angles are the rays', not the scale's"), ok=dev < 1e-12)
        if self.way == "out":
            gone = np.isfinite(inner) & ~np.isfinite(air)
            s = np.where(np.isfinite(inner), n * np.sin(np.abs(inner)), np.nan)
            ok = bool(np.nanmax(np.where(there, s, np.nan)) < 1.0 and (not gone.any() or s[gone].min() >= 1.0))
            self._check("critical", T("critical angle at {lam:g} nm", lam=li.lam), b.critical(li.lam), None, "°",
                        T("arcsin(1/n), n = {n:.4f}; the middle ray leaves the block at every computed angle below it "
                          "and at none above it, at every drawn wavelength", n=b.n(li.lam)), ok=ok)
        if not b.wall:
            worst = (0.0, 0.0, 0.0)
            for i, alpha in enumerate(r["alphas"]):
                for j in range(len(lams)):
                    if not math.isfinite(th["refl"][i, j]) or not math.isfinite(th["air"][i, j]):
                        continue
                    n1, n2, a = (1.0, n[j], air[i, j]) if self.way == "into" else (n[j], 1.0, inner[i, j])
                    # the light's two polarisations as the round face lets them in: a ray that misses the centre by
                    # d meets it at asin(d/R) and loses a little more of one of them
                    c = 0.0 if self.way == "into" else math.asin(self.off * math.cos(math.radians(alpha)) / b.radius)
                    w = [1.0 - IF.fresnel(1.0, n[j], c, p)[2] for p in ("s", "p")]
                    ref = sum(u * IF.fresnel(n1, n2, abs(float(a)), p)[2] for u, p in zip(w, ("s", "p"))) / sum(w)
                    q = abs(th["refl"][i, j] - ref) / ref
                    worst = max(worst, (q, float(th["refl"][i, j]), ref))
            self._check("fresnel", T("reflection at the flat face: the middle ray"), worst[1], worst[2], "",
                        T("the traced share of the light at the face against Fresnel's equations, the mean of both "
                          "polarisations as the first face lets them in, where the two differ most over the angles "
                          "and the drawn wavelengths"),
                        tol=1e-9)


# --- the disc turning (Watch) ------------------------------------------------------------------------------------------
#: the turntable's day, world seconds: into the block 0–60° at 2° a second; the block turned round, the light off; out of
#: it from 20° to 60° at 2° a second
RATE, INTO_END, TURNED, OUT_FROM = 2.0, 30.0, 32.0, 20.0
OUT_END = TURNED + (60.0 - OUT_FROM) / RATE


def turntable(t: float) -> dict:
    """The disc at the time ``t``: ``way``, ``alpha`` (degrees), ``on`` (whether the light is on), ``flip`` (how far the
    block is turned round, 0 … 1)."""
    t_ = t + 1e-6  # the frames' times add up to the moments below but for the last digits
    if t_ < INTO_END:
        return {"way": "into", "alpha": RATE * max(0.0, t), "on": True, "flip": 0.0}
    if t_ < TURNED:
        f = (t - INTO_END) / (TURNED - INTO_END)
        return {"way": "into", "alpha": 60.0 + (OUT_FROM - 60.0) * f, "on": False, "flip": f}
    return {"way": "out", "alpha": min(60.0, OUT_FROM + RATE * (t - TURNED)), "on": True, "flip": 1.0}


class TurntableSimulation(_Base):
    """The demonstration disc with the acrylic block in a ray box's light, turning at 2° a second."""

    default_speed = 2.0
    speed_range = (0.02, 20.0)

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        self.params = dict(params)
        self.block, self.light = "acrylic", "lamp"
        c = K.BLOCKS[self.block].critical(K.LASER)
        self.probe = D.measure(self.block, "out", self.light, [40.0, *(c + 0.1 * k for k in range(4, 9)), 60.0], draw=False)

    def engine_modules(self):
        return ["core.optics.rays", "core.optics.materials", "core.optics.radiation", "tools.colour",
                "core.data:pmma_beadie2015"]

    def header(self):
        b, li = K.BLOCKS[self.block], K.LIGHTS[self.light]
        bench = {"block": self.block, "name": K.BLOCK_NAMES[self.block], "R": b.radius, "rho": b.rho, "wall": b.wall,
                 "medium": b.medium, "turns": True, "off": 0.0, "width": li.width, "light": self.light, "white": True,
                 "colours": [[_r(v, 4) for v in c] for c in K.shown_rgb(li)], "unit": K.UNIT,
                 "critical": _r(b.critical(li.lam)), "n": _r(b.n(li.lam)), "lam": li.lam}
        return {"title": T("The disc turns"),
                "text": T("A ray box's light on an acrylic half-cylinder; the disc turns by 2° a second. First the light "
                          "goes into the block through its flat face, then the block is turned round and the light goes "
                          "out of it."),
                "mode": "turntable", "bench": bench, "measurables": [], "units": {"t": T("s"), "x": T("mm")},
                "approximations": _disc_approx(self.light, self.block, D.beside(self.probe), D.sent_back(self.probe)),
                "actions": []}, {}

    def after_header(self):
        self._ledger(self.probe["balance"])

    def frame(self):
        s = turntable(self.t)
        out = {"alpha": _r(s["alpha"]), "way": s["way"], "on": s["on"], "flip": _r(s["flip"], 4)}
        if not s["on"]:
            return out, {}
        r = D.measure(self.block, s["way"], self.light, [s["alpha"]])
        pk = r["drawn"].pack(1)
        blobs = {k: pk[k] for k in ("xz", "lam", "ray", "way", "share", "kinds")}
        spots = np.full((2, 7), np.nan, np.float32)
        for g, name in enumerate(("refr", "refl")):
            e = r[name]
            if math.isfinite(e["mid"][0]):
                spots[g] = [e["lo"][0], e["mid"][0], e["hi"][0], e["share"][0], *K.rgb_relative(e["by"][0])]
        out["shown"] = {"refr": _r(r["refr"]["mid"][0], 5), "P_pass": _pct(r["refr"]["share"][0], 4),
                        "P_refl": _pct(r["refl"]["share"][0], 4)}
        return out, {**blobs, "spots": np.round(spots, 5)}


# --- the plate and the prism -------------------------------------------------------------------------------------------
MEAS_FACES = [
    {"id": "turn", "label": T("Angle of incidence on the first face"), "unit": "°"},
    {"id": "sent_on", "label": T("Light the glass sends on"), "unit": "%", "ref": "aluminium",
     "ref_label": T("a bare aluminium mirror")},
    {"id": "inc", "label": T("Incidence on the second face, from inside"), "unit": "°", "ref": "crit",
     "ref_label": T("critical angle")},
    {"id": "dev", "label": T("The light turned by"), "unit": "°"},
    {"id": "shift", "label": T("The ray shifted sideways"), "unit": T("mm"), "ref": "shift_law",
     "ref_label": T("formula")},
    {"id": "behind", "label": T("Light out behind the reflecting face"), "unit": "%"},
    {"id": "aluminium", "label": T("A bare aluminium mirror at 45°"), "unit": "%"},
    {"id": "crit", "label": T("Critical angle at that face"), "unit": "°"},
    {"id": "shift_law", "label": T("The shift by d·sin(α − γ)/cos γ"), "unit": T("mm")},
    {"id": "first", "label": T("Reflected by the first face"), "unit": "%"},
    {"id": "second", "label": T("Reflected by the second face"), "unit": "%"},
]


class FacesSimulation(_Base):
    """The plate with parallel faces at 0–80°, or the right-angle prism turned by −12…+12° under a fixed laser beam."""

    default_speed = 5.0

    @classmethod
    def check_params(cls, params):
        if params.get("piece") not in ("plate", "turn", "back") or params.get("material") not in G.THICK \
                or params.get("behind") not in ("air", "water"):
            raise Refusal(T("there is no such piece of glass on this bench"), T("choose it from the lists"))

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        p = self.params = dict(params)
        self.check_params(p)
        self.piece, self.material, self.behind = p["piece"], p["material"], p["behind"]
        if self.piece == "plate":
            self.xs = [float(a) for a in range(0, 81)]
            r = self.res = G.plate_point(self.material, self.xs)
            self.law = np.array([RO.lateral_shift(r["n"], r["t"], a) for a in self.xs])
            crit = math.degrees(math.asin(1.0 / r["n"]))
            for i, a in enumerate(self.xs):
                second = float(r["second"][i])
                notes = {"behind": T("not in a plate")}
                if not math.isfinite(second):
                    notes["second"] = T("it meets the matt side")
                self.rows = [*self.rows, ({
                    "turn": a, "sent_on": _pct(r["through"][i]), "aluminium": None, "inc": _r(r["gamma"][i]),
                    "crit": _r(crit), "dev": _r(round(abs(float(r["out"][i]) - a), 9)), "shift": _r(r["shift"][i]),
                    "shift_law": _r(self.law[i]), "behind": None, "first": _pct(r["first"][i]),
                    "second": _pct(second) if math.isfinite(second) else None}, notes)]
        else:
            self.xs = [0.5 * k for k in range(-24, 25)]
            r = self.res = G.prism_point(self.material, self.behind, self.piece, self.xs)
            al, na = G.aluminium_mirror(), T("this is a prism")
            self.rows = [({"turn": a, "sent_on": _pct(r["turned"][i]) if r["turned"][i] >= 1e-3 else None,
                           "aluminium": _pct(al),
                           "behind": _pct(r["behind"][i]), "inc": _r(r["inc"][i]), "crit": _r(r["critical"]),
                           "dev": _r(r["dev"][i]) if r["turned"][i] >= 1e-3 else None, "shift": None,
                           "shift_law": None, "first": None, "second": None},
                          {**{k: na for k in ("shift", "shift_law", "first", "second")},
                           **({} if r["turned"][i] >= 1e-3 else {"sent_on": T("under {p:g} %", p=0.1),
                                                                 "dev": T("hardly any light goes that way")})})
                         for i, a in enumerate(self.xs)]
        self.t = self.xs[0]

    def engine_modules(self):
        ids = {K.DATA_IDS[self.material]} | ({"water"} if self.behind == "water" else set())
        return ["core.optics.rays", "core.optics.materials", "theories.approx.ray_optics"] + \
            ([] if self.piece == "plate" else ["core.data:al_rakic"]) + [f"core.data:{d}" for d in sorted(ids)]

    def header(self):
        r = self.res
        bench = {"piece": self.piece, "material": self.material, "behind": self.behind, "name": K.MEDIA_NAMES[self.material],
                 "colours": [[_r(v, 4) for v in K.line_rgb(K.LASER)]], "unit": 0.005, "width": G.BEAM, "n": _r(r["n"])}
        approx = [T("geometrical optics: every ray by the engine's trace, with Fresnel's reflection at every face; the "
                    "laser: 635 nm, 1 mm wide (assumed), unpolarised")]
        if self.piece == "plate":
            bench.update(t=r["t"], long=r["long"], x0=_r(r["x0"]))
            text = T("A laser beam goes through a block with two parallel faces: it leaves in the direction it came in, "
                     "shifted sideways.")
            approx.append(T("the block's two other sides are matt and absorb"))
        else:
            bench.update(corners=[[_r(v) for v in c] for c in r["corners"]], phi=[_r(v) for v in r["phi"]],
                         critical=_r(r["critical"]))
            text = T("A right-angle prism as a mirror: the light meets the long face from inside beyond the critical "
                     "angle and is totally reflected; the two faces it crosses take a few percent.") \
                if self.piece == "turn" else \
                T("A right-angle prism that sends the light back: both legs reflect it totally, and it returns parallel "
                  "to itself however the prism is turned.")
            approx.append(T("the aluminium mirror: Rakić's constants, bare metal; a mirror of the shop has a protective "
                            "film"))
        if self.material == "crown":
            approx.append(T("the glass: the maker does not name it; SCHOTT N-BK7 stands in, with its absorption"))
        else:
            approx.append(T("acrylic without absorption (its source gives none): the light let through is an upper "
                            "bound"))
        return {"title": T("Refraction: a plate and a prism"), "text": text, "mode": "faces", "bench": bench,
                "measurables": _with_references(MEAS_FACES, self.rows),
                "units": {"t": "°", "x": T("mm")}, "approximations": approx, "actions": []}, {}

    def after_header(self):
        r = self.res
        self.emit({"type": "light", "t": self.t, "n": len(self.xs)},
                  {**r["drawn"].pack(len(self.xs)), "tags": np.round(r["drawn"].leaving(1), 3)})
        self._ledger(r["balance"])
        if self.piece == "plate":
            k = int(np.argmax(np.abs(r["shift"] - self.law)))
            self._check("shift", T("the shift at {a:g}°", a=self.xs[k]), float(r["shift"][k]), float(self.law[k]),
                        T("mm"), T("the traced rays against d·sin(α − γ)/cos γ, where they differ most"), tol=1e-9)
            dev = float(np.abs(r["out"] - np.asarray(self.xs)).max())
            self._check("parallel", T("the direction behind the plate"), dev, None, "°",
                        T("the traced ray's direction less the incident one's, the largest over the angles"),
                        ok=dev < 1e-9)
            return
        inc, below = r["inc"], r["inc"] < r["critical"]
        if self.behind == "air":  # total reflection loses nothing: what is missing the crossed faces and the glass took
            i = int(np.argmin(np.abs(np.asarray(self.xs))))
            R0 = ((r["n"] - 1.0) / (r["n"] + 1.0)) ** 2
            ref = (1.0 - R0) ** 2 * float(r["kept"][i])
            self._check("total", T("light turned with the prism straight"), float(r["turned"][i]), ref, "",
                        T("closed form: twice Fresnel's transmittance at normal incidence, (1 − R₀)², times what the "
                          "glass lets through; the total reflection itself loses nothing"), tol=1e-9)
            lost = float(np.max(r["leak"][~below]))
            self._check("none", T("light through the reflecting faces beyond the critical angle"), lost, None, "",
                        T("at the first meeting with them, over all turns of the prism at which the incidence there "
                          "({a:.2f}–{b:.2f}°) is beyond the critical angle", a=float(inc[~below].min()),
                          b=float(inc[~below].max())), ok=lost == 0.0)


# --- the sheet of paper (Lab part 2) -------------------------------------------------------------------------------------
MEAS_PAPER = [
    {"id": "alpha", "label": T("Angle of incidence"), "unit": "°"},
    {"id": "gamma", "label": T("Angle of refraction, as drawn"), "unit": "°"},
    {"id": "chord_in", "label": T("Half-chord of the incident ray on the circle"), "unit": T("mm")},
    {"id": "chord_out", "label": T("Half-chord of the drawn refracted ray on the circle"), "unit": T("mm")},
    {"id": "shift", "label": T("Distance between the two outer rays"), "unit": T("mm")},
    {"id": "thick", "label": T("The block between its faces"), "unit": T("mm")},
    {"id": "ratio", "label": T("sin α / sin γ, as drawn")},
]


class PaperSimulation(_Base):
    """The block, its outline on the paper and the drawn ray at 10–70°."""

    default_speed = 5.0

    @classmethod
    def check_params(cls, params):
        if params.get("material") not in G.THICK:
            raise Refusal(T("there is no such piece of glass on this bench"), T("choose it from the lists"))

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        p = self.params = dict(params)
        self.check_params(p)
        self.material = p["material"]
        self.wrong = {"gap": float(p.get("gap_mm", 0.0)), "turn": float(p.get("turn_deg", 0.0)),
                      "moved": float(p.get("moved_mm", 0.0))}
        self.xs = [float(a) for a in range(10, 71, 5)]
        r = self.res = G.paper_point(self.material, self.xs, **self.wrong)
        self.rows = [({"alpha": a, "gamma": _r(r["gamma"][i]), "chord_in": _r(r["chord_in"][i]),
                       "chord_out": _r(r["chord_out"][i]), "shift": _r(r["shift"][i]), "thick": r["t"],
                       "ratio": _r(math.sin(math.radians(a)) / math.sin(math.radians(r["gamma"][i])))}, {})
                     for i, a in enumerate(self.xs)]
        self.t = self.xs[0]

    def engine_modules(self):
        return ["core.optics.rays", "core.optics.materials", f"core.data:{K.DATA_IDS[self.material]}"]

    def header(self):
        r = self.res
        approx = [T("a thin ray of yellow light, 589 nm; the ray in the block is what the pencil draws between the two "
                    "outer rays where they cross the outline"),
                  T("your own hand is not computed: a ruler read to ±0.5 mm, a protractor to ±0.5°, pins set to ±0.3 mm "
                    "(errors spread evenly) give n at 60° to ±0.022, ±0.011 and ±0.030 for the acrylic block; the "
                    "angles of a real class's drawing in a maker's guide are off by 1.6° (root mean square): ±0.06"),
                  T("the glass: the maker does not name it; SCHOTT N-BK7 stands in") if self.material == "crown" else
                  T("acrylic: the refractive index of Beadie et al. (2015); other acrylics differ by up to 0.008")]
        return {"title": T("The index of glass, on a sheet of paper"),
                "text": T("The block's outline is drawn on the paper, the ray before and behind the block is marked, the "
                          "block is taken away and the marks are joined."),
                "mode": "paper",
                "bench": {"material": self.material, "name": K.MEDIA_NAMES[self.material], "t": r["t"],
                          "long": G.LONG[self.material], "circle": G.CIRCLE, **self.wrong,
                          "colour": [_r(v, 4) for v in K.line_rgb(K.SODIUM)], "n": _r(r["n"])},
                "measurables": MEAS_PAPER, "units": {"t": "°", "x": T("mm")}, "approximations": approx,
                "actions": []}, {}

    def after_header(self):
        r = self.res
        self.emit({"type": "paper", "t": self.t, "n": len(self.xs)}, {"lines": np.round(r["lines"], 3).astype(np.float32)})
        self._ledger(r["balance"])
        p, a = math.radians(self.wrong["turn"]), np.radians(self.xs)
        ins = p + np.arcsin(np.sin(a - p) / r["n"])
        dev = float(np.abs(np.radians(r["inside"]) - ins).max())
        self._check("snell", T("Snell's law at the block's own face"), dev, None, "",
                    T("the traced ray's direction in the block against Snell's law from the true normal of its face "
                      "(rad), the largest over the angles"), ok=dev < 1e-12)
        k = len(self.xs) // 2
        self._check("drawn", T("n from the drawing at {a:g}°", a=self.xs[k]), self.rows[k][0]["ratio"], r["n"], "",
                    T("what the drawing gives against the block's index: with an outline drawn wide of the block or a "
                      "block turned after it was drawn it differs, and that is the point of the bench"), info=True)


# --- looking into water and glass --------------------------------------------------------------------------------------
MEAS_WATER = [
    {"id": "view", "label": T("Direction of view, from the vertical"), "unit": "°"},
    {"id": "deep_side", "label": T("Depth of the image, eyes side by side"), "unit": T("mm"), "ref": "deep_side_law",
     "ref_label": T("formula")},
    {"id": "deep_up", "label": T("Depth of the image, eyes one above the other"), "unit": T("mm"), "ref": "deep_up_law",
     "ref_label": T("formula")},
    {"id": "nearer", "label": T("That image nearer to you by"), "unit": T("mm")},
    {"id": "other", "label": T("The ray beyond the surface, from the vertical"), "unit": "°"},
    {"id": "P_out", "label": T("Light through the surface along this ray"), "unit": "%"},
    {"id": "deep_side_law", "label": T("Depth by the formula, eyes side by side"), "unit": T("mm")},
    {"id": "deep_up_law", "label": T("Depth by the formula, eyes one above the other"), "unit": T("mm")},
    {"id": "depth", "label": T("True depth"), "unit": T("mm")},
    {"id": "window", "label": T("Half-angle of the bright window"), "unit": "°"},
]


class WaterSimulation(_Base):
    """A point under water seen from the air, the surface seen from under the water, a mark under a glass block."""

    default_speed = 10.0

    @classmethod
    def check_params(cls, params):
        if params.get("place") not in ("above", "below", "glass"):
            raise Refusal(T("there is no such place to look from"), T("choose it from the list"))

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        p = self.params = dict(params)
        self.check_params(p)
        self.place = p["place"]
        self.xs = sorted({float(a) for a in range(0, 81, 2)}
                         | ({48.5, 48.6, 48.7, 49.0} if self.place == "below" else {45.0}))
        if self.place == "below":
            r = self.res = W.from_below(self.xs)
            none = ("deep_side", "deep_up", "nearer", "deep_side_law", "deep_up_law", "depth")
            note = {k: T("the eye is in the water") for k in none}
            self.rows = []
            for i, a in enumerate(self.xs):
                n = dict(note)
                if not math.isfinite(r["out"][i]):
                    n["other"] = NO_RAY
                self.rows.append(({"view": a, "P_out": _pct(r["share"][i]), "other": _r(r["out"][i]),
                                   "window": _r(r["critical"]), **{k: None for k in none}}, n))
        else:
            r = self.res = W.look("water" if self.place == "above" else "glass", self.xs)
            law = [RO.apparent_depth(r["depth"], r["n"], 1.0, a) for a in self.xs]
            self.law = np.array([[float(v) for v in x] for x in law])
            self.rows = [({"view": a, "deep_side": _r(r["side"][i]), "deep_up": _r(r["up"][i, 1]),
                           "nearer": _r(r["up"][i, 0], 6) if a else 0.0, "deep_up_law": _r(self.law[i, 0]),
                           "deep_side_law": _r(self.law[i, 1]), "depth": r["depth"], "other": _r(r["gamma"][i]),
                           "P_out": _pct(r["share"][i]), "window": None},
                          {"window": T("the eye is in the air")}) for i, a in enumerate(self.xs)]
        self.t = self.xs[0]

    def engine_modules(self):
        return ["core.optics.rays", "theories.approx.ray_optics",
                "core.data:schott_n_bk7" if self.place == "glass" else "core.data:water"]

    def header(self):
        r = self.res
        if self.place == "below":
            text = T("The eye is 300 mm under the water and looks up. Inside a round window it sees the world above, "
                     "squeezed into a cone; beyond the critical angle the surface is a mirror for what lies under "
                     "water.")
            bench = {"depth": W.EYE_DEPTH, "critical": _r(r["critical"]), "window": _r(r["window"]),
                     "colour": [_r(v, 4) for v in K.line_rgb(K.SODIUM)]}
        else:
            text = T("A point under water is seen higher than it is: its light bends away from the vertical at the "
                     "surface, and the eyes continue the rays straight back.") if self.place == "above" else \
                T("A mark under a block of glass is seen raised: its light bends away from the vertical at the top face, "
                  "and the eyes continue the rays straight back.")
            bench = {"depth": r["depth"], "colour": [_r(v, 4) for v in K.line_rgb(K.SODIUM)]}
        approx = [T("yellow light, 589 nm; water at 20 °C against the air (IAPWS)") if self.place != "glass" else
                  T("yellow light, 589 nm; the glass: the maker does not name it; SCHOTT N-BK7 stands in"),
                  T("a flat, still surface, its absorption left out")]
        if self.place != "below":
            approx.append(T("two pupils {p:g} mm apart, {e:g} mm from where the light leaves the surface; seen obliquely "
                            "the point has two images: eyes side by side meet it straight above the point, eyes one "
                            "above the other nearer and higher; what a single eye reports is not computed",
                            p=W.PUPILS, e=W.EYE))
        return {"title": T("Looking into water and glass"), "text": text, "mode": "water",
                "bench": {"place": self.place, "n": _r(r["n"]), **bench},
                "measurables": _with_references(MEAS_WATER, self.rows),
                "units": {"t": "°", "x": T("mm")}, "approximations": approx, "actions": []}, {}

    def after_header(self):
        r = self.res
        if self.place == "below":
            self.emit({"type": "sight", "t": self.t, "n": len(self.xs)},
                      {"exit": r["exit"].astype(np.float32), "out": r["out"].astype(np.float32),
                       "share": r["share"].astype(np.float32)})
            self._ledger(r["balance"])
            worst = (0.0, 0.0, 0.0)
            for a, s in zip(self.xs, r["share"]):
                if a < r["critical"]:
                    ref = 1.0 - 0.5 * sum(IF.fresnel(r["n"], 1.0, math.radians(a), p)[2] for p in ("s", "p"))
                    worst = max(worst, (abs(s - ref) / ref, float(s), ref))
            self._check("fresnel", T("light through the surface"), worst[1], worst[2], "",
                        T("the traced share against Fresnel's equations, where they differ most"), tol=1e-9)
            gone = [a for a, s in zip(self.xs, r["share"]) if s == 0.0]
            self._check("critical", T("half-angle of the window"), r["critical"], None, "°",
                        T("arcsin(1/n): the first computed direction with no light through the surface is {a:g}°",
                          a=min(gone)), ok=min(gone) > r["critical"] > max(a for a in self.xs if a not in gone))
            return
        self._ledger(r["balance"])
        n = len(self.xs)
        self.emit({"type": "sight", "t": self.t, "n": n},
                  {"up": r["up"].astype(np.float32), "side": r["side"].astype(np.float32),
                   "exit": r["exit"].astype(np.float32), "exits": r["exits"].astype(np.float32),
                   "slopes": r["slopes"].astype(np.float32)})
        far = float(np.abs(np.stack([r["up"][:, 1] - self.law[:, 0], r["side"] - self.law[:, 1]])).max())
        self._check("depth", T("the images against the formulas for eyes close together"), far, None, T("mm"),
                    T("the largest difference over the directions: two pupils {p:g} mm apart at {e:g} mm against "
                      "H·cos³θ/(n·cos³γ) and H·tan γ/tan θ", p=W.PUPILS, e=W.EYE), ok=far < 0.15)
        k = 0
        self._check("straight", T("depth of the image from straight above"), float(r["side"][k]), r["depth"] / r["n"],
                    T("mm"), T("H/n, n = {n:.4f}", n=r["n"]), tol=1e-3)


# --- the light guides ---------------------------------------------------------------------------------------------------
MEAS_GUIDE = [
    {"id": "theta", "label": T("Light at the entrance, from the axis"), "unit": "°"},
    {"id": "P_end", "label": T("Light out of the far end, at most"), "unit": "%"},
    {"id": "P_guided", "label": T("Of it, guided all the way"), "unit": "%"},
    {"id": "P_back", "label": T("Of it, come back from outside"), "unit": "%"},
    {"id": "P_sides", "label": T("Light lost through the sides"), "unit": "%"},
    {"id": "bounces", "label": T("Reflections on the way (the mean)")},
    {"id": "spread", "label": T("A short flash comes out spread over"), "unit": T("ps")},
]


class BarSimulation(_Base):
    """The S-shaped acrylic bar at 0–60°."""

    default_speed = 5.0

    @classmethod
    def check_params(cls, params):
        if params.get("around") not in ("air", "water") or params.get("lit") not in ("whole", "spot"):
            raise Refusal(T("there is no such light guide on this bench"), T("choose it from the list"))

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        p = self.params = dict(params)
        self.check_params(p)
        self.around, self.lit = p["around"], p["lit"]
        self.xs = [float(a) for a in range(0, 61)]
        r = self.res = B.point(self.around, self.lit, self.xs)
        self.rows = []
        for i, a in enumerate(self.xs):
            notes = {}
            if not math.isfinite(r["bounces"][i]):
                notes["bounces"] = T("no light is guided all the way")
            if not math.isfinite(r["spread"][i]):
                notes["spread"] = T("no light arrives")
            self.rows.append(({"theta": a, "P_end": _pct(r["end"][i]), "P_guided": _pct(r["guided"][i]),
                               "P_back": round(_pct(r["back"][i]), 3), "P_sides": _pct(r["sides"][i]),
                               "bounces": _r(r["bounces"][i], 5), "spread": _r(r["spread"][i], 5)}, notes))
        self.t = self.xs[0]

    def engine_modules(self):
        return ["core.optics.rays", "core.optics.light_guide", "core.data:pmma_beadie2015"] + \
            (["core.data:water"] if self.around == "water" else [])

    def header(self):
        r = self.res
        s, keep = r["shape"], B.tightest(self.around)
        water = self.around == "water"
        text = T("An S-shaped acrylic bar in water, its ends dry. Water leaves only a small step of the index, and most of "
                 "the light goes out through the sides: up to {a:.0f}° in the two bends, at larger angles before the first "
                 "one already. Some of it can come back into the bar further on.", a=B.straight_limit("water")) if water else \
            T("An S-shaped acrylic bar in the air guides the light from end to end by total internal reflection; what is "
              "missing at 0° the two ends reflect.")
        return {"title": T("The light guide: an S-shaped bar"), "text": text, "mode": "bar",
                "bench": {"around": self.around, "lit": self.lit, "outline": B.outline(), "half": B.HALF,
                          "length": B.LENGTH, "z2": _r(s["z2"]), "arc": B.ARC, "unit": 0.01,
                          "colours": [[_r(v, 4) for v in K.line_rgb(K.LASER)]],
                          "width": 2 * B.HALF if self.lit == "whole" else B.SPOT, "keeps": _r(keep, 4)},
                "measurables": MEAS_GUIDE, "units": {"t": "°", "x": T("mm")},
                "approximations": [
                    T("geometrical optics: every ray by the engine's trace, with Fresnel's reflection at every face; "
                      "parallel light, 635 nm, in the plane of the bends; polished faces"),
                    T("the acrylic's own absorption is left out (its source gives none): every share is an upper bound; "
                      "the absorption published for two other makers' acrylics would leave about 37 % after the bar's "
                      "253 mm"),
                    T("the arcs' radius of 90 mm is assumed: the maker prints none; from 60 to 120 mm the light out of "
                      "the far end changes by less than 2 points in the air at 0°, from 1 to 23 % in water"),
                    T("light along the axis is kept by an arc of a radius above {R:.0f} mm", R=keep),
                    T("the flash's spread: all its light comes in at the one angle set; from the moment 5 % of the light that "
                      "gets through has come out to the moment 95 % has. Its rays go different ways through the bends"),
                    T("why there is no jet of water here: a smooth jet of 5 mm would keep light along its axis above a "
                      "radius of 18 mm and lose nothing; what a real jet shows are its ripples, which we cannot "
                      "compute"),
                    T("drawn: a few rays and every branch above 1 % of its ray's light")],
                "actions": []}, {}

    def after_header(self):
        r = self.res
        pk = r["drawn"].pack(len(self.xs))
        self.emit({"type": "light", "t": self.t, "n": len(self.xs)}, pk)
        self._ledger(r["gap"])
        self._check("floor", T("light too faint to follow"), r["floor"], None, "",
                    T("the sum of the branches below 0.01 % of their ray's light, the largest over the angles"),
                    ok=r["floor"] < 2e-3)
        n = K.ACRYLIC.n(K.LASER)
        R0 = ((n - 1) / (n + 1)) ** 2
        if self.around == "air":
            self._check("ends", T("light out of the far end at 0°"), float(r["end"][0]), None, "",
                        T("at most (1 − R₀)/(1 + R₀) = {v:.4f}: the two ends' reflections, their light going to and fro "
                          "counted; the arcs let {s:.2f} % out through the sides", v=(1 - R0) / (1 + R0),
                          s=100 * float(r["sides"][0])),
                        ok=(1 - R0) ** 2 - 2e-3 < r["end"][0] <= (1 - R0) / (1 + R0) + 1e-9)


SHOWN = 8.0  # mm: the piece of the straight fibre that is drawn, to scale (its light turns as it does: no width stretched)
COUPLING = 0.05  # assumed: the reading's error from setting the light on another piece of the fibre
MEAS_FIBRE = [
    {"id": "P_rel", "label": T("Light out of the far end, of that at 0°"), "unit": "%"},
    {"id": "P_abs", "label": T("Light out of the far end, of the light on the end"), "unit": "%", "sigma": "P_err"},
    {"id": "P_err", "label": T("Error of setting the light on the end"), "unit": "%"},
    {"id": "length", "label": T("Length of the fibre"), "unit": T("m")},
]
#: the straight fibre's: its loss stands at the maker's limit, so its light is no upper bound as the bar's; light at one
#: angle comes out of it all at one time, later than light along the axis (in the bar it comes spread)
_STRAIGHT = {"P_end": T("Light out of the far end"), "spread": T("Later than light along the axis by")}
MEAS_STRAIGHT = [{**m, "label": _STRAIGHT.get(m["id"], m["label"])} for m in MEAS_GUIDE] + MEAS_FIBRE


class FibreSimulation(_Base):
    """A straight plastic fibre: Explore «Light guide» (1 m, 0–60°) and Lab part 4 (1–50 m, 0–45°)."""

    default_speed = 5.0

    @classmethod
    def check_params(cls, params):
        length = float(params.get("length_m", 1.0))
        if not 0.1 <= length <= 100.0 or params.get("fibre_light") not in ("beam", "spot"):
            raise Refusal(T("a fibre of {L:g} m is outside this bench's 0.1–100 m", L=length),
                          T("choose a length between them"))

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        p = self.params = dict(params)
        self.check_params(p)
        self.length, self.spot = float(p["length_m"]), p["fibre_light"] == "spot"
        self.lab = p.get("span") == "lab4"
        if self.lab:
            self.xs = sorted({float(a) for a in range(0, 25, 2)} | {0.5 * k for k in range(50, 77)}
                             | {float(a) for a in range(38, 46)} | {30.1})
        else:
            self.xs = [float(a) for a in range(0, 61)]
        self.res = [F.straight(1e3 * self.length, a, self.spot) for a in self.xs]
        s0 = self.res[0]
        self.res_angle = LG.acceptance(*F.guide().indices(F.LAM))["angle"] + 1e-9  # degrees: the steepest axial ray
        self.rows = []
        for a, s in zip(self.xs, self.res):
            lit = s["accepted"] > 0
            notes = {} if lit else {k: T("no light is guided all the way") for k in ("bounces", "spread")}
            axial = a <= self.res_angle
            if lit and not axial:
                notes["bounces"] = T("only skew rays are guided")
            self.rows.append(({"theta": a, "P_end": _pct(s["out"]), "P_guided": _pct(s["out"]), "P_back": 0.0,
                               "P_sides": _pct(max(0.0, (1.0 - s["accepted"]) * math.sqrt(s["ends"])
                                                   * (1.0 if self.spot else math.cos(math.radians(a))))),
                               "bounces": _r(s["reflections"], 5) if axial else None,
                               "spread": _r(1e3 * (s["delay_ns"] - s0["delay_ns"]), 5) if lit else None,
                               "P_rel": _pct(s["out"] / s0["out"]), "P_abs": _pct(s["out"]),
                               "P_err": _pct(COUPLING * s["out"]), "length": self.length}, notes))
        self.t = self.xs[0]
        self.drawn = self._drawn()

    def _drawn(self) -> dict:
        """The first ``SHOWN`` mm of the fibre: five rays across its plane at every angle; what enters the cladding ends in
        the jacket."""
        g = F.guide(LG.Straight(SHOWN, LG.ABSORBER), loss=False)
        n1, _ = g.indices(F.LAM)
        x = np.linspace(-0.7, 0.7, 5) * (0.5 * F.SPOT_MM if self.spot else g.core_radius)
        first, s_all, x_all, kept = [0], [], [], []
        for a in self.xs:
            si = math.sin(math.radians(a)) / n1
            P = np.stack([x, 0 * x, 0 * x], 1)
            V = np.repeat([[si, math.sqrt(1 - si * si), 0.0]], len(x), 0)
            tr = LG.trace_guide(g, F.LAM, P, V, seed=1, polylines=len(x))
            for q in tr.polylines:
                s_all.append(q.s)
                x_all.append(q.x)
                first.append(first[-1] + len(q.s))
                kept.append(q.fate == "core")
        return {"first": np.array(first, np.int32), "s": np.round(np.concatenate(s_all), 3).astype(np.float32),
                "x": np.round(np.concatenate(x_all), 4).astype(np.float32), "kept": np.array(kept, np.uint8)}

    def engine_modules(self):
        return ["core.optics.light_guide", "core.data:pmma_beadie2015"]

    def header(self):
        g = F.guide()
        acc = LG.acceptance(*g.indices(F.LAM))
        approx = [T("the fibre: Mitsubishi Eska CK-40, core 0.98 mm, cladding 1.00 mm, n = 1.49, NA 0.5, loss at its "
                    "limit of 200 dB/km at 650 nm (the maker's sheet of 2019); the cladding's index from the NA"),
                  T("the engine's closed forms for a straight round guide in a black jacket: every ray across the whole "
                    "end, the skew ones that wind round the axis too (beyond the largest angle only they are guided); "
                    "the loss is taken as the same at every angle but for the longer way; the reflections counted are those of a ray through the axis"),
                  T("the parallel light is wider than the fibre: a tilted end catches cos θ of it") if not self.spot else
                  T("the light is focused on a spot of 0.2 mm in the middle of the end and all of it enters there; the "
                    "lens's own cone (about ±0.6°) is left out"),
                  T("the light at one angle comes out all at once, later than light along the axis; a flash that fills every "
                    "angle up to {a:.1f}° would come out spread over {t:.0f} ps per metre", a=acc["angle"],
                    t=1e3 * (F.straight(1e3, acc["angle"] - 1e-9, False)["delay_ns"]
                             - F.straight(1e3, 0.0, False)["delay_ns"]))]
        if self.lab:
            approx.append(T("setting the light on another piece of the fibre gives a reading good to ±5 % (assumed): "
                            "with it two pieces of 1 and 2 m measure the loss to ±307 dB/km, 1 and 10 m to ±34, 1 and "
                            "50 m to ±6"))
        return {"title": T("The light guide: a plastic fibre"),
                "text": T("A plastic optical fibre: a core in a cladding of a smaller index. Light within {a:.1f}° of "
                          "the axis is totally reflected at the cladding and stays in the core; steeper light goes "
                          "through the cladding into the black jacket.", a=acc["angle"]),
                "mode": "fibre",
                "bench": {"core": 2 * g.core_radius, "clad": 2 * g.clad_radius, "length": self.length, "spot": self.spot,
                          "spot_mm": F.SPOT_MM, "shown": SHOWN, "angle": _r(acc["angle"]), "na": _r(acc["na"]),
                          "colour": [_r(v, 4) for v in K.line_rgb(F.LAM)], "rays": 5, "chart": not self.lab},
                "measurables": MEAS_STRAIGHT, "units": {"t": "°", "x": T("mm")}, "approximations": approx,
                "actions": []}, {}

    def after_header(self):
        self.emit({"type": "fibre", "t": self.t, "n": len(self.xs)}, self.drawn)
        g = F.guide()
        acc, s0 = LG.acceptance(*g.indices(F.LAM)), self.res[0]
        self._check("na", T("largest angle that is guided"), acc["angle"], 30.0, "°",
                    T("arcsin NA, NA = √(n₁² − n₂²) of the engine's fibre against the maker's 0.5"), tol=1e-9)
        ref = 10 ** (-0.1 * 0.2 * self.length)
        self._check("loss", T("light left by the core at 0°"), s0["bulk"], ref, "",
                    T("10^(−0.02 per metre): the maker's 200 dB/km over {L:g} m", L=self.length), tol=1e-9)
        # the drawn rays are followed one by one, the numbers are closed forms: they agree on which angles are guided
        kept = self.drawn["kept"].reshape(len(self.xs), -1)
        mid = kept[:, kept.shape[1] // 2].astype(bool)
        ok = all(bool(k) == (a <= acc["angle"] + 1e-9) for a, k in zip(self.xs, mid))
        self._check("traced", T("the ray through the axis, followed from wall to wall"), None, None, "",
                    T("it stays in the core at every computed angle up to {a:.1f}° and leaves it at every steeper one",
                      a=acc["angle"]), ok=ok)


# --- the flash (Watch) --------------------------------------------------------------------------------------------------
NS = 1e-9
FLASH_AIR, FLASH_WATER, FLASH_END = 0.0, 1.9 * NS, 3.7 * NS  # when each flash starts; when the light is gone
FLASH_BEFORE = 12.0  # mm: the flash starts so far before the bar's end


class FlashSimulation(_Base):
    """A short flash through the S-bar in the air, then in water: the light's front on every drawn ray."""

    default_speed = 1.3e-10
    speed_range = (1e-13, 1e-8)

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        self.params = dict(params)
        self.runs = {a: B.drawn(a, "whole", [0.0], faint=1e-2, before=FLASH_BEFORE, count=11) for a in ("air", "water")}
        self.ends = {a: B.point(a, "whole", [0.0]) for a in ("air", "water")}

    def engine_modules(self):
        return ["core.optics.rays", "core.data:pmma_beadie2015", "core.data:water"]

    def header(self):
        s = B.shape()
        return {"title": T("A flash in the light guide"),
                "text": T("A flash too short to see runs through an S-shaped acrylic bar, first in the air, then in "
                          "water. Time is slowed down about eight billion times."),
                "mode": "flash",
                "bench": {"outline": B.outline(), "half": B.HALF, "length": B.LENGTH, "z2": _r(s["z2"]), "arc": B.ARC,
                          "unit": 0.01, "colours": [[_r(v, 4) for v in K.line_rgb(K.LASER)]], "width": 2 * B.HALF,
                          "around": "air", "lit": "whole", "before": FLASH_BEFORE},
                "measurables": [], "units": {"t": T("s"), "x": T("mm"), "t_show": {"unit": T("ns"), "s": NS}},
                "approximations": [
                    T("the light's front on every ray: the group index of acrylic {n:.4f} at 635 nm; the flash's own "
                      "length is not shown", n=K.ACRYLIC.group_index(K.LASER)),
                    T("the acrylic's own absorption is left out (its source gives none): every share is an upper bound; "
                      "the absorption published for two other makers' acrylics would leave about 37 % after the bar's "
                      "253 mm"),
                    T("the arcs' radius of 90 mm is assumed: the maker prints none; from 60 to 120 mm the light out of "
                      "the far end changes by less than 2 points in the air at 0°, from 1 to 23 % in water")],
                "actions": []}, {}

    def after_header(self):
        for k, a in enumerate(("air", "water")):
            dr = self.runs[a]
            self.emit({"type": "light", "t": self.t, "k": k, "n": 1, "around": a, "index": [_r(v) for v in dr.media],
                       "end": _pct(self.ends[a]["end"][0], 4),
                       "arrives": _r(FLASH_BEFORE + self.ends[a]["late"][0], 6)}, dr.pack(1, paths=True))
        self._ledger(max(e["gap"] for e in self.ends.values()))
        t = B.shape()["path"] * K.ACRYLIC.group_index(K.LASER) / B.C_MM_NS
        self._check("time", T("the light along the bar's axis"), t, None, T("ns"),
                    T("253 mm of the axis at the group index; from wall to wall the light goes {f:.0f}–{g:.0f} % farther",
                      f=100 * (self._arrival("early") / t - 1), g=100 * (self._arrival("late") / t - 1)), info=True)

    def _arrival(self, which: str) -> float:
        """When the first or the last 5 % of the light arrives at the far end in the air, ns after the near one."""
        return self.ends["air"][which][0] / B.C_MM_NS

    def frame(self):
        water = self.t >= FLASH_WATER - 1e-15
        return {"k": int(water), "front": _r((self.t - (FLASH_WATER if water else FLASH_AIR)) / NS * B.C_MM_NS, 7)}, {}


# --- the bent fibre -----------------------------------------------------------------------------------------------------
MEAS_BEND = [
    {"id": "turn", "label": T("The fibre bent by"), "unit": "°"},
    {"id": "loss_even", "label": T("Loss, the aperture filled evenly"), "unit": T("dB"), "sigma": "err_even"},
    {"id": "loss_wide", "label": T("Loss, light 30° wide at half height"), "unit": T("dB"), "sigma": "err_wide"},
    {"id": "loss_narrow", "label": T("Loss, light of 18° at 1/e²"), "unit": T("dB"), "sigma": "err_narrow"},
    {"id": "err_even", "label": T("Its statistical error"), "unit": T("dB")},
    {"id": "err_wide", "label": T("Its statistical error, 30°"), "unit": T("dB")},
    {"id": "err_narrow", "label": T("Its statistical error, 18°"), "unit": T("dB")},
    {"id": "measured", "label": T("Measured by Losada et al. 2016, one turn"), "unit": T("dB"), "sigma": "measured_err"},
    {"id": "measured_err", "label": T("Its standard deviation"), "unit": T("dB")},
    {"id": "goes_on", "label": T("Light that goes on in the fibre (evenly filled)"), "unit": "%"},
    {"id": "lost", "label": T("Light lost at the bend (evenly filled)"), "unit": "%"},
]


class BendSimulation(_Base):
    """One turn of the plastic fibre: its loss at every angle, for the limit chosen; the other limit beside it."""

    default_speed = 30.0

    @classmethod
    def check_params(cls, params):
        R = float(params.get("radius_mm", 25.0))
        if not 2.0 <= R <= 100.0 or params.get("outside") not in ("jacket", "bare"):
            raise Refusal(T("a bend of {R:g} mm is outside this bench's 2–100 mm", R=R),
                          T("choose a radius between them"))

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        p = self.params = dict(params)
        self.check_params(p)
        self.radius, self.outside = float(p["radius_mm"]), p["outside"]
        n = int(p.get("rays", F.N_RAYS))
        self.runs = {o: F.turn(self.radius, o, n=n, seed=self.seed) for o in ("jacket", "bare")}
        self.xs = [float(a) for a in self.runs[self.outside]["angles"]]
        self.ways = F.drawn(self.radius, self.outside, seed=self.seed)
        r = self.runs[self.outside]
        m = F.MEASURED.get(self.radius)
        self.rows = []
        for i, a in enumerate(self.xs):
            notes = {}
            row = {"turn": a, "goes_on": _pct(r["shares"]["guided"][i], 5), "lost": _pct(1 - r["shares"]["guided"][i], 5)}
            for k in F.LAUNCHES:
                row[f"loss_{k}"], row[f"err_{k}"] = _r(r["loss"][k][i], 5), _r(r["err"][k][i], 3)
            if m is not None and a == 360.0:
                row["measured"], row["measured_err"] = m, F.MEASURED_ERROR[self.radius]
            else:
                row["measured"] = row["measured_err"] = None
                notes["measured"] = T("measured at this radius: none") if m is None else \
                    T("for a whole turn only")
            self.rows.append((row, notes))
        self.t = self.xs[0]

    def engine_modules(self):
        return ["core.optics.light_guide", "core.data:pmma_beadie2015"]

    def header(self):
        r = self.runs[self.outside]
        below = self.radius < F.MIN_RADIUS
        text = [T("One turn of a plastic fibre round a rod of {R:g} mm radius to its axis. Light that meets the outer "
                  "wall too steeply enters the cladding.", R=self.radius)]
        approx = [
            T("two limits, because no source says what the light in the cladding meets outside: a black jacket takes "
              "all of it; a fibre bare in the bend keeps it until the jacketed part behind the bend, where it is lost"),
            T("the light's angles at the entrance are an assumption too, so three of them are computed: the aperture "
              "filled evenly, light 30° wide at half height (what the paper takes for its LED), light of 18° at 1/e²"),
            T("measured: M. A. Losada, A. López, J. Mateo, Opt. Express 24, 15710 (2016), Fig. 7, one turn, a wide LED "
              "source at 660 nm, read off the plot with the standard deviations it shows (at 25 mm there is none to see: "
              "±0.05 dB taken)"),
            T("that a measured point lies near a computed curve is no proof of the model: the paper gives neither what "
              "surrounds the bent fibre nor the light's angles, and its loss against the angle of the light is not "
              "reproduced (it is flat up to 9–16° and then rises steeply); near agreement is a hypothesis"),
            T("the loss need not grow steadily with the turn's angle: light outside the core's guided range at one "
              "angle can be back in it at another (a fibre bare in a bend of 3 mm: more at 30° than at 90°)"),
            T("the maker's limit: no bend tighter than 25 mm. A turn of {R:g} mm stretches the fibre's outer side by "
              "{s:.1f} %; what the stretching does to the plastic is not computed", R=self.radius,
              s=100 * r["stretch"]),
            T("a Monte Carlo of {n:d} rays: the errors shown are its statistical ones; the plastic's own loss over the "
              "turn (below 0.04 dB) is left out", n=r["rays"]),
            T("drawn: 12 rays in the plane of the bend, the turn unrolled: along the turn's angle and across the fibre, "
              "not to one scale; a single ray after a whole turn is an example, not a prediction")]
        return {"title": T("The bent light guide: a plastic fibre"), "text": text[0], "mode": "bend",
                "bench": {"R": self.radius, "outside": self.outside, "below": below, "min": F.MIN_RADIUS,
                          "turns": self.xs, "stretch": _r(100 * r["stretch"], 3), "core": 0.98, "clad": 1.0,
                          "measured": F.MEASURED.get(self.radius), "measured_err": F.MEASURED_ERROR.get(self.radius),
                          "colour": [_r(v, 4) for v in K.line_rgb(F.LAM)]},
                "measurables": MEAS_BEND, "units": {"t": "°", "x": T("mm")}, "approximations": approx,
                "actions": []}, {}

    def after_header(self):
        order = [self.outside, "bare" if self.outside == "jacket" else "jacket"]
        curves = np.array([[self.runs[o]["loss"][k] for k in F.LAUNCHES] for o in order])
        first = np.cumsum([0] + [len(w[0]) for w in self.ways])
        self.emit({"type": "turn", "t": self.t, "n": len(self.xs), "limits": order},
                  {"curves": np.round(curves, 4).astype(np.float32), "first": first.astype(np.int32),
                   "a": np.round(np.concatenate([w[0] for w in self.ways]), 2).astype(np.float32),
                   "x": np.round(np.concatenate([w[1] for w in self.ways]), 3).astype(np.float32),
                   "lost": np.array([w[2] != "core" for w in self.ways], np.uint8)})
        r = self.runs[self.outside]
        self._ledger(max(x["gap"] for x in self.runs.values()))
        g = r["guide"]
        n1, n2 = g.indices(F.LAM)
        keep = LG.bend_limit(n1, n2, g.core_radius)
        self._check("limit", T("bend that keeps light along the axis"), keep, None, T("mm"),
                    T("closed form a·(n₁ + n₂)/(n₁ − n₂) for the core's radius a: a tighter turn loses even that light"),
                    info=True)
        jacket, bare = (self.runs[o]["shares"]["guided"][-1] for o in ("jacket", "bare"))
        self._check("order", T("light after one turn: bare in the bend, less with a black jacket"), float(bare - jacket),
                    None, "", T("a jacket only takes light away: the two limits stand in this order"),
                    ok=bare >= jacket)
