# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""How far H goes along J (n4) and how low it falls in every arrangement of the bench, by the gap (kA/m), default cells."""
import argparse
import numpy as np
from lfphys.theories.models.permanent_magnet import BarMagnet, MagnetMaterial, equilibrate
argparse.ArgumentParser(description=__doc__).parse_args()
S = (0.006, 0.015, 0.060)
for name in ("alnico5_cast", "alnico5_sintered_low", "ferrite_y30", "ndfeb_n42"):
    a, = equilibrate(BarMagnet(S, MagnetMaterial.named(name)))
    print(f"{name}: alone lowest {a.H.min() / 1e3:.1f} highest {a.H.max() / 1e3:.1f}")
    for what, d, e, u in (("N to S", 0.06, 2, 1), ("N to N", 0.06, 2, -1), ("side by side, alike", 0.015, 1, 1), ("side by side, opposite", 0.015, 1, -1), ("flat, alike", 0.006, 0, 1), ("flat, opposite", 0.006, 0, -1)):
        out = []
        for g in (10, 5, 3, 2, 1, 0.8, 0.5, 0):
            c = 0.5 * (d + 1e-3 * g) * np.eye(3)[e]
            try:
                p = equilibrate([a.at(-c), a.at(c, axis=(0, 0, u))])
                out.append(f"{g}: {min(b.low.min() for b in p) / 1e3:.1f}/{max(b.H.max() for b in p) / 1e3:+.1f}")
            except ValueError as x:
                out.append(f"{g}: refused")
        print(f"  {what:24s}" + "  ".join(out))
