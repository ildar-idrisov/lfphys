# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S30 design: every quotation «...» of section.md searched in the downloaded texts (whitespace, hyphenation at a line's
end, typographic quotes and dashes normalised; «...» with an ellipsis inside: each piece). Prints the file of each."""
from __future__ import annotations

import argparse
import pathlib
import re
import sys


def norm(s):
    s = s.replace("\u00ad", "").replace("\ufb01", "fi").replace("\ufb02", "fl")
    s = re.sub(r"[\u2010-\u2015\u2212]", "-", s)
    s = re.sub(r"[\u201c\u201d\u201e\u00ab\u00bb\u2018\u2019\u0060\u00b4]", "'", s).replace('"', "'")
    s = re.sub(r"-\s*\n\s*", "-", s)
    s = re.sub(r"[^\w%.,()/+=':;?!-]+", " ", s)
    return re.sub(r"\s+", " ", s).strip().lower().replace("\u0451", "\u0435")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("section")
    ap.add_argument("roots", nargs="+", help="folders or files with the texts")
    a = ap.parse_args()
    texts = {}
    for r in a.roots:
        r = pathlib.Path(r)
        for f in ([r] if r.is_file() else sorted(r.rglob("*"))):
            if f.suffix in (".txt", ".md") and f.stat().st_size < 30e6:
                t = norm(f.read_text(errors="replace"))
                texts[str(f)] = (t, t.replace("-", "").replace(" ", ""))
    src = pathlib.Path(a.section).read_text()
    qs = sorted(set(re.findall(r"«([^»]+)»", src)))
    bad = 0
    for q in qs:
        hit = None
        pieces = [norm(p) for p in re.split(r"\s*(?:\.\.\.|\u2026)\s*", q) if len(norm(p)) > 3]
        for f, (t, tt) in texts.items():
            if all(p in t for p in pieces):
                hit = f; break
        if hit is None:
            for f, (t, tt) in texts.items():
                if all(p.replace("-", "").replace(" ", "") in tt for p in pieces):
                    hit = f + "  [spaces/hyphens ignored]"; break
        bad += hit is None
        print("OK  " if hit else "MISS", "«" + re.sub(r"\s+", " ", q)[:110] + "»", "<-", pathlib.Path(hit.split("  [")[0]).name + ("  [spaces ignored]" if hit and "  [" in hit else "") if hit else "-")
    print(len(qs), "quotations,", bad, "not found")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
