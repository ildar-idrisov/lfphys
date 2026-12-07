# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""p03 (response to E5): the two-wire line's Z0 error with the tests' own set-up (tests/test_fdtd_lumped.py ``line``,
D = 10 cells, the plateau 4 … 6.4 m/c), for the radii and constants the tests quote, and at 20 cells per D."""
import sys

sys.path.insert(0, "/lf/lfphys/tests")
from test_fdtd_lumped import line, plateau_z0, z0_theory  # noqa: E402
from lfphys.core.em import fdtd_lumped as L  # noqa: E402

for dx, radius, constant in ((0.1, None, "lattice"), (0.1, 0.001, "lattice"), (0.1, 0.005, "lattice"),
                             (0.1, 0.03, "lattice"), (0.1, 0.001, "railton"), (0.05, 0.001, "lattice")):
    sim, v, i1, _ = line(dx, radius, constant=constant, length=2.5)
    sim.advance_to(6.5)
    a = radius if radius is not None else L.lattice_wire_radius(dx)
    err = plateau_z0(sim, v, i1, 4.0, 6.4) / z0_theory(a) - 1
    print(f"dx {dx:g}, radius {'one-cell' if radius is None else radius:>8}, {constant:8s}: Z0 error {100 * err:+.4f} %",
          flush=True)
