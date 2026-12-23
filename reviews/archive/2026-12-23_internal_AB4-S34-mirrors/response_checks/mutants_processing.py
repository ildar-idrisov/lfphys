# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Processing of review AB4-S34: the processing's own mutants of the changed code (successors of the review's mutants
whose text the fixes changed, and mutants of the new code), run as the review's ``scripts/mutants.py`` runs its own: on
a COPY of the repository (``--tree``, writable, never the working tree), one text replaced in one file, the world's
tests without ``LFVIZ_S34_ATLAS`` (``python3 -m pytest -q -x s34_mirrors/tests`` from ``<tree>/visualizations``), the
file restored. Prints one line per mutant: killed / SURVIVED, and the first failing test.

    python3 mutants_processing.py --tree /lf [--only P01,P02]
"""
import argparse
import os
import subprocess
from pathlib import Path

W = "visualizations/s34_mirrors/"
MUTANTS = [
    ("P01 (M09's successor) no cos at the picture in the exact weight", W + "engine/bench.py",
     "w = np.maximum(D[:, 2], 0.0) * np.abs(np.einsum(", "w = np.abs(np.einsum("),
    ("P02 (F-4 undone) the weight without the surface's slope", W + "engine/bench.py",
     "return np.stack([-c * ux / q, -c * uy / q, np.ones_like(ux)], axis=-1)",
     "return np.stack([0.0 * ux, 0.0 * uy, np.ones_like(ux)], axis=-1)"),
    ("P03 (F-1 undone) the last lit position taken for the sharpest", W + "engine/bench.py",
     "if k == lit[-1] or k == lit[0]:", "if False:"),
    ("P04 (F-1) the refined minimum at the stop kept", W + "engine/bench.py",
     "if j == litf[-1] and litf[-1] < len(fine) - 1:", "if False:"),
    ("P05 (F-2 undone) the estimate a constant 60 positions", W + "worlds.py",
     "return (B.memory_estimate(n), T(", "return (B.memory_estimate(60), T("),
    ("P06 (F-2) no cap on the positions", W + "worlds.py",
     "if len(self.positions) > B.MAX_POSITIONS:", "if False:"),
    ("P07 (F-3) the dark strip not recognised", W + "worlds.py",
     'self.dark = all(pl["light"] <= 0.0 for pl in planes)', "self.dark = False"),
    ("P08 (F-9) the glass plate's back-face ray inside the glass not «main»", W + "engine/disc.py",
     'if kind == "glass" and npart == 1 and gen == 2:', "if False:"),
    ("P09 (F-3) the drawn rays' card half as large", W + "worlds.py",
     "hit = (f > 0) & (f < 1) & (np.abs(X @ ex) <= half) & (np.abs(X @ ey) <= half)",
     "hit = (f > 0) & (f < 1) & (np.abs(X @ ex) <= half / 2) & (np.abs(X @ ey) <= half / 2)"),
    ("P10 (F-17) the golden section finds the narrowest gap", W + "lab.py", "if f1 > f2:", "if f1 < f2:"),
    ("P11 (F-1) the reason «end» for a stop", W + "engine/bench.py",
     '            why[name] = "stopped"\n            out["stop_at"] = float(zs[lit[-1]])',
     '            why[name] = "end"\n            out["stop_at"] = float(zs[lit[-1]])'),
    ("P13 (F-3) the Airy check on a dark strip", W + "worlds.py",
     "if sb is not None and not self.dark:", "if sb is not None:"),
    ("P14 (F-3) the sharpest place compared with the formula on a dark strip", W + "worlds.py",
     'if self.best.get("s_best") is not None and not self.dark:', 'if self.best.get("s_best") is not None:'),
    ("P12 (F-3) the readouts of a dark strip kept", W + "worlds.py",
     "            for key in (\"s_best\", \"s_bx\", \"s_by\", \"s_t\", \"s_s\", \"m_img\", \"s_front\", \"sep2\"):\n"
     "                meas[key] = None",
     "            for key in (\"s_best\", \"s_bx\", \"s_by\", \"s_t\", \"s_s\", \"m_img\", \"s_front\", \"sep2\"):\n"
     "                pass"),
]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tree", required=True, help="a writable copy of the repository")
    ap.add_argument("--only", default="", help="comma-separated mutant ids (P01,…) to run")
    a = ap.parse_args()
    tree = Path(a.tree)
    only = {x for x in a.only.split(",") if x}
    env = dict(os.environ)
    env.pop("LFVIZ_S34_ATLAS", None)
    for mid, f, old, new in MUTANTS:
        if only and mid.split()[0] not in only:
            continue
        p = tree / f
        src = p.read_text(encoding="utf-8")
        if src.count(old) != 1:
            print(f"{mid}: text found {src.count(old)} times: not run", flush=True)
            continue
        p.write_text(src.replace(old, new), encoding="utf-8")
        try:
            r = subprocess.run(["python3", "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", "s34_mirrors/tests"],
                               cwd=tree / "visualizations", env=env, capture_output=True, text=True, timeout=3600)
            out = r.stdout.strip().splitlines()
            first = next((ln for ln in out if ln.startswith("FAILED") or ln.startswith("ERROR")), "")
            print(f"{mid}: {'killed' if r.returncode else 'SURVIVED'} | {out[-1] if out else ''} | {first[:160]}",
                  flush=True)
        finally:
            p.write_text(src, encoding="utf-8")


if __name__ == "__main__":
    main()
