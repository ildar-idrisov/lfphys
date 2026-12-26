# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""AB3 design, section S29 (2026-12-25): every quotation «…» of the section searched in the texts read for it.

The section writes a quotation of a source between « and »; its own names are written with “ and ”. The script takes
every «…» (nested pairs kept whole), normalises the quotation and each source (NFKC, soft hyphens dropped, quotes and
dashes unified, every whitespace removed; a second form of each source drops a hyphen at a line break, a third one
drops HTML tags) and reports the sources that contain it, or NOT FOUND; the exit code is 1 if one is not found.
The method is that of explore_AB4_2026-12-19/quotes_check.py.

Run (Docker; downloads read-only at /dl, this folder writable at /out):
  python3 -I /out/quotes_check_s29.py --design <section.md> --sources /dl /ab4 /lf/visualizations/planned.json \\
    --out /out/quotes_check_s29.txt
"""
import argparse
import hashlib
import html
import os
import re
import sys
import unicodedata

KEEP_EXT = (".txt", ".md", ".html")


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKC", s)
    s = s.replace("­", "")
    for a, b in (("’", "'"), ("‘", "'"), ("“", '"'), ("”", '"'), ("–", "-"), ("—", "-"), ("−", "-"), ("ё", "е")):
        s = s.replace(a, b)
    # the AP CEDs' text layer separates words by a control character (BEL, 0x07): every control character and every
    # whitespace is dropped alike
    return re.sub(r"[\s\x00-\x1f]+", "", s)


def dehyphen(s: str) -> str:
    return re.sub(r"-\s*\n\s*", "", s)


def untag(s: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", s))


def unquote_md(s: str) -> str:
    """A markdown block quote's continuation marks ("> " at a line's start) dropped."""
    return re.sub(r"\n\s*>\s?", "\n", s)


def quotes(text: str):
    out, depth, start = [], 0, None
    for i, ch in enumerate(text):
        if ch == "«":
            if depth == 0:
                start = i + 1
            depth += 1
        elif ch == "»" and depth > 0:
            depth -= 1
            if depth == 0:
                out.append(text[start:i])
    return out


def load_sources(paths):
    src = {}
    for p in paths:
        if os.path.isdir(p):
            for root, _, files in os.walk(p):
                for f in sorted(files):
                    if f.endswith(KEEP_EXT):
                        fp = os.path.join(root, f)
                        src[fp] = open(fp, encoding="utf-8", errors="replace").read()
        else:
            src[p] = open(p, encoding="utf-8", errors="replace").read()
    return {k: (norm(unquote_md(v)), norm(dehyphen(unquote_md(v))), norm(untag(v)) if k.endswith(".html") else "")
            for k, v in src.items()}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--design", required=True, help="the design document (markdown)")
    ap.add_argument("--sources", nargs="+", required=True, help="files or folders of downloaded texts")
    ap.add_argument("--out", default=None, help="write the report here as well as to stdout")
    a = ap.parse_args()
    text = open(a.design, encoding="utf-8").read()
    qs = quotes(text)
    src = load_sources(a.sources)
    lines = [f"quotes_check: {a.design} (sha256 {hashlib.sha256(text.encode()).hexdigest()[:16]}), "
             f"{len(qs)} quotations, {len(src)} source texts"]
    missing = 0
    seen = set()
    for q in qs:
        nq = norm(q)
        if not nq or nq in seen:
            continue
        seen.add(nq)
        hits = [os.path.relpath(k, "/dl") if k.startswith("/dl") else k for k, n in src.items()
                if any(nq in t for t in n)]
        if hits:
            lines.append(f"found     «{q[:110]}{'…' if len(q) > 110 else ''}» in {', '.join(sorted(hits)[:3])}")
        else:
            missing += 1
            lines.append(f"NOT FOUND «{q[:110]}{'…' if len(q) > 110 else ''}»")
    lines.append(f"distinct quotations {len(seen)}, not found {missing}")
    print("\n".join(lines))
    if a.out:
        with open(a.out, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
