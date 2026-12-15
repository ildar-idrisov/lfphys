# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review R-W (r01): the proposed fix of the code-hash gap (``proposals/code_hash_world_imports.diff``, run with the patched
``registry.py`` mounted over the snapshot's). For every world: the static imports (``registry.world_imports``) against
the run-time ones (``runs._world_deps`` after ``registry.load``), whether its list of hashed files changed other than
by the imported worlds' files, and r01's, r12's and r13's hashes (run once more with r12 edited: r01's and r13's change).

Usage (Docker, snapshot at /lf, the patched registry mounted over it):  python code_hash_fix_check.py [--label TEXT]
"""
import argparse

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--label", default="patched", help="a name for this run in the output")
args = ap.parse_args()

from lfviz import registry, runs  # noqa: E402

print(f"[{args.label}]")
bad = []
for w in registry.viz_ids():
    static = registry.world_imports(w)
    try:
        registry.load(w)
    except Exception as e:  # noqa: BLE001
        print(f"  {w}: not loadable here ({type(e).__name__})")
        continue
    rt = sorted(runs._world_deps(w))
    if static != rt:
        bad.append((w, static, rt))
    if static:
        print(f"  {w}: imports {static} (at run time {rt})")
print(f"  worlds whose static and run-time imports differ: {bad}")
for w in ("r01_ab_switch_2d", "r12_double_slit_2d", "r13_arrival_times_2d"):
    n12 = sum("r12_double_slit_2d" in str(f) for f in registry.code_files(w))
    print(f"  {w}: code_hash {registry.code_hash(w)} (code_hash_current {registry.code_hash_current(w)}); r12 files "
          f"read {n12}")
