# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Every engine module a world names in ``engine_modules()`` is in the engine's catalogue (``lfphys.registry.about``).

A name the catalogue does not know does not break a run: the world's header shows «the engine's catalogue is not
available» instead of its physics (``lfviz.sim._engine_info``). s26 named ``core.data:copper`` and u45
``core.data:n87`` (the datasets are ``copper_iacs`` and ``ferrite_n87``) from EX3 until 2026-12-09; nothing failed.
The names are read from the source (string literals inside ``engine_modules``), so no world is built."""

import ast
from pathlib import Path

import pytest

from lfphys import registry

VIZ = Path(__file__).resolve().parents[1]


def _names():
    out = []
    for f in sorted(VIZ.glob("*/viz.py")):
        for fn in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            if isinstance(fn, ast.FunctionDef) and fn.name == "engine_modules":
                for c in ast.walk(fn):
                    if isinstance(c, ast.Constant) and isinstance(c.value, str) and "." in c.value \
                            and " " not in c.value and not c.value.endswith(":"):
                        out.append((f.parent.name, c.value))
    return out


NAMES = _names()


def test_the_worlds_name_engine_modules():
    assert len(NAMES) > 100


@pytest.mark.parametrize("world,name", NAMES, ids=[f"{w}:{n}" for w, n in NAMES])
def test_an_engine_module_a_world_names_is_in_the_catalogue(world, name):
    d = registry.about(name)
    assert d.get("title"), (world, name)
