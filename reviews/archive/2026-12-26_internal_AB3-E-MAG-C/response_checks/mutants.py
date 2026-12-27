# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Mutants of the three modules on a copy in the temporary folder: the review's (where the processing changed the text, the same mutant in the new text), the
processing's own and the step's own, from mutants_list.json. Run in the repository's root; the K-th of N parts."""
import argparse
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument("k", type=int, nargs="?", default=0)
ap.add_argument("n", type=int, nargs="?", default=1)
ap.add_argument("--set", choices=("review", "processing", "step"), default="review")
a = ap.parse_args()
M = [m for m in json.loads(pathlib.Path(__file__).with_name("mutants_list.json").read_text()) if m["set"] == a.set]
root = pathlib.Path(tempfile.mkdtemp())
shutil.copytree("lfphys", root / "lfphys", ignore=shutil.ignore_patterns("sources", "__pycache__"))
P = root / "lfphys/lfphys/theories/models"
env = {**os.environ, "PYTHONPATH": str(root / "lfphys")}


def passes(f):
    r = subprocess.run([sys.executable, "-m", "pytest", "-x", "-q", "-p", "no:cacheprovider", str(root / "lfphys/tests" / f"test_{f}")],
                       env=env, cwd=root, capture_output=True, text=True, timeout=600)
    return r.returncode == 0


for f in {m["file"] for m in M}:
    assert passes(f), f
killed = done = 0
for m in M[a.k::a.n]:
    p = P / m["file"]
    s = p.read_text()
    assert s.count(m["old"]) == 1, m
    p.write_text(s.replace(m["old"], m["new"]))
    try:
        dead = not passes(m["file"])
    except subprocess.TimeoutExpired:
        dead = True
    p.write_text(s)
    killed, done = killed + dead, done + 1
    print("killed" if dead else "LIVED ", m["file"], "|", " ".join(m["old"].split())[:80], "=>", " ".join(m["new"].split())[:90], flush=True)
print("killed", killed, "of", done)
