# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""c12: cost, memory and the multigrid on anisotropic cells.

(1) Peak memory (ru_maxrss) and wall time of a nonlinear solve plus both inductance matrices for LD's U-core with two
    coils at 2.5, 2 and 1.6 mm cells, against the module's 2.6 kB per node (MAX_NODES = 2 000 000 at ~5.3 GB).
    Each case in its own process (ru_maxrss is a high-water mark).
(2) The yoke lifted by a small gap: ``u_core_problem`` resolves the gap by two cells across (h_gap = g/2), and on a
    tensor grid that spacing runs through the whole domain: cells of aspect ratio h/h_gap everywhere at that height.
    Point-Jacobi multigrid with full coarsening is known to degrade with anisotropy. CG iterations and time for
    g = 1, 0.25, 0.1, 0.05 mm at 5 mm cells (562 15, LD's curve, 0.1 A).
"""
import os
import resource
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import refs  # noqa: E402

if len(sys.argv) > 1 and sys.argv[1] == "--one":
    from lfphys.core.em import magnetostatics as ms  # noqa: E402
    from lfphys.theories.models.iron_core import ld_field_problem, ld_winding  # noqa: E402
    mode, val = sys.argv[2], float(sys.argv[3])
    t0 = time.time()
    if mode == "h":
        p = ld_field_problem([ld_winding("562_14"), ld_winding("562_15", leg="right")], h=val)
        s = p.solve([0.1, -0.03])
        s.inductance("incremental"); s.inductance("secant")
        print("h %.2f mm: nodes %8d  Newton %d  CG %5d  wall %.1f s  peak RSS %.2f GB  (%.2f kB/node)" % (
            val * 1e3, p.grid.n_nodes, len(s.history), s.cg_iterations, time.time() - t0,
            resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6,
            resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / p.grid.n_nodes))
    else:
        p = ld_field_problem([ld_winding("562_15")], h=0.005, gap=val)
        dy = min(p.grid.dy)
        try:
            s = p.solve([0.1])
            print("gap %.3f mm: nodes %7d  min dy %.3f mm (aspect %.0f)  Newton %d  CG %5d (per Newton step: %s)  "
                  "wall %.1f s  L %.4f H" % (val * 1e3, p.grid.n_nodes, dy * 1e3, 0.005 / dy, len(s.history),
                                            s.cg_iterations, [hh["cg"] for hh in s.history], time.time() - t0,
                                            s.psi[0] / 0.1))
        except Exception as e:  # noqa: BLE001
            from lfphys.codes import code_of
            print("gap %.3f mm: %s %s (%.1f s)" % (val * 1e3, code_of(e), str(e)[:120], time.time() - t0))
    sys.exit(0)

args = refs.cli(__doc__)
me = os.path.abspath(__file__)
print("== (1) memory and time")
for h in ("0.0025", "0.002") + (() if args.quick else ("0.0016",)):
    r = subprocess.run([sys.executable, me, "--one", "h", h], capture_output=True, text=True)
    print((r.stdout + r.stderr[-600:]).strip())
print("\n== (2) small gaps (yoke lifted)")
for g in ("0.001", "0.00025", "0.0001", "0.00005"):
    r = subprocess.run([sys.executable, me, "--one", "g", g], capture_output=True, text=True)
    print((r.stdout + r.stderr[-600:]).strip())
