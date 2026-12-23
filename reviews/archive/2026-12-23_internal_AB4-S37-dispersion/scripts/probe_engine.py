# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Probes of S37's own code (review 2026-12-23, AB4-S37), run in the lfphys-viz image with the repository's PYTHONPATH:

1. N-SF66's blue g line (435.8 nm) at table angles 75-85°: its fate by the world's ``prism_bench.chief``;
2. the slit's place: z of the slit and its distance before the lens's middle, per glass;
3. the Watch «newton» group delay: violet (404.7) after red (656.3) by the chief rays and by the screen's arrival map
   (the earliest group path in the bins about each line's place);
4. «Light on the screen»: the world's weighting (each traced wavelength by V(λ) only) against weighting by the lamp's
   radiance times V(λ) (white light) or by the line's radiance times V(λ) (line lamps);
5. the white light near total-reflection edges: the share of each wavelength's light reaching the screen traced every
   1 nm against the world's 10 nm nodes (what the interpolation leaves out, and the drawn spectrum's end);
6. the slit image's horizontal size against the slit (the README's «about 1.1 times»);
7. the Watch «recombine» screen: the chromaticity across the lit bins (is it «white light with coloured edges»?);
8. the white light's interpolated place (the monotone cubic of the nodes' centroids) against direct traces between the
   nodes for the dense flints, at the minimum and near a total-reflection edge.

Usage: python3 probe_engine.py [--only N ...] [--out FILE]
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import numpy as np


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", type=int, nargs="*", help="run only these probes (1-8)")
    ap.add_argument("--out", help="write the report here as well")
    a = ap.parse_args(argv)
    from lfphys.tools import colour  # noqa: PLC0415
    from s37_dispersion.engine import prism_bench as PB  # noqa: PLC0415
    from s37_dispersion.engine import worlds as W  # noqa: PLC0415
    want = set(a.only or range(1, 9))
    o = []

    if 1 in want:
        o.append("== 1. N-SF66, 435.8 nm, by the world's chief ray")
        for inc in (75.0, 79.0, 80.0, 82.0, 85.0):
            b = PB.build({"glass": "schott_n_sf66", "incidence": inc})
            c = PB.chief(b, 435.8328)
            last = c["poly"][-1] - c["poly"][-2]
            dev = math.degrees(abs(math.atan2(last[1], last[2])))
            o.append(f"   incidence {inc:g}°: fate {c['fate']}; last segment's turn from +z {dev:.2f}°")
    if 2 in want:
        o.append("== 2. the slit's place")
        for g in PB.GLASSES:
            b = PB.build({"glass": g})
            o.append(f"   {g}: z_slit {b['z_slit']:.2f} mm; before the lens's middle {b['z_lens'] - b['z_slit']:.2f} mm")
    if 3 in want:
        o.append("== 3. Watch «newton»: the violet's lag")
        b = PB.build({"glass": "schott_n_f2", "slit_mm": 0.5})
        cv, cr = PB.chief(b, 404.6563), PB.chief(b, 656.2725)
        c_mm = PB.C_MM_S
        o.append(f"   chief rays: {(cv['gpl'] - cr['gpl']) / c_mm * 1e12:.2f} ps (u {cv['u']:.3f} / {cr['u']:.3f} mm)")
        sp = PB.spectrum(b, "lamp")
        u = sp["u0"] + (np.arange(sp["n"]) + 0.5) * sp["bin"]
        arr = sp["arr"]
        res = {}
        for name, c in (("violet", cv), ("red", cr)):
            j = int(np.argmin(np.abs(u - c["u"])))
            near = np.abs(u - c["u"]) <= 0.35
            res[name] = (arr[j], float(np.min(arr[near])))
            o.append(f"   {name}: the arrival map at its chief point {arr[j]:.4f} mm; earliest within ±0.35 mm "
                     f"{np.min(arr[near]):.4f} mm")
        o.append(f"   arrival map: violet after red {(res['violet'][0] - res['red'][0]) / c_mm * 1e12:.2f} ps at the chief "
                 f"points, {(res['violet'][1] - res['red'][1]) / c_mm * 1e12:.2f} ps by the earliest within ±0.35 mm")
    if 4 in want:
        o.append("== 4. «Light on the screen»: V only (the world) against radiance × V")
        for g, light in (("schott_n_bk7", "lamp"), ("schott_n_sf11", "lamp"), ("schott_n_sf66", "lamp"),
                         ("schott_n_sf66", "hg"), ("schott_n_bk7", "hg")):
            b = PB.build({"glass": g, "light": light})
            sp = PB.spectrum(b, light)
            world = W.PrismWorld._luminous_share(sp)
            num = den = 0.0
            lines = {round(x["lam"], 3): x["L"] for x in PB.lines_of(light)} if light != "lamp" else None
            for r in sp["traced"]:
                v = float(colour.cmf(np.array([r["lam"]]), "y")[0])
                S = float(PB.lamp_radiance(r["lam"])) if lines is None else lines[round(r["lam"], 3)]
                num += S * v * (r["share"] + r["ghost"])
                den += S * v
            o.append(f"   {g} {light}: the world's {world:.2f} %; weighted by the light {100 * num / den:.2f} %")
    if 5 in want:
        o.append("== 5. white light at total-reflection edges: shares traced every 1 nm against the 10 nm nodes")
        for g, inc in (("schott_n_bk7", 30.0), ("sio2_malitson", 26.0), ("schott_n_sf66", None), ("schott_n_sf11", 52.0)):
            b = PB.build({"glass": g, "incidence": inc})
            lo_g, hi_g = PB.materials.info(g)["range_nm"]
            lam1 = np.arange(max(380.0, lo_g), 781.0, 1.0)
            sh = []
            for lam in lam1:
                r = PB.trace_lambda(b, float(lam), n_iris=PB.N_IRIS_WHITE)
                m = ~r["ghost"]
                sh.append(float(r["w"][m].sum() / r["launched"]))
            sh = np.array(sh)
            v = colour.cmf(lam1, "y") * PB.lamp_radiance(lam1)
            # the world's 10 nm nodes and its linear blend of the power between two lit nodes (none past a dark node)
            nodes = lam1[(lam1 % 10) == 0]
            shn = np.array([sh[int(np.flatnonzero(lam1 == x)[0])] for x in nodes])
            blend = np.zeros_like(lam1)
            for k in range(len(nodes) - 1):
                if shn[k] > 0 and shn[k + 1] > 0:
                    sel = (lam1 >= nodes[k]) & (lam1 < nodes[k + 1])
                    f = (lam1[sel] - nodes[k]) / 10.0
                    blend[sel] = (1 - f) * shn[k] + f * shn[k + 1]
            lit = lam1[sh > 0]
            litn = nodes[shn > 0]
            o.append(f"   {g} at incidence {b['incidence']:.2f}°: light reaches the screen at {lit.min():.0f}-{lit.max():.0f} "
                     f"nm (1 nm), the world draws {litn.min():.0f}-{litn.max():.0f} nm (10 nm nodes); luminous flux on the "
                     f"screen: traced {np.sum(v * sh):.4g}, the world's blend {np.sum(v * blend):.4g} "
                     f"({100 * (np.sum(v * blend) / np.sum(v * sh) - 1):+.1f} %)")
            # the place of the edge on the screen: chief rays at the last lit wavelengths
            ends = []
            for lam in (float(lit.min()), float(litn.min()), float(lit.max()), float(litn.max())):
                c = PB.chief(b, lam)
                ends.append(f"{lam:.0f} nm u {c['u']:.1f}" if c["fate"] == "screen" else f"{lam:.0f} nm {c['fate']}")
            o.append("      chief rays at the ends: " + "; ".join(ends))
    if 6 in want:
        o.append("== 6. the slit image's horizontal size: d line, slit 0.5 mm, its centroid shift per mm of the slit")
        for g in ("schott_n_bk7", "schott_n_sf66"):
            b = PB.build({"glass": g, "slit_mm": 0.5})
            P = np.array([[0.0, 0.05, b["z_slit"]], [0.0, -0.05, b["z_slit"]]])
            out = []
            for y in (0.05, -0.05):
                tr = PB.R.trace_scene(b["scene"], PB.LAM_D, np.array([[0.0, y, b["z_slit"]]]),
                                      np.array([[0.0, -y, b["z_iris"] - b["z_slit"]]]) /
                                      np.linalg.norm([0.0, -y, b["z_iris"] - b["z_slit"]]), split=False, max_events=48)
                k = int(np.flatnonzero(tr.origin == 0)[-1])
                out.append(float(b["screen"].pose.to_local(tr.P1[k][None, :])[0, 1]))
            o.append(f"   {g}: horizontal magnification {abs(out[0] - out[1]) / 0.1:.4f}; vertical (world) "
                     f"{PB.image_height(b):.4f}")
    if 7 in want:
        o.append("== 7. «recombine» (N-F2, two prisms, slit 0.5 mm): the screen's colour across u, every 0.25 mm")
        b = PB.build({"glass": "schott_n_f2", "slit_mm": 0.5, "layout": "two"})
        sp = PB.spectrum(b, "lamp")
        u = sp["u0"] + (np.arange(sp["n"]) + 0.5) * sp["bin"]
        Y = sp["xyz"][:, 1]
        lit = Y > 0.02 * Y.max()
        o.append(f"   lit (Y > 2 % of its peak): {u[lit].min():.2f} to {u[lit].max():.2f} mm")
        for j in np.flatnonzero(lit)[::5]:
            X, Yv, Z = sp["xyz"][j]
            s_ = X + Yv + Z
            o.append(f"   u {u[j]:6.2f} mm: Y/Ymax {Yv / Y.max():.3f}, x {X / s_:.3f}, y {Yv / s_:.3f}")
        o.append("   (the lamp's own white: x 0.448, y 0.408 for a 2856 K black body)")
    if 8 in want:
        o.append("== 8. the interpolated place against direct traces (mm; half a bin is 0.025)")
        for g, inc, lams in (("schott_n_sf66", None, (395.0, 475.0, 485.0, 505.0, 655.0)),
                             ("schott_n_sf11", 52.0, (535.0, 545.0, 575.0, 705.0)),
                             ("schott_n_bk7", 30.0, (425.0, 435.0, 585.0))):
            b = PB.build({"glass": g, "incidence": inc})
            sp = PB.spectrum(b, "lamp")
            tr = [x for x in sp["traced"] if x["c"] is not None]
            pc = PB.materials.Pchip(np.array([x["lam"] for x in tr]), np.array([x["c"] for x in tr]))
            row = []
            for lam in lams:
                r = PB.trace_lambda(b, lam, n_iris=PB.N_IRIS_WHITE)
                m = ~r["ghost"]
                if r["w"][m].sum() <= 0:
                    row.append(f"{lam:g} nm: dark")
                    continue
                c = float(np.sum(r["u"][m] * r["w"][m]) / r["w"][m].sum())
                row.append(f"{lam:g} nm: {float(pc(lam)) - c:+.4f}")
            o.append(f"   {g} at {b['incidence']:.2f}°: " + "; ".join(row))
    text = "\n".join(o)
    print(text)
    if a.out:
        Path(a.out).write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
