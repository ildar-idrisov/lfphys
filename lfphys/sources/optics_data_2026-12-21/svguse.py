# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""AB4 step E-DATA: the vector paths of a page converted by poppler's ``pdftocairo -svg`` whose drawing sits in
<defs> and is placed by <use> (newer poppler): every path reached from the page's body through <use> references, with
the transforms composed, its stroke, fill, width, dash and points in page points (y down). Glyph symbols are skipped.
Built on EX4's ``ecell_svgpaths.py`` (``../explore_EX4_2026-12-07/``: its path parser and style reader).

Usage: python -I svguse.py <page.svg>   (prints the stroked paths' colours, widths and extents)
"""
import argparse
import sys
import xml.etree.ElementTree as ET
from collections import Counter

import numpy as np

sys.path.insert(0, __import__("os").path.join(__import__("os").path.dirname(__import__("os").path.abspath(__file__)),
                                               "..", "explore_EX4_2026-12-07"))
import ecell_svgpaths as SP  # noqa: E402  (EX4 E-Cell's path parser and style reader)

XL = "{http://www.w3.org/1999/xlink}href"


def paths(svg_file):
    root = ET.parse(svg_file).getroot()
    ids = {el.get("id"): el for el in root.iter() if el.get("id")}
    out = []

    def walk(el, m, inh, depth=0):
        tag = el.tag.split("}")[-1]
        if tag in ("defs", "clipPath", "symbol", "mask", "pattern", "linearGradient", "filter"):
            return
        m = m @ SP._matrix(el.get("transform"))
        st = dict(inh)
        st.update(SP._style(el))
        if tag == "use":
            ref = (el.get(XL) or el.get("href") or "").lstrip("#")
            tgt = ids.get(ref)
            if tgt is None or ref.startswith("glyph"):
                return
            x, y = float(el.get("x", 0)), float(el.get("y", 0))
            mm = m @ np.array([[1, 0, x], [0, 1, y], [0, 0, 1.0]])
            if tgt.tag.split("}")[-1] in ("g", "path", "image"):
                walk_target(tgt, mm, st, depth + 1)
            return
        if tag == "path" and el.get("d"):
            for sub in SP._subpaths(el.get("d")):
                p = np.array(sub)
                q = (m @ np.vstack([p.T, np.ones(len(p))]))[:2].T
                sc = float(np.sqrt(abs(np.linalg.det(m[:2, :2]))))
                out.append({"stroke": SP._rgb(st.get("stroke")), "fill": SP._rgb(st.get("fill")),
                            "width": float(st.get("stroke-width", "1") or 1) * sc,
                            "dash": st.get("stroke-dasharray"), "pts": q})
        for ch in el:
            walk(ch, m, {k: v for k, v in st.items() if k in ("stroke", "fill", "stroke-width", "stroke-dasharray")},
                 depth)

    def walk_target(el, m, st, depth):
        # a referenced element is walked as if it were in the body (its own transform applies)
        tag = el.tag.split("}")[-1]
        m2 = m @ SP._matrix(el.get("transform"))
        st2 = dict(st)
        st2.update(SP._style(el))
        if tag == "path" and el.get("d"):
            for sub in SP._subpaths(el.get("d")):
                p = np.array(sub)
                q = (m2 @ np.vstack([p.T, np.ones(len(p))]))[:2].T
                sc = float(np.sqrt(abs(np.linalg.det(m2[:2, :2]))))
                out.append({"stroke": SP._rgb(st2.get("stroke")), "fill": SP._rgb(st2.get("fill")),
                            "width": float(st2.get("stroke-width", "1") or 1) * sc,
                            "dash": st2.get("stroke-dasharray"), "pts": q})
        for ch in el:
            walk(ch, m2, {k: v for k, v in st2.items() if k in ("stroke", "fill", "stroke-width", "stroke-dasharray")},
                 depth)

    body = [el for el in root if el.tag.split("}")[-1] != "defs"]
    for el in body:
        walk(el, np.eye(3), {})
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("svg")
    a = ap.parse_args(argv)
    P = paths(a.svg)
    c = Counter()
    ext = {}
    for p in P:
        if p["stroke"] is None:
            continue
        k = (str(p["stroke"]), round(p["width"], 2), p["dash"])
        c[k] += 1
        lo, hi = p["pts"].min(0), p["pts"].max(0)
        e = ext.get(k)
        ext[k] = (np.minimum(lo, e[0]), np.maximum(hi, e[1])) if e else (lo, hi)
    for k, n in c.most_common(40):
        print(n, k, np.round(ext[k][0], 1), np.round(ext[k][1], 1))


if __name__ == "__main__":
    sys.exit(main())
