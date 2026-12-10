# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""EX4 step E-K (review R-E4a K2): the energy-based model fitted to LD's loop on other grids, beside the adopted fit.

``iron_core.fit_cells`` on ``LD_LOOP`` with
- the free grid alone (no Rayleigh region, as before review K1) and its κ grid ending at 595 (adopted then), 800 and
  965 A/m, a up to 1280 and 5120 A/m: the fit gets better as the grid reaches the tips, but by a cell that moves only in
  the last few A/m before them with a saturation polarisation far above any lamination steel (ΣJ_s 4.5 T at κ ≤ 965);
- finer grids (κ every 2.5 A/m; a by factors √2; a from 5 A/m) and one shared a (the paper's choice);
- the adopted fit: κ ≤ 595 A/m with the Rayleigh region below 50 A/m (``RAYLEIGH``).
For each: the weighted rms (1 = the digitisation's resolution), B and H residuals per branch, the number of cells, ΣJ_s,
coercivity, remanence, loop area, µr at 120 A/m, the largest cells. Usage (Docker, the engine on PYTHONPATH):
python ek_fit_grids.py > ek_fit_grids.txt (a few minutes)."""
import argparse

import numpy as np

from lfphys.theories.models import iron_core as ic


def h_residuals(m, H_m):
    out = {}
    for name in ("descending", "ascending", "initial"):
        pts = np.asarray(ic.LD_LOOP[name])
        sel = np.abs(pts[:, 1]) <= H_m
        Hg = np.linspace(-H_m, H_m, 40001) if name != "initial" else np.linspace(0, H_m, 20001)
        Bg = m.branch(name, Hg, H_m)
        dH = np.interp(pts[sel, 0], Bg, Hg) - pts[sel, 1]
        out[name] = (round(float(np.sqrt(np.mean(dH ** 2))), 2), round(float(np.max(np.abs(dH))), 2))
    return out


def report(label, r):
    m = r["model"]
    ch = ic.loop_characteristics(m, r["H_m"])
    big = [(float(k), float(a), round(float(j), 3)) for k, a, j in zip(m.kappa, m.a, m.Js) if j > 0.05]
    print(f"{label}: weighted rms {r['residual_n']:.3f}; B rms/max (T) "
          + ", ".join(f"{k} {v[0]:.4f}/{v[1]:.4f}" for k, v in r["residual_B"].items()))
    print(f"   H rms/max (A/m) {h_residuals(m, r['H_m'])}; cells {m.K}, ΣJ_s {m.J_sat:.3f} T")
    print(f"   Hc {ch['Hc_asc']:.2f} A/m, Br {ch['Br_desc']:.4f} T, area {ch['area']:.1f} J/m³, µr(120 A/m) "
          f"{ch['mu_120']:.0f}, anhysteretic B(10 kA/m) {float(m.anhysteretic(np.array(1e4))):.3f} T; cells with J_s "
          f"> 0.05 T (κ, a, J_s): {big}", flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.parse_args()
    print("== the free grid alone (no Rayleigh region): the κ grid's end and the a grid")
    for kmax in (600, 800, 965):
        for amax in (1280, 5120):
            r = ic.fit_cells(kappa_grid=tuple(5.0 * k for k in range(int(kmax / 5))),
                             a_grid=tuple(10.0 * 2 ** k for k in range(int(np.log2(amax / 10)) + 1)), rayleigh=None)
            report(f"κ ≤ {kmax - 5} A/m, a ≤ {amax} A/m", r)
    print("\n== the free grid alone, finer grids")
    report("κ every 2.5 A/m", ic.fit_cells(kappa_grid=tuple(2.5 * k for k in range(240)), rayleigh=None))
    report("a by factors √2", ic.fit_cells(a_grid=tuple(10 * 2 ** (k / 2) for k in range(15)), rayleigh=None))
    report("a from 5 A/m", ic.fit_cells(a_grid=tuple(5.0 * 2 ** k for k in range(9)), rayleigh=None))
    best = None
    for a in np.geomspace(20, 400, 40):
        r = ic.fit_cells(a_grid=(float(a),), rayleigh=None)
        if best is None or r["residual_n"] < best[1]["residual_n"]:
            best = (float(a), r)
    report(f"one shared a = {best[0]:.1f} A/m (the best of 40 from 20 to 400 A/m)", best[1])
    print("\n== adopted: κ ≤ 595 A/m, a 10 … 1280 A/m, the Rayleigh region below 50 A/m (RAYLEIGH)")
    r = ic.fit_cells()
    report("adopted", r)
    print(f"   the Rayleigh region's block(s): {r['rayleigh_J']} (a: ΣJ_s in T)")
