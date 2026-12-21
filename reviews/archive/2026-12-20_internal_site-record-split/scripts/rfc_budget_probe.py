# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review RFC (CI record split): the memory budget an atlas part runs under, against the one a whole world's job
gives its atlases.

    python3 scripts/rfc_budget_probe.py [--viz /lf/visualizations] [--world s98_atlas_toy] [--gb 3]

Each case in a process of its own (the hard limit cannot be raised again in a process): ``site/record.py --world W
--worker-mem-gb G`` with ``atlas.build_world`` replaced by a probe, and ``site/part.py --world W --part <its first
atlas> --worker-mem-gb G`` with ``atlas.main`` replaced by the same probe; the probe prints what the atlas builder
(and the point processes it spawns, which inherit both) would see: ``LFVIZ_WORKER_MEM``, ``RLIMIT_DATA`` and
``LFPHYS_NO_GPU``. Nothing is recorded. A third case: ``site/atlas.py`` alone, which sets no budget.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

PROBE = r"""
import os, resource, sys
sys.path.insert(0, "site")
sys.argv = ["x"]
def show(*a, **k):
    soft, hard = resource.getrlimit(resource.RLIMIT_DATA)
    print("LFVIZ_WORKER_MEM=%s RLIMIT_DATA=(%s, %s) LFPHYS_NO_GPU=%s" % (os.environ.get("LFVIZ_WORKER_MEM"), soft, hard,
          os.environ.get("LFPHYS_NO_GPU")))
    raise SystemExit(0)
"""


def run(code: str, viz: Path, env: dict) -> str:
    p = subprocess.run([sys.executable, "-c", PROBE + code], cwd=viz, env=env, capture_output=True, text=True)
    lines = [ln for ln in (p.stdout + p.stderr).splitlines() if ln.startswith("LFVIZ_WORKER_MEM") or "Error" in ln]
    return f"rc {p.returncode}: " + (lines[-1] if lines else (p.stdout + p.stderr)[-300:])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="The memory budget of an atlas part against a whole world's job "
                                             "(review RFC).")
    ap.add_argument("--viz", default="/lf/visualizations")
    ap.add_argument("--world", default="s98_atlas_toy")
    ap.add_argument("--gb", default="3", help="--worker-mem-gb of both")
    a = ap.parse_args(argv)
    viz = Path(a.viz)
    env = {k: v for k, v in os.environ.items() if k not in ("LFVIZ_WORKER_MEM", "LFPHYS_NO_GPU")}
    if a.world.startswith(("s98", "u96", "s97", "s96")):
        env["LFVIZ_EXTRA"] = str(viz / "tests" / "site_worlds")
    whole = (f"import record as R\nR.A.build_world = show\n"
             f"R.main(['--world', {a.world!r}, '--out', '/nonexistent-rfc', '--worker-mem-gb', {a.gb!r}, '--jobs', '4'])")
    print(f"whole world's job (record.py; its atlases): {run(whole, viz, env)}")
    first = (f"from lfviz import registry\n"
             f"aid = [x['id'] for x in registry.atlases_of(registry.load({a.world!r}))][0]\n")
    part = (first + f"import part as PT\nPT.A.main = show\n"
            f"PT.main(['--world', {a.world!r}, '--part', aid, '--out', '/nonexistent-rfc', '--worker-mem-gb', "
            f"{a.gb!r}, '--jobs', '4'])")
    print(f"atlas part (part.py):                         {run(part, viz, env)}")
    bare = (f"import atlas as A\nA.build_world = show\n"
            f"A.main(['--world', {a.world!r}, '--out', '/nonexistent-rfc', '--jobs', '4'])")
    print(f"atlas.py alone (no budget):                   {run(bare, viz, env)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
