# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review R-S12 processing (PA3): the ranges README §4–§6 quote, read off a private build of S12 (nothing recomputed):
over Explore «Pendulum» the history force's share and bound and the energy balance; over Explore «Resonance» every
check's worst (the harmonic balance, the settling, the power balance) and the disc's band; the refusals' texts and
hints; the atlases' and recordings' sizes and CPU from the index.

Usage (in the lfphys-viz image, PYTHONPATH as the server's): python3 built_ranges.py --rec <recordings folder>
[--out FILE]
"""
import argparse
import gzip
import json
from pathlib import Path

V = "s12_oscillations"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rec", required=True)
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    from lfviz import headless, protocol
    from lfphys.i18n import text_of
    rec = Path(a.rec) / V
    idx = json.loads((rec / "index.json").read_text(encoding="utf-8"))
    out = {"code_hash": idx.get("code_hash"), "recordings": {}, "atlases": {}}
    for r in idx.get("recordings") or []:
        out["recordings"][r["id"]] = {k: r.get(k) for k in ("key", "bytes_gz", "frames", "cpu_s", "file")}
    for at in idx.get("atlases") or []:
        mf = rec / at["file"]
        man = json.loads(mf.read_text(encoding="utf-8"))
        pool = headless.read_pool_file((mf.parent / man["pool"]["file"]).read_bytes()) if man.get("pool") else None
        pts = [p for p in man["points"]]
        sizes = [p[1] for p in pts if p and p[0]]
        info = {"points": len(pts), "built": len(sizes), "refused": len(pts) - len(sizes), "bytes_gz": at.get("bytes_gz"),
                "largest_kB": max(sizes) / 1e3 if sizes else None, "cpu_s": at.get("cpu_s"), "key": at.get("key"),
                "refusals": [{"text": text_of(x.get("text") if isinstance(x, dict) and "text" in x else x),
                              "hint": text_of(x.get("hint")) if isinstance(x, dict) and x.get("hint") else None}
                             for x in man.get("refusals") or []]}
        worst = {}
        hist = []
        for i, p in enumerate(pts):
            if not p or not p[0]:
                continue
            msgs = [protocol.peek_meta(m) for _o, m in protocol.iter_stream(gzip.decompress((mf.parent / p[0]).read_bytes()),
                                                                          len(protocol.MAGIC))]
            last = {}
            for m in msgs:
                if m.get("type") == "check":
                    v = m.get("value")
                    cid = m["id"].split(".")[0]
                    if isinstance(v, (int, float)) and not m.get("info"):
                        key = cid if m.get("rel") is None else cid + ".rel"
                        val = abs(m["rel"]) if m.get("rel") is not None else abs(v)
                        worst[key] = max(worst.get(key, 0.0), val)
                    last[m["id"]] = m
            if "history" in last:
                h = last["history"]
                hist.append({"i": i, "share_pct": h["note"]["a"]["b"], "bound": h["value"]})
        info["worst"] = worst
        if hist:
            info["history"] = {"n": len(hist), "share_min": min(x["share_pct"] for x in hist),
                               "share_max": max(x["share_pct"] for x in hist), "bound_min": min(x["bound"] for x in hist),
                               "bound_max": max(x["bound"] for x in hist), "above_2": sum(x["bound"] > 2 for x in hist),
                               "above_1_5": sum(x["bound"] > 1.5 for x in hist), "points": hist}
        out["atlases"][at["id"]] = info
    js = json.dumps(out, indent=1, ensure_ascii=False, default=str)
    if a.out:
        Path(a.out).write_text(js + "\n", encoding="utf-8")
    print(js[:4000])


if __name__ == "__main__":
    main()
