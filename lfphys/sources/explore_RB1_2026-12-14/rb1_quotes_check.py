# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""RB1 design (2026-12-14), the integrator's check: every «…» quotation of the design document searched in the texts
the three design steps downloaded (kept outside the repository: third-party texts) and in the repository texts it quotes.

A quotation is found when its words, normalised (Unicode NFKC; ligatures, soft hyphens and line-break hyphenation
removed; typographic apostrophes, hyphens and minus signs unified; every run of whitespace one space; a trailing full
stop optional), occur in one text; failing that, with all spaces removed on both sides (words split by a PDF's line
breaks). HTML and XML pages are stripped of scripts, styles and tags first; PDFs are skipped (their text conversions
are searched). The document's own names (worlds, screens, recordings, its own proposed wording) are listed apart.

Usage: python3 -I rb1_quotes_check.py <design.md> --corpus NAME=DIR [--corpus NAME=DIR ...] [--extra FILE ...]
Only names relative to each corpus (and the extra files' base names) are printed.
"""
import argparse
import html
import os
import re
import unicodedata

OWN = {
    "…", "first", "When is the Aharonov–Bohm phase acquired?", "Marks in space and time",
    "When is the Aharonov–Bohm phase acquired? A flux switched during the flight", "Switch time", "Ramp",
    "Real interferometers",
    "computes the observable that the published formulas disagree on; the TDSE follows the first-order line integral; "
    "four literal readings are excluded for this geometry",
    "A delayed which-path mark and its erasure with massive particles in a spatial double slit",
    "the particle decided at the slits", "an unmark always restores", "erasure is retrocausal",
    "A mark switched after the slits", "The same switch, late", "Moment of the mark", "Moment of the unmark",
    "Pulse and field edge", "Rotation axis",
    "an exact benchmark of the textbook prediction, with a design study for a neutron double-slit experiment",
    "Eight runs for one number", "Where κ comes from", "Closing a slit", "Slit width", "Wall",
    "Window in a light sheet", "a bench for the systematic floor of Sorkin tests",
}


def norm(s: str) -> str:
    s = s.replace("ﬁ", "fi").replace("ﬂ", "fl").replace("­", "").replace(" ", " ")
    s = unicodedata.normalize("NFKC", s)
    for a, b in (("’", "'"), ("‘", "'"), ("‐", "-"), ("‑", "-"), ("−", "-"), ("–", "-")):
        s = s.replace(a, b)
    s = re.sub(r"(?m)^\s*>\s?", "", s)            # Markdown block quotes (AGENTS.md)
    s = re.sub(r"(\w)-\s*\n\s*(\w)", r"\1-\2", s)   # line-break hyphenation kept as a hyphen
    return " ".join(s.split())


def read_text(path):
    try:
        s = open(path, encoding="utf-8", errors="replace").read()
    except OSError:
        return None
    if path.endswith((".html", ".htm", ".xml")):
        s = re.sub(r"<script.*?</script>", " ", s, flags=re.S)
        s = re.sub(r"<style.*?</style>", " ", s, flags=re.S)
        s = html.unescape(re.sub(r"<[^>]+>", " ", s))
    return norm(s)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("design", help="the design document (Markdown)")
    ap.add_argument("--corpus", action="append", default=[], metavar="NAME=DIR",
                    help="a folder of downloaded texts, searched recursively (PDF, JSON and archives skipped)")
    ap.add_argument("--extra", action="append", default=[], help="a further text (a repository file quoted)")
    a = ap.parse_args()
    texts = {}
    for spec in a.corpus:
        name, _, root = spec.partition("=")
        for dirpath, _dirs, files in os.walk(root):
            for f in files:
                if f.endswith((".pdf", ".json", ".gz", ".npz", ".png", ".jpg")):
                    continue
                p = os.path.join(dirpath, f)
                t = read_text(p)
                if t:
                    texts[f"{name}/{os.path.relpath(p, root)}"] = t
    for f in a.extra:
        t = read_text(f)
        if t:
            texts[os.path.basename(f)] = t
    flat = {k: v.replace(" ", "") for k, v in texts.items()}
    doc = open(a.design, encoding="utf-8").read()
    quotes = list(dict.fromkeys(" ".join(q.split()) for q in re.findall(r"«(.*?)»", doc, re.S)))
    own_n = {norm(o) for o in OWN}
    found = own = 0
    lines = []
    for q in quotes:
        nq = norm(q)
        if nq in own_n:
            own += 1
            lines.append(f"OWN\t\t{q[:100]}")
            continue
        variants = [nq, nq.rstrip(".")]
        hits = [k for k, v in texts.items() if any(x in v for x in variants)]
        tag = "OK"
        if not hits:
            hits = [k for k, v in flat.items() if nq.rstrip(".").replace(" ", "") in v]
            tag = "OK(nospace)" if hits else "MISSING"
        found += bool(hits)
        lines.append(f"{tag}\t{hits[:2]}\t{q[:100]}")
    print(f"## {os.path.basename(a.design)}: {len(quotes)} distinct quotations, {found} found, {own} own names, "
          f"{len(quotes) - found - own} missing; {len(texts)} texts searched")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
