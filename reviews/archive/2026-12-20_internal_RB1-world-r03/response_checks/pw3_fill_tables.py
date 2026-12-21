# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""PW3: replace the five result tables of r03's README.md and README.ru.md by r03_tables.py's output for a build.
A table is found by the start of its header row; the whole contiguous block of «|» lines is replaced.
Usage: python3 pw3_fill_tables.py --build /work/build2/rec --world /lfw (the world folder, writable)"""
import argparse
import importlib.util
from pathlib import Path

ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument("--build", required=True)
ap.add_argument("--world", required=True)
a = ap.parse_args()
spec = importlib.util.spec_from_file_location("t", str(Path(a.world) / "tests" / "r03_tables.py"))
T = importlib.util.module_from_spec(spec)
spec.loader.exec_module(T)
tabs = T.tables(a.build)
STARTS = {"en": {"closing": "| wall | closure | κ_near(0)", "wall": "| V₀ | w | κ_near(0)", "width": "| a | κ_near(0)",
                 "window": "| V_B | width |", "dist": "| L | "},
          "ru": {"closing": "| стенка | закрытие | κ_near(0)", "wall": "| V₀ | w | κ_near(0)",
                 "width": "| a | κ_near(0)", "window": "| V_B | ширина |", "dist": "| L | "}}
for lang, name in (("en", "README.md"), ("ru", "README.ru.md")):
    p = Path(a.world) / name
    lines = p.read_text(encoding="utf-8").split("\n")
    for tname, start in STARTS[lang].items():
        idx = [i for i, ln in enumerate(lines) if ln.startswith(start)]
        if tname == "dist":  # the distance table: the «| L |» header followed by the κ(0) row
            idx = [i for i in idx if i + 2 < len(lines) and lines[i + 2].startswith("| κ(0) |")]
        assert len(idx) == 1, (name, tname, idx)
        i = idx[0]
        j = i
        while j < len(lines) and lines[j].startswith("|"):
            j += 1
        lines[i:j] = tabs[tname][lang].split("\n")
        print(name, tname, "rows", j - i, "->", len(tabs[tname][lang].split("\n")))
    p.write_text("\n".join(lines), encoding="utf-8")
