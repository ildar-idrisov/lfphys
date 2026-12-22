# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""AB4 step E-DATA: parse a «Strong Lines of <element>» page of NIST's Handbook of Basic Atomic Spectroscopic Data
(SRD 108, physics.nist.gov/PhysRefData/Handbook/Tables/<element>table2.htm) into rows: the section (vacuum or air
wavelength), the intensity as printed (with its flags), the wavelength in Å as printed, the spectrum (e.g. Hg I) and
the reference code. Each number's text is kept.

Usage: python -I nist_handbook_parse.py <page.htm> [--from 3800 --to 7800]
"""
import argparse
import html
import re
import sys


def rows(text):
    s = html.unescape(re.sub(r"<[^>]+>", " ", text))
    out, section = [], None
    for line in s.splitlines():
        if "Vacuum Wavelength" in line:
            section = "vacuum"
        elif "Air Wavelength" in line:
            section = "air"
        m = re.match(r"^\s*(\d+)\s*([A-Za-z ,*]*?)\s+(\d+\.\d+)\s+([A-Z][a-z]?\s+[IVX]+)\s+(\S+)\s*$", line)
        if m and section:
            out.append((section, m.group(1), m.group(2).strip(), m.group(3), m.group(4), m.group(5)))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("page")
    ap.add_argument("--from", dest="lo", type=float, default=0.0)
    ap.add_argument("--to", dest="hi", type=float, default=1e9)
    a = ap.parse_args(argv)
    for r in rows(open(a.page, encoding="latin-1").read()):
        if a.lo <= float(r[3]) <= a.hi:
            print("\t".join(r))


if __name__ == "__main__":
    sys.exit(main())
