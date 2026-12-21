# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review R-S12: mutants of the world ``s12_oscillations`` against its own tests.

For each mutant: copy the world's folder from a snapshot into ``<work>/<id>/s12_oscillations`` (never the snapshot
itself) and apply one textual change (asserted to apply exactly once). ``--list`` prints the mutants (id, file, what,
the tests' ``-k`` selection of the first pass); ``--make`` writes the copies. Each copy is then run as in
``run.sh`` with one more read-only mount, ``-v <work>/<id>/s12_oscillations:/lf/visualizations/s12_oscillations:ro``,
and ``python3 -m pytest -q -p no:cacheprovider /lf/visualizations/s12_oscillations/tests/test_s12_oscillations.py``
(first with ``-k <selection>``, then the whole file for the survivors), without a build: a mutant changes the code
hash, so the built atlas would be stale; the ways' points are then computed by the atlas's runner.

Usage: python3 mutants.py --snap <snapshot> --work <work dir> [--make] [--list]
"""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

W = "visualizations/s12_oscillations"
MUTANTS = {
    "M1": ("engine/kit.py", "SPRING_MASS = 0.010 ", "SPRING_MASS = 0.012 ",
           "the spring's own mass 10 → 12 g (README way 9: −6.3 % at 50 g becomes −7.4 %)", "spring_s_k or kit"),
    "M2": ("engine/kit.py", "INITIAL_TENSION = 0.20 ", "INITIAL_TENSION = 0.19 ",
           "the initial tension 0.20 → 0.19 N (README way 8: +44 % at 50 g becomes +40 %)", "spring_s_k or kit"),
    "M3": ("engine/worlds.py", "+ run.profile(x, COIL_S)\n                         - float(run.state(x)[\"y\"])",
           "+ run.profile(x, COIL_S)\n                         - 2.0 * float(run.state(x)[\"y\"])",
           "the resonance's strobe: the coil's points shifted by the support's displacement once more", "resonance or steady"),
    "M4": ("engine/worlds.py", "TOL_POWER = 5e-4", "TOL_POWER = 5e9",
           "the power balance's tolerance made vacuous", "resonance or steady"),
    "M5": ("engine/kit.py", "THREAD_D = 0.3e-3 ", "THREAD_D = 0.32e-3 ",
           "the thread 0.30 → 0.32 mm (a control: the decay caption's thread share should catch it)", "watch_numbers"),
    "M6": ("engine/kit.py", "span: tuple = (0.6, 1.6)", "span: tuple = (0.7, 1.4)",
           "the sweep's span 0.6–1.6 → 0.7–1.4 × f₀ (README «Resonance»: «spread over 0.6–1.6 × f₀»)", "sweep or resonance"),
    "M7": ("engine/kit.py", "\"Q\": fp / (hi - lo)}", "\"Q\": 1.05 * fp / (hi - lo)}",
           "Q_eff 5 % high (README way 10: 538, 381, 269; 44 → 3.1)", "sweep or resonance or sharpness"),
    "M8": ("engine/worlds.py", "lag = math.degrees(ss[\"lag\"])", "lag = math.degrees(ss[\"lag\"]) - 10.0",
           "the screen's lag readout 10° low", "steady_state_frame or resonance"),
    "M9": ("engine/worlds.py", "uniform(-err, err)", "uniform(0.0, err)",
           "the release's setting error biased upwards (0 … +0.5° instead of ±0.5°)", "period_and_length or place"),
    "M10": ("viz.py", "\"stop\": {\"events\": {\"period\": 12}, \"after_s\": 0.5, \"max_world_s\": 30.0}",
            "\"stop\": {\"events\": {\"period\": 10}, \"after_s\": 0.5, \"max_world_s\": 30.0}",
            "lab part 1 stopped at the 10th period, not the 12th (README «each until the gate's twelfth period»)",
            "period_and_length"),
}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--snap", help="the snapshot (read only)")
    ap.add_argument("--work", help="where the mutants' copies go")
    ap.add_argument("--make", action="store_true")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args(argv)
    if a.list or not a.make:
        for k, (f, _o, _n, what, sel) in MUTANTS.items():
            print(f"{k}\t{f}\t{what}\t-k '{sel}'")
        if not a.make:
            return
    snap, work = Path(a.snap), Path(a.work)
    for k, (f, old, new, _what, _sel) in MUTANTS.items():
        dst = work / k / "s12_oscillations"
        if dst.exists():
            shutil.rmtree(dst)
        shutil.copytree(snap / W, dst, ignore=shutil.ignore_patterns("__pycache__"))
        p = dst / f
        s = p.read_text(encoding="utf-8")
        assert s.count(old) == 1, (k, f, s.count(old))
        p.write_text(s.replace(old, new), encoding="utf-8")
        print(k, "written", dst)


if __name__ == "__main__":
    main()
