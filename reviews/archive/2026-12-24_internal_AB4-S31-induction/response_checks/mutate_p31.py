#!/usr/bin/env python3
# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""R-W31's 41 mutants of S31's Python code (scripts/mutants_rw31.py; the search strings of the processed code adapted, marked
«P-31:», the same mutations) and the processing's own, each applied alone to a copy of the world folder.
usage: mutate_p31.py --src <world folder> --list | --make K --dst <folder>"""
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
 (W, 'circ = {"i": cur, "v": {"a": 0.0, "b": _r(vba, 9)}, "t": float(ts[k])}', 'circ = {"i": cur, "v": {"a": 0.0, "b": _r(-vba, 9)}, "t": float(ts[k])}', "P-31: terminal voltage sign in the frame"),
 (W, 'y0, y1 = (RING_Y0, 0.0) if self.move == "in"', 'y0, y1 = (RING_Y0, -0.03) if self.move == "in"', "the hand stops 3 cm short of the ring"),
 (W, 'RING_AFTER = 10.0', 'RING_AFTER = 0.5', "P-31: ring's run ends 0.5 s after the hand"),
 (W, '"i": _r(i, 6),\n                "y": _r(1e2 * y, 7)', '"i": _r(-i, 6),\n                "y": _r(1e2 * y, 7)', "ring current readout: sign"),
 (W, '"theta": _r(a, 7), "i": [_r(x, 6) for x in ring_i]', '"theta": _r(-a, 7), "i": [_r(x, 6) for x in ring_i]', "bar drawn turning the other way"),
 (W, 'torque": _r(1e6 * _interp(t, r["t"], r["torque"]), 6)', 'torque": _r(1e3 * _interp(t, r["t"], r["torque"]), 6)', "ring torque unit"),
 (W, 'inside = (sq >= 0.0) & (sq <= kit.TUBE_LENGTH)', 'inside = (sq >= 0.0) & (sq <= 0.9 * kit.TUBE_LENGTH)', "P-31: Rm: the entry left out"),
 (W, 'face = s - self.l / 2', 'face = s + self.l / 2', "gates triggered by the upper face"),
 (W, 'bodies[f"M{k}"] = {"z": _r(kit.TUBE_LENGTH / 2 - s, 7), "v": _r(-v, 6)}', 'bodies[f"M{k}"] = {"z": _r(s - kit.TUBE_LENGTH / 2, 7), "v": _r(-v, 6)}', "pipe: magnet drawn rising"),
 (W, 'meas["v" + sfx] = _r(1e2 * -v, 7)', 'meas["v" + sfx] = _r(-v, 7)', "pipe: speed unit"),
 (W, 'if t >= R["t_bot"] else None', 'if t >= R["t_top"] else None', "pipe: gate time shown at the top gate (causality)"),
 (W, 'meas["Q" + sfx] = _r(1e3 *', 'meas["Q" + sfx] = _r(1e6 *', "pipe: heat unit"),
 (W, 'GEN_RUNIN = 0.25', 'GEN_RUNIN = 0.0', "generator: no run-in"),
 (W, 'meas["tq_mean"] = _r(1e3 * self.tq_mean, 6)', 'meas["tq_mean"] = _r(self.tq_mean, 6)', "generator: torque unit"),
 (W, '"bodies": {"M": {"phi": _r(th % (2 * math.pi), 7)}}', '"bodies": {"M": {"phi": _r(-th % (2 * math.pi), 7)}}', "generator: magnet drawn turning backwards"),
 (W, 'terminal="mA" if self.load == "r10" else "A")\n        # the display', 'terminal="A" if self.load == "r10" else "mA")\n        # the display', "P-31: generator: the meter's inputs swapped in the reading"),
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
OWN = [  # the processing's own: the code it added or changed
 (K, 'ARM = (BAR["overall"] - RING["d_out"]) / 2 ', 'ARM = (BAR["overall"] + RING["d_out"]) / 2 ', "the arm of the first version, 107.5 mm"),
 (K, 'Ib = mb * (L ** 2 + BAR["width"] ** 2) / 12', 'Ib = mb * (L ** 2 + BAR["width"] ** 2) / 3', "the strip's inertia about its end"),
 (K, 'return Ib + 2 * Ir', 'return Ib + Ir', "one ring's inertia lost"),
 (K, 'ARM_BAND = (ARM, 0.075)', 'ARM_BAND = (ARM, 0.080)', "the arm's band"),
 (K, '"name": "15 × 1.5"}', '"name": "15 × 1.0"}', "a tube's trade size"),
 (W, 'te = np.unique(np.concatenate([np.linspace(0.0, T1, 1001),', 'te = np.unique(np.concatenate([np.linspace(0.0, T1, 111),', "the ring's pulse sampled coarsely"),
 (W, 'tq = np.unique(np.concatenate([t, np.linspace(0.0, min(0.3, float(t[-1])), 1501)]))', 'tq = t', "Rm: only the solver's coarse steps at the entry"),
 (W, 'np.linspace(T1 + 0.01, T1 + 1.0, 991), np.linspace(T1 + 1.0, self.t_end, 901)]))', 'np.linspace(T1 + 0.01, self.t_end, 1001)]))', "the table's end met 10 ms late"),
 (W, 'y, vm = self.path(t)            #', 'y, vm = self.path(max(0.0, t - 0.004))  #', "the hand drawn 4 ms late"),
 (W, 'if self.stopped and self.t >= self.T1 - 1e-12:', 'if self.stopped:', "the turn at the stop shown before the stop (causality)"),
 (W, 'meas["a_stop"] = _r(math.degrees(self._angle(self.T1)), 7)', 'meas["a_stop"] = _r(math.degrees(self._angle(self.t_stop)), 7)', "the turn at the stop: the end's"),
 (W, 'p=100 * abs(w_end) / wmax, **build)', 'p=100 * abs(w_end) / abs(w_end), **build)', "the share of the largest rate"),
 (W, 'w = 2 * np.pi * self.v / (2 * kit.RING_A)', 'w = 2 * np.pi * self.v / kit.RING_A', "the skin depth's frequency doubled"),
 (W, '1e3 * delta, None, "mm",', '1e3 * delta, None, "m",', "the skin depth's unit"),
 (W, 'meas = with_units(MEASURABLES_COIL, METER_IDS, "mA" if self.circuit == "closed" else "V")', 'meas = with_units(MEASURABLES_COIL, METER_IDS, "V" if self.circuit == "closed" else "mA")', "the 87V's units exchanged (coil)"),
 (W, 'with_units(MEASURABLES_GEN, METER_IDS, self.unit)', 'with_units(MEASURABLES_GEN, METER_IDS, "V")', "the 87V's unit always volts (generator)"),
 (W, '"r10": ("mA", 1e3), "short": ("A", 1.0)}', '"r10": ("mA", 1e3), "short": ("A", 1e3)}', "the A input's reading in mA under A"),
 (W, 'return [{**m, "unit": unit} if m["id"] in ids else m for m in measurables]', 'return [{**m, "unit": unit} if m["id"] in ids[:2] else m for m in measurables]', "MIN MAX and Peak left without units"),
 (W, 'meta["meas_note"] = {"D_err": why}', 'meta["meas_note"] = {"D": why}', "the note in the reading's place"),
 (W, "        if why is not None:                 # the reason", "        if False:                 # the reason", "the generator's note not shown"),
 (W, 'return max(float(-r.fun), float(np.abs(tab.dpsi[k])))', 'return float(np.abs(tab.dpsi[k]))', "the steepest slope at a node of the table"),
 (W, 'self.vdiv = pick_div(float(np.max(np.abs(self.ch1))) + 1e-9, V_DIVS + (5.0,))', 'self.vdiv = pick_div(0.4 * float(np.max(np.abs(self.ch1))) + 1e-9, V_DIVS + (5.0,))', "the generator's trace off the screen"),
 (W, 'meas["P"] = _r(1e3 * self.p_mean, 6)', 'meas["P"] = _r(2e3 * self.p_mean, 6)', "generator: the mean power doubled"),
 (W, '"theta": _r(math.degrees(th % (2 * math.pi)), 6)', '"theta": _r(th % (2 * math.pi), 6)', "generator: the angle in radians under °"),
 (W, 'circ["v"]["c"] = _r(vba - kit.R_LOAD * i, 9)', 'circ["v"]["c"] = _r(vba + kit.R_LOAD * i, 9)', "generator: the voltage after the load"),
 (W, 'if k >= self.k_lobe1:', 'if k >= 0:', "the first lobe's peak shown before it (causality)"),
 (W, 'cur = {"L": _r(i, 9), "P1": _r(ip if self.ground == "t1" else -ip, 9)}', 'cur = {"L": _r(i, 9), "P1": _r(ip, 9)}', "the probe's current with the clip swapped"),
 (W, 'tip, clip = ("b", "a") if self.ground == "t1" else ("a", "b")', 'tip, clip = ("b", "a")', "the netlist's probe on the wrong terminals"),
 (W, 'meas[key + "_err"] = _r(0.03 * abs(meas[key]), 3)', 'meas[key + "_err"] = _r(0.003 * abs(meas[key]), 3)', "the areas' error"),
 (W, '"h": self.h,\n                       "pole"', '"h": self.h, "x": 0,\n                       "pole"', None),
 (Z, 'Param("ring_v", T("Hand\'s speed"), "float", 1.0,', 'Param("ring_v", T("Hand\'s speed"), "float", 0.3,', "the ring's hand: another default speed"),
 (Z, '"expr": "-Sn / Sp"', '"expr": "-Sp / Sn"', "Lab part 3: the areas' ratio inverted"),
 (Z, '"expr": f"sqrt(2 * Lg / {G_TXT})"', '"expr": f"sqrt(Lg / {G_TXT})"', "Lab part 4: free fall without the 2"),
 (Z, '"expr": "sg * w"', '"expr": "sg / w"', "Lab part 4: σ·w"),
 (Z, '"reads": "D", "error_note"', '"reads": "Dmax", "error_note"', "Lab part 1: the display's instrument reads MAX"),
]
M = [m for m in M + OWN if m[3]]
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
