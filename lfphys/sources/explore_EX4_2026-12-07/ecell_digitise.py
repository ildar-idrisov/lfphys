# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""EX4 step E-Cell: Energizer's published AA alkaline curves, read from their vector drawings.

Sources (all vector drawings; the pages converted by poppler's ``pdftocairo -svg`` and the words' boxes by
``pdftotext -bbox``, both in page points, y down; ``ecell_run.sh`` downloads them, checks the sha256 and converts the
pages; the documents are Energizer's copyright and are not in the repository):

* «Battery Internal Resistance», technical bulletin v1.1.0, December 2005, https://data.energizer.com/pdfs/batteryir.pdf
  (sha256 19c8dc9430dd916c45fab1f5f5f1d10001e06fcf6e59c81cc2a4918c975918dc), pages 1, 2: fig. 1, the dual-pulse trace
  (5 mA, then 505 mA for 100 ms); fig. 2, «the total effective resistance of a fresh Energizer E91 AA alkaline
  battery» against temperature.
* «Alkaline Manganese Dioxide Handbook and Application Manual» (2018),
  https://data.energizer.com/pdfs/alkaline_appman.pdf
  (sha256 03dcd59e7cc2ebb91c5a025231754590842ae6007297982a297166a6bacad645), pages 4, 9–12: fig. 5 (AA/LR6, 250 mA
  continuous at −20, 0, 20 °C), fig. 10 (AA/LR6 at 50 mA with 10 mA / 500 mA 1 s pulses at 21 °C: the voltage, its
  first pulse at t = 0 (``first_pulse``: the polyline's samples in drawing order) and the «1 Sec Ri»), fig. 11 (total
  effective resistance against temperature), fig. 12 (100 mA continuous at 21 °C), fig. 13 (capacity to 0.8 V at 25,
  100, 250, 500 mA), fig. 14 (capacity to 0.9 V, continuous and 10 s on / 90 s off).
* Energizer E91 product data sheet, form EBC-1102Q, pages 1, 2 (Energizer's own URL data.energizer.com/pdfs/e91.pdf
  serves an HTML page; the copy read: https://courses.egr.uh.edu/ECE/ECE2100/Archive/Spring%202024%20Honors/E91.pdf,
  sha256 9283de2beb50e6dc98e97af4c7f1d90d1377f5eef870fb63585b717394146c37; form EBC-1102P,
  https://www.farnell.com/datasheets/1968873.pdf, sha256 4765c4f70d023d2c…, has the same drawings): the capacity bars,
  «Constant Current Performance» (mAh and hours to 0.8 V and 1.2 V against the drain), the «Industry Standard Tests»
  (CCV against service).

Calibration: each axis by its tick labels' centres (or gridlines where they are drawn), a straight line (log10 for the
data sheet's logarithmic axes) fitted through them; the fit's residual is printed as the reading's uncertainty.
Excel's smoothed lines pass through their data points at the Bézier segments' ends: those are taken as the data
(``knots``); fig. 1's and fig. 10's line charts are straight polylines (every vertex). Output: JSON on stdout (or -o).

Usage: python -I ecell_digitise.py <svg_dir> [-o ecell_digitise.json], <svg_dir> holding the pages converted by
    pdftocairo -svg -f P -l P <pdf> <name>.svg    (and pdftotext -bbox for the label positions used below)
as ir-1.svg, ir-2.svg (bulletin pp. 1, 2), alk-4.svg, alk-9.svg … alk-12.svg (handbook pp. 4, 9–12), e91-1.svg,
e91-2.svg (data sheet EBC-1102Q pp. 1, 2). The axis positions below were read from those pages' gridlines and the
labels' boxes (pdftotext -bbox) and are checked by the printed calibration residuals.
"""
import argparse
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ecell_svgpaths import paths  # noqa: E402


def lin(px, val, log=False):
    px, val = np.asarray(px, float), np.asarray(val, float)
    v = np.log10(val) if log else val
    a = np.polyfit(px, v, 1)
    res = float(np.max(np.abs(np.polyval(a, px) - v)))

    def f(p):
        r = np.polyval(a, np.asarray(p, float))
        return 10 ** r if log else r
    f.resid = res
    return f


def knots(p):
    """The Bézier segments' end points of a smoothed line (every 16th point of the sampled path)."""
    return p[::16] if (len(p) - 1) % 16 == 0 else p


def col(P, c, w=None):
    return [p for p in P if p["stroke"] == c and (w is None or abs(p["width"] - w) < 0.05)]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("svg_dir")
    ap.add_argument("-o", "--out")
    a = ap.parse_args(argv)
    S = lambda n: paths(os.path.join(a.svg_dir, n + ".svg"))  # noqa: E731
    out, calib = {}, {}

    # bulletin fig. 1: x ticks 0..140 ms, y gridlines 1.35..1.55 V (labels «135»…«155»: hundredths of a volt)
    P = S("ir-1")
    fx = lin([362.22, 383.94, 405.72, 427.44, 449.94, 471.72, 493.44, 515.22], np.arange(0, 141, 20.0))
    fy = lin([558.48, 537.48, 516.48, 496.26, 475.26], [1.35, 1.40, 1.45, 1.50, 1.55])
    pts = np.concatenate([p["pts"] for p in col(P, (128, 0, 0))])
    out["bulletin_fig1"] = {"t_ms": fx(pts[:, 0]).tolist(), "V": fy(pts[:, 1]).tolist()}
    calib["bulletin_fig1"] = (fx.resid, fy.resid)

    # bulletin fig. 2: −40..40 °C (the axis runs to 50), 0..1.0 Ω
    P = S("ir-2")
    fx = lin([355.98, 393.24, 430.44, 468.42, 505.62], [-40, -20, 0, 20, 40.0])
    fy = lin([313.74, 296.58, 280.20, 263.10, 246.72, 229.62], [0, .2, .4, .6, .8, 1.0])
    pts = np.concatenate([p["pts"] for p in col(P, (128, 0, 0))])
    o = np.argsort(fx(pts[:, 0]))
    out["bulletin_fig2"] = {"T_C": fx(pts[o, 0]).tolist(), "R": fy(pts[o, 1]).tolist()}
    calib["bulletin_fig2"] = (fx.resid, fy.resid)

    # handbook fig. 5: 0..8 h, 0.8..1.6 V; three smoothed curves (dark −20 °C, middle 0 °C, light 20 °C by the legend)
    P = S("alk-4")
    fx = lin([234.98, 307.55, 380.12, 452.70, 525.27], [0, 2, 4, 6, 8.0])
    fy = lin([529.41, 514.46, 500.26, 485.30, 470.36, 455.41, 440.46, 426.25, 411.30], np.arange(0.8, 1.61, 0.1))
    f5 = {}
    for name, c in (("-20", (203, 120, 51)), ("0", (246, 146, 64)), ("20", (246, 190, 162))):
        k = [knots(p["pts"]) for p in col(P, c)]
        pts = np.unique(np.round(np.concatenate(k), 3), axis=0)
        pts = pts[np.argsort(pts[:, 0])]
        f5[name] = {"t_h": fx(pts[:, 0]).tolist(), "V": fy(pts[:, 1]).tolist()}
    out["handbook_fig5"] = f5
    calib["handbook_fig5"] = (fx.resid, fy.resid)

    # handbook fig. 10: 0..60 h; left 0.8..1.8 V, right 0..1.0 Ω on the same gridlines
    P = S("alk-9")
    fx = lin([234.98, 280.53, 325.72, 370.91, 416.10, 461.28, 506.47], np.arange(0, 61, 10.0))
    gy = [304.90, 280.98, 257.81, 233.89, 210.72, 186.80]
    fy = lin(gy, [0.8, 1.0, 1.2, 1.4, 1.6, 1.8])
    fr = lin(gy, [0, .2, .4, .6, .8, 1.0])
    V = col(P, (218, 129, 55))
    vert = [p["pts"] for p in V if len(p["pts"]) == 2 and abs(p["pts"][0, 0] - p["pts"][1, 0]) < 1e-6]
    line = [p["pts"] for p in V if not (len(p["pts"]) == 2 and abs(p["pts"][0, 0] - p["pts"][1, 0]) < 1e-6)]
    bx = sorted({round(float(p[0, 0]), 2) for p in vert})
    bars = []
    for x in bx:
        ys = np.concatenate([p[:, 1] for p in vert if round(float(p[0, 0]), 2) == x])
        bars.append([float(fx(x)), float(fy(ys.min())), float(fy(ys.max()))])
    L = np.concatenate(line)
    tL, vL = fx(L[:, 0]), fy(L[:, 1])
    bt = np.array([b[0] for b in bars])
    far = np.min(np.abs(tL[:, None] - bt[None, :]), axis=1) > 0.4        # away from the pulses' dips
    o = np.argsort(tL[far])
    R = np.concatenate([p["pts"] for p in col(P, (246, 177, 138))])
    oR = np.argsort(fx(R[:, 0]), kind="stable")
    # the first pulse (t = 0, a fresh cell): the polyline's vertices at the first bar's abscissa, in drawing order
    # (the logger's samples: the 10 mA phase, the 500 mA second, the return to 50 mA; the levels step by 6.3 mV)
    x0 = min(bx)
    fp = [float(fy(y)) for p in V for (x, y) in p["pts"] if round(float(x), 2) == x0]
    out["handbook_fig10"] = {"V50": {"t_h": tL[far][o].tolist(), "V": vL[far][o].tolist()},
                             "Ri_1s": {"t_h": fx(R[oR, 0]).tolist(), "R": fr(R[oR, 1]).tolist()},
                             "bars_t_top_bottom": bars,
                             "first_pulse": {"t_h": float(fx(x0)), "V": fp}}
    calib["handbook_fig10"] = (fx.resid, fy.resid)

    # handbook fig. 11: −40..40 °C, 0..1.0 Ω
    P = S("alk-10")
    fx = lin([234.98, 306.87, 378.76, 451.02, 522.91], [-40, -20, 0, 20, 40.0])
    fy = lin([304.89, 280.97, 257.80, 233.88, 210.71, 186.79], [0, .2, .4, .6, .8, 1.0])
    pts = knots(col(P, (246, 146, 64))[0]["pts"])
    out["handbook_fig11"] = {"T_C": fx(pts[:, 0]).tolist(), "R": fy(pts[:, 1]).tolist()}
    calib["handbook_fig11"] = (fx.resid, fy.resid)

    # handbook fig. 12 (0..25 h, 0.8..1.6 V) and fig. 13 (bars, 0..3000 mAh) on page 11
    P = S("alk-11")
    fx = lin([234.98, 292.49, 350.38, 407.89, 465.40, 522.92], [0, 5, 10, 15, 20, 25.0])
    fy = lin([304.90, 275.75, 245.85, 215.95, 186.80], [0.8, 1.0, 1.2, 1.4, 1.6])
    k = [knots(p["pts"]) if len(p["pts"]) > 2 else p["pts"] for p in col(P, (246, 146, 64), 3.74)]
    pts = np.unique(np.round(np.concatenate(k), 3), axis=0)
    pts = pts[np.argsort(pts[:, 0])]
    out["handbook_fig12"] = {"t_h": fx(pts[:, 0]).tolist(), "V": fy(pts[:, 1]).tolist()}
    calib["handbook_fig12"] = (fx.resid, fy.resid)
    fb = lin([641.45, 621.79, 602.14, 582.48, 562.83, 543.18, 523.52], np.arange(0, 3001, 500.0))
    tops = sorted(float(p["pts"][:, 1].min()) for p in P if p["fill"] == (247, 150, 70) and len(p["pts"]) == 5)
    xs = sorted(float(p["pts"][:, 0].min()) for p in P if p["fill"] == (247, 150, 70) and len(p["pts"]) == 5)
    bars = sorted(((float(p["pts"][:, 0].min()), float(fb(p["pts"][:, 1].min()))) for p in P
                   if p["fill"] == (247, 150, 70) and len(p["pts"]) == 5))
    out["handbook_fig13"] = {"I_mA": [25, 100, 250, 500], "mAh": [b[1] for b in bars]}
    calib["handbook_fig13"] = (0.0, fb.resid)
    del tops, xs

    # handbook fig. 14: capacity to 0.9 V, continuous and 10 % (10 s on / 90 s off), 250, 500, 1000 mA
    P = S("alk-12")
    fb = lin([487.70, 464.11, 440.53, 416.94, 393.36, 369.77], np.arange(0, 2501, 500.0))
    cont = sorted((float(p["pts"][:, 0].min()), float(fb(p["pts"][:, 1].min()))) for p in P
                  if p["fill"] == (219, 132, 61) and len(p["pts"]) == 5 and p["pts"][:, 1].max() > 480)
    duty = sorted((float(p["pts"][:, 0].min()), float(fb(p["pts"][:, 1].min()))) for p in P
                  if p["stroke"] == (128, 128, 128) and p["fill"] is None and len(p["pts"]) == 5
                  and p["pts"][:, 1].max() > 480 and p["pts"][:, 0].max() - p["pts"][:, 0].min() < 40)
    out["handbook_fig14"] = {"I_mA": [250, 500, 1000], "continuous_mAh": [c[1] for c in cont],
                             "duty10_mAh": [c[1] for c in duty]}
    calib["handbook_fig14"] = (0.0, fb.resid)

    # data sheet page 1: capacity bars (0..4000 mAh) and constant-current mAh against drain (0..2000 mA)
    P = S("e91-1")
    fb = lin([421.3, 398.7, 376.0, 353.3, 330.7], [0, 1000, 2000, 3000, 4000.0])
    bars = sorted(((float(p["pts"][:, 0].min()), float(fb(p["pts"][:, 1].min()))) for p in P
                   if p["fill"] == (0, 0, 128) and len(p["pts"]) == 5))
    out["ds_capacity_bars"] = {"I_mA": [25, 100, 250, 500], "mAh": [b[1] for b in bars]}
    fx = lin([354.4, 399.3, 444.3, 489.3, 534.2], [0, 500, 1000, 1500, 2000.0])
    fy = lin([634.5, 604.6, 574.7, 544.8, 515.0], [0, 1000, 2000, 3000, 4000.0])
    pts = knots([p for p in col(P, (0, 0, 128), 2.88) if p["pts"][:, 0].min() > 300][0]["pts"])
    out["ds_cc_mAh"] = {"I_mA": fx(pts[:, 0]).tolist(), "mAh": fy(pts[:, 1]).tolist()}
    calib["ds_capacity_bars"] = (0.0, fb.resid)
    calib["ds_cc_mAh"] = (fx.resid, fy.resid)

    # data sheet page 2: hours to 0.8 V and 1.2 V against drain (log–log), and the industry standard tests
    P = S("e91-2")
    fx = lin([335.2, 437.6, 539.9], [10, 100, 1000.0], log=True)
    fy = lin([147.0, 187.8, 228.6, 269.4], [1000, 100, 10, 1.0], log=True)
    cc = [p for p in col(P, (0, 0, 128), 1.92) if p["pts"][:, 0].min() > 300 and len(p["pts"]) > 2]
    hours = {}
    for p in cc:
        kk = knots(p["pts"])
        name = "0.8" if len(p["pts"]) == 113 else "1.2"
        hours[name] = {"I_mA": fx(kk[:, 0]).tolist(), "h": fy(kk[:, 1]).tolist()}
    out["ds_cc_hours"] = hours
    calib["ds_cc_hours"] = (fx.resid, fy.resid)
    panels = {  # name: (x labels px, x values, y labels px, y values, x range of the panel, [(curve, end x px)])
        "remote_radio": ([80.9, 118.4, 155.9, 193.4, 231.0, 268.5], [0, 20, 40, 60, 80, 100],
                         [354.1, 368.0, 381.9, 395.8, 409.7], (40, 290), (320, 440)),
        "groom_light_toy": ([347.8, 385.3, 422.8, 460.3, 497.8, 535.4], [0, 2, 4, 6, 8, 10],
                            [354.1, 368.0, 381.9, 395.8, 409.7], (300, 560), (320, 440)),
        "cd_audio": ([82.3, 129.6, 176.9, 224.1, 271.4], [0, 7, 14, 21, 28],
                     [464.1, 478.9, 493.6, 508.4, 523.2], (40, 290), (430, 560)),
        "camera_photo": ([346.2, 377.1, 408.0, 438.9, 469.8, 500.7, 531.6], [0, 20, 40, 60, 80, 100, 120],
                         [464.1, 478.9, 493.7, 508.5, 523.3], (300, 560), (430, 560)),
    }
    names = {"remote_radio": {271.46: "RADIO/CLOCK 43 ohm 4 h/day", 187.24: "REMOTE 24 ohm 15 s/min 8 h/day"},
             "groom_light_toy": {377.16: "GROOM 750 mA 2 min/h 8 h/day", 469.02: "LIGHT 3.3 ohm LIF",
                                 496.22: "TOY 3.9 ohm 1 h/day"},
             "cd_audio": {144.53: "CD/GAMES 250 mA 1 h/day", 255.33: "DIGITAL AUDIO 100 mA 1 h/day"},
             "camera_photo": {443.66: "DIGITAL CAMERA 1.5/0.65 W", 514.72: "PHOTOFLASH 1 A 10 s/min 1 h/day"}}
    tests = {}
    for pn, (xl, xv, yl, xr, yr) in panels.items():
        fx = lin(xl, xv)
        fy = lin(yl, [1.6, 1.4, 1.2, 1.0, 0.8])
        for p in col(P, (0, 0, 128), 0.96):
            q = p["pts"]
            if xr[0] < q[:, 0].min() < xr[1] and yr[0] < q[:, 1].min() < yr[1]:
                end = round(float(q[:, 0].max()), 2)
                nm = names[pn].get(end, f"{pn}@{end}")
                kk = knots(q)
                tests[nm] = {"service": fx(kk[:, 0]).tolist(), "V": fy(kk[:, 1]).tolist(),
                             "unit": "min" if pn == "camera_photo" else "h"}
        calib["ds_tests_" + pn] = (fx.resid, fy.resid)
    out["ds_tests"] = tests
    out["calibration_resid"] = calib
    s = json.dumps(out, indent=1)
    if a.out:
        open(a.out, "w").write(s)
    else:
        print(s)
    for k, v in calib.items():
        print(f"{k}: calibration residual x {v[0]:.4g}, y {v[1]:.4g}", file=sys.stderr)


if __name__ == "__main__":
    sys.exit(main())
