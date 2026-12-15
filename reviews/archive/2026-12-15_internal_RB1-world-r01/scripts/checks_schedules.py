# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review R-W (r01): the schedules no test runs — a switch OFF and a static flux in the world of one run in time
(``RunSimulation``, which does not branch), and the same through ``bench.Family`` (whose make_branches must start a
switch-off at t = 0, the builder's fixed bug); plus the branch step of every switch time of the screens.

S1  tiny geometry (the world's test geometry), Phi_1 = Phi_0/4: the family with a switch on and a switch off at the
    passage and a ramp of 1 d/v; every member's branch step (on/ramp branched, off from the start); F(on) + F(off) = 1
    to the order of the TDSE - LI departure; the line integral's F(on) + F(off) = 1 exactly;
S2  the run in time with schedule "off" at the passage and "static": F against the family's (two routes), the checks;
S3  every switch time and ramp of the three screens at the full geometry: where the knot falls inside its step
    (k/dt - floor), i.e. how far from a step boundary (the branch is then not affected by the 1e-9 nudge of
    ``bench.branch_step``).

Usage (Docker, snapshot at /lf):  python checks_schedules.py
"""
import argparse
import math

import numpy as np

argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()

from lfviz import registry  # noqa: E402

B = __import__("r01_ab_switch_2d.engine.bench", fromlist=["Family"])
MOD = __import__("r01_ab_switch_2d.viz", fromlist=["Simulation"])
LI = __import__("lfphys.theories.approx.ab_line_integral", fromlist=["shift"])
VIZ = registry.load("r01_ab_switch_2d")
TINY = {"a": 1.5, "d": 4.0, "w": 1.0, "L": 8.0, "sigma_x": 2.5, "sigma_z": 2.0, "lead": 2.5}

print("S1. the family: on, off and a ramp at the passage (tiny geometry, Phi0/4)")
geo = B.Geometry(TINY["a"], TINY["d"], TINY["w"], TINY["L"], TINY["sigma_x"], TINY["sigma_z"], 0.2, edge=0.2,
                 lead=TINY["lead"])
specs = [("on", B.schedule("switch", 0.25, geo, ts_dv=0.0), "on"), ("off", B.schedule("off", 0.25, geo, ts_dv=0.0), "off"),
         ("ramp", B.schedule("ramp", 0.25, geo, tau_dv=1.0), "ramp")]
log = []
fam = B.Family(geo, 0.25, specs, comp_keys=("on", "off"), log=log.append)
fam.run()
res = fam.analyse()
for line in log:
    print("   ", line)
for n in ("on", "off", "ramp"):
    m = fam.runs[n]
    r = res["members"][n]
    print(f"  {n:5s} branched_at {m.branched_at:5d}  F {r['F']:.6f}  F_li {r['F_li']:.6f}  V/V0 {r['V_rel']:.5f}  "
          f"F_err {r.get('F_err', float('nan')):.2e}")
Fon, Foff = res["members"]["on"]["F"], res["members"]["off"]["F"]
Lon, Loff = res["members"]["on"]["F_li"], res["members"]["off"]["F_li"]
print(f"  F(on) + F(off) = {Fon + Foff:.6f} (line integral {Lon + Loff:.9f}); static F {res['members']['static']['F']:.6f}")

print("\nS2. the run in time: schedule off at the passage, and static (tiny geometry, Phi0/4)")
for sched, extra in (("off", {"ts_dv": 0.0}), ("static", {})):
    params, errors = VIZ["schema"].resolve("at_passage", {**TINY, "n_bohm": 100, "n_tracks": 10, "schedule": sched,
                                                          **extra})
    assert not errors, errors
    msgs = []
    run = MOD.Simulation(params, 1, lambda m, b=None: msgs.append(m))
    run.header()
    run.after_header()
    t = 0.0
    while not run.done:
        t += 20 * run.pair * run.tunit
        run.advance(t)
    rr = [m for m in msgs if m.get("type") == "r01_result"][-1]
    bad = [(m["id"], m.get("value")) for m in msgs if m.get("type") == "check" and not m.get("info")
           and m.get("ok") is False]
    ref = res["members"]["off"]["F"] if sched == "off" else res["members"]["static"]["F"]
    print(f"  {sched:6s}: F {rr['F']:.6f} (the family's {ref:.6f}, difference {rr['F'] - ref:+.2e}), V/V0 "
          f"{rr['V_rel']:.5f}, F_li {rr['F_li']:.6f}, F_static {rr.get('F_static')}, failed checks {bad}")

print("\nS3. the screens' switch knots inside their steps (full geometry, lead 4.5 d, dt = 0.1/E0)")
dt = B.DT_E0 / B.E0
for sz in (10.0, 5.0, 2.5):
    for d in (8.0, 4.0):
        if d == 4.0 and sz != 2.5:
            continue
        g = B.Geometry(2.0, d, 2.0, 30.0, 8.0, sz, 0.2, edge=0.2, lead=4.5)
        fr = []
        for x in B.SWITCHES_DV:
            k = B.first_knot(B.schedule("switch", 0.25, g, ts_dv=x))
            fr.append((k / dt) % 1.0)
        for c, x in [(2 * dt, x) for x in B.RAMPS_DV]:
            k = B.first_knot(B.schedule("ramp", 0.25, g, tau_dv=x))
            fr.append((k / dt) % 1.0)
        fr = np.array(fr)
        print(f"  sigma_z {sz:4g}, d {d:g}: t_pass {g.t_pass:.4f}; the knots' fractional step: min distance to a step "
              f"boundary {np.min(np.minimum(fr, 1 - fr)):.3e} (of a step)")
