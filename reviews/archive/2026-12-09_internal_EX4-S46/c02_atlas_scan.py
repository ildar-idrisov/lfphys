# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""C02 (review R-S4b): S46's built recordings and atlases read back (no recomputation).

The built set is mounted read-only at /rec (``REC=<folder> ./drun.sh …``: the implementers' build of 2026-12-09, made
with the world's code hash it records; this script says whether that hash is the working tree's).

(a) every check message of every point: per check id the count, the failures, and the smallest margin tol − |value|
    (as a fraction of tol) — the checks a CPU with other rounding (CI's runners) could tip; the points where the air
    ring's period check became an information (Q below 3, ``Ring.second_method``);
(b) the Watch captions (``viz.WATCH``) against the recordings' own frames: the free ring's swing after one and ten
    periods, the iron ring's first and last periods and its loss split, the transformer's three primary currents;
(c) the README's ways read off the atlas as the instruments read them: way 1 (774.6 Hz, 1 µF, 10 Ω), way 5, way 7 (the
    iron's Δt₅/5 along the ring), way 9, way 10, way 11;
(d) the sizes per atlas and in all, and the CPU seconds the manifests record.

Run: REC=<built recordings> ./drun.sh c02 python /lf/reviews/2026-12-09_internal_EX4-S46/c02_atlas_scan.py
"""
import argparse
import gzip
import itertools
import json
import math
from collections import defaultdict
from pathlib import Path

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--rec", default="/rec", help="the built recordings folder (default /rec)")
a = ap.parse_args()

from lfviz import headless, registry  # noqa: E402
from s46_oscillating_circuit import viz as VZ  # noqa: E402

V = "s46_oscillating_circuit"
root = Path(a.rec) / V
idx = json.loads((root / "index.json").read_text(encoding="utf-8"))
print(f"built with code hash {idx['code_hash']}; the working tree's code hash {registry.code_hash(V)}")


def grid(man):
    cs = man["controls"]
    return [dict(zip([c["param"] for c in cs], v)) for v in itertools.product(*[c["values"] for c in cs])]


def points(aid):
    e = next(x for x in idx["atlases"] if x["id"] == aid)
    mf = root / e["file"]
    man = json.loads(mf.read_text(encoding="utf-8"))
    pool = headless.read_pool_file((mf.parent / man["pool"]["file"]).read_bytes()) if man.get("pool") else None
    out = []
    for g, p in zip(grid(man), man["points"]):
        msgs = headless.read_stream(gzip.decompress((mf.parent / p[0]).read_bytes()), pool=pool) if p and p[0] else None
        out.append((g, msgs))
    return e, man, out


# --- (a) checks -------------------------------------------------------------------------------------------------------
print("\n(a) checks per atlas: id, count, failed, informations, the smallest margin (tol − |value|)/tol")
ALL = {}
total_bytes = 0
for e in idx["atlases"]:
    aid = e["id"]
    ent, man, pts = points(aid)
    ALL[aid] = pts
    total_bytes += ent["bytes_gz"]
    stat = defaultdict(lambda: {"n": 0, "failed": 0, "info": 0, "margin": math.inf, "at": None})
    for g, msgs in pts:
        if msgs is None:
            continue
        for m, _b in msgs:
            if m.get("type") != "check":
                continue
            s = stat[m["id"]]
            s["n"] += 1
            if m.get("info"):
                s["info"] += 1
                continue
            if m.get("ok") is False:
                s["failed"] += 1
            tol, v = m.get("tol"), m.get("value")
            if tol and v is not None:
                x = abs(m["rel"]) if m.get("rel") is not None else abs(v)
                mg = (tol - x) / tol
                if mg < s["margin"]:
                    s["margin"], s["at"] = mg, (g, m.get("t"), x)
            if m["id"] == "closure":
                nt_ = m.get("note")
                args = (nt_.args if hasattr(nt_, "args") and not callable(nt_.args) else nt_.get("a", {})) \
                    if isinstance(nt_, dict) else {}
                nt = args.get("t")
                if nt is not None:
                    s.setdefault("tight", []).append(int(nt))
                    s.setdefault("loose", []).append(int(args.get("l")))
                    if int(nt) >= s.get("tmax", (0,))[0]:
                        s["tmax"] = (int(nt), g, m.get("t"), m.get("value"))
    print(f"  {aid}: {len(pts)} points, {ent['bytes_gz'] / 1e6:.3f} MB, cpu {ent['cpu_s']:.0f} s")
    for cid, s in sorted(stat.items()):
        at = s["at"]
        print(f"    {cid:14s} n {s['n']:5d} failed {s['failed']} info {s['info']:3d}  smallest margin "
              f"{s['margin']:.4f}" + (f"  (|x| {at[2]:.6g} at {at[0]}, t {at[1]})" if at else ""))
        if s.get("tight"):
            from collections import Counter
            print(f"      tight periods used: {sorted(Counter(s['tight']).items())}; loose: max {max(s['loose'])}; "
                  f"the most tight periods {s['tmax'][0]} at {s['tmax'][1]}, f {s['tmax'][2]}, closure {s['tmax'][3]}")
rec_bytes = sum(r["bytes_gz"] for r in idx["recordings"])
cpu = sum(e["cpu_s"] for e in idx["atlases"]) + sum(r["cpu_s"] for r in idx["recordings"])
print(f"  atlases {total_bytes / 1e6:.3f} MB + recordings {rec_bytes / 1e6:.3f} MB = "
      f"{(total_bytes + rec_bytes) / 1e6:.3f} MB; CPU {cpu:.0f} s = {cpu / 3600:.2f} h (the build's host)")

# the air rings whose period check became an information
print("\n  the Free oscillations points whose period check is an information (Q < 3 or fewer than 3 crossings):")
for g, msgs in ALL["explore"]:
    for m, _b in msgs or []:
        if m.get("type") == "check" and m["id"] == "period_ac" and m.get("info"):
            print(f"    {g}: value {m['value']}, ref {m['ref']}, rel {m['rel']}")


def frames(msgs):
    return [m for m, _b in msgs if m.get("type") == "frame"]


def recording(rid):
    r = next(x for x in idx["recordings"] if x["id"] == rid)
    return headless.read_stream((root / r["file"]).read_bytes())


# --- (b) the Watch captions -------------------------------------------------------------------------------------------
print("\n(b) the Watch captions against the recordings")
W = VZ.WATCH
fr = [m for m, _b in recording("free") if m.get("type") == "frame"]
ms = [f["meas"] for f in fr if "meas" in f]
T_last = [m.get("T_last") for m in ms if m.get("T_last")]
print(f"  free: T_last {T_last[0]:.7g} … {T_last[-1]:.7g} s (1/T {1 / T_last[-1]:.2f} Hz; caption f {W['free']['f']})")
import numpy as np  # noqa: E402
rows = np.concatenate([np.asarray(b["s"], float).reshape(-1, 3) for m, b in recording("free")
                       if m.get("type") == "scope" and b and "s" in b])
t_s, ch1 = rows[:, 0], rows[:, 1]
T0 = T_last[-1]
for n, key in ((1, "U1"), (10, "U10")):
    w = (t_s > (n - 0.25) * T0) & (t_s < (n + 0.25) * T0)
    print(f"  free: CH1's largest sample within ±T/4 of t = {n} T: {ch1[w].max():.4f} V (caption {W['free'][key]})")
fr = [m for m, _b in recording("iron") if m.get("type") == "frame"]
ms = [f["meas"] for f in fr if "meas" in f]
Ts = []
for m in ms:
    if m.get("T_last") and (not Ts or m["T_last"] != Ts[-1]):
        Ts.append(m["T_last"])
print(f"  iron: the periods from zero crossings as the frames show them: {[round(x * 1e3, 2) for x in Ts]} ms "
      f"(captions T0 {W['iron']['T0']}, T1 {W['iron']['T1']})")
last = ms[-1]
q = {k: last.get(k) or 0.0 for k in ("Q_cu", "Q_hyst", "Q_eddy", "Q_cap", "Q_R")}
tot = sum(q.values())
print("  iron: the loss split at the recording's end: " + ", ".join(f"{k} {v / tot * 100:.1f} %" for k, v in q.items())
      + f" (captions hyst {W['iron']['hyst']}, eddy {W['iron']['eddy']}, cu {W['iron']['cu']}); left "
        f"{(last.get('W_C') or 0) + (last.get('W_L') or 0):.4g} µJ of {tot + (last.get('W_C') or 0) + (last.get('W_L') or 0):.4g}")
msgs = recording("transformer")
ws = []
for m, _b in msgs:
    if m.get("type") == "frame":
        ws.append(m["meas"])
seen = []
for m in ws:
    key = (m.get("ratio"), m.get("I1"))
    if key not in seen:
        seen.append(key)
print(f"  transformer: (U₂/U₁, I₁) per world: {seen} (captions {W['transformer']})")

# --- (c) the ways -----------------------------------------------------------------------------------------------------


def at_point(aid, **want):
    for g, msgs in ALL[aid]:
        if all(g.get(k) == v for k, v in want.items()):
            return msgs
    raise KeyError(want)


def near(frs, f):
    return min(frs, key=lambda x: abs(x["meas"]["f"] - f))["meas"]


print("\n(c) the README's ways on the atlas")
p1 = {vm: frames(at_point("lab.rlc", cap="1.0", res="10.0", vmp=vm, clp="return")) for vm in ("R", "coil", "C", "all")}
f_res = max(p1["all"], key=lambda x: x["meas"].get("I_am") or 0)["meas"]["f"]
parts = [near(p1[v], f_res)["U_vm"] for v in ("R", "coil", "C")]
print(f"  way 1: at {f_res} Hz: {parts} sum {sum(parts):.4g} V, across all three {near(p1['all'], f_res)['U_vm']} V "
      f"(README 0.45 + 7.93 + 9.28 = 17.7 V against 1.64 V)")
far = frames(at_point("lab.rlc", cap="1.0", res="10.0", vmp="C", clp="far"))
nf = near(far, f_res)
print(f"  way 5: clip at the far end, {f_res} Hz: I {near(p1['C'], f_res)['I']:.4g} → {nf['I']:.4g} A; the voltmeter "
      f"across C {nf.get('U_vm')} (note: {json.dumps((next(x for x in far if x['meas']['f'] == nf['f']).get('meas_note') or {}).get('U_vm'))[:120]})")
for chg in ("10.0", "2.0"):
    frs = frames(at_point("lab.period", cap="10.0", cr="closed", chg=chg))
    t5 = [x["meas"]["dt5"] / 5 * 1e3 for x in frs]
    print(f"  way 7, iron 10 µF {chg} V: Δt₅/5 along the ring {t5[0]:.3f} … {t5[-1]:.3f} ms ({len(t5)} positions), "
          f"resolution {frs[0]['meas']['dt_err'] / 5 * 1e3:.3f} ms")
m9 = frames(at_point("transformer", pri="562_18", sec="562_13", yoke="True", ld="open") if any(
    g.get("yoke") == "True" for g, _ in ALL["transformer"]) else at_point("transformer", pri="562_18", sec="562_13", ld="open"))
print(f"  way 9: I₁ {m9[-1]['meas']['I1']:.4g} A, B̂ {m9[-1]['meas']['B_hat']:.4g} T (README 1.036 A, 0.464 T)")
for v1p in ("coil", "supply"):
    m = frames(at_point("lab.ratio", pri="562_13", sec="562_13", ld="r1", v1p=v1p))[-1]["meas"]
    print(f"  way 10 ({v1p}): U₁ {m['U1_vm']} ± {m['U1_vm_err']} V, I₁ {m['I1_am']} A, U₂/U₁ "
          f"{m['U2_vm'] / m['U1_vm']:.4f}")
m = frames(at_point("lab.ratio", pri="562_13", sec="562_15", ld="open", v1p="coil"))[-1]["meas"]
print(f"  way 11: U₂ {m['U2_vm']} V (README 41.7 V)")
