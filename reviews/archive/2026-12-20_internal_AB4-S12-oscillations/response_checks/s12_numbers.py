# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review R-S12 processing (PA3): every number the README and the captions of S12 state, computed by the world's own
code (its worlds, its kit and the atlas runner ``site/atlas.py run_point`` for the lab points), so that the texts and
the tests can quote them. Read as the bench's instruments read: the gate's last period to 1 ms, the calipers to 0.1 mm,
the ruler to 1 mm.

Usage (in the lfphys-viz image, PYTHONPATH as the server's): python3 s12_numbers.py [--part all|pendulum|ways|ways1|
spring|resonance|watch] [--out FILE] (ways1: part 1's points only, without part 2's twelve)
"""
import argparse
import json
import math
import sys
from pathlib import Path


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--part", default="all")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    import numpy as np
    from lfviz import headless, registry
    from s12_oscillations import viz as VZ
    from s12_oscillations.engine import kit
    from s12_oscillations.engine.worlds import DrivenWorld, PendulumWorld, ResonanceWorld, SpringWorld
    sys.path.insert(0, str(registry.ROOT / "site"))
    import atlas as A

    V = "s12_oscillations"
    SPECS = {s["id"]: s for s in registry.atlases_of(registry.load(V))}
    out = {}

    def world(cls, preset, **over):
        p, err = VZ.SCHEMA.resolve(preset, over)
        assert not err, err
        return cls(p, 1, lambda m, b=None: None)

    def point(aid, values):
        spec = SPECS[aid]
        try:
            msgs, _ = A.run_point(V, spec, {**A.defaults(spec), **values})
        except headless.PointRefused as e:
            return None, str(e)
        return msgs, None

    def last(msgs):
        return [m for m, _b in msgs if m.get("type") == "frame"][-1]["meas"]

    rd = lambda x, q: q * round(x / q)  # noqa: E731
    g = kit.g_at("moscow")
    if a.part in ("all", "watch", "pendulum"):
        w = world(PendulumWorld, "decay")
        c0, c1 = w.cross
        led = w.S[0].ledger(90.0)
        out["decay"] = {"T1_steel": c0[2] - c0[0], "T1_wood": c1[2] - c1[0], "T_simple": w.P[0].T_simple,
                        "heavier": w.P[0].bob.mass / w.P[1].bob.mass, "amp90_steel": w._amp(0, 90.0),
                        "amp90_wood": w._amp(1, 90.0), "T_wood_90": w._gate(1, 90.0)[1],
                        "thread_share_steel": led["lost_line_drag"] / (led["lost_line_drag"] + led["lost_bob_drag"])}
        # the wooden bob's swing halves: from 30° (the decay run) and from 5° (a 60 s run)
        def halves(S, a0):
            tt, th = np.array([r["t"] for r in S.events["high"]]), np.array([r["theta"] for r in S.events["high"]])
            j = int(np.argmax(th <= 0.5 * a0))
            return float(tt[j] / (w.P[1].T0)) if th[-1] <= 0.5 * a0 else None
        out["decay"]["wood_halves_periods_30"] = halves(w.S[1], 30.0)
        Pw = kit.pendulum("wood", 1.0, "moscow")
        Sw = Pw.release(5.0, 200.0, rtol=1e-11)
        tt, th = np.array([r["t"] for r in Sw.events["high"]]), np.array([r["theta"] for r in Sw.events["high"]])
        out["decay"]["wood_halves_periods_5"] = float(tt[int(np.argmax(th <= 2.5))] / Pw.T0)
        w = world(PendulumWorld, "amplitudes")
        out["amplitudes"] = {f"p{a_}": 100 * ((c[2] - c[0]) / P_.T0 - 1.0) for c, P_, a_ in zip(w.cross, w.P, (5, 45, 90))}
        out["amplitudes"]["closed"] = [100 * (w.P[0].period(x) / w.P[0].T0 - 1.0) for x in (5.0, 45.0, 90.0)]
    if a.part in ("all", "ways", "ways1"):
        r = {}
        m5, _ = point("lab.length", {"thread_m": 1.0, "bb": "steel", "theta0": 5.0})
        M = last(m5)
        T = rd(M["T_gate"], 0.001)
        d = rd(M["d_bob"], 0.1)
        r["n_gate_last"] = M["n_gate"]
        r["T12_steel5"] = M["T_gate"]
        for to, f in (("knot", 0.0), ("centre", 0.5), ("bottom", 1.0)):
            r[f"g_{to}_pct"] = 100 * (4 * math.pi ** 2 * (1.0 + f * d / 1000) / T ** 2 / g - 1)
        m30, _ = point("lab.length", {"thread_m": 1.0, "bb": "steel", "theta0": 30.0})
        M30 = last(m30)
        r["T12_steel30"] = M30["T_gate"]
        r["g_30_pct"] = 100 * (4 * math.pi ** 2 * (1.0 + d / 2000) / rd(M30["T_gate"], 0.001) ** 2 / g - 1)
        r["period_30_over_5_pct"] = 100 * (rd(M30["T_gate"], 0.001) / T - 1)
        sw = [(np.asarray(b["s"], float).reshape(-1, 2)) for mm, b in m5 if mm.get("type") == "swing" and b and "s" in b]
        s = np.concatenate(sw)
        t, ang = s[:, 0], s[:, 1]
        k = [i for i in range(1, len(ang) - 1) if ang[i] >= ang[i - 1] and ang[i] > ang[i + 1] and ang[i] > 0]
        r["count_pct"] = 100 * (4 * math.pi ** 2 * (1.0 + d / 2000) / (t[k[8]] / 10) ** 2 / g - 1)
        mw, _ = point("lab.length", {"thread_m": 1.0, "bb": "wood", "theta0": 5.0})
        r["T12_wood5"] = last(mw)["T_gate"]
        r["wood_over_steel_ppm"] = 1e6 * (last(mw)["T_gate"] / M["T_gate"] - 1)
        r["wood_over_steel_read_ms"] = 1e3 * (rd(last(mw)["T_gate"], 0.001) - T)
        # way 7 over the thread's band: the small-swing periods (closed forms of the drag-free model), wood over steel
        band = {}
        for name, (dd, rho_t) in {"light": (0.2e-3, kit.POLYAMIDE), "nominal": (kit.THREAD_D, kit.POLYAMIDE),
                                  "heavy": (0.5e-3, kit.COTTON)}.items():
            Ts = kit.pendulum("steel", 1.0, "moscow", thread_d=dd, thread_rho=rho_t, drag=False).T0
            Tw = kit.pendulum("wood", 1.0, "moscow", thread_d=dd, thread_rho=rho_t, drag=False).T0
            band[name] = 1e6 * (Tw / Ts - 1)
        r["way7_band_ppm"] = band
        r["massless_wood_over_steel_ppm"] = 1e6 * (kit.pendulum("wood", 1.0, "moscow", thread_rho=0.0, drag=False).T0
                                                   / kit.pendulum("steel", 1.0, "moscow", thread_rho=0.0,
                                                                  drag=False).T0 - 1)
        gs = {}
        for pl in (() if a.part == "ways1" else ("moscow", "nicosia")):
            ls, T2 = [], []
            for L in SPECS["lab.g"]["controls"][0]["values"]:
                mm, _ = point("lab.g", {"thread_m": L, "bb": "steel", "pl": pl})
                MM = last(mm)
                ls.append(L + rd(MM["d_bob"], 0.1) / 2000)
                T2.append(rd(MM["T_gate"], 0.001) ** 2)
            gs[pl] = 4 * math.pi ** 2 / np.polyfit(ls, T2, 1)[0]
        if gs:
            r["g_line"] = gs
            r["g_line_rel_pct"] = {pl: 100 * (gs[pl] / kit.g_at(pl) - 1) for pl in gs}
            r["moscow_over_nicosia_pct"] = 100 * (gs["moscow"] / gs["nicosia"] - 1)
        r["corrections_ppm"] = {b: 1e6 * (kit.pendulum(b, 1.0, "moscow", drag=False).T0
                                         / kit.pendulum(b, 1.0, "moscow", drag=False).T_simple - 1)
                                for b in ("steel", "wood", "ld")}
        out["ways"] = r
    if a.part in ("all", "spring"):
        r = {"coils": {sid: {k_: v for k_, v in c.items()} for sid, c in kit.COILS.items()}}
        sp = {}
        for sid in kit.SPRING_IDS:
            for mg in (50.0, 100.0, 150.0, 200.0, 250.0, 300.0):
                mm, why = point("lab.spring", {"sp": sid, "mass_g": mg})
                if mm is None:
                    sp[f"{sid}_{mg:g}"] = {"refused": why}
                    continue
                MM = last(mm)
                x = rd(MM["x_static"], 0.001)
                T = rd(MM["T_gate"], 0.001)
                F = mg * g / 1000
                sp[f"{sid}_{mg:g}"] = {"x": MM["x_static"], "T": MM["T_gate"], "F_over_x_pct": 100 * (F / x / kit.SPRINGS[sid]["k"] - 1),
                                       "k2_pct": 100 * (4 * math.pi ** 2 * mg / 1000 / T ** 2 / kit.SPRINGS[sid]["k"] - 1),
                                       "k3_pct": 100 * (4 * math.pi ** 2 * (mg + MM["m_spring"] / 3) / 1000 / T ** 2
                                                        / kit.SPRINGS[sid]["k"] - 1), "n_gate": MM["n_gate"]}
        r["lab"] = sp
        ex = {}
        for sid in kit.SPRING_IDS:
            for mg in (50.0, 100.0, 200.0):
                for pc in (2.0, 5.0):
                    try:
                        world(SpringWorld, "spring", spring=sid, mass_g=mg, pull_cm=pc)
                        ex[f"{sid}_{mg:g}_{pc:g}"] = "built"
                    except headless.PointRefused as e:
                        ex[f"{sid}_{mg:g}_{pc:g}"] = str(e)
        r["explore"] = ex
        out["spring"] = r
    if a.part in ("all", "resonance"):
        r = {}
        for dm, ys in (("air", VZ.DRIVES), ("water", VZ.DRIVES)):
            for y in ys:
                try:
                    w = world(ResonanceWorld, "resonance", damper=dm, drive_mm=y)
                except headless.PointRefused as e:
                    r[f"{dm}_{y:g}"] = {"refused": str(e)}
                    continue
                r[f"{dm}_{y:g}"] = {"f0": float(w.o.omega[0]) / (2 * math.pi), "f_peak": w.pk["f_peak"],
                                    "X_peak_mm": 1e3 * w.pk["X_peak"], "Q": w.pk["Q"],
                                    "width_mHz": 1e3 * (w.pk["f_hi"] - w.pk["f_lo"]), "band": w.band,
                                    "freqs": [w.positions[0], w.positions[-1]], "Xc_mm": 1e3 * w.Xc}
        out["resonance"] = r
    if a.part in ("all", "watch"):
        r = {}
        for f in VZ.WATCH["resonance"]["f"]:
            d = world(DrivenWorld, "driven", f_Hz=f)
            r[f"{f:g}"] = {"X12": d._swing_now(12.0), "X_hb": 1e3 * d.hb["X"], "lag_hb": math.degrees(d.hb["lag"])}
        out["watch_resonance"] = r
    js = json.dumps(out, indent=1, default=str)
    print(js)
    if a.out:
        Path(a.out).write_text(js + "\n")


if __name__ == "__main__":
    main()
