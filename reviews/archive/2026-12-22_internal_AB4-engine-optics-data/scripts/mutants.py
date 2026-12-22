# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review of AB4 step E-DATA: do the step's tests catch errors? Each mutant changes one thing in a COPY of the
snapshot's ``lfphys`` package (never the snapshot itself), then runs ``tests/test_optics_data.py`` and
``tests/test_materials.py`` on it; a mutant is killed when a test fails.

Usage: python mutants.py CLEAN_COPY_ROOT WORK_DIR [--only ID ...]
  CLEAN_COPY_ROOT  a copy of the repository (its ``lfphys/`` is copied afresh for every mutant)
  WORK_DIR         a writable scratch folder (``WORK_DIR/lfphys`` is replaced for every mutant)
"""
import argparse
import os
import shutil
import subprocess
import sys

DO = "lfphys/core/data_optics.py"
DA = "lfphys/core/data.py"
MA = "lfphys/core/optics/materials.py"

#: id, file, old text, new text, what it simulates
MUTANTS = [
    ("tau_value", DO, "610 5.164E-01", "610 5.146E-01", "a transposed digit in RG610's tau_i at 610 nm"),
    ("tau_value_vg9", DO, "520 6.980E-01\n530 6.980E-01", "520 6.980E-01\n530 6.890E-01",
     "a transposed digit in VG9's tau_i at its peak (530 nm)"),
    ("tau_bg25", DO, "BG25_TAU = \"\"\"\n200 <1.000E-05", "BG25_TAU = \"\"\"\n200 <1.000E-05", "(control: no change)"),
    ("rubin_k", DA, "0.65 8.371E-7", "0.65 8.731E-7", "a transposed digit in Rubin's clear-glass kappa at 0.65 um"),
    ("rubin_k_exp", DA, "1.00 4.591E-6", "1.00 4.591E-7", "a wrong exponent in Rubin's kappa at 1.00 um"),
    ("boro_node", DA, "1014.0 1.463", "1014.0 1.462", "BOROFLOAT 33's three-decimal node at 1014 nm off by one unit"),
    ("chart_value", DO, "0.6612 0.673 0.6774", "0.6612 0.637 0.6774", "a transposed digit in the red patch's reflectance"),
    ("chart_swap_rows", DO, "('blue', 'green', 'red', 'yellow', 'magenta', 'cyan')",
     "('blue', 'green', 'red', 'yellow', 'cyan', 'magenta')", "two patch names swapped (magenta, cyan)"),
    ("pol_single", DO, "633 0.3757", "633 0.3775", "a digit error in the polariser's single curve at 633 nm"),
    ("pol_crossed", DO, "633 0.3757 0.2821 2.019e-05", "633 0.3757 0.2821 2.910e-05",
     "a digit error in the crossed curve at 633 nm"),
    ("pol_k2", DO, "return _out(ts + r), _out(tc / (ts + r))", "return _out(ts + r), _out(ts - r + 0 * tc)",
     "k2 by the cancelling root (round-off)"),
    ("hg_line", DO, "5460.735 500 P BAL50", "5460.753 500 P BAL50", "a transposed digit in Hg's green line"),
    ("he_line", DO, "5875.6148", "5875.6184", "a transposed digit in He's d line"),
    ("laser", DO, '"ld_471791": {"maker": "LD Didactic", "lambda_nm": 635.0',
     '"ld_471791": {"maker": "LD Didactic", "lambda_nm": 650.0', "the design's 650 nm back in"),
    ("pd_formula", DO, "return _out(2 * n / (n * n + 1))", "return _out(1 - ((n - 1) / (n + 1)) ** 2)",
     "P as one face's transmittance instead of the slab's"),
    ("bouguer", DO, "r = d / d_ref", "r = d_ref / d if np.all(np.asarray(d) > 0) else d / d_ref", "the ratio inverted"),
    ("below_limit", DO, "out = np.where(node, f.bound[k], f.bound[k] | f.bound[k + 1])",
     "out = np.where(node, f.bound[k], f.bound[k])", "the bound flag of an interval taken from its left node only"),
    ("sellmeier_B1", DO, '"B": (1.2549, 0.0002, 0.7981)', '"B": (1.2594, 0.0002, 0.7981)',
     "a transposed digit in RG610's B1"),
    ("colour_A", DO, '"A": {"x": (\'0.663\', \'0.690\', \'0.697\')', '"A": {"x": (\'0.663\', \'0.690\', \'0.679\')',
     "a transposed digit in RG610's printed x under A at 3 mm"),
    ("power_deriv", MA, "return sum(c * p * u ** (p - 1) for c, p in self.spec[\"terms\"] if p != 0) / 1000.0",
     "return sum(c * p * u ** (p - 1) for c, p in self.spec[\"terms\"] if p > 0) / 1000.0",
     "the derivative of the 1/lambda^2 term dropped"),
    ("table_n_prec", MA, "self.q_n = np.array([_half_unit(r[1]) for r in text])",
     "self.q_n = np.array([5e-6 for r in text])", "the three-decimal nodes given five-decimal precision"),
    ("lamp_range", DO, "if not (350.0 <= lo_nm <= hi_nm <= 800.0):", "if not (300.0 <= lo_nm <= hi_nm <= 800.0):",
     "the lamp range's refusal loosened"),
]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("clean")
    ap.add_argument("work")
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args()
    results = []
    for mid, rel, old, new, what in MUTANTS:
        if a.only and mid not in a.only:
            continue
        dst = os.path.join(a.work, "lfphys")
        shutil.rmtree(dst, ignore_errors=True)
        shutil.copytree(os.path.join(a.clean, "lfphys"), dst)
        path = os.path.join(dst, rel)
        src = open(path, encoding="utf-8").read()
        if src.count(old) != 1:
            results.append((mid, "NOT APPLIED", src.count(old), what))
            continue
        open(path, "w", encoding="utf-8").write(src.replace(old, new))
        env = dict(os.environ, PYTHONPATH=dst, PYTHONDONTWRITEBYTECODE="1")
        p = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider",
                            "tests/test_optics_data.py", "tests/test_materials.py"],
                           cwd=dst, env=env, capture_output=True, text=True)
        tail = [ln for ln in p.stdout.splitlines() if ln.startswith("FAILED") or " passed" in ln or "error" in ln]
        status = "unchanged" if old == new else ("KILLED" if p.returncode else "SURVIVED")
        results.append((mid, status, tail[:2], what))
        print(mid, status, tail[:2], flush=True)
    print()
    for r in results:
        print(f"{r[0]:16s} {r[1]:11s} {r[3]}  {r[2]}")


if __name__ == "__main__":
    main()
