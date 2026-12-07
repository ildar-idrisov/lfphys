"""E08: the device-level CFD7 leg of university/u45_shoot_through.py with the load current entering the midpoint
(I_L = −6 A: the low side turns on hard against the high side's conducting body diode), whose run reported Tellegen's
residual 0.84–0.91. Where in time the per-point residual is large, against the run's stall re-initialisations
(``stats['stall_restarts']``, ``stall_times``) and the per-element powers there.
Run: drun.sh e8 python /lf/reviews/archive/2026-12-06_internal_EX3-circuits/engine/e08_tellegen_recovery.py
"""
import sys

import numpy as np

sys.path.insert(0, "/lf/visualizations")
from lfphys.theories.approx import circuits as K  # noqa: E402
from lfphys.theories.models import circuit_devices as CD  # noqa: E402
from u45_power_electronics.engine import parts as P  # noqa: E402
from u45_power_electronics.engine.psfb import C_BUS, GATE, R_BUS  # noqa: E402

PER, T_SW = 2e-6, 1e-6
for dead in (0.0, 100e-9):
    els = [K.VSource("VB", "bus", "0", K.DC(400.0), r_out=R_BUS), K.Capacitor("CB", "bus", "0", C_BUS),
           K.ISource("IL", "a", "0", K.DC(-6.0))]
    mk = CD.DEVICES["ipa60r280cfd7"]["make"]
    wins = {"A": (0.0, T_SW), "B": (T_SW + dead, PER)}
    drives = []
    for q, (d, s) in {"A": ("bus", "a"), "B": ("a", "0")}.items():
        on, off = wins[q]
        drv = P.Ramps(PER, [(on, GATE["V"]), (off, 0.0)])
        drives.append(drv)
        els += [CD.as_element(mk(25.0), f"Q{q}", d, f"g{q}", s), K.VSource(f"G{q}", f"x{q}", s, drv, r_out=GATE["R7"]),
                P.GatePath(f"RG{q}", f"x{q}", f"g{q}", GATE["R_on"], GATE["R_off"]),
                K.Resistor(f"Rgs{q}", f"g{q}", s, GATE["R_gs"])]
    corners = sorted(set(c for w in drives for c in w.corners(0.4e-6, 1.6e-6)))
    c = K.Circuit()
    c.add(*els)
    c.compile()
    t0, t1 = 0.6e-6, 1.4e-6
    grid = list(np.round(t0 + np.arange(1, 1601) * 0.5e-9, 15))
    tp = P.merge_times([x for x in corners if t0 < x < t1], grid)
    for norm in ("states", "all"):
        c2 = K.Circuit()
        c2.add(*[e for e in els])
        tr = c.transient(t1, t0=t0, start="dc", reltol=1e-5, error_norm=norm, t_points=tp)
        try:
            ch = tr.run()
        except Exception as exc:  # noqa: BLE001
            print(f"dead {dead*1e9:.0f} ns, norm {norm}: {type(exc).__name__}: {exc}")
            continue
        t = np.asarray(ch["t"])
        tl = np.asarray(ch["tellegen"])
        bad = np.nonzero(tl > 1e-6)[0]
        print(f"dead {dead*1e9:.0f} ns, norm {norm}: run tellegen {tr.tellegen:.3e}; points with residual > 1e-6: "
              f"{bad.size} of {t.size}; stall restarts {tr.stats['stall_restarts']} at "
              f"{[round((s - T_SW) * 1e9, 3) for s in tr.stall_times]} ns after T_SW; snapped {tr.stats['snapped']}")
        for k in bad[:6]:
            p = {nm: float(np.asarray(v)[k]) for nm, v in ch["p"].items()}
            big = sorted(p.items(), key=lambda kv: -abs(kv[1]))[:4]
            print(f"   t-T_SW {(t[k]-T_SW)*1e9:9.4f} ns  h {ch['h'][k]:.3e}  residual {tl[k]:.3e}  sum p {sum(p.values()):+.4e} W  "
                  f"largest p: " + ", ".join(f"{n} {v:+.3e}" for n, v in big))
