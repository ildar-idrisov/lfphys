# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Parse SCHOTT's «Optical Filter Glass Data Sheet Collection» (pdftotext -layout output) into one JSON record per
glass: the reflection factor, reference thickness, refractive indices, Sellmeier coefficients and validity, the
guaranteed spectral values, the colorimetric table and the internal transmittance table exactly as printed (the text
of each number kept)."""
import argparse
import json
import re


def parse(text):
    pages = text.split("\f")
    out = {}
    for i, p in enumerate(pages):
        m = re.search(r"Reflection factor.*?P\s*d\s*=\s*([0-9,]+)", p, re.S)
        if not m:
            continue
        head = p[:m.start()]
        name = re.findall(r"^\s*([A-Z][A-Z0-9-]+(?:\s?NEW)?)\s*$", head, re.M)
        if not name:
            continue
        g = name[-1].replace(" NEW", "").strip()
        rec = {"page": i + 1, "Pd": m.group(1)}
        rd = re.search(r"d\s*=\s*([0-9,]+)\s*mm", p)
        rec["d_ref_mm"] = rd.group(1) if rd else None
        rec["n"] = re.findall(r"n\s+([A-Za-z']+)\s*\(\s*([0-9,]+) nm\)\s*=\s*([0-9,]+)", p)
        rec["edge"] = re.findall(r"li\s*0,5\s*=\s*([0-9]+) nm ± ([0-9]+) nm", p)
        rec["edge_s"] = re.findall(r"ls\s*\(ti,U\s*=\s*([0-9E,+-]+)\)\s*=\s*([0-9]+) nm", p)
        rec["edge_p"] = re.findall(r"lp\s*\(ti,L\s*=\s*([0-9,]+)\)\s*=\s*([0-9]+) nm", p)
        sv = re.search(r"valid from\s+([0-9]+)\s*nm to\s+([0-9]+)\s*nm", p)
        rec["sellmeier_valid_nm"] = sv.groups() if sv else None
        rec["B"] = re.findall(r"B\s+([123])\s+=?\s*([0-9,.E+-]+)", p)
        rec["C"] = re.findall(r"C\s+([123])\s+=?\s*([0-9,.E+-]+)\s*µm", p)
        rec["guaranteed"] = re.findall(r"ti\s+\(([0-9]+) nm\)\s+([≤≥<>=]+)\s*([0-9,E+-]+)", p)
        rec["status"] = re.findall(r"Status\s+([0-9.]+)", p)
        # colorimetric rows: x, y, Y, ld, Pe under D65 then A
        rows = re.findall(r"\b(x|y|Y|ld|Pe)\s{2,}([0-9,]+(?: nm)?)\s+([0-9,]+(?: nm)?)\s+([0-9,]+(?: nm)?)", p)
        rec["colour_rows"] = rows
        rec["colour_thickness"] = re.findall(r"Reference thickness\s+([0-9,]+ mm)\s+([0-9,]+ mm)\s+([0-9,]+ mm)", p)
        # the table on the next page
        q = pages[i + 1] if i + 1 < len(pages) else ""
        tab = []
        for line in q.splitlines():
            # any mantissa length: RG610 and GG495 print «< 1,0E-05» from 200 to 310 nm and «< 1,000E-05» from 320 nm
            # (the four-digit pattern of the first version dropped those 12 rows: review R-AB4b-DATA S1)
            for mm in re.finditer(r"(\d{3,4})\s+(<\s*)?([0-9],[0-9]+E[-+][0-9]{2})", line):
                tab.append((int(mm.group(1)), "<" if mm.group(2) else "", mm.group(3)))
        rec["tau"] = sorted(tab)
        rec["status2"] = re.findall(r"Status\s+([0-9.]+)", q)
        out[g] = rec
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("text", help="pdftotext -layout output of the collection")
    ap.add_argument("out", help="JSON file to write")
    a = ap.parse_args()
    recs = parse(open(a.text, encoding="utf-8").read())
    json.dump(recs, open(a.out, "w"), indent=1, ensure_ascii=False)
    for g, r in recs.items():
        print(g, r["page"], r["Pd"], r["d_ref_mm"], len(r["tau"]), r["n"][:3], r["sellmeier_valid_nm"])


if __name__ == "__main__":
    main()
