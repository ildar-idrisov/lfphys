# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Response to R-S38, F7 and N5: the review's 36 mutants on the processed world, and 12 more for the processing's own
changes, run on a COPY of the repository (never the working tree).

The review's mutants (``../scripts/s38_mutants.py``) are taken as written, except three whose text the processing
moved (the same change at its new place): M12 (the rule without the prominence: now in ``optics.seen_maxima``), M20
(Brewster's angle 0.57° off: now ``optics.plate_angle``) and M32 (the 50° plate at 55°: now ``kit.PLATE_OTHER_DEG``,
every reading). Each mutant replaces one exact text (its n-th occurrence) in one file of the copy, runs the world's
tests without a built atlas (``pytest -x``), records killed or survived, and restores the file. Usage (inside the
lfphys-viz image, the copy mounted at /lf):

  python3 mutants_after.py --root /lf --out out/mutants_after.json [--only M06,P01]
"""

import argparse
import importlib.util
import json
import subprocess
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("s38_mutants_review", HERE.parent / "scripts" / "s38_mutants.py")
R = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(R)
K, O, WD, VZ = R.K, R.O, R.WD, R.VZ

#: the review's mutants whose text moved in the processing: (id) -> (file, old, new, occurrence)
MOVED = {
    "M12": (O, "return [p for p in maxima if p[1] >= s and p[2] >= s]", "return [p for p in maxima if p[1] >= s]", 1),
    "M20": (O, "return math.atan(Mt.index(kit.PLATE_GLASS, kit.BREWSTER_NM).real)",
            "return math.atan(Mt.index(kit.PLATE_GLASS, kit.BREWSTER_NM).real) + 0.01", 1),
    "M32": (K, "PLATE_OTHER_DEG = 50.0", "PLATE_OTHER_DEG = 55.0", 1),
}

#: the processing's own mutants: (id, file, old, new, occurrence, what it breaks)
OWN = [
    ("P01", O, "return [p for p in maxima if p[1] >= s and p[2] >= s]",
     "return [p for p in maxima if p[1] >= s and p[2] >= 0.5 * s]", 1, "the rule's prominence at half the threshold"),
    ("P02", K, "SEEN_BAND = (0.003, 0.01, 0.03)", "SEEN_BAND = (0.002, 0.01, 0.03)", 1, "the sharper eye at 0.2 %"),
    ("P03", O, 'out[s] = {"n": n, "x_last": right[-1] if n else None, "ratio": (right[-1] / n / w_ref) if n else None}',
     'out[s] = {"n": n, "x_last": right[-1] if n else None, "ratio": (right[-1] / (n + 1) / w_ref) if n else None}', 1,
     "the band's spacing over n + 1"),
    ("P04", K, "BREWSTER_NM = 550.0", "BREWSTER_NM = 635.0", 1, "the plate set for the laser's 635 nm"),
    ("P05", O, "            elif setup == \"analyser\":\n                els = [P(alpha_deg)]",
     "            elif setup == \"analyser\":\n                els = [P(0.0), P(alpha_deg)]", 1,
     "a polariser before the analyser alone (polar_reading)"),
    ("P06", O, "    elif setup == \"analyser\":\n        els = [P(alpha_deg)]",
     "    elif setup == \"analyser\":\n        els = [P(0.0), P(alpha_deg)]", 1,
     "a polariser before the analyser alone (the lamp's colour, polar_reading_mono)"),
    ("P07", O, "ev, eh = math.cos(psi), math.sin(psi)", "ev, eh = math.sin(psi), math.cos(psi)", 1,
     "the analyser alone's closed form with the parts swapped"),
    ("P08", O, "frac = float(np.sum(np.abs(b0) ** 2 * _open_fraction(x, edges, DX)) / np.sum(np.abs(b0) ** 2))",
     "frac = float(np.sum(np.abs(U0) ** 2) / np.sum(np.abs(b0) ** 2))", 1, "the edge cells' power squared again (N1)"),
    ("P09", O, "return min(lo, 0) - G.MARGIN, max(hi, 0) + G.MARGIN",
     "return min(lo, 0) - G.MARGIN - 1, max(hi, 0) + G.MARGIN", 1, "the default window one order wider"),
    ("P10", WD, '"t_insert": T_INSERT, "light": "lamp", "I_max": float(np.max(self.Is))}',
     '"t_insert": T_INSERT, "light": "lamp", "I_max": 32.0}', 1, "the Watch's plot range fixed again (N8)"),
    ("P11", VZ, '"seed": 1, "poster": 16.5,', '"seed": 1, "poster": 18,', 1, "the poster at the dim 18 s"),
    ("P12", VZ, '{"at": 5.0, "text": T("Parallel again', '{"at": 5.5, "text": T("Parallel again', 1,
     "the «parallel» caption off the parallel moment (N3)"),
]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", required=True, help="the COPY of the repository")
    ap.add_argument("--out", default="out/mutants_after.json", help="the JSON output")
    ap.add_argument("--only", default="", help="comma-separated mutant ids")
    ap.add_argument("--timeout", type=float, default=1800.0, help="seconds per mutant run")
    a = ap.parse_args()
    root = Path(a.root)
    only = set(x for x in a.only.split(",") if x)
    todo = []
    for mid, f, old, new, occ, what in R.MUTANTS:
        if mid in MOVED:
            f, old, new, occ = MOVED[mid]
        todo.append((mid, f, old, new, occ, what))
    todo += OWN
    res = []
    for mid, f, old, new, occ, what in todo:
        if only and mid not in only:
            continue
        p = root / f
        src = p.read_text(encoding="utf-8")
        mut = R.nth_replace(src, old, new, occ)
        if mut is None:
            res.append({"id": mid, "what": what, "status": "not applied (text not found)"})
            print(mid, "NOT APPLIED", flush=True)
            continue
        p.write_text(mut, encoding="utf-8")
        t0 = time.time()
        try:
            r = subprocess.run(["python3", "-m", "pytest", "-x", "-q", "-p", "no:cacheprovider", str(root / R.TESTS)],
                               cwd=root, capture_output=True, text=True, timeout=a.timeout)
            st = "survived" if r.returncode == 0 else "killed"
            tail = [ln for ln in r.stdout.splitlines() if ln.startswith("FAILED") or "passed" in ln or "failed" in ln]
        except subprocess.TimeoutExpired:
            st, tail = "timeout", []
        finally:
            p.write_text(src, encoding="utf-8")
        res.append({"id": mid, "file": f, "what": what, "status": st, "moved": mid in MOVED,
                    "seconds": round(time.time() - t0, 1), "tail": tail[-3:]})
        print(mid, st, round(time.time() - t0, 1), tail[-2:], flush=True)
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    rv = [r for r in res if r["id"].startswith("M")]
    own = [r for r in res if r["id"].startswith("P")]
    summ = {"review_killed": sum(r["status"] == "killed" for r in rv), "review_total": len(rv),
            "own_killed": sum(r["status"] == "killed" for r in own), "own_total": len(own),
            "survived": [r["id"] for r in res if r["status"] != "killed"]}
    Path(a.out).write_text(json.dumps({"summary": summ, "mutants": res}, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(summ))


if __name__ == "__main__":
    main()
