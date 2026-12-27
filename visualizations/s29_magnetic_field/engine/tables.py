# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S29's engine tables, made once: LD's iron yoke 4 × 4 × 15 cm as a straight bar in a coil (3-D, ``core.em.magnetostatics``;
the world does not wait for a 3-D solution).

* **The bar left in the coil over the magnet** (Lab work part 5): coil 562 14 and the N42 cylinder Ø15 × 30 mm with their centres
  60 mm apart, the bar's end 10, 20 or 30 mm from the magnet's pole, 11 currents of −2.5 … 2.5 A: the magnet's attraction to the
  coil and the bar. The iron's part is a difference of two solutions on one grid, with the bar and without it, so the error of the
  magnet's own field on the grid drops out; it is read twice, by the magnet's pole charges in that difference field and by
  Maxwell's stress over a plane between them. The coil's own part is the closed form I dΨ/dz.
* **The bar in the coil alone** (Explore «Electromagnet», the last choice): B on the axis before the bar's end (10, 20, 50 mm), 11
  currents of 0 … 2.5 A, on two grids, and of the coil without the bar on the same grid.

The iron is LD's curve (``theories.models.iron_core.ld_material``) as a single-valued isotropic law: without its remanence, which in
this open bar is 0.05–0.2 mT at 10 mm (design §6). By symmetry a reversed pole is a reversed current: F(I, S) = F(−I, N).

Run (Docker, CPU; about 15 min of one core): ``python3 -m s29_magnetic_field.engine.tables --out
visualizations/s29_magnetic_field/engine/table_data.py``."""

from __future__ import annotations

import argparse
import json
import time

import numpy as np

from lfphys.core.em import induction as ind
from lfphys.core.em import magnetostatics as ms
from lfphys.theories.models import iron_core as ic

from . import kit

#: the bar's end before the magnet's pole (m); the currents (A) of the two tables
ENDS = (0.010, 0.020, 0.030)
CURRENTS = tuple(round(0.5 * k, 1) for k in range(-5, 6))
RISING = tuple(round(0.25 * k, 2) for k in range(11))
#: the places before the bar's end at which B is read (m)
BEFORE = (0.010, 0.020, 0.050)
HALF = 0.02


def _iron():
    m = ic.ld_material()
    return ms.LangevinCurve(m.kappa, m.a, m.Js)


def _disc(a: float, Br: float):
    """Gauss–Legendre × uniform nodes over a pole's face with the charge σ dS (A·m) at each."""
    x, w = np.polynomial.legendre.leggauss(8)
    r, wr = 0.5 * a * (x + 1.0), 0.5 * a * w
    ph = (np.arange(16) + 0.5) / 16 * 2 * np.pi
    xy = np.stack([np.outer(r, np.cos(ph)).ravel(), np.outer(r, np.sin(ph)).ravel()], -1)
    return xy, np.repeat(wr * r, 16) * 2 * np.pi / 16 * Br / ms.MU0


def over_magnet(end: float, currents=CURRENTS, h: float = 0.003, fine: float = 0.00125, log=print) -> dict:
    """The magnet's attraction (N, > 0 towards the coil) with the bar's end ``end`` before its pole: by the pole charges
    and by the stress. The magnet lies on +z (its pole at 45 mm), the coil's centre at 0; I > 0 attracts it."""
    m, w = kit.CYLINDER, ic.ld_winding("562_14")
    p, t = w["p"], w["t"]
    a, half = m["radius"], 0.5 * m["length"]
    pole = round(kit.CENTRES - half, 6)
    top = round(pole - end, 6)  # exact nodes: no sliver where the bar's end meets the winding's
    face = max(top, 0.035)
    plane = 0.5 * (face + pole)  # the winding and the bar on one side, the magnet on the other
    gx = ms.axis([-p - t, -p, -HALF, -a, 0, a, HALF, p, p + t], h, -0.5, 0.5, refine=[((-a, a), fine)])
    gx = gx[gx >= -1e-12]
    gz = ms.axis(sorted({round(top - 0.15, 6), -0.035, 0.035, top, pole, round(pole + 2 * half, 6)}), h, -0.7, 0.7,
                 refine=[((face, pole), fine), ((pole + 2 * half, pole + 2 * half), fine)])
    grid = ms.Grid(gx, gx, gz)
    src = [ms.Winding(2, (0, 0), (-0.035, 0.035), (p, p), t, w["turns"], shape="wound"),
           ms.Winding(2, (0, 0), (pole, pole + 2 * half), (a, a), 0.0, 1.0, shape="circle")]
    bc = {"x-": "neumann", "y-": "neumann"}
    bar = ms.Box(-HALF, HALF, -HALF, HALF, top - 0.15, top)
    with_bar = ms.Magnetostatics(grid, iron=[(bar, _iron())], sources=src, boundary=bc, symmetry=4.0)
    without = ms.Magnetostatics(grid, iron=[], sources=src, boundary=bc, symmetry=4.0)
    sheet = m["Br"] / ms.MU0 * 2 * half
    xy, q = _disc(a, m["Br"])
    coil = -ind.dlinkage_dz(kit.cylinder(), kit.winding("562_14"), kit.CENTRES)  # N/A, > 0 towards the coil
    faces = [np.column_stack([np.abs(xy), np.full(len(xy), z)]) for z in (pole + 2 * half, pole)]
    charges, stress = [], []
    for I in currents:
        s1, s0 = with_bar.solve([I, sheet]), without.solve([I, sheet])
        f = [np.sum(q * (s1.B_at(P) - s0.B_at(P))[:, 2]) for P in faces]
        charges.append(float(-(f[0] - f[1]) + coil * I))
        stress.append(float(s1.pull(2, plane) - s0.pull(2, plane) + coil * I))
        log(f"  end {1e3 * end:.0f} mm, {I:+.1f} A: {charges[-1]:+.4f} N by the charges, {stress[-1]:+.4f} by the stress")
    return {"end": end, "charges": charges, "stress": stress, "nodes": grid.n_nodes, "coil": coil}


def in_coil(h: float = 0.0033, edge: float = 0.00125, currents=RISING, log=print) -> dict:
    """B (T) on the axis at ``BEFORE`` from the bar's end at each current, with the bar and without it (one grid); the
    bar and coil 562 14 centred on one another."""
    w = ic.ld_winding("562_14")
    p, t = w["p"], w["t"]
    gx = ms.axis([-p - t, -p, -HALF, 0, HALF, p, p + t], h, -0.6, 0.6, refine=[((HALF, HALF), edge)])
    gx = gx[gx >= -1e-12]
    gz = ms.axis([-0.075, -0.035, 0, 0.035, 0.075], h, -0.7, 0.7,
                 refine=[((0.075, 0.075), edge), ((-0.075, -0.075), edge)])
    grid = ms.Grid(gx, gx, gz)
    src = [ms.Winding(2, (0, 0), (-0.035, 0.035), (p, p), t, w["turns"], shape="wound")]
    bc = {"x-": "neumann", "y-": "neumann"}
    P = np.array([[0.0, 0.0, 0.075 + d] for d in BEFORE])
    out = {}
    for name, iron in (("bar", [(ms.Box(-HALF, HALF, -HALF, HALF, -0.075, 0.075), _iron())]), ("air", [])):
        pr = ms.Magnetostatics(grid, iron=iron, sources=src, boundary=bc, symmetry=4.0)
        rows = [[0.0] * len(BEFORE)]
        for I in currents[1:]:
            rows.append([float(b) for b in np.abs(pr.solve([I]).B_at(P)[:, 2])])
            if name == "air":  # linear: one solution
                rows = [[b * i / I for b in rows[-1]] for i in currents]
                break
        out[name] = rows
        log(f"  {name}, h {1e3 * h:.2f} mm: B at 1 A " + " ".join(f"{1e3 * b:.4f}" for b in rows[currents.index(1.0)]) + " mT")
    out["nodes"] = grid.n_nodes
    return out


def _lit(x, digits=10):
    if isinstance(x, float):
        return float(f"{x:.{digits}g}")
    if isinstance(x, (list, tuple)):
        return [_lit(v, digits) for v in x]
    if isinstance(x, dict):
        return {k: _lit(v, digits) for k, v in x.items()}
    return x


def write(path: str, data: dict):
    head = ('# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>\n'
            '# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0\n'
            '"""S29\'s engine tables, written by ``engine/tables.py`` (do not edit; recomputed in part by the tests)."""\n'
            '# fmt: off\n')
    with open(path, "w", encoding="utf-8") as f:
        f.write(head + "TABLES = " + json.dumps(_lit(data), separators=(",", ":")) + "\n")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Make S29's engine tables (the iron bar in the coil: the pull on the magnet, "
                                             "the field before its end) and write them as a Python module.")
    ap.add_argument("--out", required=True, help="the module to write (engine/table_data.py)")
    a = ap.parse_args(argv)
    t0 = time.process_time()
    data = {"currents": CURRENTS, "rising": RISING, "before": BEFORE, "centres": kit.CENTRES,
            "in_coil": in_coil(), "in_coil_coarse": in_coil(h=0.005, edge=0.0025), "over_magnet": []}
    for end in ENDS:
        data["over_magnet"].append(over_magnet(end))
        write(a.out, data)
    print(f"{time.process_time() - t0:.0f} s of CPU")


if __name__ == "__main__":
    main()
