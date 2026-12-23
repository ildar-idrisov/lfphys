# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Mutants of S37 (review 2026-12-23, AB4-S37) on a COPY of the repository (never on the snapshot under review): each
mutant replaces one string in one file of the copy, runs the world's tests through a runner command, and restores the
file. Code mutants run the fast tests only (a code change makes the private build stale, so the built tests would fail
for that reason alone; CI would rebuild); README mutants run the tests with the private build
(``LFVIZ_S37_ATLAS``), which check the README's printed numbers.

The runner is a command that receives the copy's root and the extra docker -e option string, e.g. the reviewer's
``dk.sh``-style wrapper (CPU only, capped memory); it is given as ``--runner`` and is called as
``<runner> <name> <copy> visualizations python3 -m pytest -q -x -p no:cacheprovider s37_dispersion/tests/test_s37_dispersion.py``
with the environment variable DKX set to ``-e LFVIZ_S37_ATLAS=<recordings>`` for README mutants.

Usage: python3 mutants.py --copy DIR --runner CMD --recordings DIR_IN_CONTAINER [--only ID ...] [--out FILE]
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

W = "visualizations/s37_dispersion/"
#: (id, file, old, new, kind: "code" | "readme", what it breaks)
MUTANTS = [
    ("C1", W + "engine/prism_bench.py", 'CLASS_POWER = {"strong": 1.0, "medium": 0.2}',
     'CLASS_POWER = {"strong": 1.0, "medium": 0.5}', "code", "a medium line's assumed power"),
    ("C2", W + "engine/worlds.py", "half = 0.5 * (b_ - a)", "half = 0.05 * (b_ - a)", "code",
     "the dip's search window"),
    ("C3", W + "engine/worlds.py", 'num += v * (r["share"] + r["ghost"])', 'num += v * r["share"]', "code",
     "«Light on the screen» without the ghosts"),
    ("C4", W + "engine/prism_bench.py", "steps = max(1, int(math.ceil(dc / (BIN / 4))))",
     "steps = max(1, int(math.ceil(dc / (BIN * 8))))", "code", "the white light's interpolation grid 32x coarser"),
    ("C5", W + "engine/prism_bench.py", "shape = (1 - f)[:, None] * lsf[k][None, :] + f[:, None] * lsf[k + 1][None, :]",
     "shape = f[:, None] * lsf[k][None, :] + (1 - f)[:, None] * lsf[k + 1][None, :]", "code",
     "the line images' blend reversed"),
    ("C6", W + "engine/prism_bench.py", 'np.add.at(xyz[:, ch], idx, r["w"][gh] * L * dl * norm * cm[ch])',
     'np.add.at(xyz[:, ch], idx, 0 * r["w"][gh] * L * dl * norm * cm[ch])', "code", "white light's ghosts not drawn"),
    ("C7", W + "engine/prism_bench.py", "norm = 1.0 / (m_v * BIN)", "norm = 2.0 / (m_v * BIN)", "code",
     "the screen's illuminance doubled"),
    ("C8", W + "engine/rainbow_bench.py", "SUN_RADIUS_DEG = math.degrees(math.asin(K.R_SUN / SC.au))",
     "SUN_RADIUS_DEG = 2 * math.degrees(math.asin(K.R_SUN / SC.au))", "code", "the Sun's disc twice as large"),
    ("C9", W + "engine/rainbow_bench.py",
     "solid = 2 * math.pi * (np.cos(np.radians(edges[:-1])) - np.cos(np.radians(edges[1:])))",
     "solid = 2 * math.pi * np.full(len(edges) - 1, np.radians(DALPHA))", "code", "the sky's bins' solid angle"),
    ("C10", W + "engine/colour_bench.py", 'LIGHTS = {"lamp": 2856.0, "sun": D.SUN_TEFF_NOMINAL_K}',
     'LIGHTS = {"lamp": 2856.0, "sun": 6500.0}', "code", "sunlight's temperature"),
    ("C11", W + "engine/colour_bench.py", 'ref = xyz_of(S * paper_rho("white"))[1]',
     'ref = xyz_of(S * paper_rho("white") * filter_tau(filt))[1]', "code", "brightness relative to the filtered white"),
    ("C12", W + "engine/worlds.py", '"577": 576.9598', '"577": 579.0663', "code",
     "the goniometer's yellow line is the other of the pair"),
    ("C13", W + "engine/worlds.py", "if i - cur > best[1] - best[0]:", "if i - cur < best[1] - best[0] or best == (0, 0):",
     "code", "Lab part 1 turns over the shortest lit run"),
    ("C14", W + "engine/worlds.py", "ok=abs(c_int - c_direct) < PB.BIN / 2)", "ok=abs(c_int - c_direct) < 50 * PB.BIN)",
     "code", "the interpolation check 100x looser"),
    ("C15", W + "viz.py", '"lag_ps": 16.2', '"lag_ps": 21.7', "code", "the Watch caption's lag"),
    ("C16", W + "viz.py", '"spread2": 4.8', '"spread2": 9.6', "code", "the Watch caption's two-prism spread"),
    ("C17", W + "engine/rainbow_bench.py", "weights = [1.0 for _ in lines]", "weights = [3.0 if i == 0 else 1.0 for i, _ in "
     "enumerate(lines)]", "code", "the sodium lines' weights in the rainbow"),
    ("C18", W + "engine/prism_bench.py", 'return abs(c["x"]) / (SLIT_H / 2)', 'return 1.0', "code",
     "the vertical magnification ignored"),
    ("R1", W + "README.md", "| 24.8 mm |", "| 25.8 mm |", "readme", "README: N-BK7's spectrum width"),
    ("R2", W + "README.md", "| white | 100 | 19.82 | 20.94 | 0.65 | 88.54 |", "| white | 100 | 19.82 | 20.94 | 0.95 | 88.54 |",
     "readme", "README: the white paper's row (lamp)"),
    ("R3", W + "README.md", "x 0.4483, y 0.4105", "x 0.4583, y 0.4105", "readme", "README: the white paper's chromaticity"),
    ("R4", W + "README.md", "0.66 % of the lamp's light", "0.96 % of the lamp's light", "readme",
     "README: the blue filter's luminous transmittance"),
    ("R5", W + "README.md", "with a\nwall of 1 mm 0.729°", "with a\nwall of 1 mm 0.829°", "readme",
     "README: the wall's sensitivity"),
    ("R6", W + "README.md", "the light reflected at the glass's outer surface (42.946°, 5.10 % of",
     "the light reflected at the glass's outer surface (42.946°, 7.10 % of", "readme", "README: the glass bow's share"),
    ("R7", W + "README.md", "within 3.4·10⁻⁵ of the glass's data", "within 3.4·10⁻⁶ of the glass's data", "readme",
     "README: way 1's precision"),
    ("R8", W + "README.md", "the deviation is 1.23–4.20° larger", "the deviation is 1.23–5.20° larger", "readme",
     "README: way 3's range"),
    ("R9", W + "README.md", "fused silica 27–81°", "fused silica 27–80°", "readme", "README: part 1's range"),
    ("R10", W + "README.md", "| N-SF11 | 1.78472 | 63.17° |", "| N-SF11 | 1.78472 | 64.17° |", "readme",
     "README: N-SF11's incidence at the minimum"),
    ("R11", W + "README.ru.md", "| 24,8 мм |", "| 25,8 мм |", "readme", "README.ru: N-BK7's spectrum width"),
]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--copy", required=True, help="the copy of the repository (mutated in place, restored)")
    ap.add_argument("--runner", required=True, help="the runner command (see above)")
    ap.add_argument("--recordings", required=True, help="the private build's recordings folder inside the container")
    ap.add_argument("--only", nargs="*", help="mutant ids")
    ap.add_argument("--out", help="write the table here as well")
    a = ap.parse_args(argv)
    root = Path(a.copy)
    rows = []
    for mid, f, old, new, kind, what in MUTANTS:
        if a.only and mid not in a.only:
            continue
        p = root / f
        src = p.read_text(encoding="utf-8")
        if src.count(old) != 1:
            rows.append(f"{mid:4s} {kind:6s} NOT APPLIED (found {src.count(old)} times) — {what}")
            continue
        p.write_text(src.replace(old, new), encoding="utf-8")
        try:
            env = dict(os.environ)
            env["DKX"] = f"-e LFVIZ_S37_ATLAS={a.recordings}" if kind == "readme" else ""
            cmd = [a.runner, f"m{mid.lower()}", str(root), "visualizations", "python3", "-m", "pytest", "-q", "-x",
                   "-p", "no:cacheprovider", "--tb=line", "s37_dispersion/tests/test_s37_dispersion.py"]
            r = subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=3600)
            tail = [x for x in r.stdout.splitlines() if x.strip()][-1:] or [""]
            fail = [x for x in r.stdout.splitlines() if x.startswith("FAILED") or "Error" in x][:1]
            state = "killed" if r.returncode != 0 else "SURVIVED"
            rows.append(f"{mid:4s} {kind:6s} {state:8s} {what} | {tail[0][:90]} {fail[0][:150] if fail else ''}")
        finally:
            p.write_text(src, encoding="utf-8")
        print(rows[-1], flush=True)
    text = "\n".join(rows)
    if a.out:
        Path(a.out).write_text(text + "\n", encoding="utf-8")


if __name__ == "__main__":
    sys.exit(main())
