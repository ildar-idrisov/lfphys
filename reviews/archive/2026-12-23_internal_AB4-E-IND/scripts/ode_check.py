# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review R-IND: the design's (C)/(L) numbers from the reviewer's own charge-model table and own ODE (no engine code)."""
import argparse, math, sys, time
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
argparse.ArgumentParser(description=__doc__).parse_args()
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.integrate import solve_ivp
import indep as I
P15, T15 = I.P15, I.T15
a, h, Br = 0.0075, 0.030, 1.30
nodes = I.winding_nodes(P15, T15, 0.07, nt=8, nz=32)
z = np.linspace(-0.25, 0.25, 401)
t0 = time.time()
psi = np.array([I.psi_charges(*I.charges_axial(a, h, Br, (0, 0, zz), (0, 0, 1), nr=24, nphi=64), nodes, 1000,
                              I.coax_section(a, h, Br, zz)) for zz in z])
print(f"table {time.time()-t0:.0f} s; Psi(0) {psi[200]*1e3:.5f} mWb")
sp = CubicSpline(z, psi); d = sp.derivative()
zz = np.linspace(-0.2, 0.2, 40001)
print(f"max |dPsi/dz| {np.max(np.abs(d(zz))):.6f} Wb/m at {1e3*zz[np.argmax(np.abs(d(zz)))]:.2f} mm")
R, L, v = 9.5, 0.036, 0.3
sol = solve_ivp(lambda t, y: [(-d(-0.25 + v * t) * v - R * y[0]) / L, R * y[0] ** 2], (0, 0.5 / v), [0.0, 0.0],
                method="DOP853", rtol=1e-11, atol=1e-15, dense_output=True, max_step=1e-3)
tt = np.linspace(0, 0.5 / v, 200001); i = sol.sol(tt)[0]; F = i * d(-0.25 + v * tt)
print(f"push 0.3 m/s shorted 562 15: peak i {np.max(np.abs(i))*1e3:.4f} mA, peak |F| {np.max(np.abs(F))*1e3:.4f} mN, "
      f"heat {sol.y[1][-1]*1e6:.3f} uJ; max F*v sign {np.max(F*v):+.2e} (Lenz: <= 0)")
for v in (0.1, 0.3, 1.0):
    print(f"push {v} m/s open: EMF peak {np.max(np.abs(d(zz)))*v*1e3:.3f} mV; lobe area {(psi[200]-psi[0])*1e3:.4f} mV s")
for z0 in (0.10, 0.20):
    tt = np.linspace(0, math.sqrt(2 * (z0 + 0.2) / 9.81), 400001)
    s = z0 - 9.81 * tt ** 2 / 2; vv = -9.81 * tt; e = -d(s) * vv
    print(f"drop from {z0*100:.0f} cm open: entering lobe {e[s>0].min()*1e3:.2f} mV, leaving {e[s<0].max()*1e3:.2f} mV, "
          f"ratio {e[s<0].max()/-e[s>0].min():.4f}")
