# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""EX2b design (2026-11-27), E34K: the designed Explore grid «Spinning hole» and the Lab part «Frame dragging» with
the instruments' rounding and lfphys.tools.stats.linear_fit (as EX2's ways). Uses u34_kerr.py's launch (imported by
path, its report written to argv[2]). Run in Docker (image lfphys-viz, PYTHONPATH=/lf/lfphys); argv[1] the report."""
import importlib.util
import math
import sys

import numpy as np

from lfphys.core.gravity import kerr
from lfphys.tools import stats as ST

spec = importlib.util.spec_from_file_location("u34_kerr_mod", __file__.replace("u34_kerr_bench.py", "u34_kerr.py"))
sys_argv = sys.argv
sys.argv = [sys_argv[0], sys_argv[2]]
K = importlib.util.module_from_spec(spec)
spec.loader.exec_module(K)          # runs u34_kerr.py once (its own report to argv[2])
sys.argv = sys_argv
out = open(sys.argv[1], "w")


def say(*a):
    print(*a, flush=True)
    print(*a, file=out, flush=True)


SPINS = [(0.0, True), (0.5, True), (0.5, False), (0.9, True), (0.9, False), (0.99, True), (0.99, False)]
say("== 1. Explore «Spinning hole»: r0 {3, 5, 7, 10, 15} x speed {1.0, 1.1} x spin and direction (7)")
for a, pro in SPINS:
    cells = []
    for r0 in (3.0, 5.0, 7.0, 10.0, 15.0):
        for k in (1.0, 1.1):
            d = K.launch(a, r0, k, pro)
            if d["kind"] == "bound":
                cells.append(f"{r0:g}/{k}: adv {d['adv_deg']:.1f} deg, ra {d['ra']:.1f}, T_r {d['T_r']:.0f}")
            elif d["kind"] == "circular":
                cells.append(f"{r0:g}/{k}: circle {'stable' if r0 > kerr.isco(a, pro) else 'unstable'}")
            else:
                cells.append(f"{r0:g}/{k}: {d['kind']}")
    say(f"   a {a} {'pro' if pro else 'retro'} (ISCO {kerr.isco(a, pro):.3f}): " + "; ".join(cells))

say("\n== 2. Lab «Frame dragging»: a 0.9, speed 1.1, ten orbits read on the fine scale (0.01 deg, error 0.005)")
R0 = [20.0, 30.0, 50.0, 100.0, 150.0, 200.0, 300.0, 500.0, 700.0, 1000.0]
rows = []
for r0 in R0:
    dp, dr, d0 = K.launch(0.9, r0, 1.1, True), K.launch(0.9, r0, 1.1, False), K.launch(0.0, r0, 1.1, True)
    rd = lambda d: round(10 * d["adv_deg"] / 0.01) * 0.01  # noqa: E731 - the turn after ten orbits, rounded
    rows.append(dict(r0=r0, p_pro=dp["p"], p_retro=dr["p"], s_pro=rd(dp), s_retro=rd(dr), s0=rd(d0), p0=d0["p"]))
for r in rows:
    say(f"   r0 {r['r0']:6.0f}: ten-orbit turns pro {r['s_pro']:.2f}, retro {r['s_retro']:.2f}, a=0 {r['s0']:.2f} deg; "
        f"p pro {r['p_pro']:.3f}, retro {r['p_retro']:.3f}")


def fit(xs, ys, sig, through0):
    xs, ys, sig = np.asarray(xs), np.asarray(ys), np.asarray(sig)
    return ST.linear_fit(xs, ys, sig, through_origin=through0) if "through_origin" in ST.linear_fit.__code__.co_varnames \
        else None


import inspect
say("   linear_fit signature:", inspect.signature(ST.linear_fit))
sig_d = math.radians(0.005 * math.sqrt(2)) / 10   # difference of two readings, per orbit (rad)
sig_1 = math.radians(0.005) / 10


def report(name, xs, ys, sig, model):
    sig = np.broadcast_to(np.asarray(sig, float), (len(xs),))
    res = ST.linear_fit(np.asarray(xs), np.asarray(ys), 0.0, sig, model=model)
    pars = ", ".join(f"{n_} {v:.5g} +- {e:.2g} (unscaled {u:.2g})" for n_, v, e, u in
                     zip(res["names"], res["params"], res["sigma"], res["sigma_unscaled"]))
    say(f"   {name}: {pars}; chi2/dof {res['chi2_dof']:.3g}")


for lo, label in ((300.0, "r0 >= 300"), (20.0, "r0 >= 20")):
    sel = [r for r in rows if r["r0"] >= lo]
    pm = [0.5 * (r["p_pro"] + r["p_retro"]) for r in sel]
    x15 = [p ** -1.5 for p in pm]
    dif = [math.radians(r["s_retro"] - r["s_pro"]) / 10 for r in sel]
    mean = [math.radians(0.5 * (r["s_retro"] + r["s_pro"])) / 10 for r in sel]
    x1 = [1 / p for p in pm]
    pro = [math.radians(r["s_pro"]) / 10 for r in sel]
    xpro = [1 / r["p_pro"] for r in sel]
    say(f"  {label} (16 pi a = {16 * math.pi * 0.9:.4f}, 6 pi = {6 * math.pi:.4f}):")
    for nm, xs, ys, sg, mdl in (("retro - pro against p^-3/2, line through 0", x15, dif, sig_d, "line0"),
                                ("mean of the two against M/p, line through 0", x1, mean, sig_d / 2, "line0"),
                                ("prograde alone against M/p, line through 0", xpro, pro, sig_1, "line0"),
                                ("prograde alone against M/p, line", xpro, pro, sig_1, "line"),
                                ("(retro - pro) p^3/2 against M/p, line", x1,
                                 [d * p ** 1.5 for d, p in zip(dif, pm)], None, "line"),
                                ("mean * p against M/p, line", x1, [m_ * p for m_, p in zip(mean, pm)], None,
                                 "line")):
        if sg is None:   # the error of y propagated from the readings (difference or mean of two)
            sg = (sig_d if "retro - pro" in nm else sig_d / 2) * np.array(pm) ** (1.5 if "retro - pro" in nm else 1.0)
        try:
            report(nm, xs, ys, sg, mdl)
        except Exception as exc:
            say(f"   {nm}: fit not run ({exc!r})")
out.close()
