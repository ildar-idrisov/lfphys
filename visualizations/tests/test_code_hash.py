# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""``registry.code_hash``: what a run executes, and nothing else (the key of the site's recordings and of a run's
checkpoints). The server's own modules (``registry.SERVER_ONLY``: ``app.py``, ``runs.py``, ``atlas_live.py``: the HTTP
routes, the runs' bookkeeping and the live points' endpoint, which no worker imports; review R-F F11) are left out, so an
edit there re-records nothing; an edit of the framework a run executes (``sim.py``), of the engine, or of the world's
own files (``viz.py``, ``web/view.js``) changes it, and so does an edit of the Python files of a world it imports (review
R-W, W-2: r01 and r13 run r12's code; ``registry.world_imports``, compared with the server's run-time
``runs._world_deps`` for every world).

The checks run on a small copy of the tree in a temporary folder (``registry.ROOT``, ``SERVER``, ``ENGINE`` patched), so
nothing of the real tree is touched. ``code_hash_current`` (the catalogue's ``code_hash``, the live points' key) is cached
by the files' sizes and times: an edit, a new file or a removed one is seen at the next call (review R-F F1).
"""

from __future__ import annotations

import os

import pytest

from lfviz import registry

WORLD = "u97_hash_toy"


@pytest.fixture
def tree(tmp_path, monkeypatch):
    """A minimal tree: ``visualizations/server/lfviz`` (app.py, runs.py, sim.py), the engine ``lfphys/lfphys`` and one
    world folder, with the registry pointed at it."""
    viz = tmp_path / "visualizations"
    files = {
        viz / "server" / "lfviz" / "app.py": "ROUTES = 1\n",
        viz / "server" / "lfviz" / "runs.py": "KEEP = 1\n",
        viz / "server" / "lfviz" / "atlas_live.py": "LIVE = 1\n",
        viz / "server" / "lfviz" / "sim.py": "STEP = 1\n",
        viz / "server" / "lfviz" / "tests" / "test_x.py": "X = 1\n",
        tmp_path / "lfphys" / "lfphys" / "core.py": "G = 1\n",
        viz / WORLD / "viz.py": "VIZ = {}\n",
        viz / WORLD / "web" / "view.js": "export const v = 1;\n",
    }
    for f, text in files.items():
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding="utf-8")
    monkeypatch.setattr(registry, "ROOT", viz)
    monkeypatch.setattr(registry, "SERVER", viz / "server")
    monkeypatch.setattr(registry, "ENGINE", tmp_path / "lfphys")
    monkeypatch.setenv("LFVIZ_EXTRA", "")
    return {"viz": viz, "engine": tmp_path / "lfphys" / "lfphys"}


def _edit(path):
    path.write_text(path.read_text(encoding="utf-8") + "# an edit\n", encoding="utf-8")


def test_the_server_only_modules_are_app_runs_and_the_live_points():
    assert registry.SERVER_ONLY == {"app.py", "runs.py", "atlas_live.py"}


@pytest.mark.parametrize("name", sorted(registry.SERVER_ONLY))
def test_an_edit_of_a_server_only_module_keeps_the_code_hash(tree, name):
    before = registry.code_hash(WORLD)
    _edit(tree["viz"] / "server" / "lfviz" / name)
    assert registry.code_hash(WORLD) == before


@pytest.mark.parametrize("rel", ["server/lfviz/sim.py", f"{WORLD}/viz.py", f"{WORLD}/web/view.js"])
def test_an_edit_of_what_a_run_executes_changes_the_code_hash(tree, rel):
    before = registry.code_hash(WORLD)
    _edit(tree["viz"] / rel)
    assert registry.code_hash(WORLD) != before


def test_an_edit_of_the_engine_changes_the_code_hash(tree):
    before = registry.code_hash(WORLD)
    _edit(tree["engine"] / "core.py")
    assert registry.code_hash(WORLD) != before


def test_the_framework_tests_are_not_hashed(tree):
    before = registry.code_hash(WORLD)
    _edit(tree["viz"] / "server" / "lfviz" / "tests" / "test_x.py")
    assert registry.code_hash(WORLD) == before


def test_the_current_hash_sees_an_edit_a_new_file_and_a_removed_one(tree, monkeypatch):
    monkeypatch.setattr(registry, "_CODE_HASHES", {})
    first = registry.code_hash_current(WORLD)
    assert first == registry.code_hash(WORLD) and registry.code_hash_cached is registry.code_hash_current
    calls = []
    real = registry.code_hash
    monkeypatch.setattr(registry, "code_hash", lambda v: calls.append(v) or real(v))
    assert registry.code_hash_current(WORLD) == first and calls == []  # nothing changed: not read again
    _edit(tree["viz"] / "server" / "lfviz" / "sim.py")
    second = registry.code_hash_current(WORLD)
    assert second != first and second == real(WORLD)  # review R-F F1: the code on disk, not the process's first view
    extra = tree["viz"] / "server" / "lfviz" / "new.py"
    extra.write_text("NEW = 1\n", encoding="utf-8")
    third = registry.code_hash_current(WORLD)
    assert third not in (first, second)
    extra.unlink()
    assert registry.code_hash_current(WORLD) == second


# --- the worlds a world imports (review R-W, W-2: r01 and r13 run r12's code) ----------------------------------------
@pytest.fixture
def deps(tree):
    """``tree`` with a base world ``u95_base_toy`` (viz.py, engine/x.py, web/view.js, tests/test_b.py) that the world
    imports (``from u95_base_toy.engine import x``), and a third world ``r94_top_toy`` that imports the world."""
    viz = tree["viz"]
    files = {
        viz / "u95_base_toy" / "viz.py": "VIZ = {}\n",
        viz / "u95_base_toy" / "engine" / "x.py": "X = 1\n",
        viz / "u95_base_toy" / "web" / "view.js": "export const b = 1;\n",
        viz / "u95_base_toy" / "tests" / "test_b.py": "B = 1\n",
        viz / WORLD / "viz.py": "from u95_base_toy.engine import x as X  # the base world's bench\nVIZ = {}\n",
        viz / "r94_top_toy" / "viz.py": "import u97_hash_toy\nVIZ = {}\n",
    }
    for f, text in files.items():
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(text, encoding="utf-8")
    return tree


def test_an_imported_worlds_python_is_in_the_importers_code_hash(deps):
    viz = deps["viz"]
    assert registry.world_imports(WORLD) == ["u95_base_toy"]
    assert registry.world_imports("r94_top_toy") == ["u95_base_toy", WORLD]  # transitively
    assert registry.world_imports("u95_base_toy") == []
    names = [str(f.relative_to(viz)) for f in registry.code_files(WORLD) if f.is_relative_to(viz / "u95_base_toy")]
    # its Python, not its view (a view computes nothing) nor its tests
    assert sorted(names) == ["u95_base_toy/engine/x.py", "u95_base_toy/viz.py"]
    before, top = registry.code_hash(WORLD), registry.code_hash("r94_top_toy")
    for rel in ("web/view.js", "tests/test_b.py"):
        _edit(viz / "u95_base_toy" / rel)
        assert registry.code_hash(WORLD) == before, rel
    _edit(viz / "u95_base_toy" / "engine" / "x.py")
    assert registry.code_hash(WORLD) != before and registry.code_hash("r94_top_toy") != top


def test_a_world_without_imports_keeps_its_files(deps):
    """The base world's list is its own files, the lfviz package and the engine, as before the change."""
    vf = registry.folder("u95_base_toy")
    old = sorted(f for f in list(vf.rglob("*.py")) + list(vf.rglob("*.js")) + registry._shared_raw()
                 if registry._keep(f, vf))
    assert registry.code_files("u95_base_toy") == old


def test_the_current_hash_follows_an_imported_world_and_a_new_import(deps, monkeypatch):
    monkeypatch.setattr(registry, "_CODE_HASHES", {})
    monkeypatch.setattr(registry, "_IMPORTS", {})
    viz = deps["viz"]
    first = registry.code_hash_current(WORLD)
    assert first == registry.code_hash(WORLD)
    _edit(viz / "u95_base_toy" / "viz.py")
    second = registry.code_hash_current(WORLD)
    assert second != first and second == registry.code_hash(WORLD)
    # the import removed, then another world imported: the cached imports follow the world's files
    (viz / WORLD / "viz.py").write_text("VIZ = {}  # no import now, a longer line\n", encoding="utf-8")
    assert registry.world_imports(WORLD, cached=True) == [] and registry.code_hash_current(WORLD) == registry.code_hash(WORLD)
    (viz / WORLD / "engine").mkdir()
    (viz / WORLD / "engine" / "b.py").write_text("from r94_top_toy import viz\n", encoding="utf-8")
    assert registry.world_imports(WORLD, cached=True) == ["r94_top_toy"]  # r94 imports it back: the cycle ends
    assert registry.code_hash_current(WORLD) == registry.code_hash(WORLD)


def test_a_name_of_no_world_is_not_an_import(deps):
    (deps["viz"] / WORLD / "viz.py").write_text("import s99_no_such_world\nVIZ = {}\n", encoding="utf-8")
    assert registry.world_imports(WORLD) == []


def test_the_static_imports_are_the_run_time_ones_for_every_world(monkeypatch):
    """``registry.world_imports`` (read as text, what the hash covers) finds the worlds that ``runs._world_deps`` finds
    among the loaded modules (what the server reloads with a world), for every world of the repository and the test
    worlds (r01 and r13 → r12; u96, u97 → s98; r98 → u98)."""
    from lfviz import runs
    monkeypatch.setenv("LFVIZ_EXTRA", os.pathsep.join(str(registry.ROOT / "tests" / d)
                                                      for d in ("site_worlds", "playgrounds")))
    seen = {}
    for vid in registry.viz_ids():
        try:
            registry.load(vid)
        except Exception:  # noqa: BLE001 - a test world that refuses to load on purpose has no run-time imports
            continue
        seen[vid] = registry.world_imports(vid)
        assert seen[vid] == sorted(runs._world_deps(vid)), vid
    assert seen["r01_ab_switch_2d"] == seen["r13_arrival_times_2d"] == ["r12_double_slit_2d"]


# --- the catalogue: the code a recording is compared with, and the audiences' API ---------------------------------------
def test_the_catalogue_entry_carries_the_code_hash():
    vid = registry.viz_ids()[0]
    assert registry.describe(vid)["code_hash"] == registry.code_hash(vid)


def test_the_audiences_api_is_the_registrys(tmp_path):
    import asyncio
    import json

    from aiohttp.test_utils import TestClient, TestServer

    from lfviz.app import audiences_list, create_app

    async def go():
        app = create_app(tmp_path, max_workers=1, idle_pause=60, idle_suspend=3600)
        async with TestClient(TestServer(app)) as cl:
            r = await cl.get("/api/audiences")
            assert r.status == 200
            return await r.json()

    body = asyncio.run(go())
    assert body == json.loads(json.dumps(audiences_list(), ensure_ascii=False))
    assert [a["id"] for a in body["audiences"]] == [a["id"] for a in registry.AUDIENCES]
    assert [a["prefix"] for a in body["audiences"]] == ["s", "u", "r", "p"]
    assert all(a["label"]["$t"] and a["description"]["$t"] and a["ui"] for a in body["audiences"])
    assert [a["picture"] for a in body["audiences"]] == [a.get("picture") for a in registry.AUDIENCES]  # start-page F10
    assert [s["id"] for s in body["sections"]] == [s["id"] for s in registry.SECTIONS]
    assert body["sections"][0]["label"] == {"$t": "Mechanics"}


# --- the recorder's part of a recording's key (review P17-site F3) ---------------------------------------------------

def _sitelib():
    import importlib.util
    import sys

    if "lfsite_sitelib" in sys.modules:
        return sys.modules["lfsite_sitelib"]
    spec = importlib.util.spec_from_file_location("lfsite_sitelib", registry.ROOT / "site" / "sitelib.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def test_the_key_covers_the_recorder_its_budgets_and_the_images_dependencies(tmp_path, monkeypatch):
    """A recording's key changes with the recorder's code, the image's locked dependencies and Dockerfile, and the
    budgets that decide the thinning, not only with the world's code (F3): a change of any of them makes every
    recording stale, so the CI cache never serves a recording made by another recorder or other libraries."""
    L = _sitelib()
    names = [f.name for f in L.RECORDER_FILES]
    # the recorder, the atlas maker and the shared headless runner they both use (explore design §1.4)
    assert names == ["record.py", "atlas.py", "headless.py", "requirements.lock", "Dockerfile"] \
        and all(f.is_file() for f in L.RECORDER_FILES)
    copies = []
    for f in L.RECORDER_FILES:
        c = tmp_path / f.name
        c.write_bytes(f.read_bytes())
        copies.append(c)
    base = L.recorder_hash(copies)
    assert base == L.recorder_hash()  # the same bytes: the same hash
    spec = {"id": "a", "preset": "p", "seconds": 1, "fps": 10}
    key = L.spec_key(spec, "code")
    for c in copies:
        old = c.read_bytes()
        c.write_bytes(old + b"\n# an edit\n")
        assert L.recorder_hash(copies) != base, c.name
        c.write_bytes(old)
    assert L.recorder_hash(copies) == base
    monkeypatch.setitem(L.BUDGET, "file", (L.BUDGET["file"][0] + 1, L.BUDGET["file"][1]))
    assert L.recorder_hash() != base and L.spec_key(spec, "code") != key
    monkeypatch.undo()
    monkeypatch.setattr(L, "MIN_KEPT_FPS", L.MIN_KEPT_FPS + 1)
    assert L.spec_key(spec, "code") != key
    monkeypatch.undo()
    monkeypatch.setattr(L, "RECORDER_VERSION", "x")
    assert L.spec_key(spec, "code") != key
