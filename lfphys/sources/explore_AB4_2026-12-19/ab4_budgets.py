# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""AB4 design (2026-12-19): the atlases' sizes and CPU, estimated from measured rates.

Every proposed atlas of the design (§9) is sized as points x (kB per point) and costed as points x (CPU s per point).
The rates are taken from a measured analogue: an atlas of a built world read from its index.json in the local
recordings (visualizations/recordings/<world>/index.json: bytes_gz, points, cpu_s), or from visualizations/RULES.md
§10's measured values for worlds not built here, or from a timing made by this script on the engine (a pendulum's
60 s with drag; a driven spring to its steady state; a prism's trace), each named in the output. The result is an
*estimate* (the world steps measure their own); the CI's record job runs a world in its own matrix entry with
--jobs 4 and a 340 min timeout, so the wall time is CPU / 4 at this host's speed and up to twice that on a slower
runner.

Run (Docker, the repository read-only at /lf, this folder writable at /out):
  docker run --rm --name lf-ab4-d-budget --cpus 4 --cpuset-cpus 0-3 --memory 4g -e LFPHYS_NO_GPU=1 \
    -e PYTHONPATH=/lf/visualizations:/lf/visualizations/server:/lf/lfphys --user "$(id -u):$(id -g)" -e HOME=/tmp \
    -e PYTHONDONTWRITEBYTECODE=1 -v "$PWD:/lf:ro" -v "$PWD/lfphys/sources/explore_AB4_2026-12-19:/out" lfphys-viz \
    python3 /out/ab4_budgets.py --out /out/ab4_budgets.txt
"""
import argparse
import json
import math
import os
import sys
import time

import numpy as np
from scipy import integrate

from lfphys.core.mechanics import drag as mdrag
from lfphys.theories.models.drag_quadratic import cd_standard

OUT = []


def say(*a):
    s = " ".join(str(x) for x in a)
    OUT.append(s)
    print(s, flush=True)


def measured(rec_dir):
    """kB per point and CPU s per point of every local atlas (index.json)."""
    rates = {}
    for w in sorted(os.listdir(rec_dir)):
        p = os.path.join(rec_dir, w, "index.json")
        if not os.path.exists(p):
            continue
        d = json.load(open(p))
        for a in d.get("atlases", []):
            n = a.get("points") or 0
            if n:
                aid = a.get("id") or a.get("atlas")
                rates[f"{w}:{aid}"] = (a["bytes_gz"] / n / 1e3, a.get("cpu_s", 0.0) / n, n)
    return rates


def time_pendulum():
    """One Explore point of S12: 60 s of a 1 m pendulum from 45 deg with the bob's drag (cd_standard), 30 samples/s."""
    rho, nu = mdrag.air(20.0)["rho"], mdrag.air(20.0)["nu"]
    l, d, g = 1.0, 0.0254, 9.8157
    A = math.pi * d * d / 4
    m = 7850 * math.pi * d ** 3 / 6

    def rhs(t, y):
        v = l * abs(y[1])
        re = max(v * d / nu, 1e-9)
        tau = 0.5 * rho * float(cd_standard(re)) * A * v * v * l
        return [y[1], (-m * g * l * math.sin(y[0]) - math.copysign(tau, y[1])) / (m * l * l)]
    t0 = time.process_time()
    integrate.solve_ivp(rhs, (0, 60), [math.radians(45), 0], method="DOP853", rtol=1e-10, atol=1e-13,
                        t_eval=np.linspace(0, 60, 1801))
    return time.process_time() - t0


def time_resonance_frame():
    """One frame of S12's «Resonance» axis: a driven spring with a quadratic damper integrated to its steady state
    (400 drive periods at 1.6 Hz)."""
    m, k, c, Y = 0.1, 10.0, 5.53e-3, 0.005
    w = math.sqrt(k / m)

    def rhs(t, s):
        return [s[1], (-c * abs(s[1]) * s[1] - k * (s[0] - Y * math.cos(w * t))) / m]
    t0 = time.process_time()
    integrate.solve_ivp(rhs, (0, 400 * 2 * math.pi / w), [0, 0], method="DOP853", rtol=1e-10, atol=1e-13)
    return time.process_time() - t0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rec", default="/lf/visualizations/recordings", help="the local recordings (index.json files)")
    ap.add_argument("--out", default=None, help="write the output here as well as to stdout")
    a = ap.parse_args()
    say("AB4 design 2026-12-19: ab4_budgets.py")
    R = measured(a.rec)
    for k in ("s03_projectile:explore", "s36_lenses:explore", "s36_lenses:lab.far", "u34_orbits:explore",
              "u34_orbits:lab.periods", "u35_optics_bench:explore", "u35_optics_bench:lab.malus",
              "u35_optics_bench:coatings", "u32_double_slit:explore", "s32_ac_filter:explore", "s32_ac_filter:lab.tau"):
        if k in R:
            say(f"   measured {k:28s}: {R[k][0]:7.1f} kB/point, {R[k][1]:8.2f} s CPU/point ({R[k][2]} points)")
    tp = time_pendulum()
    tr = time_resonance_frame()
    say(f"   timed here: one S12 pendulum point (60 s, drag) {tp:.2f} s CPU; one resonance frame (400 periods) {tr:.2f} s")
    # RULES.md §10's measured values (worlds not built in this checkout): S27 Explore 112 points 1.01 MB, 154 s for
    # the whole world; S46 «Resonance» 48 points 4.32 MB; S25 «Connections» 396 built points 0.92 MB.
    r_s27 = (1010 / 112, 154 / 300)
    r_s46res = (4320 / 48, 1.8 * 3600 * 0.4 / 48)
    rows = [
        # world, atlas, points, kB/pt, CPU s/pt, basis
        ("s12", "explore pendulum", 48, r_s27[0] * 1.5, tp, "S27 Explore (60 s series) x1.5 (angle, energy, drag); CPU timed"),
        ("s12", "explore spring", 18, r_s27[0], tp, "as the pendulum"),
        ("s12", "explore resonance (41 frequencies)", 9, 41 * 1.5, 41 * tr, "41 frames of ~1.5 kB; CPU 41 timed frames"),
        ("s12", "lab T(l), g", 72, R["s03_projectile:explore"][0], tp, "s03 Explore rate"),
        ("s12", "lab spring k", 36, R["s03_projectile:explore"][0], tp, "s03 Explore rate"),
        ("s12", "recordings (3)", 1, 400, 30, "u34's story 317 kB / 800 frames: ~0.4 MB"),
        ("s04", "explore conical", 18, r_s27[0] * 1.5, 3 * tp, "a 3-D path, 30 s; CPU 3x the pendulum"),
        ("s04", "explore cut thread", 16, R["s03_projectile:explore"][0], 0.5, "a projectile (s03)"),
        ("s04", "lab F = m v^2 / r", 32, r_s27[0], 3 * tp, "readouts only"),
        ("s04", "recordings (2)", 1, 150, 10, "s03's recordings 20-44 kB, two"),
        ("s11", "explore cannon", 72, R["u34_orbits:explore"][0] * 0.5, 0.5, "u34 Explore x0.5 (one body, Newtonian)"),
        ("s11", "lab Kepler III", 18, R["u34_orbits:lab.periods"][0], 0.2, "u34 lab.periods"),
        ("s11", "lab real satellites", 12, 5, 0.1, "a table of computed orbits"),
        ("s11", "recordings (2)", 1, 600, 10, "u34 story + mercury"),
        ("s34", "explore disc (reflection)", 27, R["u35_optics_bench:explore"][0], 1.0, "u35 Explore"),
        ("s34", "explore plane-mirror image", 12, R["s36_lenses:explore"][0] * 0.5, 0.5 * R["s36_lenses:explore"][1],
         "S36 strip x0.5 (fewer planes)"),
        ("s34", "explore concave mirror (strip)", 30, R["s36_lenses:explore"][0], R["s36_lenses:explore"][1],
         "S36 Explore «Lens and screen»"),
        ("s34", "lab reflection + image + f", 40, R["u35_optics_bench:lab.malus"][0], 0.5 * R["s36_lenses:lab.far"][1],
         "u35 lab rate; f part like S36 lab.far"),
        ("s34", "recordings (2)", 1, 400, 300, "S36 flash 191 kB, 119 s"),
        ("s37", "explore prism", 50, 15, 2.0, "a spectrum image 64x16 rgb6 + rays (estimate)"),
        ("s37", "explore colour and filters", 20, 10, 1.0, "small images (estimate)"),
        ("s37", "explore rainbow", 12, 20, 5.0, "angles, ray paths, a sky strip (estimate)"),
        ("s37", "lab dispersion", 40, 8, 1.0, "readouts (estimate)"),
        ("s37", "recordings (2)", 1, 300, 60, "estimate"),
        ("s38", "explore slits", 36, 20, 5.0, "a screen strip 256 rgb6 + profile (estimate)"),
        ("s38", "explore gratings", 24, 15, 120.0, "orders and efficiencies; RCWA per wavelength (estimate)"),
        ("s38", "explore soap film (axis)", 4, 60, 20.0, "an axis over thickness (estimate)"),
        ("s38", "explore polarisers", 12, R["u35_optics_bench:lab.malus"][0], 0.2, "u35 lab.malus"),
        ("s38", "lab wavelength, Young, Malus", 80, 8, 2.0, "readouts (estimate)"),
        ("s38", "recordings (2)", 1, 300, 30, "estimate"),
        ("s31", "explore magnet and coil", 60, R["s32_ac_filter:explore"][0], 20.0,
         "s32 Explore rate (scope traces); CPU a circuit transient + table lookups"),
        ("s31", "explore Lenz rings", 8, 15, 30.0, "estimate"),
        ("s31", "explore pipe", 8, 10, 60.0, "a 2-D axisymmetric eddy integral per step (estimate)"),
        ("s31", "explore generator", 18, R["s32_ac_filter:explore"][0], 20.0, "s32 Explore rate"),
        ("s31", "lab induction", 60, 8, 20.0, "readouts (estimate)"),
        ("s31", "linkage tables (once)", 1, 0, 3 * 130.0, "ab4_induction.py: three coils' tables in ~6.5 min"),
        ("s31", "recordings (2)", 1, 200, 60, "estimate"),
        ("s08", "explore lever", 30, 5, 0.5, "static readouts (estimate)"),
        ("s08", "explore pulleys", 24, 5, 0.5, "estimate"),
        ("s08", "explore incline (time)", 24, r_s27[0], 2.0, "a 10 s series with stick-slip events (estimate)"),
        ("s08", "labs (3)", 120, 4, 0.5, "readouts (estimate)"),
        ("s08", "recordings (1)", 1, 150, 10, "estimate"),
    ]
    tot = {}
    say("-- per atlas: world | atlas | points | kB/point | MB | CPU s/point | CPU h | basis")
    for w, at, n, kb, cpu, basis in rows:
        mb = n * kb / 1e3
        h = n * cpu / 3600
        t = tot.setdefault(w, [0.0, 0.0, 0.0])
        t[0] += mb
        t[1] += h
        t[2] = max(t[2], mb)
        flag = " (over the 6 MB atlas target)" if mb > 6 else ""
        say(f"   {w} | {at:36s} | {n:4d} | {kb:7.1f} | {mb:6.2f}{flag} | {cpu:8.2f} | {h:6.3f} | {basis}")
    say("-- per world (the 12 MB target per world; the CI wall at --jobs 4, x1 and x2 of this host)")
    for w, (mb, h, big) in tot.items():
        say(f"   {w}: {mb:5.2f} MB (largest atlas {big:.2f} MB); {h:6.3f} h CPU; CI wall {60 * h / 4:6.1f} - "
            f"{120 * h / 4:6.1f} min of 340")
    say(f"   all eight: {sum(v[0] for v in tot.values()):.1f} MB, {sum(v[1] for v in tot.values()):.2f} h CPU")
    if a.out:
        with open(a.out, "w") as f:
            f.write("\n".join(OUT) + "\n")


if __name__ == "__main__":
    sys.exit(main())
