# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""P-E3 (2026-12-19, the processing of review R-E3): the review's mutant harness (``re3_mutants.py``, copied, its
MUTANTS replaced) on the code P-E3 added: would a plausible bug in it pass the unit tests? Each mutant changes one line of
``core/quantum/sorkin.py`` or ``core/quantum/line_spectrum.py`` (the source read from the repository, edited in
memory, executed as a sibling module and its functions put in place of the originals; nothing is written to the
repository), then runs ``tests/test_sorkin.py`` and ``tests/test_line_spectrum.py`` in a fresh interpreter.

Usage: python pe3_mutants_new.py            (every mutant, a table)
       python pe3_mutants_new.py --prefix N1 (the mutants whose names start with N1)
       python pe3_mutants_new.py --one NAME  (one mutant: patch and run pytest; used by the table)
"""
from __future__ import annotations

import argparse
import subprocess
import sys
import types

ROOT = "/lf/lfphys"  # root path: the repository mounted read-only at /lf
TESTS = [f"{ROOT}/tests/test_sorkin.py", f"{ROOT}/tests/test_line_spectrum.py"]

# name: (module, [names to put in place: functions, constants, or "Class.method"], old text, new text, what it breaks)
MUTANTS = {
    "N1_beside_span_W_unchecked": ("line_spectrum", ["LineRecorder.check_free"],
                                   "outward = (np.arange(sel[0], -1, -1), np.arange(sel[-1], n_along))",
                                   "outward = ()",
                                   "check_free no longer looks at W beside the span"),
    "N2_V_on_span_only": ("line_spectrum", ["LineRecorder.check_free"],
                          "if np.max(full(a, i)) > 1.0:",
                          "if np.max(full(a, i)[sel]) > 1.0:",
                          "V and A checked on the span only (E3-4 (a) again)"),
    "N3_unchecked_allowed": ("line_spectrum", ["LineRecorder._require"],
                             "if c is None:",
                             "if False:",
                             "the derived quantities do not need the check (E3-4 (b) again)"),
    "N4_target_limit_ignored": ("line_spectrum", ["LineRecorder._require"],
                                "if self._checked_to is not None and (dz is None or self.z + float(dz) > "
                                "self._checked_to + 1e-9):",
                                "if False:",
                                "a check up to a target plane passes the far field and fluxes beyond it"),
    "N5_face_phase_sign": ("line_spectrum", ["layer_reflection_sampled"],
                           "np.log(kap / k[:, None]) * np.exp(2j * phi)",
                           "np.log(kap / k[:, None]) * np.exp(-2j * phi)",
                           "the sampled layer's reflection with the phase conjugated"),
    "N6_band_ignored": ("line_spectrum", ["LineRecorder.check_free"],
                        "m = np.ones(E.size, bool) if band is None else (E >= float(band[0])) & (E <= float(band[1]))",
                        "m = np.ones(E.size, bool)",
                        "max_reflection applied at every recorded energy, the band ignored"),
    "N7_behind_reversed": ("line_spectrum", ["LineRecorder.check_free"],
                           "layer_reflection_sampled(col[free_from::-1], h,",
                           "layer_reflection_sampled(col[:free_from + 1], h,",
                           "the face behind the scatterer read from the wrong side"),
    "N8_form_unchecked": ("sorkin", ["_check_form"],
                          "    if Q is _born:\n        return",
                          "    if True:\n        return",
                          "a form that is not sesquilinear accepted (E3-7 again)"),
    "N9_restore_count": ("line_spectrum", ["LineRun.restore"],
                         "if len(st.get(\"lines\", ())) != len(self.lines):",
                         "if False:",
                         "a saved line run with another number of records restored silently (E3-10 (c))"),
    "N10_pad_default": ("line_spectrum", ["PAD"], "PAD = 64.0", "PAD = 2.0", "the default zero padding back to 2"),
    "N11_uniform_x": ("line_spectrum", ["far_field"],
                      "if not (x.ndim == 1 and dx > 0 and np.all(np.abs(np.diff(x) - dx) <= 1e-9 * dx)):",
                      "if False:",
                      "far_field on positions that are not uniform (E3-10 (d))"),
}


def patch(name: str):
    import importlib
    modname, targets, old, new, _ = MUTANTS[name]
    real = importlib.import_module(f"lfphys.core.quantum.{modname}")
    src = open(real.__file__, encoding="utf-8").read()
    if src.count(old) != 1:
        raise SystemExit(f"mutant {name}: the text to change occurs {src.count(old)} times")
    mut = types.ModuleType(f"lfphys.core.quantum.{modname}_mutant")
    mut.__package__ = "lfphys.core.quantum"
    mut.__file__ = real.__file__
    exec(compile(src.replace(old, new), real.__file__ + " [mutant]", "exec"), mut.__dict__)
    for t in targets:
        if "." in t:
            cls, meth = t.split(".")
            setattr(getattr(real, cls), meth, getattr(getattr(mut, cls), meth))
        else:
            setattr(real, t, getattr(mut, t))  # a function or a constant; the real module's functions see it


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--one", choices=list(MUTANTS))
    ap.add_argument("--prefix", default="", help="only the mutants whose names start with this")
    a = ap.parse_args()
    if a.one:
        patch(a.one)
        import pytest
        sys.exit(pytest.main(["-q", "-p", "no:cacheprovider", "-x", "--no-header", *TESTS]))
    print(f"{'mutant':34s} {'unit tests':12s} what it breaks")
    for name, m in MUTANTS.items():
        if not name.startswith(a.prefix):
            continue
        r = subprocess.run([sys.executable, __file__, "--one", name], capture_output=True, text=True)
        last = [ln for ln in r.stdout.splitlines() if ln.strip()][-1:] or ["?"]
        verdict = "PASS (missed)" if r.returncode == 0 else "fail (caught)"
        print(f"{name:34s} {verdict:14s} {m[4]}   [{last[0].strip()[:60]}]", flush=True)


if __name__ == "__main__":
    main()
