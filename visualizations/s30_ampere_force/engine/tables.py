# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S30's solved fields (step E-MAP of the design): the yokes with permanent magnets by ``core.em.magnetostatics``, made
once offline and kept in ``table_data.py``, only where the benches need them.

Frame of every map: x across the gap from one magnet to the other (the field in the middle points along +x), y along
the wire or the shaft, z up out of the yoke; the origin in the middle of the gap, at the magnets' mid-height. A quarter
is solved: B crosses x = 0 at right angles (``"normal"``) and lies in y = 0 (``"tangential"``).

* **The Westminster yoke** (``kit.YOKE``), one or two magnets a side, 40 or 25 mm along the wire (``kit.YOKES``):
  the strip the wire lies in and bows into (``wire``: x to 3.5 mm, y past the clamps at 100 mm, z −9 … +15 mm), the square a short loop
  turns in (``loop``: x, y to 11.8 mm), and field lines of the section y = 0. For the yokes with one magnet a side also
  the box that the motor's coil sweeps (``coil``). Every iron face and every magnet's face is a grid plane; the box of a
  table lies in air, half a cell or more from both (``FieldMap.from_solution`` takes the cells' centres inside it).
* **3B's magnet 1002660** with pole pieces 50 and 20 mm wide along the wire: ∫B_x dy and ∫B_z dy over the 100 mm wire of the
  swing 1002661 at its places along the arc, and ∫B_y dx along a strand; at B_r = 1 T (µ_r constant, so B ∝ B_r). The
  magnets are round (``Cylinder``); the pole pieces' edges are refined.

``--h`` sets the cells between the parts (1 mm), ``--edge`` those at the edges of the pole pieces (0.5 mm), ``--growth`` how fast
they grow outside (1.12). ``--check`` solves everything once more on another grid and prints the largest and the r.m.s. difference
of each table over the middle's field (nothing is written). ``--fine`` solves on another grid and writes what the benches take from it
(``numbers``): ``table_fine.py``, 0.8 mm and 0.4 mm at the edges, growth 1.10, which the tests hold the stored tables against.

Run (Docker, CPU, 4 GB): ``python3 -m s30_ampere_force.engine.tables --out
visualizations/s30_ampere_force/engine/table_data.py``."""

from __future__ import annotations

import argparse
import base64
import json
import math
import time
import zlib

import numpy as np
from scipy.interpolate import RegularGridInterpolator

from lfphys.core.em import magnetostatics as ms
from lfphys.core.em.magnetic_field import FieldMap

from . import kit

SYM = {"x": "normal", "y": "tangential"}
H, H_EDGE, GROWTH, BOX = 1.0e-3, 0.5e-3, 1.12, 0.5
#: the boxes of the tables, m: (lo, hi) for x, y, z
WIRE_BOX = ((0.0, 0.0, -0.009), (0.0035, 0.1120, 0.015))
LOOP_BOX = ((0.0, 0.0, -0.002), (0.0118, 0.0118, 0.002))
COIL_BOX = ((0.0, 0.0, -0.0155), (0.0155, 0.0225, 0.0155))
#: the swing's angles in the table, rad (its wire goes out to 60 mm at 0.305)
SWING_PHI = np.linspace(-0.31, 0.31, 63)


def _planes(*x):
    """The planes x as a sorted list, each once: two that differ by a rounding would leave a cell of no thickness."""
    return sorted(set(round(v, 9) + 0.0 for v in x))


def _half(planes, h, hi, growth, refine=()):
    """An axis from the symmetry plane 0 to ``hi``."""
    r = [((s * a, s * b) if s > 0 else (-b, -a), k) for (a, b), k in refine for s in (1, -1)]
    x = ms.axis(_planes(*[s * p for p in (0.0, *planes) for s in (-1, 1)]), h, -hi, hi, growth, refine=r)
    x = x[x > -1e-12]
    x[0] = 0.0
    return x


def yoke(yid: str, h=H, growth=GROWTH, box=BOX, Br=None, mu_r=None):
    """The solved quarter of the Westminster yoke ``kit.YOKES[yid]``."""
    n, along = kit.YOKES[yid]
    W, t, height, depth = (kit.YOKE[k] for k in ("inner", "wall", "height", "depth"))
    thick, up = n * kit.MAGNADUR["thick"], kit.MAGNADUR["a"] + kit.MAGNADUR["b"] - along
    zt = up / 2                                          # the walls end with the magnets' upper edge
    zb = zt - height
    g = ms.Grid(_half([W / 2 - thick, W / 2, W / 2 + t], h, box, growth), _half([along / 2, depth / 2], h, box, growth),
                ms.axis(_planes(zb, zb + t, -up / 2, 0.0, zt), h, zb - box, zt + box, growth))
    steel = ms.Linear(mu_r or kit.MU_R)
    iron = [(ms.Box(W / 2, W / 2 + t, -1, depth / 2, zb, zt), steel),
            (ms.Box(-1, W / 2 + t, -1, depth / 2, zb, zb + t), steel)]
    m = ms.PermanentMagnet(ms.Box(W / 2 - thick, W / 2, -along / 2, along / 2, -up / 2, up / 2), 0, Br or kit.BR)
    return ms.Magnetostatics(g, iron=iron, magnets=[m], boundary={"y-": "neumann"}, symmetry=4.0).solve([])


def swing_magnet(along: float, h=H, h_edge=H_EDGE, growth=GROWTH, box=BOX, Br=1.0, mu_r=None):
    """The solved quarter of 3B's 1002660, its pole pieces ``along`` (m) wide along the wire."""
    k = kit.MAGNET_3B
    bz = k["pole"][0] + k["pole"][1] - along
    g2 = k["gap"] / 2
    p, q = g2 + k["pole_thick"], g2 + k["pole_thick"] + k["ndfeb_l"]
    r, arm0, arm1 = k["ndfeb_d"] / 2, k["inner"] / 2, k["inner"] / 2 + k["iron"]
    base0, base1, w2 = -k["base"], -k["base"] - k["iron"], k["wide"] / 2
    e = h_edge
    X = _half([g2, p, q, arm0, arm1], 2.5 * h, box, growth, [((0.0, q), h), ((g2, g2), e)])
    Y = _half([r, along / 2, w2], 2.5 * h, box, growth, [((0.0, max(r, along / 2)), h), ((along / 2, along / 2), e)])
    Z = ms.axis(_planes(base1, base0, -bz / 2, -r, 0.0, r, bz / 2, w2), 2.5 * h, base1 - box, w2 + box, growth,
                refine=[((-max(r, bz / 2), max(r, bz / 2)), h), ((-bz / 2, -bz / 2), e), ((bz / 2, bz / 2), e),
                        ((-0.055, 0.055), 1.5 * h)])
    st = ms.Linear(mu_r or kit.MU_R)
    iron = [(ms.Box(g2, p, -1, along / 2, -bz / 2, bz / 2), st), (ms.Box(q, arm1, -1, r, -r, r), st),
            (ms.Box(arm0, arm1, -1, w2, base1, w2), st), (ms.Box(-1, arm1, -1, w2, base1, base0), st)]
    m = ms.PermanentMagnet(ms.Cylinder(0, (0.0, 0.0), r, (p, q)), 0, Br)
    return ms.Magnetostatics(ms.Grid(X, Y, Z), iron=iron, magnets=[m], boundary={"y-": "neumann"}, symmetry=4.0).solve([])


def swing_table(sol) -> dict:
    """Over the wire |y| < 50 mm at the angle φ of the strands: ∫B_x dy, ∫B_z dy (T·m); and along one strand (y = 50 mm, from the
    wire to 0.15 m up it) ∫B_y (s − u)/s du, the part the two strands' currents add to the wire's moment."""
    s, L = kit.SWING["s"], kit.SWING["width"]
    y, w = np.polynomial.legendre.leggauss(64)
    y, w = L / 4 * (y + 1), L / 4 * w                    # the half 0 … L/2
    u, wu = np.polynomial.legendre.leggauss(64)
    u, wu = 0.075 * (u + 1), 0.075 * wu
    out = {"x": [], "z": [], "strand": []}
    for f in SWING_PHI:
        x, z = s * (1 - math.cos(f)), s * math.sin(f)    # x up (across the gap), z out of the gap
        B = sol.B_at(np.stack([0 * y + x, y, 0 * y + z], -1), mirror=("x-", "y-"))
        out["x"].append(2 * float(w @ B[:, 0]))
        out["z"].append(2 * float(w @ B[:, 2]))
        P = np.stack([x + u * math.cos(f), 0 * u + L / 2, z - u * math.sin(f)], -1)
        out["strand"].append(float((wu * (1 - u / s)) @ sol.B_at(P, mirror=("x-", "y-"))[:, 1]))
    return out


# ----------------------------------------------------------------------------------------------------------------------
# field lines of the section y = 0 (B lies in it)
# ----------------------------------------------------------------------------------------------------------------------

def _simplify(P, tol):
    """Douglas and Peucker's polyline within ``tol`` of the points P (n, 2)."""
    keep = np.zeros(len(P), bool)
    keep[[0, -1]] = True
    todo = [(0, len(P) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2:
            continue
        d, q = P[b] - P[a], P[a + 1:b] - P[a]
        n = np.hypot(*d)
        e = np.hypot(q[:, 0], q[:, 1]) if n < 1e-12 else np.abs(d[0] * q[:, 1] - d[1] * q[:, 0]) / n
        i = int(np.argmax(e))
        if e[i] > tol:
            keep[a + 1 + i] = True
            todo += [(a, a + 1 + i), (a + 1 + i, b)]
    return P[keep]


def section_lines(sol, seeds, view, step=2.5e-4, tol=5e-5) -> list:
    """The lines of B in y = 0 through the places (0, z), z in ``seeds``: from the plane x = 0 along B (or against it)
    until they are back on it or leave ``view`` = (x_max, z_lo, z_hi). The other half is the mirror image: a line is
    given for x ≥ 0 only, as [[x, z], …] in mm. It ends early where it would run back and forth across an iron edge, and
    after one whole turn round a magnet's edge (in this section a line that closes round it winds slowly in or out). By
    midpoint steps in the bilinear B of the cells next to y = 0."""
    g = sol.grid
    B = sol.cell_B()[:, 0, :, :][..., [0, 2]]
    xc = np.concatenate([[-g.xc[0]], g.xc])
    f = RegularGridInterpolator((xc, g.zc), np.concatenate([B[:1] * [1.0, -1.0], B]))

    def unit(p, sg):
        b = f(p[None])[0]
        return sg * b / np.hypot(*b)

    out = []
    for z0 in seeds:
        p = np.array([0.0, z0])
        sg = 1.0 if f(p[None])[0, 0] > 0 else -1.0       # into x > 0, whichever way B points
        X, turned = [p], 0.0
        for _ in range(8000):
            q = p + step * unit(p + 0.5 * step * unit(p, sg), sg)
            if q[0] <= 0.0:
                q = p + (q - p) * p[0] / (p[0] - q[0])
                X.append(q)
                break
            if len(X) > 1:
                a, b = p - X[-2], q - p
                if a @ b < 0:                                # at an iron edge the cells' B turns back on itself
                    break
                turned += math.atan2(a[0] * b[1] - a[1] * b[0], a @ b)
                if abs(turned) > 2 * math.pi:                # round a magnet's edge: from here on it would wind over itself
                    break
            X.append(q)
            p = q
            if q[0] > view[0] or not view[1] < q[1] < view[2]:
                break
        out.append(np.round(1e3 * _simplify(np.array(X), tol), 2).tolist())
    return out


def flux_seeds(sol, lo, hi, n) -> np.ndarray:
    """n places (0, z) between ``lo`` and ``hi`` with equal ∫|B_x| dz between them, half a share from the ends."""
    z = np.linspace(lo, hi, 2001)
    b = np.abs(sol.B_at(np.stack([0 * z, 0 * z, z], -1), mirror=("x-", "y-"))[:, 0])
    c = np.concatenate([[0.0], np.cumsum(0.5 * (b[1:] + b[:-1]) * np.diff(z))])
    return np.interp((np.arange(n) + 0.5) / n * c[-1], c, z)


# ----------------------------------------------------------------------------------------------------------------------
# packing
# ----------------------------------------------------------------------------------------------------------------------

def pack(a) -> dict:
    """An array as 16-bit integers of 1/32767 of its largest value, deflated, in base64."""
    a = np.asarray(a, float)
    top = float(np.max(np.abs(a)))
    q = np.round(a / top * 32767).astype("<i2")
    return {"shape": list(a.shape), "top": top, "data": base64.b64encode(zlib.compress(q.tobytes(), 9)).decode()}


def unpack(d) -> np.ndarray:
    q = np.frombuffer(zlib.decompress(base64.b64decode(d["data"])), "<i2")
    return q.reshape(d["shape"]).astype(float) * (d["top"] / 32767)


def pack_map(m: FieldMap) -> dict:
    return {"axes": [[float(f"{v:.9g}") for v in a] for a in m.axes], "table": pack(m.table)}


def make(h=H, growth=GROWTH, box=BOX, log=print, lines=True, h_edge=H_EDGE) -> dict:
    out = {"grid": {"h": h, "h_edge": h_edge, "growth": growth, "box": box}, "yokes": {}, "swing": {}}
    for yid, (n, along) in kit.YOKES.items():
        t0 = time.process_time()
        s = yoke(yid, h, growth, box)
        d = {"wire": pack_map(FieldMap.from_solution(s, *WIRE_BOX, SYM)),
             "loop": pack_map(FieldMap.from_solution(s, *LOOP_BOX, SYM))}
        if n == 1:
            d["coil"] = pack_map(FieldMap.from_solution(s, *COIL_BOX, SYM))
        if lines:
            zt = (kit.MAGNADUR["a"] + kit.MAGNADUR["b"] - along) / 2
            zb = zt - kit.YOKE["height"] + kit.YOKE["wall"]
            d["lines"] = section_lines(s, flux_seeds(s, zb + 0.004, zt + 0.045, 14), (0.06, zb - 0.02, zt + 0.045))
        B0 = float(s.B_at([[0.0, 0.0, 0.0]], mirror=("x-", "y-"))[0, 0])
        iron = float(np.max(np.linalg.norm(s.cell_B()[s.grid.xc > kit.YOKE["inner"] / 2][:2], axis=-1)))
        d["B0"], d["iron_B"] = B0, iron
        out["yokes"][yid] = d
        log(f"yoke {yid}: {s.grid.n_nodes} nodes, {time.process_time() - t0:.0f} s CPU, B0 {1e3 * B0:.3f} mT, in the walls up to "
            f"{iron:.2f} T", flush=True)
    for along in kit.POLES:
        t0 = time.process_time()
        s = swing_magnet(along, h, h_edge, growth, box)
        d = {k: pack(v) for k, v in swing_table(s).items()}
        d["B0"] = float(s.B_at([[0.0, 0.0, 0.0]], mirror=("x-", "y-"))[0, 0])
        if lines:
            d["lines"] = section_lines(s, flux_seeds(s, -0.09, 0.06, 14), (0.075, -0.12, 0.06))
        out["swing"][f"{1e3 * along:.0f}"] = d
        log(f"swing {1e3 * along:.0f} mm: {s.grid.n_nodes} nodes, {time.process_time() - t0:.0f} s CPU, B0 {1e3 * d['B0']:.2f} mT at 1 T, "
            f"∫B dy {1e3 * unpack(d['x'])[len(SWING_PHI) // 2]:.4f} mT·m, magnet scale {s.prob.magnet_scale[0]:.4f}", flush=True)
    out["swing_phi"] = [float(f"{v:.6g}") for v in SWING_PHI]
    return out


def compare(a: dict, b: dict, log=print):
    """The largest and the r.m.s. difference of b's tables from a's at a's nodes, over the field in the middle."""
    for yid in a["yokes"]:
        for name in ("wire", "loop", "coil"):
            if name not in a["yokes"][yid]:
                continue
            A, B = (FieldMap(d["axes"], unpack(d["table"]), SYM) for d in (a["yokes"][yid][name], b["yokes"][yid][name]))
            P = np.stack(np.meshgrid(*[np.linspace(x[0] if i > 1 else 0.0, x[-1], 25) for i, x in
                                       enumerate([np.clip(p, q[0], q[-1]) for p, q in zip(A.axes, B.axes)])], indexing="ij"), -1).reshape(-1, 3)
            e = np.linalg.norm(A.B(P) - B.B(P), axis=1) / a["yokes"][yid]["B0"]
            log(f"yoke {yid} {name}: largest {100 * e.max():.3f} %, r.m.s. {100 * math.sqrt(np.mean(e * e)):.3f} %")
    for w in a["swing"]:
        A, B = (unpack(d["swing"][w]["x"]) for d in (a, b))
        log(f"swing {w} mm, ∫B_x dy: middle {100 * (B[31] / A[31] - 1):+.3f} %, largest {100 * np.max(np.abs(A - B)) / A.max():.3f} % of the middle")


def numbers(t: dict) -> dict:
    """What the benches take from the tables ``t``, by the benches' own integrals: for each yoke B in the middle (mT, from the map),
    ∫B dl along the wire 0, 5 and 10 mm above the middle (mT·m), the loops' sides at 90, 60 and 30°; with the coil's box the coil's
    peak torque and its mean with the commutator (mN·m at 1 A); for each pole piece the force per ampere on the swing's wire at 0, 0.06
    and 0.12 rad (mN/A at 1 T)."""
    from lfphys.theories.approx import dc_motor as DM

    from . import force as F
    from . import motor as C
    r = lambda x: float(f"{1e3 * x:.6g}")  # noqa: E731
    out = {"yokes": {}, "swing": {}}
    for yid, d in t["yokes"].items():
        w, q = kit.field_map(d["wire"]), kit.field_map(d["loop"])
        n = {"B0": r(w.B([[0.0, 0.0, 0.0]])[0, 0]), "wire": [r(F.down(F.wire_path(z), w)) for z in (0.0, 5.0, 10.0)],
             **{f"loop{s}": [r(F.down(F.loop_path(s, a), q)) for a in (90.0, 60.0, 30.0)] for s in F.LOOPS}}
        if "coil" in d:
            ct = DM.CoilTorque.of(C.COIL, kit.field_map(d["coil"]).B, n=180)
            n["coil"] = [r(ct.peak()), r(DM.mean_torque(ct, 1.0, C.commutator("commutator")))]
        out["yokes"][yid] = n
    for w in t["swing"]:
        f = kit.swing_spline(t, int(w))
        out["swing"][w] = [r(float(f(x))) for x in (0.0, 0.06, 0.12)]
    return out


HEAD = ('# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>\n'
        '# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0\n')


def write(path: str, data: dict):
    head = HEAD + '"""S30\'s solved fields, written by ``engine/tables.py`` (do not edit; recomputed in part by the tests)."""\n# fmt: off\n'
    with open(path, "w", encoding="utf-8") as f:
        f.write(head + "TABLES = " + json.dumps(data, separators=(",", ":")) + "\n")


def write_fine(path: str, data: dict):
    head = HEAD + ('"""What S30\'s benches take from their fields, solved once more on a finer grid: written by ``engine/tables.py --fine`` (do not\n'
                   'edit). The tests hold the stored tables against it; two grids of one solver show their difference, not a bound on the error."""\n')
    with open(path, "w", encoding="utf-8") as f:
        f.write(head + "FINE = {\n    " + f'"grid": {json.dumps(data["grid"])},\n' + "".join(
            f'    "{k}": {{\n' + "".join(f"        {json.dumps(a)}: {json.dumps(b)},\n" for a, b in data[k].items()) + "    },\n"
            for k in ("yokes", "swing")) + "}\n")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Solve the fields of S30's benches (the Westminster yoke with Magnadur magnets, 3B's magnet "
                                             "1002660) and write the parts the benches use as a Python module.")
    ap.add_argument("--out", help="the module to write (engine/table_data.py)")
    ap.add_argument("--h", type=float, default=H, help="the cells between the parts, m")
    ap.add_argument("--edge", type=float, default=H_EDGE, help="the cells at the edges of the pole pieces, m")
    ap.add_argument("--growth", type=float, default=GROWTH, help="the growth of the cells outside")
    ap.add_argument("--fine", help="solve on this grid (0.8 mm, --edge 0.4 mm and --growth 1.10 for engine/table_fine.py) and write only what "
                                   "the benches take from it")
    ap.add_argument("--check", action="store_true", help="solve on this grid and compare with the stored tables; write nothing")
    a = ap.parse_args(argv)
    if a.check:
        from .table_data import TABLES
        compare(TABLES, make(a.h, a.growth, lines=False, h_edge=a.edge))
        return
    if a.fine:
        t = make(a.h, a.growth, lines=False, h_edge=a.edge)
        write_fine(a.fine, {"grid": t["grid"], **numbers(t)})
        return
    if not a.out:
        ap.error("--out, --fine or --check")
    write(a.out, make(a.h, a.growth, h_edge=a.edge))


if __name__ == "__main__":
    main()
