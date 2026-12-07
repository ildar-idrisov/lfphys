# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""EX4 design (2026-12-07): every «…» quotation of the design searched in the texts downloaded for it.

The texts (PDFs converted by pdftotext in its layout and raw modes, HTML pages stripped of their tags, the IOP .doc's
strings, PhET's model notes, AGENTS.md for the owner's words) lie in one directory outside the repository. A quotation
is found when its words, with whitespace, line breaks and the PDF's interleaved column gaps normalised (every run of
whitespace one space; typographic apostrophes and hyphens unified; a trailing full stop optional), occur in one text.
The design's own names (screens, display texts such as «OL») are listed apart.

Usage (Docker): python -I quotes_check.py <design.md> <corpus directory>
"""
import os
import re
import sys

OWN = {  # the design's own names: worlds', screens' and lab parts' titles, readouts, wording of the questions
    "OL", "new", "новое", "yoke removed", "The oscillating circuit, resonance and the transformer",
    "Ohm's law and the resistance of a wire", "Series, parallel and mixed connections",
    "EMF and internal resistance of a cell", "the core's height per the shop page", "no specified accuracy",
    "Free oscillations", "Power line", "Alternating current in a series RLC circuit", "The period of free oscillations",
    "A transformer's ratio", "Current and voltage", "Current against voltage and resistance", "The resistance of a wire",
    "Regulating the current", "Voltages in series", "Currents in parallel", "A mixed connection", "the rule fails",
    "A complete circuit", "EMF and internal resistance from U(I)", "Short circuit", "снять ярмо", "батарейка 4,5 В",
    "искусственный элемент", "Resonance", "Transformer", "Connections"}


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
    main(sys.argv[1], sys.argv[2])
