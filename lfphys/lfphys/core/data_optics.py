# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Measured optical data for the school optics benches (AB4-b step E-DATA, design
``lfphys/sources/explore_AB4_2026-12-19_design.md`` §3.1): SCHOTT colour filter glasses, a polariser sheet's
transmittances, a colour chart's spectral reflectances, the strong lines of line lamps and the school's diode lasers.
The record of the step (downloads with their sha256 prefixes, quotations, licences, every check):
``lfphys/sources/optics_data_2026-12-21.md``. The window and laboratory glasses of the same step (soda-lime and
BOROFLOAT 33) are optical materials, in ``lfphys.core.data`` and ``lfphys.core.optics.materials``.

Every number below is the source's own text (SCHOTT's decimal commas written as points); the tables were written by
script from the downloaded texts, the polariser's curves from the vector drawing of its data sheet. Wavelengths are in
nanometres at the interface: in air for the lamp lines (the Handbook says so); SCHOTT's filter sheets, Knight Optical's
polariser sheet and Liu et al.'s data do not say whether theirs are in air or in vacuum (the difference, about 0.15 nm
at 550 nm, lies far below the filters' edge tolerance of ±6 nm and the 1 nm and 10 nm steps of the tables).
Thicknesses in millimetres.

* **Filter glasses** (SCHOTT, «Optical Filter Glass Data Sheets», the copy read: version June 2026, sha256
  364ca8904400e334; the same URL serves re-stamped issues, e.g. «Version December 2026» of 2026-12-21, with these four
  sheets and their values unchanged; the sheets' status dates in ``FILTER_GLASSES``): the red longpass RG610, the yellow
  longpass GG495, the green bandpass VG9 and the blue bandpass BG25 (SCHOTT's BG12 is no longer in the collection). Each
  sheet prints the internal transmittance tau_i at its reference thickness d (VG9, BG25 1 mm; RG610, GG495 3 mm) every
  10 nm from 200 nm (here up to 1200 nm; «< 1,000E-05», and in RG610's and GG495's rows from 200 to 310 nm «< 1,0E-05»,
  where nothing passes), the reflection factor P_d, the refractive indices and the Sellmeier coefficients with their range,
  the guaranteed spectral values and the colour coordinates under D65 and A at 1, 2 and 3 mm. tau_i at another
  thickness by Bouguer-Lambert's law (SCHOTT, pocket catalogue, eq. 7: tau_i,d1 = tau_i,d2^(d1/d2)); the filter's
  transmittance with the reflection losses of its two faces tau = P tau_i (eq. 6, «in our catalogue and calculation tool»),
  P = 2n/(n^2 + 1) (eq. 2: incoherent light, normal incidence, multiple reflections, absorption neglected).
  Between the printed wavelengths ln tau_i is interpolated by the shape-preserving cubic of
  ``lfphys.core.optics.materials`` (PCHIP); next to a «<» node the value returned is the bound (the light there is
  below the sheet's detection limit: ``filter_below_limit``).
* **Polariser sheet** (Knight Optical, «Linear Sheet Polariser, HN38 replacement – Visible grade / 38% transmission,
  POL-HN38-R»): the single-film, parallel-pair and crossed-pair transmittances of unpolarised light, 400-760 nm every
  1 nm, digitised from the sheet's vector drawing (the curves' own vertices lie on whole nanometres); the principal
  transmittances k1 > k2 of the film from T_single = (k1 + k2)/2 and T_crossed = k1 k2; the parallel pair, T_parallel =
  (k1^2 + k2^2)/2, is their independent check (T_single^2 - (T_parallel + T_crossed)/2 within 1.1e-3 at every
  nanometre).
  Linear between the nanometres, as the drawing.
* **Colour chart** (Liu, Xiao, Pointer, Liu, Li, He, Xie: «Spectral reconstruction using iteratively reweighted-
  regulated model from two illumination camera responses», Zenodo, https://doi.org/10.5281/zenodo.5730472, licensed
  under CC BY 4.0, https://creativecommons.org/licenses/by/4.0/; third-party data, not under this file's licence:
  ``COLORCHECKER_SG_LIU`` and the repository's ``NOTICE``): X-Rite's
  ColorChecker SG measured with a Konica Minolta CM-2600d (SCI, d:8) from 400 to 700 nm every 10 nm; the 24 colours
  of the classic ColorChecker are the SG's rows 2-5, columns E-J (identified for this step against BabelColor's mean
  spectra of 30 classic charts, every colour nearest its own, RMS 0.001-0.044; those spectra are not reproduced here,
  their terms forbid it). PCHIP between the 10 nm nodes.
* **Lamp lines** (NIST, Handbook of Basic Atomic Spectroscopic Data, SRD 108, J. E. Sansonetti and W. C. Martin,
  «Strong Lines» of Hg, Na, He, H, retrieved 2026-12-22): only what the benches use, the wavelengths of the neutral
  atoms' lines from 350 to 800 nm in air («for those less than 50,000 cm-1 air wavelengths are given») of a coarse
  class «strong» or «medium» of this project's own, from the printed intensities, which «are not basic data and must
  be used with caution» (``LAMP_LINES``). NIST's Standard Reference Data may not be reproduced without NIST's
  permission, so the Handbook's intensities, codes and reference keys are not reproduced (the record §1). The
  wavelengths cross-checked against the Atomic Spectra Database (SRD 78) and against SCHOTT's spectral lines (TIE-29,
  Tab. 1).
* **Lasers**: LD Didactic's red diode lasers 471 791 and 471 792 («Wavelength: 635 nm») as the shop prints them, and
  the He-Ne line, neon's 632.8165 nm in air (the Handbook's 6328.1646 Å).
"""

from __future__ import annotations

from decimal import Decimal

import numpy as np

from lfphys.codes import coded
from lfphys.core.optics import materials as _M
from lfphys.i18n import T

ABOUT = {
    "layer": "core", "kind": "data",
    "title": T("Optical data of school benches: filter glasses, a polariser sheet, a colour chart, lamp lines, lasers"),
    "statement": T("SCHOTT's colour filter glasses RG610, GG495, VG9 and BG25 (internal transmittance at the reference "
                   "thickness, reflection factor, refractive index, guaranteed values and colour coordinates as the "
                   "data sheets print them; other thicknesses by Bouguer–Lambert's law); the principal "
                   "transmittances k₁, k₂ of an HN38-type polariser sheet (Knight Optical POL-HN38-R, digitised from "
                   "its data sheet's vector drawing); the spectral reflectances of the 24 colours of an X-Rite "
                   "ColorChecker (measured by Liu et al., CC BY 4.0); the wavelengths in air of the lines of "
                   "mercury, sodium, helium and hydrogen lamps from 350 to 800 nm (NIST) with a coarse class of "
                   "their strength; the wavelengths of LD Didactic's diode lasers and of the He-Ne laser."),
    "validity": T("each source's typical or reference values, not an individual part's: a filter melt's refractive "
                  "index varies by about ±0.01 and its edge by a few nanometres (SCHOTT), a sheet polariser's "
                  "curves are one sheet's, the chart's patches one chart's (printed charts of the same colour differ "
                  "by RMS up to 0.044 in reflectance), the lines' strengths depend on the lamp (NIST: «not basic "
                  "data»); between tabulated wavelengths within the stated interpolation"),
    "basis": [T("SCHOTT: Optical Filter Glass Data Sheets (version June 2026); Optical Filter Glass pocket "
                "catalogue (2024, German)"),
              T("Knight Optical: Linear Sheet Polariser, HN38 replacement, POL-HN38-R (data sheet)"),
              "Liu, Xiao, Pointer, Liu, Li, He, Xie, Zenodo 10.5281/zenodo.5730472 (2021), CC BY 4.0 "
              "(https://creativecommons.org/licenses/by/4.0/; an excerpt: 24 of 140 rows, values unchanged); "
              "He, Liu, Xiao et al., Sensors 21, 7911 (2021)",
              "J. E. Sansonetti and W. C. Martin, Handbook of Basic Atomic Spectroscopic Data, NIST SRD 108 "
              "(doi:10.18434/T4FW23); A. Kramida et al., NIST Atomic Spectra Database, SRD 78",
              T("LD Didactic: diode lasers 471 791 and 471 792 (shop pages, read 2026-12-22)")],
    "conflicts": [],
}

def _out_of_range(what, lam, lo, hi):
    a = np.asarray(lam, float)
    bad = ~(np.isfinite(a) & (a >= lo) & (a <= hi))
    if np.any(bad):
        raise coded(ValueError(T("{material}: λ = {lam} nm lies outside its data, {lo}–{hi} nm", material=what,
                                 lam=float(a[bad].flat[0]), lo=lo, hi=hi)), "material.out_of_range")
    return a


def _out(v):
    return float(v) if np.ndim(v) == 0 else v


# --- the sources' tables (written by script from the downloaded texts: lfphys/sources/optics_data_2026-12-21.md) -------
# SCHOTT's filter glass data sheets («Optical Filter Glass Data Sheets», version June 2026, media.schott.com content
# 914ce28285c148de9c3388aae9b343b5, sha256 364ca8904400e334...), page and status date of each sheet in FILTER_GLASSES:
# «Internal transmittance ti at reference thickness», lambda nm and tau_i as printed («<» kept), here to 1200 nm.
RG610_TAU = """
200 <1.0E-05
210 <1.0E-05
220 <1.0E-05
230 <1.0E-05
240 <1.0E-05
250 <1.0E-05
260 <1.0E-05
270 <1.0E-05
280 <1.0E-05
290 <1.0E-05
300 <1.0E-05
310 <1.0E-05
320 <1.000E-05
330 <1.000E-05
340 <1.000E-05
350 <1.000E-05
360 <1.000E-05
370 <1.000E-05
380 <1.000E-05
390 <1.000E-05
400 <1.000E-05
410 <1.000E-05
420 <1.000E-05
430 <1.000E-05
440 <1.000E-05
450 <1.000E-05
460 <1.000E-05
470 <1.000E-05
480 <1.000E-05
490 <1.000E-05
500 <1.000E-05
510 <1.000E-05
520 <1.000E-05
530 <1.000E-05
540 <1.000E-05
550 <1.000E-05
560 <1.000E-05
570 2.118E-05
580 1.470E-03
590 3.112E-02
600 2.019E-01
610 5.164E-01
620 7.703E-01
630 8.948E-01
640 9.454E-01
650 9.655E-01
660 9.746E-01
670 9.785E-01
680 9.806E-01
690 9.815E-01
700 9.817E-01
710 9.817E-01
720 9.812E-01
730 9.802E-01
740 9.791E-01
750 9.782E-01
760 9.771E-01
770 9.761E-01
780 9.748E-01
790 9.736E-01
800 9.724E-01
810 9.713E-01
820 9.702E-01
830 9.692E-01
840 9.684E-01
850 9.677E-01
860 9.671E-01
870 9.667E-01
880 9.663E-01
890 9.659E-01
900 9.656E-01
910 9.653E-01
920 9.649E-01
930 9.646E-01
940 9.643E-01
950 9.640E-01
960 9.638E-01
970 9.635E-01
980 9.633E-01
990 9.631E-01
1000 9.630E-01
1010 9.629E-01
1020 9.628E-01
1030 9.628E-01
1040 9.628E-01
1050 9.628E-01
1060 9.629E-01
1070 9.630E-01
1080 9.630E-01
1090 9.631E-01
1100 9.632E-01
1110 9.633E-01
1120 9.635E-01
1130 9.636E-01
1140 9.637E-01
1150 9.639E-01
1160 9.641E-01
1170 9.644E-01
1180 9.646E-01
1190 9.649E-01
1200 9.652E-01
"""

VG9_TAU = """
200 <1.000E-05
210 <1.000E-05
220 <1.000E-05
230 <1.000E-05
240 <1.000E-05
250 <1.000E-05
260 <1.000E-05
270 <1.000E-05
280 <1.000E-05
290 <1.000E-05
300 <1.000E-05
310 <1.000E-05
320 <1.000E-05
330 <1.000E-05
340 <1.000E-05
350 <1.000E-05
360 <1.000E-05
370 <1.000E-05
380 <1.000E-05
390 <1.000E-05
400 <1.000E-05
410 7.621E-04
420 5.715E-03
430 1.963E-02
440 5.343E-02
450 1.170E-01
460 2.160E-01
470 3.250E-01
480 4.290E-01
490 5.300E-01
500 6.130E-01
510 6.690E-01
520 6.980E-01
530 6.980E-01
540 6.690E-01
550 6.180E-01
560 5.520E-01
570 4.770E-01
580 4.010E-01
590 3.300E-01
600 2.650E-01
610 2.090E-01
620 1.640E-01
630 1.300E-01
640 1.070E-01
650 8.900E-02
660 7.500E-02
670 6.558E-02
680 5.811E-02
690 5.297E-02
700 4.985E-02
710 4.816E-02
720 4.695E-02
730 4.597E-02
740 4.533E-02
750 4.479E-02
760 4.422E-02
770 4.387E-02
780 4.354E-02
790 4.328E-02
800 4.315E-02
810 4.327E-02
820 4.381E-02
830 4.462E-02
840 4.547E-02
850 4.674E-02
860 4.781E-02
870 4.890E-02
880 5.036E-02
890 5.300E-02
900 5.608E-02
910 5.926E-02
920 6.255E-02
930 6.600E-02
940 6.967E-02
950 7.392E-02
960 7.900E-02
970 8.434E-02
980 8.972E-02
990 9.538E-02
1000 1.020E-01
1010 1.091E-01
1020 1.162E-01
1030 1.230E-01
1040 1.295E-01
1050 1.360E-01
1060 1.430E-01
1070 1.510E-01
1080 1.590E-01
1090 1.670E-01
1100 1.745E-01
1110 1.824E-01
1120 1.907E-01
1130 2.013E-01
1140 2.079E-01
1150 2.184E-01
1160 2.273E-01
1170 2.372E-01
1180 2.460E-01
1190 2.562E-01
1200 2.644E-01
"""

BG25_TAU = """
200 <1.000E-05
210 <1.000E-05
220 <1.000E-05
230 <1.000E-05
240 <1.000E-05
250 <1.000E-05
260 <1.000E-05
270 <1.000E-05
280 <1.000E-05
290 8.492E-05
300 1.400E-02
310 1.439E-01
320 4.080E-01
330 6.550E-01
340 8.050E-01
350 8.870E-01
360 9.280E-01
370 9.480E-01
380 9.600E-01
390 9.650E-01
400 9.590E-01
410 9.440E-01
420 9.260E-01
430 8.970E-01
440 8.610E-01
450 8.090E-01
460 7.400E-01
470 6.200E-01
480 4.570E-01
490 2.910E-01
500 1.830E-01
510 9.700E-02
520 4.500E-02
530 1.700E-02
540 1.000E-02
550 1.500E-02
560 2.499E-02
570 1.800E-02
580 5.153E-03
590 1.014E-03
600 9.099E-04
610 1.170E-03
620 1.212E-03
630 9.256E-04
640 6.433E-04
650 7.603E-04
660 1.998E-03
670 7.995E-03
680 3.800E-02
690 1.180E-01
700 2.190E-01
710 2.860E-01
720 3.140E-01
730 3.205E-01
740 3.190E-01
750 3.150E-01
760 3.109E-01
770 3.079E-01
780 3.057E-01
790 3.043E-01
800 3.037E-01
810 3.043E-01
820 3.060E-01
830 3.089E-01
840 3.122E-01
850 3.157E-01
860 3.200E-01
870 3.250E-01
880 3.320E-01
890 3.368E-01
900 3.438E-01
910 3.517E-01
920 3.598E-01
930 3.683E-01
940 3.764E-01
950 3.850E-01
960 3.932E-01
970 4.017E-01
980 4.106E-01
990 4.192E-01
1000 4.270E-01
1010 4.338E-01
1020 4.398E-01
1030 4.442E-01
1040 4.475E-01
1050 4.501E-01
1060 4.513E-01
1070 4.498E-01
1080 4.465E-01
1090 4.416E-01
1100 4.350E-01
1110 4.263E-01
1120 4.160E-01
1130 4.069E-01
1140 3.915E-01
1150 3.759E-01
1160 3.598E-01
1170 3.452E-01
1180 3.280E-01
1190 3.108E-01
1200 2.943E-01
"""

GG495_TAU = """
200 <1.0E-05
210 <1.0E-05
220 <1.0E-05
230 <1.0E-05
240 <1.0E-05
250 <1.0E-05
260 <1.0E-05
270 <1.0E-05
280 <1.0E-05
290 <1.0E-05
300 <1.0E-05
310 <1.0E-05
320 <1.000E-05
330 <1.000E-05
340 <1.000E-05
350 <1.000E-05
360 <1.000E-05
370 <1.000E-05
380 <1.000E-05
390 <1.000E-05
400 <1.000E-05
410 <1.000E-05
420 <1.000E-05
430 <1.000E-05
440 <1.000E-05
450 <1.000E-05
460 <1.000E-05
470 <1.000E-05
480 2.765E-03
490 2.183E-01
500 7.321E-01
510 9.185E-01
520 9.617E-01
530 9.755E-01
540 9.821E-01
550 9.858E-01
560 9.880E-01
570 9.889E-01
580 9.892E-01
590 9.891E-01
600 9.887E-01
610 9.881E-01
620 9.870E-01
630 9.859E-01
640 9.847E-01
650 9.835E-01
660 9.823E-01
670 9.810E-01
680 9.795E-01
690 9.779E-01
700 9.763E-01
710 9.746E-01
720 9.729E-01
730 9.712E-01
740 9.695E-01
750 9.677E-01
760 9.659E-01
770 9.641E-01
780 9.623E-01
790 9.604E-01
800 9.586E-01
810 9.569E-01
820 9.553E-01
830 9.537E-01
840 9.522E-01
850 9.507E-01
860 9.493E-01
870 9.481E-01
880 9.468E-01
890 9.456E-01
900 9.443E-01
910 9.432E-01
920 9.422E-01
930 9.413E-01
940 9.405E-01
950 9.398E-01
960 9.391E-01
970 9.386E-01
980 9.381E-01
990 9.376E-01
1000 9.371E-01
1010 9.367E-01
1020 9.364E-01
1030 9.361E-01
1040 9.359E-01
1050 9.357E-01
1060 9.356E-01
1070 9.354E-01
1080 9.353E-01
1090 9.352E-01
1100 9.352E-01
1110 9.352E-01
1120 9.352E-01
1130 9.353E-01
1140 9.355E-01
1150 9.356E-01
1160 9.357E-01
1170 9.359E-01
1180 9.360E-01
1190 9.362E-01
1200 9.364E-01
"""

FILTER_GLASSES = {
    "RG610": {"kind": "longpass", "status": "09.09.2021", "Pd": 0.920, "d_ref_mm": 3.0, "page": 123,
              "n_printed": (('d', 587.6, '1.51'), ('s', 852.0, '1.51'), ('t', 1014.0, '1.50')),
              "sellmeier_nm": (580.0, 2330.0), "B": (1.2549, 0.0002, 0.7981), "C": (0.009761, 0.28886, 98.991),
              "guaranteed": (),
              "edge_half": (610.0, 6.0), "edge_blocked": (1e-05, 530.0), "edge_passed": (0.94, 690.0),
              "colour_mm": (1.0, 2.0, 3.0),
              "colour": {"D65": {"x": ('0.629', '0.684', '0.693'), "y": ('0.330', '0.315', '0.307'), "Y": ('17.4', '11.9', '9.9'),
                                 "ld": ('611', '617', '621'), "Pe": ('0.886', '0.996', '1.000')},
                         "A": {"x": ('0.663', '0.690', '0.697'), "y": ('0.328', '0.310', '0.303'), "Y": ('26.5', '19.7', '16.8'),
                                 "ld": ('614', '619', '623'), "Pe": ('0.939', '0.998', '0.999')}},
              "tau": RG610_TAU},
    "VG9": {"kind": "bandpass", "status": "03.12.2020", "Pd": 0.911, "d_ref_mm": 1.0, "page": 57,
              "n_printed": (('F', 486.0, '1.558'), ('e', 546.0, '1.552'), ('d', 587.6, '1.549')),
              "sellmeier_nm": (440.0, 1550.0), "B": (0.3483, 1.0034, 34.8247), "C": (0.01326, 0.012265, 5797.735),
              "guaranteed": ((450.0, '≤', '0.21'), (514.0, '≥', '0.67'), (633.0, '≤', '0.15'), (725.0, '≤', '0.07'), (1060.0, '≤', '0.18')),
              "edge_half": None, "edge_blocked": None, "edge_passed": None,
              "colour_mm": (1.0, 2.0, 3.0),
              "colour": {"D65": {"x": ('0.284', '0.246', '0.220'), "y": ('0.493', '0.582', '0.637'), "Y": ('44.8', '25.2', '15.2'),
                                 "ld": ('541', '535', '532'), "Pe": ('0.392', '0.561', '0.660')},
                         "A": {"x": ('0.370', '0.306', '0.265'), "y": ('0.522', '0.596', '0.645'), "Y": ('39.7', '20.9', '12.1'),
                                 "ld": ('535', '529', '527'), "Pe": ('0.307', '0.468', '0.576')}},
              "tau": VG9_TAU},
    "BG25": {"kind": "bandpass", "status": "03.12.2020", "Pd": 0.920, "d_ref_mm": 1.0, "page": 11,
              "n_printed": (('F', 486.0, '1.518'), ('e', 546.0, '1.514'), ('d', 587.6, '1.512')),
              "sellmeier_nm": (400.0, 1550.0), "B": (0.8738, 0.3772, 1.1188), "C": (0.009601, 0.011147, 145.493),
              "guaranteed": ((334.0, '≤', '0.8'), (405.0, '≥', '0.93'), (488.0, '≤', '0.39'), (725.0, '≤', '0.36')),
              "edge_half": None, "edge_blocked": None, "edge_passed": None,
              "colour_mm": (1.0, 2.0, 3.0),
              "colour": {"D65": {"x": ('0.150', '0.153', '0.157'), "y": ('0.055', '0.027', '0.021'), "Y": ('5.0', '1.8', '1.1'),
                                 "ld": ('463', '455', '451'), "Pe": ('0.934', '0.985', '0.993')},
                         "A": {"x": ('0.155', '0.151', '0.155'), "y": ('0.093', '0.035', '0.024'), "Y": ('2.6', '0.7', '0.4'),
                                 "ld": ('470', '459', '454'), "Pe": ('0.903', '0.981', '0.992')}},
              "tau": BG25_TAU},
    "GG495": {"kind": "longpass", "status": "18.11.2020", "Pd": 0.917, "d_ref_mm": 3.0, "page": 111,
              "n_printed": (('d', 587.6, '1.52'), ('s', 852.0, '1.52'), ('t', 1014.0, '1.51')),
              "sellmeier_nm": (400.0, 2400.0), "B": (1.2863, 0.0012, 0.8815), "C": (0.009397, 0.15104, 106.389),
              "guaranteed": (),
              "edge_half": (495.0, 6.0), "edge_blocked": (1e-05, 430.0), "edge_passed": (0.92, 560.0),
              "colour_mm": (1.0, 2.0, 3.0),
              "colour": {"D65": {"x": ('0.422', '0.433', '0.438'), "y": ('0.514', '0.525', '0.527'), "Y": ('86.7', '85.1', '84.0'),
                                 "ld": ('570', '571', '571'), "Pe": ('0.824', '0.887', '0.904')},
                         "A": {"x": ('0.502', '0.507', '0.509'), "y": ('0.469', '0.472', '0.472'), "Y": ('89.5', '88.5', '87.7'),
                                 "ld": ('580', '581', '581'), "Pe": ('0.807', '0.862', '0.880')}},
              "tau": GG495_TAU},
}

# Knight Optical, «Linear Sheet Polariser ... POL-HN38-R» (knightoptical.com, PDF of 2012-11-21, sha256
# b7fb97b71fd35bce...): lambda nm, T_single, T_parallel («-» past the dashes' end, 758.3 nm), T_crossed, unpolarised
# light, fractions; digitised from the vector drawing (the curves' vertices at whole nanometres, the axes by the charts'
# ticks; the digitiser and its output beside the record).
KNIGHT_HN38R_T = """
400 0.1574 0.0497 6.800e-04
401 0.1744 0.0607 8.182e-04
402 0.1905 0.0726 9.515e-04
403 0.2060 0.0848 1.085e-03
404 0.2206 0.0973 1.221e-03
405 0.2344 0.1095 1.343e-03
406 0.2476 0.1223 1.456e-03
407 0.2591 0.1337 1.568e-03
408 0.2699 0.1448 1.659e-03
409 0.2793 0.1550 1.733e-03
410 0.2878 0.1651 1.812e-03
411 0.2956 0.1744 1.860e-03
412 0.3025 0.1824 1.899e-03
413 0.3086 0.1895 1.931e-03
414 0.3144 0.1967 1.960e-03
415 0.3193 0.2028 1.972e-03
416 0.3237 0.2091 1.988e-03
417 0.3283 0.2148 1.984e-03
418 0.3316 0.2200 1.991e-03
419 0.3352 0.2236 1.975e-03
420 0.3384 0.2282 1.971e-03
421 0.3410 0.2317 1.946e-03
422 0.3434 0.2352 1.925e-03
423 0.3457 0.2380 1.900e-03
424 0.3479 0.2414 1.874e-03
425 0.3501 0.2443 1.846e-03
426 0.3519 0.2468 1.813e-03
427 0.3540 0.2494 1.785e-03
428 0.3553 0.2517 1.750e-03
429 0.3567 0.2539 1.712e-03
430 0.3582 0.2562 1.684e-03
431 0.3594 0.2579 1.651e-03
432 0.3610 0.2596 1.611e-03
433 0.3625 0.2624 1.576e-03
434 0.3638 0.2644 1.545e-03
435 0.3650 0.2660 1.510e-03
436 0.3661 0.2678 1.475e-03
437 0.3672 0.2697 1.434e-03
438 0.3685 0.2719 1.402e-03
439 0.3698 0.2730 1.366e-03
440 0.3703 0.2742 1.332e-03
441 0.3713 0.2759 1.298e-03
442 0.3727 0.2775 1.261e-03
443 0.3736 0.2792 1.238e-03
444 0.3748 0.2808 1.199e-03
445 0.3757 0.2824 1.167e-03
446 0.3764 0.2837 1.134e-03
447 0.3775 0.2852 1.111e-03
448 0.3786 0.2866 1.079e-03
449 0.3794 0.2879 1.050e-03
450 0.3803 0.2888 1.024e-03
451 0.3814 0.2906 9.992e-04
452 0.3821 0.2923 9.734e-04
453 0.3830 0.2936 9.485e-04
454 0.3834 0.2948 9.190e-04
455 0.3847 0.2961 9.029e-04
456 0.3855 0.2976 8.800e-04
457 0.3864 0.2988 8.612e-04
458 0.3869 0.3000 8.345e-04
459 0.3877 0.3011 8.177e-04
460 0.3884 0.3022 7.964e-04
461 0.3891 0.3033 7.787e-04
462 0.3897 0.3045 7.566e-04
463 0.3902 0.3046 7.407e-04
464 0.3911 0.3058 7.238e-04
465 0.3917 0.3080 7.054e-04
466 0.3926 0.3088 6.894e-04
467 0.3935 0.3099 6.761e-04
468 0.3943 0.3111 6.598e-04
469 0.3948 0.3127 6.482e-04
470 0.3957 0.3127 6.337e-04
471 0.3963 0.3145 6.195e-04
472 0.3965 0.3151 6.053e-04
473 0.3974 0.3161 5.935e-04
474 0.3978 0.3168 5.811e-04
475 0.3981 0.3177 5.704e-04
476 0.3990 0.3185 5.605e-04
477 0.3994 0.3190 5.455e-04
478 0.3999 0.3204 5.418e-04
479 0.4005 0.3201 5.232e-04
480 0.4007 0.3212 5.152e-04
481 0.4009 0.3219 5.020e-04
482 0.4016 0.3228 4.940e-04
483 0.4016 0.3239 4.824e-04
484 0.4025 0.3234 4.718e-04
485 0.4027 0.3242 4.647e-04
486 0.4031 0.3251 4.549e-04
487 0.4033 0.3256 4.452e-04
488 0.4038 0.3264 4.355e-04
489 0.4036 0.3264 4.257e-04
490 0.4038 0.3269 4.140e-04
491 0.4044 0.3269 4.008e-04
492 0.4049 0.3278 3.901e-04
493 0.4051 0.3287 3.830e-04
494 0.4051 0.3286 3.697e-04
495 0.4055 0.3292 3.589e-04
496 0.4053 0.3292 3.483e-04
497 0.4055 0.3295 3.349e-04
498 0.4055 0.3294 3.224e-04
499 0.4058 0.3300 3.108e-04
500 0.4060 0.3296 3.010e-04
501 0.4058 0.3301 2.840e-04
502 0.4062 0.3305 2.743e-04
503 0.4057 0.3303 2.616e-04
504 0.4060 0.3303 2.483e-04
505 0.4062 0.3304 2.314e-04
506 0.4060 0.3310 2.224e-04
507 0.4060 0.3306 2.118e-04
508 0.4062 0.3303 2.002e-04
509 0.4058 0.3301 1.876e-04
510 0.4058 0.3303 1.752e-04
511 0.4057 0.3297 1.636e-04
512 0.4057 0.3295 1.547e-04
513 0.4053 0.3294 1.414e-04
514 0.4051 0.3288 1.325e-04
515 0.4049 0.3282 1.218e-04
516 0.4046 0.3287 1.129e-04
517 0.4046 0.3281 1.071e-04
518 0.4044 0.3279 9.994e-05
519 0.4043 0.3275 9.105e-05
520 0.4038 0.3263 8.513e-05
521 0.4033 0.3268 7.798e-05
522 0.4033 0.3258 7.085e-05
523 0.4029 0.3255 6.688e-05
524 0.4025 0.3249 6.064e-05
525 0.4023 0.3246 5.757e-05
526 0.4020 0.3240 5.226e-05
527 0.4018 0.3235 4.960e-05
528 0.4014 0.3234 4.400e-05
529 0.4009 0.3224 4.309e-05
530 0.4005 0.3215 3.951e-05
531 0.4001 0.3209 3.763e-05
532 0.4001 0.3205 3.672e-05
533 0.3996 0.3200 3.051e-05
534 0.3989 0.3191 3.122e-05
535 0.3985 0.3183 3.122e-05
536 0.3981 0.3175 3.018e-05
537 0.3978 0.3166 2.754e-05
538 0.3974 0.3168 2.930e-05
539 0.3967 0.3157 2.838e-05
540 0.3965 0.3150 2.572e-05
541 0.3959 0.3143 2.481e-05
542 0.3954 0.3136 2.308e-05
543 0.3953 0.3127 2.750e-05
544 0.3948 0.3117 2.398e-05
545 0.3944 0.3115 2.379e-05
546 0.3939 0.3109 2.113e-05
547 0.3937 0.3104 2.377e-05
548 0.3935 0.3099 2.202e-05
549 0.3928 0.3091 2.111e-05
550 0.3922 0.3087 2.109e-05
551 0.3919 0.3075 2.110e-05
552 0.3917 0.3076 2.292e-05
553 0.3913 0.3064 2.109e-05
554 0.3908 0.3057 2.109e-05
555 0.3902 0.3049 2.025e-05
556 0.3900 0.3045 2.197e-05
557 0.3893 0.3039 1.930e-05
558 0.3891 0.3033 2.280e-05
559 0.3891 0.3028 1.932e-05
560 0.3882 0.3020 2.197e-05
561 0.3876 0.3014 1.931e-05
562 0.3878 0.3010 2.021e-05
563 0.3873 0.3003 1.839e-05
564 0.3867 0.2995 2.114e-05
565 0.3865 0.2988 2.296e-05
566 0.3860 0.2981 2.381e-05
567 0.3858 0.2985 1.917e-05
568 0.3856 0.2977 1.383e-05
569 0.3854 0.2975 1.924e-05
570 0.3850 0.2968 1.835e-05
571 0.3845 0.2961 1.926e-05
572 0.3841 0.2960 2.377e-05
573 0.3836 0.2951 2.203e-05
574 0.3832 0.2943 2.026e-05
575 0.3832 0.2941 1.577e-05
576 0.3829 0.2939 2.022e-05
577 0.3825 0.2932 1.931e-05
578 0.3821 0.2928 2.109e-05
579 0.3819 0.2928 2.109e-05
580 0.3821 0.2920 2.025e-05
581 0.3817 0.2912 2.110e-05
582 0.3812 0.2913 2.201e-05
583 0.3810 0.2906 2.022e-05
584 0.3808 0.2902 2.022e-05
585 0.3806 0.2900 2.107e-05
586 0.3803 0.2893 2.024e-05
587 0.3799 0.2893 2.109e-05
588 0.3799 0.2884 1.934e-05
589 0.3799 0.2886 2.022e-05
590 0.3792 0.2876 2.022e-05
591 0.3792 0.2876 2.196e-05
592 0.3792 0.2873 2.203e-05
593 0.3788 0.2870 2.203e-05
594 0.3785 0.2872 2.025e-05
595 0.3785 0.2866 2.108e-05
596 0.3784 0.2860 1.933e-05
597 0.3781 0.2856 2.029e-05
598 0.3781 0.2854 2.296e-05
599 0.3775 0.2851 2.031e-05
600 0.3772 0.2847 2.107e-05
601 0.3775 0.2846 2.022e-05
602 0.3772 0.2841 1.932e-05
603 0.3770 0.2836 2.019e-05
604 0.3768 0.2841 1.837e-05
605 0.3768 0.2837 1.849e-05
606 0.3766 0.2832 2.203e-05
607 0.3766 0.2830 2.203e-05
608 0.3766 0.2829 1.934e-05
609 0.3761 0.2831 2.109e-05
610 0.3759 0.2824 1.933e-05
611 0.3759 0.2825 1.829e-05
612 0.3759 0.2825 1.654e-05
613 0.3759 0.2823 2.539e-05
614 0.3757 0.2821 2.379e-05
615 0.3759 0.2821 2.114e-05
616 0.3757 0.2826 2.377e-05
617 0.3755 0.2822 2.204e-05
618 0.3753 0.2818 2.295e-05
619 0.3755 0.2817 2.200e-05
620 0.3753 0.2817 2.109e-05
621 0.3755 0.2817 2.109e-05
622 0.3755 0.2819 2.205e-05
623 0.3755 0.2817 2.296e-05
624 0.3755 0.2815 2.032e-05
625 0.3753 0.2812 1.930e-05
626 0.3751 0.2818 2.020e-05
627 0.3755 0.2817 2.207e-05
628 0.3755 0.2817 2.296e-05
629 0.3755 0.2817 2.205e-05
630 0.3757 0.2816 2.206e-05
631 0.3757 0.2825 2.296e-05
632 0.3759 0.2823 2.205e-05
633 0.3757 0.2821 2.019e-05
634 0.3759 0.2821 1.928e-05
635 0.3759 0.2823 2.103e-05
636 0.3759 0.2825 2.111e-05
637 0.3761 0.2827 2.202e-05
638 0.3762 0.2828 2.113e-05
639 0.3764 0.2827 2.199e-05
640 0.3766 0.2825 1.842e-05
641 0.3764 0.2832 2.278e-05
642 0.3768 0.2836 1.747e-05
643 0.3772 0.2840 2.016e-05
644 0.3772 0.2843 2.198e-05
645 0.3773 0.2842 2.022e-05
646 0.3775 0.2840 2.022e-05
647 0.3777 0.2843 2.291e-05
648 0.3781 0.2852 2.024e-05
649 0.3783 0.2856 1.936e-05
650 0.3785 0.2860 2.112e-05
651 0.3785 0.2861 2.294e-05
652 0.3792 0.2867 2.103e-05
653 0.3794 0.2865 1.928e-05
654 0.3792 0.2871 2.105e-05
655 0.3797 0.2877 2.205e-05
656 0.3799 0.2882 2.296e-05
657 0.3805 0.2889 2.206e-05
658 0.3805 0.2891 2.476e-05
659 0.3807 0.2895 2.385e-05
660 0.3810 0.2901 2.462e-05
661 0.3816 0.2909 2.113e-05
662 0.3818 0.2917 2.379e-05
663 0.3821 0.2916 2.200e-05
664 0.3827 0.2922 2.110e-05
665 0.3829 0.2927 2.201e-05
666 0.3832 0.2933 2.574e-05
667 0.3831 0.2945 2.659e-05
668 0.3838 0.2939 2.574e-05
669 0.3845 0.2948 2.482e-05
670 0.3847 0.2957 2.657e-05
671 0.3853 0.2963 2.926e-05
672 0.3858 0.2970 2.752e-05
673 0.3862 0.2975 2.661e-05
674 0.3862 0.2981 2.656e-05
675 0.3867 0.2984 2.573e-05
676 0.3871 0.2993 2.748e-05
677 0.3876 0.3002 2.672e-05
678 0.3880 0.3008 3.121e-05
679 0.3889 0.3020 3.122e-05
680 0.3891 0.3025 3.207e-05
681 0.3891 0.3029 3.123e-05
682 0.3899 0.3038 3.282e-05
683 0.3906 0.3049 2.848e-05
684 0.3908 0.3060 2.933e-05
685 0.3913 0.3062 3.035e-05
686 0.3921 0.3070 3.207e-05
687 0.3926 0.3077 2.940e-05
688 0.3928 0.3083 3.119e-05
689 0.3933 0.3094 3.028e-05
690 0.3939 0.3103 2.937e-05
691 0.3946 0.3113 3.028e-05
692 0.3946 0.3114 3.028e-05
693 0.3952 0.3124 2.867e-05
694 0.3958 0.3133 3.302e-05
695 0.3967 0.3141 3.211e-05
696 0.3970 0.3143 3.196e-05
697 0.3974 0.3164 2.851e-05
698 0.3978 0.3172 3.470e-05
699 0.3983 0.3173 2.861e-05
700 0.3990 0.3184 3.303e-05
701 0.3994 0.3192 3.127e-05
702 0.3998 0.3200 3.388e-05
703 0.4007 0.3206 3.030e-05
704 0.4010 0.3223 3.203e-05
705 0.4015 0.3233 3.208e-05
706 0.4020 0.3234 3.123e-05
707 0.4031 0.3245 3.036e-05
708 0.4035 0.3253 3.208e-05
709 0.4038 0.3262 3.124e-05
710 0.4044 0.3272 3.213e-05
711 0.4051 0.3278 3.304e-05
712 0.4055 0.3293 3.571e-05
713 0.4064 0.3292 3.028e-05
714 0.4068 0.3307 3.028e-05
715 0.4071 0.3317 3.118e-05
716 0.4077 0.3325 3.299e-05
717 0.4081 0.3331 3.032e-05
718 0.4088 0.3342 2.161e-05
719 0.4097 0.3361 3.396e-05
720 0.4103 0.3369 3.305e-05
721 0.4110 0.3378 3.397e-05
722 0.4115 0.3387 3.397e-05
723 0.4119 0.3394 3.306e-05
724 0.4126 0.3405 3.395e-05
725 0.4134 0.3417 3.303e-05
726 0.4137 0.3429 3.659e-05
727 0.4137 0.3430 3.483e-05
728 0.4150 0.3443 3.398e-05
729 0.4152 0.3451 3.845e-05
730 0.4160 0.3461 3.675e-05
731 0.4165 0.3471 4.029e-05
732 0.4173 0.3481 4.210e-05
733 0.4174 0.3491 3.854e-05
734 0.4178 0.3501 4.120e-05
735 0.4187 0.3511 4.310e-05
736 0.4193 0.3521 4.310e-05
737 0.4204 0.3530 4.491e-05
738 0.4207 0.3539 4.497e-05
739 0.4215 0.3548 4.497e-05
740 0.4213 0.3557 5.240e-05
741 0.4220 0.3570 5.506e-05
742 0.4228 0.3581 5.682e-05
743 0.4230 0.3587 5.514e-05
744 0.4241 0.3602 5.779e-05
745 0.4248 0.3604 5.779e-05
746 0.4255 0.3616 6.524e-05
747 0.4257 0.3628 6.966e-05
748 0.4261 0.3636 7.147e-05
749 0.4270 0.3649 7.280e-05
750 0.4274 0.3657 8.871e-05
751 0.4277 0.3668 8.819e-05
752 0.4283 0.3669 9.174e-05
753 0.4292 0.3681 9.802e-05
754 0.4294 0.3693 1.067e-04
755 0.4303 0.3705 1.165e-04
756 0.4303 0.3707 1.271e-04
757 0.4309 0.3713 1.352e-04
758 0.4320 0.3736 1.512e-04
759 0.4323 - 1.805e-04
760 0.4323 - 1.852e-04
"""

# SPDX-SnippetBegin
# SPDX-SnippetCopyrightText: 2021 Zhen Liu, Kaida Xiao, Michael R. Pointer, Qiang Liu, Changjun Li, Ruili He, Xunjun Xie
# SPDX-License-Identifier: CC-BY-4.0
# Third-party data, not under this file's licence (the repository's NOTICE): Zhen Liu, Kaida Xiao, Michael R. Pointer,
# Qiang Liu, Changjun Li, Ruili He, Xunjun Xie, «Spectral reconstruction using iteratively reweighted-regulated model
# from two illumination camera responses» (dataset), Zenodo, 2021, https://doi.org/10.5281/zenodo.5730472, licensed
# under CC BY 4.0, https://creativecommons.org/licenses/by/4.0/. An excerpt: 24 of the 140 rows of its sheet
# «Spectral_SG140» of «database for spectral estimation.xlsx» (sha256 ed665191c04c7668...), the SG patches 19-24, 33-38,
# 47-52, 61-66 (the classic colours: SG rows 2-5, columns E-J), values unchanged (the cells' values, 4 decimals): the
# SG patch number, then the reflectance factor at 400, 410, ..., 700 nm.
COLORCHECKER_SG_LIU = """
19 0.0416 0.0416 0.0406 0.0404 0.0408 0.0409 0.0412 0.041 0.0415 0.0425 0.0472 0.0571 0.0662 0.0699 0.0714 0.0712 0.0702 0.0706 0.076 0.0876 0.1122 0.1523 0.1777 0.1841 0.185 0.1857 0.1856 0.1858 0.1875 0.1883 0.1888
20 0.1626 0.1736 0.1737 0.1751 0.1806 0.189 0.2049 0.2273 0.2607 0.2947 0.3193 0.3164 0.2841 0.2546 0.246 0.2447 0.2336 0.2446 0.3166 0.4118 0.4776 0.5118 0.5291 0.5424 0.5577 0.5754 0.6002 0.6245 0.6582 0.689 0.7192
21 0.2408 0.2855 0.2984 0.3044 0.3093 0.3103 0.309 0.3024 0.2916 0.2751 0.2538 0.2301 0.2063 0.1858 0.17 0.1577 0.1479 0.1405 0.1339 0.1287 0.1251 0.1246 0.1253 0.1281 0.1331 0.1419 0.1537 0.1665 0.1823 0.1938 0.2018
22 0.038 0.0378 0.0372 0.0376 0.0379 0.0401 0.0465 0.0567 0.0664 0.0706 0.074 0.0881 0.124 0.1567 0.1634 0.1513 0.134 0.1192 0.1084 0.1007 0.094 0.0898 0.0872 0.0856 0.0845 0.086 0.0873 0.0863 0.0837 0.0803 0.0762
23 0.2974 0.3632 0.376 0.382 0.3845 0.3797 0.3682 0.3523 0.3264 0.2939 0.26 0.2328 0.2077 0.1889 0.1826 0.1798 0.172 0.1682 0.1745 0.1885 0.1972 0.1949 0.1874 0.1927 0.2169 0.258 0.3003 0.3226 0.32 0.3111 0.311
24 0.2486 0.2908 0.3019 0.3159 0.3321 0.3524 0.3867 0.4352 0.4872 0.5224 0.5402 0.5426 0.5272 0.5039 0.474 0.4357 0.389 0.3464 0.3098 0.2722 0.233 0.1999 0.1789 0.1674 0.1573 0.15 0.147 0.1471 0.1516 0.1573 0.1627
33 0.0398 0.041 0.0401 0.0404 0.0417 0.044 0.0504 0.0595 0.0688 0.0726 0.0757 0.0879 0.1186 0.1506 0.1721 0.1985 0.2526 0.3378 0.4516 0.5497 0.5904 0.5952 0.5914 0.5863 0.583 0.5808 0.5855 0.5946 0.6086 0.6181 0.6249
34 0.2763 0.3293 0.3541 0.3746 0.3894 0.391 0.3711 0.3376 0.2859 0.2328 0.1856 0.1497 0.1227 0.1051 0.0941 0.0866 0.0793 0.0749 0.0731 0.0728 0.0731 0.0732 0.0733 0.0751 0.0803 0.0889 0.1011 0.116 0.1384 0.1669 0.2023
35 0.106 0.1081 0.1033 0.101 0.0998 0.0973 0.094 0.0896 0.0852 0.0807 0.076 0.0718 0.0683 0.0663 0.0661 0.0673 0.0708 0.0855 0.1495 0.2719 0.3972 0.4858 0.5252 0.5389 0.5422 0.5438 0.543 0.5404 0.5404 0.5393 0.5376
36 0.1204 0.1326 0.1384 0.1399 0.1343 0.1222 0.1072 0.091 0.0724 0.0567 0.0466 0.0408 0.0366 0.034 0.0338 0.034 0.0337 0.0347 0.0393 0.0514 0.0671 0.0724 0.0655 0.0656 0.0832 0.1243 0.183 0.2404 0.2861 0.3176 0.339
37 0.0487 0.0497 0.0496 0.0512 0.055 0.0605 0.0711 0.088 0.1207 0.1757 0.2708 0.3842 0.4779 0.523 0.5305 0.5186 0.494 0.4654 0.4305 0.387 0.3467 0.3199 0.3048 0.2976 0.2902 0.2865 0.2891 0.2996 0.3136 0.3267 0.3371
38 0.0453 0.0455 0.0445 0.0438 0.0447 0.046 0.0524 0.0645 0.0782 0.0849 0.0897 0.1066 0.1757 0.2865 0.3819 0.4317 0.4672 0.5069 0.542 0.5658 0.5788 0.5867 0.5879 0.5888 0.5879 0.5901 0.5903 0.5898 0.5921 0.5931 0.5937
47 0.1241 0.157 0.1799 0.2113 0.2599 0.301 0.3013 0.2567 0.1903 0.1338 0.0899 0.0639 0.0503 0.0424 0.0379 0.0348 0.0326 0.0313 0.0309 0.0305 0.0304 0.0307 0.031 0.0318 0.0323 0.0332 0.0342 0.0341 0.0345 0.0343 0.0357
48 0.0443 0.045 0.0444 0.0462 0.0489 0.053 0.0636 0.0807 0.1179 0.1801 0.266 0.3303 0.3514 0.3481 0.3338 0.3124 0.2833 0.2508 0.2099 0.1624 0.1245 0.1014 0.0926 0.0875 0.0833 0.0803 0.0813 0.085 0.0926 0.102 0.1115
49 0.0341 0.0345 0.033 0.0332 0.034 0.0335 0.0336 0.0325 0.0321 0.032 0.0313 0.0309 0.0305 0.0305 0.0311 0.0311 0.0327 0.038 0.0547 0.0975 0.1842 0.3321 0.4897 0.5933 0.6403 0.6612 0.673 0.6774 0.6865 0.6917 0.6963
50 0.0467 0.0478 0.0473 0.0483 0.0507 0.0537 0.06 0.0686 0.0902 0.1313 0.2204 0.348 0.4788 0.5647 0.6029 0.6212 0.6348 0.6509 0.6669 0.6764 0.6821 0.6828 0.6751 0.6753 0.6884 0.7091 0.7274 0.7375 0.7496 0.7601 0.7708
51 0.284 0.3272 0.3261 0.3143 0.2951 0.2707 0.2446 0.2176 0.1878 0.163 0.1431 0.1245 0.1007 0.0825 0.0786 0.0795 0.0759 0.0789 0.1136 0.1848 0.2853 0.4167 0.5301 0.6077 0.6661 0.7174 0.7551 0.7765 0.7913 0.7988 0.8068
52 0.18 0.218 0.2369 0.2641 0.3021 0.3379 0.3771 0.4112 0.4264 0.4221 0.3952 0.356 0.3025 0.2476 0.1971 0.1527 0.1168 0.094 0.081 0.0723 0.0654 0.0611 0.0589 0.0578 0.0571 0.0582 0.0603 0.0611 0.0606 0.0586 0.0559
61 0.4593 0.6957 0.811 0.8397 0.8443 0.8492 0.8528 0.8539 0.8585 0.8617 0.8638 0.8691 0.8707 0.872 0.8761 0.8765 0.8774 0.8787 0.8786 0.8784 0.8781 0.8794 0.8784 0.8774 0.8766 0.8782 0.8772 0.8734 0.8772 0.8761 0.8748
62 0.3919 0.5066 0.5301 0.5377 0.5415 0.5424 0.5414 0.5393 0.5384 0.5386 0.5384 0.5399 0.541 0.5405 0.5419 0.5432 0.5439 0.5467 0.5489 0.5473 0.5473 0.5473 0.5438 0.541 0.5376 0.536 0.5334 0.5293 0.5283 0.5253 0.5228
63 0.2922 0.343 0.3483 0.3501 0.3519 0.3523 0.3519 0.3479 0.3476 0.3469 0.3452 0.3453 0.3452 0.3449 0.3447 0.3453 0.3464 0.3495 0.3512 0.3513 0.3509 0.3506 0.3483 0.3448 0.3431 0.3413 0.3399 0.3361 0.3359 0.3331 0.3315
64 0.1674 0.1816 0.182 0.1853 0.1895 0.19 0.1887 0.1877 0.1863 0.1855 0.1867 0.1877 0.1893 0.1895 0.1899 0.1906 0.1917 0.1937 0.195 0.1949 0.1935 0.1928 0.1905 0.1879 0.1857 0.1842 0.182 0.1789 0.1778 0.1756 0.1734
65 0.0906 0.0939 0.0948 0.0967 0.0987 0.0986 0.0982 0.0969 0.0965 0.0963 0.0965 0.0973 0.0978 0.0977 0.0981 0.0984 0.0986 0.0996 0.1 0.0996 0.0988 0.0985 0.0974 0.0961 0.0947 0.094 0.0926 0.0913 0.0904 0.0894 0.0885
66 0.0338 0.0341 0.0333 0.0338 0.0341 0.0337 0.0333 0.0331 0.0329 0.0327 0.0328 0.0329 0.033 0.0328 0.0327 0.0327 0.0325 0.0327 0.0328 0.0328 0.0325 0.0324 0.0319 0.0319 0.0313 0.0314 0.0311 0.0306 0.0306 0.0303 0.0302
"""
# SPDX-SnippetEnd

#: the classic chart's 24 colours (rows of its layout) and their places in the SG data (rows 2-5, columns E-J)
COLORCHECKER_CLASSIC = (('dark skin', 'light skin', 'blue sky', 'foliage', 'blue flower', 'bluish green'), ('orange', 'purplish blue', 'moderate red', 'purple', 'yellow green', 'orange yellow'), ('blue', 'green', 'red', 'yellow', 'magenta', 'cyan'), ('white 9.5', 'neutral 8', 'neutral 6.5', 'neutral 5', 'neutral 3.5', 'black 2'))

# NIST, Handbook of Basic Atomic Spectroscopic Data (SRD 108; J. E. Sansonetti and W. C. Martin), «Strong Lines of
# <element>» pages physics.nist.gov/PhysRefData/Handbook/Tables/{mercury,sodium,helium,hydrogen}table2.htm, retrieved
# 2026-12-22 (sha256 4f4a84cda4534a37, 59a3f303bac6cdc2, 29ad3141f6939988, d1e2f6b482e63c31): only what the benches use
# (NIST's Standard Reference Data may not be reproduced without NIST's permission: the record §1). Per line: its
# wavelength in Å in air as the Handbook prints it (the source of every wavelength here), a coarse class of this
# project's own («strong», «medium»: the line's printed intensities summed over its components, over the spectrum's
# largest such sum between 3500 and 8000 Å, from 0.25 and from 0.05; weaker lines left out), then the wavelengths of
# the other rows the Handbook prints within 1 Å of it (a resolved fine structure, or a weak neighbouring line, which a
# school spectroscope does not separate: one line of the lamp), the main one (the largest printed intensity) first.
# NIST's intensities, codes and reference keys are not reproduced. Written by
# ``sources/optics_data_2026-12-21/make_literals.py``.
LAMP_LINES = {
    "Hg": """
3650.153 strong
3654.836 medium
3663.279 medium
4046.563 strong
4339.223 medium
4347.494 medium
4358.328 strong
5460.735 strong
5769.598 medium
5790.663 medium
""",
    "Na": """
5889.950 strong
5895.924 strong
""",
    "He": """
3888.6489 strong 3888.6046 3888.6456
4026.191 medium 4026.36
4471.479 strong 4471.68
5015.678 medium
5875.6148 strong 5875.6404 5875.9663
6678.1517 medium
7065.1771 medium 7065.2153 7065.7086
7281.35 medium
""",
    "H": """
4101.74 medium
4340.462 medium
4861.3615 strong 4861.2786 4861.2870
6562.8518 strong 6562.7110 6562.7248
""",
}


#: LD Didactic's red diode lasers as the shop prints them (leybold-shop.com, read 2026-12-22): 471 791 «Diode laser,
#: 635 nm, 1 mW»: «Initial power: max. 1 mW | Wavelength: 635 nm | Beam diameter: 2 mm | Beam divergence: 0.5 mrad |
#: Polarisation, linear: 100 : 1»; 471 792 «Red diode laser < 1 mW»: «Output power: max. 1 mW | Wavelength: 635 nm |
#: Polarization: linear | Beam diameter: 3 mm | Beam divergence: 0.9 mrad». No tolerance of the wavelength is printed
#: (a laser diode's lasing wavelength spreads over several nanometres from part to part and moves with its temperature:
#: the bench states 635 nm as nominal). The He-Ne laser: neon's 3s2-2p4 line (Paschen notation), 6328.1646 Å in air in
#: the Handbook's strong lines; the Atomic Spectra Database's observed line agrees within 0.01 pm
#: (``sources/optics_data_2026-12-21/lines_vs_asd.txt``).
LASERS = {
    "ld_471791": {"maker": "LD Didactic", "lambda_nm": 635.0, "power_mW_max": 1.0, "beam_mm": 2.0,
                  "divergence_mrad": 0.5, "polarisation_ratio": 100.0},
    "ld_471792": {"maker": "LD Didactic", "lambda_nm": 635.0, "power_mW_max": 1.0, "beam_mm": 3.0,
                  "divergence_mrad": 0.9, "polarisation_ratio": None},
    "he_ne": {"maker": None, "lambda_nm": 632.81646, "lambda_text": "6328.1646 Å (air)"},
}


# --- filter glasses --------------------------------------------------------------------------------------------------
def _tau_rows(name):
    rows = []
    for line in FILTER_GLASSES[name]["tau"].strip().splitlines():
        lam, t = line.split()
        rows.append((float(lam), t.startswith("<"), float(t.lstrip("<")), t.lstrip("<")))
    return rows


class _Filter:
    def __init__(self, name):
        rows = _tau_rows(name)
        self.lam = np.array([r[0] for r in rows])
        self.bound = np.array([r[1] for r in rows])
        self.tau = np.array([r[2] for r in rows])
        self.text = [r[3] for r in rows]
        self.ln = _M.Pchip(self.lam, np.log(self.tau))
        self.range_nm = (float(self.lam[0]), float(self.lam[-1]))


_FILTERS: dict = {}


def filter_glasses() -> tuple:
    """The filter glasses' names (SCHOTT's designations)."""
    return tuple(FILTER_GLASSES)


def _filter(name) -> _Filter:
    if name not in FILTER_GLASSES:
        raise ValueError(T("unknown filter glass {name}; the known ones: {known}", name=repr(name),
                           known=list(FILTER_GLASSES)))
    f = _FILTERS.get(name)
    if f is None:
        f = _FILTERS[name] = _Filter(name)
    return f


def filter_glass(name: str) -> dict:
    """The record of a filter glass as its data sheet prints it (``FILTER_GLASSES``) and the table's range
    ``range_nm``: kind, status date, P_d, reference thickness d_ref_mm, the printed indices, the Sellmeier coefficients
    and their range, the guaranteed values, the edges (longpass: lambda at tau_i = 0.5 with its tolerance, the blocking
    and the passing edges), the colour coordinates under D65 and A at 1, 2, 3 mm."""
    f = _filter(name)
    d = {k: v for k, v in FILTER_GLASSES[name].items() if k != "tau"}
    d.update(name=name, maker="SCHOTT", range_nm=f.range_nm)
    return d


def filter_internal_transmittance(name: str, lam_nm, d_mm=None):
    """The internal transmittance tau_i of the glass ``name`` at lam_nm (nm) for a thickness d_mm (mm; the data sheet's
    reference thickness when None): Bouguer-Lambert's law from the sheet's tau_i(d_ref), ln tau_i interpolated by PCHIP
    between the printed wavelengths (each printed value reproduced at its node). Where a neighbouring node is printed
    with «<» (below the detection limit) the value is the bound, an upper limit (``filter_below_limit``). Outside the
    table a coded ValueError ``material.out_of_range``."""
    f = _filter(name)
    lam = _out_of_range(name, lam_nm, *f.range_nm)
    d_ref = FILTER_GLASSES[name]["d_ref_mm"]
    d = d_ref if d_mm is None else np.asarray(d_mm, float)
    if np.any(~np.isfinite(d)) or np.any(np.asarray(d) < 0):
        raise ValueError(T("a path length d ≥ 0 (mm) is needed"))
    r = d / d_ref
    at = np.minimum(np.searchsorted(f.lam, lam), len(f.lam) - 1)
    node = f.lam[at] == lam  # a printed value is returned as printed (raised to d/d_ref: exact at d_ref)
    return _out(np.where(node, f.tau[at] ** r, np.exp(f.ln(lam) * r)))


def filter_below_limit(name: str, lam_nm, d_mm=None):
    """True where the sheet prints «<» (below its detection limit) at a node of the interval lam_nm lies in (at a node:
    that node): there ``filter_internal_transmittance`` returns an upper bound, not a value. False for a path length
    d_mm = 0 (no glass: τᵢ = 1 exactly); d_mm None is the reference thickness."""
    f = _filter(name)
    lam = _out_of_range(name, lam_nm, *f.range_nm)
    k = np.clip(np.searchsorted(f.lam, lam, side="right") - 1, 0, len(f.lam) - 2)
    node = f.lam[k] == lam
    out = np.where(node, f.bound[k], f.bound[k] | f.bound[k + 1])
    last = lam == f.lam[-1]
    out = np.where(last, f.bound[-1], out)
    if d_mm is not None:
        d = np.asarray(d_mm, float)
        if np.any(~np.isfinite(d)) or np.any(d < 0):
            raise ValueError(T("a path length d ≥ 0 (mm) is needed"))
        out = out & (d > 0)
    return bool(out) if np.ndim(out) == 0 else out


def filter_reflection_factor(name: str, lam_nm=None):
    """The reflection factor P of the filter's two faces: the printed P_d when lam_nm is None, else P = 2n/(n^2 + 1)
    with n from the sheet's Sellmeier formula (SCHOTT, eq. 2; within the formula's range)."""
    if lam_nm is None:
        _filter(name)
        return FILTER_GLASSES[name]["Pd"]
    n = filter_index(name, lam_nm)
    return _out(2 * n / (n * n + 1))


def filter_transmittance(name: str, lam_nm, d_mm=None):
    """The filter's spectral transmittance tau = P_d tau_i (SCHOTT's eq. 6, the catalogue's own conversion, with the
    printed P_d): normal incidence, incoherent light, the reflections at both faces and their multiples included."""
    return _out(FILTER_GLASSES[name]["Pd"] * np.asarray(filter_internal_transmittance(name, lam_nm, d_mm)))


def filter_index(name: str, lam_nm):
    """The refractive index from the sheet's Sellmeier coefficients (SCHOTT's form, lambda in um) within the range the
    sheet states for them; outside it a coded ValueError ``material.out_of_range``. The coefficients are printed to four
    or five digits and reproduce the printed indices to their (two or three) decimals (tests); a melt differs by up to
    about ±0.01 (SCHOTT)."""
    _filter(name)
    g = FILTER_GLASSES[name]
    lam = _out_of_range(name, lam_nm, *g["sellmeier_nm"])
    return _out(_M.sellmeier_schott(lam / 1000.0, g["B"], g["C"]))


def filter_interpolation_error(name: str, lam_nm):
    """An estimate of the relative error of the interpolated tau_i at the reference thickness: in each interval the
    largest leave-one-out error of ln tau_i (each node interpolated from the others) among the three nodes on either
    side, and not below half a unit of the printed fourth digit (``core.optics.materials``' rule); the error at another
    thickness scales with d/d_ref."""
    f = _filter(name)
    lam = _out_of_range(name, lam_nm, *f.range_nm)
    if not hasattr(f, "iv"):
        e = _M._leave_one_out(f.lam, np.log(f.tau))
        q = np.array([_M._half_unit(t) / float(t) for t in f.text])
        m = len(e) - 1
        f.iv = np.array([max(e[max(0, i - _M.WINDOW + 1):i + _M.WINDOW + 1].max(), q[i], q[i + 1]) for i in range(m)])
    k = np.clip(np.searchsorted(f.lam, lam, side="right") - 1, 0, len(f.lam) - 2)
    return _out(f.iv[k])


# --- the polariser sheet ---------------------------------------------------------------------------------------------
POLARISER_SHEETS = {
    "knight_hn38r": {"maker": "Knight Optical", "product": "POL-HN38-R", "kind": "HN38 replacement, neutral grey",
                     "substrate": "cellulose triacetate", "table": KNIGHT_HN38R_T,
                     "printed": {"single": 0.38, "parallel": 0.30, "crossed": 0.00033, "efficiency": 0.9991}},
}


def _sheet(name):
    if name not in POLARISER_SHEETS:
        raise ValueError(T("unknown polariser sheet {name}; the known ones: {known}", name=repr(name),
                           known=list(POLARISER_SHEETS)))
    s = POLARISER_SHEETS[name]
    if "_rows" not in s:
        rows = [line.split() for line in s["table"].strip().splitlines()]
        s["_rows"] = (np.array([float(r[0]) for r in rows]), np.array([float(r[1]) for r in rows]),
                      np.array([np.nan if r[2] == "-" else float(r[2]) for r in rows]),
                      np.array([float(r[3]) for r in rows]))
    return s["_rows"]


def polariser_sheets() -> tuple:
    """The polariser sheets' ids."""
    return tuple(POLARISER_SHEETS)


def polariser_transmittances(name: str, lam_nm) -> dict:
    """The sheet's printed curves at lam_nm (nm, 400-760; linear between the drawing's nanometres, as drawn): the
    transmittance of unpolarised light through one film ``single``, two films with parallel axes ``parallel`` (NaN past
    758 nm, where the drawn dashes end) and crossed axes ``crossed``."""
    lam_t, ts, tp, tc = _sheet(name)
    lam = _out_of_range(name, lam_nm, lam_t[0], lam_t[-1])
    return {"single": _out(np.interp(lam, lam_t, ts)), "parallel": _out(np.interp(lam, lam_t, tp)),
            "crossed": _out(np.interp(lam, lam_t, tc))}


def polariser_principal(name: str, lam_nm):
    """The principal transmittances (k1, k2), k1 >= k2, of the film at lam_nm: the roots of k^2 - 2 T_single k +
    T_crossed = 0 (T_single = (k1 + k2)/2, T_crossed = k1 k2 for unpolarised light). A linearly polarised beam along the
    transmission axis is passed with k1, across it with k2; ``core.optics.polarization.polariser(alpha, k1, k2)`` takes
    them."""
    t = polariser_transmittances(name, lam_nm)
    ts, tc = np.asarray(t["single"]), np.asarray(t["crossed"])
    r = np.sqrt(np.maximum(ts * ts - tc, 0.0))
    return _out(ts + r), _out(tc / (ts + r))


# --- the colour chart ------------------------------------------------------------------------------------------------
CHART_NM = tuple(float(v) for v in range(400, 701, 10))


_CHART: dict = {}


def _chart():
    if not _CHART:
        rows = {}
        for line in COLORCHECKER_SG_LIU.strip().splitlines():
            p = line.split()
            rows[int(p[0])] = np.array([float(v) for v in p[1:]])
        for r, names in enumerate(COLORCHECKER_CLASSIC):
            for c, nm in enumerate(names):
                num = 14 * (r + 1) + 5 + c
                _CHART[nm] = (num, rows[num], _M.Pchip(np.array(CHART_NM), rows[num]))
    return _CHART


def chart_patches() -> tuple:
    """The 24 colours of the classic ColorChecker in its layout's order (row by row, as X-Rite names them; the neutral
    patches by their Munsell value: «white 9.5» ... «black 2»)."""
    return tuple(nm for row in COLORCHECKER_CLASSIC for nm in row)


def chart_reflectance(patch: str, lam_nm):
    """The spectral reflectance factor of a patch at lam_nm (nm, 400-700; PCHIP between the 10 nm measurements, each
    measured value reproduced at its node), measured with the specular component included (SCI, d:8). Outside 400-700
    nm a coded ValueError ``material.out_of_range`` (the measurement's range)."""
    ch = _chart()
    if patch not in ch:
        raise ValueError(T("unknown chart patch {name}; the known ones: {known}", name=repr(patch),
                           known=list(ch)))
    lam = _out_of_range(patch, lam_nm, CHART_NM[0], CHART_NM[-1])
    num, vals, p = ch[patch]
    v = p(lam)
    return _out(np.clip(v, 0.0, None))


def chart_patch_number(patch: str) -> int:
    """The patch's number in Liu et al.'s ColorChecker SG data (rows 2-5, columns E-J: 14 (row - 1) + column)."""
    ch = _chart()
    if patch not in ch:
        raise ValueError(T("unknown chart patch {name}; the known ones: {known}", name=repr(patch),
                           known=list(ch)))
    return ch[patch][0]


# --- lamp lines ------------------------------------------------------------------------------------------------------
LAMP_SPECTRA = {"Hg": "Hg I", "Na": "Na I", "He": "He I", "H": "H I"}
#: the coarse classes of ``LAMP_LINES``, strongest first (this project's own, from the Handbook's printed intensities
#: summed over a line's components and divided by the spectrum's largest such sum between 350 and 800 nm: «strong» from
#: 0.25, «medium» from 0.05; weaker lines are not kept)
LINE_CLASSES = ("strong", "medium")


def _lamp_out_of_range(element, lo_nm, hi_nm):
    if not (350.0 <= lo_nm <= 800.0 and 350.0 <= hi_nm <= 800.0):
        raise coded(ValueError(T("{material}: λ = {lam} nm lies outside its data, {lo}–{hi} nm", material=element,
                                 lam=float(lo_nm if not 350.0 <= lo_nm <= 800.0 else hi_nm), lo=350.0, hi=800.0)),
                    "material.out_of_range")
    if lo_nm > hi_nm:
        raise ValueError(T("{material}: the wavelength range {lo}–{hi} nm is empty (its lower end lies above its "
                           "upper end)", material=element, lo=float(lo_nm), hi=float(hi_nm)))


def lamp_lines(element: str, lo_nm: float = 380.0, hi_nm: float = 780.0, min_class: str = "medium") -> list:
    """The lines of the neutral atom ``element`` (Hg, Na, He, H) that the benches use, from lo_nm to hi_nm (within
    350-800 nm), in order of wavelength: every line of class «strong» or «medium» (``LINE_CLASSES``; ``min_class``
    "strong" keeps the strong ones only) of NIST's Handbook's strong lines in that range. Dicts with ``lambda_nm`` (in
    air: the printed Å / 10, an exact decimal; of the main component where the Handbook prints rows within 1 Å of each
    other, a resolved fine structure or a weak neighbouring line, which a school spectroscope sees as one line),
    ``text`` (the printed Å), ``strength`` (the class), ``components`` (every such row's wavelength in nm, in order of
    wavelength; one for a single row) and ``spectrum``. The wavelengths are the Handbook's; the classes
    are this project's coarse reading of its intensities, which «are not basic data and must be used with caution»
    (NIST): a lamp's own spectrum differs."""
    if element not in LAMP_LINES:
        raise ValueError(T("unknown lamp element {name}; the known ones: {known}", name=repr(element),
                           known=list(LAMP_LINES)))
    if min_class not in LINE_CLASSES:
        raise ValueError(T("unknown line class {name}; the known ones: {known}", name=repr(min_class),
                           known=list(LINE_CLASSES)))
    _lamp_out_of_range(element, lo_nm, hi_nm)
    keep = LINE_CLASSES[:LINE_CLASSES.index(min_class) + 1]
    out = []
    for line in LAMP_LINES[element].strip().splitlines():
        a, cls, *others = line.split()
        lam = float(Decimal(a) / 10)
        if lo_nm <= lam <= hi_nm and cls in keep:
            comps = tuple(sorted(float(Decimal(c) / 10) for c in [a] + others))
            out.append({"lambda_nm": lam, "text": a, "strength": cls, "components": comps,
                        "spectrum": LAMP_SPECTRA[element]})
    return out


DATASETS = {
    "filter_glasses_schott": {
        "title": T("SCHOTT colour filter glasses RG610, GG495, VG9, BG25: internal transmittance"),
        "statement": T("The internal transmittance of SCHOTT's red (RG610) and yellow (GG495) longpass and green (VG9) "
                       "and blue (BG25) bandpass filter glasses at their reference thicknesses (3, 3, 1, 1 mm) every "
                       "10 nm up to 1200 nm, as the data sheets print it; other thicknesses by Bouguer–Lambert's law; "
                       "the transmittance with the two faces' reflection losses τ = P_d τᵢ; the refractive index "
                       "from the sheets' Sellmeier coefficients."),
        "validity": T("SCHOTT's reference values for normal incidence; a melt's index varies by about ±0.01 and a "
                      "longpass edge by ±6 nm (the guaranteed tolerance of λ at τᵢ = 0.5); the edges move with the "
                      "temperature (0.1–0.14 nm/K for GG495 and RG610); where the sheet prints «<1·10⁻⁵» the value "
                      "is an upper bound; between the printed wavelengths ln τᵢ is interpolated (error estimate by "
                      "leaving out each node)"),
        "basis": [T("SCHOTT: Optical Filter Glass Data Sheets (version June 2026); Optical Filter Glass pocket "
                    "catalogue (2024, German)")],
        "checked": T("against the data sheets: the guaranteed values and edges, P_d against 2n/(n² + 1), the printed "
                     "indices from the Sellmeier coefficients, the colour coordinates under illuminant A recomputed "
                     "(lfphys/tests/test_optics_data.py)"),
    },
    "polariser_knight_hn38r": {
        "title": T("An HN38-type polariser sheet (Knight Optical POL-HN38-R): principal transmittances"),
        "statement": T("The transmittance of unpolarised light through one film, two parallel films and two crossed "
                       "films from 400 to 760 nm, digitised from the data sheet's vector drawing, and the film's "
                       "principal transmittances derived from them: k₁ 0.75–0.86 from 450 nm on (0.31 at 400 nm), k₂ "
                       "1.8·10⁻⁵ to 3.2·10⁻³ (the largest in the violet)."),
        "validity": T("one sheet's typical curves (the sheet prints single 38 %, parallel 30 %, crossed 0.033 %, "
                      "efficiency 99.91 %), normal incidence; the drawing's line width is 0.2 % of transmittance in the "
                      "single and parallel curves and 9·10⁻⁶ in the crossed one; the three curves agree with one pair "
                      "k₁, k₂ within 1.1·10⁻³ in T_single² at every nanometre"),
        "basis": [T("Knight Optical: Linear Sheet Polariser, HN38 replacement, POL-HN38-R (data sheet)")],
        "checked": T("the digitisation against the chart's ticks and the sheet's printed values; the parallel curve "
                     "against the one implied by the single and crossed curves (lfphys/tests/test_optics_data.py)"),
    },
    "colorchecker_liu": {
        "title": T("ColorChecker colours: spectral reflectances (measured by Liu et al.)"),
        "statement": T("The spectral reflectance factors of the 24 colours of the classic X-Rite ColorChecker, as "
                       "printed on a ColorChecker SG and measured with a sphere spectrophotometer (specular component "
                       "included) from 400 to 700 nm every 10 nm."),
        "validity": T("400–700 nm; one chart's patches (charts of the same colours differ: these lie within RMS 0.044 "
                      "of the mean of 30 classic charts); a semi-gloss surface; between 10 nm nodes a shape-preserving "
                      "cubic"),
        "basis": ["Liu, Xiao, Pointer, Liu, Li, He, Xie, Zenodo 10.5281/zenodo.5730472 (2021), CC BY 4.0"],
        "checked": T("the table against the dataset's file; the 24 colours' places in the SG identified by their "
                     "spectra (lfphys/sources/optics_data_2026-12-21.md)"),
    },
    "lamp_lines_nist": {
        "title": T("Lines of mercury, sodium, helium and hydrogen lamps (wavelengths from NIST) and the benches' lasers"),
        "statement": T("The wavelengths in air of the lines of neutral Hg, Na, He and H from 350 to 800 nm that the "
                       "benches use, as NIST's Handbook of Basic Atomic Spectroscopic Data prints them, with a coarse "
                       "class of their strength («strong», «medium») of this project's own; and the lasers of the "
                       "school benches (LD Didactic's 635 nm diode lasers, the He-Ne line)."),
        "validity": T("the wavelengths as the Handbook prints them; each line's (its main component's) agrees with "
                      "the Atomic Spectra Database's observed wavelengths within 1.5 pm; the classes are a coarse "
                      "reading of the Handbook's relative intensities, which depend on the lamp and «must be used with "
                      "caution» (NIST); weaker lines and ion lines left out; a diode laser's wavelength is its maker's "
                      "nominal value"),
        "basis": ["J. E. Sansonetti and W. C. Martin, Handbook of Basic Atomic Spectroscopic Data, NIST SRD 108 "
                  "(doi:10.18434/T4FW23)", "A. Kramida et al., NIST Atomic Spectra Database, SRD 78",
                  T("LD Didactic: diode lasers 471 791 and 471 792 (shop pages, read 2026-12-22)")],
        "checked": T("the wavelengths against the Handbook's pages and the Atomic Spectra Database's observed "
                     "wavelengths (lfphys/sources/optics_data_2026-12-21.md); spot values as printed and SCHOTT's "
                     "spectral lines (TIE-29) against these lines (lfphys/tests/test_optics_data.py)"),
    },
}
