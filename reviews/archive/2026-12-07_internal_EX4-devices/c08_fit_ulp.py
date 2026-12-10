# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""C08 (review R-E4a): how robust is ``iron_core.fit_cells`` (NNLS on 960 candidate cells, re-weighted four times) to
rounding — the test ``test_fit_reproduces_the_stored_cells_and_its_residuals`` refits and requires the branches of
the refit within 1e-9 T of the stored ``LD_CELLS``. Perturbations of the size a different BLAS kernel (AVX-512) or
summation order produces: the digitised fields and flux densities scaled by (1 ± 2⁻⁵²), the candidate grid given in
reverse order (the same problem, the columns permuted). Reported: the cells chosen, the largest branch difference
from the stored model, the residuals.
Run: ./drun.sh c08 python /lf/reviews/2026-12-07_internal_EX4-devices/c08_fit_ulp.py
"""
import argparse

import numpy as np

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.parse_args()

from lfphys.theories.models import iron_core as ic  # noqa: E402

m0 = ic.ld_material()
Hm = ic.LD_LOOP_HM
Hs = np.linspace(-Hm, Hm, 2001)
eps = 2.0 ** -52


def scaled(sH, sB):
    return {k: tuple((b * sB, h * sH) for b, h in v) for k, v in ic.LD_LOOP.items()}


cases = {
    "as stored": dict(),
    "H × (1 + 2^-52)": dict(loop=scaled(1 + eps, 1.0)),
    "H × (1 − 2^-52)": dict(loop=scaled(1 - eps, 1.0)),
    "B × (1 + 2^-52)": dict(loop=scaled(1.0, 1 + eps)),
    "κ grid reversed": dict(kappa_grid=tuple(reversed(ic.FIT_KAPPA))),
    "a grid reversed": dict(a_grid=tuple(reversed(ic.FIT_A))),
}
for name, kw in cases.items():
    r = ic.fit_cells(**kw)
    m = r["model"]
    d = max(float(np.max(np.abs(m.branch(b, Hs, Hm) - m0.branch(b, Hs, Hm)))) for b in ("descending", "ascending",
                                                                                         "initial"))
    same = set(zip(m.kappa.tolist(), m.a.tolist())) == set(zip(m0.kappa.tolist(), m0.a.tolist()))
    print(f"{name:18s}: cells {m.K:2d} (same set as stored: {same}), ΣJ_s {m.J_sat:.6f}, max branch diff "
          f"{d:.2e} T (test allows 1e-9), residual_n {r['residual_n']:.4f}")
