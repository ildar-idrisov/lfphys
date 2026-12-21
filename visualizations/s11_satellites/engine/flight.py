# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The bench of ``s11_satellites`` (AB4 design ``lfphys/sources/explore_AB4_2026-12-19_design.md`` §2.4; step W11):
one flight per set-up, computed by the engine's Kepler orbits, and what the bench's scales and clocks show.

**Newton's cannon.** A spherical Earth of the engine's GM (``core.constants.GM_EARTH``, IAU 2015 B3) and NASA's
equatorial radius 6378.137 km, turning at the WGS 84 rate (``core.mechanics.earth_frame.OMEGA_EARTH``); no air. A cannon
on a mountain (or a tower) of the set-up's height fires horizontally with the set-up's speed relative to the ground,
at one of three sites: the North Pole (the ground there does not move: the speed relative to the ground is the speed
about the Earth's centre), or the equator toward the east or toward the west (the ground there moves 465 m/s eastward
at the mountain's top). The flight is ``theories.approx.newton.launch``: the ground velocity plus Ω×r exactly, and
the closed-form conic (where it lands, or its orbit, or its escape); its path ``conic_states``, its view from the
turning ground ``ground_frame``; the second method ``integrate_launch`` (DOP853 in the turning frame with the Coriolis
and centrifugal forces) checks the landing, the return after one period, or the escaping ball's distance.

**Real satellites.** Circular orbits at 420 km (an ISS-like orbit), 530 km (a Hubble-like one) and 35 786 km (the
geostationary height) about the same Earth, the Moon (NASA's semi-major axis and eccentricity, the Earth's and the
Moon's GM together: the two-body period), and Jupiter's four Galilean moons (JPL's mean semi-major axes and
eccentricities, JPL's GM of Jupiter and of each moon). Each starts at its nearest point; its period is the engine's
conic, checked by the planar DOP853 (``integrate_body``) after one period.

**The drawing's plane.** Every flight here is planar: the plane through the centre, the start and the start's velocity
(about the Earth's centre). The run sends positions in that plane: Y up through the start, X along the start's
horizontal direction (the cannon's line of fire), so the ball always leaves the top toward the right; an equatorial
shot eastward is then seen from the south, westward from the north, and the Earth turns accordingly (the run sends the
mountain's angle and the ground's marks' angle). The path is sampled where it bends (at most 1.5° about the centre or 2 %
of the distance between samples), not uniformly in time, so that a quick passage of the nearest point keeps its shape.
"""

from __future__ import annotations

import math

import numpy as np
from scipy.optimize import brentq

from lfphys.core import data as D
from lfphys.core.constants import GM_EARTH
from lfphys.core.mechanics.earth_frame import OMEGA_EARTH
from lfphys.i18n import T
from lfphys.theories.approx import newton as N
from lfphys.theories.models import drag_quadratic as DQ

R_EARTH = D.EARTH_NASA["radius_equatorial"]   # m, the sphere of the bench (NASA's equatorial radius)
R_MEAN = D.EARTH_NASA["radius_mean"]          # m, NASA's volumetric mean radius (Lab: «7.9 km/s» to which radius)
MOUNTAIN = 8848.0                             # m, the cannon's mountain (the design's 8.848 km)
SIDEREAL_DAY = D.JPL_ASTRO["mean_sidereal_day"]  # s, JPL's mean sidereal day (the geostationary check)
OMEGA_JUPITER = 2.0 * math.pi / (D.JUPITER_NASA["sidereal_rotation_h"] * 3600.0)  # rad/s (NASA's System III period)

BODIES = {
    "earth": {"gm": GM_EARTH, "radius": R_EARTH, "omega": OMEGA_EARTH, "label": T("the Earth")},
    "jupiter": {"gm": D.PLANET_GM_JPL["Jupiter"][0], "radius": D.JUPITER_NASA["radius_equatorial"],
                "omega": OMEGA_JUPITER, "label": T("Jupiter")},
}

#: the cannon's sites: the launch point's latitude and the azimuth of its line of fire (clockwise from north)
SITES = {"pole": {"latitude_deg": 90.0, "azimuth_deg": 180.0},
         "east": {"latitude_deg": 0.0, "azimuth_deg": 90.0},
         "west": {"latitude_deg": 0.0, "azimuth_deg": 270.0}}

#: real satellites: circular orbits at a height above the equatorial radius, or (a, e) and the body's own GM
SATELLITES = {
    "iss": {"body": "earth", "height": 420e3},
    "hubble": {"body": "earth", "height": 530e3},
    "geo": {"body": "earth", "height": 35786e3},
    "moon": {"body": "earth", "a": D.MOON_NASA["semi_major_axis"], "e": D.MOON_NASA["eccentricity"],
             "gm": D.SATELLITE_GM_JPL["Moon"][0], "published_d": D.MOON_NASA["revolution_period_d"]},
    **{m.lower(): {"body": "jupiter", "a": D.MEAN_ELEMENTS_JPL[m]["a"], "e": D.MEAN_ELEMENTS_JPL[m]["e"],
                   "gm": D.SATELLITE_GM_JPL[m][0], "published_d": D.GALILEAN_NASA[m]["period_d"], "name": m}
       for m in D.GALILEAN},
}

PLAY_S = 8.0          # played seconds of a flight at the world's own speed (its story: to the landing, a turn, far)
MAX_SAMPLES = 2400    # the path's samples at most (a long escape or a narrow ellipse)
FAR = 3.0             # an escaping ball is followed to FAR body radii (or 1.5 × its start's distance, if farther)
OVER_SPAN = 1.6       # «over the mountain again» is looked for within this many periods
AIR_CD = 0.9          # an *estimate*: the drag coefficient of a sphere at hypersonic speed (not read; design §2.4 (3))
IRON_RHO = 7870.0     # kg/m³, an assumption: iron's density for the 10 kg cannonball of the estimate
BALL_KG = 10.0        # kg, the estimate's cannonball
#: the second method's resolution at a perigee on the ground (a grazing orbit: a launch from the ground at or above the
#: circular speed): its integration stops only this fraction of R below the surface. DOP853 at rtol 1e-12 dips at most
#: 1.9e-11 of R below the surface over a turn (measured from the ground at the three sites, 7.4-11 km/s, e up to 0.94;
#: review R-a S11-3), so the event at R itself ended such orbits by the integration's error alone
SURFACE_RES = 1e-9
#: Jupiter's moons' semi-major axes are printed to 100 km on both pages (NASA 421.8·10³ km, JPL 421800. km): T ∝ a^1.5
#: moves the computed period by ±1.5 × 50 km / a from that rounding alone
A_PRINTED = 100e3


def _unit(x):
    x = np.asarray(x, dtype=float)
    return x / math.sqrt(float(x @ x))


def _rot_z(angle, x):
    """Turn the 3-vectors x (…, 3) by ``angle`` (rad, broadcast over the leading axis) about +z."""
    c, s = np.cos(angle), np.sin(angle)
    x = np.asarray(x, dtype=float)
    return np.stack([c * x[..., 0] - s * x[..., 1], s * x[..., 0] + c * x[..., 1], x[..., 2]], axis=-1)


class Flight:
    """One flight of the bench: the start, the conic, the events with their times, the path's samples in the drawing's
    plane, and the state at any time. Units: SI inside; the drawing's coordinates in km."""

    def __init__(self, what: str, site: str = "pole", height: float = MOUNTAIN, speed: float = 0.0):
        self.what = what
        self.cannon = what == "cannon"
        if self.cannon:
            body = BODIES["earth"]
            self.site = site
            kw = SITES[site]
            o = N.launch(float(height), float(speed), gm=body["gm"], radius=body["radius"], omega=body["omega"], **kw)
            st = o["launch"]
            self.r0, self.v0 = np.asarray(st["r"], float), np.asarray(st["v"], float)
            a = math.radians(kw["azimuth_deg"])
            ex = _unit(math.sin(a) * np.asarray(st["east"]) + math.cos(a) * np.asarray(st["north"]))
            self.ey = np.asarray(st["up"], float)
            self.ex = ex
            self.mu = body["gm"]
            self.height = float(height)
            self.speed = float(speed)
            self.launch = st
            self.omega = body["omega"]
            self.sat = None
        else:
            sat = SATELLITES[what]
            body = BODIES[sat["body"]]
            self.site = None
            self.sat = sat
            self.mu = body["gm"] + sat.get("gm", 0.0)
            if "height" in sat:
                rp, e = body["radius"] + sat["height"], 0.0
            else:
                rp, e = sat["a"] * (1.0 - sat["e"]), sat["e"]
            vp = math.sqrt(self.mu * (1.0 + e) / rp)  # vis-viva at the nearest point
            self.r0, self.v0 = np.array([0.0, rp, 0.0]), np.array([vp, 0.0, 0.0])
            self.ex, self.ey = np.array([1.0, 0.0, 0.0]), np.array([0.0, 1.0, 0.0])
            self.height = rp - body["radius"]
            self.speed = vp
            self.launch = None
            self.omega = body["omega"]
            o = N.conic_flight(self.r0, self.v0, self.mu, body["radius"], omega=0.0)
        self.body_key = "earth" if self.cannon else self.sat["body"]
        self.body = body
        self.R = body["radius"]
        self.o = o
        self.kind = o["kind"]
        self.ez = np.cross(self.ex, self.ey)
        # the ground's sense in the drawing: the site's own eastward direction (z × r̂₀) along the line of fire, +1 east,
        # −1 west, 0 at the pole; the drawing's plane is the equator's there, so the site turns within it
        self.site_sense = float(np.cross([0.0, 0.0, 1.0], self.r0 / math.sqrt(float(self.r0 @ self.r0))) @ self.ex) \
            if self.cannon else 0.0
        self.rn0 = math.sqrt(float(self.r0 @ self.r0))
        self.vn0 = math.sqrt(float(self.v0 @ self.v0))
        self.vc0 = N.circular_speed(self.rn0, self.mu)
        # the start is an apsis (a horizontal launch; a satellite at its nearest point): the nearest when the speed is at
        # least the circular one there, else the farthest (a ball that lands starts at the highest point of its conic)
        self.start_is_near = self.vn0 >= self.vc0
        self.period = o["period"] if self.kind == "orbit" else None
        self.t_land = o["time"] if self.kind == "lands" else None
        self.t_far, self.r_far = None, None
        if self.kind == "escape":
            self.r_far = max(FAR * self.R, 1.5 * self.rn0)
            self.t_far = self._time_at_radius(self.r_far)
        self.t_over = self._time_over_site() if (self.cannon and self.kind == "orbit") else None
        # the apsis that is not the start: half a period later on an ellipse launched at an apsis
        self.t_other_apsis = 0.5 * self.period if self.kind == "orbit" else None
        ends = {"lands": self.t_land, "escape": self.t_far}
        if self.kind == "orbit":
            self.t_end = max(self.period, self.t_over) if self.t_over is not None else self.period
        else:
            self.t_end = ends[self.kind]
        self.t_story = {"lands": self.t_land, "escape": self.t_far, "orbit": self.period}[self.kind]
        self._sample()

    # --- the conic's states -----------------------------------------------------------------------------------------
    def states(self, t):
        """Inertial positions and velocities (n, 3) at the times t (in flight; ``conic_states``)."""
        return N.conic_states(self.r0, self.v0, self.mu, np.atleast_1d(np.asarray(t, float)))

    def plane(self, P):
        """Positions (n, 3) in the drawing's plane, km: (X, Y)."""
        P = np.atleast_2d(P)
        return np.stack([P @ self.ex, P @ self.ey], axis=-1) / 1e3

    def site_angle(self, t):
        """The angle of the mountain (the ground under the start) in the drawing, from +Y toward +X (rad), unwrapped:
        the site turns with the ground at ω about the axis, which at the equator lies across the drawing (the site
        moves along the drawn circle, toward +X when the line of fire is east, toward −X when it is west); at the pole
        it stays (it is on the axis)."""
        if not self.cannon:
            return 0.0
        return self.site_sense * self.omega * float(t)

    def spin_angle(self, t):
        """The angle the central body has turned by in the drawing (rad, from +Y toward +X), for its marks: the
        equator's view of the cannon turns with the site; the pole's axis lies in the drawing (None: nothing turns in
        it); a satellite's body turns the way the satellite goes (all of them orbit prograde)."""
        if self.cannon:
            return None if self.site == "pole" else self.site_angle(t)
        return self.omega * float(t)

    def _time_at_radius(self, r_target):
        """The time an escaping ball (from its nearest point, moving out) reaches the distance r_target."""
        def g(t):
            P, _ = self.states(t)
            return math.sqrt(float(P[0] @ P[0])) - r_target
        hi = max(1.0, (r_target - self.rn0) / max(self.vn0, 1.0))
        while g(hi) < 0.0:
            hi *= 2.0
        return float(brentq(g, 0.0, hi, xtol=1e-9 * hi, rtol=1e-14))

    def ground_angle(self, t):
        """The ball's angle about the axis from the site, in the drawing, in the turning ground's frame (unwrapped by
        the caller): the ball's angle minus the site's."""
        P, _ = self.states(t)
        X, Y = self.plane(P).T
        return np.arctan2(X, Y)

    def _time_over_site(self):
        """When the ball is first over the mountain again (an orbit): at the pole after one period (the pole is on the
        axis, so the start's point and the mountain are one); at the equator when the ball's angle about the axis,
        seen from the turning ground, has gone round once (2π) in either sense, within ``OVER_SPAN`` periods; None
        when it does not (the ground keeps pace with the ball)."""
        if self.site == "pole":
            return self.period
        T_end = OVER_SPAN * self.period
        ts = np.linspace(0.0, T_end, 4001)
        P, _ = self.states(ts)
        X, Y = self.plane(P).T
        ball = np.unwrap(np.arctan2(X, Y))
        site = self.site_sense * self.omega * ts
        g = ball - site
        for k in range(1, len(ts)):
            for turn in (2.0 * math.pi, -2.0 * math.pi):
                if (g[k - 1] - turn) * (g[k] - turn) <= 0.0 and g[k] != g[k - 1]:
                    a, b = ts[k - 1], ts[k]
                    base = ball[k - 1] - float(np.arctan2(X[k - 1], Y[k - 1]))  # the unwrapping's offset at a

                    def f(t):
                        P1, _ = self.states(t)
                        x1, y1 = self.plane(P1)[0]
                        ang = math.atan2(x1, y1) + base
                        ang += 2.0 * math.pi * round((ball[k - 1] - ang) / (2.0 * math.pi))
                        return ang - self.site_angle(t) - turn
                    return float(brentq(f, a, b, xtol=1e-9 * self.period, rtol=1e-14))
        return None

    # --- the path's samples -----------------------------------------------------------------------------------------
    def _sample(self):
        """Times where the path bends (at most 1.5° about the centre and 2 % in distance between neighbours), from 0 to
        the sampled end: the landing, one period, or 1.3 × the time to the far distance."""
        if self.kind == "lands":
            t1 = self.t_land
        elif self.kind == "orbit":
            t1 = self.period
        else:
            t1 = 1.3 * self.t_far
        ts = np.linspace(0.0, t1, 129)
        P, V = self.states(ts)
        for _ in range(12):
            XY = self.plane(P)
            r = np.hypot(XY[:, 0], XY[:, 1])
            ang = np.unwrap(np.arctan2(XY[:, 0], XY[:, 1]))
            chord = np.hypot(np.diff(XY[:, 0]), np.diff(XY[:, 1]))
            need = (np.abs(np.diff(ang)) > math.radians(1.5)) | (np.abs(np.diff(r)) > 0.02 * r[:-1]) | \
                (chord > 0.03 * r[:-1])
            if not need.any() or len(ts) >= MAX_SAMPLES:
                break
            mids = 0.5 * (ts[:-1][need] + ts[1:][need])
            Pm, Vm = self.states(mids)
            ts = np.concatenate([ts, mids])
            order = np.argsort(ts, kind="stable")
            ts, P, V = ts[order], np.concatenate([P, Pm])[order], np.concatenate([V, Vm])[order]
        self.ts, self.P, self.V = ts, P, V
        self.XY = self.plane(P)
        if self.cannon and self.site != "pole":
            G = N.ground_frame(P, ts, self.omega)
            self.GXY = self.plane(G)
        else:
            self.GXY = None

    def n_until(self, t):
        return int(np.searchsorted(self.ts, t, side="right"))

    def rows(self, i0, i1):
        """The samples [i0, i1) as rows (t s, X km, Y km[, ground X, ground Y km]), float64."""
        cols = [self.ts[i0:i1], self.XY[i0:i1, 0], self.XY[i0:i1, 1]]
        if self.GXY is not None:
            cols += [self.GXY[i0:i1, 0], self.GXY[i0:i1, 1]]
        return np.ascontiguousarray(np.stack(cols, axis=-1))

    # --- the state at a time ----------------------------------------------------------------------------------------
    def landed(self, t):
        return self.t_land is not None and t >= self.t_land

    def at(self, t):
        """The ball's inertial position and velocity at t: in flight the conic's; after a landing at rest on the turning
        ground where it fell (its inertial velocity Ω×r)."""
        if self.landed(t):
            P1, _ = self.states(self.t_land)
            g = _rot_z(-self.omega * self.t_land, P1[0])   # the landing point in the ground frame
            p = _rot_z(self.omega * float(t), g)
            v = np.array([-self.omega * p[1], self.omega * p[0], 0.0])
            return p, v
        P, V = self.states(t)
        return P[0], V[0]

    # --- the box the drawing frames -----------------------------------------------------------------------------------
    def box(self):
        """The drawing's box (km): the path's samples, the start and, for an orbit or an escape, the whole body (a
        short shot frames only its piece of the ground), padded by 8 % of its larger side."""
        X, Y = self.XY[:, 0], self.XY[:, 1]
        if self.kind == "escape":  # to the far distance (the samples go on beyond it)
            keep = self.ts <= self.t_far + 1e-9
            X, Y = X[keep], Y[keep]
        x0, x1, y0, y1 = float(X.min()), float(X.max()), float(Y.min()), float(Y.max())
        Rk = self.R / 1e3
        if self.kind != "lands":
            x0, x1, y0, y1 = min(x0, -Rk), max(x1, Rk), min(y0, -Rk), max(y1, Rk)
        else:  # the ground under a short shot: down to the chord between its ends, at least the mountain's height
            y0 = min(y0, Rk * math.cos(max(abs(math.atan2(x, y)) for x, y in self.XY[[0, -1]])) - 1e-3 * Rk)
        span = max(x1 - x0, y1 - y0)
        pad = 0.08 * span
        return [[x0 - pad, y0 - pad], [x1 + pad, y1 + pad]]

    # --- the estimate of the air (design §2.4 (3); stated, not part of the flight) ----------------------------------------
    def air_estimate(self):
        """A 10 kg iron ball at the set-up's speed through the air, at sea level (the engine's dry air at 20 °C and
        101 325 Pa, ``core.data:air``). The air near the ground turns with the ground, so the speed through it is the
        cannon's speed relative to the ground (``self.speed``), not the speed about the Earth's centre (review R-a
        S11-1: the ball let go from the geostationary tower, at rest relative to the ground and the air, was shown
        decelerating at 741 g) [error in earlier]. The drag is the engine's quadratic law
        (``theories.models.drag_quadratic``: ``QuadraticDrag`` of the ball, its rate k = ρC_dA/(2m) and ``coast``, the
        drag alone: the deceleration k v² and the time to half the speed 1/(k v)) with C_d 0.9 assumed for a sphere at
        such speeds, beyond the module's stated range (a subsonic sphere): an *estimate* (C_d not read; no shock
        heating, no ablation). At rest relative to the air the drag is zero; the terminal speed √(g/k) says what the
        air would let a dropped ball reach."""
        air = D.fluid_properties("air", 20.0, D.P_ATM)
        d = (6.0 * BALL_KG / (math.pi * IRON_RHO)) ** (1.0 / 3.0)
        drag = DQ.QuadraticDrag.sphere(d, medium=air, cd=AIR_CD)
        v = self.speed if self.cannon else 0.0
        c = DQ.coast(0.0, v, drag.k(BALL_KG))
        return {"d": d, "rho": air["rho"], "v_air": v, "decel": float(c["decel"]), "t_half": c["t_half"],
                "v_terminal": drag.terminal_speed(BALL_KG)}

    # --- the second method --------------------------------------------------------------------------------------------
    def second_method(self):
        """DOP853 against the conic: for the cannon ``integrate_launch`` in the turning frame (the landing's time and
        point, with the radial and the horizontal speed at the ground that condition them; the start again after one
        period; the distance at the far moment), for a satellite the planar ``integrate_body`` after one period.
        An orbit or an escape is integrated to a stopping radius ``SURFACE_RES`` of R below the ground, so that a
        perigee on the ground (a grazing orbit) is not ended by the integration's own error. Returns a dict of the
        comparisons."""
        if self.cannon:
            kw = SITES[self.site]
            common = dict(gm=self.mu, radius=self.R, omega=self.omega, **kw)
            if self.kind == "lands":
                it = N.integrate_launch(self.height, self.speed, n_out=2, **common)
                ld = it["landing"]
                if ld is None:
                    return {"kind": "lands", "time": None}
                lg = np.asarray(ld["position"], float)
                Pl, _ = self.states(self.t_land)
                gl = _rot_z(-self.omega * self.t_land, Pl[0])
                ang = math.atan2(math.sqrt(float(np.cross(lg, gl) @ np.cross(lg, gl))), float(lg @ gl))
                o = self.o
                v_r = abs(float(np.asarray(o["velocity"]) @ np.asarray(o["landing"]))) / self.R  # Ω×r is horizontal
                v_t = math.sqrt(max(o["impact_speed_ground"] ** 2 - v_r * v_r, 0.0))
                return {"kind": "lands", "time": ld["time"], "ref_time": self.t_land, "angle_deg": math.degrees(ang),
                        "v_r": v_r, "v_t": v_t}
            t1 = self.period if self.kind == "orbit" else self.t_far
            it = N.integrate_launch(self.height, self.speed, t_end=t1, n_out=2,
                                    stop_radius=self.R * (1.0 - SURFACE_RES), **common)
            p = np.asarray(it["inertial"][-1], float)
            ref = self.r0 if self.kind == "orbit" else self.states(t1)[0][0]
            return {"kind": self.kind, "t": t1, "miss": math.sqrt(float((p - ref) @ (p - ref))), "r": math.sqrt(float(ref @ ref)),
                    "landed": it["status"] == "landed"}
        it = N.integrate_body(self.r0[:2], self.v0[:2], self.mu, self.period, n_out=2)
        p = np.array([it["x"][-1], it["y"][-1]])
        d = p - self.r0[:2]
        return {"kind": "orbit", "t": self.period, "miss": math.sqrt(float(d @ d)), "r": self.rn0, "landed": False}

    # --- along the drawn path -----------------------------------------------------------------------------------------
    def invariants(self):
        """The largest change of the energy (relative to GM/r₀) and of the angular momentum (relative to its start)
        over the drawn path's samples, and the largest distance from the drawing's plane (relative to the distance)."""
        P, V = self.P, self.V
        r = np.sqrt(np.einsum("ij,ij->i", P, P))
        E = 0.5 * np.einsum("ij,ij->i", V, V) - self.mu / r
        H = np.cross(P, V)
        h0 = H[0]
        hn = math.sqrt(float(h0 @ h0))
        dh = np.sqrt(np.einsum("ij,ij->i", H - h0, H - h0))
        out = float(np.max(np.abs(P @ self.ez) / r))
        return {"energy": float(np.max(np.abs(E - E[0]))) / (self.mu / self.rn0),
                "momentum": float(np.max(dh)) / hn if hn > 0 else 0.0, "plane": out}
