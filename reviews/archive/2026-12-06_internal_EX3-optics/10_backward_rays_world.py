# SPDX-License-Identifier: CC0-1.0
"""Check 10: the backward-going rays of check 02 (f) in an S36 live set-up within the schema (a ball-like N-SF66
biconvex lens, R 6 mm both sides, clear diameter 11 mm, centre 7.71 mm, iris open 30 mm, the picture 20 mm from the
lens's middle): bench.white_spots (the readouts «blur» and «height of the F», the smallest blur, the resolution
ladder) carries every live ray with imaging._carry, which also «carries» a ray going backwards (D_z < 0) to a screen
behind the lens. The same spots with those rays dropped (what Rays.to_plane does) for comparison."""
import numpy as np

from lfphys.core.optics import imaging as I
from s36_lenses.engine import bench as B

p = dict(B.set_params("biconvex"), d_mm=20.0, iris_mm=30.0, l1_r1=6.0, l1_r2=6.0, l1_diam=11.0, l1_t=7.71,
         l1_glass="schott_n_sf66")
b = B.build(p)
S = b["system"]
zs = np.array([b["z_min"], b["z_min"] + 20.0, b["z_min"] + 100.0])
points = [(0.0, 0.0), *B.F_MARKS]
cen, rms = B.white_spots(b, points, zs)
print("white_spots as the world computes them (rms, mm):")
for ip, pt in enumerate(points):
    print(f"  point {pt}: rms {np.array2string(rms[ip], precision=4)}  centroid y {np.array2string(cen[ip, :, 1], precision=4)}")

print("the same with the backward rays dropped:")
lams = b["lams"]
wl = B.white_light(lams, b["light"]) * B.luminous_weights(lams)
for ip, (x, y) in enumerate(points):
    S0, S1, S2, nb = 0.0, np.zeros((len(zs), 2)), np.zeros(len(zs)), 0
    for il, lam in enumerate(lams):
        sp = I.spot(S, float(lam), (x, y, b["z_pic"]), (), rays=(32, 64), seed=0 + 7919 * il + 104729 * ip,
                    polarization="sp")
        fwd = sp.D[:, 2] > 0
        nb += int((~fwd).sum())
        pw = sp.power[fwd] * wl[il]
        H = I._carry(sp.P[fwd], sp.D[fwd], zs)
        S0 += pw.sum()
        S1 += np.einsum("kni,n->ki", H, pw)
        S2 += np.einsum("kn,n->k", (H * H).sum(-1), pw)
    c = S1 / S0
    r = np.sqrt(np.maximum(S2 / S0 - (c ** 2).sum(-1), 0))
    print(f"  point {(x, y)}: backward rays {nb}; rms {np.array2string(r, precision=4)}  centroid y "
          f"{np.array2string(c[:, 1], precision=4)}")

print("rays of the world's own system from picture points at the heights 0 … 20 mm (400 x 500 cells each, 560 nm):")
from lfphys.core.optics import rays as R  # noqa: E402

rng = np.random.default_rng(5)
ux, uy = I.disc_cells(400, 500, rng)
for yv in (5.0, 10.0, 14.4, 18.0, 20.0):
    O = np.repeat(np.array([[0.0, yv, b["z_pic"]]]), ux.shape[1], axis=0)
    P0, D0, g = I._launch(S, O, ux[0], uy[0])
    r = R.trace(S, 560.0, P0, D0, polarization="sp")
    a = r.alive
    back = a & (r.D[:, 2] <= 0)
    share = float((g[back] * r.w[back]).sum() / (g[a] * r.w[a]).sum())
    msg = ""
    if back.any():
        H = I._carry(r.P[back], r.D[back], [b["z_min"] + 20.0])[0]
        inwin = np.sum((np.abs(H[:, 0]) < 30) & (np.abs(H[:, 1]) < 30))
        msg = f"; carried to the screen 20 mm behind: {inwin} of them inside the 60 mm window"
    print(f"  y {yv:5.1f}: alive {a.sum()}, going backwards {back.sum()} ({share:.2e} of the light out){msg}")
