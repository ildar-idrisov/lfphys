# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Response to review R-a (AB4-S11): mutants of the processed code, one at a time, on a COPY of the repository (refused
on a root that holds ``reviews/``): the review's survivors E1, E9, E14, D2, D3, D4, D6 and its W4, W8, W13 rewritten for
the changed code, and one mutant per fix (each undoes the fix or breaks it). Each is one exact replacement (it must
occur once); the given tests run with ``pytest -x``; the file is restored byte for byte. Only the tests named per
mutant run (the engine's launch tests, or the world's tests that read the changed check), so each run is short.

Usage (Docker, the copy mounted read-write at /lf):  python mutants_after.py --root /lf [--only ID ...]"""
import argparse
import subprocess
import sys
from pathlib import Path

NEWTON = "lfphys/lfphys/theories/approx/newton.py"
DATA = "lfphys/lfphys/core/data.py"
FLIGHT = "visualizations/s11_satellites/engine/flight.py"
VIZ = "visualizations/s11_satellites/viz.py"
T_ENG = ["lfphys/tests/test_newton_launch.py"]
W = "visualizations/s11_satellites/tests/test_s11_satellites.py"
T_AIR = [W + "::test_the_air_estimate_uses_the_speed_through_the_air"]
T_LIVE = [W, "-k", "live_set_ups"]
T_J2 = [W + "::test_the_jupiter_moons_published_periods_with_jupiters_flattening"]
T_LAB3 = [W + "::test_lab_part_3_states_the_moons_own_masses_against_the_clock"]

MUTANTS = {
    "E1": ("launch_state: north flipped (review: survived)", NEWTON,
           "    north = np.array([-math.sin(lat), 0.0, math.cos(lat)])\n    r = (R + h) * up",
           "    north = np.array([math.sin(lat), 0.0, -math.cos(lat)])\n    r = (R + h) * up", T_ENG),
    "E9": ("conic_flight: a perigee within 1e-6 R below the ground counts as grazing (review: survived)", NEWTON,
           "    grazing = r_peri >= R * (1.0 - SURFACE_RTOL)", "    grazing = r_peri >= R * (1.0 - 1e-6)", T_ENG),
    "E14": ("launch_state: the launch point mirrored to the other hemisphere (review: survived)", NEWTON,
            "    up = np.array([math.cos(lat), 0.0, math.sin(lat)])\n    east = np.array([0.0, 1.0, 0.0])\n"
            "    north = np.array([-math.sin(lat), 0.0, math.cos(lat)])",
            "    up = np.array([math.cos(lat), 0.0, -math.sin(lat)])\n    east = np.array([0.0, 1.0, 0.0])\n"
            "    north = np.array([math.sin(lat), 0.0, math.cos(lat)])", T_ENG),
    "D2": ("GALILEAN_NASA Io inclination 0.04 -> 0.4 (review: survived)", DATA, '"i": 0.04, "e": 0.004}',
           '"i": 0.4, "e": 0.004}', T_ENG),
    "D3": ("MOON_NASA perigee 0.3633 -> 0.3663 (review: survived)", DATA, '"perigee": 0.3633e9', '"perigee": 0.3663e9',
           T_ENG),
    "D4": ("MEAN_ELEMENTS_JPL Callisto omega 43.8 -> 48.3 (review: survived)", DATA, '"omega": 43.8,', '"omega": 48.3,',
           T_ENG),
    "D6": ("EARTH_NASA g_pole 9.832 -> 9.823 (review: survived)", DATA, '"g_pole": 9.832,', '"g_pole": 9.823,', T_ENG),
    "S2": ("S11-2 undone: the impact's radial speed from v^2 - (h/R)^2", NEWTON,
           "    vr1 = -math.sqrt(max(vr1sq, 0.0))", "    vr1 = -math.sqrt(max(v1sq - vt1 * vt1, 0.0))", T_ENG),
    "S3a": ("S11-3 undone: integrate_launch stops at R whatever the stopping radius", NEWTON,
            "        return math.sqrt(y[0] * y[0] + y[1] * y[1] + y[2] * y[2]) - R_stop",
            "        return math.sqrt(y[0] * y[0] + y[1] * y[1] + y[2] * y[2]) - R", T_ENG + T_LIVE),
    "S3b": ("S11-3 undone: no landing conditioning (LAND_DR = 0)", VIZ, "LAND_DR = 1e-10", "LAND_DR = 0.0", T_LIVE),
    "S3c": ("S11-3 (found): no energy conditioning of the return (RETURN_EPS = 0)", VIZ, "RETURN_EPS = 1e-11",
            "RETURN_EPS = 0.0", T_LIVE),
    "W4a": ("S11-1 undone: the air at the speed about the centre", FLIGHT,
            "        v = self.speed if self.cannon else 0.0", "        v = self.vn0", T_AIR),
    "W4": ("the air estimate at half the speed (review W4: survived)", FLIGHT,
           "        v = self.speed if self.cannon else 0.0", "        v = 0.5 * self.speed if self.cannon else 0.0", T_AIR),
    "W13": ("the drawer's air note: the ball's diameter as a square root (review W13: survived)", FLIGHT,
            "        d = (6.0 * BALL_KG / (math.pi * IRON_RHO)) ** (1.0 / 3.0)",
            "        d = (6.0 * BALL_KG / (math.pi * IRON_RHO)) ** 0.5", T_AIR),
    "W8": ("the frame check's reference at the sea-level radius (review W8, on the new reference)", VIZ,
           "            ref = 2.0 * math.pi * (f.R + f.height) * math.cos(lat) / SIDEREAL_DAY",
           "            ref = 2.0 * math.pi * f.R * math.cos(lat) / SIDEREAL_DAY", T_LIVE),
    "S6": ("S11-6 undone: J2 left out of the drawer's note", VIZ,
           '            T_j2 = N.oblate_circular_period(a, f.body["gm"], jup["j2"], jup["radius_equatorial"], sat["gm"])',
           '            T_j2 = N.oblate_circular_period(a, f.body["gm"], 0.0, jup["radius_equatorial"], sat["gm"])',
           T_J2),
    "S7": ("S11-7: the own-mass effect of each moon taken in days, not divisions", VIZ,
           "            own.append((1.0 - T_both / T_alone, (T_alone - T_both) / 86400.0 / div))",
           "            own.append((1.0 - T_both / T_alone, (T_alone - T_both) / 86400.0))", T_LAB3),
}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", required=True, help="a COPY of the repository (no reviews/ folder)")
    ap.add_argument("--only", nargs="*", default=None, help="mutant ids (default: all)")
    a = ap.parse_args()
    root = Path(a.root)
    if (root / "reviews").exists():
        sys.exit("refused: this root holds reviews/; mutate a copy only")
    killed = 0
    ids = a.only or list(MUTANTS)
    for mid in ids:
        what, rel, old, new, tests = MUTANTS[mid]
        path = root / rel
        orig = path.read_bytes()
        text = orig.decode("utf-8")
        n = text.count(old)
        if n != 1:
            print(f"{mid}: NOT APPLIED (the text occurs {n} times) — {what}", flush=True)
            continue
        path.write_text(text.replace(old, new), encoding="utf-8")
        try:
            r = subprocess.run([sys.executable, "-m", "pytest", "-x", "-q", "-p", "no:cacheprovider", *tests],
                               cwd=root, capture_output=True, text=True)
        finally:
            path.write_bytes(orig)
        tail = (r.stdout.strip().splitlines() or ["?"])[-1]
        res = "KILLED" if r.returncode != 0 else "SURVIVED"
        killed += r.returncode != 0
        print(f"{mid}: {res} — {what} [{tail}]", flush=True)
    print(f"{killed} of {len(ids)} killed")


if __name__ == "__main__":
    main()
