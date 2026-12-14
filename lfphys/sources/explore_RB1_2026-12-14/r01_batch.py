# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""RB1 design, step D-R01 (2026-12-14): run a list of r01_tdab.py cases in parallel (one process per CPU of the
container, one BLAS/FFT thread each) and write one JSON per case into a directory; cases already done are skipped.

The list is a JSON file: [{"name": "...", "args": ["--case", "switch", ...]}, ...]; a name may hold a sub-directory
("family/case"), one family per reference run of the analysis.

Usage (Docker): python -I r01_batch.py cases.json outdir --jobs 4
"""
import argparse
import json
import os
import sys
import time
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import r01_tdab  # noqa: E402


def one(item):
    name, argv, outdir = item
    path = os.path.join(outdir, name + ".json")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if os.path.exists(path):
        return name, "skipped", 0.0
    args = r01_tdab.parser().parse_args(argv)
    t0 = time.time()
    res = r01_tdab.run(args)
    with open(path + ".part", "w") as f:
        json.dump(res, f)
    os.replace(path + ".part", path)
    return name, f"vis={res['visibility']:.4f} phase={res['phase']:+.5f} steps={res['steps']} cpu={res['cpu_s']:.0f}s", \
        time.time() - t0


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("cases")
    p.add_argument("outdir")
    p.add_argument("--jobs", type=int, default=4)
    a = p.parse_args()
    os.makedirs(a.outdir, exist_ok=True)
    items = [(c["name"], c["args"], a.outdir) for c in json.load(open(a.cases))]
    with Pool(a.jobs) as pool:
        for name, msg, dt in pool.imap_unordered(one, items):
            print(f"{name}: {msg} ({dt:.0f} s)", flush=True)


if __name__ == "__main__":
    main()
