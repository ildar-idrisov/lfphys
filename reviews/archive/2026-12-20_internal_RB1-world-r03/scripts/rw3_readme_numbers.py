# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review R-W3 (RB1, world r03_sorkin_plate_2d): every number of the README's result tables (English and Russian)
against the private build's own messages (the JSON of ``rw3_dump_build.py``), and the bullets' derived numbers
recomputed from the same data.

A table cell agrees when the build's value, rounded to the cell's printed significant digits, is the cell's number
(a half unit of the last printed digit, plus 1 % of it for the build's own 5–7-digit rounding); «< x» agrees when the
build's value is below x and x is the point's own threshold. Prints one line per disagreeing cell and a summary per
table and language; then the bullets' numbers.

Usage: python3 rw3_readme_numbers.py --dump runs/build_dump.json --readme README.md --readme-ru README.ru.md
"""
from __future__ import annotations

import argparse
import json
import math
import re

SUP = str.maketrans("⁻⁰¹²³⁴⁵⁶⁷⁸⁹", "-0123456789")


def num(s: str):
    """A README number: '−3,184×10⁻⁴ ± 1,2×10⁻⁷' -> (value, digits, err); '< 0,0055' -> ('<', value)."""
    s = s.strip().replace("−", "-").replace(" ", "").replace(" ", " ")
    s = re.sub(r"(\d),(\d)", r"\1.\2", s)
    if s.startswith("<"):
        v, _d = _one(s[1:])
        return ("<", v)
    parts = s.split("±")
    v, d = _one(parts[0])
    e = _one(parts[1])[0] if len(parts) > 1 else None
    return (v, d, e)


def _one(s: str):
    s = s.strip()
    m = re.match(r"^([+-]?[\d.]+)(?:×10([⁻⁰¹²³⁴⁵⁶⁷⁸⁹]+))?$", s)
    if not m:
        raise ValueError(s)
    mant = m.group(1)
    ex = int(m.group(2).translate(SUP)) if m.group(2) else 0
    digits = len(mant.replace("-", "").replace("+", "").replace(".", "").lstrip("0")) or 1
    return float(mant) * 10.0 ** ex, digits


def agrees(cell, value, thr=None) -> bool:
    if value is None:
        return False
    if cell[0] == "<":
        return abs(value) < cell[1] and (thr is None or math.isclose(cell[1], thr, rel_tol=1e-9))
    v, d = cell[0], cell[1]
    if v == 0:
        return abs(value) < 1e-300
    ulp = 10 ** (math.floor(math.log10(abs(v))) - d + 1)
    return abs(value - v) <= 0.5 * ulp * 1.01 + 1e-12 * abs(v)


def tables(path: str):
    """Markdown tables: a list of (header cells, rows of cells)."""
    out, cur = [], None
    for line in open(path, encoding="utf-8"):
        if line.startswith("|"):
            cells = [c.strip() for c in re.split(r"(?<!\\)\|", line.strip())[1:-1]]
            if cur is None:
                cur = (cells, [])
            elif set("".join(cells)) <= set("-: "):
                continue
            else:
                cur[1].append(cells)
        else:
            if cur is not None:
                out.append(cur)
            cur = None
    if cur is not None:
        out.append(cur)
    return out


def e0_index(E):
    return min(range(len(E)), key=lambda i: abs(E[i] - 1.0))


def frame_at(p, k):
    for f in p["frames"]:
        if f["k"] == k:
            return f
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dump", required=True)
    ap.add_argument("--readme", required=True)
    ap.add_argument("--readme-ru", required=True)
    a = ap.parse_args()
    d = json.load(open(a.dump, encoding="utf-8"))
    A = d["atlases"]

    def common(p):
        m = p["point"]
        k = e0_index(m["E"])
        q = m["quality"]
        return m, k, q

    def closing_like(p):
        m, k, q = common(p)
        thr0, thr = m["res_far0"], m["res_far"]
        return [(m["kn0"], None, m.get("err_near0")), (m["kn_max"], None), (max(m["kf_max"]), thr),
                (m["kf_max"][k], thr), (m["kf0"][k], thr0), (q["leak"]["A"][k], None),
                (q["scattering"]["AC"]["A"][k], None), (q["scattering"]["AB"]["A"][k], None),
                (q["triple"]["A"][k], None), (m["leftover"]["t_end"], None)]

    def width_row(p):
        m, k, q = common(p)
        E = m["E"]
        km = m["kf_max"]
        i = max(range(len(E)), key=lambda j: km[j])
        ratios = [f["meas"].get("thin_ratio") for f in p["frames"] if f["k"] is not None and f["k"] >= 0]
        ratios = [r for r in ratios if r is not None]
        return {"kn0": (m["kn0"], m.get("err_near0")), "kn_max": m["kn_max"], "kfmax": km[i],
                "a_lam": m["a"] * math.sqrt(E[i]), "min": min(km), "ratio": (min(ratios), max(ratios), len(ratios)),
                "t_end": m["leftover"]["t_end"]}

    def window_row(p):
        m, k, q = common(p)
        c = m["connected"]
        f = frame_at(p, k)
        return [(c["B"][k] / c["A"][k], None), (max(m["kf_max"]), m["res_far"]), (m["kf_max"][k], m["res_far"]),
                (m["kn_max"], None), ((f or {}).get("meas", {}).get("pairs"), None), (q["leak"]["A"][k], None),
                (m["leftover"]["t_end"], None)]

    for lang, path in (("EN", a.readme), ("RU", a.readme_ru)):
        print(f"=== {lang}: {path}")
        tabs = tables(path)
        bad = 0
        n = 0
        for head, rows in tabs:
            h0 = head[0]
            if len(head) == 12 and head[0] != "V₀" and head[2] == "κ_near(0)" and len(rows) == 12:  # «Closing a slit»
                name, pts, cols = "closing", A["closing"]["points"], range(2, 12)
                for r, p in zip(rows, pts):
                    want = closing_like(p)
                    for ci, w in zip(cols, want):
                        cell = num(r[ci])
                        n += 1
                        ok = agrees(cell, w[0], w[1] if cell[0] == "<" else None)
                        if ok and ci == 2 and cell[2] is not None:
                            ok = agrees((cell[2], 2), w[2])
                        if not ok:
                            bad += 1
                            print(f"  {name} {r[0]} / {r[1]} col {head[ci]}: README {r[ci]!r}, build {w}")
            elif len(head) == 12 and head[0] == "V₀" and len(rows) == 12:  # «Wall»
                name, pts = "wall", A["wall"]["points"]
                for r, p in zip(rows, pts):
                    want = closing_like(p)
                    vals = p["values"]
                    assert float(r[0].replace(",", ".")) == float(vals["height"]) and \
                        float(r[1].replace(",", ".")) == float(vals["thick"]), (r[:2], vals)
                    for ci, w in zip(range(2, 12), want):
                        cell = num(r[ci])
                        n += 1
                        ok = agrees(cell, w[0], w[1] if cell[0] == "<" else None)
                        if ok and ci == 2 and cell[2] is not None:
                            ok = agrees((cell[2], 2), w[2])
                        if not ok:
                            bad += 1
                            print(f"  {name} V0 {r[0]} w {r[1]} col {head[ci]}: README {r[ci]!r}, build {w}")
            elif len(head) == 7 and head[0] == "a" and len(rows) == 7:  # «Slit width»
                for r, p in zip(rows, A["width"]["points"]):
                    w = width_row(p)
                    c_kn0 = num(r[1])
                    checks = [("kn0", agrees(c_kn0, w["kn0"][0]) and (c_kn0[2] is None or agrees((c_kn0[2], 2),
                                                                                                    w["kn0"][1]))),
                              ("kn_max", agrees(num(r[2]), w["kn_max"]))]
                    mm = re.match(r"(.*)\((.*)\)", r[3])
                    checks += [("kfmax", agrees(num(mm.group(1)), w["kfmax"])),
                               ("a/lam_E", agrees(num(mm.group(2)), w["a_lam"])),
                               ("min", agrees(num(r[4]), w["min"]))]
                    mr = re.match(r"([\d.,]+)–([\d.,]+) \((\d+)", r[5])
                    checks += [("ratio lo", agrees(num(mr.group(1)), w["ratio"][0])),
                               ("ratio hi", agrees(num(mr.group(2)), w["ratio"][1])),
                               ("ratio n", int(mr.group(3)) == w["ratio"][2]),
                               ("t_end", agrees(num(r[6]), w["t_end"]))]
                    for nm, ok in checks:
                        n += 1
                        if not ok:
                            bad += 1
                            print(f"  width a {r[0]} {nm}: README {r!r}, build {w}")
            elif len(head) == 9 and head[0] == "V_B" and len(rows) == 21:  # «Window in a light sheet»
                for r, p in zip(rows, A["window"]["points"]):
                    want = window_row(p)
                    for ci, w in zip(range(2, 9), want):
                        cell = num(r[ci])
                        n += 1
                        if not agrees(cell, w[0], w[1] if cell[0] == "<" else None):
                            bad += 1
                            print(f"  window V_B {r[0]} width {r[1]} col {head[ci]}: README {r[ci]!r}, build {w}")
            elif h0 == "L" and len(rows) == 2:  # κ against the distance (S1)
                s1 = A["closing"]["points"][0]["point"]["dist"]
                Ls = [float(x.replace(",", ".")) for x in head[1:]]
                assert all(math.isclose(x, y, abs_tol=1e-9) for x, y in zip(Ls, s1["L"])), (Ls, s1["L"])
                for r, key in zip(rows, ("k0", "kmax")):
                    for ci in range(1, len(head)):
                        n += 1
                        if not agrees(num(r[ci]), s1[key][ci - 1]):
                            bad += 1
                            print(f"  distance L {head[ci]} {key}: README {r[ci]!r}, build {s1[key][ci - 1]}")
        print(f"  cells compared {n}, disagreeing {bad}")

    # --- the bullets' derived numbers ------------------------------------------------------------------------------
    C = {(p["values"]["wallkind"], p["values"]["how"]): p["point"] for p in A["closing"]["points"]}
    print("=== «Closing a slit» bullets (recomputed)")
    for wall in ("r25", "r5"):
        pl = C[(wall, "plug")]
        for how in ("front", "back"):
            mk = C[(wall, how)]
            print(f"  {wall} {how}: max|kn| {mk['kn_max']:.4g} / plug {pl['kn_max']:.4g} = {mk['kn_max'] / pl['kn_max']:.1f}; "
                  f"max|kf| (all E) {max(mk['kf_max']):.4g} / plug {max(pl['kf_max']):.4g} = "
                  f"{max(mk['kf_max']) / max(pl['kf_max']):.1f}")
    pk = [C[(w, "plug")] for w in ("r25", "r5", "black")]
    print("  own plugs' max|kn| (r25, r5, black):", [f"{p['kn_max']:.3g}" for p in pk],
          "max|kf| all E:", [f"{max(p['kf_max']):.3g}" for p in pk])
    k0 = e0_index(C[("r25", "plug")]["E"])
    print("  own plugs' |c_AB|/|c_A| at E0 (r25, r5, black):",
          [f"{C[(w, 'plug')]['quality']['scattering']['AB']['A'][k0]:.3g}" for w in ("r25", "r5", "black")])
    for w in ("black",):
        pl = C[(w, "plug")]
        for how in ("front", "back"):
            mk = C[(w, how)]
            print(f"  {w} {how}: max|kn| {mk['kn_max']:.4g} / plug {pl['kn_max']:.4g} = {mk['kn_max'] / pl['kn_max']:.1f}")
    # the black wall's masks: at how many axis energies is each far-field readout hidden
    for how in ("front", "back"):
        p = [q for q in A["closing"]["points"] if q["values"] == {"wallkind": "black", "how": how}][0]
        m = p["point"]
        hid0 = sum(abs(v) < m["res_far0"] for v in m["kf0"])
        hid = sum(abs(v) < m["res_far"] for v in m["kf_max"])
        print(f"  black {how}: kf0 hidden at {hid0} of {len(m['kf0'])} axis energies, kf_max hidden at {hid} "
              f"(thresholds {m['res_far0']}, {m['res_far']}; kf_max {['%.3g' % v for v in m['kf_max']]})")
    # S1's curve
    s1 = C[("r25", "plug")]
    E = s1["E"]
    print("  S1 kf0 over the axis energies:", ", ".join(f"{e:.2f}: {v:+.3e}" for e, v in zip(E, s1["kf0"])))
    print("=== «Wall» bullets")
    Wp = {(p["values"]["height"], p["values"]["thick"]): p["point"] for p in A["wall"]["points"]}
    for h in ("1.5", "2.5", "3.5", "5"):
        v = [max(Wp[(h, t)]["kf_max"]) for t in ("0.8", "1.6", "3.2")]
        print(f"  V0 {h}: max|kf| all E over w = {['%.4g' % x for x in v]}, spread {max(v) / min(v) - 1:.3f}")
    print("=== «Window» bullets")
    Wn = {(p["values"]["vb"], p["values"]["awin"]): p for p in A["window"]["points"]}
    for width in ("0.5", "1", "2"):
        prs = []
        for vb in ("0", "0.6", "1", "1.5", "2", "3", "4.5"):
            p = Wn[(vb, width)]
            k = e0_index(p["point"]["E"])
            prs.append((vb, (frame_at(p, k) or {}).get("meas", {}).get("pairs")))
        print(f"  width {width}: looped pairs / eps at E0:", prs)
    print("=== «Slit width» bullets")
    for p in A["width"]["points"]:
        m = p["point"]
        print(f"  a {p['values']['size']}: max|kn| {m['kn_max']:.3g}, max|kf| all E {max(m['kf_max']):.3g}")


if __name__ == "__main__":
    main()
