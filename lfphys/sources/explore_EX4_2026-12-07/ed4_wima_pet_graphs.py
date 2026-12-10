# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""EX4 step E-D4, review R-E4a (P2, P3): WIMA's general guides for the polyester (PET) film read from their raster
graphs, and the film's dielectric absorption with its measuring method quoted from WIMA's knowledge base.

Inputs (download them into one folder, give it as --dir; each file's sha256 is checked; nothing is executed from it):

* https://www.wima.de/en/?p=6776 saved as ``pet.html`` («Typical Characteristics and Graphs of the Polyester (PET)
  Film»; sha256 aaef05cb9ab99826…, 2026-12-08) — its graphs:
  ``polyester3.png`` «Insulation resistance change versus temperature (general guide)» (8c8412a2a097…),
  ``polyester4.png`` «Dissipation factor change versus frequency. Example: MKS 4, 0.1µF/400VDC (general guide)»
  (7062d1e4db45…), ``polyester5.png`` «Capacitance change versus frequency (general guide)» (fc8619b911de…), from
  https://www.wima.de/wp-content/uploads/media/polyester<k>.png;
* https://www.wima.de/en/service/knowledge-base/basic-technical-data-of-capacitors/ saved as ``kb_basic.html``
  (the measuring method of the dielectric absorption).

The graphs are 1-bit rasters (black on white, ~390 × 267 pixels). Each axis is fitted to its grid lines (least squares,
log or linear); a curve's centre per pixel column is the middle of its dark run (grid-line pixels removed); where the
full (metallized) and the broken (film/foil) line are both drawn, the full line is tracked from a column where it is
alone. Resolution: half the line's width, about ±1.5 px (graph 4: ±0.03·10⁻² in tan δ and ±3 % in f; graph 5: ±0.05
% in ΔC/C; graph 3: ±3 % in R·C).

Output: ``ed4_wima_pet_graphs.txt`` (run: ``python ed4_wima_pet_graphs.py --dir <folder> > ed4_wima_pet_graphs.txt``).
"""

import argparse
import hashlib
import html
import os
import re
import struct
import sys
import zlib

import numpy as np

SHA = {"pet.html": "aaef05cb9ab99826", "polyester3.png": "8c8412a2a097", "polyester4.png": "7062d1e4db45",
       "polyester5.png": "fc8619b911de"}


# ------------------------------------------------------------------------------------------------------------------
# a minimal PNG reader (zlib only; 8-bit, Adam7 interlaced or not)

def _unfilter(raw, w, h, bpp):
    stride = w * bpp
    out = np.zeros((h, stride), np.uint8)
    pos = 0
    prev = np.zeros(stride, np.int64)
    for y in range(h):
        ft = raw[pos]
        line = np.frombuffer(raw, np.uint8, stride, pos + 1).astype(np.int64)
        pos += 1 + stride
        if ft == 0:
            cur = line.copy()
        elif ft == 2:
            cur = (line + prev) & 255
        else:
            cur = np.zeros(stride, np.int64)
            for i in range(stride):
                a = cur[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                if ft == 1:
                    p = a
                elif ft == 3:
                    p = (a + b) >> 1
                else:
                    pa, pb, pc = abs(b - c), abs(a - c), abs(a + b - 2 * c)
                    p = a if pa <= pb and pa <= pc else (b if pb <= pc else c)
                cur[i] = (line[i] + p) & 255
        out[y] = cur
        prev = cur
    return out, pos


def read_grey(path):
    data = open(path, "rb").read()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise SystemExit(f"{path}: not a PNG")
    pos, idat, plte = 8, b"", None
    while pos < len(data):
        n, typ = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + n]
        if typ == b"IHDR":
            w, h, depth, ctype, _, _, inter = struct.unpack(">IIBBBBB", body)
        elif typ == b"IDAT":
            idat += body
        elif typ == b"PLTE":
            plte = np.frombuffer(body, np.uint8).reshape(-1, 3)
        pos += 12 + n
    if depth != 8:
        raise SystemExit(f"{path}: bit depth {depth} not handled")
    bpp = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[ctype]
    raw = zlib.decompress(idat)
    img = np.zeros((h, w, bpp), np.uint8)
    if inter == 0:
        a, _ = _unfilter(raw, w, h, bpp)
        img[:] = a.reshape(h, w, bpp)
    else:
        off = 0
        for x0, y0, dx, dy in ((0, 0, 8, 8), (4, 0, 8, 8), (0, 4, 4, 8), (2, 0, 4, 4), (0, 2, 2, 4), (1, 0, 2, 2),
                               (0, 1, 1, 2)):
            pw, ph = (w - x0 + dx - 1) // dx, (h - y0 + dy - 1) // dy
            if pw == 0 or ph == 0:
                continue
            a, used = _unfilter(raw[off:], pw, ph, bpp)
            off += used
            img[y0::dy, x0::dx] = a.reshape(ph, pw, bpp)
    if ctype == 3:
        return plte[img[..., 0]].astype(float).mean(axis=2)
    return img[..., :3].astype(float).mean(axis=2) if bpp >= 3 else img[..., 0].astype(float)


# ------------------------------------------------------------------------------------------------------------------
# the graphs

def runs(col):
    out, y, n = [], 0, len(col)
    while y < n:
        if col[y]:
            s = y
            while y < n and col[y]:
                y += 1
            out.append((s, y - 1))
        else:
            y += 1
    return out


def grid_lines(dark, axis, frac=0.6):
    m = dark.mean(axis=axis)
    return [i for i in range(m.size) if m[i] > frac]


def axis_fit(pix, vals):
    """Least squares pixel = p0 + p1·value; returns (p0, p1, max residual in px)."""
    A = np.vstack([np.ones(len(vals)), vals]).T
    p, *_ = np.linalg.lstsq(A, np.asarray(pix, float), rcond=None)
    return p[0], p[1], float(np.max(np.abs(A @ p - pix)))


def curve(dark, xs, rows_grid, y_lo, y_hi, start=None, max_thick=6):
    """The curve's centre row per column x (NaN where a vertical grid line or two lines merge): runs between y_lo and
    y_hi without the 1-px horizontal grid rows; with ``start`` (a row), the run nearest to the last centre is tracked
    (the full line among broken ones)."""
    out = []
    last = start
    for x in xs:
        rr = [r for r in runs(dark[:, x]) if r[0] >= y_lo and r[1] <= y_hi
              and not (r[0] == r[1] and r[0] in rows_grid)]
        if not rr or any(r[1] - r[0] > 100 for r in rr):
            out.append(np.nan)
            continue
        if last is None:
            r = max(rr, key=lambda q: q[1] - q[0])
        else:
            r = min(rr, key=lambda q: abs(0.5 * (q[0] + q[1]) - last))
        c = 0.5 * (r[0] + r[1])
        if r[1] - r[0] > max_thick or (last is not None and abs(c - last) > 8):
            out.append(np.nan)
            continue
        out.append(c)
        last = c
    return np.array(out)


def at(xq, xs, ys):
    ok = np.isfinite(ys)
    return float(np.interp(xq, np.asarray(xs, float)[ok], ys[ok]))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", required=True, help="the folder with pet.html, polyester3/4/5.png and kb_basic.html")
    a = ap.parse_args()
    for name, pre in SHA.items():
        h = hashlib.sha256(open(os.path.join(a.dir, name), "rb").read()).hexdigest()
        print(f"{name}: sha256 {h}" + ("" if h.startswith(pre) else f"  [MISMATCH: expected {pre}…]"))

    def text(name):
        t = open(os.path.join(a.dir, name), encoding="utf-8", errors="replace").read()
        t = re.sub(r"<script.*?</script>|<style.*?</style>", "", t, flags=re.S)
        return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t)))

    pet, kb = text("pet.html"), text("kb_basic.html")
    print("\n== quotations (searched in the pages' text, whitespace collapsed)")
    for src, q in ((pet, "Dielectric absorption in % at +23°C: 0.20 to 0.25"),
                   (pet, "Dissipation factor change versus frequency. Example: MKS 4, 0.1µF/400VDC (general guide)"),
                   (pet, "Capacitance change versus frequency (general guide)"),
                   (pet, "Insulation resistance change versus temperature (general guide)"),
                   (pet, "The full lines characterize the metallized versions. The broken lines show the film/foil "
                         "types."),
                   (kb, "The standard MIL-C-19978 describes the measuring method of the dielectric absorption."),
                   (kb, "The capacitor Cx is charged for 15 minutes on a reference DC voltage, e.g. up to the rated DC "
                        "voltage of the capacitor. The initial current surge may not exceed 50 mA."),
                   (kb, "At the end of the charging time the capacitor is separated from the charging source and "
                        "discharged over a resistance of 50 Ω. The discharging resistance is removed from the "
                        "capacitor after 10 sec."),
                   (kb, "The \"regained voltage\" is measured after a period of 15 minutes with a high ohmic (Ri > "
                        "10000 MΩ) millivoltmeter."),
                   (kb, "is largely independent of the capacitance of the capacitor and the thickness of the "
                        "dielectric")):
        print(("FOUND   " if q in src else "MISSING ") + q)
    m = re.search(r"Polypropylene - Polyester - Mixed dielectric - Ceramic \(X7R\) - Ceramic \(Z5U\) "
                  r"([\d.]+ \.\.\. [\d.]+) ([\d.]+ \.\.\. [\d.]+)", kb)
    print("knowledge base, «Typical values of some dielectrics in % at T = +23°C»: polypropylene "
          f"{m.group(1) if m else '?'}, polyester {m.group(2) if m else '?'}")

    # --- graph 4: tan δ (×10⁻⁴) against f (kHz), 1 … 1000 kHz log, 0 … 300 linear
    g = read_grey(os.path.join(a.dir, "polyester4.png")) < 128
    cols, rows = grid_lines(g, 0), grid_lines(g, 1)
    dec = [1, 2, 3, 4, 5, 6, 7, 8, 9]
    xv = [math_log10(d * 10 ** k) for k in range(3) for d in dec] + [3.0]
    x0, x1, xr = axis_fit(cols, xv)
    y0, y1, yr = axis_fit(rows, [300 - 25 * k for k in range(len(rows))])
    print(f"\n== graph 4 (tan δ vs f): {len(cols)} vertical grid lines fitted to log f within {xr:.2f} px, "
          f"{len(rows)} horizontal to tan δ within {yr:.2f} px")
    xs = list(range(cols[0] + 1, cols[-1]))
    yc = curve(g, xs, set(rows), rows[0] - 2, rows[-1] + 2, max_thick=40)      # one line: steep runs kept
    print("f (kHz)  tan δ (×10⁻⁴)")
    for f in (1, 2, 5, 10, 20, 50, 100, 200, 300, 400):
        xq = x0 + x1 * math_log10(f)
        print(f"{f:7g}  {(at(xq, xs, yc) - y0) / y1:7.1f}")
    ok = np.isfinite(yc)
    print("the full trace (f kHz, tan δ ×10⁻⁴), every 4th column:")
    tr = [(10 ** ((x - x0) / x1), (y - y0) / y1) for x, y in zip(np.array(xs)[ok], yc[ok])]
    print(", ".join(f"({f:.3g}, {v:.1f})" for f, v in tr[::4]))

    # --- graph 5: ΔC/C (%) against f (Hz), 10² … 10⁶ log, +1 … −6 linear; the full line tracked
    g = read_grey(os.path.join(a.dir, "polyester5.png")) < 128
    cols, rows = grid_lines(g, 0), grid_lines(g, 1)
    xv = [math_log10(d * 10 ** k) + 2 for k in range(4) for d in dec] + [6.0]
    x0, x1, xr = axis_fit(cols, xv)
    yrows = rows[1:]                          # the frame's top line (row 16) is not a labelled value
    y0, y1, yr = axis_fit(yrows, [1 - k for k in range(len(yrows))])
    print(f"\n== graph 5 (ΔC/C vs f, the full line): {len(cols)} vertical lines within {xr:.2f} px, "
          f"{len(yrows)} horizontal within {yr:.2f} px")
    xs = list(range(cols[0] + 3, cols[-1]))
    yc = curve(g, xs, set(rows), rows[0] + 1, rows[-1] - 1, start=49.0)
    print("f (Hz)   ΔC/C (%)")
    for f in (100, 200, 500, 1e3, 2e3, 5e3, 1e4, 2e4, 5e4, 1e5, 2e5, 5e5, 1e6):
        xq = x0 + x1 * math_log10(f)
        print(f"{f:8g}  {(at(xq, xs, yc) - y0) / y1:+6.2f}")

    # --- graph 3: R_ins·C (MΩ·µF = s) against T (°C), −55 … 100 linear, 10³ … 10⁵ log; the full line tracked
    g = read_grey(os.path.join(a.dir, "polyester3.png")) < 128
    cols, rows = grid_lines(g, 0), grid_lines(g, 1)
    x0, x1, xr = axis_fit(cols, [-55, -40, -20, 0, 20, 40, 60, 80, 100])
    yv = [math_log10(v) for v in (1e5, 9e4, 8e4, 7e4, 6e4, 5e4, 4e4, 3e4, 2e4, 1e4, 9e3, 8e3, 7e3, 6e3, 5e3, 4e3, 3e3,
                                    2e3, 1e3)]
    y0, y1, yr = axis_fit(rows, yv)
    print(f"\n== graph 3 (R_ins·C vs T, the full line): {len(cols)} vertical lines within {xr:.2f} px, "
          f"{len(rows)} horizontal within {yr:.2f} px")
    xs = list(range(cols[0] + 8, cols[-1]))
    yc = curve(g, xs, set(rows), rows[0] + 1, rows[-1] - 1, start=26.5)
    print("T (°C)   R_ins·C (s)")
    for Tc in (-40, -20, 0, 20, 23, 25, 40, 60, 80, 100):
        xq = x0 + x1 * Tc
        print(f"{Tc:6g}  {10 ** ((at(xq, xs, yc) - y0) / y1):9.3g}")
    return 0


def math_log10(v):
    return float(np.log10(v))


if __name__ == "__main__":
    sys.exit(main())
