# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""R-W08's own mutants of S08's world code (different from W08's 41), as P-08 re-ran them after processing the review:
the same 45 mutations, their search strings adapted where the processed code changed the text (marked «P-08:»), plus
P-08's own mutants of the code the processing added (46 …). Each applied alone to a copy at /mut, the world's tests run
without a build (the points computed by the atlas's runner). Prints killed / survived per mutant."""
import argparse, subprocess, sys, pathlib
ap = argparse.ArgumentParser(description=__doc__); ap.add_argument("--only", type=int, nargs="*"); args = ap.parse_args()
W = pathlib.Path("/mut/visualizations/s08_simple_machines")
M = [
 # kit
 ("kit", "G = G_STANDARD", "G = 9.81"),
 ("kit", "piv = RB.Pivot(radius=0.0, threshold=float(tau0))", "piv = RB.Pivot(radius=0.0, threshold=0.5 * float(tau0))"),
 ("kit", '"naive": load_kg * G * arm / l}', '"naive": load_kg * G * arm / (l * c)}'),
 ("kit", '"cf": moment / (l * c)', '"cf": moment / l'),
 ("kit", 'zero_tilt=None if zero == "used" else 0.0', 'zero_tilt=None if zero == "used" else 180.0'),
 ("kit", 'RB.Pivot(PULLEY["journal_r"], RB.Friction(float(mu)))', 'RB.Pivot(PULLEY["journal_r"], RB.Friction(float(mu)), contact="fitted")'),
 # P-08: the tackle now takes its frame (block_mass)
 ("kit", 'RB.Tackle(moving=[s, s], fixed=[s, s], block_mass', 'RB.Tackle(moving=[s, s], fixed=[s], block_mass'),
 ("kit", '"tackle": 180.0}', '"tackle": 0.0}'),
 ("kit", "S0 = 0.05 ", "S0 = 0.10 "),
 ("kit", "SPEED = (0.05, 0.02, 0.10)", "SPEED = (0.05, 0.02, 0.20)"),
 ("kit", "IM.friction_band(PAIR[surface], which)", 'IM.friction_band(PAIR[surface], "nominal")'),
 # P-08: the movable pulley's frame now its share; the mutant adds the whole pulley's mass to the frame again
 ("kit", 'return RB.Tackle(moving=[s], block_mass=m_fr, g=G', 'return RB.Tackle(moving=[s], block_mass=m_fr + float(mass), g=G'),
 # worlds
 ("worlds", 'r = self.dyn.read(pl["hi"], phi)', 'r = self.dyn.read(pl["hi"], 0.0)'),
 ("worlds", 'self.dyn = kit.dynamometer(kit.DYN_LEVER, "hanging")', 'self.dyn = kit.dynamometer(kit.DYN_LEVER, "used")'),
 ("worlds", 'half = 0.5 * (s["hi"] - s["lo"])', 'half = (s["hi"] - s["lo"])'),
 ("worlds", "hole = xp + self.arm", "hole = self.arm"),
 ("worlds", '"lost_block": 100.0 * led["block"] / led["hand"]', '"lost_block": 100.0 * led["block"] / led["useful"]'),
 ("worlds", "self.Wb = (sum(s.mass for s in self.tk.moving) + self.tk.block_mass) * kit.G",
  "self.Wb = (sum(s.mass for s in self.tk.moving + self.tk.fixed) + self.tk.block_mass) * kit.G"),
 ("worlds", 'meas = {"F": _r(self.ind, 8), "F_div"', 'meas = {"F": _r(self.pl["F"], 8), "F_div"'),
 ("worlds", 'bodies = {"D": {"F": _r(self.ind, 8), "d": hand}}', 'bodies = {"D": {"F": _r(self.pl["F"], 8), "d": hand}}'),
 ("worlds", 'self.H_end = kit.BOARD["length"] * self.inc.sin + kit.BOARD["thick"] * self.inc.cos', 'self.H_end = kit.BOARD["length"] * self.inc.sin'),
 ("worlds", '"eta_start": _r(100.0 * Wb * sa / self.F_start, 7)', '"eta_start": _r(100.0 * Wb * sa / (self.F_start + self.zero_off), 7)'),
 # P-08: the references are now the block's closed forms (F-1); the mutants make them the zero-dependent reading again
 ("worlds", '"F_start_cf": _r(Wb * sa + self.sl.mu_s * self.sl.N, 8)', '"F_start_cf": _r(self.sl.Wt + self.sl.mu_s * self.sl.N - self.zero_off, 8)'),
 ("worlds", '"F_mean_cf": _r(Wb * sa + self.sl.mu_k * self.sl.N, 8)', '"F_mean_cf": _r(self.sl.Wt + self.sl.mu_k * self.sl.N, 8)'),
 ("worlds", "self.F_start = float(self.dyn.trace(sl, [self.t_slip])[0])", "self.F_start = float(self.dyn.trace(sl, [self.t_slip + 0.01])[0])"),
 ("worlds", "TOL_CF = 1e-9", "TOL_CF = 1e-3"),
 ("worlds", '"F_pull": s["hi"], "F_cf"', '"F_pull": s["balance"], "F_cf"'),
 ("worlds", '"D": {"F": _r(s["ind"], 8),', '"D": {"F": _r(s["hi"], 8),'),
 ("worlds", 'return {"meas": meas, "bodies": {"B": {"s": _r(kit.S0 + x, 8)', 'return {"meas": meas, "bodies": {"B": {"s": _r(x, 8)'),
 # P-08: the start's text now has four cases; the pointer's value shared by them
 ("worlds", 'v, F, i = 100 * self.V, float(self.ptr[0]), float(self.ind[0])', 'v, F, i = 100 * self.V, float(self.ind[0]), float(self.ind[0])'),
 ("worlds", "MID_WINDOW = 1.0", "MID_WINDOW = 0.3"),
 ("worlds", 'etas = [100 * self.inc.sin / (self.inc.sin + f.mu_k * self.inc.cos) for f in (hi, lo)]', 'etas = [100 * self.inc.sin / (self.inc.sin + f.mu_s * self.inc.cos) for f in (hi, lo)]'),
 ("worlds", 'if self.zero == "used" else self.dyn.w * (math.cos(math.radians(self.tilt)) - 1.0)', 'if self.zero == "used" else -2.0 * self.dyn.w'),
 # viz
 # P-08: the caption at 11 s rewritten (F-3); the same swap of two of its numbers
 ("viz", 'mz=WATCH["wood"]["mid_used_read"], u=WATCH["wood"]["eta_used"])', 'mz=WATCH["wood"]["mid_used_read"], u=WATCH["wood"]["eta_start"])'),
 ("viz", '"tape_h": {"kind": "readout", "label": T("Ruler upright: the block\'s rise"), "unit": "m", "division": 0.001,\n               "error": 0.0005, "reads": "h"}',
  '"tape_h": {"kind": "readout", "label": T("Ruler upright: the block\'s rise"), "unit": "m", "division": 0.001,\n               "error": 0.0005, "reads": "s"}'),
 ("viz", '"expr": "W * a"}', '"expr": "W * l"}'),
 ("viz", '"expr": "100 * Au / Ah"}', '"expr": "100 * Ah / Au"}'),
 ("viz", '"expr": "100 * W * h / (Fm * l)"}', '"expr": "100 * W * h / (Fx * l)"}'),
 ("viz", '"expr": "100 * W * H / (Fm * L)"}', '"expr": "100 * W * L / (Fm * H)"}'),
 ("viz", '{"id": "pulled", "preset": "watch", "seconds": 20, "fps": 25, "speed": 0.5,', '{"id": "pulled", "preset": "watch", "seconds": 20, "fps": 25, "speed": 1.0,'),
 ("viz", '_INCLINE_CLOCK = {"frame_dt": 0.04, "stop": {"world_s": 10.0}', '_INCLINE_CLOCK = {"frame_dt": 0.04, "stop": {"world_s": 6.0}'),
 ("viz", '"fixed": {"zero": "used"},\n         "controls": [_PULLEY_LOAD', '"fixed": {"zero": "hanging"},\n         "controls": [_PULLEY_LOAD'),
 # P-08: the msgid «Load» is «The load» (F-7)
 ("viz", '_LEVER_LOAD_L = _weights("ld", T("The load"), [50, 100, 150, 200], 50, 100)', '_LEVER_LOAD_L = _weights("ld", T("The load"), [50, 100, 150, 200], 100, 100)'),
 ("viz", '"protractor": {"kind": "readout", "label": T("Protractor: the dynamometer\'s angle from the vertical"), "unit": "°",\n                   "division": 5, "error": 2.5, "reads": "phi"}',
  '"protractor": {"kind": "readout", "label": T("Protractor: the dynamometer\'s angle from the vertical"), "unit": "°",\n                   "division": 5, "error": 2.5, "reads": "arm"}'),
 ("viz", '"steps": ["incline"], "values": {"incline": {"sf": "wood", "zr": "used"}},', '"steps": ["incline"], "values": {"incline": {"sf": "felt", "zr": "used"}},'),
 # P-08's own (46 …): the code the processing added
 ("worlds", 'rtol=RTOL_DRAG, extension0=self.u0)', 'rtol=RTOL_DRAG, extension0=None)'),
 ("worlds", 'self.u0 = self.dyn.w * self.inc.sin / self.dyn.k if', 'self.u0 = self.dyn.w / self.dyn.k if'),
 ("kit", 'm_sh = min(float(sheave_kg), float(mass))', 'm_sh = float(mass)'),
 ("kit", 'return RB.Tackle(moving=[s, s], fixed=[s, s], block_mass=2.0 * m_fr', 'return RB.Tackle(moving=[s, s], fixed=[s, s], block_mass=m_fr'),
 ("worlds", '"F_mean_zh": _r(Wb * sa + self.sl.mu_k * self.sl.N - self.dyn.w * (1.0 - sa), 8)', '"F_mean_zh": _r(Wb * sa + self.sl.mu_k * self.sl.N - self.dyn.w * (1.0 + sa), 8)'),
 ("worlds", 'cf_off = 0.0 if self.zero == "used" else self.dyn.w * (self.inc.sin - 1.0)', 'cf_off = 0.0 if self.zero == "used" else self.dyn.w * (self.inc.cos - 1.0)'),
 ("worlds", 'stop = i < -1e-12', 'stop = F < -1e-12'),
 ("worlds", 'shs = [kit.tackle(self.machine, self.mp, kit.PULLEY["mu"][0], m).pull(self.m)["F"] for m in kit.SHEAVE[1:]]', 'shs = [kit.tackle(self.machine, self.mp, kit.PULLEY["mu"][1], m).pull(self.m)["F"] for m in kit.SHEAVE[1:]]'),
 ("worlds", '"F_err": self.dyn.error + 0.5 * self.dyn.division,\n                "F_pull": s["hi"]', '"F_err": self.dyn.error + self.dyn.division,\n                "F_pull": s["hi"]'),
 ("viz", '"readouts": ["F", "F_start", "F_peak", "F_mean", "F_mean_zh", "eta", "eta_start"]', '"readouts": ["F", "F_start", "F_peak", "F_mean", "eta", "eta_start"]'),
]
FILES = {"kit": W / "engine/kit.py", "worlds": W / "engine/worlds.py", "viz": W / "viz.py"}
orig = {k: p.read_text() for k, p in FILES.items()}
killed, survived, na = 0, [], []
for i, (f, a, b) in enumerate(M):
    if args.only and i not in args.only:
        continue
    src = orig[f]
    if src.count(a) != 1:
        na.append((i, f, a[:60])); print(i, f, "N/A", flush=True); continue
    FILES[f].write_text(src.replace(a, b))
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider",
                        str(W / "tests/test_s08_simple_machines.py")], capture_output=True, text=True, cwd="/mut",
                       env={"PYTHONPATH": "/mut/visualizations:/mut/visualizations/server:/mut/lfphys", "LFPHYS_NO_GPU": "1",
                            "HOME": "/tmp", "PYTHONDONTWRITEBYTECODE": "1", "PATH": "/usr/local/bin:/usr/bin:/bin"})
    FILES[f].write_text(src)
    ok = r.returncode != 0
    killed += ok
    if not ok:
        survived.append((i, f, b[:90]))
    last = r.stdout.strip().splitlines()[-1][:110] if r.stdout.strip() else r.stderr.strip()[-200:]
    print(i, f, "killed" if ok else "SURVIVED", last, flush=True)
print(f"killed {killed} of {len([m for j, m in enumerate(M) if not args.only or j in args.only]) - len(na)} applicable; n/a {na}")
for s in survived:
    print("SURVIVED", s)
