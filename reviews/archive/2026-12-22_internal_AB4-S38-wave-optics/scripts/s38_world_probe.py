# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review R-S38: probes of the world's own functions, set beside this review's independent values.

* the world's slit numbers (the He-Ne's power fraction, the maxima counted, the coupling bound over the Explore grid);
* the grating's plate offset (x on the screen against L·tan θ);
* the aluminium lines' RCWA: the world's s values against this review's own TE RCWA (``s38_independent.py``), the
  engine's default window and ±80 against a ±400 window for every order −3…3 in s and p (the true truncation error);
* Brewster's plate at ONE angle (set for 550 nm) across the lamp's spectrum against the world's per-wavelength angle;
* a laser 100 : 1 straight into the analyser (no polariser), the real sheet.

Run inside the lfphys-viz image with the repository at /lf on PYTHONPATH (``visualizations``, ``lfphys``):

  python3 s38_world_probe.py --out probe.json
"""

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="s38_world_probe.json", help="the JSON output")
    a = ap.parse_args()
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import s38_independent as S
    from lfphys.core.optics import gratings as G, interfaces as IF, materials as Mt, radiation
    from lfphys.tools import colour
    from s38_wave_optics.engine import kit, optics as O

    out = {}
    # --- slits
    he = O.slit_pattern("he_ne", "d85_100", 1.0)
    out["he_ne_d85_100"] = {"frac_world": he["frac"], "frac_closed_erf": S.frac_through(he["w_diaphragm"],
                                                                                         S.edges_of(2, 1.0e-3)),
                            "peak": he["peak"], "w_diaphragm": he["w_diaphragm"]}
    for g in ("d85_025", "d85_050", "d85_075", "d85_100"):
        r = O.slit_pattern("diode", g, 1.0)
        out[f"diode_{g}_L1"] = {"x1": r["x1"], "w_ref": r["w_ref"], "peak": r["peak"], "dev_rs": r["dev_rs"],
                                "seen_right": [(round(x * 1e3, 4), round(h, 5), round(p, 5)) for x, h, p in r["right"]]}
    cs = [O.slit_pattern(las, dia, L)["coupling"] for las in ("he_ne", "diode") for dia in kit.DIAPHRAGM_IDS
          for L in (1.0, 2.0)]
    out["coupling_max_rad_explore_grid"] = max(cs)
    # --- the plate offset of order +1 at 600 lines/mm
    gr = O.grating_orders("g600", "sine", kit.LASERS["he_ne"]["lam"] * 1e9)
    o1 = next(o for o in gr["orders"] if o["m"] == 1)
    out["g600_x1_mm"] = 1e3 * O.x_on_screen(o1, 1.0)
    out["g600_L_tan_mm"] = 1e3 * math.tan(o1["th"])
    out["g600_plate_shift_mm"] = out["g600_L_tan_mm"] - out["g600_x1_mm"]
    # --- aluminium lines: own TE RCWA, the world's values, the engine's windows against ±400
    nal = complex(Mt.index("al_rakic", 632.8))
    ng = S.n_bk7(632.8)
    for name, dum in (("g100", 10.0), ("g300", 10 / 3), ("g600", 10 / 6)):
        w = O.grating_orders(name, "lines", 632.8)
        od = {o["m"]: o for o in w["orders"]}
        own80, _t = S.rcwa_te_lamellar(dum, 0.6328, 0.1, 0.5, np.conj(nal ** 2), 1.0, 1.0, ng, 80)
        out[f"lines_{name}_own_te_80_vs_world_s"] = {m: (own80[m][1], od[m]["Ts"]) for m in (0, 1, 2)}
        out[f"lines_{name}_world_trunc_estimate"] = w["trunc"]
        lay, ngc = O.grating_layers(name, "lines", 632.8)
        for pol in "sp":
            rd = G.solve(lay, dum, 0.6328, 1.0, ngc, 0.0, pol, estimate=True)
            r80 = G.solve(lay, dum, 0.6328, 1.0, ngc, 0.0, pol, orders=80)
            rw = G.solve(lay, dum, 0.6328, 1.0, ngc, 0.0, pol, orders=400)
            out[f"lines_{name}_{pol}"] = {
                "default_window": rd["window"], "default_estimate": rd.get("truncation"),
                "err_default_vs_400": max(abs(G.order(rd, m) - G.order(rw, m)) for m in range(-3, 4)),
                "err_80_vs_400": max(abs(G.order(r80, m) - G.order(rw, m)) for m in range(-3, 4))}
    # --- Brewster's plate at one angle across the lamp
    lam = np.arange(400.0, 760.5, 2.0)
    wy = radiation.planck_lambda(lam * 1e-9, kit.LAMP_T) * colour.cmf(lam, "y")
    wy = wy / wy.sum()
    thB = math.atan(Mt.index(kit.PLATE_GLASS, 550.0).real)
    acc = sum(wi * IF.fresnel(1.0, Mt.index(kit.PLATE_GLASS, float(l)).real, thB, "p")[2] / 2 for wi, l in zip(wy, lam))
    out["brewster_one_angle_550_ideal_across_pct"] = 100 * acc
    out["brewster_world_ideal_across_pct"] = 100 * O.polar_reading("brewster", "ideal", "lamp", 90.0)["I"]
    out["brewster_deg_400_550_700"] = [math.degrees(math.atan(Mt.index(kit.PLATE_GLASS, x).real))
                                       for x in (400.0, 550.0, 700.0)]
    # --- the laser straight into the analyser (no polariser)
    k1, k2 = O.sheet_k("hn38", np.array([635.0]))
    r = kit.LASERS["diode"]["ratio"]
    out["laser_analyser_only_pct"] = {"max": 100 * (k1[0] * r + k2[0]) / (r + 1), "min": 100 * (k1[0] + k2[0] * r) / (r + 1)}
    Path(a.out).write_text(json.dumps(out, indent=1, default=float), encoding="utf-8")
    print(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main()
