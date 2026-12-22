# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review of AB4 step E-DATA: ``core.data_optics.LAMP_LINES_TEXT`` against NIST's Handbook of Basic Atomic
Spectroscopic Data «Strong Lines» pages re-downloaded by the reviewer (written independently of the builder's
``nist_handbook_parse.py``): every line of the neutral spectrum in the page's air-wavelength section from 3500 to 8000 Å,
with its intensity, codes and reference, must be in the module and nothing else; also the section headings (vacuum
below 2000 Å, air above).

Usage: python check.py EL=FILE [EL=FILE ...]   (EL one of Hg, Na, He, H, Ne)
"""
import argparse
import html
import re

from lfphys.core import data_optics as D


def parse(path):
    text = html.unescape(re.sub(r"<[^>]*>", " ", open(path, encoding="latin-1").read())).replace("\xa0", " ")
    section = None
    rows = []
    for line in text.splitlines():
        if "Vacuum Wavelength" in line:
            section = "vac"
        elif "Air Wavelength" in line:
            section = "air"
        m = re.match(r"^\s*(\d+)\s+([A-Za-z ,]*?)\s+(\d{3,5}\.\d+)\s+([A-Z][a-z]? I+)\s+(\S+)\s*$", line)
        if m:
            codes = m.group(2).replace(" ", "")
            rows.append((section, m.group(3), m.group(1), codes, m.group(4), m.group(5)))
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pairs", nargs="+")
    a = ap.parse_args()
    for pair in a.pairs:
        el, path = pair.split("=", 1)
        rows = parse(path)
        neutral = D.LAMP_SPECTRA[el]
        want = [(w, i, c or "-", r) for s, w, i, c, sp, r in rows
                if s == "air" and sp == neutral and 3500 <= float(w) <= 8000]
        have = [tuple(l.split()) for l in D.LAMP_LINES_TEXT[el].strip().splitlines()]
        sections = sorted({(s, float(w) < 2000) for s, w, *_ in rows})
        print(f"== {el}: page rows {len(rows)}, sections (section, below 2000 Å) {sections}")
        print(f"   page {neutral} air 3500-8000 Å: {len(want)}; module {len(have)}; equal: {want == have}")
        for x in sorted(set(want) ^ set(have), key=lambda t: float(t[0])):
            print("   ", "page only" if x in want else "module only", x)
        ions = [(w, sp) for s, w, i, c, sp, r in rows if s == "air" and sp != neutral and 3500 <= float(w) <= 8000]
        print(f"   ion lines left out in 3500-8000 Å: {len(ions)}")


if __name__ == "__main__":
    main()
