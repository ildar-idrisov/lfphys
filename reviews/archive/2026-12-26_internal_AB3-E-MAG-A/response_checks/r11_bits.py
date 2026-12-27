# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""B, H, forces and lines before (--old: the reviewed magnetic_field.py) and after: the same bits?"""
import argparse, importlib.util, sys
import numpy as np
A = argparse.ArgumentParser(description=__doc__); A.add_argument("--old", default="/w/process/before/magnetic_field.py", help="the reviewed magnetic_field.py (sha256 d68448ca…)"); A = A.parse_args()
from lfphys.core.em import induction as ind, magnetic_field as new
sp = importlib.util.spec_from_file_location("lfphys.core.em.magnetic_field_old", A.old); old = importlib.util.module_from_spec(sp); sys.modules[sp.name] = old; sp.loader.exec_module(old)
def bodies(mf):
    a = (0.3, -0.2, 1.0); c = (0.004, 0.002, -0.001)
    for sh in ("circle", "square", "wound"):
        for t, h in ((0.01, 0.05), (0.0, 0.05), (0.01, 0.0), (0.0, 0.0)): yield f"{sh} winding {t} x {h}", mf.Coil(ind.Winding(sh, 0.03, t, h, 100.0, 0.002), 1.5, c, a, side=(1, 0, 0))
    yield "separate turns", mf.Coil.of_turns(0.03, [0.0, 0.004, 0.01], 1.5, c, a, wire_radius=1e-3)
    for b in (ind.Cylinder(0.01, 0.03, 1.2), ind.Cylinder(0.01, 0.03, 1.2, 0.004), ind.Sphere(0.01, Br=1.0), ind.DiametricCylinder(0.01, 0.03, 1.1)): yield type(b).__name__, mf.Magnet(b, c, a, body_axis=(0, 1, 0.2)) if isinstance(b, ind.DiametricCylinder) else mf.Magnet(b, c, a)
    yield "Cuboid", mf.Magnet(mf.Cuboid((0.015, 0.005, 0.06), 1.2), c, a, side=(1, 0, 0))
    yield "wire", mf.Filament([[0, 0, -1], [0.01, 0, 0], [0, 0.02, 1]], 5.0, radius=1e-3)
    yield "dipole", mf.Dipole((0, 1, 1), c)
rng = np.random.default_rng(5); X = np.concatenate([rng.normal(size=(100, 3)) * s for s in (0.02, 0.05, 1.0)])
sphere = lambda mf: mf.Magnet(ind.Sphere(0.004, Br=1.0), (0.09, 0.02, 0.05)); n = 0
for (name, p), (_, q) in zip(bodies(old), bodies(new)):
    same = np.array_equal(p.B(X, "nan"), q.B(X, "nan"), equal_nan=True)
    F = [np.concatenate(list(mf.force_on_magnet(sphere(mf), s, rtol=1e-8))[:2]) for mf, s in ((old, p), (new, q))]
    L = [mf.field_line(s, [(0.055, 0.01, 0.02), (0.02, 0.05, 0.03)], 0.05, through=True) for mf, s in ((old, p), (new, q))]
    line = all(np.array_equal(u.X, v.X) and u.end == v.end for u, v in zip(*L))
    print(f"{name:28s} B {same}, the force on a sphere {np.array_equal(*F)}, two lines {line}"); n += not (same and np.array_equal(*F) and line)
print(n, "kinds differ")
