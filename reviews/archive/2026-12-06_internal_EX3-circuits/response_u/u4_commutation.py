# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""U4: inverter.device_commutation (the device-level leg the world now runs for Lab part 3) at the review's +6 A and at
dead times 0, 100, 300 ns; the review's u45_shoot_through.py gave 26.6 A and 196 nC at 0 ns."""
import time
from u45_power_electronics.engine import inverter as INV
for il in (6.0, 2.0):
    for d in (0.0, 100e-9, 300e-9):
        t_ = time.time()
        r = INV.device_commutation(d, il)
        print(f"I_L {il:+.1f} A dead {d*1e9:4.0f} ns: through {r['i_through']:.4f} A at {r['t_through']*1e9:.1f} ns, "
              f"{r['q_through']*1e9:.2f} nC, {r['e_through']*1e6:.2f} uJ; tellegen {r['tellegen']:.2e}; {time.time()-t_:.0f} s",
              flush=True)
