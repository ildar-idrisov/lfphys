# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S35 design: N-BK7's bulk transmission as the engine has it (the block of 50 mm and the prism of 40 mm of path)."""
import argparse

from lfphys.core.optics import materials
from lfphys.core.optics import rays as R

if __name__ == "__main__":
    argparse.ArgumentParser(description=__doc__).parse_args()
    for g in ("schott_n_bk7", "schott_n_f2"):
        m = R.Material(g)
        for lam in (440.0, 500.0, 550.0, 620.0, 635.0, 650.0, 660.0, 700.0):
            print(g, lam, f"kappa {m.kappa(lam):.3e}", " ".join(f"tau({d}) {materials.internal_transmittance(g, lam, d):.5f}" for d in (10, 25, 40, 50)))
