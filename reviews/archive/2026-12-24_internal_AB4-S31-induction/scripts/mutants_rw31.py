#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""R-W31's own mutants of S31's Python code (none of the author's 32), each applied alone to a copy of the world folder.
usage: mutants_rw31.py --src <world folder> --list | --make K --dst <folder>"""
import argparse
import shutil
import sys
from pathlib import Path

W, K, Z = "engine/worlds.py", "engine/kit.py", "viz.py"
M = [
 (W, 'legs = [(0.0, Z_FAR)]\n            else:', 'legs = [(0.0, -Z_FAR)]\n            else:', "pulled out through the far side"),
 (W, 'fh.append(il * dps)', 'fh.append(-il * dps)', "coil's force: sign (pushes)"),
 (W, 'il = i0 * np.exp(-R * tl / L) if L > 0', 'il = i0 * np.exp(-R * tl / (4 * L)) if L > 0', "hold: decay time x4"),
 (W, 'self.disp_upd = np.interp(self.upd, ts, disp)', 'self.disp_upd = np.interp(self.upd, ts, y)', "display shows its input"),
 (W, 'self.ch_min = np.minimum.accumulate(self.ch1)', 'self.ch_min = -self.ch_max', "scope Min = -Max"),
 (W, 'neg = np.clip(self.ch1, None, 0)', 'neg = -pos', "negative area = -positive area"),
 (W, 'self.vdiv = pick_div(max(np.max(np.abs(self.ch1)), 1e-6))', 'self.vdiv = pick_div(max(np.max(self.ch1), 1e-6))', "V/div by the positive lobe only"),
 (W, 'self.tdiv = next(d for d in TIME_BASES if 10 * d >= span * (1 - 1e-9))', 'self.tdiv = next(d for d in TIME_BASES if 10 * d >= 0.5 * span * (1 - 1e-9))', "time base cuts the run"),
 (W, '"F": _r(1e3 * _interp(t, self.rt, self.rF), 6),', '"F": _r(_interp(t, self.rt, self.rF), 6),', "readout F: unit"),
 (W, '"Q": _r(1e3 * _interp(t, self.rt, self.heat), 6),', '"Q": _r(1e3 * _interp(t, self.rt, self.work), 6),', "readout Q shows W"),
 (W, '"z": _r(1e2 * z, 7), "v": _r(v, 7)', '"z": _r(1e3 * z, 7), "v": _r(v, 7)', "readout z: mm as cm"),
 (W, '"Spos": _r(1e3 * float(self.s_pos[k]), 7), "Sneg": _r(1e3 * float(self.s_neg[k]), 7)', '"Spos": _r(1e3 * float(self.s_pos[-1]), 7), "Sneg": _r(1e3 * float(self.s_neg[-1]), 7)', "areas shown before they are recorded (causality)"),
 (W, '"Dmax": _r(float(self.mm_max[k]), 6)', '"Dmax": _r(float(self.mm_max[-1]), 6)', "MIN MAX shown before it happens (causality)"),
 (W, 'cur["AM"] = _r(i - ip, 9)', 'cur["AM"] = _r(-(i - ip), 9)', "meter's current arrow reversed"),
 (W, 'circ = {"i": cur, "v": {"a": 0.0, "b": _r(vba, 9)}, "t": float(ts[k])}\n        div', 'circ = {"i": cur, "v": {"a": 0.0, "b": _r(-vba, 9)}, "t": float(ts[k])}\n        div', "terminal voltage sign in the frame"),
 (W, 'y0, y1 = (RING_Y0, 0.0) if self.move == "in"', 'y0, y1 = (RING_Y0, -0.03) if self.move == "in"', "the hand stops 3 cm short of the ring"),
 (W, 'RING_AFTER = 2.0', 'RING_AFTER = 0.5', "ring's run ends 0.5 s after the hand"),
 (W, '"i": _r(i, 6),\n                "y": _r(1e2 * y, 7)', '"i": _r(-i, 6),\n                "y": _r(1e2 * y, 7)', "ring current readout: sign"),
 (W, '"theta": _r(a, 7), "i": [_r(x, 6) for x in ring_i]', '"theta": _r(-a, 7), "i": [_r(x, 6) for x in ring_i]', "bar drawn turning the other way"),
 (W, 'torque": _r(1e6 * _interp(t, r["t"], r["torque"]), 6)', 'torque": _r(1e3 * _interp(t, r["t"], r["torque"]), 6)', "ring torque unit"),
 (W, 'inside = (s >= 0.0) & (s <= kit.TUBE_LENGTH)', 'inside = (s >= 0.0) & (s <= 0.9 * kit.TUBE_LENGTH)', "Rm: the entry left out"),
 (W, 'face = s - self.l / 2', 'face = s + self.l / 2', "gates triggered by the upper face"),
 (W, 'bodies[f"M{k}"] = {"z": _r(kit.TUBE_LENGTH / 2 - s, 7), "v": _r(-v, 6)}', 'bodies[f"M{k}"] = {"z": _r(s - kit.TUBE_LENGTH / 2, 7), "v": _r(-v, 6)}', "pipe: magnet drawn rising"),
 (W, 'meas["v" + sfx] = _r(1e2 * -v, 7)', 'meas["v" + sfx] = _r(-v, 7)', "pipe: speed unit"),
 (W, 'if t >= R["t_bot"] else None', 'if t >= R["t_top"] else None', "pipe: gate time shown at the top gate (causality)"),
 (W, 'meas["Q" + sfx] = _r(1e3 *', 'meas["Q" + sfx] = _r(1e6 *', "pipe: heat unit"),
 (W, 'GEN_RUNIN = 0.25', 'GEN_RUNIN = 0.0', "generator: no run-in"),
 (W, 'meas["tq_mean"] = _r(1e3 * self.tq_mean, 6)', 'meas["tq_mean"] = _r(self.tq_mean, 6)', "generator: torque unit"),
 (W, '"bodies": {"M": {"phi": _r(th % (2 * math.pi), 7)}}', '"bodies": {"M": {"phi": _r(-th % (2 * math.pi), 7)}}', "generator: magnet drawn turning backwards"),
 (W, 'terminal="mA" if self.load == "r10" else "A")\n        # the motor', 'terminal="A" if self.load == "r10" else "mA")\n        # the motor', "generator: the meter's inputs swapped in the reading"),
 (W, '"delta": ', '"delta": ', None),
 (K, 'BR_BAND = (DA.NDFEB_N42["Br_band"][0], DA.NDFEB_N42["Br_eclipse"][1])', 'BR_BAND = (1.29, 1.33)', None),
 (K, 'TUBE_LENGTH = 1.0', 'TUBE_LENGTH = 0.9', "tube 0.9 m"),
 (K, '"al10": {"material": "aluminium", "r_in": 0.0065, "r_out": 0.0075, "sigma": DA.AL_6060["sigma_typical"]', '"al10": {"material": "aluminium", "r_in": 0.0065, "r_out": 0.0075, "sigma": DA.AL_6060["sigma_band"][1]', "aluminium at its band's top"),
 (K, 'R_LOAD = 10.0', 'R_LOAD = 100.0', "generator load 100 ohm"),
 (Z, '* 1024 * ((b + w) / 2000)^4', '* 1024 * ((b + 2 * w) / 2000)^4', "Lab part 4: mean radius in the student's dipole column"),
 (Z, '"expr": "-Vmin / Vmax"', '"expr": "Vmin / Vmax"', "Lab part 3: ratio's sign"),
 (Z, '"expr": "Um / Vmax"', '"expr": "Vmax / Um"', "Lab part 2: share inverted"),
 (Z, '"sigma": "Sneg_err", "reads": "Sneg"', '"sigma": "Sneg_err", "reads": "Spos"', "Lab: the negative area's instrument reads the positive one"),
 (Z, '"sigma": "Pmin_err", "reads": "Pmin"', '"sigma": "Pmin_err", "reads": "Dmin"', "Lab: Peak MIN reads MIN MAX"),
 (Z, '[T("on terminal 1"), T("on terminal 2")], "ground", "t1")', '[T("on terminal 2"), T("on terminal 1")], "ground", "t1")', "Lab: ground clip labels swapped"),
 (Z, '"sets": {"motion": ["push", "push", "push", "drop", "drop"], "v": [0.1, 0.3, 1.0, 0.3, 0.3]', '"sets": {"motion": ["push", "push", "push", "drop", "drop"], "v": [0.3, 0.1, 1.0, 0.3, 0.3]', "Explore: speeds swapped against their labels"),
 (Z, '{"system": "FRP-OOO-2025-base", "grade": 8}, {"system": "FRP-SOO-2025-base", "grade": 11}', '{"system": "FRP-OOO-2025-base", "grade": 9}, {"system": "FRP-SOO-2025-base", "grade": 11}', "curriculum grade"),
]
M = [m for m in M if m[3]]
ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument("--src", required=True); ap.add_argument("--dst"); ap.add_argument("--list", action="store_true"); ap.add_argument("--make", type=int)
a = ap.parse_args()
bad = 0
for k, (f, o, n, w) in enumerate(M):
    c = (Path(a.src) / f).read_text(encoding="utf-8").count(o)
    if a.list:
        print(k, f, w, "" if c == 1 else f"!! pattern found {c} times"); bad += c != 1
if a.make is not None:
    f, o, n, w = M[a.make]; dst = Path(a.dst)
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(a.src, dst, ignore=shutil.ignore_patterns("__pycache__"))
    s = (dst / f).read_text(encoding="utf-8"); assert s.count(o) == 1
    (dst / f).write_text(s.replace(o, n), encoding="utf-8")
sys.exit(1 if bad else 0)
