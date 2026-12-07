# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Response check 1: F1, F3, F4, F5 reproduced independently of the review's scripts (run on the code under review,
then on the fixed code: the output files ``rc01_reproduce.before.txt`` and ``rc01_reproduce.after.txt``).

F1: a biconvex N-SF66 lens, R ±6 mm, clear semi-diameter 5.5 mm, a point 15 mm off axis 20 mm before it: the power
binned by ``imaging.image_planes`` on a screen behind the lens against the power of the rays that ``Rays.to_plane``
says reach the screen's window going forward, and ``imaging.spot``'s positions of the backward rays.
F3: ``bench.central_light`` of a uniform field against pi r^2 at the resolutions the world uses.
F4: ``eye_bench.scene_of`` with a +6 D spectacle lens, and the world's ``check_params``.
F5: the Arizona eye, pupil 8 mm, «auto»: ``check_params`` and the accommodation."""
import math

import numpy as np

from lfphys.core.optics import imaging as I
from lfphys.core.optics import rays as R
from s36_lenses.engine import bench as B
from s36_lenses.engine import eye_bench as EB
from s36_lenses.eye_world import EyeSimulation

print("F1 ------------------------------------------------------------------------------------------------------")
lam = 550.0
ln = R.Lens(0.0, 6.0, -6.0, 7.71, 5.5, R.Material("schott_n_sf66"))
iris = R.Surface(-0.5, math.inf, 5.5, stop=True)
S = R.System([iris, ln])
z_scr = ln.z + ln.t + 30.0
rng = np.random.default_rng(7)
ux, uy = I.disc_cells(400, 500, rng)
O = np.repeat(np.array([[0.0, 15.0, -20.0]]), ux.shape[1], axis=0)
P0, D0, g = I._launch(S, O, ux[0], uy[0])
r = R.trace(S, lam, P0, D0, polarization="sp")
a = r.alive
back = a & (r.D[:, 2] <= 0)
tp = r.to_plane(z_scr)
print(f"  alive {a.sum()}, going backwards {back.sum()}; to_plane ok for {np.sum(tp['ok'] & back)} of them")
H = I._carry(r.P[back], r.D[back], [z_scr])[0]
print(f"  _carry places the backward rays at |y| up to {np.max(np.abs(H[:, 1])) if back.any() else 0:.1f} mm")
# image_planes against to_plane: a picture of one pixel at the point, the window wide enough for everything
pic = I.LambertianPicture(np.ones((1, 1, 1)), [lam], 0.02, -20.0, centre=(0.0, 15.0))
win = 4.0e4
ip = I.image_planes(S, pic, [z_scr], window=win, pixels=64, rays=(400, 500), seed=3, polarization="sp",
                    check_diffraction=False)
# the same rays as image_planes draws are not accessible; compare its binned power with its own flux_out, and with the
# share of to_plane-ok power of the independent sample above
share_fwd = float((g[a & tp["ok"]] * r.w[a & tp["ok"]]).sum() / (g[a] * r.w[a]).sum())
print(f"  image_planes: binned / flux_out = {ip.flux_window[0, 0] / ip.flux_out[0]:.6f}; to_plane-ok share of an "
      f"independent sample {share_fwd:.6f}")
sp = I.spot(S, lam, (0.0, 15.0, -20.0), [z_scr], rays=(400, 500), seed=5, polarization="sp")
nb = int(np.sum(sp.D[:, 2] <= 0))
print(f"  spot: {nb} backward rays among {len(sp.power)}; finite positions of them "
      f"{int(np.sum(np.isfinite(sp.H[0, sp.D[:, 2] <= 0, 1])))}; centroid y {sp.centroid[0, 1]:.4f} mm, "
      f"rms {sp.rms[0]:.4f} mm")

print("F3 ------------------------------------------------------------------------------------------------------")
exact = math.pi * 2.5 ** 2 * 1e-3
for n in (64, 96, 128, 192, 384):
    v = B.central_light(np.ones((1, n, n)), np.ones(1))
    print(f"  {n:3d}²: {v:.12f} mlm, {v / exact - 1:+.3e} of pi r^2")

print("F4 ------------------------------------------------------------------------------------------------------")
for P in (-10.0, 3.5, 4.0, 6.0, 10.0):
    p = {"eye_scene": "far", "spectacles_D": P}
    try:
        sc = EB.scene_of(p)
        L = sc["front"][-1]
        print(f"  scene_of {P:+.1f} D: built, t {L.t:.4f} mm, edge {R.edge_thickness(L):.4f} mm, {L.name}")
    except Exception as e:  # noqa: BLE001
        print(f"  scene_of {P:+.1f} D: {type(e).__name__}: {str(e)[:100]}")
    try:
        EyeSimulation.check_params(dict(p, accommodation="0", pupil_mm=4.0, eye_model="arizona"))
        print("    check_params: accepted")
    except Exception as e:  # noqa: BLE001
        print(f"    check_params: {type(e).__name__}: {e}")

print("F5 ------------------------------------------------------------------------------------------------------")
for pupil, acc, axis in ((8.0, "auto", "none"), (7.5, "auto", "none"), (8.0, "8", "none"), (8.0, "auto", "accommodation")):
    p = {"eye_scene": "direct", "pupil_mm": pupil, "accommodation": acc, "eye_model": "arizona", "eye_axis": axis}
    try:
        EyeSimulation.check_params(p)
        msg = "accepted"
    except Exception as e:  # noqa: BLE001
        msg = f"{type(e).__name__}: {e}"
    print(f"  pupil {pupil}, {acc}, axis {axis}: check_params {msg}")
    if acc == "auto" and axis == "none":
        try:
            r = EB.accommodation(p, EB.scene_of(p), -250.0)
            print(f"    auto: A {r['A']:.4f} D, at_bound {r['at_bound']}, {({k: v for k, v in r.items() if k not in ('A', 'at_bound', 'auto')})}")
        except Exception as e:  # noqa: BLE001
            print(f"    auto: {type(e).__name__}: {str(e)[:120]}")
