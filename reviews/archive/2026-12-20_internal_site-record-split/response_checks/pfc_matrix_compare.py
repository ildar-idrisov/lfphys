# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Processing of review RFC: the matrix of this registry after processing against the review's (``out/plan_matrix.json``,
the tree as reviewed): the same entries in the same order, every whole world's entry unchanged (RFC-1: no whole world
re-keyed), every part's key its world's key plus ``.<part_hash>``; and the dry matrix's own checks (one line of JSON, no
cache key a prefix of another, one artifact name per entry).

    python3 response_checks/pfc_matrix_compare.py [--old ../out/plan_matrix.json] [--new plan_matrix_stale.json]
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def stem(e: dict) -> str:
    return f"{e['world']}.{e['part']}" if e.get("part") else e["world"]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="The processed matrix against the reviewed one (review RFC).")
    ap.add_argument("--old", default=str(HERE.parent / "out" / "plan_matrix.json"))
    ap.add_argument("--new", nargs="+", default=[str(HERE / "plan_matrix_stale.json"), str(HERE / "plan_matrix_all.json")])
    a = ap.parse_args(argv)
    old = json.loads(Path(a.old).read_text(encoding="utf-8"))["include"]
    ok = True
    for path in a.new:
        text = Path(path).read_text(encoding="utf-8")
        new = json.loads(text)["include"]
        stems = [stem(e) for e in new]
        keys = [f"rec-{s}-{e['key']}" for s, e in zip(stems, new)]
        prefix = [(x, y) for x in keys for y in keys if x != y and y.startswith(x)]
        parts = [e for e in new if e.get("part")]
        suffix = {e["key"].rsplit(".", 1)[1] for e in parts}
        print(f"{Path(path).name}: {text.count(chr(10))} line(s) of JSON, {len(new)} entries ({len(parts)} parts), "
              f"force {sorted({e['force'] for e in new})}, artifact names unique {len(set(stems)) == len(stems)}, "
              f"cache keys that are a prefix of another {len(prefix)}, longest cache key {max(map(len, keys))}, "
              f"part key suffixes {sorted(suffix)}")
        o = {(e["world"], e.get("part")): e for e in old}
        n = {(e["world"], e.get("part")): e for e in new}
        same_order = [(e["world"], e.get("part")) for e in old] == [(e["world"], e.get("part")) for e in new]
        whole = [k for k in o if k[1] is None and {**o[k], "force": None} != {**n.get(k, {}), "force": None}]
        part_ok = all(n[k]["key"] == f"{o[k]['key']}.{n[k]['key'].rsplit('.', 1)[1]}" and len(suffix) == 1
                      for k in o if k[1] is not None)
        print(f"  against the reviewed matrix: same entries {set(o) == set(n)}, same order {same_order}, whole worlds "
              f"differing (force aside) {whole}, every part's key = the reviewed key + '.<part hash>' {part_ok}")
        ok &= set(o) == set(n) and not whole and part_ok and not prefix and len(set(stems)) == len(stems)
    print("OK" if ok else "DIFFERENT")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
