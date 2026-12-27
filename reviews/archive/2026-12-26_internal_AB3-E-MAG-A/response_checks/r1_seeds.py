# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""flux_seeds before (the reviewed file in process/before) and after: smooth lines, lines across jumps of B, through wires."""
import argparse, importlib.util, sys, math, time
import numpy as np
A = argparse.ArgumentParser(description=__doc__); A.add_argument("--old", default="/w/process/before/magnetic_field.py", help="the reviewed magnetic_field.py (sha256 d68448ca…)"); A = A.parse_args()
from lfphys.codes import code_of
from lfphys.core.em import induction as ind, magnetic_field as new
sp = importlib.util.spec_from_file_location("lfphys.core.em.magnetic_field_old", A.old); old = importlib.util.module_from_spec(sp); sys.modules[sp.name] = old; sp.loader.exec_module(old)
O = (0, 0, 0)
def cases(mf):
    m = mf.Magnet(ind.Cylinder(.01, .03, 1.2)); lay = mf.Coil(ind.Winding("circle", .04, 0, .1, 30), 2.0); th = mf.Coil(ind.Winding("circle", .03, .01, .05, 500), 1.0)
    bar = mf.Magnet(mf.Cuboid((.015, .005, .06), 1.2), side=(1, 0, 0)); w = mf.Filament([[0, 0, -10], [0, 0, 10]], 5.0)
    ax = dict(about=(O, (0, 0, 1)))
    yield "uniform", mf.Uniform((0, 0, .1)), O, (.1, 0, 0), 9, ax
    yield "beside a wire", w, (.005, 0, 0), (.08, 0, 0), 9, dict(plane=(0, 0, 1))
    yield "in a layer's bore", lay, O, (.035, 0, 0), 9, ax
    yield "over a bar", bar, (-.007, 0, .031), (.007, 0, .031), 15, dict(plane=(0, 1, 0))
    yield "across a layer", lay, O, (.08, 0, .01), 9, ax
    yield "across thick copper", th, O, (.08, 0, .01), 9, ax
    yield "across a magnet's side", m, O, (.03, 0, .001), 9, ax
    yield "across a bar", bar, (-.02, 0, .01), (.02, 0, .01), 9, dict(plane=(0, 1, 0))
    yield "along a pole face", bar, (-.02, 0, .03), (.02, 0, .03), 9, dict(plane=(0, 1, 0))
    yield "through a wire", w, (-.031, 0, 0), (.05, 0, 0), 9, dict(plane=(0, 0, 1))
    yield "through a wire, sym", w, (-.05, 0, 0), (.05, 0, 0), 9, dict(plane=(0, 0, 1))
    yield "through a wire beside a magnet", mf.Field([w, bar]), (-.031, 0, .05), (.05, 0, .05), 9, dict(plane=(0, 0, 1))
    yield "through one turn", mf.Coil(ind.Winding("circle", .04, 0, 0, 30), 2.0), O, (.08, 0, 0), 9, ax
    yield "through a fat wire", mf.Filament([[0, 0, -10], [0, 0, 10]], 5.0, radius=1e-3), (-.031, 0, 0), (.05, 0, 0), 9, dict(plane=(0, 0, 1))
for (name, f, a, b, n, k), (_, g, *_r) in zip(cases(old), cases(new)):
    out = []
    for mf, q in ((old, f), (new, g)):
        t = time.time()
        try: X, st = mf.flux_seeds(q, a, b, n, **k); out.append((X, st, time.time() - t))
        except Exception as e: out.append((None, code_of(e) or type(e).__name__, time.time() - t))
    o, p = out
    if o[0] is None or p[0] is None: print(f"{name:32s} old {'seeds' if o[0] is not None else o[1]}, new {'seeds' if p[0] is not None else p[1]}  ({o[2]:.2f}, {p[2]:.2f} s)")
    else: print(f"{name:32s} the seeds differ by {np.max(np.abs(o[0] - p[0])):.1e} m, the step by {p[1] / o[1] - 1:+.1e}; same bits {np.array_equal(o[0], p[0]) and o[1] == p[1]}  ({o[2]:.2f}, {p[2]:.2f} s)")
