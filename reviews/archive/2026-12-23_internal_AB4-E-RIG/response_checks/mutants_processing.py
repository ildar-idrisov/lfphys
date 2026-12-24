# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Processing P-RIG: mutants of the processed code. S01-S17 are the successors of the review's mutants whose text the
processing changed (M02, M09, M12, M22-M27, M30, M34-M36, M43, M44, M47, M49: the same fault in the new text); A01-A12
the successors of the builder's mutate.py mutants whose text changed (and of its «self.M» one, now only a tolerance's
scale); P01-P27 undo or bend the processing's own fixes. Each mutant (one or more replacements, all applied together) alone on a copy
of the tree, against the step's tests, as the review's scripts/mutants.py (the copy in a temporary folder of the container). Run in the lfphys-viz container with the
snapshot at /lf: python response_checks/mutants_processing.py --src /lf --out response_checks/out/mutants_processing.txt"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile

RIG = "lfphys/lfphys/core/mechanics/rigid.py"
INS = "lfphys/lfphys/theories/models/instruments_mechanical.py"
DF = "lfphys/lfphys/core/data_friction.py"

M = [
    # successors of the review's mutants
    ("S01 (M02) worn factor pi/2", [(RIG, '"worn": 4.0 / math.pi,', '"worn": math.pi / 2.0,')]),
    ("S02 (M09) force band: no floor at 0", [(RIG, "if floor and np.sign(g_(0.0, side)) == np.sign(ga):", "if False:")]),
    ("S03 (M12) lever ledger heat sign", [(RIG, '"balance": Ek + dEp + Q + Ei - W - Ek0}', '"balance": Ek + dEp - Q + Ei - W - Ek0}')]),
    ("S04 (M22) hold: no «by itself» zero", [(RIG, "if sgn < 0 and num <= 0.0:", "if False:")]),
    ("S05 (M23) normal force sign", [(RIG, 'out["normal"] = W * self.cos - d * sb', 'out["normal"] = W * self.cos + d * sb')]),
    ("S06 (M24) default start with mu_k", [(RIG, "need = self.Wt - self.mu_s * self.Nq0", "need = self.Wt - self.mu_k * self.Nq0")]),
    ("S07 (M25) stick ends at mu_k N", [(RIG, "self.q_up = (self.Wt + self.mu_s * self.Nq0)", "self.q_up = (self.Wt + self.mu_k * self.Nq0)")]),
    ("S08 (M26) slip friction sign", [(RIG, "a = (Fn - s * (mk * Nn)) / Ms", "a = (Fn + s * (mk * Nn)) / Ms")]),
    ("S09 (M27) stick test after a slip with mu_k", [(RIG, "                if self._holds(q):\n                    state = \"rest\"",
                                                      "                if abs(self._net(q)[0]) <= self.mu_k * self._net(q)[1]:\n                    state = \"rest\"")]),
    ("S10 (M30) mean force unit", [(RIG, "return (self.at(t1)[2] - self.at(t0)[2]) / (vc * (t1 - t0))", "return (self.at(t1)[2] - self.at(t0)[2]) / (t1 - t0)")]),
    ("S11 (M34) cart: wheel inertia in N", [(RIG, "self.N = m * g * incline.cos", "self.N = (m + block.inertia_extra) * g * incline.cos")]),
    ("S12 (M35) N with sin", [(RIG, "self.N = m * g * incline.cos", "self.N = m * g * incline.sin")]),
    ("S13 (M36) slanted pull admitted for a block and tackle", [(RIG, "if nf < nm and pull_angle != 0.0 and not (nm == 1 and pull_angle < 90.0):", "if False:")]),
    ("S14 (M43) trace ignores the zero angle", [(INS, "psi0 = self.tilt_of(slide) if self.zero_tilt is None else self.zero_tilt", "psi0 = 0.0")]),
    ("S15 (M44) drag without the spring's mass", [(INS, "moving_mass=self.moving_mass + self.spring_mass / 3.0,", "moving_mass=self.moving_mass,")]),
    ("S16 (M47) PASCO block 100 g", [(INS, '"title": T("PASCO ME-9807 Friction block"), "mass": 0.110,', '"title": T("PASCO ME-9807 Friction block"), "mass": 0.100,')]),
    ("S17 (M49) pair low/high swapped", [(DF, 'i = 0 if which == "low" else 1', 'i = 1 if which == "low" else 0')]),
    # successors of the builder's mutants (erig/work/mutate.py) whose text the processing changed
    ("A01 worn factor 1.25", [(RIG, '"worn": 4.0 / math.pi,', '"worn": 1.25,')]),
    ("A02 efficiency without cos beta", [(RIG, 'out["efficiency"] = W * self.sin / (d * cb) if', 'out["efficiency"] = W * self.sin / (d) if')]),
    ("A03 W_t without the moving parts", [(RIG, "self.Wt = (m + self.m_weight) * g * incline.sin", "self.Wt = m * g * incline.sin")]),
    ("A04 N with the moving parts", [(RIG, "self.N = m * g * incline.cos", "self.N = (m + m_mov) * g * incline.cos")]),
    ("A05 slip's mass without the wheels' inertia", [(RIG, "            Ms = (self.block.mass + self.block.inertia_extra) + self.m_mov * (cb * (cb + s * mk * sb))\n\n            def rhs",
                                                       "            Ms = (self.block.mass) + self.m_mov * (cb * (cb + s * mk * sb))\n\n            def rhs")]),
    ("A06 heat with mu_s", [(RIG, "mk * Nr * abs(y[1])]", "self.mu_s * Nr * abs(y[1])]")]),
    ("A07 stick work x 2", [(RIG, "return self.k * vc * (u0 + u1) * 0.5 * (t1 - t0)", "return self.k * vc * (u0 + u1) * (t1 - t0)")]),
    ("A08 steady pull: the denominator's sign", [(RIG, "den = cb + sgn * mu * sb", "den = cb - sgn * mu * sb")]),
    ("A09 kinetic energy x 2", [(RIG, "Ek = 0.5 * self.M_E * v * v", "Ek = self.M_E * v * v")]),
    ("A10 the spring's inertia share m_s/2", [(INS, "moving_mass=self.moving_mass + self.spring_mass / 3.0,", "moving_mass=self.moving_mass + self.spring_mass / 2.0,")]),
    ("A11 trace's zero: the offset only", [(INS, "zero = self.w * math.cos(math.radians(psi0)) + self.zero_offset", "zero = self.zero_offset")]),
    ("A12 wood mu_k 0.25", [(DF, '"wood_wood": {"mu_s": 0.28, "mu_k": 0.17,', '"wood_wood": {"mu_s": 0.28, "mu_k": 0.25,')]),
    # the processing's fixes undone or bent
    ("P01 E-1: rest test without tolerance", [(RIG, "tol = 1e-12 * (abs(q) + abs(self.Wt) + self.mu_s * abs(Nn))", "tol = 0.0")]),
    ("P02 S-1: the old default stops at +-pi", [(RIG, "lo, hi = (-math.inf, math.inf) if stops is None else", "lo, hi = (-math.pi, math.pi) if stops is None else"),
                                               (RIG, "events=(ev_stop,) if stops is None else (ev_stop, ev_lo, ev_hi))", "events=(ev_stop, ev_lo, ev_hi))"),
                                               (RIG, "if stops is not None and (len(sol.t_events[1]) or len(sol.t_events[2])):", "if len(sol.t_events[1]) or len(sol.t_events[2]):")]),
    ("P03 S-1: impact not in the ledger", [(RIG, '"balance": Ek + dEp + Q + Ei - W - Ek0}', '"balance": Ek + dEp + Q - W - Ek0}')]),
    ("P04 S-3: fitted pin 4/pi", [(RIG, '"fitted": math.pi / 2.0}', '"fitted": 4.0 / math.pi}')]),
    ("P05 S-8a: slanted pulley, the sense ignored", [(RIG, "D = sense * sh.pivot.limit(Wb, moving) / sh.radius", "D = sh.pivot.limit(Wb, moving) / sh.radius")]),
    ("P06 S-8a: slanted pulley, the bearing carries the sheave", [(RIG, "D = sense * sh.pivot.limit(Wb, moving) / sh.radius", "D = sense * sh.pivot.limit(Wtot, moving) / sh.radius")]),
    ("P07 S-8a: dead end at the pull's angle", [(RIG, "phi0 = math.atan2(T1 * math.sin(phi), Wtot - T1 * c)", "phi0 = phi")]),
    ("P08 N-6: no guard on cos b - mu sin b", [(RIG, "            if not den > 0.0:\n                out[key] = None\n                continue\n            F = W * num / den",
                                               "            F = W * num / den")]),
    ("P09 S-6: the weight share m_s/3", [(INS, "moving_weight=self.moving_mass + self.spring_mass / 2.0", "moving_weight=self.moving_mass + self.spring_mass / 3.0")]),
    ("P10 S-8b: extension without cos beta", [(RIG, "return self.u0 + (self.V * t - x) * self.cb", "return self.u0 + (self.V * t - x)")]),
    ("P11 S-8b: heat with the static normal force", [(RIG, "Nr = Nn + self.m_mov * a * cb * sb if sb else Nn", "Nr = Nn")]),
    ("P12 S-8b: ledger's kinetic mass without cos^2", [(RIG, "m_mov * (self.cb * self.cb)   # the ledger's kinetic mass", "m_mov   # the ledger's kinetic mass")]),
    ("P13 S-8b: slip's mass without the friction term", [(RIG, "            Ms = (self.block.mass + self.block.inertia_extra) + self.m_mov * (cb * (cb + s * mk * sb))\n\n            def rhs",
                                                          "            Ms = (self.block.mass + self.block.inertia_extra) + self.m_mov * (cb * cb)\n\n            def rhs")]),
    ("P14 S-8b: the parts' weight along the plane, not the axis", [(RIG, "self.Pw = self.m_weight * g * math.sin(math.radians(incline.angle + beta))", "self.Pw = self.m_weight * g * incline.sin")]),
    ("P15 S-8b: no lift before the slip", [(RIG, "if self.sb > 0.0 and self.Nq0 / self.sb < q_end:", "if False:")]),
    ("P16 S-8b: no lift during a slip", [(RIG, "            if sb > 0.0:\n                evs = evs + (ev_n,)", "            if False:\n                evs = evs + (ev_n,)")]),
    ("P17 N-3: LD zeroed hanging after all", [(INS, "        if self.zero_tilt is None:\n            return -self.zero_offset",
                                               "        if self.zero_tilt is None:\n            return self.w * (math.cos(math.radians(tilt)) - 1.0) - self.zero_offset")]),
    ("P18 N-5: friction_band low/high swapped", [(INS, 'i = 1 if which == "low" else 2', 'i = 2 if which == "low" else 1')]),
    ("P19 N-5: felt band +30 % again", [(INS, '0.29 * 0.62 / 0.28),', '0.29 * 1.3),')]),
    ("P20 N-7: pair's refusal removed", [(DF, "if name not in FRICTION or which not in _WHICH:", "if False:")]),
    ("P21 S-4: wood 0.40 / 0.30 again", [(DF, '"wood_wood": {"mu_s": 0.28, "mu_k": 0.17,', '"wood_wood": {"mu_s": 0.40, "mu_k": 0.30,')]),
    ("P22 S-8b: stick end at the hand's speed", [(RIG, "t1 = t0 + (u_need - self._u(t0, x0)) / (self.V * self.cb)", "t1 = t0 + (u_need - self._u(t0, x0)) / self.V")]),
    ("P23 S-8b: stick work at the hand's speed", [(RIG, "vc = self.V if self.beta == 0.0 else self.V * self.cb      # the extension's rate", "vc = self.V      # the extension's rate")]),
    ("P24 S-8b: hand's power without cos beta", [(RIG, "return [y[1], a, F * self.V * cb, mk * Nr * abs(y[1])]", "return [y[1], a, F * self.V, mk * Nr * abs(y[1])]")]),
    ("P25 S-8b: the dynamometer's tilt with -beta", [(INS, "return 90.0 - (slide.incline.angle + slide.beta)", "return 90.0 - (slide.incline.angle - slide.beta)")]),
    ("P26 S-8b: default start without the angle's factor", [(RIG, "u0 = need / den / k if need > 0.0 else 0.0", "u0 = need / k if need > 0.0 else 0.0")]),
    ("P27 E-1/N-6: lift at the start ignored", [(RIG, "                    if Nn < 0.0:\n                        self.events.append((\"lift\", t))\n                        break\n",
                                                 "")]),
]

TESTS = ["lfphys/tests/test_rigid.py", "lfphys/tests/test_instruments_mechanical.py", "lfphys/tests/test_codes.py"]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--src", default="/lf")
    ap.add_argument("--work", default=None, help="the copy's folder (default: a new temporary folder)")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    if a.work is None:
        a.work = tempfile.mkdtemp(prefix="prig_mut_")
    if os.path.exists(a.work):
        shutil.rmtree(a.work)
    shutil.copytree(os.path.join(a.src, "lfphys"), os.path.join(a.work, "lfphys"))
    env = dict(os.environ, PYTHONPATH=os.path.join(a.work, "lfphys"), PYTHONDONTWRITEBYTECODE="1")
    cmd = [sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", *TESTS, "-k", "not test_codes or rigid"]
    base = subprocess.run(cmd, cwd=a.work, env=env, capture_output=True, text=True)
    lines = [f"baseline: rc {base.returncode} {base.stdout.strip().splitlines()[-1]}"]
    print(lines[0], flush=True)
    killed = applied = 0
    for name, reps in M:
        saved = {}
        ok_apply = True
        for path, old, new in reps:
            p = os.path.join(a.work, path)
            src = saved.get(p, open(p).read()) if p in saved else open(p).read()
            saved.setdefault(p, src)
            cur = open(p).read()
            if cur.count(old) != 1:
                ok_apply = False
                lines.append(f"{name}: NOT APPLICABLE ({cur.count(old)} matches of {old[:50]!r})")
                break
            open(p, "w").write(cur.replace(old, new))
        if ok_apply:
            applied += 1
            r = subprocess.run(cmd, cwd=a.work, env=env, capture_output=True, text=True)
            ok = r.returncode != 0
            killed += ok
            last = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr.strip()[-120:]
            lines.append(f"{'KILLED  ' if ok else 'SURVIVED'} {name} | {last}")
        for p, src in saved.items():
            open(p, "w").write(src)
        print(lines[-1], flush=True)
    lines.append(f"killed {killed} of {applied} applied ({len(M)} listed)")
    print(lines[-1])
    if a.out:
        open(a.out, "w").write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
