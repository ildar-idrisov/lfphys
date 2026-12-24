# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The engine's tables for S31's benches, made offline (as S46's ``ms_tables``) and read by the worlds from
``table_data.py``; ``tests/test_s31_induction.py`` recomputes nodes of each against the engine.

* **The coils' linkage tables** (``core.em.induction.axial_table``): the Ø15 × 30 mm magnet on the axis of LD's 562 13,
  562 14 and 562 15 (wound turns, ``kit.winding``), its north pole along +z, every 1 mm from −0.25 to +0.25 m, Ψ and
  the exact dΨ/dz at each node, with the errors the engine measures (doubled orders every 25th node, the Hermite
  interpolant against direct values at every midpoint). At B_r = ``kit.BR``; a magnet of another B_r scales Ψ by
  B_r/``kit.BR`` exactly (Ψ ∝ M). The south pole first is the negative table (the engine's test: to 10⁻¹²).
* **Lenz's ring** (``bar_ring_table``): Φ(α, y) through the closed ring (``kit.ring_winding``: one turn spread over
  its 1 × 17 mm section) on the bar of arm ``kit.ARM``, the bar's angle α from −0.55 to 1.2 rad every 0.025 rad, the
  magnet's centre y from −0.16 to +0.01 m every 2.5 mm on the ring's axis line, its north pole along +y; the errors at
  every 8th cell. α below −0.55 rad is left out: beyond, at some y of the grid, the magnet would stand in the ring's
  wall (the engine refuses such a pose), a place the hand's path never takes the ring to while the table holds.
* **The tubes' ends** (``wall_drag``): for each magnet and bore, K_∞/σ of an infinite wall and the profile of a wall
  that ends, f(d) = K(the wall z ≥ 0, the magnet's centre at z = d)/K_∞ for d from −0.06 to +0.06 m every 2 mm
  (a tube from z_lo to z_hi: K = K_∞ [f(s − z_lo) + f(z_hi − s) − 1], exact as K is an integral along z).
* **The generator** (``rotation_table``): Ψ(θ) of 562 13 and 562 15 for ALB-D8X0DIA spinning about its own axis
  ``kit.GEN_CENTRE`` from the coil's centre, 16 angles, with its errors.

Run (Docker, CPU; about 6 min of one core): ``python3 -m s31_induction.engine.tables --out
visualizations/s31_induction/engine/table_data.py``."""

from __future__ import annotations

import argparse
import json
import time

import numpy as np

from lfphys.core.em import induction as ind

from . import kit

Z_GRID = (-0.25, 0.25, 501)
RING_ALPHA = (-0.55, 1.2, 71)
RING_Y = (-0.16, 0.01, 69)
END_D = (-0.06, 0.06, 61)
#: the tubes' geometries and the magnets that pass them (copper 15 × 1.0 and aluminium 15 × 1.0 share one)
WALLS = {"d12x12/13": ("d12x12", "cu10"), "d10x20/13": ("d10x20", "cu10"),
         "d10x20/12": ("d10x20", "cu15")}


def _grid(g):
    return np.linspace(g[0], g[1], g[2])


def coil_tables(log=print) -> dict:
    out = {}
    z = _grid(Z_GRID)
    for cid in kit.COIL_IDS:
        t0 = time.process_time()
        tab = ind.axial_table(kit.magnet("d15x30"), kit.winding(cid), z, sign=1.0, check_every=25)
        out[cid] = {"psi": tab.psi.tolist(), "dpsi": tab.dpsi.tolist(), "error": tab.error}
        log(f"coil {cid}: {time.process_time() - t0:.1f} s, Ψ(0) {tab(0.0):.6g} Wb, errors {tab.error}")
    return out


def ring_table(log=print) -> dict:
    t0 = time.process_time()
    tab = ind.bar_ring_table(kit.magnet("d15x30"), kit.ring_winding(), kit.ARM, _grid(RING_ALPHA), _grid(RING_Y),
                             check_every=8)
    log(f"ring: {time.process_time() - t0:.1f} s, errors {tab.error}")
    return {"phi": tab.phi.tolist(), "error": tab.error}


def wall_profiles(log=print) -> dict:
    out = {}
    d = _grid(END_D)
    for key, (mid, tid) in WALLS.items():
        t0 = time.process_time()
        tb = kit.TUBES[tid]
        mg = kit.magnet(mid)
        kinf = ind.wall_drag(mg, tb["r_in"], tb["r_out"], 1.0)
        f = [ind.wall_drag(mg, tb["r_in"], tb["r_out"], 1.0, z_lo=0.0, z_m=float(x)) / kinf for x in d]
        out[key] = {"k_inf": kinf, "f": f}
        log(f"wall {key}: {time.process_time() - t0:.1f} s, K∞/σ {kinf:.6g}")
    return out


def gen_tables(log=print) -> dict:
    out = {}
    for cid in kit.GEN_COILS:
        tab = kit.gen_table(cid)
        out[cid] = {"psi": tab.psi.tolist(), "error": tab.error}
        log(f"generator {cid}: Ψ(0) {tab.psi[0]:.6g} Wb, errors {tab.error}")
    return out


def _lit(x, digits=13):
    if isinstance(x, float):
        return float(f"{x:.{digits}g}")
    if isinstance(x, list):
        return [_lit(v, digits) for v in x]
    if isinstance(x, dict):
        return {k: _lit(v, digits) for k, v in x.items()}
    return x


def write(path: str, data: dict):
    head = ('# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>\n'
            '# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0\n'
            '"""S31\'s engine tables, written by ``engine/tables.py`` (do not edit; recomputed in part by the tests).'
            '"""\n# fmt: off\n')
    body = "TABLES = " + json.dumps(_lit(data), separators=(",", ":")) + "\n"
    with open(path, "w", encoding="utf-8") as f:
        f.write(head + body)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Make S31's engine tables (coils, Lenz's ring, the tubes' ends, the "
                                             "generator) and write them as a Python module.")
    ap.add_argument("--out", required=True, help="the module to write (engine/table_data.py)")
    a = ap.parse_args(argv)
    data = {"grids": {"z": Z_GRID, "ring_alpha": RING_ALPHA, "ring_y": RING_Y, "end_d": END_D},
            "Br": kit.BR, "arm": kit.ARM, "gen_centre": kit.GEN_CENTRE,
            "coils": coil_tables(), "ring": ring_table(), "walls": wall_profiles(), "generator": gen_tables()}
    write(a.out, data)


if __name__ == "__main__":
    main()
