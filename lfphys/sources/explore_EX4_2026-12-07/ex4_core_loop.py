# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""EX4 design (2026-12-07), S46: the U-core's published hysteresis loop, read from its vector drawing.

LD Didactic's instruction sheet 562 11 («U core with yoke», 06/05-W97-Sel) prints «Hysteresis curve of the U core with
yoke» as a vector drawing (no raster image in the file). This script reads the page's content stream (Flate-decoded),
collects every stroked path (moves, lines and Bézier curves, under the current transformation), finds the two axes
and their ticks, and takes the two longest curves as the loop's branches. The scale is one tick = 100 A/m on H and
0.1 T on B: the sheet labels ±500 A/m at the fifth tick and ±0.5 T at the fifth tick (checked against the rendered
page by eye; the labels are glyph outlines, not text). Bézier segments are sampled at 16 points each.

Usage (Docker, the PDF outside the repository, read-only): python -I ex4_core_loop.py <56211e.pdf>
Output: the loop's characteristic numbers and the digitised branches (H in A/m, B in T) on stdout.
"""
import re
import sys
import zlib

import numpy as np

LAST = None   # the digitised curves of the last main(): {name: (B in T, H in A/m)}


def streams(raw: bytes):
    for m in re.finditer(rb"stream\r?\n", raw):
        start = m.end()
        end = raw.find(b"endstream", start)
        blob = raw[start:end]
        try:
            yield zlib.decompress(blob)
        except zlib.error:
            try:
                yield zlib.decompressobj().decompress(blob)
            except zlib.error:
                continue


TOK = re.compile(rb"\[[^\]]*\]|\([^)]*\)|/[^\s/\[\]()<>]+|[-+]?\d*\.\d+|[-+]?\d+|[A-Za-z'\"*]+")


def paths(content: bytes):
    ctm = np.eye(3)
    stack = []
    nums = []
    cur, sub, out = None, [], []

    def tr(x, y):
        v = np.array([x, y, 1.0]) @ ctm
        return float(v[0]), float(v[1])

    for t in TOK.findall(content):
        try:
            nums.append(float(t))
            continue
        except ValueError:
            pass
        op = t.decode("latin1")
        if op == "q":
            stack.append(ctm.copy())
        elif op == "Q":
            ctm = stack.pop() if stack else np.eye(3)
        elif op == "cm" and len(nums) >= 6:
            a, b, c, d, e, f = nums[-6:]
            ctm = np.array([[a, b, 0], [c, d, 0], [e, f, 1.0]]) @ ctm
        elif op == "m" and len(nums) >= 2:
            if len(sub) > 1:
                out.append(sub)
            cur = tr(*nums[-2:])
            sub = [cur]
        elif op == "l" and len(nums) >= 2 and cur is not None:
            cur = tr(*nums[-2:])
            sub.append(cur)
        elif op == "c" and len(nums) >= 6 and cur is not None:
            p0 = np.array(cur)
            p1, p2, p3 = (np.array(tr(*nums[-6 + 2 * k:-4 + 2 * k if k < 2 else None])) for k in range(3))
            for s in np.linspace(0, 1, 17)[1:]:
                p = (1 - s) ** 3 * p0 + 3 * (1 - s) ** 2 * s * p1 + 3 * (1 - s) * s ** 2 * p2 + s ** 3 * p3
                sub.append((float(p[0]), float(p[1])))
            cur = sub[-1]
        elif op in ("S", "s", "f", "F", "B", "b", "n", "f*", "B*"):
            if len(sub) > 1:
                out.append(sub)
            sub, cur = [], None
        nums = []
    return out


def main(path):
    raw = open(path, "rb").read()
    allp = []
    for s in streams(raw):
        allp += paths(s)
    P = [np.array(p) for p in allp if len(p) >= 2]
    # the figure: page points x 40–300, y 90–330 (origin bottom left). The drawing is filled outlines of strokes
    # (0.72 pt wide), ticks are stroked two-point lines.
    F = [p for p in P if p[:, 0].min() > 40 and p[:, 0].max() < 300 and p[:, 1].min() > 90 and p[:, 1].max() < 330]
    two = [p for p in F if len(p) == 2]
    hx = sorted({round(float(p[0, 0]), 3) for p in two if abs(p[0, 0] - p[1, 0]) < 1e-6})     # ticks on H
    by = sorted({round(float(p[0, 1]), 3) for p in two if abs(p[0, 1] - p[1, 1]) < 1e-6})     # ticks on B
    yH = float(np.mean([0.5 * (p[0, 1] + p[1, 1]) for p in two if abs(p[0, 0] - p[1, 0]) < 1e-6]))
    xB = float(np.mean([0.5 * (p[0, 0] + p[1, 0]) for p in two if abs(p[0, 1] - p[1, 1]) < 1e-6]))
    dx = (hx[-1] - hx[0]) / round((hx[-1] - hx[0]) / np.median(np.diff(hx)))
    dy = (by[-1] - by[0]) / round((by[-1] - by[0]) / np.median(np.diff(by)))
    print(f"axes cross at ({xB:.3f}, {yH:.3f}) pt; H ticks {len(hx)} from {(hx[0] - xB) / dx:+.3f} to "
          f"{(hx[-1] - xB) / dx:+.3f} tick units, spacing {dx:.4f} pt = 100 A/m; B ticks {len(by)} from "
          f"{(by[0] - yH) / dy:+.3f} to {(by[-1] - yH) / dy:+.3f}, spacing {dy:.4f} pt = 0.1 T")
    print("ticks off the integer grid (max |frac|):", round(max(abs((t - xB) / dx - round((t - xB) / dx)) for t in hx), 4),
          round(max(abs((t - yH) / dy - round((t - yH) / dy)) for t in by), 4))
    sx, sy = 100.0 / dx, 0.1 / dy
    curves = [p for p in F if len(p) >= 80]
    print(f"{len(curves)} stroke outlines of the curves (≥ 80 sampled points each; the labels' glyphs are shorter)")
    # each outline is a closed filled stroke (one side and back); each piece is monotonic in B, so its centre line is
    # the mean H of its points in each B bin. A piece is put on its branch by where it meets B = 0: at negative H the
    # descending branch, at positive H the ascending one, at H ≈ 0 (or nowhere) the initial magnetisation curve.
    pieces = {"descending": [], "ascending": [], "initial": []}
    for c in curves:
        Hc = (c[:, 0] - xB) * sx
        Bc = (c[:, 1] - yH) * sy
        k = int(np.argmin(np.abs(Bc)))
        if abs(Bc[k]) > 0.02 or abs(Hc[k]) < 25.0:
            pieces["initial"].append((Hc, Bc))
        elif Hc[k] < 0:
            pieces["descending"].append((Hc, Bc))
        else:
            pieces["ascending"].append((Hc, Bc))
    curves_out = {}
    for name, ps in pieces.items():
        H = np.concatenate([p[0] for p in ps])
        B = np.concatenate([p[1] for p in ps])
        edges = np.arange(np.floor(B.min() / 0.01) * 0.01, B.max() + 0.01, 0.01)
        cb, ch = [], []
        for a, b in zip(edges[:-1], edges[1:]):
            s = (B >= a) & (B < b)
            if s.sum() >= 2:
                cb.append(float(B[s].mean()))
                ch.append(float(H[s].mean()))
        curves_out[name] = (np.array(cb), np.array(ch))
        print(f"{name}: {len(ps)} pieces, B {min(cb):+.4f} … {max(cb):+.4f} T, H {min(ch):+.1f} … {max(ch):+.1f} A/m")
    Bd, Hd = curves_out["descending"]
    Ba, Ha = curves_out["ascending"]
    Bi, Hi = curves_out["initial"]
    print(f"the stroke's half-width: {0.36 * sx:.1f} A/m on H, {0.36 * sy:.4f} T on B (the digitisation's resolution)")
    print(f"coercivity: descending branch at B = 0: H = {float(np.interp(0.0, Bd, Hd)):+.1f} A/m; ascending: "
          f"{float(np.interp(0.0, Ba, Ha)):+.1f} A/m")
    od, oa = np.argsort(Hd), np.argsort(Ha)
    print(f"remanence: descending branch at H = 0: B = {float(np.interp(0.0, Hd[od], Bd[od])):+.4f} T; ascending: "
          f"{float(np.interp(0.0, Ha[oa], Ba[oa])):+.4f} T")
    lo, hi = max(Bd.min(), Ba.min()), min(Bd.max(), Ba.max())
    Bg = np.linspace(lo, hi, 4001)
    hd = np.interp(Bg, Bd, Hd)
    ha = np.interp(Bg, Ba, Ha)
    area = float(np.trapezoid(ha - hd, Bg))
    print(f"loop area ∮H dB over B {lo:+.4f} … {hi:+.4f} T: {area:.1f} J/m³ per cycle (the tips beyond, where the "
          f"branches merge, add little)")
    mu0 = 4e-7 * np.pi
    print("initial magnetisation curve and the branches' mean H_m(B) = (H_asc + H_desc)/2, μr = B/(μ0 H):")
    for b in (0.05, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 0.95):
        row = f"  B = {b:.2f} T:"
        if Bi.min() < b < Bi.max():
            h0 = float(np.interp(b, Bi, Hi))
            row += f" initial H = {h0:7.1f} A/m (μr {b / (mu0 * h0):6.0f});"
        if lo < b < hi:
            hm = 0.5 * float(np.interp(b, Bg, ha + hd))
            row += f" mean H = {hm:7.1f} A/m (μr {b / (mu0 * hm):6.0f}); width {float(np.interp(b, Bg, ha - hd)):6.1f} A/m"
        print(row)
    # the largest μr on the initial curve (the sheet: «approx. 2200 at H = 120 A m⁻¹»)
    o = np.argsort(Hi)
    mu = Bi[o] / (mu0 * np.maximum(Hi[o], 1e-9))
    sel = Hi[o] > 20.0
    k = int(np.argmax(mu[sel]))
    print(f"initial curve: largest μr = B/(μ0 H) {mu[sel][k]:.0f} at H = {Hi[o][sel][k]:.1f} A/m, B = "
          f"{Bi[o][sel][k]:.3f} T; at H = 120 A/m: B = {float(np.interp(120.0, Hi[o], Bi[o])):.3f} T, μr = "
          f"{float(np.interp(120.0, Hi[o], Bi[o])) / (mu0 * 120.0):.0f}")
    global LAST
    LAST = curves_out
    for name, (b, h) in curves_out.items():
        print(f"digitised {name} (B T, H A/m): " + "; ".join(f"{x:.3f} {y:.1f}" for x, y in zip(b, h)))


if __name__ == "__main__":
    main(sys.argv[1])
