# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Response to review R-AB4b-DATA (S4): the review's mutants (``../scripts/mutants.py``, its list imported unchanged)
on the processed code, plus the response's own; each on a COPY of the repository's ``lfphys`` package, the two test
files of the review run on it, twice: with the whole of ``tests/test_optics_data.py`` and without its digest test
(``test_the_tables_are_the_checked_ones``), to show what the quoted spot values and the identification catch alone.
Two of the review's mutants name text that the response replaced (a lamp line's row and the range check): their
equivalents on the new text are run under the same ids with the suffix «*».

Usage: python mutants_after.py CLEAN_COPY_ROOT WORK_DIR [--only ID ...]
"""
import argparse
import importlib.util
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DO = "lfphys/core/data_optics.py"
DA = "lfphys/core/data.py"

#: the review's mutants whose text the response replaced -> the same error on the new text
EQUIVALENT = {
    "hg_line": (DO, "5460.735 strong", "5460.753 strong", "a transposed digit in Hg's green line"),
    "lamp_range": (DO, "if not (350.0 <= lo_nm <= 800.0 and 350.0 <= hi_nm <= 800.0):",
                   "if not (300.0 <= lo_nm <= 800.0 and 300.0 <= hi_nm <= 800.0):", "the lamp range's refusal loosened"),
}

#: the response's own mutants (its changes)
OWN = [
    ("s1_row_dropped", DO, 'RG610_TAU = """\n200 <1.0E-05\n', 'RG610_TAU = """\n', "RG610's first printed row dropped again"),
    ("s1_bound_text", DO, 'GG495_TAU = """\n200 <1.0E-05', 'GG495_TAU = """\n200 1.0E-05',
     "GG495's 200 nm row read without its «<»"),
    ("line_class", DO, "5460.735 strong", "5460.735 medium", "Hg's green line's class changed"),
    ("line_component", DO, "5875.6148 strong 5875.6404 5875.9663", "5875.6148 strong 5875.6404",
     "a component of He's d line dropped"),
    ("he_r_digit", DO, "7065.1771 medium", "7065.1717 medium", "a transposed digit in He's r line"),
    ("na_d1", DO, "5895.924 strong", "5895.942 strong", "a transposed digit in Na's D1 line"),
    ("below_limit_d0", DO, "        out = out & (d > 0)\n", "        out = out & True\n",
     "a bound reported with no glass (d = 0)"),
    ("empty_range", DO, "    if lo_nm > hi_nm:\n", "    if False:\n", "an empty lamp range returns no lines"),
    ("chart_swap_sky_flower", DO, "('dark skin', 'light skin', 'blue sky', 'foliage', 'blue flower', 'bluish green')",
     "('dark skin', 'light skin', 'blue flower', 'foliage', 'blue sky', 'bluish green')",
     "blue sky and blue flower swapped"),
    ("chart_value_white", DO, "0.8794 0.8784 0.8774", "0.8794 0.8748 0.8774", "a transposed digit in white 9.5"),
    ("sellmeier_C2", DO, '"C": (0.009397, 0.15104, 106.389)', '"C": (0.009397, 0.15140, 106.389)',
     "a transposed digit in GG495's C2"),
    ("rubin_k_250", DA, "2.50 6.324E-6", "2.50 6.342E-6", "a transposed digit in Rubin's kappa at 2.50 um"),
    ("pol_crossed_450", DO, "450 0.3803 0.2888 1.024e-03", "450 0.3803 0.2888 1.042e-03",
     "a transposed digit in the crossed curve at 450 nm"),
    ("rubin_k_clear_low_iron", DA, "0.55 2.200E-7", "0.55 4.632E-8", "the low-iron glass's kappa at 0.55 um"),
]

DIGEST = "tests/test_optics_data.py::test_the_tables_are_the_checked_ones"


def run(clean, work, rel, old, new, deselect):
    dst = os.path.join(work, "lfphys")
    shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(os.path.join(clean, "lfphys"), dst)
    path = os.path.join(dst, rel)
    src = open(path, encoding="utf-8").read()
    if src.count(old) != 1:
        return f"NOT APPLIED ({src.count(old)})", ""
    open(path, "w", encoding="utf-8").write(src.replace(old, new))
    env = dict(os.environ, PYTHONPATH=dst, PYTHONDONTWRITEBYTECODE="1")
    cmd = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests/test_optics_data.py",
           "tests/test_materials.py"] + (["--deselect", DIGEST] if deselect else [])
    p = subprocess.run(cmd, cwd=dst, env=env, capture_output=True, text=True)
    failed = sorted({ln.split("::")[1].split(" ")[0].split("[")[0] for ln in p.stdout.splitlines()
                     if ln.startswith("FAILED")})
    return ("unchanged" if old == new else ("KILLED" if p.returncode else "SURVIVED")), ",".join(failed)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("clean")
    ap.add_argument("work")
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args()
    spec = importlib.util.spec_from_file_location("review_mutants", os.path.join(HERE, "..", "scripts", "mutants.py"))
    rm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rm)
    todo = []
    for mid, rel, old, new, what in rm.MUTANTS:
        if mid in EQUIVALENT:
            rel, old, new, what = EQUIVALENT[mid]
            mid += "*"
        todo.append(("review", mid, rel, old, new, what))
    todo += [("response", *m) for m in OWN]
    counts = {}
    for origin, mid, rel, old, new, what in todo:
        if a.only and mid.rstrip("*") not in a.only:
            continue
        full, f1 = run(a.clean, a.work, rel, old, new, False)
        alone, f2 = run(a.clean, a.work, rel, old, new, True)
        print(f"{origin:8s} {mid:22s} with digest {full:9s} without {alone:9s} | {what} | {f2 or f1}", flush=True)
        if full != "unchanged":
            c = counts.setdefault(origin, [0, 0, 0])
            c[0] += 1
            c[1] += full == "KILLED"
            c[2] += alone == "KILLED"
    for origin, (n, k1, k2) in counts.items():
        print(f"{origin}: {n} mutants; killed with the digest test {k1}/{n}, without it {k2}/{n}")


if __name__ == "__main__":
    main()
