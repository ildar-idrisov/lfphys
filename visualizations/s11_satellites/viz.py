# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S11: universal gravitation and satellites, Newton's cannon and the first cosmic velocity (school, FRP grades 9 and 10;
AB4 design ``lfphys/sources/explore_AB4_2026-12-19_design.md`` §2.4, step W11).

What the run computes (README.md of this folder has the model in full):
* Newton's cannon: a ball fired horizontally from a mountain (or a tower) on a spherical, turning Earth without air, at
  the North Pole or at the equator toward the east or the west; its conic about the Earth's centre
  (``theories.approx.newton``: the ground's speed Ω×r added exactly, where it lands, its orbit or its escape), revealed
  as the world's time reaches it: the path where it bends (``traj``), the ball, the mountain turning with the ground,
  the nearest and the farthest point, the landing, one full turn, the moment it is over the mountain again, or the far
  distance of an escaping ball, as events with their values;
* real satellites: circular orbits at 420 km (ISS-like), 530 km (Hubble-like) and the geostationary height, the Moon
  (NASA's orbit, the two bodies' GM together) and Jupiter's Galilean moons (JPL's mean orbits and GM), each for one turn;
* the run's measurements: the speed about the centre against the circular speed √(GM/r) there, the height, the
  distance along the ground, the period, the lowest and the highest point, the eccentricity; the bench's latched clocks
  and distance scales for Lab work;
* checks: the conic against DOP853 (in the turning frame for the cannon, ``integrate_launch``; planar for a satellite,
  ``integrate_body``), the energy and the angular momentum along the drawn path, the drawing's plane, the ground's own
  speed at the mountain; and, stated beside them, the first cosmic velocity at three radii, the satellite's own mass in
  its period, the published periods, and what the air would do to the cannonball (an estimate).

The screens (design §2.4): Watch (the recording ``cannon`` with captions: 4, 7, 7.8, 7.9, 9 and 11.2 km/s from the
mountain at the North Pole, and ``equator`` under «More recordings»), Explore (the site × the height × the speed on a
grid of computed points) and Lab work, a narrow bench in three parts (Kepler's third law from the cannon's orbits, the
Earth's real satellites, Jupiter's moons), nothing hidden and nothing judged, with a task sheet the teacher may change.
No law parameter (school: no modified physics, rule 4): the site, the height and the speed are the bench's set-up.
"""

from __future__ import annotations

import math

import numpy as np
from lfviz.errors import Refusal
from lfviz.params import Param, Schema
from lfviz.sim import Simulation as BaseSimulation

from lfphys.core import data as D
from lfphys.core.constants import GM_EARTH
from lfphys.core.mechanics.earth_frame import OMEGA_EARTH
from lfphys.i18n import T, text_of
from lfphys.theories.approx import newton as N
from lfphys.tools.stats import linear_fit

from .engine.flight import (A_PRINTED, AIR_CD, BALL_KG, BODIES, IRON_RHO, MOUNTAIN, PLAY_S, R_EARTH, R_MEAN,
                            SATELLITES, SIDEREAL_DAY, SURFACE_RES, Flight)


def _r(x, digits: int = 7):
    """A value that is only drawn or shown (7 significant digits: a position of 10⁵ km to 10 m, far below a pixel)."""
    return None if x is None else float(f"{float(x):.{digits}g}")


def _shown(text):
    """A text whose numbers are only shown: its float arguments to 6 significant digits (the atlases' size)."""
    if not isinstance(text, T) or not text.args:
        return text
    return T(text.msgid, **{k: (float(f"{v:.6g}") if isinstance(v, float) and math.isfinite(v) else _shown(v))
                            for k, v in text.args.items()})


#: the samples are sent in chunks of at least 3, or at the end of the path (one message per frame would repeat the blob's
#: descriptor for one or two samples)
CHUNK = 3
TOL_LAND_T = 1e-7      # the conic's flight time against DOP853's (relative; measured ≤ 7.4·10⁻¹⁰ on the grid), plus:
TOL_LAND_DEG = 1e-6    # the landing points' angle, degrees (measured ≤ 4.2·10⁻⁹°), plus:
#: the two methods' position error at a landing, relative to the start's distance r₀: a landing's time and point are
#: conditioned by the radial speed there, a position error δr moving the time by δr/v_r and the point by v_t δr/v_r
#: along the ground, so the two tolerances above get δr/(v_r t) and v_t δr/(v_r R) added (review R-a S11-3: grazing
#: landings from 1–100 m failed a fixed 10⁻⁷). DOP853 at rtol 10⁻¹² measured ≤ 1.1·10⁻¹¹ of r₀ (60 grazing landings
#: from 1 m to 8.848 km at (1 − 10⁻²…10⁻⁷) of the circular speed, and every landing of a 250 m/s grid from 8.848 km to
#: 100 000 km at the three sites); the conic ≤ 10⁻¹³
LAND_DR = 1e-10
TOL_RETURN = 1e-6      # DOP853's miss after one period, or at the far moment, relative to the distance (≤ 3.5·10⁻⁸)
#: plus, for a cannon's orbit: a nearly parabolic orbit's period is conditioned by its energy, T ∝ |E|^(−3/2): an
#: energy error ε·v₀²/2 of the integration moves the return by (3/2)·T·ε·v₀²/(2|E|) at the speed v₀ (review R-a S11-3,
#: found while processing: from the ground at the equator, 10.7 km/s east, e = 0.995 and T = 153 d, DOP853 returned
#: 8.2·10⁻⁶ of r₀ off). DOP853 at rtol 10⁻¹² keeps the energy to ≤ 3.9·10⁻¹² of v₀²/2 over a turn (measured on
#: orbits from 1.4 to 280 days at the three sites, the ground to 35 786 km)
RETURN_EPS = 1e-11
TOL_INVARIANT = 1e-10  # the energy (relative to GM/r₀) and the angular momentum along the drawn path (≤ 2.2·10⁻¹³)
TOL_PLANE = 1e-12      # the drawn path's distance from the drawing's plane, relative (≤ 6·10⁻¹⁶)
TOL_FRAME = 1e-6       # the ground's speed: WGS 84's ω against JPL's mean sidereal day (they differ by 1.2·10⁻⁷)

SITE_LABELS = {"pole": T("at the North Pole"), "east": T("at the equator, toward the east"),
               "west": T("at the equator, toward the west")}
WHAT_LABELS = {
    "cannon": T("Newton's cannon"),
    "iss": T("a satellite at 420 km (an ISS-like orbit)"),
    "hubble": T("a satellite at 530 km (a Hubble-like orbit)"),
    "geo": T("a satellite at 35 786 km above the equator (geostationary height)"),
    "moon": T("the Moon"),
    "io": T("Io (Jupiter)"), "europa": T("Europa (Jupiter)"), "ganymede": T("Ganymede (Jupiter)"),
    "callisto": T("Callisto (Jupiter)"),
}
SHORT_LABELS = {"iss": T("420 km (ISS-like)"), "hubble": T("530 km (Hubble-like)"), "geo": T("geostationary"),
                "moon": T("the Moon"), "io": T("Io"), "europa": T("Europa"), "ganymede": T("Ganymede"),
                "callisto": T("Callisto")}

SCHEMA = Schema([
    Param("what", T("What flies"), "select", "cannon", options=list(WHAT_LABELS.items()),
          help=T("Newton's cannon fires a ball from a mountain; the others are real satellites on their orbits.")),
    Param("site", T("Where the cannon stands"), "select", "pole", options=list(SITE_LABELS.items()),
          help=T("At the North Pole the ground does not move, so the cannon's speed is the ball's speed about the "
                 "Earth's centre. At the equator the ground moves 465 m/s eastward and the ball takes that speed "
                 "along.")),
    Param("height_km", T("Height of the mountain or tower"), "float", 8.848, unit=T("km"), min=0.0, max=100000.0,
          help=T("The height of the cannon above the ground (the Earth is a sphere of 6378.137 km).")),
    Param("v_kms", T("Speed of the ball relative to the ground"), "float", 7.0, unit=T("km/s"), min=0.0, max=20.0,
          help=T("The cannon fires horizontally along the ground with this speed.")),
], presets={
    "newton": {"label": T("Newton's cannon at the North Pole: 4 km/s"),
               "params": {"what": "cannon", "site": "pole", "height_km": 8.848, "v_kms": 4.0}},
    "explore": {"label": T("Newton's cannon at the North Pole: 7 km/s"),
                "params": {"what": "cannon", "site": "pole", "height_km": 8.848, "v_kms": 7.0}},
    "equator": {"label": T("The cannon at the equator, fired east at 7.6 km/s"),
                "params": {"what": "cannon", "site": "east", "height_km": 8.848, "v_kms": 7.6}},
    "geo_tower": {"label": T("A ball let go from a tower 35 786 km high on the equator"),
                  "params": {"what": "cannon", "site": "east", "height_km": 35786.0, "v_kms": 0.0}},
    "kepler": {"label": T("The cannon at the North Pole: 8.5 km/s, an elliptical orbit"),
               "params": {"what": "cannon", "site": "pole", "height_km": 8.848, "v_kms": 8.5}},
    **{w: {"label": WHAT_LABELS[w], "params": {"what": w}} for w in SATELLITES},
})

GROUPS = {"launch": T("The start"), "flight": T("The flight"), "data": T("The real orbit")}
HOW_SECOND = T("second method: DOP853 in the frame turning with the Earth, with the Coriolis and the centrifugal "
               "forces, from the ball's speed relative to the ground (it does not use the change of frame)")
HOW_SECOND_SAT = T("second method: DOP853 in the orbit's plane, from the same start")


def _min(s):
    return s / 60.0


class Simulation(BaseSimulation):
    default_speed = 1.0
    speed_range = (0.01, 1e7)

    @classmethod
    def check_params(cls, params):
        if params["what"] != "cannon":
            return
        h, v = float(params["height_km"]), float(params["v_kms"])
        if h <= 0.0:
            vi = v * 1e3 + (OMEGA_EARTH * R_EARTH if params["site"] == "east" else
                            -OMEGA_EARTH * R_EARTH if params["site"] == "west" else 0.0)
            if abs(vi) < N.circular_speed(R_EARTH, GM_EARTH):
                raise Refusal(T("A ball fired horizontally from the ground slower than the circular speed goes into the "
                                "ground at once: there is no flight"),
                              T("put the cannon on a mountain or a tower (a height above 0 km)"))

    @classmethod
    def lab_reference(cls, step_id, fixed, values, reference=None):
        """Lab work's «Computed for this bench» (``lab_reference`` below)."""
        return lab_reference(step_id, fixed, values, reference)

    def __init__(self, params, seed, emit):
        super().__init__(params, seed, emit)
        p = self.params = dict(params)
        self.check_params(p)
        self.what = p["what"]
        try:
            if self.what == "cannon":
                self.f = Flight("cannon", p["site"], 1e3 * float(p["height_km"]), 1e3 * float(p["v_kms"]))
            else:
                self.f = Flight(self.what)
        except ValueError as e:
            raise Refusal(text_of(e)) from e
        self.default_speed = self.f.t_end / PLAY_S
        self.sent = 0
        self.timeline = self._timeline()   # [(t, order, meta)] of the events and checks, emitted as t is reached
        self.done = 0
        self.latched = {}                  # measurable → value, from the event that sets it on

    # --- what the world uses ----------------------------------------------------------------------------------------
    def engine_modules(self):
        """The flight (``theories.approx.newton``), the Earth's rotation rate (``core.mechanics.earth_frame``), GM
        (``core.constants``), the bodies' data (``core.data:earth_moon_nasa``, ``core.data:galilean_moons_jpl``) and the
        air and its drag law of the cannonball's estimate (``core.data:air``, ``theories.models.drag_quadratic``):
        listed for every world of S11, so that the atlases' headers do not repeat the catalogue's entries per point."""
        return ["theories.approx.newton", "core.mechanics.earth_frame", "core.constants", "core.data:earth_moon_nasa",
                "core.data:galilean_moons_jpl", "core.data:air", "theories.models.drag_quadratic"]

    # --- the timeline: events and checks at their times -------------------------------------------------------------
    def _timeline(self):
        f = self.f
        out = []
        if f.cannon:
            st = f.launch
            vf = math.sqrt(float(st["v_frame"] @ st["v_frame"]))
            if f.site == "pole":
                text = T("the cannon fires {v:.2f} km/s at the North Pole, where the ground does not move: the ball "
                         "flies at {vi:.4f} km/s about the Earth's centre; the circular speed here is {vc:.4f} km/s",
                         v=f.speed / 1e3, vi=f.vn0 / 1e3, vc=f.vc0 / 1e3)
            else:
                text = T("the cannon fires {v:.2f} km/s {where}; the ground there moves {g:.1f} m/s eastward, so the ball "
                         "flies at {vi:.4f} km/s about the Earth's centre; the circular speed here is {vc:.4f} km/s",
                         v=f.speed / 1e3, where=SITE_LABELS[f.site], g=vf, vi=f.vn0 / 1e3, vc=f.vc0 / 1e3)
            out.append((0.0, 0, {"type": "event", "kind": "launch", "t": 0.0, "text": _shown(text),
                                 "data": {"v_ground": f.speed, "v_frame": vf, "v": f.vn0, "v_c": f.vc0}}))
        else:
            text = (T("{what}: {h:.1f} km above the Earth at its nearest point, {v:.4f} km/s about the centre",
                      what=WHAT_LABELS[f.what], h=f.height / 1e3, v=f.vn0 / 1e3) if f.body_key == "earth" else
                    T("{what}: {h:.1f} km above Jupiter at its nearest point, {v:.4f} km/s about the centre",
                      what=WHAT_LABELS[f.what], h=f.height / 1e3, v=f.vn0 / 1e3))
            out.append((0.0, 0, {"type": "event", "kind": "launch", "t": 0.0, "text": _shown(text),
                                 "data": {"v": f.vn0, "v_c": f.vc0}}))
        out += [(0.0, 1, c) for c in self._start_checks()]
        circle = f.kind == "orbit" and f.o["e"] < 1e-9
        near_h, far_h = f.o["peri_height"], f.o["apo_height"]
        if circle:
            out.append((0.0, 2, self._event("nearest", 0.0, T("a circle about the centre: the ball stays {h:.1f} km "
                                                              "above the ground, {r:.1f} km from the centre",
                                                              h=near_h / 1e3, r=f.rn0 / 1e3),
                                            {"r": f.rn0, "h": near_h, "circle": True})))
        else:
            if f.start_is_near:
                out.append((0.0, 2, self._event("nearest", 0.0, T("the start is the nearest point to the centre: {h:.2f} "
                                                                  "km above the ground, {r:.1f} km from the centre",
                                                                  h=(f.rn0 - f.R) / 1e3, r=f.rn0 / 1e3),
                                                {"r": f.rn0, "h": f.rn0 - f.R})))
            else:
                out.append((0.0, 2, self._event("farthest", 0.0, T("the start is the farthest point from the centre: "
                                                                   "{h:.2f} km above the ground, {r:.1f} km from the "
                                                                   "centre", h=(f.rn0 - f.R) / 1e3, r=f.rn0 / 1e3),
                                                {"r": f.rn0, "h": f.rn0 - f.R})))
            if f.kind == "orbit":
                t2 = f.t_other_apsis
                P, V = f.states(t2)
                r2 = math.sqrt(float(P[0] @ P[0]))
                v2 = math.sqrt(float(V[0] @ V[0]))
                if f.start_is_near:
                    out.append((t2, 2, self._event("farthest", t2, T("the farthest point: {h:.1f} km above the ground, "
                                                                     "{r:.1f} km from the centre, {v:.4f} km/s",
                                                                     h=(r2 - f.R) / 1e3, r=r2 / 1e3, v=v2 / 1e3),
                                                   {"r": r2, "h": r2 - f.R, "v": v2})))
                else:
                    out.append((t2, 2, self._event("nearest", t2, T("the nearest point: {h:.2f} km above the ground, "
                                                                    "{r:.1f} km from the centre, {v:.4f} km/s",
                                                                    h=(r2 - f.R) / 1e3, r=r2 / 1e3, v=v2 / 1e3),
                                                   {"r": r2, "h": r2 - f.R, "v": v2})))
        if f.kind == "lands":
            o = f.o
            rng = o["ground_range"]
            out.append((f.t_land, 4, self._event("landing", f.t_land,
                                                 T("the ball lands {s:.1f} km from the mountain after {t:.1f} s, at "
                                                   "{v:.3f} km/s, {a:.2f}° below the horizontal",
                                                   s=rng / 1e3, t=f.t_land, v=o["impact_speed_ground"] / 1e3,
                                                   a=math.degrees(o["impact_angle_ground"])),
                                                 {"range": rng, "t": f.t_land, "v": o["impact_speed_ground"]})))
            out += [(f.t_land, 5, c) for c in self._end_checks(f.t_land)]
        elif f.kind == "orbit":
            T_ = f.period
            if f.cannon:
                text = T("one full turn about the Earth's centre in {m:.2f} min: the ball is back where it started, as "
                         "seen from the stars", m=_min(T_))
            else:
                text = (T("one full turn about the Earth's centre in {h:.4f} h ({d:.4f} d)", h=T_ / 3600.0,
                          d=T_ / 86400.0) if f.body_key == "earth" else
                        T("one full turn about Jupiter's centre in {h:.4f} h ({d:.4f} d)", h=T_ / 3600.0,
                          d=T_ / 86400.0))
            out.append((T_, 4, self._event("turn", T_, text, {"period": T_})))
            if f.t_over is not None:
                tv = f.t_over
                out.append((tv, 4.5, self._event("over_site", tv, T("the ball is over the mountain again after {m:.2f} "
                                                                    "min", m=_min(tv)), {"t": tv})))
            out += [(T_, 5, c) for c in self._end_checks(T_)]
        else:
            tf = f.t_far
            P, V = f.states(tf)
            out.append((tf, 4, self._event("far", tf, T("the ball is {r:.0f} km from the Earth's centre and moving away "
                                                        "at {v:.3f} km/s: it escapes, and far away it keeps {w:.3f} "
                                                        "km/s", r=f.r_far / 1e3, v=math.sqrt(float(V[0] @ V[0])) / 1e3,
                                                        w=f.o["v_inf"] / 1e3),
                                            {"r": f.r_far, "v_inf": f.o["v_inf"]})))
            out += [(tf, 5, c) for c in self._end_checks(tf)]
        out.sort(key=lambda x: (x[0], x[1]))
        return out

    def _event(self, kind, t, text, data):
        return {"type": "event", "kind": kind, "t": t, "text": _shown(text), "data": data}

    def _check(self, cid, label, value, ref, unit, note, group, tol=None, ok=None, info=False, t=0.0):
        rel = None
        if ok is None and not info and ref not in (None, 0) and value is not None:
            rel = (value - ref) / abs(ref)
        d = {"type": "check", "t": t, "id": cid, "label": label, "value": value, "ref": ref, "unit": unit, "rel": rel,
             "tol": tol, "group": GROUPS[group], "note": _shown(note)}
        if ok is not None:
            d["ok"] = bool(ok)
        if info:
            d["info"] = True
        return d

    def _start_checks(self):
        f = self.f
        out = []
        if f.cannon:
            st = f.launch
            vf = math.sqrt(float(st["v_frame"] @ st["v_frame"]))
            lat = math.radians({"pole": 90.0}.get(f.site, 0.0))
            # an independent datum (review R-a S11-14: ω(R + h)·cos φ again was the same expression): the circle of
            # the mountain's top, 2π(R + h)·cos φ, gone round in JPL's mean sidereal day
            ref = 2.0 * math.pi * (f.R + f.height) * math.cos(lat) / SIDEREAL_DAY
            if f.site != "pole":  # (at the pole the ground does not move: the launch event says so)
                out.append(self._check("frame", T("the ground's own speed at the mountain's top, Ω×r"), vf, ref, "m/s",
                                       T("the launch's Ω×r with WGS 84's ω = {w:.7e} rad/s, against the mountain's "
                                         "top going once round its circle, 2π(R + h)·cos φ, in JPL's mean sidereal day "
                                         "of {s:.5f} s (R + h = {r:.3f} km, the latitude φ = {p:g}°); the two data "
                                         "agree to about 10⁻⁷", w=f.omega, s=SIDEREAL_DAY, r=(f.R + f.height) / 1e3,
                                         p=math.degrees(lat)),
                                       "launch", tol=TOL_FRAME))
            out.append(self._check("circ", T("the ball's speed about the Earth's centre against the circular speed "
                                             "√(GM/r)"), _r(f.vn0 / 1e3, 6), _r(f.vc0 / 1e3, 6), "km/s",
                                   T("faster than the circular speed, the start is the lowest point of the path; slower, "
                                     "the highest; the escape speed here is √2 × the circular one, {e:.4f} km/s",
                                     e=N.escape_speed(f.rn0, f.mu) / 1e3), "launch", info=True))
            v_eq, v_mean, v_mtn = (N.circular_speed(r, GM_EARTH) for r in (R_EARTH, R_MEAN, R_EARTH + MOUNTAIN))
            out.append(self._check("v1", T("the first cosmic velocity √(GM/r) at the ground"), _r(v_eq, 6), None, "m/s",
                                   T("at the equatorial radius {re:.3f} km: {a:.2f} m/s; at the mean radius {rm:.3f} km: "
                                     "{b:.2f} m/s; at the top of the {h:.3f} km mountain: {c:.2f} m/s. “7.9 km/s” is "
                                     "the circular speed near the ground; which radius, the textbook does not say",
                                     re=R_EARTH / 1e3, a=v_eq, rm=R_MEAN / 1e3, b=v_mean, h=MOUNTAIN / 1e3, c=v_mtn),
                                   "launch", info=True))
            a = f.air_estimate()
            label = T("the air left out: a 10 kg iron ball at this speed through the air at sea level")
            if a["v_air"] > 0.0:
                note = T("an estimate: the air turns with the ground, so the ball goes through it at its speed relative "
                         "to the ground, {v:.3f} km/s; at sea level (the dry air at 20 °C, {rho:.4f} kg/m³) a {m:g} kg "
                         "iron ball ({d:.1f} cm across, iron's {ri:g} kg/m³ assumed) would decelerate at {a:.0f} g and "
                         "lose half its speed in {t:.3f} s (the engine's quadratic drag law with a drag coefficient of "
                         "{cd:g} assumed for a sphere at such speeds, not read; no heating of the ball): Newton's cannon "
                         "needs a world without air", v=a["v_air"] / 1e3, rho=a["rho"], m=BALL_KG, d=100.0 * a["d"],
                         ri=IRON_RHO, a=a["decel"] / 9.80665, t=a["t_half"], cd=AIR_CD)
            else:
                note = T("the ball starts at rest relative to the air, which turns with the ground: no drag at the start "
                         "(let go at sea level, a {m:g} kg iron ball, {d:.1f} cm across, would fall at most at the "
                         "terminal speed √(g/k) = {vt:.0f} m/s; the engine's quadratic drag law, a drag coefficient of "
                         "{cd:g} assumed)", m=BALL_KG, d=100.0 * a["d"], vt=a["v_terminal"], cd=AIR_CD)
            out.append(self._check("air", label, _r(a["decel"] / 9.80665, 3), None, "g", note, "launch", info=True))
        else:
            sat = f.sat
            out.append(self._check("circ", T("the speed at the nearest point against the circular speed √(GM/r)"),
                                   _r(f.vn0 / 1e3, 6), _r(f.vc0 / 1e3, 6), "km/s",
                                   T("equal on a circle; on an ellipse the speed at the nearest point is √(1 + e) times "
                                     "the circular one (e = {e:.4f})", e=f.o["e"]), "launch", info=True))
            if "gm" in sat:
                mu0 = f.body["gm"]
                a = f.o["a"]
                T_both, T_alone = N.kepler_period(a, mu0, sat["gm"]), N.kepler_period(a, mu0)
                out.append(self._check("own_mass", T("the period with the satellite's own mass against without it"),
                                       T_both / 86400.0, T_alone / 86400.0, T("d"),
                                       (T("Kepler's third law for two bodies, T = 2π√(a³/G(M + m)): the satellite's "
                                          "own GM, {g:.6g} km³/s², is {p:.4g} % of the Earth's; without it the period "
                                          "would be {d:.4f} d", g=sat["gm"] / 1e9, p=100.0 * sat["gm"] / mu0,
                                          d=T_alone / 86400.0) if f.body_key == "earth" else
                                        T("Kepler's third law for two bodies, T = 2π√(a³/G(M + m)): the satellite's "
                                          "own GM, {g:.6g} km³/s², is {p:.4g} % of Jupiter's; without it the period "
                                          "would be {d:.4f} d", g=sat["gm"] / 1e9, p=100.0 * sat["gm"] / mu0,
                                          d=T_alone / 86400.0)), "data", info=True))
        return out

    def _end_checks(self, t):
        f = self.f
        out = []
        sm = f.second_method()
        if sm["kind"] == "lands":
            if sm["time"] is None:
                out.append(self._check("land_t", T("flight time: the conic against DOP853"), f.t_land, None, "s",
                                       T("DOP853 did not land within its span"), "flight", ok=False, t=t))
            else:
                # the landing's conditioning (review R-a S11-3): a position error δr of either method moves the time
                # where the ball meets the ground by δr/v_r and the point by v_t·δr/v_r along it
                dr = LAND_DR * f.rn0
                tol_t = TOL_LAND_T + dr / (sm["v_r"] * f.t_land)
                tol_deg = TOL_LAND_DEG + math.degrees(dr * sm["v_t"] / (sm["v_r"] * f.R))
                cond = T("the ball meets the ground at {vr:.3g} m/s downward and {vt:.4g} m/s along it: a position "
                         "error δr of either method moves the landing by δr/v_r in time and v_t·δr/v_r along the "
                         "ground, so the tolerance adds δr = {d:.1e} of the distance from the centre ({m:.2g} m)",
                         vr=sm["v_r"], vt=sm["v_t"], d=LAND_DR, m=dr)
                out.append(self._check("land_t", T("flight time: the conic against DOP853"), f.t_land, sm["time"], "s",
                                       T("{n}; {c}: {tol:.1e} here", n=HOW_SECOND, c=cond, tol=tol_t), "flight",
                                       tol=tol_t, t=t))
                out.append(self._check("land_at", T("landing point: the conic's against DOP853's, the angle between "
                                                    "them"), sm["angle_deg"], None, "°",
                                       T("{n}; the angle at the Earth's centre between the two landing points, "
                                         "{a:.2e}°, is {m:.2g} m on the ground; {c}: {tol:.1e}° here", n=HOW_SECOND,
                                         a=sm["angle_deg"], m=math.radians(sm["angle_deg"]) * f.R, c=cond,
                                         tol=tol_deg),
                                       "flight", tol=tol_deg, ok=sm["angle_deg"] <= tol_deg, t=t))
        else:
            tol_ret = TOL_RETURN
            if sm["kind"] == "orbit":
                label = T("after one period by Kepler's third law, DOP853 is back at the start")
                note = T("{n}: after T = 2π√(a³/GM) = {m:.4f} min the integration is {d:.3g} m from the start, "
                         "{r:.1e} of the distance from the centre", n=HOW_SECOND if f.cannon else HOW_SECOND_SAT,
                         m=_min(sm["t"]), d=sm["miss"], r=sm["miss"] / sm["r"])
                if f.cannon and f.o["peri_height"] <= SURFACE_RES * f.R:
                    note = T("{n}; the perigee lies on the ground (a grazing orbit): the integration ends only {d:.1e} "
                             "of the radius ({m:.2g} m) below it, beyond its own error, so that its error alone does "
                             "not end the orbit", n=note, d=SURFACE_RES, m=SURFACE_RES * f.R)
                if f.cannon:
                    amp = 0.5 * f.vn0 * f.vn0 / abs(f.o["energy"])
                    extra = 1.5 * sm["t"] * RETURN_EPS * amp * f.vn0 / sm["r"]
                    tol_ret = TOL_RETURN + extra
                    if extra > 0.1 * TOL_RETURN:
                        note = T("{n}; a nearly parabolic orbit's period is sensitive to its energy: an energy error ε "
                                 "of the integration moves its return by (3/2)·T·ε·v₀²/(2|E|) at the speed v₀, so the "
                                 "tolerance adds ε = {eps:.0e} of v₀²/2, here amplified {amp:.0f} times: {tol:.1e}",
                                 n=note, eps=RETURN_EPS, amp=amp, tol=tol_ret)
            else:
                label = T("the escaping ball at the far moment: the conic against DOP853")
                note = T("{n}: after {s:.1f} s the two are {d:.3g} m apart, {r:.1e} of the distance from the centre",
                         n=HOW_SECOND, s=sm["t"], d=sm["miss"], r=sm["miss"] / sm["r"])
            out.append(self._check("second", label, sm["miss"] / sm["r"], None, "", note, "flight", tol=tol_ret,
                                   ok=(sm["miss"] / sm["r"] <= tol_ret) and not sm["landed"], t=t))
        inv = f.invariants()
        out.append(self._check("energy", T("energy and angular momentum along the drawn path"),
                               max(inv["energy"], inv["momentum"]), None, "",
                               T("the largest change over the path's samples: the energy {e:.1e} of GM/r₀, the angular "
                                 "momentum {h:.1e} of its start; Kepler's conic keeps both", e=inv["energy"],
                                 h=inv["momentum"]), "flight", tol=TOL_INVARIANT,
                               ok=max(inv["energy"], inv["momentum"]) <= TOL_INVARIANT, t=t))
        out.append(self._check("plane", T("the path stays in the drawn plane"), inv["plane"], None, "",
                               T("the largest distance of the path's samples from the plane through the centre, the "
                                 "start and its velocity, relative to the distance from the centre: a force toward the "
                                 "centre keeps the motion in that plane"), "flight", tol=TOL_PLANE,
                               ok=inv["plane"] <= TOL_PLANE, t=t))
        if not f.cannon and f.kind == "orbit":
            sat = f.sat
            if "published_d" in sat:
                pub = sat["published_d"]
                if f.what == "moon":
                    note = T("NASA's revolution period of the Moon (sidereal), {p:.4f} d: the two-body orbit is {x:+.3f} % "
                             "from it; the Sun's pull, which this bench leaves out, lengthens the Moon's period by about "
                             "that much", p=pub, x=100.0 * (f.period / 86400.0 / pub - 1.0))
                else:
                    # Jupiter's flattening, to first order for a circle of radius a (review R-a S11-6): the drawn
                    # orbit leaves it out; the rest is compared with the printed semi-major axis's rounding
                    jup = D.JUPITER_NASA
                    a = f.o["a"]
                    T_j2 = N.oblate_circular_period(a, f.body["gm"], jup["j2"], jup["radius_equatorial"], sat["gm"])
                    note = T("NASA's orbital period, {p:.6f} d: the two-body orbit is {x:+.4f} % from it; with "
                             "Jupiter's flattening (J₂ = {j:.6f} at {rj:.0f} km, NASA), which the drawn orbit leaves "
                             "out, to first order for a circle of radius a: {y:+.4f} %; the semi-major axis, printed to "
                             "{ap:.0f} km, alone moves the period by ±{z:.4f} %; the rest (the other moons' pulls, the "
                             "Sun) is not computed here", p=pub, x=100.0 * (f.period / 86400.0 / pub - 1.0),
                             j=jup["j2"], rj=jup["radius_equatorial"] / 1e3, y=100.0 * (T_j2 / 86400.0 / pub - 1.0),
                             ap=A_PRINTED / 1e3, z=100.0 * 1.5 * 0.5 * A_PRINTED / a)
                out.append(self._check("published", T("the period against the published one"), f.period / 86400.0,
                                       pub, T("d"), note, "data", info=True, t=t))
            elif f.what == "geo":
                out.append(self._check("published", T("the period against the sidereal day"), f.period, SIDEREAL_DAY,
                                       "s", T("JPL's mean sidereal day, {s:.5f} s: a satellite at this height above "
                                              "the equator turns with the Earth, {d:+.2f} s a day", s=SIDEREAL_DAY,
                                              d=f.period - SIDEREAL_DAY), "data", info=True, t=t))
        return out

    # --- the measurables -------------------------------------------------------------------------------------------
    def _measurables(self):
        f = self.f
        m = [{"id": "v", "label": T("Speed about the centre"), "unit": T("km/s"), "ref": "v_c",
              "ref_label": T("circular here")},
             {"id": "v_c", "label": T("Circular speed here √(GM/r)"), "unit": T("km/s")},
             {"id": "h", "label": T("Height"), "unit": T("km")}]
        if f.cannon:
            m += [{"id": "range", "label": T("Along the ground"), "unit": T("km")},
                  {"id": "period", "label": T("One turn"), "unit": T("min")},
                  {"id": "h_near", "label": T("Lowest point above the ground"), "unit": T("km")},
                  {"id": "h_far", "label": T("Highest point above the ground"), "unit": T("km")},
                  {"id": "ecc", "label": T("Eccentricity"), "unit": ""},
                  {"id": "t_turn", "label": T("Star clock: the first full turn"), "unit": T("min")},
                  {"id": "t_over", "label": T("Mountain clock: first over the mountain again"), "unit": T("min")},
                  {"id": "r_min", "label": T("Nearest distance from the centre"), "unit": T("10³ km")},
                  {"id": "r_max", "label": T("Farthest distance from the centre"), "unit": T("10³ km")}]
        else:
            jup = f.body_key == "jupiter"
            m += [{"id": "ecc", "label": T("Eccentricity"), "unit": ""},
                  {"id": "t_turn_d" if jup else "t_turn_h", "label": T("Star clock: the first full turn"),
                   "unit": T("d") if jup else T("h")},
                  {"id": "r_min_j" if jup else "r_min", "label": T("Nearest distance from the centre"),
                   "unit": T("10⁶ km") if jup else T("10³ km")},
                  {"id": "r_max_j" if jup else "r_max", "label": T("Farthest distance from the centre"),
                   "unit": T("10⁶ km") if jup else T("10³ km")}]
        return m

    def _latch(self, meta):
        """An event that sets a measurable on (its value from then on)."""
        f, k, d = self.f, meta.get("kind"), meta.get("data") or {}
        L = self.latched
        jup = f.body_key == "jupiter"
        if k == "nearest":
            L["h_near"] = d["h"] / 1e3
            L["r_min_j" if jup else "r_min"] = d["r"] / (1e9 if jup else 1e6)
            if d.get("circle"):  # a circle: its nearest and farthest distance are one
                L["h_far"] = d["h"] / 1e3
                L["r_max_j" if jup else "r_max"] = d["r"] / (1e9 if jup else 1e6)
        elif k == "farthest":
            L["h_far"] = d["h"] / 1e3
            L["r_max_j" if jup else "r_max"] = d["r"] / (1e9 if jup else 1e6)
        elif k == "landing":
            L["range"] = d["range"] / 1e3
            L["ecc"] = f.o["e"]
        elif k == "turn":
            L["period"] = _min(d["period"])
            L["t_turn"] = _min(d["period"])
            L["t_turn_h"] = d["period"] / 3600.0
            L["t_turn_d"] = d["period"] / 86400.0
            L["ecc"] = f.o["e"]
        elif k == "over_site":
            L["t_over"] = _min(d["t"])
        elif k == "far":
            L["ecc"] = f.o["e"]

    # --- the run ----------------------------------------------------------------------------------------------------
    def advance(self, t_target):
        f = self.f
        out = []  # (time, order, meta, blobs)
        n = f.n_until(t_target)
        if n > self.sent and (n - self.sent >= CHUNK or n == len(f.ts)):
            out.append((float(f.ts[n - 1]), -1, {"type": "traj", "t": float(f.ts[n - 1]), "i0": self.sent,
                                                 "n": n - self.sent}, {"s": f.rows(self.sent, n)}))
            self.sent = n
        while self.done < len(self.timeline) and self.timeline[self.done][0] <= t_target:
            t, order, meta = self.timeline[self.done]
            out.append((t, order, meta, None))
            if meta["type"] == "event":
                self._latch(meta)
            self.done += 1
        out.sort(key=lambda x: (x[0], x[1]))
        for _t, _o, meta, blobs in out:
            self.emit(meta, blobs)
        self.t = max(self.t, t_target)

    def next_event_time(self):
        ts = [t for t, _o, m in self.timeline[self.done:] if m["type"] == "event" and t > self.t]
        return min(ts) if ts else None

    def frame(self):
        """The state now: the ball's place in the drawing (km), the mountain's angle and the ground's (the drawing turns
        nothing else), and the measurables (null until their event; a final null with its reason)."""
        f, t = self.f, self.t
        p, v = f.at(t)
        XY = f.plane(p)[0]
        r = math.sqrt(float(p @ p))
        vv = math.sqrt(float(v @ v))
        landed = f.landed(t)
        # a ball on the ground lies at its height 0 and moves with the ground: its speed about the centre is then the
        # ground's own, ω R cos φ (465 m/s at the equator), far below the circular speed there
        meas = {"v": _r(vv / 1e3), "v_c": _r(N.circular_speed(r, f.mu) / 1e3),
                "h": 0.0 if landed else _r((r - f.R) / 1e3)}
        ids = [m["id"] for m in self._meas_ids()]
        for k in ids:
            if k not in meas:
                meas[k] = _r(self.latched.get(k))
        VXY = f.plane(v)[0]  # the velocity in the drawing's plane, km/s (the plane's basis maps m to km: here km/s)
        d = {"x": _r(XY[0]), "y": _r(XY[1]), "vx": _r(VXY[0] / 1e3, 5), "vy": _r(VXY[1] / 1e3, 5), "landed": f.landed(t),
             "meas": meas}
        if f.cannon:
            d["site"] = _r(f.site_angle(t))
        spin = f.spin_angle(t)
        if spin is not None:
            d["spin"] = _r(spin)
        notes = self._notes(t)
        if notes:
            d["meas_note"] = notes
        return d, {}

    def _meas_ids(self):
        if not hasattr(self, "_mids"):
            self._mids = self._measurables()
        return self._mids

    def _notes(self, t):
        """The reasons of the nulls that will stay null, once the story's end is reached (never before it: what is
        still to come is not told)."""
        f = self.f
        if t < f.t_story:
            return None
        n = {}
        if f.kind == "lands":
            n["period"] = T("landed")
            if "h_near" not in self.latched:
                n["h_near"] = T("under the ground")
        elif f.kind == "escape":
            n["range"] = T("escaped")
            n["period"] = T("escaped")
            n["h_far"] = T("escaped")
        else:
            n["range"] = T("an orbit")
            if f.cannon and f.t_over is None and t >= f.period:
                n["t_over"] = T("not over the mountain again")
        return {k: v for k, v in n.items() if k in [m["id"] for m in self._meas_ids()] and self.latched.get(k) is None}

    def max_step(self):
        return None

    def header(self):
        f = self.f
        h = {
            "title": T("{what} {where}", what=WHAT_LABELS[f.what], where=SITE_LABELS[f.site]) if f.cannon else
            WHAT_LABELS[f.what],
            "text": T("A ball fired horizontally from a mountain on the Earth (a sphere without air, turning once a "
                      "sidereal day) moves about the Earth's centre on a conic computed in this run by the engine: it "
                      "lands, orbits or escapes, depending on its speed about the centre against the circular speed "
                      "√(GM/r). Real satellites move on the same law. The landing, one turn and the escape are the "
                      "run's results; a second method only checks them.") if f.cannon else
            (T("A real satellite on its orbit about the Earth, from its nearest point for one full turn: its period is "
               "computed in this run by the engine from Kepler's laws for two bodies; a second method checks it.")
             if f.body_key == "earth" else
             T("A moon of Jupiter on its orbit, from its nearest point for one full turn: its period is computed in "
               "this run by the engine from Kepler's laws for two bodies; a second method checks it.")),
            "scene": {"box": f.box()},
            "body": {"key": f.body_key, "R": f.R / 1e3, "label": f.body["label"]},
            "cannon": ({"site": f.site, "h": f.height / 1e3, "v": f.speed / 1e3, "sense": f.site_sense,
                        "label": SITE_LABELS[f.site]} if f.cannon else None),
            "satellite": None if f.cannon else {"id": f.what, "label": WHAT_LABELS[f.what]},
            "start": [_r(x) for x in f.plane(f.r0)[0]],
            "kind": f.kind,
            "ground_cols": f.GXY is not None,
            "measurables": self._meas_ids(),
            "units": {"x": T("km"), "t": T("s")},
            "actions": [],
            "approximations": [T("the Earth a sphere of the equatorial radius with its mass spherically symmetric (its "
                                 "flattening and J₂ left out), no air, no Moon or Sun") if f.body_key == "earth" else
                               T("Jupiter a sphere with its mass spherically symmetric (its flattening and J₂ left out), "
                                 "no other moon, no Sun"),
                               T("two bodies: Kepler's conic about their common centre (the relative orbit)")],
        }
        return h, {}


# --- the screens (design §2.4) -----------------------------------------------------------------------------------------
#: the cannon's speeds relative to the ground: 0.5 km/s apart from 6 to 12 km/s, so that every site's threshold lies
#: between two of them (from the mountain, the circular and the escape speed less the ground's own Ω(R + h) eastward,
#: plus it westward: circular 7.434 east, 7.900 at the pole, 8.366 west; escape 10.71, 11.17, 11.64 km/s; asserted in
#: tests/test_s11_satellites.py) and the slider's detents stay a finger apart on a phone
SPEEDS = [0.0, 2.0, 4.0, 6.0, 6.5, 7.0, 7.5, 8.0, 8.5, 9.0, 9.5, 10.0, 10.5, 11.0, 11.5, 12.0]
HEIGHTS = [8.848, 400.0, 35786.0]
HEIGHT_CONTROL = {"id": "tower", "label": T("The cannon stands on"), "values": ["mountain", "tower400", "tower_geo"],
                  "default": "mountain", "labels": [T("a mountain 8.848 km"), T("a tower 400 km"),
                                                    T("a tower 35 786 km")], "sets": {"height_km": HEIGHTS}}
SITE_CONTROL = {"id": "where", "label": T("The cannon"), "values": ["pole", "east", "west"], "default": "pole",
                "labels": [T("North Pole"), T("equator, east"), T("equator, west")], "sets": {"site": ["pole", "east", "west"]}}
_LAB_SPEEDS = [7.9, 8.1, 8.3, 8.5, 8.7, 8.9, 9.1, 9.3, 9.5, 9.7]
_EARTH_SATS = ["iss", "hubble", "geo", "moon"]
_MOONS = ["io", "europa", "ganymede", "callisto"]
_QUANT = {"traj.s": "u16:col"}
_STOP_EXPLORE = {"events": {"landing": 1, "turn": 1, "far": 1}, "after_s": 0, "max_world_s": 1e6}

# the units are plain strings the player translates  i18n-msgids: "min" "10³ km" "h" "km/s" "d" "10⁶ km"
INSTRUMENTS = {
    "clock_turn": {"kind": "readout", "label": T("Star clock, latched at the first full turn"), "unit": "min",
                   "division": 0.01, "error": 0.005, "reads": "t_turn"},
    "clock_over": {"kind": "readout", "label": T("Mountain clock, latched when the ball is first over the mountain "
                                                 "again"), "unit": "min", "division": 0.01, "error": 0.005,
                   "reads": "t_over"},
    "r_near": {"kind": "readout", "label": T("Distance scale at the nearest point"), "unit": "10³ km",
               "division": 0.001, "error": 0.0005, "reads": "r_min"},
    "r_far": {"kind": "readout", "label": T("Distance scale at the farthest point"), "unit": "10³ km",
              "division": 0.001, "error": 0.0005, "reads": "r_max"},
    "clock_turn_h": {"kind": "readout", "label": T("Star clock, latched at the first full turn"), "unit": "h",
                     "division": 0.0001, "error": 0.00005, "reads": "t_turn_h"},
    "speedo": {"kind": "readout", "label": T("Speed about the centre, at the moment shown"), "unit": "km/s",
               "division": 0.001, "error": 0.0005, "reads": "v"},
    "clock_turn_d": {"kind": "readout", "label": T("Star clock, latched at the first full turn"), "unit": "d",
                     "division": 0.0001, "error": 0.00005, "reads": "t_turn_d"},
    "r_near_j": {"kind": "readout", "label": T("Distance scale at the nearest point"), "unit": "10⁶ km",
                 "division": 0.0001, "error": 0.00005, "reads": "r_min_j"},
    "r_far_j": {"kind": "readout", "label": T("Distance scale at the farthest point"), "unit": "10⁶ km",
                "division": 0.0001, "error": 0.00005, "reads": "r_max_j"},
}

#: T²/a³ = 4π²/GM in the lab's units: min² per (10³ km)³, h² per (10³ km)³, d² per (10⁶ km)³
SLOPE_UNITS = {"min": (60.0, 1e6), "h": (3600.0, 1e6), "d": (86400.0, 1e9)}


def kepler_slope(gm: float, unit: str) -> float:
    """4π²/GM in the lab's units (``SLOPE_UNITS``: the time unit in s, the length unit in m)."""
    ts, ls = SLOPE_UNITS[unit]
    return 4.0 * math.pi ** 2 * ls ** 3 / (gm * ts * ts)


# The texts of STEPS and WORKSHEET (titles, goals, hints, the FRP names, the task sheet's goal, bench, procedure, record
# and variants) and their translations in locales/ are Site Materials: CC BY-NC-SA 4.0 (LICENSE.md §1 item 8, §9). The
# code and the other data around them stay under LicenseRef-lfphys-Research-1.0.
STEPS = [
    {"id": "kepler", "title": T("Kepler's third law from the cannon's orbits"),
     "goal": T("Fire the cannon on the 8.848 km mountain faster than the circular speed: each ball goes round on an "
               "ellipse. Time one full turn, read its nearest and farthest distance from the Earth's centre, and find "
               "how the period depends on the size of the orbit."),
     "hint": T("the semi-major axis a = (r_near + r_far)/2; T² against a³ is a line through the origin; at the equator "
               "the mountain moves with the ground, so the mountain clock is not the star clock"),
     "preset": "kepler", "fixed": {"what": "cannon", "height_km": 8.848},
     "controls": [{"id": "where", "label": T("The cannon"), "values": ["pole", "east"], "default": "pole",
                   "labels": [T("North Pole"), T("equator, east")], "sets": {"site": ["pole", "east"]}},
                  {"param": "v_kms", "values": _LAB_SPEEDS, "default": 8.5, "label": T("Speed"), "unit": T("km/s")}],
     "fps": 24, "speed": "world", "stop": {"events": {"over_site": 1}, "after_s": 0, "max_world_s": 1e6},
     "quantize": _QUANT,
     "instruments": ["clock_turn", "clock_over", "r_near", "r_far"],
     "columns": [{"id": "T", "label": T("T, min"), "from": "clock_turn"},
                 {"id": "Tm", "label": T("T by the mountain clock, min"), "from": "clock_over"},
                 {"id": "r1", "label": T("r_near, 10³ km"), "from": "r_near"},
                 {"id": "r2", "label": T("r_far, 10³ km"), "from": "r_far"},
                 {"id": "a", "label": T("a = (r_near + r_far)/2, 10³ km"), "expr": "(r1 + r2) / 2"},
                 {"id": "T2", "label": T("T², min²"), "of": "T", "op": "square"},
                 {"id": "a3", "label": T("a³, (10³ km)³"), "expr": "a^3"},
                 {"id": "Tm2", "label": T("T² by the mountain clock, min²"), "of": "Tm", "op": "square"},
                 {"id": "r23", "label": T("r_far³, (10³ km)³"), "expr": "r2^3"}],
     "plot": {"x": "a3", "y": "T2", "fit": "line0", "fits": ["line0", "line"]},
     "laws": [{"x": "a3", "y": "T2", "model": "line0", "quantity": "slope", "label": T("T²/a³"),
               "unit": T("min²/(10³ km)³"), "reference": "kepler_min"},
              {"x": "a3", "y": "Tm2", "model": "line0", "quantity": "slope",
               "label": T("T²/a³ by the mountain clock, at the equator"), "unit": T("min²/(10³ km)³"),
               "reference": "mountain_east"},
              {"x": "r23", "y": "T2", "model": "line0", "quantity": "slope", "label": T("T²/r_far³"),
               "unit": T("min²/(10³ km)³"), "reference": "far_only"}],
     "readouts": ["v", "h"]},
    {"id": "earth", "title": T("The Earth's real satellites"),
     "goal": T("Time one turn of three artificial satellites and of the Moon, read their distances from the Earth's "
               "centre, and check Kepler's third law and the first cosmic velocity on real orbits."),
     "hint": T("plot T² against a³ for the artificial satellites first, then add the Moon; v = 2πa/T on a circle"),
     "preset": "iss", "fixed": {},
     "controls": [{"id": "sat", "label": T("Satellite"), "values": _EARTH_SATS, "default": "iss",
                   "labels": [SHORT_LABELS[s] for s in _EARTH_SATS], "sets": {"what": _EARTH_SATS}}],
     "fps": 24, "speed": "world", "stop": {"events": {"turn": 1}, "after_s": 0, "max_world_s": 1e7},
     "quantize": _QUANT,
     "instruments": ["clock_turn_h", "r_near", "r_far", "speedo"],
     "columns": [{"id": "T", "label": T("T, h"), "from": "clock_turn_h"},
                 {"id": "r1", "label": T("r_near, 10³ km"), "from": "r_near"},
                 {"id": "r2", "label": T("r_far, 10³ km"), "from": "r_far"},
                 {"id": "v", "label": T("v, km/s"), "from": "speedo"},
                 {"id": "a", "label": T("a = (r_near + r_far)/2, 10³ km"), "expr": "(r1 + r2) / 2"},
                 {"id": "T2", "label": T("T², h²"), "of": "T", "op": "square"},
                 {"id": "a3", "label": T("a³, (10³ km)³"), "expr": "a^3"},
                 {"id": "v_circ", "label": T("2πa/T, km/s"), "expr": "2 * pi * a * 1000 / (T * 3600)"}],
     "plot": {"x": "a3", "y": "T2", "fit": "line0", "fits": ["line0", "line"]},
     "laws": [{"x": "a3", "y": "T2", "model": "line0", "quantity": "slope", "label": T("T²/a³"),
               "unit": T("h²/(10³ km)³"), "reference": "kepler_h"},
              {"x": "a3", "y": "T2", "model": "line0", "quantity": "slope", "label": T("T²/a³ of the Moon"),
               "unit": T("h²/(10³ km)³"), "reference": "moon"}],
     "readouts": ["v", "h"]},
    {"id": "jupiter", "title": T("Jupiter's moons"),
     "goal": T("Time one turn of each of Jupiter's four large moons, read their distances from Jupiter's centre, and "
               "find Jupiter's mass from Kepler's third law."),
     "hint": T("the slope k of T² against a³ gives GM = 4π²/k; mind the units (days and millions of km)"),
     "preset": "io", "fixed": {},
     "controls": [{"id": "moon", "label": T("Moon"), "values": _MOONS, "default": "io",
                   "labels": [SHORT_LABELS[s] for s in _MOONS], "sets": {"what": _MOONS}}],
     "fps": 24, "speed": "world", "stop": {"events": {"turn": 1}, "after_s": 0, "max_world_s": 1e7},
     "quantize": _QUANT,
     "instruments": ["clock_turn_d", "r_near_j", "r_far_j"],
     "columns": [{"id": "T", "label": T("T, d"), "from": "clock_turn_d"},
                 {"id": "r1", "label": T("r_near, 10⁶ km"), "from": "r_near_j"},
                 {"id": "r2", "label": T("r_far, 10⁶ km"), "from": "r_far_j"},
                 {"id": "a", "label": T("a = (r_near + r_far)/2, 10⁶ km"), "expr": "(r1 + r2) / 2"},
                 {"id": "T2", "label": T("T², d²"), "of": "T", "op": "square"},
                 {"id": "a3", "label": T("a³, (10⁶ km)³"), "expr": "a^3"}],
     "plot": {"x": "a3", "y": "T2", "fit": "line0", "fits": ["line0", "line"]},
     "laws": [{"x": "a3", "y": "T2", "model": "line0", "quantity": "slope", "label": T("T²/a³"),
               "unit": T("d²/(10⁶ km)³"), "reference": "kepler_d"}],
     "readouts": ["v", "h"]},
]
DEFAULT_LAW = {st["id"]: st["laws"][0]["reference"] for st in STEPS}


def _lab_flights(step_id, values, site=None):
    """The flights of a lab step's grid (Python's own run of the same set-ups, for its computed values)."""
    if step_id == "kepler":
        speeds = sorted(float(v) for v in (values.get("v_kms") or _LAB_SPEEDS))
        return [(v, Flight("cannon", site, MOUNTAIN, 1e3 * v)) for v in speeds]
    return [(w, Flight(w)) for w in (values.get("what") or (_EARTH_SATS if step_id == "earth" else _MOONS))]


def _slope(xs, ys):
    fit = linear_fit(np.asarray(xs, float), np.asarray(ys, float), 0.0, 0.0, "line0")
    return float(fit["params"][-1])


def lab_reference(step_id, fixed, values, reference=None):
    """The world's computed values for a lab step (data, listed under «Computed for this bench», never beside the
    student's fit)."""
    ref = reference or DEFAULT_LAW.get(step_id)
    if step_id == "kepler" and ref == "kepler_min":
        k = kepler_slope(GM_EARTH, "min")
        return {"value": k, "unit": T("min²/(10³ km)³"), "label": T("T²/a³ = 4π²/GM"), "kind": "closed form",
                "how": T("Kepler's third law, T² = (4π²/GM)·a³, with the Earth's GM = {g:.7e} m³/s² (IAU): every "
                         "orbit of the cannon, whatever its shape and site, lies on this line when T is timed against "
                         "the stars and a is the semi-major axis", g=GM_EARTH)}
    if step_id == "kepler" and ref in ("mountain_east", "far_only"):
        if ref == "mountain_east":
            fl = _lab_flights("kepler", values, "east")
            xs = [(f.o["a"] / 1e6) ** 3 for _v, f in fl]
            ys = [_min(f.t_over) ** 2 for _v, f in fl]
            k = _slope(xs, ys)
            return {"value": k, "unit": T("min²/(10³ km)³"), "label": T("T²/a³ by the mountain clock, at the equator"),
                    "kind": "engine",
                    "how": T("computed by the engine: at the equator the ball comes over the mountain again later than "
                             "it turns once, since the mountain has moved east meanwhile; the line through the origin "
                             "over the {n:d} eastward orbits with the mountain clock has the slope {k:.3f}, {p:+.1f} % "
                             "from 4π²/GM = {r:.3f}", n=len(fl), k=k, p=100.0 * (k / kepler_slope(GM_EARTH, "min") - 1),
                             r=kepler_slope(GM_EARTH, "min"))}
        fl = _lab_flights("kepler", values, "pole")
        xs = [(f.o["r_apo"] / 1e6) ** 3 for _v, f in fl]
        ys = [_min(f.period) ** 2 for _v, f in fl]
        k = _slope(xs, ys)
        return {"value": k, "unit": T("min²/(10³ km)³"), "label": T("T²/r_far³"), "kind": "engine",
                "how": T("computed by the engine: the farthest distance in place of the semi-major axis; over the {n:d} "
                         "orbits from the pole, T² against r_far³ is no straight line, and the line through the origin "
                         "has the slope {k:.3f}, {p:+.1f} % from 4π²/GM", n=len(fl), k=k,
                         p=100.0 * (k / kepler_slope(GM_EARTH, "min") - 1))}
    if step_id == "earth" and ref == "kepler_h":
        k = kepler_slope(GM_EARTH, "h")
        return {"value": k, "unit": T("h²/(10³ km)³"), "label": T("T²/a³ = 4π²/GM"), "kind": "closed form",
                "how": T("Kepler's third law with the Earth's GM = {g:.7e} m³/s² (IAU), for satellites whose own mass "
                         "is negligible; the first cosmic velocity at the ground, √(GM/R), is {v:.2f} m/s at the "
                         "equatorial radius", g=GM_EARTH, v=N.circular_speed(R_EARTH, GM_EARTH))}
    if step_id == "earth" and ref == "moon":
        f = Flight("moon")
        a = f.o["a"] / 1e6
        k = (f.period / 3600.0) ** 2 / a ** 3
        return {"value": k, "unit": T("h²/(10³ km)³"), "label": T("T²/a³ of the Moon"), "kind": "engine",
                "how": T("computed by the engine: the Moon's own mass is {p:.2f} % of the Earth's, so its T²/a³ = "
                         "4π²/G(M + m) is {q:.2f} % below the artificial satellites' line; its period {d:.4f} d against "
                         "NASA's {n:.4f} d", p=100.0 * D.SATELLITE_GM_JPL["Moon"][0] / GM_EARTH,
                         q=100.0 * (1 - k / kepler_slope(GM_EARTH, "h")), d=f.period / 86400.0,
                         n=D.MOON_NASA["revolution_period_d"])}
    if step_id == "jupiter" and ref == "kepler_d":
        gm = BODIES["jupiter"]["gm"]
        k = kepler_slope(gm, "d")
        # each moon's own mass against the star clock's division (review R-a S11-7: «below the clock's division» was
        # false for Ganymede and Callisto), and its effect on the GM a line through the four moons would give
        div = INSTRUMENTS["clock_turn_d"]["division"]
        own, a3, t2 = [], [], []
        for m in _MOONS:
            sat = SATELLITES[m]
            T_alone, T_both = N.kepler_period(sat["a"], gm), N.kepler_period(sat["a"], gm, sat["gm"])
            own.append((1.0 - T_both / T_alone, (T_alone - T_both) / 86400.0 / div))
            a3.append((sat["a"] / 1e9) ** 3)
            t2.append((T_both / 86400.0) ** 2)
        ppm = [1e6 * x for x, _n in own]
        ndiv = [n for _x, n in own]
        return {"value": k, "unit": T("d²/(10⁶ km)³"), "label": T("T²/a³ = 4π²/GM"), "kind": "closed form",
                "how": T("Kepler's third law with Jupiter's GM = {g:.7e} m³/s² (JPL, JUP365); each moon's own mass "
                         "shortens its period by {p0:.0f}–{p1:.0f} millionths: Io {n0:.1f}, Europa {n1:.1f}, Ganymede "
                         "{n2:.1f} and Callisto {n3:.1f} divisions of the star clock ({dv:g} d); the line through the "
                         "four moons' periods with their own masses gives Jupiter's GM {q:+.1e} of itself", g=gm,
                         p0=min(ppm), p1=max(ppm), n0=ndiv[0], n1=ndiv[1], n2=ndiv[2], n3=ndiv[3], dv=div,
                         q=kepler_slope(gm, "d") / _slope(a3, t2) - 1.0)}
    raise ValueError(T("no law {ref} for the step {step}", ref=str(ref), step=step_id))



#: the task sheet: what the bench is, one suggested procedure, what to record and hand in; no questions, answers or
#: teacher's pages (the bench is open and the teacher judges). Every number it states is asserted in the tests
WORKSHEET = {
    "frp": [
        {"system": "FRP-OOO-2025-base", "programme": T("Russian federal programme, basic level, grades 7–9 (2025)"),
         "grade": 9, "kind": "topic", "name": T("“The first cosmic velocity.”")},
        {"system": "FRP-SOO-2025-base", "programme": T("Russian federal programme, basic level, grades 10–11 (2025)"),
         "grade": 10, "kind": "topic", "name": T("“the motion of artificial satellites”")},
    ],
    "goal": T("Find how the period of an orbit depends on its size (Kepler's third law), what speed a ball needs to go "
              "round the Earth, and how the Earth's turning helps a launch toward the east."),
    "bench": [
        T("Part 1: a cannon on a mountain 8.848 km high, at the North Pole or at the equator firing east, fires "
          "horizontally at 7.9–9.7 km/s relative to the ground. The Earth is a sphere of 6378.137 km without air, "
          "turning once a sidereal day. The star clock stops when the ball has gone once round the Earth's centre, "
          "the mountain clock when it is first over the mountain again; two scales read the nearest and the farthest "
          "distance from the Earth's centre."),
        T("Part 2: satellites on circular orbits at 420 km (like the ISS), 530 km (like the Hubble telescope) and "
          "35 786 km above the equator, and the Moon on its orbit (NASA's data). Part 3: Jupiter's four large moons "
          "(JPL's orbits and masses)."),
    ],
    "procedure": [
        T("Part 1: for each speed, launch, wait until the clocks have stopped, and measure. Compute a = (r_near + "
          "r_far)/2, plot T² against a³ and fit a line through the origin. Then do the same at the equator and "
          "compare the star clock with the mountain clock."),
        T("Part 2: measure each satellite and the Moon. Plot T² against a³ for the three artificial satellites, then "
          "add the Moon. Compare v with 2πa/T and with 7.9 km/s."),
        T("Part 3: measure Jupiter's four moons, plot T² against a³, and compute Jupiter's GM = 4π²/k from the slope k "
          "(convert days to seconds and 10⁶ km to metres)."),
    ],
    "record": [
        T("the table of each part with every reading and its error"),
        T("each plot with its fit: the model, the points used, the slope with its error"),
        T("the Earth's GM from parts 1 and 2 and Jupiter's GM from part 3, with their errors"),
        T("your conclusion for each part: which clock and which distance give a straight line, and why"),
    ],
    "record_rows": 10,
    "variants": [
        {"id": "grade9", "grade": 9, "label": T("Grade 9: the first cosmic velocity"),
         "steps": ["earth"], "values": {"earth": {"sat": "iss"}},
         "text": {"goal": T("Find the speed of satellites on circular orbits and compare it with the first cosmic "
                            "velocity."),
                  "procedure": [T("For the three artificial satellites, read T, the distance from the centre and the "
                                  "speed; compute 2πa/T and compare with the speedometer and with 7.9 km/s.")],
                  "record": [T("the table of the satellites with their errors"),
                             T("your conclusion: how the speed of a circular orbit changes with its height")]}},
        {"id": "kepler_pole", "grade": 10, "label": T("Grade 10: Kepler's third law at the North Pole"),
         "steps": ["kepler"], "values": {"kepler": {"where": "pole"}},
         "text": {"goal": T("Find how the period of the cannon's orbits depends on their semi-major axis."),
                  "procedure": [T("At the North Pole, launch at every speed, read the star clock and both distance "
                                  "scales, plot T² against a³ and fit a line through the origin; compute GM = 4π²/k.")]}},
    ],
}

VIZ = {
    "id": "s11_satellites",
    "title": T("Gravitation and satellites: Newton's cannon and the first cosmic velocity"),
    "summary": T("A cannon on a mountain fires faster and faster: the ball lands farther, then falls round the Earth "
                 "without landing, then escapes. Real satellites, the Moon and Jupiter's moons follow the same law."),
    "purpose": T("The school laboratory work on a computed bench: launch, time the orbits, read the distances, fill the "
                 "table and plot it; the teacher judges the results."),
    "version": "1.0",
    "schema": SCHEMA,
    "simulation": Simulation,
    "audience": "school",
    "section": "mechanics",
    "ui": "school",
    "teaser": T("From a mountain at the North Pole, a ball fired at 7.9 km/s falls round the Earth and never lands."),
    "curriculum": [{"system": "FRP-OOO-2025-base", "grade": 9}, {"system": "FRP-SOO-2025-base", "grade": 10},
                   {"system": "AP1", "unit": 2, "topic": "2.9"}, {"system": "IB-2025", "topic": "D.1"},
                   {"system": "AQA-7408", "section": "3.7.2.4"}],
    # mutual: u34_orbits and p01_gravity name this world (the integrator adds it beside their "S11")
    "related": ["u34_orbits", "p01_gravity"],
    # Watch: each speed a world of its own, played in PLAY_S seconds at its own speed (the world's default: its story,
    # to the landing, one turn or the far distance, in 8 s); the view frames each world's own path and keeps the earlier
    # ones faded. The captions' numbers are the recording's own (tests/test_s11_satellites.py)
    "recordings": [
        {"id": "cannon", "preset": "newton", "seconds": 54, "fps": 20, "seed": 1, "poster": 31,
         "script": [{"at": 9.0, "cmd": "new_world", "args": {"preset": "newton", "params": {"v_kms": 7.0}}},
                    {"at": 18.0, "cmd": "new_world", "args": {"preset": "newton", "params": {"v_kms": 7.8}}},
                    {"at": 27.0, "cmd": "new_world", "args": {"preset": "newton", "params": {"v_kms": 7.9}}},
                    {"at": 36.0, "cmd": "new_world", "args": {"preset": "newton", "params": {"v_kms": 9.0}}},
                    {"at": 45.0, "cmd": "new_world", "args": {"preset": "newton", "params": {"v_kms": 11.2}}}],
         "captions": [
             {"at": 0.0, "text": T("Newton's cannon on a mountain {h:g} km high at the North Pole, where the ground does "
                                   "not move; no air. Fired horizontally at {v:g} km/s, the ball lands {L:.0f} km away "
                                   "after {t:.0f} s.", h=8.848, v=4, L=197, t=49), "hold": 3.0},
             {"at": 9.0, "text": T("{v:g} km/s: the ball flies {L:.1f} km before the curved ground meets it.", v=7,
                                   L=642.5)},
             {"at": 18.0, "text": T("{v:g} km/s: {L:.0f} km. The ground curves away from the ball almost as fast as it "
                                    "falls.", v=7.8, L=2102)},
             {"at": 27.0, "text": T("{v:g} km/s, just above the circular speed √(GM/r) = {c:.2f} km/s here: the ball "
                                    "falls round the Earth and never lands. One turn takes {T:.1f} min.", v=7.9,
                                    c=7.90, T=84.7)},
             {"at": 36.0, "text": T("{v:g} km/s: an ellipse. Its farthest point is {h:.0f} km above the ground; one turn "
                                    "takes {T:.0f} min.", v=9, h=5429, T=144)},
             {"at": 45.0, "text": T("{v:g} km/s, above the escape speed {e:.2f} km/s here: the ball leaves the Earth "
                                    "for good.", v=11.2, e=11.17)}],
         "quantize": _QUANT},
        {"id": "equator", "preset": "equator", "seconds": 27, "fps": 20, "seed": 1, "poster": 7,
         "script": [{"at": 9.0, "cmd": "new_world", "args": {"preset": "equator", "params": {"site": "west"}}},
                    {"at": 18.0, "cmd": "new_world", "args": {"preset": "geo_tower"}}],
         "captions": [
             {"at": 0.0, "text": T("At the equator the ground moves {g:.0f} m/s eastward. Fired east at {v:g} km/s, the "
                                   "ball flies at {vi:.2f} km/s about the Earth's centre and goes into orbit.", g=466,
                                   v=7.6, vi=8.07), "hold": 3.0},
             {"at": 9.0, "text": T("Fired west at the same {v:g} km/s, it has only {vi:.2f} km/s about the centre and "
                                   "lands {L:.0f} km away.", v=7.6, vi=7.13, L=753)},
             {"at": 18.0, "text": T("Let go from a tower {h:.0f} km high on the equator, the ball moves with the ground "
                                    "at {v:.2f} km/s: one turn takes {T:.2f} h, one sidereal day, and it stays over the "
                                    "tower.", h=35786, v=3.07, T=23.93)}],
         "quantize": _QUANT},
    ],
    "screens": [
        {"id": "watch", "kind": "watch", "recording": "cannon", "more": ["equator"]},
        {"id": "explore", "kind": "explore", "preset": "explore", "fixed": {"what": "cannon"},
         "controls": [SITE_CONTROL,
                      HEIGHT_CONTROL,
                      {"param": "v_kms", "values": SPEEDS, "default": 7.0, "label": T("Speed"), "unit": T("km/s")}],
         "acts": "next", "time": "flight", "fps": 24, "speed": "world", "stop": _STOP_EXPLORE, "quantize": _QUANT,
         "overlays": ["path", "start", "ground", "velocity"], "traces": 3,
         "readouts": ["range", "period", "v", "h", "ecc"]},
        {"id": "lab", "kind": "lab", "instruments": INSTRUMENTS, "steps": STEPS, "worksheet": WORKSHEET},
    ],
}
