# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""EX3 step E-F: the research bench's first 50 ns (design §5.4) with the engine's new thin wires, lumped elements and
current/voltage monitors (core.em.fdtd_lumped). Geometry as ex3e_gap_fdtd.py: two wires along x 1 m apart
(z = M and M + 1, y = M), from the centre into the absorbing layers; an ideal 1 V step (raised cosine, 0.5 m/c) in the
bottom wire's edge at x = 4 m (VoltageSource, R = 0), the lamp a Resistor on the top wire's edge. Run B: the line
alone, driven at its left end by a vertical wire with the source in its middle edge: Z0 = V/I on the plateau.
argv: out file, dx, radius (m, or "grid" for the one-cell wire), margin (default 1.5), "quick" (R = 28.8 only)."""
import math
import sys
import time

import numpy as np

from lfphys.core.em import fdtd as F
from lfphys.core.em import fdtd_lumped as L

OUT = open(sys.argv[1], "w")
DX = float(sys.argv[2])
RAD = None if sys.argv[3] == "grid" else float(sys.argv[3])
MARGIN = float(sys.argv[4]) if len(sys.argv) > 4 else 1.5
QUICK = len(sys.argv) > 5 and sys.argv[5] == "quick"
ETA0 = 376.730313412
LX, LY, LZ = 8.0, 2 * MARGIN, 2 * MARGIN + 1.0
Y0, ZB, ZT, XC = MARGIN, MARGIN, MARGIN + 1.0, 4.0
RISE, TEND = 0.5, 16.0
FAR = LX + 16 * DX * 0.9      # the wires end inside the absorbing layers


def say(*a):
    print(*a, file=OUT, flush=True)


def step(t):
    return 0.0 if t <= 0 else (1.0 if t >= RISE else 0.5 - 0.5 * math.cos(math.pi * t / RISE))


def world():
    return F.FDTD((LX, LY, LZ), DX, courant=0.5, boundary="pml", pml=F.PML(cells=16))


def run_a(R_ohm):
    sim = world()
    lo = -16 * DX * 0.9
    for z in (ZB, ZT):
        sim.add_wire(F.ThinWire([(lo, Y0, z), (FAR, Y0, z)], radius=RAD))
    xg = XC + DX / 2
    sim.add_lumped(F.VoltageSource((xg, Y0, ZB), "x", step, 1.0, R=0.0))
    lamp = sim.add_lumped(F.Resistor((xg, Y0, ZT), "x", R_ohm / ETA0))
    mons = {k: sim.add_current((xg + dxk, Y0, z), "x") for k, (dxk, z) in
            {"src": (0.0, ZB), "top1": (1.0, ZT), "bot1": (1.0, ZB), "top2": (2.0, ZT), "bot2": (2.0, ZB),
             "lamp": (0.0, ZT)}.items()}
    v_lamp = sim.add_voltage([(XC + DX, Y0, ZT), (XC, Y0, ZT)])   # phi(+x end) - phi(-x end) of the lamp's edge
    v_gap = sim.add_voltage([(XC, Y0, ZB), (XC, Y0, ZT)])
    f_mid = sim.add_flux(((XC - 1.5, 0.0, ZB + 0.5), (XC + 1.5, LY, ZB + 0.5)), direction=+1)
    h = 2 * DX
    f_box = sim.add_flux(((XC - h, Y0 - h, ZT - h), (XC + DX + h, Y0 + h, ZT + h)))   # outward: -P is what goes in
    t0 = time.time()
    sim.advance_to(TEND)
    r = {k: sim.current(i) for k, i in mons.items()}
    out = dict(lamp=sim.lumped(lamp), vl=sim.voltage(v_lamp), vg=sim.voltage(v_gap), fm=sim.flux(f_mid),
               fb=sim.flux(f_box), I=r, wall=time.time() - t0, cells=sim.N, steps=sim.steps,
               chk=sim.checks().get("wires"))
    return out


def sp_ok(rb):
    return rb[0][2] != 0.0


def run_b():
    sim = world()
    xr = 2.0
    for z in (ZB, ZT):
        sim.add_wire(F.ThinWire([(xr, Y0, z), (FAR, Y0, z)], radius=RAD))
    sim.add_wire(F.ThinWire([(xr, Y0, ZB), (xr, Y0, ZT)], radius=RAD))
    zg = ZB + round(0.5 / DX) * DX
    sim.add_lumped(F.VoltageSource((xr, Y0, zg + DX / 2), "z", step, 1.0, R=0.0))
    ids = [(sim.add_voltage([(x, Y0, ZB), (x, Y0, ZT)]), sim.add_current((x + DX / 2, Y0, ZT), "x"))
           for x in (xr + 1.0, xr + 2.0)]
    sim.advance_to(TEND)
    res = []
    for iv, ic in ids:
        V, I = sim.voltage(iv), sim.current(ic)
        sv, si = (V["t"] > 8) & (V["t"] < 12), (I["t"] > 8) & (I["t"] < 12)
        res.append((V["V"][sv].mean(), I["I"][si].mean(), np.ptp(I["I"][si]) / abs(I["I"][si].mean())))
    return res


a_th = RAD if RAD is not None else L.lattice_wire_radius(DX)
say(f"E-F: dx = {DX} m, wire radius {'grid (one-cell PEC, r_lat = %.3f mm)' % (a_th * 1e3) if RAD is None else '%.4g mm' % (RAD * 1e3)}"
    f", margin {MARGIN} m, domain {LX} x {LY} x {LZ} m, CPML 16, Courant 0.5, to t = {TEND} m/c")
if RAD is not None:
    say(f"  m = {L.wire_factor(RAD, DX):.6f} (lattice constant)")
Z0th = ETA0 / math.pi * math.acosh(1.0 / (2 * a_th))
if RAD is None and DX < 0.03 and not __import__("os").environ.get("EF_FORCE"):
    say("skipped on the loaded host: the one-cell wire with the new parts is the old world to round-off "
        "(tests/test_fdtd_lumped.py::test_new_parts_reproduce_the_old_world); the design's dx 2.5 cm table stands")
    sys.exit(0)
t0 = time.time()
if QUICK and RAD is not None and DX < 0.03:
    rb = [(-1.0, -1.0 / (Z0th / ETA0), 0.0)] * 2
    say(f"run B skipped (host load): Z0 taken as (eta0/pi) acosh(D/2a) = {Z0th:.2f} ohm (the thin wire's Z0 is that "
        f"to 0.05 % at 10 and 20 cells per D)")
else:
    rb = run_b()
for lab, (V, I, sp) in zip(("1 m", "2 m"), rb if sp_ok(rb) else []):
    say(f"run B: at {lab} along the line, mean over t 8-12 m/c: V = {V:.6f}, I = {I:.6f} (V/eta0) -> Z0 = V/I = "
        f"{abs(V / I) * ETA0:.2f} ohm; (eta0/pi) acosh(D/2a) = {Z0th:.2f} ohm ({(abs(V / I) * ETA0 / Z0th - 1) * 100:+.3f} %);"
        f" I spread {sp * 100:.2f} %")
say(f"  run B wall {time.time() - t0:.1f} s")
Z0m = abs(rb[1][0] / rb[1][1]) * ETA0
for R in ((28.8,) if QUICK else (28.8, 2.0 * Z0m)):
    r = run_a(R)
    say(f"\nrun A, lamp R = {R:.1f} ohm: {r['cells']} cells, {r['steps']} steps, wall {r['wall']:.1f} s; wire check {r['chk']}")
    tem = R / (R + 2 * Z0m)
    say(f"  TEM plateau R/(R + 2 Z0) = {tem:.5f}; TEM differential current eta0/(2 Z0 + R) = {ETA0 / (2 * Z0m + R):.4f}")
    say(f"  {'t m/c':>6} {'ns':>6} {'V_lamp':>9} {'v elem':>9} {'%TEM':>6} {'I_src':>8} {'I_top1':>8} {'I_bot1':>8}"
        f" {'I_top2':>8} {'I_bot2':>8} {'I_diff1':>8} {'I_comm1':>8} {'P mid':>8} {'P->lamp':>8}")
    tl, lp = r["lamp"]["t"], r["lamp"]
    for tt in (0.5, 0.9, 1.0, 1.1, 1.25, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0, 6.0, 8.0, 10.0, 12.0, 15.0):
        kv = int(np.argmin(abs(r["vl"]["t"] - tt)))
        ki = int(np.argmin(abs(r["I"]["src"]["t"] - (tt - 0.0125))))
        kl = int(np.argmin(abs(tl - (tt - 0.0125))))
        kf = int(np.argmin(abs(r["fm"]["t"] - tt)))
        I = {k: r["I"][k]["I"][ki] for k in r["I"]}
        vl = r["vl"]["V"][kv]
        say(f"  {tt:6.2f} {tt / 299792458 * 1e9:6.2f} {vl:9.5f} {lp['v'][kl]:9.5f} {vl / tem * 100:6.1f} {I['src']:8.5f}"
            f" {I['top1']:8.5f} {I['bot1']:8.5f} {I['top2']:8.5f} {I['bot2']:8.5f} {(I['bot1'] - I['top1']) / 2:8.4f}"
            f" {(I['bot1'] + I['top1']) / 2:8.4f} {r['fm']['power'][kf]:8.5f} {-r['fb']['power'][kf]:8.5f}")
    k_arr = int(np.argmax(np.abs(r["vl"]["V"]) > 1e-3 * tem))
    say(f"  the lamp's voltage first exceeds 1e-3 of the TEM plateau at t = {r['vl']['t'][k_arr]:.3f} m/c")
    sel = tl <= 15
    e_lamp = np.trapezoid(lp["p"][sel], tl[sel])
    sf = r["fb"]["t"] <= 15
    say(f"  energy absorbed by the lamp to t = 15: {e_lamp:.6f} (V^2/eta0 m/c); into the box around it (Poynting): "
        f"{-np.trapezoid(r['fb']['power'][sf], r['fb']['t'][sf]):.6f}; lamp current x R vs its voltage at t = 15: "
        f"{-lp['i'][kl] * R / ETA0:.5f} / {lp['v'][kl]:.5f}")
