# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""EX2b design (2026-11-27), u37 part 5 «A loophole-free test»: the published tables against the engine's POVMs, the
background inferred from the published singles, and the expected J and p-values of every way on the designed grid.
One-detector stations as in both experiments; slot probabilities as u37_pulsed.py (checked there against
lfphys.tools.bell_stats.slot_probabilities). Run in Docker (image lfphys-viz, PYTHONPATH=/lf/lfphys); argv[1] the
report file."""
import math
import sys

import numpy as np
from scipy import optimize
from scipy import stats as sps

from lfphys.core.quantum import qubits as Q

out = open(sys.argv[1], "w")


def say(*a):
    print(*a, flush=True)
    print(*a, file=out, flush=True)


D = math.radians


def table(rho, a, b, ea, eb, da, db, mu):
    """P[(+,0) x (+,0)] for one trial: a Poisson number of pairs (mean mu), one detector behind each polariser, a
    background click probability da, db per trial."""
    PA, PB = Q.polarizer_projectors(a)[0], Q.polarizer_projectors(b)[0]
    I = np.eye(2)
    R4 = rho.reshape(2, 2, 2, 2)
    q = lambda FA, FB: float(np.real(np.einsum("ijkl,ki,lj->", R4, FA, FB)))  # noqa: E731
    g = lambda x: math.exp(-mu * (1 - x))  # noqa: E731
    n00 = g(q(I - ea * PA, I - eb * PB)) * (1 - da) * (1 - db)
    n0A = g(q(I - ea * PA, I)) * (1 - da)
    n0B = g(q(I, I - eb * PB)) * (1 - db)
    return np.array([[1 - n0A - n0B + n00, n0B - n00], [n0A - n00, n00]])


def tables(rho, ang, ea, eb, da, db, mu):
    a1, a2, b1, b2 = ang
    return [[table(rho, a, b, ea, eb, da, db, mu) for b in (b1, b2)] for a in (a1, a2)]


def J_of(t):
    return t[0][0][0, 0] - t[0][1][0, 1] - t[1][0][1, 0] - t[1][1][0, 0]


def frac(t):
    s = t[0][0][0, 0]
    return s / (s + t[0][1][0, 1] + t[1][0][1, 0] + t[1][1][0, 0]), s + t[0][1][0, 1] + t[1][0][1, 0] + t[1][1][0, 0]


def werner(psi, V):
    return Q.werner(psi, V)


# ---------------------------------------------------------------------------------------------------------------
say("== 1. NIST, 5 pulses: Shalm's Table S-II against the engine (mu 5 x 5e-4, eta 0.747/0.756, bg 5 x 8.9e-7/3.2e-7)")
S2 = {(0, 0): (6378, 3289, 3147, 44336240), (0, 1): (6794, 2825, 23230, 44311018),
      (1, 0): (6486, 21358, 2818, 44302570), (1, 1): (106, 27562, 30000, 44274530)}
psiS = np.array([0.961, 0, 0, 0.276], complex)
psiS /= np.linalg.norm(psiS)
angS = tuple(D(90 + x) for x in (4.2, -25.9, -4.2, 25.9))
for mu1 in (5e-4, 6.9e-4):
    t = tables(Q.dm(psiS), angS, 0.747, 0.756, 1 - (1 - 8.9e-7) ** 5, 1 - (1 - 3.2e-7) ** 5, 5 * mu1)
    say(f"   pairs per pulse {mu1:g}:")
    for (i, j), c in S2.items():
        n = sum(c)
        m = np.array(c) / n
        p = np.array([t[i][j][0, 0], t[i][j][0, 1], t[i][j][1, 0]])
        say(f"     setting ({i},{j}): measured ++ {m[0]:.3e} +0 {m[1]:.3e} 0+ {m[2]:.3e}; engine {p[0]:.3e} {p[1]:.3e} "
            f"{p[2]:.3e}")
N5 = sum(sum(c) for c in S2.values())
Jm = sum(s * c[k] / sum(c) for (key, c), (s, k) in zip(S2.items(), ((1, 0), (-1, 1), (-1, 2), (-1, 0))))
say(f"   measured J per trial {Jm:.3e} over {N5} trials (the engine at 5e-4: "
    f"{J_of(tables(Q.dm(psiS), angS, 0.747, 0.756, 1 - (1 - 8.9e-7) ** 5, 1 - (1 - 3.2e-7) ** 5, 25e-4)):.3e})")
# the pair probability that matches the measured singles of Alice at a (rows ab, ab'), keeping eta
sA = (S2[(0, 0)][0] + S2[(0, 0)][1] + S2[(0, 1)][0] + S2[(0, 1)][1]) / (sum(S2[(0, 0)]) + sum(S2[(0, 1)]))
f = lambda m: (lambda t: t[0][0][0, 0] + t[0][0][0, 1])(tables(Q.dm(psiS), angS, 0.747, 0.756, 1 - (1 - 8.9e-7) ** 5,
                                                              1 - (1 - 3.2e-7) ** 5, 5 * m)) - sA
mu_fit = optimize.brentq(f, 1e-4, 2e-3)
say(f"   Alice's measured singles at a, {sA:.4e} per trial, imply {mu_fit:.3e} pairs per pulse (quoted: about 5e-4)")

# ---------------------------------------------------------------------------------------------------------------
say("\n== 2. Vienna: the published singles (S18) against the engine; background inferred")
psiG = Q.eberhard_state(-2.9)
angG = (D(94.4), D(62.4), D(-6.5), D(25.5))
meas = {"A a1": 2.45318e-4, "A a2": 6.66964e-4, "B b1": 2.48203e-4, "B b2": 5.40182e-4}  # means of the pairs in (S18)
for V in (1.0, 0.99):
    t = tables(werner(psiG, V), angG, 0.786, 0.762, 0.0, 0.0, 0.0035)
    pred = {"A a1": t[0][0][0].sum(), "A a2": t[1][0][0].sum(), "B b1": t[0][0][:, 0].sum(), "B b2": t[0][1][:, 0].sum()}
    say(f"   V {V}: " + "; ".join(f"{k} measured {meas[k]:.4e}, engine {pred[k]:.4e}" for k in meas))
# background per trial that, added to V = 0.99 pairs, gives the measured singles (one value per side, least squares)
t99 = tables(werner(psiG, 0.99), angG, 0.786, 0.762, 0.0, 0.0, 0.0035)
bA = np.mean([meas["A a1"] - t99[0][0][0].sum(), meas["A a2"] - t99[1][0][0].sum()])
bB = np.mean([meas["B b1"] - t99[0][0][:, 0].sum(), meas["B b2"] - t99[0][1][:, 0].sum()])
say(f"   background per trial inferred (V 0.99): A {bA:.3e}, B {bB:.3e} (laser blocked: < 1e-6)")
for V, da, db in ((1.0, 0, 0), (0.99, 0, 0), (0.99, max(bA, 0), max(bB, 0)), (0.985, max(bA, 0), max(bB, 0))):
    t = tables(werner(psiG, V), angG, 0.786, 0.762, da, db, 0.0035)
    say(f"   V {V}, background ({da:.2e}, {db:.2e}): J per trial {J_of(t):.3e} (measured 7.27e-6)")

# ---------------------------------------------------------------------------------------------------------------
say("\n== 3. the designed grid of part 5: J per trial and the expected p-values")
NV = 3_502_784_150
NSTOP = {1: 2376, 3: 7211, 5: 12127, 7: 16979}
# vienna background: the inferred one (a derived value), V 0.99
bgV = (max(bA, 0.0), max(bB, 0.0))
EXPS = {"vienna_tes": dict(psi=psiG, ang=angG, ea=0.786, eb=0.762, mu=0.0035, bg=bgV, V=0.99, win_bg=(0, 0)),
        "vienna_spcm": dict(psi=psiG, ang=angG, ea=0.786 * 0.68 / 0.95, eb=0.762 * 0.68 / 0.95, mu=0.0035, bg=bgV,
                            V=0.99, dark=250.0),
        }
for n in (1, 3, 5, 7):
    EXPS[f"nist{n}"] = dict(psi=psiS, ang=angS, ea=0.747, eb=0.756, mu=n * 5e-4, V=1.0, n=n)


def setup(name, state, window):
    e = EXPS[name]
    if state == "published":
        rho, ang = werner(e["psi"], e["V"]), e["ang"]
    elif state == "maximal":
        rho = werner(Q.PHI_PLUS, e["V"])
        ang = (D(0), D(45), D(22.5), D(67.5))
    if name.startswith("nist"):
        n = e["n"]
        w = {"published": (625e-12, 781e-12), "x3": (3 * 625e-12, 3 * 781e-12), "period": (12.6e-9, 12.6e-9)}[window]
        da, db = 1 - math.exp(-1424 * w[0] * n), 1 - math.exp(-410 * w[1] * n)
    elif name == "vienna_tes":
        # the measurement interval: the published inferred background over the trial; 'x3' and 'period' the same
        # interval (the TES background < 1/s laser blocked does not depend on it at these rates)
        da, db = e["bg"]
    else:
        T = {"published": 200e-9, "x3": 600e-9, "period": 1e-6}[window]
        pd = 1 - math.exp(-e["dark"] * T)
        da, db = e["bg"][0] + pd, e["bg"][1] + pd
    return rho, ang, e["ea"], e["eb"], da, db, e["mu"]


for name in EXPS:
    for state in ("published", "maximal"):
        for window in ("published", "x3", "period"):
            rho, ang, ea, eb, da, db, mu = setup(name, state, window)
            if state == "maximal":
                # the best angles for the maximal state at these devices (J's search), from the CHSH start
                from scipy import optimize as O
                fbest = O.minimize(lambda x: -J_of(tables(rho, x, ea, eb, da, db, mu)), ang, method="Nelder-Mead",
                                   options={"xatol": 1e-9, "fatol": 1e-16, "maxiter": 4000})
                ang = fbest.x
            t = tables(rho, ang, ea, eb, da, db, mu)
            J = J_of(t)
            fr, pT = frac(t)
            if name.startswith("nist"):
                nchi = NSTOP[EXPS[name]["n"]]
                ns = round(nchi * fr)
                p = sps.binom.sf(ns - 1, nchi, 0.5)
                extra = f"N_chi {nchi} (fixed), expected N_S {ns}: binomial p {p:.1e}"
            else:
                nchi = round(NV / 4 * pT)
                ns = round(nchi * fr)
                p = sps.binom.sf(ns - 1, nchi, 0.5)
                Z = 4 * (ns - (nchi - ns))
                c = Z / math.sqrt(nchi + 1)
                ph = math.exp(-2 * c * c / 64) if Z > 0 else 1.0
                se = math.sqrt(sum(t[i][j].flat[k] * (1 - t[i][j].flat[k]) for (i, j, k) in
                                   ((0, 0, 0), (0, 1, 1), (1, 0, 2), (1, 1, 0))) / (NV / 4))
                extra = (f"N {NV} trials: expected N_chi {nchi}, N_S {ns}: binomial p {p:.1e}, Hoeffding {ph:.1e}, "
                         f"i.i.d. z {J / se:.1f}")
            say(f"   {name:11s} {state:9s} window {window:9s}: J per trial {J:+.3e}, P(++ab | T) {fr:.4f}; {extra}")
out.close()


# appended: the pair probabilities derived from the published singles, and the ways with them
out = open(sys.argv[1], "a")
say("\n== 4. with the pair probabilities derived from the published singles")
# Vienna: one mu for the four singles (S18), V 0.99, no background (laser blocked < 1e-6 per trial)
def resid(m):
    t = tables(werner(psiG, 0.99), angG, 0.786, 0.762, 0.0, 0.0, float(np.ravel(m)[0]))
    pred = [t[0][0][0].sum(), t[1][0][0].sum(), t[0][0][:, 0].sum(), t[0][1][:, 0].sum()]
    return np.array(pred) / np.array([meas["A a1"], meas["A a2"], meas["B b1"], meas["B b2"]]) - 1
muV = optimize.least_squares(resid, [0.003]).x[0]
say(f"   Vienna: mu per trial from the four singles {muV:.4e} (quoted 3 500 pairs per second at 1 MHz: 3.5e-3); "
    f"residuals {np.round(resid(muV), 3)}")
for V in (1.0, 0.99, 0.985, 0.98):
    t = tables(werner(psiG, V), angG, 0.786, 0.762, 1e-6, 1e-6, muV)
    fr, pT = frac(t)
    nchi = round(NV / 4 * pT)
    ns = round(nchi * fr)
    say(f"     V {V}: J per trial {J_of(t):.3e} (measured 7.27e-6), P(++ab | T) {fr:.4f} (measured "
        f"{141439 / 276514:.4f}), expected N_chi {nchi} (measured 276 514), binomial p {sps.binom.sf(ns - 1, nchi, 0.5):.1e}")
muN = mu_fit
for n in (1, 3, 5, 7):
    t = tables(Q.dm(psiS), angS, 0.747, 0.756, 1 - (1 - 8.9e-7) ** n, 1 - (1 - 3.2e-7) ** n, n * muN)
    fr, pT = frac(t)
    nchi = NSTOP[n]
    ns = round(nchi * fr)
    say(f"   NIST {n} pulse(s), {muN:.3e} pairs per pulse: J per trial {J_of(t):.3e}, P(++ab | T) {fr:.4f}; at N_chi "
        f"{nchi}: expected N_S {ns}, binomial p {sps.binom.sf(ns - 1, nchi, 0.5):.1e}; expected trials to N_chi "
        f"{nchi / (pT / 4):.3e} (Table I: {[175654992, 175744824, 177358351, 177797650][[1, 3, 5, 7].index(n)]})")
out.close()


# appended (2): the part-5 ways with the derived pair probabilities; a window narrower than the jitter; the stopping
# point chosen after looking (a local model with J = 0 exactly: a fair binomial walk, the p-value read at 20 frames)
out = open(sys.argv[1], "a")
say("\n== 5. the part-5 ways with the derived pair probabilities (Vienna 2.80e-3 per trial, V 0.99; Boulder 7.06e-4 per pulse)")
from scipy import special
sig_j = 150e-12 / (2 * math.sqrt(2 * math.log(2)))   # Marsili et al.: about 150 ps FWHM (the WSi detector)


def boulder(n, state, wA, wB, keep=(1.0, 1.0)):
    rho = Q.dm(psiS) if state == "published" else Q.dm(Q.PHI_PLUS)
    da, db = 1 - math.exp(-1424 * wA * n), 1 - math.exp(-410 * wB * n)
    ang = angS
    if state == "maximal":
        f = optimize.minimize(lambda x: -J_of(tables(rho, x, 0.747 * keep[0], 0.756 * keep[1], da, db, n * muN)),
                              (D(0), D(45), D(22.5), D(67.5)), method="Nelder-Mead",
                              options={"xatol": 1e-9, "fatol": 1e-16, "maxiter": 4000})
        ang = f.x
    t = tables(rho, ang, 0.747 * keep[0], 0.756 * keep[1], da, db, n * muN)
    fr, pT = frac(t)
    nchi = NSTOP[n]
    ns = round(nchi * fr)
    return J_of(t), fr, sps.binom.sf(ns - 1, nchi, 0.5)


for label, wA, wB in (("published 625/781 ps", 625e-12, 781e-12), ("x3", 3 * 625e-12, 3 * 781e-12),
                      ("x1/3", 625e-12 / 3, 781e-12 / 3), ("the pulse period 12.6 ns", 12.6e-9, 12.6e-9)):
    # the share of true detections inside a window of full width w centred on the arrival: erf(w / (2 sqrt 2 sigma))
    keep = (special.erf(wA / (2 * math.sqrt(2) * sig_j)), special.erf(wB / (2 * math.sqrt(2) * sig_j)))
    for state in ("published", "maximal"):
        J, fr, p = boulder(5, state, wA, wB, keep)
        say(f"   Boulder 5 pulses, window {label:25s}, {state:9s}: kept by the jitter {keep[0]:.4f}/{keep[1]:.4f}; "
            f"J per trial {J:+.3e}, P(++ab | T) {fr:.4f}, binomial p at N_chi 12127: {p:.1e}")
for state in ("published", "maximal"):
    rho = werner(psiG, 0.99) if state == "published" else werner(Q.PHI_PLUS, 0.99)
    ang = angG
    for det, ea, eb, pdk in (("TES", 0.786, 0.762, 1e-6), ("SPCM-NIR", 0.786 * 0.68 / 0.95, 0.762 * 0.68 / 0.95,
                                                          1 - math.exp(-250 * 1e-6))):
        if state == "maximal":
            ang = optimize.minimize(lambda x: -J_of(tables(rho, x, ea, eb, pdk, pdk, muV)), (D(0), D(45), D(22.5),
                                    D(67.5)), method="Nelder-Mead", options={"xatol": 1e-9, "fatol": 1e-16}).x
        t = tables(rho, ang, ea, eb, pdk, pdk, muV)
        fr, pT = frac(t)
        say(f"   Vienna {det:8s} {state:9s}: J per trial {J_of(t):+.3e}, P(++ab | T) {fr:.4f}; at N_chi 276514: "
            f"binomial p {sps.binom.sf(round(276514 * fr) - 1, 276514, 0.5):.1e}")

say("\n== 6. a stopping point chosen after looking: a local model with J = 0 (P(++ab | T) = 1/2 exactly), N_chi "
    "12127, the binomial p read at 20 equally spaced frames")
rng = np.random.default_rng(20261127)
R = 200000
checks = np.linspace(12127 / 20, 12127, 20).astype(int)
succ = np.zeros(R)
minp = np.ones(R)
prev = 0
for c in checks:
    succ += rng.binomial(c - prev, 0.5, R)
    prev = c
    minp = np.minimum(minp, sps.binom.sf(succ - 1, c, 0.5))
pend = sps.binom.sf(succ - 1, 12127, 0.5)
for alpha in (0.05, 0.01, 1e-3):
    say(f"   alpha {alpha:g}: P(p at the fixed end <= alpha) {np.mean(pend <= alpha):.4f}; "
        f"P(smallest p over the frames <= alpha) {np.mean(minp <= alpha):.4f}")
out.close()
