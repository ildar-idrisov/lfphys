# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""E5 (response): the CFD7 leg of e08 with every step's |Σp| against its rounding allowance ε·Σ|v||q|/h + ε·Σ|v||f|, and the
run's raw Tellegen, the excess beyond rounding and the stall. Run: drun.sh es5 python .../response_es/rc_e5_tellegen.py"""
import sys
import numpy as np
sys.path.insert(0, "/lf/visualizations")
from lfphys.theories.approx import circuits as K
from lfphys.theories.models import circuit_devices as CD
from u45_power_electronics.engine import parts as P
from u45_power_electronics.engine.psfb import C_BUS, GATE, R_BUS

# instrument _restart: after it, compare the scatter of per-element k with the global k
orig = K.Transient._restart
def patched(self, tau_min=None):
    orig(self, tau_min)
    c = self.c
    kg = np.zeros(c.N + 1)
    for e in c.elements:
        np.add.at(kg, e.idx, self._ek[e.name])
    d = kg[:c.N] - self.k
    if False:
        big = np.argsort(-np.abs(d))[:3]
        print(f"  restart(tau_min={tau_min:.2e}) at t={self.t:.6e}: max|sum k_e - k| = {np.max(np.abs(d)):.3e}, rows",
              [(c.names[i], float(d[i]), float(self.k[i])) for i in big])
K.Transient._restart = patched
EPS = np.finfo(float).eps
orig_acc = K.Transient._accept
STAT = []
def acc(self, h, res, land_left, out, t1=None):
    c = self.c
    x1 = res[1]; xe = np.append(x1, 0.0)
    tt = self.t + h if t1 is None else t1
    vq = 0.0; vf = 0.0
    for e in c.elements:
        q, f, _ = c._elem_qf(e, xe, tt, land_left)
        m = e.node_mask
        vq += float(np.sum(np.abs(xe[e.idx][m]) * np.abs(q[m])))
        vf += float(np.sum(np.abs(xe[e.idx][m]) * np.abs(f[m])))
    cap = {}
    def tr_hook(pw, sub=False, _o=self._tellegen_run):
        vals = np.array(list(pw.values()))
        STAT.append((tt, h, abs(vals.sum()), np.max(np.abs(vals)), EPS * vq / h, EPS * vf))
        return _o(pw, sub)
    self._tellegen_run = tr_hook
    try:
        return orig_acc(self, h, res, land_left, out, t1)
    finally:
        del self._tellegen_run
K.Transient._accept = acc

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
    t0, t1 = 0.6e-6, 1.4e-6
    grid = list(np.round(t0 + np.arange(1, 1601) * 0.5e-9, 15))
    tp = P.merge_times([x for x in corners if t0 < x < t1], grid)
    for norm in ("states", "all"):
        c = K.Circuit()
        c.add(*els)
        tr = c.transient(t1, t0=t0, start="dc", reltol=1e-5, error_norm=norm, t_points=tp)
        try:
            ch = tr.run()
        except Exception as exc:
            print(f"dead {dead*1e9:.0f} ns, norm {norm}: {type(exc).__name__}: {exc}")
            continue
        A = np.array(STAT); STAT.clear()
        r = A[:, 2] / (A[:, 4] + A[:, 5] + 1e-300)
        worst = np.argsort(-A[:, 2])[:6]
        print("   largest |sum p| steps: (h, |sum p|, eps*sum|vq|/h, eps*sum|vf|, ratio)")
        for k in worst: print("     ", f"{A[k,1]:.2e} {A[k,2]:.3e} {A[k,4]:.3e} {A[k,5]:.3e} {r[k]:.3f}")
        print("   max ratio |sum p| / (eps sum|vq|/h + eps sum|vf|) over all steps:", f"{r.max():.3f}", " at h", f"{A[np.argmax(r),1]:.2e}", "|sum p|", f"{A[np.argmax(r),2]:.2e}")
        print(f"dead {dead*1e9:.0f} ns, norm {norm}: run tellegen {tr.tellegen:.3e} excess beyond rounding {tr.tellegen_excess:.3e}, rounding allowance {tr.tellegen_rounding:.3e}, rounding steps {tr.stats['rounding_steps']}; stalls {tr.stats['stall_restarts']}"
              f" at {[round((s - T_SW) * 1e9, 3) for s in tr.stall_times]} ns; steps {tr.stats['steps']}")
