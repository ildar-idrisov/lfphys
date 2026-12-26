# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S35 design prototype: the budget. Computes whole points of the disc bench as the world will store them (the lamp: nine
wavelengths, 20 places across the slit x 5 directions within +-0.5 deg; the drawn light: its middle ray and its four
outermost rays at three wavelengths, in Lab 3 the middle and two, or all of them), packs drawing and readouts as float32 and compresses them (zlib, as
the atlas's tiles are compressed), times them and the guide's Monte Carlo; multiplies by the screens' points."""
import argparse
import math
import time
import zlib

import numpy as np

import s35_disc as D
import s35_guide as G
from lfphys.core.optics import rays as R
from s35_common import ACRYLIC, LASER

N, M, DIV, FAR = 20, 5, 0.5, 125.0


def grid(thc, both=False):
    """The positions of the angle for light leaving the block: by 2 deg (the lab: by 5 deg), by 0.1 deg from 1 deg before to 1.5
    (2) deg after the critical angle; ``both``: the lab's, on both sides of the normal."""
    fine = np.arange(math.floor(10 * (thc - 1)), math.ceil(10 * (thc + (2.0 if both else 1.5))) + 1) / 10
    p = np.unique(np.concatenate([np.arange(0, 81, 5.0) if both else np.arange(0, 85, 2.0), fine]))
    return np.unique(np.concatenate([-p, p])) if both else p


def disc_point(positions, side, light, block="acrylic", radius=45.0, drawn="outline", offset=0.0):
    """One point: its bytes compressed and raw, the CPU seconds."""
    sc = D.scene(block, radius)
    lams = D.LAMS if light == "lamp" else [LASER]
    n, m, w, div = (N, M, 2.0, DIV) if light == "lamp" else (N, 1, 1.0, 0.0)
    mid = (n // 2) * m + m // 2
    keep = {"outline": [0, m - 1, mid, (n - 1) * m, n * m - 1], "edges": [0, mid, n * m - 1], "all": list(range(n * m))}[drawn]
    show = (0, 4, 8) if drawn != "all" and light == "lamp" else range(len(lams))
    t0 = time.process_time()
    rows = []
    for a in positions:
        s = 1.0 if side == "in" else -1.0
        for i, lam in enumerate(lams):
            P, V = D.beam(float(a), side, w, offset, div, FAR, n, m)
            r = R.trace_scene(sc, float(lam), P, V, floor=1e-5, max_events=20)
            esc = r.escaping
            for k in (esc & (r.n_fresnel == 0) & (r.D[:, 2] * s > 0), esc & (r.n_fresnel == 1) & (r.D[:, 2] * s < 0)):
                Q, u, p = r.P0[k], r.D[k], r.power0[k] / (n * m)
                if not len(p):
                    rows += [0.0] * 4
                    continue
                b = Q[:, 0] * u[:, 0] + Q[:, 2] * u[:, 2]
                t = -b + np.sqrt(b * b - Q[:, 0] ** 2 - Q[:, 2] ** 2 + FAR ** 2)
                g = np.degrees(np.arctan2(Q[:, 0] + t * u[:, 0], np.abs(Q[:, 2] + t * u[:, 2])))
                rows += [float(p.sum()), float(p @ g / p.sum()), float(g.min()), float(g.max())]
            if i in show:
                k = np.isin(r.origin, keep) & (r.power0 > 1e-4)
                L = np.where(np.isfinite(r.length[k]), r.length[k], 200.0)[:, None]
                rows += np.concatenate([r.P0[k][:, [0, 2]], (r.P0[k] + L * r.D[k])[:, [0, 2]], r.power0[k][:, None]], 1).ravel().tolist()
    raw = np.array(rows, np.float32)
    return len(zlib.compress(raw.tobytes(), 9)) / 1024, len(raw) * 4 / 1024, time.process_time() - t0


def main():
    argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()
    thc = math.degrees(math.asin(1 / ACRYLIC.n(LASER)))
    into, out, lab = np.arange(0, 86, 1.0), grid(thc), grid(thc, both=True)
    meas = {}
    for nm, pos, side, light, off in (("into the block, lamp", into, "in", "lamp", 0.0), ("into the block, laser", into, "in", "laser", 0.0),
                                      ("out of the block, lamp", out, "out", "lamp", 0.0), ("out of the block, laser", out, "out", "laser", 0.0),
                                      ("lab 3, both sides, lamp", lab, "out", "lamp", 1.0), ("lab 3, both sides, laser", lab, "out", "laser", 1.0)):
        kb, raw, cpu = disc_point(pos, side, light, offset=off, drawn="edges" if "lab" in nm else "outline")
        meas[nm] = (kb, cpu)
        print(f"{nm}: {len(pos)} positions: {kb:.0f} kB compressed ({raw:.0f} raw), {cpu:.0f} s CPU", flush=True)
    kb, raw, _ = disc_point(out[::8], "out", "lamp", drawn="all")
    print(f"out of the block, lamp, every ray drawn (20 x 5 at nine wavelengths): {kb * len(out) / len(out[::8]):.0f} kB for {len(out)} positions "
          f"(measured on {len(out[::8])})")
    sc = D.scene("acrylic", 45.0)
    fine = D.falls_below(lambda x: D.refracted(sc, x, div=DIV, slit_at=FAR, n=101, m=41)[0], 0.01, thc, thc + 2, 18)
    grd = D.falls_below(lambda x: D.refracted(sc, x, div=DIV, slit_at=FAR, n=N, m=M)[0], 0.01, thc, thc + 2, 18)
    print(f"the 1 % reading with the world's {N} x {M} rays {grd:.3f}°, with 101 x 41 {fine:.3f}°")
    rng = np.random.default_rng(1)
    P, V, w = G.launch(4000, rng, na=0.5)
    t0 = time.process_time()
    G.loss(P, V, w, 6.0, 360.0, rng, "bare bend")
    t1 = time.process_time()
    G.loss(P, V, w, 25.0, 360.0, rng, "bare bend")
    t2 = time.process_time()
    print(f"guide: 4000 rays through 360°: {t1 - t0:.1f} s CPU at 6 mm, {t2 - t1:.1f} s at 25 mm")
    bent = 4 * (t2 - t0) / 2                                    # 16000 rays, all turn angles in one run
    mean = lambda *k: (sum(meas[x][0] for x in k) / len(k), sum(meas[x][1] for x in k) / len(k))
    dk, dc = mean("into the block, lamp", "into the block, laser", "out of the block, lamp", "out of the block, laser")
    lk, lc = mean("lab 3, both sides, lamp", "lab 3, both sides, laser")
    tab = [("explore 1 disc (measured)", 12, dk, dc), ("explore 2 plate and prism", 10, 60, dc), ("explore 3 looking into water", 3, 40, 10),
           ("explore 4 the light guide", 5, 60, 30), ("explore 5 the bent fibre", 8, 30, bent), ("lab 1 angle of refraction", 8, 40, dc),
           ("lab 2 index of glass", 12, 20, 5), ("lab 3 critical angle (measured)", 12, lk, lc), ("lab 4 light guide", 8, 20, 10),
           ("recordings (2)", 2, 200, 60)]
    mb = h = 0.0
    for nm, n, k, c in tab:
        mb += n * k / 1024
        h += n * c / 3600
        print(f"   {nm:32s} {n:3d} points x {k:6.1f} kB = {n * k / 1024:5.2f} MB, {n * c / 3600:6.3f} h CPU")
    print(f"   world: {sum(x[1] for x in tab[:-1])} points, {mb:.2f} MB, {h:.2f} h CPU (targets: a point 150 kB, an atlas 6 MB, a world 12 MB); the")
    print("   rows without «measured» are estimates; the CPU was measured under the host's load: an upper bound")


if __name__ == "__main__":
    main()
