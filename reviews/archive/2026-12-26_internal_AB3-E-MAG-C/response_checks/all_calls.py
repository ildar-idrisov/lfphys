# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The repairs driven by hand: E1 (level pairs against the core, load and 0.1 um aside), S2, N2, N3, N4; and the numbers behind N5."""
import argparse, json, math
import numpy as np
from lfphys.codes import code_of
from lfphys.core.em import magnetic_field as mf
from lfphys.core.em.induction import Winding
from lfphys.theories.models import iron_filings as fi, magnetic_needle as nd, permanent_magnet as pm
argparse.ArgumentParser(description=__doc__).parse_args()
S = (.006, .015, .060)


def ask(nm, f):
    try: v = f()
    except Exception as e: v = f"{type(e).__name__} {code_of(e)}: {str(e)[:110]}"
    print("  " + nm + ":", v, flush=True)


print("E1: rigid bars against force_on_magnet")
r, = pm.equilibrate(pm.BarMagnet(S, pm.MagnetMaterial(1.0, 1.0, H_min=-math.inf), cells=(2, 2, 2)))
R = lambda c, u=1, s=None: mf.Magnet(mf.Cuboid(S, 1.0), c, (0, 0, u), side=s)                         # noqa: E731
for c in ((0, .016, 0), (0, .015, 0), (0, .115, 0), (.007, 0, 0), (.006, 0, 0), (0, .003, .06), (.003, 0, .06), (0, .016, .06), (.006, .015, 0), (.006, .015, .06), (0, 0, .06), (.006, 0, .02)):
    w = mf.force_on_magnet(R(c), R((0, 0, 0)), rtol=1e-8); f = pm.pull(r.at(c), r); q = pm.pull(r.at(np.array(c) + 1e-7 * np.array([1, 1, 0])), r)
    print("  ", c, np.round(f, 6), "core off by", f"{np.linalg.norm(f - w.F):.1e} (its error {w.error:.0e}); 0.1 um aside {np.linalg.norm(q - f):.1e}", flush=True)
print("S2")
a, = pm.equilibrate(pm.BarMagnet(S, pm.MagnetMaterial.named("alnico5_cast")))
inside = mf.Magnet(mf.Cuboid((.004,) * 3, 1.0)); wire = mf.Filament([(-.1, 0, 0), (.1, 0, 0)], 5.0); coil = mf.Coil(Winding("circle", .002, .02, .02, 100), 2.0); bore = mf.Coil(Winding("circle", .02, .0, .05, 100), 2.0)
for nm, s in (("a magnet inside", inside), ("a wire through", wire), ("copper across", coil), ("a dipole inside", mf.Dipole((0, 0, 1.0), (0, 0, .01))), ("a bar across", a.at((0, .005, .01))), ("all in a Field", mf.Field([mf.Uniform((0, 0, 1e-4)), wire])),
              ("in a bore", bore), ("a touching magnet", mf.Magnet(mf.Cuboid((.004,) * 3, 1.0), (0, 0, .032))), ("a wire along a side", mf.Filament([(0, .0075, -.1), (0, .0075, .1)], 5.0))):
    ask(nm + ", equilibrate", lambda: pm.equilibrate(a, s)[0].moment[2]); ask(nm + ", pull", lambda: pm.pull(a, s)); ask(nm + ", load", lambda: pm.load(a, s).F)
print("N2")
d = a.as_dict(); d2 = r.as_dict(); json.dumps(d2, allow_nan=False)
ask("an endless line back", lambda: pm.source(json.loads(json.dumps(d2))).material.H_min)
print("N5: J at +36 kA/m over B_r; the rigid bar of the same moment")
for k in ("alnico5_cast", "alnico5_sintered", "ferrite_y30", "ndfeb_n42"):
    m = pm.MagnetMaterial.named(k); print("  ", k, m.J(36e3), m.J(36e3) / m.Br)
b = mf.Magnet(mf.Cuboid(S, a.mean_J)); print("   B at 10 mm", b.B((0, 0, .04))[2] / a.B((0, 0, .04))[2] - 1)
for u, nm in ((1, "N to S"), (-1, "N to N")):
    p = pm.equilibrate([a.at((0, 0, -.035)), a.at((0, 0, .035), axis=(0, 0, u))]); A = mf.Magnet(mf.Cuboid(S, a.mean_J), (0, 0, -.035)); B = mf.Magnet(mf.Cuboid(S, a.mean_J), (0, 0, .035), (0, 0, u))
    print("   10 mm", nm, mf.force_on_magnet(B, A).F[2] / pm.pull(p[1], p[0])[2] - 1)
print("N3")
N, E = nd.Needle(.05), mf.Uniform((0, 16.65e-6, 0))
for x, q in ((math.pi, None), (0.0, None), (0.3, None), (math.pi, nd.Pivot(1e-7))): s = nd.swing(N, E, x, q, duration=2.0); print("  ", x, s.rest, s.margin)
print("   no field", nd.swing(N, mf.Uniform((0, 0, 0)), .3, nd.Pivot(1e-7)).margin, nd.swing(N, mf.Uniform((0, 0, 0)), .3).margin)
print("N4")
u = mf.Uniform((1e-3, 0, 0)); f0 = fi.Filing(mu=0.0)
for g in (math.nan, -1.0, "x"):
    ask(f"g {g} settle", lambda: fi.settle(u, 5, g=g)); ask(f"g {g} threshold", lambda: fi.Filing().threshold(g)); ask(f"g {g} drag", lambda: fi.drag(u, (0, 0, 0), g=g)); ask(f"g {g} stands", lambda: fi.Filing().stands(1, 1, g))
ask("mu 0, even field", lambda: fi.drag(u, (0, 0, 0), f0)); ask("mu 0, g 0, even field", lambda: fi.drag(u, (0, 0, 0), f0, g=0)); ask("mu 0, a bar", lambda: fi.drag(a, (0, 0, .05), f0)); ask("lifted", lambda: fi.drag(mf.Magnet(mf.Cuboid((.02,) * 3, 1.3), (0, 0, .0115)), (0, 0, 0)))
