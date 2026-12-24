# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""P-08: the numbers the processed S08 quotes (README, captions, STATUS), computed by the worlds; prints JSON."""
import argparse, json, math
argparse.ArgumentParser(description=__doc__).parse_args()
from s08_simple_machines import viz as VZ
from s08_simple_machines.engine import kit
from s08_simple_machines.engine.worlds import InclineWorld, LeverWorld, PulleyWorld
rd = lambda x, d=0.1: d * round(x / d)
def W(cls, preset, **o):
    p, err = VZ.SCHEMA.resolve(preset, o); assert not err, err
    msgs = []; w = cls(p, 1, lambda m, b=None: msgs.append(m)); return w, msgs
out = {}
for sf, pr in (("wood", "watch"), ("felt", "watch_felt")):
    w, _ = W(InclineWorld, pr); w.advance(10.0); m = w.frame()[0]["meas"]
    u, _ = W(InclineWorld, pr, zero="used"); u.advance(10.0); mu = u.frame()[0]["meas"]
    out["watch_" + sf] = dict(t_slip=w.t_slip, F_start=w.F_start, F_peak=w.F_peak, mean=m["F_mean"], mid=m["F_mid"],
        eta=m["eta"], eta_start=m["eta_start"], eta_used=mu["eta"], mid_used=mu["F_mid"], W=w.W,
        mid_read=rd(m["F_mid"]), start_read=rd(w.F_start), W_read=rd(w.W),
        eta_read=100*rd(w.W)*0.5/rd(m["F_mid"]), eta_start_read=100*rd(w.W)*0.5/rd(w.F_start), low=w.zero_off-w.dyn.w*0.5,
        period=sum(w.slips[i+1]-w.slips[i] for i in range(1,len(w.slips)-1))/(len(w.slips)-2))
for ang in (10.0, 20.0, 30.0, 45.0):
    for sf in ("wood", "felt"):
        for z in ("hanging", "used"):
            w, msgs = W(InclineWorld, "lab_incline", angle_deg=ang, surface=sf, zero=z); w.advance(10.0)
            m = w.frame()[0]["meas"]
            Wr, Fm, Fx = rd(m["W"]), rd(m["F_mid"]), rd(m["F_max"]); l, h = rd(m["s"], 0.001), rd(m["h"], 0.001)
            out[f"inc_{ang:g}_{sf}_{z}"] = dict(t_slip=w.t_slip, F_start=w.F_start, F_mean=m["F_mean"], F_mean_cf=m["F_mean_cf"],
               F_mean_zh=m["F_mean_zh"], F_start_cf=m["F_start_cf"], F_mid=m["F_mid"], eta=m["eta"], eta_start=m["eta_start"],
               s=m["s"], h=m["h"], read=dict(W=Wr, Fm=Fm, Fx=Fx, l=l, h=h, eta=100*Wr*h/(Fm*l) if Fm else None,
               eta_x=100*Wr*h/(Fx*l)), ind0=float(w.ind[0]), holds=w.holds_itself,
               events=[(k, round(t, 5)) for k, t in w.sl.events[:3]])
for mc in ("fixed", "movable", "tackle"):
    for mp in (20.0, 50.0):
        for z in ("used", "hanging"):
            for lg in (100.0, 200.0, 300.0):
                w, msgs = W(PulleyWorld, "lab_pulleys", machine=mc, pulley_g=mp, zero=z, load_g=lg); w.after_header()
                w.advance(0.1); m = w.frame()[0]["meas"]
                ch = {c["id"]: c for c in msgs if c.get("type") == "check"}
                out[f"pul_{mc}_{mp:g}_{z}_{lg:g}"] = dict(F=w.pl["F"], ind=w.ind, read=rd(w.ind), eta=m["eta"],
                    lost_block=m["lost_block"], lost_axle=m["lost_axle"], eta_read=100*lg*1e-3*kit.G/(w.n*rd(w.ind)) if rd(w.ind) else None,
                    axle=[ch["axle"]["note"].args["f0"], ch["axle"]["note"].args["f1"]],
                    sheave=[ch["sheave"]["note"].args["f0"], ch["sheave"]["note"].args["f1"]], hold=[m["hold_lo"], m["hold_hi"]])
for pv in ("centre", "end"):
    w, _ = W(LeverWorld, "lever", pivot=pv); w.after_header(); m = w.frame()[0]["meas"]
    out["lever_" + pv] = dict(F_pull=m["F_pull"], F_div=m["F_div"], naive=m["F_naive"], lo=m["F_lo"], hi=m["F_hi"])
print(json.dumps(out, indent=1, default=float))
