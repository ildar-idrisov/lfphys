# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""R-S4b P3, processing: the series circuit of «Resonance» (562 15 without core, 1 µF, no resistor, 10 Vpp) by S46's
``bench.half_power_band`` (the closed form ``closed_form_current`` between the frequencies; no run): the exact
half-power band and Q = f₀/Δf; beside it the 41-frequency grid of the screen read three ways (the grid points inside
the band — the old test's estimator; I² interpolated linearly at the edges; the exact band) and ω₀L/R."""
import argparse
import math

ap = argparse.ArgumentParser(description=__doc__)
ap.parse_args()

import numpy as np  # noqa: E402

from s46_oscillating_circuit import viz as VZ  # noqa: E402
from s46_oscillating_circuit.engine import bench as B, kit  # noqa: E402

b = B.half_power_band("562_15", 1e-6, 0.0, 10.0)
print(f"exact: f0 {b['f0']:.3f} Hz, band {b['f1']:.3f} … {b['f2']:.3f} Hz, Q {b['Q']:.4f}")
s = B.Series("562_15", "none", 1e-6, 0.0, 10.0, [], lazy=True)
s.cap = kit.capacitor("C1", 1e-6, "m", "cb")[1]
f = np.array(VZ.sweep_freqs("562_15", "none", 1e-6))
i2 = np.array([s.closed_form_current(x) for x in f]) ** 2
k = int(np.argmax(i2))
inside = f[i2 >= i2.max() / 2]
h = i2.max() / 2
j1, j2 = int(np.flatnonzero(i2 >= h)[0]), int(np.flatnonzero(i2 >= h)[-1])
e1 = f[j1 - 1] + (h - i2[j1 - 1]) * (f[j1] - f[j1 - 1]) / (i2[j1] - i2[j1 - 1])
e2 = f[j2] + (h - i2[j2]) * (f[j2 + 1] - f[j2]) / (i2[j2 + 1] - i2[j2])
print(f"the screen's {f.size} frequencies: largest I at {f[k]:.2f} Hz; Q from the grid points inside the band "
      f"{f[k] / (inside[-1] - inside[0]):.3f}; with I² interpolated at the edges {f[k] / (e2 - e1):.3f}")
c = kit.COILS["562_15"]
print(f"ω0L/R of the coil alone {2 * math.pi * b['f0'] * c['L_air'] / c['R']:.2f}")
