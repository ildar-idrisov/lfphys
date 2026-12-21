# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Newton's cannon and Kepler's third law (AB4 step E-SAT; design ``lfphys/sources/explore_AB4_2026-12-19_design.md``
§2.1, §2.4): ``theories.approx.newton``'s launch from a spherical, rotating body by the exact conic against DOP853 in
the rotating frame (the second method, which does not use the change of frame), against Kepler's equation, the radial
free fall and the planar ``integrate_body``; grazing landings against Kepler's equation in extended precision; the
launch geometry against a basis built here; the design's numbers of (K) reproduced; the Earth's, the Moon's and
Jupiter's values of ``core.data`` as printed on NASA's and JPL's pages, every value of each dictionary; Kepler's third
law on the Moon and the Galilean moons with their own masses and Jupiter's J2; the refusals' codes. Review R-a (AB4-S11)
added the grazing, geometry, stopping-radius and J2 tests and the whole dictionaries (S11-2, S11-3, S11-5, S11-6,
S11-13)."""

import math

import numpy as np
import pytest

from lfphys.codes import code_of
from lfphys.core import data as D
from lfphys.core.constants import DAY, GM_EARTH
from lfphys.core.mechanics.earth_frame import OMEGA_EARTH
from lfphys.i18n import is_t
from lfphys.theories.approx import newton as N

RE = D.EARTH_NASA["radius_equatorial"]  # 6378.137 km, = WGS 84's a
MOUNT = 8848.0                          # the design's mountain (m)


# ------------------------------------------------------------------------------------------------- data as quoted
#: every value of the data dictionaries as printed on its page (NASA's fact sheets and JPL's pages downloaded on
#: 2026-12-19, the sha256 prefixes quoted in core/data.py; each value compared with the page's text when review R-a
#: S11-13 was processed: 151 values, 0 mismatches), in SI as core.data stores them
EARTH_PRINTED = {"mass": 5.9722e24, "radius_equatorial": 6378.137e3, "radius_polar": 6356.752e3,
                 "radius_mean": 6371.000e3, "flattening": 0.003353, "g_mean": 9.820, "g_equator": 9.780,
                 "g_pole": 9.832, "escape_speed": 11.186e3, "gm": 0.39860e15, "topographic_range": 20.4e3,
                 "j2": 1082.63e-6, "sidereal_rotation_h": 23.9345, "day_h": 24.0000, "sidereal_year_d": 365.256,
                 "air_surface_pressure": 1014e2, "air_surface_density": 1.217, "air_scale_height": 8.5e3}
MOON_PRINTED = {"mass": 0.07346e24, "radius_equatorial": 1738.1e3, "radius_polar": 1736.0e3,
                "radius_mean": 1737.4e3, "g_surface": 1.62, "escape_speed": 2.38e3, "gm": 0.00490e15,
                "semi_major_axis": 0.3844e9, "perigee": 0.3633e9, "apogee": 0.4055e9, "revolution_period_d": 27.3217,
                "synodic_period_d": 29.53, "mean_orbital_speed": 1.022e3, "inclination_ecliptic_deg": 5.145,
                "eccentricity": 0.0549, "distance_range": (357000e3, 407000e3), "earth_mass_column": 5.9724e24}
JPL_ASTRO_PRINTED = {"mean_sidereal_day": 86164.09054, "G": 6.67430e-11, "gm_earth": 398600.435507e9,
                     "gm_moon": 4902.800118e9, "gm_jupiter_system": 126712764.1e9}
SATELLITE_GM_PRINTED = {"Moon": (4902.800e9, 0.001e9, 1737.4e3, 0.1e3),
                        "Io": (5959.91547e9, 0.00135e9, 1821.49e3, 0.50e3),
                        "Europa": (3202.71210e9, 0.00181e9, 1560.80e3, 0.30e3),
                        "Ganymede": (9887.83275e9, 0.00247e9, 2631.20e3, 1.70e3),
                        "Callisto": (7179.28340e9, 0.00324e9, 2410.30e3, 1.50e3)}
PLANET_GM_PRINTED = {"Earth": (398600.436e9, 0.001e9), "Jupiter": (126686531.9e9, 0.42e9)}
_EL = ("a", "e", "omega", "M", "i", "node", "P_d", "P_apsis_yr", "P_node_yr", "ephemeris", "frame")
ELEMENTS_PRINTED = {k: dict(zip(_EL, v)) for k, v in {
    "Io": (421800e3, 0.004, 49.1, 330.9, 0.0, 0.0, 1.762732, 1.333, 0.000, "JUP365", "Laplace"),
    "Europa": (671100e3, 0.009, 45.0, 345.4, 0.5, 184.0, 3.525463, 1.394, 30.202, "JUP365", "Laplace"),
    "Ganymede": (1070400e3, 0.001, 198.3, 324.8, 0.2, 58.5, 7.155588, 68.301, 137.812, "JUP365", "Laplace"),
    "Callisto": (1882700e3, 0.007, 43.8, 87.4, 0.3, 309.1, 16.690440, 277.921, 577.264, "JUP365", "Laplace"),
    "Moon": (384400e3, 0.0554, 318.15, 135.27, 5.16, 125.08, 27.322, 5.997, 18.600, "DE405/LE405", "ecliptic")}.items()}
JUPITER_PRINTED = {"mass": 1898.13e24, "radius_equatorial": 71492e3, "radius_polar": 66854e3, "radius_mean": 69911e3,
                   "gm": 126.687e15, "j2": 14736e-6, "sidereal_rotation_h": 9.9250}
_GN = ("mass", "radius", "a", "period_d", "i", "e")
GALILEAN_PRINTED = {k: dict(zip(_GN, v)) for k, v in {
    "Io": (893.2e20, 1821.5e3, 421.8e6, 1.769138, 0.04, 0.004),
    "Europa": (480.0e20, 1560.8e3, 671.1e6, 3.551181, 0.47, 0.009),
    "Ganymede": (1481.9e20, 2631.2e3, 1070.4e6, 7.154553, 0.18, 0.001),
    "Callisto": (1075.9e20, 2410.3e3, 1882.7e6, 16.689017, 0.19, 0.007)}.items()}


def test_every_value_of_the_data_as_printed():
    """Each dictionary whole, every key and value (review R-a S11-13: the values no test used, e.g. Io's inclination
    or the Earth's polar gravity, could change unnoticed)."""
    assert D.EARTH_NASA == EARTH_PRINTED and D.MOON_NASA == MOON_PRINTED and D.JPL_ASTRO == JPL_ASTRO_PRINTED
    assert D.SATELLITE_GM_JPL == SATELLITE_GM_PRINTED and D.PLANET_GM_JPL == PLANET_GM_PRINTED
    assert D.MEAN_ELEMENTS_JPL == ELEMENTS_PRINTED and D.JUPITER_NASA == JUPITER_PRINTED
    assert D.GALILEAN_NASA == GALILEAN_PRINTED and D.GALILEAN == ("Io", "Europa", "Ganymede", "Callisto")
    assert D.MEAN_ELEMENTS_EPOCH_TDB == "2000-01-01.5" and D.EARTH_MOON_READ == "2026-12-19"


def test_earth_and_moon_as_quoted():
    e, m = D.EARTH_NASA, D.MOON_NASA
    assert (e["gm"], e["radius_equatorial"], e["radius_polar"], e["radius_mean"]) == \
        (0.39860e15, 6378.137e3, 6356.752e3, 6371.000e3)
    assert (e["sidereal_rotation_h"], e["j2"], e["mass"], e["escape_speed"]) == \
        (23.9345, 1082.63e-6, 5.9722e24, 11.186e3)
    assert (e["air_surface_density"], e["air_scale_height"], e["air_surface_pressure"]) == (1.217, 8.5e3, 1014e2)
    assert (m["gm"], m["semi_major_axis"], m["revolution_period_d"], m["eccentricity"], m["radius_mean"]) == \
        (0.00490e15, 0.3844e9, 27.3217, 0.0549, 1737.4e3)
    assert m["earth_mass_column"] == 5.9724e24 != e["mass"]  # the two sheets differ in the last digit
    a = D.JPL_ASTRO
    assert (a["mean_sidereal_day"], a["gm_earth"], a["gm_moon"], a["gm_jupiter_system"]) == \
        (86164.09054, 398600.435507e9, 4902.800118e9, 126712764.1e9)
    # the sheets' rounded GM agree with DE440 to their digits; the engine's IAU 2015 nominal GM_EARTH too
    assert a["gm_earth"] == pytest.approx(e["gm"], abs=0.000005e15) and a["gm_moon"] == pytest.approx(m["gm"],
                                                                                                    abs=0.000005e15)
    assert GM_EARTH / a["gm_earth"] - 1 == pytest.approx(0.0, abs=2e-7)
    # the mean sidereal day against NASA's hours and WGS 84's rotation rate (earth_frame), to the printed digits
    assert a["mean_sidereal_day"] / 3600 == pytest.approx(e["sidereal_rotation_h"], abs=5e-5)
    assert 2 * math.pi / a["mean_sidereal_day"] == pytest.approx(OMEGA_EARTH, rel=2e-7)


def test_jupiter_and_the_galilean_moons_as_quoted():
    el, gm, nasa = D.MEAN_ELEMENTS_JPL, D.SATELLITE_GM_JPL, D.GALILEAN_NASA
    assert [el[k]["a"] for k in D.GALILEAN] == [421800e3, 671100e3, 1070400e3, 1882700e3]
    assert [el[k]["P_d"] for k in D.GALILEAN] == [1.762732, 3.525463, 7.155588, 16.690440]
    assert [el[k]["e"] for k in D.GALILEAN] == [0.004, 0.009, 0.001, 0.007]
    assert all(el[k]["ephemeris"] == "JUP365" and el[k]["frame"] == "Laplace" for k in D.GALILEAN)
    assert [gm[k][0] for k in D.GALILEAN] == [5959.91547e9, 3202.71210e9, 9887.83275e9, 7179.28340e9]
    assert D.PLANET_GM_JPL["Jupiter"] == (126686531.9e9, 0.42e9)
    assert [nasa[k]["period_d"] for k in D.GALILEAN] == [1.769138, 3.551181, 7.154553, 16.689017]
    assert [nasa[k]["a"] for k in D.GALILEAN] == [el[k]["a"] for k in D.GALILEAN]  # NASA's 421.8e3 km etc.
    # Jupiter's GM with its moons is DE440's «Jupiter system» (to the small moons' 2.5 km^3/s^2)
    tot = D.PLANET_GM_JPL["Jupiter"][0] + sum(gm[k][0] for k in D.GALILEAN)
    assert D.JPL_ASTRO["gm_jupiter_system"] - tot == pytest.approx(2.5e9, abs=0.5e9)
    assert D.JUPITER_NASA["gm"] == pytest.approx(D.PLANET_GM_JPL["Jupiter"][0], rel=5e-6)


def test_jpl_period_column_is_the_anomalistic_period():
    """1/P_JPL - 1/P_NASA is the rate of the longitude of periapsis built from JPL's own precession periods: for Io
    and Europa the periapsis and the node regress (the Laplace resonance), for Ganymede and Callisto the periapsis
    advances and the node regresses. The agreement (to 2.2e-4 of the rate) is this module's reading of the P column
    for the four JUP365 rows (not JPL's statement: the page calls P the sidereal period); the Moon's row of the same
    table is not anomalistic: its P = 27.322 d is NASA's sidereal 27.3217 d, while JPL's own Papsis and Pnode give an
    anomalistic month of 27.5546 d. Io's Pnode prints 0.000 (its node term left out)."""
    yr = 365.25
    signs = {"Io": (-1, -1), "Europa": (-1, -1), "Ganymede": (1, -1), "Callisto": (1, -1)}
    for k in D.GALILEAN:
        el = D.MEAN_ELEMENTS_JPL[k]
        diff = 1 / el["P_d"] - 1 / D.GALILEAN_NASA[k]["period_d"]
        s_w, s_n = signs[k]
        rate = s_w / (el["P_apsis_yr"] * yr) + (s_n / (el["P_node_yr"] * yr) if el["P_node_yr"] else 0.0)
        assert -diff == pytest.approx(rate, rel=3e-4), k
    el = D.MEAN_ELEMENTS_JPL["Moon"]
    assert el["P_d"] == pytest.approx(D.MOON_NASA["revolution_period_d"], rel=2e-5)   # sidereal, not anomalistic
    # the Moon's perigee advances (its argument of periapsis by 1/Papsis, its node regresses by 1/Pnode)
    anomalistic = 1 / (1 / D.MOON_NASA["revolution_period_d"] - (1 / el["P_apsis_yr"] - 1 / el["P_node_yr"]) / yr)
    assert round(anomalistic, 4) == 27.5546 and el["P_d"] / anomalistic - 1 < -5e-3


# ------------------------------------------------------------------------------------- Kepler's third law, speeds
def test_the_moon_period_with_and_without_its_own_mass():
    """The design's (K): from NASA's a = 0.3844e6 km with GM_E alone 27.4519 d (+0.477 % from 27.3217 d), with
    GM_E + GM_M 27.2847 d (-0.135 %); the same with DE440's GM and JPL's a = 384400 km. The rest is the Sun's mean
    tidal pull, -(1/2) n_sun^2 r of the central force (an estimate, not modelled): with GM (1 - m^2/2), m = 27.3217 /
    365.256 d, the period comes within 0.005 % of NASA's."""
    m, e = D.MOON_NASA, D.EARTH_NASA
    T1 = N.kepler_period(m["semi_major_axis"], GM_EARTH) / DAY
    T2 = N.kepler_period(m["semi_major_axis"], GM_EARTH, m["gm"]) / DAY
    assert round(T1, 4) == 27.4519 and round(100 * (T1 / m["revolution_period_d"] - 1), 3) == 0.477
    assert round(T2, 4) == 27.2847 and round(100 * (T2 / m["revolution_period_d"] - 1), 3) == -0.135
    a = D.JPL_ASTRO
    T3 = N.kepler_period(D.MEAN_ELEMENTS_JPL["Moon"]["a"], a["gm_earth"], a["gm_moon"]) / DAY
    assert 100 * (T3 / m["revolution_period_d"] - 1) == pytest.approx(-0.136, abs=0.001)
    ratio = m["revolution_period_d"] / e["sidereal_year_d"]
    T4 = T2 / math.sqrt(1 - ratio ** 2 / 2)
    assert abs(T4 / m["revolution_period_d"] - 1) < 5e-5


def test_kepler_third_law_on_the_galilean_moons():
    """T = 2 pi sqrt(a^3/(GM_J + GM_moon)) against NASA's (sidereal) orbital periods: within 0.044 % (a is printed to
    100 km: +-0.018 % in T); with Jupiter's J2 to first order, n^2 a^3 = GM (1 + 3/2 J2 (R/a)^2), within 0.013 %;
    the moons' own masses change T by 12-39 ppm; JPL's P column (anomalistic) is 0.405 % and 0.748 % short for Io and
    Europa."""
    gmj = D.PLANET_GM_JPL["Jupiter"][0]
    j2, rj = D.JUPITER_NASA["j2"], D.JUPITER_NASA["radius_equatorial"]
    dev, dev_j2, own = [], [], []
    for k in D.GALILEAN:
        a = D.MEAN_ELEMENTS_JPL[k]["a"]
        gm = D.SATELLITE_GM_JPL[k][0]
        tk = N.kepler_period(a, gmj, gm) / DAY
        own.append(N.kepler_period(a, gmj) / DAY / tk - 1)
        dev.append(D.GALILEAN_NASA[k]["period_d"] / tk - 1)
        dev_j2.append(D.GALILEAN_NASA[k]["period_d"] / (N.oblate_circular_period(a, gmj, j2, rj, gm) / DAY) - 1)
        if k in ("Io", "Europa"):
            assert 100 * (D.MEAN_ELEMENTS_JPL[k]["P_d"] / tk - 1) == pytest.approx(
                {"Io": -0.405, "Europa": -0.748}[k], abs=0.001)
    assert max(abs(x) for x in dev) < 4.4e-4 and max(abs(x) for x in dev_j2) < 1.3e-4
    assert 1.2e-5 < min(own) and max(own) < 4.0e-5
    # T^2 against a^3 through the four moons (the lab's fit): the slope gives GM_J to 0.05 %
    a3 = np.array([D.MEAN_ELEMENTS_JPL[k]["a"] ** 3 for k in D.GALILEAN])
    t2 = np.array([(D.GALILEAN_NASA[k]["period_d"] * DAY) ** 2 for k in D.GALILEAN])
    slope = float(a3 @ t2 / (a3 @ a3))
    assert 4 * math.pi ** 2 / slope / gmj == pytest.approx(1.0, abs=5e-4)
    # the inverse
    assert N.kepler_semi_major_axis(N.kepler_period(4.2e8, gmj, 6e12), gmj, 6e12) == pytest.approx(4.2e8, rel=1e-14)


def test_oblate_circular_period_against_dop853_and_on_the_galilean_moons():
    """A circle in the equatorial plane of an oblate body: omega^2 r^3 = G(M + m)(1 + 3/2 J2 (R/r)^2) against DOP853
    in that field (the attraction GM/r^2 (1 + 3/2 J2 (R/r)^2) on the equator), back at its start after the period
    within 1e-10 of r; J2 = 0 is Kepler's period; to first order the factor is 1 - 3/4 J2 (R/r)^2. On the Galilean
    moons (review R-a S11-6) the two-body periods are +0.0435, +0.0238, +0.0047, +0.0068 % from NASA's; with Jupiter's
    J2 (NASA's 14 736e-6 at 71 492 km) +0.0117, +0.0113, -0.0002, +0.0052 %; the semi-major axis printed to 100 km
    alone allows +-0.0178, +-0.0112, +-0.0070, +-0.0040 % (1.5 x 50 km / a): Io and Ganymede within it, Europa at its
    edge, Callisto 1.3 times it (the other moons' pulls, J4 and the Sun are not computed)."""
    from scipy.integrate import solve_ivp
    gmj, rj, j2 = D.PLANET_GM_JPL["Jupiter"][0], D.JUPITER_NASA["radius_equatorial"], D.JUPITER_NASA["j2"]
    for r in (1.5 * rj, 421800e3):
        T = N.oblate_circular_period(r, gmj, j2, rj)
        w = 2 * math.pi / T

        def rhs(_t, y):
            rr = math.hypot(y[0], y[1])
            g = gmj / rr ** 2 * (1 + 1.5 * j2 * (rj / rr) ** 2)
            return [y[2], y[3], -g * y[0] / rr, -g * y[1] / rr]
        sol = solve_ivp(rhs, (0, T), [r, 0, 0, w * r], method="DOP853", rtol=1e-12, atol=[1e-6, 1e-6, 1e-12, 1e-12])
        assert math.hypot(sol.y[0, -1] - r, sol.y[1, -1]) / r < 1e-10
        assert T / N.kepler_period(r, gmj) - 1 == pytest.approx(-0.75 * j2 * (rj / r) ** 2, rel=0.02)
    assert N.oblate_circular_period(4e8, gmj, 0.0, rj, 6e12) == N.kepler_period(4e8, gmj, 6e12)
    two, with_j2, printed = [], [], []
    for k in D.GALILEAN:
        a, gm, tn = D.MEAN_ELEMENTS_JPL[k]["a"], D.SATELLITE_GM_JPL[k][0], D.GALILEAN_NASA[k]["period_d"]
        two.append(round(100 * (N.kepler_period(a, gmj, gm) / DAY / tn - 1), 4))
        with_j2.append(round(100 * (N.oblate_circular_period(a, gmj, j2, rj, gm) / DAY / tn - 1), 4))
        printed.append(round(100 * 1.5 * 50e3 / a, 4))
    assert two == [0.0435, 0.0238, 0.0047, 0.0068] and with_j2 == [0.0117, 0.0113, -0.0002, 0.0052]
    assert printed == [0.0178, 0.0112, 0.0070, 0.0040]
    with pytest.raises(ValueError) as ex:
        N.oblate_circular_period(4e8, gmj, -1e-3, rj)
    assert code_of(ex.value) == "newton.bad_input"


def test_first_cosmic_velocity_low_orbits_and_the_frame_speed():
    """The design's (K): v1 = sqrt(GM/R) 7905.37 m/s at the equatorial radius, 7909.79 at the mean radius, 7899.89
    from the mountain, escape 11179.9 m/s at R; an ISS-like 420 km orbit 92.97 min, a Hubble-like 530 km 95.24 min;
    one sidereal day (JPL's 86164.09054 s, read now: the design's was an estimate) at a = 42164.17 km; the equator's
    frame speed 465.10 m/s by WGS 84's rate and by the sidereal day."""
    e = D.EARTH_NASA
    assert round(N.circular_speed(RE, GM_EARTH), 2) == 7905.37
    assert round(N.circular_speed(e["radius_mean"], GM_EARTH), 2) == 7909.79
    assert round(N.circular_speed(RE + MOUNT, GM_EARTH), 2) == 7899.89
    assert round(N.escape_speed(RE, GM_EARTH), 1) == 11179.9
    assert round(N.escape_speed(e["radius_mean"], GM_EARTH) / 1e3, 3) == e["escape_speed"] / 1e3  # NASA's 11.186
    assert round(N.kepler_period(RE + 420e3, GM_EARTH) / 60, 2) == 92.97
    assert round(N.kepler_period(RE + 530e3, GM_EARTH) / 60, 2) == 95.24
    a_geo = N.kepler_semi_major_axis(D.JPL_ASTRO["mean_sidereal_day"], GM_EARTH)
    assert round(a_geo / 1e3, 2) == 42164.17
    st = N.launch_state(0.0, 0.0, radius=RE, omega=OMEGA_EARTH)
    assert st["v_frame"][1] == pytest.approx(465.10, abs=0.005)
    assert 2 * math.pi * RE / D.JPL_ASTRO["mean_sidereal_day"] == pytest.approx(465.10, abs=0.005)
    # at 55.75 deg the frame speed is cos(latitude) of it, eastward, exactly
    st = N.launch_state(0.0, 0.0, radius=RE, latitude_deg=55.75, omega=OMEGA_EARTH)
    assert st["v"] == pytest.approx([0.0, OMEGA_EARTH * RE * math.cos(math.radians(55.75)), 0.0], abs=1e-12)


# ---------------------------------------------------------------------------------------------- Newton's cannon
DESIGN_K = {2000: 0.7898, 4000: 1.7721, 6000: 3.5242, 7000: 5.7718, 7500: 9.1307, 7800: 18.8830}


@pytest.mark.parametrize("v", sorted(DESIGN_K))
def test_cannon_lands_where_the_design_computed_and_dop853_agrees(v):
    """A horizontal shot from 8.848 km at the equatorial radius, no rotation: the closed form's arc against the
    design's (K) (printed to 1e-4 deg), DOP853 in the ground frame (``integrate_launch``) and the planar
    ``integrate_body`` within 1e-7 deg (the design: 5e-10 at 20001 samples; DOP853 at rtol 1e-12 errs by 1.1e-8 deg at
    7.8 km/s), the flight time within 1e-8 of itself, the impact angle within 1e-9 rad."""
    o = N.launch(MOUNT, v, gm=GM_EARTH, radius=RE)
    assert o["kind"] == "lands"
    assert round(math.degrees(o["angle"]), 4) == DESIGN_K[v]
    assert o["range_inertial"] == pytest.approx(RE * o["angle"], rel=1e-15)
    d = N.integrate_launch(MOUNT, v, gm=GM_EARTH, radius=RE)
    L = d["landing"]
    assert d["status"] == "landed"
    assert math.degrees(L["east_angle"]) == pytest.approx(math.degrees(o["angle"]), abs=1e-7)
    assert L["time"] == pytest.approx(o["time"], rel=1e-8)
    assert L["impact_angle_ground"] == pytest.approx(o["impact_angle"], abs=1e-9)
    assert L["impact_speed_ground"] == pytest.approx(o["impact_speed"], rel=1e-10)
    ib = N.integrate_body((RE + MOUNT, 0.0), (0.0, float(v)), GM_EARTH, 1.5 * o["time"], n_out=3, r_stop=RE)
    assert ib["status"] == "hit"
    assert math.degrees(math.atan2(ib["y"][-1], ib["x"][-1])) == pytest.approx(math.degrees(o["angle"]), abs=1e-7)
    # without rotation the ground and the inertial frame are one
    assert o["east_angle"] == pytest.approx(o["angle"], abs=1e-14) and o["ground_arc"] == pytest.approx(o["angle"])
    assert o["impact_angle_ground"] == pytest.approx(o["impact_angle"], abs=1e-14)


def test_cannon_orbits_and_escapes_as_the_design_computed():
    """(K): at 7899 m/s an orbit with the perigee 5.98 km above R (e = 0.00022); 7900.5, 8500, 10000 m/s orbits with
    the perigee at the mountain (8.85 km) and e 0.00016, 0.15770, 0.60235; 11180 m/s escapes (e = 1.00282)."""
    o = N.launch(MOUNT, 7899.0, gm=GM_EARTH, radius=RE)
    assert o["kind"] == "orbit" and round(o["peri_height"] / 1e3, 2) == 5.98 and round(o["e"], 5) == 0.00022
    assert o["apo_height"] == pytest.approx(MOUNT, abs=1e-6) and o["time"] is None
    for v, e in ((7900.5, 0.00016), (8500.0, 0.15770), (10000.0, 0.60235)):
        o = N.launch(MOUNT, v, gm=GM_EARTH, radius=RE)
        assert o["kind"] == "orbit" and round(o["e"], 5) == e and o["peri_height"] == pytest.approx(MOUNT, abs=1e-6)
        assert o["period"] == pytest.approx(N.kepler_period(o["a"], GM_EARTH), rel=1e-15)
        assert o["r_peri"] + o["r_apo"] == pytest.approx(2 * o["a"], rel=1e-13)
    o = N.launch(MOUNT, 11180.0, gm=GM_EARTH, radius=RE)
    assert o["kind"] == "escape" and round(o["e"], 5) == 1.00282 and math.isinf(o["r_apo"])
    assert o["v_inf"] == pytest.approx(math.sqrt(11180.0 ** 2 - 2 * GM_EARTH / (RE + MOUNT)), rel=1e-12)


def test_landing_time_against_keplers_equation():
    """The universal Kepler equation against the classical ones: an ellipse (E - e sin E) and a hyperbola shot
    downward (e sinh H - H)."""
    o = N.launch(MOUNT, 7800.0, gm=GM_EARTH, radius=RE)
    a, e = o["a"], o["e"]
    E1 = 2 * math.pi - math.acos((1 - RE / a) / e)  # falling branch; the launch is the apoapsis, E0 = pi
    t = ((E1 - e * math.sin(E1)) - math.pi) / math.sqrt(GM_EARTH / a ** 3)
    assert o["time"] == pytest.approx(t, rel=1e-12)
    o = N.launch(500e3, 12000.0, gm=GM_EARTH, radius=RE, elevation_deg=-30.0)
    assert o["kind"] == "lands" and o["e"] > 1
    a, e = -o["a"], o["e"]

    def H(r):
        return math.acosh((1 + r / a) / e)
    t = ((e * math.sinh(H(RE + 500e3)) - H(RE + 500e3)) - (e * math.sinh(H(RE)) - H(RE))) / math.sqrt(GM_EARTH / a ** 3)
    assert o["time"] == pytest.approx(t, rel=1e-10)
    assert o["impact_speed"] == pytest.approx(math.sqrt(12000.0 ** 2 + 2 * GM_EARTH * (1 / RE - 1 / (RE + 500e3))),
                                              rel=1e-13)


def test_radial_flights():
    """A body dropped from rest at height h lands after t = sqrt(r0^3/(2 GM)) (sqrt(x(1 - x)) + arccos sqrt x),
    x = R/r0 (the radial fall from rest); a vertical shot comes back to its point after twice the rise's time
    (DOP853), at 90 deg."""
    r0 = RE + 1000e3
    o = N.launch(1000e3, 0.0, gm=GM_EARTH, radius=RE)
    x = RE / r0
    t = math.sqrt(r0 ** 3 / (2 * GM_EARTH)) * (math.sqrt(x * (1 - x)) + math.acos(math.sqrt(x)))
    assert o["kind"] == "lands" and o["time"] == pytest.approx(t, rel=1e-12) and o["angle"] == 0.0
    assert math.degrees(o["impact_angle"]) == pytest.approx(90.0, abs=1e-12)
    assert o["impact_speed"] == pytest.approx(math.sqrt(2 * GM_EARTH * (1 / RE - 1 / r0)), rel=1e-13)
    o = N.launch(0.0, 3000.0, gm=GM_EARTH, radius=RE, elevation_deg=90.0)
    d = N.integrate_launch(0.0, 3000.0, gm=GM_EARTH, radius=RE, elevation_deg=90.0)
    assert o["time"] == pytest.approx(d["landing"]["time"], rel=1e-9) and o["landing_lon_deg"] == 0.0
    assert o["impact_speed"] == pytest.approx(3000.0, rel=1e-12)


def test_near_parabolic_and_long_flights():
    """Just below the escape speed from the ground at 45 deg (e = 0.99984, 29 years aloft) and nearly vertical at
    11 km/s: the closed form against DOP853 (the universal anomaly keeps the time well conditioned through e = 1)."""
    for v, el, rel in ((11179.0, 45.0, 1e-9), (11000.0, 89.0, 1e-9)):
        o = N.launch(0.0, v, gm=GM_EARTH, radius=RE, elevation_deg=el)
        d = N.integrate_launch(0.0, v, gm=GM_EARTH, radius=RE, elevation_deg=el)
        assert o["kind"] == "lands" and d["status"] == "landed"
        assert o["time"] == pytest.approx(d["landing"]["time"], rel=rel)
        assert o["angle"] == pytest.approx(d["landing"]["east_angle"], abs=1e-9)
        assert o["impact_angle"] == pytest.approx(math.radians(el), abs=1e-9)  # the same angle by symmetry


@pytest.mark.parametrize("omega", [OMEGA_EARTH, 3e-4])
@pytest.mark.parametrize("v,az,lat,el", [(7000.0, 90.0, 0.0, 10.0), (7000.0, 270.0, 0.0, 10.0),
                                         (300.0, 270.0, 0.0, 10.0), (7800.0, 90.0, 55.75, 0.0),
                                         (4000.0, 45.0, 55.75, 10.0), (6000.0, 0.0, 35.17, 10.0),
                                         (10500.0, 90.0, 0.0, 60.0)])
def test_rotating_earth_closed_form_against_the_rotating_frame(v, az, lat, el, omega):
    """The change of frame (the ground speed plus omega (R + h) cos(latitude) eastward; the landing turned back by
    omega t) against DOP853 in the ground frame with the Coriolis and centrifugal forces, at the Earth's rate and at a
    rate 4.1 times it (the frame then turns by radians during a flight): the landing's latitude and longitude within
    1e-7 deg, the time within 1e-8 of itself, the eastward angle unwrapped, the impact speed and angle in the ground
    frame; a shot the conic puts into orbit does not land within its period in the integration either."""
    o = N.launch(MOUNT, v, gm=GM_EARTH, radius=RE, azimuth_deg=az, latitude_deg=lat, elevation_deg=el, omega=omega)
    d = N.integrate_launch(MOUNT, v, gm=GM_EARTH, radius=RE, azimuth_deg=az, latitude_deg=lat, elevation_deg=el,
                           omega=omega)
    if o["kind"] != "lands":
        r = np.linalg.norm(d["inertial"], axis=1)
        assert d["status"] == "running" and r.min() >= RE
        if o["kind"] == "orbit":
            assert d["t"][-1] > o["period"]
            assert r.min() == pytest.approx(o["r_peri"], rel=1e-6) and r.max() == pytest.approx(o["r_apo"], rel=1e-6)
        else:
            assert o["kind"] == "escape" and np.all(np.diff(r) > 0)
            v_end = np.linalg.norm(np.diff(d["inertial"][-2:], axis=0)) / (d["t"][-1] - d["t"][-2])
            assert v_end ** 2 - 2 * GM_EARTH / r[-1] == pytest.approx(o["v_inf"] ** 2, rel=1e-3)
        return
    L = d["landing"]
    assert L["time"] == pytest.approx(o["time"], rel=1e-8)
    assert L["lat_deg"] == pytest.approx(o["landing_lat_deg"], abs=1e-7)
    assert L["lon_deg"] == pytest.approx(o["landing_lon_deg"], abs=1e-7)
    assert L["east_angle"] == pytest.approx(o["east_angle"], abs=2e-9)
    assert L["impact_speed_ground"] == pytest.approx(o["impact_speed_ground"], rel=1e-9)
    assert L["impact_angle_ground"] == pytest.approx(o["impact_angle_ground"], abs=1e-8)
    assert np.allclose(L["position"], o["landing_ground"], rtol=0, atol=20.0)
    assert np.allclose(L["velocity"], o["velocity_ground"], rtol=0, atol=1e-3)
    assert o["ground_range"] == pytest.approx(RE * o["ground_arc"], rel=1e-15) and 0 <= o["ground_arc"] <= math.pi
    # the path for drawing: the conic propagated and turned into the ground frame meets the integration's samples
    P, V = N.conic_states(o["launch"]["r"], o["launch"]["v"], GM_EARTH, d["t"][::200])
    G, GV = N.ground_frame(P, d["t"][::200], omega, V)
    assert np.allclose(G, d["ground"][::200], rtol=0, atol=20.0)
    assert np.allclose(GV, d["ground_v"][::200], rtol=0, atol=1e-3)
    assert np.allclose(N.ground_frame(P, d["t"][::200], omega), G, rtol=0, atol=0)


def test_rotation_changes_the_landing_by_the_frame_speed():
    """At the equator a horizontal 7 km/s shot eastward flies as an inertial 7465.1 m/s one (the same conic), and the
    ground turns under it: east_angle = arc - omega t; westward as an inertial 6534.9 m/s one."""
    w = OMEGA_EARTH
    for az, sign in ((90.0, 1.0), (270.0, -1.0)):
        rot = N.launch(MOUNT, 7000.0, gm=GM_EARTH, radius=RE, azimuth_deg=az, omega=w)
        v_in = 7000.0 * sign + w * (RE + MOUNT)
        ref = N.launch(MOUNT, abs(v_in), gm=GM_EARTH, radius=RE, azimuth_deg=90.0 if v_in > 0 else 270.0)
        assert rot["time"] == pytest.approx(ref["time"], rel=1e-13)
        assert rot["east_angle"] == pytest.approx(math.copysign(ref["angle"], v_in) - w * ref["time"], abs=1e-12)
    # a ground speed of 0 at the geostationary radius is (nearly) a circular orbit
    o = N.launch(N.kepler_semi_major_axis(2 * math.pi / w, GM_EARTH) - RE, 0.0, gm=GM_EARTH, radius=RE, omega=w)
    assert o["kind"] == "orbit" and o["e"] < 1e-12 and o["period"] == pytest.approx(2 * math.pi / w, rel=1e-12)


def test_grazing_and_refused_launches():
    """From the ground: horizontal at the circular speed or faster grazes (an orbit with its perigee at the surface);
    slower goes into the ground at once (newton.no_flight), as does any downward shot; below the surface and bad
    values are refused with their codes, the texts translatable."""
    vc = N.circular_speed(RE, GM_EARTH)
    o = N.launch(0.0, vc * (1 + 1e-6), gm=GM_EARTH, radius=RE)
    assert o["kind"] == "orbit" and abs(o["peri_height"]) < 1e-5

    def refused(code, fn, *a, **k):
        with pytest.raises(ValueError) as ex:
            fn(*a, **k)
        assert code_of(ex.value) == code and is_t(ex.value.args[0]), (code, ex.value)
        return ex.value
    refused("newton.no_flight", N.launch, 0.0, 0.99 * vc, gm=GM_EARTH, radius=RE)
    refused("newton.no_flight", N.launch, 0.0, 100.0, gm=GM_EARTH, radius=RE, elevation_deg=-1.0)
    refused("newton.no_flight", N.integrate_launch, 0.0, 0.5 * vc, gm=GM_EARTH, radius=RE)
    refused("newton.below_surface", N.launch, -1.0, 100.0, gm=GM_EARTH, radius=RE)
    refused("newton.below_surface", N.conic_flight, [RE - 10.0, 0, 0], [0, 100.0, 0], GM_EARTH, RE)
    for kw in (dict(gm=-1.0, radius=RE), dict(gm=GM_EARTH, radius=0.0),
               dict(gm=GM_EARTH, radius=RE, elevation_deg=95.0), dict(gm=GM_EARTH, radius=RE, latitude_deg=math.nan),
               dict(gm=GM_EARTH, radius=RE, omega=math.inf)):
        refused("newton.bad_input", N.launch, MOUNT, 7000.0, **kw)
    refused("newton.bad_input", N.launch, MOUNT, -5.0, gm=GM_EARTH, radius=RE)
    refused("newton.bad_input", N.kepler_period, 0.0, GM_EARTH)
    refused("newton.bad_input", N.kepler_period, 1e7, GM_EARTH, -1.0)
    refused("newton.bad_input", N.conic_states, [RE, 0, 0], [0, 7e3, 0], GM_EARTH, [-1.0])
    refused("newton.bad_input", N.conic_flight, [RE, 0], [0, 7e3, 0], GM_EARTH, RE)


@pytest.mark.parametrize("h,eps", [(1.0, 1e-5), (1.0, 1e-6), (1.0, 1e-7), (10.0, 1e-6), (100.0, 1e-5)])
def test_grazing_landing_against_keplers_equation_in_extended_precision(h, eps):
    """A horizontal shot from a height h at (1 - eps) of the circular speed there lands at a grazing angle (the radial
    speed at the ground 0.0015-0.15 m/s against 7.9 km/s): the closed form against Kepler's equation from the
    apoapsis in mpmath at 40 digits (the start is the apoapsis: e = 1 - r0 v^2/mu, a = r0/(1 + e); the landing on the
    falling branch, cos E1 = (1 - R/a)/e): the time within 1e-9 of itself, the arc within 2e-10 rad (1.3 mm on the
    ground), the radial speed at the ground within 1e-8 of itself (measured 2.2e-10, 4e-11 rad, 1.4e-10). Review R-a
    S11-2: the radial speed came from v^2 - (h/R)^2, two numbers of order v^2, so at 1 m and 1 - 1e-7 the time was
    4.5e-4 off and the landing 3.9 km [error in earlier]. The perigee is 1.5 m (1 m, 1 - 1e-7) or more below the
    ground: a landing, not a grazing orbit."""
    import mpmath as mp
    mp.mp.dps = 40
    v = (1.0 - eps) * N.circular_speed(RE + h, GM_EARTH)
    o = N.launch(h, v, gm=GM_EARTH, radius=RE)
    assert o["kind"] == "lands" and o["peri_height"] < -1.0
    mu, R, r0, vm = mp.mpf(GM_EARTH), mp.mpf(RE), mp.mpf(RE + h), mp.mpf(v)
    e = 1 - r0 * vm ** 2 / mu
    a = r0 / (1 + e)
    E1 = 2 * mp.pi - mp.acos((1 - R / a) / e)
    t = (E1 - e * mp.sin(E1) - mp.pi) / mp.sqrt(mu / a ** 3)
    f1 = 2 * mp.pi + 2 * mp.atan(mp.sqrt((1 + e) / (1 - e)) * mp.tan(E1 / 2))
    vr = mu / (r0 * vm) * e * mp.sin(f1)
    assert o["time"] == pytest.approx(float(t), rel=1e-9)
    assert o["angle"] == pytest.approx(float(f1 - mp.pi), abs=2e-10)
    assert float(o["velocity"] @ o["landing"]) / RE == pytest.approx(float(vr), rel=1e-8)


def _basis(lat_deg, h):
    """The launch point and its local north and east from the position function p(phi, lam) = (R + h)(cos phi cos lam,
    cos phi sin lam, sin phi): north along dp/dphi, east along dp/dlam, the derivatives by the complex step (Im p(x +
    i d)/d, exact to round-off; not the module's formulas)."""
    def p(phi, lam):
        return (RE + h) * np.array([np.cos(phi) * np.cos(lam), np.cos(phi) * np.sin(lam), np.sin(phi)])
    ph, d = math.radians(lat_deg), 1e-30
    north, east = p(ph + 1j * d, 0.0).imag / d, p(ph + 0j, 1j * d).imag / d
    return p(ph, 0.0), north / np.linalg.norm(north), east / np.linalg.norm(east)


@pytest.mark.parametrize("omega", [0.0, OMEGA_EARTH])
@pytest.mark.parametrize("lat", [-55.75, -10.0, 0.0, 10.0, 35.17, 80.0])
def test_launch_geometry_against_an_independent_basis(lat, omega):
    """The launch's geometry absolutely (review R-a S11-5: the second method starts from ``launch_state`` too, so a
    north flipped or a start mirrored to the other hemisphere passed every earlier test): the launch point, up, north
    and east against a basis built here; the velocity of an azimuth A is cos A north + sin A east (A clockwise from
    north); the landing point of a shot (300 m/s at 45 deg; 2 km/s at 30 deg) is cos(arc) r0 + sin(arc) t0 in the
    plane of the inertial start (r0 and t0 from this basis, the arc the module's), turned back by omega t into the
    ground frame: its latitude and longitude within 1e-9 deg. Without rotation an azimuth-0 shot lands north of its
    start, 180 south, 90 east, 270 west, by about the arc."""
    h = 1000.0
    r0, north, east = _basis(lat, h)
    up = r0 / np.linalg.norm(r0)
    st = N.launch_state(h, 100.0, radius=RE, latitude_deg=lat)
    assert np.allclose(st["r"], r0, rtol=0, atol=1e-6) and (st["r"][2] > 0) == (lat > 0)
    assert np.allclose(st["up"], up, atol=1e-15) and np.allclose(st["north"], north, atol=1e-15)
    assert np.allclose(st["east"], east, atol=1e-15)
    for az in (0.0, 45.0, 90.0, 180.0, 270.0):
        for v, el in ((300.0, 45.0), (2000.0, 30.0)):
            A, E = math.radians(az), math.radians(el)
            vg = v * (math.cos(E) * (math.cos(A) * north + math.sin(A) * east) + math.sin(E) * up)
            vi = vg + omega * (RE + h) * math.cos(math.radians(lat)) * east
            st = N.launch_state(h, v, radius=RE, latitude_deg=lat, azimuth_deg=az, elevation_deg=el, omega=omega)
            assert np.allclose(st["v"], vi, rtol=0, atol=1e-12 * v)
            o = N.launch(h, v, gm=GM_EARTH, radius=RE, latitude_deg=lat, azimuth_deg=az, elevation_deg=el,
                         omega=omega)
            assert o["kind"] == "lands"
            t0 = vi - (vi @ up) * up
            t0 /= np.linalg.norm(t0)
            p = RE * (math.cos(o["angle"]) * up + math.sin(o["angle"]) * t0)
            w = -omega * o["time"]
            p = np.array([math.cos(w) * p[0] - math.sin(w) * p[1], math.sin(w) * p[0] + math.cos(w) * p[1], p[2]])
            assert o["landing_lat_deg"] == pytest.approx(math.degrees(math.asin(p[2] / RE)), abs=1e-9)
            assert o["landing_lon_deg"] == pytest.approx(math.degrees(math.atan2(p[1], p[0])), abs=1e-9)
            if omega == 0.0 and v == 300.0 and az in (0.0, 90.0, 180.0, 270.0):
                arc = math.degrees(o["ground_arc"])
                dlat, dlon = o["landing_lat_deg"] - lat, o["landing_lon_deg"] * math.cos(math.radians(lat))
                assert dlat == pytest.approx(arc * math.cos(A), abs=0.05 * arc)
                assert dlon == pytest.approx(arc * math.sin(A), abs=0.05 * arc)


def test_a_grazing_orbit_and_the_stopping_radius():
    """From the ground faster than the circular speed the start is the perigee on the surface (a grazing orbit): the
    integration's own error (here up to 6e-12 of R below it over a turn) can take its path below the surface there,
    and the default event then ends it as a landing at or just before one period (review R-a S11-3: the world's check
    failed so at 7.9054 and 11.0 km/s); with the stopping radius 1e-9 of R (6 mm) below the surface it runs the period
    and is back at the start within 1e-7 of r. A stopping radius above the surface or <= 0 is refused."""
    for v in (7905.4, 11000.0):
        o = N.launch(0.0, v, gm=GM_EARTH, radius=RE, latitude_deg=90.0, azimuth_deg=180.0, omega=OMEGA_EARTH)
        assert o["kind"] == "orbit" and abs(o["peri_height"]) < 1e-5
        kw = dict(gm=GM_EARTH, radius=RE, latitude_deg=90.0, azimuth_deg=180.0, omega=OMEGA_EARTH, t_end=o["period"],
                  n_out=2001)
        d = N.integrate_launch(0.0, v, **kw)
        assert d["status"] == "landed"   # the event at R itself: the integration's error alone ended it
        s = N.integrate_launch(0.0, v, stop_radius=RE * (1 - 1e-9), **kw)
        r = np.linalg.norm(s["inertial"], axis=1)
        assert s["status"] == "running" and s["t"][-1] == pytest.approx(o["period"], rel=1e-15)
        assert r.min() > RE * (1 - 1e-11)
        assert np.linalg.norm(s["inertial"][-1] - o["launch"]["r"]) / RE < 1e-7
    for bad in (RE * (1 + 1e-9), 0.0, math.nan):
        with pytest.raises(ValueError) as ex:
            N.integrate_launch(MOUNT, 7000.0, gm=GM_EARTH, radius=RE, stop_radius=bad)
        assert code_of(ex.value) == "newton.bad_input"


def test_conic_states_against_the_integration():
    """The universal propagation against ``integrate_body`` (DOP853) on an ellipse to its landing and on a hyperbola;
    at the landing time it is at r = R, at the closed form's landing point."""
    o = N.launch(MOUNT, 7800.0, gm=GM_EARTH, radius=RE)
    r, v = o["launch"]["r"], o["launch"]["v"]
    t = np.linspace(0.0, o["time"], 27)
    P, V = N.conic_states(r, v, GM_EARTH, t)
    ib = N.integrate_body((r[0], 0.0), (0.0, v[1]), GM_EARTH, o["time"], n_out=27)
    assert np.max(np.hypot(P[:, 0] - ib["x"], P[:, 1] - ib["y"])) < 1e-3
    assert np.max(np.hypot(V[:, 0] - ib["vx"], V[:, 1] - ib["vy"])) < 1e-6
    assert np.linalg.norm(P[-1]) == pytest.approx(RE, abs=1e-6)
    assert np.allclose(P[-1], o["landing"], atol=1e-6) and np.allclose(V[-1], o["velocity"], atol=1e-9)
    r, v = np.array([RE, 0.0, 0.0]), np.array([3000.0, 11000.0, 0.0])
    t = np.linspace(0.0, 2e4, 21)
    P, _ = N.conic_states(r, v, GM_EARTH, t)
    ib = N.integrate_body((RE, 0.0), (3000.0, 11000.0), GM_EARTH, 2e4, n_out=21)
    assert np.max(np.hypot(P[:, 0] - ib["x"], P[:, 1] - ib["y"]) / np.hypot(ib["x"], ib["y"])) < 1e-10
    # energy and angular momentum along the propagation, to round-off
    P, V = N.conic_states(r, v, GM_EARTH, t)
    E = 0.5 * np.einsum("ij,ij->i", V, V) - GM_EARTH / np.linalg.norm(P, axis=1)
    assert np.allclose(E, E[0], rtol=1e-12, atol=0)
    assert np.allclose(np.cross(P, V)[:, 2], RE * 11000.0, rtol=1e-12, atol=0)
