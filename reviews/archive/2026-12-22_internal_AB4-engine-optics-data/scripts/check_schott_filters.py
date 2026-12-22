# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review of AB4 step E-DATA: compare ``core.data_optics.FILTER_GLASSES`` with SCHOTT's «Optical Filter Glass Data
Sheets» re-downloaded by the reviewer (``pdftotext -layout`` of each sheet's two pages, one text file per glass).

Written independently of the builder's ``parse_schott_filters.py``: every internal-transmittance row of the sheet's
table (any mantissa length, «<» kept), P_d, d, the Sellmeier coefficients and range, the printed indices, the
colorimetric table and the status date. Prints every difference and the rows the module leaves out.

Usage: PYTHONPATH=<repo>/lfphys python check_schott_filters.py GLASS=FILE [GLASS=FILE ...]
"""
import argparse
import re

from lfphys.core import data_optics as D


def num(s):
    return float(s.replace(",", "."))


def parse(text):
    p1, _, p2 = text.partition("\f")
    rec = {}
    rec["Pd"] = num(re.search(r"Pd\s*=\s*([0-9,]+)", p1).group(1))
    rec["d"] = num(re.search(r"d\s*=\s*([0-9,]+)\s*mm", p1).group(1))
    rec["status"] = re.search(r"Status\s+([0-9.]+)", p1).group(1)
    sv = re.search(r"valid from\s+([0-9]+)\s*nm to\s+([0-9]+)\s*nm", p1)
    rec["sell"] = (float(sv.group(1)), float(sv.group(2)))
    rec["B"] = tuple(num(v) for _, v in sorted(re.findall(r"B\s+([123])\s+=?\s*([0-9,]+)", p1)))
    rec["C"] = tuple(num(v) for _, v in sorted(re.findall(r"C\s+([123])\s+=?\s*([0-9,]+(?:E[-+][0-9]+)?)\s*µm", p1)))
    rec["n"] = [(k, v.replace(",", ".")) for k, v in re.findall(r"n\s+([A-Za-z])\s+\(\s*[0-9,]+ nm\)\s*=\s*([0-9,]+)", p1)]
    col = {}
    for q in ("x", "y", "Y", "ld", "Pe"):
        col[q] = [tuple(v.replace(",", ".") for v in m) for m in
                  re.findall(r"\s" + q + r"\s{2,}([0-9,]+)(?: nm)?\s+([0-9,]+)(?: nm)?\s+([0-9,]+)(?: nm)?", p1)]
    rec["colour"] = col
    tab = []
    on = False
    for line in p2.splitlines():
        if "Internal transmittance" in line:
            on = True
        if not on:
            continue
        for m in re.finditer(r"(?<![0-9,])(\d{3,4})\s+(<\s*)?([0-9],[0-9]+E[-+][0-9]{2})", line):
            tab.append((float(m.group(1)), bool(m.group(2)), m.group(3).replace(",", ".")))
    rec["tau"] = sorted(tab)
    return rec


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pairs", nargs="+", help="GLASS=pdftotext file of its two pages")
    a = ap.parse_args()
    for pair in a.pairs:
        g, path = pair.split("=", 1)
        src = parse(open(path, encoding="utf-8").read())
        mod = D.FILTER_GLASSES[g]
        print(f"== {g}")
        for k, mk in (("Pd", "Pd"), ("d", "d_ref_mm"), ("status", "status"), ("sell", "sellmeier_nm"), ("B", "B"),
                      ("C", "C")):
            print(f"  {k}: source {src[k]} module {mod[mk]} {'OK' if src[k] == mod[mk] else 'DIFFERS'}")
        mn = [(k, v) for k, _, v in mod["n_printed"]]
        print(f"  n: source {src['n']} module {mn} {'OK' if src['n'] == mn else 'DIFFERS'}")
        for ill_i, ill in enumerate(("D65", "A")):
            for q in ("x", "y", "Y", "ld", "Pe"):
                s = src["colour"][q][ill_i] if len(src["colour"][q]) > ill_i else None
                m = mod["colour"][ill][q]
                if s != m:
                    print(f"  colour {ill} {q}: source {s} module {m} DIFFERS")
        rows = {r[0]: r for r in src["tau"]}
        mrows = {lam: (lam, b, txt) for lam, b, _, txt in D._tau_rows(g)}
        diff = [(lam, rows.get(lam), mrows.get(lam)) for lam in sorted(set(rows) | set(mrows))
                if lam <= 1200 and (rows.get(lam) is None or mrows.get(lam) is None
                                    or rows[lam][1] != mrows[lam][1] or float(rows[lam][2]) != float(mrows[lam][2]))]
        print(f"  tau rows: source {len([r for r in rows if r <= 1200])} (<= 1200 nm), module {len(mrows)}, "
              f"source first {src['tau'][0]}, module first {D._tau_rows(g)[0][:2]}")
        for lam, s, m in diff:
            print(f"    {lam:.0f}: source {s} module {m}")


if __name__ == "__main__":
    main()
