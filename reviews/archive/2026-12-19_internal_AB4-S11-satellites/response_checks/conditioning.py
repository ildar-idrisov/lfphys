# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Response to review R-a (AB4-S11), finding S11-3: the resolution of the second method (``integrate_launch``, DOP853 at
rtol 1e-12 in the turning frame) that the world's conditioned tolerances rest on.

1  a grazing orbit (a launch from the ground at or above the circular speed): with the event at R the integration's own
   error can end it before or at one period; with the stopping radius 1e-9 R below the ground it runs the period; how
   far its path dips below the ground (the world's SURFACE_RES = 1e-9);
2  landings: the position error that moves the landing, dr = |t_DOP853 - t_conic| v_r, on grazing landings from 1 m to
   8.848 km at (1 - 1e-2 ... 1e-7) of the circular speed and on every landing of a 250 m/s grid from 8.848 km to
   100 000 km, the three sites (the world's LAND_DR = 1e-10);
3  nearly parabolic orbits: the return after one period against the energy error of the integration, the miss
   predicted by (3/2) T eps v0^2/(2|E|) v0/r0 (the world's RETURN_EPS = 1e-11).

Usage (Docker, the repository at /lf):  python conditioning.py"""
import argparse
import math

import numpy as np

from lfphys.core.constants import GM_EARTH
from lfphys.core.mechanics.earth_frame import OMEGA_EARTH
from lfphys.theories.approx import newton as N

RE = 6378137.0
SITES = {"pole": dict(latitude_deg=90.0, azimuth_deg=180.0), "east": dict(latitude_deg=0.0, azimuth_deg=90.0),
         "west": dict(latitude_deg=0.0, azimuth_deg=270.0)}
SENSE = {"pole": 0.0, "east": 1.0, "west": -1.0}


def grazing_orbits():
    print("== 1 grazing orbits from the ground: the event at R against the stopping radius R (1 - 1e-9)")
    worst = 0.0
    for site, kw in SITES.items():
        for v in (7441.0, 7905.4, 7906.0, 8000.0, 8370.0, 9000.0, 10000.0, 11000.0):
            try:
                o = N.launch(0.0, v, gm=GM_EARTH, radius=RE, omega=OMEGA_EARTH, **kw)
            except ValueError:
                continue
            if o["kind"] != "orbit":
                continue
            T = o["period"]
            com = dict(gm=GM_EARTH, radius=RE, omega=OMEGA_EARTH, t_end=T, n_out=20001, **kw)
            d = N.integrate_launch(0.0, v, **com)
            s = N.integrate_launch(0.0, v, stop_radius=RE * (1 - 1e-9), **com)
            rs = np.linalg.norm(s["inertial"], axis=1)
            dip = max(0.0, (RE - rs.min()) / RE)
            worst = max(worst, dip)
            miss = np.linalg.norm(s["inertial"][-1] - o["launch"]["r"]) / RE
            print(f"  {site:4s} {v:7.1f} m/s e {o['e']:.4f} T {T:9.1f} s | event at R: {d['status']:7s} at "
                  f"{d['t'][-1] / T:.6f} T | stopping radius: {s['status']:7s}, dip {dip:.1e} R, miss {miss:.1e}")
    print(f"  largest dip below the ground: {worst:.2e} of R")


def landings():
    print("== 2 landings: dr = |dt| v_r (DOP853 against the conic)")
    worst = 0.0
    n = 0
    for site, kw in SITES.items():
        for h in (1.0, 10.0, 100.0, 1000.0, 8848.0):
            r0 = RE + h
            for eps in (1e-2, 1e-3, 1e-4, 1e-5, 1e-6, 1e-7):
                v = (1 - eps) * N.circular_speed(r0, GM_EARTH) - SENSE[site] * OMEGA_EARTH * r0
                o = N.launch(h, v, gm=GM_EARTH, radius=RE, omega=OMEGA_EARTH, **kw)
                if o["kind"] != "lands":
                    continue
                d = N.integrate_launch(h, v, gm=GM_EARTH, radius=RE, omega=OMEGA_EARTH, n_out=2, **kw)
                vr = abs(float(o["velocity"] @ o["landing"]) / RE)
                dr = abs(d["landing"]["time"] - o["time"]) * vr / r0
                worst = max(worst, dr)
                n += 1
    print(f"  grazing landings: {n}, largest dr {worst:.2e} of r0")
    worst2, n2 = 0.0, 0
    for site, kw in SITES.items():
        for h in (8848.0, 400e3, 35786e3, 100000e3):
            for v in np.arange(0.0, 20001.0, 250.0):
                o = N.launch(h, v, gm=GM_EARTH, radius=RE, omega=OMEGA_EARTH, **kw)
                if o["kind"] != "lands":
                    continue
                d = N.integrate_launch(h, v, gm=GM_EARTH, radius=RE, omega=OMEGA_EARTH, n_out=2, **kw)
                vr = abs(float(o["velocity"] @ o["landing"]) / RE)
                worst2 = max(worst2, abs(d["landing"]["time"] - o["time"]) * vr / (RE + h))
                n2 += 1
    print(f"  landings of the 250 m/s grid: {n2}, largest dr {worst2:.2e} of r0")


def near_parabolic():
    print("== 3 nearly parabolic orbits: the return after one period and the energy error")
    worst = 0.0
    for site, h, v in [("east", 0.0, 10.5e3), ("east", 0.0, 10.6e3), ("east", 0.0, 10.7e3), ("pole", 0.0, 11.1e3),
                       ("pole", 0.0, 11.17e3), ("pole", 8848.0, 11.1e3), ("west", 8848.0, 11.5e3),
                       ("east", 8848.0, 10.5e3), ("east", 400e3, 10.0e3), ("west", 35786e3, 6.5e3)]:
        kw = SITES[site]
        o = N.launch(h, v, gm=GM_EARTH, radius=RE, omega=OMEGA_EARTH, **kw)
        T = o["period"]
        d = N.integrate_launch(h, v, gm=GM_EARTH, radius=RE, omega=OMEGA_EARTH, t_end=T, n_out=2,
                               stop_radius=RE * (1 - 1e-9), **kw)
        p, r0 = d["inertial"][-1], o["launch"]["r"]
        miss = np.linalg.norm(p - r0) / np.linalg.norm(r0)
        gv, w = d["ground_v"][-1], OMEGA_EARTH * T
        vin = np.array([math.cos(w) * gv[0] - math.sin(w) * gv[1], math.sin(w) * gv[0] + math.cos(w) * gv[1], gv[2]])
        vin += OMEGA_EARTH * np.array([-p[1], p[0], 0.0])
        v0 = float(np.linalg.norm(o["launch"]["v"]))
        eps = abs((0.5 * vin @ vin - GM_EARTH / np.linalg.norm(p)) - o["energy"]) / (0.5 * v0 * v0)
        worst = max(worst, eps)
        amp = 0.5 * v0 * v0 / abs(o["energy"])
        pred = 1.5 * T * eps * amp * v0 / np.linalg.norm(r0)
        tol = 1e-6 + 1.5 * T * 1e-11 * amp * v0 / np.linalg.norm(r0)
        print(f"  {site:4s} h {h:9.0f} m {v:7.0f} m/s e {o['e']:.4f} T {T / 86400:7.2f} d: miss {miss:.1e} of r0, "
              f"energy error {eps:.1e} of v0^2/2, amplification {amp:4.0f}, predicted {pred:.1e}, the world's "
              f"tolerance {tol:.1e}")
    print(f"  largest energy error: {worst:.2e} of v0^2/2")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.parse_args()
    grazing_orbits()
    landings()
    near_parabolic()


if __name__ == "__main__":
    main()
