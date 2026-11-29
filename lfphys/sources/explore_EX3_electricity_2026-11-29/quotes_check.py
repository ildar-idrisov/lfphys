# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""EX3 electricity design (2026-11-29): every «…» segment of the design searched in the downloaded texts (and in
AGENTS.md and the audiences plan, for the owner's words and the programme's quotations). Whitespace, line-break hyphens,
typographic quotes and dashes are normalised on both sides; a segment with «…» or «...» inside is split at the
ellipsis and each part searched. argv: the design file, the report file, then the text files to search."""
import re
import sys


def norm(s):
    s = s.replace("\u00ad", "").replace("\x02", " ")
    s = re.sub(r"\n>[ ]?", "\n", s)                 # the owner's words are block quotes in AGENTS.md
    s = re.sub(r"-\s*\n\s*", "-", s)
    for a, b in (("\u201c", '"'), ("\u201d", '"'), ("\u2019", "'"), ("\u2018", "'"), ("\u2013", "-"),
                 ("\u2014", "-"), ("\u2212", "-"), ("\ufb01", "fi"), ("\ufb02", "fl"), ("\u2009", " "),
                 ("\u00a0", " "), ("\u2126", "\u03a9"), ("\u00b5", "\u03bc")):
        s = s.replace(a, b)
    s = re.sub(r"\s+", " ", s)
    return s.strip()


design = open(sys.argv[1], encoding="utf-8").read()
out = open(sys.argv[2], "w", encoding="utf-8")
corpus = ""
for p in sys.argv[3:]:
    corpus += " " + norm(open(p, encoding="utf-8", errors="replace").read())
nospace = corpus.replace(" ", "")
# top-level «…» segments (nested « » inside a quotation are kept as part of it)
segs, depth, cur = [], 0, ""
for ch in design:
    if ch == "«":
        if depth:
            cur += ch
        depth += 1
    elif ch == "»" and depth:
        depth -= 1
        if depth:
            cur += ch
        else:
            segs.append(cur)
            cur = ""
    elif depth:
        cur += ch
found = missing = 0
# segments that are this design's own names (worlds, screens, parts, presets, labels) are listed as «name», not checked
OWN = ("A lamp in a circuit", "Alternating current, a diode and a capacitor", "Transformer, inverter and soft switching",
       "Electrons in a wire: I = nqvA", "The light-second circuit: where the lamp's energy comes from", "The circuit",
       "A lamp's current against its voltage", "Current against voltage", "Cold and hot", "Above the rating",
       "Peak, RMS and ripple", "The time constant", "Soft switching", "The transformer's two inductances",
       "When does a leg switch softly?", "Dead time and distortion", "Drift and diffusion", "Find n from the drift",
       "Find n from the Hall voltage", "Lenz's bench", "Veritasium, lossless wires", "Veritasium, copper wires",
       "A matched lamp", "A 1 km bench", "inside the wire", "How the current flows", "how the current flows",
       "in series at A", "across the lamp", "across the lamp and the ammeter", "▶ Compute live", "construction kit",
       "very long", "infinitely long", "M2 `core.circuits`", "Filter", "Transformer", "Inverter")
for s in segs:
    parts = [norm(p).strip(" .,;:") for p in re.split(r"…|\.\.\.", s)]
    parts = [p for p in parts if len(p) >= 4]
    if not parts:
        continue
    if norm(s) in OWN or s.startswith("In the light-second circuit with real wires"):
        print("name    " + s.replace("\n", " ")[:150], file=out)
        continue
    ok = all((p in corpus) or (p.replace(" ", "") in nospace) for p in parts)
    found += ok
    missing += not ok
    print(("found   " if ok else "MISSING ") + s.replace("\n", " ")[:150], file=out)
print(f"\n{found} found, {missing} missing of {found + missing} segments", file=out)
