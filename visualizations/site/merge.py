# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Put the parts of the split worlds together (``site/plan.py``'s ``SPLIT``; STATUS V57 (g), option C): CI's build job
downloads every part's artifact into a folder of its own and merges them here into the recordings folder that
``site/build.py`` reads.

    python3 site/merge.py --parts DIR --out DIR [--world W ...]

``--parts DIR`` holds one folder per part, as ``actions/download-artifact`` lands the artifacts ``part-<world>.<part>``
without ``merge-multiple`` (``DIR/<artifact>/<world>/``; the folders' names do not matter), each made by
``site/part.py``: a world's recordings part (its index lists the recordings and no atlas) or one of its atlas parts (its
index lists that atlas and no recording). For every world of ``SPLIT`` and every other world found in DIR (or only those
named by ``--world``) it writes ``--out/<world>/``: the recordings part's files and index, with ``atlases`` the atlas
parts' entries in the registry's order and their folders ``atlas/<atlas>/``, and ``made`` the latest of the entries'
(as ``site/record.py`` writes it). That is what one job of the whole world (``site/record.py --world W``) makes; only
the fields that differ between any two builds differ: ``made`` (the index's and every entry's) and ``cpu_s`` (every
entry's).

A world is not written, and the exit code is 1, when a part is missing (its recordings, or an atlas the registry asks
for), when one is there twice (in two folders, or the world already in ``--out``: a whole world's artifact too), when a
part is not one (a world's folder with recordings and atlases, or with several atlases, or with another world's
index), when a part was made by other code than this (the index's ``version``, ``recorder``, ``recorder_hash`` or
``code_hash``, or an entry's key, is not this code's plan), when a file is missing, of another size or of other content,
or is not named by its index, and when the world's recordings and atlases together are over the world's target
(``sitelib.BUDGET``): ``site/record.py`` thins the recordings while the whole world is over it, which a recordings part,
recorded without its atlases, cannot do. The other worlds are written. Exit code 0 when every world was merged.

A file's content is checked as far as the files record it (review RFC, RFC-3): a recording against its index entry's
size and sha256; an atlas's base, pool and points against their sizes and the base's and the pool's sha256 in the
manifest, and every file of the atlas, the manifest included, against the first 8 hex digits of its sha256 that its
content-addressed name carries (``atlas.<hash8>.json``, ``base.<hash8>.lfpt.gz``, ``pool.<hash8>.lfpt.gz``,
``p<i>.<hash8>.lfpt.gz``: ``site/atlas.py``), so a changed point or manifest passes only if it keeps those 32 bits.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import plan as P  # noqa: E402
import sitelib as L  # noqa: E402

from lfviz import registry  # noqa: E402

ATLAS_DIR = "atlas"  # site/atlas.py's folder of a world's atlases
SAME = ("world", "version", "recorder", "recorder_hash", "code_hash")  # an index's fields every part shares
#: an atlas file's content-addressed name (site/atlas.py): its kind, the first 8 hex digits of its sha256, its extension
_HASH8 = re.compile(r"(?:atlas|base|pool|p\d+)\.([0-9a-f]{8})\.(?:json|lfpt\.gz)")


@dataclass
class Part:
    """One world's folder in one part's folder: its recordings (``atlas`` None) or one atlas."""
    folder: Path  # <parts>/<artifact>/<world>
    world: str
    index: dict
    atlas: str | None

    @property
    def name(self) -> str:
        return f"{self.folder.parent.name}/{self.folder.name}"


def _log(*a):
    print(*a, file=sys.stderr, flush=True)


def find_parts(parts: Path) -> tuple[list[Part], dict[str, list[str]], list[str]]:
    """Every part under ``parts`` (``parts/<artifact>/<world>/index.json``); the problems of a world's folder that is
    not a part, by world (that world is then not merged); the other problems."""
    found, bad, problems = [], {}, []
    for d in sorted(p for p in Path(parts).iterdir()) if Path(parts).is_dir() else []:
        if not d.is_dir():
            problems.append(f"{d.name}: a file where a part's folder is expected")
            continue
        for w in sorted(d.iterdir()):
            where = f"{d.name}/{w.name}"
            if not w.is_dir():
                problems.append(f"{where}: a file where a world's folder is expected")
                continue
            idx = L.read_index(d, w.name)
            recs, atl = (idx.get("recordings") or [], idx.get("atlases") or []) if idx else ([], [])
            if idx is None:
                bad.setdefault(w.name, []).append(f"{where}: no readable index.json")
            elif idx.get("world") != w.name:
                bad.setdefault(w.name, []).append(f"{where}: its index is of the world {idx.get('world')!r}")
            elif recs and not atl:
                found.append(Part(w, w.name, idx, None))
            elif not recs and len(atl) == 1:
                found.append(Part(w, w.name, idx, str(atl[0].get("id"))))
            else:
                bad.setdefault(w.name, []).append(
                    f"{where}: not a part ({len(recs)} recordings and {len(atl)} atlases; a part holds the recordings "
                    f"and no atlas, or one atlas and no recording)")
    return found, bad, problems


def _files_of_recordings(part: Part) -> tuple[list[str], list[str]]:
    """The recordings part's files (each checked: there, its size and sha256 as its entry says) and the problems."""
    names, problems = [], []
    for e in part.index["recordings"]:
        f = part.folder / str(e.get("file", ""))
        if not f.is_file():
            problems.append(f"{part.name}: {e.get('file')} is named in its index but missing")
            continue
        if f.stat().st_size != e.get("bytes_gz") or L.sha256_file(f) != e.get("sha256"):
            problems.append(f"{part.name}: {e.get('file')} is not the file its index names (size or sha256)")
            continue
        names.append(f.name)
    return names, problems


def _other_content(folder: Path, man: dict, names: list[str]) -> list[str]:
    """The files of an atlas (``names``, in ``folder``) whose content is not what they record: the 8 hex digits of the
    sha256 in every name (``_HASH8``), the full sha256 of the base and the pool in the manifest."""
    sha = {n: L.sha256_file(folder / n) for n in names}
    bad = [n for n in names if not (m := _HASH8.fullmatch(n)) or sha[n][:8] != m.group(1)]
    return bad + [man[k]["file"] for k in ("base", "pool") if man.get(k) and man[k]["file"] not in bad
                  and sha.get(man[k]["file"]) != man[k].get("sha256")]


def _files_of_atlas(part: Part) -> tuple[list[str], list[str]]:
    """An atlas part's files relative to the world's folder (the manifest, the base, the pool and every point it names,
    each of its size, ``sitelib.atlas_files_ok``, and of the content its name and the manifest record,
    ``_other_content``) and the problems."""
    e = part.index["atlases"][0]
    if not L.atlas_files_ok(part.folder.parent, part.world, e):
        return [], [f"{part.name}: atlas {part.atlas}: a file of it is missing or of another size"]
    man_rel = Path(str(e["file"]))
    if man_rel.parts[:2] != (ATLAS_DIR, part.atlas) or len(man_rel.parts) != 3:
        return [], [f"{part.name}: atlas {part.atlas}: its manifest {e['file']} is not in {ATLAS_DIR}/{part.atlas}/"]
    man = json.loads((part.folder / man_rel).read_text(encoding="utf-8"))
    names = [man["base"]["file"]] + [p[0] for p in man["points"] if p and p[0]] \
        + ([man["pool"]["file"]] if man.get("pool") else []) + [man_rel.name]
    other = _other_content(part.folder / man_rel.parent, man, names)
    if other:
        return [], [f"{part.name}: atlas {part.atlas}: {', '.join(other)}: not the content its name or the manifest "
                    f"records (sha256)"]
    return [str(man_rel.parent / n) for n in names], []


def _strays(part: Part, named: list[str]) -> list[str]:
    """The files of a part's world folder that its index does not name (a whole world's job leaves none)."""
    keep = set(named) | {"index.json"}
    return [str(f.relative_to(part.folder)) for f in sorted(part.folder.rglob("*"))
            if f.is_file() and str(f.relative_to(part.folder)) not in keep]


def merge_world(vid: str, parts: list[Part], out: Path, bad: list[str] | None = None) -> list[str]:
    """Merge one world's parts into ``out/<world>/`` (written only when there is no problem; ``bad``: the problems of
    its folders that are not parts, ``find_parts``); the problems."""
    try:
        plan = L.planned_world(vid)
    except KeyError:
        return [f"{vid}: no such world"]
    problems = list(bad or [])
    if (Path(out) / vid).exists():
        problems.append(f"{vid}: already in {out} (a whole world's recordings as well as its parts)")
    recs = [p for p in parts if p.atlas is None]
    if len(recs) != 1:
        problems.append(f"{vid}: its recordings part is missing" if not recs else
                        f"{vid}: its recordings are in {len(recs)} parts ({', '.join(p.name for p in recs)})")
    planned_atl = [a["id"] for a in plan["atlases"]]
    by_atlas = {}
    for p in parts:
        if p.atlas is not None:
            by_atlas.setdefault(p.atlas, []).append(p)
    for aid in planned_atl:
        got = by_atlas.get(aid, [])
        if len(got) != 1:
            problems.append(f"{vid}: the part of its atlas {aid!r} is missing" if not got else
                            f"{vid}: its atlas {aid!r} is in {len(got)} parts ({', '.join(p.name for p in got)})")
    for aid in by_atlas:
        if aid not in planned_atl:
            problems.append(f"{vid}: a part of the atlas {aid!r}, which the registry does not ask for")
    if problems:
        return problems
    rec = recs[0]
    atl = [by_atlas[aid][0] for aid in planned_atl]
    # every part made by this code: the index's fields as the plan gives them, every entry with its planned key
    want = {"world": vid, "version": plan["version"], "recorder": L.RECORDER_VERSION,
            "recorder_hash": plan["recorder_hash"], "code_hash": plan["code_hash"]}
    for p in [rec, *atl]:
        diff = [f for f in SAME if p.index.get(f) != want[f]]
        if diff:
            said = ", ".join(f"{f} {p.index.get(f)!r}, now {want[f]!r}" for f in diff)
            problems.append(f"{p.name}: made by other code ({said})")
    planned_rec = {r["id"]: r["key"] for r in plan["recordings"]}
    ids = [e.get("id") for e in rec.index["recordings"]]
    if ids != list(planned_rec):
        problems.append(f"{rec.name}: its recordings {ids} are not the registry's {list(planned_rec)}")
    problems += [f"{rec.name}: {e['id']}: key {e.get('key')}, now {planned_rec[e['id']]}"
                 for e in rec.index["recordings"]
                 if e.get("id") in planned_rec and e.get("key") != planned_rec[e["id"]]]
    planned_key = {a["id"]: a["key"] for a in plan["atlases"]}
    problems += [f"{p.name}: atlas {p.atlas}: key {p.index['atlases'][0].get('key')}, now {planned_key[p.atlas]}"
                 for p in atl if p.index["atlases"][0].get("key") != planned_key[p.atlas]]
    files = {}
    names, probs = _files_of_recordings(rec)
    files[rec.name], problems = names, problems + probs
    for p in atl:
        names, probs = _files_of_atlas(p)
        files[p.name], problems = names, problems + probs
    if problems:
        return problems
    for p in [rec, *atl]:
        problems += [f"{p.name}: {f} is not named by its index" for f in _strays(p, files[p.name])]
    entries = rec.index["recordings"]
    atl_entries = [p.index["atlases"][0] for p in atl]
    total = sum(int(e.get("bytes_gz") or 0) for e in entries + atl_entries)
    target = L.BUDGET["world"][0]
    if total > target:
        problems.append(f"{vid}: its recordings and atlases are {total / L.MB:.2f} MB, over the world's target of "
                        f"{target / L.MB:.0f} MB: site/record.py thins the recordings while the whole world is over "
                        f"it, which its recordings part, recorded without the atlases, could not do; record it whole "
                        f"(take it out of site/plan.py's SPLIT)")
    if problems:
        return problems
    # the index as site/record.py writes it: the recordings part's, its atlases the parts', «made» the latest
    index = dict(rec.index)
    index["atlases"] = atl_entries
    index["made"] = max([e.get("made") or "" for e in entries + atl_entries] or [rec.index.get("made", "")])
    stage = Path(out) / f"{vid}.merge.tmp"
    if stage.exists():
        shutil.rmtree(stage)
    for p in [rec, *atl]:
        for n in files[p.name]:
            (stage / vid / n).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(p.folder / n, stage / vid / n)
    L.write_index(stage, vid, index)
    os.replace(stage / vid, Path(out) / vid)
    stage.rmdir()
    return []


def merge(parts_dir: Path, out: Path, worlds: list[str] | None = None, split=None) -> list[str]:
    """Merge the parts in ``parts_dir`` into ``out``: the worlds named, or every world of ``split`` (``plan.SPLIT``) and
    every world found; the problems (an empty list: every world merged)."""
    found, bad, problems = find_parts(parts_dir)
    split = P.SPLIT if split is None else split
    todo = list(dict.fromkeys(worlds if worlds else [*split, *sorted({p.world for p in found} | set(bad))]))
    Path(out).mkdir(parents=True, exist_ok=True)
    for vid in todo:
        probs = merge_world(vid, [p for p in found if p.world == vid], out, bad.get(vid))
        if probs:
            problems += probs
            _log(f"{vid}: NOT merged")
        else:
            idx = L.read_index(out, vid)
            _log(f"{vid}: merged: {len(idx['recordings'])} recordings, {len(idx['atlases'])} atlases")
    left = sorted(({p.world for p in found} | set(bad)) - set(todo))
    if left:
        _log(f"not merged (not asked for): {left}")
    return problems


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Merge the parts of the split worlds (site/plan.py SPLIT; STATUS V57 (g), "
                                             "option C) into a recordings folder, as one job of each whole world "
                                             "writes it.")
    ap.add_argument("--parts", required=True, help="one folder per part: DIR/<any name>/<world>/ (site/part.py's)")
    ap.add_argument("--out", required=True, help="the recordings folder the worlds are written into (DIR/<world>/)")
    ap.add_argument("--world", action="append", default=[], help="only this world (repeatable; default: every world "
                                                                  "of plan.SPLIT and every world found in --parts)")
    a = ap.parse_args(argv)
    worlds = [registry.resolve(w) for w in a.world] if a.world else None
    problems = merge(Path(a.parts), Path(a.out), worlds)
    for p in problems:
        _log(f"PROBLEM: {p}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
