# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""EX3 electricity design (2026-11-29), the research bench's first nanoseconds by the engine's own Maxwell solver
(lfphys.core.em.fdtd, 3-D Yee, CPML), as it is today: two parallel PEC wires along x, 1 m apart (z = 1.5 and 2.5 m,
y = 1.5 m), running from the centre into the absorbing layers on both sides (so the lines are matched, «infinitely
long», for the time computed); an ideal voltage step (a hard E_x over one cell of the bottom wire, rise 0.5 m/c,
raised cosine) at x = 4 m, the lamp a resistive cell (conductivity sigma, R = eta0 / (sigma dx)) of the top wire,
1 m above. Wires one cell thick (their equivalent radius is a property of the grid; the differential line's Z0 is
measured in run B). Probes: the lamp's voltage and current (Ampère loops of H around the wire), the wires' currents
1 m and 2 m from the centre, the Poynting flux through the mid-plane between the wires (|x - 4| < 1.5 m, the strip
where the lamp's energy can arrive across the gap) and through planes across the line at x = 5.5 and 2.5 m.
Run B: the same line, driven between the wires at its left end by a vertical PEC rod with a hard E_z cell, the line
going right into the layer: the line's own Z0 from V / I on the plateau. argv: report file, dx (default 0.05), the
lateral margin from the wires to the absorbing layer (default 1.5 m; 3 m checks that the layer does not load the line),
"quick" for the R = 28.8 ohm lamp only."""
import math
import os
import sys
import time

import numpy as np

from lfphys.core.em import fdtd as F

OUT = open(sys.argv[1], "w") if len(sys.argv) > 1 else sys.stdout
DX = float(sys.argv[2]) if len(sys.argv) > 2 else 0.05
ETA0 = 376.730313412


def say(*a):
    print(*a, file=OUT, flush=True)


MARGIN = float(sys.argv[3]) if len(sys.argv) > 3 else 1.5
LX, LY, LZ = 8.0, 2 * MARGIN, 2 * MARGIN + 1.0
Y0, ZB, ZT, XC = MARGIN, MARGIN, MARGIN + 1.0, 4.0
RISE = 0.5
TEND = 16.0


def step(t):
    t = np.asarray(t, float)
    return np.where(t <= 0, 0.0, np.where(t >= RISE, 1.0, 0.5 - 0.5 * np.cos(np.pi * t / RISE)))


def wire(sim, z, xa, xb):
    h = 0.25 * DX
    sim.add_body(F.Box((xa, Y0 - h, z - h), (xb, Y0 + h, z + h)), F.Medium.pec(), averaging="staircase")


def current_probes(sim, x, z):
    """Probes of the four H nodes around the wire's E_x edge whose centre is x (Ampère's loop of one cell)."""
    d = DX / 2
    return [sim.add_probe((x, Y0 + d, z), ("hz",)), sim.add_probe((x, Y0 - d, z), ("hz",)),
            sim.add_probe((x, Y0, z + d), ("hy",)), sim.add_probe((x, Y0, z - d), ("hy",))]


def current(sim, ids):
    a, b, c, d = (sim.probe(i) for i in ids)
    return DX * (a["hz"] - b["hz"] - c["hy"] + d["hy"])


def run_a(R_ohm):
    sim = F.FDTD((LX, LY, LZ), DX, courant=0.5, boundary="pml", pml=F.PML(cells=16))
    xg = XC + DX / 2                                   # centre of the gap edge
    h = 0.25 * DX
    # every box overlaps its ends by h, so that whether an edge lying exactly on a box's end is inside does not depend
    # on the rounding of the coordinates (at dx = 2.5 cm without it the rod and the wires did not join: an open circuit)
    for z in (ZB, ZT):
        wire(sim, z, -2.0, XC + h)
        wire(sim, z, XC + DX - h, LX + 2.0)
    sigma = ETA0 / (R_ohm * DX)
    sim.add_body(F.Box((XC - h, Y0 - h, ZT - h), (XC + DX + h, Y0 + h, ZT + h)), F.Medium(sigma=sigma),
                 averaging="staircase")
    sim.add_source(F.CurrentSource("ex", step, position=(xg, Y0, ZB), amplitude=-1.0 / DX, hard=True))
    p_lamp = sim.add_probe((xg, Y0, ZT), ("ex",))
    i_lamp = current_probes(sim, xg, ZT)
    i_src = current_probes(sim, xg, ZB)
    i_top1 = current_probes(sim, xg + 1.0, ZT)
    i_bot1 = current_probes(sim, xg + 1.0, ZB)
    i_top2 = current_probes(sim, xg + 2.0, ZT)
    i_bot2 = current_probes(sim, xg + 2.0, ZB)
    f_mid = sim.add_flux(((XC - 1.5, 0.0, ZB + 0.5), (XC + 1.5, LY, ZB + 0.5)), direction=+1)
    f_right = sim.add_flux(((XC + 1.5, 0.0, 0.0), (XC + 1.5, LY, LZ)), direction=+1)
    f_left = sim.add_flux(((XC - 1.5, 0.0, 0.0), (XC - 1.5, LY, LZ)), direction=-1)
    t0 = time.time()
    sim.advance_to(TEND)
    wall = time.time() - t0
    t = sim.probe(p_lamp)["t"]
    vl = -sim.probe(p_lamp)["ex"] * DX                # the lamp's voltage, sign as the source's
    il = current(sim, i_lamp)
    isrc = current(sim, i_src)
    it1, ib1 = current(sim, i_top1), current(sim, i_bot1)
    it2, ib2 = current(sim, i_top2), current(sim, i_bot2)
    fm, fr, fl = (sim.flux(f) for f in (f_mid, f_right, f_left))
    return dict(t=t, vl=vl, il=il, isrc=isrc, it1=it1, ib1=ib1, it2=it2, ib2=ib2, fm=fm, fr=fr, fl=fl, wall=wall,
                cells=int(np.prod(sim.shape)), steps=sim.steps)


def run_b():
    sim = F.FDTD((LX, LY, LZ), DX, courant=0.5, boundary="pml", pml=F.PML(cells=16))
    xr = 2.0
    h = 0.25 * DX
    for z in (ZB, ZT):
        wire(sim, z, xr - h, LX + 2.0)
    zg = (ZB + ZT) / 2
    sim.add_body(F.Box((xr - h, Y0 - h, ZB - h), (xr + h, Y0 + h, zg + h)), F.Medium.pec(), averaging="staircase")
    sim.add_body(F.Box((xr - h, Y0 - h, zg + DX - h), (xr + h, Y0 + h, ZT + h)), F.Medium.pec(), averaging="staircase")
    sim.add_source(F.CurrentSource("ez", step, position=(xr, Y0, zg + DX / 2), amplitude=-1.0 / DX, hard=True))
    ids = [current_probes(sim, x, ZT) for x in (xr + 1.0 + DX / 2, xr + 2.0 + DX / 2)]
    sim.advance_to(TEND)
    t = sim.probe(ids[0][0])["t"]
    return t, [current(sim, i) for i in ids]


say(f"FDTD dx = {DX} m, margin {MARGIN} m, domain {LX} x {LY} x {LZ} m, CPML 16 cells, Courant 0.5, to t = {TEND} m/c "
    f"({TEND / 299792458 * 1e9:.2f} ns); threads {os.environ.get('FDTD_THREADS', 'default')}")
tb, (ib1, ib2) = run_b()
for lab, ii in (("1 m", ib1), ("2 m", ib2)):
    sel = (tb > 8.0) & (tb < 12.0)
    say(f"run B (line driven at its end): current {lab} along the line, mean over t 8-12 m/c: {ii[sel].mean():.6f}"
        f" (units V/eta0) -> Z0 = {ETA0 / abs(ii[sel].mean()):.1f} ohm; spread {np.ptp(ii[sel]) / abs(ii[sel].mean()) * 100:.2f} %")
Z0m = ETA0 / abs(ib2[(tb > 8.0) & (tb < 12.0)].mean())
a_eq = 1.0 / (2 * math.cosh(math.pi * Z0m / ETA0))
say(f"  equivalent wire radius from Z0 = (eta0/pi) acosh(D/2a): a = {a_eq * 1000:.2f} mm = {a_eq / DX:.3f} dx")

for R in ((28.8,) if len(sys.argv) > 4 and sys.argv[4] == "quick" else (28.8, 2.0 * Z0m)):
    r = run_a(R)
    t = r["t"]
    say(f"\nrun A, lamp R = {R:.1f} ohm: {r['cells']} cells, {r['steps']} steps, wall {r['wall']:.1f} s")
    say(f"  TEM prediction for the lamp voltage on the plateau R/(R + 2 Z0) = {R / (R + 2 * Z0m):.5f} V per V")
    say(f"  {'t, m/c':>7} {'t, ns':>6} {'V_lamp':>9} {'I_lamp*R':>9} {'I_src*eta0':>10} {'I_top 1m':>9} {'I_bot 1m':>9}"
        f" {'I_top 2m':>9} {'I_bot 2m':>9} {'P mid':>9} {'P right':>9} {'P left':>9}")
    fmt = lambda v: f"{v:9.5f}"
    for tt in (0.5, 0.9, 1.0, 1.1, 1.25, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0, 6.0, 8.0, 10.0, 12.0, 15.0):
        k = int(np.argmin(abs(t - tt)))
        say(f"  {t[k]:7.2f} {t[k] / 299792458 * 1e9:6.2f} {fmt(r['vl'][k])} {fmt(r['il'][k] * ETA0 * R / ETA0)}"
            f" {r['isrc'][k]:10.5f} {fmt(r['it1'][k])} {fmt(r['ib1'][k])} {fmt(r['it2'][k])} {fmt(r['ib2'][k])}"
            f" {fmt(r['fm']['power'][k])} {fmt(r['fr']['power'][k])} {fmt(r['fl']['power'][k])}")
    k_arr = np.argmax(np.abs(r["vl"]) > 1e-3 * R / (R + 2 * Z0m))
    say(f"  the lamp's voltage first exceeds 1e-3 of its plateau at t = {t[k_arr]:.3f} m/c (the gap D/c = 1; the "
        f"source's ramp starts at 0)")
    pl = r["vl"] * r["il"]
    say(f"  energy into the lamp to t = 15: {np.trapezoid(pl[t <= 15], t[t <= 15]):.5f}; through the mid-plane strip: "
        f"{np.trapezoid(r['fm']['power'][r['fm']['t'] <= 15], r['fm']['t'][r['fm']['t'] <= 15]):.5f} (units V^2/eta0 * m/c)")
