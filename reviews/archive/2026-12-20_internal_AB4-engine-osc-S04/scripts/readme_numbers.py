# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review R-AB4a (S04): every number of README.md against every number of README.ru.md (decimal commas read as points,
the minus sign as a hyphen): the multisets of numbers must be equal, so that no number is in one language only.

Usage:  python readme_numbers.py --dir /lf/visualizations/s04_circular_motion [--out FILE]
"""
import argparse
import json
import re
from collections import Counter
from pathlib import Path

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--dir", default="/lf/visualizations/s04_circular_motion", help="the world's folder")
ap.add_argument("--out", default="", help="write the result as JSON here too")
args = ap.parse_args()

NUM = re.compile(r"[−+-]?\d+(?:[.,]\d+)?(?:\s?[·×]\s?10[⁻⁰¹²³⁴⁵⁶⁷⁸⁹]+)?")


def numbers(text):
    return Counter(x.replace(",", ".").replace("−", "-") for x in NUM.findall(text))


d = Path(args.dir)
en, ru = numbers((d / "README.md").read_text()), numbers((d / "README.ru.md").read_text())
res = {"en_only": sorted((en - ru).items()), "ru_only": sorted((ru - en).items()), "n_en": sum(en.values()),
       "n_ru": sum(ru.values())}
print(json.dumps(res, ensure_ascii=False))
if args.out:
    Path(args.out).write_text(json.dumps(res, ensure_ascii=False, indent=1))
