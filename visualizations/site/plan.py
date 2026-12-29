# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""What the public site needs recorded: the recordings and the atlases of the screens (design of the start page §5.1;
design of 2026-11-14 §1.4).

    python3 site/plan.py [--recordings DIR]            a table: every (world, recording), its key and its state
    python3 site/plan.py --json [--recordings DIR]     the same as JSON
    python3 site/plan.py --matrix [--rerecord stale|all] [--recordings DIR]
                                                       the CI matrix: {"include": [{world, key, force} | {world, part,
                                                       key, force}]}

A recording's key is ``sha256(spec + recorder version + sitelib.recorder_hash() + registry.code_hash(world))``
(``sitelib.spec_key``; the recorder's hash covers ``record.py``, the image's locked dependencies and Dockerfile, and the
budgets that decide the thinning); its state
against a recordings folder is ``present`` (the index holds it with this key and its file), ``stale`` (held with another
key, or its file differs) or ``missing``. ``code_hash`` covers the world's folder, ``lfviz`` and the engine, so a change of
the engine makes every recording stale (accepted for v1, design §5.1).

An atlas's key is ``sitelib.atlas_key`` (its spec, ``ATLAS_VERSION``, the recorder's hash, the world's code hash) and its
state ``present``, ``stale`` or ``missing`` in the same way (``sitelib.atlas_status``). The matrix lists every world that
has recordings, with its world key (over its recordings' and atlases' keys): the CI's record job
restores ``rec-<world>-<key>`` from its cache and records only on a miss. ``--rerecord all`` sets ``force`` (the job
then records without looking at the cache); with ``--recordings`` and ``stale`` only the worlds not all present are
listed. The matrix is never empty: with nothing to list it holds one entry ``{"world": "", ...}`` that the job skips.

A world of ``SPLIT`` (STATUS V57 (g), option C) is recorded in parts: one entry ``{world, part, key, force}`` for
its recordings (``part`` ``recordings``) and one for each of its atlases (``part`` the atlas's id), every one with the
key ``<world key>.<part hash>`` (``part_key``: a part is recorded again exactly when its world would be, the
recordings' thinning counting the atlases' bytes, ``site/record.py``, and when ``site/part.py``, which sets an atlas
part's memory budget, changes: review RFC, RFC-1); the record job records a part with ``site/part.py``, caches it under
``rec-<world>.<part>-<key>`` and uploads it as ``part-<world>.<part>``, and the build job puts the parts together
(``site/merge.py``). Every other world keeps its one entry ``{world, key, force}`` with the world key. The entries are
ordered by ``MINUTES``, the longest first.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sitelib as L  # noqa: E402

#: the worlds recorded in parts (STATUS V57 (g), option C; framework step F-C, 2026-12-20): the record jobs of push run
#: 49668654829 (2026-12-16, every world recorded) took r01 127 min, r14 133 and u45 156 (the run's longest record job),
#: and r03 needs about 290-320 (its private build of 2026-12-20: 15.2 h of CPU × 0.32, its recordings in one process),
#: against the job's 340 minutes; a runner twice as slow (STATUS V55) would end u45 at ~310 and r03 not at all. In
#: parts their longest jobs are u45's «soft» (~130 min with the set-up), r03's «closing» (~105), r14's «geometry» (~85)
#: and r01's «Switch time» (~75). The next longest worlds stay whole: s46 67 min, s36 47 (each part costs a job's
#: set-up, 2-3 minutes on a miss), and s46's recordings and atlases (12.5 MB) are over the world's target, so its parts
#: could not be merged into what one job makes (``site/merge.py`` refuses that).
SPLIT = ("r01_ab_switch_2d", "r03_sorkin_plate_2d", "r14_long_circuit", "u45_power_electronics")

#: the minutes of the record jobs on CI, by ``<world>`` or ``<world>.<part>``: deploy run 52380122023 (2026-12-28, every
#: world recorded on new keys after an engine change), each job's wall less ~2 minutes of set-up, the whole worlds from
#: 2 minutes on (its record jobs ended 134 minutes after they started); a runner's speed varies: u45's «soft» took 154
#: minutes in deploy run 50713204486 (2026-12-21), 97 in 51594870183, 121 in 52173977043 and 97 in this one, r14's
#: «geometry» 79, 104, 82 and 80.
#: In run 50713204486 the record jobs ended 156 minutes after they started, bound by u45's «soft» alone; r03's parts took
#: 14–34 minutes, 2–7 times less than the estimates from its private builds (push run 49668654829 and those builds
#: gave the first table). Every part of a split world has a value (0: under a minute), and every key names an entry of
#: the matrix (``minutes_problems``, tested); a whole world not listed counts as 0 and keeps the registry's order after
#: the rest. Only the matrix's order uses them, the longest first: GitHub's docs say that the matrix's order is the order
#: in which its jobs are created (workflow syntax, ``jobs.<job_id>.strategy.matrix``) and that the order in which matrix
#: jobs run is not guaranteed (``jobs.<job_id>.outputs``); that they start in the matrix's order as ``max-parallel``
#: frees a slot was observed in run 49668654829 (strictly in order, u45 last, 26 minutes after the first), not
#: documented. By that run's minutes, with the four worlds split, the registry's order would end the record jobs ~227 minutes
#: after they start (u45's «soft» starting at ~98) and the longest first ~129 (u45's «soft» itself), at max-parallel 8
#: as at 20, with ~2 minutes to spare at 8 (the 44 jobs' ~996 job-minutes are ~125 per slot, and the last job besides
#: the longest ends at ~126, so a few more job-minutes make the slots, not the longest job, the bound); in another order
#: at most ~229 (2000 random orders; review RFC, RFC-7), every job still far within its 340 minutes. In run 52173977043
#: the 55 jobs took ~913 job-minutes, ~114 per slot, and ended with «soft» itself after 123.
#: In run 52380122023 they took ~1052, ~132 per slot, and ended after 134; u45's «inverter», at a ten times stricter
#: tolerance since 2026-12-28 (V61 (cl)), 56 minutes instead of 13 (twice the time on one computer; the rest is the
#: runner's: r12 took 20 minutes instead of 9 for the same bytes).
MINUTES = {
    "r01_ab_switch_2d.switch": 128, "u45_power_electronics.soft": 97, "r14_long_circuit.geometry": 80,
    "r14_long_circuit.circuit": 76, "s32_ac_filter": 57, "u45_power_electronics.inverter": 56,
    "r03_sorkin_plate_2d.closing": 51, "s46_oscillating_circuit": 48, "s36_lenses": 46, "r03_sorkin_plate_2d.wall": 36,
    "s34_mirrors": 32, "r01_ab_switch_2d.recordings": 24, "r01_ab_switch_2d.real": 22, "r03_sorkin_plate_2d.window": 22,
    "r12_double_slit_2d": 20, "r03_sorkin_plate_2d.width": 18, "s37_dispersion": 17, "r01_ab_switch_2d.ramp": 16,
    "u45_power_electronics.recordings": 15, "r03_sorkin_plate_2d.recordings": 9, "u45_power_electronics.transformer": 9,
    "s29_magnetic_field": 8, "s12_oscillations": 7, "s26_lamp_circuit": 6, "s38_wave_optics": 5, "s30_ampere_force": 4,
    "r14_long_circuit.recordings": 3, "s24_ohms_law": 3, "s31_induction": 3, "u37_bell_test": 3,
    "s04_circular_motion": 2, "s25_connections": 2, "s27_emf_internal_resistance": 2, "u32_double_slit": 2,
    "u34_orbits": 2, "u35_optics_bench": 2, "u43_optical_vortices": 2, "r14_long_circuit.lenz": 0,
    "u45_power_electronics.lab.inductances": 0,
}

RECORDINGS = "recordings"  # the part of a split world that holds its recordings (no atlas may have this id)
#: a split world's id and its parts' ids: they make cache keys and artifact names (no ``-``, so that no cache key is a
#: prefix of another: ``actions/cache`` restores a key's prefix-match when it finds no exact one)
_SAFE = re.compile(r"[a-z0-9_][a-z0-9_.]*")

#: the files besides the recorder's (``sitelib.RECORDER_FILES``, in every world's key) that decide a part's bytes:
#: ``part.py`` gives an atlas part the memory budget that the worlds' estimates read, so it decides which points are
#: refused (review RFC, RFC-1). A part's key covers them (``part_key``), so that a change of them records every part
#: again (a GitHub cache entry cannot be replaced, only a new key makes a new one) while the whole worlds' keys stay as
#: they are. ``merge.py`` is not in it: the build job runs it on every build from the parts, and nothing it makes is
#: cached.
PART_FILES = (Path(__file__).resolve().parent / "part.py",)


def plan(folder: Path | None) -> list[dict]:
    """[{world, version, code_hash, key, recordings: [{..., key, state}], atlases: [{..., key, state}]}] for every
    world with recordings."""
    out = []
    for vid in L.demo_worlds():
        p = L.planned_world(vid)
        st = L.status(folder, p) if folder is not None else {r["id"]: "missing" for r in p["recordings"]}
        for r in p["recordings"]:
            r["state"] = st[r["id"]]
        ast = L.atlas_status(folder, p) if folder is not None else {a["id"]: "missing" for a in p["atlases"]}
        for a in p["atlases"]:
            a["state"] = ast[a["id"]]
        out.append(p)
    return out


def parts_of(world: dict) -> list[str]:
    """A split world's parts (``SPLIT``): its recordings, then each of its atlases in the registry's order."""
    return [RECORDINGS] + [a["id"] for a in world.get("atlases") or []]


def stem(entry: dict) -> str:
    """A matrix entry's name in its cache key and artifact: ``<world>``, or ``<world>.<part>`` for a part."""
    return f"{entry['world']}.{entry['part']}" if entry.get("part") else entry["world"]


def part_hash(files=None) -> str:
    """The first 8 hex digits of the sha256 over ``PART_FILES`` (or ``files``), in their order."""
    h = hashlib.sha256()
    for f in PART_FILES if files is None else files:
        h.update(Path(f).read_bytes())
    return h.hexdigest()[:8]


def part_key(world_key: str, files=None) -> str:
    """A part's key in the matrix, the last field of its cache key: ``<world key>.<part_hash()>``."""
    return f"{world_key}.{part_hash(files)}"


def split_problems(worlds: list[dict], split=None) -> list[str]:
    """What is wrong with ``SPLIT`` against the plan of every world: a world that is not one with recordings, or has no
    atlas, or an id unfit for a cache key or an artifact's name (``_SAFE``), or an atlas called ``recordings``."""
    split = SPLIT if split is None else split
    by_id = {w["world"]: w for w in worlds}
    out = []
    for vid in split:
        w = by_id.get(vid)
        if w is None:
            out.append(f"plan.SPLIT names {vid!r}, not a world with recordings")
            continue
        if not w.get("atlases"):
            out.append(f"plan.SPLIT names {vid!r}, which has no atlas to record apart")
        for p in [vid] + parts_of(w)[1:]:
            if not _SAFE.fullmatch(p):
                out.append(f"plan.SPLIT: {vid!r}: {p!r} is not fit for a cache key or an artifact's name "
                           f"({_SAFE.pattern})")
        if RECORDINGS in parts_of(w)[1:]:
            out.append(f"plan.SPLIT: {vid!r} has an atlas called {RECORDINGS!r}, the name of its recordings' part")
    return out


def minutes_problems(worlds: list[dict], split=None, minutes=None) -> list[str]:
    """What is wrong with ``MINUTES`` against the plan of every world (``plan(None)``): a key that names no entry of the
    matrix (a renamed atlas, a world removed or taken out of ``SPLIT``: it orders nothing, and the entry it meant counts
    0 and starts after every listed job), and a part of a split world without a value."""
    split = SPLIT if split is None else split
    minutes = MINUTES if minutes is None else minutes
    stems = [stem(e) for e in matrix(worlds, "all", False, split, minutes)["include"] if e["world"]]
    out = [f"plan.MINUTES: {k!r} names no entry of the matrix" for k in minutes if k not in stems]
    out += [f"plan.MINUTES: the part {s!r} has no value" for s in stems
            if s.split(".", 1)[0] in split and s not in minutes]
    return out


def matrix(worlds: list[dict], rerecord: str, have_folder: bool, split=None, minutes=None) -> dict:
    """The CI matrix: one entry per world, or per part of a world of ``split`` (``SPLIT``; its key ``part_key``),
    ordered by ``minutes`` (``MINUTES``), the longest first (a stable sort: the rest keep the registry's order)."""
    split = SPLIT if split is None else split
    minutes = MINUTES if minutes is None else minutes
    inc = []
    for w in worlds:
        states = {r["state"] for r in w["recordings"] + w.get("atlases", [])}
        if rerecord == "stale" and have_folder and states == {"present"}:
            continue
        if w["world"] in split:
            key = part_key(w["key"])
            inc += [{"world": w["world"], "part": p, "key": key, "force": rerecord == "all"} for p in parts_of(w)]
        else:
            inc.append({"world": w["world"], "key": w["key"], "force": rerecord == "all"})
    inc.sort(key=lambda e: -minutes.get(stem(e), 0))
    return {"include": inc or [{"world": "", "key": "", "force": False}]}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="The recordings the public site needs, their keys and states.")
    ap.add_argument("--recordings", default=None, help="a recordings folder to compare with "
                                                        "(default: visualizations/recordings when it exists)")
    ap.add_argument("--matrix", action="store_true", help="print the CI matrix (JSON, one line)")
    ap.add_argument("--rerecord", choices=("stale", "all"), default="stale")
    ap.add_argument("--json", action="store_true", help="print the plan as JSON")
    a = ap.parse_args(argv)
    folder = Path(a.recordings) if a.recordings else (L.RECORDINGS if L.RECORDINGS.is_dir() else None)
    if a.matrix and not a.recordings:
        folder = None  # CI: the cache decides, not a local folder
    worlds = plan(folder)
    if a.matrix:
        bad = split_problems(worlds)
        if bad:
            print("\n".join(bad), file=sys.stderr)
            return 2
        for p in minutes_problems(worlds) if folder is None else []:  # the order only: a note, the test fails on it
            print(f"note: {p}", file=sys.stderr)
        print(json.dumps(matrix(worlds, a.rerecord, folder is not None), separators=(",", ":")))
        return 0
    if a.json:
        print(json.dumps(worlds, ensure_ascii=False, indent=1))
        return 0
    n = {"present": 0, "stale": 0, "missing": 0}
    na = {"present": 0, "stale": 0, "missing": 0}
    for w in worlds:
        for r in w["recordings"]:
            n[r["state"]] += 1
            print(f"{w['world']:24} {r['id']:16} {r['seconds']:>5} s {r['fps']:>3} fps  {r['key']}  {r['state']}")
        for a in w["atlases"]:
            na[a["state"]] += 1
            print(f"{w['world']:24} {'atlas ' + a['id']:16} {a['points']:>5} points    {a['key']}  {a['state']}")
    print(f"# {sum(n.values())} recordings in {len(worlds)} worlds: {n['present']} present, {n['stale']} stale, "
          f"{n['missing']} missing; {sum(na.values())} atlases: {na['present']} present, {na['stale']} stale, "
          f"{na['missing']} missing ({folder or 'no folder'})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
