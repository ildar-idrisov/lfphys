"""c11: the two-wire Z0 error of tests/test_fdtd_lumped.py's line set-up (dx = 0.1, D = 10 cells) for the radii the
test and the module docstring quote («lattice −0.040…−0.048 %», «Railton +0.63 % at a = 1 mm»), measured here."""
import sys
sys.path.insert(0, "/lf/lfphys/tests")
import test_fdtd_lumped as TF  # noqa: E402
from lfphys.core.em import fdtd_lumped as L  # noqa: E402
for radius, constant in ((None, "lattice"), (0.001, "lattice"), (0.005, "lattice"), (0.03, "lattice"),
                         (0.001, "railton")):
    sim, v, i1, _ = TF.line(0.1, radius, constant=constant, length=2.5)
    sim.advance_to(6.5)
    a = radius if radius is not None else L.lattice_wire_radius(0.1)
    print(f"radius {radius}, {constant}: Z0 / (eta0/pi) acosh(D/2a) - 1 = "
          f"{TF.plateau_z0(sim, v, i1, 4.0, 6.4) / TF.z0_theory(a) - 1:+.3e}")
