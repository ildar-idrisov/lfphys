# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""D-R02 (RB1 design, 2026-12-14): every «…» quotation of the given documents searched in the texts downloaded for
the design (``dl/``: PDFs converted to text, HTML pages stripped of scripts, styles and tags, XML abstracts).

A quotation is found when its words, with whitespace normalised (every run one space), Unicode NFKC, ligatures and
soft hyphens removed, occur in one text; failing that, with all spaces removed on both sides (words split by a PDF's
line breaks). The documents' own names (screens, readouts, the owner's words quoted from AGENTS.md) are listed apart.

Usage: python -I quotes_check.py <step folder> <document.md> [<document.md> ...] [--extra FILE]
"""
import argparse
import glob
import html
import os
import re
import unicodedata

OWN = {"the first delayed eraser with massive particles",
       "A delayed which-path mark and its erasure with massive particles in a spatial double slit", "Moment of the mark", "Moment of the unmark",
       "Pulse and field edge", "Rotation axis", "A mark switched after the slits", "The same switch, late",
       "Marks in space and time", "the particle decided at the slits", "an unmark always restores",
       "erasure is retrocausal", "delay", "the first exact computation of a delayed which-path mark with massive particles",
       "an exact benchmark of the textbook prediction, with a design study for a neutron double-slit experiment"}


def norm(s: str) -> str:
    s = s.replace("ﬁ", "fi").replace("ﬂ", "fl").replace("­", "").replace(" ", " ")
    s = unicodedata.normalize("NFKC", s)
    return " ".join(s.split())


def corpus(root):
    texts = {}
    for f in glob.glob(os.path.join(root, "dl", "**", "*"), recursive=True):
        if os.path.isdir(f) or f.endswith((".pdf", ".json", ".gz")):
            continue
        try:
            s = open(f, encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        if f.endswith((".html", ".htm", ".xml")):
            s = re.sub(r"<script.*?</script>", " ", s, flags=re.S)
            s = re.sub(r"<style.*?</style>", " ", s, flags=re.S)
            s = html.unescape(re.sub(r"<[^>]+>", " ", s))
        texts[os.path.relpath(f, root)] = norm(s)
    return texts


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("root", help="the step folder (holds dl/)")
    ap.add_argument("docs", nargs="+", help="documents whose «…» are checked")
    ap.add_argument("--extra", action="append", default=[], help="a further text to search (e.g. a repository file "
                    "quoted by the design; read-only)")
    a = ap.parse_args()
    texts = corpus(a.root)
    for f in a.extra:
        texts[f] = norm(open(f, encoding="utf-8", errors="replace").read())
    flat = {k: v.replace(" ", "") for k, v in texts.items()}
    for doc in a.docs:
        quotes = list(dict.fromkeys(re.findall(r"«(.*?)»", open(doc, encoding="utf-8").read(), re.S)))
        ok = own = 0
        lines = []
        for q in quotes:
            nq = norm(q)
            if nq in OWN:
                own += 1
                lines.append(f"OWN\t\t{q[:90]}")
                continue
            hits = [k for k, v in texts.items() if nq in v]
            tag = "OK"
            if not hits:
                hits = [k for k, v in flat.items() if nq.replace(" ", "") in v]
                tag = "OK(nospace)" if hits else "MISSING"
            ok += bool(hits)
            lines.append(f"{tag}\t{hits[:2]}\t{q[:90]}")
        print(f"## {os.path.basename(doc)}: {len(quotes)} distinct quotations, {ok} found, {own} own names, "
              f"{len(quotes) - ok - own} missing")
        print("\n".join(lines))


if __name__ == "__main__":
    main()
