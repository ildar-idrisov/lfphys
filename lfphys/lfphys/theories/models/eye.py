# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Model eyes with measured population-mean parameters (EX3, design ``sources/explore_EX3_lenses_2026-11-29_design.md``
§3.7, §4.1): the accommodating Arizona eye, the accommodating Navarro eye, the light-adapted pupil, automatic
accommodation by the retinal blur of exact rays, the foveal cone mosaic and the map from the retina to the visual
field. Every surface is a ``core.optics.rays.Surface``: the eye is traced by the core's exact rays, alone or behind
other optics (a magnifier, spectacles). Units: mm, nm, dioptres (D = 1/m).

**The Arizona eye** (``ArizonaEye``; Schwiegerling 2004, as the author's course notes give it, ``SOURCES["arizona"]``):
cornea R 7.8 mm, K -0.25, n 1.377, V 57.1, 0.55 mm thick; posterior cornea R 6.5 mm, K -0.25; aqueous n 1.337, V 61.3,
t_aq = 2.97 - 0.04 A; lens R_ant = 12.0 - 0.4 A, K_ant = -7.518749 + 1.285720 A, R_post = -5.224557 + 0.2 A,
K_post = -1.353971 - 0.431762 A, t_lens = 3.767 + 0.04 A, n_lens = 1.42 + 0.00256 A - 0.00022 A^2, V 51.9; vitreous
n 1.336, V 61.1, 16.713 mm; the retina a sphere of R -13.4 mm. The notes give an index and an Abbe number per medium,
not a dispersion law: the media are ``CauchyMedium`` n = a + b / lambda^2 through n_d at 587.5618 nm and
n_F - n_C = (n_d - 1) / V_d (a stated model choice; ISET3d draws a straight line in lambda through n at 589.3 nm
instead: the two agree between F and C, where both meet the Abbe number, and give 1.062 against 0.918 D of the eye's
chromatic difference of refraction from 458 to 632.8 nm; the Navarro eye, fitted to measured chromatic aberration,
gives 1.18 D).

**The Navarro eye** (``NavarroEye``): the wide-angle eye of Escudero-Sanz & Navarro (1999; Table 1: cornea R 7.72 mm,
K -0.26, 0.55 mm; posterior cornea R 6.50 mm, K 0, 3.05 mm to the stop; the stop a plane at the lens's anterior
vertex; lens R 10.20 mm, K -3.1316, 4.00 mm; R -6.00 mm, K -1.0; vitreous 16.3203 mm; retina R -12.00 mm), an
extension of the accommodating eye of Navarro, Santamaría & Bescós (1985), whose lens it keeps. The media's dispersion
is the 1985 paper's Herzberger formula, eq. (2), n(lambda) = a_1 n** + a_2 n_F + a_3 n_C + a_4 n* with the indices of
its Table 2 at 365, 486.1, 656.3 and 1014 nm (``HerzbergerMedium``); it gives the 1999 paper's Table 2 (458, 543,
589.3, 632.8 nm) to 1.6e-4 (tests); ``media="table"`` uses that table itself at its four wavelengths only. The
accommodation is the 1985 paper's (Table 4: R_3 = 10.2 - 1.75 ln(A + 1), R_4 = -6 + 0.2294 ln(A + 1),
D_2 = 3.05 - 0.05 ln(A + 1), D_3 = 4 + 0.1 ln(A + 1), n_3 = 1.42 + 9e-5 (10 A + A^2); Table 5: Q_3 = -3.1316 -
0.34 ln(A + 1), Q_4 = -1 - 0.125 ln(A + 1)); the axial length is kept, so the vitreous shortens by the half of the
lens's thickening that the aqueous does not take ("The aqueous thickness is decreased by half of the increase of the
lens thickness"). The lens's four Herzberger indices are raised by 9e-5 (10 A + A^2) together (as ISET3d does); the
1985 paper instead recomputed them to keep the chromatic aberration in longitudinal units (its Table 5 at 3 and 5 D:
within 2.5e-4 of the uniform shift from 486 to 1014 nm, 1e-3 at 400 nm; the eye's refraction at 543 nm 0.04 D apart at
5 D). The printed 1985 paper has three misprints, found by the formula's own identities and the 1999 indices: a_1's
lambda^2 coefficient is 0.40352796 (printed 0.040352796),
a_4's constant is -1.75835059 (printed +1.75835059) — only so are a_i(lambda_j) = delta_ij and sum a_i = 1 — and the
cornea's index in its Table 1 is 1.376 (printed 1.367; its Table 2 and the text, "taken from the original Gullstrand
eye", give 1.376).

**The pupil** is the iris, a plane stop at the lens's anterior vertex in both models (Escudero-Sanz & Navarro 1999,
Table 1: "Stop, Plane, ... 0"; ISET3d places it there for both). ``pupil_mm`` is the entrance pupil's diameter — the
iris as seen through the cornea, the size that studies report (Watson & Yellott 2012) — and the iris's own semi-diameter
follows from the cornea's paraxial pupil magnification at the model's reference wavelength; ``pupil="iris"`` takes
the iris's diameter itself. ``pupil_diameter`` is Watson & Yellott's unified formula for the light-adapted entrance
pupil: D_SD(L, a) = 7.75 - 5.75 (F/846)^0.41 / ((F/846)^0.41 + 2) (Stanley & Davies) of the effective corneal flux
density F = L a M(e) (L in cd/m^2, a the adapting field's area in deg^2, M(1) = 0.1, M(2) = 1), plus the age term
(y - y_0)(0.021323 - 0.0095623 D_SD), y_0 = 28.58, for ages 20-83, and the paper's extension below 20 by the
equivalent age Y(y) = 19.291 + 44.03 exp(-y/4.8441) (eqs. 10, 17-25; the simplified form for ages 20-83, eq. 27,
is the tests' second method; the paper's simplified form below 20, eq. 28, rests on another equivalent age,
19.4167 + 37.593 exp(-0.208269 y), and departs from eqs. 24-25 by up to 0.22 mm at 2 years: recorded).

**Accommodation**: a control in 0-10 D (the models' range) or ``accommodate``: the A that minimises the power-weighted
RMS radius of the exact rays on the retina (the curved retinal surface, transverse coordinates) from the given object
points through any front optics, by a scan and a golden-section refinement; ``paraxial_accommodation`` is the A whose
paraxial image lies on the retina (the second method: the two meet as the pupil closes). Both search only the
accommodations at which the model can be built with the given pupil (``accommodation_limit``): the Arizona lens's
anterior surface grows more oblate with A, so a wide iris would reach beyond it from about 9.6 D at a 7.5 mm pupil and
9.2 D at 8 mm (the model's own limit, said in the result; a real eye's pupil narrows as it accommodates, which the
models do not include). The model's A is a parameter
of its lens, not the object's vergence: the eye at A sees sharply at ``focused_vergence`` (the Arizona eye within 1 %
of -A at 587.6 nm; the Navarro eye's 1985 functions were fitted to the eye's power — "a parabolic adjustment has been
made to fit the refractive powers for 5 and 10 D" — and it focuses 9.51 D at A = 10 at 543 nm: tests).

**The retina** is the model's sphere; its points are given by their transverse (x, y) coordinates, the tracer's.
``chief_ray_map`` traces the chief rays (through the iris's centre) of directions 0 … theta_max and gives the
transverse radius rho(theta) of their retinal points: the visual direction of a retinal point, exact for an object at
any distance (a chief ray is the same ray wherever its object lies on it). ``visual_field`` resamples a retinal image
into visual angles, turned upright (a direction above the axis lies below it on the retina). ``ConeMosaic``: a
hexagonal lattice of foveal cones of a given density (Curcio et al. 1990: peak 199 000 /mm^2 on average, 100 000 -
324 000 between individuals): spacing s = sqrt(2 / (sqrt 3 rho)), Nyquist 1 / (sqrt 3 s) per mm across the rows;
``sample`` averages an image over each cone's cell (a rhombus of the lattice of area 1/rho centred on the cone: the
cells tile the retina, so the light is conserved; the inner segment's real aperture is smaller and is not modelled).

**Glasses and myopia**: ``extra_length`` lengthens the vitreous (axial myopia: the textbook model, not a published
myopic eye); ``far_point`` the vergence at the cornea that the relaxed eye focuses (the ocular refraction);
``spectacle_power`` the thin lens at a vertex distance d that corrects it, F_sp = F_oc / (1 + d F_oc);
``spectacle_lens`` a real plano lens of a given back-vertex power (flat front: BVP = (1 - n) / R_2 exactly; a plus
lens thickened at its centre so that its edge keeps a stated minimum, 1 mm by default: a rule of this model, not a lens
maker's);
``correcting_power`` the back-vertex power that focuses infinity on the retina through such a lens, by paraxial
matrices (the second method for ``spectacle_power``).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

from lfphys.codes import code_of, coded
from lfphys.core.optics import rays as R
from lfphys.i18n import T
from lfphys.theories.approx import ray_optics as RO

ABOUT = {
    "layer": "theories", "kind": "model",
    "title": T("Model eyes: the accommodating Arizona and Navarro eyes, the pupil, the cone mosaic"),
    "statement": T("Published schematic eyes of four conic surfaces with dispersive media, traced by exact rays: the "
                   "Arizona eye (Schwiegerling) and the Navarro eye (Escudero-Sanz & Navarro; Navarro, Santamaría & "
                   "Bescós), each accommodating from 0 to 10 D; the iris at the lens; the light-adapted pupil "
                   "(Watson & Yellott's unified formula); the accommodation that makes the retinal image sharpest; "
                   "the far point of an axially longer eye and its spectacle lens; the foveal cone mosaic and its "
                   "Nyquist frequency; the retina mapped to the visual field by chief rays."),
    "validity": T("population-mean models of the adult eye: centred, rotationally symmetric, a lens of one effective "
                  "index; the Arizona media's dispersion a two-term Cauchy form through n_d and V_d (a stated "
                  "choice), the Navarro media's the 1985 Herzberger formula (365–1014 nm); accommodation 0–10 D; "
                  "the pupil formula for ages 1–83, a mean with a spread of 0.6–1 mm between observers; the cone "
                  "mosaic uniform over the shown field (the real density falls tenfold within 1 mm of the centre)"),
    "basis": ["J. Schwiegerling, Field Guide to Visual and Ophthalmic Optics (SPIE, 2004), as in the author's course "
              "notes (University of Arizona, Class02_08.pdf)",
              "I. Escudero-Sanz & R. Navarro, J. Opt. Soc. Am. A 16, 1881 (1999), Tables 1–2",
              "R. Navarro, J. Santamaría & J. Bescós, J. Opt. Soc. Am. A 2, 1273 (1985), eq. (2), Tables 2, 4, 5",
              "A. B. Watson & J. I. Yellott, J. Vision 12(10):12 (2012), eqs. (10), (17)–(28)",
              "C. A. Curcio, K. R. Sloan, R. E. Kalina & A. E. Hendrickson, J. Comp. Neurol. 292, 497 (1990), "
              "abstract",
              "T. Lian, K. J. MacKenzie, D. H. Brainard, N. P. Cottaris & B. A. Wandell, bioRxiv 589234 (2019), "
              "Tables 1–2",
              T("every value quoted with its source in SOURCES; the models' published numbers reproduced by the "
                "tests")],
    "conflicts": [T("individual eyes differ from the models more than the models differ from each other (peak cone "
                    "density 100 000–324 000 /mm² between individuals; the two models' chromatic difference of "
                    "refraction 11 % apart; pupils 0.6–1 mm apart at one luminance)"),
                  T("not modelled: the lens's gradient index, decentred or tilted surfaces, the Stiles–Crawford "
                    "effect, intraocular scatter, the age of the lens and its amplitude of accommodation, the "
                    "pupil's unrest (about 0.25 mm), the neural processing after the cones"),
                  T("the Navarro eye's accommodated lens indices are shifted uniformly (the 1985 paper recomputed "
                    "them to keep its chromatic aberration: 0.04 D apart in the refraction at 5 D); its A is a "
                    "parameter of the lens, not the vergence it focuses; axial myopia by a longer vitreous is the "
                    "textbook model, not a published myopic eye"),
                  T("core.optics.rays and pupil_psf: the eye's image is diffraction-limited for small pupils; the "
                    "geometric RMS blur used for the accommodation ignores diffraction")],
}

#: the Fraunhofer lines of the Abbe number (nm)
LAM_F, LAM_D, LAM_C = 486.1327, 587.5618, 656.2725
#: the models' range of accommodation (D)
A_MAX = 10.0
#: the entrance pupil's range (mm): "pupil diameter ranges between approximately 2 and 8 mm" (Watson & Yellott 2012);
#: 1 mm admitted as an artificial pupil (Lian et al. 2019, Fig. 6)
PUPIL_RANGE = (1.0, 8.0)
#: the clear semi-diameters (mm) of the cornea's two surfaces and the lens's (the lens's limited further where an
#: oblate anterior surface ends), and of the retina
CORNEA_SEMI, CORNEA_POST_SEMI, LENS_SEMI, RETINA_SEMI = 6.0, 5.5, 4.5, 10.0
#: Curcio et al. 1990: the mean peak foveal cone density and its range between individuals (per mm^2)
CONE_PEAK_DENSITY, CONE_DENSITY_RANGE = 199000.0, (100000.0, 324000.0)

SOURCES = {
    "arizona": {
        "citation": "J. Schwiegerling, Field Guide to Visual and Ophthalmic Optics (SPIE, 2004); read in the author's "
                    "course notes, Class02_08.pdf, p. 11 «Arizona Eye Model»",
        "url": "https://wp.optics.arizona.edu/visualopticslab/wp-content/uploads/sites/52/2016/08/Class02_08.pdf",
        "sha256_prefix": "db74bc0013d0a664",
        "quotes": ["Name Radius Conic Index Abbe Thickness",
                   "7.8 mm -0.25 / Cornea 1.377 57.1 0.55 mm / 6.5 mm -0.25 / Aqueous 1.337 61.3 taq / Rant Kant / "
                   "Lens nlens 51.9 tlens / Rpost Kpost / Vitreous 1.336 61.1 16.713 mm / -13.4 mm 0.00 / Retina",
                   "Rant = 12.0 – 0.4A", "Kant = -7.518749 + 1.285720A", "Rpost = -5.224557 + 0.2A",
                   "Kpost = -1.353971 – 0.431762A", "taq = 2.97 – 0.04A", "tlens = 3.767 + 0.04A",
                   "nlens = 1.42 + 0.00256A – 0.00022A2"],
        "also": "Lian et al., bioRxiv 589234 (2019), Table 2 «Arizona Eye Model (Schwiegerling, 2004)»: the same "
                "radii, conics and thicknesses at A = 0 (sha256 48bc3c2738bb7803)",
        "not_given": "the wavelength of the index (taken as the d line, 587.5618 nm, the Abbe number's own) and the "
                     "pupil's position (taken at the lens's anterior vertex, as the Navarro eye's Table 1 and ISET3d "
                     "place it)",
    },
    "navarro": {
        "citation": "I. Escudero-Sanz & R. Navarro, «Off-axis aberrations of a wide-angle schematic eye model», "
                    "J. Opt. Soc. Am. A 16, 1881 (1999); read in the archived copy of digital.csic.es 10261/29955",
        "url": "https://web.archive.org/web/20231117120747id_/https://digital.csic.es/bitstream/10261/29955/1/"
               "BD62C6D1-EA2A-2F65-FF8266ABA6B9F49B_1236.pdf",
        "sha256_prefix": "013f208b964e4f3d",
        "quotes": ["Table 1. Geometry of the Schematic Wide-Angle Eye Model: 1 Conic −0.26 7.72 0.55 Cornea; "
                   "2 Spherical 0 6.50 3.05 Aqueous; Stop Plane 0 Infinity 0 Aqueous; 4 Conic −3.1316 10.20 4.00 "
                   "Lens; 5 Conic −1.0 −6.00 16.3203 Vitreous; Image Spherical −12.00",
                   "Table 2. Refractive Indices for the Wavelengths Used in Computations: 458 nm 543 nm 589.3 nm "
                   "632.8 nm; Cornea 1.3828 1.3777 1.376 1.3747; Aqueous 1.3445 1.3391 1.3374 1.336; Lens 1.4292 "
                   "1.4222 1.42 1.4183; Vitreous 1.3428 1.3377 1.336 1.3347",
                   "This image surface is intersected by the optical axis at the paraxial focus for 543 nm",
                   "For λ = 543 nm, the focal length of this schematic eye is 22.03 nm [sic: mm] in the image space "
                   "(the effective focal length in air is 16.47 mm), and the refractive power is 60.7 diopters (D). "
                   "The entrance pupil position is 3.04 mm from the first surface, and the exit pupil position is "
                   "−3.92 mm from the back surface of the eye lens.",
                   "The eye model proposed and studied here is an extension of that by Navarro et al.,14"],
        "table2": {458.0: (1.3828, 1.3445, 1.4292, 1.3428), 543.0: (1.3777, 1.3391, 1.4222, 1.3377),
                   589.3: (1.376, 1.3374, 1.42, 1.336), 632.8: (1.3747, 1.336, 1.4183, 1.3347)},
        "also": "Lian et al. (2019), Table 1; the ZOSPy example «Creating the Escudero-Sanz eye model with ZOSPy» "
                "(the same Table 2; sha256 b72f51dd9f371e30)",
    },
    "navarro_1985": {
        "citation": "R. Navarro, J. Santamaría & J. Bescós, «Accommodation-dependent model of the human eye with "
                    "aspherics», J. Opt. Soc. Am. A 2, 1273 (1985); read in the archived copy of digital.csic.es "
                    "10261/29930",
        "url": "https://web.archive.org/web/20220710000510id_/https://digital.csic.es/bitstream/10261/29930/1/"
               "B8EE4D10-F90A-2C11-10FDA691E8D65C1E_59187.pdf",
        "sha256_prefix": "e8ad85d6b8efe75d",
        "quotes": ["n(λ) = a1(λ)n** + a2(λ)nF + a3(λ)nc + a4(λ)n*, (2) where n** = n(0.365 µm), nF = n(0.4861 µm), "
                   "nc = (0.6563 µm), n* = n(1.014 µm)",
                   "a1(λ) = 0.66147196 − 0.040352796λ² − 0.2804679/(λ² − λ0²) + 0.03385979/(λ² − λ0²)² [misprint: "
                   "0.40352796]; a2(λ) = −4.20146383 + 2.73508956λ² + 1.50543784/(λ² − λ0²) − 0.11593235/(λ² − "
                   "λ0²)²; a3(λ) = 6.29834237 − 4.69409935λ² − 1.5750865/(λ² − λ0²) + 0.10293038/(λ² − λ0²)²; "
                   "a4(λ) = 1.75835059 [misprint: −1.75835059] + 2.36253794λ² + 0.35011657/(λ² − λ0²) − "
                   "0.02085782/(λ² − λ0²)², where λ0² = 0.028 µm²",
                   "Table 2. Refractive Indices of the Schematic Eye: Cornea 1.3975 1.3807 1.37405 1.3668; Aqueous "
                   "1.3593 1.3422 1.3354 1.3278; Lens 1.4492 1.42625 1.4175 1.4097; Vitreous 1.3565 1.3407 1.3341 "
                   "1.3273",
                   "Table 4. Accommodation Dependence of the Lens Parameters on Accommodation A (in diopters): "
                   "R3(A) = 10.2 − 1.75·ln(A + 1); R4(A) = −6 + 0.2294·ln(A + 1); D2(A) = 3.05 − 0.05·ln(A + 1); "
                   "D3(A) = 4 + 0.1·ln(A + 1); n3(A) = 1.42 + 9 × 10⁻⁵·(10·A + A²)",
                   "Table 5: Q3(A) = −3.1316 − 0.34·ln(A + 1); Q4(A) = −1 − 0.125·ln(A + 1); Refractive Indices of "
                   "the Lens: 3 D 1.4511 1.4298 1.421 1.4134; 5 D 1.4533 1.43313 1.42423 1.4162",
                   "The aqueous thickness is decreased by half of the increase of the lens thickness.",
                   "The effective refractive indices have been computed in order to keep the chromatic aberration for "
                   "each accommodation state (in longitudinal units) equal to that of the unaccommodated eye."],
        "table2": {"cornea": (1.3975, 1.3807, 1.37405, 1.3668), "aqueous": (1.3593, 1.3422, 1.3354, 1.3278),
                   "lens": (1.4492, 1.42625, 1.4175, 1.4097), "vitreous": (1.3565, 1.3407, 1.3341, 1.3273)},
        "table5_lens": {3.0: (1.4511, 1.4298, 1.421, 1.4134), 5.0: (1.4533, 1.43313, 1.42423, 1.4162)},
        "misprints": "a1's λ² coefficient printed 0.040352796 and a4's constant printed +1.75835059: only 0.40352796 "
                     "and −1.75835059 give a_i(λ_j) = δ_ij and Σ a_i = 1 (tests); Table 1's corneal index printed "
                     "1.367 against 1.3760 from Table 2 at 587.6 nm",
    },
    "watson_yellott_2012": {
        "citation": "A. B. Watson & J. I. Yellott, «A unified formula for light-adapted pupil size», J. Vision 12(10):12 "
                    "(2012), CC BY 4.0; read in the eScholarship copy qt4fh0726w",
        "url": "https://escholarship.org/content/qt4fh0726w/qt4fh0726w.pdf",
        "sha256_prefix": "17c5dfc3a54a8e7d",
        "quotes": ["Studies generally report the size of the eye's entrance pupil, i.e., the virtual image of the "
                   "physical pupil as seen through the cornea. We follow that",
                   "DSD(L, a) = 7.75 − 5.75 ((La/846)^0.41 / ((La/846)^0.41 + 2)) (10) where a is the area in deg2",
                   "M(1) = 0.1, M(2) = 1 (17)", "F = LaM(e)",
                   "S(L, a, e) = 0.021323 − 0.0095623 DSD(LM(e), a) (18)",
                   "A(L, a, y, y0, e) = (y − y0)S(L, a, e), 20 ≤ y ≤ 83 (19)",
                   "DU(L, a, y, y0, e) = DSD(LM(e), a) + A(L, a, y, y0, e) (20)",
                   "The estimated value is y0 = 28.58.",
                   "Y(y) = 19.291 + 44.03 exp(−y/4.8441), 1 < y < 20 (24)",
                   "DU(L, a, y, y0, e) = DU(L, a, Y(y), y0, e), 1 < y ≤ 20. (25)",
                   "DU = (18.5172 + 0.122165 f − 0.105569 y + 0.000138645 f y) / (2 + 0.0630635 f), y ≥ 20 (27)",
                   "DU = (16.4674 + exp[−0.208269 y] × (−3.96868 + 0.00521209 f) + 0.124857 f) / (2 + 0.0630635 f), "
                   "y < 20. (28)",
                   "DMH(20) ≈ DU(0.174, 100π, 20, 30, 2) ≈ 7.33 . . . , (23)",
                   "The values range between about 1 and 0.6 mm, and are smallest at the largest luminances."],
        "notes": "eq. (21) rounds (18)'s coefficients to 0.02132 and 0.009562; eq. (23)'s 7.33 is reproduced with "
                 "y0 = 28.58 (7.333), not with the 30 it prints (7.397); eq. (28) is eq. (27) at the equivalent "
                 "age 19.4167 + 37.593 exp(-0.208269 y), not at eq. (24): up to 0.22 mm apart at 2 years",
    },
    "curcio_1990": {
        "citation": "C. A. Curcio, K. R. Sloan, R. E. Kalina & A. E. Hendrickson, «Human photoreceptor topography», "
                    "J. Comp. Neurol. 292, 497 (1990), the abstract (PubMed 2324310)",
        "url": "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi?db=pubmed&id=2324310&rettype=abstract"
               "&retmode=xml",
        "sha256_prefix": "43a5b88eff6c7e99",
        "quotes": ["Peak foveal cone density averages 199,000 cones/mm2 and is highly variable between individuals "
                   "(100,000-324,000 cones/mm2).",
                   "Cone density falls steeply with increasing eccentricity and is an order of magnitude lower 1 mm "
                   "away from the foveal center.",
                   "In the fovea, the average horizontal diameter of the rod-free zone is 0.350 mm (1.25 degrees)."],
    },
}


# --- media -------------------------------------------------------------------------------------------------------
def _check_lam(lam, lo, hi, what):
    if not (lo <= lam <= hi):
        raise coded(ValueError(T("the wavelength {lam} nm lies outside the range of the {what} ({lo}–{hi} nm)",
                                 what=what, lo=lo, hi=hi, lam=float(lam))), "eye.wavelength")


@dataclass(frozen=True, repr=False)
class CauchyMedium(R.Medium):
    """An ocular medium of index n_d at the d line (587.5618 nm) and Abbe number V_d, as n = a + b / lambda^2 with
    n_F - n_C = (n_d - 1) / V_d (lambda in nm, 380–780 nm)."""

    nd: float
    vd: float
    name: str = "cauchy"

    @property
    def b(self) -> float:
        return (self.nd - 1.0) / self.vd / (1.0 / LAM_F ** 2 - 1.0 / LAM_C ** 2)

    @property
    def a(self) -> float:
        return self.nd - self.b / LAM_D ** 2

    def n(self, lam_nm):
        _check_lam(lam_nm, 380.0, 780.0, T("Cauchy dispersion of the Arizona eye's media"))
        return self.a + self.b / lam_nm ** 2

    def dn(self, lam_nm):
        return -2.0 * self.b / lam_nm ** 3


#: the Herzberger coefficients of Navarro et al. (1985), eq. (2): rows a_1 … a_4, columns 1, lambda^2,
#: 1/(lambda^2 - lambda_0^2), 1/(lambda^2 - lambda_0^2)^2 (lambda in µm); two misprints corrected (module docstring)
HERZBERGER = np.array([[0.66147196, -0.40352796, -0.2804679, 0.03385979],
                       [-4.20146383, 2.73508956, 1.50543784, -0.11593235],
                       [6.29834237, -4.69409935, -1.5750865, 0.10293038],
                       [-1.75835059, 2.36253794, 0.35011657, -0.02085782]])
HERZBERGER_LAMBDA0_SQ = 0.028  # µm^2
HERZBERGER_REFS = (365.0, 486.1, 656.3, 1014.0)  # nm: n**, n_F, n_C, n*


def herzberger_coefficients(lam_nm) -> np.ndarray:
    """a_1 … a_4 of Navarro et al.'s Herzberger formula at lam (nm): shape (4,) or (4, N)."""
    l2 = (np.asarray(lam_nm, float) / 1000.0) ** 2
    L = 1.0 / (l2 - HERZBERGER_LAMBDA0_SQ)
    return HERZBERGER @ np.stack([np.ones_like(l2), l2, L, L * L])


@dataclass(frozen=True, repr=False)
class HerzbergerMedium(R.Medium):
    """An ocular medium by Navarro et al.'s (1985) Herzberger formula from its indices ``refs`` = (n**, n_F, n_C, n*)
    at 365, 486.1, 656.3 and 1014 nm, raised by ``shift`` at every wavelength (the accommodated lens)."""

    refs: tuple
    shift: float = 0.0
    name: str = "herzberger"

    def n(self, lam_nm):
        _check_lam(lam_nm, 365.0, 1014.0, T("Herzberger dispersion of the Navarro eye's media"))
        return float(herzberger_coefficients(lam_nm) @ np.asarray(self.refs, float)) + self.shift

    def dn(self, lam_nm):
        l = lam_nm / 1000.0
        l2 = l * l
        L = 1.0 / (l2 - HERZBERGER_LAMBDA0_SQ)
        # d/dlambda of (1, l^2, L, L^2) per µm, then per nm
        d = np.array([0.0, 2.0 * l, -2.0 * l * L * L, -4.0 * l * L ** 3]) / 1000.0
        return float((HERZBERGER @ d) @ np.asarray(self.refs, float))


@dataclass(frozen=True, repr=False)
class TableMedium(R.Medium):
    """An ocular medium known only at the wavelengths of a table {lam_nm: n} (the 1999 Navarro eye's Table 2), raised
    by ``shift``; other wavelengths refused (``eye.wavelength``)."""

    table: tuple  # ((lam, n), ...)
    shift: float = 0.0
    name: str = "table"

    def n(self, lam_nm):
        for lam, n in self.table:
            if abs(lam - lam_nm) < 1e-9:
                return n + self.shift
        raise coded(ValueError(T("this medium is tabulated only at {lams} nm, not at {lam} nm",
                                 lams=[t[0] for t in self.table], lam=float(lam_nm))), "eye.wavelength")


# --- the model eyes ----------------------------------------------------------------------------------------------
def _check_A(A):
    if not (math.isfinite(A) and 0.0 <= A <= A_MAX):
        raise coded(ValueError(T("the accommodation must lie in 0–{amax} D (the models' range), not {A} D",
                                 amax=A_MAX, A=float(A))), "eye.accommodation_range")


def _lens_reach(Rv: float, K: float) -> float:
    """How far from the axis a conic of vertex radius Rv and conic constant K exists (inf for K <= -1)."""
    return math.inf if 1.0 + K <= 0.0 else abs(Rv) / math.sqrt(1.0 + K)


@dataclass(frozen=True)
class ModelEye:
    """A model eye placed with its corneal vertex at ``z0`` (mm), looking along +z. ``surfaces``: the anterior and
    posterior cornea, the iris (a plane stop), the anterior and posterior lens and the retina (a spherical stop);
    ``media`` (cornea, aqueous, lens, vitreous); ``A`` the accommodation (D); ``pupil_mm`` the entrance pupil's
    diameter and ``iris_semi`` the iris's semi-diameter (mm); ``lam_ref`` the wavelength at which the entrance pupil
    was set; ``extra_length`` the vitreous lengthened (mm). Build with ``ArizonaEye`` or ``NavarroEye``."""

    model: str
    A: float
    pupil_mm: float
    iris_semi: float
    z0: float
    extra_length: float
    lam_ref: float
    surfaces: tuple
    media: dict = field(repr=False)

    IRIS = 2  # the iris's index in ``surfaces``

    @property
    def system(self) -> R.System:
        return R.System(self.surfaces)

    def with_front(self, front=()) -> R.System:
        """The eye behind ``front`` elements (``Lens``/``Surface``, in air, before the cornea)."""
        return R.System(list(front) + list(self.surfaces))

    @property
    def z_retina(self) -> float:
        return self.surfaces[-1].z

    @property
    def R_retina(self) -> float:
        return self.surfaces[-1].R

    @property
    def z_iris(self) -> float:
        return self.surfaces[self.IRIS].z

    # paraxial optics
    def power(self, lam: float) -> float:
        """The eye's power (D) at lam (nm): n'/f' of the whole eye."""
        return 1000.0 * RO.cardinal_points(self.system, lam)["P"]

    def cardinal_points(self, lam: float) -> dict:
        return RO.cardinal_points(self.system, lam)

    def focus_error(self, lam: float, z_obj: float = -math.inf, front=()) -> float:
        """The paraxial image of the object plane z_obj (mm; -inf: infinity) through ``front`` and the eye, minus the
        retina's vertex (mm; > 0: the image lies behind the retina)."""
        return RO.image(self.with_front(front), lam, z_obj)["z"] - self.z_retina

    def focused_vergence(self, lam: float) -> float:
        """The vergence (D) at the corneal vertex of the light from the object point the eye focuses on its retina
        (paraxial): -1000/s for a real object s mm before the cornea (negative), 0 for infinity, positive for
        converging light (a hyperopic eye relaxed). The far point's vergence of the relaxed eye is its refraction."""
        M = RO.paraxial_matrix(self.system, lam)  # first vertex -> retina vertex
        A_, B_ = M[0, 0], M[0, 1]
        # object s before the cornea: B_total = A s + B = 0
        return 1000.0 * A_ / B_ if B_ != 0 else math.inf

    def entrance_pupil(self, lam: float | None = None) -> dict:
        """The paraxial image of the iris through the cornea: dict(z (mm), distance from the corneal vertex, m (iris
        height / entrance pupil height), diameter (mm))."""
        lam = self.lam_ref if lam is None else lam
        sub = R.System(self.surfaces[:3])
        M = RO.paraxial_matrix(sub, lam)
        s = -M[0, 1] / M[0, 0]  # the entrance pupil s before the corneal vertex (negative: behind it)
        m = M[0, 0]
        return dict(z=self.z0 - s, distance=-s, m=m, diameter=2.0 * self.iris_semi / m)

    def exit_pupil(self, lam: float | None = None) -> dict:
        """The paraxial image of the iris through the lens: dict(z (mm), from_lens (from the lens's posterior vertex,
        mm; negative: before it), m, diameter (mm))."""
        lam = self.lam_ref if lam is None else lam
        sub = R.System(self.surfaces[2:5], medium_in=self.media["aqueous"])
        im = RO.image(sub, lam, self.z_iris)
        return dict(z=im["z"], from_lens=im["z"] - self.surfaces[4].z, m=im["m"],
                    diameter=2.0 * self.iris_semi * abs(im["m"]))

    def far_point(self, lam: float = LAM_D) -> dict:
        """The relaxed eye's far point at lam: dict(vergence (D at the cornea; the ocular refraction: < 0 myopic),
        distance (mm before the cornea; inf; negative: a virtual far point behind the eye))."""
        V = self.focused_vergence(lam)
        return dict(vergence=V, distance=math.inf if V == 0 else -1000.0 / V)

    def chromatic_difference(self, lam1: float, lam2: float) -> float:
        """The chromatic difference of refraction (D): the vergence focused on the retina at lam2 minus that at lam1
        (positive for lam1 < lam2: the eye is more myopic for shorter waves). Not the difference of the eye's power,
        which also counts the vitreous's own dispersion."""
        return self.focused_vergence(lam2) - self.focused_vergence(lam1)


def _iris_semi(cornea, cornea_post, z_iris, aqueous, pupil_mm, pupil, lam_ref):
    if not (math.isfinite(pupil_mm) and PUPIL_RANGE[0] <= pupil_mm <= PUPIL_RANGE[1]):
        raise coded(ValueError(T("the pupil's diameter must lie in {lo}–{hi} mm, not {d} mm", lo=PUPIL_RANGE[0],
                                 hi=PUPIL_RANGE[1], d=float(pupil_mm))), "eye.pupil_size")
    if pupil == "iris":
        return 0.5 * pupil_mm
    if pupil != "entrance":
        raise ValueError("pupil is 'entrance' or 'iris'")
    sub = R.System([cornea, cornea_post, R.Surface(z_iris, math.inf, 1.0, stop=True)])
    M = RO.paraxial_matrix(sub, lam_ref)
    return 0.5 * pupil_mm * M[0, 0]


def _build(model, A, pupil_mm, pupil, z0, extra_length, lam_ref, geo, media):
    """geo: dict(R1, K1, t1, R2, K2, t_aq, R3, K3, t_lens, R4, K4, t_vit, R_ret)."""
    cornea, aq, lens, vit = media["cornea"], media["aqueous"], media["lens"], media["vitreous"]
    if not (math.isfinite(extra_length) and -3.0 <= extra_length <= 5.0):
        raise ValueError(T("the vitreous may be lengthened by −3 to 5 mm, not {dl} mm", dl=float(extra_length)))
    z1 = z0
    z2 = z1 + geo["t1"]
    z_iris = z2 + geo["t_aq"]
    z4 = z_iris + geo["t_lens"]
    z_ret = z4 + geo["t_vit"] + extra_length
    s1 = R.Surface(z1, geo["R1"], CORNEA_SEMI, cornea, K=geo["K1"], name="cornea")
    s2 = R.Surface(z2, geo["R2"], CORNEA_POST_SEMI, aq, K=geo["K2"], name="cornea_posterior")
    semi = _iris_semi(s1, s2, z_iris, aq, pupil_mm, pupil, lam_ref)
    reach = _lens_reach(geo["R3"], geo["K3"])
    lens_semi = min(LENS_SEMI, 0.995 * reach)
    if not semi < lens_semi:
        raise coded(ValueError(T("an iris of semi-diameter {a:.3g} mm reaches beyond the lens's anterior surface "
                                 "({r:.3g} mm at A = {A} D): a smaller pupil is needed", a=semi, r=lens_semi,
                                 A=float(A))), "eye.pupil_size")
    iris = R.Surface(z_iris, math.inf, semi, stop=True, name="iris")
    s3 = R.Surface(z_iris, geo["R3"], lens_semi, lens, K=geo["K3"], name="lens")
    s4 = R.Surface(z4, geo["R4"], lens_semi, vit, K=geo["K4"], name="lens_posterior")
    ret = R.Surface(z_ret, geo["R_ret"], RETINA_SEMI, stop=True, name="retina")
    return ModelEye(model=model, A=float(A), pupil_mm=float(pupil_mm), iris_semi=float(semi), z0=float(z0),
                    extra_length=float(extra_length), lam_ref=float(lam_ref), surfaces=(s1, s2, iris, s3, s4, ret),
                    media=dict(media))


def arizona_media(A: float = 0.0) -> dict:
    """The Arizona eye's media at the accommodation A (D)."""
    return {"cornea": CauchyMedium(1.377, 57.1, name="cornea"), "aqueous": CauchyMedium(1.337, 61.3, name="aqueous"),
            "lens": CauchyMedium(1.42 + 0.00256 * A - 0.00022 * A * A, 51.9, name="lens"),
            "vitreous": CauchyMedium(1.336, 61.1, name="vitreous")}


def arizona_geometry(A: float = 0.0) -> dict:
    """The Arizona eye's radii, conic constants and thicknesses (mm) at the accommodation A (D)."""
    return dict(R1=7.8, K1=-0.25, t1=0.55, R2=6.5, K2=-0.25, t_aq=2.97 - 0.04 * A,
                R3=12.0 - 0.4 * A, K3=-7.518749 + 1.285720 * A, t_lens=3.767 + 0.04 * A,
                R4=-5.224557 + 0.2 * A, K4=-1.353971 - 0.431762 * A, t_vit=16.713, R_ret=-13.4)


def ArizonaEye(A: float = 0.0, pupil_mm: float = 4.0, *, pupil: str = "entrance", z0: float = 0.0,
               extra_length: float = 0.0, lam_ref: float = LAM_D) -> ModelEye:
    """The Arizona eye (Schwiegerling 2004) at the accommodation A (0–10 D), with an entrance pupil (or, with
    ``pupil="iris"``, an iris) of diameter ``pupil_mm`` (1–8 mm), its corneal vertex at z0, the vitreous lengthened by
    ``extra_length`` (mm)."""
    _check_A(A)
    return _build("arizona", A, pupil_mm, pupil, z0, extra_length, lam_ref, arizona_geometry(A), arizona_media(A))


def navarro_lens_shift(A: float) -> float:
    """The 1985 lens index's rise with accommodation, 9e-5 (10 A + A^2)."""
    return 9e-5 * (10.0 * A + A * A)


def navarro_media(A: float = 0.0, media: str = "herzberger") -> dict:
    """The Navarro eye's media at the accommodation A: the 1985 Herzberger formula (default) or the 1999 table."""
    names = ("cornea", "aqueous", "lens", "vitreous")
    shift = {"lens": navarro_lens_shift(A)}
    if media == "herzberger":
        t2 = SOURCES["navarro_1985"]["table2"]
        return {k: HerzbergerMedium(tuple(t2[k]), shift.get(k, 0.0), name=k) for k in names}
    if media == "table":
        t2 = SOURCES["navarro"]["table2"]
        return {k: TableMedium(tuple((lam, t2[lam][i]) for lam in sorted(t2)), shift.get(k, 0.0), name=k)
                for i, k in enumerate(names)}
    raise ValueError("media is 'herzberger' or 'table'")


def navarro_geometry(A: float = 0.0) -> dict:
    """The Navarro eye's radii, conic constants and thicknesses (mm) at the accommodation A (D): the 1999 eye with the
    1985 paper's Tables 4–5; the axial length kept."""
    g = math.log(A + 1.0)
    return dict(R1=7.72, K1=-0.26, t1=0.55, R2=6.50, K2=0.0, t_aq=3.05 - 0.05 * g,
                R3=10.2 - 1.75 * g, K3=-3.1316 - 0.34 * g, t_lens=4.0 + 0.1 * g,
                R4=-6.0 + 0.2294 * g, K4=-1.0 - 0.125 * g, t_vit=16.3203 - 0.05 * g, R_ret=-12.0)


def NavarroEye(A: float = 0.0, pupil_mm: float = 4.0, *, pupil: str = "entrance", z0: float = 0.0,
               extra_length: float = 0.0, media: str = "herzberger", lam_ref: float = 543.0) -> ModelEye:
    """The Navarro eye (Escudero-Sanz & Navarro 1999; accommodation by Navarro et al. 1985) at the accommodation A
    (0–10 D); arguments as ``ArizonaEye``; ``media`` "herzberger" (any wavelength 365–1014 nm) or "table" (the 1999
    Table 2 at 458, 543, 589.3, 632.8 nm only)."""
    _check_A(A)
    return _build("navarro", A, pupil_mm, pupil, z0, extra_length, lam_ref, navarro_geometry(A),
                  navarro_media(A, media))


def make_eye(model: str, A: float = 0.0, pupil_mm: float = 4.0, **kw) -> ModelEye:
    """``ArizonaEye`` or ``NavarroEye`` by name ("arizona", "navarro")."""
    if model == "arizona":
        return ArizonaEye(A, pupil_mm, **kw)
    if model == "navarro":
        return NavarroEye(A, pupil_mm, **kw)
    raise ValueError(f"unknown model eye {model!r}")


# --- rays through the eye ----------------------------------------------------------------------------------------
def pupil_grid(n: int = 15) -> np.ndarray:
    """Cell centres of an n x n square grid inside the unit disc (x, y): equal areas, for a pupil's rays."""
    u = (np.arange(n) + 0.5) / n * 2.0 - 1.0
    X, Y = np.meshgrid(u, u)
    keep = X * X + Y * Y <= 1.0
    return np.stack([X[keep], Y[keep]], axis=1)


def retinal_spots(eye: ModelEye, lam: float, obj_points, *, front=(), n_grid: int = 15) -> list:
    """The exact rays from each object point (N, 3; mm, in air before ``front`` and the eye) through an equal-area grid
    over the iris, to the retina: per point dict(x, y (transverse, mm), w (power weights), centroid (x, y), rms (the
    power-weighted RMS radius about the centroid, mm), n (live rays))."""
    sys_ = eye.with_front(front)
    k_iris = len(sys_.surfaces) - len(eye.surfaces) + ModelEye.IRIS
    P = np.atleast_2d(np.asarray(obj_points, float))
    g = pupil_grid(n_grid) * eye.iris_semi * (1.0 - 1e-9)
    starts = np.repeat(P, len(g), axis=0)
    targets = np.tile(g, (len(P), 1))
    a = R.aim(sys_, lam, starts, targets, k_iris)
    r = R.trace(sys_, lam, a["P"], a["D"], polarization="sp")
    out = []
    for i in range(len(P)):
        sl = slice(i * len(g), (i + 1) * len(g))
        ok = r.alive[sl] & a["ok"][sl]
        x, y, w = r.P[sl, 0][ok], r.P[sl, 1][ok], r.w[sl][ok]
        if w.sum() <= 0:
            out.append(dict(x=x, y=y, w=w, centroid=(math.nan, math.nan), rms=math.inf, n=0))
            continue
        cx, cy = np.average(x, weights=w), np.average(y, weights=w)
        rms = math.sqrt(float(np.average((x - cx) ** 2 + (y - cy) ** 2, weights=w)))
        out.append(dict(x=x, y=y, w=w, centroid=(float(cx), float(cy)), rms=rms, n=int(ok.sum())))
    return out


def _blur(factory, A, lam, obj_points, front, n_grid):
    eye = factory(A)
    sp = retinal_spots(eye, lam, obj_points, front=front, n_grid=n_grid)
    if all(s["n"] == 0 for s in sp):
        return math.inf
    return math.sqrt(sum(s["rms"] ** 2 for s in sp if s["n"]) / sum(1 for s in sp if s["n"]))


def accommodation_limit(factory, A_max: float = A_MAX, step: float = 0.25, tol: float = 1e-6) -> float:
    """The largest accommodation in [0, A_max] up to which ``factory(A)`` builds the eye: A_max, or, where the model
    refuses a wide iris at a strong accommodation (``eye.pupil_size``: the iris beyond the lens's anterior surface),
    the last A of the range from 0 on that builds (the first refused A on a scan by ``step`` D, refined by bisection
    to ``tol`` D). Refused as the model refuses it when the eye cannot be built even at A = 0."""
    _check_A(A_max)
    factory(0.0)

    def builds(A):
        try:
            factory(A)
        except ValueError as e:
            if code_of(e) != "eye.pupil_size":
                raise
            return False
        return True

    lo = 0.0
    for A in np.unique(np.append(np.arange(step, A_max, step), A_max)):
        if not builds(float(A)):
            hi = float(A)
            while hi - lo > tol:
                mid = 0.5 * (lo + hi)
                if builds(mid):
                    lo = mid
                else:
                    hi = mid
            return lo
        lo = float(A)
    return float(A_max)


def accommodate(factory, obj_points, *, front=(), lam: float = 555.0, A_max: float = A_MAX, step: float = 0.25,
                tol: float = 1e-3, n_grid: int = 15) -> dict:
    """The accommodation A in [0, A_max] that makes the retinal image of ``obj_points`` sharpest: the smallest RMS
    (over the points) of the exact rays' power-weighted RMS radius on the retina, through ``front`` (a scan by
    ``step`` D, then a golden-section search to ``tol`` D). ``factory(A)`` builds the eye (e.g.
    ``lambda A: ArizonaEye(A, 4.0, z0=...)``). The search stays within ``accommodation_limit``: an eye that the
    model cannot build is never an answer. Returns dict(A, rms (mm), at_bound (the best A is 0 or the range's top:
    the object lies beyond the eye's range), A_limit (the range's top: A_max, or less where the pupil limits the
    model), scan (A values and RMS))."""
    _check_A(A_max)
    A_max = accommodation_limit(factory, A_max)
    As = np.unique(np.append(np.arange(0.0, A_max, step), A_max))
    rms = np.array([_blur(factory, float(A), lam, obj_points, front, n_grid) for A in As])
    if not np.isfinite(rms).any():
        raise coded(ValueError(T("no ray of the object points reaches the retina")), "rays.no_light")
    i = int(np.nanargmin(rms))
    lo, hi = As[max(i - 1, 0)], As[min(i + 1, len(As) - 1)]
    g = (math.sqrt(5.0) - 1.0) / 2.0
    a, b = lo, hi
    c, d = b - g * (b - a), a + g * (b - a)
    fc, fd = (_blur(factory, c, lam, obj_points, front, n_grid), _blur(factory, d, lam, obj_points, front, n_grid))
    while b - a > tol:
        if fc <= fd:
            b, d, fd = d, c, fc
            c = b - g * (b - a)
            fc = _blur(factory, c, lam, obj_points, front, n_grid)
        else:
            a, c, fc = c, d, fd
            d = a + g * (b - a)
            fd = _blur(factory, d, lam, obj_points, front, n_grid)
    A_best, f_best = (c, fc) if fc <= fd else (d, fd)
    if rms[i] < f_best:
        A_best, f_best = float(As[i]), float(rms[i])
    return dict(A=float(A_best), rms=float(f_best), at_bound=bool(A_best <= tol or A_best >= A_max - tol),
                A_limit=float(A_max), scan=(As, rms))


def paraxial_accommodation(factory, z_obj: float, *, front=(), lam: float = 555.0, A_max: float = A_MAX,
                           tol: float = 1e-10) -> dict:
    """The accommodation whose paraxial image of the object plane z_obj lies on the retina (bisection; the focus
    error falls monotonically with A), within ``accommodation_limit``. Returns dict(A, error (mm, the focus error at
    A), in_range (a root in [0, A_limit]), A_limit)."""
    _check_A(A_max)
    A_max = accommodation_limit(factory, A_max)
    f = lambda A: factory(A).focus_error(lam, z_obj, front)  # noqa: E731
    e0, e1 = f(0.0), f(A_max)
    if e0 <= 0.0:
        return dict(A=0.0, error=e0, in_range=e0 == 0.0, A_limit=A_max)
    if e1 >= 0.0:
        return dict(A=A_max, error=e1, in_range=e1 == 0.0, A_limit=A_max)
    lo, hi = 0.0, A_max
    while hi - lo > tol:
        mid = 0.5 * (lo + hi)
        if f(mid) > 0.0:
            lo = mid
        else:
            hi = mid
    A = 0.5 * (lo + hi)
    return dict(A=A, error=f(A), in_range=True, A_limit=A_max)


# --- the retina and the visual field ------------------------------------------------------------------------------
def chief_ray_map(eye: ModelEye, lam: float = 555.0, theta_max_deg: float = 10.0, n: int = 41) -> dict:
    """The chief rays (through the iris's centre) arriving at the angles 0 … theta_max (deg) to the axis, traced to
    the retina: dict(theta_deg, rho (their retinal points' transverse distance from the axis, mm), z)."""
    th = np.radians(np.linspace(0.0, theta_max_deg, n))
    D = np.stack([np.zeros(n), np.sin(th), np.cos(th)], axis=1)
    P0 = np.zeros((n, 3))
    P0[:, 2] = eye.z0 - 5.0
    a = R.aim(eye.system, lam, P0, np.zeros((n, 2)), ModelEye.IRIS, D=D, vary="position")
    r = R.trace(eye.system, lam, a["P"], a["D"], polarization="sp")
    if not (r.alive.all() and a["ok"].all()):
        raise coded(ValueError(T("a chief ray up to {t} deg misses the retina", t=float(theta_max_deg))),
                    "rays.no_light")
    return dict(theta_deg=np.degrees(th), rho=np.hypot(r.P[:, 0], r.P[:, 1]), z=r.P[:, 2])


def mm_per_degree(eye: ModelEye, lam: float = 555.0) -> float:
    """The retinal scale at the axis (mm per degree of visual angle), paraxially: the chief ray from the entrance
    pupil's centre reaches the retina's vertex plane at B u (B of the matrix from the entrance pupil to the retina)."""
    ep = eye.entrance_pupil(lam)
    M = RO.paraxial_matrix(eye.system, lam, z_from=ep["z"])
    return float(M[0, 1]) * math.pi / 180.0


def retina_obliquity(eye: ModelEye, rho) -> np.ndarray:
    """dA_retina / dA_transverse = 1 / cos(alpha) at the transverse radius rho (mm): a density per transverse area
    divided by it is the density per area of the curved retina."""
    Rr = abs(eye.R_retina)
    rho = np.asarray(rho, float)
    return Rr / np.sqrt(Rr * Rr - rho * rho)


def _bilinear(img, x, y, xq, yq):
    """img[iy, ix] on the ascending axes x, y, read at (xq, yq) bilinearly; 0 outside."""
    fx = np.interp(xq, x, np.arange(len(x)), left=-1.0, right=-1.0)
    fy = np.interp(yq, y, np.arange(len(y)), left=-1.0, right=-1.0)
    out = np.zeros(np.shape(xq))
    ok = (fx >= 0) & (fy >= 0)
    ix = np.clip(np.floor(fx[ok]).astype(int), 0, len(x) - 2)
    iy = np.clip(np.floor(fy[ok]).astype(int), 0, len(y) - 2)
    tx, ty = fx[ok] - ix, fy[ok] - iy
    out[ok] = (img[iy, ix] * (1 - tx) * (1 - ty) + img[iy, ix + 1] * tx * (1 - ty) + img[iy + 1, ix] * (1 - tx) * ty
               + img[iy + 1, ix + 1] * tx * ty)
    return out


def retinal_point(eye: ModelEye, alpha_x_deg, alpha_y_deg, lam: float = 555.0, cmap: dict | None = None):
    """The retinal transverse point (x, y; mm) on which the visual direction (alpha_x, alpha_y) (deg; where the
    object appears: +y up) is imaged: inverted, at the chief-ray radius."""
    ax, ay = np.radians(np.asarray(alpha_x_deg, float)), np.radians(np.asarray(alpha_y_deg, float))
    # the direction towards the object (tan components), its angle to the axis and azimuth
    tx, ty = np.tan(ax), np.tan(ay)
    th = np.degrees(np.arctan(np.hypot(tx, ty)))
    if cmap is None:
        cmap = chief_ray_map(eye, lam, max(float(np.max(th)) * 1.02, 0.5))
    rho = np.interp(th, cmap["theta_deg"], cmap["rho"])
    phi = np.arctan2(ty, tx)
    return -rho * np.cos(phi), -rho * np.sin(phi)


def visual_direction(eye: ModelEye, x_mm, y_mm, lam: float = 555.0, cmap: dict | None = None):
    """The visual direction (alpha_x, alpha_y; deg, upright) of retinal transverse points (x, y; mm): the inverse of
    ``retinal_point``."""
    x, y = np.asarray(x_mm, float), np.asarray(y_mm, float)
    rho = np.hypot(x, y)
    if cmap is None:
        cmap = chief_ray_map(eye, lam, 10.0)
    if np.max(rho) > cmap["rho"][-1]:
        raise ValueError("a retinal point beyond the chief-ray map")
    th = np.radians(np.interp(rho, cmap["rho"], cmap["theta_deg"]))
    phi = np.arctan2(-y, -x)
    t = np.tan(th)
    return np.degrees(np.arctan(t * np.cos(phi))), np.degrees(np.arctan(t * np.sin(phi)))


def visual_field(eye: ModelEye, image, x_mm, y_mm, *, half_field_deg: float, n: int = 129, lam: float = 555.0) -> dict:
    """A retinal image (image[iy, ix] on the ascending transverse axes x_mm, y_mm) resampled into the visual field:
    an n x n grid of visual angles -half_field … +half_field (deg; the direction's components arctan of tan's), upright,
    read bilinearly at the chief-ray points. Returns dict(image, alpha_deg (the axis), mm_per_deg)."""
    al = np.linspace(-half_field_deg, half_field_deg, n)
    AX, AY = np.meshgrid(al, al)
    cmap = chief_ray_map(eye, lam, half_field_deg * math.sqrt(2.0) * 1.02)
    xr, yr = retinal_point(eye, AX, AY, lam, cmap)
    img = _bilinear(np.asarray(image, float), np.asarray(x_mm, float), np.asarray(y_mm, float), xr, yr)
    return dict(image=img, alpha_deg=al, mm_per_deg=mm_per_degree(eye, lam))


@dataclass(frozen=True)
class ConeMosaic:
    """A hexagonal lattice of foveal cones of ``density`` per mm^2 (default: Curcio et al.'s mean peak 199 000),
    rows along x."""

    density: float = CONE_PEAK_DENSITY

    def __post_init__(self):
        if not (math.isfinite(self.density) and self.density > 0):
            raise ValueError("a cone density > 0 per mm^2 is needed")

    @property
    def spacing(self) -> float:
        """The centre-to-centre distance of neighbouring cones (mm): density = 2 / (sqrt 3 s^2)."""
        return math.sqrt(2.0 / (math.sqrt(3.0) * self.density))

    @property
    def row_spacing(self) -> float:
        return self.spacing * math.sqrt(3.0) / 2.0

    @property
    def nyquist(self) -> float:
        """The Nyquist frequency across the rows (cycles/mm): 1 / (2 row spacing) = 1 / (sqrt 3 s)."""
        return 1.0 / (2.0 * self.row_spacing)

    def nyquist_cpd(self, mm_per_deg: float) -> float:
        """The Nyquist frequency in cycles per degree at a retinal scale (mm per degree)."""
        return self.nyquist * mm_per_deg

    @property
    def basis(self) -> np.ndarray:
        """The lattice vectors (rows: e1 = (s, 0), e2 = (s/2, sqrt3 s/2))."""
        s = self.spacing
        return np.array([[s, 0.0], [0.5 * s, math.sqrt(3.0) * 0.5 * s]])

    def lattice(self, radius_mm: float) -> np.ndarray:
        """The cones' centres (N, 2; mm) within radius_mm of the centre (a cone at the centre)."""
        s, h = self.spacing, self.row_spacing
        rows = int(math.ceil(radius_mm / h)) + 1
        pts = []
        for j in range(-rows, rows + 1):
            y = j * h
            off = 0.5 * s * (j % 2)
            k = int(math.ceil(radius_mm / s)) + 1
            x = np.arange(-k, k + 1) * s + off
            pts.append(np.stack([x, np.full_like(x, y)], axis=1))
        P = np.concatenate(pts)
        return P[np.hypot(P[:, 0], P[:, 1]) <= radius_mm]

    def sample(self, image, x_mm, y_mm, cones, sub: int = 4) -> np.ndarray:
        """The mean of image[iy, ix] (on the ascending axes x_mm, y_mm; or a function image(x, y), the axes then
        unused) over each cone's cell — the lattice's rhombus of area 1/density centred on the cone, by sub x sub
        midpoints — at the cones' centres ``cones`` (N, 2)."""
        e = self.basis
        u = (np.arange(sub) + 0.5) / sub - 0.5
        U, V = np.meshgrid(u, u)
        off = U.reshape(-1, 1) * e[0] + V.reshape(-1, 1) * e[1]  # (sub^2, 2)
        C = np.asarray(cones, float)
        qx = C[:, 0][:, None] + off[None, :, 0]
        qy = C[:, 1][:, None] + off[None, :, 1]
        if callable(image):
            vals = np.asarray(image(qx, qy), float)
        else:
            vals = _bilinear(np.asarray(image, float), np.asarray(x_mm, float), np.asarray(y_mm, float), qx, qy)
        return vals.mean(axis=1)


# --- glasses and myopia ------------------------------------------------------------------------------------------
def spectacle_power(ocular_D: float, vertex_mm: float = 12.0) -> float:
    """The thin spectacle lens (D) at ``vertex_mm`` before the cornea that corrects the ocular refraction ocular_D:
    its output vergence F_sp, carried over d, arrives as F_sp / (1 - d F_sp) = F_oc, so F_sp = F_oc / (1 + d F_oc)."""
    d = vertex_mm / 1000.0
    return ocular_D / (1.0 + d * ocular_D)


def spectacle_lens(power_D: float, z_back: float, *, t: float = 2.0, edge: float = 1.0,
                   glass: R.Medium | None = None, semi: float = 20.0, lam: float = LAM_D) -> R.Lens:
    """A plano spectacle lens of back-vertex power ``power_D`` at lam (flat front; the back surface's radius
    R_2 = (1 - n) / BVP, exact for a flat front at any thickness) with its back vertex at z_back, of clear
    semi-diameter ``semi``, in ``glass`` (default N-BK7). Its centre thickness is ``t``, or more for a plus lens whose
    edge would be thinner than ``edge`` at t: then t = edge - sag_2(semi), the edge exactly ``edge`` thick (a minus
    lens is thickest at its edge and keeps t). The lens is plano-concave for a minus power, plano-convex for a plus
    power (``Lens.name`` says which). Refused by ``rays.Lens``: |R_2| not above the semi-diameter."""
    glass = R.Material("schott_n_bk7") if glass is None else glass
    n = glass.n(lam)
    R2 = math.inf if power_D == 0 else (1.0 - n) / (power_D / 1000.0)
    if not (math.isfinite(t) and t > 0 and math.isfinite(edge) and edge > 0):
        raise ValueError("a spectacle lens needs a positive centre thickness and edge")
    if power_D > 0 and abs(R2) > semi:
        t = max(t, edge - float(R.sag(R.Surface(0.0, R2, semi, R.AIR), semi)))
    kind = "plano" if power_D == 0 else ("plano-convex" if power_D > 0 else "plano-concave")
    return R.Lens(z_back - t, math.inf, R2, t, semi, glass, name=f"spectacle {power_D:+.2f} D, {kind}")


def correcting_power(eye: ModelEye, vertex_mm: float = 12.0, *, lam: float = LAM_D, t: float = 2.0,
                     glass: R.Medium | None = None, tol: float = 1e-12) -> float:
    """The back-vertex power (D) of the plano ``spectacle_lens`` ``vertex_mm`` before the cornea that focuses an object
    at infinity on the relaxed retina (paraxial; secant iteration on the focus error)."""
    zb = eye.z0 - vertex_mm

    def err(P):
        return eye.focus_error(lam, -math.inf, [spectacle_lens(P, zb, t=t, glass=glass, lam=lam)])

    p0 = spectacle_power(eye.far_point(lam)["vergence"], vertex_mm)
    p1 = p0 + 0.01
    e0, e1 = err(p0), err(p1)
    for _ in range(60):
        if e1 == e0:
            break
        p2 = p1 - e1 * (p1 - p0) / (e1 - e0)
        p0, e0, p1 = p1, e1, p2
        e1 = err(p1)
        if abs(p1 - p0) < tol:
            break
    return p1


# --- the light-adapted pupil (Watson & Yellott 2012) --------------------------------------------------------------
WY_Y0 = 28.58


def field_area_deg2(diameter_deg: float) -> float:
    """The area (deg^2) of a circular adapting field of the given angular diameter: pi (d/2)^2."""
    return math.pi * (0.5 * diameter_deg) ** 2


def stanley_davies(F: float) -> float:
    """D_SD of the corneal flux density F = L a (cd m^-2 deg^2): 7.75 - 5.75 (F/846)^0.41 / ((F/846)^0.41 + 2) (mm)."""
    g = (F / 846.0) ** 0.41
    return 7.75 - 5.75 * g / (g + 2.0)


def pupil_diameter(luminance: float, field_deg2: float, age: float = 30.0, eyes: int = 2) -> float:
    """Watson & Yellott's unified formula: the mean entrance pupil diameter (mm) of an observer of ``age`` years
    (1–83) adapted to a field of ``luminance`` (cd/m^2) and area ``field_deg2`` (deg^2) with one or two ``eyes``."""
    if eyes not in (1, 2) or not (math.isfinite(age) and 1.0 <= age <= 83.0) or not (luminance > 0 and field_deg2 > 0):
        raise coded(ValueError(T("the pupil formula takes a luminance and a field area > 0, one or two eyes and an "
                                 "age of 1–83 years (L = {L}, a = {a}, eyes = {e}, age = {y})", L=float(luminance),
                                 a=float(field_deg2), e=int(eyes), y=float(age))), "eye.pupil_input")
    y = age if age >= 20.0 else 19.291 + 44.03 * math.exp(-age / 4.8441)  # eqs. (24), (25)
    D = stanley_davies(luminance * field_deg2 * (0.1 if eyes == 1 else 1.0))
    return D + (y - WY_Y0) * (0.021323 - 0.0095623 * D)
