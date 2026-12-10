# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""C03 (review R-S4b): a few of S46's heavy atlas points recomputed, timed and compared with the built atlas, and the
sensitivity of the ring's energy-ledger check to a one-ulp change of an input.

(a) points recomputed by the atlas's own runner (``headless.run_spec``, as ``tests/test_s46_screens.py`` does): the
    CPU seconds of one process, and whether every frame's ``meas`` equals the built atlas's (same host family, so this
    is reproducibility, not portability);
(b) the Free-oscillations point with the smallest margin of the «energy» check (562 14 on the closed core, 10 µF,
    47 Ω, charged to 2 V: 9.81·10⁻⁵ against the tolerance 10⁻⁴ in the build): ``bench.Ring`` run as built and with the
    capacitance and the charge changed by one ulp, as a stand-in for a CPU whose rounding differs (CI's runners);
    the ledger's residual, the steps, and the period read at the screen's end.

Run: REC=<built recordings> ./drun.sh c03 python /lf/reviews/2026-12-09_internal_EX4-S46/c03_points_timing.py
"""
import argparse
import gzip
import itertools
import json
import math
import sys
import time
from pathlib import Path

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--rec", default="/rec", help="the built recordings folder (default /rec)")
ap.add_argument("--skip-points", action="store_true", help="only (b)")
a = ap.parse_args()

sys.path.insert(0, "/lf/visualizations/site")
import atlas as A  # noqa: E402
from lfviz import headless, registry  # noqa: E402
from s46_oscillating_circuit.engine import bench as B  # noqa: E402

V = "s46_oscillating_circuit"
SPECS = {s["id"]: s for s in registry.atlases_of(registry.load(V))}
root = Path(a.rec) / V
idx = json.loads((root / "index.json").read_text(encoding="utf-8"))


def built(aid, values):
    e = next(x for x in idx["atlases"] if x["id"] == aid)
    mf = root / e["file"]
    man = json.loads(mf.read_text(encoding="utf-8"))
    cs = man["controls"]
    grid = [dict(zip([c["param"] for c in cs], v)) for v in itertools.product(*[c["values"] for c in cs])]
    i = grid.index(values)
    pool = headless.read_pool_file((mf.parent / man["pool"]["file"]).read_bytes()) if man.get("pool") else None
    p = man["points"][i]
    return headless.read_stream(gzip.decompress((mf.parent / p[0]).read_bytes()), pool=pool)


def run(aid, values):
    spec = SPECS[aid]
    msgs = []
    t0 = time.process_time()
    headless.run_spec(V, spec["preset"], A.params_of(spec, values), spec["seed"], A.clock_of(spec), spec["stop"],
                      emit=lambda m, b=None: msgs.append((m, b or {})), end_reason="atlas")
    return msgs, time.process_time() - t0


def metas(msgs):
    return [json.dumps(m.get("meas"), sort_keys=True, default=str) for m, _b in msgs if m.get("type") == "frame"]


if not a.skip_points:
    print("(a) heavy points recomputed")
    for aid, vals in (("resonance", {"cl": "562_15", "cr": "closed", "cap": "10.0", "res": "0.0", "amp": "10.0"}),
                      ("resonance", {"cl": "562_14", "cr": "closed", "cap": "10.0", "res": "0.0", "amp": "10.0"}),
                      ("transformer", {"pri": "562_18", "sec": "562_13", "yoke": True, "ld": "open"})):
        msgs, cpu = run(aid, vals)
        mine, theirs = metas(msgs), metas(built(aid, vals))
        same = sum(x == y for x, y in zip(mine, theirs))
        print(f"  {aid} {vals}: {cpu:.1f} CPU s; frames {len(mine)} (built {len(theirs)}), identical meas: {same}")
        sys.stdout.flush()

print("\n(b) the ring's energy check against one ulp of an input (562 14, closed core, 10 µF, 47 Ω, 2 V)")
for label, C, V_ in (("as built", 10e-6, 2.0), ("C + 1 ulp", math.nextafter(10e-6, 1.0), 2.0),
                     ("V + 1 ulp", 10e-6, math.nextafter(2.0, 3.0)), ("C − 1 ulp", math.nextafter(10e-6, 0.0), 2.0)):
    t0 = time.process_time()
    r = B.Ring("562_14", "closed", C, 47.0, V_)
    led = r.ledgers[-1]
    print(f"  {label:10s}: energy residual {r.info['energy']:.6e} (tol 1e-4), steps {r.info['steps']}, last period "
          f"{r.last_period(r.window)!r}, U0 {r.U0:.12g}; {time.process_time() - t0:.1f} CPU s")
    sys.stdout.flush()
