# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The 3-D field's numbers for S46's bench, tabulated offline (EX4 design §2.1, «the leakage flux»; review R-E4b's
«W46 must» items 2–4, 6; never computed at run time).

The world takes from the 3-D nonlinear magnetostatics (``lfphys.core.em.magnetostatics``, LD's U-core and coils by
``lfphys.theories.models.iron_core.ld_field_problem`` with the windings' stated assumptions ``LD_WINDING``) only what
the 1-D core model cannot give and what does not depend on the iron's permeability (review R-E4b L1, L2, L7):

* **yoke on**: the two windings' leakage inductances L_σ1, L_σ2 of each primary–secondary pair (``leakage`` of the
  secant matrix at N₁I₁ = 50 A on the primary, the secondary open), the magnetising branch staying the 1-D model's;
* **yoke removed**: the open core's secant inductance matrix (L11, L22, M) of each pair and the single coils' secant
  inductance, at N·I = 20 A (the open core is nearly linear: E-B measured +0.6 % up to 1.25 A in 562 15); and the
  classical eddy currents of the laminations in that field, as the quadratic form G_ij = (σd²/12)∫ b_i·b_j dV over the
  iron (b_i the flux density per ampere of winding i; σ, d the laminations' assumed resistivity and thickness,
  ``iron_core.LAMINATION``), split into the laminations' plane (x, y: the classical formula's case) and the normal
  component (z: its eddy currents circle in the lamination's plane, outside the thin-lamination formula; shown, not
  used); for a single coil the parallel resistance R_p = L²/G that dissipates (σd²/12)∫(dB/dt)² dV, and the volume
  distribution of |H| per ampere over the iron (for the hysteresis loss the circuit leaves out, computed afterwards).

Each value at three grids (cells of 5, 3.33 and 2.5 mm at the parts, growing by 1.3 to the box 60 cm beyond them),
its first-order limit by one rule for every entry (the least-squares line v = a + b·h through the three: the iron's
staircase is first order; review R-S4b T1: finer grids down to 1.25 mm for two pairs put the many-grid limit well
inside the three-grid one's uncertainty, while the three-grid observed orders, 0.07 to 1.97, came from the staircase's
scatter of about 0.05 %), its step from the finest grid taken as the uncertainty, and the graded far grid's floor: one
more solve at 2.5 mm with the growth 1.15, its difference from the growth-1.3 value (review R-E4b N1, «W46 must»
item 6).

Run (Docker, CPU, as the repository's README says; about 2 h of four cores): ``python3 -m
s46_oscillating_circuit.engine.ms_tables --out table.jsonl --jobs 4``; ``summarise`` turns the lines into the
``TABLE`` literal of ``ms_table_data.py`` (``--summarise table.jsonl --module``)."""

from __future__ import annotations

import argparse
import json
import math
import time

import numpy as np

H_GRIDS = (0.005, 0.005 * 2 / 3, 0.0025)   # m: the cells at the parts
GROWTH, GROWTH_FLOOR = 1.3, 1.15
NI_ON = 50.0        # A-turns on the primary for the leakage (yoke on; E-B: within ±3 % from 20 to 250 A-turns)
NI_OFF = 20.0       # A-turns for the open core (yoke removed)
PRIMARIES = ("562_18", "562_13", "562_14")
SECONDARIES = ("562_18", "562_13", "562_14", "562_15")
SINGLES = ("562_14", "562_15")
H_BINS = np.geomspace(1e-3, 1e4, 141)   # A/m per ampere: the bins of |h| over the iron (volume per bin)
#: LD's 562 13 used between its terminals A and M («Centre taps», the shop page): 125 of its 250 turns. Which half of
#: the winding they are is not printed; the coil is wound layer on layer from its former (``iron_core.LD_WINDING``), so
#: the first 125 turns are the inner half of its layers: the same bore and span, half the thickness ("inner", the
#: assumption the «Power line» screen takes); "outer" is the other half (a sensitivity). Review R-S4c P3, step W46b.
TAPS = {"562_13_AM": ("562_13", 125, "inner"), "562_13_ME": ("562_13", 125, "outer")}
TAP_PAIRS = (("562_13_AM", "562_15"), ("562_13_ME", "562_15"))


def turns_of(coil: str) -> int:
    from lfphys.theories.models.iron_core import LD_COILS
    return TAPS[coil][1] if coil in TAPS else LD_COILS[coil]["turns"]


def winding(coil: str, leg: str) -> dict:
    """``iron_core.ld_winding`` of a whole coil, or of a tap (``TAPS``): the inner or outer half of 562 13's layers."""
    from lfphys.theories.models.iron_core import ld_winding
    if coil not in TAPS:
        return ld_winding(coil, leg)
    base, n, half = TAPS[coil]
    w = dict(ld_winding(base, leg))
    t = w["t"] / 2.0
    if half == "outer":
        w["p"] = w["p"] + t
    w.update(t=t, turns=n, name=coil, R_geometry=None)
    return w


def _problem(windings, h, yoke, growth):
    from lfphys.theories.models.iron_core import ld_field_problem
    ws = [winding(c, leg) for c, leg in windings]
    return ld_field_problem(ws, h=h, yoke=yoke, growth=growth)


def _iron_fields(prob, sol, I):
    """Per iron octant: b = B/I (T/A) and |h| = |H|/I (A/m per A), and the octants' volumes (m³, ×symmetry)."""
    iron = prob.mat > 0
    B = sol.octant_B()[iron] / I
    Hv = prob._octant_H(sol.h, np.flatnonzero(iron)) / I
    V = prob._V8[iron] * prob.symmetry
    return B, np.sqrt(np.sum(Hv * Hv, axis=1)), V


def case(kind: str, coils: tuple, h: float, growth: float) -> dict:
    """One solve (or two, for the open core's eddy form): kind "on" (a pair, yoke on), "off" (a pair, yoke removed),
    "single" (one coil, yoke removed)."""
    from lfphys.core.em import magnetostatics as ms
    from lfphys.theories.models.iron_core import LAMINATION, LD_COILS
    t0 = time.process_time()
    w0 = time.perf_counter()
    N = [turns_of(c) for c in coils]
    legs = ("left", "right")[:len(coils)]
    prob = _problem(list(zip(coils, legs)), h, kind == "on", growth)
    out = {"kind": kind, "coils": list(coils), "h": h, "growth": growth, "nodes": int(prob.grid.n_nodes)}
    if kind == "on":
        I1 = NI_ON / N[0]
        s = prob.solve([I1, 0.0])
        L, asym = s.inductance("secant")
        lk = ms.leakage(L, tuple(N))
        out.update(NI=NI_ON, L=L.tolist(), asym=asym, Ls1=lk["Ls1"], Ls2=lk["Ls2"], Lm1_3d=lk["Lm1"], k_3d=lk["k"],
                   newton=len(s.history))
    else:
        k = 12.0 * LAMINATION["rho"] / LAMINATION["d"] ** 2     # 1/(σd²/12)
        sols, fields = [], []
        for j in range(len(coils)):
            cur = [0.0] * len(coils)
            cur[j] = NI_OFF / N[j]
            s = prob.solve(cur)
            sols.append(s)
            fields.append(_iron_fields(prob, s, cur[j]))
        L, asym = sols[0].inductance("secant")
        n = len(coils)
        Gxy, Gz = np.zeros((n, n)), np.zeros((n, n))
        for a in range(n):
            for b in range(n):
                Ba, Bb, V = fields[a][0], fields[b][0], fields[a][2]
                Gxy[a, b] = float(np.sum(V * (Ba[:, 0] * Bb[:, 0] + Ba[:, 1] * Bb[:, 1]))) / k
                Gz[a, b] = float(np.sum(V * Ba[:, 2] * Bb[:, 2])) / k
        out.update(NI=NI_OFF, L=L.tolist(), asym=asym, G_xy=Gxy.tolist(), G_z=Gz.tolist(),
                   newton=[len(s.history) for s in sols])
        if kind == "single":
            hm, V = fields[0][1], fields[0][2]
            hist, _ = np.histogram(hm, bins=H_BINS, weights=V)
            out.update(h_bins=H_BINS.tolist(), h_volume=hist.tolist(), h_max=float(hm.max()),
                       V_iron=float(V.sum()), R_p=float(L[0][0] ** 2 / Gxy[0][0]))
        else:
            out.update(leak=ms.leakage(L, tuple(N)))
    out.update(cpu=time.process_time() - t0, wall=time.perf_counter() - w0)
    return out


def jobs(taps: bool = False):
    if taps:      # the «Power line» screen's tapped pairs, yoke on (step W46b)
        return [("on", pq, h, g) for g, hs in ((GROWTH, H_GRIDS), (GROWTH_FLOOR, H_GRIDS[-1:])) for h in hs
                for pq in TAP_PAIRS]
    js = []
    for g, hs in ((GROWTH, H_GRIDS), (GROWTH_FLOOR, H_GRIDS[-1:])):
        for h in hs:
            for c in SINGLES:
                js.append(("single", (c,), h, g))
            for p in PRIMARIES:
                for s in SECONDARIES:
                    js.append(("on", (p, s), h, g))
                    js.append(("off", (p, s), h, g))
    return js


def _run(j):
    try:
        return case(*j)
    except Exception as exc:  # noqa: BLE001 - a failed case is recorded, the others go on
        return {"kind": j[0], "coils": list(j[1]), "h": j[2], "growth": j[3], "error": repr(exc)}


def observed_order(h, v) -> float:
    """The order p of v = a + b·h^p through three values at h₀ > h₁ > h₂ (the grids' ratios differ: 1.5 and 4/3), or
    nan where none exists (successive differences not of one sign, or falling too slowly for any p > 0). Shown beside
    each value, not used: on these staircase grids the three-grid order is dominated by the staircase's scatter (review
    R-S4b T1; ``reviews/archive/2026-12-09_internal_EX4-S46/response_checks/t1_finer_grid*.txt``)."""
    from scipy.optimize import brentq
    h, v = np.asarray(h, float), np.asarray(v, float)
    d1, d2 = v[1] - v[0], v[2] - v[1]
    if not (d1 * d2 > 0 and d2 != 0):
        return float("nan")
    g = lambda q: (h[0] ** q - h[1] ** q) / (h[1] ** q - h[2] ** q) - d1 / d2  # noqa: E731
    try:
        return float(brentq(g, 0.02, 8.0, xtol=1e-14))
    except ValueError:
        return float("nan")


def first_order(h, v):
    """The least-squares line v = a + b·h through the grids' values (scalars, or matrices element by element): the
    staircase's first order, one rule for every entry (review R-S4b T1). Returns (a, the largest residual)."""
    h = np.asarray(h, float)
    V = np.asarray(v, float).reshape(len(h), -1)
    A = np.vstack([np.ones_like(h), h]).T
    coef, *_ = np.linalg.lstsq(A, V, rcond=None)
    res = np.max(np.abs(V - A @ coef), axis=0)
    shape = np.asarray(v[0], float).shape
    return coef[0].reshape(shape), res.reshape(shape)


def table_entry(vals, floor_value=None) -> dict:
    """One quantity of the table from its values on ``H_GRIDS`` (scalars or matrices) and the far grid's value
    (growth 1.15 at the finest h, or None): the first-order limit ``value`` (what the circuit takes), its ``step`` from
    the finest grid, the line's largest residual ``scatter``, the uncertainty ``u`` = |step| (the extrapolation's own
    size, review R-S4b T1), the observed three-grid order (scalars; information) and the far grid's ``floor`` =
    |growth 1.15 − growth 1.3| at the finest grid."""
    a, sc = first_order(H_GRIDS, vals)
    fin = np.asarray(vals[-1], float)
    step = a - fin
    fl = None if floor_value is None else np.abs(np.asarray(floor_value, float) - fin)
    scalar = a.ndim == 0
    cv = (lambda x: float(x)) if scalar else (lambda x: np.asarray(x).tolist())  # noqa: E731
    return {"h": [round(x, 6) for x in H_GRIDS], "values": vals, "value": cv(a), "step": cv(step),
            "scatter": cv(sc), "u": cv(np.abs(step)),
            "order": _finite(observed_order(H_GRIDS, vals)) if scalar else None, "floor": None if fl is None else cv(fl)}


def _finite(x: float):
    return x if math.isfinite(x) else None


def summarise(lines):
    """The table from the solves' JSON lines: per quantity ``table_entry`` (the three grids' values, the first-order
    limit, its step and scatter, the observed order, the far grid's floor)."""
    rows = [json.loads(x) for x in lines if x.strip()]
    rows = [r for r in rows if "error" not in r]
    out = {}

    def pick(kind, coils, growth, h):
        for r in rows:
            if r["kind"] == kind and tuple(r["coils"]) == tuple(coils) and abs(r["growth"] - growth) < 1e-9 \
                    and abs(r["h"] - h) < 1e-9:
                return r
        return None

    def entry(kind, coils, get):
        rs = [pick(kind, coils, GROWTH, h) for h in H_GRIDS]
        fl = pick(kind, coils, GROWTH_FLOOR, H_GRIDS[-1])
        if any(r is None for r in rs):
            return None
        return table_entry([get(r) for r in rs], get(fl) if fl is not None else None)

    for c in SINGLES:
        key = f"single:{c}"
        out[key] = {"L": entry("single", (c,), lambda r: r["L"][0][0]),
                    "G_xy": entry("single", (c,), lambda r: r["G_xy"][0][0]),
                    "G_z": entry("single", (c,), lambda r: r["G_z"][0][0])}
        r = pick("single", (c,), GROWTH, H_GRIDS[-1])
        if r:
            out[key].update(h_bins=r["h_bins"], h_volume=r["h_volume"], V_iron=r["V_iron"], h_max=r["h_max"])
    for p, s in TAP_PAIRS:
        e1, e2 = entry("on", (p, s), lambda r: r["Ls1"]), entry("on", (p, s), lambda r: r["Ls2"])
        if e1 is not None:
            out[f"on:{p}:{s}"] = {"Ls1": e1, "Ls2": e2}
    for p in PRIMARIES:
        for s in SECONDARIES:
            if entry("on", (p, s), lambda r: r["Ls1"]) is None:
                continue
            out[f"on:{p}:{s}"] = {"Ls1": entry("on", (p, s), lambda r: r["Ls1"]),
                                  "Ls2": entry("on", (p, s), lambda r: r["Ls2"])}
            e = {q: entry("off", (p, s), (lambda r, q=q: r["L"][q[0]][q[1]]))
                 for q in ((0, 0), (1, 1), (0, 1))}
            out[f"off:{p}:{s}"] = {"L11": e[(0, 0)], "L22": e[(1, 1)], "M": e[(0, 1)],
                                   "G_xy": entry("off", (p, s), lambda r: r["G_xy"]),
                                   "G_z": entry("off", (p, s), lambda r: r["G_z"])}
    return out


def restate(table: dict) -> dict:
    """The table re-derived from a table's own stored values (the three grids' and the far grid's): what ``summarise``
    gives from the solves' lines. Used once to move the table of 2026-12-08 (Richardson with orders clipped to 1…2) to
    the first-order rule (review R-S4b T1); the solves' values are unchanged."""
    out = {}
    for k, e in table.items():
        out[k] = {}
        for q, v in e.items():
            if isinstance(v, dict) and "values" in v:
                fin = np.asarray(v["values"][-1], float)
                fl = v.get("floor")
                if fl is not None and np.asarray(fl).ndim == 0:      # a scalar's floor was stored as |difference|
                    fl = fin + float(fl)
                out[k][q] = table_entry(v["values"], fl)
            else:
                out[k][q] = v
    return out


MODULE_HEAD = '''# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The 3-D field's table for S46's bench, written by ``ms_tables`` (``--summarise … --module`` from the offline run of
2026-12-08: 104 solves, 5.0 CPU-hours; restated by the first-order rule with ``--restate --module`` after review R-S4b
T1, the solves' values unchanged; the A–M tap's pairs ``on:562_13_AM:562_15`` and ``on:562_13_ME:562_15`` added on
2026-12-12 by ``--taps`` and ``--summarise … --merge --module``, 8 solves, 0.31 CPU-hours, step W46b): per quantity the values on the three grids (5, 3.33, 2.5 mm), the first-order limit
``value`` (the least-squares line v = a + b·h; what the circuit takes), its ``step`` from the finest grid and the
uncertainty ``u`` = |step|, the line's largest residual ``scatter``, the observed three-grid order (information) and the
far grid's ``floor`` (|growth 1.15 − growth 1.3| at 2.5 mm). A module, not a data file, so that the atlases' key covers
it (``lfviz.registry.code_hash`` reads the world's ``*.py``)."""

# fmt: off
TABLE = '''


def module_text(table: dict) -> str:
    """The text of ``ms_table_data.py`` for a table."""
    import pprint
    return MODULE_HEAD + pprint.pformat(table, width=120) + "\n# fmt: on\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", help="append one JSON line per solve to this file")
    ap.add_argument("--jobs", type=int, default=1, help="processes (each about 1.5 GB at 2.5 mm)")
    ap.add_argument("--only", default="", help="run only the cases whose kind is in this comma list (on, off, single)")
    ap.add_argument("--taps", action="store_true", help="run the tapped pairs of TAP_PAIRS (yoke on) instead")
    ap.add_argument("--merge", action="store_true",
                    help="with --summarise: merge the summarised entries into ms_table_data.TABLE")
    ap.add_argument("--summarise", help="summarise a JSON-lines file into the table (printed as JSON)")
    ap.add_argument("--restate", action="store_true",
                    help="print ms_table_data.TABLE re-derived by the current rule from its stored values (JSON)")
    ap.add_argument("--module", action="store_true", help="with --summarise or --restate: print ms_table_data.py")
    a = ap.parse_args(argv)
    if a.restate or a.summarise:
        if a.restate:
            from .ms_table_data import TABLE
            table = restate(TABLE)
        else:
            with open(a.summarise, encoding="utf-8") as f:
                table = summarise(f.readlines())
            if a.merge:
                from .ms_table_data import TABLE
                table = {**TABLE, **{k: v for k, v in table.items() if v and all(x is not None for x in v.values())}}
                table = dict(sorted(table.items()))
        print(module_text(table) if a.module else json.dumps(table, indent=1), end="" if a.module else "\n")
        return
    if not a.out:
        ap.error("--out is required to run the solves")
    js = jobs(a.taps)
    if a.only:
        keep = set(a.only.split(","))
        js = [j for j in js if j[0] in keep]
    # the coarse grids first (quick results), the floor's grid last
    js.sort(key=lambda j: (-j[2], j[3] < GROWTH))
    if a.jobs > 1:
        import multiprocessing as mp
        with mp.get_context("spawn").Pool(a.jobs, maxtasksperchild=4) as pool, open(a.out, "a", encoding="utf-8") as f:
            for r in pool.imap_unordered(_run, js):
                f.write(json.dumps(r) + "\n")
                f.flush()
    else:
        with open(a.out, "a", encoding="utf-8") as f:
            for j in js:
                f.write(json.dumps(_run(j)) + "\n")
                f.flush()


if __name__ == "__main__":
    main()
