# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""EX4 step E-D4 (review R-E4a C3): the E24 and E96 series of ``theories.models.circuit_parts`` read from Vishay Dale's
«Standard Electronic Decade Value Tables» (Document Number 31001, https://www.vishay.com/docs/31001/dectable.pdf,
sha256 4f95b883b667801c…), and compared with the module's tables and with E96 = 10^(i/96) to three digits.

Input: the table's text, ``pdftotext -layout dectable.pdf dectable.layout.txt`` (poppler), given as --text.
Output: ``ed4_parse_decade.txt`` (run: ``python ed4_parse_decade.py --text <dectable.layout.txt>``).
"""
import argparse
import re
import sys


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--text", required=True)
    a = ap.parse_args()
    lines = [ln.rstrip("\n") for ln in open(a.text, encoding="utf-8")]
    rows = [ln for ln in lines if re.match(r"^\s+\d\d\.\d\s", ln)]
    cols = [m.start() for m in re.finditer(r"\S+", rows[0])]
    if len(cols) != 14:
        raise SystemExit(f"expected 14 columns in the first row, found {len(cols)}")
    table = {k: [] for k in range(14)}
    for ln in rows:
        for m in re.finditer(r"\S+", ln):
            if m.group() == "-":
                continue
            table[min(range(14), key=lambda k: abs(cols[k] + 2 - (m.start() + 2)))].append(float(m.group()))
    e96 = sorted(sum((table[k] for k in (1, 3, 5, 7, 9, 11)), []))      # columns: E192, E96 alternating, E24, E12
    e24 = [v / 10 for v in table[12]]
    print(f"rows {len(rows)}; E96 {len(e96)} values, E24 {len(e24)}")
    bad = [(i, v) for i, v in enumerate(e96) if abs(round(10 ** (1 + i / 96), 1) - v) > 1e-9]
    print("E96 against round(10^(i/96), 3 digits): mismatches", bad)
    from lfphys.theories.models import circuit_parts as P
    e96m = [round(v * 10) for v in e96]
    e24m = [round(v * 10) for v in e24]
    print("the module's E96 equals the table's:", tuple(e96m) == P.E96)
    print("the module's E24 equals the table's:", tuple(e24m) == P.E24, e24m)
    return 0 if tuple(e96m) == P.E96 and tuple(e24m) == P.E24 else 1


if __name__ == "__main__":
    sys.exit(main())
