# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""EX4 step E-D4, review R-E4a P3: the «typical» MKS 4 individual's dielectric loss from WIMA's general guide.

WIMA's tan δ guide (``circuit_parts.WIMA_PET["tan_delta_guide"]``, a 0.1 µF/400 V example) is a total: the film's
dielectric loss plus the example's series resistance R_s,ex as 2πf·C·R_s,ex, which WIMA does not print. A second,
independent guide, the capacitance change versus frequency (``WIMA_PET["dC_guide"]``), is tied to the dielectric loss
alone by Kramers and Kronig. For each R_s,ex from 0 to the largest the tan δ guide's own slope above 300 kHz allows
(4.6·10⁻⁸ /Hz: R_s,ex ≤ 0.074 Ω), the typical 0.1 µF network is fitted to guide − 2πf·C·R_s,ex and its C'(f) (the
network is causal: Kramers–Kronig holds by construction) compared with the capacitance guide at 100 Hz–100 kHz.
The value that agrees best is the module's ``TYPICAL_R_S_EXAMPLE``.

Run (the repository's lfphys on the path): ``python ed4_typical_fit.py > ed4_typical_fit.txt``.
"""
import argparse

import numpy as np

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.parse_args()

from lfphys.theories.models import circuit_parts as P  # noqa: E402

saved = P.TYPICAL_R_S_EXAMPLE
f_g = np.array([p[0] for p in P.WIMA_PET["dC_guide"]])
d_g = np.array([p[1] for p in P.WIMA_PET["dC_guide"]])
print("guide ΔC/C (%):", " ".join(f"{f:g}:{d * 100:+.2f}" for f, d in zip(f_g, d_g)))
print("R_s,ex (Ω)  network ΔC/C at the guide's frequencies (%)                              rms dev (%)  1k→100k (%)")
best = None
for rs in (0.0, 0.01, 0.02, 0.03, 0.04, 0.05, 0.06, 0.074):
    P.TYPICAL_R_S_EXAMPLE = rs
    m = P.MKS4Capacitor(0.1e-6, losses="typical")
    d = m.capacitance(f_g) / m.capacitance(1e3)[0] - 1.0
    rms = float(np.sqrt(np.mean((d - d_g) ** 2)))
    span = float(d[-1] - d[3])
    print(f"{rs:9.3f}   " + " ".join(f"{x * 100:+.2f}" for x in d) + f"   {rms * 100:.3f}      {span * 100:+.3f}")
    if best is None or rms < best[1]:
        best = (rs, rms)
P.TYPICAL_R_S_EXAMPLE = saved
print(f"best R_s,ex {best[0]} Ω (rms {best[1] * 100:.3f} % against the guide's reading, ±0.05 %); guide 1k→100k "
      f"{(d_g[-1] - d_g[3]) * 100:+.2f} %")
