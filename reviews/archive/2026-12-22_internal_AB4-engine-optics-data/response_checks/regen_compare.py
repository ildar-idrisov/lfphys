# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Response to review R-AB4b-DATA (S1, S2): regenerate the literal tables of ``lfphys.core.data_optics`` from the
downloads with the corrected parser and the new lamp-line writer (``lfphys/sources/optics_data_2026-12-21/
parse_schott_filters.py``, ``make_literals.py``) and compare them, block by block, with the module.

Usage: python regen_compare.py DL_DIR WORK_DIR
  DL_DIR    the step's downloads: schott_filters/coll.txt, polariser/knight_literal_1nm.txt,
            chart/zenodo5730472/sg140.tsv, nist/hb_<element>table2.htm
  WORK_DIR  a writable folder (filters.json and the generated literals are written there)
"""
import argparse
import os
import re
import subprocess
import sys

SRC = os.path.join("lfphys", "sources", "optics_data_2026-12-21")
BLOCKS = ("RG610_TAU", "VG9_TAU", "BG25_TAU", "GG495_TAU", "KNIGHT_HN38R_T", "COLORCHECKER_SG_LIU")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("dl")
    ap.add_argument("work")
    ap.add_argument("--root", default=".")
    a = ap.parse_args(argv)
    dl = os.path.join(a.work, "dl")
    os.makedirs(os.path.join(dl, "schott_filters"), exist_ok=True)
    for sub in ("polariser", "chart", "nist"):
        link = os.path.join(dl, sub)
        if not os.path.lexists(link):
            os.symlink(os.path.abspath(os.path.join(a.dl, sub)), link)
    src = os.path.join(a.root, SRC)
    subprocess.run([sys.executable, "-I", os.path.join(src, "parse_schott_filters.py"),
                    os.path.join(a.dl, "schott_filters", "coll.txt"), os.path.join(dl, "schott_filters", "filters.json")],
                   capture_output=True, text=True, check=True)
    out = os.path.join(a.work, "literals.py")
    subprocess.run([sys.executable, "-I", os.path.join(src, "make_literals.py"), dl, out], check=True)
    gen = open(out, encoding="utf-8").read()
    mod = open(os.path.join(a.root, "lfphys", "lfphys", "core", "data_optics.py"), encoding="utf-8").read()
    bad = 0

    def blk(s, name):
        return re.search(r"^" + name + r' = """\n(.*?)"""', s, re.S | re.M).group(1)

    for name in BLOCKS:
        same = blk(mod, name) == blk(gen, name)
        bad += not same
        print(f"{name:20s} {len(blk(gen, name).splitlines()):4d} rows  {'identical' if same else 'DIFFERENT'}")
    for name, end in (("FILTER_GLASSES = {", "\n}\n"), ("LAMP_LINES = {", "\n}\n")):
        a_ = mod[mod.index(name):mod.index(end, mod.index(name))]
        b_ = gen[gen.index(name):gen.index(end, gen.index(name))]
        bad += a_ != b_
        print(f"{name[:-4]:20s}            {'identical' if a_ == b_ else 'DIFFERENT'}")
    print("all identical" if not bad else f"{bad} blocks differ")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
