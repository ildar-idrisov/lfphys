# SPDX-License-Identifier: CC0-1.0
"""Check 01: the thirteen SCHOTT glasses of the lens bench against an independent copy of SCHOTT's catalogue
(refractiveindex.info database, CC0, files database/data/specs/schott/optical/<glass>.yml downloaded 2026-12-06,
sha256 in data_rii/SHA256SUMS): the Sellmeier constants, n_d and V_d as the catalogue prints them, and the engine's
dispersion(); then the model glass (rays.ModelGlass) with each glass's own n_d, V_d, dPgF against SCHOTT's formula.
The YAML files are read as plain text (no code from them is executed)."""
import os
import re
import sys

import numpy as np

from lfphys.core import data
from lfphys.core.optics import materials as M
from lfphys.core.optics import rays as R

HERE = os.path.dirname(os.path.abspath(__file__))
ids = [g for g in M.LENS_GLASSES if g.startswith("schott_")]


def parse(path):
    t = open(path, encoding="utf-8").read()
    co = None
    m = re.search(r"type: formula 2\s+wavelength_range: ([\d.]+) ([\d.]+)\s+coefficients: ([^\n]+)", t)
    if m:
        co = [float(x) for x in m.group(3).split()]
    nd = float(re.search(r"\bnd: ([\d.]+)", t).group(1))
    vd = float(re.search(r"\bVd: ([\d.]+)", t).group(1))
    rng = (float(m.group(1)), float(m.group(2)))
    return co, nd, vd, rng


worst_c = 0.0
print(f"{'glass':10s} {'B,C max rel diff':>16s} {'nd eng':>9s} {'nd cat':>8s} {'Vd eng':>7s} {'Vd cat':>6s} "
      f"{'range eng':>12s} {'range cat':>12s}")
for g in ids:
    spec = data.OPTICAL_MATERIALS[g]
    co, nd, vd, rng = parse(os.path.join(HERE, "data_rii", spec["glass"] + ".yml"))
    B_c, C_c = co[1::2], co[2::2]
    rel = max(max(abs(a - b) / abs(b) for a, b in zip(spec["B"], B_c)),
              max(abs(a - b) / abs(b) for a, b in zip(spec["C"], C_c)))
    worst_c = max(worst_c, rel)
    d = M.dispersion(g)
    print(f"{spec['glass']:10s} {rel:16.1e} {d['nd']:9.5f} {nd:8.5f} {d['vd']:7.2f} {vd:6.2f} "
          f"{str(spec['range_um']):>12s} {str(rng):>12s}")
    assert abs(round(d["nd"], 5) - nd) < 1.1e-5, g
    assert abs(round(d["vd"], 2) - vd) < 0.011, g
print(f"largest relative difference of a Sellmeier constant: {worst_c:.1e}")

print("\nmodel glass (own n_d, nu_d, dPgF) vs SCHOTT formula over 400-700 nm, max |dn|:")
lam = np.linspace(400, 700, 301)
for g in ids:
    d = M.dispersion(g)
    mg = R.ModelGlass(d["nd"], d["vd"], dPgF=d["dPgF"])
    mg0 = R.ModelGlass(d["nd"], d["vd"])
    n_true = np.array([M.index(g, l).real for l in lam])
    print(f"  {data.OPTICAL_MATERIALS[g]['glass']:10s} own dPgF {np.max(np.abs(mg.n(lam) - n_true)):.2e}   "
          f"normal (dPgF=0) {np.max(np.abs(mg0.n(lam) - n_true)):.2e}   dPgF={d['dPgF']:+.4f}")

# the model glass's dn/dlam against a central difference of its n
mg = R.ModelGlass(1.7, 30.0)
h = 1e-3
for l in (401.0, 550.0, 699.0):
    fd = (mg.n(l + h) - mg.n(l - h)) / (2 * h)
    print(f"model glass dn/dlam at {l}: analytic {mg.dn(l):.10e}  central diff {fd:.10e}")

# the UI box of S36 (n_d 1.40-2.00, V_d 20-90) against the engine's normal-dispersion test: which corners refuse
print("\nS36 live box corners (n_d, V_d) -> ModelGlass accepted?")
for nd_ in (1.40, 1.70, 2.00):
    for vd_ in (20.0, 55.0, 90.0):
        try:
            R.ModelGlass(nd_, vd_)
            ok = "yes"
        except ValueError as e:
            ok = "refused: " + str(e)[:60]
        print(f"  {nd_:.2f} {vd_:5.1f} {ok}")
sys.exit(0)
