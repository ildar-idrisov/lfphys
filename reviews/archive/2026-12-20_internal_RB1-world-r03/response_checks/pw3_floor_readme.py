# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""PW3: the README's resolution table (EN, RU) from r03_w_floor2.py's saved runs.
Usage: python3 pw3_floor_readme.py --load /work/runs/floor2"""
import argparse
import math
import os
import sys

import numpy as np

ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument("--load", required=True)
a = ap.parse_args()
sys.path.insert(0, "/lf/lfphys/sources/explore_RB1_2026-12-14")
sys.path.insert(0, "/lf/visualizations/r03_sorkin_plate_2d/tests")
import r03_w_floor2 as F  # noqa: E402
import r03_tables as TB  # noqa: E402

runs = {}
for f in sorted(os.listdir(a.load)):
    if f.endswith(".npz"):
        name, kind = f[:-4].rsplit(".", 1)
        with np.load(os.path.join(a.load, f)) as z:
            runs[(name, kind)] = {k: z[k] for k in z.files}
LAB = {"en": {"closing": "Closing", "width": "Slit width", "wall": "Wall", "window": "Window",
              "plug": "own plug", "other": "other plug", "front": "mask before", "back": "mask behind",
              "r25": "reflecting 2.5 E₀", "r5": "reflecting 5 E₀", "black": "black"},
       "ru": {"closing": "Как закрыть щель", "width": "Ширина щели", "wall": "Стенка", "window": "Окно",
              "plug": "своя пробка", "other": "другая пробка", "front": "маска перед", "back": "маска за",
              "r25": "отражающая 2,5 E₀", "r5": "отражающая 5 E₀", "black": "чёрная"}}


def label(name, screen, values, lang):
    L = LAB[lang]
    if screen == "closing":
        return f"{L['closing']}, {L[values['how']]}, {L[values['wallkind']]}"
    if screen == "width":
        return f"{L['width']}, a = {values['size']} λ"
    if screen == "wall":
        return f"{L['wall']}, V₀ = {values['height']} E₀, w = {values['thick']} λ"
    w = "width" if lang == "en" else "ширина"
    return f"{L['window']}, V_B = {values['vb']} E₀, {w} {values['awin']} λ"


def gs(x, d=2):
    """m×10⁻ⁿ for every value below 0.1 (the table's columns compare orders of magnitude)."""
    if x == 0 or abs(x) >= 0.1:
        return TB.g(x, d)
    m, e = f"{x:.{d - 1}e}".split("e")
    return f"{m}×10{str(int(e)).translate(TB.SUP)}"


rows = {"en": [], "ru": []}
for name, screen, values, kinds in F.POINTS:
    if not all((name, kd) in runs for kd in ("base",) + tuple(kinds)):
        continue
    b = runs[(name, "base")]
    s1 = F.S1[str(b["band"])]
    j0 = int(np.argmin(np.abs(b["th"])))
    d = {}
    for kd in ("dt", "faces", "grid"):
        if (name, kd) in runs:
            o = runs[(name, kd)]
            d[kd] = (max(float(np.max(np.abs(o["kf"][:, j0] - b["kf"][:, j0]))),
                         float(np.max(np.abs(o["curve"][:, j0] - b["curve"][:, j0])))),
                     max(float(np.max(np.abs(o["kf"] - b["kf"]))), float(np.max(np.abs(o["curve"] - b["curve"])))),
                     float(np.max(np.abs(o["groups"] - b["groups"]))))
    t = (max(float(np.max(np.abs(b["taper_kf"][:, j0] - b["kf"][:, j0]))),
             float(np.max(np.abs(b["taper_curve"][:, j0] - b["curve"][:, j0])))),
         max(float(np.max(np.abs(b["taper_kf"] - b["kf"]))), float(np.max(np.abs(b["taper_curve"] - b["curve"])))),
         float(np.max(np.abs(b["taper_groups"] - b["groups"]))))
    thr = []
    for q, ax in ((0, 0), (2, 0), (1, 1)):
        g = d["grid"][q] if "grid" in d else 0.0
        v = 10 * (4 / 3 * d["dt"][q] + d["faces"][q] + max(g, s1["grid"][ax]) + max(t[q], s1["line"][ax])
                  + s1["rest"][ax])
        thr.append(F._round_up(max(v, s1["least"][ax])))
    thr0, thr30 = max(thr[0], thr[1]), thr[2]
    gcell = (f"{gs(d['grid'][0])} / {gs(d['grid'][1])}" if "grid" in d else "—")
    for lang in ("en", "ru"):
        cells = [label(name, screen, values, lang), TB.g(float(b["t_end"]), 3), gs(float(b["curve_max"])),
                 f"{gs(d['dt'][0])} / {gs(d['dt'][1])}", f"{gs(d['faces'][0])} / {gs(d['faces'][1])}",
                 gcell, f"{gs(t[0])} / {gs(t[1])}", gs(d["dt"][2]), f"{gs(thr0)} / {gs(thr30)}"]
        rows[lang].append(TB._lang("| " + " | ".join(cells) + " |", lang))
HEAD = {"en": "| screen, point | t_end | max\\|κ_far\\| | dt halved: θ = 0 / \\|θ\\| ≤ 30° | faces λ/8 | finer grid | "
              "taper 6 λ | groups: dt | thresholds θ = 0 / \\|θ\\| ≤ 30° |",
        "ru": "| экран, точка | t_end | max\\|κ_far\\| | шаг вдвое меньше: θ = 0 / \\|θ\\| ≤ 30° | грани λ/8 | сетка мельче | "
              "сглаживание 6 λ | группы: dt | пороги θ = 0 / \\|θ\\| ≤ 30° |"}
for lang in ("en", "ru"):
    print(f"\n{HEAD[lang]}\n|" + "---|" * 9)
    print("\n".join(rows[lang]))
