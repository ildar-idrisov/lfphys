# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Response to R-S38: every number the processed README, drawer and texts quote, computed by the world's own code.

* E1, F3, F4: the fringes seen (the prominence rule, ``optics.seen_maxima``) at 0.3, 1 and 3 % of the brightest point,
  on one side and across the centre (from −n to +n), for both lasers, the four pairs of LD 469 85 and the Lab's screen
  positions 1.0–2.0 m; λ from the first fringe and from the last one counted; the doublet near the fifth fringe;
* N12: the diode's beam 1.6, 2.0 and 2.5 mm wide (the printed 2 mm and ±25 %): the first-fringe and last-fringe λ;
* N1: the light through the diaphragm (the He-Ne and the diode on the 1.00 mm pair);
* F1: the plate's offset of order +1 at 600 lines/mm; N11: the bench scale's error at 10, 15 and 20 mm;
* N2: the aluminium lines at 100 lines/mm (T₀, T₁ in s and p against the scalar values);
* F2, F5: the polariser bench (the laser and the lamp straight into an analyser; Brewster's plate at its one angle);
* N3, the poster: the Watch's readings at 0, 2.5, 5, 13 and 16.5 s;
* F9: the coupling bound over the Explore grid.

Run in the lfphys-viz image with the repository at /lf on PYTHONPATH:

  python3 s38_numbers.py --out out/s38_numbers.json
"""

import argparse
import json
import math
import time
from pathlib import Path

import numpy as np


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="out/s38_numbers.json", help="the JSON output")
    a = ap.parse_args()
    from lfphys.core.optics import materials as Mt
    from s38_wave_optics.engine import kit, optics as O, worlds as WD

    t0 = time.time()
    out = {"slits": {}, "beam_band": {}}

    def summary(r):
        lam, L = r["lam"], r["L"]
        g = lam * L / r["w_ref"]                           # the slits' spacing
        c = max(r["maxima"], key=lambda p: p[1])[0]       # the centre: the brightest maximum
        row = {"x1_inside_pct": 100 * (1 - r["x1"] / r["w_ref"]) if r["x1"] else None,
               "peak_pct": 100 * r["peak"], "frac_pct": 100 * r["frac"], "coupling": r["coupling"]}
        for s in kit.SEEN_BAND:
            seen = O.seen_maxima(r["maxima"], s)
            right = sorted(p[0] for p in seen if p[0] > c + 1e-6)
            left = sorted((p[0] for p in seen if p[0] < c - 1e-6), reverse=True)
            n, nl = len(right), len(left)
            d = {"n": n, "n_left": nl}
            if n:
                d.update({"x_first_mm": 1e3 * right[0], "x_last_mm": 1e3 * right[-1],
                          "lam_first_pct": 100 * (right[0] * g / L / lam - 1),
                          "lam_last_pct": 100 * (right[-1] / n * g / L / lam - 1),
                          "orders": [round(x / r["w_ref"], 2) for x in right]})
            if n and nl:
                d.update({"across_spacings": n + nl,
                          "lam_across_pct": 100 * ((right[-1] - left[-1]) / (n + nl) * g / L / lam - 1)})
            row[f"seen_{s:g}"] = d
        return row

    for las in ("diode", "he_ne"):
        for dia in ("d85_025", "d85_050", "d85_075", "d85_100"):
            for L in WD.LAB_L_SLITS:
                out["slits"][f"{las}_{dia}_L{L:g}"] = summary(O.slit_pattern(las, dia, L))
    r = O.slit_pattern("diode", "d85_100", 1.0)
    out["doublet_diode_d85_100_L1"] = [(1e3 * x, 100 * h, 100 * p, round(x / r["w_ref"], 2)) for x, h, p in r["maxima"]
                                       if 3e-3 < x < 4e-3]
    # the band per cell of the README's table: the extremes over the Lab's positions
    band = {}
    for las in ("diode", "he_ne"):
        for dia in ("d85_025", "d85_050", "d85_075", "d85_100"):
            for s in kit.SEEN_BAND:
                rows = [out["slits"][f"{las}_{dia}_L{L:g}"][f"seen_{s:g}"] for L in WD.LAB_L_SLITS]
                band[f"{las}_{dia}_{s:g}"] = {"n": sorted({x["n"] for x in rows}),
                                             "across": sorted({x.get("across_spacings") for x in rows}),
                                             "lam_last_pct": [min(x["lam_last_pct"] for x in rows),
                                                              max(x["lam_last_pct"] for x in rows)],
                                             "lam_first_pct": [min(x["lam_first_pct"] for x in rows),
                                                               max(x["lam_first_pct"] for x in rows)]}
    out["band_over_positions"] = band
    out["coupling_max_explore"] = max(O.slit_pattern(las, dia, L)["coupling"] for las in ("he_ne", "diode")
                                      for dia in kit.DIAPHRAGM_IDS for L in (1.0, 2.0))
    # N12: the diode's beam ±25 %
    keep = kit.LASERS["diode"]["beam"]
    for bm in (1.6e-3, 2.0e-3, 2.5e-3):
        kit.LASERS["diode"]["beam"] = bm
        row = {}
        for dia in ("d85_025", "d85_050", "d85_075", "d85_100"):
            for L in (1.0, 2.0):
                s = summary(O.slit_pattern("diode", dia, L))
                row[f"{dia}_L{L:g}"] = {"lam_first_pct": s["seen_0.01"]["lam_first_pct"], "n": s["seen_0.01"]["n"],
                                        "lam_last_pct": s["seen_0.01"]["lam_last_pct"]}
        out["beam_band"][f"{1e3 * bm:.1f} mm"] = row
    kit.LASERS["diode"]["beam"] = keep
    # gratings
    lam_he = kit.LASERS["he_ne"]["lam"] * 1e9
    gr = O.grating_orders("g600", "sine", lam_he)
    o1 = next(o for o in gr["orders"] if o["m"] == 1)
    out["g600_plate_shift_mm"] = 1e3 * (math.tan(o1["th"]) - O.x_on_screen(o1, 1.0))
    x = O.x_on_screen(o1, 1.0)
    out["g600_xl_pct"] = 100 * (10 / 6 * x * 1000 / lam_he - 1)
    out["rider_pct"] = {f"{1e3 * off:.0f} mm": 100 * (10 / 6 * 1000 * x / math.hypot(x, 1.0 + off) / lam_he - 1)
                        for off in (0.010, 0.015, 0.020)}
    g1 = O.grating_orders("g100", "lines", 632.8)
    out["g100_lines"] = {o["m"]: {"Ts": o["Ts"], "Tp": o["Tp"], "scalar": float(O.scalar_values("lines", 632.8,
                                                                                                [o["m"]])[0])}
                         for o in g1["orders"] if abs(o["m"]) <= 1}
    out["g100_lines_dev_pct"] = {m: [100 * (v["Ts"] / v["scalar"] - 1), 100 * (v["Tp"] / v["scalar"] - 1)]
                                 for m, v in out["g100_lines"].items()}
    gl = O.grating_orders("ld_46998", "lines", 632.8)
    out["ld46998_lines"] = {o["m"]: {"Ts": o["Ts"], "Tp": o["Tp"], "scalar": float(O.scalar_values("lines", 632.8,
                                                                                                   [o["m"]])[0])}
                            for o in gl["orders"] if abs(o["m"]) <= 1}
    out["P_mean"] = {"g600_sine_he_ne_P1": o1["P"], "Ps": o1["Ps"], "Pp": o1["Pp"]}
    # polarisers
    pol = {}
    for setup in ("two", "three", "brewster", "fifty", "analyser"):
        for sheet in ("hn38", "ideal"):
            for light in ("laser", "lamp"):
                vals = [O.polar_reading(setup, sheet, light, float(al))["I"] for al in WD.ANALYSER]
                pol[f"{setup}_{sheet}_{light}"] = {"max_pct": 100 * max(vals), "min_pct": 100 * min(vals),
                                                   "at0_pct": 100 * vals[0], "at90_pct": 100 * vals[18]}
    out["polar"] = pol
    out["plate_deg"] = {"brewster": math.degrees(O.plate_angle("brewster")), "fifty": math.degrees(O.plate_angle("fifty")),
                        "brewster_400_550_635_700": [math.degrees(math.atan(Mt.index(kit.PLATE_GLASS, x).real))
                                                     for x in (400.0, 550.0, 635.0, 700.0)]}
    tw = WD.TurningWorld({"bench": "turning", "sheet": "hn38"}, 1, lambda m, b=None: None)
    out["watch"] = {f"{t:g}": tw._value(t) for t in (0.0, 2.5, 5.0, 12.5, 13.0, 16.5, 18.0)}
    out["watch_I_max"] = float(np.max(tw.Is))
    out["seconds"] = time.time() - t0
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k not in ("slits",)}, indent=1, default=float))


if __name__ == "__main__":
    main()
