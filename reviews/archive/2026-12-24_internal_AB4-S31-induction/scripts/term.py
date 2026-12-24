# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""R-W31: how deep in the pipe the magnet is when its speed is within 10 % and 1 % of the constant one. Run with visualizations
and visualizations/site on PYTHONPATH."""
import argparse
argparse.ArgumentParser(description=__doc__).parse_args()
import numpy as np
from s31_induction import viz as V
from s31_induction.engine import kit
for mid,tid in (("d12x12","cu10"),("d10x20","cu10"),("d10x20","cu15"),("d12x12","al10"),("d10x20","al10")):
    p,e=V.SCHEMA.resolve("pipe",{"tube":tid,"magnet":mid,"compare":"none"}); R=V.Simulation(p,1,lambda *a:None).runs[0]; r=R["r"]
    vt=kit.MAGNETS[mid]["mass"]*kit.G/R["k_inf"]; f=1.0-(r["s"]-kit.MAGNETS[mid]["l"]/2)   # depth of the lower face below the top
    for tol in (0.1,0.01):
        k=np.where((np.abs(-r["v"]/vt-1)>tol)&(r["s"]>0.1))[0][-1]; print(mid,tid,"within %g%% from depth %.1f mm of the lower face, centre %.1f mm below the top, t since top gate %.1f ms"%(100*tol,1e3*f[k],1e3*(1-r["s"][k]),1e3*(r["t"][k]-R["t_top"])))
