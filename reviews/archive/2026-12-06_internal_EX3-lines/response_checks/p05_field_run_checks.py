# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""p05 (response to W1, W2): r14's field run (preset «field», every Watch sample, 0.1 m/c) through the world's own
Simulation: every check (the new box round the lamp, the causality and precursor checks, the hand-over), the caption
numbers, and the powers crossing between the wires and into the box."""
import sys
import time

import numpy as np

sys.path.insert(0, "/lf/visualizations/r14_long_circuit/tests")
import test_r14_long_circuit as TR  # noqa: E402

t0 = time.time()
h, frames, msgs = TR.run_world("field", times=list(TR.MOD.Simulation.__dict__ and
                                                    (np.arange(1, 161) * 0.1 / TR.C0)))
ch = TR.checks_of(msgs)
for cid, c in sorted(ch.items()):
    print(f"check {cid:12s} value {c['value']!s:>24}  tol {c.get('tol')!s:>8}  ok {c.get('ok')}  {c['note']}")
samples = [m for m in msgs if m.get("type") == "sample"]
nums = TR.field_numbers(samples, ch)
print({k: round(float(v), 6) for k, v in nums.items()})
for s in samples[::20] + [samples[-1]]:
    v = s["v"]
    print(f"t {s['t'] * 1e9:7.3f} ns  i_lamp {v['i_lamp']} mA  p_cross {v['p_cross']} mW  p_box {v['p_box']} mW  "
          f"p_lamp {v['p_lamp']} mW")
TR.assert_checks_pass(msgs)
print(f"all checks pass ({time.time() - t0:.0f} s)")
