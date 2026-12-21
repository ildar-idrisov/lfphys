# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Response to review R-a (AB4-S11), findings S11-1 and S11-3: the world's live set-ups outside the atlases' grids, each
check's state as the player draws it (``lfviz.headless.check_state``), read from the run's timeline; the landing checks'
conditioned tolerances; the air estimate at the speed through the air.

Cases: the review's twelve edges (height 0 above the circular speed, 1 m, the geostationary tower, 100 000 km, 20 km/s,
the radial fall), the ground at 7.4-11.5 km/s at the three sites, and the low grazing landings at 1, 10, 100, 1000 and
8848 m with the inertial speed (1 - 1e-2 ... 1e-7) of the circular one at the pole, the equator east and west.

Usage (Docker, the repository at /lf, PYTHONPATH with visualizations and its server):
    python live_setups.py [--random N]"""
import argparse
import math

from lfphys.i18n import text_of
from lfviz.headless import check_state


def run(VZ, params):
    p = {"what": "cannon", "site": "pole", "height_km": 8.848, "v_kms": 7.0}
    p.update(params)
    try:
        sim = VZ.Simulation(p, 1, lambda *a, **k: None)
    except Exception as ex:  # noqa: BLE001 - a refusal is a result
        return None, f"refused: {text_of(ex.args[0]) if ex.args else ex}"
    return sim, [m for _t, _o, m in sim.timeline if m.get("type") == "check"]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--verbose", action="store_true", help="print every check of every case")
    ap.add_argument("--random", type=int, default=0, help="also this many random set-ups of the schema (seed 11)")
    a = ap.parse_args()
    from s11_satellites import viz as VZ
    from s11_satellites.engine.flight import Flight
    cases = [
        ("ground, pole, 8.0", {"height_km": 0.0, "v_kms": 8.0}),
        ("ground, pole, 7.9054", {"height_km": 0.0, "v_kms": 7.9054}),
        ("ground, east, 7.6", {"site": "east", "height_km": 0.0, "v_kms": 7.6}),
        ("ground, pole, 11.0", {"height_km": 0.0, "v_kms": 11.0}),
        ("ground, pole, 12.0", {"height_km": 0.0, "v_kms": 12.0}),
        ("1 m, pole, 7.9", {"height_km": 0.001, "v_kms": 7.9}),
        ("1 m, pole, 7.91", {"height_km": 0.001, "v_kms": 7.91}),
        ("GEO tower, east, 0", {"site": "east", "height_km": 35786.0, "v_kms": 0.0}),
        ("GEO tower, west, 0", {"site": "west", "height_km": 35786.0, "v_kms": 0.0}),
        ("tower 100 000 km, west, 0.1", {"site": "west", "height_km": 100000.0, "v_kms": 0.1}),
        ("mountain, west, 0.465746 (radial fall)", {"site": "west", "height_km": 8.848, "v_kms": 0.465746}),
        ("mountain, pole, 20", {"height_km": 8.848, "v_kms": 20.0}),
        ("mountain, pole, 11.17213", {"height_km": 8.848, "v_kms": 11.17213}),
    ]
    for site in ("pole", "east", "west"):
        for v in (7.4, 7.45, 7.9054, 8.0, 8.4, 9.0, 10.0, 10.7, 11.0, 11.5):
            cases.append((f"ground, {site}, {v}", {"site": site, "height_km": 0.0, "v_kms": v}))
    for site in ("pole", "east", "west"):
        for h in (1.0, 10.0, 100.0, 1000.0, 8848.0):
            f0 = Flight("cannon", site, h, 1000.0)
            frame = f0.vn0 - 1000.0 if site == "east" else (1000.0 - f0.vn0 if site == "west" else 0.0)
            for eps in (1e-2, 1e-3, 1e-4, 1e-5, 1e-6, 1e-7):
                v = (1 - eps) * f0.vc0 - frame
                cases.append((f"{site} {h:g} m, inertial (1 - {eps:.0e}) v_c", {"site": site, "height_km": h / 1e3,
                                                                                   "v_kms": v / 1e3}))
    if a.random:
        import numpy as np
        rng = np.random.default_rng(11)
        for _ in range(a.random):
            h = float(10 ** rng.uniform(-3, 5)) if rng.uniform() < 0.9 else 0.0   # km: 1 m to 100 000 km, or 0
            cases.append(("random", {"site": str(rng.choice(["pole", "east", "west"])), "height_km": h,
                                     "v_kms": float(rng.uniform(0, 20))}))
    nfail = ncase = nref = 0
    worst = {}
    for label, params in cases:
        sim, checks = run(VZ, params)
        ncase += 1
        if sim is None:
            nref += 1
            print(f"-- {label}: {checks}")
            continue
        bad = [(c["id"], c.get("value"), c.get("ref"), c.get("tol")) for c in checks if check_state(c) == "failed"]
        nfail += len(bad)
        for c in checks:
            if c["id"] in ("land_t", "land_at", "second") and c.get("tol"):
                x = abs(c["rel"]) if c.get("rel") is not None else abs(c["value"])
                worst[c["id"]] = max(worst.get(c["id"], 0.0), x / c["tol"])
        air = next((c for c in checks if c["id"] == "air"), None)
        line = f"-- {label}: {sim.f.kind}; failed {len(bad)}; air {air['value'] if air else '—'} g"
        lt = next((c for c in checks if c["id"] == "land_t"), None)
        if lt is not None and lt.get("tol"):
            line += f"; land_t rel {abs(lt['rel']):.1e} tol {lt['tol']:.1e}"
        la = next((c for c in checks if c["id"] == "land_at"), None)
        if la is not None:
            line += f"; land_at {la['value']:.1e} deg tol {la['tol']:.1e}"
        sc = next((c for c in checks if c["id"] == "second"), None)
        if sc is not None:
            line += f"; second {sc['value']:.1e}"
        print(line)
        for b in bad:
            print("     FAILED", b)
        if a.verbose:
            for c in checks:
                print(f"     {c['id']:9s} {check_state(c):6s} {text_of(c['note'])[:200]}")
    print(f"{ncase} set-ups, {nref} refused, {nfail} failed checks; largest |value|/tolerance: "
          + ", ".join(f"{k} {v:.2g}" for k, v in sorted(worst.items())))


if __name__ == "__main__":
    main()
