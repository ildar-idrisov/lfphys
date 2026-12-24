# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review R-RIG: can W08 (design §4.3: Watch, Explore «Lever», «Pulleys», «Incline», Lab parts 1-3 and their ways) be
built on the E-RIG API? Each screen's grid is computed through the public API with the kit's data; what the API
refuses or lacks is printed. Run: python scripts/w08_probe.py --out out/w08_probe.txt"""
import argparse
import math
import time

import numpy as np

from lfphys.core import data_friction as DF
from lfphys.core.mechanics import rigid as R
from lfphys.theories.models import instruments_mechanical as IM

G = 9.80665
L = []


def say(s):
    L.append(s)
    print(s, flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    dyn = IM.Dynamometer("school_5n", g=G)

    say("Explore «Lever»: loads {2} x arms {6} x pivot {centre, off centre} (340 841 on 340 811, mu 0.3 assumed)")
    t0 = time.time()
    n = 0
    for W2 in (0.05, 0.10):
        for x1 in (0.04, 0.06, 0.08, 0.10, 0.12, 0.16):
            for off in (0.0, 0.05):
                lev = R.Lever(R.Bar(0.0238, 0.40, (off, 0.0)), R.Pivot(0.002, R.Friction(0.3)),
                              [R.Weight(-x1, 0.10), R.Weight(0.10, W2)], g=G)
                b = lev.band(1)
                n += b["balance"] is not None
    say(f"   {n} of 24 points have a balance and a band ({time.time()-t0:.2f} s)")

    say("Explore «Pulleys»: {fixed, movable, 2 + 2} x load {4} x pulley mass {2}, the dynamometer's reading as held")
    t0 = time.time()
    rows = 0
    for kind in ("fixed", "movable", "2+2"):
        for load in (0.05, 0.10, 0.20, 0.30):
            for mp in (0.02, 0.05):
                piv = R.Pivot(0.002, R.Friction(0.3))
                s1, s2 = R.Sheave(0.025, mp, piv), R.Sheave(0.05, 2 * mp, piv)
                tk = {"fixed": R.Tackle(fixed=[s1], g=G), "movable": R.Tackle(moving=[s1], g=G),
                      "2+2": R.Tackle(moving=[s1, s2], fixed=[s1, s2], g=G, max_load=5.0)}[kind]
                p = tk.pull(load)
                tilt = 180.0 if kind in ("fixed", "2+2") else 0.0     # pulled down: hook up
                r = dyn.read(p["F"], tilt)
                rows += 1
    say(f"   {rows} of 24 points; e.g. the last: F {p['F']:.3f} N, reading {r.text} N ({time.time()-t0:.2f} s)")

    say("Explore «Incline» (0-10 s): angle {10, 20, 30, 45} x surface {wood, felt} x load {3}, the school 5 N "
        "dynamometer along the board")
    t0 = time.time()
    worst_t, downs = 0.0, []
    for ang in (10.0, 20.0, 30.0, 45.0):
        for surf in ("wood_wood", "wood_felt"):
            for m in (0.15, 0.25, 0.35):
                ms, mk = DF.pair(surf)
                t1 = time.time()
                sl = dyn.drag(R.Incline(ang, G), R.Block(m, R.Friction(ms, mk)), 0.05, 10.0)
                worst_t = max(worst_t, time.time() - t1)
                if sl.events and sl.events[0] == ("slip", 0.0) and sl.at(1e-3)[0] < 0:
                    downs.append((ang, surf, m))
    say(f"   24 points, the slowest {worst_t:.2f} s ({time.time()-t0:.1f} s in all); runs that slide DOWN at t = 0 "
        f"by round-off: {downs}")

    say("Lab ways (design §4.3)")
    # 1. the dynamometer held at an angle on the lever
    lev = R.Lever(R.Bar(0.0238, 0.40), R.Pivot(0.002, R.Friction(0.3)),
                  [R.Weight(-0.1, 0.1), R.Pull(-0.05, 1.0, direction=30.0)], g=G)
    b = lev.band(1, "force")
    say(f"   lever, dynamometer at 30 deg: force {b['balance']:.4f} N, read {dyn.read(b['balance'], 30.0).text} N "
        f"(F cos 30 = {b['balance']*math.cos(math.radians(30)):.4f}): available")
    # 2. the movable pulley's free end pulled at an angle
    try:
        R.Tackle(moving=[R.Sheave(0.025, 0.05)], pull_angle=30.0, g=G).pull(0.1)
        say("   movable pulley, free end at 30 deg: available")
    except ValueError as e:
        say(f"   movable pulley, free end at 30 deg from the vertical: REFUSED ({e})")
    # 3. a block dragged at an angle above the board through the dynamometer
    import inspect
    sig = inspect.signature(R.Incline.drag)
    say(f"   incline drag at an angle above the board: Incline.drag{sig} — "
        f"{'available' if 'pull_angle' in sig.parameters else 'NO angle parameter (steady_pull has one)'}")
    # 4. the start's jerk read as static friction
    sl = dyn.drag(R.Incline(20.0, G), R.Block(0.15, R.Friction(*DF.pair("wood_wood"))), 0.05, 3.0)
    ts = np.linspace(0, 3, 3001)
    tr = dyn.trace(sl, ts)
    say(f"   start jerk: first slip {sl.events[0]}, the trace's highest {tr.max():.3f} N: available (trace + events)")
    # 5. the movable pulley lifted by a dynamometer: the useful and the hand's work
    tk = R.Tackle(moving=[R.Sheave(0.025, 0.05, R.Pivot(0.002, R.Friction(0.3)))], g=G)
    led = tk.lift_ledger(0.1, 0.10)
    say(f"   pulley work over 10 cm: hand {led['hand']:.4f} J, useful {led['useful']:.4f} J, block "
        f"{led['block']:.4f} J, heat {sum(led['heat']):.2e} J: available")
    # 6. the parts' titles for a world's text
    tr_ok = all(not isinstance(p["title"], str) or False for p in IM.PARTS.values())
    say(f"   PARTS titles translatable (T): {tr_ok} (INSTRUMENTS titles are T(...))")
    if a.out:
        open(a.out, "w").write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
