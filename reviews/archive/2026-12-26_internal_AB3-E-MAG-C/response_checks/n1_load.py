# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""N1: what load's error says against what is true, for bars that are not parallel (one turned about the axis by 1e-6 rad, so that the
closed form tells the truth), by cells and contact; the share of sum |qB|."""
import argparse, time
import numpy as np
from lfphys.theories.models import permanent_magnet as pm
argparse.ArgumentParser(description=__doc__).parse_args()
M = {k: pm.MagnetMaterial.named(k) for k in ("alnico5_cast", "ferrite_y30", "ndfeb_n42")}
S = (.006, .015, .060)
rng = np.random.default_rng(5)


def look(nm, a, b):
    F = pm.pull(b, a); c = b.at(b.centre, b.axis, (1.0, 1e-6, 0.0)); t = time.process_time()
    L, size = pm._gauss(c, a, None, 1e-5)
    print(f"{nm:62s} closed {np.round(F, 4)} N; Gauss off by {np.linalg.norm(L.F - F):.1e} N = {np.linalg.norm(L.F - F) / size:.1e} of the sum {size:.3g} N, says {L.error:.1e} = {L.error / size:.1e}  {time.process_time() - t:.1f} s", flush=True)


for k, m in M.items():
    a, = pm.equilibrate(pm.BarMagnet(S, m))
    for g in (0.0, 1e-4, 1e-3):
        p = pm.equilibrate([a.at((0, 0, -.03 - g / 2)), a.at((0, 0, .03 + g / 2))]); look(f"{k}, pole to pole, {1e3 * g:g} mm", *p)
        if k != "ndfeb_n42" or g > 0:
            p = pm.equilibrate([a.at((0, -.0075 - g / 2, 0)), a.at((0, .0075 + g / 2, 0))]); look(f"{k}, side by side, {1e3 * g:g} mm", *p)
for i in range(14):
    s1, s2 = 10 ** rng.uniform(-2.4, -1.2, 3), 10 ** rng.uniform(-2.4, -1.2, 3)
    m1, m2 = (M[k] for k in rng.choice(["alnico5_cast", "ferrite_y30"], 2))
    c = None if i % 2 else tuple(int(v) for v in rng.integers(1, 5, 3))
    a, b = pm.BarMagnet(s1, m1, cells=c), pm.BarMagnet(s2, m2, cells=c)
    d = np.array([.2 * s1[0], -.1 * s1[1], .5 * (s1[2] + s2[2])])
    try:
        p = pm.equilibrate([a, b.at(d)])
    except ValueError as e:
        print("refused", e); continue
    look(f"{np.round(1e3 * s1, 1)} on {np.round(1e3 * s2, 1)} mm, {c}", *p)
