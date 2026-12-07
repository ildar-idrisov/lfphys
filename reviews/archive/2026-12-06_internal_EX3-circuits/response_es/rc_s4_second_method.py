# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S4 (response): s32 AC set-ups, the in-world second method (bench.radau_period) against the bench, with the bench's
numbers and cost. Run: drun.sh es-s4 python -u /lf/reviews/archive/2026-12-06_internal_EX3-circuits/response_es/rc_s4_second_method.py"""
import time, itertools
from s32_ac_filter import viz as VZ
from s32_ac_filter.engine import bench as B
import sys
sets = [("diode_c", 470, "r1k"), ("diode_c", 47, "r1k"), ("diode_c", 2200, "r100"), ("diode", 0, "r1k"), ("bridge", 0, "r1k"),
        ("bridge_c", 470, "r1k"), ("bridge_c", 100, "lamp"), ("none", 0, "lamp"), ("diode", 0, "lamp"), ("diode_c", 1000, "lamp")]
for flt, c, ld in sets:
    t0 = time.time()
    b = VZ.rectifier(B.Setup("ac", flt, c, ld))
    t1 = time.time()
    r = B.second_method(b)
    t2 = time.time()
    st = b.stats()
    print(f"{flt:9s} {c:5d} {ld:5s}: second {r['id']} value {r['value']:.3e} ok {r.get('ok')} (bench {t1-t0:.1f}s, radau {t2-t1:.1f}s) out_mean {st['out_mean']:.4f} pp {st['out_pp']:.4f} steps {b.info['steps']} loose {b.info['loose']} tight {b.info['tight']}", flush=True)
