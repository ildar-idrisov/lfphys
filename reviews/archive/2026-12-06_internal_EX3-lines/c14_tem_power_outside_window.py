"""c14: the share of a two-wire line's TEM power that flows outside c13's cross-section window (y in [0, 3], z in
[0, 4] m; wires at (1.5, 1.5) and (1.5, 2.5)), from the exact field of two parallel line charges at the wires' charge
centres (images of a circular wire: offset sqrt((D/2)^2 - a^2) from the midpoint), by quadrature: the window's share is
what c13's flux monitor should see, so flux / VI should equal it."""
import math
import numpy as np
from scipy import integrate

D = 1.0
for a in (0.0198506, 0.001, 0.005, 0.03):
    d = math.sqrt((D / 2) ** 2 - a * a)          # the charge centres
    yc, zc = 1.5, 2.0

    def e2(z, y):
        r1 = (y - yc) ** 2 + (z - (zc - d)) ** 2
        r2 = (y - yc) ** 2 + (z - (zc + d)) ** 2
        ey = (y - yc) / r1 - (y - yc) / r2
        ez = (z - (zc - d)) / r1 - (z - (zc + d)) / r2
        return ey * ey + ez * ez
    # the total over the plane outside the two wires = 2 pi * 2 acosh(D/2a) (for unit line charge, in these units)
    total = 4 * math.pi * math.acosh(D / (2 * a))
    # outside the window: integrate over a large square minus the window, in polar pieces
    big = 0.0
    for (y0, y1, z0, z1) in ((-200, 0, -200, 204), (3, 203, -200, 204), (0, 3, -200, 0), (0, 3, 4, 204)):
        v, _ = integrate.dblquad(e2, y0, y1, z0, z1, epsabs=1e-10, epsrel=1e-10)
        big += v
    tail = 4 * math.pi * (D ** 2) / (2 * 203 ** 2) * 2      # beyond the square, ~ dipole field, negligible
    print(f"a = {a:.5f} m: share of the TEM power outside the window {big/total:.4e}")
