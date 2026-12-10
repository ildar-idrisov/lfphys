# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""EX4 step E-Cell: list the vector paths of a page (as converted by poppler's ``pdftocairo -svg``) with their colour,
stroke width and points in page points (origin top left, y down), and the words of ``pdftotext -bbox`` with their
boxes in the same frame. Used by ``ecell_digitise.py`` (the whole chain: ``ecell_run.sh``).

Usage: python -I ecell_svgpaths.py <page.svg> [<page.bbox.html>]   (prints a summary of the colours)
"""
import argparse
import re
import sys
import xml.etree.ElementTree as ET

import numpy as np

NUM = re.compile(r"[-+]?(?:\d+\.\d*|\.\d+|\d+)(?:[eE][-+]?\d+)?")


def _matrix(tr):
    m = np.eye(3)
    if not tr:
        return m
    for name, args in re.findall(r"(\w+)\s*\(([^)]*)\)", tr):
        a = [float(v) for v in NUM.findall(args)]
        t = np.eye(3)
        if name == "matrix":
            t = np.array([[a[0], a[2], a[4]], [a[1], a[3], a[5]], [0, 0, 1.0]])
        elif name == "translate":
            t = np.array([[1, 0, a[0]], [0, 1, a[1] if len(a) > 1 else 0.0], [0, 0, 1.0]])
        elif name == "scale":
            t = np.array([[a[0], 0, 0], [0, a[1] if len(a) > 1 else a[0], 0], [0, 0, 1.0]])
        m = m @ t
    return m


def _subpaths(d):
    toks = re.findall(r"[MLCZHVmlczhv]|" + NUM.pattern, d)
    out, sub, cur, start, cmd, i = [], [], None, None, None, 0
    while i < len(toks):
        t = toks[i]
        if t.isalpha():
            cmd = t
            i += 1
            if cmd in "Zz":
                if sub and start is not None:
                    sub.append(start)
                if len(sub) > 1:
                    out.append(sub)
                sub, cur = [], start
            continue
        if cmd == "M":
            if len(sub) > 1:
                out.append(sub)
            cur = (float(toks[i]), float(toks[i + 1]))
            start, sub = cur, [cur]
            i += 2
            cmd = "L"
        elif cmd == "L":
            cur = (float(toks[i]), float(toks[i + 1]))
            sub.append(cur)
            i += 2
        elif cmd == "H":
            cur = (float(toks[i]), cur[1])
            sub.append(cur)
            i += 1
        elif cmd == "V":
            cur = (cur[0], float(toks[i]))
            sub.append(cur)
            i += 1
        elif cmd == "C":
            p0 = np.array(cur)
            p1, p2, p3 = (np.array((float(toks[i + 2 * k]), float(toks[i + 2 * k + 1]))) for k in range(3))
            for s in np.linspace(0, 1, 17)[1:]:
                p = (1 - s) ** 3 * p0 + 3 * (1 - s) ** 2 * s * p1 + 3 * (1 - s) * s ** 2 * p2 + s ** 3 * p3
                sub.append((float(p[0]), float(p[1])))
            cur = sub[-1]
            i += 6
        else:
            raise ValueError("unsupported path command " + str(cmd))
    if len(sub) > 1:
        out.append(sub)
    return out


def _style(el):
    st = {}
    for part in (el.get("style") or "").split(";"):
        if ":" in part:
            k, v = part.split(":", 1)
            st[k.strip()] = v.strip()
    for k in ("stroke", "fill", "stroke-width", "stroke-dasharray"):
        if el.get(k) is not None:
            st[k] = el.get(k)
    return st


def _rgb(s):
    if not s or s == "none":
        return None
    m = re.match(r"rgb\(([^)]*)\)", s)
    if not m:
        return s
    return tuple(round(float(v.strip().rstrip("%")) * 2.55) for v in m.group(1).split(","))


def paths(svg_file):
    """[{stroke, fill, width, dash, pts: [(x, y)...]}]: every subpath, points in page points (y down)."""
    root = ET.parse(svg_file).getroot()
    out = []

    def walk(el, m, inh):
        tag = el.tag.split("}")[-1]
        if tag in ("defs", "clipPath", "symbol", "mask", "pattern"):
            return
        m = m @ _matrix(el.get("transform"))
        st = dict(inh)
        st.update(_style(el))
        if tag == "path" and el.get("d"):
            for sub in _subpaths(el.get("d")):
                p = np.array(sub)
                q = (m @ np.vstack([p.T, np.ones(len(p))]))[:2].T
                sc = float(np.sqrt(abs(np.linalg.det(m[:2, :2]))))
                out.append({"stroke": _rgb(st.get("stroke")), "fill": _rgb(st.get("fill")),
                            "width": float(st.get("stroke-width", "1") or 1) * sc,
                            "dash": st.get("stroke-dasharray"), "pts": q})
        for ch in el:
            walk(ch, m, {k: v for k, v in st.items() if k in ("stroke", "fill", "stroke-width")})

    walk(root, np.eye(3), {})
    return out


def words(bbox_file):
    """[(text, x_min, y_min, x_max, y_max)] in page points (y down) from ``pdftotext -bbox``."""
    txt = open(bbox_file, encoding="utf-8").read()
    return [(w, float(a), float(b), float(c), float(d)) for a, b, c, d, w in
            re.findall(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">([^<]*)</word>', txt)]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("svg")
    ap.add_argument("bbox", nargs="?")
    a = ap.parse_args(argv)
    P = paths(a.svg)
    from collections import Counter
    c = Counter((str(p["stroke"]), str(p["fill"]), round(p["width"], 2)) for p in P)
    for k, n in c.most_common(30):
        print(n, k)
    if a.bbox:
        print(len(words(a.bbox)), "words")


if __name__ == "__main__":
    sys.exit(main())
