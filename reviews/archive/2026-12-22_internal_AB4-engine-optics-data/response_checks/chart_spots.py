# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Response to review R-AB4b-DATA (S4): read the 24 classic patches' reflectances at 450, 550 and 650 nm from Liu et
al.'s workbook (Zenodo 5730472, «database for spectral estimation.xlsx», unpacked; read with the review's own reader in
``../scripts/check_colorchecker.py``), rounded to the module's four decimals: the literal ``CHART_WORKBOOK`` of
``lfphys/tests/test_optics_data.py`` (the SG number of each name from the SG layout, rows 2-5, columns E-J).

Usage: python chart_spots.py XLSX_UNPACKED_DIR
"""
import argparse
import importlib.util
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder")
    a = ap.parse_args()
    spec = importlib.util.spec_from_file_location("cc", os.path.join(HERE, "..", "scripts", "check_colorchecker.py"))
    cc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cc)
    from lfphys.core import data_optics as D
    rows = cc.read_sheet(a.folder, "Spectral_SG140")
    cols = {v: k for k, v in rows[0].items()}
    layout = [nm for row in D.COLORCHECKER_CLASSIC for nm in row]
    for i, nm in enumerate(layout):
        num = 14 * (i // 6 + 1) + 5 + i % 6
        r = [x for x in rows[1:] if x.get("A") and int(float(x["A"])) == num][0]
        vals = tuple(f"{round(float(r[cols[f'{w}nm']]), 4):g}" for w in (450, 550, 650))
        print(f'    "{nm}": ({num}, {", ".join(repr(v) for v in vals)}),')


if __name__ == "__main__":
    main()
