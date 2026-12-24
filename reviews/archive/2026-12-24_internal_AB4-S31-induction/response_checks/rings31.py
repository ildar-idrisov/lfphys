# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The processed ring bench: the bar's motion at the hand's stop, +2 s and at the end of the run, the largest values and the
messages, from the world's own runs (R-W31's F-1, F-2, F-4, F-14).
usage: PYTHONPATH=visualizations:lfphys python3 rings31.py [--help]"""
import argparse
import math

import numpy as np

argparse.ArgumentParser(description=__doc__).parse_args()

from s31_induction import viz as VZ  # noqa: E402
from s31_induction.engine import kit  # noqa: E402


def world(**o):
    p, e = VZ.SCHEMA.resolve("rings", o)
    assert not e, e
    ms = []
    w = VZ.Simulation(p, 1, lambda m, b=None: ms.append(m))
    w.header()
    w.advance(w.t_end)
    return w, ms


print("R, ohm", kit.ring_R(), "L, H", kit.ring_L(), "I, g cm2", 1e7 * kit.bar_inertia())
for mv in ("in", "out"):
    for v in (0.2, 1.0):
        w, ms = world(ring="closed", ring_move=mv, ring_v=v)
        r = w.r

        def at(t):
            return round(math.degrees(np.interp(t, r["t"], r["alpha"])), 3), round(float(np.interp(t, r["t"], r["omega"])), 5)

        big = lambda k, s=1.0: round(s * float(np.max(np.abs(r[k]))), 4)  # noqa: E731
        print(f"{mv} {v} m/s: hand's stop {w.T1:.4f} s, run's end {w.t_stop:.4f} s; (deg, rad/s) at the stop", at(w.T1) if w.stopped else None,
              "+2 s", at(w.T1 + 2) if w.T1 + 2 <= w.t_stop else None, "end", at(w.t_stop))
        print("   max: i, A", big("i"), "omega, rad/s", big("omega"), "torque, uN m", big("torque", 1e6), "Ek, uJ", big("kinetic", 1e6),
              "; hand's work, uJ", round(1e6 * float(r["work_hand"][-1]), 1), "heat, uJ", round(1e6 * float(r["heat_ring"][-1]), 1),
              "Ek end, uJ", round(1e6 * float(r["kinetic"][-1]), 3), "ledger", float(np.max(np.abs(r["residual"]))) / w.scale)
        for m in ms:
            if m["type"] == "event" or (m["type"] == "check" and m["id"] in ("swing", "skin")):
                print("   ", m.get("id"), m.get("value"), m.get("unit"), "|", m.get("note") or m.get("text"), "|", m.get("label", ""))
