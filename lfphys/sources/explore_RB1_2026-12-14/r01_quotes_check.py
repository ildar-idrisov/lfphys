# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""RB1 design, step D-R01 (2026-12-14): every «…» quotation of final.md searched in the texts downloaded for it (dl/), the repository texts it quotes (the plan, scene.py) collected in one corpus directory.

The texts (PDFs converted by pdftotext in its layout and raw modes, HTML pages stripped of their tags, the IOP .doc's
strings, PhET's model notes, AGENTS.md for the owner's words) lie in one directory outside the repository. A quotation
is found when its words, with whitespace, line breaks and the PDF's interleaved column gaps normalised (every run of
whitespace one space; typographic apostrophes and hyphens unified; a trailing full stop optional), occur in one text.
The design's own names (screens, display texts such as «OL») are listed apart.

Usage: python -I quotes_check.py <final.md> <corpus directory>
"""
import argparse
import os
import re

OWN = {"r15_ab_switch", "When is the Aharonov–Bohm phase acquired? A flux switched during the flight", "Switch time", "Ramp", "Real interferometers", "When is the Aharonov–Bohm phase acquired?", "time-dependent AB: magnetic and electric", "computes the observable that the published formulas disagree on; the TDSE follows the first-order line integral; four literal readings are excluded for this geometry", "ramp time against transit time and packet length"}


def norm(s: str) -> str:
    s = s.replace("’", "'").replace("‘", "'").replace("\u00ad", "").replace("‐", "-").replace("−", "-")
    s = re.sub(r"(?m)^\s*>\s?", "", s)            # Markdown block quotes (AGENTS.md)
    s = re.sub(r"-\s*\n\s*", "-", s)
    return re.sub(r"\s+", " ", s).strip()


def main(design, corpus):
    text = open(design, encoding="utf-8").read()
    quotes = re.findall(r"«([^«»]+)»", text)
    docs = {}
    for f in sorted(os.listdir(corpus)):
        docs[f] = norm(open(os.path.join(corpus, f), encoding="utf-8", errors="replace").read())
    found, missing, own = [], [], []
    for q in dict.fromkeys(quotes):
        if norm(q) in {norm(o) for o in OWN}:
            own.append(q)
            continue
        nq = norm(q).rstrip(".")
        where = [f for f, d in docs.items() if nq in d]
        (found if where else missing).append((q, where[:2]))
    print(f"{len(quotes)} quotations ({len(dict.fromkeys(quotes))} distinct): {len(found)} found, {len(missing)} missing, "
          f"{len(own)} the design's own names")
    for q, w in found:
        print(f"  found in {', '.join(w)}: «{q[:90]}{'…' if len(q) > 90 else ''}»")
    for q, _ in missing:
        print(f"  MISSING: «{q}»")
    print("own names:", ", ".join(f"«{q}»" for q in own))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("design")
    ap.add_argument("corpus")
    a = ap.parse_args()
    main(a.design, a.corpus)
