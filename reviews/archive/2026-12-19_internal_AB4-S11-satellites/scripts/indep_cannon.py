# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review R-S11 (AB4 E-SAT + W11): the cannon, the satellites and the world's stated numbers by independent methods.

Nothing of ``theories.approx.newton`` or of ``s11_satellites.engine.flight`` is used to compute; they are only called
to be compared. The constants are typed from their sources (IAU 2015 B3 nominal GM of the Earth, NASA's equatorial
radius, WGS 84's rotation rate, JPL's GM values and mean semi-major axes, NASA's periods) and compared with the
repository's.

Methods
  K  classical Kepler: a horizontal launch starts at an apsis; r = p/(1 + e cos f); the landing at r = R on the falling
     branch; the time by Kepler's equation in E (ellipse) or H (hyperbola) solved by Newton's method; the inertial
     longitude from the true anomaly unwrapped over whole turns; the ground longitude = inertial - omega t.
  I  a different integrator in a different frame: scipy's Radau (implicit, order 5) in the INERTIAL frame from the
     inertial state (ground velocity + omega z x r), event r = R falling; the landing turned into the ground frame by
     -omega t; the ground longitude unwrapped along the dense output.

Sections
  1  constants against the repository's
  2  generic launches (random latitude, azimuth, elevation, height, speed, rotation rate): newton.launch against I
  3  the world's horizontal shots (Explore's 144 points, Lab part 1's 20): newton/Flight against K (kind, landing arc,
     time, ground range, period, apsides, over-the-mountain time, far time), and the default play speeds
  4  the README's and captions' numbers (Watch, Explore, Lab parts 1-3, the GEO tower, the air estimate)
  5  edge cases (speed 0, exactly circular, exactly escape, below the surface, a pole launch, vertical shots)
  6  grazing landings: newton.launch and integrate_launch against classical Kepler in mpmath
  7  JPL's mean-element P column against NASA's periods through JPL's precession periods (the Moon's row included)

Usage (Docker, snapshot at /lf):  python indep_cannon.py [--n-random 200] [--seed 7]
"""
import argparse
import math
import sys

import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import brentq

# --- constants typed from the sources ---------------------------------------------------------------------------------
GM_E = 3.986004e14            # m^3/s^2, IAU 2015 Resolution B3 nominal terrestrial GM
R_EQ = 6378.137e3             # m, NASA Earth Fact Sheet «Equatorial radius (km) 6378.137»
R_MEAN = 6371.000e3           # m, «Volumetric mean radius (km) 6371.000»
OMEGA = 7.292115e-5           # rad/s, WGS 84
SID_DAY = 86164.09054         # s, JPL astrodynamic parameters «mean sidereal day»
GM_MOON = 4902.800e9          # m^3/s^2, JPL satellite physical parameters (DE440)
GM_JUP = 126686531.9e9        # m^3/s^2, JPL planet GM (JUP365)
R_JUP = 71492e3
MOON_A, MOON_E, MOON_T = 0.3844e9, 0.0549, 27.3217
GAL = {  # JPL mean a (m), e; JPL GM; NASA period (d)
    "Io": (421800e3, 0.004, 5959.91547e9, 1.769138),
    "Europa": (671100e3, 0.009, 3202.71210e9, 3.551181),
    "Ganymede": (1070400e3, 0.001, 9887.83275e9, 7.154553),
    "Callisto": (1882700e3, 0.007, 7179.28340e9, 16.689017),
}
J2_JUP = 14736e-6
MOUNT = 8848.0


def p(*a):
    print(*a)
    sys.stdout.flush()


# --- method I: inertial Radau ------------------------------------------------------------------------------------------
def frame_vectors(lat):
    """ECEF at longitude 0: position direction, east, north (from the derivatives of (cos lat cos lon, cos lat sin
    lon, sin lat))."""
    up = np.array([math.cos(lat), 0.0, math.sin(lat)])
    east = np.array([0.0, 1.0, 0.0])                  # d/dlon at lon 0, normalised
    north = np.array([-math.sin(lat), 0.0, math.cos(lat)])  # d/dlat
    return up, east, north


def inertial_state(h, v, lat_deg, az_deg, el_deg, R, omega):
    lat, az, el = (math.radians(x) for x in (lat_deg, az_deg, el_deg))
    up, east, north = frame_vectors(lat)
    r = (R + h) * up
    d = math.cos(el) * (math.cos(az) * north + math.sin(az) * east) + math.sin(el) * up
    vg = v * d
    vi = vg + np.cross([0.0, 0.0, omega], r)
    return r, vi


def method_I(h, v, lat_deg, az_deg, el_deg, R=R_EQ, gm=GM_E, omega=OMEGA, t_max=None, rtol=1e-12):
    r0, v0 = inertial_state(h, v, lat_deg, az_deg, el_deg, R, omega)

    def f(_t, y):
        rr = math.sqrt(y[0] ** 2 + y[1] ** 2 + y[2] ** 2)
        k = -gm / rr ** 3
        return [y[3], y[4], y[5], k * y[0], k * y[1], k * y[2]]

    def jac(_t, y):
        x = np.asarray(y[:3])
        rr = math.sqrt(x @ x)
        A = gm * (3.0 * np.outer(x, x) / rr ** 5 - np.eye(3) / rr ** 3)
        J = np.zeros((6, 6))
        J[:3, 3:] = np.eye(3)
        J[3:, :3] = A
        return J

    def hit(_t, y):
        return math.sqrt(y[0] ** 2 + y[1] ** 2 + y[2] ** 2) - R
    hit.terminal, hit.direction = True, -1
    if t_max is None:
        v2 = v0 @ v0
        rn = math.sqrt(r0 @ r0)
        alpha = 2 / rn - v2 / gm
        t_max = 1.05 * 2 * math.pi * math.sqrt(alpha ** -3 / gm) if alpha > 0 else 60 * rn / math.sqrt(v2)
    sol = solve_ivp(f, (0, t_max), np.concatenate([r0, v0]), method="Radau", jac=jac, rtol=rtol,
                    atol=[rtol * 1e3] * 3 + [rtol * 1e-3] * 3, dense_output=True, events=hit)
    if not sol.t_events[0].size:
        return {"landed": False, "sol": sol}
    t1 = float(sol.t_events[0][0])
    y1 = sol.y_events[0][0]
    c, s = math.cos(-omega * t1), math.sin(-omega * t1)
    Rz = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
    g = Rz @ y1[:3]
    vg = Rz @ (y1[3:] - np.cross([0, 0, omega], y1[:3]))
    tt = np.linspace(0, t1, 40001)
    Y = sol.sol(tt)
    lon = np.unwrap(np.arctan2(Y[1], Y[0]) - omega * tt)
    vr = (g @ vg) / R
    sp = math.sqrt(vg @ vg)
    return {"landed": True, "t": t1, "lat": math.degrees(math.asin(g[2] / R)), "lon": math.degrees(math.atan2(g[1], g[0])),
            "east": float(lon[-1] - lon[0]), "speed_g": sp,
            "angle_g": math.atan2(-vr, math.sqrt(max(sp * sp - vr * vr, 0.0))), "sol": sol}


# --- method K: classical Kepler from an apsis --------------------------------------------------------------------------
def kepler_E(M, e):
    E = M if e < 0.8 else math.pi * (1 if M >= 0 else -1)
    for _ in range(100):
        d = (E - e * math.sin(E) - M) / (1 - e * math.cos(E))
        E -= d
        if abs(d) < 1e-16 * max(1.0, abs(E)):
            break
    return E


def kepler_H(M, e):
    H = math.asinh(M / e)
    for _ in range(200):
        d = (e * math.sinh(H) - H - M) / (e * math.cosh(H) - 1)
        H -= d
        if abs(d) < 1e-16 * max(1.0, abs(H)):
            break
    return H


class Apsis:
    """A body at distance r0 moving horizontally at the inertial speed u (sign: + prograde about +z seen in the plane)."""

    def __init__(self, r0, u, gm):
        self.r0, self.u, self.gm = r0, abs(u), gm
        self.sense = 1.0 if u >= 0 else -1.0
        hh = r0 * self.u
        self.h = hh
        self.p = hh * hh / gm
        self.E = 0.5 * self.u ** 2 - gm / r0
        self.e = abs(self.p / r0 - 1.0)
        self.start_peri = self.u ** 2 >= gm / r0
        self.f0 = 0.0 if self.start_peri else math.pi
        self.rp = self.p / (1 + self.e)
        self.ra = self.p / (1 - self.e) if self.e < 1 else math.inf
        self.bound = self.E < 0
        if self.bound:
            self.a = -gm / (2 * self.E)
            self.n = math.sqrt(gm / self.a ** 3)
            self.T = 2 * math.pi / self.n
        else:
            self.a = gm / (2 * self.E)  # |a| of the hyperbola
            self.n = math.sqrt(gm / self.a ** 3)
            self.T = math.inf

    def M_of_f(self, f):
        e = self.e
        if self.bound:
            E = 2 * math.atan(math.sqrt((1 - e) / (1 + e)) * math.tan(f / 2)) if abs(f) != math.pi else math.pi
            return E - e * math.sin(E)
        H = 2 * math.atanh(math.sqrt((e - 1) / (e + 1)) * math.tan(f / 2))
        return e * math.sinh(H) - H

    def f_of_t(self, t):
        """The true anomaly from the periapsis, unwrapped (continuous in t), at time t from the start."""
        e = self.e
        M0 = self.M_of_f(self.f0) if self.f0 == 0 else math.pi
        M = M0 + self.n * t
        if self.bound:
            k = math.floor((M + math.pi) / (2 * math.pi))
            Mr = M - 2 * math.pi * k
            E = kepler_E(Mr, e)
            f = 2 * math.atan2(math.sqrt(1 + e) * math.sin(E / 2), math.sqrt(1 - e) * math.cos(E / 2))
            return f + 2 * math.pi * k
        H = kepler_H(M, e)
        return 2 * math.atan(math.sqrt((e + 1) / (e - 1)) * math.tanh(H / 2))

    def r_of_f(self, f):
        return self.p / (1 + self.e * math.cos(f))

    def landing(self, R):
        """(arc travelled, time) to r = R on the falling branch, or None. A horizontal start at r0 >= R lands only
        when it is the apoapsis (from a periapsis start the radius never falls below r0)."""
        if self.start_peri or self.rp >= R * (1 - 1e-12):
            return None
        if self.h == 0.0:   # a radial fall from rest: t = sqrt(r0^3/(2 GM)) (sqrt(x(1 - x)) + arccos sqrt x), x = R/r0
            x = R / self.r0
            return 0.0, math.sqrt(self.r0 ** 3 / (2 * self.gm)) * (math.sqrt(x * (1 - x)) + math.acos(math.sqrt(x)))
        c = (self.p / R - 1) / self.e
        f1 = 2 * math.pi - math.acos(max(-1.0, min(1.0, c)))   # falling branch after the apoapsis: f1 in (pi, 2 pi)
        arc = f1 - math.pi
        M1 = self.M_of_f(f1) + 2 * math.pi                     # M_of_f is in (-pi, 0) there
        return arc, (M1 - math.pi) / self.n

    def time_at_r(self, rt):
        """An escape from its periapsis: the time to reach rt."""
        f = math.acos((self.p / rt - 1) / self.e)
        return self.M_of_f(f) / self.n


def cannon_K(site, h, v_ground, R=R_EQ, gm=GM_E, omega=OMEGA):
    """The world's horizontal shot: (Apsis, ground sense) -- at the pole the frame speed is zero, at the equator +-."""
    r0 = R + h
    if site == "pole":
        u = v_ground
        wz = 0.0                    # the orbit plane contains the axis: no ground turning in the plane
    elif site == "east":
        u = v_ground + omega * r0
        wz = omega
    else:
        u = -v_ground + omega * r0  # + = eastward (prograde about +z)
        wz = omega
    return Apsis(r0, u, gm), wz


def over_mountain_K(ap, wz, span=1.6):
    """The first t > 0 at which the ball's ground longitude has gone round once (+-2 pi); None within span periods."""
    if wz == 0.0:
        return ap.T
    def g(t):
        lam = ap.sense * (ap.f_of_t(t) - ap.f0)
        return lam - wz * t
    T_end = span * ap.T
    ts = np.linspace(0, T_end, 8001)
    gs = np.array([g(t) for t in ts])
    for turn in (2 * math.pi, -2 * math.pi):
        pass
    for k in range(1, len(ts)):
        for turn in (2 * math.pi, -2 * math.pi):
            if (gs[k - 1] - turn) * (gs[k] - turn) <= 0 and gs[k] != gs[k - 1]:
                return brentq(lambda t: g(t) - turn, ts[k - 1], ts[k], xtol=1e-9, rtol=1e-15)
    return None


# --- sections --------------------------------------------------------------------------------------------------------
def section_constants():
    p("== 1 constants against the repository's")
    from lfphys.core import data as D
    from lfphys.core.constants import GM_EARTH
    from lfphys.core.mechanics.earth_frame import OMEGA_EARTH
    rows = [("GM_EARTH", GM_EARTH, GM_E), ("R_eq", D.EARTH_NASA["radius_equatorial"], R_EQ),
            ("OMEGA_EARTH", OMEGA_EARTH, OMEGA), ("sidereal day", D.JPL_ASTRO["mean_sidereal_day"], SID_DAY),
            ("GM Moon (JPL)", D.SATELLITE_GM_JPL["Moon"][0], GM_MOON), ("GM Jupiter", D.PLANET_GM_JPL["Jupiter"][0], GM_JUP)]
    for k, (a, e, gm, T) in GAL.items():
        rows += [(f"{k} a", D.MEAN_ELEMENTS_JPL[k]["a"], a), (f"{k} e", D.MEAN_ELEMENTS_JPL[k]["e"], e),
                 (f"{k} GM", D.SATELLITE_GM_JPL[k][0], gm), (f"{k} T_NASA", D.GALILEAN_NASA[k]["period_d"], T)]
    for name, repo, mine in rows:
        p(f"  {name:16s} repo {repo!r:>22}  typed {mine!r:>22}  {'ok' if repo == mine else 'DIFFERS'}")
    p(f"  2 pi/OMEGA = {2 * math.pi / OMEGA:.4f} s against JPL's mean sidereal day {SID_DAY} s: "
      f"{2 * math.pi / OMEGA - SID_DAY:+.4f} s")


def section_generic(n, seed):
    p(f"== 2 generic launches: newton.launch (conic, rotating frame change) against method I (Radau, inertial); {n} "
      "random cases + named ones")
    from lfphys.theories.approx import newton as N
    rng = np.random.default_rng(seed)
    cases = [(MOUNT, 7000.0, 0.0, 90.0, 0.0, OMEGA), (MOUNT, 7000.0, 0.0, 270.0, 0.0, OMEGA),
             (MOUNT, 6000.0, 35.0, 0.0, 10.0, OMEGA), (MOUNT, 6000.0, -35.0, 180.0, 10.0, OMEGA),
             (MOUNT, 4000.0, 89.9, 30.0, 20.0, OMEGA), (1000e3, 0.0, 45.0, 0.0, 0.0, OMEGA),
             (0.0, 3000.0, 0.0, 90.0, 90.0, OMEGA), (0.0, 8000.0, 60.0, 0.0, 5.0, 3e-4),
             (35786e3, 1000.0, 0.0, 270.0, 0.0, OMEGA), (400e3, 7000.0, 51.6, 45.0, -5.0, OMEGA)]
    while len(cases) < n + 10:
        cases.append((float(rng.choice([0.0, MOUNT, 400e3, 2000e3])), float(rng.uniform(0, 11000)),
                      float(rng.uniform(-89, 89)), float(rng.uniform(0, 360)), float(rng.uniform(-30, 89)),
                      float(rng.choice([0.0, OMEGA, 3e-4]))))
    worst = {"t": 0, "lat": 0, "lon": 0, "east": 0, "speed": 0, "angle": 0}
    n_land = n_cmp = n_kind_mismatch = n_refused = 0
    for (h, v, lat, az, el, w) in cases:
        try:
            o = N.launch(h, v, gm=GM_E, radius=R_EQ, latitude_deg=lat, azimuth_deg=az, elevation_deg=el, omega=w)
        except ValueError as ex:
            n_refused += 1
            continue
        if o["kind"] == "lands" and o["time"] > 30 * 86400:
            continue
        I = method_I(h, v, lat, az, el, omega=w, t_max=(1.02 * o["time"] if o["kind"] == "lands" else None))
        n_cmp += 1
        if (o["kind"] == "lands") != I["landed"]:
            n_kind_mismatch += 1
            p(f"  KIND MISMATCH h={h} v={v} lat={lat} az={az} el={el} w={w}: conic {o['kind']}, Radau landed={I['landed']}")
            continue
        if not I["landed"]:
            continue
        n_land += 1
        dl = abs(((o["landing_lon_deg"] - I["lon"]) + 180) % 360 - 180)
        d = {"t": abs(o["time"] / I["t"] - 1), "lat": abs(o["landing_lat_deg"] - I["lat"]),
             "lon": dl * math.cos(math.radians(I["lat"])), "east": abs(o["east_angle"] - I["east"]) * math.cos(math.radians(I["lat"])),
             "speed": abs(o["impact_speed_ground"] / I["speed_g"] - 1), "angle": abs(o["impact_angle_ground"] - I["angle_g"])}
        for k in ("t", "lat", "lon", "east", "speed", "angle"):
            if d[k] > worst[k]:
                worst[k] = d[k]
                worst[k + "_case"] = (h, round(v, 1), round(lat, 2), round(az, 1), round(el, 1), w)
    p(f"  compared {n_cmp} (refused by the engine {n_refused}), landed {n_land}, kind mismatches {n_kind_mismatch}")
    p(f"  worst: time rel {worst['t']:.2e}; landing lat {worst['lat']:.2e} deg; lon*cos(lat) {worst['lon']:.2e} deg; "
      f"east angle*cos(lat) {worst['east']:.2e} rad; impact speed rel {worst['speed']:.2e}; impact angle {worst['angle']:.2e} rad")
    for k in ("t", "lat", "lon", "east", "speed", "angle"):
        if k + "_case" in worst:
            p(f"    worst {k}: (h, v, lat, az, el, omega) = {worst[k + '_case']}")
    # the direction convention: north is north, east is east (an absolute check, not a comparison)
    o = N.launch(MOUNT, 5000.0, gm=GM_E, radius=R_EQ, latitude_deg=10.0, azimuth_deg=0.0, omega=0.0)
    o2 = N.launch(MOUNT, 5000.0, gm=GM_E, radius=R_EQ, latitude_deg=10.0, azimuth_deg=90.0, omega=0.0)
    p(f"  azimuth 0 from 10 deg N lands at lat {o['landing_lat_deg']:.4f} (north of 10: {o['landing_lat_deg'] > 10}); "
      f"azimuth 90 lands at lon {o2['landing_lon_deg']:+.4f} (east: {o2['landing_lon_deg'] > 0})")


def section_world():
    p("== 3 the world's horizontal shots against method K (classical Kepler from the apsis)")
    from s11_satellites import viz as VZ
    from s11_satellites.engine.flight import Flight
    worst = {}

    def upd(k, x, case):
        if not math.isfinite(x):
            return
        if x > worst.get(k, (0, None))[0]:
            worst[k] = (x, case)
    speeds_play = []
    rows = []
    for site in ("pole", "east", "west"):
        for hk in VZ.HEIGHTS:
            for vk in VZ.SPEEDS:
                F = Flight("cannon", site, 1e3 * hk, 1e3 * vk)
                ap, wz = cannon_K(site, 1e3 * hk, 1e3 * vk)
                case = (site, hk, vk)
                land = ap.landing(R_EQ)
                kindK = "lands" if land else ("orbit" if ap.bound else "escape")
                if kindK != F.kind:
                    p(f"  KIND MISMATCH {case}: Flight {F.kind}, K {kindK}")
                    continue
                if F.kind == "lands":
                    arc, t = land
                    upd("arc", abs(F.o["angle"] - arc), case)
                    upd("t_land", abs(F.t_land / t - 1), case)
                    # the ground range: the ground longitude change at the landing (equator) or the arc (pole)
                    lamg = ap.sense * arc - wz * t
                    gr = abs(math.atan2(math.sin(lamg), math.cos(lamg))) * R_EQ
                    upd("ground_range", abs(F.o["ground_range"] - gr), case)
                    t_end = t
                elif F.kind == "orbit":
                    upd("period", abs(F.period / ap.T - 1), case)
                    upd("r_peri", abs(F.o["r_peri"] - ap.rp), case)
                    upd("r_apo", abs(F.o["r_apo"] - ap.ra) / ap.ra, case)
                    to = over_mountain_K(ap, wz)
                    if (to is None) != (F.t_over is None):
                        p(f"  OVER-MOUNTAIN MISMATCH {case}: Flight {F.t_over}, K {to}")
                    elif to is not None:
                        upd("t_over", abs(F.t_over / to - 1), case)
                    t_end = max(ap.T, to) if to is not None else ap.T
                else:
                    rf = max(3 * R_EQ, 1.5 * ap.r0)
                    tf = ap.time_at_r(rf)
                    upd("t_far", abs(F.t_far / tf - 1), case)
                    upd("v_inf", abs(F.o["v_inf"] - math.sqrt(2 * ap.E)), case)
                    t_end = tf
                upd("t_end", abs(F.t_end / t_end - 1), case)
                speeds_play.append((F.t_end / VZ.PLAY_S, F.kind, case, F.t_end))
                rows.append((case, F.kind, F))
    for k, (x, case) in sorted(worst.items()):
        p(f"  worst {k:13s} {x:.2e}   at {case}")
    speeds_play.sort()
    p(f"  play speed (t_end / {VZ.PLAY_S} s): slowest x{speeds_play[0][0]:.2f} {speeds_play[0][1:3]} (t_end "
      f"{speeds_play[0][3]:.1f} s); fastest x{speeds_play[-1][0]:.0f} {speeds_play[-1][1:3]} (t_end "
      f"{speeds_play[-1][3] / 86400:.3f} d)")
    per = sorted(((F.period, case) for case, kind, F in rows if kind == "orbit"), key=lambda x: -x[0])[:3]
    p("  longest periods among the orbits: " + "; ".join(f"{T / 86400:.3f} d at {c}" for T, c in per))
    # the outcome table per site
    for site in ("pole", "east", "west"):
        seq = [(vk, F.kind[0]) for (s, hk, vk), kind, F in rows if s == site and hk == 8.848]
        p(f"  {site:5s} mountain: " + " ".join(f"{v:g}{k}" for v, k in seq))
    # Lab part 1's 20 points
    p("  Lab part 1 grid (mountain; pole, east; 7.9-9.7 km/s): Flight against K")
    wl = {}
    for site in ("pole", "east"):
        for vk in VZ._LAB_SPEEDS:
            F = Flight("cannon", site, MOUNT, 1e3 * vk)
            ap, wz = cannon_K(site, MOUNT, 1e3 * vk)
            to = over_mountain_K(ap, wz)
            for k, x in (("period", abs(F.period / ap.T - 1)), ("t_over", abs(F.t_over / to - 1)),
                         ("r_apo", abs(F.o["r_apo"] / ap.ra - 1))):
                wl[k] = max(wl.get(k, 0), x)
    p("   " + ", ".join(f"worst {k} {x:.1e}" for k, x in wl.items()))


def section_numbers():
    p("== 4 the README's and the captions' numbers by method K (no repository code)")
    vc = lambda r: math.sqrt(GM_E / r)
    r_m = R_EQ + MOUNT
    p("  Watch «cannon» (pole, 8.848 km):")
    for v in (4000.0, 7000.0, 7800.0, 7900.0, 9000.0, 11200.0):
        ap, _ = cannon_K("pole", MOUNT, v)
        land = ap.landing(R_EQ)
        if land:
            arc, t = land
            p(f"    {v / 1e3:5.1f} km/s: lands {arc * R_EQ / 1e3:.2f} km after {t:.2f} s (arc {math.degrees(arc):.4f} deg)")
        elif ap.bound:
            p(f"    {v / 1e3:5.1f} km/s: orbit, T {ap.T / 60:.3f} min, highest {(ap.ra - R_EQ) / 1e3:.3f} km, lowest "
              f"{(ap.rp - R_EQ) / 1e3:.3f} km; vc here {vc(r_m):.4f} m/s")
        else:
            p(f"    {v / 1e3:5.1f} km/s: escape, v_inf {math.sqrt(2 * ap.E):.2f} m/s; v_esc here {math.sqrt(2) * vc(r_m):.2f} m/s")
    p(f"  Equator: ground speed at the mountain top {OMEGA * r_m:.3f} m/s (sea level {OMEGA * R_EQ:.3f})")
    for site in ("east", "west"):
        ap, wz = cannon_K(site, MOUNT, 7600.0)
        land = ap.landing(R_EQ)
        s = f"    7.6 km/s {site}: inertial {ap.u / 1e3:.4f} km/s, "
        if land:
            arc, t = land
            lamg = ap.sense * arc - wz * t
            s += f"lands {abs(lamg) * R_EQ / 1e3:.2f} km (ground) after {t:.1f} s; inertial arc {arc * R_EQ / 1e3:.2f} km"
        else:
            s += f"{'orbit' if ap.bound else 'escape'} (perigee {(ap.rp - R_EQ) / 1e3:.2f} km)"
        p(s)
    hg = 35786e3
    ap, wz = cannon_K("east", hg, 0.0)
    a_sync = (GM_E / OMEGA ** 2) ** (1 / 3)
    a_sync_jpl = (GM_E * (SID_DAY / (2 * math.pi)) ** 2) ** (1 / 3)
    ts = np.linspace(0, ap.T, 20001)
    lam = np.array([ap.sense * (ap.f_of_t(t) - ap.f0) for t in ts]) - OMEGA * ts
    rr = np.array([ap.r_of_f(ap.f_of_t(t)) for t in ts])
    # the ball in the ground frame against the tower's top (0, R + h) -- in the equatorial plane
    gx, gy = rr * np.sin(lam), rr * np.cos(lam)
    dev = np.hypot(gx, gy - (R_EQ + hg))
    p(f"  GEO tower (east, 0 km/s): speed {ap.u:.2f} m/s, T {ap.T / 3600:.4f} h ({ap.T - SID_DAY:+.3f} s vs JPL day, "
      f"{ap.T - 2 * math.pi / OMEGA:+.3f} s vs 2pi/omega); synchronous radius {a_sync / 1e3:.3f} km by omega, "
      f"{a_sync_jpl / 1e3:.3f} km by JPL's day; tower top {(R_EQ + hg) / 1e3:.3f} km; max distance from the tower top "
      f"over one turn {dev.max() / 1e3:.3f} km; e {ap.e:.3e}")
    ap, _ = cannon_K("pole", hg, 0.0)
    x = R_EQ / (R_EQ + hg)
    tfall = math.sqrt((R_EQ + hg) ** 3 / (2 * GM_E)) * (math.sqrt(x * (1 - x)) + math.acos(math.sqrt(x)))
    p(f"  GEO tower at the pole, 0 km/s: radial fall {tfall / 3600:.3f} h")
    for site in ("pole", "east", "west"):
        c = vc(r_m) - (OMEGA * r_m if site == "east" else -OMEGA * r_m if site == "west" else 0)
        e = math.sqrt(2) * vc(r_m) - (OMEGA * r_m if site == "east" else -OMEGA * r_m if site == "west" else 0)
        p(f"  thresholds {site:5s}: circular {c / 1e3:.4f} km/s, escape {e / 1e3:.4f} km/s (relative to the ground)")
    # Lab part 1
    k0 = 4 * math.pi ** 2 * 1e18 / (GM_E * 3600)
    p(f"  Lab 1: 4 pi^2/GM = {k0:.4f} min^2/(10^3 km)^3")
    labv = [7.9, 8.1, 8.3, 8.5, 8.7, 8.9, 9.1, 9.3, 9.5, 9.7]

    def fit0(x, y):
        x, y = np.asarray(x), np.asarray(y)
        return float(x @ y / (x @ x))
    for site in ("pole", "east"):
        A3, T2, TM2, RF3, ratios = [], [], [], [], []
        for v in labv:
            ap, wz = cannon_K(site, MOUNT, 1e3 * v)
            to = over_mountain_K(ap, wz)
            a = (ap.rp + ap.ra) / 2 / 1e6
            A3.append(a ** 3)
            T2.append((ap.T / 60) ** 2)
            TM2.append((to / 60) ** 2)
            RF3.append((ap.ra / 1e6) ** 3)
            ratios.append((to / ap.T) ** 2 - 1)
        k_star, k_mtn, k_far = fit0(A3, T2), fit0(A3, TM2), fit0(RF3, T2)
        p(f"    {site}: star clock slope {k_star:.4f} ({k_star / k0 - 1:+.1e}); mountain clock {k_mtn:.4f} "
          f"({100 * (k_mtn / k0 - 1):+.2f} %, each T^2 {100 * min(ratios):+.2f} .. {100 * max(ratios):+.2f} %); "
          f"r_far^3 {k_far:.4f} ({100 * (k_far / k0 - 1):+.2f} %)")
    # Lab part 2
    kh = k0 / 3600
    p(f"  Lab 2: 4 pi^2/GM_E = {kh:.7f} h^2/(10^3 km)^3")
    for name, hgt in (("iss", 420e3), ("hubble", 530e3), ("geo", 35786e3)):
        r = R_EQ + hgt
        T = 2 * math.pi * math.sqrt(r ** 3 / GM_E)
        p(f"    {name}: T {T / 60:.3f} min = {T / 3600:.5f} h, v {vc(r) / 1e3:.4f} km/s")
    mu = GM_E + GM_MOON
    Tm = 2 * math.pi * math.sqrt(MOON_A ** 3 / mu) / 86400
    p(f"    Moon: T {Tm:.5f} d ({100 * (Tm / MOON_T - 1):+.4f} % vs NASA {MOON_T}); T with GM_E alone "
      f"{2 * math.pi * math.sqrt(MOON_A ** 3 / GM_E) / 86400:.5f} d; its point below the line by "
      f"{100 * (1 - GM_E / mu):.4f} %; GM_M/GM_E {100 * GM_MOON / GM_E:.4f} %")
    m = MOON_T / 365.256
    p(f"    Moon with the Sun's mean tidal term GM(1 - m^2/2): {Tm / math.sqrt(1 - m * m / 2):.5f} d "
      f"({100 * (Tm / math.sqrt(1 - m * m / 2) / MOON_T - 1):+.4f} %)")
    # Lab part 3
    A3, T2 = [], []
    for k, (a, e, gm, Tn) in GAL.items():
        T = 2 * math.pi * math.sqrt(a ** 3 / (GM_JUP + gm)) / 86400
        Tj2 = T / math.sqrt(1 + 1.5 * J2_JUP * (R_JUP / a) ** 2)
        da = 50e3 / a  # a printed to 100 km: +-50 km
        p(f"    {k:8s}: two-body T {T:.6f} d, NASA {Tn:.6f} d: T/T_NASA - 1 = {100 * (T / Tn - 1):+.4f} %; "
          f"with J2 to first order {100 * (Tj2 / Tn - 1):+.4f} %; a's rounding (+-50 km) = +-{150 * da:.4f} % in T; "
          f"own mass {1e6 * (math.sqrt(1 + gm / GM_JUP) - 1):.1f} ppm")
        A3.append((a / 1e9) ** 3)
        Td = round(T / 1e-4) * 1e-4
        T2.append(Td ** 2)
    k = fit0(A3, T2)
    gmfit = 4 * math.pi ** 2 * 1e27 / (k * 86400 ** 2)
    p(f"    Jupiter's GM from the slope (T read to 0.0001 d): {gmfit:.6e} ({gmfit / GM_JUP - 1:+.2e} of JPL's)")
    # the air estimate (design 3): the ground speed against the inertial speed
    rho, cd, m, rho_fe = 1.2041, 0.9, 10.0, 7870.0
    d = (6 * m / (math.pi * rho_fe)) ** (1 / 3)
    A = math.pi * d * d / 4
    kk = 0.5 * rho * cd * A / m
    for site, v in (("pole", 7900.0), ("east", 7000.0), ("west", 7000.0), ("east", 7600.0), ("west", 7600.0),
                    ("east", 0.0)):
        hgt = 35786e3 if v == 0.0 else MOUNT
        vin = v + (OMEGA * (R_EQ + hgt) if site == "east" else -OMEGA * (R_EQ + hgt) if site == "west" else 0.0)
        vin = abs(vin)
        p(f"  air: {site} {v / 1e3:g} km/s (h {hgt / 1e3:g} km): with the speed about the centre {vin:.1f} m/s -> "
          f"{kk * vin * vin / 9.80665:.0f} g, half in {1 / (kk * vin) if vin else math.inf:.3f} s; with the speed "
          f"through the air (the ground speed) {v:.1f} m/s -> {kk * v * v / 9.80665:.0f} g")


def section_edges():
    p("== 5 edge cases of newton.launch / conic_flight / integrate_launch")
    from lfphys.codes import code_of
    from lfphys.theories.approx import newton as N

    def run(label, fn, *a, **k):
        try:
            o = fn(*a, **k)
            if isinstance(o, dict) and "kind" in o:
                extra = f"kind {o['kind']}, e {o['e']:.3e}, peri_h {o['peri_height']:.3e} m"
                if o["time"] is not None:
                    extra += (f", time {o['time']:.6g} s, angle {o['angle']:.6g}, ground east angle "
                              f"{o['east_angle']:+.6g} rad")
            elif isinstance(o, dict) and "status" in o:
                extra = f"status {o['status']}" + (f", t {o['landing']['time']:.6g}" if o["landing"] else "")
            else:
                extra = repr(o)[:80]
            p(f"  {label}: {extra}")
        except Exception as ex:  # noqa: BLE001 - shown as it is
            p(f"  {label}: {type(ex).__name__} code={code_of(ex)} {str(ex)[:110]}")
    vc0 = math.sqrt(GM_E / R_EQ)
    ve = math.sqrt(2 * GM_E / (R_EQ + MOUNT))
    run("speed 0 from the ground, no rotation", N.launch, 0.0, 0.0, gm=GM_E, radius=R_EQ)
    run("speed 0 from the ground, Earth's rotation (east)", N.launch, 0.0, 0.0, gm=GM_E, radius=R_EQ, omega=OMEGA)
    run("exactly circular from the ground", N.launch, 0.0, vc0, gm=GM_E, radius=R_EQ)
    run("circular*(1-1e-15) from the ground", N.launch, 0.0, vc0 * (1 - 1e-15), gm=GM_E, radius=R_EQ)
    run("circular*(1-1e-13) from the ground", N.launch, 0.0, vc0 * (1 - 1e-13), gm=GM_E, radius=R_EQ)
    run("exactly escape, horizontal, mountain", N.launch, MOUNT, ve, gm=GM_E, radius=R_EQ)
    run("escape*(1-1e-12), horizontal, mountain", N.launch, MOUNT, ve * (1 - 1e-12), gm=GM_E, radius=R_EQ)
    run("exactly escape at 45 deg, mountain", N.launch, MOUNT, ve, gm=GM_E, radius=R_EQ, elevation_deg=45.0)
    run("escape*(1-1e-9) at 45 deg, mountain", N.launch, MOUNT, ve * (1 - 1e-9), gm=GM_E, radius=R_EQ, elevation_deg=45.0)
    run("escape*(1-1e-6) at 45 deg, mountain", N.launch, MOUNT, ve * (1 - 1e-6), gm=GM_E, radius=R_EQ, elevation_deg=45.0)
    run("below the surface by 1 mm", N.launch, -1e-3, 100.0, gm=GM_E, radius=R_EQ)
    run("vertical down from the mountain", N.launch, MOUNT, 100.0, gm=GM_E, radius=R_EQ, elevation_deg=-90.0)
    run("vertical up from the ground, rotating", N.launch, 0.0, 3000.0, gm=GM_E, radius=R_EQ, elevation_deg=90.0, omega=OMEGA)
    run("pole, azimuth 0 vs 180 (any direction is south)", N.launch, MOUNT, 7000.0, gm=GM_E, radius=R_EQ,
        latitude_deg=90.0, azimuth_deg=0.0, omega=OMEGA)
    run("pole, azimuth 180", N.launch, MOUNT, 7000.0, gm=GM_E, radius=R_EQ, latitude_deg=90.0, azimuth_deg=180.0, omega=OMEGA)
    run("integrate_launch exactly circular from the ground", N.integrate_launch, 0.0, vc0, gm=GM_E, radius=R_EQ)
    run("integrate_launch radius=0 (bad input?)", N.integrate_launch, MOUNT, 7000.0, gm=GM_E, radius=0.0)
    run("integrate_launch radius=nan", N.integrate_launch, MOUNT, 7000.0, gm=GM_E, radius=math.nan)
    run("integrate_launch omega=inf", N.integrate_launch, MOUNT, 7000.0, gm=GM_E, radius=R_EQ, omega=math.inf)
    run("integrate_launch n_out=2.7", N.integrate_launch, MOUNT, 7000.0, gm=GM_E, radius=R_EQ, n_out=2.7)
    run("conic_states r=0", N.conic_states, [0, 0, 0], [1, 0, 0], GM_E, [1.0])
    run("conic_flight lands at r slightly > R (h=1e-9 m, horizontal 1 km/s)", N.launch, 1e-9, 1000.0, gm=GM_E, radius=R_EQ)
    run("launch with 2-day flight at e~1 (escape*(1-1e-4), 60 deg)", N.launch, 0.0, math.sqrt(2 * GM_E / R_EQ) * (1 - 1e-4),
        gm=GM_E, radius=R_EQ, elevation_deg=60.0)


def section_grazing():
    p("== 6 grazing landings (a horizontal shot just below the circular speed from a low height): newton.launch and "
      "integrate_launch against classical Kepler in mpmath (40 digits)")
    import mpmath as mp
    from lfphys.theories.approx import newton as N
    mp.mp.dps = 40
    for h in (1.0, 10.0, 100.0, 1000.0):
        for d in (1e-3, 1e-4, 1e-5, 1e-6, 1e-7):
            v = (1 - d) * math.sqrt(GM_E / (R_EQ + h))
            o = N.launch(h, v, gm=GM_E, radius=R_EQ)
            if o["kind"] != "lands":
                p(f"  h {h:6.0f} m, v = (1 - {d:.0e}) v_c: {o['kind']}")
                continue
            GM, R, r0, u = mp.mpf(GM_E), mp.mpf(R_EQ), mp.mpf(R_EQ) + h, mp.mpf(v)
            pp = (r0 * u) ** 2 / GM
            e = 1 - pp / r0
            a = r0 / (1 + e)
            f1 = 2 * mp.pi - mp.acos((pp / R - 1) / e)
            E1 = 2 * mp.atan(mp.sqrt((1 - e) / (1 + e)) * mp.tan(f1 / 2)) + 2 * mp.pi
            t_ref = (E1 - e * mp.sin(E1) - mp.pi) / mp.sqrt(GM / a ** 3)
            arc_ref = f1 - mp.pi
            vr_ref = GM / (r0 * u) * e * mp.sin(f1)
            try:
                dd = N.integrate_launch(h, v, gm=GM_E, radius=R_EQ)
                t_dop = dd["landing"]["time"] if dd["landing"] else math.nan
            except ValueError as ex:
                t_dop = math.nan
            dt_c = float(o["time"] / t_ref - 1)
            dx_c = float(abs(o["angle"] - arc_ref)) * R_EQ
            p(f"  h {h:6.0f} m, v = (1 - {d:.0e}) v_c: t {float(t_ref):10.4f} s, impact v_r {float(vr_ref):.3e} m/s; "
              f"conic time rel {dt_c:+.1e}, landing point off {dx_c:.2e} m, v_r rel "
              f"{float(abs(o['impact_speed'] * math.sin(o['impact_angle']) / abs(vr_ref) - 1)):.1e}; DOP853 time rel "
              f"{float(t_dop / t_ref - 1):+.1e}")


def section_pcolumn():
    p("== 7 JPL's mean-element «P» column (the page: «P | sidereal period») against NASA's periods; values typed from "
      "the pages")
    yr = 365.25
    rows = {  # P_JPL d, Papsis yr, Pnode yr, P_NASA d, signs (omega, node) as E-SAT reads them
        "Io": (1.762732, 1.333, 0.000, 1.769138, (-1, -1)), "Europa": (3.525463, 1.394, 30.202, 3.551181, (-1, -1)),
        "Ganymede": (7.155588, 68.301, 137.812, 7.154553, (1, -1)),
        "Callisto": (16.690440, 277.921, 577.264, 16.689017, (1, -1)),
        "Moon": (27.322, 5.997, 18.600, 27.3217, (1, -1)),
    }
    for k, (P, Pa, Pn, Pnasa, (sw, sn)) in rows.items():
        diff = 1 / P - 1 / Pnasa
        rate = sw / (Pa * yr) + (sn / (Pn * yr) if Pn else 0.0)   # d(varpi)/dt in turns per day
        anom = 1 / (1 / Pnasa - rate)
        p(f"  {k:8s}: 1/P_JPL - 1/P_NASA {diff:+.4e}/d; -(rate of varpi) {-rate:+.4e}/d (ratio {diff / -rate if rate else math.nan:.5f}); "
          f"P_JPL/P_NASA - 1 {100 * (P / Pnasa - 1):+.4f} %; the anomalistic period from NASA's and JPL's precession "
          f"{anom:.6f} d")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--n-random", type=int, default=200, help="random generic launches in section 2 (default 200)")
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--sections", default="1234567", help="which sections to run (default all: 1234567)")
    a = ap.parse_args()
    if "1" in a.sections:
        section_constants()
    if "2" in a.sections:
        section_generic(a.n_random, a.seed)
    if "3" in a.sections:
        section_world()
    if "4" in a.sections:
        section_numbers()
    if "5" in a.sections:
        section_edges()
    if "6" in a.sections:
        section_grazing()
    if "7" in a.sections:
        section_pcolumn()


if __name__ == "__main__":
    main()
