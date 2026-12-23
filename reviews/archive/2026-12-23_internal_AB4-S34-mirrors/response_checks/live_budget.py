# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Processing of review AB4-S34, F-1 and F-2: for the review's off-grid set-ups (and Lab part 3's), the sharpest place
as the world now gives it (F-1) and the memory estimate from the set-up's own screen positions (F-2), against the live-point
budgets of a 4 GB server (the default, half a worker's 2.4 GB: 1.2 GB) and of a 6 GB one (1.8 GB); ``limits.HEADROOM``
of each may be asked. Prints one line per set-up. Run from ``visualizations`` with the repository's PYTHONPATH:

    python3 ../reviews/archive/<this folder>/response_checks/live_budget.py
"""
import argparse

from lfviz import limits
from lfviz.errors import Refusal
from s34_mirrors import viz as VZ
from s34_mirrors import worlds as WD
from s34_mirrors.engine import bench as B

SETUPS = [("curved", {"d_mm": 110.0, "tilt": 10.0}), ("curved", {"d_mm": 130.0, "tilt": 10.0}),
          ("curved", {"d_mm": 175.0, "tilt": 10.0}), ("curved", {"d_mm": 150.0, "tilt": 10.0, "mirror": "parabolic"}),
          ("curved", {"d_mm": 110.0, "tilt": 0.0}), ("curved", {"d_mm": 150.0, "tilt": 0.0}),
          ("curved", {"d_mm": 300.0, "tilt": 0.0}), ("plane", {"d_mm": 150.0}),
          ("far", {"d_mm": 2000.0}), ("far", {"d_mm": 2000.0, "tilt": 10.0}), ("far", {"d_mm": 1500.0, "tilt": 10.0}),
          ("far", {"d_mm": 4000.0, "tilt": 10.0, "iris_mm": 12.7})]


def main():
    argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()
    for preset, over in SETUPS:
        p, err = VZ.SCHEMA.resolve(preset, over)
        assert not err, err
        b = B.build(p)
        near, best, pos, left = WD._layout(b, p, WD.ESTIMATE_SEED)
        est = WD.StripSimulation.estimate_bytes(p)[0]
        verdict = []
        for gb in (1.2, 1.8):
            try:
                limits.check_estimate(VZ.Simulation, p, budget=int(gb * limits.GIB))
                verdict.append(f"{gb} GB: fits")
            except Refusal as e:
                verdict.append(f"{gb} GB: refused «{str(e)[:90]}…»")
        cap = "over the cap" if len(pos) > B.MAX_POSITIONS else "within the cap"
        print(f"{preset} {over}: near-axis s_t {near['s_t']:.2f}; s_best {best.get('s_best')}"
              f" ({best.get('why', 'a value')}{', stops at ' + format(best['stop_at'], 'g') if 'stop_at' in best else ''});"
              f" {len(pos)} positions ({cap}), left {left}; estimate {est / limits.GIB:.2f} GB; " + "; ".join(verdict),
              flush=True)


if __name__ == "__main__":
    main()
