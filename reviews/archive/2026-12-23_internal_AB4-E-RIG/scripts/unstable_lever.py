# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review R-RIG: Lever.release with its default stops (None) on LD 342 60's «unstable equilibrium» (weights hung
above the centre line, the sheet: «it moves until a stable position is reached (rotation by 180°)»).
Run: python scripts/unstable_lever.py --out out/unstable_lever.txt"""
import argparse
import math

from lfphys.core.mechanics import rigid as R

G = 9.80665


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    L = []
    lev = R.Lever(R.Bar(0.2, 1.04, (0.0, 0.0)), R.Pivot(threshold=0.002),
                  [R.Weight(-0.2, 0.1, 0.03), R.Weight(0.2, 0.1, 0.03)], g=G)
    run = lev.release(0.05, 20.0)
    th, om, Q = run.at(run.events[-1][1])
    L.append(f"weights 3 cm above the centre line, released at 0.05 rad, stops=None: events "
             f"{[(e[0], round(e[1], 4), round(e[2], 4)) for e in run.events]}; rest {run.rest}")
    seg = run.segs[-1]
    om_end = float(seg.y[1, -1])
    L.append(f"   the rate just before the last event {om_end:.4f} rad/s, kinetic energy "
             f"{0.5*lev.inertia*om_end**2*1000:.3f} mJ, taken by the default «stop» at pi (no stop on a real lever)")
    L.append(f"   ledger after the stop (t 20 s): balance {run.ledger(20.0)['balance']*1000:.3f} mJ (the lost kinetic "
             f"energy is in no term)")
    run2 = lev.release(0.05, 20.0, stops=(-10.0, 10.0))
    L.append(f"   with stops (-10, 10): events {[(e[0], round(e[1], 3), round(e[2], 4)) for e in run2.events][:6]} ...; "
             f"rest {run2.rest} (pi = {math.pi:.4f})")
    print("\n".join(L))
    if a.out:
        open(a.out, "w").write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
