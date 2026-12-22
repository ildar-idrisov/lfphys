# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review AB4 E-RP: mutation testing of the new code on a COPY of ``lfphys`` (never the snapshot itself).

Each mutant is one text replacement in the copy's ``core/optics/rays.py`` or ``core/optics/imaging.py`` (the original
restored after each run); the step's two new test files run against it (``pytest -x``); a mutant is *killed* when a
test fails. The copy's root is ``--copy`` (it must hold ``lfphys/lfphys/...``); PYTHONPATH must point at it.

Usage (Docker, a writable copy at /notes/mut/lf):
    PYTHONPATH=/notes/mut/lf/lfphys python mutants.py --copy /notes/mut/lf [--only M01,M02] [--out FILE]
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
    "M01 ideal mirror r_p = -1 (p sign of a perfect conductor)":
        (RAYS, "rs, rp = -np.ones(len(sel), complex), np.ones(len(sel), complex)",
         "rs, rp = -np.ones(len(sel), complex), -np.ones(len(sel), complex)"),
    "M02 coating's r_p without Born & Wolf's sign":
        (RAYS, 'out.append(r if pol == "s" else -r)', "out.append(r)"),
    "M03 coating's films in the wrong order":
        (RAYS, "for m, d in reversed(self.layers):", "for m, d in self.layers:"),
    "M04 the outgoing p vector taken as the incoming one":
        (RAYS, 'p_in, p_out = _cross(sv, Da), _cross(sv, Dn)\n    es = np.einsum("ikj,ij->ik", E, sv)',
         'p_in, p_out = _cross(sv, Da), _cross(sv, Da)\n    es = np.einsum("ikj,ij->ik", E, sv)'),
    "M05 TIR: the growing branch (phase sign)":
        (RAYS, "ct = np.sqrt((1.0 - (n1 / n2) ** 2 * sin2i).astype(complex))  # Im >= 0: the decaying branch\n"
               "            rs = (n1",
         "ct = np.conj(np.sqrt((1.0 - (n1 / n2) ** 2 * sin2i).astype(complex)))\n            rs = (n1"),
    "M06 the vertex-sheet check dropped":
        (RAYS, "good &= 1.0 - (1.0 + sh.K) * sh.c * z >= -1e-12", "pass"),
    "M07a no distance margin (_T_AHEAD = 0)": (RAYS, "_T_AHEAD = 1e-9  #", "_T_AHEAD = 0.0  #"),
    "M07b the departing root not excluded":
        (RAYS, "excl = [departing & first, departing & ~first]", "excl = [departing & False, departing & False]"),
    "M07c both (no margin, no exclusion)":
        (RAYS, "_T_AHEAD = 1e-9  #", "_T_AHEAD = 0.0  #",
         "excl = [departing & first, departing & ~first]", "excl = [departing & False, departing & False]"),
    "M08 the Newton step dropped":
        (RAYS, "            best = np.where(np.abs(corr) <= 1e-9 * (1.0 + np.abs(tb)), best - corr, best)\n    return best",
         "            best = best\n    return best"),
    "M09 the floor absolute, not relative to the launched ray":
        (RAYS, 'low = p < floor * p_launch[kid["origin"]]', "low = p < floor"),
    "M10 the coating's absorption not booked": (RAYS, 'led["mirror"] += float(', 'led["mirror"] += 0.0 * float('),
    "M11 the reflected child in the medium across": (RAYS, "rkid = dict(base, D=Dr, E=Er, med=in_side,",
                                                     "rkid = dict(base, D=Dr, E=Er, med=out_side,"),
    "M12 the screen's cut not passed to the children": (IMG, "excl[sel] = excl[pp] | cut[pp]", "excl[sel] = excl[pp]"),
    "M13 the screen's front and back swapped": (IMG, "front = da[ci] > 0", "front = da[ci] < 0"),
    "M14 the launch weight without the disc's obliquity":
        (IMG, "g = math.pi * rd * rd * Dc / (r * r * r) * np.maximum(D[:, 2], 0.0)",
         "g = math.pi * rd * rd / (r * r) * np.maximum(D[:, 2], 0.0)"),
    "M15 the bounding sphere 10 % too small":
        (IMG, "return srf.pose.points_to_global(np.array([[cu, cv, zc]]))[0], rad",
         "return srf.pose.points_to_global(np.array([[cu, cv, zc]]))[0], 0.9 * rad"),
    "M16 a coated mirror always seen from n = 1":
        (RAYS, "rs, rp = srf.coating.r(n_of[med], sin2i, lam)", "rs, rp = srf.coating.r(np.ones(len(sel)), sin2i, lam)"),
    "M17 Pose.rotated turns x the other way":
        (RAYS, "rotation((1, 0, 0), math.radians(rx))", "rotation((1, 0, 0), -math.radians(rx))"),
    "M18 no media check at refracting surfaces": (RAYS, "bad = in_side != med", "bad = np.zeros(len(sel), bool)"),
    "M19 the screens' x reversed": (IMG, "return self._pose.origin, M[:, 0], M[:, 1], M[:, 2]",
                                    "return self._pose.origin, -M[:, 0], M[:, 1], M[:, 2]"),
    "M20 the transmitted amplitude not scaled to the power factor":
        (RAYS, "g = 2.0 * np.sqrt(n1 * cosi * n2 * cost)\n                amp_s, amp_p = g / (n1 * cosi + n2 * cost), "
               "g / (n2 * cosi + n1 * cost)\n                Et",
         "g = 2.0 * n1 * cosi\n                amp_s, amp_p = g / (n1 * cosi + n2 * cost), "
         "g / (n2 * cosi + n1 * cost)\n                Et"),
    "M21 no bulk absorption in the posed trace":
        (RAYS, "att = np.where(kap > 0, np.exp(-4.0 * math.pi * kap * (tt * 1e6) / lam), 1.0)", "att = np.ones(n)"),
    "M22 the metal's growing branch": (RAYS, "np.sqrt(arg.real + 1j * np.abs(arg.imag))",
                                       "np.sqrt(arg.real - 1j * np.abs(arg.imag))"),
    "M23 the ghost image only from two Fresnel reflections on": (IMG, "ghost = r.n_fresnel > 0", "ghost = r.n_fresnel > 1"),
    "M24 the shadow only over the window, front only":
        (IMG, "cut_c = (in_win & front) if sh is None else ((np.abs(u) <= sh[0] / 2) & (np.abs(v) <= sh[1] / 2))",
         "cut_c = (in_win & front)"),
    "M25 a cylinder's normal radial in 3-D (its z kept)":
        (RAYS, "        if isinstance(sh, Cylinder):\n            N[:, 2] = 0.0\n", ""),
    "M26 a cylinder unbounded along its axis":
        (RAYS, "good &= np.abs(z) <= sh.half_length * (1.0 + 1e-12)", "pass"),
    "M27 the Airy cone by the mean ray, not the widest":
        (IMG, "sinU = float(np.max(np.linalg.norm(np.cross(r.D[e], m), axis=1)))",
         "sinU = float(np.mean(np.linalg.norm(np.cross(r.D[e], m), axis=1)))"),
    "M28 the bounding sphere's centre at the vertex":
        (IMG, "return srf.pose.points_to_global(np.array([[cu, cv, zc]]))[0], rad",
         "return srf.pose.points_to_global(np.array([[cu, cv, 0.0]]))[0], rad"),
    "M29 a mirror's absorbing back reflects as well":
        (RAYS, "back = ~refl\n", "refl = refl | True\n                back = ~refl\n"),
    "M30 the polygon's edge tolerance 1e-3 mm (faces overlap)":
        (RAYS, "tol = 1e-12 * max(1.0, self.rmax)", "tol = 1e-3 * max(1.0, self.rmax)"),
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
                            str(root / "lfphys/tests/test_rays_posed.py"), str(root / "lfphys/tests/test_imaging_mirrors.py")],
                           capture_output=True, text=True, cwd=str(root), timeout=900)
        tail = [ln for ln in p.stdout.splitlines() if ln.startswith("FAILED") or " passed" in ln or " failed" in ln]
        results[name] = ("killed" if p.returncode else "SURVIVED") + ": " + " | ".join(tail[-2:])
    finally:
        path.write_text(orig)
    print(f"{name}: {results[name]}", flush=True)
if args.out:
    with open(args.out, "w") as f:
        json.dump(results, f, indent=1)
