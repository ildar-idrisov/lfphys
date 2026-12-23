# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review R-S38: mutation tests of S38's world tests, run on a COPY of the repository (never the reviewed tree).

Each mutant replaces one exact text (its n-th occurrence) in one file of the copy, runs the world's tests without a
built atlas (the points computed by the atlas's own runner), records killed (a test fails) or survived, and restores the
file. Usage (inside the lfphys-viz image, the copy mounted at /lf):

  python3 s38_mutants.py --root /lf --out mutants.json [--only M01,M02]
"""

import argparse
import json
import subprocess
import time
from pathlib import Path

W = "visualizations/s38_wave_optics"
K, O, WD, VZ = f"{W}/engine/kit.py", f"{W}/engine/optics.py", f"{W}/engine/worlds.py", f"{W}/viz.py"
TESTS = f"{W}/tests/test_s38_wave_optics.py"

#: (id, file, old text, new text, occurrence (1-based), what it breaks)
MUTANTS = [
    ("M01", K, "Z_DIAPHRAGM = 0.20", "Z_DIAPHRAGM = 0.25", 1, "the diaphragm 0.25 m from the laser"),
    ("M02", O, 'w0 = 0.5 * L["beam"]', 'w0 = L["beam"]', 1, "the printed diameter taken as the waist radius"),
    ("M03", O, 't * math.tan(o["th_g"])', 't * math.tan(o["th"])', 1, "the plate's path at the air angle"),
    ("M04", O, 'ts = IF.fresnel(ng.real, 1.0, thg, "s")[3]', 'ts = IF.fresnel(ng.real, 1.0, thg, "p")[3]', 1,
     "the back face's s transmission taken for p"),
    ("M05", O, "if abs(sa) >= 1:", "if abs(sa) >= 1.2:", 1, "a trapped order let out"),
    ("M06", O, '"P": 0.5 * (Ts * ts + Tp * tp)', '"P": Ts * ts', 1, "an order's power = its s power only"),
    ("M07", O, 'Rp = 1.0 - thin_films.airy(1.0, float(n), 1.0, float(d_nm), float(l), th, "p")["T"]',
     'Rp = 1.0 - thin_films.airy(1.0, float(n), 1.0, float(d_nm), float(l), th, "s")["T"]', 1, "film: p as s"),
    ("M08", O, "nw = np.asarray(D.water_index(lam, 20.0), float)", "nw = np.asarray(D.water_index(lam, 25.0), float)",
     1, "film: water at 25 °C"),
    ("M09", O, "np.diag([1.0 / (1 + r), r / (1 + r)])", "np.diag([r / (1 + r), 1.0 / (1 + r)])", 1,
     "the laser horizontal"),
    ("M10", O, "return math.pi / 2 - math.radians(beta_deg)", "return math.pi / 2 + math.radians(beta_deg)", 1,
     "the bench's angles counted the other way (expected equivalent)"),
    ("M11", K, "SEEN = 0.01", "SEEN = 0.005", 1, "«seen» at 0.5 %"),
    ("M12", O, "seen = [p for p in mx if p[1] >= kit.SEEN and p[2] >= kit.SEEN]",
     "seen = [p for p in mx if p[1] >= kit.SEEN]", 1, "«seen» without the rise above the dark"),
    ("M13", K, "RIDER_OFFSET_M = 0.015", "RIDER_OFFSET_M = 0.010", 1, "the rider's offset 10 mm"),
    ("M14", K, "METAL_ORDERS = 80", "METAL_ORDERS = 30", 1, "the aluminium lines' window ±30"),
    ("M15", WD, 'o["P"] >= 1e-3 * pmax', 'o["P"] >= 1e-2 * pmax', 1, "fewer orders kept on the screen"),
    ("M16", WD, "a = 36.0 * min(t, T_CROSSED)", "a = 30.0 * min(t, T_CROSSED)", 1, "the analyser turns slower"),
    ("M17", WD, "T_CROSSED, T_INSERT = 12.5, 13.0", "T_CROSSED, T_INSERT = 12.5, 14.0", 1, "the third sheet later"),
    ("M18", O, "return [int(v) for v in colour.to_display(X, exposure=4.0)], float(X[1])",
     "return [int(v) for v in colour.to_display(X, exposure=3.0)], float(X[1])", 1, "the film's colour exposure"),
    ("M19", O, 'w = radiation.planck_lambda(lam * 1e-9, kit.LAMP_T) * colour.cmf(lam, "y")',
     'w = radiation.planck_lambda(lam * 1e-9, kit.LAMP_T) * colour.cmf(lam, "x")', 1,
     "the meter weighs by x̄ in polar_reading only"),
    ("M20", O, 'th = math.atan(n) if setup == "brewster" else math.radians(50.0)',
     'th = math.atan(n) + 0.01 if setup == "brewster" else math.radians(50.0)', 1,
     "polar_reading's Brewster angle 0.57° off"),
    ("M21", WD, '"x1": _r(sp[1][0]) if sp[1][1] else None', '"x1": _r(1.003 * sp[1][0]) if sp[1][1] else None', 1,
     "the grating's ruler reads order +1 0.3 % long"),
    ("M22", WD, '"n_last": len(rt)', '"n_last": len(rt) + 1', 1, "one fringe more counted"),
    ("M23", O, "W = kit.LAMP_SLIT_IMAGE_M", "W = 2 * kit.LAMP_SLIT_IMAGE_M", 1, "the lamp's slit image 4 mm"),
    ("M24", O, "return [int(v) for v in colour.to_display(X, exposure=8.0)]",
     "return [int(v) for v in colour.to_display(X, exposure=2.0)]", 1, "a laser line's drawn colour"),
    ("M25", O, "coupling = (2.0 / wd) ** 2 * L / (2 * k) * (half / L) ** 2 / 2",
     "coupling = (2.0 / wd) ** 2 * L / (2 * k) * (half / L) ** 2 / 20", 1, "the coupling bound 10× smaller"),
    ("M26", WD, '1e3 * w / math.cos(o["th"]) ** 2)', '1e3 * w)', 1, "the spots' footprint without 1/cos²θ"),
    ("M27", O, 'G.lamellar(kit.AL_THICK_UM, 0.5, Mt.index("al_rakic", lam_nm), 1.0, shift=0.25)',
     'G.lamellar(kit.AL_THICK_UM, 0.45, Mt.index("al_rakic", lam_nm), 1.0, shift=0.25)', 1, "aluminium over 45 %"),
    ("M28", O, "return TG.sinusoidal_phase(m, phi / 2)", "return TG.sinusoidal_phase(m, phi)", 1,
     "the thin sinusoid's amplitude doubled"),
    ("M29", O, "els = [P(0.0), P(middle_deg), P(alpha_deg)]", "els = [P(0.0), P(alpha_deg)]", 2,
     "the lamp's colour behind three sheets drawn as behind two (polar_reading_mono)"),
    ("M30", WD, 'if 0 < o["m"] <= 6:', 'if 0 < o["m"] <= 2:', 1, "trapped orders above 2 not listed"),
    ("M31", WD, '"R_back": _r(100.0 * self.run["R"])', '"R_back": _r(100.0 * self.run["A"])', 1,
     "the light sent back shows the absorbed"),
    ("M32", O, "th = math.atan(n) if setup == \"brewster\" else math.radians(50.0)",
     "th = math.atan(n) if setup == \"brewster\" else math.radians(55.0)", 1, "the 50° plate at 55° (polar_reading)"),
    ("M33", O, "I0 = float(abs(Uf[n // 2]) ** 2)", "I0 = float(abs(Uf[n // 2 + 400]) ** 2)", 1,
     "the open beam's reference 0.2 mm off centre"),
    ("M34", O, "near = [p for p in mx if 0.5 * w_ref <= p[0] <= 1.5 * w_ref]",
     "near = [p for p in mx if 0.9 * w_ref <= p[0] <= 1.5 * w_ref]", 1, "the first maximum searched from 0.9 λL/g"),
    ("M35", WD, "c = O.polar_colour(\"three\", self.sheet, a, middle_deg=b)",
     "c = O.polar_colour(\"two\", self.sheet, a)", 1, "the Watch's colour behind three sheets as behind two"),
    ("M36", O, "lam = np.array([kit.LASERS[\"diode\"][\"lam\"] * 1e9]) if light == \"laser\" else LAMP_NM",
     "lam = np.array([632.8]) if light == \"laser\" else LAMP_NM", 1,
     "the polar bench's laser at 632.8 nm in polar_reading only"),
]


def nth_replace(s, old, new, n):
    i = -1
    for _ in range(n):
        i = s.find(old, i + 1)
        if i < 0:
            return None
    return s[:i] + new + s[i + len(old):]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", required=True, help="the COPY of the repository")
    ap.add_argument("--out", default="mutants.json", help="the JSON output")
    ap.add_argument("--only", default="", help="comma-separated mutant ids")
    ap.add_argument("--timeout", type=float, default=1800.0, help="seconds per mutant run")
    a = ap.parse_args()
    root = Path(a.root)
    only = set(x for x in a.only.split(",") if x)
    res = []
    for mid, f, old, new, occ, what in MUTANTS:
        if only and mid not in only:
            continue
        p = root / f
        src = p.read_text(encoding="utf-8")
        mut = nth_replace(src, old, new, occ)
        if mut is None:
            res.append({"id": mid, "what": what, "status": "not applied (text not found)"})
            print(mid, "NOT APPLIED", flush=True)
            continue
        p.write_text(mut, encoding="utf-8")
        t0 = time.time()
        try:
            r = subprocess.run(["python3", "-m", "pytest", "-x", "-q", "-p", "no:cacheprovider", str(root / TESTS)],
                               cwd=root, capture_output=True, text=True, timeout=a.timeout)
            st = "survived" if r.returncode == 0 else "killed"
            tail = [ln for ln in r.stdout.splitlines() if ln.startswith("FAILED") or "passed" in ln or "failed" in ln]
        except subprocess.TimeoutExpired:
            st, tail = "timeout", []
        finally:
            p.write_text(src, encoding="utf-8")
        res.append({"id": mid, "file": f, "what": what, "status": st, "seconds": round(time.time() - t0, 1),
                    "tail": tail[-3:]})
        print(mid, st, round(time.time() - t0, 1), tail[-2:], flush=True)
        Path(a.out).write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    Path(a.out).write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")
    print("killed", sum(r["status"] == "killed" for r in res), "of", len(res))


if __name__ == "__main__":
    main()
