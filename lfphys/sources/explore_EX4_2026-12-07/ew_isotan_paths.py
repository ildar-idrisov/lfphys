# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""EX4 step E-W (review R-E4a C3): parse page 4's content stream of the ISOTAN data sheet: stroked and filled paths
with their colour, width, dash (a helper of ew_isotan_digitise.py; run alone it lists the paths' kinds).
The input: Isabellenhütte, ISOTAN data sheet (issue 04-October-2022), https://www.isabellenhuette.com/hubfs/Files/Data-sheets/LE/Resistor/ISOTAN.pdf, sha256 cd514615eb9817b8… (checked; the sheet is Isabellenhütte's and is not in the repository).
Usage: python -I ew_isotan_paths.py <ISOTAN.pdf>"""
import re, sys, zlib
import numpy as np

TOK = re.compile(rb"\[[^\]]*\]|\([^)]*\)|<[0-9A-Fa-f]*>|/[^\s/\[\]()<>]+|[-+]?\d*\.\d+|[-+]?\d+|[A-Za-z'\"*]+")

def page4(raw):
    best = None
    for m in re.finditer(rb"stream\r?\n", raw):
        s = m.end(); e = raw.find(b"endstream", s)
        try:
            d = zlib.decompressobj().decompress(raw[s:e])
        except zlib.error:
            continue
        if b"(4)-46 (/)" in d[:400]:
            best = d
    return best

def parse(content):
    ctm = np.eye(3); stack = []; nums = []; arr = None
    st = {"K": None, "k": None, "w": 1.0, "d": None}
    cur = None; sub = []; subs = []; out = []
    def tr(x, y):
        v = np.array([x, y, 1.0]) @ ctm
        return float(v[0]), float(v[1])
    for t in TOK.findall(content):
        if t.startswith(b"["):
            arr = t; continue
        try:
            nums.append(float(t)); continue
        except ValueError:
            pass
        op = t.decode("latin1")
        if op == "q":
            stack.append((ctm.copy(), dict(st)))
        elif op == "Q":
            ctm, st = stack.pop() if stack else (np.eye(3), st)
        elif op == "cm" and len(nums) >= 6:
            a, b, c, d, e, f = nums[-6:]
            ctm = np.array([[a, b, 0], [c, d, 0], [e, f, 1.0]]) @ ctm
        elif op == "K" and len(nums) >= 4:
            st["K"] = tuple(nums[-4:])
        elif op == "k" and len(nums) >= 4:
            st["k"] = tuple(nums[-4:])
        elif op == "w" and nums:
            st["w"] = nums[-1]
        elif op == "d":
            st["d"] = arr.decode() if arr else None
        elif op == "m" and len(nums) >= 2:
            if len(sub) > 1: subs.append(sub)
            cur = tr(*nums[-2:]); sub = [cur]
        elif op == "re" and len(nums) >= 4:
            if len(sub) > 1: subs.append(sub)
            x, y, w_, h_ = nums[-4:]
            sub = [tr(x, y), tr(x + w_, y), tr(x + w_, y + h_), tr(x, y + h_), tr(x, y)]
            subs.append(sub); sub = []; cur = None
        elif op == "l" and len(nums) >= 2 and cur is not None:
            cur = tr(*nums[-2:]); sub.append(cur)
        elif op == "c" and len(nums) >= 6 and cur is not None:
            p0 = np.array(cur)
            p1, p2, p3 = (np.array(tr(nums[-6 + 2 * k], nums[-5 + 2 * k])) for k in range(3))
            for s in np.linspace(0, 1, 33)[1:]:
                p = (1 - s) ** 3 * p0 + 3 * (1 - s) ** 2 * s * p1 + 3 * (1 - s) * s ** 2 * p2 + s ** 3 * p3
                sub.append((float(p[0]), float(p[1])))
            cur = sub[-1]
        elif op == "v" and len(nums) >= 4 and cur is not None:
            p0 = np.array(cur); p1 = p0; p2, p3 = (np.array(tr(nums[-4 + 2 * k], nums[-3 + 2 * k])) for k in range(2))
            for s in np.linspace(0, 1, 33)[1:]:
                p = (1 - s) ** 3 * p0 + 3 * (1 - s) ** 2 * s * p1 + 3 * (1 - s) * s ** 2 * p2 + s ** 3 * p3
                sub.append((float(p[0]), float(p[1])))
            cur = sub[-1]
        elif op == "y" and len(nums) >= 4 and cur is not None:
            p0 = np.array(cur); p1, p3 = (np.array(tr(nums[-4 + 2 * k], nums[-3 + 2 * k])) for k in range(2)); p2 = p3
            for s in np.linspace(0, 1, 33)[1:]:
                p = (1 - s) ** 3 * p0 + 3 * (1 - s) ** 2 * s * p1 + 3 * (1 - s) * s ** 2 * p2 + s ** 3 * p3
                sub.append((float(p[0]), float(p[1])))
            cur = sub[-1]
        elif op in ("S", "s"):
            if len(sub) > 1: subs.append(sub)
            for p in subs:
                out.append({"pts": np.array(p), "K": st["K"], "w": st["w"], "d": st["d"]})
            sub, subs, cur = [], [], None
        elif op in ("f", "F", "B", "b", "n", "f*", "B*", "b*", "W", "W*"):
            if op in ("W", "W*"):
                pass
            else:
                if len(sub) > 1: subs.append(sub)
                if op in ("f", "F", "f*", "B", "b", "B*", "b*"):
                    for p_ in subs:
                        out.append({"pts": np.array(p_), "K": "fill", "k": st["k"], "w": 0, "d": None})
                sub, subs, cur = [], [], None
        nums = []; arr = None if op not in ("d",) else None
    return out

if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("pdf")
    raw = open(ap.parse_args().pdf, "rb").read()
    out = parse(page4(raw))
    from collections import Counter
    c = Counter((o["K"], o["w"], o["d"]) for o in out)
    for k, v in c.most_common(): print(v, k)
    for o in out:
        if o["w"] > 1.0:
            p = o["pts"]; print(o["K"], o["w"], len(p), p[:, 0].min(), p[:, 0].max(), p[:, 1].min(), p[:, 1].max())
