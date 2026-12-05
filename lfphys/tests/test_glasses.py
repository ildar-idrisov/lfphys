# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The lens bench's glasses (EX3 step E-L4, the owner's decision of 2026-12-04): the ten SCHOTT glasses added to
``core.optics.materials`` against what their data sheets print (every index at TIE-29's lines to the printed 10⁻⁵;
n_d, n_F − n_C, ν_d, P_g,F and ΔP_g,F to the printed digits; the constants; κ and the internal transmittance at every
printed τᵢ) and all thirteen SCHOTT glasses against SCHOTT's catalogue for Zemax (the constants to all ten digits, the
formula's range, τᵢ(25 mm) within the stated precision); the bench's list; and the model glass
(``core.optics.rays.ModelGlass``): n_d and ν_d reproduced, normal dispersion in the visible, the derivative, the
absorption, the refusals, a second solution of its law, its distance from the real glasses, and a lens of it traced.

Sources (downloaded 2026-12-04, sha256 first 16 hex): SCHOTT's "Optical Glass Datasheet Collection" (2025,
ea4176dd19fc3dfa), its Zemax catalogue "schott glasses preferred and special June-2025-B.AGF" (657e8c97718faee9),
TIE-29 (version August 2023, 9d07414c481e624c); R. I. Mercado, US patent 4,765,727 (1988), Google Patents text
(68344d0ff890315e). The literals below were transcribed from them by script and compared with the Excel overview."""

import math

import numpy as np
import pytest

from lfphys import registry
from lfphys.codes import code_of
from lfphys.core import data
from lfphys.core.optics import materials as M
from lfphys.core.optics import rays as R
from lfphys.i18n import is_t
from lfphys.theories.approx import ray_optics as RO

# --- SCHOTT's data sheets (collection 2025) and catalogue (AGF, June 2025), as printed -------------------------------
PRINTED = {  # (lambda nm as printed, n) of every printed index
    "schott_n_fk51a": [(2325.4, 1.46958), (1970.1, 1.47271), (1529.6, 1.47608), (1060.0, 1.47959), (1014.0, 1.47999),
                       (852.1, 1.48165), (706.5, 1.48379), (656.3, 1.48480), (643.8, 1.48508), (632.8, 1.48534),
                       (589.3, 1.48651), (587.6, 1.48656), (546.1, 1.48794), (486.1, 1.49056), (480.0, 1.49088),
                       (435.8, 1.49364), (404.7, 1.49618), (365.0, 1.50046), (334.1, 1.50501), (312.6, 1.50911)],
    "schott_n_bak4": [(2325.4, 1.54044), (1970.1, 1.54561), (1529.6, 1.55111), (1060.0, 1.55688), (1014.0, 1.55755),
                      (852.1, 1.56034), (706.5, 1.56400), (656.3, 1.56575), (643.8, 1.56624), (632.8, 1.56670),
                      (589.3, 1.56874), (587.6, 1.56883), (546.1, 1.57125), (486.1, 1.57591), (480.0, 1.57649),
                      (435.8, 1.58149), (404.7, 1.58614), (365.0, 1.59415)],
    "schott_n_sk16": [(2325.4, 1.58919), (1970.1, 1.59523), (1529.6, 1.60157), (1060.0, 1.60799), (1014.0, 1.60871),
                      (852.1, 1.61167), (706.5, 1.61548), (656.3, 1.61727), (643.8, 1.61777), (632.8, 1.61824),
                      (589.3, 1.62032), (587.6, 1.62041), (546.1, 1.62286), (486.1, 1.62756), (480.0, 1.62814),
                      (435.8, 1.63312), (404.7, 1.63773), (365.0, 1.64559), (334.1, 1.65403), (312.6, 1.66178)],
    "schott_n_baf10": [(2325.4, 1.63524), (1970.1, 1.64094), (1529.6, 1.64714), (1060.0, 1.65404), (1014.0, 1.65488),
                       (852.1, 1.65849), (706.5, 1.66339), (656.3, 1.66578), (643.8, 1.66645), (632.8, 1.66708),
                       (589.3, 1.66990), (587.6, 1.67003), (546.1, 1.67341), (486.1, 1.68000), (480.0, 1.68083),
                       (435.8, 1.68801), (404.7, 1.69480)],
    "schott_n_lak9": [(2325.4, 1.65294), (1970.1, 1.66032), (1529.6, 1.66804), (1060.0, 1.67584), (1014.0, 1.67672),
                      (852.1, 1.68033), (706.5, 1.68497), (656.3, 1.68716), (643.8, 1.68777), (632.8, 1.68834),
                      (589.3, 1.69089), (587.6, 1.69100), (546.1, 1.69401), (486.1, 1.69979), (480.0, 1.70051),
                      (435.8, 1.70667), (404.7, 1.71239), (365.0, 1.72219), (334.1, 1.73281)],
    "schott_n_sf10": [(2325.4, 1.67981), (1970.1, 1.68597), (1529.6, 1.69308), (1060.0, 1.70217), (1014.0, 1.70340),
                      (852.1, 1.70891), (706.5, 1.71688), (656.3, 1.72091), (643.8, 1.72206), (632.8, 1.72314),
                      (589.3, 1.72806), (587.6, 1.72828), (546.1, 1.73430), (486.1, 1.74643), (480.0, 1.74800),
                      (435.8, 1.76191), (404.7, 1.77578)],
    "schott_n_lasf44": [(2325.4, 1.76070), (1970.1, 1.76801), (1529.6, 1.77590), (1060.0, 1.78455),
                        (1014.0, 1.78560), (852.1, 1.79006), (706.5, 1.79609), (656.3, 1.79901), (643.8, 1.79983),
                        (632.8, 1.80060), (589.3, 1.80405), (587.6, 1.80420), (546.1, 1.80832), (486.1, 1.81630),
                        (480.0, 1.81731), (435.8, 1.82594), (404.7, 1.83405)],
    "schott_n_lasf9": [(2325.4, 1.80058), (1970.1, 1.80659), (1529.6, 1.81364), (1060.0, 1.82293), (1014.0, 1.82420),
                       (852.1, 1.82997), (706.5, 1.83834), (656.3, 1.84255), (643.8, 1.84376), (632.8, 1.84489),
                       (589.3, 1.85002), (587.6, 1.85025), (546.1, 1.85650), (486.1, 1.86898), (480.0, 1.87058),
                       (435.8, 1.88467), (404.7, 1.89845)],
    "schott_n_lasf31a": [(2325.4, 1.83590), (1970.1, 1.84267), (1529.6, 1.85026), (1060.0, 1.85937),
                         (1014.0, 1.86054), (852.1, 1.86572), (706.5, 1.87298), (656.3, 1.87656), (643.8, 1.87757),
                         (632.8, 1.87853), (589.3, 1.88281), (587.6, 1.88300), (546.1, 1.88815), (486.1, 1.89822),
                         (480.0, 1.89950), (435.8, 1.91050), (404.7, 1.92093), (365.0, 1.93920)],
    "schott_n_sf66": [(2325.4, 1.84839), (1970.1, 1.85665), (1529.6, 1.86650), (1060.0, 1.87999), (1014.0, 1.88189),
                      (852.1, 1.89064), (706.5, 1.90368), (656.3, 1.91039), (643.8, 1.91232), (632.8, 1.91414),
                      (589.3, 1.92248), (587.6, 1.92286), (546.1, 1.93322), (486.1, 1.95459), (480.0, 1.95739),
                      (435.8, 1.98285)],
}
PRINTED_CONSTANTS = {  # B1, B2, B3, C1, C2, C3 as the sheets print them
    "schott_n_fk51a": ("0.971247817", "0.216901417", "0.904651666", "0.004723020", "0.0153575612",
                      "168.68133000"),
    "schott_n_bak4": ("1.288346420", "0.132817724", "0.945395373", "0.007799806", "0.0315631177",
                     "105.96587500"),
    "schott_n_sk16": ("1.343177740", "0.241144399", "0.994317969", "0.007046873", "0.0229005000",
                     "92.75085260"),
    "schott_n_baf10": ("1.585149500", "0.143559385", "1.085212690", "0.009266813", "0.0424489805",
                      "105.61357300"),
    "schott_n_lak9": ("1.462319050", "0.344399589", "1.155083720", "0.007242702", "0.0243353131",
                     "85.46868680"),
    "schott_n_sf10": ("1.621539020", "0.256287842", "1.644475520", "0.012224146", "0.0595736775",
                     "147.46879300"),
    "schott_n_lasf44": ("1.788971050", "0.386758670", "1.305062430", "0.008725063", "0.0308085023",
                       "92.77438240"),
    "schott_n_lasf9": ("2.000295470", "0.298926886", "1.806918430", "0.012142602", "0.0538736236",
                      "156.53082900"),
    "schott_n_lasf31a": ("1.964850750", "0.475231259", "1.483601090", "0.009820602", "0.0344713438",
                        "110.73986300"),
    "schott_n_sf66": ("2.024597600", "0.470187196", "2.599704330", "0.014705323", "0.0692998276",
                     "161.81760100"),
}
PRINTED_DISPERSION = {  # n_d, n_F - n_C, nu_d, P_g,F, Delta P_g,F as the sheets print them
    "schott_n_bk7": ("1.51680", "0.008054", "64.17", "0.5349", "-0.0009"),
    "schott_n_f2": ("1.62005", "0.017020", "36.43", "0.5881", "0.0056"),
    "schott_n_sf11": ("1.78472", "0.030558", "25.68", "0.6156", "0.0150"),
    "schott_n_fk51a": ("1.48656", "0.005760", "84.47", "0.5359", "0.0342"),
    "schott_n_bak4": ("1.56883", "0.010162", "55.98", "0.5487", "-0.0010"),
    "schott_n_sk16": ("1.62041", "0.010285", "60.32", "0.5412", "-0.0011"),
    "schott_n_baf10": ("1.67003", "0.014222", "47.11", "0.5629", "-0.0016"),
    "schott_n_lak9": ("1.69100", "0.012631", "54.71", "0.5447", "-0.0071"),
    "schott_n_sf10": ("1.72828", "0.025524", "28.53", "0.6066", "0.0108"),
    "schott_n_lasf44": ("1.80420", "0.017294", "46.50", "0.5572", "-0.0084"),
    "schott_n_lasf9": ("1.85025", "0.026430", "32.17", "0.5934", "0.0037"),
    "schott_n_lasf31a": ("1.88300", "0.021663", "40.76", "0.5667", "-0.0085"),
    "schott_n_sf66": ("1.92286", "0.044199", "20.88", "0.6394", "0.0307"),
}
CATALOGUE = {  # SCHOTT's AGF (June 2025), "CD": B1, C1, B2, C2, B3, C3 and "LD": the range in um
    "schott_n_bk7": (("1.039612120E+00", "6.000698670E-03", "2.317923440E-01", "2.001791440E-02", "1.010469450E+00",
                     "1.035606530E+02"), ("3.00000E-01", "2.50000E+00")),
    "schott_n_f2": (("1.397570370E+00", "9.959061430E-03", "1.592014030E-01", "5.469317520E-02", "1.268654300E+00",
                    "1.192483460E+02"), ("3.65000E-01", "2.50000E+00")),
    "schott_n_sf11": (("1.737596950E+00", "1.318870700E-02", "3.137473460E-01", "6.230681420E-02", "1.898781010E+00",
                      "1.552362900E+02"), ("3.70000E-01", "2.50000E+00")),
    "schott_n_fk51a": (("9.712478170E-01", "4.723019950E-03", "2.169014170E-01", "1.535756120E-02", "9.046516660E-01",
                       "1.686813300E+02"), ("2.90000E-01", "2.50000E+00")),
    "schott_n_bak4": (("1.288346420E+00", "7.799806260E-03", "1.328177240E-01", "3.156311770E-02", "9.453953730E-01",
                      "1.059658750E+02"), ("3.34000E-01", "2.50000E+00")),
    "schott_n_sk16": (("1.343177740E+00", "7.046873390E-03", "2.411443990E-01", "2.290050000E-02", "9.943179690E-01",
                      "9.275085260E+01"), ("3.10000E-01", "2.50000E+00")),
    "schott_n_baf10": (("1.585149500E+00", "9.266812820E-03", "1.435593850E-01", "4.244898050E-02", "1.085212690E+00",
                       "1.056135730E+02"), ("3.50000E-01", "2.50000E+00")),
    "schott_n_lak9": (("1.462319050E+00", "7.242701560E-03", "3.443995890E-01", "2.433531310E-02", "1.155083720E+00",
                      "8.546868680E+01"), ("3.20000E-01", "2.50000E+00")),
    "schott_n_sf10": (("1.621539020E+00", "1.222414570E-02", "2.562878420E-01", "5.957367750E-02", "1.644475520E+00",
                      "1.474687930E+02"), ("3.80000E-01", "2.50000E+00")),
    "schott_n_lasf44": (("1.788971050E+00", "8.725062770E-03", "3.867586700E-01", "3.080850230E-02", "1.305062430E+00",
                        "9.277438240E+01"), ("3.34000E-01", "2.50000E+00")),
    "schott_n_lasf9": (("2.000295470E+00", "1.214260170E-02", "2.989268860E-01", "5.387362360E-02", "1.806918430E+00",
                       "1.565308290E+02"), ("3.70000E-01", "2.50000E+00")),
    "schott_n_lasf31a": (("1.964850750E+00", "9.820601550E-03", "4.752312590E-01", "3.447134380E-02", "1.483601090E+00",
                         "1.107398630E+02"), ("3.34000E-01", "2.50000E+00")),
    "schott_n_sf66": (("2.024597600E+00", "1.470532250E-02", "4.701871960E-01", "6.929982760E-02", "2.599704330E+00",
                      "1.618176010E+02"), ("3.90000E-01", "2.50000E+00")),
}
#: the lines' wavelengths in air (TIE-29, Tab. 1) for the sheets' rounded labels
LINES = {2325.4: 2325.42, 1970.1: 1970.09, 1529.6: 1529.582, 1060.0: 1060.0, 1014.0: 1013.98, 852.1: 852.11,
         706.5: 706.5188, 656.3: 656.2725, 643.8: 643.8469, 632.8: 632.8, 589.3: 589.2938, 587.6: 587.5618,
         546.1: 546.074, 486.1: 486.1327, 480.0: 479.9914, 435.8: 435.8343, 404.7: 404.6561, 365.0: 365.0146,
         334.1: 334.1478, 312.6: 312.5663}
NEW = tuple(PRINTED)
SCHOTT = tuple(CATALOGUE)


def _half(text):
    mant, _, exp = text.strip().lower().partition("e")
    return 0.5 * 10.0 ** (int(exp or 0) - len(mant.partition(".")[2]))


def _kappa(lam, tau, d_mm):
    return -lam * 1e-9 * math.log(tau) / (4 * math.pi * d_mm * 1e-3)


@pytest.mark.parametrize("glass", NEW)
def test_new_glasses_reproduce_every_printed_index(glass):
    """Every index the sheet prints, at TIE-29's line in air, to its last digit (|n − printed| ≤ 0.5·10⁻⁵); the
    printed range is the one ``info`` states; at the vacuum wavelengths the formula misses by more."""
    rows = [(LINES[lam], n) for lam, n in PRINTED[glass]]
    assert len(rows) >= 16
    lo, hi = M.info(glass)["range_nm"]
    assert all(lo <= lam <= hi for lam, _ in rows)
    for lam, n in rows:
        assert abs(M.index(glass, lam).real - n) <= 0.5e-5 * (1 + 1e-9), (glass, lam)
    assert max(abs(M.index(glass, lam * 1.00027).real - n) for lam, n in rows) > 1.5e-5  # 3 roundings
    assert M.info(glass)["indices_nm"] == (min(r[0] for r in PRINTED[glass]), max(r[0] for r in PRINTED[glass]))


@pytest.mark.parametrize("glass", SCHOTT)
def test_dispersion_as_printed(glass):
    """n_d, n_F − n_C, ν_d, P_g,F and ΔP_g,F (from SCHOTT's normal line, TIE-29 eq. (9)) to the sheet's printed digits,
    for all thirteen SCHOTT glasses; ``kind`` by TIE-29's rule (crown for ν_d > 50)."""
    d = M.dispersion(glass)
    for ours, printed in zip((d["nd"], d["nF_nC"], d["vd"], d["PgF"], d["dPgF"]), PRINTED_DISPERSION[glass]):
        assert abs(ours - float(printed)) <= _half(printed) * (1 + 1e-9), (glass, ours, printed)
    assert d["kind"] == ("crown" if float(PRINTED_DISPERSION[glass][2]) > 50 else "flint")
    assert data.OPTICAL_MATERIALS[glass]["nd"] == float(PRINTED_DISPERSION[glass][0])


@pytest.mark.parametrize("glass", NEW)
def test_new_constants_are_the_printed_ones(glass):
    spec = data.OPTICAL_MATERIALS[glass]
    for ours, printed in zip(tuple(spec["B"]) + tuple(spec["C"]), PRINTED_CONSTANTS[glass]):
        assert abs(ours - float(printed)) <= _half(printed) * (1 + 1e-12), (glass, ours, printed)


@pytest.mark.parametrize("glass", SCHOTT)
def test_constants_and_range_are_the_catalogues(glass):
    """All thirteen SCHOTT glasses: B, C to every digit of the AGF (the engine stores the catalogue's numbers, the
    sheets print them rounded) and the formula's range ("LD")."""
    spec = data.OPTICAL_MATERIALS[glass]
    cd, ld = CATALOGUE[glass]
    assert spec["B"] == tuple(float(cd[i]) for i in (0, 2, 4))
    assert spec["C"] == tuple(float(cd[i]) for i in (1, 3, 5))
    assert M.info(glass)["range_nm"] == (float(ld[0]) * 1000, float(ld[1]) * 1000)


@pytest.mark.parametrize("glass", NEW)
def test_new_kappa_from_the_printed_transmittance(glass):
    """κ at the sheet's wavelengths from the printed τᵢ of the thickness whose digits give κ more precisely (as for
    the EX2 glasses), reproduced exactly; the node's precision covers the other thickness's κ; κ > 0 over the range."""
    spec = data.OPTICAL_MATERIALS[glass]
    nodes = 0
    for line in spec["tau"].strip().splitlines():
        lam, t10, t25 = line.split()
        ok = [(t, d) for t, d in ((t25, 25.0), (t10, 10.0)) if t != "-" and 0 < float(t) < 1]
        if not ok:
            continue
        t, dmm = min(ok, key=lambda c: _half(c[0]) / (c[1] * float(c[0])))
        assert M.index(glass, float(lam)).imag == _kappa(float(lam), float(t), dmm)
        for t2, d2 in ok:
            assert M.interpolation_error(glass, float(lam))[1] >= abs(_kappa(float(lam), float(t2), d2)
                                                                      - _kappa(float(lam), float(t), dmm))
        nodes += 1
    assert nodes == M.info(glass)["nodes"][1] >= 17
    lo, hi = M.info(glass)["range_nm"]
    assert np.all(M.index(glass, np.linspace(lo, hi, 4001)).imag > 0)


@pytest.mark.parametrize("glass", NEW)
def test_new_internal_transmittance_at_every_printed_node(glass):
    """``internal_transmittance`` reproduces every printed τᵢ: the value its κ came from to round-off, the other
    thickness within the two roundings and the node's stated precision."""
    spec = data.OPTICAL_MATERIALS[glass]
    for line in spec["tau"].strip().splitlines():
        lam, t10, t25 = line.split()
        lam = float(lam)
        ok = [(t, d) for t, d in ((t25, 25.0), (t10, 10.0)) if t != "-" and 0 < float(t) < 1]
        if not ok:
            continue
        t_u, d_u = min(ok, key=lambda c: _half(c[0]) / (c[1] * float(c[0])))
        assert M.internal_transmittance(glass, lam, d_u) == pytest.approx(float(t_u), rel=1e-12)
        for t, d in ok:
            tau = M.internal_transmittance(glass, lam, d)
            dk = M.interpolation_error(glass, lam)[1]
            tol = _half(t) + float(t) * (4 * math.pi * d * 1e6 / lam * dk + (d / d_u) * _half(t_u) / float(t_u))
            assert abs(tau - float(t)) <= tol, (glass, lam, d, tau, t, tol)


#: the catalogue's tau_i(25 mm) that differ from the sheet's beyond the sheet's rounding (lambda nm: sheet, AGF)
DIFFERS = {"schott_n_sf11": {1970: ("0.920", "0.915"), 370: ("0.000", "0.002")},
           "schott_n_lasf9": {2500: ("0.600", "0.598"), 2325: ("0.710", "0.712"), 500: ("0.950", "0.945"),
                              460: ("0.900", "0.898")},
           "schott_n_lasf44": {380: ("0.790", "0.793"), 370: ("0.690", "0.685"), 365: ("0.620", "0.615"),
                               334: ("0.090", "0.088")}}


@pytest.mark.parametrize("glass", SCHOTT)
def test_catalogue_transmittance_within_the_stated_precision(glass):
    """SCHOTT's catalogue τᵢ(25 mm) (three decimals) at every node it shares with the sheet: the engine (the sheet's
    κ) reproduces it within half its last digit and the node's stated precision of κ, which covers the catalogue's κ
    where the two differ (the sheet rounded some values to two decimals: ``DIFFERS``, a sample checked by hand)."""
    spec = data.OPTICAL_MATERIALS[glass]
    sheet = {float(r.split()[0]): r.split()[1:] for r in spec["tau"].strip().splitlines()}
    n = 0
    for line in spec["tau25_catalogue"].strip().splitlines():
        lam, t = (float(v) for v in line.split())
        if lam not in sheet or not 0 < t < 1:
            continue
        lam_i = int(lam)
        if lam_i in DIFFERS.get(glass, {}):
            s, c = DIFFERS[glass][lam_i]
            assert sheet[lam][1] == s and f"{t:.3f}" == c
        dk = M.interpolation_error(glass, lam)[1]
        assert dk >= abs(M.index(glass, lam).imag - _kappa(lam, t, 25.0)) * (1 - 1e-12)
        tau = M.internal_transmittance(glass, lam, 25.0)  # |ln tau - ln t| <= 4 pi d dk / lam + the rounding of t
        assert abs(math.log(tau / t)) <= 4 * math.pi * 25e6 / lam * dk * (1 + 1e-9) + 0.0005 / t, (glass, lam, tau, t)
        n += 1
    assert n >= 15


def test_the_bench_list():
    """``lens_glasses``: fused silica and the thirteen SCHOTT glasses in the order of n_d, from 1.458 to 1.923, crowns
    and flints, each covering the bench's 400–700 nm; the designations' families; only fused silica without κ."""
    g = M.lens_glasses()
    assert [x["id"] for x in g] == list(M.LENS_GLASSES) and len(g) == 14 == len(set(M.LENS_GLASSES))
    nds = [x["dispersion"]["nd"] for x in g]
    assert nds == sorted(nds) and 1.458 < nds[0] < 1.459 and 1.9228 < nds[-1] < 1.9229
    assert max(np.diff(nds)) < 0.06
    assert {x["family"] for x in g} == {"SiO2", "FK", "BK", "BAK", "F", "SK", "BAF", "LAK", "SF", "LASF"}
    assert sum(x["dispersion"]["kind"] == "crown" for x in g) == 6
    for x in g:
        assert x["range_nm"][0] <= 400 and x["range_nm"][1] >= 700
        assert x["absorbs"] == (x["id"] != "sio2_malitson")
        assert x["maker"] == ("SCHOTT" if x["id"].startswith("schott_") else "Malitson 1965")
        assert is_t(x["family_name"]) and x["family_name"] == M.FAMILIES[x["family"]]
        R.Material(x["id"]).n(550.0)


@pytest.mark.parametrize("glass", NEW)
def test_registry_entries_of_the_new_glasses(glass, ru):
    """Each new glass is a ``core.data`` part with translatable texts; its validity states the printed range and the
    tolerance steps."""
    about = registry.about(f"core.data:{glass}")
    assert is_t(about["title"]) and is_t(about["validity"])
    v = data.DATASETS[glass]["validity"]
    assert v["a"]["plo"] == M.info(glass)["indices_nm"][0]
    assert "Tab. 3" in str(v) and "табл. 3" in ru(v)


# --- the model glass --------------------------------------------------------------------------------------------------
LD, LF, LC, LG = (M.LINES_NM[k] for k in ("d", "F", "C", "g"))
CORNERS = [(nd, vd, dp) for nd in R.ModelGlass.ND_RANGE for vd in R.ModelGlass.VD_RANGE
           for dp in R.ModelGlass.DPGF_RANGE]


@pytest.mark.parametrize("nd, vd, dp", CORNERS + [(1.5168, 64.17, 0.0), (1.7, 30.0, 0.0), (1.9, 21.0, 0.03)])
def test_model_glass_reproduces_nd_vd_and_pgf(nd, vd, dp):
    """n(λ_d) = n_d exactly (ω(λ_d) = 0), ν_d and P_g,F = 0.6438 − 0.001682 ν_d + ΔP_g,F to round-off; normal
    dispersion over 400–700 nm (n falls and curves upwards) on a fine grid, at every corner of the stated range."""
    m = R.ModelGlass(nd, vd, dPgF=dp)
    assert m.n(LD) == nd
    nF, nC, ng = m.n(LF), m.n(LC), m.n(LG)
    assert (nd - 1) / (nF - nC) == pytest.approx(vd, rel=1e-12)
    assert (ng - nF) / (nF - nC) == pytest.approx(0.6438 - 0.001682 * vd + dp, rel=1e-11)
    lam = np.linspace(400.0, 700.0, 3001)
    n = m.n(lam)
    assert np.all(np.diff(n) < 0) and np.all(np.diff(n, 2) > 0)
    assert np.all(m.dn(lam) < 0)
    assert m.idealised and not R.Material("schott_n_bk7").idealised and not R.AIR.idealised


def test_model_glass_law_by_a_second_solution():
    """Buchdahl's coefficients against a least-squares solution of the same conditions written in terms of the
    wavelength (numpy.linalg.lstsq on n_F − n_C, n_g − n_F with ω computed independently), and the derivative against
    a central difference."""
    m = R.ModelGlass(1.62, 36.4, dPgF=0.005)
    w = lambda lam: ((lam - 587.5618) * 1e-3) / (1 + 2.5 * (lam - 587.5618) * 1e-3)
    dfc = 0.62 / 36.4
    A = np.array([[w(LF) - w(LC), w(LF) ** 2 - w(LC) ** 2], [w(LG) - w(LF), w(LG) ** 2 - w(LF) ** 2]])
    b = np.array([dfc, (0.6438 - 0.001682 * 36.4 + 0.005) * dfc])
    nu = np.linalg.lstsq(A, b, rcond=None)[0]
    assert m.coefficients == pytest.approx(tuple(nu), rel=1e-12)
    for lam in (400.01, 486.1327, 550.0, 699.99):
        h = 1e-3  # a central difference: truncation ~ 1e-12 relative, rounding ~ 1e-9
        assert m.dn(lam) == pytest.approx((m.n(lam + h) - m.n(lam - h)) / (2 * h), rel=1e-8)
    assert m.group_index(550.0) == pytest.approx(m.n(550.0) - 550.0 * m.dn(550.0), rel=1e-15)


def test_model_glass_absorption():
    """No absorption by default; with τᵢ(10 mm) given, 10 mm of it transmits τᵢ at every wavelength (κ ∝ λ), as
    ``materials.internal_transmittance`` defines it."""
    assert R.ModelGlass(1.6, 40.0).kappa(550.0) == 0.0
    m = R.ModelGlass(1.6, 40.0, tau10=0.95)
    for lam in (400.0, 550.0, 700.0):
        assert math.exp(-4 * math.pi * m.kappa(lam) * 10e-3 / (lam * 1e-9)) == pytest.approx(0.95, rel=1e-14)
    sysm = R.System([R.Lens(0.0, math.inf, math.inf, 10.0, 5.0, m)])
    r = R.trace(sysm, 550.0, np.array([[0.0, 0.0, -1.0]]), np.array([[0.0, 0.0, 1.0]]))
    assert r.tau[0] == pytest.approx(0.95, rel=1e-12)


#: |n_model − n_SCHOTT| over 400–700 nm for a model glass of the real glass's own n_d, ν_d: with its own ΔP_g,F and
#: as a normal glass (ΔP_g,F = 0); measured 2026-12-04 (the bound a few per cent above the measured value)
MODEL_VS_REAL = {"schott_n_fk51a": (2.4e-5, 5.9e-4), "schott_n_bk7": (2.2e-5, 4.5e-5),
                 "schott_n_bak4": (4.9e-5, 8.0e-5), "schott_n_f2": (3.9e-5, 2.6e-4), "schott_n_sk16": (4.3e-5, 8.0e-5),
                 "schott_n_baf10": (7.5e-5, 1.5e-4), "schott_n_lak9": (5.5e-5, 3.4e-4),
                 "schott_n_sf10": (5.1e-5, 8.4e-4), "schott_n_sf11": (4.7e-5, 1.45e-3),
                 "schott_n_lasf44": (1.04e-4, 5.6e-4), "schott_n_lasf9": (1.1e-4, 2.04e-4),
                 "schott_n_lasf31a": (1.52e-4, 7.3e-4), "schott_n_sf66": (3.2e-4, 4.6e-3)}


@pytest.mark.parametrize("glass", SCHOTT)
def test_model_glass_against_the_real_glass(glass):
    """A model glass of a SCHOTT glass's own n_d and ν_d against SCHOTT's formula over 400–700 nm: with the glass's
    own ΔP_g,F and as a normal glass; the numbers of ``MODEL_VS_REAL`` (the model glass's statement in its docstring and
    the world's drawer). The model with the glass's own three numbers is always the closer."""
    d = M.dispersion(glass)
    lam = np.linspace(400.0, 700.0, 601)
    ref = M.index(glass, lam).real
    own = np.max(np.abs(R.ModelGlass(d["nd"], d["vd"], dPgF=d["dPgF"]).n(lam) - ref))
    normal = np.max(np.abs(R.ModelGlass(d["nd"], d["vd"]).n(lam) - ref))
    b_own, b_normal = MODEL_VS_REAL[glass]
    assert own <= b_own and normal <= b_normal, (glass, own, normal)
    assert own <= normal * (1 + 1e-9)


@pytest.mark.parametrize("kw", [dict(nd=1.29, vd=50.0), dict(nd=2.21, vd=30.0), dict(nd=1.5, vd=9.9),
                                dict(nd=1.5, vd=100.1), dict(nd=1.5, vd=60.0, dPgF=-0.021),
                                dict(nd=1.5, vd=60.0, dPgF=0.061), dict(nd=1.5, vd=60.0, tau10=0.0),
                                dict(nd=1.5, vd=60.0, tau10=1.01), dict(nd=float("nan"), vd=60.0),
                                dict(nd=1.5, vd=float("inf"))])
def test_model_glass_refusals(kw, ru):
    """Values outside the stated physical range are refused with ``glass.model_parameters`` and a translatable text;
    the stated range's ends are accepted (above); wavelengths outside 400–700 nm: ``material.out_of_range``."""
    with pytest.raises(ValueError) as e:
        R.ModelGlass(**kw)
    assert code_of(e.value) == "glass.model_parameters" and is_t(e.value.args[0])
    assert "ν_d" in ru(e.value.args[0])


def test_model_glass_refuses_a_dispersion_that_is_not_normal():
    """The construction's exact check (dn/dω < 0 and n'' > 0 at both ends of 400–700 nm, both linear in ω) cannot fail
    inside the stated range (``CORNERS`` above); with the range widened it refuses n_d 1.30, ν_d 100, ΔP_g,F −0.05,
    whose n curves the wrong way near 700 nm (found by a grid over the wider box)."""

    class Wide(R.ModelGlass):
        DPGF_RANGE = (-0.1, 0.1)

    Wide(1.30, 100.0, dPgF=-0.02)
    with pytest.raises(ValueError) as e:
        Wide(1.30, 100.0, dPgF=-0.05)
    assert code_of(e.value) == "glass.model_parameters"


def test_model_glass_wavelength_range(ru):
    m = R.ModelGlass(1.6, 40.0)
    for lam in (399.999, 700.001, np.array([500.0, 800.0])):
        for f in (m.n, m.dn, m.kappa):
            with pytest.raises(ValueError) as e:
                f(lam)
            assert code_of(e.value) == "material.out_of_range" and "нм" in ru(e.value.args[0])
    assert isinstance(m.n(500.0), float) and m.n(np.array([400.0, 700.0])).shape == (2,)


def test_a_lens_of_model_glass_is_traced():
    """A biconvex lens of the model glass of N-BK7's n_d and ν_d: the paraxial focal length (the engine's matrices)
    equals Gullstrand's with the model's index at each wavelength; the chromatic focal shift f_C − f_F follows the
    model's n_F − n_C; real rays cross the axis near the paraxial focus; ``info`` states the idealisation."""
    d = M.dispersion("schott_n_bk7")
    m = R.ModelGlass(d["nd"], d["vd"])
    sysm = R.System([R.Lens(0.0, 100.0, -100.0, 8.0, 25.0, m)])
    f = {}
    for k in ("C", "d", "F"):
        lam = M.LINES_NM[k]
        f[k] = RO.cardinal_points(sysm, lam)["efl"]
        assert f[k] == pytest.approx(RO.thick_lens_f(m.n(lam), 100.0, -100.0, 8.0), rel=1e-12)
    real = R.System([R.Lens(0.0, 100.0, -100.0, 8.0, 25.0, R.Material("schott_n_bk7"))])
    fr = {k: RO.cardinal_points(real, M.LINES_NM[k])["efl"] for k in ("C", "d", "F")}
    assert f["d"] == pytest.approx(fr["d"], rel=1e-13)  # the same n_d
    # the same n_F - n_C: the focal shift agrees to the thick lens's second-order term (measured 2.5e-5)
    assert (f["C"] - f["F"]) == pytest.approx(fr["C"] - fr["F"], rel=1e-4)
    P = np.array([[0.0, 0.5, -50.0]])
    D = np.array([[0.0, 0.0, 1.0]])
    r = R.trace(sysm, LD, P, D)
    z_cross = r.P[0, 2] - r.P[0, 1] / r.D[0, 1] * r.D[0, 2]
    cp = RO.cardinal_points(sysm, LD)
    assert z_cross == pytest.approx(cp["z_Fp"], abs=0.05)
    info = m.info()
    assert info["idealised"] and is_t(info["law"]) and is_t(info["idealisation"])
    assert info["coefficients"] == m.coefficients
