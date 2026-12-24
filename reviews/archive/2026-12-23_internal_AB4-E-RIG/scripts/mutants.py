# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review R-RIG: 50 single mutants of rigid.py, instruments_mechanical.py and data_friction.py (chosen to differ from
the builder's 37), each applied alone to a copy of the tree, against the step's tests (test_rigid.py,
test_instruments_mechanical.py, test_codes.py -k rigid). Run in the lfphys-viz container with the snapshot read-only
at /lf; the copy is made in the container's own /tmp (not the host's):
python scripts/mutants.py --src /lf --out out/mutants.txt"""
import argparse
import os
import shutil
import subprocess
import sys

RIG = "lfphys/lfphys/core/mechanics/rigid.py"
INS = "lfphys/lfphys/theories/models/instruments_mechanical.py"
DF = "lfphys/lfphys/core/data_friction.py"

M = [
    (RIG, "rho = self.radius * mu / math.sqrt(1.0 + mu * mu)", "rho = self.radius * mu / (1.0 + mu * mu)", "rho: /(1+mu^2)"),
    (RIG, "return rho if self.contact == \"line\" else 4.0 / math.pi * rho", "return rho if self.contact == \"line\" else math.pi / 2.0 * rho", "worn factor pi/2"),
    (RIG, "return self.threshold + self.rho(moving) * abs(load)", "return 2.0 * self.threshold + self.rho(moving) * abs(load)", "threshold doubled"),
    (RIG, "return float(self.mu_k if moving else self.mu_s)", "return float(self.mu_s)", "mu_s while moving"),
    (RIG, "return self.mass * self.length ** 2 / 12.0 if", "return self.mass * self.length ** 2 / 6.0 if", "rod inertia /6"),
    (RIG, "tau += r[0] * F[1] - r[1] * F[0]", "tau += r[0] * F[1]", "pull torque: off-axis part dropped"),
    (RIG, "return np.array([math.sin(a), math.cos(a)])", "return np.array([math.cos(a), math.sin(a)])", "pull direction from horizontal"),
    (RIG, "return np.array([c * p[0] - s * p[1], s * p[0] + c * p[1]])", "return np.array([c * p[0] + s * p[1], s * p[0] + c * p[1]])", "rotation sign"),
    (RIG, "if what == \"force\" and out.get(\"lo\") is not None and out[\"lo\"] < 0:", "if False:", "force band not clipped at 0"),
    (RIG, "rho = self.pivot.rho(True)\n        alpha", "rho = self.pivot.rho(False)\n        alpha", "lever motion with mu_s"),
    (RIG, "                if st[\"holds\"]:\n                    rest = th", "                if True:\n                    rest = th", "lever always rests at a turn"),
    (RIG, "\"balance\": Ek + dEp + Q - W - Ek0}", "\"balance\": Ek + dEp - Q - W - Ek0}", "lever ledger heat sign"),
    (RIG, "A = self.mass * np.asarray(axle_accel, float) - t_in * np.asarray(e_in, float)", "A = self.mass * np.asarray(axle_accel, float) + t_in * np.asarray(e_in, float)", "bearing: in-rope sign"),
    (RIG, "return (T_ - t_in) * R - sense * piv.limit(", "return (T_ - t_in) * R + sense * piv.limit(", "sheave friction sign"),
    (RIG, "e_out = np.array([math.sin(math.radians(self.pull_angle)), -math.cos(math.radians(self.pull_angle))])", "e_out = np.array([math.sin(math.radians(self.pull_angle)), math.cos(math.radians(self.pull_angle))])", "pull angle from the upward vertical"),
    (RIG, "Wt = (load_mass + self.block_mass + sum(s.mass for s in self.moving)) * self.g", "Wt = (load_mass + sum(s.mass for s in self.moving)) * self.g", "block frame mass dropped"),
    (RIG, "lo = self.pull(load_mass, sense=-1, moving=False)[\"F\"]", "lo = self.pull(load_mass, sense=-1, moving=True)[\"F\"]", "holding band lower with mu_k"),
    (RIG, "block = (self.block_mass + sum(s.mass for s in self.moving)) * self.g * height", "block = 0.0 * height", "ledger: block's energy dropped"),
    (RIG, "need = sh.tension_out(light * g, _DOWN, _DOWN, sense=1, moving=False, g=g)", "need = sh.tension_out(light * g, _DOWN, _DOWN, sense=1, moving=True, g=g)", "Atwood start with mu_k"),
    (RIG, "kin = 0.5 * (heavy + light) * v * v + 0.5 * self.sheave.I", "kin = 0.5 * (heavy + light) * v * v + 0.0 * self.sheave.I", "Atwood ledger: sheave KE dropped"),
    (RIG, "heat = mo[\"friction_torque\"] * height / self.sheave.radius", "heat = mo[\"friction_torque\"] * height", "Atwood heat unit"),
    (RIG, "            F = max(F, 0.0)\n", "            F = abs(F)\n", "steady pull: abs instead of clip"),
    (RIG, "out[\"normal\"] = W * self.cos - out[\"drag\"] * sb", "out[\"normal\"] = W * self.cos + out[\"drag\"] * sb", "normal force sign"),
    (RIG, "u0 = max(0.0, (self.Wt - self.Fs) / k) if k > 0 else 0.0", "u0 = max(0.0, (self.Wt - self.Fk) / k) if k > 0 else 0.0", "default start with mu_k"),
    (RIG, "u_need = (self.Wt + self.Fs) / self.k", "u_need = (self.Wt + self.Fk) / self.k", "stick ends at mu_k N"),
    (RIG, "a = (F - self.Wt - s * self.Fk) / self.M", "a = (F - self.Wt + s * self.Fk) / self.M", "slip friction sign"),
    (RIG, "if -self.Fs <= Fnet <= self.Fs:\n                    state = \"rest\"", "if -self.Fk <= Fnet <= self.Fk:\n                    state = \"rest\"", "stick test with mu_k"),
    (RIG, "return self.k * max(self._u(t, x), 0.0)", "return self.k * self._u(t, x)", "thread can push"),
    (RIG, "Es = 0.5 * self.k * max(u, 0.0) ** 2 - 0.5 * self.k * max(self.u0, 0.0) ** 2", "Es = 0.5 * self.k * max(u, 0.0) ** 2", "ledger: initial spring energy dropped"),
    (RIG, "return (self.at(t1)[2] - self.at(t0)[2]) / (self.V * (t1 - t0))", "return (self.at(t1)[2] - self.at(t0)[2]) / (t1 - t0)", "mean force unit"),
    (RIG, "\"F_end\": weight_along + (2.0 * mu_k - mu_s) * normal", "\"F_end\": weight_along + (mu_k - mu_s) * normal", "cycle F_end"),
    (RIG, "\"taut\": Fm - kA > 0", "\"taut\": True", "cycle always taut"),
    (RIG, "\"advance\": speed * (t_slip + t_stick)", "\"advance\": speed * t_slip", "cycle advance"),
    (RIG, "self.N = block.mass * g * incline.cos", "self.N = (block.mass + block.inertia_extra) * g * incline.cos", "cart: wheel inertia in N"),
    (RIG, "self.N = block.mass * g * incline.cos", "self.N = block.mass * g * incline.sin", "N with sin"),
    (RIG, "if nf < nm and pull_angle != 0.0:", "if False:", "angle on a movable pull admitted"),
    (RIG, "return 0.5 * self.mass * self.radius ** 2 if self.inertia is None", "return 0.5 * self.mass * self.radius ** 2 * 0.0 if self.inertia is None", "sheave inertia zero"),
    (INS, "return self.w * (math.cos(math.radians(tilt)) - math.cos(math.radians(self.zero_tilt))) - self.zero_offset", "return self.w * (math.cos(math.radians(tilt)) - 1.0) - self.zero_offset", "zero tilt ignored"),
    (INS, "            x, flags = 0.0, [\"below_zero\"]", "            flags = [\"below_zero\"]", "no stop at zero"),
    (INS, "elif x > self.range:", "elif x > 1.1 * self.range:", "overload stop 10 % late"),
    (INS, "zero_offset > d[\"range\"] / L * d[\"zero_shift\"] + 1e-12", "zero_offset > d[\"range\"] * d[\"zero_shift\"] + 1e-12", "zero slide limit unit"),
    (INS, "return self.range / self.scale_length", "return 0.98 * self.range / self.scale_length", "k 2 % low"),
    (INS, "zero = self.w * math.cos(math.radians(self.zero_tilt)) + self.zero_offset", "zero = self.w + self.zero_offset", "trace ignores zero tilt"),
    (INS, "moving_mass=self.moving_mass + self.spring_mass / 3.0, **kw)", "moving_mass=self.moving_mass, **kw)", "drag without the spring's mass"),
    (INS, "\"data\": {\"range\": 5.0, \"division\": 0.05, \"error\": 0.025,", "\"data\": {\"range\": 5.0, \"division\": 0.05, \"error\": 0.05,", "LD 5 N error 1 %"),
    (INS, "\"school_4n\": {\"scale_length\": (0.10, 0.06, 0.12)", "\"school_4n\": {\"scale_length\": (0.08, 0.06, 0.12)", "school 4 N scale 8 cm"),
    (INS, "\"pasco_me9807\": {\"title\": \"PASCO ME-9807 Friction block\", \"mass\": 0.110,", "\"pasco_me9807\": {\"title\": \"PASCO ME-9807 Friction block\", \"mass\": 0.100,", "PASCO block 100 g"),
    (DF, "\"wood_felt\": {\"mu_s\": 0.29, \"mu_k\": 0.22,", "\"wood_felt\": {\"mu_s\": 0.22, \"mu_k\": 0.22,", "felt mu_s = mu_k"),
    (DF, "i = {\"low\": 0, \"high\": 1}[which]", "i = {\"low\": 1, \"high\": 0}[which]", "pair low/high swapped"),
    (DF, "FIPI_KIT = {\"guide_a\": 0.2, \"strip_b\": 0.6}", "FIPI_KIT = {\"guide_a\": 0.3, \"strip_b\": 0.6}", "FIPI guide 0.3"),
]

TESTS = ["lfphys/tests/test_rigid.py", "lfphys/tests/test_instruments_mechanical.py", "lfphys/tests/test_codes.py"]


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--src", default="/lf")
    ap.add_argument("--work", default="/tmp/rrig_mut")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    if os.path.exists(a.work):
        shutil.rmtree(a.work)
    shutil.copytree(os.path.join(a.src, "lfphys"), os.path.join(a.work, "lfphys"))
    env = dict(os.environ, PYTHONPATH=os.path.join(a.work, "lfphys"), PYTHONDONTWRITEBYTECODE="1")
    base = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", *TESTS, "-k",
                           "not test_codes or rigid"], cwd=a.work, env=env, capture_output=True, text=True)
    lines = [f"baseline: rc {base.returncode} {base.stdout.strip().splitlines()[-1]}"]
    print(lines[0], flush=True)
    killed = 0
    for i, (path, old, new, name) in enumerate(M, 1):
        p = os.path.join(a.work, path)
        src = open(p).read()
        if src.count(old) != 1:
            lines.append(f"M{i:02d} NOT APPLICABLE ({src.count(old)} matches): {name}")
            print(lines[-1], flush=True)
            continue
        open(p, "w").write(src.replace(old, new))
        r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", *TESTS, "-k",
                            "not test_codes or rigid"], cwd=a.work, env=env, capture_output=True, text=True)
        open(p, "w").write(src)
        ok = r.returncode != 0
        killed += ok
        last = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else r.stderr.strip()[-120:]
        lines.append(f"M{i:02d} {'KILLED  ' if ok else 'SURVIVED'} {os.path.basename(path)}: {name} | {last}")
        print(lines[-1], flush=True)
    lines.append(f"killed {killed} of {len(M)}")
    print(lines[-1])
    if a.out:
        open(a.out, "w").write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
