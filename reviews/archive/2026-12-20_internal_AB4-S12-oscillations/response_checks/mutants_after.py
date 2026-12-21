# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review R-S12 processing (PA3): the review's ten mutants (``scripts/mutants.py``) carried to the processed code (the
same change where its line was rewritten: M1 the coil's own mass 20 % heavier, M2 an initial tension of 0.01 N, M3 the
strobe's support subtracted again), and eight more for the processing's own changes (M11–M18), against the world's
own tests.

For each mutant: copy the world's folder from the snapshot into ``<work>/<id>/s12_oscillations`` (never the snapshot
itself) and apply one textual change (asserted to apply exactly once). Each copy is then run in Docker with
``-v <work>/<id>/s12_oscillations:/lf/visualizations/s12_oscillations:ro`` and ``python3 -m pytest -x -q -p
no:cacheprovider /lf/visualizations/s12_oscillations/tests/test_s12_oscillations.py`` without a build (a mutant changes
the code hash). Killed: the run fails.

Usage: python3 mutants_after.py --snap <snapshot> --work <work dir> [--make] [--list]
"""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

W = "visualizations/s12_oscillations"
MUTANTS = {
    "M1": ("engine/kit.py", 'ms = c["mass"] if mass is None else mass', 'ms = 1.2 * c["mass"] if mass is None else mass',
           "the coil's own mass 20 % heavier (the review's 10 → 12 g)"),
    "M2": ("engine/kit.py", "INITIAL_TENSION = 0.0\n", "INITIAL_TENSION = 0.01\n",
           "an initial tension of 0.01 N (the review's 0.20 → 0.19 N)"),
    "M3": ("engine/worlds.py", "prof = np.array([self.L0 * COIL_S + self.e_st + run.profile(x, COIL_S) for x in ph])",
           "prof = np.array([self.L0 * COIL_S + self.e_st + run.profile(x, COIL_S) - float(run.state(x)[\"y\"])"
           " for x in ph])", "the strobe's support displacement subtracted again (E-1's error)"),
    "M4": ("engine/worlds.py", "TOL_POWER = 1e-1", "TOL_POWER = 5e9", "the power balance's tolerance made vacuous"),
    "M5": ("engine/kit.py", "THREAD_D = 0.3e-3 ", "THREAD_D = 0.32e-3 ", "the thread 0.30 → 0.32 mm"),
    "M6": ("engine/kit.py", "span: tuple = (0.6, 1.6)", "span: tuple = (0.7, 1.4)", "the sweep's span 0.6–1.6 → 0.7–1.4"),
    "M7": ("engine/kit.py", "Q = fp / (hi - lo) if", "Q = 1.05 * fp / (hi - lo) if", "Q_eff 5 % high"),
    "M8": ("engine/worlds.py", 'lag = math.degrees(ss["lag"])', 'lag = math.degrees(ss["lag"]) - 10.0',
           "the screen's lag readout 10° low"),
    "M9": ("engine/worlds.py", "uniform(-err, err)", "uniform(0.0, err)", "the release's setting error biased upwards"),
    "M10": ("viz.py", '"stop": {"events": {"period": 12}, "after_s": 0.5, "max_world_s": 30.0}',
            '"stop": {"events": {"period": 10}, "after_s": 0.5, "max_world_s": 30.0}', "lab part 1 stopped at the 10th period"),
    "M11": ("engine/kit.py", "return r * math.pi * thread_d ** 2 / 4.0 * thread_m",
            "return 0.0 * r * math.pi * thread_d ** 2 / 4.0 * thread_m", "the thread massless again (S-1)"),
    "M12": ("engine/worlds.py", '"x_static": self.x_rule', '"x_static": self.x_static',
            "the ruler reads from the closed coil, not from the unloaded spring's end (S-2)"),
    "M13": ("engine/worlds.py", "KC_WINDOW = 1.3", "KC_WINDOW = 2.0", "the plates' window around a point's KC (S-4)"),
    "M14": ("engine/worlds.py", "o.run(RES_FROM_REST_S, drive=", "o.run(1e-3, drive=",
            "the refusal's time from the HB start again, not from rest (N-2)"),
    "M15": ("engine/worlds.py", '"P": -1e3 * ss["P_drag"]', '"P": 1e3 * ss["P_support"]',
            "the power readout the motor's again (N-1)"),
    "M16": ("engine/kit.py", 'name=spring_id, wound=s["wound"])', 'name=spring_id, wound="close")',
            "every spring close-wound to the engine (352 10's open coil lost; S-2: its photograph)"),
    "M17": ("engine/worlds.py", "walls = (1.0 - (a / R) ** 2) ** -2 - 1.0", "walls = (1.0 - (a / R) ** 2) ** -1 - 1.0",
            "the tank's walls' estimate (S-5)"),
    "M18": ("engine/kit.py", '"hanging": 0.097,', '"hanging": 0.099,',
            "LD's measured unloaded length of 352 07 off by 2 mm (S-2)"),
}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--snap", help="the snapshot (read only)")
    ap.add_argument("--work", help="where the mutants' copies go")
    ap.add_argument("--make", action="store_true")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args(argv)
    if a.list or not a.make:
        for k, (f, _o, _n, what) in MUTANTS.items():
            print(f"{k}\t{f}\t{what}")
        if not a.make:
            return
    snap, work = Path(a.snap), Path(a.work)
    for k, (f, old, new, _what) in MUTANTS.items():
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
