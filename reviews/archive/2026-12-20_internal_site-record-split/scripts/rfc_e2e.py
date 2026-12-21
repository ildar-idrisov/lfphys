# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review RFC (CI record split): one world recorded whole and in parts as CI's record jobs run them, merged as the
build job merges them, and compared.

    python3 scripts/rfc_e2e.py --world u32_double_slit --work DIR [--jobs 2] [--worker-mem-gb 10]

From ``visualizations/`` (``--viz``), each command in a process of its own, as each CI job is one: ``site/record.py
--world W --out DIR/whole`` (the whole world's job), ``site/part.py --world W --part P --out DIR/parts/part-W.P`` for
every part of ``site/plan.py``'s ``parts_of`` (the layout ``actions/download-artifact`` gives a pattern without
``merge-multiple``), then ``site/merge.py --parts DIR/parts --out DIR/merged --world W``. Printed: each command's time
and exit code, the files that differ, and the index fields that differ (``made`` and ``cpu_s`` are expected to).
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path


def run(cmd: list[str], cwd: Path, log: Path) -> tuple[int, float]:
    t0 = time.monotonic()
    with open(log, "a", encoding="utf-8") as fh:
        fh.write(f"$ {' '.join(cmd)}\n")
        fh.flush()
        rc = subprocess.run(cmd, cwd=cwd, stdout=fh, stderr=subprocess.STDOUT).returncode
    return rc, time.monotonic() - t0


def files(folder: Path) -> dict[str, bytes]:
    return {str(f.relative_to(folder)): f.read_bytes() for f in sorted(folder.rglob("*")) if f.is_file()}


def diff_index(a, b, path="") -> list[str]:
    """Every path where two JSON values differ."""
    if isinstance(a, dict) and isinstance(b, dict):
        out = []
        if list(a) != list(b):
            out.append(f"{path or '/'}: keys {list(a)} vs {list(b)}")
        for k in a:
            if k in b:
                out += diff_index(a[k], b[k], f"{path}/{k}")
        return out
    if isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            return [f"{path}: {len(a)} vs {len(b)} items"]
        out = []
        for i, (x, y) in enumerate(zip(a, b)):
            out += diff_index(x, y, f"{path}[{i}]")
        return out
    return [] if a == b else [f"{path}: {a!r} vs {b!r}"]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="A world recorded whole and in parts as CI does, merged and compared "
                                             "(review RFC).")
    ap.add_argument("--world", required=True)
    ap.add_argument("--work", required=True, help="a scratch folder (emptied first)")
    ap.add_argument("--viz", default="/lf/visualizations", help="the visualizations folder")
    ap.add_argument("--jobs", default="2", help="--jobs of record.py and part.py (CI: 4)")
    ap.add_argument("--worker-mem-gb", default="10", help="as CI's record job")
    a = ap.parse_args(argv)
    viz, work = Path(a.viz), Path(a.work)
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    log = work / "commands.log"
    sys.path.insert(0, str(viz / "site"))
    sys.path.insert(0, str(viz / "server"))
    import plan as P  # noqa: PLC0415
    import sitelib as L  # noqa: PLC0415

    py = sys.executable
    mem = ["--worker-mem-gb", a.worker_mem_gb]
    rc, s = run([py, "site/record.py", "--world", a.world, "--out", str(work / "whole"), *mem, "--jobs", a.jobs],
                viz, log)
    print(f"whole: record.py rc {rc}, {s:.0f} s")
    parts = P.parts_of(L.planned_world(a.world))
    for p in parts:
        rc, s = run([py, "site/part.py", "--world", a.world, "--part", p, "--out",
                     str(work / "parts" / f"part-{a.world}.{p}"), *mem, "--jobs", a.jobs], viz, log)
        print(f"part {p}: part.py rc {rc}, {s:.0f} s")
    rc, s = run([py, "site/merge.py", "--parts", str(work / "parts"), "--out", str(work / "merged"),
                 "--world", a.world], viz, log)
    print(f"merge: rc {rc}, {s:.0f} s")
    w, m = work / "whole" / a.world, work / "merged" / a.world
    if not m.is_dir():
        print("merged world missing: see commands.log")
        return 1
    fw, fm = files(w), files(m)
    print(f"files: whole {len(fw)}, merged {len(fm)}; only in whole {sorted(set(fw) - set(fm))}; only in merged "
          f"{sorted(set(fm) - set(fw))}")
    print(f"files with other bytes (index.json aside): {[n for n in fw if n in fm and n != 'index.json' and fw[n] != fm[n]]}")
    d = diff_index(json.loads(fw["index.json"]), json.loads(fm["index.json"]))
    expected = [x for x in d if x.rsplit("/", 1)[-1].split(":")[0] in ("made", "cpu_s")]
    print(f"index: {len(d)} differences, {len(expected)} of them made/cpu_s; the others: {[x for x in d if x not in expected]}")
    idx = json.loads(fm["index.json"])
    print(f"merged: {len(idx['recordings'])} recordings, {len(idx['atlases'])} atlases, "
          f"{sum(e['bytes_gz'] for e in idx['recordings'] + idx['atlases']) / 1e6:.2f} MB; refused points "
          f"{[(e['id'], e['refused']) for e in idx['atlases']]}")
    st = set(L.status(work / "merged", L.planned_world(a.world)).values()) | \
        set(L.atlas_status(work / "merged", L.planned_world(a.world)).values())
    print(f"sitelib status of the merged world: {sorted(st)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
