# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""R-W31: the pipe's gate times with the end profile interpolated linearly (the world) and by a cubic spline. Run with
visualizations and visualizations/site on PYTHONPATH."""
import argparse
argparse.ArgumentParser(description=__doc__).parse_args()
import numpy as np
from scipy.interpolate import CubicSpline
from s31_induction import viz as V
from s31_induction.engine import worlds as W, kit
def gate(mid,tid):
    p,e=V.SCHEMA.resolve("pipe",{"tube":tid,"magnet":mid,"compare":"none"}); w=V.Simulation(p,1,lambda *a:None); R=w.runs[0]; return R["t_bot"]-R["t_top"], R["t_top"], R["vmax"], R["Rm"]
S=[("d12x12","cu10"),("d10x20","cu10"),("d10x20","cu15"),("d12x12","al10"),("d10x20","al10")]
a=[gate(*s) for s in S]
orig=np.interp
def drag(mid,tid,z_lo=0.0,z_hi=kit.TUBE_LENGTH):
    tb=kit.TUBES[tid]; q=W.TABLES["walls"][W.wall_key(mid,tid)]; k=q["k_inf"]*tb["sigma"]; c=CubicSpline(W.END_D,np.asarray(q["f"]))
    f=lambda d: 1.0 if d>=W.END_D[-1] else 0.0 if d<=W.END_D[0] else float(c(d))
    return k,(lambda s:k*max(0.0,f(s-z_lo)+f(z_hi-s)-1.0))
W.tube_drag=drag
b=[gate(*s) for s in S]
for s,x,y in zip(S,a,b): print(s,"linear %.5f cubic %.5f  t_top %.5f %.5f vmax %.4f %.4f Rm %.5f %.5f"%(x[0],y[0],x[1],y[1],x[2],y[2],x[3],y[3]))
w=W.TABLES["walls"]
for k,v in w.items(): print(k,"f at -60 mm %.2e, at +60 mm 1-%.2e; at 0: %.6f"%(v["f"][0],1-v["f"][-1],v["f"][30]))
