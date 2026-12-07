"""c05: core.em.fdtd_lumped's thin wire and lumped elements.
(1) long-run stability: a closed PEC box with a bent thin wire (the test's closed_box, enlarged), random initial
    fields, 20 000 steps (the test runs 600), for a = 0.02 dx (m = 0.41, r14's 1 mm at 5 cm) and a = 0.45 dx (m > 1),
    at r14's courant 0.5 and at 0.57 (near the vacuum limit 1/sqrt 3); the discrete energy's drift and the largest field;
    the same with a lumped resistor on the wire (energy must fall);
(2) the Lanczos stability estimate (90 iterations, seed 1) against 400 iterations and other seeds;
(3) Z0 of r14's own discretisation (1 mm wires 1 m apart at dx = 5 cm: D = 20 cells, a = 0.02 dx) against
    (eta0/pi) acosh(D/2a), with the tests' line set-up."""
import math
import sys
import time

import numpy as np

sys.path.insert(0, "/lf/lfphys/tests")
from lfphys.core.em import fdtd as F  # noqa: E402
from lfphys.core.em import fdtd_lumped as Lm  # noqa: E402


def box(a_cells, courant, resistor=False):
    dx = 0.1
    sim = F.FDTD((1.6, 1.2, 1.2), dx, courant=courant, boundary="pec")
    sim.add_wire(F.ThinWire([(0.2, 0.6, 0.6), (1.2, 0.6, 0.6), (1.2, 0.6, 1.0), (0.4, 0.6, 1.0)], radius=a_cells * dx))
    if resistor:
        sim.add_lumped(F.Resistor((0.65, 0.6, 0.6), "x", 0.5))
    return sim


print("(1) long runs in a closed PEC box")
for a_c, S, res in ((0.02, 0.5, False), (0.02, 0.57, False), (0.45, 0.5, False), (0.45, 0.57, False),
                    (0.02, 0.5, True), (0.001, 0.5, False)):
    t0 = time.time()
    try:
        sim = box(a_c, S, res)
    except Exception as e:  # noqa: BLE001
        print(f"   a = {a_c} dx, S = {S}, resistor {res}: refused: {e}")
        continue
    lam = sim.checks()["wires"]["max_eigenvalue_dt2"]
    rng = np.random.default_rng(7)
    for c in sim.comps:
        sim.set_field(c, rng.standard_normal(sim.shape[:3]))
    e0 = sim.energy()["total"]
    es = []
    for _ in range(20):
        sim.advance(1000)
        es.append(sim.energy()["total"] / e0)
    fmax = max(float(np.abs(sim.field(c)).max()) for c in sim.comps)
    print(f"   a = {a_c:5.3f} dx (m = {Lm.wire_factor(a_c, 1.0):.3f}), S = {S}, resistor {res}: lambda dt^2 = {lam:.5f}; "
          f"E/E0 after 1k..20k steps: min {min(es):.12f} max {max(es):.12f} last {es[-1]:.12f}; max|F| {fmax:.3g} "
          f"({time.time()-t0:.0f} s)")
    sys.stdout.flush()

print("\n(2) the Lanczos estimate on the box (a = 0.02 dx, S = 0.5)")
sim = box(0.02, 0.5)
cb = {c: sim.coef[c]["cb"] for c in sim.comps if c[0] == "e"}
db = {c: sim.coef[c]["db"] for c in sim.comps if c[0] == "h"}
lo, hi = (0, 0, 0), tuple(sim.shape[:3])
for it, seed in ((90, 1), (90, 2), (90, 3), (400, 1), (1000, 1)):
    print(f"   iterations {it:4d}, seed {seed}: {Lm.window_radius(sim, cb, db, lo, hi, iterations=it, seed=seed):.10f}")

print("\n(3) Z0 at r14's discretisation (dx = 0.05 m, a = 1 mm, D = 1 m)")
import test_fdtd_lumped as TF  # noqa: E402
for dx in (0.1, 0.05):
    t0 = time.time()
    sim, v, i1, _ = TF.line(dx, 0.001, length=2.5)
    sim.advance_to(6.5)
    z = TF.plateau_z0(sim, v, i1, 4.0, 6.4)
    print(f"   dx = {dx}: Z0 = {z*TF.ETA0:.4f} Ohm against {TF.z0_theory(0.001)*TF.ETA0:.4f}: "
          f"{z/TF.z0_theory(0.001)-1:+.3e} ({time.time()-t0:.0f} s)")
