# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Response to review R-AB4b-DATA (S2): the reduced lamp-line table ``core.data_optics.LAMP_LINES`` against the
Handbook's «Strong Lines» pages as the REVIEWER re-downloaded them, read with the review's own parser
(``../scripts/check_nist_lines.py``), the grouping and the classes recomputed here independently of the builder's
``make_literals.py``: rows of the neutral spectrum in the air section from 3500 to 8000 Å; rows closer than 1 Å one
line; a line's printed intensities summed over the spectrum's largest such sum: «strong» from 0.25, «medium» from
0.05. Every module row must be such a line (its main wavelength, class and other rows), and every strong or medium
line must be in the module. Prints only wavelengths and classes (no NIST intensity is written). Also the He-Ne line on
the neon page.

Usage: python lines_against_handbook.py EL=FILE [EL=FILE ...]   (EL one of Hg, Na, He, H, Ne)
"""
import argparse
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pairs", nargs="+")
    a = ap.parse_args(argv)
    spec = importlib.util.spec_from_file_location("cnl", os.path.join(HERE, "..", "scripts", "check_nist_lines.py"))
    cnl = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cnl)
    from lfphys.core import data_optics as D
    bad = 0
    for pair in a.pairs:
        el, path = pair.split("=", 1)
        rows = cnl.parse(path)
        if el == "Ne":
            ok = any(s == "air" and w == "6328.1646" and sp == "Ne I" for s, w, i, c, sp, r in rows)
            print(f"== Ne: the He-Ne line 6328.1646 Å printed in the air section of Ne I: {ok}; "
                  f"module {D.LASERS['he_ne']['lambda_text']!r}")
            bad += not ok
            continue
        sp_want = D.LAMP_SPECTRA[el]
        lines = sorted((float(w), w, int(i)) for s, w, i, c, sp, r in rows
                       if s == "air" and sp == sp_want and 3500 <= float(w) <= 8000)
        groups = []
        for x in lines:
            if groups and x[0] - groups[-1][-1][0] < 1.0:
                groups[-1].append(x)
            else:
                groups.append([x])
        top = max(sum(g_[2] for g_ in g) for g in groups)
        want = []
        for g in groups:
            r = sum(g_[2] for g_ in g) / top
            cls = "strong" if r >= 0.25 else "medium" if r >= 0.05 else "weak"
            main = max(g, key=lambda g_: g_[2])
            if cls != "weak":
                want.append(" ".join([main[1], cls] + [g_[1] for g_ in g if g_ is not main]))
        have = D.LAMP_LINES[el].strip().splitlines()
        same = want == have
        bad += not same
        print(f"== {el}: page {sp_want} air rows 3500-8000 Å {len(lines)}, lines {len(groups)}, strong or medium "
              f"{len(want)}; module {len(have)}; equal: {same}")
        for row in have:
            print("    ", row)
        for x in sorted(set(want) ^ set(have)):
            print("    ", "page only" if x in want else "module only", x)
    print("all equal" if not bad else f"{bad} differ")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
