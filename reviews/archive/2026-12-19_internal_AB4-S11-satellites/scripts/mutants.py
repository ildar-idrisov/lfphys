# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review R-S11: mutants of E-SAT's and W11's code, one at a time, on a COPY of the repository (never on the reviewed
snapshot: the script refuses a root that holds ``reviews/``).

Each mutant is one exact text replacement (it must occur once); the script applies it, runs the given tests with
``pytest -x`` (stop at the first failure), restores the file byte for byte and prints KILLED (a test failed) or
SURVIVED. ``quick`` world tests deselect the 144-point Explore sweep (about 90 s); ``full`` keeps it.

Usage (Docker, the copy mounted read-write at /lf):
    python mutants.py --root /lf --list
    python mutants.py --root /lf --only E1 [E2 ...]
"""
import argparse
import subprocess
import sys
from pathlib import Path

NEWTON = "lfphys/lfphys/theories/approx/newton.py"
DATA = "lfphys/lfphys/core/data.py"
FLIGHT = "visualizations/s11_satellites/engine/flight.py"
VIZ = "visualizations/s11_satellites/viz.py"
T_ENG = ["lfphys/tests/test_newton_launch.py"]
T_WQ = ["visualizations/s11_satellites/tests", "--deselect",
        "visualizations/s11_satellites/tests/test_s11_satellites.py::test_every_point_ends_with_every_check[explore]"]
T_WF = ["visualizations/s11_satellites/tests"]

MUTANTS = {
    # --- the engine (E-SAT) -------------------------------------------------------------------------------------------
    "E1": ("launch_state: north flipped (a shared convention of both methods)", NEWTON,
           "    north = np.array([-math.sin(lat), 0.0, math.cos(lat)])\n    r = (R + h) * up",
           "    north = np.array([math.sin(lat), 0.0, -math.cos(lat)])\n    r = (R + h) * up", T_ENG + T_WQ),
    "E2": ("launch_state: the frame's velocity westward", NEWTON,
           "    v_frame = w * (R + h) * math.cos(lat) * east", "    v_frame = -w * (R + h) * math.cos(lat) * east", T_ENG),
    "E3": ("conic_flight: the ground frame turned the wrong way", NEWTON,
           "    rg = _rot_z(-w * t, r1)", "    rg = _rot_z(w * t, r1)", T_ENG),
    "E4": ("conic_flight: east_angle adds omega t", NEWTON,
           '        "east_angle": dlon - w * t,', '        "east_angle": dlon + w * t,', T_ENG),
    "E5": ("integrate_launch: Coriolis sign flipped", NEWTON,
           "k * x + 2.0 * w * vy + w * w * x, k * yy - 2.0 * w * vx + w * w * yy",
           "k * x - 2.0 * w * vy + w * w * x, k * yy + 2.0 * w * vx + w * w * yy", T_ENG),
    "E6": ("integrate_launch: centrifugal term dropped", NEWTON,
           "k * x + 2.0 * w * vy + w * w * x, k * yy - 2.0 * w * vx + w * w * yy",
           "k * x + 2.0 * w * vy, k * yy - 2.0 * w * vx", T_ENG),
    "E7": ("kepler_period: the orbiting body's GM ignored", NEWTON,
           "    return 2.0 * math.pi * math.sqrt(a ** 3 / mu)\n",
           "    return 2.0 * math.pi * math.sqrt(a ** 3 / (mu - float(gm_body)))\n", T_ENG),
    "E8": ("conic_flight: apoapsis for e >= 1/2 with (mu - mu e)", NEWTON,
           "else (mu + disc) / (-2.0 * E))", "else (mu - disc) / (-2.0 * E))", T_ENG),
    "E9": ("conic_flight: a perigee within 1e-6 R (6 m) below the ground counts as grazing", NEWTON,
           "    grazing = r_peri >= R * (1.0 - SURFACE_RTOL)", "    grazing = r_peri >= R * (1.0 - 1e-6)", T_ENG + T_WQ),
    "E10": ("conic_flight: an unbound shot downward never lands", NEWTON,
            "    lands = (not grazing) and (alpha > 0 or vr < 0.0)", "    lands = (not grazing) and (alpha > 0)", T_ENG),
    "E11": ("conic_flight: ground impact angle sign", NEWTON,
            '"impact_angle_ground": math.atan2(-vgr,', '"impact_angle_ground": math.atan2(vgr,', T_ENG),
    "E12": ("_stumpff: 3 series terms instead of 12", NEWTON, "        for k in range(12):", "        for k in range(3):",
            T_ENG + T_WQ),
    "E13": ("conic_flight: east_angle without the half-turn unwrapping", NEWTON,
            "        n_half = math.floor(angle / math.pi)", "        n_half = 0", T_ENG),
    "E14": ("launch_state: the launch point mirrored to the other hemisphere (shared by both methods)", NEWTON,
            "    up = np.array([math.cos(lat), 0.0, math.sin(lat)])\n    east = np.array([0.0, 1.0, 0.0])\n"
            "    north = np.array([-math.sin(lat), 0.0, math.cos(lat)])",
            "    up = np.array([math.cos(lat), 0.0, -math.sin(lat)])\n    east = np.array([0.0, 1.0, 0.0])\n"
            "    north = np.array([math.sin(lat), 0.0, math.cos(lat)])", T_ENG + T_WQ),
    "E15": ("integrate_launch: starts from the inertial velocity in the turning frame", NEWTON,
            '    y0 = np.concatenate([st["r"], st["v_ground"]])', '    y0 = np.concatenate([st["r"], st["v"]])', T_ENG),
    "E16": ("conic_flight: the landing's true anomaly sign", NEWTON,
            "    f1 = math.atan2(h * vr1 / mu, h * h / (mu * R) - 1.0)",
            "    f1 = math.atan2(-h * vr1 / mu, h * h / (mu * R) - 1.0)", T_ENG),
    "E17": ("launch_state: elevation measured below the horizon", NEWTON,
            " + math.sin(el) * up)\n    v_frame", " - math.sin(el) * up)\n    v_frame", T_ENG),
    # --- the data -----------------------------------------------------------------------------------------------------
    "D1": ("EARTH_NASA j2 digits transposed", DATA, '"j2": 1082.63e-6', '"j2": 1082.36e-6', T_ENG),
    "D2": ("GALILEAN_NASA Io inclination 0.04 -> 0.4 (not used)", DATA, '"i": 0.04, "e": 0.004}', '"i": 0.4, "e": 0.004}',
           T_ENG + T_WQ),
    "D3": ("MOON_NASA perigee 0.3633 -> 0.3663 (not used)", DATA, '"perigee": 0.3633e9', '"perigee": 0.3663e9',
           T_ENG + T_WQ),
    "D4": ("MEAN_ELEMENTS_JPL Callisto omega 43.8 -> 48.3 (not used)", DATA, '"omega": 43.8,', '"omega": 48.3,',
           T_ENG + T_WQ),
    "D5": ("SATELLITE_GM_JPL Ganymede digits transposed", DATA, '"Ganymede": (9887.83275e9,', '"Ganymede": (9887.38275e9,',
           T_ENG),
    "D6": ("EARTH_NASA g_pole 9.832 -> 9.823 (not used)", DATA, '"g_pole": 9.832,', '"g_pole": 9.823,', T_ENG + T_WQ),
    # --- the world (W11) ----------------------------------------------------------------------------------------------
    "W1": ("SITES: east and west azimuths swapped", FLIGHT,
           '"east": {"latitude_deg": 0.0, "azimuth_deg": 90.0},\n         "west": {"latitude_deg": 0.0, "azimuth_deg": 270.0}',
           '"east": {"latitude_deg": 0.0, "azimuth_deg": 270.0},\n         "west": {"latitude_deg": 0.0, "azimuth_deg": 90.0}',
           T_WQ),
    "W2": ("a satellite's own GM left out", FLIGHT, '            self.mu = body["gm"] + sat.get("gm", 0.0)',
           '            self.mu = body["gm"]', T_WQ),
    "W3": ("the site's sense in the drawing flipped (the mountain turns the wrong way)", FLIGHT,
           "        self.site_sense = float(", "        self.site_sense = -float(", T_WQ),
    "W4": ("the air estimate at half the speed", FLIGHT, "        v = self.vn0\n        return {",
           "        v = 0.5 * self.vn0\n        return {", T_WF),
    "W5": ("the ground path turned the wrong way", FLIGHT, "            G = N.ground_frame(P, ts, self.omega)",
           "            G = N.ground_frame(P, ts, -self.omega)", T_WQ),
    "W6": ("the satellites' body spins backward in the drawing", FLIGHT, "        return self.omega * float(t)\n\n    def _time_at_radius",
           "        return -self.omega * float(t)\n\n    def _time_at_radius", T_WF),
    "W7": ("the path's sampling: 15 deg instead of 1.5 deg", FLIGHT, "> math.radians(1.5))", "> math.radians(15.0))", T_WF),
    "W8": ("the frame check's reference at the sea level radius", VIZ,
           "            ref = f.omega * (f.R + f.height) * math.cos(lat)", "            ref = f.omega * f.R * math.cos(lat)",
           T_WQ),
    "W9": ("Watch caption: 642.5 km -> 643.5 km", VIZ, "L=642.5)}", "L=643.5)}", T_WF),
    "W10": ("land_t tolerance 1e-7 -> 1e-1", VIZ, "TOL_LAND_T = 1e-7 ", "TOL_LAND_T = 1e-1 ", T_WF),
    "W11": ("lab reference 'mountain_east' computed at the pole", VIZ,
            '            fl = _lab_flights("kepler", values, "east")', '            fl = _lab_flights("kepler", values, "pole")',
            T_WQ),
    "W12": ("the nearest distance latched in 10^6 m units as 10^3", VIZ,
            '            L["r_min_j" if jup else "r_min"] = d["r"] / (1e9 if jup else 1e6)\n            if d.get("circle")',
            '            L["r_min_j" if jup else "r_min"] = d["r"] / (1e9 if jup else 1.001e6)\n            if d.get("circle")',
            T_WQ),
    "W13": ("the drawer's air note: the ball's diameter as a square root", FLIGHT,
            "        d = (6.0 * BALL_KG / (math.pi * IRON_RHO)) ** (1.0 / 3.0)",
            "        d = (6.0 * BALL_KG / (math.pi * IRON_RHO)) ** 0.5", T_WF),
}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", required=True, help="a COPY of the repository (no reviews/ folder)")
    ap.add_argument("--only", nargs="*", default=None, help="mutant ids (default: all)")
    ap.add_argument("--list", action="store_true", help="list the mutants and exit")
    ap.add_argument("--quick", action="store_true",
                    help="run the quick world tests in place of the full ones (the 144-point sweep, about 90 s, only "
                         "asserts every check's state; used for mutants that change no check)")
    a = ap.parse_args()
    if a.list:
        for k, (what, f, *_r) in MUTANTS.items():
            print(f"{k:4s} {f}: {what}")
        return 0
    root = Path(a.root)
    if (root / "reviews").exists():
        sys.exit("refused: this root holds reviews/ (the reviewed snapshot?); mutate a copy only")
    for mid in a.only or list(MUTANTS):
        what, rel, old, new, tests = MUTANTS[mid]
        if a.quick and tests is T_WF:
            tests = T_WQ
        path = root / rel
        orig = path.read_bytes()
        text = orig.decode("utf-8")
        n = text.count(old)
        if n != 1:
            print(f"{mid}: NOT APPLIED (the text occurs {n} times): {what}", flush=True)
            continue
        path.write_text(text.replace(old, new), encoding="utf-8")
        try:
            r = subprocess.run([sys.executable, "-m", "pytest", "-x", "-q", "-p", "no:cacheprovider", "--tb=line", *tests],
                               cwd=root, capture_output=True, text=True)
        finally:
            path.write_bytes(orig)
        tail = [ln for ln in r.stdout.strip().splitlines() if ln.strip()][-2:]
        state = "KILLED" if r.returncode != 0 else "SURVIVED"
        print(f"{mid}: {state:8s} {what} ({rel}) | {' / '.join(tail)[:220]}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
