# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""PW3: the numbers of r03's README bullets and the W3-2 statements recomputed from a build (a recordings folder).
Usage: python3 pw3_bullets.py --build /build2"""
import argparse
import importlib.util
import math

ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument("--build", required=True)
a = ap.parse_args()
spec = importlib.util.spec_from_file_location("t", "/lf/visualizations/r03_sorkin_plate_2d/tests/r03_tables.py")
T = importlib.util.module_from_spec(spec)
spec.loader.exec_module(T)
B = a.build


def e0(q):
    return T._e0(q)


def mx(vals):
    v = [abs(x) for x in vals if x is not None]
    return max(v) if v else None


def rng(xs):
    xs = [x for x in xs if x is not None]
    return f"{min(xs):.3g}–{max(xs):.3g}" if xs else "—"


cl = {tuple(l): q for l, q in T.points(B, "closing")}
print("== Closing a slit")
for w in ("r25", "r5", "black"):
    for c in ("plug", "other", "front", "back"):
        q = cl[(w, c)]
        j = e0(q)
        con = q["connected"]
        print(f"  {w:5s} {c:5s} kn0 {q['kn0']:+.4e} ± {q.get('err_near0')} kn_max {q['kn_max']:.4e} far max "
              f"{mx(q['kf_max'])} curve max {max(abs(v) for v in q['curve']['kmax']):.4e} kf0(E0) {q['kf0'][j]} "
              f"cAB/cA {None if con['AB'][j] is None else con['AB'][j] / con['A'][j]} leak "
              f"{None if con['0'][j] is None else con['0'][j] / con['A'][j]} t_end {q['leftover']['t_end']} "
              f"x_norm {q['norm']['x']} share {q['norm']['share']} res {q['res_far0']}/{q['res_far']}")
refl = [("r25", "front"), ("r25", "back"), ("r5", "front"), ("r5", "back")]
near_ratio = [cl[(w, c)]["kn_max"] / cl[(w, "plug")]["kn_max"] for w, c in refl]
far_ratio = [mx(cl[(w, c)]["kf_max"]) / mx(cl[(w, "plug")]["kf_max"]) for w, c in refl]
print("  masks/own plug, reflecting: near", [f"{r:.1f}" for r in near_ratio], "far", [f"{r:.1f}" for r in far_ratio])
print("  masks kn_max", rng([cl[k]["kn_max"] for k in refl]), "far", rng([mx(cl[k]["kf_max"]) for k in refl]))
pl = [("r25", "plug"), ("r5", "plug")]
print("  reflecting plugs kn_max", rng([cl[k]["kn_max"] for k in pl]), "far", rng([mx(cl[k]["kf_max"]) for k in pl]))


def ratio(q, num):
    j = e0(q)
    c = q["connected"]
    return None if c[num][j] is None else c[num][j] / c["A"][j]


print("  masks cAB/cA", rng([ratio(cl[k], "AB") for k in refl]), "plugs", rng([ratio(cl[k], "AB") for k in pl]),
      "leak masks", rng([ratio(cl[k], "0") for k in refl]))
for c in ("front", "back"):
    q = cl[("black", c)]
    print(f"  black {c}: kn_max {q['kn_max']:.3e} = {q['kn_max'] / cl[('black', 'plug')]['kn_max']:.1f} x its plug; "
          f"leak {ratio(q, '0')}; far shown at {sum(v is not None for v in q['kf0'])} of {len(q['kf0'])} (kf0), "
          f"{sum(v is not None for v in q['kf_max'])} (kf_max)")
print("  t_end masks", rng([cl[k]["leftover"]["t_end"] for k in cl if k[1] in ("front", "back") and k[0] != "black"]),
      "plugs (own, other)", rng([cl[k]["leftover"]["t_end"] for k in cl if k[1] in ("plug", "other")]))
s1 = cl[("r25", "plug")]
cv = s1["curve"]
i_min = min(range(len(cv["k0"])), key=lambda n: cv["k0"][n])
i_max = max(range(len(cv["k0"])), key=lambda n: cv["k0"][n])
print(f"  S1 curve k0 min {cv['k0'][i_min]:.3e} at {cv['E'][i_min]}, max {cv['k0'][i_max]:.3e} at {cv['E'][i_max]}; "
      f"kf0(E0) {s1['kf0'][e0(s1)]}; kint0 {s1.get('kint0')}; parseval {s1.get('parseval')}")
d = s1["dist"]
signs = sum(1 for n in range(1, len(d["k0"])) if (d["k0"][n] > 0) != (d["k0"][n - 1] > 0))
print(f"  S1 dist: L {d['L']}; k0 {[f'{v:.3g}' for v in d['k0']]}; sign changes {signs}; |k0| max/min "
      f"{max(abs(v) for v in d['k0']) / min(abs(v) for v in d['k0']):.1f}; x_norm {d.get('x_norm')}")
print("== Wall")
wl = {tuple(l): q for l, q in T.points(B, "wall")}
for v0 in ("1.5", "2.5", "3.5", "5"):
    print(f"  V0 {v0}: far max over w {rng([mx(wl[(v0, w)]['kf_max']) for w in ('0.8', '1.6', '3.2')])}")
print("  kn0 range", rng([q["kn0"] for q in wl.values()]))
for k, q in wl.items():
    print(f"  {k}: kn0 {q['kn0']:+.4e} x_norm {q['norm']['x']} share {q['norm']['share']} kn_max {q['kn_max']:.4e} "
          f"leak {ratio(q, '0')} t_end {q['leftover']['t_end']}")
for v0 in ("1.5", "2.5", "3.5", "5"):
    f = [mx(wl[(v0, w)]["kf_max"]) for w in ("0.8", "1.6", "3.2")]
    f = [x for x in f if x is not None]
    print(f"  V0 {v0}: thickness spread {(max(f) - min(f)) / min(f) * 100:.1f} %")
print("== Width")
wd = T.points(B, "width")
for (sz,), q in wd:
    km = q["kf_max"]
    shown = [n for n in range(len(km)) if km[n] is not None]
    rat = [km[n] / q["thin"][n] for n in shown]
    print(f"  a {sz}: kn_max {q['kn_max']:.3e} far max {mx(km)} ratio {rng(rat)} ({len(shown)} of {len(km)}) "
          f"x_norm {q['norm']['x']} share {q['norm']['share']} far_share min {min(q['norm']['far_share'])}")
print("== Window")
wn = {tuple(l): q for l, q in T.points(B, "window")}
for aw in ("0.5", "1", "2"):
    row = []
    for vb in ("0", "0.6", "1", "1.5", "2", "3", "4.5"):
        q = wn[(vb, aw)]
        j = e0(q)
        pairs = (q["groups"]["looped_pairs"][j] / q["eps0"][j]) if (q["groups"]["looped_pairs"][j] is not None and
                                                                      q["eps0"][j] is not None) else None
        row.append((vb, ratio(q, "B"), mx(q["kf_max"]), q["kn_max"], pairs, q["norm"]["x"]))
    print(f"  width {aw}:", [(r[0], None if r[1] is None else f"{r[1]:.3g}", None if r[2] is None else f"{r[2]:.3g}",
                             f"{r[3]:.3g}", None if r[4] is None else f"{r[4]:.3g}", r[5]) for r in row])
print("== the normaliser (W3-2): points with a dark centre, shares")
dark, shares = [], []
for aid in ("closing", "width", "wall", "window"):
    for lab, q in T.points(B, aid):
        if abs(q["norm"]["x"]) > 1e-9:
            dark.append((aid, lab, q["norm"]["x"]))
        if q["norm"]["share"] < 0.9999:
            shares.append(q["norm"]["share"])
        fs = [s for s in q["norm"]["far_share"]]
        if min(fs) < 0.9999:
            print(f"  far share {aid} {lab}: min {min(fs)}; theta of the central max {set(q['norm']['theta'])}")
print(f"  dark centres {len(dark)}: {dark}")
print(f"  central max below the core's largest value at {len(shares)} points: {min(shares):.3f}–{max(shares):.3f}")
