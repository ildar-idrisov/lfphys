# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review of AB4 step E-DATA: ``core.data.SODA_LIME_RUBIN_CLEAR_K`` and the ``soda_lime_rubin`` formula against the
reviewer's own downloads: Rubin's LBL-13572 scan (escholarship.org qt8vm0x7jd, ``pdftotext -layout``) and
refractiveindex.info's ``glass/misc/soda-lime/nk/Rubin-clear.yml``. Table 2's rows are read from the OCR where its
digits are clean (lambda, n, the clear glass's mantissa; the exponent from the OCR's last digit); every module row is
compared with the yml; n of every readable row with eq. (7) rounded to three decimals.

Usage: python check.py RUBIN_TXT RUBIN_CLEAR_YML
"""
import argparse
import re

from lfphys.core import data


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("txt")
    ap.add_argument("yml")
    a = ap.parse_args()
    mod = {r.split()[0]: r.split()[1] for r in data.SODA_LIME_RUBIN_CLEAR_K.strip().splitlines()}
    yml = {}
    on = False
    for line in open(a.yml, encoding="utf-8"):
        if "data: |" in line:
            on = True
            continue
        if on:
            p = line.split()
            if len(p) == 2 and re.match(r"^\d", p[0]):
                yml[p[0]] = p[1]
            elif p and not re.match(r"^\d", p[0]):
                on = False
    same = sum(abs(float(mod[k]) - float(v)) == 0 for k, v in yml.items() if k in mod)
    print(f"module rows {len(mod)}, yml rows {len(yml)}, equal values {same}; "
          f"keys equal {sorted(map(float, mod)) == sorted(map(float, yml))}")
    ocr = {}
    for line in open(a.txt, encoding="utf-8", errors="replace"):
        m = re.match(r"^\s*(\d\.\d{2})\s+(\d\.\d{3})\s+(\d)\.\s?(\d)\s?(\d)\s?(\d)\s*[xX]\s*[1l][oO0]\s*-\s*(\d)\b", line)
        if m:
            ocr[m.group(1)] = (m.group(2), f"{m.group(3)}.{m.group(4)}{m.group(5)}{m.group(6)}E-{m.group(7)}")
    agree = differ = 0
    for k, (n, kap) in sorted(ocr.items(), key=lambda t: float(t[0])):
        key = k if k in mod else k[:-1] if k.endswith("0") and k[:-1] in mod else None
        if key is None:
            print("  OCR row not in the module:", k)
            continue
        if float(kap) == float(mod[key]):
            agree += 1
        else:
            differ += 1
            print(f"  {k}: OCR {kap} module {mod[key]}")
        u = float(k)
        f = 1.5130 - 0.003169 * u * u + 0.003962 / (u * u)
        if f"{f:.3f}" != n:
            print(f"  n at {k}: OCR {n}, eq. (7) {f:.5f}")
    print(f"OCR rows read cleanly {len(ocr)}: kappa agree {agree}, differ {differ}")
    print("module rows not read cleanly by this OCR regex:", sorted(set(mod) - set(ocr), key=float))


if __name__ == "__main__":
    main()
