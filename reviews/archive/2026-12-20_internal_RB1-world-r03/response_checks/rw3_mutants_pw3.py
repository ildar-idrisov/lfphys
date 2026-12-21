# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""[PW3, the processing of R-W3: the review's rw3_mutants.py with the four mutants whose original lines the processing
rewrote re-aimed at the new lines, the mutation the same (M1, M2: the normaliser at θ = 2° / x = 1 λ, now without the
climb to the central maximum; M4: κ_far(0) kept down to a hundredth of the threshold, now in ``far0_values``; M16: the
connected amplitudes ÷ |A_ABC|², now in ``far0_values``); every other mutant unchanged.]

Review R-W3 (RB1, world r03_sorkin_plate_2d): one-line mutants of the world against its own fast tests.

Each mutant is a copy of the world's folder (``--src``, read-only) in ``--work``/<id>/r03_sorkin_plate_2d with one
replacement applied (the original text must occur exactly once); the world's test file of that copy runs in its own
pytest process with the copy first on the path (the repository's other packages from ``--repo``), without a built
atlas (``LFVIZ_R03_ATLAS`` unset: the fast tests). A mutant is caught when a test fails. The repository is never
written; the copies stay in ``--work``.

Usage: python3 rw3_mutants.py --src /lf/visualizations/r03_sorkin_plate_2d --repo /lf --work /work/mut [--jobs 6]
       [--only M1 M2 ...]
"""
from __future__ import annotations

import argparse
import os
import re
import shutil
import subprocess
import time
from pathlib import Path

#: (id, file in the world folder, original, replacement, what it breaks)
MUTANTS = [
    ("M0", None, None, None, "no mutation (the copy's tests must pass)"),
    ("M1", "engine/apparatus.py", "an = SK.analyse(A=A, centre=j0, peak=True)", "an = SK.analyse(A=A, centre=j0 + 4)",
     "the far field's κ normalised at θ = 2° instead of 0"),
    ("M2", "engine/apparatus.py", "an = SK.analyse(P=P, centre=bench.i0, peak=True)",
     "an = SK.analyse(P=P, centre=bench.i0 + 8)",
     "the screen's κ normalised at x = 1 λ instead of 0"),
    ("M3", "engine/apparatus.py", "    return max(dev, devf)", "    return 0.0 * max(dev, devf)",
     "the mirror-symmetry check cannot fail"),
    ("M4", "viz.py", "\"kf0\": keep(res[\"kf0\"], np.abs(res[\"kf0\"]) >= res_far0)",
     "\"kf0\": keep(res[\"kf0\"], np.abs(res[\"kf0\"]) >= 0.01 * res_far0)",
     "κ_far(0) shown down to a hundredth of the threshold"),
    ("M5", "engine/apparatus.py", "                V = V + Vw * E0 * strip", "                V = V + 0.5 * Vw * E0 * strip",
     "a mask of half the wall's height"),
    ("M6", "engine/apparatus.py", "OTHER_V, OTHER_W = 2.5, 2.0", "OTHER_V, OTHER_W = 2.5, 0.2",
     "the absorbing plug ten times weaker"),
    ("M7", "engine/apparatus.py", "cur = p * np.exp(1j * self.E * t / self.grid.hbar)",
     "cur = p * np.exp(-1j * self.E * t / self.grid.hbar)", "the stationary images at −E (phase sign)"),
    ("M8", "engine/apparatus.py", "acc += wE[i] / (2 * math.pi) * np.abs(", "acc += 1.0 / (2 * math.pi) * np.abs(",
     "the energy-integrated far field without its energy weights"),
    ("M9", "engine/apparatus.py", "dz = float(Lz) - bench.zF", "dz = float(Lz) - bench.zF + 0.5",
     "κ against the distance propagated λ/2 too far"),
    ("M10", "engine/apparatus.py", "LEFTOVER_SHARE = 1e-2", "LEFTOVER_SHARE = 1e4",
     "the leftover check cannot fail"),
    ("M11", "engine/apparatus.py", "END_FACTOR = 1.1 ", "END_FACTOR = 1.0 ", "the common end at the slowest run's time"),
    ("M12", "engine/apparatus.py", "V = V + self.window_V * E0 * holes[\"B\"] * pz",
     "V = V + 0.5 * self.window_V * E0 * holes[\"B\"] * pz", "the window at half its height"),
    ("M13", "engine/apparatus.py", "out[\"err_near0\"] = abs(out[\"kn0\"] - out[\"comp\"][\"kn0\"])",
     "out[\"err_near0\"] = 0.0 * abs(out[\"kn0\"] - out[\"comp\"][\"kn0\"])", "the companion's error at x = 0 zero"),
    ("M14", "engine/apparatus.py", "FACES = (8.0, 4.0, 4)", "FACES = (6.0, 2.0, 2)",
     "the window's faces back to the reflecting quadratic ones"),
    ("M15", "engine/apparatus.py", "self.z_line = 3.8 * plate.w + 0.5", "self.z_line = 1.0 * plate.w + 0.5",
     "the light sheet's far-field line inside the sheet's tail"),
    ("M16", "viz.py", "con = {T_: np.abs(far[\"connected\"][T_][:, j0]) / A0 for T_ in AP.CLOSURES}",
     "con = {T_: np.abs(far[\"connected\"][T_][:, j0]) / A0 ** 2 for T_ in AP.CLOSURES}",
     "the shown connected amplitudes divided by |A_ABC|² instead of |A_ABC|"),
    ("M17", "engine/apparatus.py", "lo, hi = (0.8, 1.2) if sz >= 1.5 else (0.65, 1.35)",
     "lo, hi = (0.95, 1.05) if sz >= 1.5 else (0.65, 1.35)",
     "the κ_far(0, E) curve and the faces' check over 0.95–1.05 only"),
    ("M18", "engine/apparatus.py", "\"kf_max\": np.max(np.abs(kf[:, in30]), axis=1)}",
     "\"kf_max\": np.max(np.abs(kf), axis=1)}", "the largest |κ_far| over |θ| ≤ 60° instead of 30°"),
    ("M19", "engine/apparatus.py", "D = 2.0 * self.sz * math.sqrt(math.log(1.0 / self.start_tol))",
     "D = 0.5 * self.sz * math.sqrt(math.log(1.0 / self.start_tol))", "the packet started overlapping the plate"),
    ("M20", "viz.py", "lim = 0.05 * max(res[\"kn_max\"], 1e-300)", "lim = 5.0 * max(res[\"kn_max\"], 1e-300)",
     "the companion's 5 % target a 500 % one"),
    ("M21", "engine/apparatus.py", "            if plug is not None:\n                V = V + plug[0]",
     "            if plug is not None and s != \"C\":\n                V = V + plug[0]",
     "the other plug / a plug of its own V and W missing in slit C"),
]


def apply(src: Path, dst: Path, rel, old, new):
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__"))
    if rel is None:
        return
    f = dst / rel
    s = f.read_text(encoding="utf-8")
    n = s.count(old)
    if n != 1:
        raise SystemExit(f"{rel}: {old!r} occurs {n} times")
    f.write_text(s.replace(old, new), encoding="utf-8")


def run_one(args):
    mid, rel, old, new, what, src, repo, work = args
    root = Path(work) / mid
    world = root / "r03_sorkin_plate_2d"
    apply(Path(src), world, rel, old, new)
    env = dict(os.environ)
    env.pop("LFVIZ_R03_ATLAS", None)
    env["PYTHONPATH"] = ":".join([str(root), f"{repo}/visualizations", f"{repo}/visualizations/server", f"{repo}/lfphys"])
    t0 = time.time()
    p = subprocess.run(["python3", "-m", "pytest", "-q", "-p", "no:cacheprovider", "--rootdir", str(root),
                        str(world / "tests" / "test_r03_sorkin_plate_2d.py")], env=env, cwd=str(root),
                       capture_output=True, text=True)
    out = p.stdout + p.stderr
    (root / "pytest.txt").write_text(out, encoding="utf-8")
    failed = sorted(set(re.findall(r"^FAILED \S+::(\S+)", out, re.M)))
    errors = sorted(set(re.findall(r"^ERROR \S+::(\S+)", out, re.M)))
    summ = [ln for ln in out.splitlines() if re.search(r"\d+ (passed|failed|error)", ln)]
    return {"id": mid, "what": what, "rc": p.returncode, "failed": failed, "errors": errors,
            "summary": summ[-1] if summ else out[-300:], "s": time.time() - t0}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", required=True)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--work", required=True)
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--only", nargs="*", default=None)
    ap.add_argument("--dry", action="store_true", help="only apply every mutant to its copy (no tests)")
    a = ap.parse_args()
    if a.dry:
        for m in MUTANTS:
            apply(Path(a.src), Path(a.work) / m[0] / "r03_sorkin_plate_2d", m[1], m[2], m[3])
            print(m[0], "applied")
        return
    todo = [(m[0], m[1], m[2], m[3], m[4], a.src, a.repo, a.work) for m in MUTANTS if not a.only or m[0] in a.only]
    from multiprocessing import get_context
    t0 = time.time()
    with get_context("fork").Pool(a.jobs) as pool:
        res = pool.map(run_one, todo, chunksize=1)
    print(f"# rw3_mutants.py (review R-W3; Docker lfphys-viz, CPU, {a.jobs} processes); wall {time.time() - t0:.0f} s")
    print("# a mutant is caught when a test of the world's fast tests fails (no built atlas)")
    for r in res:
        verdict = "no mutation" if r["id"] == "M0" else ("CAUGHT" if r["rc"] != 0 else "survives")
        print(f"{r['id']:4s} {verdict:11s} {r['what']}")
        print(f"     {r['summary']}  ({r['s']:.0f} s)" + (f"; failed: {', '.join(r['failed'])}" if r["failed"] else "")
              + (f"; errors: {', '.join(r['errors'])}" if r["errors"] else ""))


if __name__ == "__main__":
    main()
