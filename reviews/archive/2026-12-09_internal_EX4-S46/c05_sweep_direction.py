# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""C05 (review R-S4b): is the iron-cored series circuit's steady state unique at each frequency of «Resonance»?

The world computes each frequency's periodic steady state by a run continued from the frequency before, in an upward
sweep only (``bench.Series._steady_iron``). An iron-cored series LC driven hard is the textbook case of ferroresonance:
the inductance depends on the amplitude, the resonance curve leans, and over a band of frequencies two stable steady
states exist, the one reached depending on the history (a jump up on one sweep direction, a jump down on the other).
Here the same points are swept downward with the same code (``Series(..., lazy=True)``, ``at(f)`` in decreasing f) and
compared with the upward sweep read from the built atlas (mounted at /rec) — the current's rms, the closure of every
shown period. A difference beyond the closure's 10⁻³ at some frequency is a second steady state the screen does not
show.

Run: REC=<built recordings> ./drun.sh c05 python /lf/reviews/2026-12-09_internal_EX4-S46/c05_sweep_direction.py
"""
import argparse
import gzip
import itertools
import json
import sys
import time
from pathlib import Path

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--rec", default="/rec", help="the built recordings folder (default /rec)")
ap.add_argument("--points", default="562_15:10.0,562_14:1.0",
                help="coil:C_uF pairs (closed core, no resistor, 10 Vpp), comma separated")
a = ap.parse_args()

from lfviz import headless  # noqa: E402
from s46_oscillating_circuit import viz as VZ  # noqa: E402
from s46_oscillating_circuit.engine import bench as B  # noqa: E402

V = "s46_oscillating_circuit"
root = Path(a.rec) / V
idx = json.loads((root / "index.json").read_text(encoding="utf-8"))
e = next(x for x in idx["atlases"] if x["id"] == "resonance")
mf = root / e["file"]
man = json.loads(mf.read_text(encoding="utf-8"))
cs = man["controls"]
grid = [dict(zip([c["param"] for c in cs], v)) for v in itertools.product(*[c["values"] for c in cs])]
pool = headless.read_pool_file((mf.parent / man["pool"]["file"]).read_bytes()) if man.get("pool") else None

for pt in a.points.split(","):
    coil, cuf = pt.split(":")
    want = {"cl": coil, "cr": "closed", "cap": cuf, "res": "0.0", "amp": "10.0"}
    p = man["points"][grid.index(want)]
    msgs = headless.read_stream(gzip.decompress((mf.parent / p[0]).read_bytes()), pool=pool)
    up = {m["meas"]["f"]: m["meas"]["I"] for m, _b in msgs if m.get("type") == "frame"}
    freqs = VZ.sweep_freqs(coil, "closed", float(cuf) * 1e-6)
    t0 = time.process_time()
    s = B.Series(coil, "closed", float(cuf) * 1e-6, 0.0, 10.0, freqs, lazy=True)
    down = {}
    for f in sorted(freqs, reverse=True):
        r = s.at(f)
        down[f] = (s.summary(f)["I"], r["info"]["closure"], r["info"]["loose"], r["info"]["tight"])
    print(f"{coil} on the closed core, {cuf} µF, no resistor, 10 Vpp ({time.process_time() - t0:.0f} CPU s for the "
          f"downward sweep)")
    print("   f Hz      I up (atlas)   I down        down/up − 1   closure(down)  periods loose/tight")
    for f in freqs:
        iu = up.get(f)
        idn, cl, lo, ti = down[f]
        rel = (idn / iu - 1) if iu else float("nan")
        flag = "  <-- differs" if abs(rel) > 3e-3 else ""
        print(f"  {f:9.4g}  {iu:.6g}    {idn:.6g}    {rel:+.3e}    {cl:.2e}      {lo}/{ti}{flag}")
    sys.stdout.flush()
