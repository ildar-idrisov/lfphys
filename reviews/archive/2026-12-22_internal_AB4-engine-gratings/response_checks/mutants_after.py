# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Response to review R-GR: the processing's own mutants of the changed code of ``core.optics.gratings`` (the
Rayleigh limit, the floor of beta inside layers, the window of orders, the estimate, the index check, the singular
refusal) against ``tests/test_gratings.py``, run like the review's ``scripts/mutants.py`` (whose 30 mutants are run by
that script itself): one textual change at a time on a COPY of the repository (``--root``; a root holding
``reviews/`` is refused), ``pytest -x``, the file restored. Output: response_checks/out/mutants_after.txt."""

import argparse
import os
import subprocess
import sys

G = "lfphys/lfphys/core/optics/gratings.py"

MUTANTS = [
    ("P01 no Rayleigh limit (the plain solve at an anomaly)", G,
     "    if not (g_in.any() or g_out.any()):\n        return _solve(", "    if True:\n        return _solve("),
    ("P02 the grazing order's efficiency kept", G, 'res["R"] = np.where(g_in, 0.0, res["R"])', 'res["R"] = res["R"]'),
    ("P03 the limit from one side only", G, "for s in (-1, 1))", "for s in (1, 1))"),
    ("P04 no floor of beta inside layers", G, "BETA_FLOOR = 1e-5", "BETA_FLOOR = 0.0"),
    ("P05 a window leaving out propagating orders accepted", G, "        if p_lo < lo or p_hi > hi:\n",
     "        if False:\n"),
    ("P06 no margin in the default window", G, "MARGIN = 20", "MARGIN = 0"),
    ("P07 the default window from the incidence medium only", G,
     "n_max = max([nin, nout.real] + [n.real for L in layers for n in [L.background] + [b[2] for b in L.blocks]])",
     "n_max = nin"),
    ("P08 the estimate on fewer than five orders as before (0.0)", G, "        if span < 4:\n", "        if False:\n"),
    ("P09 a negative Re n accepted", G, "n.real >= 0 and n.imag >= 0", "n.imag >= 0"),
    ("P10 a singular interface solve escapes uncoded", G,
     "        except np.linalg.LinAlgError:\n            sol = np.full(rhs.shape, np.nan, complex)",
     "        except ZeroDivisionError:\n            sol = np.full(rhs.shape, np.nan, complex)"),
    ("P12 grating equation sign in the solve (the review's M07, whose line now occurs twice)", G,
     "kx = nin * math.sin(theta) + m * (wavelength / period)  # k_xm / k0",
     "kx = nin * math.sin(theta) - m * (wavelength / period)  # k_xm / k0"),
    ("P13 grating equation sign in the Rayleigh test", G,
     "    m = np.arange(lo, hi + 1)\n    kx = nin * math.sin(theta) + m * (wavelength / period)\n",
     "    m = np.arange(lo, hi + 1)\n    kx = nin * math.sin(theta) - m * (wavelength / period)\n"),
    ("P11 the exit's propagating orders not required in a window", G, "            need.append((int(m.min()), int(m.max())))",
     "            pass"),
]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--root", required=True, help="a COPY of the repository (no reviews/ folder)")
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "out",
                                                  "mutants_after.txt"))
    a = ap.parse_args()
    if os.path.exists(os.path.join(a.root, "reviews")):
        sys.exit("refused: the root holds reviews/ (use a copy)")
    lines = []
    for name, path, old, new in MUTANTS:
        fp = os.path.join(a.root, path)
        src = open(fp).read()
        n = src.count(old)
        if n != 1:
            lines.append(f"{name}: NOT APPLIED (pattern found {n} times)")
            print(lines[-1], flush=True)
            continue
        open(fp, "w").write(src.replace(old, new))
        try:
            pr = subprocess.run([sys.executable, "-m", "pytest", "-p", "no:cacheprovider", "-x", "-q",
                                 "lfphys/tests/test_gratings.py"], cwd=a.root, capture_output=True, text=True,
                                timeout=900)
            tail = [l for l in pr.stdout.splitlines() if "passed" in l or "failed" in l or "error" in l.lower()]
            first = next((l for l in pr.stdout.splitlines() if l.startswith("FAILED")), "")
            verdict = "killed" if pr.returncode else "SURVIVED"
            lines.append(f"{name}: {verdict} ({tail[-1] if tail else pr.returncode}) {first[:140]}")
        finally:
            open(fp, "w").write(src)
        print(lines[-1], flush=True)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w") as fh:
        fh.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
