# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""C07 (review R-E4a): the instruments added in EX4 (theories.models.instruments_electric).

(a) the 87V's AC volts table ``_ACV`` cell by cell against Table 2 of Fluke's 80 Series V Calibration Manual
    Supplement (PN 2102915, Issue 4, 11/08, Change #3), as read by this reviewer from the rendered page (the cells are
    bordered); the footnote [1] «Below 10 % of range, add 12 counts.» on the 5–20 kHz column;
(b) the 87V's AC amperes below their valid fraction of range: the manuals' footnote «AC conversions for Model 87 are ac
    coupled, true rms responding, and valid from 3 % to 100 % of range, except 400 mA range (5 % to 100 % of range)
    and 10 A range (15 % to 100 % or range).» against what ``read_ac`` returns at 4 % of 400 mA and 10 % of 10 A;
(c) the micrometer: is the true diameter inside the reading ± its stated error?
Run: ./drun.sh c07 python /lf/reviews/2026-12-07_internal_EX4-devices/c07_meters.py
"""
import argparse

import numpy as np

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.parse_args()

from lfphys.theories.models import instruments_electric as IE  # noqa: E402

# Table 2 as read from the rendered supplement (bands: 45–65, 30–200, 200–440, 440–1k, 1–5k, 5–20k Hz);
# None = «unspecified» or an empty cell; the 600 V row's 1–5 kHz cell carries [3] «Frequency range: 1 kHz to 2.5 kHz»
SUPP = {
    0.6: [(0.7, 4), (1.0, 4), (1.0, 4), (1.0, 4), (2.0, 4), (2.0, 20)],
    6.0: [(0.7, 2), (1.0, 4), (1.0, 4), (1.0, 4), (2.0, 4), (2.0, 20)],
    60.0: [(0.7, 2), (1.0, 4), (1.0, 4), (1.0, 4), (2.0, 4), (2.0, 20)],
    600.0: [(0.7, 2), (1.0, 4), (1.0, 4), (1.0, 4), (2.0, 4), None],
    1000.0: [(0.7, 2), (1.0, 4), (1.0, 4), (1.0, 4), None, None],
}
probe = {0: 50.0, 1: 100.0, 2: 300.0, 3: 700.0, 4: 2000.0, 5: 10000.0}
probe_600_hi = 3000.0          # 600 V between 2.5 and 5 kHz: [3] → unspecified
m = IE.Multimeter("fluke_87v")
print("== (a) _ACV against the supplement's Table 2")
bad = 0
for rng, cells in SUPP.items():
    for j, cell in enumerate(cells):
        f = probe[j]
        got = None
        for lo, hi, table in IE._ACV["fluke_87v"]:
            if lo <= f <= hi:
                got = table.get(rng)
                break
        ok = got == cell
        bad += not ok
        if not ok:
            print(f"  range {rng} V at {f} Hz: code {got}, supplement {cell}")
f = probe_600_hi
got = next((t.get(600.0) for lo, hi, t in IE._ACV["fluke_87v"] if lo <= f <= hi), None)
bad += got is not None
print(f"cells compared {sum(len(c) for c in SUPP.values()) + 1}, mismatches {bad}; 600 V at 3 kHz: {got} (supplement: "
      f"unspecified beyond 2.5 kHz)")
low = IE._ACV_LOW["fluke_87v"]
print(f"«add 12 counts» band in the code: {low}")

print("\n== (b) AC amperes below the valid fraction of range (87V)")
t = np.linspace(0, 0.1, 20001)
for terminal, rng, frac in (("mA", 0.4, 0.04), ("A", 10.0, 0.10), ("mA", 0.4, 0.06), ("A", 10.0, 0.20)):
    amp = frac * rng * np.sqrt(2)
    y = amp * np.sin(2 * np.pi * 50 * t)
    r = m.read_ac(t, y, 0.0, 0.1, quantity="A", terminal=terminal, range=rng, frequency=50.0)
    print(f"{rng} A range at {frac:.0%} of range: shown {r.text} {r.unit}, error ±{r.err_high}, flags {r.flags}, "
          f"note {m.note(r, 50.0)!r}")

print("\n== (c) micrometer")
mic = IE.Micrometer()
worst = 0.0
for d in np.linspace(0.300e-3, 0.400e-3, 1001):
    r = mic.read(d)
    miss = abs(r.shown - d) - r.err_high
    worst = max(worst, miss)
r = mic.read(0.3549e-3)
print(f"true 0.3549 mm → shown {r.text} mm ± {r.err_high * 1e3:.3f} mm: the true value lies "
      f"{(abs(r.shown - 0.3549e-3) - r.err_high) * 1e6:.1f} µm outside the band; worst over 0.300–0.400 mm: "
      f"{worst * 1e6:.2f} µm outside (the graduation's half, 5 µm, minus the MPE, 2 µm)")
