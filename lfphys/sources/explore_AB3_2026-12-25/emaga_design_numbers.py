# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The numbers of the designs S29 and S30 that rest on the magnetic field's sources, by core.em.magnetic_field, beside the
prototypes' printed ones. A row: what, the engine's value, the design's, the difference in units of the design's last digit."""
import argparse, importlib.util, math, sys
from pathlib import Path
import numpy as np
from lfphys import codes
from lfphys.core.em import induction as ind, magnetic_field as mf
from lfphys.theories.models import iron_core as ic
_A = argparse.ArgumentParser(description=__doc__)
_A.add_argument("--design", default=str(Path(__file__).parent), help="the folder with the designs' prototypes (s30_common.py)")
_A.add_argument("--orbit", default="", help="core/em/charge_orbit.py of step E-LOR, if this package does not hold it")
_A = _A.parse_args()
sys.path.insert(0, _A.design)
MU0 = ind.MU0
bad = []
def row(name, got, want):
    w = str(want); dec = len(w.split("e")[0].split(".")[1]) if "." in w else 0
    ex = int(w.split("e")[1]) if "e" in w else 0
    u = 10.0 ** (ex - dec); d = (float(got) - float(want)) / u
    flag = "" if abs(d) <= 0.5001 else "   <-- differs"
    if flag: bad.append(name)
    print(f"  {name:72s} {got:.6g}   {w}   ({d:+.2f}){flag}")
nz = np.zeros(3)
print("(1) LD's 30-turn coil, 80 mm (s29_coil)")
def loops(L, I): return mf.Coil.of_turns(.04, (np.arange(30) - 14.5) * L / 30, I)
def sheet(L, I): return mf.Coil(ind.Winding("circle", .04, 0., L, 30.), I)
for L, a, b in zip((8, 10, 15, 20, 25, 30, 35, 40), (6.665, 5.888, 4.436, 3.501, 2.873, 2.428, "2.100", 1.848), (6.664, 5.888, 4.435, "3.500", 2.872, 2.428, "2.100", 1.848)):
    row(f"L {L} cm, 20 A, 30 loops, mT", 1e3 * loops(L / 100, 20.).B(nz)[2], a); row("   the sheet", 1e3 * sheet(L / 100, 20.).B(nz)[2], b)
for L, a in ((.1, .5944), (.2, "0.5280"), (.4, .5074)): row(f"end/centre, L {L} m", loops(L, 10.).B((0, 0, L / 2))[2] / loops(L, 10.).B(nz)[2], a)
p = np.linspace(-15, 15, 6001); H = np.stack([.04 * np.cos(2 * math.pi * p), .04 * np.sin(2 * math.pi * p), p * .15 / 30], -1)
b = mf.Filament(np.vstack([H, [[.5, 0, .075], [.5, 0, -.075]]]), 20., closed=True).B(nz)
row("helix, centre, mT", 1e3 * b[2], 4.4353); row("helix, across, mT", 1e3 * math.hypot(b[0], b[1]), .0484)
w = mf.Filament([[0, 0, -.2], [0, 0, .2]], 20.)
row("wire of 40 cm, 20 A, 3 mm, mT", 1e3 * w.B((.003, 0, 0))[1], 1.333)
for d, a in ((.02, .9944), (.03, .9876), (.05, .9665), (.1, .8804)):      # along y (north) at the height d, both leads 0.5 m to the east (s29_oersted)
    q = mf.Filament([[0, -.2, d], [0, .2, d], [.5, .2, d], [.5, -.2, d]], 1.0, closed=True)
    row(f"40 cm of wire with its leads over the endless one, {1e3 * d:.0f} mm under it", abs(q.B(nz)[0]) / (MU0 / 2 / math.pi / d), a)
c = loops(.15, 20.)
row("outside, r 6 cm, middle, mT", 1e3 * np.linalg.norm(c.B((.06, 0, 0))), .336); row("   at the end", 1e3 * np.linalg.norm(c.B((.06, 0, .075))), .669); row("   5 cm beyond the end, on the axis", 1e3 * c.B((0, 0, .125))[2], .501)
print("(2) wire and Earth, magnets (s29_card)")
from lfphys.core.em import geomagnetic as geo
h = float(geo.earth_field(55.75, 37.62, 150.0, 2026.0)["H"])
row("B = 0 west of the wire, 5 A, Moscow, mm", 1e3 * MU0 * 5 / (2 * math.pi * h), 60.1)
phi = np.linspace(0, 2 * math.pi, 1441)[:-1]
def compass(src, r):
    X = np.stack([r * np.cos(phi), r * np.sin(phi), 0 * phi], -1); t = np.stack([-np.sin(phi), np.cos(phi)], -1); B = src.B(X)[:, :2]
    return math.degrees(math.acos(np.clip((np.sum(t * B, -1) / np.linalg.norm(B, axis=-1)).min(), -1, 1)))
E = mf.Uniform((0, h, 0)); lw = mf.Field([mf.Filament([[0, 0, -4e3], [0, 0, 4e3]], 5.), E])
for r, a in ((.02, 19.4), (.03, "30.0"), (.05, 56.3)): row(f"compass against the circle, long wire, r {r}", compass(lw, r), a)
rig = mf.Field([mf.Filament([[0, 0, -.4], [0, 0, .4], [.5, 0, .4], [.5, 0, -.4]], 5., closed=True), E])
for r, a in ((.02, 23.3), (.05, 78.3)): row(f"   with leads 0.5 m to the east, r {r}", compass(rig, r), a)
row("nine lines 5 ... 80 mm: ratio", mf.flux_seeds(mf.Filament([[0, 0, -1e4], [0, 0, 1e4]]), (.005, 0, 0), (.08, 0, 0), 9, plane=(0, 0, 1))[0][1, 0] / .005, 1.4142)
m = mf.Magnet(ind.Cylinder(.0075, .03, 1.3)); q = [abs(m.B((r, 0, 0))[2]) for r in (.015, .03, .045)]
for v, a in zip(q, (58.493, 15.089, 5.261)): row("cylinder 15 x 30, 1.3 T, mid-plane, mT", 1e3 * v, a)
row("   density r B over 15 mm: 30 mm", 2 * q[1] / q[0], .5159); row("   45 mm", 3 * q[2] / q[0], .2698)
print("(3) forces (emag, s29_coil_magnet, s30_wires)")
for hh, a in ((.003, 2.758), (.006, 3.114), (.009, 3.201)):
    k = ind.Cylinder(.0015, hh, MU0 * .859e6); row(f"two cylinders 3 x {1e3*hh:.0f} mm in contact, N", abs(mf.force_on_magnet(mf.Magnet(k, (0, 0, hh)), mf.Magnet(k)).F[2]), a)
cyl = ind.Cylinder(.0075, .03, 1.30)
for name, a in (("562_13", .1823), ("562_14", .3658), ("562_15", .7319)):
    d = ic.ld_winding(name); W = ind.Winding("wound", d["p"], d["t"], .07, d["turns"])
    L = mf.force_on_magnet(mf.Magnet(cyl, (0, 0, .06)), mf.Coil(W, 1.0)); row(f"{name} and N42 15 x 30 at 60 mm, N/A", abs(L.F[2]), a)
    print(f"      against I dPsi/dz: {L.F[2] / ind.dlinkage_dz(cyl, W, .06) - 1:+.1e}")
    if name == "562_14":                                                   # 10 mm before the end of a bar of 15 cm in it: 85 mm from its middle
        sq = [1e3 * mf.Coil(ind.Winding("square", d["p"], d["t"], .07, d["turns"]), 1.0).B((0, 0, .075 + x))[2] for x in (.01, .02, .05)]
        for v, x, u in zip(sq, (10, 20, 50), (.5290, .3783, .1639)): row(f"   the coil alone, 1 A, {x} mm before the bar's end, square turns, mT", v, format(u, ".4f"))
        print(f"      with its real round corners: {1e3 * mf.Coil(W, 1.0).B((0, 0, .085))[2]:.4f} mT")
row("two wires of 0.30 m, 1 A, 5 mm, N", mf.force_parallel(1, 1, .3, .3, .005), "1.180166654938379e-05")
for d, a, b in zip((4, 5, 6, 8, 10, 15, 20), (5.921, 4.721, 3.921, 2.921, 2.321, 1.522, 1.123), (5.997, 4.797, 3.996, 2.995, 2.393, "1.590", 1.187)):
    row(f"20 A, d {d} mm, mN", 1e3 * mf.force_parallel(20, 20, .3, .3, 1e-3 * d), a); row("   lower 0.40 m", 1e3 * mf.force_parallel(20, 20, .4, .3, 1e-3 * d), b)
row("ratio to the infinite wire at 5 mm", mf.force_parallel(1, 1, .3, .3, .005) / (MU0 * .3 / 2 / math.pi / .005), .9835)
up, lo = mf.Filament([[-.15, 0, .005], [.15, 0, .005]], 1.), mf.Filament([[-.15, 0, 0], [.15, 0, 0]], 1.)
leads = mf.Field([mf.Filament([[-.15, 0, -.2], [-.15, 0, 0]], 1.), mf.Filament([[.15, 0, 0], [.15, 0, -.2]], 1.)])
f0, f1 = mf.force_on_current(up, lo).F[2], mf.force_on_current(up, leads).F[2]
row("the lower rod's leads, 0.2 m down: their part of the pull at 5 mm, %", 100 * f1 / f0, -5.24)
print("(4) Magnadur slabs and the yoke (s30_common, s30_force)")
def slab(n): 
    d = n * .006; k = mf.Cuboid((.040, .025, d), .20); x = .025 - d / 2       # its own z (the magnetisation) along x, its own x along y
    return mf.Field([mf.Magnet(k, (s_ * x, 0, 0), (1, 0, 0), side=(0, 1, 0)) for s_ in (1, -1)])
P = np.array([[0, 0, 0], [0, 0.01, 0], [0, 0.02, 0], [0, 0.03, 0], [0.008, 0.01, 0.006], [0, 0.0, 0.02]])
for x, v, a in zip(P, slab(1).B(P)[:, 0] * 1e3, (16.133, 14.271, "8.310", 2.296, 16.717, 4.412)): row(f"one pair without iron, B_x at {', '.join(format(1e3 * v_, 'g') for v_ in x)} mm, mT", v, a)
f = slab(2); row("two pairs without iron: B0, mT", 1e3 * f.B(nz)[0], 42.91)
L = mf.force_on_current(mf.Filament([[0, -.15, 0], [0, .15, 0]], 1.0), f); row("   int B dy, mT m (from the force on the wire)", -1e3 * L.F[2], 1.5554)
import s30_common as S
P = np.concatenate([np.stack([0 * np.linspace(-.15, .15, 301), np.linspace(-.15, .15, 301), 0 * np.linspace(-.15, .15, 301)], -1),
                    np.random.default_rng(1).uniform(-1, 1, (4000, 3)) * [.0125, .045, .02]])
maps = {}
for hh, a, b in ((.0015, 2.7877, "63.20"), (.001, 2.7943, 63.33)):
    y = S.Yoke(h=hh); lo, hi = (0, 0, -.03), (y.gap / 2, .25, .03)
    M = mf.FieldMap.from_solution(y.sol, lo, hi, {"x": "normal", "y": "tangential"}); maps[hh] = M
    row(f"yoke, h {1e3 * hh} mm: B0, mT", 1e3 * M.B(nz)[0], b)
    L = mf.force_on_current(mf.Filament([[0, -.15, 0], [0, .15, 0]], 1.0), M, rtol=1e-6); row("   int B dy, mT m", -1e3 * L.F[2], a)
    C = mf.FieldMap.from_solution(y.sol, lo, hi, {"x": "normal", "y": "tangential"}, method="cubic"); maps[hh, "c"] = C
    print(f"      cubic: B0 {1e3 * C.B(nz)[0]:.3f}, int {-1e3 * mf.force_on_current(mf.Filament([[0, -.15, 0], [0, .15, 0]], 1.0), C, rtol=1e-6).F[2]:.4f}; the prototype's interpolation against ours at 4300 places, over B0: "
          f"{np.max(np.linalg.norm(y.B(P[:301]) - M.B(P[:301]), axis=1)) / M.B(nz)[0]:.1e}")
top = maps[.001].axes[0][-1]
q = P[np.abs(P[:, 0]) < min(top, maps[.0015].axes[0][-1])]
print(f"  M5: the map of 1.5 mm against 1.0 mm over the gap, largest / rms over B0: linear {np.max(np.linalg.norm(maps[.0015].B(q) - maps[.001].B(q), axis=1)) / 63e-3:.2e} / "
      f"{math.sqrt(np.mean(np.sum((maps[.0015].B(q) - maps[.001].B(q)) ** 2, 1))) / 63e-3:.2e}; on the wire's line {np.max(np.linalg.norm(maps[.0015].B(P[:301]) - maps[.001].B(P[:301]), axis=1)) / 63e-3:.2e}; "
      f"cubic on the line {np.max(np.linalg.norm(maps[.0015, 'c'].B(P[:301]) - maps[.001, 'c'].B(P[:301]), axis=1)) / 63e-3:.2e}")
print("(5) the beam tube's coils (s30_beam) with E-LOR's tracer")
pair = mf.Field([mf.Coil(ind.Winding("circle", .1435, .012, .0233, 124.), 1.0, (0, 0, s * .075)) for s in (1, -1)])
k = pair.B(nz)[2]; row("coil constant, mT/A", 1e3 * k, .7442)
for r, a in ((.03, -.062), (.05, "-0.560"), (.06, -1.228), (.08, -4.348)): row(f"B_z(rho, 0)/B0 - 1 at {r} m, %", 100 * (pair.B((r, 0, 0))[2] / k - 1), a)
if _A.orbit:
    for c_ in ("bad_input", "start_inside", "field", "max_steps"): codes.CODES.setdefault("charge_orbit." + c_, "x")
    sp = importlib.util.spec_from_file_location("lfphys.core.em.charge_orbit", _A.orbit); co = importlib.util.module_from_spec(sp); sys.modules[sp.name] = co; sp.loader.exec_module(co)
else:
    from lfphys.core.em import charge_orbit as co
from scipy import constants as sc
from scipy.optimize import brentq
import time
N1 = mf.near(pair, nz, .095)
def diam(I, U, rt=1e-10, src=None):
    f = (I * N1) if src is None else I * src
    u0 = co.kinetic_start(-sc.e, sc.m_e, U, (1, 0, 0)); T0 = 2 * math.pi * sc.m_e / (sc.e * I * k)
    o = co.trace(-sc.e, sc.m_e, (0, -.06, 0), u0, f.B, t_end=1.2 * T0, events=[co.Plane((1e-9, 0, 0), (1, 0, 0), name="mark", terminal=True, direction=-1)], rtol=rt)
    return o
try:
    I5 = brentq(lambda I: (diam(I, 300.).named('mark')[-1].r[1] + .06) - .10, 1.5, 1.7, xtol=1e-8); row("the current for r 5 cm at 300 V, A", I5, 1.5801)
    I3 = brentq(lambda I: (diam(I, 300.).named('mark')[-1].r[1] + .06) - .06, 2.5, 2.8, xtol=1e-8); row("   r 3 cm", I3, 2.6266)
    a, b = diam(1.58, 300.).named('mark')[-1].r, diam(1.58, 300., src=pair).named('mark')[-1].r; print("  near() against the exact coils: the mark differs by", np.linalg.norm(np.subtract(a, b)), "m")
except Exception as e: print("tracer:", type(e), e)
print("differ:", bad or "none")
