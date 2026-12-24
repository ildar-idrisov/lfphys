# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""R-W31: when the bar of Lenz's rings turns (at the hand's stop, and after it), from the world's own run. Run with visualizations
and visualizations/site on PYTHONPATH."""
import argparse
argparse.ArgumentParser(description=__doc__).parse_args()
import numpy as np, math
from s31_induction import viz as V
for mv in ("in","out"):
    for v in (0.2,1.0):
        p,e=V.SCHEMA.resolve("rings",{"ring":"closed","ring_move":mv,"v":v}); w=V.Simulation(p,1,lambda *a:None); r=w.r
        print(mv,v,"T1",w.T1,"t_stop",w.t_stop,"left",w.left,"I",w.I)
        for t in [w.T1*x for x in (0.5,0.8,0.9,1.0)]+[w.T1+x for x in (0.05,0.1,0.2,0.5,1,1.5,2)]:
            if t<=w.t_stop+1e-9:
                f=lambda k: float(np.interp(t,r["t"],r[k])); print("  t %.3f y %.3f a %.3f deg w %.4f i %.3f torque %.2f uNm Ek %.2f uJ Wh %.1f"%(t,f("y"),math.degrees(f("alpha")),f("omega"),f("i"),1e6*f("torque"),1e6*f("kinetic"),1e6*f("work_hand")))
        print("  max|i|",np.abs(r["i"]).max(),"max w",np.abs(r["omega"]).max(),"max Ek",1e6*r["kinetic"].max(),"final",math.degrees(r["alpha"][-1]),r["omega"][-1])
