# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The table behind ``theories.models.iron_core.GappedCore`` (AB3, step E-MAG-B): the pull of LD's yoke on the U-core 562 11 from the
3-D solver, ``LD_GAP_PULL``, by gap and magnetomotive force, on the rising curve from the demagnetised state (coil 562 14, 500 turns).

Remake it: ``python emagb_gap_factor.py --gap 5 2 1`` and ``--gap 0.5 0.1`` (two halves side by side; about 30 and 22 minutes of CPU, 2 GB),
then paste the printed rows into ``iron_core.LD_GAP_PULL``. ``tests/test_iron_core.py`` solves one point of the table again."""
import argparse
import time

from lfphys.theories.models import iron_core as ic

#: the gap (mm): the spacing at the poles' edges and across the gap (m); 5 mm elsewhere in the parts
GRID = {0.1: (0.25e-3, 0.05e-3), 0.5: (0.25e-3, 0.25e-3), 1.0: (0.25e-3, 0.25e-3), 2.0: (0.25e-3, 0.25e-3), 5.0: (0.625e-3, 0.625e-3)}
CURRENTS = (0.1, 0.25, 0.5, 1.0, 1.75, 2.5)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--gap", type=float, nargs="*", default=sorted(GRID), help="gaps, mm, of " + ", ".join(f"{g:g}" for g in sorted(GRID)))
    ap.add_argument("--currents", type=float, nargs="*", default=CURRENTS, help="A in 500 turns")
    a = ap.parse_args()
    for g in a.gap:
        t, phi, row = time.process_time(), None, []
        edge, layer = GRID[g]
        p = ic.ld_field_problem([ic.ld_winding("562_14")], h=0.005, gap=1e-3 * g, h_edge=edge, h_gap=layer)
        for I in a.currents:
            s = p.solve([I], phi0=phi)
            phi = s.phi
            row.append((500.0 * I, float(f"{s.pull(1, 0.13 + 0.5e-3 * g):.5g}")))
        print(f"    {1e-3 * g!r}: {tuple(row)},   # {p.grid.n_nodes} nodes, {time.process_time() - t:.0f} s of CPU", flush=True)


if __name__ == "__main__":
    main()
