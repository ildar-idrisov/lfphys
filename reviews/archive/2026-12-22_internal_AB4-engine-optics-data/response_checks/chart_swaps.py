# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Response to review R-AB4b-DATA (S4): how strong is the name-based identification of the chart's patches
(``lfphys/tests/test_optics_data.py::test_chart_patches_identified_by_their_names``)? Every one of the 276 swaps of
two patch names must break at least one of its conditions; prints the CIELAB values and, per swap, the broken
conditions' count.

Usage: python chart_swaps.py   (from the repository root, ``lfphys`` and ``lfphys/tests`` importable)
"""
import argparse
import itertools
import os
import sys


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=".", help="the repository's root (default: the current folder)")
    a = ap.parse_args(argv)
    sys.path.insert(0, os.path.join(a.root, "lfphys", "tests"))
    import test_optics_data as T
    from lfphys.core import data_optics as D
    lab = T._chart_lab()
    for nm, (L, C, h) in lab.items():
        print(f"{nm:14s} L* {L:6.2f}  C* {C:6.2f}  h {h:6.1f}")
    assert T._name_conditions_broken(lab) == [], T._name_conditions_broken(lab)
    names = D.chart_patches()
    weakest = None
    for x, y in itertools.combinations(names, 2):
        sw = dict(lab)
        sw[x], sw[y] = lab[y], lab[x]
        n = len(T._name_conditions_broken(sw))
        if n == 0:
            print("NOT CAUGHT:", x, y)
        if weakest is None or n < weakest[0]:
            weakest = (n, x, y)
    caught = sum(1 for x, y in itertools.combinations(names, 2)
                 if T._name_conditions_broken({**lab, x: lab[y], y: lab[x]}))
    print(f"identity: no condition broken; swaps caught: {caught} of {len(names) * (len(names) - 1) // 2}; "
          f"the fewest broken conditions: {weakest[0]} ({weakest[1]} <-> {weakest[2]})")
    return 0 if caught == len(names) * (len(names) - 1) // 2 else 1


if __name__ == "__main__":
    sys.exit(main())
