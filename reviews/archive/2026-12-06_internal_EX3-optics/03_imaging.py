# SPDX-License-Identifier: CC0-1.0
"""Check 03: core.optics.imaging and the S36 readouts built on it.
(a) imaging.sampling_discs: does the sampling disc contain every straight ray from the start point that reaches the
    first surface within its clear aperture (both branches: the rim's own disc and the fallback bound)? Brute force:
    rays over a wide cone, those that hit the first surface inside its semi-diameter, and whether each crosses the
    sampling disc's plane inside the disc.
(b) S36 bench.central_light («Light on the screen's central 5 mm»): a uniform irradiance of 1 W/m^2/nm (one
    wavelength, luminous weight 1) gives pi r^2 exactly; what the readout gives at the resolutions the world uses
    (192², 96², 64² before the lens; 384² behind it).
(c) free_space_planes at the centre of a large uniform picture against pi L (1 - z^2/(z^2 + s^2)) of a disc, and the
    irradiance 2 mm before the S36 chart's white «F» stem against a direct 2-D quadrature of Lambert's law."""
import math

import numpy as np
from scipy import integrate

from lfphys.core.optics import imaging as I
from lfphys.core.optics import rays as R
from s36_lenses.engine import bench as B

rng = np.random.default_rng(11)
BK7 = R.Material("schott_n_bk7")

print("(a) sampling discs: rays that hit the first surface inside its aperture but miss the disc")
cases = [("convex R 30, semi 20, O on axis 200 mm", R.Surface(0.0, 30.0, 20.0, BK7), (0, 0, -200.0)),
         ("convex R 30, semi 20, O off axis 15 mm at 40 mm", R.Surface(0.0, 30.0, 20.0, BK7), (0, 15.0, -40.0)),
         ("convex R 21, semi 20, O at 5 mm (fallback)", R.Surface(0.0, 21.0, 20.0, BK7), (0, 3.0, -5.0)),
         ("concave R -25, semi 20, O at 15 mm", R.Surface(0.0, -25.0, 20.0, BK7), (0, 5.0, -15.0)),
         ("cornea R 7.8 K -0.25 semi 6, O at 250 mm", R.Surface(0.0, 7.8, 6.0, BK7, K=-0.25), (0, 0, -250.0))]
for label, s, O in cases:
    S = R.System([s])
    O = np.array(O, float)
    zs, c, rad = I.sampling_discs(S, O[None])
    N = 400_000
    # directions over a cone wide enough to cover the surface
    th = np.arccos(rng.uniform(math.cos(math.radians(89.0)), 1.0, N))
    ph = rng.uniform(0, 2 * math.pi, N)
    D = np.column_stack([np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph), np.cos(th)])
    P = np.repeat(O[None], N, axis=0)
    r = R.trace(S, 550.0, P, D, record=True, polarization="sp")
    hitin = ~np.isnan(r.history[:, 1, 0]) & (r.fate != R.VIGNETTED) & (r.fate != R.MISSED)
    t = (zs - O[2]) / D[:, 2]
    X = O[0] + t * D[:, 0] - c[0, 0]
    Y = O[1] + t * D[:, 1] - c[0, 1]
    inside = X * X + Y * Y <= rad[0] ** 2 * (1 + 1e-12)
    lost = hitin & ~inside
    print(f"  {label:48s}: disc r {rad[0]:7.3f} at z {zs:+7.3f}; hits {hitin.sum():6d}, outside the disc "
          f"{lost.sum()}")

print("(b) central_light of a uniform irradiance (exact: pi r^2 = 19.635 mm^2 -> 19.635e-3 mlm per W/m^2/nm x 1)")
exact = math.pi * 2.5 ** 2 * 1e-3
for n in (64, 96, 192, 384):
    E = np.ones((1, n, n))
    v = B.central_light(E, np.ones(1))
    print(f"  {n:3d}²: {v:.6f} mlm, {v / exact - 1:+.2%}")

print("(c) free space in front of a uniform picture")
L = np.ones((1, 256, 256))
pic = I.LambertianPicture(L, [550.0], 40.0, 0.0)
for dz in (0.5, 2.0, 5.0, 20.0):
    fs = I.free_space_planes(pic, [dz])
    Ec = 0.25 * fs.E[0, 0, 127:129, 127:129].sum()  # the four pixels around the centre (their centres are 0.078 mm off)
    s = 20.0
    ex = 4 * math.pi * float(I.view_factor_corner(s, s, dz))  # four quadrants of the square
    # independent: 2-D quadrature of L cos^2 / r^2 over the square
    f = lambda y, x: dz * dz / (x * x + y * y + dz * dz) ** 2  # noqa: E731
    q = 4 * integrate.dblquad(f, 0, s, 0, s, epsabs=1e-12)[0]
    print(f"  dz {dz:5.1f} mm: engine (pixel centres 0.078 mm from the middle) {Ec:.6f}, view factor x pi {ex:.6f}, "
          f"quadrature {q:.6f}")
