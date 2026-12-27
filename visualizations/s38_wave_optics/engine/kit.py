# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""S38's kit: the lasers, LD Didactic's slit diaphragms and ruled grating, the model gratings of 100, 300 and 600 lines
per millimetre, the lamp, the polariser sheets, the glass plate and the soap film (AB4 design
``lfphys/sources/explore_AB4_2026-12-19_design.md`` §3.4 with its notes after the implementation, step W38).

Orchestration only (``RULES.md`` §1): this module names the parts and their numbers; ``optics.py`` computes with the
engine.

**Printed data** (each read from the maker's text; the texts are kept outside the repository):

* LD 471 830 «He-Ne laser, linearly polarised», instruction sheet (Leybold Didactic, read 2026-12-22): «Wavelength:
  632.8 nm», «Optical output power < 1 mW», «Beam diameter: 0.48 mm», «Beam divergence: 1.7 mrad», «Mode: TEM00»,
  «Minimum polarisation: 500 : 1». A TEM00 beam of 0.48 mm (1/e² diameter at its waist) spreads by 2λ/(πw₀) = 1.68
  mrad (full angle): the printed divergence is that of the printed diameter, so the beam is taken as that Gaussian
  beam, its waist at the exit window (an assumption: the sheet does not say where the waist is). Its line is neon's
  632.8165 nm in air (``core.data_optics.LASERS["he_ne"]``).
* LD 471 791 «Diode laser, 635 nm, 1 mW» (shop page, ``core.data_optics.LASERS["ld_471791"]``): «Wavelength: 635 nm»,
  «Beam diameter: 2 mm», «Beam divergence: 0.5 mrad», «Polarisation, linear: 100 : 1». A Gaussian beam of 2 mm would
  spread by 0.40 mrad: a diode's beam is not TEM00 (its printed divergence is 1.24 times that). The bench takes the
  Gaussian beam of the printed diameter, coherent across it, its waist at the exit (an idealisation, stated); LD prints
  no tolerance of the wavelength: 635 nm is nominal, and a unit lases a few nanometres from it (part 1 of Lab work lets
  the teacher set the unit's wavelength: 630, 635 or 640 nm, an assumption of ±5 nm).
* LD 469 85 «Diaphragm with 4 double slits of different slit spacing», «Photographically produced diaphragm in slide
  frame.», «Slit width b: 0.20 mm Slit spacing g: 0.25/ 0.50/ 0.75/ 1.00 mm No. of slits: 2».
* LD 469 86 «Diaphragm with 5 multiple slits with different slit numbers», «Slit width b: 0.20 mm Slit spacing g: 0.25
  mm No. of slits: 2, 3, 4, 5, 40».
* LD 469 98 «Diaphragm with ruled grating», «on a foil, in a slide frame», «Number of lines/ Grating constant: 80 cm -1
  / 125 µm».
* The polariser sheet: Knight Optical POL-HN38-R (``core.data_optics``, its k₁(λ), k₂(λ) from the printed curves).

**Assumptions** (no maker prints them; each is stated in the drawer and the README):

* the diaphragm 0.20 m from the laser's exit window; the slits longer than the beam is wide (LD prints no length: the
  beam is not cut along the slits); the photographic film opaque outside the slits and clear inside them (Kirchhoff's
  boundary values: the field in a slit is the incident beam's; b/λ ≥ 315);
* the gratings of 100, 300 and 600 lines/mm and the profile of LD 469 98 are model profiles (step E-GR,
  ``lfphys/sources/gratings_2026-12-22/s38_gratings.py``): aluminium lines 100 nm thick over half the period on N-BK7
  (an amplitude grating; LD 469 98 is drawn on a foil), a sinusoidal relief in N-BK7 of depth 720 nm and a lamellar
  relief of depth 614 nm (half the period; a half-wave step at 632.8 nm): N-BK7 stands in for a replica resin; the
  plate 1.0 mm thick, its back face parallel and bare; the light falls on the grooved face;
* a grating's screen 1.20 m wide; the lamp a tungsten filament taken as a black body at 2856 K (CIE illuminant A's
  temperature), its slit imaged on the screen 2 mm wide (a lens before the grating);
* the plate for Brewster's angle N-BK7, set once at Brewster's angle for 550 nm; the soap film water at 20 °C (IAPWS R9-97; the surfactant's layers of a few
  nanometres not modelled), in air on both sides;
* a fringe counts as seen when it reaches 1 % of the brightest point and stands out by as much from every brighter
  fringe: on each side, the darkest gap between it and the next brighter fringe (or the screen's edge) lies at least 1 %
  of the brightest point below it (SciPy's topographic prominence). An eye that does not see a difference below 1 % of
  the brightest point does not see a shallower dip either, so two humps with a shallower dip between them are one band
  (counted once, at the higher hump). The eye on a screen in a darkened room is an assumption: the drawer lists every
  maximum with its height and prominence, and the counts at 0.3 % and 3 % beside the 1 % (``SEEN_BAND``).
"""

from __future__ import annotations

import math

from lfphys.core import data_optics as DO

from lfphys.i18n import T

#: the lasers: wavelength (m, in air), the beam's 1/e² diameter at the waist (m), the printed full divergence (rad),
#: the printed polarisation ratio
LASERS = {
    "he_ne": {"lam": DO.LASERS["he_ne"]["lambda_nm"] * 1e-9, "beam": 0.48e-3, "div": 1.7e-3, "ratio": 500.0,
              "name": "LD 471 830"},
    "diode": {"lam": DO.LASERS["ld_471791"]["lambda_nm"] * 1e-9, "beam": DO.LASERS["ld_471791"]["beam_mm"] * 1e-3,
              "div": DO.LASERS["ld_471791"]["divergence_mrad"] * 1e-3,
              "ratio": DO.LASERS["ld_471791"]["polarisation_ratio"], "name": "LD 471 791"},
}
LASER_TEXT = {"he_ne": T("He-Ne laser LD 471 830, 632.8 nm"), "diode": T("diode laser LD 471 791, 635 nm")}
LASER_SHORT = {"he_ne": T("He-Ne"), "diode": T("diode")}
#: the diaphragm's distance from the laser's exit window (m), an assumption
Z_DIAPHRAGM = 0.20
#: the diode's wavelengths the teacher may set in Lab work's part 1 (nm): LD's nominal 635 nm and ±5 nm (an assumption)
DIODE_UNITS = (630.0, 635.0, 640.0)

#: LD's diaphragms: the slit width b, the spacing g (m) and the number of slits
SLIT_B = 0.20e-3
DIAPHRAGMS = {
    "d85_025": {"maker": "LD 469 85", "N": 2, "g": 0.25e-3}, "d85_050": {"maker": "LD 469 85", "N": 2, "g": 0.50e-3},
    "d85_075": {"maker": "LD 469 85", "N": 2, "g": 0.75e-3}, "d85_100": {"maker": "LD 469 85", "N": 2, "g": 1.00e-3},
    "d86_2": {"maker": "LD 469 86", "N": 2, "g": 0.25e-3}, "d86_3": {"maker": "LD 469 86", "N": 3, "g": 0.25e-3},
    "d86_4": {"maker": "LD 469 86", "N": 4, "g": 0.25e-3}, "d86_5": {"maker": "LD 469 86", "N": 5, "g": 0.25e-3},
    "d86_40": {"maker": "LD 469 86", "N": 40, "g": 0.25e-3},
}
DIAPHRAGM_IDS = tuple(DIAPHRAGMS)
DIAPHRAGM_TEXT = {k: (T("{m}: two slits {g:.2f} mm apart", m=v["maker"], g=round(1e3 * v["g"], 2)) if v["maker"].endswith("85")
                      else T("{m}: {n:d} slits 0.25 mm apart", m=v["maker"], n=v["N"])) for k, v in DIAPHRAGMS.items()}

#: the gratings: the period (µm) and which profiles exist
GRATINGS = {"ld_46998": {"d_um": 125.0, "profiles": ("lines",), "name": "LD 469 98"},
            "g100": {"d_um": 10.0, "profiles": ("lines", "sine", "steps"), "name": "100/mm"},
            "g300": {"d_um": 10.0 / 3.0, "profiles": ("lines", "sine", "steps"), "name": "300/mm"},
            "g600": {"d_um": 10.0 / 6.0, "profiles": ("lines", "sine", "steps"), "name": "600/mm"}}
GRATING_IDS = tuple(GRATINGS)
GRATING_TEXT = {"ld_46998": T("LD 469 98: 80 lines/cm"), "g100": T("100 lines/mm"), "g300": T("300 lines/mm"),
                "g600": T("600 lines/mm")}
PROFILE_TEXT = {"lines": T("aluminium lines (amplitude)"), "sine": T("sinusoidal relief (phase)"),
                "steps": T("lamellar relief (phase)")}
#: the model profiles (E-GR): aluminium 100 nm over half the period; the reliefs' depths (µm) set at 632.8 nm in N-BK7
AL_THICK_UM = 0.1
#: the aluminium lines' smallest window of orders (−M…M)
METAL_ORDERS = 80
SINE_PHI = 1.841          # the sinusoid's phase amplitude at 632.8 nm that maximises the scalar first order
LAMBDA_DESIGN_NM = 632.8
PLATE_MM = 1.0            # the grating's plate (the lateral offset of the orders inside it)
SCREEN_HALF_M = 0.60      # the grating's screen: 1.20 m wide
LAMP_T = 2856.0           # K
LAMP_SLIT_IMAGE_M = 2.0e-3
#: Lab work part 1: the grating's face stands this far behind the rider's index mark (m), an assumption (band 10–20 mm;
#: the bench scale's error of λ is proportional to it)
RIDER_OFFSET_M = 0.015

#: what the eye counts: a maximum that reaches this fraction of the brightest point and whose prominence (its rise above
#: the darkest gap between it and the next brighter fringe, on the side where that gap is less dark) reaches as much
#: (an assumption)
SEEN = 0.01
#: the band of that assumption shown beside it: a sharper eye (0.3 %) and a duller one (3 %)
SEEN_BAND = (0.003, 0.01, 0.03)

#: the polariser sheet and the plate
SHEET = "knight_hn38r"
PLATE_GLASS = "schott_n_bk7"
#: the plate stands at ONE angle for every light: Brewster's angle of N-BK7 at this wavelength (nm), the middle of the
#: visible (56.63°); the other colours' Brewster angles differ from it by up to 0.2°
BREWSTER_NM = 550.0
#: the plate's other angle (°)
PLATE_OTHER_DEG = 50.0
#: the soap film: thicknesses (nm) of the axis
FILM_D_NM = tuple(range(0, 1501, 5))
FILM_LAM_NM = tuple(range(380, 781, 5))
DAYLIGHT_T = 6504.0
