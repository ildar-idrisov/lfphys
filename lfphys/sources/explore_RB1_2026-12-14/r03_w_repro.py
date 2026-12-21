# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""RB1 R03, step W3: D-R03's S1 numbers and F3's far field reproduced on the world's own bench
(``visualizations/r03_sorkin_plate_2d/engine/apparatus.py``: ``Plate``, ``Geometry``, ``Family``), before any claim of
the world.

Geometry S1 of the design (§3.2: Bach et al.'s ratios d = 4.4a, w = 1.6a at a = λ, a reflecting wall 2.5 E₀ with
0.5-λ edges, plugs of the wall's material, screen L = 8 λ, packet σz = 2 λ, σx = 5 λ, window ±24 λ, λ/8, E₀dt = 0.1).
Each variant is the eight closures to one common end (pass 1 to a norm below tol in chunks of ``--chunk`` steps, the
end 1.1 × the slowest), on the world's bench, compared with the number its source printed:

  proto   D-R03's prototype set-up (``kappa_tdse.py``): its grid and its quadratic absorbing faces (6 λ, 2 E₀), the
          packet at its waist, tol 1e-7, chunks of 200 steps (the prototype's stop rule); the world's ``Plate`` against
          the prototype's potentials, configuration by configuration; its faces reflect 1.3×10⁻⁴, so the world's
          limit on the faces (``apparatus.MAX_REFLECTION``) is lifted for this variant only. Source:
          ``r03_conv_S1.txt`` (h8) and F3's re-run of it (``r03_floor_runs.txt``, h8);
  g0      F3's smooth faces (power-4 layers 8 λ, 4 E₀, faces at −19 and 10 λ, window −27.5 … 18.375), the packet at
          its waist: F3's G0 (``r03_floor_runs.txt``);
  b5      F3's B5: the same faces at −30 and 10 λ (window −38.5 … 18.375), the packet taken back 5 λ from its waist by
          its exact free evolution (clear of the plate);
  world   the world's own S1 set-up (its window rule, the packet's start rule, tol 1e-9, the record energies, the
          companion family): the numbers the world's screens show for S1 (its «Closing a slit» point «reflecting
          2.5 E₀, own plug»).

Writes a table (stdout; the kept output is ``r03_w_repro.txt``). Heavy: about 10 min of 4 cores (run under the host's
lock). Usage: python3 r03_w_repro.py [--variants proto g0 b5 world] [--jobs 4]
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time

_HERE = os.path.dirname(os.path.abspath(__file__))
_REPO = os.path.normpath(os.path.join(_HERE, "..", "..", ".."))
for _p in ("lfphys", "visualizations", os.path.join("visualizations", "server")):
    _p = os.path.join(_REPO, _p)
    if _p not in sys.path:
        sys.path.append(_p)
sys.path.insert(0, _HERE)

#: the numbers the sources printed (S1 at λ/8)
EXPECT = {
    "proto": {"kn0": -3.186463060228038e-4, "kf0": -2.9975988739985753e-05, "kf_max": 1.9047853748063235e-04,
              "src": "r03_floor_runs.txt h8 (the prototype's set-up; r03_conv_S1.txt h8: -3.1865e-04, -2.9976e-05, "
                     "1.90e-04)"},
    "g0": {"kn0": -3.184802661893947e-4, "kf0": -1.4513824070301082e-05, "kf_max": 1.8236218053307518e-04,
           "src": "r03_floor_runs.txt G0"},
    "b5": {"kn0": -3.183964490716885e-4, "kf0": -1.4518411586863701e-05, "kf_max": 1.8238077638477418e-04,
           "src": "r03_floor_runs.txt B5"},
}
S1 = dict(a=1.0, d=4.4, w=1.6, edge=0.5, V0=2.5, L=8.0, sx=5.0, sz=2.0, X=24.0, h=1 / 8)


def _proto_params():
    import kappa_tdse as K
    p = K.defaults()
    p.update(a=S1["a"], d=S1["d"], w=S1["w"], V0=S1["V0"], Ww=0.0, edge=S1["edge"], L=S1["L"], sx=S1["sx"],
             sz=S1["sz"], X=S1["X"], h=S1["h"], t_max=30.0, tol=1e-7, energies=[1.0])
    return p


def variant(name: str) -> dict:
    """Run one variant; returns its numbers."""
    os.environ.setdefault("LFPHYS_NO_GPU", "1")
    import numpy as np
    from lfphys.core.quantum import run_family as RF
    from r03_sorkin_plate_2d.engine import apparatus as AP
    t0 = time.time()
    # the world's limit, restored for every variant (a pool's worker may run the prototype first)
    limit = AP.__dict__.setdefault("_W3_MAX_REFLECTION", AP.MAX_REFLECTION)
    AP.MAX_REFLECTION = limit
    plate = AP.Plate(a=S1["a"], d=S1["d"], w=S1["w"], edge=S1["edge"], wall="reflecting", V0=S1["V0"])
    x_free = S1["X"] - 6.0
    out = {"name": name}
    if name == "proto":
        # the prototype's quadratic faces reflect 1.3×10⁻⁴ at E₀ (RB1 F3): the world's benches refuse them
        # (line.face_reflects above apparatus.MAX_REFLECTION); this reproduction of the old set-up lifts the limit
        AP.MAX_REFLECTION = None
        import kappa_tdse as K
        p = _proto_params()
        g, z_src = K.build(p)
        geo = AP.Geometry(plate, L=S1["L"], sx=S1["sx"], sz=S1["sz"], x_free=x_free, h=S1["h"], back=0.0,
                          zgrid=(float(g.axes[1][0]), g.shape[1]), faces=(-1e9, 1e9))
        assert abs(geo.z_waist - z_src) < 1e-12
        Wwin = K.potentials(p, g, "ABC")[1]  # the prototype's absorbers (a reflecting wall has no W of its own)
        fam = AP.Family(geo, companion=False, image_E=None, tol=1e-7, t_max=30.0, energies=[1.0], grid=g,
                        W_window=Wwin)
        dV = dW = 0.0
        for c in AP.CLOSURES:
            V, W = plate.potentials(g, c)
            V2, W2 = K.potentials(p, g, c)
            dV = max(dV, float(np.max(np.abs(V - V2))))
            dW = max(dW, float(np.max(np.abs(W + Wwin - W2))))
        out["potentials_vs_prototype"] = {"max_dV_E0": dV / AP.E0, "max_dW_E0": dW / AP.E0}
        out["grid"] = list(g.shape)
        chunk = 200
    elif name in ("g0", "b5"):
        zg, faces, back = ((-27.5, 368), (-19.0, 10.0), 0.0) if name == "g0" else ((-38.5, 456), (-30.0, 10.0), 5.0)
        geo = AP.Geometry(plate, L=S1["L"], sx=S1["sx"], sz=S1["sz"], x_free=x_free, h=S1["h"], back=back,
                          zgrid=zg, faces=faces)
        fam = AP.Family(geo, companion=False, image_E=None, tol=1e-7, t_max=30.0, energies=[1.0])
        out["grid"] = list(fam.main.g.shape)
        chunk = 200
    else:
        geo = AP.Geometry(plate, L=S1["L"], sx=S1["sx"], sz=S1["sz"], x_free=x_free, h=S1["h"])
        fam = AP.Family(geo, companion=True, image_E=1.0)
        out["grid"] = list(fam.main.g.shape)
        out["companion_grid"] = list(fam.comp.g.shape)
        out["geometry"] = {k: v for k, v in geo.params().items() if k != "plate"}
        chunk = 20
    runs = fam.build()
    fam.end = RF.common_end(runs, fam.tol, fam.t_max, factor=AP.END_FACTOR, chunk=chunk)
    fam.runs = {r.name: r for r in runs}
    if name != "world":
        fam.axis_E = np.array([1.0])
    res = fam.analyse()
    i1 = int(np.argmin(np.abs(res["far"]["E"] - 1.0)))
    out.update({"t_end": res["end"]["t_end"], "kn0": res["kn0"], "kn_max": res["kn_max"],
                "kf0": float(res["kf0"][i1]), "kf_max": float(res["kf_max"][i1]),
                "leftover_max": max(i["leftover"] for i in res["end"]["runs"]), "leftover_limit": res["end"]["limit"],
                "leftover_ok": all(c["ok"] for c in res["end"]["check"]), "norm_dev": res["norm_dev"],
                "symmetry": res["symmetry"], "decomp_dev": res["decomp_dev"], "cpu_s": time.time() - t0})
    if name == "world":
        far = res["far"]
        j0 = far["j0"]
        con = far["connected"]
        A0 = abs(far["A"]["ABC"][i1, j0])
        out["connected_theta0_E0"] = {T: float(abs(con[T][i1, j0]) / A0) for T in con}
        q = far["quality"]
        out["quality_theta0_E0"] = {"leak_A": float(q["leak"]["A"][i1, j0]),
                                    "scat_AC_A": float(q["scattering"]["AC"]["A"][i1, j0]),
                                    "scat_AB_A": float(q["scattering"]["AB"]["A"][i1, j0]),
                                    "triple_A": float(q["triple"]["A"][i1, j0])}
        dec = far["decomposition"]["groups"]
        out["groups_theta0_E0"] = {k: float(v[i1, j0] / A0 ** 2) for k, v in dec.items()}
        out["eps_theta0_E0"] = float(far["epsilon"][i1, j0] / A0 ** 2)
        out["axis_E"] = [float(e) for e in far["E"]]
        out["kf0_axis"] = [float(v) for v in res["kf0"]]
        out["kf_max_axis"] = [float(v) for v in res["kf_max"]]
        out["companion"] = {"kn0": res["comp"]["kn0"], "err_near0": res["err_near0"],
                            "err_near_max": res["err_near_max"], "err_far": [float(v) for v in res["err_far"]]}
        out["parseval"] = res.get("parseval")
        out["dist"] = {"L": [float(v) for v in res["dist"]["L"]], "k0": [float(v) for v in res["dist"]["k0"]],
                       "kmax": [float(v) for v in res["dist"]["kmax"]]}
        fi = res["far_int"]
        out["far_int_k0"] = float(fi["kappa"][fi["kappa"].size // 2])
        out["steps"] = max(i.get("steps") or 0 for i in res["end"]["runs"])
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--variants", nargs="+", default=["proto", "g0", "b5", "world"],
                    choices=["proto", "g0", "b5", "world"])
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args()
    from multiprocessing import get_context
    t0 = time.time()
    with get_context("fork").Pool(a.jobs) as pool:
        res = pool.map(variant, a.variants)
    print("# r03_w_repro.py (RB1 R03, step W3; Docker lfphys-viz, CPU, one FFT thread per process); wall "
          f"{time.time() - t0:.0f} s")
    for r in res:
        e = EXPECT.get(r["name"])
        print(f"\n{r['name']}: grid {r['grid']}, t_end {r['t_end']:.6f}, {r['cpu_s']:.0f} s")
        for k in ("kn0", "kn_max", "kf0", "kf_max"):
            line = f"  {k:7s} {r[k]: .10e}"
            if e and k in e:
                line += f"   source {e[k]: .10e}   difference {r[k] - e[k]: .2e}"
            print(line)
        if e:
            print(f"  source: {e['src']}")
        print("  " + json.dumps({k: v for k, v in r.items() if k not in ("name", "grid", "t_end", "cpu_s", "kn0",
                                                                           "kn_max", "kf0", "kf_max")}))


if __name__ == "__main__":
    main()
