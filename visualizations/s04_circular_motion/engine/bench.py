# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S04's bench: a ball on a thread circling under a stand (a conical pendulum), and the same ball flying on when the
thread is cut (AB4 design ``lfphys/sources/explore_AB4_2026-12-19_design.md`` §2.3; step W04).

Orchestration only (``RULES.md`` §1, ``lfphys/LAYERS.md``): the physics is the engine's.

* **The pendulum** is ``lfphys.core.mechanics.oscillators.Pendulum``: the ball (a sphere of 25.4 mm: a steel bearing
  ball, 7850 kg/m³, or a wooden ball, 700 kg/m³, an assumption) fixed to a thread from a fixed pivot, as a rigid body
  about the pivot (the ball's own moment of inertia included), in air at 20 °C and 101 325 Pa (``particle.Medium.air``:
  the buoyancy and the added mass, C_A = ½); the ball's drag at its own Reynolds number by Morrison's sphere curve
  (``theories.models.drag_quadratic.cd_standard``), the thread's drag element by element by Sucker & Brauer's
  cross-flow correlation (``theories.models.drag_cylinder.cd_cross``), a massless thread of 0.3 mm (an assumption: no
  maker prints it); g = the WGS 84 normal gravity at 55.75° N (``earth_frame.normal_gravity``). The tension at the
  ball, the work of every force and the events (``lap``: the ball passes the light gate at the start's azimuth) are
  the engine's.
* **The start** (``Spiral``): the ball on the circle of radius r₀ (its centre's distance from the vertical through the
  pivot), moving along the circle at the steady speed of this pendulum without air drag
  (``Pendulum.conical``); then the air takes energy and the ball spirals inwards and downwards. The run is integrated
  in segments of whole turns: a segment ends at its last pass of the start's azimuth (the gate's mark) before its end, where the next one starts
  from its state (``Pendulum.run`` with the start's direction), so the segments are the same whatever the run asks
  for, and nothing shown is ever recomputed.
* **The cut** (``Cut``): the thread is cut at once when the ball passes a mark of the paper circle (0°, 90°, 180° or
  270° from the gate's mark, in the sense of the motion, during the first turn; 0°: at the first return to it); from its
  position and velocity there the ball flies on as a free body in the same air (``core.mechanics.fly``: the drag by
  the same sphere curve, ``drag_quadratic.CurveDrag``, the buoyancy and the added mass) until it lands on the paper.
  Second method of the flight: its equations in the velocity's angle (``drag_quadratic.angle_flight``) in the vertical
  plane of the velocity at the cut.

The bench's geometry: the paper lies on the table under the pivot, H = l + r_b + 10 mm below it (the stand is set so
that the ball hanging at rest clears the paper by 10 mm; the circling ball, higher, never reaches it).

* **The light gate** (``Gate``; review R-AB4a S-1): a light barrier at the start's mark (the x axis), its beam a
  vertical line through the ball centre's start position (the radius r₀), from an emitter lying on the paper up to a
  receiver held from outside the circle halfway between the start's height and the pivot (an assumption of the bench:
  so placed, neither the ball spiralling inwards and downwards nor the thread sweeping its cone can strike the gate; a
  fork set upright across the path would be struck by the wooden ball, a beam reaching inside the circle at the ball's
  height crossed by the thread once the ball sinks below it). The beam is taken as a line (a real one is about a
  millimetre wide). The gate's timer starts a period when the ball's sphere first touches the beam (its edge), so a
  pass of the start's azimuth whose centre stays farther than r_b from the beam is no interruption; the ball, started
  with its centre in the beam, is timed from its first return on (the gate's first period is the second turn).

Coordinates: the engine's (x, z, y), y up, the pivot at the origin.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from functools import cached_property

import numpy as np
from scipy import optimize

from lfphys.core import data
from lfphys.core.mechanics import Body, Medium, fly, normal_gravity
from lfphys.core.mechanics import oscillators as O
from lfphys.theories.models import drag_cylinder as DC
from lfphys.theories.models import drag_quadratic as DQ

#: where the bench stands: 55.75° N (Moscow), sea level; g is the WGS 84 normal gravity there (9.81571 m/s²)
LATITUDE = 55.75
G = normal_gravity(LATITUDE)
#: the air: dry, 20 °C, 101 325 Pa (``core.data``)
AIR_T_C = 20.0
#: the balls: diameter (m) and density (kg/m³). The steel ball is a 1-inch bearing ball (25.4 mm; 7850 kg/m³, a nominal
#: density of bearing steel, as S03's balls); the wooden ball has the same size, its density an assumption (oak, 700 kg/m³;
#: common woods 600–900 kg/m³, so its mass 5.2–7.7 g)
DIAMETER = 0.0254
DENSITY = {"steel": 7850.0, "wood": 700.0}
WOOD_BAND = (600.0, 900.0)
#: the thread's diameter, m: an assumption (no maker prints it); the band 0.2–0.5 mm is stated (README, tests)
THREAD_D = 0.3e-3
THREAD_BAND = (0.2e-3, 0.5e-3)
#: the hanging ball's clearance above the paper, m (the stand is set so)
GAP = 0.010
#: the path's samples per second of world time (a chord of a 0.2 m circle at 4.6 rad/s: 0.06 mm from its arc)
RATE = 60.0
#: a segment of the run: at least this many turns of the drag-free circle and at least SEG_MIN_S seconds
SEG_TURNS = 24
SEG_MIN_S = 32.0
#: the integration's tolerance (the engine's default)
RTOL = O.RTOL
#: the cut flight's tolerance (as S03's flights: the energy balance within 1e-10 at 1e-12)
FLY_RTOL = 1e-12
#: the cut marks: degrees from the gate in the sense of the motion
MARKS = (0, 90, 180, 270)


def air() -> Medium:
    """The air the bench stands in (buoyancy, added mass C_A = ½, viscosity)."""
    return Medium.air(AIR_T_C)


def air_props() -> dict:
    """The air's density and viscosity (``core.data.fluid_properties``) for the drag laws."""
    return data.fluid_properties("air", AIR_T_C, data.P_ATM)


def ball(kind: str, density: float | None = None) -> O.Bob:
    return O.Bob.sphere(DIAMETER, DENSITY[kind] if density is None else float(density), kind)


def pendulum(kind: str, length: float, *, thread_d: float = THREAD_D, drag: bool = True,
             density: float | None = None) -> O.Pendulum:
    """The bench's pendulum: the ball ``kind`` with its centre ``length`` m from the pivot, in the air; with ``drag``
    the ball's drag (Morrison's curve) and the thread's (Sucker & Brauer), else the same pendulum without drag (its
    buoyancy and added mass kept)."""
    sus = O.Suspension.thread(thread_d)
    kw = dict(bob_cd=DQ.cd_standard, line_cd=DC.cd_cross) if drag else {}
    return O.Pendulum(ball(kind, density), length, suspension=sus, g=G, medium=air(), **kw)


def paper_depth(length: float) -> float:
    """H, m: the paper's depth below the pivot (the hanging ball clears it by GAP)."""
    return float(length) + 0.5 * DIAMETER + GAP


@dataclass
class Segment:
    t0: float              # the segment's start (absolute world time)
    swing: object          # oscillators.Swing over [0, swing.t_end] (local time)
    W0: np.ndarray         # the work of each part before the segment (J)
    t_use: float           # the end of its usable range (absolute): its last pass of the start's azimuth
    laps: list = field(default_factory=list)  # absolute times of its passes of the start's azimuth (≤ t_use)


class Spiral:
    """The ball started on its circle of radius ``r0`` (m) with the pendulum's own steady speed, integrated in segments
    of whole turns (module docstring). ``first_s``: the first segment's length, s (default: SEG_TURNS turns of the
    drag-free circle, at least SEG_MIN_S)."""

    def __init__(self, kind: str, length: float, r0: float, *, first_s: float | None = None,
                 thread_d: float = THREAD_D, density: float | None = None):
        self.kind, self.l, self.r0 = kind, float(length), float(r0)
        self.p = pendulum(kind, length, thread_d=thread_d, density=density)
        self.theta0 = math.degrees(math.asin(self.r0 / self.l))
        self.T_c = self.p.conical_period(self.theta0)       # the drag-free circle's turn
        self.seg_s = max(SEG_MIN_S, SEG_TURNS * self.T_c)
        sw = self.p.conical(radius=self.r0, t_end=float(first_s) if first_s else self.seg_s)
        self.e0 = sw.e0
        self.e_perp = sw.e_perp
        self.E0 = sw.E0
        self.segs: list[Segment] = []
        self._add(0.0, sw, np.zeros(4))

    # --- the segments ---------------------------------------------------------------------------------------------
    def _add(self, t0, sw, W0):
        laps = [t0 + r["t"] for r in sw.events["lap"]]
        t_use = laps[-1] if laps else t0 + sw.t_end
        self.segs.append(Segment(t0, sw, W0, t_use, laps))

    def ensure(self, t: float) -> None:
        """Integrate further segments until ``t`` lies in the usable range."""
        while self.segs[-1].t_use < t:
            s = self.segs[-1]
            if not s.laps:
                raise RuntimeError("a segment of the conical pendulum without a pass of the start's azimuth")
            st = s.swing.state(s.t_use - s.t0)
            W0 = s.W0 + np.asarray(st["W"], float)
            sw = self.p.run(np.asarray(st["u"], float), np.asarray(st["v"], float), self.seg_s, e0=self.e0)
            self._add(s.t_use, sw, W0)

    def _seg(self, t: float) -> Segment:
        self.ensure(t)
        for s in self.segs:
            if t <= s.t_use + 1e-12:
                return s
        return self.segs[-1]

    @property
    def end_known(self) -> float:
        """The end of the range integrated so far (s)."""
        return self.segs[-1].t_use

    def laps_until(self, t: float) -> list[float]:
        """The absolute times of the passes of the start's azimuth (the gate's mark) at or before t."""
        self.ensure(t)
        return [x for s in self.segs for x in s.laps if x <= t + 1e-12]

    def lap(self, k: int) -> float:
        """The time of the k-th pass of the start's azimuth (k ≥ 1)."""
        while True:
            laps = [x for s in self.segs for x in s.laps]
            if len(laps) >= k:
                return laps[k - 1]
            self.ensure(self.segs[-1].t_use + self.seg_s / 2)

    # --- the state ---------------------------------------------------------------------------------------------------
    def state(self, t: float) -> dict:
        """The state at t (s): the engine's ``Swing.state`` of its segment, the work W (4: the ball's drag, the
        thread's drag, the buoyancy, the added mass) counted from t = 0."""
        s = self._seg(t)
        st = s.swing.state(max(0.0, float(t) - s.t0))
        st = dict(st)
        st["W"] = s.W0 + np.asarray(st["W"], float)
        st["t"] = float(t)
        return st

    def acceleration(self, t: float) -> np.ndarray:
        """The ball centre's acceleration (m/s²) at t."""
        s = self._seg(t)
        return np.asarray(s.swing.acceleration(max(0.0, float(t) - s.t0))[0], float)

    def samples(self, t_a: float, t_b: float) -> dict:
        """The states at the sample times k/RATE in (t_a, t_b] (absolute; t = 0 included when t_a < 0): t, r (n, 3),
        W (n, 4), E_k, E_p; each from the segment whose usable range holds it."""
        k0 = 0 if t_a < 0 else int(math.floor(t_a * RATE + 1e-9)) + 1
        k1 = int(math.floor(t_b * RATE + 1e-9))
        if k1 < k0:
            return {"t": np.zeros(0), "r": np.zeros((0, 3)), "W": np.zeros((0, 4)), "E_k": np.zeros(0),
                    "E_p": np.zeros(0)}
        ts = np.arange(k0, k1 + 1) / RATE
        self.ensure(float(ts[-1]))
        ends = np.array([s.t_use for s in self.segs])
        which = np.searchsorted(ends, ts - 1e-12, side="left")
        r = np.empty((ts.size, 3))
        W = np.empty((ts.size, 4))
        Ek = np.empty(ts.size)
        Ep = np.empty(ts.size)
        for i in np.unique(which):
            s = self.segs[int(i)]
            m = which == i
            st = s.swing.state(np.clip(ts[m] - s.t0, 0.0, s.swing.t_end))
            r[m] = np.atleast_2d(st["r"])
            W[m] = np.atleast_2d(st["W"]) + s.W0
            Ek[m] = st["E_k"]
            Ep[m] = st["E_p"]
        return {"t": ts, "r": r, "W": W, "E_k": Ek, "E_p": Ep}

    def residual(self, st: dict) -> float:
        """|E_k + E_p − W − E₀| / E₀ of a state (``state`` or ``samples``)."""
        W = np.asarray(st["W"], float)
        res = np.asarray(st["E_k"]) + np.asarray(st["E_p"]) - (W.sum(axis=-1)) - self.E0
        return float(np.max(np.abs(res))) / self.E0

    def azimuth(self, t: float) -> float:
        """The ball's azimuth from the gate at the time t, in the sense of the motion, degrees in [0, 360)."""
        r = np.asarray(self.state(float(t))["r"], float)
        return math.degrees(math.atan2(float(r @ self.e_perp), float(r @ self.e0))) % 360.0

    # --- closed forms of this pendulum (the references) -------------------------------------------------------------------
    @cached_property
    def drag_free(self) -> O.Pendulum:
        return pendulum(self.kind, self.l, drag=False)

    def mark_time(self, mark: float) -> float:
        """The time (s) at which the ball first passes the mark (degrees from the gate, in the sense of the motion):
        within the first turn; 0° is the first return to the start's azimuth."""
        t1 = self.lap(1)
        m = float(mark) % 360.0
        if m == 0.0:
            return t1

        def f(t):
            return self.azimuth(t) - m
        a = 1e-6 * t1
        b = t1 * (1.0 - 1e-6)
        return float(optimize.brentq(f, a, b, xtol=1e-14 * t1, rtol=1e-15, maxiter=200))


class Gate:
    """The light gate of ``spiral`` (module docstring): a vertical beam through the ball centre's start position, from
    the paper (H below the pivot) up to the receiver at half the start's height h₀ below the pivot. For each pass of the
    start's azimuth (the k-th ``lap`` at t_k) ``passes_until`` tells whether the ball's sphere met the beam (the
    centre's least distance from the beam's segment below r_b, found within ±1/40 of a turn of t_k) and when it first
    did (the edge: the distance falls to r_b, by Brent's method on the run's state). Its timer measures the time between
    successive interruptions of the beam (whatever passes missed it in between) and keeps showing the last such period
    (``reading``); the ball starts in the beam, so its first period ends at the second interruption."""

    #: the receiver's height: this fraction of the start's height h₀ below the pivot
    RX = 0.5

    def __init__(self, spiral: Spiral):
        self.sp = spiral
        self.rb = 0.5 * DIAMETER
        self.xz = spiral.r0 * np.asarray(spiral.e0[:2], float)   # the beam's foot on the paper (x, z)
        h0 = math.sqrt(spiral.l ** 2 - spiral.r0 ** 2)
        self.y_lo, self.y_hi = -paper_depth(spiral.l), -self.RX * h0
        self.window = 0.25 * spiral.T_c                           # a quarter turn: the edge's search window
        self._passes: list[dict] = []

    def distance(self, t: float) -> float:
        """The ball centre's distance from the beam's segment at t (m)."""
        r = np.asarray(self.sp.state(float(t))["r"], float)
        y = min(max(float(r[2]), self.y_lo), self.y_hi)
        return math.sqrt((float(r[0]) - self.xz[0]) ** 2 + (float(r[1]) - self.xz[1]) ** 2 + (float(r[2]) - y) ** 2)

    def _pass(self, k: int, t_k: float) -> dict:
        lo, hi = t_k - self.window / 10.0, t_k + self.window / 10.0
        m = optimize.minimize_scalar(self.distance, bounds=(lo, hi), method="bounded",
                                     options={"xatol": 1e-10 * self.sp.T_c})
        t_min, d_min = float(m.x), float(m.fun)
        d_tk = self.distance(t_k)
        if d_tk < d_min:
            t_min, d_min = t_k, d_tk
        hit = d_min < self.rb
        edge = None
        if hit:
            edge = float(optimize.brentq(lambda x: self.distance(x) - self.rb, t_k - self.window, t_min,
                                         xtol=1e-13 * self.sp.T_c, rtol=1e-15, maxiter=200))
        return {"k": k, "t_lap": t_k, "hit": bool(hit), "t": edge if hit else t_k, "d_min": d_min}

    def passes_until(self, t: float) -> list[dict]:
        """The passes of the start's azimuth at or before t (k ≥ 1), each {k, t_lap, hit, t (the edge, or t_lap when
        missed), d_min, T (a hit's period since the interruption before, None for the first), turns (the passes it
        spans)}."""
        laps = self.sp.laps_until(t)
        while len(self._passes) < len(laps):
            k = len(self._passes) + 1
            p = self._pass(k, laps[k - 1])
            prev = next((q for q in reversed(self._passes) if q["hit"]), None)
            p["T"] = p["t"] - prev["t"] if (p["hit"] and prev is not None) else None
            p["turns"] = k - prev["k"] if (p["hit"] and prev is not None) else None
            self._passes.append(p)
        return self._passes[:len(laps)]

    def due(self, t: float) -> list[dict]:
        """The passes whose moment (the edge, or the lap when missed) is at or before t: an edge precedes its lap by up
        to r_b / v, so the passes are found a quarter turn ahead."""
        return [p for p in self.passes_until(t + self.window) if p["t"] <= t + 1e-12]

    def reading(self, t: float):
        """The timer's display at t: (the period between its last two interruptions, the pass that ended it), or (None,
        None) while the beam has been interrupted at most once."""
        hits = [p for p in self.due(t) if p["hit"] and p["T"] is not None]
        return (hits[-1]["T"], hits[-1]) if hits else (None, None)


class Cut:
    """The thread cut when the ball passes ``mark`` (degrees) during the first turn of ``spiral``; the ball then flies in
    the air (``core.mechanics.fly``) until its bottom touches the paper."""

    def __init__(self, spiral: Spiral, mark: float):
        self.sp = spiral
        self.mark = float(mark)
        self.t_cut = spiral.mark_time(mark)
        st = spiral.state(self.t_cut)
        self.r_cut = np.asarray(st["r"], float)
        self.v_cut = np.asarray(st["v"], float)
        b = spiral.p.bob
        self.body = Body(b.mass, b.diameter, spiral.kind)
        self.H = paper_depth(spiral.l)
        self.ground = -self.H + b.radius   # the centre's height when the ball touches the paper
        props = air_props()
        self.drag = DQ.CurveDrag.sphere(b.diameter, props)
        self.medium = air()
        self.flight = fly(self.body, self.r_cut, self.v_cut, forces=[self.drag], ground=self.ground,
                          medium=self.medium, g=G, rtol=FLY_RTOL)
        self.t_land = self.t_cut + self.flight.flight_time
        land = self.flight.landing
        self.r_land = np.asarray(land["r"], float)
        self.v_land = np.asarray(land["v"], float)

    def state(self, t: float) -> dict:
        """The flight's state at the world time t ≥ t_cut (after the landing the ball lies where it landed)."""
        tl = min(max(0.0, float(t) - self.t_cut), self.flight.t_end)
        r, v, _W = self.flight.state(tl)
        if float(t) - self.t_cut >= self.flight.t_end:
            v = np.zeros(3)
        return {"r": np.asarray(r, float), "v": np.asarray(v, float)}

    def samples(self, t_a: float, t_b: float) -> dict:
        """The positions at the sample times k/RATE in (t_a, t_b] that lie within the flight (t_cut, t_land]."""
        lo, hi = max(t_a, self.t_cut), min(t_b, self.t_land)
        k0 = int(math.floor(lo * RATE + 1e-9)) + 1
        k1 = int(math.floor(hi * RATE + 1e-9))
        if k1 < k0:
            return {"t": np.zeros(0), "r": np.zeros((0, 3))}
        ts = np.arange(k0, k1 + 1) / RATE
        r, _v, _W = self.flight.state(np.clip(ts - self.t_cut, 0.0, self.flight.t_end))
        return {"t": ts, "r": np.atleast_2d(r)}

    # --- what the run shows of the flight ---------------------------------------------------------------------------------
    @cached_property
    def results(self) -> dict:
        """The flight's measurements: the horizontal distance flown from the cut point (m), the landing's distance from
        the line of the velocity at the cut (m), the angle of the flight to the radius at the cut (degrees), the
        velocity's angle to the circle's tangent (degrees, + outwards), the fall (m) and the flight time (s)."""
        p0, p1 = self.r_cut[[0, 1]], self.r_land[[0, 1]]
        d = p1 - p0
        vh = self.v_cut[[0, 1]]
        u = vh / np.linalg.norm(vh)
        off = float(abs(d[0] * u[1] - d[1] * u[0]))
        radial = p0 / np.linalg.norm(p0)
        ang = math.degrees(math.acos(max(-1.0, min(1.0, float(d @ radial) / float(np.linalg.norm(d))))))
        tangent = np.array([-radial[1], radial[0]]) * math.copysign(1.0, float(radial[0] * vh[1] - radial[1] * vh[0]))
        vt = math.degrees(math.atan2(float(vh @ radial), float(vh @ tangent)))
        return {"flown": float(np.linalg.norm(d)), "off_line": off, "angle_radius": ang, "v_vs_tangent": vt,
                "fall": float(self.r_cut[2] - self.r_land[2]), "T": float(self.flight.flight_time),
                "speed": float(np.linalg.norm(self.v_cut))}

    @cached_property
    def second_method(self) -> dict:
        """The same flight by its equations in the velocity's angle (``drag_quadratic.angle_flight``), in the vertical
        plane of the velocity at the cut: the flight time and the horizontal distance."""
        vh = float(np.hypot(self.v_cut[0], self.v_cut[1]))
        th = math.atan2(float(self.v_cut[2]), vh)
        b = self.sp.p.bob
        props = air_props()
        res = DQ.angle_flight(float(np.linalg.norm(self.v_cut)), th, float(self.r_cut[2] - self.ground),
                              mass=b.mass, diameter=b.diameter, medium=props,
                              cd=lambda re, S: DQ.cd_standard(re), buoyancy=True,
                              added_mass=self.medium.added_mass, g=G, rtol=1e-13)
        return {"T": float(res["T"]), "L": float(res["L"])}


def history_over(swing, t_stop: float, n: int = 1200) -> dict:
    """Basset's history force's bound along ``swing`` up to ``t_stop`` (its own time; the engine's
    ``Swing.history_bound`` on a grid over the segment, cut at ``t_stop``: the integrals at a time use only the past,
    so the values up to t_stop are those of a run that ends there). Returns the bound's work, the drags' work up to then
    and the bound over the weight."""
    hb = swing.history_bound(n=n)
    t = hb["t"]
    k = int(np.searchsorted(t, t_stop, side="right"))
    v = swing.state(t[:k])["v"]
    W_bound = float(np.trapezoid(hb["B"][:k] * np.linalg.norm(v, axis=1), t[:k]))
    led = swing.ledger(float(t[k - 1]))
    drag = led["lost_bob_drag"] + led["lost_line_drag"]
    p = swing.p
    return {"W_bound": W_bound, "drag_lost": drag, "ratio": W_bound / drag if drag > 0 else float("inf"),
            "B_over_weight": float(np.max(hb["B"][:k])) / (p.bob.mass * p.g), "t": float(t[k - 1])}
