# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review AB4-S34: mutants of the world's code against its own tests, on a COPY of the repository.

Each mutant replaces one exact text in one file of ``--tree`` (a writable copy, never the snapshot), runs
``python3 -m pytest -q -x s34_mirrors/tests`` from ``<tree>/visualizations`` without ``LFVIZ_S34_ATLAS`` (a mutated
world's code hash no longer matches any build, so the atlas-reading tests would only report staleness: the run shows
what the code-level tests catch; the ``built`` tests are skipped) and restores the file. A mutant whose text is not
found is reported as such. Prints one line per mutant: killed / SURVIVED, and the first failing test.
"""
import argparse
import os
import subprocess
from pathlib import Path

W = "visualizations/s34_mirrors/"
MUTANTS = [
    ("M01 the slit 2.2 mm", W + "engine/disc.py", "SLIT = 2.0", "SLIT = 2.2"),
    ("M02 a ghost counted as the silver's ray", W + "engine/disc.py", 'return "main" if npart == 0 else "ghosts"',
     'return "main" if npart <= 1 else "ghosts"'),
    ("M03 the film a quarter wave", W + "engine/kit.py", "AL = al_coating()", "AL = al_coating(AL_QUARTER_NM)"),
    ("M04 the face reading from the direction", W + "worlds.py", '"refl_face": _r(90.0 - main["rim"], 6)',
     '"refl_face": _r(90.0 - main["dir"], 6)'),
    ("M05 the smallest blur refined at 0.1 mm", W + "engine/bench.py", "zs[k] + 1.0 + 1e-9, 0.02)",
     "zs[k] + 1.0 + 1e-9, 0.1)"),
    ("M06 no Richardson step", W + "engine/bench.py", "Xt = (4.0 * a_t - b_t) / 3.0", "Xt = a_t"),
    ("M07 the lightbox margin beyond the picture", W + "engine/bench.py", 's >= bench["d"] - 3.0',
     's >= bench["d"] + 3.0'),
    ("M08 the direct-light test needs 10 mm along the axis", W + "engine/bench.py",
     "np.any((dv @ ax > 0) & (dv[..., 2] > 1e-9))", "np.any((dv @ ax > 10.0) & (dv[..., 2] > 1e-9))"),
    ("M09 spots without cos at the picture", W + "engine/bench.py", "w = np.maximum(D[:, 2], 0.0) * np.abs(D @ ez)",
     "w = np.abs(D @ ez)"),
    ("M10 the eyes 20 mm apart", W + "engine/candle.py", "EYE_HALF = 32.5", "EYE_HALF = 10.0"),
    ("M11 the back image by the second inner reflection", W + "engine/candle.py",
     "return (r.gen == 3) & (r.n_partial == 1)", "return (r.gen == 5) & (r.n_partial == 3)"),
    ("M12 the far picture at 10 m", W + "lab.py", "p = dict(p, d_mm=1e7)", "p = dict(p, d_mm=1e4)"),
    ("M13 the law check cannot fail", W + "worlds.py", "ok=dev < 1e-9)", "ok=dev < 1e9)"),
    ("M14 the flash caption's gap", W + "viz.py", '"sep_mm": 2.96', '"sep_mm": 2.97'),
    ("M15 the lamp at 3200 K", W + "engine/kit.py", "LAMP_T = 2856.0", "LAMP_T = 3200.0"),
    ("M16 the meter reads 560 nm only", W + "worlds.py", '"P_main": _r(100 * main["share"], 6)',
     '"P_main": _r(100 * main["power"][4], 6)'),
    ("M17 the near-pole rays 10x farther out", W + "engine/bench.py", "EYE_H = 1e-2", "EYE_H = 1e-1"),
    ("M18 the card half as large in the spots' shadow", W + "engine/bench.py",
     "(np.abs(ul) <= half) & (np.abs(vl) <= half)", "(np.abs(ul) <= half / 2) & (np.abs(vl) <= half / 2)"),
    ("M19 the edge reading: the farther edge", W + "worlds.py",
     '"refl_edge": _r(min(abs(main["rim_lo"]), abs(main["rim_hi"])), 6)',
     '"refl_edge": _r(max(abs(main["rim_lo"]), abs(main["rim_hi"])), 6)'),
    ("M20 the lab references swapped", W + "lab.py", 'path = "front" if reference == "b0_front" else "back"',
     'path = "back" if reference == "b0_front" else "front"'),
    ("M21 the iris at the mirror's pole", W + "engine/bench.py", "z_iris = min(0.0, sag_rim) - IRIS_GAP",
     "z_iris = 0.0"),
    ("M22 the screens' sampling check cannot fail", W + "worlds.py",
     "ok=pl[\"err\"] <= B.SAMPLING_TOL or pl[\"disp\"] <= B.DISPLAY_TOL)", "ok=True)"),
    ("M23 the Airy check cannot fail", W + "worlds.py", "ok=self.airy < 0.25)", "ok=True)"),
    ("M24 the strip's rays per pixel 512 in the atlas", W + "engine/bench.py", '"atlas": (24, 48)', '"atlas": (16, 32)'),
    ("M25 the plane's resolution: always 64", W + "engine/bench.py", "        start = 128\n", "        start = 64\n"),
    ("M26 the near-axis images' sagittal pair across the tilt dropped", W + "engine/bench.py",
     "Xs = (4.0 * a_s - b_s) / 3.0", "Xs = (4.0 * a_t - b_t) / 3.0"),
]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--tree", required=True, help="a writable copy of the repository")
    ap.add_argument("--only", default="", help="comma-separated mutant ids (M01,…) to run")
    a = ap.parse_args()
    tree = Path(a.tree)
    only = {x for x in a.only.split(",") if x}
    env = dict(os.environ)
    env.pop("LFVIZ_S34_ATLAS", None)
    for mid, f, old, new in MUTANTS:
        if only and mid.split()[0] not in only:
            continue
        p = tree / f
        src = p.read_text(encoding="utf-8")
        if src.count(old) != 1:
            print(f"{mid}: text found {src.count(old)} times: not run", flush=True)
            continue
        p.write_text(src.replace(old, new), encoding="utf-8")
        try:
            r = subprocess.run(["python3", "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", "s34_mirrors/tests"],
                               cwd=tree / "visualizations", env=env, capture_output=True, text=True, timeout=3600)
            out = r.stdout.strip().splitlines()
            first = next((ln for ln in out if ln.startswith("FAILED") or ln.startswith("ERROR")), "")
            print(f"{mid}: {'killed' if r.returncode else 'SURVIVED'} | {out[-1] if out else ''} | {first[:160]}",
                  flush=True)
        finally:
            p.write_text(src, encoding="utf-8")


if __name__ == "__main__":
    main()
