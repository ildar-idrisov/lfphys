# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review R-W (r01): read the world's private full build (recordings and atlases) and print every number the README,
the captions and the screens quote, for the comparison in REVIEW.md. Nothing is computed beyond arithmetic on the
stored values (the largest differences over a family, the arrival-weighted range of F(t_arr), the played time of a
message).

Usage (Docker, snapshot at /lf, the build's recordings folder at /rec):
    python read_build.py --rec /rec/r01_ab_switch_2d
"""
import argparse
import gzip
import json
import math
from pathlib import Path

import numpy as np

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--rec", default="/rec/r01_ab_switch_2d", help="the world's folder of a recordings build")
args = ap.parse_args()

from lfviz import protocol  # noqa: E402

REC = Path(args.rec)


def stream(path: Path, pool=None):
    data = gzip.decompress(path.read_bytes())
    out = []
    for _off, m in protocol.iter_stream(data, len(protocol.MAGIC)):
        out.append(protocol.decode(m, pool=pool))
    return out


def text(t):
    if isinstance(t, dict) and "$t" in t:
        return t["$t"] + (" " + json.dumps(t.get("a"), ensure_ascii=False) if t.get("a") else "")
    return str(t)


def fmt(x, n=6):
    return "None" if x is None else (f"{x:.{n}g}" if isinstance(x, (int, float)) else str(x))


idx = json.loads((REC / "index.json").read_text(encoding="utf-8"))
print(f"world {idx['world']}  code_hash {idx['code_hash']}  recorder_hash {idx['recorder_hash']}")

# ---------------------------------------------------------------------------------------------------------- recordings
for r in idx["recordings"]:
    msgs = stream(REC / r["file"])
    head = msgs[0][0]
    frames = [m for m, _ in msgs if m.get("type") == "frame"]
    print(f"\n=== recording {r['id']}: {r['frames']} frames, {r['bytes_gz']} B gz, cpu {r['cpu_s']} s, "
          f"checks {r['checks']}")
    t_of_frame = [f["t"] for f in frames]

    def played(t):
        """the played second of the first frame at or after the world time t (fps 10)."""
        for i, tf in enumerate(t_of_frame):
            if tf >= t * (1 - 1e-12):
                return i / r["fps"]
        return None

    for m, b in msgs:
        if m.get("type") == "caption":
            print(f"  caption at {m.get('at')} s (world t {m['t']:.4g}, played {played(m['t'])}): {text(m['text'])}")
    res = [m for m, _ in msgs if m.get("type") == "r01_result"]
    if res:
        rr = res[-1]
        print(f"  r01_result at world t {rr['t']:.4g} (played {played(rr['t'])} s): F {fmt(rr.get('F'))}, V/V0 "
              f"{fmt(rr.get('V_rel'))}, F_li {fmt(rr.get('F_li'))}, V_li {fmt(rr.get('V_li'))}, F_err "
              f"{fmt(rr.get('F_err'), 3)}, V_err {fmt(rr.get('V_err'), 3)}, F_static {fmt(rr.get('F_static'))}, "
              f"V_static_rel {fmt(rr.get('V_static_rel'))}")
        print("    readings: " + ", ".join(f"{k} F {v['F']:.4g} V {v['V_rel']:.4g}" for k, v in rr["readings"].items()))
        print("    leftover: " + ", ".join(f"{k} {v:.2e}" for k, v in rr["leftover"].items()))
    rows = []
    for m, b in msgs:
        if m.get("type") == "r01_bins":
            A = np.asarray(b["rows"], float).reshape(m["n"], len(m["cols"]))
            rows.append(A)
            cols = m["cols"]
    if rows:
        A = np.vstack(rows)
        c = {k: i for i, k in enumerate(cols)}
        w = A[:, c["w"]]
        ok = np.isfinite(A[:, c["F"]]) & (w > 0)
        wn = w[ok] / w[ok].sum()
        F = A[ok, c["F"]]
        Fl = A[ok, c["F_li"]]
        Vb = A[ok, c["V_rel"]]
        q = np.cumsum(wn)
        lo, hi = np.searchsorted(q, 0.05), np.searchsorted(q, 0.95)
        big = w[ok] >= 0.02 * w[ok].max()
        print(f"  F(t_arr): {ok.sum()} bins with weight; over the bins between the 5 % and 95 % of the arrivals: F "
              f"{F[lo]:.3f} -> {F[min(hi, len(F) - 1)]:.3f} (line integral {Fl[lo]:.3f} -> "
              f"{Fl[min(hi, len(F) - 1)]:.3f}); the bins drawn (w > 2 % of the largest): F {F[big].min():.3f} .. "
              f"{F[big].max():.3f}; V/V0 per bin over them {np.nanmin(Vb[big]):.3f} .. {np.nanmax(Vb[big]):.3f}")
    for m, _ in msgs:
        if m.get("type") == "check":
            print(f"  check {m['id']}: value {fmt(m.get('value'))} ref {fmt(m.get('ref'))} tol {fmt(m.get('tol'))} "
                  f"ok {m.get('ok')} info {m.get('info', False)}")
    print(f"  header default speed {head.get('default_speed')}; frames' world t {t_of_frame[0]:.3g} .. "
          f"{t_of_frame[-1]:.4g}; end {[m.get('reason') for m, _ in msgs if m.get('type') == 'end']}")

# ------------------------------------------------------------------------------------------------------------ atlases
for a in idx["atlases"]:
    folder = REC / "atlas" / a["id"]
    man = json.loads(sorted(folder.glob("atlas.*.json"))[-1].read_text(encoding="utf-8"))
    pool = None
    if man.get("pool"):
        data = gzip.decompress((folder / man["pool"]["file"]).read_bytes())
        for _off, m in protocol.iter_stream(data, len(protocol.MAGIC)):
            pool = protocol.read_pool(m)
    ctrl = man["controls"]
    print(f"\n=== atlas {a['id']}: key {man['key']}, {len(man['points'])} points, {man['bytes_gz']} B gz, checks "
          f"{man['checks']}, refusals {man['refusals']}; controls " +
          "; ".join(f"{c['param']} {c['values']}" for c in ctrl))
    shape = [len(c["values"]) for c in ctrl]
    for i, p in enumerate(man["points"]):
        vals = np.unravel_index(i, shape)
        lab = ", ".join(f"{c['param']}={c['values'][j]}" for c, j in zip(ctrl, vals))
        msgs = stream(folder / p[0], pool=pool)
        fam = [(m, b) for m, b in msgs if m.get("type") == "family"]
        frames = [m for m, _ in msgs if m.get("type") == "frame"]
        print(f"--- point {i} ({lab}): {p[1]} B gz, {len(frames)} frames")
        if fam:
            m, b = fam[0]
            hd = [x for x, _ in msgs if x.get("type") == "header"]
            vals_ax = None
            for f in frames:
                pass
            F, V, Fl, Vl = (np.array(m[k], float) for k in ("F", "V", "F_li", "V_li"))
            print(f"  F_static {m['F_static']}, V_static {m['V_static']}, F_err {m['F_err']}, V_err {m['V_err']}, "
                  f"comp {json.dumps(m['comp'])}")
            xs = [f["meas"].get("ts_dv", f["meas"].get("tau_dv")) for f in frames]
            print("  x (axis):  " + " ".join(f"{x:8.3g}" if x is not None else "   -    " for x in xs))
            print("  F:         " + " ".join(f"{x:8.5f}" for x in F))
            print("  F_li:      " + " ".join(f"{x:8.5f}" for x in Fl))
            print("  F - F_li:  " + " ".join(f"{x:8.4f}" for x in F - Fl))
            print("  V/V0:      " + " ".join(f"{x:8.5f}" for x in V))
            print("  V_li:      " + " ".join(f"{x:8.5f}" for x in Vl))
            for k, arr in m["readings"].items():
                arr = np.array(arr, float)
                print(f"  {k:15s}" + " ".join(f"{x:8.4f}" for x in arr) + f"   max|F - it| {np.max(np.abs(F - arr)):.4f}"
                      f" at x = {xs[int(np.argmax(np.abs(F - arr)))]}")
            j = int(np.argmax(np.abs(F - Fl)))
            print(f"  largest |F - F_li| {abs(F - Fl).max():.4f} at x = {xs[j]}; F - F_li there {F[j] - Fl[j]:+.4f}")
            if "curve_ts" in b:
                ts = np.asarray(b["curve_ts"], float)
                cl = np.asarray(b["c_F_li"], float)
                jump = np.flatnonzero(np.abs(np.diff(cl)) > 0.02)
                print(f"  the line integral's curve: {len(ts)} switch times {ts[0]:.3g} .. {ts[-1]:.3g} d/v; steps > 0.02 "
                      f"between neighbours at " + ", ".join(f"{ts[k]:.3g} -> {ts[k + 1]:.3g}: {cl[k]:.4f} -> "
                                                              f"{cl[k + 1]:.4f}" for k in jump))
                for kk in ("no_change", "emission"):
                    c2 = np.asarray(b["c_F_" + kk], float)
                    jj = np.flatnonzero(np.abs(np.diff(c2)) > 0.5)
                    print(f"  the reading {kk}'s curve steps at " + ", ".join(f"{ts[k]:.3g} -> {ts[k + 1]:.3g}"
                                                                             for k in jj))
            fb = np.asarray(b["F_bins"], float).reshape(len(F), -1)
            print(f"  F_bins finite per run: {[int(np.isfinite(r).sum()) for r in fb]} of {fb.shape[1]}")
        for mm, bb in msgs:
            if mm.get("type") == "check":
                print(f"  check {mm['id']}: value {fmt(mm.get('value'))} ok {mm.get('ok')} info {mm.get('info', False)}")
        if a["id"] == "real":
            rl = [(mm, bb) for mm, bb in msgs if mm.get("type") == "real"][0]
            n, nd = rl[0]["n"], rl[0]["nd"]
            D = np.asarray(rl[1]["delays"], float).reshape(n, nd)
            hd = None
            for f in frames:
                me = f["meas"]
                print(f"  frame k {f.get('k')}: " + ", ".join(f"{kk} {vv}" for kk, vv in me.items()))
            print("  delay grid step per combo (ns): " + ", ".join(f"{(D[k, 1] - D[k, 0]) * 1e9:.3g}" for k in range(n)))
