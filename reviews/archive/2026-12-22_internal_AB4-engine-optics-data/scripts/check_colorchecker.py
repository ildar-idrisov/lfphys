# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review of AB4 step E-DATA: ``core.data_optics.COLORCHECKER_SG_LIU`` against the Zenodo 5730472 workbook
re-downloaded by the reviewer (read with the standard library: the .xlsx unpacked into a folder), and an identification
of the 24 classic colours that does not use BabelColor's spectra: each SG patch's colour under a 6504 K Planck source
(the engine's CMF fit, linear sRGB, scaled so that white 9.5 has G = 243) against the classic chart's widely published
sRGB values; every patch must be nearest to its own name.

Usage: python check.py XLSX_UNPACKED_DIR
"""
import argparse
import os
import re
import xml.etree.ElementTree as ET

import numpy as np

from lfphys.core import data_optics as D
from lfphys.tools import colour

NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}

#: the classic ColorChecker's nominal sRGB (8 bit), the values published with the chart's 2005+ formulation (X-Rite /
#: Pascale, widely reproduced); used only to name colours, not as data
CLASSIC_SRGB = {
    "dark skin": (115, 82, 68), "light skin": (194, 150, 130), "blue sky": (98, 122, 157), "foliage": (87, 108, 67),
    "blue flower": (133, 128, 177), "bluish green": (103, 189, 170), "orange": (214, 126, 44),
    "purplish blue": (80, 91, 166), "moderate red": (193, 90, 99), "purple": (94, 60, 108),
    "yellow green": (157, 188, 64), "orange yellow": (224, 163, 46), "blue": (56, 61, 150), "green": (70, 148, 73),
    "red": (175, 54, 60), "yellow": (231, 199, 31), "magenta": (187, 86, 149), "cyan": (8, 133, 161),
    "white 9.5": (243, 243, 242), "neutral 8": (200, 200, 200), "neutral 6.5": (160, 160, 160),
    "neutral 5": (122, 122, 121), "neutral 3.5": (85, 85, 85), "black 2": (52, 52, 52)}


def read_sheet(folder, name):
    wb = ET.parse(os.path.join(folder, "xl", "workbook.xml")).getroot()
    rels = ET.parse(os.path.join(folder, "xl", "_rels", "workbook.xml.rels")).getroot()
    rid = [s.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id")
           for s in wb.iter("{%s}sheet" % NS["m"]) if s.get("name") == name][0]
    target = [r.get("Target") for r in rels if r.get("Id") == rid][0]
    ss = []
    p = os.path.join(folder, "xl", "sharedStrings.xml")
    if os.path.exists(p):
        for si in ET.parse(p).getroot().iter("{%s}si" % NS["m"]):
            ss.append("".join(t.text or "" for t in si.iter("{%s}t" % NS["m"])))
    rows = []
    for row in ET.parse(os.path.join(folder, "xl", target.lstrip("/").removeprefix("xl/"))).getroot().iter(
            "{%s}row" % NS["m"]):
        cells = {}
        for c in row.iter("{%s}c" % NS["m"]):
            v = c.find("m:v", NS)
            col = re.match(r"[A-Z]+", c.get("r")).group(0)
            if v is None:
                continue
            cells[col] = ss[int(v.text)] if c.get("t") == "s" else v.text
        rows.append(cells)
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder")
    a = ap.parse_args()
    readme = read_sheet(a.folder, "Read me")
    print("Read me sheet:", [list(r.values()) for r in readme][:12])
    rows = read_sheet(a.folder, "Spectral_SG140")
    print("header:", [rows[0][k] for k in sorted(rows[0], key=lambda s: (len(s), s))][:6], "...")
    print("first rows:", [[r[k] for k in sorted(r, key=lambda s: (len(s), s))][:3] for r in rows[1:4]])
    # find the rows: first column the patch number, then 31 values
    table = {}
    for r in rows[1:]:
        keys = sorted(r, key=lambda s: (len(s), s))
        vals = [r[k] for k in keys]
        try:
            num = int(float(vals[0]))
        except ValueError:
            continue
        table[num] = [float(v) for v in vals[1:32]]
    print("patches in the workbook:", len(table))
    mod = {int(l.split()[0]): [float(v) for v in l.split()[1:]] for l in D.COLORCHECKER_SG_LIU.strip().splitlines()}
    worst = 0.0
    for num, v in mod.items():
        d = np.max(np.abs(np.array(v) - np.round(np.array(table[num]), 4)))
        worst = max(worst, d)
    print(f"module rows {len(mod)}: max |module - workbook rounded to 4 decimals| {worst:.1e}")
    # identification by colour
    lam = np.arange(400.0, 701.0)
    from lfphys.core.optics import radiation
    E = radiation.planck_lambda(lam * 1e-9, 6504.0)
    cm = colour.cmfs(lam)
    rgb = {}
    for nm in D.chart_patches():
        R = D.chart_reflectance(nm, lam)
        XYZ = np.array([np.sum(E * R * cm[:, i]) for i in range(3)])
        rgb[nm] = colour.XYZ_TO_SRGB @ XYZ
    g_white = rgb["white 9.5"][1]
    enc = {}
    for nm, lin in rgb.items():
        lin = np.clip(lin / g_white * ((243 / 255 + 0.055) / 1.055) ** 2.4, 0, 1)
        enc[nm] = 255 * np.where(lin <= 0.0031308, 12.92 * lin, 1.055 * lin ** (1 / 2.4) - 0.055)
    ok = 0
    for nm in D.chart_patches():
        dist = {k: float(np.linalg.norm(enc[nm] - np.array(v))) for k, v in CLASSIC_SRGB.items()}
        best = sorted(dist, key=dist.get)
        own = dist[nm]
        ok += best[0] == nm
        print(f"  SG {D.chart_patch_number(nm):3d} {nm:14s} sRGB {np.round(enc[nm]).astype(int)} nominal "
              f"{CLASSIC_SRGB[nm]} d_own {own:5.1f} nearest {best[0]} ({dist[best[0]]:.1f}), next {best[1]} "
              f"({dist[best[1]]:.1f})")
    print(f"nearest is its own name: {ok} of 24")


if __name__ == "__main__":
    main()
