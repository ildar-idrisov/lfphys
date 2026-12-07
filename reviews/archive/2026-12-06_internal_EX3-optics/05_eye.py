# SPDX-License-Identifier: CC0-1.0
"""Check 05: theories.models.eye and the S36 eye bench.
(a) The Navarro eye at 543 nm against Escudero-Sanz & Navarro (1999) as the module quotes it (EFL 16.47 mm in air,
    22.03 mm in image space, 60.7 D, entrance pupil 3.04 mm, exit pupil -3.92 mm), and the Arizona eye's power.
(b) Navarro et al.'s Herzberger coefficients: a_i(lambda_j) = delta_ij with the corrected and with the printed
    coefficients.
(c) Watson & Yellott: the unified formula against its simplified form eq. (27) for ages >= 20.
(d) eye.spectacle_lens over the S36 live control (spectacles_D -10 ... +10 D).
(e) eye_bench._psf_kernel: the share of the PSF's light that falls inside the kernel's window before the
    renormalisation «K *= power / K.sum()», for Lab work part 4 (the far scene) and Explore «The eye»."""
import math

import numpy as np

from lfphys.core.optics import pupil_psf as PSF
from lfphys.core.optics import imaging as I
from lfphys.theories.models import eye as E
from s36_lenses.engine import bench as B
from s36_lenses.engine import eye_bench as EB

# (a) ------------------------------------------------------------------------------------------------------------
nv = E.NavarroEye(0.0, 4.0)
cp = nv.cardinal_points(543.0)
ep, xp = nv.entrance_pupil(543.0), nv.exit_pupil(543.0)
print("(a) Navarro eye, A = 0, 543 nm")
print(f"  EFL in air {cp['efl']:.4f} mm (paper 16.47); image-space f' {cp['fp']:.4f} mm (paper 22.03); "
      f"power {1000 * cp['P']:.3f} D (paper 60.7)")
print(f"  entrance pupil {ep['distance']:.4f} mm from the cornea (paper 3.04); exit pupil {xp['from_lens']:.4f} mm "
      f"from the lens's back (paper -3.92); focus error {nv.focus_error(543.0):+.2e} mm")
nvt = E.NavarroEye(0.0, 4.0, media="table")
print(f"  with the 1999 table media: focus error at 543 nm {nvt.focus_error(543.0):+.2e} mm (paper: retina at the "
      f"paraxial focus for 543 nm)")
az = E.ArizonaEye(0.0, 4.0)
print(f"  Arizona eye A = 0: power {az.power(587.5618):.3f} D; A = 10: {E.ArizonaEye(10.0, 4.0).power(587.5618):.3f} D")
for A in (0.0, 2.0, 5.0, 10.0):
    print(f"  Arizona A = {A}: focused vergence {E.ArizonaEye(A, 4.0).focused_vergence(587.5618):+.4f} D; "
          f"Navarro: {E.NavarroEye(A, 4.0).focused_vergence(543.0):+.4f} D")

# (b) ------------------------------------------------------------------------------------------------------------
print("(b) Herzberger a_i(lambda_j)")
refs = np.array(E.HERZBERGER_REFS)
print("  corrected:\n", np.array2string(E.herzberger_coefficients(refs), precision=5, suppress_small=True))
Hp = E.HERZBERGER.copy()
Hp[0, 1], Hp[3, 0] = -0.040352796, 1.75835059
l2 = (refs / 1000) ** 2
L = 1 / (l2 - 0.028)
print("  as printed:\n", np.array2string(Hp @ np.stack([np.ones_like(l2), l2, L, L * L]), precision=5,
                                          suppress_small=True))
t2 = E.SOURCES["navarro"]["table2"]
worst = 0.0
for lam, vals in t2.items():
    m = E.navarro_media(0.0)
    for k, nm in zip(("cornea", "aqueous", "lens", "vitreous"), vals):
        worst = max(worst, abs(m[k].n(lam) - nm))
print(f"  Herzberger (1985 Table 2) vs the 1999 Table 2: max |dn| = {worst:.2e}")

# (c) ------------------------------------------------------------------------------------------------------------
print("(c) Watson & Yellott: unified vs eq. (27), y >= 20")
worst = 0.0
for Lum in (0.1, 1, 10, 100, 1000, 1e4):
    for a in (10.0, 100.0, 1000.0):
        for y in (20.0, 30.0, 50.0, 83.0):
            f = (Lum * a) ** 0.41  # eq. (27)'s f: the effective corneal flux density to the power 0.41 (two eyes)
            d27 = (18.5172 + 0.122165 * f - 0.105569 * y + 0.000138645 * f * y) / (2 + 0.0630635 * f)
            worst = max(worst, abs(d27 - E.pupil_diameter(Lum, a, y)))
print(f"  max |eq.(27) with f = F^0.41 - unified| = {worst:.2e} mm")

# (d) ------------------------------------------------------------------------------------------------------------
print("(d) spectacle_lens over the live control -10 ... +10 D (t 2 mm, semi 20 mm, N-BK7)")
for P in (-10.0, -4.0, 0.0, 2.0, 3.5, 4.0, 6.0, 10.0):
    try:
        ln = E.spectacle_lens(P, -12.0)
        msg = f"built (edge {ln.t + (ln.R2 and 0):.2f} centre)"
        from lfphys.core.optics.rays import edge_thickness
        msg = f"built, edge {edge_thickness(ln):.2f} mm"
    except ValueError as e:
        msg = "refused: " + str(e)[:80]
    print(f"  {P:+5.1f} D: {msg}")
p = {"eye_scene": "far", "spectacles_D": 6.0}
try:
    EB.scene_of(p)
    print("  scene_of(far, +6 D): built")
except Exception as e:  # noqa: BLE001
    print(f"  scene_of(far, +6 D) raises {type(e).__name__}: {str(e)[:90]}")


# (e) ------------------------------------------------------------------------------------------------------------
def kernel_share(params, A):
    sc = EB.scene_of(params)
    eye = EB.make_eye(params, A, sc["z_eye"])
    lams = B.LAMS
    rad = B.picture_radiance(lams, "white", "chart")
    ri_size = B.PICTURE_SIZE
    system = eye.with_front(sc["front"])
    k_iris = len(system.surfaces) - len(eye.surfaces) + E.ModelEye.IRIS
    rs, rho = EB.chief_rho(system, 555.0, sc["z_pic"], k_iris, ri_size / math.sqrt(2) * 1.001)
    ext = float(np.nanmax(np.abs(rho))) / math.sqrt(2.0) * 1.15
    mx, my = EB.map_points(rs, rho, np.array([-20.0, 20.0]), np.array([20.0, -20.0]))
    ext = max(ext, float(np.nanmax(np.abs(np.r_[mx, my]))) * 1.05)
    pix = 2 * ext / EB.N_RETINA
    n_out = 2 * (EB.N_RETINA // 2) + 1
    q = np.array([0.0, 0.0, eye.z_retina])
    obj = (0.0, 0.0, sc["z_pic"])
    try:
        pu = PSF.pupil_field(system, 555.0, obj, image_point=q, n_grid=EB.PSF_GRID, polarization="sp")
        ps = PSF.psf(pu, 0.0)
        X, Y = np.meshgrid(ps.x, ps.x)
        xs, ys, w = X.ravel(), Y.ravel(), (ps.I[0] * ps.dx ** 2).ravel()
        how = "wave"
    except ValueError:
        sp = I.spot(system, 555.0, obj, (), rays=(48, 96), seed=1, polarization="sp")
        xs, ys, w = sp.P[:, 0] - q[0], sp.P[:, 1] - q[1], sp.power
        how = "rays"
    h = n_out // 2
    ix = np.floor(xs / pix + 0.5).astype(int) + h
    iy = np.floor(ys / pix + 0.5).astype(int) + h
    ok = (ix >= 0) & (ix < n_out) & (iy >= 0) & (iy < n_out)
    return how, float(w[ok].sum() / w.sum()), ext


print("(e) share of a point's light inside the retinal kernel's window before «K *= power / K.sum()»")
cases = [("far, eye +1.5 mm, no lens, A=0, pupil 3", {"eye_scene": "far", "eye_extra": 1.5, "pupil_mm": 3.0}, 0.0),
         ("far, eye +1.5 mm, -4 D lens, A=0, pupil 3",
          {"eye_scene": "far", "eye_extra": 1.5, "pupil_mm": 3.0, "spectacles_D": -4.0}, 0.0),
         ("far, eye +1.0 mm, no lens, A=0, pupil 5", {"eye_scene": "far", "eye_extra": 1.0, "pupil_mm": 5.0}, 0.0),
         ("far, eye 0, -4 D lens, A=0, pupil 5", {"eye_scene": "far", "eye_extra": 0.0, "pupil_mm": 5.0,
                                                   "spectacles_D": -4.0}, 0.0),
         ("direct 250 mm, A=0, pupil 6", {"eye_scene": "direct", "pupil_mm": 6.0}, 0.0),
         ("direct 250 mm, A=10, pupil 6", {"eye_scene": "direct", "pupil_mm": 6.0}, 10.0)]
for label, prm, A in cases:
    how, share, ext = kernel_share(prm, A)
    print(f"  {label:45s}: {how:5s} window ±{ext * 1e3:6.1f} µm, inside {share:.3f}  -> the image's light raised by "
          f"{1 / share:.2f}x")
