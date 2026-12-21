# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The split worlds of CI's record job (``site/plan.py``'s ``SPLIT`` and matrix, ``site/part.py``, ``site/merge.py``;
STATUS V57 (g), option C), on the test world ``tests/site_worlds/s98_atlas_toy`` (two recordings and four atlases, one
with refused points):

* the matrix: a split world is one entry per part, each with the world's key and ``part.py``'s hash (``part_key``);
  another world keeps its one entry ``{world, key, force}`` with the world key; the longest first by ``MINUTES``,
  which names only entries of the matrix and every part of a split world; ``SPLIT``'s problems; the matrix of this
  registry is JSON, every split world's parts in it, no cache key a prefix of another;
* an atlas part runs under the memory budget of the whole world's job, and the recordings part too (subprocesses:
  ``LFVIZ_WORKER_MEM``, ``RLIMIT_DATA``, ``LFPHYS_NO_GPU``); ``part.py`` refuses a folder that holds the world;
* the parts recorded apart and merged are the files and the index one job of the whole world makes, but for ``made``
  and ``cpu_s``;
* the merge writes nothing of a world whose part is missing or there twice, which is already in the folder, whose part
  is stale, made by other code, not a part, of another world, of an atlas the registry does not ask for, has a stray
  file or a file of another size or content (a same-size change included), or which is over the world's target; the
  other worlds of the folder stay as they were.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys

from pathlib import Path

import pytest

from lfviz import registry

VIZ = registry.ROOT
SITE_WORLDS = VIZ / "tests" / "site_worlds"
W = "s98_atlas_toy"


def _site(name):
    if f"lfsite_{name}" in sys.modules:
        return sys.modules[f"lfsite_{name}"]
    spec = importlib.util.spec_from_file_location(f"lfsite_{name}", VIZ / "site" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod  # a dataclass looks its module up there
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(autouse=True)
def _extra(monkeypatch):
    monkeypatch.setenv("LFVIZ_EXTRA", str(SITE_WORLDS))


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    """``s98_atlas_toy`` recorded whole (``site/record.py``) and in its parts (``site/part.py``, one folder each, as the
    build job downloads the artifacts ``part-<world>.<part>``)."""
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("LFVIZ_EXTRA", str(SITE_WORLDS))
        rec, part, plan = _site("record"), _site("part"), _site("plan")
        root = tmp_path_factory.mktemp("split")
        assert rec.main(["--world", W, "--out", str(root / "whole")]) == 0
        parts = plan.parts_of(plan.L.planned_world(W))
        assert parts == ["recordings", "explore", "throws", "lab.heights", "lab.ticks"]
        for p in parts:
            assert part.main(["--world", W, "--part", p, "--out", str(root / "parts" / f"part-{W}.{p}"),
                              "--jobs", "2" if p != "recordings" else "1"]) == 0
        yield root


def _files(folder):
    return {str(f.relative_to(folder)): f.read_bytes() for f in sorted(folder.rglob("*")) if f.is_file()}


def _without_times(index: dict) -> str:
    """An index with ``made`` and every entry's ``made`` and ``cpu_s`` blanked, as written (key order kept)."""
    idx = json.loads(json.dumps(index))
    idx["made"] = ""
    for e in idx["recordings"] + idx["atlases"]:
        e["made"], e["cpu_s"] = "", 0
    return json.dumps(idx, ensure_ascii=False, indent=1)


# --- the matrix -----------------------------------------------------------------------------------------------------

def _world(vid, key, atlases, state="missing"):
    return {"world": vid, "key": key, "recordings": [{"id": "r", "state": state}],
            "atlases": [{"id": a, "state": state} for a in atlases]}


def test_a_split_world_is_one_entry_per_part_with_its_key_and_the_longest_go_first():
    plan = _site("plan")
    worlds = [_world("a_world", "ka", ["x", "lab.y"]), _world("b_world", "kb", []), _world("c_world", "kc", ["z"])]
    m = plan.matrix(worlds, "stale", False, split=("a_world",), minutes={"a_world.lab.y": 5, "c_world": 3})
    ka = f"ka.{plan.part_hash()}"  # a part's key: the world's and part.py's (review RFC, RFC-1)
    assert m["include"] == [
        {"world": "a_world", "part": "lab.y", "key": ka, "force": False},
        {"world": "c_world", "key": "kc", "force": False},  # a world not split: its one entry, as before
        {"world": "a_world", "part": "recordings", "key": ka, "force": False},  # not listed: the registry's order
        {"world": "a_world", "part": "x", "key": ka, "force": False},
        {"world": "b_world", "key": "kb", "force": False}]
    m = plan.matrix(worlds, "all", True, split=("a_world",), minutes={})
    assert [e["force"] for e in m["include"]] == [True] * 5
    assert [plan.stem(e) for e in m["include"]] == ["a_world.recordings", "a_world.x", "a_world.lab.y", "b_world",
                                                     "c_world"]
    # with a folder and «stale»: a world all present is left out, split or not; one stale atlas lists every part
    present = [_world("a_world", "ka", ["x", "lab.y"], "present"), _world("c_world", "kc", ["z"], "present")]
    assert plan.matrix(present, "stale", True, split=("a_world",)) == {
        "include": [{"world": "", "key": "", "force": False}]}
    present[0]["atlases"][1]["state"] = "stale"
    assert [e.get("part") for e in plan.matrix(present, "stale", True, split=("a_world",))["include"]] == [
        "recordings", "x", "lab.y"]


def test_the_split_list_is_checked():
    plan = _site("plan")
    worlds = [_world("a_world", "ka", ["x"]), _world("b_world", "kb", []), _world("c_world", "kc", ["bad-id"]),
              _world("d_world", "kd", ["recordings"])]
    bad = plan.split_problems(worlds, ("a_world", "b_world", "c_world", "d_world", "no_world"))
    assert len(bad) == 4, bad
    assert "'b_world', which has no atlas" in bad[0]
    assert "'bad-id' is not fit" in bad[1]
    assert "an atlas called 'recordings'" in bad[2]
    assert "'no_world', not a world with recordings" in bad[3]
    assert plan.split_problems(worlds, ("a_world",)) == []


def test_the_matrix_of_this_registry_is_json_with_every_split_world_in_parts():
    plan = _site("plan")
    worlds = plan.plan(None)
    assert plan.split_problems(worlds) == []
    text = json.dumps(plan.matrix(worlds, "stale", False), separators=(",", ":"))
    inc = json.loads(text)["include"]
    by_id = {w["world"]: w for w in worlds}
    for vid in plan.SPLIT:
        got = [e["part"] for e in inc if e["world"] == vid]
        assert sorted(got) == sorted(plan.parts_of(by_id[vid])), vid
        assert {e["key"] for e in inc if e["world"] == vid} == {plan.part_key(by_id[vid]["key"])}
    assert sorted(e["world"] for e in inc if "part" not in e) == sorted(set(by_id) - set(plan.SPLIT))
    assert all(e["key"] == by_id[e["world"]]["key"] for e in inc if "part" not in e)  # a whole world: its world key
    assert all(set(e) == ({"world", "part", "key", "force"} if e["world"] in plan.SPLIT else {"world", "key", "force"})
               for e in inc)
    stems = [plan.stem(e) for e in inc]
    assert len(set(stems)) == len(stems)  # one artifact name per entry
    keys = [f"rec-{s}-{e['key']}" for s, e in zip(stems, inc)]
    assert not [(a, b) for a in keys for b in keys if a != b and b.startswith(a)]  # actions/cache prefix-matches keys
    mins = [plan.MINUTES.get(s, 0) for s in stems]
    assert mins == sorted(mins, reverse=True)
    assert plan.minutes_problems(worlds) == []  # every key an entry, every part with a value (review RFC, RFC-6)


def test_minutes_name_only_entries_and_every_part():
    """A key that names no entry (a renamed atlas, a world taken out of SPLIT) and a part without a value are seen."""
    plan = _site("plan")
    worlds = [_world("a_world", "ka", ["x", "lab.y"]), _world("c_world", "kc", ["z"])]
    full = {"a_world.recordings": 1, "a_world.x": 2, "a_world.lab.y": 0, "c_world": 3}
    assert plan.minutes_problems(worlds, ("a_world",), full) == []
    assert plan.minutes_problems(worlds, ("a_world",), {**full, "a_world.old_atlas": 4, "c_world.z": 1}) == [
        "plan.MINUTES: 'a_world.old_atlas' names no entry of the matrix",
        "plan.MINUTES: 'c_world.z' names no entry of the matrix"]  # c_world is not split
    assert plan.minutes_problems(worlds, ("a_world",), {k: v for k, v in full.items() if k != "a_world.x"}) == [
        "plan.MINUTES: the part 'a_world.x' has no value"]
    # a world taken out of SPLIT: its parts' keys are stale, the world itself needs no value
    assert len(plan.minutes_problems(worlds, (), full)) == 3


def test_a_parts_key_covers_part_py_and_a_whole_worlds_key_does_not():
    """part.py sets an atlas part's memory budget, which decides its refused points, and a GitHub cache entry cannot be
    replaced: a part's key is its world's key and part.py's hash, a whole world's key stays the world key (RFC-1)."""
    plan = _site("plan")
    assert [f.name for f in plan.PART_FILES] == ["part.py"]
    assert plan.part_hash() == hashlib.sha256((VIZ / "site" / "part.py").read_bytes()).hexdigest()[:8]
    assert plan.part_key("0123456789abcdef") == f"0123456789abcdef.{plan.part_hash()}"
    assert plan.part_key("0123456789abcdef", [VIZ / "site" / "merge.py"]) != plan.part_key("0123456789abcdef")


# --- the parts' memory budget --------------------------------------------------------------------------------------

#: run in a process of its own (a hard limit cannot be raised again in a process): prints what the atlas builder sees,
#: the budget the worlds' estimates read and the hard limit the point processes inherit, and ends the process
_PROBE = r"""
import json, os, resource, sys
sys.path.insert(0, sys.argv[1])
def seen(*a, **k):
    print("SEEN " + json.dumps({"mem": os.environ.get("LFVIZ_WORKER_MEM"),
                                "data": list(resource.getrlimit(resource.RLIMIT_DATA)),
                                "gpu": os.environ.get("LFPHYS_NO_GPU")}), flush=True)
    raise SystemExit(0)
"""


def test_a_part_runs_under_the_memory_budget_of_the_whole_worlds_job(tmp_path):
    """The whole world's job (``record.py --worker-mem-gb G``) and each part (``part.py --worker-mem-gb G``) give the
    atlas builder (``atlas.build_world``, replaced by the probe) the same ``LFVIZ_WORKER_MEM`` and ``RLIMIT_DATA``; for
    the recordings part the probe runs after its recordings, in the process that recorded them (review RFC, RFC-2)."""
    site = str(Path(_site("part").__file__).resolve().parent)
    g = "3"
    want = {"mem": str(3 * 2 ** 30), "data": [3 * 2 ** 30] * 2, "gpu": "1"}
    runs = {
        "whole": f"import record as R\nR.A.build_world = seen\n"
                 f"R.main(['--world', {W!r}, '--out', {str(tmp_path / 'w')!r}, '--worker-mem-gb', {g!r}, "
                 f"'--jobs', '2'])",
        "atlas part": f"import part as PT\nPT.A.build_world = seen\n"
                      f"PT.main(['--world', {W!r}, '--part', 'explore', '--out', {str(tmp_path / 'a')!r}, "
                      f"'--worker-mem-gb', {g!r}, '--jobs', '2'])",
        "recordings part": f"import part as PT\nPT.A.build_world = seen\n"
                           f"PT.main(['--world', {W!r}, '--part', 'recordings', '--out', {str(tmp_path / 'r')!r}, "
                           f"'--worker-mem-gb', {g!r}])",
    }
    env = {k: v for k, v in os.environ.items() if k not in ("LFVIZ_WORKER_MEM", "LFPHYS_NO_GPU")}
    procs = {name: subprocess.Popen([sys.executable, "-c", _PROBE + code, site], cwd=VIZ, env=env, text=True,
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT) for name, code in runs.items()}
    for name, pr in procs.items():
        out = pr.communicate(timeout=300)[0]
        seen = [json.loads(ln[5:]) for ln in out.splitlines() if ln.startswith("SEEN ")]
        assert pr.returncode == 0 and seen == [want], (name, out[-2000:])
    # a bare site/atlas.py sets no budget: why part.py, not atlas.py --atlas, records an atlas part
    pr = subprocess.run([sys.executable, "-c", _PROBE + f"import atlas as A\nA.build_world = seen\n"
                         f"A.main(['--world', {W!r}, '--atlas', 'explore', '--out', {str(tmp_path / 'b')!r}])", site],
                        cwd=VIZ, env=env, text=True, capture_output=True, timeout=300)
    assert json.loads(pr.stdout.split("SEEN ", 1)[1])["mem"] is None, pr.stdout + pr.stderr


def test_a_part_is_not_written_into_a_folder_holding_the_world(built, tmp_path):
    """The recorder keeps what it finds in DIR/<world>/ (``record.py --no-atlases`` keeps the atlases): into a folder
    holding the world the result would be no part, so part.py refuses it (review RFC, RFC-11)."""
    part = _site("part")
    out = tmp_path / "rec"
    shutil.copytree(built / "whole" / W, out / W)
    before = _files(out / W)
    for p in ("recordings", "throws"):
        assert part.main(["--world", W, "--part", p, "--out", str(out)]) == 2
    assert _files(out / W) == before


# --- the parts and the merge ----------------------------------------------------------------------------------------

def test_the_parts_merged_are_the_whole_world_but_for_made_and_cpu(built, tmp_path):
    merge = _site("merge")
    out = tmp_path / "rec"
    assert merge.merge(built / "parts", out, split=()) == []
    whole, merged = _files(built / "whole" / W), _files(out / W)
    assert sorted(whole) == sorted(merged)
    assert any(n.startswith("atlas/lab.ticks/") for n in whole) and any(n.endswith(".lfrec.gz") for n in whole)
    assert [n for n in whole if n != "index.json" and whole[n] != merged[n]] == []
    a, b = json.loads(whole["index.json"]), json.loads(merged["index.json"])
    assert _without_times(a) == _without_times(b)
    assert b["made"] == max(e["made"] for e in b["recordings"] + b["atlases"])
    # the site's own reading: every recording and atlas present with its key
    L = merge.L
    p = L.planned_world(W)
    assert set(L.status(out, p).values()) == set(L.atlas_status(out, p).values()) == {"present"}
    assert any(e["refused"] for e in b["atlases"])  # an atlas with refused points went through a part too


def _copy(built, tmp_path):
    parts = tmp_path / "parts"
    shutil.copytree(built / "parts", parts)
    return parts


def _bad(merge, parts, out, *words):
    probs = merge.merge(parts, out, split=())
    assert probs and all(any(w in p for p in probs) for w in words), probs
    assert not (out / W).exists()  # nothing of the world written
    return probs


def test_a_missing_part_fails(built, tmp_path):
    merge = _site("merge")
    parts = _copy(built, tmp_path)
    shutil.rmtree(parts / f"part-{W}.lab.ticks")
    _bad(merge, parts, tmp_path / "rec", "atlas 'lab.ticks' is missing")
    shutil.rmtree(parts / f"part-{W}.recordings")
    _bad(merge, parts, tmp_path / "rec", "recordings part is missing")
    # a world of SPLIT with no part at all
    probs = merge.merge(tmp_path / "none", tmp_path / "rec2", split=(W,))
    assert sum("missing" in p for p in probs) == 5, probs


def test_a_part_there_twice_or_a_world_already_whole_fails(built, tmp_path):
    merge = _site("merge")
    parts = _copy(built, tmp_path)
    shutil.copytree(parts / f"part-{W}.throws", parts / "again")
    _bad(merge, parts, tmp_path / "rec", "atlas 'throws' is in 2 parts")
    shutil.rmtree(parts / "again")
    shutil.copytree(parts / f"part-{W}.recordings", parts / "again")
    _bad(merge, parts, tmp_path / "rec", "recordings are in 2 parts")
    shutil.rmtree(parts / "again")
    out = tmp_path / "rec3"
    shutil.copytree(built / "whole" / W, out / W)  # its whole artifact too
    before = _files(out / W)
    probs = merge.merge(parts, out, split=())
    assert any("already in" in p for p in probs) and _files(out / W) == before
    # a whole world's folder among the parts is not a part
    shutil.copytree(built / "whole", parts / "whole")
    _bad(merge, parts, tmp_path / "rec4", "not a part")


def test_a_stale_part_or_one_of_other_code_fails(built, tmp_path):
    merge = _site("merge")
    parts = _copy(built, tmp_path)
    f = parts / f"part-{W}.explore" / W / "index.json"
    idx = json.loads(f.read_text(encoding="utf-8"))
    idx["atlases"][0]["key"] = "0" * 16
    f.write_text(json.dumps(idx), encoding="utf-8")
    _bad(merge, parts, tmp_path / "rec", "atlas explore: key 0000000000000000")
    idx["atlases"][0]["key"], idx["code_hash"] = merge.L.planned_world(W)["atlases"][0]["key"], "0" * 12
    f.write_text(json.dumps(idx), encoding="utf-8")
    _bad(merge, parts, tmp_path / "rec", "made by other code (code_hash '000000000000'")
    idx["code_hash"] = merge.L.planned_world(W)["code_hash"]
    f.write_text(json.dumps(idx), encoding="utf-8")
    f = parts / f"part-{W}.recordings" / W / "index.json"
    idx = json.loads(f.read_text(encoding="utf-8"))
    key = idx["recordings"][1]["key"]
    idx["recordings"][1]["key"] = "0" * 16  # a recording's stale key (review RFC, RFC-5: M5)
    f.write_text(json.dumps(idx), encoding="utf-8")
    _bad(merge, parts, tmp_path / "rec", f"{idx['recordings'][1]['id']}: key 0000000000000000, now {key}")
    idx["recordings"] = idx["recordings"][:1]
    f.write_text(json.dumps(idx), encoding="utf-8")
    _bad(merge, parts, tmp_path / "rec", "are not the registry's")


def test_a_part_of_an_atlas_not_asked_for_or_of_another_world_fails(built, tmp_path):
    """A part of an atlas the registry does not ask for, and a world's folder holding another world's index (RFC-5:
    M9, M11)."""
    merge = _site("merge")
    parts = _copy(built, tmp_path)
    shutil.copytree(parts / f"part-{W}.throws", parts / "extra")
    f = parts / "extra" / W / "index.json"
    idx = json.loads(f.read_text(encoding="utf-8"))
    idx["atlases"][0]["id"] = "zzz"
    f.write_text(json.dumps(idx), encoding="utf-8")
    _bad(merge, parts, tmp_path / "rec", "a part of the atlas 'zzz', which the registry does not ask for")
    shutil.rmtree(parts / "extra")
    shutil.copytree(parts / f"part-{W}.recordings", parts / "extra")
    f = parts / "extra" / W / "index.json"
    idx = json.loads(f.read_text(encoding="utf-8"))
    idx["world"] = "u98_site_toy"
    f.write_text(json.dumps(idx), encoding="utf-8")
    _bad(merge, parts, tmp_path / "rec", f"extra/{W}: its index is of the world 'u98_site_toy'")


def test_a_stray_or_changed_file_fails(built, tmp_path):
    merge = _site("merge")
    parts = _copy(built, tmp_path)
    (parts / f"part-{W}.throws" / W / "atlas" / "throws" / "p99.00000000.lfpt.gz").write_bytes(b"x")
    _bad(merge, parts, tmp_path / "rec", "atlas/throws/p99.00000000.lfpt.gz is not named by its index")
    parts = _copy(built, tmp_path / "b")
    rec = next((parts / f"part-{W}.recordings" / W).glob("story.*.lfrec.gz"))
    rec.write_bytes(rec.read_bytes() + b"\0")
    _bad(merge, parts, tmp_path / "rec", "is not the file its index names")
    parts = _copy(built, tmp_path / "c")
    pt = sorted((parts / f"part-{W}.lab.heights" / W / "atlas" / "lab.heights").glob("p*.lfpt.gz"))[0]
    pt.unlink()
    _bad(merge, parts, tmp_path / "rec", "atlas lab.heights: a file of it is missing")


def _flip(f, at=-1):
    """One byte of a file changed, its size kept."""
    b = bytearray(f.read_bytes())
    b[at] ^= 0x01
    f.write_bytes(bytes(b))


def test_a_changed_file_of_the_same_size_fails(built, tmp_path):
    """A same-size change: of a recording (its sha256 in the index), of an atlas's point, base or manifest (the 8 hex
    digits of its sha256 in its name), of a pool whose name still fits but whose sha256 is not the manifest's
    (review RFC, RFC-3; RFC-5: M13)."""
    merge = _site("merge")
    parts = _copy(built, tmp_path / "a")
    _flip(next((parts / f"part-{W}.recordings" / W).glob("field.*.lfrec.gz")))
    _bad(merge, parts, tmp_path / "rec", "field.", "is not the file its index names")
    atl = lambda parts, a: parts / f"part-{W}.{a}" / W / "atlas" / a  # noqa: E731
    parts = _copy(built, tmp_path / "b")
    pt = sorted(atl(parts, "explore").glob("p*.lfpt.gz"))[0]
    _flip(pt)
    _bad(merge, parts, tmp_path / "rec", f"atlas explore: {pt.name}: not the content its name or the manifest records")
    parts = _copy(built, tmp_path / "c")
    base = next(atl(parts, "throws").glob("base.*.lfpt.gz"))
    _flip(base)
    _bad(merge, parts, tmp_path / "rec", f"atlas throws: {base.name}: not the content")
    parts = _copy(built, tmp_path / "d")
    man = next(atl(parts, "explore").glob("atlas.*.json"))
    text = man.read_text(encoding="utf-8")
    assert text.count('"atlas":"explore"') == 1
    man.write_text(text.replace('"atlas":"explore"', '"atlas":"Explore"'), encoding="utf-8")
    _bad(merge, parts, tmp_path / "rec", f"atlas explore: {man.name}: not the content")
    # the pool's sha256 in the manifest changed, the manifest named anew by its own: only the full sha256 sees it
    parts = _copy(built, tmp_path / "e")
    man = next(atl(parts, "explore").glob("atlas.*.json"))
    m = json.loads(man.read_text(encoding="utf-8"))
    assert m.get("pool"), "explore has a pool"
    m["pool"]["sha256"] = "0" * 64
    text = json.dumps(m, ensure_ascii=False, separators=(",", ":")) + "\n"
    new = man.with_name(f"atlas.{hashlib.sha256(text.encode()).hexdigest()[:8]}.json")
    man.unlink()
    new.write_text(text, encoding="utf-8")
    f = parts / f"part-{W}.explore" / W / "index.json"
    idx = json.loads(f.read_text(encoding="utf-8"))
    idx["atlases"][0]["file"] = f"atlas/explore/{new.name}"
    f.write_text(json.dumps(idx), encoding="utf-8")
    _bad(merge, parts, tmp_path / "rec", f"atlas explore: {m['pool']['file']}: not the content")


def test_an_atlas_manifest_outside_its_folder_fails(built, tmp_path):
    """An atlas part whose manifest (and files) are not in atlas/<its id>/ (RFC-5: M12)."""
    merge = _site("merge")
    parts = _copy(built, tmp_path)
    w = parts / f"part-{W}.throws" / W
    (w / "atlas" / "throws").rename(w / "atlas" / "elsewhere")
    idx = json.loads((w / "index.json").read_text(encoding="utf-8"))
    idx["atlases"][0]["file"] = idx["atlases"][0]["file"].replace("atlas/throws/", "atlas/elsewhere/")
    (w / "index.json").write_text(json.dumps(idx), encoding="utf-8")
    _bad(merge, parts, tmp_path / "rec", "atlas throws: its manifest atlas/elsewhere/", "is not in atlas/throws/")


def test_a_world_over_its_target_is_not_merged(built, tmp_path, monkeypatch):
    """site/record.py thins the recordings while the whole world is over its target; a recordings part recorded without
    the atlases cannot, so the merge refuses such a world."""
    merge = _site("merge")
    idx = json.loads((built / "whole" / W / "index.json").read_text(encoding="utf-8"))
    total = sum(e["bytes_gz"] for e in idx["recordings"] + idx["atlases"])
    rh = merge.L.recorder_hash()  # the budgets are in the recorder's hash: the parts' keys are kept as they were made
    monkeypatch.setattr(merge.L, "recorder_hash", lambda files=None: rh)
    monkeypatch.setitem(merge.L.BUDGET, "world", (total - 1, 25 * merge.L.MB))
    _bad(merge, built / "parts", tmp_path / "rec", "over the world's target")
    monkeypatch.setitem(merge.L.BUDGET, "world", (total, 25 * merge.L.MB))
    assert merge.merge(built / "parts", tmp_path / "rec", split=()) == []


def test_the_other_worlds_stay_as_they_are(built, tmp_path):
    merge = _site("merge")
    out = tmp_path / "rec"
    shutil.copytree(SITE_WORLDS / "recordings" / W, out / "u98_site_toy")  # a whole world's artifact (any files)
    before = _files(out / "u98_site_toy")
    assert merge.merge(built / "parts", out, split=()) == []
    assert _files(out / "u98_site_toy") == before
    assert sorted(p.name for p in out.iterdir()) == sorted(["u98_site_toy", W])  # no staging folder left


def test_a_part_that_is_neither_is_refused(built, tmp_path):
    part = _site("part")
    assert part.main(["--world", W, "--part", "no_such_atlas", "--out", str(tmp_path)]) == 2
    assert part.main(["--world", "no_such_world", "--part", "recordings", "--out", str(tmp_path)]) == 2
    assert not any(tmp_path.iterdir())
