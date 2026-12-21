# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""r03's README result tables from a build (a recordings folder of ``site/record.py --world r03_sorkin_plate_2d``), in
English and Russian: «Closing a slit», κ against the screen's distance (S1), «Wall», «Slit width», «Window in a light
sheet». The README's tables are this module's output for the build they quote; the world's test
``test_built_readme_tables_are_the_builds`` (with ``LFVIZ_R03_ATLAS``) regenerates them and finds every row in both
READMEs (review R-W3, W3-3, W3-7).

Every number is the build's own message: a far-field value the message carries as null (below the point's threshold,
review R-W3, W3-1) is printed «< x», x the bound it is known to be below (the threshold; for a quality ratio the
threshold over |c_A| / |A_ABC|), or «—» where no bound applies (the looped pairs' share of an unresolved ε). κ on the
screen is over the triple pattern's central maximum (Sawant et al.'s I_max), at x = 0 unless the column «I_max at x»
says otherwise (a dark centre).

Usage: python3 r03_tables.py --build <recordings folder> [--lang en|ru]
"""
from __future__ import annotations

import argparse
import gzip
import json
import math
import re
from pathlib import Path

W = "r03_sorkin_plate_2d"
SUP = str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹")
#: the tables' words: English here, Russian in ``r03_tables.ru.json`` (documentation's labels; code lines stay free of
#: Cyrillic, ``tests/test_i18n.py``)
WORDS = {"en": {"r25": "reflecting 2.5 E₀", "r5": "reflecting 5 E₀", "black": "black 2 E₀", "plug": "own plug",
                "other": "other plug", "front": "mask before", "back": "mask behind", "wall": "wall",
                "closure": "closure", "all": "all E", "leak": "leak", "x": "I_max at x", "width": "width",
                "over_E": "over E", "min": "min", "thin": "thin-slit (range over E)", "pairs": "looped pairs ÷ ε (E₀)",
                "of": "of"},
         "ru": json.loads((Path(__file__).with_name("r03_tables.ru.json")).read_text(encoding="utf-8"))}
WALL = {lang: {k: w[k] for k in ("r25", "r5", "black")} for lang, w in WORDS.items()}
HOW = {lang: {k: w[k] for k in ("plug", "other", "front", "back")} for lang, w in WORDS.items()}
_K = "| κ_near(0) | max\\|κ_near\\| | max\\|κ_far\\| ({all}) | max\\|κ_far\\| (E₀) | κ_far(0, E₀) | {leak} | "
_Q = "\\|c_AC\\|/\\|c_A\\| | \\|c_AB\\|/\\|c_A\\| | \\|c_ABC\\|/\\|c_A\\| | t_end |"
HEAD = {
    "closing": {lang: f"| {w['wall']} | {w['closure']} " + _K.format(**w) + _Q for lang, w in WORDS.items()},
    "wall": {lang: f"| V₀ | w | κ_near(0) | {w['x']} " + _K.format(**w)[len("| κ_near(0) "):] + _Q
             for lang, w in WORDS.items()},
    "width": {lang: f"| a | κ_near(0) | max\\|κ_near\\| | max\\|κ_far\\| {w['over_E']} (a/λ_E) | {w['min']} | "
                    f"max\\|κ_far\\|/{w['thin']} | t_end |" for lang, w in WORDS.items()},
    "window": {lang: f"| V_B | {w['width']} | \\|c_B\\|/\\|c_A\\| (E₀) | max\\|κ_far\\| ({w['all']}) | "
                     f"max\\|κ_far\\| (E₀) | κ_near(0) | {w['x']} | max\\|κ_near\\| | {w['pairs']} | {w['leak']} | "
                     "t_end |" for lang, w in WORDS.items()},
}


def g(x, d=3) -> str:
    """A number in the README's notation: d significant digits, m×10⁻ⁿ below 10⁻³, the minus sign «−»."""
    if x is None:
        return "—"
    x = float(x)
    if x == 0 or abs(x) >= 1e-3:
        s = f"{x:.{d}g}"
    else:
        m, e = f"{x:.{d - 1}e}".split("e")
        s = f"{m}×10{str(int(e)).translate(SUP)}"
    return s.replace("-", "−") if s.startswith("-") else s


def g_up(x: float, d: int = 2) -> str:
    """A bound «< x» in the README's notation: x rounded up to d significant digits (still a bound)."""
    e = math.floor(math.log10(abs(x))) - d + 1
    return g(math.ceil(x / 10 ** e - 1e-9) * 10 ** e, d)


def _lang(s: str, lang: str) -> str:
    return re.sub(r"(\d)\.(\d)", r"\1,\2", s) if lang == "ru" else s


def _read(path: Path):
    from lfviz import protocol
    data = gzip.decompress(path.read_bytes())
    return [protocol.peek_meta(m) for _off, m in protocol.iter_stream(data, len(protocol.MAGIC))]


def points(build: str, atlas_id: str):
    """[(the control values in the manifest's order, the point's r03_point message or None)] of an atlas."""
    root = Path(build) / W
    idx = json.loads((root / "index.json").read_text(encoding="utf-8"))
    a = [x for x in idx["atlases"] if x["id"] == atlas_id][0]
    man_file = root / a["file"]
    man = json.loads(man_file.read_text(encoding="utf-8"))
    vals = [c["values"] for c in man["controls"]]
    out = []
    for i, p in enumerate(man["points"]):
        k, lab = i, []
        for v in reversed(vals):
            lab.append(v[k % len(v)])
            k //= len(v)
        lab = list(reversed(lab))
        pt = None
        if p and p[0]:
            pt = [m for m in _read(man_file.parent / p[0]) if m.get("type") == "r03_point"][0]
        out.append((lab, pt))
    return out


def _e0(q) -> int:
    E = q["E"]
    return min(range(len(E)), key=lambda n: abs(E[n] - 1.0))


def _far(v, lim) -> str:
    """A far-field value of the message: null → «< lim» (below the point's threshold)."""
    return g(v) if v is not None else f"< {g(lim, 2)}"


def _maxfar(vals, lim) -> str:
    shown = [abs(v) for v in vals if v is not None]
    return g(max(shown)) if shown else f"< {g(lim, 2)}"


def _ratio(num, den, lim, digits=2) -> str:
    """|c_num| / |c_A| from the message's connected amplitudes (÷ |A_ABC|): null numerator → «< lim / |c_A|»."""
    if num is None:
        return f"< {g_up(lim / den)}" if den else "—"
    return g(num / den, digits)


def _xnorm(q) -> str:
    x = abs(q["norm"]["x"])
    return "0" if x < 1e-9 else f"±{x:g}"


def common(q) -> dict:
    j = _e0(q)
    rf, rf0 = q["res_far"], q["res_far0"]
    c = q["connected"]
    cA = c["A"][j]
    err = f" ± {g(q['err_near0'], 2)}" if q.get("err_near0") is not None else ""
    return {"kn0": f"{g(q['kn0'], 4)}{err}", "x": _xnorm(q), "knm": g(q["kn_max"]),
            "kfmax_all": _maxfar(q["kf_max"], rf), "kfmax_E0": _far(q["kf_max"][j], rf),
            "kf0_E0": _far(q["kf0"][j], rf0),
            "leak": _ratio(c["0"][j], cA, rf0), "scat": _ratio(c["AC"][j], cA, rf0),
            "scatAB": _ratio(c["AB"][j], cA, rf0), "triple": _ratio(c["ABC"][j], cA, rf0),
            "cB": _ratio(c["B"][j], cA, rf0, 3), "t_end": g(q["leftover"]["t_end"], 4),
            "pairs": g(q["groups"]["looped_pairs"][j] / q["eps0"][j], 3)
            if q["groups"]["looped_pairs"][j] is not None and q["eps0"][j] is not None else "—"}


def _table(head: str, rows: list[str]) -> str:
    n = head.replace("\\|", "").count("|") - 1
    return "\n".join([head, "|" + "---|" * n] + rows)


def tables(build: str) -> dict:
    """{"closing", "dist", "wall", "width", "window"} → {"en": text, "ru": text}."""
    out = {}
    pts = points(build, "closing")
    for lang in ("en", "ru"):
        rows = []
        for (w, how), q in pts:
            r = common(q)
            rows.append(f"| {WALL[lang][w]} | {HOW[lang][how]} | {r['kn0']} | {r['knm']} | {r['kfmax_all']} | "
                        f"{r['kfmax_E0']} | {r['kf0_E0']} | {r['leak']} | {r['scat']} | {r['scatAB']} | "
                        f"{r['triple']} | {r['t_end']} |")
        out.setdefault("closing", {})[lang] = _lang(_table(HEAD["closing"][lang], rows), lang)
    q = pts[0][1]  # S1: reflecting 2.5 E₀, own plug
    d, rf0 = q["dist"], q["res_far0"]
    for lang in ("en", "ru"):
        lk, lm = ("κ(0)", "max\\|κ\\|")
        head = "| L | " + " | ".join(f"{v:g}" for v in d["L"]) + " |"
        rows = ["| " + lk + " | " + " | ".join(g(v) if abs(v) >= rf0 else f"< {g(rf0, 2)}" for v in d["k0"]) + " |",
                "| " + lm + " | " + " | ".join(g(v) if abs(v) >= rf0 else f"< {g(rf0, 2)}" for v in d["kmax"]) + " |"]
        if any(abs(x) > 1e-9 for x in d.get("x_norm", [])):
            rows.append(f"| {WORDS[lang]['x']} | "
                        + " | ".join("0" if abs(x) < 1e-9 else f"±{abs(x):g}" for x in d["x_norm"]) + " |")
        out.setdefault("dist", {})[lang] = _lang(_table(head, rows), lang)
    pts = points(build, "wall")
    for lang in ("en", "ru"):
        rows = []
        for (v0, w), q in pts:
            r = common(q)
            rows.append(f"| {v0} | {w} | {r['kn0']} | {r['x']} | {r['knm']} | {r['kfmax_all']} | {r['kfmax_E0']} | "
                        f"{r['kf0_E0']} | {r['leak']} | {r['scat']} | {r['scatAB']} | {r['triple']} | {r['t_end']} |")
        out.setdefault("wall", {})[lang] = _lang(_table(HEAD["wall"][lang], rows), lang)
    pts = points(build, "width")
    for lang in ("en", "ru"):
        rows = []
        for (a,), q in pts:
            r = common(q)
            km, rf = q["kf_max"], q["res_far"]
            shown = [n for n in range(len(km)) if km[n] is not None]
            if shown:
                i = max(shown, key=lambda n: km[n])
                mx = f"{g(km[i])} ({q['a'] * math.sqrt(q['E'][i]):.3g})"
                mn = g(min(km[n] for n in shown)) if len(shown) == len(km) else f"< {g(rf, 2)}"
                ratios = [km[n] / q["thin"][n] for n in shown]
                of = f"{len(shown)} {WORDS[lang]['of']} {len(km)} E"
                rr = f"{g(min(ratios), 2)}–{g(max(ratios), 2)} ({of})"
            else:
                mx = mn = f"< {g(rf, 2)}"
                rr = "—"
            rows.append(f"| {a} | {r['kn0']} | {r['knm']} | {mx} | {mn} | {rr} | {r['t_end']} |")
        out.setdefault("width", {})[lang] = _lang(_table(HEAD["width"][lang], rows), lang)
    pts = points(build, "window")
    for lang in ("en", "ru"):
        rows = []
        for (vb, aw), q in pts:
            r = common(q)
            rows.append(f"| {vb} | {aw} | {r['cB']} | {r['kfmax_all']} | {r['kfmax_E0']} | {r['kn0']} | {r['x']} | "
                        f"{r['knm']} | {r['pairs']} | {r['leak']} | {r['t_end']} |")
        out.setdefault("window", {})[lang] = _lang(_table(HEAD["window"][lang], rows), lang)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--build", required=True, help="the recordings folder that holds r03_sorkin_plate_2d/")
    ap.add_argument("--lang", choices=("en", "ru"), default="en")
    a = ap.parse_args()
    for name, t in tables(a.build).items():
        print(f"\n### {name}\n\n{t[a.lang]}")


if __name__ == "__main__":
    main()
