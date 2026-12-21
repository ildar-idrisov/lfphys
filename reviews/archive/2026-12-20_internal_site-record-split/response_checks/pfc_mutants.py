# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Processing of review RFC: one-line mutants of the code added while processing it (site/merge.py's content checks,
site/part.py's refusal of a folder holding the world, site/plan.py's part key and MINUTES check, and the reviewer's
L5 on its changed line) against tests/test_site_parts.py, with the reviewer's own runner (``../scripts/rfc_mutants.py``:
its loader, fixture body and test calls; only its list of mutants is replaced).

    python3 response_checks/pfc_mutants.py --root /copy [--only N1,N4] [--work DIR]

``--root`` is a COPY of the repository (never the live tree; one with ``.git`` is refused), on ``PYTHONPATH``
(``<root>/visualizations``, ``<root>/visualizations/server``, ``<root>/lfphys``). A mutant is «caught» when a test
fails. One process, about a minute.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

M = "visualizations/site/merge.py"
PA = "visualizations/site/part.py"
PL = "visualizations/site/plan.py"

#: (id, file, old text, new text, what it breaks)
MUTANTS = [
    ("N1", M, "    other = _other_content(part.folder / man_rel.parent, man, names)\n", "    other = []\n",
     "an atlas part's files not checked for their content (size only, as before RFC-3)"),
    ("N2", M, "    bad = [n for n in names if not (m := _HASH8.fullmatch(n)) or sha[n][:8] != m.group(1)]\n",
     "    bad = []\n", "the 8 hex digits of the sha256 in the atlas files' names not compared"),
    ("N3", M, "                  and sha.get(man[k][\"file\"]) != man[k].get(\"sha256\")]\n", "                  and False]\n",
     "the base's and the pool's full sha256 in the manifest not compared"),
    ("N4", PA, "    if (Path(a.out) / vid / \"index.json\").exists():", "    if False:",
     "a part written into a folder that holds the world (RFC-11)"),
    ("N5", PL, "            key = part_key(w[\"key\"])\n", "            key = w[\"key\"]\n",
     "a part's key without part.py's hash (RFC-1)"),
    ("N6", PL, "\"force\": rerecord == \"all\"} for p in parts_of(w)]\n", "\"force\": False} for p in parts_of(w)]\n",
     "a forced re-record not passed to the parts (the reviewer's L5 on its changed line)"),
    ("N7", PL, "    out = [f\"plan.MINUTES: {k!r} names no entry of the matrix\" for k in minutes if k not in stems]\n",
     "    out = []\n", "a MINUTES key naming no entry not reported (RFC-6)"),
    ("N8", PL, "            if s.split(\".\", 1)[0] in split and s not in minutes]\n", "            if False]\n",
     "a split world's part without a MINUTES value not reported (RFC-6)"),
    ("N9", PL, "PART_FILES = (Path(__file__).resolve().parent / \"part.py\",)\n", "PART_FILES = ()\n",
     "the part key's hash over no file (RFC-1)"),
    ("N10", PL, "PART_FILES = (Path(__file__).resolve().parent / \"part.py\",)\n",
     "PART_FILES = (Path(__file__).resolve().parent / \"merge.py\",)\n", "the part key's hash over another file (RFC-1)"),
]


def main(argv=None) -> int:
    runner = Path(__file__).resolve().parent.parent / "scripts" / "rfc_mutants.py"
    spec = importlib.util.spec_from_file_location("rfc_mutants", runner)
    R = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(R)
    R.MUTANTS = MUTANTS
    R.REBUILD = set()  # none of these changes what the fixture records
    return R.main(argv)


if __name__ == "__main__":
    sys.exit(main())
