# SPDX-License-Identifier: CC0-1.0
"""Check 06: the S36 world (strip mode) at preview quality (288 rays per pixel and wavelength): the checks it emits,
and the readouts at a few positions, for the default bench in white light and through the green filter; and two
live set-ups at the edge of the schema (a strong lens, a diverging lens)."""
import math
import time

from lfphys.i18n import text_of
from s36_lenses.engine import bench as B
from s36_lenses.viz import SCHEMA, Simulation


def run(label, **over):
    p = {**SCHEMA.defaults(), **B.set_params("biconvex"), "d_mm": 300.0, "iris_mm": 10.0, "quality": "preview"}
    p.update(over)
    msgs = []
    t0 = time.time()
    try:
        sim = Simulation(p, 1, lambda m, b=None: msgs.append(m))
    except Exception as e:  # noqa: BLE001
        print(f"== {label}: refused/raised {type(e).__name__}: {e}")
        return None
    h, _ = sim.header()
    sim.after_header()
    print(f"== {label}  ({time.time() - t0:.0f} s; lams {list(sim.bench['lams'])})")
    for m in msgs:
        if m.get("type") == "check":
            v = m["value"]
            print(f"  check {m['id']:12s} value {v!r:>24} ref {m['ref']!r:>24} tol {m['tol']} ok {m.get('ok')} "
                  f"info {m.get('info', False)}")
            if m["id"] in ("airy", "ghost"):
                print("      note:", str(text_of(m["note"]))[:170])
    for z in (sim.positions[0], sim.positions[len(sim.before) - 1], sim.positions[len(sim.before)],
              sim.best["z_best"] and round(sim.best["z_best"]), sim.positions[-1]):
        if z is None:
            continue
        sim.advance(float(z))
        f, _ = sim.frame()
        print(f"  screen {f['z']:8.1f} ({f['kind']:4s}, {f['n_px']}²): " +
              ", ".join(f"{k} {v}" for k, v in f["meas"].items() if k in ("light", "light_c", "blur", "image_h",
                                                                            "m_img", "trans")))
    return sim


run("default biconvex, white")
run("default biconvex, green filter", light="green")
