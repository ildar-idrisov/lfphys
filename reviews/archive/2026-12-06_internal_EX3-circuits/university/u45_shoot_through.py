"""V55 (d) / README Lab 3 «no shoot-through at a dead time of 0» checked on one inverter leg (IPA60R280CFD7, 400 V,
AN201709's gate network) at the DEVICE level (the engine's Mosfet with its gate charge: C_gs, the C_rss(V) curve,
R_G, the channel's knee), against the switch level the world uses (parts.switch_level_mosfet: the gate an RC into the
printed C_iss(400 V), no Miller plateau). A load current I_L leaves the leg's midpoint (case +: the high side
conducts, the low side then turns on into it) or enters it (case −: the low side's... the high side's body diode/channel
carries it and the low side turns on hard). Reported: the world's own measure, the largest min(i_channel,high, i_channel,low) with both channels conducting from
the bus to ground, and the charge it carries; the run's Tellegen residual."""
import sys, math, time
import numpy as np
sys.path.insert(0, "/lf/visualizations")
from lfphys.theories.approx import circuits as K
from lfphys.theories.models import circuit_devices as CD
from u45_power_electronics.engine import parts as P
from u45_power_electronics.engine import inverter as INV
from u45_power_electronics.engine.psfb import GATE, C_BUS, R_BUS

PER = 2e-6
T_SW = 1e-6          # the commutation: high side off at T_SW, low side on at T_SW + dead

def leg(level, dead, i_load):
    els = [K.VSource("VB", "bus", "0", K.DC(400.0), r_out=R_BUS), K.Capacitor("CB", "bus", "0", C_BUS),
           K.ISource("IL", "a", "0", K.DC(i_load))]
    if level == "device":
        mk = CD.DEVICES["ipa60r280cfd7"]["make"]
        wins = {"A": (0.0, T_SW), "B": (T_SW + dead, PER)}
        for q, (d, s) in {"A": ("bus", "a"), "B": ("a", "0")}.items():
            on, off = wins[q]
            drv = P.Ramps(PER, [(on, GATE["V"]), (off, 0.0)])
            els += [CD.as_element(mk(25.0), f"Q{q}", d, f"g{q}", s),
                    K.VSource(f"G{q}", f"x{q}", s, drv, r_out=GATE["R7"]),
                    P.GatePath(f"RG{q}", f"x{q}", f"g{q}", GATE["R_on"], GATE["R_off"]),
                    K.Resistor(f"Rgs{q}", f"g{q}", s, GATE["R_gs"])]
        drives = [e.w for e in els if isinstance(e, K.VSource) and isinstance(e.w, P.Ramps)]
        corners = sorted(set(c for w in drives for c in w.corners(0.4e-6, 1.6e-6)))
    else:
        m = CD.DEVICES["ipa60r280cfd7"]["make"](25.0)
        ton, toff = INV.gate_taus(m)
        gA = P.GateRC([(0.0, True), (T_SW, False)], GATE["V"], ton, toff)
        gB = P.GateRC([(0.0, False), (T_SW + dead, True)], GATE["V"], ton, toff)
        els += P.switch_level_mosfet("QA", "bus", "a", CD.DEVICES["ipa60r280cfd7"]["make"](25.0), gA)
        els += P.switch_level_mosfet("QB", "a", "0", CD.DEVICES["ipa60r280cfd7"]["make"](25.0), gB)
        corners = [T_SW, T_SW + dead]
    c = K.Circuit(); c.add(*els); c.compile()
    t0, t1 = 0.6e-6, 1.4e-6
    grid = list(np.round(t0 + np.arange(1, 1601) * 0.5e-9, 15))
    tp = P.merge_times([x for x in corners if t0 < x < t1], grid)
    tr = c.transient(t1, t0=t0, start="dc", reltol=1e-5, error_norm="states", t_points=tp)
    ch = tr.run()
    t = np.asarray(ch["t"])
    if level == "device":
        iA = np.asarray(ch["i"]["QA"])[:, 0]; iB = np.asarray(ch["i"]["QB"])[:, 0]     # drain pin currents
    else:
        tot = lambda q: sum(np.asarray(ch["i"][f"{q}.{p}"]) * s for p, s in (("ch", 1), ("oss", 1), ("bd", -1)))
        iA, iB = tot("QA"), tot("QB")
    va = np.asarray(ch["v"]["a"]); vb = np.asarray(ch["v"]["bus"])
    if level == "device":
        mA = [e for e in c.elements if e.name == "QA"][0].device; mB = [e for e in c.elements if e.name == "QB"][0].device
        x = np.asarray(ch["x"])
        cA = np.array([mA.channel(g, v)[0] for g, v in zip(x[:, c.node("QA.gi")], vb - va)])
        cB = np.array([mB.channel(g, v)[0] for g, v in zip(x[:, c.node("QB.gi")], va)])
    else:
        cA, cB = np.asarray(ch["i"]["QA.ch"]), np.asarray(ch["i"]["QB.ch"])
    # the world's own measure (viz.py _inverter: min of the two channels' currents, both conducting bus -> ground)
    through = np.where((cA > 0) & (cB > 0), np.minimum(cA, cB), 0.0)
    return t, iA, iB, va, through, tr

for level in ("switch", "device"):
    for i_load in (+6.0, -6.0):
        for dead in (0.0, 100e-9):
            t_ = time.time()
            try:
                t, iA, iB, va, thr, tr = leg(level, dead, i_load)
            except Exception as e:  # report and go on
                print(f"{level:6s} I_L {i_load:+.0f} A dead {dead*1e9:4.0f} ns: FAILED {type(e).__name__}: {str(e)[:120]}")
                continue
            k = int(np.argmax(thr))
            q = float(np.trapezoid(thr, t))
            print(f"{level:6s} I_L {i_load:+.0f} A dead {dead*1e9:4.0f} ns: largest through-current {thr.max():8.4f} A at "
                  f"{(t[k]-T_SW)*1e9:6.1f} ns, its charge {q*1e9:8.3f} nC; peak |i_A| {abs(iA).max():6.2f} A, peak |i_B| "
                  f"{abs(iB).max():6.2f} A; tellegen {tr.tellegen:.2e}; {time.time()-t_:.0f} s")
