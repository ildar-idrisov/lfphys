# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""AB4 step E-DATA: check the refractiveindex.info transcription of Rubin's Table 2 («Absorption coefficients in the
solar spectrum for window glasses», column Clear; LBL-13572, 1985) against the report's own text layer (an OCR of the
scan: pdftotext -layout of pages 17-19), row by row: lambda, n (three decimals) and the clear glass's k (mantissa and
exponent where the OCR reads them as digits). Rows the OCR garbles are listed for a check by eye on the rendered page;
n is also compared with Rubin's eq. (7), n = 1.5130 - 0.003169 lambda^2 + 0.003962 / lambda^2, rounded to three
decimals.

Usage: python -I rubin_check.py <rubin pages 17-19 text> <Rubin-clear.yml>
"""
import argparse
import re
import sys


def ocr_rows(text):
    rows = {}
    for line in text.splitlines():
        m = re.match(r"^\W*(\d\.\d{2})\s+(\d\.\d{3})\s+(\d\.\s?\d{2,3})\s*[xX]\s*\S*?[-—]\s*(\S+)", line)
        if m:
            mant = m.group(3).replace(" ", "")
            rows[m.group(1)] = (m.group(2), mant, m.group(4))
    return rows


def db_rows(yml):
    out = {}
    on = False
    for line in open(yml):
        if "tabulated k" in line:
            on = True
            continue
        if on:
            p = line.split()
            if len(p) == 2 and re.match(r"\d", p[0]):
                out[p[0]] = p[1]
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("text")
    ap.add_argument("yml")
    a = ap.parse_args(argv)
    ocr = ocr_rows(open(a.text, encoding="utf-8").read())
    db = db_rows(a.yml)
    agree = differ = unread = 0
    nbad = []
    for lam, k in db.items():
        key = f"{float(lam):.2f}"
        if key not in ocr:
            unread += 1
            print(f"{lam}: not in the OCR rows (check by eye)  db {k}")
            continue
        n, mant, ex = ocr[key]
        nf = 1.5130 - 0.003169 * float(lam) ** 2 + 0.003962 / float(lam) ** 2
        if f"{nf:.3f}" != n:
            nbad.append((lam, n, f"{nf:.4f}"))
        dm, de = k.upper().split("E")
        ok_m = f"{float(dm):.3f}" == f"{float(mant):.3f}"
        ok_e = (not re.fullmatch(r"\d", ex)) or int(ex) == -int(de)
        if ok_m and ok_e:
            agree += 1
        else:
            differ += 1
            print(f"{lam}: db {k}  OCR {mant} x 10^-{ex}  <-- differs")
    print(f"rows in the database {len(db)}, OCR rows {len(ocr)}; agree {agree}, differ {differ}, not read {unread}")
    print(f"n of Table 2 against eq. (7) rounded to 3 decimals: {len(nbad)} differ {nbad}")


if __name__ == "__main__":
    sys.exit(main())
