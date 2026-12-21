# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Record one part of a split world (``site/plan.py``'s ``SPLIT``; STATUS V57 (g), option C): what CI's matrix entry
``{world, part, key, force}`` runs.

    python3 site/part.py --world W --part recordings --out DIR [--worker-mem-gb G]
    python3 site/part.py --world W --part ATLAS --out DIR [--worker-mem-gb G] [--jobs N]

``recordings``: the world's recordings, as ``site/record.py --world W --no-atlases`` records them; an atlas's id: that
atlas, as ``site/atlas.py --world W --atlas ATLAS`` builds it, under the memory budget ``site/record.py
--worker-mem-gb`` gives the whole world's job (``LFVIZ_WORKER_MEM`` and this process's hard limit, ``lfviz.limits``,
which the point processes inherit: a world's memory estimates read the budget, so a point refused for its memory in one
job is refused in the other; ``tests/test_site_parts.py`` compares the two in subprocesses). Each writes
``DIR/<world>/`` with an ``index.json`` of its own: the recordings and no atlas, or that one atlas and no recording;
``site/merge.py`` puts a world's parts together into what one job of the whole world makes. ``DIR/<world>/`` must not
hold an ``index.json`` yet (CI's folder is empty): the recorder keeps what it finds there (``site/record.py
--no-atlases`` keeps the world's atlases), so the result would be no part; such a folder is refused (exit 2; review
RFC, RFC-11).

A part that is neither is refused (exit 2): ``site/atlas.py`` with an unknown ``--atlas`` builds nothing and ends 0.
Exit code otherwise: the recorder's (0 when everything was made within the hard limits, 1 otherwise).

To know the world's atlases this script imports the world (``registry.load``) before ``site/record.py``'s or
``site/atlas.py``'s ``main`` takes the code's signature, so the letter of review R2-F F1 («every world's code is hashed
before any world is imported») is not kept here, but its purpose is: ``STARTED_NS`` is taken before the import (the
imports below), and a code file modified after it fails the build (``sitelib.check_unchanged``), so no output gets the
key of other code (review RFC, RFC-10).
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
# site/record.py (it imports site/atlas.py) first: their ``STARTED_NS``, the time after which a changed file of the
# code fails the build (review R2-F F1), is then this script's start, before any world is imported (main imports the
# world before the recorder hashes its code; this time stamp is what keeps a key from naming other code: RFC-10)
import record as R  # noqa: E402
import atlas as A  # noqa: E402
import plan as P  # noqa: E402

from lfviz import limits, registry  # noqa: E402


def _log(*a):
    print(*a, file=sys.stderr, flush=True)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Record one part of a split world (site/plan.py SPLIT): its recordings, "
                                             "or one of its atlases (STATUS V57 (g), option C).")
    ap.add_argument("--world", required=True, help="a world id (an old id works too)")
    ap.add_argument("--part", required=True, help=f"{P.RECORDINGS!r} (the world's recordings, no atlas) or the id of "
                                                  f"one of its atlases")
    ap.add_argument("--out", required=True, help="the folder the part is written into (DIR/<world>/, which must not "
                                                 "hold an index.json yet)")
    ap.add_argument("--worker-mem-gb", type=float, default=None,
                    help="a hard memory limit for this process and its point processes, as site/record.py gives it")
    ap.add_argument("--jobs", type=A.jobs_arg, default=1, help="an atlas's points computed in this many processes (or "
                                                               "«auto»; site/atlas.py): the same bytes")
    a = ap.parse_args(argv)
    try:
        vid = registry.resolve(a.world)
        atlases = [x["id"] for x in registry.atlases_of(registry.load(vid))]
    except KeyError:
        _log(f"no such world: {a.world!r}")
        return 2
    if a.part != P.RECORDINGS and a.part not in atlases:
        _log(f"{vid}: no part {a.part!r}: {P.RECORDINGS!r} or one of its atlases {atlases}")
        return 2
    if (Path(a.out) / vid / "index.json").exists():  # the recorder would keep what is there: no part (RFC-11)
        _log(f"{vid}: {Path(a.out) / vid} already holds an index.json; a part is written into a folder without one")
        return 2
    mem = ["--worker-mem-gb", str(a.worker_mem_gb)] if a.worker_mem_gb else []
    if a.part == P.RECORDINGS:
        return R.main(["--world", vid, "--no-atlases", "--out", a.out, *mem])
    # the budget as site/record.py's main sets it for the whole world's job (its recordings and its atlases' points)
    os.environ["LFPHYS_NO_GPU"] = "1"
    if a.worker_mem_gb:
        os.environ[limits.ENV] = str(int(a.worker_mem_gb * limits.GIB))
        limits.apply_hard_limit()
    return A.main(["--world", vid, "--atlas", a.part, "--out", a.out, "--jobs", str(a.jobs)])


if __name__ == "__main__":
    sys.exit(main())
