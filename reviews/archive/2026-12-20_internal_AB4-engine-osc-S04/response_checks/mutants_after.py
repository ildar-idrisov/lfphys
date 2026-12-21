# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Response to review R-AB4a (E-OSC + S04): the review's mutants (``scripts/mutants.py``, E1–E18, D1–D3, W1–W9, as
written there; W2's line is gone: the pull is now the engine's ``Pendulum.static_pull``, its mutant is W2b) and the
mutants of the processing's own changes (G1–G5: the light gate ``bench.Gate``; E19–E21: ``Pendulum.static_pull``;
W2b, W10–W12: the world's pull, the lab's stop, the «wood» caption, the lab's computed slope), each run against the
tests that should catch it.

Run on a COPY of the snapshot mounted at /lf (the mutation is written into the copy's file, the tests run, the file is
restored byte for byte). A mutant is «killed» when the selected tests fail, «survived» when they pass. The world's
built-atlas tests are not used for world mutants: a changed world code makes every built key stale, which would fail
them for a reason unrelated to the mutant.

Usage (Docker, a copy of the snapshot at /lf, read-write):  python mutants.py --ids E1,E2 [--out FILE]
         python mutants.py --list
"""
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--ids", default="", help="comma-separated mutant ids (default: all)")
ap.add_argument("--list", action="store_true", help="list the mutants and exit")
ap.add_argument("--out", default="", help="append the results (JSON lines) to this file")
args = ap.parse_args()

OSC = "lfphys/lfphys/core/mechanics/oscillators.py"
DC = "lfphys/lfphys/theories/models/drag_cylinder.py"
BENCH = "visualizations/s04_circular_motion/engine/bench.py"
OSC_ = OSC
VIZ = "visualizations/s04_circular_motion/viz.py"
ENG = ("lfphys", ["tests/test_oscillators.py", "tests/test_drag_cylinder.py",
                  "tests/test_codes.py::test_oscillator_codes"])
WORLD = ("visualizations", ["s04_circular_motion/tests"])

# id: (what, file, [(old, new), ...], [test sets])
M = {
    "E1": ("tension: the added mass's part dropped (m l w^2 instead of (m + C_A m_f) l w^2)", OSC,
           [("return (self.bob.mass + self.C_A * self.m_f) * self.l * w2 + (self.bob.mass - self.m_f) * self.g * cos_th",
             "return self.bob.mass * self.l * w2 + (self.bob.mass - self.m_f) * self.g * cos_th")], [ENG, WORLD]),
    "E2": ("tension: the buoyancy dropped from the weight's part (m g cos instead of (m - m_f) g cos)", OSC,
           [("return (self.bob.mass + self.C_A * self.m_f) * self.l * w2 + (self.bob.mass - self.m_f) * self.g * cos_th",
             "return (self.bob.mass + self.C_A * self.m_f) * self.l * w2 + self.bob.mass * self.g * cos_th")],
           [ENG, WORLD]),
    "E3": ("moment of inertia without the ball's own 2 r^2 / 5", OSC,
           [("self.I_mech = m * (l * l + 0.4 * bob.radius ** 2)", "self.I_mech = m * (l * l)")], [ENG]),
    "E4": ("the thread's torque with s^2 ds (wrong moment arm)", OSC,
           [("self._sw = 0.5 * L * wq * self._s ** 3", "self._sw = 0.5 * L * wq * self._s ** 2")], [ENG]),
    "E5": ("the thread's elements all at the tip's Reynolds number", OSC,
           [("re = self._s * omega * self.suspension.diameter / self.nu",
             "re = self.L * omega * self.suspension.diameter / self.nu + 0 * self._s")], [ENG]),
    "E6": ("the thread integrated to the ball's centre (l) instead of its top (L)", OSC,
           [("self._s = 0.5 * L * (x + 1.0)", "self._s = 0.5 * l * (x + 1.0)"),
            ("self._sw = 0.5 * L * wq * self._s ** 3", "self._sw = 0.5 * l * wq * self._s ** 3")], [ENG]),
    "E7": ("the ball's Reynolds number on its radius in the equations of motion", OSC,
           [("re = p.l * wn * p.bob.diameter / p.nu", "re = p.l * wn * p.bob.radius / p.nu")], [ENG]),
    "E8": ("the slack event's direction reversed", OSC,
           [("_ev_slack.direction = -1", "_ev_slack.direction = 1")], [ENG]),
    "E9": ("conical_rate with the moment of inertia without the added mass (I_mech)", OSC,
           [("return math.sqrt(self.G / (self.I_eff * math.cos(th)))",
             "return math.sqrt(self.G / (self.I_mech * math.cos(th)))")], [ENG, WORLD]),
    "E10": ("Basset's constant halved in history_bound (6 a^2 -> 3 a^2)", OSC,
            [("K = 6.0 * a_r * a_r * math.sqrt(math.pi * p.medium.mu * p.rho)",
              "K = 3.0 * a_r * a_r * math.sqrt(math.pi * p.medium.mu * p.rho)")], [ENG, WORLD]),
    "E11": ("double_pendulum_correction: the sphere's I_c = 2 m r^2 / 10 instead of 2/5", OSC,
            [("Mm = np.array([[L1 * L1, L1 * r], [L1 * r, r * r + 0.4 * r * r]])",
              "Mm = np.array([[L1 * L1, L1 * r], [L1 * r, r * r + 0.2 * r * r]])")], [ENG, WORLD]),
    "E12": ("stokes_sphere's friction without its 1/(beta^2 a) term", OSC,
            [("(1.0 / beta + 1.0 / (beta * beta * a))", "(1.0 / beta)")], [ENG]),
    "E13": ("the spring's max-load event direction reversed (refused only when the force falls back)", OSC,
            [("ev_load.terminal, ev_load.direction = True, -1", "ev_load.terminal, ev_load.direction = True, 1")],
            [ENG]),
    "E14": ("the spring's coil-closing event direction reversed", OSC,
            [("ev_closed.terminal, ev_closed.direction = True, -1", "ev_closed.terminal, ev_closed.direction = True, 1")],
            [ENG]),
    "E15": ("the chain's end node without the coil's half element (M instead of m_s/2N + M)", OSC,
            [("mass[-1] = ms / (2 * N) + o.M", "mass[-1] = o.M")], [ENG]),
    "E16": ("the spring's inertial forcing with the real mass m instead of M at the end", OSC,
            [("self.b = ms * self.cint + self.M * self.phi1", "self.b = ms * self.cint + self.m * self.phi1")], [ENG]),
    "E17": ("harmonic balance: the first harmonic's 8/(3 pi) as 1/2 in the amplitude's equation only", OSC,
            [("            b = 8.0 / (3.0 * math.pi) * c * omega * X\n            return X * abs",
              "            b = 0.5 * c * omega * X\n            return X * abs")], [ENG]),
    "E18": ("the release's speed sign reversed (pushed away from the vertical)", OSC,
            [("tang = -(math.cos(th) * e0 + math.sin(th) * _EY)", "tang = (math.cos(th) * e0 + math.sin(th) * _EY)")],
            [ENG]),
    "D1": ("cylinder correlation: Newton constant 1.18 -> 1.20", DC,
           [("out = 6.8 * r ** -0.89 + 1.96 * r ** -0.5 + 1.18 -", "out = 6.8 * r ** -0.89 + 1.96 * r ** -0.5 + 1.20 -")],
           [ENG]),
    "D2": ("cylinder correlation's range opened to 2e5", DC,
           [("RE_CROSS = (0.1, 1.0e5)", "RE_CROSS = (0.1, 2.0e5)")], [ENG]),
    "D3": ("Lamb's formula with ln(Re/4)", DC,
           [("den = 0.5 - EULER_GAMMA - np.log(r / 8.0)", "den = 0.5 - EULER_GAMMA - np.log(r / 4.0)")], [ENG]),
    "W1": ("the cut flight's start velocity taken 10 ms after the cut", BENCH,
           [("self.v_cut = np.asarray(st[\"v\"], float)",
             "self.v_cut = np.asarray(spiral.state(self.t_cut + 0.01)[\"v\"], float)")], [WORLD]),
    "W2": ("the pull at rest without the buoyancy (m g tan theta)", VIZ,
           [("self.F_hold = self.sp.p.G * math.tan(math.radians(self.theta0)) / self.l",
             "self.F_hold = self.m * B.G * math.tan(math.radians(self.theta0))")], [WORLD]),
    "W3": ("F_cone with the starting cone's height h0", VIZ,
           [("\"F_cone\": _m(self.m * B.G * rk / hk)}", "\"F_cone\": _m(self.m * B.G * rk / self.h0)}")], [WORLD]),
    "W4": ("the lab's «Computed for this bench» slope with h0 instead of h at the gate", VIZ,
           [("xs.append(m * B.G * float(r) / -float(st[\"r\"][2]))",
             "xs.append(m * B.G * float(r) / math.sqrt(float(l) ** 2 - float(r) ** 2))")], [WORLD]),
    "W5": ("the history check's bound over the first 10 turns taken over the first 5", VIZ,
           [("if k == 10 and not self.done[\"history\"]:", "if k == 5 and not self.done[\"history\"]:")], [WORLD]),
    "W6": ("the stopwatch's reaction error 0.1 s -> 0.2 s", VIZ,
           [("\"stopwatch\": {\"kind\": \"stopwatch\", \"label\": T(\"Stopwatch\"), \"unit\": \"s\", \"division\": 0.01, "
             "\"error\": 0.1,",
             "\"stopwatch\": {\"kind\": \"stopwatch\", \"label\": T(\"Stopwatch\"), \"unit\": \"s\", \"division\": 0.01, "
             "\"error\": 0.2,")], [WORLD]),
    "W7": ("the dynamometer in the thread reads 0.9 of the tension", VIZ,
           [("tension = float(st[\"tension\"])", "tension = 0.9 * float(st[\"tension\"])")], [WORLD]),
    "W8": ("the thread's diameter 0.3 -> 0.33 mm", BENCH,
           [("THREAD_D = 0.3e-3", "THREAD_D = 0.33e-3")], [WORLD]),
    "W9": ("the Earth's rotation estimate with cos instead of sin of the latitude", VIZ,
           [("om = OMEGA_EARTH * math.sin(math.radians(B.LATITUDE))",
             "om = OMEGA_EARTH * math.cos(math.radians(B.LATITUDE))")], [WORLD]),
}

# --- the processing's own changes ------------------------------------------------------------------------------------
M.update({
    "G1": ("the gate interrupted within 2 r_b of the beam (not when the sphere touches it)", BENCH,
           [("hit = d_min < self.rb", "hit = d_min < 2.0 * self.rb")], [WORLD]),
    "G2": ("the gate's moment the centre's pass, not the sphere's first touch", BENCH,
           [('"t": edge if hit else t_k', '"t": t_k')], [WORLD]),
    "G3": ("the timer shows nothing once the ball has missed the beam (no kept period)", BENCH,
           [('hits = [p for p in self.due(t) if p["hit"] and p["T"] is not None]',
             'hits = [p for p in self.due(t) if p["hit"] and p["T"] is not None]\n'
             '        if self.due(t) and not self.due(t)[-1]["hit"]:\n            return None, None')], [WORLD]),
    "G4": ("the beam taken as a point on the paper (the drawing's gate of the review)", BENCH,
           [("y = min(max(float(r[2]), self.y_lo), self.y_hi)", "y = self.y_lo")], [WORLD]),
    "G5": ("the beam at the axis's side of the start (r0 - r_b)", BENCH,
           [("self.xz = spiral.r0 * np.asarray(spiral.e0[:2], float)",
             "self.xz = (spiral.r0 - 0.5 * DIAMETER) * np.asarray(spiral.e0[:2], float)")], [WORLD]),
    "E19": ("static_pull's tension without the pull's part along the thread", OSC,
            [("tension = (self.bob.mass - self.m_f) * self.g * math.cos(th) + F * math.sin(th - al)",
              "tension = (self.bob.mass - self.m_f) * self.g * math.cos(th)")], [ENG]),
    "E20": ("static_pull's moment arm with cos(theta + angle)", OSC,
            [("arm = self.l * math.cos(th - al)", "arm = self.l * math.cos(th + al)")], [ENG]),
    "E21": ("static_pull without the buoyancy's moment (Gm for G)", OSC,
            [("F = self.G * math.sin(th) / arm", "F = self.Gm * math.sin(th) / arm")], [ENG, WORLD]),
    "W2b": ("the dynamometer's pull read as the static tension", VIZ,
            [('self.F_hold = self.sp.p.static_pull(self.theta0)["F"]',
              'self.F_hold = self.sp.p.static_pull(self.theta0)["tension"]')], [WORLD]),
    "W10": ("the lab's run stops 0.5 s after the turns timed, not after the bench is ready (the gate's first period)",
            VIZ, [('"stop": {"event": "ready", "after_s": 0.5, "max_world_s": 60.0}',
                   '"stop": {"event": "timed", "after_s": 0.5, "max_world_s": 60.0}')], [WORLD]),
    "W11": ("the «wood» caption's first-turn loss of speed -0.2 % (the steel ball's share)", VIZ,
            [("circle shrinks fast.\", w=-1.9, s=-0.17)", "circle shrinks fast.\", w=-0.2, s=-0.17)")], [WORLD]),
    "W12": ("the lab's computed slope from the first turn (the centre's pass), not the gate's first period", VIZ,
            [('t1 = p2["T"]', 't1 = sp.lap(1)')], [WORLD]),
})

if args.list:
    for k, v in M.items():
        print(k, v[0])
    sys.exit(0)

ids = [x for x in args.ids.split(",") if x] or list(M)
root = Path("/lf")
for mid in ids:
    what, rel, reps, sets = M[mid]
    f = root / rel
    orig = f.read_bytes()
    text = orig.decode()
    ok = True
    for old, new in reps:
        if text.count(old) != 1:
            ok = False
            print(mid, "PATTERN NOT UNIQUE/FOUND:", old[:60], text.count(old))
            break
        text = text.replace(old, new)
    if not ok:
        rec = {"id": mid, "what": what, "result": "not applied"}
    else:
        f.write_text(text)
        killed_by = []
        t0 = time.time()
        try:
            for cwd, sel in sets:
                r = subprocess.run([sys.executable, "-m", "pytest", "-x", "-q", "-p", "no:cacheprovider", *sel],
                                   cwd=root / cwd, capture_output=True, text=True)
                tail = (r.stdout.strip().splitlines() or [""])[-1]
                if r.returncode != 0:
                    failed = [ln for ln in r.stdout.splitlines() if ln.startswith("FAILED")]
                    killed_by.append({"set": cwd, "summary": tail, "failed": failed[:3]})
        finally:
            f.write_bytes(orig)
        rec = {"id": mid, "what": what, "result": "killed" if killed_by else "survived", "by": killed_by,
               "s": round(time.time() - t0, 1)}
    assert f.read_bytes() == orig
    print(json.dumps(rec))
    if args.out:
        with open(args.out, "a") as fh:
            fh.write(json.dumps(rec) + "\n")
