# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review R-RIG: Incline.drag's default start (extension0 None) on a plane where the block slides by itself: the
force balance k u0 - W_t against -F_s in floating point, and what the run does in its first 0.3 s.
Run: python scripts/start_roundoff.py --out out/start_roundoff.txt"""
import argparse

import numpy as np

from lfphys.core.mechanics import rigid as R
from lfphys.theories.models import instruments_mechanical as IM

G = 9.80665


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    L = []
    for ang, m, k, mm in ((36.43, 0.11, 40.0, 0.0067), (45.0, 0.11, 40.0, 0.0067), (30.0, 0.11, 40.0, 0.0067),
                          (45.0, 0.25, 50.0, 0.0107)):
        inc = R.Incline(ang, G)
        sl = inc.drag(R.Block(m, R.Friction(0.4, 0.3)), k, 0.05, 1.0, moving_mass=mm)
        Fnet = sl._force(0.0, 0.0) - sl.Wt
        L.append(f"{ang} deg, {1000*m:.0f} g, k {k}: k u0 - W_t + F_s = {Fnet + sl.Fs:.3e} N; first events "
                 f"{[(e[0], round(e[1], 4)) for e in sl.events[:4]]}; x at 0.05/0.1/0.2 s "
                 f"{[round(1000*sl.at(t)[0], 3) for t in (0.05, 0.1, 0.2)]} mm; the hand at 0.2 s: 10 mm")
    # the same 45 deg case through the school dynamometer: what the trace shows in the first 0.2 s
    d = IM.Dynamometer("school_4n", g=G)
    sl = d.drag(R.Incline(45.0, G), R.Block(0.11, R.Friction(0.4, 0.3)), 0.05, 1.0)
    ts = np.linspace(0, 0.2, 9)
    L.append(f"school 4 N, 45 deg, 110 g wood: events {[(e[0], round(e[1], 4)) for e in sl.events[:4]]}; reading "
             f"{[round(v, 3) for v in d.trace(sl, ts)]} N at {list(np.round(ts, 3))} s")
    # a nudge of one ulp in extension0 removes it
    for ang in (36.43, 45.0):
        inc = R.Incline(ang, G)
        blk = R.Block(0.11, R.Friction(0.4, 0.3))
        sl0 = inc.drag(blk, 40.0, 0.05, 0.3, moving_mass=0.0067)
        u0 = np.nextafter(sl0.u0, 1.0)
        sl1 = inc.drag(blk, 40.0, 0.05, 0.3, moving_mass=0.0067, extension0=float(u0))
        L.append(f"{ang} deg: extension0 one ulp larger: events {[(e[0], round(e[1], 4)) for e in sl1.events[:3]]}")
    # a sweep: angles where the block slides by itself (mu_s 0.4: above 21.8 deg), masses, springs
    n, bad, worst = 0, [], (0.0, None)
    for ang in np.arange(22.0, 80.0, 0.37):
        for m in (0.05, 0.11, 0.25, 0.333):
            for k in (10.0, 40.0, 50.0):
                inc = R.Incline(float(ang), G)
                sl = inc.drag(R.Block(m, R.Friction(0.4, 0.3)), k, 0.05, 0.6, moving_mass=0.0067)
                n += 1
                if sl.events and sl.events[0][0] == "slip" and sl.events[0][1] == 0.0 and sl.at(1e-3)[0] < 0:
                    xmin = min(sl.at(t)[0] for t in np.linspace(0, 0.6, 1201))
                    bad.append((float(ang), m, k, xmin))
                    if xmin < worst[0]:
                        worst = (xmin, (float(ang), m, k, [(e[0], round(e[1], 4)) for e in sl.events[:3]]))
    L.append(f"sweep 22-80 deg (step 0.37) x 4 masses x 3 springs: {len(bad)} of {n} runs start by sliding DOWN at "
             f"t = 0 (k u0 - W_t one ulp below -F_s); the deepest backward slide {1000*worst[0]:.2f} mm at {worst[1]}")
    L.append("first ten: " + ", ".join(f"({a:.2f} deg, {1000*m:.0f} g, k {k:.0f}: {1000*x:.2f} mm)" for a, m, k, x in bad[:10]))
    print("\n".join(L))
    if a.out:
        open(a.out, "w").write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
