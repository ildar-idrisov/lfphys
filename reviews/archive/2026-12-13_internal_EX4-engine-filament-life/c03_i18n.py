# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""C03 (review R-E4c): rule 13 (AGENTS.md §3) for the engine's new texts.

(a) every msgid the diff adds to the code (T("…") / i18n.T("…") on added lines) has a Russian translation in
    lfphys/lfphys/locales/ru.json, and every entry the diff adds to ru.json is used by the code;
(b) per added entry: Latin words left in the Russian text (formulas, units and symbols excluded; reported, not judged),
    Cyrillic in the English, and the numbers of the English against the Russian (decimal comma allowed).

Run: SNAP=… SCRATCH=… ./drun.sh c03 python /rv/c03_i18n.py --diff /out/engine_life.diff
"""
import argparse
import json
import re

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--diff", default="/out/engine_life.diff", help="the reviewed diff (default /out/engine_life.diff)")
ap.add_argument("--ru", default="/lf/lfphys/lfphys/locales/ru.json", help="the engine's Russian catalogue")
a = ap.parse_args()

diff = open(a.diff, encoding="utf-8").read()
ru = json.load(open(a.ru, encoding="utf-8"))

files, cur = {}, None
for line in diff.splitlines():
    if line.startswith("+++ b/"):
        cur = line[6:]
    elif line.startswith("+") and not line.startswith("+++") and cur:
        files.setdefault(cur, []).append(line[1:])

code_added = "\n".join(v for k, v in files.items() if k.endswith(".py") and "/tests/" not in k for v in v)
# T("…") possibly split over adjacent string literals on continuation lines
src = re.sub(r'"\s*\n\s*"', "", code_added)
ids = set(re.findall(r'\bT\(\s*"((?:[^"\\]|\\.)*)"', src))
print(f"== (a) {len(ids)} msgids on the diff's added code lines")
for m in sorted(ids):
    print(f"  {'ok ' if m in ru else 'MISSING'}  {m[:100]}")
added_ru = {}
for line in files.get("lfphys/lfphys/locales/ru.json", []):
    k, v = json.loads("{" + line.rstrip(",") + "}").popitem()
    added_ru[k] = v
print(f"{len(added_ru)} entries added to ru.json; not used on the added code lines: "
      f"{[k[:60] for k in added_ru if k not in ids] or 'none'}")

print("\n== (b) per added entry")
ALLOWED = {"P", "T", "M", "R", "atm", "CRC", "log", "lfphys", "tests", "test_data_electric", "py", "K", "d", "l", "f"}
for en, rr in added_ru.items():
    latin = [w for w in re.findall(r"[A-Za-z][A-Za-z_]+", rr) if w not in ALLOWED]
    cyr_en = re.findall(r"[А-Яа-яЁё]+", en)
    num_en = re.findall(r"\d+(?:\.\d+)?", en)
    num_ru = [x.replace(",", ".") for x in re.findall(r"\d+(?:,\d+)?", rr)]
    same = sorted(num_en) == sorted(num_ru)
    print(f"- EN: {en[:90]}…" if len(en) > 90 else f"- EN: {en}")
    print(f"  Latin words in RU (beyond symbols/units): {latin or 'none'}; Cyrillic in EN: {cyr_en or 'none'}; "
          f"numbers equal: {same}" + ("" if same else f" (EN {num_en} / RU {num_ru})"))
