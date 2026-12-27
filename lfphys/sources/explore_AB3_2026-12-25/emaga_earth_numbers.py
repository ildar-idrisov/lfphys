# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""core.em.geomagnetic against the model's twelve test values, the design's prototype and IGRF-14."""
import argparse, math, sys
from pathlib import Path
import numpy as np
from lfphys.core.em import geomagnetic as geo
_A = argparse.ArgumentParser(description=__doc__)
_A.add_argument("--design", default=str(Path(__file__).parent), help="the folder with the designs' prototypes (s29_earth.py, s30_beam.py)")
_A.add_argument("--values", required=True, help="WMM2025_TEST_VALUES.txt of the model's archive (NOAA NCEI)")
_A.add_argument("--igrf", required=True, help="igrf14coeffs.txt (IAGA)")
_A = _A.parse_args()
sys.path.insert(0, _A.design)
rows = np.array([[float(v) if v != "NaN" else np.nan for v in l.split()] for l in open(_A.values) if not l.startswith("#") and l.strip()])
e = geo.earth_field(rows[:, 2], rows[:, 3], 1e3 * rows[:, 1], rows[:, 0])
for i, k in enumerate("XYZHFID"):
    d = e[k] * (1e9 if k in "XYZHF" else 1) - rows[:, 4 + i]; print(k, f"largest difference {np.max(np.abs(d)):.4f}", "nT" if k in "XYZHF" else "deg")
a, b = (geo.earth_field(rows[:, 2], rows[:, 3], 1e3 * rows[:, 1], rows[:, 0] + s) for s in (0, 1))
for i, k in enumerate("XYZHFID"):
    d = (b[k] - a[k]) * (1e9 if k in "XYZHF" else 1) - rows[:, 12 + i]; print("rate of", k, f"{np.max(np.abs(d)):.4f}")
import s29_earth as S
w = 0
for la, lo, h, y in [(55.75, 37.62, 150, 2027.), (35.17, 33.36, 0, 2025.), (-80, 200, 1e5, 2029), (0, 0, 0, 2026), (89.9, 10, 0, 2026)]:
    p, q = S.elements(la, lo, h, y), geo.earth_field(la, lo, h, y); w = max(w, max(abs(p[k] - 1e9 * q[k]) for k in "XYZHF"))
    if la in (55.75, 35.17): print(la, {k: round(1e6 * v, 3) if k in "XYZHF" else round(v, 2) for k, v in q.items()})
print("against the prototype", w, "nT")
import s30_beam as B
for y in (2025., 2027.):
    g = [(la, lo) for la in (-60, -30, 0, 30, 55.75, 70) for lo in (0, 60, 120, 180, 240, 300)]
    I = np.array([B.igrf(la, lo, y, _A.igrf) for la, lo in g]) * 1e9; q = geo.earth_field(*np.array(g).T, 0., y)
    d = I - 1e9 * np.stack([q["X"], q["Y"], q["Z"]], -1); print("IGRF-14 - WMM2025,", y, "36 places: largest", np.round(np.max(np.abs(d), 0), 1), "rms", np.round(np.sqrt(np.mean(d ** 2, 0)), 1), "nT")
print("poles", geo.earth_field(90, 0), geo.earth_field(90, 90)["X"], geo.earth_field(89.9999999, 0)["X"], geo.earth_field(-90, 0))
