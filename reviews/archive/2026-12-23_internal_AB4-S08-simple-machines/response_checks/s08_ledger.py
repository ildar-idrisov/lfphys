# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""P-08: the incline's energy ledger (relative) over the bench's set-ups with the processed start, at several rtol."""
import argparse, time
argparse.ArgumentParser(description=__doc__).parse_args()
from s08_simple_machines import viz as VZ
from s08_simple_machines.engine import kit
from s08_simple_machines.engine.worlds import InclineWorld
for rt in (1e-12, 1e-13):
    worst = []
    t0 = time.process_time()
    for ang in (10.0, 20.0, 30.0, 45.0):
        for sf in ("wood", "felt"):
            for lb in (0.0, 100.0, 200.0):
                for z in ("used", "hanging"):
                    p, _ = VZ.SCHEMA.resolve("incline", {"angle_deg": ang, "surface": sf, "block_load_g": lb, "zero": z})
                    w = InclineWorld.__new__(InclineWorld)
                    import s08_simple_machines.engine.worlds as WW
                    old = WW.RTOL_DRAG; WW.RTOL_DRAG = rt
                    try:
                        w = InclineWorld(p, 1, lambda m, b=None: None)
                    finally:
                        WW.RTOL_DRAG = old
                    led = w.sl.ledger(10.0)
                    ref = led["spring"] + led["kinetic"] + led["potential"] + led["heat"]
                    worst.append((abs(led["hand"] - ref) / abs(ref), ang, sf, lb, z, w.holds_itself))
    worst.sort(reverse=True)
    print(f"rtol {rt:g}: cpu {time.process_time() - t0:.1f} s for {len(worst)} runs; worst", worst[:5])
