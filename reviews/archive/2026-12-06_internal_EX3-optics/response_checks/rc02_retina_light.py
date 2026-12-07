# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Response check 2 (F2 and what its processing found): for the review's six eye set-ups and the magnifier, the
light of the picture centre's pixel in the retinal image's window over L dA × the point's power (``light/LdAP``: 1
when all of the point's light lands in the window), the share of an independent exact-ray spot (192 × 384 rays)
inside the window, the rays that the image's rays PSF was made of, and the wave PSF's light within 20 µm and within
the window (the 64² pupil grid the world uses, at 555 nm). Run on the code under review and on the fixed code
(``rc02_retina_light.before.txt``, ``.after.txt``)."""
import numpy as np

from lfphys.core.optics import imaging as I
from lfphys.core.optics import pupil_psf as PSF
from s36_lenses.engine import bench as B
from s36_lenses.engine import eye_bench as EB

LENS = {k: v for k, v in B.set_params("biconvex").items()}
CASES = [
    ("far, eye +1.5 mm, no lens, pupil 3", {"eye_scene": "far", "eye_extra": 1.5, "pupil_mm": 3.0}, 0.0),
    ("far, eye +1.5 mm, -4 D, pupil 3", {"eye_scene": "far", "eye_extra": 1.5, "pupil_mm": 3.0, "spectacles_D": -4.0},
     0.0),
    ("far, eye +1.0 mm, no lens, pupil 5", {"eye_scene": "far", "eye_extra": 1.0, "pupil_mm": 5.0}, 0.0),
    ("far, eye 0, -4 D, pupil 5", {"eye_scene": "far", "eye_extra": 0.0, "pupil_mm": 5.0, "spectacles_D": -4.0}, 0.0),
    ("direct 250 mm, pupil 6, A 0", {"eye_scene": "direct", "pupil_mm": 6.0}, 0.0),
    ("direct 250 mm, pupil 4, auto", {"eye_scene": "direct", "pupil_mm": 4.0}, None),
    ("magnifier 80 mm, pupil 4, auto", dict(LENS, eye_scene="mag80", pupil_mm=4.0, iris_mm=25.0, d_mm=80.0), None),
]
n = 129
rad = np.zeros((1, n, n))
rad[0, n // 2, n // 2] = 1.0
dA = (40.0 / n) ** 2
for label, prm, A in CASES:
    p = dict(prm, eye_model="arizona")
    sc = EB.scene_of(p)
    if A is None:
        A = EB.accommodation(dict(p, accommodation="auto"), sc, sc["z_pic"])["A"]
    eye = EB.make_eye(p, A, sc["z_eye"])
    ri = EB.retinal_image(eye, sc["front"], rad, [555.0], 40.0, sc["z_pic"])
    light = float(ri["E"][0].sum()) * ri["pix"] ** 2
    ext = ri["ext"]
    S = ri["system"]
    sp = I.spot(S, 555.0, (0.0, 0.0, sc["z_pic"]), (), rays=(192, 384), seed=11, polarization="sp")
    share = float(sp.power[(np.abs(sp.P[:, 0]) <= ext) & (np.abs(sp.P[:, 1]) <= ext)].sum() / sp.power.sum())
    q = np.array([0.0, 0.0, eye.z_retina])
    try:
        pu = PSF.pupil_field(S, 555.0, (0.0, 0.0, sc["z_pic"]), image_point=q, n_grid=EB.PSF_GRID, polarization="sp")
        ps = PSF.psf(pu, 0.0)
        x = ps.x if ps.x.ndim == 1 else ps.x[0]
        X, Y = np.meshgrid(x, x)
        Iw = ps.I[0]
        wave = (f"wave PSF: within 20 µm {Iw[np.hypot(X, Y) < 0.02].sum() / Iw.sum():.4f}, in the window "
                f"{Iw[(np.abs(X) <= ext) & (np.abs(Y) <= ext)].sum() / Iw.sum():.4f}, nodes {pu.info['nodes_inside']}")
    except ValueError as e:
        wave = f"wave PSF refused ({str(e)[:40]}…): rays"
    nr = len(EB._spot_rays(S, 555.0, (0.0, 0.0, sc["z_pic"]))[2]) if hasattr(EB, "_spot_rays") else len(
        I.spot(S, 555.0, (0.0, 0.0, sc["z_pic"]), (), rays=(48, 96), seed=1, polarization="sp").power)
    print(f"{label:34s} A {A:6.3f}  {ri['methods'][0]:5s} window ±{ext * 1e3:7.1f} µm  light/LdAP {light / (dA * ri['powers'][0]):.4f}"
          f"  rays' share in the window {share:.4f}  rays of the rays PSF {nr}\n    {wave}")
