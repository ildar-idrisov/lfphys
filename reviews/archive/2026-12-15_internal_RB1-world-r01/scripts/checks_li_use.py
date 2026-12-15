# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review R-W (r01), the world's use of the line-integral reference, by an independent closed form.

The first-order line integral of a flux s(t) along a path of straight pieces run at speed v is
int s(t) dtheta = int s(t) Theta'(t) dt with Theta(t) = sign(kappa) atan(tau(t)/h) on each piece (h the distance of
the piece's line from the solenoid, kappa = cross(r, e), tau the distance along the line from the perpendicular's
foot). For a step or a linear ramp (the profile taken at max(t, t_emit), t_emit = 0: the packet prepared at t = 0) the
integral is exact by parts: int (a + b t) Theta' dt = [(a + b t) Theta] - b int Theta dt, and int Theta dt =
sign(kappa)/v [tau atan(tau/h) - h/2 ln(h^2 + tau^2)]. Evaluated in mpmath (40 digits); nothing of
``ab_line_integral`` is used.

A  the scaled bench (atlases «Switch time», «Ramp», «Real interferometers»' scaled family): the paths of r12's bench
   (a ray along the beam at x = -+d/2 to the slit, then straight to the detection point on the axis at the screen's
   grid row z_L), mixed over the family's own arrival bins and weights as the module mixes them; against every stored
   F_li, V_li and the four readings of every run;
B  the real interferometers (atlas «Real interferometers»): the paths source -> (-+d/2, 0) -> detector, a linear ramp
   of the switch's rise starting at the delay t0; (1) the engine's curve at the built delays against the closed form;
   (2) the largest |F_LI - reading| over a dense grid of delays that resolves the emission, the passage and the
   detection (every switch's rise and d/2v), against the built frames' gap_* readouts (161 delays over the flight).

Usage (Docker, snapshot at /lf, the build's recordings at /rec):  python checks_li_use.py --rec /rec/r01_ab_switch_2d
"""
import argparse
import gzip
import json
import math
from pathlib import Path

import mpmath as mp
import numpy as np

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--rec", default="/rec/r01_ab_switch_2d", help="the world's folder of a recordings build")
ap.add_argument("--dense", type=int, default=1500, help="delays per window of the dense grid (part B)")
args = ap.parse_args()
mp.mp.dps = 40

from lfviz import protocol  # noqa: E402

REC = Path(args.rec)


# ---------------------------------------------------------------------------------------------- the closed form
class Prof:
    """s(t) = 0 before t0, (t - t0)/R on [t0, t0 + R], 1 after (R = 0: a step at t0), times ``amp``; taken at
    max(t, t_emit)."""

    def __init__(self, t0, R, amp=1.0, t_emit=0.0):
        self.t0, self.R, self.amp, self.te = mp.mpf(t0), mp.mpf(R), mp.mpf(amp), mp.mpf(t_emit)

    def raw(self, t):
        if t < self.t0:
            return mp.mpf(0)
        if self.R == 0 or t >= self.t0 + self.R:
            return self.amp
        return self.amp * (t - self.t0) / self.R

    def __call__(self, t):
        return self.raw(max(t, self.te))

    def knots(self):
        k = {self.te, self.t0} | ({self.t0 + self.R} if self.R > 0 else set())
        return sorted(k)

    def slope(self, a, b):
        """ds/dt on (a, b) (a sub-interval between knots)."""
        m = (a + b) / 2 if a > -mp.inf else b - 1
        if m < self.te or self.R == 0 or not (self.t0 < m < self.t0 + self.R):
            return mp.mpf(0)
        return self.amp / self.R


def piece_integral(prof, P, Q, tP, v, ray=False):
    """int s dtheta along the straight piece P -> Q run at speed v, at P at time tP (ray: from infinity along the
    direction P -> Q, ending at Q at time tP)."""
    P = [mp.mpf(x) for x in P]
    Q = [mp.mpf(x) for x in Q]
    L = mp.sqrt((Q[0] - P[0]) ** 2 + (Q[1] - P[1]) ** 2)
    e = [(Q[0] - P[0]) / L, (Q[1] - P[1]) / L]
    kappa = P[0] * e[1] - P[1] * e[0]
    h = abs(kappa)
    sg = mp.sign(kappa)
    v = mp.mpf(v)
    if ray:  # ends at Q at tP
        tauQ = Q[0] * e[0] + Q[1] * e[1]
        ta, tb = -mp.inf, mp.mpf(tP)
        tau = lambda t: tauQ + v * (t - tb)  # noqa: E731
    else:
        tauP = P[0] * e[0] + P[1] * e[1]
        ta, tb = mp.mpf(tP), mp.mpf(tP) + L / v
        tau = lambda t: tauP + v * (t - ta)  # noqa: E731

    def Th(t):
        return -sg * mp.pi / 2 if t == -mp.inf else sg * mp.atan(tau(t) / h)

    def G(t):
        x = tau(t)
        return x * mp.atan(x / h) - h / 2 * mp.log(h ** 2 + x ** 2)

    cuts = [ta] + [k for k in prof.knots() if ta < k < tb] + [tb]
    total = mp.mpf(0)
    for a, b in zip(cuts[:-1], cuts[1:]):
        sa = prof(a) if a > -mp.inf else prof(prof.te)
        sb = prof(b)
        beta = prof.slope(a, b)
        if beta == 0:
            sm = prof((a + b) / 2) if a > -mp.inf else prof(b - 1)  # constant on (a, b): its value inside
            total += sm * (Th(b) - Th(a))
        else:
            total += sb * Th(b) - sa * Th(a) - beta * sg / v * (G(b) - G(a))
    return total


def path_integral(prof, pieces, t_arr, v):
    """pieces: [(P, Q, is_ray)], the last ending at the detector at t_arr."""
    out = mp.mpf(0)
    t = mp.mpf(t_arr)
    for P, Q, ray in reversed(pieces):
        if ray:
            out += piece_integral(prof, P, Q, t, v, ray=True)
        else:
            L = mp.sqrt((Q[0] - P[0]) ** 2 + (Q[1] - P[1]) ** 2)
            t = t - L / mp.mpf(v)
            out += piece_integral(prof, P, Q, t, v)
    return out


def li_F(prof, paths, t_arr, v, s_ref):
    ph = path_integral(prof, paths[0], t_arr, v) - path_integral(prof, paths[1], t_arr, v)
    st = path_integral(Prof(-1e300, 0, s_ref, t_emit=-1e300), paths[0], t_arr, v) - \
        path_integral(Prof(-1e300, 0, s_ref, t_emit=-1e300), paths[1], t_arr, v)
    return ph, st


def mixture(ph, w):
    ph, w = np.asarray(ph, float), np.asarray(w, float)
    w = w / w.sum()
    mean = float(np.sum(w * ph))
    acc = complex(np.sum(w * np.exp(1j * (ph - mean))))
    return mean + np.angle(acc), abs(acc)


def readings(prof, t_arr, s_ref):
    """The four literal readings for one arrival time (emission at 0), as fractions of s_ref."""
    te = mp.mpf(0)
    em = prof.raw(te)
    det = prof.raw(mp.mpf(t_arr))
    # no change: the static flux at the emission (a ramp in progress there: its value before the change)
    nc = prof.raw(te) if not (prof.R > 0 and prof.t0 < te < prof.t0 + prof.R) else mp.mpf(0)
    # flight average over [0, t_arr]
    T = mp.mpf(t_arr)

    def anti(t):  # the antiderivative of the unit ramp (a step when R = 0)
        if t <= prof.t0:
            return mp.mpf(0)
        if prof.R == 0:
            return t - prof.t0
        if t <= prof.t0 + prof.R:
            return (t - prof.t0) ** 2 / (2 * prof.R)
        return prof.R / 2 + (t - prof.t0 - prof.R)

    fa = prof.amp * (anti(T) - anti(mp.mpf(0))) / T
    return {"no_change": nc / s_ref, "detection": det / s_ref, "emission": em / s_ref, "flight_average": fa / s_ref}


# ------------------------------------------------------------------------------------------------ the build
def stream(path, pool=None):
    data = gzip.decompress(path.read_bytes())
    return [protocol.decode(m, pool=pool) for _o, m in protocol.iter_stream(data, len(protocol.MAGIC))]


def atlas_points(aid):
    folder = REC / "atlas" / aid
    man = json.loads(sorted(folder.glob("atlas.*.json"))[-1].read_text(encoding="utf-8"))
    pool = None
    if man.get("pool"):
        data = gzip.decompress((folder / man["pool"]["file"]).read_bytes())
        for _o, m in protocol.iter_stream(data, len(protocol.MAGIC)):
            pool = protocol.read_pool(m)
    shape = [len(c["values"]) for c in man["controls"]]
    for i, p in enumerate(man["points"]):
        vals = {c["param"]: c["values"][j] for c, j in zip(man["controls"], np.unravel_index(i, shape))}
        yield i, vals, man, stream(folder / p[0], pool)


B = __import__("r01_ab_switch_2d.engine.bench", fromlist=["Geometry"])
V0 = 2 * math.pi

print("A. the scaled bench: the stored line integral and readings against the closed form")
worst = {"F_li": 0.0, "V_li": 0.0, "readings": 0.0}
for aid in ("switch", "ramp", "real"):
    for i, vals, man, msgs in atlas_points(aid):
        fam, blobs = [(m, b) for m, b in msgs if m.get("type") == "family"][0]
        sz = {"10": 10.0, "5": 5.0, "2.5": 2.5}.get(vals.get("packet", "5"), 5.0) if aid == "switch" else \
            (2.5 if aid == "real" else 5.0)
        d = float(vals["slits"]) if aid == "real" else 8.0
        s1 = float(vals["flux_q"]) if "flux_q" in vals else 0.25
        geo = B.Geometry(2.0, d, 2.0, 30.0, 8.0, sz, 0.2, edge=0.2, lead=4.5)
        g = geo.grid(geo.h)
        zL = float(g.axes[1][int(np.argmin(np.abs(g.axes[1] - geo.L)))])
        t_pass, dv = geo.t_pass, geo.d / V0
        paths = ([((-d / 2, -1.0), (-d / 2, 0.0), True), ((-d / 2, 0.0), (0.0, zL), False)],
                 [((d / 2, -1.0), (d / 2, 0.0), True), ((d / 2, 0.0), (0.0, zL), False)])
        tb = np.asarray(blobs["t_bins"], float)
        w = np.asarray(blobs["w"], float)
        xs = list(B.RAMPS_DV) if aid == "ramp" else list(B.SWITCHES_DV)
        dF, dV, dR = [], [], []
        for k, x in enumerate(xs):
            if aid == "ramp":
                tau = x * dv
                prof = Prof(t_pass - tau / 2, tau, s1)
            else:
                prof = Prof(t_pass + x * dv, 0, s1)
            ph, st = zip(*(li_F(prof, paths, t, V0, s1) for t in tb))
            ph = np.array([float(p) for p in ph])
            st = np.array([float(s) for s in st])
            Fm, Vm = mixture(ph, w)
            Fm /= float(np.mean(st))
            per = 1.0 / abs(s1)
            Fs = fam["F_li"][k]
            dF.append(abs(math.remainder(Fm - Fs, per)))
            dV.append(abs(Vm - fam["V_li"][k]))
            rd = [readings(prof, t, s1) for t in tb]
            for name in ("no_change", "detection", "emission", "flight_average"):
                Fb = np.array([float(r[name]) for r in rd])
                fm, _ = mixture(2 * math.pi * s1 * Fb, w)
                dR.append(abs(fm / (2 * math.pi * s1) - fam["readings"][name][k]))
        worst["F_li"] = max(worst["F_li"], max(dF))
        worst["V_li"] = max(worst["V_li"], max(dV))
        worst["readings"] = max(worst["readings"], max(dR))
        print(f"  {aid} point {i} {vals}: z_L {zL:.3f}, {len(tb)} bins; max |F_li - closed form| {max(dF):.2e} "
              f"(mod 1/s1), |V_li - closed form| {max(dV):.2e}, readings {max(dR):.2e}")
print(f"  worst: F_li {worst['F_li']:.2e}, V_li {worst['V_li']:.2e}, readings {worst['readings']:.2e} (the stored "
      f"values are float32/7 digits: ~1e-7 is agreement)")

print("\nB. the real interferometers")
LI = __import__("lfphys.theories.approx.ab_line_integral", fromlist=["shift"])
S = __import__("lfphys.core.quantum.schrodinger_nd", fromlist=["ramp"])
real = [(m, b) for _i, _v, _man, msgs in atlas_points("real") for m, b in msgs if m.get("type") == "real"][0]
frames = [m for _i, _v, _man, msgs in atlas_points("real") for m, _ in msgs if m.get("type") == "frame"][:12]
n, nd = real[0]["n"], real[0]["nd"]
D = np.asarray(real[1]["delays"], float).reshape(n, nd)
Lc = np.asarray(real[1]["li"], float).reshape(n, nd)
combos = []
for sid, *_ in B.REAL_SETUPS:
    for sw in B.REAL_SWITCHES:
        st = B.real_setup(sid)
        combos.append((B.REAL_SWITCHES[sw][1] / st["half"], sid, sw, st))
combos.sort(key=lambda c: c[0])
print(f"{'k':>2s} {'set-up':10s} {'switch':6s} {'|li - closed| at the 161':>24s} {'built gap (nc, det, em, fa)':>34s}"
      f" {'dense sup (nc, det, em, fa)':>34s}  argmax delays of the dense sup, ns")
for k, (ratio, sid, sw, st) in enumerate(combos):
    rise = B.REAL_SWITCHES[sw][1]
    d, ls, ld, v = st["d"], st["Ls"], st["Ld"], st["v"]
    paths = ([((0.0, -ls), (-d / 2, 0.0), False), ((-d / 2, 0.0), (0.0, ld), False)],
             [((0.0, -ls), (d / 2, 0.0), False), ((d / 2, 0.0), (0.0, ld), False)])
    t_d = st["t_d"]

    def F_closed(t0):
        ph, stt = li_F(Prof(t0, rise, 1.0), paths, t_d, v, 1.0)
        return float(ph / stt)

    built = np.array([F_closed(t0) for t0 in D[k]])
    err = float(np.max(np.abs(built - Lc[k])))
    # dense delays: the built range, and windows about the emission (0), the passage and the detection
    lo, hi = D[k, 0], D[k, -1]
    win = 3 * rise + 20 * st["half"]
    grid = set(np.linspace(lo, hi, args.dense).tolist())
    for c in (0.0, st["t_p"], t_d):
        for x in np.linspace(c - rise - win, c + win, args.dense):
            if lo <= x <= hi:
                grid.add(float(x))
    grid = np.array(sorted(grid))
    Fd = np.array([F_closed(t0) for t0 in grid])
    sup, at = [], []
    for name in ("no_change", "detection", "emission", "flight_average"):
        r = np.array([float(readings(Prof(t0, rise, 1.0), t_d, 1.0)[name]) for t0 in grid])
        j = int(np.argmax(np.abs(Fd - r)))
        sup.append(abs(Fd[j] - r[j]))
        at.append(grid[j] * 1e9)
    fm = frames[k]["meas"]
    gb = [fm[f"gap_{x}"] for x in ("no_change", "detection", "emission", "flight_average")]
    print(f"{k:2d} {sid:10s} {sw:6s} {err:24.2e} " + " ".join(f"{x:8.4g}" for x in gb) + "  " +
          " ".join(f"{x:8.4g}" for x in sup) + "   " + ", ".join(f"{x:.4g}" for x in at))
    # the engine's own function at the dense grid's argmax delays: the curve's function is right, its sampling is not
    if max(abs(a - b) for a, b in zip(gb, sup)) > 0.02:
        for name, t0ns in zip(("no_change", "detection", "emission", "flight_average"), at):
            t0 = t0ns * 1e-9
            p = S.ramp(float(t0), rise, 0.0, 1.0)
            fe = LI.shift(p, st["paths"], t_d, v, 1.0, t_emit=0.0)
            re = LI.reading(name, p, 0.0, t_d, 1.0)
            print(f"     the engine at t0 = {t0ns:.5g} ns: F_LI {fe:.6f}, {name} {re:.6f}, difference {fe - re:+.6f} "
                  f"(closed form F {F_closed(t0):.6f})")
