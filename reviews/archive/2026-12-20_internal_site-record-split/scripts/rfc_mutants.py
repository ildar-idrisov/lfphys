# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review RFC (CI record split): one-line mutants of site/merge.py, site/part.py and site/plan.py against the tests of
tests/test_site_parts.py, run in one process.

    python3 scripts/rfc_mutants.py --root /copy [--only M1,P1] [--work DIR]

``--root`` is a COPY of the repository (never the live tree; one with ``.git`` is refused), on ``PYTHONPATH``
(``<root>/visualizations``, ``<root>/visualizations/server``, ``<root>/lfphys``). Each mutant edits one file there,
the test module's own loader (``_site``) then loads the mutated file, every test function of the module is called with
its fixtures (``built``: the module's fixture body — ``s98_atlas_toy`` recorded whole and in its parts —, a fresh
``tmp_path``, a ``pytest.MonkeyPatch``), and the file is put back. The tests called for a mutant are those that can run
its code: every test whose source loads the mutated script (``_site("merge")``, ``_site("part")``, ``_site("plan")``);
``built`` is recorded again, and every test using it called, for the mutants that change what the fixture records
(``REBUILD``: ``plan.parts_of``); for the others the unmutated recording is used: the fixture runs no merge.py, and
part.py's mutants are in lines the fixture never runs (it passes no ``--worker-mem-gb``, so ``a.worker_mem_gb`` is
None). A mutant is «caught» when a test fails. Every mutant's text must occur exactly once in its file. One process,
about a minute (so the run stays light on the shared host).
"""

from __future__ import annotations

import argparse
import importlib.util
import inspect
import os
import shutil
import sys
import tempfile
import time
import traceback
from pathlib import Path

import pytest

M = "visualizations/site/merge.py"
PA = "visualizations/site/part.py"
PL = "visualizations/site/plan.py"

#: (id, file, old text, new text, what it breaks)
MUTANTS = [
    ("M1", M, "    if total > target:\n", "    if False:\n", "the world's 12 MB target not checked"),
    ("M2", M, "    if not L.atlas_files_ok(part.folder.parent, part.world, e):\n",
     "    if False:\n", "an atlas part's files not checked (manifest, base, pool, points)"),
    ("M3", M, "    keep = set(named) | {\"index.json\"}\n    return [", "    keep = set(named) | {\"index.json\"}\n    return [] and [",
     "stray files never reported"),
    ("M4", M, "        diff = [f for f in SAME if p.index.get(f) != want[f]]\n", "        diff = []\n",
     "no index field compared with the plan (version, recorder, recorder_hash, code_hash)"),
    ("M5", M, "                 if e.get(\"id\") in planned_rec and e.get(\"key\") != planned_rec[e[\"id\"]]]\n",
     "                 if False]\n", "the recordings' keys not compared"),
    ("M6", M, "    index[\"made\"] = max(", "    index[\"made\"] = min(", "the index's made the earliest, not the latest"),
    ("M7", M, "    if (Path(out) / vid).exists():\n", "    if False:\n", "a world already in --out not refused"),
    ("M8", M, "    atl = [by_atlas[aid][0] for aid in planned_atl]\n",
     "    atl = [by_atlas[aid][0] for aid in sorted(planned_atl)]\n", "the atlases in sorted, not the registry's, order"),
    ("M9", M, "        if aid not in planned_atl:\n", "        if False:\n",
     "a part of an atlas the registry does not ask for accepted (and dropped)"),
    ("M10", M, "        + ([man[\"pool\"][\"file\"]] if man.get(\"pool\") else []) + [man_rel.name]\n",
     "        + [man_rel.name]\n", "an atlas's pool file not copied"),
    ("M11", M, "            elif idx.get(\"world\") != w.name:\n", "            elif False:\n",
     "a world's folder holding another world's index accepted"),
    ("M12", M, "    if man_rel.parts[:2] != (ATLAS_DIR, part.atlas) or len(man_rel.parts) != 3:\n", "    if False:\n",
     "an atlas manifest outside atlas/<id>/ accepted"),
    ("M13", M, "        if f.stat().st_size != e.get(\"bytes_gz\") or L.sha256_file(f) != e.get(\"sha256\"):\n",
     "        if f.stat().st_size != e.get(\"bytes_gz\"):\n", "a recording's sha256 not checked (size only)"),
    ("M14", M, "    if ids != list(planned_rec):\n", "    if False:\n", "the recordings part's ids not compared"),
    ("M15", M, "    if len(recs) != 1:\n", "    if len(recs) > 1:\n", "a missing recordings part not refused"),
    ("P1", PA, "        limits.apply_hard_limit()\n", "        pass\n",
     "an atlas part without the hard memory limit (RLIMIT_DATA) record.py sets"),
    ("P2", PA, "        os.environ[limits.ENV] = str(int(a.worker_mem_gb * limits.GIB))\n", "        pass\n",
     "an atlas part without the budget the worlds' estimates read (LFVIZ_WORKER_MEM)"),
    ("P3", PA, "    mem = [\"--worker-mem-gb\", str(a.worker_mem_gb)] if a.worker_mem_gb else []\n", "    mem = []\n",
     "the recordings part without --worker-mem-gb"),
    ("P4", PA, "        os.environ[limits.ENV] = str(int(a.worker_mem_gb * limits.GIB))\n",
     "        os.environ[limits.ENV] = str(int(a.worker_mem_gb * limits.GIB / 2))\n",
     "an atlas part under half the budget"),
    ("L1", PL, "    inc.sort(key=lambda e: -minutes.get(stem(e), 0))\n", "    inc.sort(key=lambda e: minutes.get(stem(e), 0))\n",
     "the matrix shortest first"),
    ("L2", PL, "            if not _SAFE.fullmatch(p):\n", "            if False:\n", "ids unfit for a key not refused"),
    ("L3", PL, "_SAFE = re.compile(r\"[a-z0-9_][a-z0-9_.]*\")\n", "_SAFE = re.compile(r\"[a-z0-9_][a-z0-9_.-]*\")\n",
     "a '-' allowed in a split world's part id (a cache key could then be a prefix of another)"),
    ("L4", PL, "    return [RECORDINGS] + [a[\"id\"] for a in world.get(\"atlases\") or []]\n",
     "    return [RECORDINGS] + [a[\"id\"] for a in (world.get(\"atlases\") or [])[:-1]]\n",
     "a split world's last atlas left out of the matrix"),
    ("L5", PL, "            inc += [{\"world\": w[\"world\"], \"part\": p, \"key\": w[\"key\"], \"force\": rerecord == \"all\"} "
     "for p in parts_of(w)]\n",
     "            inc += [{\"world\": w[\"world\"], \"part\": p, \"key\": w[\"key\"], \"force\": False} "
     "for p in parts_of(w)]\n", "a forced re-record not passed to the parts"),
]
#: the mutants that change what the ``built`` fixture records (it calls plan.parts_of and part.main without
#: --worker-mem-gb: part.py's mutants are in lines it never runs)
REBUILD = {"L4"}


def _fresh(T):
    """Forget every site module, so that the test module's ``_site`` (and the scripts' own imports) load the files as
    they are now."""
    for n in [n for n in sys.modules if n.startswith("lfsite_")] + ["merge", "part", "plan"]:
        sys.modules.pop(n, None)


def build(T, root: Path) -> Path:
    """The body of the test module's ``built`` fixture, into a new folder."""
    rec, part, plan = T._site("record"), T._site("part"), T._site("plan")
    out = Path(tempfile.mkdtemp(prefix="split", dir=root))
    assert rec.main(["--world", T.W, "--out", str(out / "whole")]) == 0
    parts = plan.parts_of(plan.L.planned_world(T.W))
    assert parts == ["recordings", "explore", "throws", "lab.heights", "lab.ticks"], parts
    for p in parts:
        assert part.main(["--world", T.W, "--part", p, "--out", str(out / "parts" / f"part-{T.W}.{p}"),
                          "--jobs", "2" if p != "recordings" else "1"]) == 0
    return out


def run_tests(T, built: Path | None, scratch: Path, module: str | None = None, rebuilt: bool = False) -> list[str]:
    """The test functions of the module (all; with ``module``, those whose source loads that script, and with
    ``rebuilt`` also those using ``built``), with their fixtures; those that failed (with the first line)."""
    failed = []
    for name, fn in [(n, f) for n, f in vars(T).items() if n.startswith("test_") and callable(f)]:
        params = inspect.signature(fn).parameters
        if module is not None and f'_site("{module}")' not in inspect.getsource(fn) \
                and not (rebuilt and "built" in params):
            continue
        kw, mp = {}, None
        tmp = Path(tempfile.mkdtemp(prefix=name[:20], dir=scratch))
        if "built" in params:
            if built is None:
                failed.append(f"{name}: the fixture failed")
                continue
            kw["built"] = built
        if "tmp_path" in params:
            kw["tmp_path"] = tmp
        if "monkeypatch" in params:
            mp = pytest.MonkeyPatch()
            kw["monkeypatch"] = mp
        try:
            fn(**kw)
        except BaseException as e:  # noqa: BLE001 - a failed test
            first = (str(e).splitlines() or [type(e).__name__])[0][:140]
            failed.append(f"{name}: {type(e).__name__}: {first}")
        finally:
            if mp is not None:
                mp.undo()
            shutil.rmtree(tmp, ignore_errors=True)
    return failed


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="One-line mutants of site/merge.py, part.py and plan.py against "
                                             "tests/test_site_parts.py, in one process, on a copy of the repository "
                                             "(review RFC).")
    ap.add_argument("--root", required=True, help="a COPY of the repository (edited and restored in place)")
    ap.add_argument("--only", default="", help="comma-separated mutant ids (default: all)")
    ap.add_argument("--work", default=None, help="a scratch folder (default: <root>/rfc_scratch)")
    a = ap.parse_args(argv)
    root = Path(a.root)
    if (root / ".git").exists():
        print("refusing: --root has a .git folder (use a copy, never the live tree)", file=sys.stderr)
        return 2
    scratch = Path(a.work) if a.work else root / "rfc_scratch"
    if scratch.exists():
        shutil.rmtree(scratch)
    scratch.mkdir(parents=True)
    os.environ["LFVIZ_EXTRA"] = str(root / "visualizations" / "tests" / "site_worlds")  # the module's autouse fixture
    spec = importlib.util.spec_from_file_location("rfc_test_site_parts",
                                                  root / "visualizations" / "tests" / "test_site_parts.py")
    T = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(T)
    t0 = time.monotonic()
    _fresh(T)
    base = build(T, scratch)
    failed = run_tests(T, base, scratch)
    print(f"unmutated: {len(failed)} failed {failed} ({time.monotonic() - t0:.0f} s)")
    if failed:
        return 1
    only = {x for x in a.only.split(",") if x}
    rows = [m for m in MUTANTS if not only or m[0] in only]
    caught = 0
    for mid, rel, old, new, what in rows:
        f = root / rel
        text = f.read_text(encoding="utf-8")
        n = text.count(old)
        if n != 1:
            print(f"{mid}: its text occurs {n} times in {rel}: not run")
            continue
        t1 = time.monotonic()
        try:
            f.write_text(text.replace(old, new), encoding="utf-8")
            _fresh(T)
            built = base
            if mid in REBUILD:
                try:
                    built = build(T, scratch)
                except BaseException as e:  # noqa: BLE001 - the fixture fails: every test using it fails
                    print(f"  {mid}: the fixture failed: {type(e).__name__}: {str(e)[:120]}")
                    traceback.print_exc(limit=1, file=sys.stdout)
                    built = None
            failed = run_tests(T, built, scratch, Path(rel).stem, mid in REBUILD)
        finally:
            f.write_text(text, encoding="utf-8")
            _fresh(T)
        verdict = "caught" if failed else "SURVIVES"
        caught += bool(failed)
        print(f"{mid:4s} {verdict:9s} {rel.split('/')[-1]:9s} {what} ({time.monotonic() - t1:.0f} s)"
              + (f"  [first failure: {failed[0]}]" if failed else ""))
    failed = run_tests(T, base, scratch)
    print(f"{caught} of {len(rows)} caught; after restoring every file: {len(failed)} failed; total "
          f"{time.monotonic() - t0:.0f} s")
    shutil.rmtree(scratch, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
