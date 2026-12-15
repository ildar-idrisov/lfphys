# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review R-W (r01): the code-hash gap. Prints the code hash of r01, r12 and r13 and whether r12's files are among the
files each hash reads (``registry._code_files``), and the other world packages each world imports at run time
(``runs._world_deps``, the server's own detection). Run it twice: on the snapshot, and with r12's folder replaced by a
copy whose ``engine/apparatus.py`` has one comment line more (a stand-in for any edit of r12): r12's hash changes,
r01's and r13's do not.

Usage (Docker, snapshot at /lf):  python code_hash_gap.py [--label TEXT]
"""
import argparse

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--label", default="snapshot", help="a name for this run in the output")
args = ap.parse_args()

from lfviz import registry, runs  # noqa: E402

print(f"[{args.label}]")
for w in ("r01_ab_switch_2d", "r12_double_slit_2d", "r13_arrival_times_2d"):
    files = registry.code_files(w)
    r12 = [str(f).split("visualizations/")[-1] for f in files if "r12_double_slit_2d" in str(f)]
    registry.load(w)
    print(f"  {w}: code_hash {registry.code_hash(w)}; r12's files read: {len(r12)}; imports at run time: "
          f"{sorted(runs._world_deps(w))}")
