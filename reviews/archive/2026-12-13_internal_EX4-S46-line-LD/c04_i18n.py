# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""C04 (review R-S4d): AGENTS.md §3 rule 13 (languages) on what is new in «Power line».

(a) every msgid that the reviewed diff adds to ``locales/ru.json`` (read from the diff given, «+  "msgid": "…"» lines):
    its Russian text scanned for Latin-letter words outside a list of symbols, part numbers and names that stay as
    written (U, R, T, LD, STE, CH1, SciPy, …); its English msgid scanned for Cyrillic;
(b) the «Power line» sections of README.md and README.ru.md (from their heading to the next «### »): Cyrillic in the
    English one, Latin words in the Russian one (the same list); and the two sections' numbers compared as multisets
    (every number written in one and not the other, with «,» read as «.» in Russian);
(c) the screen's own texts the world sends: ``viz.Simulation`` on one direct and one transformed point is not run here
    (the suites' «every text a world sends translated» does that: c00); only the msgids above.

Run: ./drun.sh c04 python /rv/c04_i18n.py --diff /out/snap_vs_HEAD.diff
"""
import argparse
import collections
import json
import re
from pathlib import Path

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--diff", required=True, help="the reviewed diff against HEAD (git diff HEAD)")
ap.add_argument("--world", default="/lf/visualizations/s46_oscillating_circuit", help="the world's folder")
a = ap.parse_args()

ALLOW = set("""U I R T P L C N K E Q q d l x A B LD STE CH1 CH2 SciPy Radau MN VP3 W46b RMS rms AC DC E10 A–M A–E M E
            Cezairliyan McClure White Minges Thevenin VC Block P3 IACS Langevin ISO GND PE W J pF nF µF mF F H Hz V Ω
            mΩ kΩ MΩ µs ms s mm cm m lm µm kHz th mag e r p t u c b n m1 m2 b1 b2 dr tau how tr k mu B1 B2 B̂ H_m µ_a
            I²R U²""".split())
LAT = re.compile(r"(?<![\w{])([A-Za-z][A-Za-z'’]+)")
CYR = re.compile(r"[А-Яа-яЁё]+")


def latin_words(s):
    s = re.sub(r"\{[^}]*\}", " ", s)                 # placeholders
    s = re.sub(r"\b\d+(?:[ .,]\d+)*\b", " ", s)
    return sorted({w for w in LAT.findall(s) if w not in ALLOW and not re.fullmatch(r"[A-Z]{1,3}\d*", w)})


diff = Path(a.diff).read_text(encoding="utf-8")
blk = re.search(r"diff --git a/visualizations/s46_oscillating_circuit/locales/ru.json.*?(?=\ndiff --git|\Z)", diff, re.S)
added = []
for ln in blk.group(0).splitlines():
    m = re.match(r'^\+\s+("(?:[^"\\]|\\.)*")\s*:\s*("(?:[^"\\]|\\.)*"),?\s*$', ln)
    if m:
        added.append((json.loads(m.group(1)), json.loads(m.group(2))))
print(f"(a) {len(added)} msgids added to locales/ru.json")
nbad = 0
for en, ru in added:
    lw, cy = latin_words(ru), CYR.findall(en)
    if lw or cy:
        nbad += 1
        print(f"  msgid «{en[:110]}{'…' if len(en) > 110 else ''}»")
        if lw:
            print(f"     RU has Latin words {lw}")
        if cy:
            print(f"     EN has Cyrillic {cy}")
print(f"  {nbad} of {len(added)} entries with a word of the other language (list above; symbols and names allowed)")


def section(path, head):
    t = Path(path).read_text(encoding="utf-8")
    i = t.index(head)
    j = t.find("\n### ", i + 1)
    return t[i:j if j > 0 else None]


en = section(f"{a.world}/README.md", "### Explore «Power line»")
ru = section(f"{a.world}/README.ru.md", "### Explore «ЛЭП»") if "### Explore «ЛЭП»" in \
    Path(f"{a.world}/README.ru.md").read_text(encoding="utf-8") else None
if ru is None:
    t = Path(f"{a.world}/README.ru.md").read_text(encoding="utf-8")
    h = next(ln for ln in t.splitlines() if ln.startswith("### ") and ("ЛЭП" in ln or "линия" in ln.lower()))
    ru = section(f"{a.world}/README.ru.md", h)
print(f"\n(b) README sections: EN {len(en)} chars, RU {len(ru)} chars")
print("  Cyrillic in the EN section:", sorted(set(CYR.findall(en))))
print("  Latin words in the RU section:", latin_words(ru))
num = re.compile(r"(?<![\w.,])(\d+(?:[.,]\d+)?(?:·10[⁻⁰¹²³⁴⁵⁶⁷⁸⁹]+)?)")
ne = collections.Counter(x for x in num.findall(en))
nr = collections.Counter(x.replace(",", ".") for x in num.findall(ru))
print("  numbers in EN, not in RU:", dict(ne - nr))
print("  numbers in RU, not in EN:", dict(nr - ne))
