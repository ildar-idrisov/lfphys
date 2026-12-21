# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review R-S11: the world's live set-ups outside the atlases' grids (the schema allows a height of 0-100 000 km and a
speed of 0-20 km/s at any of the three sites). For each set-up: the refusal, or the flight's kind and every check of the
run's timeline with its state (ok / FAIL / info), and the drawer's air estimate.

The checks are read from ``Simulation.timeline`` (built at the run's start; the same messages the run emits as its time
reaches them), so no time stepping is needed.

Usage (Docker, snapshot at /lf):  python world_live_edges.py
"""
import argparse
import math

from lfphys.i18n import text_of

CASES = [
    # (label, params)
    ("ground, pole, 8.0 km/s (above circular at R)", {"site": "pole", "height_km": 0.0, "v_kms": 8.0}),
    ("ground, pole, 7.9054 km/s (circular at R to 4 digits)", {"site": "pole", "height_km": 0.0, "v_kms": 7.9054}),
    ("ground, east, 7.6 km/s (inertial 8.07)", {"site": "east", "height_km": 0.0, "v_kms": 7.6}),
    ("ground, pole, 11.0 km/s", {"site": "pole", "height_km": 0.0, "v_kms": 11.0}),
    ("ground, pole, 12.0 km/s (escape)", {"site": "pole", "height_km": 0.0, "v_kms": 12.0}),
    ("1 m high, pole, 7.9 km/s (below circular)", {"site": "pole", "height_km": 0.001, "v_kms": 7.9}),
    ("1 m high, pole, 7.91 km/s", {"site": "pole", "height_km": 0.001, "v_kms": 7.91}),
    ("GEO tower, east, 0 km/s", {"site": "east", "height_km": 35786.0, "v_kms": 0.0}),
    ("GEO tower, west, 0 km/s", {"site": "west", "height_km": 35786.0, "v_kms": 0.0}),
    ("tower 100 000 km, west, 0.1 km/s", {"site": "west", "height_km": 100000.0, "v_kms": 0.1}),
    ("mountain, west, 0.4657 km/s (inertial ~0: radial fall)", {"site": "west", "height_km": 8.848, "v_kms": 0.465746}),
    ("mountain, pole, 20 km/s", {"site": "pole", "height_km": 8.848, "v_kms": 20.0}),
    ("mountain, pole, 11.17213 km/s (escape to 6 digits)", {"site": "pole", "height_km": 8.848, "v_kms": 11.17213}),
]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.parse_args()
    from s11_satellites import viz as VZ
    for label, extra in CASES:
        params = {"what": "cannon", "site": "pole", "height_km": 8.848, "v_kms": 7.0}
        params.update(extra)
        print(f"-- {label}: {extra}")
        try:
            sim = VZ.Simulation(params, 1, lambda *a, **k: None)
        except Exception as ex:  # noqa: BLE001 - the refusal is the result
            print(f"   refused: {type(ex).__name__}: {text_of(ex.args[0]) if ex.args else ex}")
            continue
        f = sim.f
        print(f"   kind {f.kind}; inertial speed {f.vn0:.3f} m/s; circular {f.vc0:.3f}; t_end {f.t_end:.6g} s; "
              f"t_over {f.t_over}")
        for t, _o, m in sim.timeline:
            if m.get("type") != "check":
                continue
            st = "info" if m.get("info") else ("ok" if m.get("ok", True) and (m.get("rel") is None or m.get("tol") is None
                                                                            or abs(m["rel"]) <= m["tol"]) else "FAIL")
            if "ok" in m and not m["ok"]:
                st = "FAIL"
            val = m.get("value")
            print(f"   t={t:<12.6g} {m['id']:10s} {st:5s} value={val!r:.40} ref={m.get('ref')!r:.30}")
            if m["id"] == "air":
                print(f"      note: {text_of(m['note'])}")
    # the landing-time check's conditioning: low, nearly circular shots meet the ground at a grazing angle, where a
    # position error dr of the integration's event becomes a time error dr/v_r
    from s11_satellites.engine.flight import Flight
    print("-- land_t (tolerance 1e-7 relative) on low shots just below the circular speed, pole and equator east")
    for site in ("pole", "east"):
        for h in (1.0, 10.0, 100.0, 1000.0, 8848.0):
            for frac in (0.999, 0.9999, 0.99999):
                f0 = Flight("cannon", site, h, 1000.0)
                vc_ground = f0.vc0 - (f0.vn0 - 1000.0)   # the circular speed relative to the ground there
                f = Flight("cannon", site, h, frac * vc_ground)
                if f.kind != "lands":
                    print(f"   {site} h {h:7.1f} m  v {frac} vc: {f.kind}")
                    continue
                sm = f.second_method()
                rel = abs(f.t_land / sm["time"] - 1)
                vr = f.o["impact_speed"] * math.sin(f.o["impact_angle"])
                print(f"   {site} h {h:7.1f} m  v {frac} vc: t {f.t_land:10.2f} s, impact angle "
                      f"{math.degrees(f.o['impact_angle']):.2e} deg (v_r {vr:.3g} m/s), land_t rel {rel:.1e} "
                      f"{'FAIL' if rel > 1e-7 else 'ok'}, land_at {sm['angle_deg']:.1e} deg "
                      f"{'FAIL' if sm['angle_deg'] > 1e-6 else 'ok'}")


if __name__ == "__main__":
    main()
