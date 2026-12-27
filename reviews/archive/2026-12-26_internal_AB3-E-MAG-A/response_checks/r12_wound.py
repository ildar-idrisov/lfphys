# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""X4: B of a thick «wound» winding at places near it and in its copper: the time, the largest memory, and the same bits as the reviewed code?
r12_wound.py FILE OUT.npy [--points N]: FILE a magnetic_field.py. With --cmp OTHER.npy: the comparison."""
import argparse, importlib.util, resource, sys, time
import numpy as np
A = argparse.ArgumentParser(description=__doc__); A.add_argument("file"); A.add_argument("out"); A.add_argument("--points", type=int, default=100); A.add_argument("--cmp", default=""); A = A.parse_args()
from lfphys.core.em import induction as ind
sp = importlib.util.spec_from_file_location("lfphys.core.em.magnetic_field_x", A.file); mf = importlib.util.module_from_spec(sp); sys.modules[sp.name] = mf; sp.loader.exec_module(mf)
rng = np.random.default_rng(5); t = time.time(); r = []
for h in (0.05, 0.0):
    s = mf.Coil(ind.Winding("wound", 0.03, 0.01, h, 100.0), 1.5)
    r.append(s.B(np.concatenate([rng.normal(size=(A.points, 3)) * q for q in (0.02, 0.05, 0.3)] + [[[0.034, 0.034, 0.0], [0.03, 0.03, 0.01], [0.035, 0.0, 0.0]]]), "nan"))
r = np.array(r); np.save(A.out, r)
print(f"{A.points} x 3 places, two windings: {time.time() - t:.1f} s, {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6:.2f} GB", "; the same bits: " + str(np.array_equal(r, np.load(A.cmp), equal_nan=True)) if A.cmp else "", flush=True)
