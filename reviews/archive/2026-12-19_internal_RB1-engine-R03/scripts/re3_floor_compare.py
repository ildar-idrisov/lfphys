"""Review R-E3 (2026-12-19): the far-field floor comparisons, with kappa_far computed by this script's own few lines
(a direct sum over the line with its own raised-cosine taper, no engine function), on F3's stored runs (/f3runs, the
step's ``f3/runs``, read-only) and on the review's runs (/work/runs, ``re3_floor_runs.py``).

  (1) consistency: this script's kappa_far(0, E0) against F3's printed numbers (r03_floor_runs.txt);
  (2) F3's resolution claim (<= 5e-7 over |theta| <= 30 deg, E 0.9..1.1 E0, smooth faces) over wider bands: E 0.8..1.2
      (the band F3 recommends the world show) and |theta| <= 45, 60 deg;
  (3) the reproduction of W1 / F1 (quadratic faces, the low face moved by lambda/8) on this host, bit for bit or not;
  (4) the dose test: quadratic faces of half the Born reflection (4 E0 over 12 lambda) against 2 E0 over 6 lambda, the
      low face moved by lambda/8 in both: d_q12 = s d_q6 with s = 0.5 predicted (first order in the face's r);
  (5) the world's smooth faces on W1's front1 geometry (a mask 1 lambda before the closed slit): the low face moved by
      lambda/8, against F3's S1 numbers;
  (6) the distance route at one energy (line 0 propagated by ``line_spectrum.line_flux``) against line 1 recorded 2.5
      lambda further, over the zero padding, and the default pad = 2 at the screen L = 8;
  (7) the time step: F3's G0 at E0 dt = 0.1 against E0 dt = 0.05; (8) with E0 dt = 0.025, the order and a Richardson
      estimate of the dt = 0.1 run's error.

Usage: python re3_floor_compare.py [--f3 /f3runs] [--mine /work/runs]
"""
from __future__ import annotations

import argparse
import json
import math
import os

import numpy as np

K0 = 2 * math.pi
CONFIGS = ["ABC", "AB", "BC", "AC", "A", "B", "C", "0"]
SIGN = {"ABC": 1, "AB": -1, "BC": -1, "AC": -1, "A": 1, "B": 1, "C": 1, "0": -1}


def load(d, name):
    p = os.path.join(d, name + ".npz")
    if not os.path.exists(p):
        return None
    return np.load(p), json.load(open(os.path.join(d, name + ".json")))


def taper(x, half, width):
    s = np.minimum(x + half, half - x)
    return np.where(s <= 0, 0.0, np.where(s >= width, 1.0, np.sin(0.5 * math.pi * np.clip(s, 0, width) / width) ** 2))


def kappa_far(run, th_deg, line=0, width=4.0, span=None):
    """kappa_far[E, theta] = eps(theta) / P_ABC(0) per energy; P ~ cos^2 theta |sum w F e^{-i k sin(theta) x}|^2."""
    z, meta = run
    p = meta["params"]
    x = z["x"]
    half = p["X"] - p["abs_w"] if span is None else span
    w = taper(x, half, width)
    th = np.radians(np.concatenate([[0.0], np.asarray(th_deg, float)]))
    Es = z["energies"]
    out = np.empty((Es.size, th.size - 1))
    for i, e in enumerate(Es):
        k = K0 * math.sqrt(e)
        ph = np.exp(-1j * np.outer(k * np.sin(th), x))
        P = {c: (np.cos(th) * np.abs(ph @ (w * z[f"F{line}_{c}"][i]))) ** 2 for c in CONFIGS}
        eps = sum(SIGN[c] * P[c] for c in CONFIGS)
        out[i] = eps[1:] / P["ABC"][0]
    return Es, out


def band_max(Es, d, th, e_lo, e_hi, th_max):
    m = (Es >= e_lo - 1e-9) & (Es <= e_hi + 1e-9)
    t = np.abs(th) <= th_max + 1e-9
    return float(np.max(np.abs(d[np.ix_(m, t)])))


def at(Es, kf, th, e=1.0, t=0.0):
    return float(kf[int(np.argmin(np.abs(Es - e))), int(np.argmin(np.abs(th - t)))])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--f3", default="/f3runs")
    ap.add_argument("--mine", default="/work/runs")
    a = ap.parse_args()
    th = np.arange(-60.0, 60.5, 1.0)
    bands = [(0.9, 1.1, 30.0), (0.8, 1.2, 30.0), (0.9, 1.1, 45.0), (0.8, 1.2, 45.0), (0.9, 1.1, 60.0),
             (0.8, 1.2, 60.0)]
    hdr = "  ".join(f"E{lo:g}-{hi:g},|th|<={tm:g}" for lo, hi, tm in bands)
    cache = {}

    def kf(d, name):
        key = (d, name)
        if key not in cache:
            r = load(d, name)
            cache[key] = None if r is None else kappa_far(r, th)
        return cache[key]

    print("(1) this script's kappa_far(0, E0) [line 0, taper 4] against F3's printed value")
    printed = {"h8": -2.99760e-05, "fw_h8": -2.90363e-05, "W1": -1.25463e-05, "F1": 3.21097e-05, "G0": -1.45138e-05,
               "G1": -1.45770e-05, "H16": -1.45322e-05, "X32": -1.45360e-05}
    for n, v in printed.items():
        r = kf(a.f3, n)
        if r is not None:
            Es, k = r
            print(f"   {n:6s} mine {at(Es, k, th):+.5e}   F3 {v:+.5e}   diff {at(Es, k, th) - v:+.1e}")

    print("(2) smooth faces: max |d kappa_far| against G0 over wider bands (F3's claim: <= 5e-7 for E 0.9-1.1, |th| <= 30)")
    print(f"   {'run':6s} " + hdr)
    base = kf(a.f3, "G0")
    for n in ("G1", "G2", "G3", "G4", "H10", "H12", "H16", "Z2", "Z10", "P6", "XW1", "XW4", "X32", "T15"):
        r = kf(a.f3, n)
        if r is None or base is None:
            continue
        Es, k = r
        d = k - base[1]
        print(f"   {n:6s} " + "  ".join(f"{band_max(Es, d, th, lo, hi, tm):19.2e}" for lo, hi, tm in bands))
    if base is not None:
        Es, k = base
        print("   G0's own max |kappa_far| in the same bands: " + "  ".join(
            f"{band_max(Es, k, th, lo, hi, tm):.2e}" for lo, hi, tm in bands))
        # where |kappa_far| < 5e-6 in G0 (the threshold): how much of the (theta, E) plane
        m = (Es >= 0.8) & (Es <= 1.2)
        small = np.abs(k[m][:, np.abs(th) <= 30]) < 5e-6
        print(f"   G0: fraction of (|th| <= 30, E 0.8-1.2) points with |kappa_far| < 5e-6: {small.mean():.3f}")

    print("(3) reproduction of F3's W1 and F1 on this host (CPUs 12-15)")
    for mine, theirs in (("q6_W1", "W1"), ("q6_F1", "F1")):
        rm, rt = load(a.mine, mine), load(a.f3, theirs)
        if rm is None or rt is None:
            print(f"   {mine}: not available")
            continue
        same = all(np.array_equal(rm[0][key], rt[0][key]) for key in rt[0].files)
        diff = max(float(np.max(np.abs(rm[0][key] - rt[0][key]))) for key in rt[0].files if key.startswith("F0_"))
        print(f"   {mine} against F3's {theirs}: every array bit for bit equal: {same}; max |F0 difference| {diff:.1e}")

    print("(4) the dose test (quadratic faces; the low face moved by lambda/8 in each pair)")
    q6 = (kf(a.mine, "q6_W1"), kf(a.mine, "q6_F1"))
    if q6[0] is None or q6[1] is None:
        q6 = (kf(a.f3, "W1"), kf(a.f3, "F1"))
        print("   (q6 pair from F3's stored W1, F1)")
    q12 = (kf(a.mine, "q12_base"), kf(a.mine, "q12_F1"))
    if q6[0] is not None and q12[0] is not None and q12[1] is not None:
        Es = q6[0][0]
        d6 = q6[1][1] - q6[0][1]
        d12 = q12[1][1] - q12[0][1]
        for lo, hi, tm in ((0.9, 1.1, 30.0), (0.8, 1.2, 30.0), (0.8, 1.2, 60.0)):
            m = (Es >= lo - 1e-9) & (Es <= hi + 1e-9)
            t = np.abs(th) <= tm + 1e-9
            u, v = d6[np.ix_(m, t)].ravel(), d12[np.ix_(m, t)].ravel()
            s = float(u @ v / (u @ u))
            res = float(np.sqrt(np.mean((v - s * u) ** 2)) / np.sqrt(np.mean(v ** 2)))
            corr = float(np.corrcoef(u, v)[0, 1])
            print(f"   E {lo}-{hi}, |th| <= {tm:g}: max|d6| {np.max(np.abs(u)):.2e}, max|d12| {np.max(np.abs(v)):.2e};"
                  f" least-squares d12 = s d6: s = {s:.3f} (predicted 0.500), corr {corr:.4f}, rms residual / rms d12 "
                  f"{res:.3f}")
        print(f"   at (0, E0): d6 {at(Es, d6, th):+.3e}, d12 {at(Es, d12, th):+.3e}, ratio {at(Es, d12, th) / at(Es, d6, th):.3f}")
        print(f"   kappa_far(0, E0): q6 {at(Es, q6[0][1], th):+.5e}, q12 {at(Es, q12[0][1], th):+.5e}")
    else:
        print("   not available")

    print("(6) the distance route at one energy against a line recorded there: G0's line 0 (z_f = w/2 + 1.5) propagated "
          "to line 1 (w/2 + 4) by line_spectrum.line_flux (taper 4 on line 0, as F3's section 9), against line 1's own "
          "flux Im(F* dF) (recorded F and its order-16 derivative); kappa(x) = eps(x) / j_ABC(0), max |d kappa| over |x| <= 6")
    g0 = load(a.f3, "G0")
    if g0 is not None:
        from lfphys.core.quantum import line_spectrum as LS
        z, meta = g0
        x = z["x"]
        dzl = float(z["zf"][1] - z["zf"][0])
        w = LS.raised_cosine(x, x[0], x[-1], 4.0)
        m = np.abs(x) <= 6.0
        i0 = int(np.argmin(np.abs(x)))
        Es = z["energies"]
        pads = (2, 4, 16, 64, 256)
        print(f"   dz = {dzl:.3f};  E/E0  max|kappa|  " + "  ".join(f"pad {q:<5d}" for q in pads)
              + "  (pad 256 vs pad 64: the pad's share)")
        for i in range(0, Es.size, 10):
            k = K0 * math.sqrt(Es[i])
            jd = {c: np.imag(np.conj(z[f"F1_{c}"][i]) * z[f"dF1_{c}"][i]) for c in CONFIGS}
            kd = sum(SIGN[c] * jd[c] for c in CONFIGS) / jd["ABC"][i0]
            row, kp = [], {}
            for q in pads:
                jp = {c: LS.line_flux(z[f"F0_{c}"][i] * w, x[1] - x[0], k, dzl, q) for c in CONFIGS}
                kp[q] = sum(SIGN[c] * jp[c] for c in CONFIGS) / jp["ABC"][i0]
                row.append(float(np.max(np.abs(kp[q] - kd)[m])))
            print(f"   {Es[i]:5.3f}  {np.max(np.abs(kd)[m]):.3e}  " + "  ".join(f"{v:9.2e}" for v in row)
                  + f"  ({float(np.max(np.abs(kp[256] - kp[64])[m])):.1e})")
        # the module's default pad (2) at the screen L = 8 (dz = 5.75 from line 0), against pad 512, as F3's section 9
        print("   the default pad = 2 at the screen L = 8 from line 0 (dz = 5.75), max |d kappa| over |x| <= 6 against pad 512:")
        for i in range(0, Es.size, 20):
            k = K0 * math.sqrt(Es[i])
            kq = {}
            for q in (2, 512):
                jp = {c: LS.line_flux(z[f"F0_{c}"][i] * w, x[1] - x[0], k, 8.0 - float(z["zf"][0]), q) for c in CONFIGS}
                kq[q] = sum(SIGN[c] * jp[c] for c in CONFIGS) / jp["ABC"][i0]
            print(f"     E/E0 {Es[i]:.2f}: max|kappa| {np.max(np.abs(kq[512])[m]):.2e}, pad 2 error "
                  f"{float(np.max(np.abs(kq[2] - kq[512])[m])):.2e}")

    print("(5) smooth faces (power 4, 8 lambda, 4 E0) on front1 (mask 1 lambda before the closed slit): low face +lambda/8")
    f0, f1 = kf(a.mine, "s4f_G0"), kf(a.mine, "s4f_G1")
    if f0 is not None and f1 is not None:
        Es, k0_ = f0
        d = f1[1] - k0_
        print(f"   kappa_far(0, E0) = {at(Es, k0_, th):+.5e}; max|kappa_far| (E 0.9-1.1, |th| <= 30) "
              f"{band_max(Es, k0_, th, 0.9, 1.1, 30.0):.3e}")
        print(f"   {'':6s} " + hdr)
        print(f"   max|d| " + "  ".join(f"{band_max(Es, d, th, lo, hi, tm):19.2e}" for lo, hi, tm in bands))
        m = (Es >= 0.9 - 1e-9) & (Es <= 1.1 + 1e-9)
        t = np.abs(th) <= 30.0 + 1e-9
        rel = np.abs(d[np.ix_(m, t)]) / np.maximum(np.abs(k0_[np.ix_(m, t)]), 1e-30)
        print(f"   |d| / |kappa_far| over E 0.9-1.1, |th| <= 30: median {np.median(rel):.1e}, 90th percentile "
              f"{np.quantile(rel, 0.9):.1e}")
        small = np.abs(k0_[np.ix_(m, t)]) < 5e-6
        print(f"   points with |kappa_far| < 5e-6 there: {int(small.sum())} of {small.size}")
        print(f"   (S1 with the same faces, F3's G1 - G0: max|d| 7.4e-08 in the first band: the face's share does not grow "
              f"with kappa, here ~30 times larger)")
        for n in ("s4f_G0", "s4f_G1"):
            r = load(a.mine, n)
            print(f"   {n}: t_end {r[1]['t_end']:.4f}, max norm left "
                  f"{max(v['norm_left'] for v in r[1]['runs'].values()):.1e}")
    else:
        print("   not available")

    print("(7) the time step: F3's G0 (E0 dt = 0.1) against the same family at E0 dt = 0.05 (this review's s4_dt05)")
    g0, g05 = kf(a.f3, "G0"), kf(a.mine, "s4_dt05")
    if g0 is not None and g05 is not None:
        Es = g0[0]
        d = g05[1] - g0[1]
        print(f"   kappa_far(0, E0): dt 0.1 {at(Es, g0[1], th):+.5e}, dt 0.05 {at(Es, g05[1], th):+.5e}; "
              f"d(0, E0) {at(Es, d, th):+.2e}")
        print(f"   {'':6s} " + hdr)
        print(f"   max|d| " + "  ".join(f"{band_max(Es, d, th, lo, hi, tm):19.2e}" for lo, hi, tm in bands))
        for lo, hi, tm in ((0.9, 1.1, 30.0), (0.8, 1.2, 60.0)):
            mE = (Es >= lo - 1e-9) & (Es <= hi + 1e-9)
            mt = np.abs(th) <= tm + 1e-9
            dd, kk = np.abs(d[np.ix_(mE, mt)]), np.abs(g0[1][np.ix_(mE, mt)])
            ie, it = np.unravel_index(int(np.argmax(dd)), dd.shape)
            rel = dd / np.maximum(kk, 1e-30)
            small = kk < 1e-4
            print(f"   E {lo}-{hi}, |th| <= {tm:g}: the largest |d| {dd.max():.2e} at E/E0 {Es[mE][ie]:.3f}, theta "
                  f"{th[mt][it]:+.0f} where |kappa_far| = {kk[ie, it]:.2e}; |d|/|kappa_far|: median {np.median(rel):.1e}, "
                  f"95th percentile {np.quantile(rel, 0.95):.1e}; at the {int(small.sum())} points with |kappa_far| < 1e-4 "
                  f"the largest |d| is {(dd[small].max() if small.any() else float('nan')):.1e}")
        r05, r0 = load(a.mine, "s4_dt05"), load(a.f3, "G0")
        x = r0[0]["xg"]
        i0 = int(np.argmin(np.abs(x)))
        m = np.abs(x) <= 6.0
        kn = [sum(SIGN[c] * r[0][f"J_{c}"] for c in CONFIGS) / r[0]["J_ABC"][i0] for r in (r0, r05)]
        print(f"   kappa_near(0): dt 0.1 {kn[0][i0]:+.6e}, dt 0.05 {kn[1][i0]:+.6e}; max |d kappa_near| over |x| <= 6: "
              f"{float(np.max(np.abs(kn[1] - kn[0])[m])):.2e}; t_end {r0[1]['t_end']:.4f} / {r05[1]['t_end']:.4f}")
    else:
        print("   not available")

    print("(8) the order of the time step's error: E0 dt = 0.1 (F3's G0), 0.05, 0.025 (this review's s4_dt05, s4_dt025)")
    g025 = kf(a.mine, "s4_dt025")
    if g0 is not None and g05 is not None and g025 is not None:
        Es = g0[0]
        d1, d2 = g05[1] - g0[1], g025[1] - g05[1]
        for lo, hi, tm in ((0.9, 1.1, 30.0), (0.8, 1.2, 60.0)):
            mE = (Es >= lo - 1e-9) & (Es <= hi + 1e-9)
            mt = np.abs(th) <= tm + 1e-9
            u, v = d1[np.ix_(mE, mt)].ravel(), d2[np.ix_(mE, mt)].ravel()
            ratio = float(u @ v / (v @ v))
            # Richardson: kappa(dt) - kappa(0) ~ c dt^p; with p from the ratio, the error of the dt = 0.1 run
            p = math.log2(ratio) if ratio > 0 else float("nan")
            err01 = np.abs(g0[1] - (g025[1] + d2 / (2 ** p - 1)))[np.ix_(mE, mt)]
            kk = np.abs(g0[1][np.ix_(mE, mt)])
            print(f"   E {lo}-{hi}, |th| <= {tm:g}: max|k(0.1) - k(0.05)| {np.max(np.abs(u)):.2e}, max|k(0.05) - "
                  f"k(0.025)| {np.max(np.abs(v)):.2e}; least-squares ratio {ratio:.2f} (4 for second order) -> order "
                  f"{p:.2f}; the dt = 0.1 run's error (Richardson) max {err01.max():.1e}, at |kappa_far| < 1e-4 "
                  f"{err01[kk < 1e-4].max():.1e}")
        print(f"   kappa_far(0, E0): {at(Es, g0[1], th):+.5e} / {at(Es, g05[1], th):+.5e} / {at(Es, g025[1], th):+.5e}")
    else:
        print("   not available")


if __name__ == "__main__":
    main()
