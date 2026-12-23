# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Response to review AB4-S37 (2026-12-23): the review's 29 mutants carried to the processed code (where the processing
rewrote a mutated line, the same fault in its new line; ids kept; those whose line is unchanged are the review's own and
are run by the review's ``scripts/mutants.py``), and 12 more for the processing's own changes
(P-ids). Each mutant replaces one string in one file of a COPY of the repository, runs the world's tests through a
runner command and restores the file, as the review's ``scripts/mutants.py``. Code mutants run the fast tests (a code
change makes the private build stale); README mutants and the mutants of view.js run the tests with the private build
(``LFVIZ_S37_ATLAS``) — view.js's run the browser test ``s37_screens.mjs`` instead when ``--browser`` gives its command.

Usage: python3 mutants_after.py --copy DIR --runner CMD --recordings DIR_IN_CONTAINER [--only ID ...] [--out FILE]
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path

W = "visualizations/s37_dispersion/"
PB, WO, VZ, RB, CB = (W + "engine/prism_bench.py", W + "engine/worlds.py", W + "viz.py", W + "engine/rainbow_bench.py",
                      W + "engine/colour_bench.py")
#: (id, file, old, new, kind: "code" | "readme", what it breaks)
MUTANTS = [
    ("C1", PB, 'CLASS_POWER = {"strong": 1.0, "medium": 0.2}', 'CLASS_POWER = {"strong": 1.0, "medium": 0.5}', "code",
     "a medium line's assumed power"),
    ("C2", WO, "half = 0.5 * (b_ - a)", "half = 0.05 * (b_ - a)", "code", "the dip's search window"),
    ("C3", WO, 'num += v * (r["share"] + r["ghost"])', 'num += v * r["share"]', "code",
     "«Light on the screen» without the ghosts"),
    ("C4", PB, "steps = max(1, int(math.ceil(dc / (BIN / 4))))", "steps = max(1, int(math.ceil(dc / (BIN * 8))))", "code",
     "the white light's interpolation grid 32x coarser"),
    ("C5", PB, "shape = (1 - f)[:, None] * lsf[k][None, :] + f[:, None] * lsf[k + 1][None, :]",
     "shape = f[:, None] * lsf[k][None, :] + (1 - f)[:, None] * lsf[k + 1][None, :]", "code",
     "the line images' blend reversed"),
    ("C6", PB, 'h = np.convolve(cic(r["u"][gh], r["w"][gh] * L * dl * norm, lo, n), r["K"], mode="same")',
     'h = 0 * np.convolve(cic(r["u"][gh], r["w"][gh] * L * dl * norm, lo, n), r["K"], mode="same")', "code",
     "white light's ghosts not drawn (new line)"),
    ("C7", PB, "norm = 1.0 / (m_v * BIN)", "norm = 2.0 / (m_v * BIN)", "code", "the screen's illuminance doubled"),
    ("C8", RB, "SUN_RADIUS_DEG = math.degrees(math.asin(K.R_SUN / SC.au))",
     "SUN_RADIUS_DEG = 2 * math.degrees(math.asin(K.R_SUN / SC.au))", "code", "the Sun's disc twice as large"),
    ("C9", RB, "solid = 2 * math.pi * (np.cos(np.radians(edges[:-1])) - np.cos(np.radians(edges[1:])))",
     "solid = 2 * math.pi * np.full(len(edges) - 1, np.radians(DALPHA))", "code", "the sky's bins' solid angle"),
    ("C10", CB, 'LIGHTS = {"lamp": 2856.0, "sun": D.SUN_TEFF_NOMINAL_K}', 'LIGHTS = {"lamp": 2856.0, "sun": 6500.0}',
     "code", "sunlight's temperature"),
    ("C11", CB, 'ref = xyz_of(S * paper_rho("white"))[1]', 'ref = xyz_of(S * paper_rho("white") * filter_tau(filt))[1]',
     "code", "brightness relative to the filtered white"),
    ("C12", WO, '"577": 576.9598', '"577": 579.0663', "code", "the goniometer's yellow line is the other of the pair"),
    ("C13", WO, "if i - cur > best[1] - best[0]:", "if i - cur < best[1] - best[0] or best == (0, 0):", "code",
     "Lab part 1 turns over the shortest lit run"),
    ("C14", WO, "ok=worst < 1.0)", "ok=worst < 100.0)", "code", "the interpolation check 100x looser (new check)"),
    ("C15", VZ, '"lag_ps": 13.2', '"lag_ps": 21.7', "code", "the Watch caption's lag"),
    ("C16", VZ, '"spread2": 0.6', '"spread2": 9.6', "code", "the Watch caption's two-prism spread"),
    ("C17", RB, 'weights = [PB.line_power("na", x) for x in lines]', "weights = [1.0 for x in lines]", "code",
     "the sodium lines' weights in the rainbow (new line)"),
    ("C18", PB, 'return abs(c["x"]) / (SLIT_H / 2)', 'return 1.0', "code", "the vertical magnification ignored"),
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
    # the processing's own changes
    ("P1", PB, "NA_D2_D1 = 2.0\n", "NA_D2_D1 = 1.0\n", "code", "the sodium doublet at 1 : 1"),
    ("P2", PB, "k = 2.0 * math.pi * na * tilt_cos / (lam * 1e-6)", "k = na * tilt_cos / (lam * 1e-6)", "code",
     "the diffraction kernel 2π times too wide"),
    ("P3", PB, "return math.sin(abs(th[1][0] - th[2][0]) / 2.0), tc", "return math.sin(abs(th[1][0] - th[2][0]) / 4.0), tc",
     "code", "the beam's aperture halved"),
    ("P4", PB, "REFINE_P = 0.02", "REFINE_P = 0.5", "code", "the refinement's power tolerance 25x looser"),
    ("P5", PB, "MIN_DLAM = 10.0 / 32", "MIN_DLAM = 10.0 / 4", "code", "the refinement stops at 2.5 nm"),
    ("P6", PB, "return max(BIN / 2, rms / 20.0)", "return max(BIN / 2, rms / 2.0)", "code",
     "the place's tolerance 10x looser for wide images"),
    ("P7", WO, 'v = float(colour.cmf(np.array([r["lam"]]), "y")[0]) * r["L"] * r["dlam"]',
     'v = float(colour.cmf(np.array([r["lam"]]), "y")[0])', "code", "«Light on the screen» weighted by V(λ) alone again"),
    ("P8", WO, "self.incs = self.positions = pos\n", "self.incs = self.positions = pos[::-1]\n", "code",
     "the turn's positions in the wrong order"),
    ("P9", PB, "GAP2 = 2.0 ", "GAP2 = 100.0 ", "code", "the second prism 100 mm away again"),
    ("P10", PB, "in_lo, in_hi = lo + (J + 1) * BIN, lo + (n - J - 2) * BIN", "in_lo, in_hi = lo, lo + n * BIN", "code",
     "light deposited up to the window's edges (its blur leaves the window)"),
    ("P11", W + "README.md", "puts its vertex 0.3–2.0° beyond", "puts its vertex 3.2–3.6° beyond", "readme",
     "README: the parabola's offset"),
    ("P12", W + "README.md", "| N-SF11, Na (0.201 mm) | 25.9 |", "| N-SF11, Na (0.201 mm) | 52.2 |", "readme",
     "README: the slit table's sodium row at 1 : 1 again"),
]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--copy", required=True, help="the copy of the repository (mutated in place, restored)")
    ap.add_argument("--runner", required=True, help="the runner command (the review's scripts/mutants.py: its form)")
    ap.add_argument("--recordings", required=True, help="the private build's recordings folder inside the container")
    ap.add_argument("--only", nargs="*", help="mutant ids")
    ap.add_argument("--out", help="write the table here as well (appended line by line)")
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
        else:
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
        if a.out:
            with open(a.out, "a", encoding="utf-8") as fh:
                fh.write(rows[-1] + "\n")


if __name__ == "__main__":
    sys.exit(main())
