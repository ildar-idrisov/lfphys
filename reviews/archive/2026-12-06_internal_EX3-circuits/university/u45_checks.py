"""The checks every built u45 point reports (largest value per check id over the atlas), to see how close each
passed check is to its tolerance (Tellegen's 3 % in the converter, the steady state's residual)."""
import contextlib, io, sys
sys.path.insert(0, "/lf/reviews/archive/2026-12-06_internal_EX3-circuits/university")
with contextlib.redirect_stdout(io.StringIO()):
    from u45_soft_table import atlas
for aid in ("soft", "inverter", "transformer", "lab.inductances"):
    man, pts = atlas(aid)
    worst = {}
    for combo, msgs in pts.items():
        if msgs is None:
            continue
        for m, _ in msgs:
            if m["type"] != "check" or m.get("value") is None:
                continue
            v = abs(m["value"]); cid = m["id"]
            if cid not in worst or v > worst[cid][0]:
                worst[cid] = (v, m.get("tol"), combo, m.get("ok"), m.get("info"))
    print(f"== {aid}")
    for cid, (v, tol, combo, ok, info) in sorted(worst.items()):
        print(f"  {cid:20s} largest |value| {v:.4g}  tol {tol}  ok {ok} info {info}  at {combo}")
