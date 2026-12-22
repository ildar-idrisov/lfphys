# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""AB4 step E-DATA: dump one sheet of an unpacked .xlsx (the XML parts) as tab-separated text, the cells' text as
stored (shared strings resolved), without any spreadsheet library.

Usage: python -I xlsx_dump.py <unpacked xlsx dir> <sheetN.xml> [--rows N]
"""
import argparse
import os
import re
import sys
import xml.etree.ElementTree as ET

NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}


def col(ref):
    s = re.match(r"[A-Z]+", ref).group(0)
    n = 0
    for ch in s:
        n = n * 26 + ord(ch) - 64
    return n - 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("dir")
    ap.add_argument("sheet")
    ap.add_argument("--rows", type=int, default=10 ** 9)
    a = ap.parse_args(argv)
    ss = []
    p = os.path.join(a.dir, "xl", "sharedStrings.xml")
    if os.path.exists(p):
        for si in ET.parse(p).getroot().findall("m:si", NS):
            ss.append("".join(t.text or "" for t in si.iter("{%s}t" % NS["m"])))
    root = ET.parse(os.path.join(a.dir, "xl", "worksheets", a.sheet)).getroot()
    for i, row in enumerate(root.iter("{%s}row" % NS["m"])):
        if i >= a.rows:
            break
        cells = {}
        for c in row.findall("m:c", NS):
            v = c.find("m:v", NS)
            t = c.get("t")
            if v is None:
                is_ = c.find("m:is", NS)
                val = "".join(x.text or "" for x in is_.iter("{%s}t" % NS["m"])) if is_ is not None else ""
            else:
                val = ss[int(v.text)] if t == "s" else v.text
            cells[col(c.get("r"))] = val
        if cells:
            print("\t".join(cells.get(k, "") for k in range(max(cells) + 1)))


if __name__ == "__main__":
    sys.exit(main())
