# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S38's benches as worlds (RULES.md §10, «A different simulation per set-up»; ``viz.Simulation`` dispatches by the
parameter ``bench``):

* ``SlitsWorld`` (static) — a laser through one of LD's slit diaphragms onto a screen: the pattern across the slits
  (``pattern``: the profile on the screen relative to the open beam's centre, and the free beam's profile along them),
  its maxima as an eye counts them, the light the diaphragm passes; the second method in the checks;
* ``GratingWorld`` (static) — a laser or the lamp through a grating onto a screen 1.20 m wide: the orders that leave
  the plate's back face, their powers (s, p) and places, the trapped ones; for the lamp the spectra's colours
  (``strip``);
* ``FilmWorld`` (an axis over the film's thickness, 0–1500 nm) — a soap film in a frame lit by daylight or the lamp:
  the reflected spectrum at each thickness (``film``) and the colour of every thickness (in the header);
* ``PolarWorld`` (an axis over the analyser's angle, 0–360°) — two or three polariser sheets, or the light reflected by
  a glass plate at Brewster's angle or at 50°, behind them the analyser and a light meter;
* ``TurningWorld`` (time) — the analyser turning behind a polariser, then crossed, then a third sheet inserted between
  them and turned (the Watch).

Orchestration only: every law is the engine's (``optics.py``); the worlds say what the bench shows and check it.
"""

from __future__ import annotations

import math

import numpy as np
from lfviz.headless import PointRefused
from lfviz.sim import Simulation as BaseSimulation

from lfphys.i18n import T, join

from . import kit
from . import optics as O

#: the second method's tolerance on the slits' pattern (relative to its brightest point): measured ≤ 4.2·10⁻⁵ on the
#: Explore grid (the angular spectrum's window and samples against the quadrature)
TOL_RS = 2e-4
#: the free beam's centre by the angular spectrum against |q₀/q| (measured ≤ 2.3·10⁻⁸ on the benches' distances: the
#: 0.5 µm samples)
TOL_FREE = 1e-6
#: the gratings' truncation estimate. The reliefs: the solver's own (``gratings.TOLERANCE``, the same value), measured
#: ≤ 8.6·10⁻⁴ at the lasers' lines and ≤ 2.0·10⁻³ over the lamp's. The aluminium lines: the largest change of an
#: efficiency with 3/4 of the window, measured ≤ 6·10⁻⁴; a change, not the error: for them in p light it is up to 15
#: times below the change against a ±400 window (that change at most 8.7·10⁻⁴ at the lasers' lines, 1.7·10⁻³ over the
#: lamp's 400–700 nm: review R-S38 F6, its response_checks/truncation_400.py); the lamp's 31 wavelengths on them are
#: solved without it (the cost)
TOL_TRUNC = 2e-3
#: the film's Airy formula against the layers' matrices; the polarisers' matrices against the closed forms
TOL_FILM = 1e-12
TOL_POLAR = 1e-12
ANALYSER = tuple(float(a) for a in range(0, 361, 5))
#: Lab work's screen positions (m): moved along the bench in steps
LAB_L_SLITS = (1.0, 1.25, 1.5, 1.75, 2.0)
LAB_L_GRATING = (0.5, 0.6, 0.7, 0.8, 0.9, 1.0)


def _r(x, digits: int = 6):
    return None if x is None else float(f"{float(x):.{digits}g}")


def _shown(text):
    if not isinstance(text, T) or not text.args:
        return text
    return T(text.msgid, **{k: (_r(v) if isinstance(v, float) and math.isfinite(v) else _shown(v))
                            for k, v in text.args.items()})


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


def _laser_lam(params) -> float:
    """The light's wavelength (m) for a laser: the He-Ne's line, or the diode unit's (``diode_nm``)."""
    if params.get("light", params.get("laser")) == "diode":
        return float(params.get("diode_nm", 635.0)) * 1e-9
    return kit.LASERS["he_ne"]["lam"]


# ======================================================================================================================
# slits
# ======================================================================================================================
class SlitsWorld(_Base):
    """A static point (Explore), or with ``positions`` "steps" an axis over the screen's distance (Lab work: the screen
    moved along the bench; each position its own pattern and checks)."""

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        p = self.params = dict(params)
        self.laser, self.dia = p["laser"], p["diaphragm"]
        self.steps = p.get("positions", "one") == "steps"
        self.Ls = list(LAB_L_SLITS) if self.steps else [float(p["L_m"])]
        self.rs = {L: O.slit_pattern(self.laser, self.dia, L) for L in self.Ls}
        self.L_shown = None

    def axis_values(self):
        return list(self.Ls)

    def engine_modules(self):
        return ["core.optics.angular_spectrum", "core.optics.scalar", "core.data_optics", "tools.colour"]

    def header(self):
        r, D = self.rs[self.Ls[0]], kit.DIAPHRAGMS[self.dia]
        lam_nm = r["lam"] * 1e9
        meas = [{"id": "L", "label": T("Screen from the diaphragm"), "unit": "m"},
                {"id": "screen", "label": T("Screen's distance"), "unit": "m"},
                {"id": "g", "label": T("Slit spacing g (printed)"), "unit": "mm"},
                {"id": "b", "label": T("Slit width b (printed)"), "unit": "mm"},
                {"id": "x1", "label": T("First maximum beside the centre"), "unit": "mm", "ref": "w_ref",
                 "ref_label": T("λL/g")},
                {"id": "w_ref", "label": T("λL/g"), "unit": "mm"},
                {"id": "x_first", "label": T("Centre to the first bright fringe seen"), "unit": "mm"},
                {"id": "x_last", "label": T("Centre to the last bright fringe seen"), "unit": "mm"},
                {"id": "n_last", "label": T("Bright fringes seen on one side")},
                {"id": "I_c", "label": T("Brightest point, of the open beam's centre"), "unit": "%"},
                {"id": "P_pass", "label": T("Light through the diaphragm"), "unit": "%"}]
        title = (T("{laser} through {dia}, the screen moved along the bench", laser=kit.LASER_TEXT[self.laser],
                   dia=kit.DIAPHRAGM_TEXT[self.dia]) if self.steps else
                 T("{laser} through {dia}, screen at {L:g} m", laser=kit.LASER_TEXT[self.laser],
                   dia=kit.DIAPHRAGM_TEXT[self.dia], L=float(self.Ls[0])))
        h = {"title": title,
             "text": T("The laser's beam falls on the slits of a photographic diaphragm and the light goes on to a "
                       "screen. The pattern is computed in this run: the beam's Gaussian field inside the slits, "
                       "nothing on the film, propagated to the screen by the exact angular spectrum, and checked by the "
                       "Rayleigh–Sommerfeld integral."),
             "bench": {"kind": "slits", "laser": self.laser, "lam_nm": lam_nm, "rgb": O.line_rgb(lam_nm),
                       "diaphragm": self.dia, "maker": D["maker"], "N": D["N"], "g_mm": 1e3 * D["g"],
                       "b_mm": 1e3 * kit.SLIT_B, "edges_mm": [[1e3 * a, 1e3 * b] for a, b in r["edges"]],
                       "z1": kit.Z_DIAPHRAGM, "w_diaphragm_mm": 1e3 * r["w_diaphragm"], "seen_frac": kit.SEEN,
                       "Ls": list(self.Ls)},
             "measurables": meas, "units": {"t": T("m") if self.steps else T("s")}, "actions": [],
             "approximations": self._approx()}
        return h, {}

    def _approx(self):
        return [T("Kirchhoff's boundary values: the beam's field inside each slit as if the film were not there, "
                  "nothing on the film (b/λ ≈ 315); the film's own thickness and the clear gelatine's transmission "
                  "not modelled"),
                T("the laser a coherent Gaussian beam of its printed diameter, its waist at the exit window, 0.20 m "
                  "before the diaphragm (assumptions); the diode's real beam is not Gaussian"),
                T("the slits longer than the beam is wide: along them the beam goes on freely; the two directions "
                  "are propagated separately (their coupling below 3·10⁻⁴ rad of phase, computed per point)"),
                T("a fringe counts as seen when it reaches 1 % of the brightest point and, on each side, the darkest "
                  "gap between it and the next brighter fringe lies at least 1 % of the brightest point below it: an "
                  "eye that misses a difference below 1 % misses a shallower dip too, so two humps with a shallower "
                  "dip between them are one band, counted once (an assumption on the eye; the counts at 0.3 % and "
                  "3 % are in the checks)"),
                T("Kirchhoff's boundary values are the model's own error, not estimated by a second model: of the "
                  "order λ/b ≈ 3·10⁻³ of the field near the slits' edges")]

    def _meas(self, L):
        r, D = self.rs[L], kit.DIAPHRAGMS[self.dia]
        rt = r["right"]
        return {"L": L, "screen": L, "g": 1e3 * D["g"], "b": 1e3 * kit.SLIT_B,
                "x1": None if r["x1"] is None else _r(1e3 * r["x1"]), "w_ref": _r(1e3 * r["w_ref"]),
                "x_first": _r(1e3 * rt[0][0]) if rt else None,
                "x_last": _r(1e3 * rt[-1][0]) if rt else None, "n_last": len(rt),
                "I_c": _r(100.0 * r["peak"]), "P_pass": _r(100.0 * r["frac"])}

    def _send(self, L, t):
        r = self.rs[L]
        self.emit({"type": "pattern", "t": t, "L": L, "replace": True, "half_mm": 1e3 * r["half"],
                   "w_screen_mm": 1e3 * r["w_screen"], "peak": r["peak"], "seen_mm": [_r(1e3 * p[0]) for p in r["seen"]]},
                  {"x": (1e3 * r["x"]).astype(np.float64), "I": r["I"].astype(np.float64),
                   "y": (1e3 * r["y"]).astype(np.float64), "Iy": r["Iy"].astype(np.float64)})
        self._check("rs", T("the pattern by the Rayleigh–Sommerfeld integral"), r["dev_rs"], None, "",
                    T("the largest difference of the intensity at 81 points of the screen between the angular spectrum "
                      "and the exact Rayleigh–Sommerfeld integral of the same field in the slits (Gauss–Legendre "
                      "quadrature, the engine's kernel), relative to the brightest point"), TOL_RS,
                    ok=r["dev_rs"] <= TOL_RS, t=t)
        self._check("free", T("the open beam's centre on the screen"), r["free_as"], r["free_closed"], "",
                    T("the beam without the diaphragm by the angular spectrum against the closed form |q₀/q| of a "
                      "Gaussian beam (intensity along one axis)"), TOL_FREE, t=t)
        B = r["B"]
        self._check("beam", T("the laser's beam"), 1e3 * B["div_printed"], 1e3 * B["div_tem00"], "mrad",
                    T("a Gaussian beam of the printed diameter {d:.2f} mm spreads by 2λ/(πw₀) = {t:.2f} mrad; the "
                      "maker prints {p:.2f} mrad; at the diaphragm the beam is {wd:.3f} mm wide (1/e² half-width), at "
                      "the screen {ws:.3f} mm", d=2e3 * B["w0"], t=1e3 * B["div_tem00"], p=1e3 * B["div_printed"],
                      wd=1e3 * r["w_diaphragm"], ws=1e3 * r["w_screen"]), None, info=True, t=t)
        mx = join([T("{x:.2f}/{h:.2g}/{p:.2g}", x=1e3 * x, h=100 * h, p=100 * q) for x, h, q in r["maxima"] if x >= -1e-6][:60])
        self._check("maxima", T("every maximum on the right half (mm / % of the brightest / its prominence, %)"),
                    len(r["maxima"]), None, "", mx, None, info=True, t=t)
        bd = r["band"]
        band = join([T("{s:g} %: {n:d} / {x} / {q}", s=100 * s, n=v["n"], x="—" if v["x_last"] is None else T("{x:.2f}", x=1e3 * v["x_last"]),
                       q="—" if v["ratio"] is None else T("{q:.3f}", q=v["ratio"])) for s, v in bd.items()])
        self._check("band", T("the fringes seen on one side by a sharper and a duller eye"), bd[kit.SEEN]["n"], None, "",
                    T("an eye that sees a fringe down to 0.3 %, 1 % (the bench's) or 3 % of the brightest point "
                      "(the threshold: the bright fringes seen on one side / the centre to the last one, mm / that "
                      "distance over their number, in λL/g): {list}", list=band), None, info=True, t=t)
        self._check("coupling", T("the two directions propagated apart"), r["coupling"], None, "rad",
                    T("the phase the exact propagation would add by coupling the directions across and along the "
                      "slits, at the screen's edge: (q_y²L/2k)·θ_x²/2 with q_y = 2/w at the diaphragm"), None,
                    info=True, t=t)

    def advance(self, t_target):
        L = min(self.Ls, key=lambda x: abs(x - t_target)) if self.steps else self.Ls[0]
        self.t = float(t_target)
        if L != self.L_shown:
            self.L_shown = L
            self._send(L, L if self.steps else 0.0)

    def frame(self):
        L = self.L_shown if self.L_shown is not None else self.Ls[0]
        return {"L": L, "meas": self._meas(L)}, {}


# ======================================================================================================================
# gratings
# ======================================================================================================================
class GratingWorld(_Base):
    """A static point (Explore), or with ``positions`` "steps" an axis over the screen's distance (Lab work)."""

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        p = self.params = dict(params)
        self.g, self.prof, self.light = p["grating"], p["profile"], p["light"]
        if self.prof not in kit.GRATINGS[self.g]["profiles"]:
            raise PointRefused(T("{g} is a grating of aluminium lines (an amplitude grating)",
                                 g=kit.GRATINGS[self.g]["name"]),
                               T("take the lines, or a grating of 100, 300 or 600 lines/mm for a relief"))
        self.steps = p.get("positions", "one") == "steps"
        self.Ls = list(LAB_L_GRATING) if self.steps else [float(p["L_m"])]
        self.L_shown = None
        self.sent = False
        if self.light == "lamp":
            self.strips = {L: O.lamp_strip(self.g, self.prof, L) for L in self.Ls}
            self.run = next(r for r in self.strips[self.Ls[0]]["runs"] if abs(r["lam_nm"] - 550.0) < 1e-9)
            self.lam_nm = 550.0
        else:
            self.lam_nm = _laser_lam(p) * 1e9
            self.run = O.grating_orders(self.g, self.prof, self.lam_nm)
        laser = "he_ne" if self.light == "lamp" else self.light
        self.B = O.beam(laser, self.lam_nm * 1e-9)
        self.orders, self.raw = [], {}
        pmax = max(o["P"] for o in self.run["orders"] if not o["trapped"])
        for o in self.run["orders"]:
            if o["trapped"]:
                if 0 < o["m"] <= 6:
                    self.orders.append({"m": o["m"], "trapped": True, "Ts": o["Ts"], "Tp": o["Tp"],
                                        "th_g": math.degrees(o["th_g"])})
                continue
            if not (abs(o["m"]) <= 3 or o["P"] >= 1e-3 * pmax):
                continue
            sc = float(O.scalar_values(self.prof, self.lam_nm, [o["m"]])[0])
            self.raw[o["m"]] = o
            self.orders.append({"m": o["m"], "th": math.degrees(o["th"]), "P": o["P"], "Ps": o["Ps"], "Pp": o["Pp"],
                                "Tg": 0.5 * (o["Ts"] + o["Tp"]), "scalar": sc})

    def axis_values(self):
        return list(self.Ls)

    def engine_modules(self):
        return ["core.optics.gratings", "theories.approx.thin_gratings", "core.optics.interfaces",
                "core.optics.materials", "core.optics.radiation", "core.data_optics", "tools.colour"]

    def _spots(self, L):
        """Each kept order's spot on the screen at L: its centre (mm), whether it falls on the screen, its width (mm)."""
        w = O.beam_width(self.B, kit.Z_DIAPHRAGM + L)
        out = {}
        for m, o in self.raw.items():
            x = O.x_on_screen(o, L)
            out[m] = (1e3 * x, abs(x) <= kit.SCREEN_HALF_M, 1e3 * w / math.cos(o["th"]) ** 2)
        return out

    def header(self):
        d = kit.GRATINGS[self.g]["d_um"]
        meas = [{"id": "L", "label": T("Screen from the grating (tape)"), "unit": "m"},
                {"id": "screen", "label": T("Screen's distance"), "unit": "m"},
                {"id": "L_rider", "label": T("Screen from the rider's mark (bench scale)"), "unit": "m"},
                {"id": "d_um", "label": T("Grating period d"), "unit": "µm"},
                {"id": "lam", "label": T("Wavelength of the light"), "unit": "nm"},
                {"id": "x1", "label": T("Order +1 from the centre"), "unit": "mm"},
                {"id": "xm1", "label": T("Order −1 from the centre"), "unit": "mm"},
                {"id": "x2", "label": T("Order +2 from the centre"), "unit": "mm"},
                {"id": "dpm", "label": T("From order −1 to order +1"), "unit": "mm"},
                {"id": "th1", "label": T("Angle of order +1"), "unit": "°"},
                {"id": "P0", "label": T("Light in order 0"), "unit": "%"},
                {"id": "P1", "label": T("Light in order +1"), "unit": "%", "ref": "P1_scalar",
                 "ref_label": T("thin-grating theory")},
                {"id": "P1s", "label": T("Order +1, s light"), "unit": "%"},
                {"id": "P1p", "label": T("Order +1, p light"), "unit": "%"},
                {"id": "P1_scalar", "label": T("Order +1 by the thin-grating theory"), "unit": "%"},
                {"id": "n_on", "label": T("Orders on the screen")},
                {"id": "R_back", "label": T("Light sent back towards the source"), "unit": "%"},
                {"id": "x1_400", "label": T("Order +1 at 400 nm"), "unit": "mm"},
                {"id": "x1_700", "label": T("Order +1 at 700 nm"), "unit": "mm"}]
        light_text = {"he_ne": kit.LASER_TEXT["he_ne"],
                      "diode": T("diode laser LD 471 791 lasing at {l:.1f} nm", l=self.lam_nm),
                      "lamp": T("the lamp (2856 K) through a slit")}[self.light]
        bench = {"kind": "grating", "grating": self.g, "name": kit.GRATINGS[self.g]["name"], "profile": self.prof,
                 "d_um": d, "light": self.light, "lam_nm": self.lam_nm,
                 "rgb": O.line_rgb(self.lam_nm) if self.light != "lamp" else [217, 164, 65],
                 "Ls": list(self.Ls), "screen_half_mm": 1e3 * kit.SCREEN_HALF_M, "plate_mm": kit.PLATE_MM,
                 "orders": [{k: (_r(v) if isinstance(v, float) else v) for k, v in o.items()} for o in self.orders],
                 "R": self.run["R"], "A": self.run["A"], "depth_nm": O.relief_depth_nm(self.prof),
                 "rider_mm": 1e3 * kit.RIDER_OFFSET_M}
        title = (T("{g}, {p}: {light}, the screen moved along the bench", g=kit.GRATING_TEXT[self.g],
                   p=kit.PROFILE_TEXT[self.prof], light=light_text) if self.steps else
                 T("{g}, {p}: {light}, screen at {L:g} m", g=kit.GRATING_TEXT[self.g], p=kit.PROFILE_TEXT[self.prof],
                   light=light_text, L=float(self.Ls[0])))
        h = {"title": title,
             "text": T("The light falls on the grating's grooved face; the orders leave the plate's back face for a "
                       "screen 1.20 m wide. The orders' powers are computed in this run by the rigorous coupled-wave "
                       "analysis of the grating's profile for s and p light, then the back face's Fresnel "
                       "transmission; the thin-grating theory's values are shown beside them."),
             "bench": bench, "measurables": meas, "units": {"t": T("m") if self.steps else T("s")}, "actions": [],
             "approximations": [
                 T("the grating's profile is a model (no maker prints one): aluminium lines 100 nm thick over half the "
                   "period, a sinusoidal relief 720 nm deep or a lamellar relief 614 nm deep, in N-BK7 standing for a "
                   "replica's resin or LD's foil; the plate 1.0 mm thick with a bare, parallel back face"),
                 T("each order's light leaves through the back face with its Fresnel transmission; the light the back "
                   "face reflects is not followed (about 4 %), the orders trapped in the plate by total reflection "
                   "are listed and not drawn"),
                 T("the lasers' light polarised at 45° to the grooves (the mean of s and p); each order a beam of the "
                   "laser's computed width at that distance, its footprint widened by 1/cos²θ"),
                 T("the lamp a black body at 2856 K; its slit's image 2 mm wide on the screen; the efficiencies every "
                   "10 nm from 400 to 700 nm, linear between them (a Rayleigh anomaly's narrow cusp is not "
                   "resolved)")]}
        return h, {}

    def _meas(self, L):
        sp = self._spots(L)
        on = [m for m, v in sp.items() if v[1]]
        o = {x["m"]: x for x in self.orders if not x.get("trapped")}
        m = {"L": L, "screen": L, "L_rider": _r(L + kit.RIDER_OFFSET_M), "d_um": _r(kit.GRATINGS[self.g]["d_um"]),
             "lam": _r(self.lam_nm), "n_on": len(on), "R_back": _r(100.0 * self.run["R"]),
             "x1": None, "xm1": None, "x2": None, "dpm": None, "th1": None, "P0": None, "P1": None, "P1s": None,
             "P1p": None, "P1_scalar": None, "x1_400": None, "x1_700": None}
        if self.light == "lamp":
            e = self.strips[L]["ends"].get(1)
            if e:
                m["x1_400"], m["x1_700"] = _r(1e3 * e[0]), _r(1e3 * e[1])
            return m
        if 1 in o:
            m.update({"x1": _r(sp[1][0]) if sp[1][1] else None, "th1": _r(o[1]["th"]), "P1": _r(100 * o[1]["P"]),
                      "P1s": _r(100 * o[1]["Ps"]), "P1p": _r(100 * o[1]["Pp"]),
                      "P1_scalar": _r(100 * o[1]["scalar"])})
        if -1 in sp and sp[-1][1]:
            m["xm1"] = _r(sp[-1][0])
        if 1 in sp and -1 in sp and sp[1][1] and sp[-1][1]:
            m["dpm"] = _r(sp[1][0] - sp[-1][0])
        if 2 in sp and sp[2][1]:
            m["x2"] = _r(sp[2][0])
        if 0 in o:
            m["P0"] = _r(100 * o[0]["P"])
        return m

    def _checks(self):
        runs = self.strips[self.Ls[0]]["runs"] if self.light == "lamp" else [self.run]
        if self.prof != "lines":  # a relief: the solver's own estimate, at every wavelength
            tr = max(r["trunc"] for r in runs)
            self._check("truncation", T("the rigorous analysis has enough orders"), tr, None, "",
                        T("the largest error that the finite window of orders leaves in an order's efficiency, as the "
                          "method estimates it from narrower windows (not a bound); it widens the window until the "
                          "estimate is at most 2·10⁻³"), TOL_TRUNC, ok=tr <= TOL_TRUNC)
        elif self.light == "lamp":
            # the lamp's 31 wavelengths are solved without the estimate (the cost): said, not shown as a passing 0
            self._check("truncation", T("the rigorous analysis has enough orders"), None, None, "",
                        T("not estimated at each of the lamp's 31 wavelengths (the cost); the laser points of the same "
                          "grating carry the estimate; for the aluminium lines the change against a ±400 window, "
                          "measured over 400–700 nm, is at most 1.7·10⁻³ (p light, 100 lines/mm)"), None, info=True)
        else:
            tr = max(r["trunc"] for r in runs)
            self._check("truncation", T("the rigorous analysis has enough orders"), tr, None, "",
                        T("the largest change of an order's efficiency when the window of orders is cut to about 3/4 "
                          "(the method's own estimate of its truncation, not a bound; the window holds every order "
                          "that propagates and 20 more, the aluminium lines at least −80…80, where the change against "
                          "a ±400 window is at most 8.7·10⁻⁴ at the lasers' lines)"), TOL_TRUNC, ok=tr <= TOL_TRUNC)
        bal = max(abs(1.0 - r["res"][p]["sum_R"] - r["res"][p]["sum_T"] - r["res"][p]["A"]) for r in runs for p in "sp")
        self._check("energy", T("energy: reflected + transmitted + absorbed"), bal, None, "",
                    T("|1 − ΣR − ΣT − A| for s and p (without absorption the method conserves energy exactly at any "
                      "truncation: a check of the arithmetic, not of the truncation)"), 1e-9, ok=bal <= 1e-9)
        sc = join([T("{m:d}: {r:.2f}/{s:.2f}", m=o["m"], r=100 * o["Tg"], s=100 * o["scalar"]) for o in self.orders
                   if not o.get("trapped") and 0 <= o["m"] <= 3])
        self._check("scalar", T("rigorous against thin-grating theory, orders 0…3 in the glass (% / %)"), None, None,
                    "", T("{list}; the thin-grating theory has no Fresnel loss and no polarisation, and fails when the "
                          "period is a few wavelengths (λ/d = {q:.3f} here)", list=sc,
                          q=self.lam_nm / 1000 / kit.GRATINGS[self.g]["d_um"]), None, info=True)
        trapped = [o for o in self.orders if o.get("trapped")]
        if trapped:
            self._check("trapped", T("orders trapped in the plate"), len(trapped), None, "",
                        T("{list}: they propagate in the glass but meet the back face beyond the critical angle",
                          list=join([T("+{m:d} ({s:.2f} %, {a:.1f}°)", m=o["m"], s=100 * 0.5 * (o["Ts"] + o["Tp"]), a=o["th_g"])
                                     for o in trapped], ", ")), None, info=True)
        an = max(r["anomaly"] for r in runs)
        if an > 0:
            self._check("anomaly", T("a Rayleigh anomaly"), an, None, "",
                        T("an order grazes in the air or the glass at one of the wavelengths: the efficiencies there "
                          "are the continuous limit (spread between its two sides as shown)"), None, info=True)

    def advance(self, t_target):
        L = min(self.Ls, key=lambda x: abs(x - t_target)) if self.steps else self.Ls[0]
        self.t = float(t_target)
        if not self.sent:
            self.sent = True
            self._checks()
        if L != self.L_shown:
            self.L_shown = L
            if self.light == "lamp":
                st = self.strips[L]
                self.emit({"type": "strip", "t": L if self.steps else 0.0, "L": L, "replace": True,
                           "half_mm": 1e3 * st["half"]},
                          {"rgb": np.ascontiguousarray(st["rgb"], dtype=np.uint8)})

    def frame(self):
        L = self.L_shown if self.L_shown is not None else self.Ls[0]
        sp = self._spots(L)
        return {"L": L, "spots": {str(m): [_r(v[0]), bool(v[1]), _r(v[2])] for m, v in sp.items()},
                "meas": self._meas(L)}, {}


# ======================================================================================================================
# the soap film
# ======================================================================================================================
class FilmWorld(_Base):
    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        p = self.params = dict(params)
        self.Tl = kit.DAYLIGHT_T if p["film_light"] == "daylight" else kit.LAMP_T
        self.th = float(p["film_angle"])
        self.ds = [float(d) for d in kit.FILM_D_NM]
        self.R = {d: O.film_spectrum(d, self.th) for d in self.ds}
        self.col = {d: O.film_colour(self.R[d], self.Tl) for d in self.ds}
        self.d_shown = None
        self.checked = False

    def axis_values(self):
        return list(self.ds)

    def engine_modules(self):
        return ["core.optics.thin_films", "core.optics.interfaces", "core.data", "core.optics.radiation",
                "tools.colour"]

    def header(self):
        meas = [{"id": "d", "label": T("Film thickness"), "unit": "nm"},
                {"id": "R_Y", "label": T("Reflected light (as the eye weighs it)"), "unit": "%"},
                {"id": "R450", "label": T("Reflectance at 450 nm"), "unit": "%"},
                {"id": "R550", "label": T("Reflectance at 550 nm"), "unit": "%"},
                {"id": "R650", "label": T("Reflectance at 650 nm"), "unit": "%"}]
        rgb = [self.col[d][0] for d in self.ds]
        light = T("daylight (a black body at 6504 K)") if self.Tl == kit.DAYLIGHT_T else T("the lamp (2856 K)")
        h = {"title": T("A soap film in {light}, seen at {a:g}°", light=light, a=self.th),
             "text": T("A film of soapy water in a wire frame reflects the light falling on it. At each thickness the "
                       "reflected spectrum is computed in this run by the film's interference (Airy's formula, water's "
                       "index by IAPWS) for s and p light, and its colour by CIE 1931 under the chosen light."),
             "bench": {"kind": "film", "T": self.Tl, "angle": self.th, "d": self.ds, "rgb": rgb,
                       "R_max": float(max(np.max(r) for r in self.R.values())),
                       "lam": list(kit.FILM_LAM_NM)},
             "measurables": meas, "units": {"t": T("nm")}, "actions": [],
             "approximations": [
                 T("the film is water at 20 °C (IAPWS R9-97) of one thickness, in air on both sides; the soap's own "
                   "layers of a few nanometres and their index not modelled"),
                 T("the light a black body (daylight's colour temperature 6504 K, or the lamp's 2856 K), unpolarised: "
                   "the mean of s and p; the colour by CIE 1931's functions on an sRGB screen (the eye's adaptation "
                   "not modelled); the frame drawn with the thickness growing downwards for showing the colours, not "
                   "as a draining film's profile")]}
        return h, {}

    def advance(self, t_target):
        d = min(self.ds, key=lambda x: abs(x - t_target))
        self.t = float(t_target)
        if not self.checked:
            self.checked = True
            dev = max(O.film_check(x, self.th) for x in (5.0, 300.0, 1500.0))
            self._check("matrices", T("Airy's formula against the layers' matrices"), dev, None, "",
                        T("the largest difference of R_s and R_p at 450, 550 and 650 nm and 5, 300 and 1500 nm between "
                          "Airy's formula and the characteristic matrices"), TOL_FILM, ok=dev <= TOL_FILM, t=d)
        if d == self.d_shown:
            return
        self.d_shown = d
        self.emit({"type": "film", "t": d, "d": d, "replace": True}, {"R": np.asarray(self.R[d], np.float64)})

    def frame(self):
        d = self.d_shown
        if d is None:
            return {"meas": {"d": None}}, {}
        R = self.R[d]
        lam = np.asarray(kit.FILM_LAM_NM, float)
        at = lambda l: _r(100.0 * float(np.interp(l, lam, R)))   # noqa: E731 (the spectrum's own nodes)
        return {"d": d, "rgb": self.col[d][0],
                "meas": {"d": d, "R_Y": _r(100.0 * self.col[d][1]), "R450": at(450.0), "R550": at(550.0),
                         "R650": at(650.0)}}, {}


# ======================================================================================================================
# polarisers
# ======================================================================================================================
SETUP_TEXT = {"two": T("a polariser and an analyser"), "three": T("three sheets, the middle one at 45°"),
              "brewster": T("light reflected by glass at Brewster's angle"),
              "fifty": T("light reflected by glass at 50°"), "analyser": T("the light straight into an analyser")}
SHEET_TEXT = {"ideal": T("ideal sheets"), "hn38": T("real sheets (HN38 type)")}
PLIGHT_TEXT = {"laser": T("the diode laser (100 : 1, vertical)"), "lamp": T("the lamp (2856 K)")}


def _polar_header_meas():
    return [{"id": "alpha", "label": T("Analyser from the vertical"), "unit": "°"},
            {"id": "I", "label": T("Light meter behind the analyser"), "unit": "%", "ref": "I_ideal",
             "ref_label": T("with ideal sheets")},
            {"id": "I_ideal", "label": T("The same with ideal sheets"), "unit": "%"},
            {"id": "I_max", "label": T("Most light over the turn"), "unit": "%"},
            {"id": "I_min", "label": T("Least light over the turn"), "unit": "%"}]


class PolarWorld(_Base):
    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        p = self.params = dict(params)
        self.setup, self.sheet, self.light = p["setup"], p["sheet"], p["plight"]
        self.vals = {a: O.polar_reading(self.setup, self.sheet, self.light, a) for a in ANALYSER}
        self.cols = ({a: O.polar_colour(self.setup, self.sheet, a) for a in ANALYSER} if self.light == "lamp"
                     else None)
        self.a_shown = None
        self.checked = False

    def axis_values(self):
        return list(ANALYSER)

    def engine_modules(self):
        return ["core.optics.polarization", "core.data_optics:polariser_knight_hn38r", "core.optics.interfaces",
                "core.optics.materials", "core.optics.radiation", "tools.colour"]

    def header(self):
        Is = [v["I"] for v in self.vals.values()]
        lam = kit.LASERS["diode"]["lam"] * 1e9
        th = math.degrees(O.plate_angle(self.setup)) if self.setup in ("brewster", "fifty") else None
        h = {"title": T("Polarisers: {s}, {k}, {light}", s=SETUP_TEXT[self.setup], k=SHEET_TEXT[self.sheet],
                        light=PLIGHT_TEXT[self.light]),
             "text": T("The analyser turns in steps of 5°; a light meter behind it reads the light as a fraction of the "
                       "light reaching the first element. Computed in this run: the light's polarisation through the "
                       "sheets' Jones matrices with their principal transmittances, the glass by Fresnel's equations, "
                       "the lamp's light wavelength by wavelength weighted as the eye sees it."),
             "bench": {"kind": "polar", "setup": self.setup, "sheet": self.sheet, "light": self.light,
                       "rgb": O.line_rgb(lam) if self.light == "laser" else [255, 236, 200], "glass_deg": th,
                       "middle": 45.0, "I_max": max(Is), "I_min": min(Is)},
             "measurables": _polar_header_meas(), "units": {"t": "°"}, "actions": [],
             "approximations": [
                 T("the real sheets are Knight Optical's POL-HN38-R: k₁, k₂ from its printed curves (400–760 nm); an "
                   "ideal sheet passes all the light along its axis and none across it"),
                 T("the diode laser's light 100 : 1 vertical (its printed ratio), the weak part incoherent; the lamp's "
                   "light unpolarised, weighed by the eye's sensitivity over 400–760 nm"),
                 T("the plate N-BK7 at one angle for every colour: Brewster's angle for 550 nm (56.6°; the other "
                   "colours' Brewster angles differ by up to 0.2°, so a little p light is reflected), or 50°; its back "
                   "face's light not collected; the meter reads the light it receives, nothing scattered")]}
        return h, {}

    def advance(self, t_target):
        a = min(ANALYSER, key=lambda x: abs(x - t_target))
        self.t = float(t_target)
        if not self.checked:
            self.checked = True
            dev = max(abs(self.vals[x]["I"] - O.polar_closed(self.setup, self.sheet, self.light, x))
                      for x in (0.0, 30.0, 45.0, 90.0, 135.0))
            self._check("closed", T("the matrices against the closed forms"), dev, None, "",
                        T("the light meter's reading by Jones matrices against Malus's law with the principal "
                          "transmittances (and Fresnel's R_s, R_p for the plate) written out, at five angles"),
                        TOL_POLAR, ok=dev <= TOL_POLAR, t=a)
            if self.sheet == "hn38":
                k1, k2 = O.sheet_k("hn38", np.array([kit.LASERS["diode"]["lam"] * 1e9, 550.0]))
                self._check("k", T("the sheet's principal transmittances"), float(k1[0]), None, "",
                            T("k₁ = {a:.4f}, k₂ = {b:.2e} at 635 nm; k₁ = {c:.4f}, k₂ = {d:.2e} at 550 nm (Knight "
                              "Optical POL-HN38-R)", a=float(k1[0]), b=float(k2[0]), c=float(k1[1]), d=float(k2[1])),
                            None, info=True, t=a)
        self.a_shown = a

    def frame(self):
        a = self.a_shown
        if a is None:
            return {"meas": {"alpha": None}}, {}
        v = self.vals[a]
        Is = [x["I"] for x in self.vals.values()]
        d = {"alpha": a, "meas": {"alpha": a, "I": _r(100 * v["I"], 7), "I_ideal": _r(100 * v["I_ideal"], 7),
                                  "I_max": _r(100 * max(Is)), "I_min": _r(100 * min(Is), 4)}}
        if self.cols:
            d["rgb"] = self.cols[a]
        return d, {}


# ======================================================================================================================
# the analyser turning (Watch)
# ======================================================================================================================
TURN_END = 24.0
TURN_RATE = 20.0
T_CROSSED, T_INSERT = 12.5, 13.0


def turning_angles(t: float) -> tuple:
    """(analyser, middle or None) in degrees from the vertical at time t: the analyser turns at 36°/s for 12.5 s and
    stops crossed (90°); at 13 s the middle sheet goes in at 45° and turns at 36°/s from 14 s to 24 s."""
    a = 36.0 * min(t, T_CROSSED)
    if t < T_INSERT:
        return a % 360.0, None
    return a % 360.0, 45.0 + 36.0 * max(0.0, t - 14.0)


class TurningWorld(_Base):
    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        self.params = dict(params)
        self.sheet = params.get("sheet", "hn38")
        self.events = [(T_CROSSED, "crossed"), (T_INSERT, "insert")]
        self.n_ev = 0
        self.started = False
        # the meter's reading every 1/20 s for the plot (``trace``), sent as the time reaches it
        n = int(round(TURN_END * TURN_RATE)) + 1
        self.ts = np.arange(n) / TURN_RATE
        self.Is = np.array([self._value(t) for t in self.ts])
        self.sent = 0

    def engine_modules(self):
        return ["core.optics.polarization", "core.data_optics:polariser_knight_hn38r", "core.optics.radiation",
                "tools.colour"]

    def header(self):
        h = {"title": T("The analyser turns: the lamp's light through real polariser sheets"),
             "text": T("A lamp's light passes a polariser (its axis vertical) and an analyser that turns once in 10 s; "
                       "the analyser stops crossed, and a third sheet goes in between them and turns. The light "
                       "meter's reading and the light's colour are computed in this run from the sheets' principal "
                       "transmittances, wavelength by wavelength."),
             "bench": {"kind": "turning", "sheet": self.sheet, "t_end": TURN_END, "t_crossed": T_CROSSED,
                       "t_insert": T_INSERT, "light": "lamp", "I_max": float(np.max(self.Is))},
             "measurables": _polar_header_meas()[:3] + [{"id": "beta", "label": T("Middle sheet from the vertical"),
                                                         "unit": "°"}],
             "units": {"t": T("s")}, "actions": [],
             "approximations": [
                 T("the real sheets are Knight Optical's POL-HN38-R (k₁, k₂ from its printed curves, 400–760 nm); the "
                   "lamp's light unpolarised, weighed by the eye's sensitivity")]}
        return h, {}

    def _value(self, t):
        a, b = turning_angles(t)
        if b is None:
            return 100.0 * O.polar_reading("two", self.sheet, "lamp", a)["I"]
        return 100.0 * O.polar_reading("three", self.sheet, "lamp", a, middle_deg=b)["I"]

    def _reading(self, t):
        a, b = turning_angles(t)
        if b is None:
            v = O.polar_reading("two", self.sheet, "lamp", a)
            c = O.polar_colour("two", self.sheet, a)
        else:
            # three sheets: the analyser fixed at 90°, the middle one at b
            v = O.polar_reading("three", self.sheet, "lamp", a, middle_deg=b)
            c = O.polar_colour("three", self.sheet, a, middle_deg=b)
        return a, b, v, c

    def advance(self, t_target):
        asked = float(t_target)
        t = min(asked, TURN_END)
        if not self.started:
            self.started = True
            self.emit({"type": "event", "kind": "start", "t": 0.0,
                       "text": T("the analyser starts turning, once in 10 s"), "data": {}})
            dev = max(abs(O.polar_reading("two", self.sheet, "lamp", x)["I"]
                          - O.polar_closed("two", self.sheet, "lamp", x)) for x in (0.0, 45.0, 90.0))
            self._check("closed", T("the matrices against the closed forms"), dev, None, "",
                        T("the light meter's reading by Jones matrices against Malus's law with the principal "
                          "transmittances written out"), TOL_POLAR, ok=dev <= TOL_POLAR)
        while self.n_ev < len(self.events) and self.events[self.n_ev][0] <= t + 1e-12:
            te, kind = self.events[self.n_ev]
            self.n_ev += 1
            txt = (T("the analyser stops crossed with the polariser") if kind == "crossed"
                   else T("a third sheet goes in between them at 45°"))
            self.emit({"type": "event", "kind": kind, "t": te, "text": txt, "data": {}})
        m = int(np.searchsorted(self.ts, t + 1e-9, side="right"))
        if m > self.sent and (self.ts[m - 1] - self.ts[self.sent] >= 0.5 or t >= TURN_END - 1e-9):
            rows = np.column_stack([self.ts[self.sent:m], self.Is[self.sent:m]]).astype(np.float64)
            self.emit({"type": "trace", "t": float(self.ts[m - 1]), "i0": self.sent, "n": m - self.sent}, {"s": rows})
            self.sent = m
        self.t = asked

    def next_event_time(self):
        if self.n_ev < len(self.events):
            return self.events[self.n_ev][0]
        return None

    def frame(self):
        t = min(self.t, TURN_END)
        a, b, v, c = self._reading(t)
        return {"alpha": a, "beta": b, "rgb": c,
                "meas": {"alpha": _r(a), "I": _r(100 * v["I"], 7), "I_ideal": _r(100 * v["I_ideal"], 7),
                         "beta": None if b is None else _r(b % 360.0)}}, {}
