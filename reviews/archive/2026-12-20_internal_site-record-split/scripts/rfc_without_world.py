# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review RFC (CI record split): what the check job's planning and the build job's merge do when ``SPLIT`` names a
world the registry does not have (here: a copy of the tree with ``visualizations/r03_sorkin_plate_2d`` moved away,
as at HEAD before r03's world is committed).

    python3 scripts/rfc_without_world.py --viz /copy/visualizations --scratch DIR

Runs, from ``--viz``: ``site/plan.py --matrix`` (the check job's step) and ``site/merge.py --parts <empty> --out
<empty>`` (the build job's step with no parts), and prints their exit codes and messages.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="plan.py --matrix and merge.py when SPLIT names a missing world "
                                             "(review RFC).")
    ap.add_argument("--viz", required=True, help="the visualizations folder of a copy without the world")
    ap.add_argument("--scratch", required=True, help="a scratch folder for the empty parts and output")
    a = ap.parse_args(argv)
    viz, scratch = Path(a.viz), Path(a.scratch)
    (scratch / "parts").mkdir(parents=True, exist_ok=True)
    (scratch / "out").mkdir(parents=True, exist_ok=True)
    p = subprocess.run([sys.executable, "site/plan.py", "--matrix"], cwd=viz, capture_output=True, text=True)
    print(p.stderr.strip())
    print(f"plan.py --matrix rc={p.returncode} (stdout {len(p.stdout)} bytes)")
    p = subprocess.run([sys.executable, "site/merge.py", "--parts", str(scratch / "parts"), "--out",
                        str(scratch / "out")], cwd=viz, capture_output=True, text=True)
    print(p.stderr.strip())
    print(f"merge.py (no parts) rc={p.returncode}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
