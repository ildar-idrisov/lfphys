# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The processor's reproduction of the review's findings, and of three suspicions of the processor's own: the tracer beside bodies of very different
sizes, a line that grazes a side at less than 1e-3 rad, seeds across a jump of B."""
import argparse, math, time, warnings
import numpy as np
from lfphys.codes import code_of
from lfphys.core.em import induction as ind, magnetic_field as mf, geomagnetic as geo
argparse.ArgumentParser(description=__doc__).parse_args()
warnings.simplefilter("ignore")
def show(name, f):
    t = time.time()
    try: r = f(); r = "ok " + str(r)
    except Exception as e: r = f"{type(e).__name__} [{code_of(e)}] {str(e)[:110]}"
    print(f"{name}: {r[:260]}  ({time.time() - t:.2f} s)", flush=True)
O = (0, 0, 0)
m = mf.Magnet(ind.Cylinder(.01, .03, 1.2))
ends = lambda L: [(l.start, l.end, len(l.X)) for l in L]
show("E1 stall", lambda: ends(mf.field_line(m, [[.0101565, 0, .00151991]], .5, both=True, max_steps=400)))
W = ind.Winding("circle", .03, .005, .02, 100)
show("E2 near I=0", lambda: mf.near(mf.Coil(W, 0.0), O, .01).B(O))
show("E2 I=0 + Earth", lambda: mf.near(mf.Field([mf.Coil(W, 0.0), mf.Uniform((0, 0, 4e-5))]), O, .01).B(O))
wire = lambda r=0.0, x=0.0, L=1.0: mf.Filament([[x, 0, -L], [x, 0, L]], 5.0, radius=r)
plate = mf.Magnet(mf.Cuboid((.05, .05, 1e-4), 1.2), (0, 0, .0123))
show("S1a wire through a plate, on the wire", lambda: mf.force_on_current(wire(), plate).F)
show("S1a the same, on the plate", lambda: mf.force_on_magnet(plate, wire()).F)
sheet = mf.Coil(ind.Winding("circle", .04, 0, .2, 100), 1.0)
sm = mf.Magnet(ind.Cylinder(.0015, .003, 1.2), (.04 * math.cos(.31), .04 * math.sin(.31), .0135))
show("S1b small magnet on a sheet", lambda: mf.force_on_magnet(sm, sheet).F)
show("S1b the same, on the coil", lambda: mf.force_on_coil(sheet, sm).F)
fat = mf.Filament([[0, 0, -1], [0, 0, 1]], 5.0, radius=.004)
show("S1 fat wire 2 mm from a magnet", lambda: mf.force_on_magnet(mf.Magnet(ind.Cylinder(.005, .01, 1.2), (.007, 0, 0)), fat).F)
show("S1 the same, on the wire", lambda: mf.force_on_current(fat, mf.Magnet(ind.Cylinder(.005, .01, 1.2), (.007, 0, 0))).F)
w20 = mf.Filament([[0, 0, -10], [0, 0, 10]], 5.0)
show("S2 seeds through a wire", lambda: np.round(1e3 * mf.flux_seeds(w20, (-.031, 0, 0), (.05, 0, 0), 9, plane=(0, 0, 1))[0][:, 0], 5))
show("N1 two fat wires", lambda: mf.force_on_current(wire(2e-3, .003), wire(2e-3)).F)
show("N1 crossing thin wires, off centre", lambda: mf.force_on_current(mf.Filament([[-1, 0, 0], [.3, 0, 0]], 5.0), wire()).F)
show("N1 crossing thin wires, in the middle", lambda: mf.force_on_current(mf.Filament([[-1, 0, 0], [1, 0, 0]], 5.0), wire()).F)
show("N1 joined at a corner", lambda: mf.force_on_current(mf.Filament([[0, 0, 1], [.3, 0, 1]], 5.0), wire()).F)
show("N1 joined, straight on", lambda: mf.force_on_current(mf.Filament([[0, 0, 1], [0, 0, 1.3]], 5.0), wire()).F)
show("N1 joined, straight on, fat path", lambda: mf.force_on_current(mf.Filament([[0, 0, 1], [0, 0, 1.3]], 5.0, radius=1e-3), wire()).F)
f = mf.Field([mf.Filament([[0, 0, -5], [0, 0, 5]], 1.0, radius=2e-3), mf.Uniform((1e-3, 0, 0))])
show("N2 a line into a fat wire", lambda: ends(mf.field_line(f, [[-.02, .0005, 0]], .05)))
for d in ({"kind": "coil"}, {"kind": "filament", "points": [[0, 0, 0], [0, 0, 1]], "colour": 3}, {"kind": "field"}, {"kind": "near", "centre": O, "axis": (0, 0, 1), "radius": 1, "coefficients": "x"}):
    show(f"N5 source {d['kind']}", lambda: mf.source(d))
show("N5 lab_vector", lambda: geo.lab_vector(None))
show("N5 0 * cylinder", lambda: (0 * m).B(O)); show("N5 0 * sphere", lambda: (0 * mf.Magnet(ind.Sphere(.01, Br=1.0))).B(O)); show("N5 0 * cuboid", lambda: (0 * plate).B(O))
show("N5 diameter -1", lambda: mf.force_parallel(1, 1, .3, .3, .005, 0, -1.0))
h = mf.Field([mf.Filament([[0, 0, -1e4], [0, 0, 1e4]], 5.0), mf.Uniform((0, 0, 2e-7))])
show("N6 helix", lambda: [(t, l.end, l.s[-1]) for t in (1e-6, 1e-5) for l in mf.field_line(h, [[.04, 0, 0]], 1.0, tol=t)])
print("--- the processor's own")
big = mf.Magnet(mf.Cuboid((.05, .05, .1), 1.2)); mini = mf.Magnet(ind.Cylinder(.0005, .001, 1.0), (.06, 0, 0))
S = [[0.01, .003, .07], [.02, 0, .08], [.04, 0, .0], [.03, .01, .02]]
show("P1 big and small magnet", lambda: ends(mf.field_line(mf.Field([big, mini]), S, .3, both=True, max_steps=400)))
show("P1 through", lambda: ends(mf.field_line(mf.Field([big, mini]), S, .3, both=True, through=True, max_steps=400)))
show("P1 the big one alone", lambda: ends(mf.field_line(big, S, .3, both=True, max_steps=400)))
show("P1 short lines at a big magnet", lambda: ends(mf.field_line(big, [[.01, .003, .0501], [.0251, 0, .01]], 1e-3, both=True, max_steps=400)))
for a in (3e-3, 9e-4, 1e-4):
    weak = mf.Field([mf.Uniform((-a, 0, 1.0)), mf.Magnet(mf.Cuboid((.02, .02, .1), 1e-9))])
    show(f"P2 grazing at {a} rad", lambda: ends(mf.field_line(weak, [[.01 + 1e-5, .001, -.02]], .5, max_steps=400)))
lay = mf.Coil(ind.Winding("circle", .04, 0, .1, 30), 2.0)
show("P3 seeds across a sheet", lambda: mf.flux_seeds(lay, O, (.08, 0, .01), 7, about=(O, (0, 0, 1))))
show("P3 seeds across a magnet's side", lambda: mf.flux_seeds(m, O, (.03, 0, .001), 7, about=(O, (0, 0, 1))))
show("P3 seeds just past the edge of a sheet", lambda: mf.flux_seeds(lay, (0, 0, .05), (.08, 0, .05), 7, about=(O, (0, 0, 1))))
