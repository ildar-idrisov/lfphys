# SPDX-License-Identifier: CC0-1.0
"""Check 07: the S36 readout «Blur on the retina (RMS)» (instrument retina_blur: division 0.1 µm, error 0.1 µm) is
eye_bench.white_blur with eye.retinal_spots on a 15 x 15 grid over the iris (177 rays per wavelength). How far is it
from the converged value (a 61 x 61 and a 121 x 121 grid), for Lab work part 4's set-ups and Explore «The eye»?"""
import numpy as np

from s36_lenses.engine import bench as B
from s36_lenses.engine import eye_bench as EB

lams = B.LAMS
cases = [("far, +1.0 mm, -3 D, A 0, pupil 3", {"eye_scene": "far", "eye_extra": 1.0, "pupil_mm": 3.0,
                                                "spectacles_D": -3.0}, 0.0),
         ("far, +1.0 mm, -1 D, A 0, pupil 5", {"eye_scene": "far", "eye_extra": 1.0, "pupil_mm": 5.0,
                                                "spectacles_D": -1.0}, 0.0),
         ("far, +0.5 mm, -1 D, A 0, pupil 3", {"eye_scene": "far", "eye_extra": 0.5, "pupil_mm": 3.0,
                                                "spectacles_D": -1.0}, 0.0),
         ("direct 250 mm, A 4, pupil 4", {"eye_scene": "direct", "pupil_mm": 4.0}, 4.0),
         ("direct 250 mm, A 0, pupil 6", {"eye_scene": "direct", "pupil_mm": 6.0}, 0.0)]
for label, p, A in cases:
    sc = EB.scene_of(p)
    eye = EB.make_eye(p, A, sc["z_eye"])
    vals = [EB.white_blur(eye, sc["front"], sc["z_pic"], lams, "white", n_grid=n) * 1e3 for n in (15, 61, 121)]
    print(f"  {label:36s}: n_grid 15 {vals[0]:8.3f} µm, 61 {vals[1]:8.3f} µm, 121 {vals[2]:8.3f} µm; "
          f"15 - 121: {vals[0] - vals[2]:+.3f} µm ({vals[0] / vals[2] - 1:+.2%})")
