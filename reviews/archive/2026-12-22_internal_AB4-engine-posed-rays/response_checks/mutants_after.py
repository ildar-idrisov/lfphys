# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Response to review R-AB4b-RP: mutants of the processing's own changes, and the successor of the review's M23 (its
line changed), on a COPY of ``lfphys`` (never the repository).

Each mutant is one or more text replacements in the copy's ``core/optics/rays.py`` or ``core/optics/imaging.py``
(the original restored after each run); the step's two test files run against it (``pytest -x``); a mutant is
*killed* when a test fails. Most mutants undo one fix of the processing (the test added for it must fail).

Usage (Docker, a writable copy at /notes/mut/lf, this folder's parent at /rv):
    PYTHONPATH=/notes/mut/lf/lfphys python response_checks/mutants_after.py --copy /notes/mut/lf [--out FILE]
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--copy", required=True, help="root of the writable copy (holds lfphys/lfphys and lfphys/tests)")
ap.add_argument("--only", default="", help="comma-separated mutant ids")
ap.add_argument("--out", default="", help="write the results as JSON here too")
args = ap.parse_args()

RAYS, IMG = "lfphys/lfphys/core/optics/rays.py", "lfphys/lfphys/core/optics/imaging.py"
MUTANTS = {
    "M23' (successor of the review's M23) the ghost image only from two partial reflections on":
        (IMG, "ghost = r.n_partial > 0", "ghost = r.n_partial > 1"),
    "P01 S-1 undone: the light launched beside the entrance lands again":
        (IMG, "ci = np.flatnonzero(fol & np.isfinite(t)", "ci = np.flatnonzero(np.isfinite(t)"),
    "P02 S-1 in part: only the escaping launched rays dropped (a fold mirror behind a lens still lit)":
        (IMG, "        ok = r.surface[first] == int(entrance)\n", "        ok = r.surface[first] >= 0\n"),
    "P03 S-1: the missed light still counted in flux_out":
        (IMG, "esc = r.escaping & (r.medium == 0) & fol  #", "esc = r.escaping & (r.medium == 0)  #"),
    "P04 S-2 undone: no floor at a mirror's child":
        (RAYS, "if split:  # the floor, as for Fresnel's children", "if False:  # the floor, as for Fresnel's children"),
    "P05 S-2: the mirror's floor without split too":
        (RAYS, "if split:  # the floor, as for Fresnel's children", "if True:  # the floor, as for Fresnel's children"),
    "P06 N-2 undone: a total shadow refused":
        (IMG, "and not np.any(flux_window > 0) and not np.any(f_shadow > 0):", "and not np.any(flux_window > 0):"),
    "P07 N-3 undone: the default up jumps at |a_y| = 0.9":
        (RAYS, "if abs(ez[1]) < 1.0 - 1e-6 else", "if abs(ez[1]) < 0.9 else"),
    "P08 N-4 undone: r_p = NaN at grazing incidence":
        (RAYS, "        out[1] = np.where(q0 == 0.0, -1.0 + 0.0j, out[1])\n", ""),
    "P09 N-5 undone: a total reflection makes a ghost":
        (IMG, "ghost = r.n_partial > 0", "ghost = r.n_fresnel > 0"),
    "P10 N-5: n_partial counts the total reflections too":
        (RAYS, 'rkid["npr"] = base["npr"] + (~tir).astype(np.int64)', 'rkid["npr"] = base["npr"] + 1'),
    "P11 the Airy cone from the light that missed the entrance":
        (IMG, "e = r.escaping & (r.medium == 0) & _followed(r, entrance)", "e = r.escaping & (r.medium == 0)"),
}
root = Path(args.copy)
only = {s.strip() for s in args.only.split(",") if s.strip()}
results = {}
for name, spec in MUTANTS.items():
    if only and name.split()[0] not in only:
        continue
    path = root / spec[0]
    orig = path.read_text()
    text = orig
    ok = True
    for a, b in zip(spec[1::2], spec[2::2]):
        if text.count(a) != 1:
            ok = False
            break
        text = text.replace(a, b)
    if not ok:
        results[name] = "not applied (pattern not unique)"
        print(f"{name}: NOT APPLIED", flush=True)
        continue
    path.write_text(text)
    try:
        p = subprocess.run([sys.executable, "-m", "pytest", "-x", "-q", "-p", "no:cacheprovider",
                            str(root / "lfphys/tests/test_rays_posed.py"),
                            str(root / "lfphys/tests/test_imaging_mirrors.py")],
                           capture_output=True, text=True, cwd=str(root), timeout=900)
        tail = [ln for ln in p.stdout.splitlines() if ln.startswith("FAILED") or " passed" in ln or " failed" in ln]
        results[name] = ("killed" if p.returncode else "SURVIVED") + ": " + " | ".join(tail[-2:])
    finally:
        path.write_text(orig)
    print(f"{name}: {results[name]}", flush=True)
if args.out:
    with open(args.out, "w") as f:
        json.dump(results, f, indent=1)
