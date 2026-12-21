# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review R-W3 (RB1, world r03_sorkin_plate_2d): read back every built point and recording of a private build.

Reads ``<build>/r03_sorkin_plate_2d/index.json``, every atlas manifest and every point file (the stream messages'
metadata through ``lfviz.protocol``), and both Watch recordings; writes one JSON file with, per point, the control
values, the ``r03_point`` message's metadata (κ near and far, the connected amplitudes, the quality, the curve, the
distance curve, the leftover, the thresholds) and every check (id, value, ok, info), and per recording its
``r03_result`` messages, its checks and its header's species table. No computation of physics: a read-back.

Usage (in the lfphys-viz image, the repository on PYTHONPATH):
  python3 rw3_dump_build.py --build /build --out /work/runs/build_dump.json
"""
from __future__ import annotations

import argparse
import gzip
import itertools
import json
from pathlib import Path

W = "r03_sorkin_plate_2d"


def _msgs(path: Path):
    from lfviz import protocol
    data = gzip.decompress(path.read_bytes())
    return [protocol.peek_meta(m) for _off, m in protocol.iter_stream(data, len(protocol.MAGIC))]


def _clean(o):
    """JSON-safe: msgids rendered as their English text, tuples as lists."""
    if isinstance(o, dict):
        return {str(k): _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    if hasattr(o, "msgid"):
        try:
            return str(o)
        except Exception:  # noqa: BLE001 - a text that does not render is kept as its msgid
            return getattr(o, "msgid")
    return o


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--build", default="/build", help="the build's recordings folder (holds r03_sorkin_plate_2d/)")
    ap.add_argument("--out", required=True, help="the JSON file to write")
    a = ap.parse_args()
    folder = Path(a.build) / W
    idx = json.loads((folder / "index.json").read_text(encoding="utf-8"))
    out = {"code_hash": idx.get("code_hash"), "made": idx.get("made"), "atlases": {}, "recordings": {}}
    for at in idx.get("atlases") or []:
        man_file = folder / at["file"]
        man = json.loads(man_file.read_text(encoding="utf-8"))
        ctl = [(c["param"], c["values"]) for c in man["controls"]]
        combos = list(itertools.product(*[v for _p, v in ctl]))
        pts = []
        for i, p in enumerate(man["points"]):
            if not p:
                pts.append(None)
                continue
            msgs = _msgs(man_file.parent / p[0])
            pt = [m for m in msgs if m.get("type") == "r03_point"]
            hdr = [m for m in msgs if m.get("type") == "header"]
            checks = [{"id": m["id"], "value": m.get("value"), "ok": m.get("ok"), "info": m.get("info", False),
                       "tol": m.get("tol"), "note": m.get("note")} for m in msgs if m.get("type") == "check"]
            frames = [{"k": m.get("k"), "meas": m.get("meas"), "meas_note": m.get("meas_note")}
                      for m in msgs if "meas" in m]
            pts.append({"i": i, "values": dict(zip([q for q, _v in ctl], combos[i])), "file": p[0], "bytes": p[1],
                        "point": pt[0] if pt else None, "checks": checks, "frames": frames,
                        "header_r03": (hdr[0].get("r03") if hdr else None)})
        out["atlases"][at["id"]] = {"key": man.get("key"), "fixed": man.get("fixed"), "controls": ctl,
                                     "checks": man.get("checks"), "bytes_gz": man.get("bytes_gz"), "points": pts}
    for rec in idx.get("recordings") or []:
        msgs = _msgs(folder / rec["file"])
        res = [m for m in msgs if m.get("type") == "r03_result"]
        checks = [{"id": m["id"], "t": m.get("t"), "value": m.get("value"), "ok": m.get("ok"),
                   "info": m.get("info", False), "note": m.get("note")} for m in msgs if m.get("type") == "check"]
        hdrs = [m for m in msgs if m.get("type") == "header"]
        out["recordings"][rec["id"]] = {"key": rec.get("key"), "cpu_s": rec.get("cpu_s"), "bytes_gz": rec.get("bytes_gz"),
                                        "t_end": rec.get("t_end"), "results": res, "checks": checks,
                                        "headers": [h.get("r03") for h in hdrs]}
    Path(a.out).write_text(json.dumps(_clean(out), ensure_ascii=False, default=str), encoding="utf-8")
    n = sum(len(v["points"]) for v in out["atlases"].values())
    print(f"code_hash {out['code_hash']}; {n} points in {len(out['atlases'])} atlases; recordings "
          f"{list(out['recordings'])}; written {a.out}")


if __name__ == "__main__":
    main()
