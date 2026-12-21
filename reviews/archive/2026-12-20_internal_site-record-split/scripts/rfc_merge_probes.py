# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review RFC (CI record split): what site/merge.py does with parts its tests do not try, on the test world
``tests/site_worlds/s98_atlas_toy`` (recorded here whole and in parts, each in a process of its own), and what the
workflow's expressions make of the matrix's entries.

    python3 scripts/rfc_merge_probes.py --work DIR [--matrix out/plan_matrix.json]

Each probe copies the parts, changes one thing, merges (``merge.merge(..., split=())``) and prints whether the world was
written and the first problem. Then, for every entry of ``--matrix``: the cache key, the artifact name and the
container name the workflow's ``STEM``/``ARTIFACT`` expressions give (``matrix.part`` missing evaluates to an empty
string, GitHub's contexts reference), checked for uniqueness, for no key being a prefix of another (also against a
whole-world key of a split world), for upload-artifact's forbidden characters and for Docker's container-name rule.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

W = "s98_atlas_toy"


def sh(cmd, cwd, env):
    p = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True)
    return p.returncode, (p.stdout + p.stderr)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Probes of site/merge.py and of the workflow's names (review RFC).")
    ap.add_argument("--work", required=True, help="a scratch folder (emptied first)")
    ap.add_argument("--viz", default="/lf/visualizations", help="the visualizations folder")
    ap.add_argument("--matrix", default=None, help="site/plan.py --matrix's JSON (the names' checks)")
    a = ap.parse_args(argv)
    viz, work = Path(a.viz), Path(a.work)
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    env = dict(os.environ, LFVIZ_EXTRA=str(viz / "tests" / "site_worlds"), PYTHONDONTWRITEBYTECODE="1")
    os.environ["LFVIZ_EXTRA"] = env["LFVIZ_EXTRA"]
    sys.path.insert(0, str(viz / "site"))
    sys.path.insert(0, str(viz / "server"))
    import merge as MG  # noqa: PLC0415
    import plan as P  # noqa: PLC0415
    L = MG.L

    py = sys.executable
    rc, out = sh([py, "site/record.py", "--world", W, "--out", str(work / "whole")], viz, env)
    print(f"whole: rc {rc}")
    parts = P.parts_of(L.planned_world(W))
    for p in parts:
        rc, out = sh([py, "site/part.py", "--world", W, "--part", p, "--out", str(work / "parts" / f"part-{W}.{p}"),
                      "--jobs", "2"], viz, env)
        print(f"part {p}: rc {rc}")

    def probe(label, change):
        d = work / "probe"
        if d.exists():
            shutil.rmtree(d)
        shutil.copytree(work / "parts", d / "parts")
        note = change(d / "parts") or ""
        probs = MG.merge(d / "parts", d / "out", split=())
        written = (d / "out" / W / "index.json").is_file()
        print(f"- {label}: {'WRITTEN' if written else 'refused'}{' (' + note + ')' if note else ''}"
              + (f"; first problem: {probs[0]}" if probs else "; no problem"))

    def same_size_point(root):
        f = sorted((root / f"part-{W}.explore" / W / "atlas" / "explore").glob("p*.lfpt.gz"))[0]
        b = bytearray(f.read_bytes())
        b[len(b) // 2] ^= 0xFF
        f.write_bytes(bytes(b))
        return f"one byte of {f.name} flipped, its size kept"

    def same_size_base(root):
        f = next((root / f"part-{W}.throws" / W / "atlas" / "throws").glob("base.*.lfpt.gz"))
        b = bytearray(f.read_bytes())
        b[-5] ^= 0xFF
        f.write_bytes(bytes(b))
        return f"one byte of {f.name} flipped (its sha256 is in the manifest)"

    def unknown_atlas(root):
        d = root / f"part-{W}.lab.ticks"
        idx = json.loads((d / W / "index.json").read_text(encoding="utf-8"))
        shutil.copytree(d, root / "extra")
        e = idx["atlases"][0]
        old = e["id"]
        e["id"] = "zzz"
        e["file"] = e["file"].replace(f"atlas/{old}/", "atlas/zzz/")
        (root / "extra" / W / "atlas" / old).rename(root / "extra" / W / "atlas" / "zzz")
        (root / "extra" / W / "index.json").write_text(json.dumps(idx), encoding="utf-8")
        return "a sixth part, an atlas 'zzz' the registry does not ask for"

    def other_world_index(root):
        f = root / f"part-{W}.throws" / W / "index.json"
        idx = json.loads(f.read_text(encoding="utf-8"))
        idx["world"] = "u98_site_toy"
        f.write_text(json.dumps(idx), encoding="utf-8")
        return "a part's index names another world"

    def field(name, value):
        def change(root):
            f = root / f"part-{W}.recordings" / W / "index.json"
            idx = json.loads(f.read_text(encoding="utf-8"))
            idx[name] = value
            f.write_text(json.dumps(idx), encoding="utf-8")
            return f"the recordings part's {name} = {value!r}"
        return change

    def atlas_entry_field(name, value):
        def change(root):
            f = root / f"part-{W}.throws" / W / "index.json"
            idx = json.loads(f.read_text(encoding="utf-8"))
            idx["atlases"][0][name] = value
            f.write_text(json.dumps(idx), encoding="utf-8")
            return f"the throws part's atlas entry {name} = {value!r} (its key kept)"
        return change

    def manifest_elsewhere(root):
        d = root / f"part-{W}.throws" / W
        idx = json.loads((d / "index.json").read_text(encoding="utf-8"))
        e = idx["atlases"][0]
        src = d / e["file"]
        (d / "atlas" / "x").mkdir()
        shutil.copy(src, d / "atlas" / "x" / src.name)
        return "a copy of the manifest under atlas/x/ (a stray)"

    def file_not_folder(root):
        (root / "stray.txt").write_text("x", encoding="utf-8")
        return "a file beside the part folders"

    print("probes of site/merge.py (s98_atlas_toy, split=()):")
    probe("unchanged", lambda r: None)
    probe("same-size atlas point", same_size_point)
    probe("same-size atlas base", same_size_base)
    probe("atlas part the registry does not ask for", unknown_atlas)
    probe("index of another world", other_world_index)
    probe("version", field("version", "0"))
    probe("recorder", field("recorder", "0"))
    probe("recorder_hash", field("recorder_hash", "0" * 16))
    probe("made", field("made", "1999-01-01T00:00:00+00:00"))
    probe("atlas entry version", atlas_entry_field("version", "0"))
    probe("atlas entry code_hash", atlas_entry_field("code_hash", "0" * 12))
    probe("atlas entry points", atlas_entry_field("points", 999))
    probe("manifest copy elsewhere", manifest_elsewhere)
    probe("file among the parts", file_not_folder)

    # a part recorded into a folder that already holds the whole world (a local run of part.py)
    d = work / "reuse"
    shutil.copytree(work / "whole", d / "parts" / "p1")
    rc, out = sh([py, "site/part.py", "--world", W, "--part", "recordings", "--out", str(d / "parts" / "p1")], viz, env)
    idx = json.loads((d / "parts" / "p1" / W / "index.json").read_text(encoding="utf-8"))
    print(f"- part.py --part recordings into a folder holding the whole world: rc {rc}, its index then has "
          f"{len(idx['recordings'])} recordings and {len(idx['atlases'])} atlases (merge: "
          f"{(MG.merge(d / 'parts', d / 'out', split=()) or ['no problem'])[0]})")

    # merge's command line: no parts at all for a split world (every part job failed)
    rc, out = sh([py, "site/merge.py", "--parts", str(work / "none"), "--out", str(work / "cli"), "--world", W], viz,
                 env)
    print(f"- merge.py with no parts for {W}: rc {rc}; {out.strip().splitlines()[-1] if out.strip() else ''}")
    rc, out = sh([py, "site/merge.py", "--help"], viz, env)
    print(f"- merge.py --help: rc {rc}; part.py --help: rc {sh([py, 'site/part.py', '--help'], viz, env)[0]}")

    if a.matrix:
        print()
        print("the workflow's names for every matrix entry (STEM, ARTIFACT, cache key, container):")
        inc = json.loads(Path(a.matrix).read_text(encoding="utf-8"))["include"]
        keys, arts, names = [], [], []
        for e in inc:
            part = e.get("part") or ""  # a missing property is an empty string (contexts reference)
            stem = f"{e['world']}.{part}" if part else e["world"]
            arts.append(f"part-{e['world']}.{part}" if part else f"rec-{e['world']}")
            keys.append(f"rec-{stem}-{e['key']}")
            names.append(f"lf-rec-{stem}")
        whole_of_split = [f"rec-{w}-{k}" for w, k in {(e["world"], e["key"]) for e in inc if e.get("part")}]
        allk = keys + whole_of_split
        pref = [(x, y) for x in allk for y in allk if x != y and y.lower().startswith(x.lower())]
        bad_art = [n for n in arts if re.search(r'["\:<>|*?\r\n\\/]', n)]
        bad_name = [n for n in names if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]+", n)]
        print(f"  {len(inc)} entries; distinct keys {len(set(keys))}, artifacts {len(set(arts))}, containers "
              f"{len(set(names))}; prefix pairs (case-insensitive, with the split worlds' whole keys) {pref}; "
              f"artifact names with a forbidden character {bad_art}; container names not valid {bad_name}; "
              f"keys with a comma {[k for k in keys if ',' in k]}; longest key {max(map(len, keys))} chars; "
              f"part artifacts {sum(n.startswith('part-') for n in arts)}, matching 'rec-*' "
              f"{sum(n.startswith('rec-') for n in arts)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
