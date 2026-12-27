# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""AB4-b step E-DATA: the optical data of the school benches against their sources (the record:
``lfphys/sources/optics_data_2026-12-21.md``).

* soda-lime window glass (Rubin 1985): the formula's coefficients, his Table 2's n (the formula rounded to three
  decimals) at the rows the report's text layer reads, his clear glass's κ at every row (as transcribed) and the
  interpolation between them;
* BOROFLOAT 33 (SCHOTT): every printed index at its node, the brochure's three-decimal values by the interpolant,
  n_d, ν_e and n_F − n_C against the printed ones, the interpolation against a second interpolant;
* SCHOTT's filter glasses: the nodes, Bouguer–Lambert's law, the guaranteed values and edges, P_d against 2n/(n² + 1),
  the printed indices from the Sellmeier coefficients, the colour coordinates under illuminant A recomputed with the
  engine's colour-matching functions (a one-off check with the CIE's own tables, outside the repository, reproduced
  every printed x, y under D65 and A within 6·10⁻⁴: the record §4);
* acrylic (Beadie et al. 2015) and the plastic fibre CK-40 (AB3 step E-OPT;
  ``sources/materials_acrylic_2026-12-26.md``): the coefficients and the sheet's rows as printed, the makers' printed
  indices, the critical angles, the derivative;
* the polariser sheet: the three digitised curves against one pair k₁, k₂, the printed mean values, and Malus's law
  with real sheets in closed form against ``core.optics.polarization``;
* the colour chart: the nodes, the neutral patches, an identification of the 24 patches by their names, the refusals;
* the lamp lines: SCHOTT's spectral lines (TIE-29, Tab. 1: ``materials.LINES_NM``) against NIST's lines, the API,
  that no NIST intensity, code or reference key is reproduced.

Transcription (added by the response to review R-AB4b-DATA, S4): the tests above compare each table with itself; the
sources' own values are pinned here as quoted spot values (each source's printed text in the docstring or comment),
and each literal table's text by its digest, so that a change of a table cannot pass without the record's checks
being run again (``sources/optics_data_2026-12-21/make_literals.py`` regenerates the tables from the downloads).
"""

import hashlib
import json
import math
import re
from decimal import Decimal
from pathlib import Path

import numpy as np
import pytest
from scipy.interpolate import Akima1DInterpolator

from lfphys import registry
from lfphys.codes import code_of
from lfphys.core import data
from lfphys.core import data_optics as D
from lfphys.core.optics import materials as M
from lfphys.core.optics import polarization as P
from lfphys.core.optics import radiation
from lfphys.i18n import is_t, msgids
from lfphys.tools import colour


# --- soda-lime window glass (Rubin) ---------------------------------------------------------------------------------
def test_rubin_formula_as_printed():
    """Rubin's eq. (7), «n = 1.5130 - 0.003169λ² + 0.003962/λ²»: the coefficients and the index at a few lines."""
    spec = data.OPTICAL_MATERIALS["soda_lime_rubin"]
    assert spec["terms"] == ((1.5130, 0), (-0.003169, 2), (0.003962, -2))
    for lam in (310.0, 587.5618, 1000.0, 4600.0):
        u = lam / 1000.0
        assert M.index("soda_lime_rubin", lam).real == pytest.approx(1.5130 - 0.003169 * u * u + 0.003962 / (u * u),
                                                                     abs=1e-15)
    assert M.index("soda_lime_rubin", 587.5618).real == pytest.approx(1.52338, abs=1e-5)


#: Rubin's Table 2, column n, as the report's text layer reads it (rows 0.74 and 3.50 µm, where the formula's value
#: ends in a 5 at the fourth decimal, are left out)
RUBIN_TABLE2_N = {0.31: "1.554", 0.40: "1.537", 0.47: "1.530", 0.54: "1.526", 0.60: "1.523", 0.66: "1.521",
                  0.80: "1.517", 0.87: "1.516", 0.95: "1.515", 1.80: "1.504", 4.50: "1.449"}


def test_rubin_table2_n_is_the_formula_rounded():
    for lam_um, printed in RUBIN_TABLE2_N.items():
        assert f"{M.index('soda_lime_rubin', lam_um * 1000).real:.3f}" == printed


def test_rubin_kappa_nodes_and_ends():
    rows = [line.split() for line in data.SODA_LIME_RUBIN_CLEAR_K.strip().splitlines()]
    assert len(rows) == 106 and rows[0] == ["0.31", "4.996E-5"] and rows[-1] == ["4.60", "7.437E-4"]
    lam = np.array([float(Decimal(r[0]) * 1000) for r in rows])
    v = M.index("soda_lime_rubin", lam)
    assert np.array_equal(v.imag, np.array([float(r[1]) for r in rows]))
    assert M.info("soda_lime_rubin")["range_nm"] == (310.0, 4600.0)
    assert M.index("soda_lime_rubin", 400.0).imag == 2.047e-7  # the scan prints 2.047x10-7 (its text layer garbles it)


#: Rubin's Table 2, column «Clear», κ as the report's text layer reads it at rows across the range (the OCR's «1o» is
#: the printed «10»): 0.31 µm «4.996x1o- 5», 0.35 «1.118x1o- 6», 0.45 «1.925x1o- 7», 0.55 «2.200x1o- 7», 0.65
#: «8.371x1o-7», 1.00 «4.591x1o-6», 2.50 «6.324xlo-6», 3.00 «7.432xlo-5», 4.00 «1.060x10-4», 4.60 «7.437xl0-4»
RUBIN_KAPPA_PRINTED = {0.31: 4.996e-5, 0.35: 1.118e-6, 0.45: 1.925e-7, 0.55: 2.200e-7, 0.65: 8.371e-7,
                       1.00: 4.591e-6, 2.50: 6.324e-6, 3.00: 7.432e-5, 4.00: 1.060e-4, 4.60: 7.437e-4}


def test_rubin_kappa_spot_values_as_printed():
    for lam_um, k in RUBIN_KAPPA_PRINTED.items():
        assert M.index("soda_lime_rubin", lam_um * 1000).imag == k, lam_um


def test_rubin_kappa_between_nodes_within_the_stated_error():
    """PCHIP in ln κ against Akima's interpolant through the same nodes, at a quarter, a half and three quarters of every
    interval: within the module's estimate."""
    m = M._get("soda_lime_rubin")
    x, y = m.k_tab.x, m.k_tab.y
    aki = Akima1DInterpolator(x, y)
    for f in (0.25, 0.5, 0.75):
        pts = x[:-1] + f * np.diff(x)
        ours = M.index("soda_lime_rubin", pts).imag
        err = M.interpolation_error("soda_lime_rubin", pts)[1]
        assert np.all(np.abs(ours - np.exp(aki(pts))) <= err)


def test_soda_lime_absorption_of_a_mirror_glass():
    """The internal transmittance of 4 mm of Rubin's clear glass, a back-silvered mirror's single pass: exp(-4πκd/λ)
    with the tabulated κ (the green tint: the red and the near infrared absorbed more than the green)."""
    t = M.internal_transmittance("soda_lime_rubin", np.array([450.0, 550.0, 650.0, 1000.0]), 4.0)
    k = np.array([M.index("soda_lime_rubin", lam).imag for lam in (450.0, 550.0, 650.0, 1000.0)])
    assert np.allclose(t, np.exp(-4 * math.pi * k * 4e6 / np.array([450.0, 550.0, 650.0, 1000.0])), rtol=1e-14)
    assert t[1] > t[2] > t[3] and t[1] > t[0]
    assert 0.97 < t[1] < 0.99


# --- BOROFLOAT 33 ----------------------------------------------------------------------------------------------------
def test_borofloat_nodes_as_printed():
    rows = [line.split() for line in data.BOROFLOAT33_N.strip().splitlines()]
    lam = np.array([float(r[0]) for r in rows])
    n = M.index("schott_borofloat33", lam)
    assert np.array_equal(n.real, np.array([float(r[1]) for r in rows])) and np.all(n.imag == 0)
    # SCHOTT's page: «435.8 1.48015», «479.9 1.47676 (nF')», «546.1 1.47311(ne)», «589.3 1.47133», «643.8 1.46953
    # (nC')», «656.3 1.46916», «Refraction index (nd (λ587.6 nm)): 1.47140»
    for lam_nm, v in ((435.8, 1.48015), (479.9, 1.47676), (546.1, 1.47311), (589.3, 1.47133), (643.8, 1.46953),
                      (656.3, 1.46916), (587.6, 1.47140)):
        assert M.index("schott_borofloat33", lam_nm).real == v
    assert data.OPTICAL_MATERIALS["schott_borofloat33"]["nd"] == 1.47140


def test_borofloat_brochure_nodes_as_printed():
    """The brochure («BOROFLOAT® 33 – Optical Properties», 2021) outside the page's five-decimal range: «λ 248.3 296.7
    365.0 435.8 480.0 546.1 587.6 632.8 643.8 852.1 1014.0 1529.6 / n 1.525 1.504 1.489 1.480 1.477 1.473 1.471 1.470
    1.470 1.465 1.463 1.456» (248.3 nm «calculated value done by extrapolation», left out); these nodes carry the
    precision of their third decimal (half a unit, 5·10⁻⁴) in the interpolation estimate."""
    for lam_nm, v in ((296.7, 1.504), (365.0, 1.489), (852.1, 1.465), (1014.0, 1.463), (1529.6, 1.456)):
        assert M.index("schott_borofloat33", lam_nm).real == v
    err = M.interpolation_error("schott_borofloat33", np.array([300.0, 400.0, 700.0, 900.0, 1200.0, 1500.0]))[0]
    assert np.all(err >= 5e-4)
    assert np.all(M.interpolation_error("schott_borofloat33", np.array([500.0, 600.0]))[0] >= 5e-6)


def test_borofloat_nodes_carry_their_printed_precision():
    """The form ``table_n``: each node's precision is half a unit of its own printed last digit (5·10⁻⁴ for the
    brochure's three decimals, 5·10⁻⁶ for the page's five), the floor of its intervals' error estimate (for BOROFLOAT 33
    the leave-one-out estimate, 1.4·10⁻⁴ to 7.9·10⁻⁴, lies above that floor everywhere, so the rule is pinned here on
    the nodes themselves)."""
    rows = [line.split() for line in data.BOROFLOAT33_N.strip().splitlines()]
    q = M._get("schott_borofloat33").q_n
    assert list(q) == [5e-4 if len(r[1]) == 5 else 5e-6 for r in rows]
    assert np.all(M._get("schott_borofloat33").interval_errors()[0] >= np.maximum(q[:-1], q[1:]))


def test_borofloat_brochure_values_reproduced():
    """The brochure's three-decimal indices (June 2021) at the wavelengths where the page prints five decimals or
    none: the interpolant rounded to three decimals."""
    for lam_nm, v in ((435.8, "1.480"), (480.0, "1.477"), (546.1, "1.473"), (587.6, "1.471"), (632.8, "1.470"),
                      (643.8, "1.470")):
        assert f"{M.index('schott_borofloat33', lam_nm).real:.3f}" == v


def test_borofloat_abbe_number_and_dispersion():
    """ν_e = (n_e − 1)/(n_F' − n_C') = 65.44 from the printed indices against the printed 65.41 (the indices' fifth
    decimal allows ±0.13); n_F − n_C of the interpolant 72.0·10⁻⁴ against the printed 71.4·10⁻⁴: SCHOTT's two printed
    numbers disagree by 0.6·10⁻⁴ (more than the indices' rounding, 0.2·10⁻⁴; the record §2.2)."""
    ve = (1.47311 - 1) / (1.47676 - 1.46953)
    assert abs(ve - 65.41) <= 0.13
    L = M.LINES_NM
    nf_nc = (M.index("schott_borofloat33", L["F"]) - M.index("schott_borofloat33", L["C"])).real
    assert 71.9e-4 < nf_nc < 72.1e-4
    assert nf_nc - 71.4e-4 > 0.2e-4


def test_borofloat_normal_dispersion_and_second_interpolant():
    lam = np.linspace(296.7, 1529.6, 4001)
    n = M.index("schott_borofloat33", lam).real
    assert np.all(np.diff(n) < 0)
    m = M._get("schott_borofloat33")
    x = m.n_tab.x
    aki = Akima1DInterpolator(x, m.n_tab.y)
    for f in (0.25, 0.5, 0.75):
        pts = x[:-1] + f * np.diff(x)
        assert np.all(np.abs(M.index("schott_borofloat33", pts).real - aki(pts))
                      <= M.interpolation_error("schott_borofloat33", pts)[0])


def test_duran_nd_and_the_flask_band():
    """DURAN prints only n_d = 1.473; BOROFLOAT 33's 1.47140 lies 1.6·10⁻³ below it (the band a flask's wall takes)."""
    assert data.DURAN_ND["nd"] == 1.473 and data.DURAN_ND["printed"] == "1.473"
    assert data.DURAN_ND["nd"] - M.index("schott_borofloat33", 587.6).real == pytest.approx(1.6e-3, abs=1e-9)


# --- acrylic and the plastic fibre (AB3 step E-OPT; the record: sources/materials_acrylic_2026-12-26.md) -----------
def test_acrylic_coefficients_as_the_database_prints_them():
    """«coefficients: 2.1778 6.1209e-3 2 -1.5004e-3 4 2.3678e-2 -2 -4.2137e-3 -4 7.3417e-4 -6 -4.5042e-5 -8»,
    «wavelength_range: 0.42 1.62», «temperature: 293.25» (nk/Beadie.yml, sha256 b7175841d460e8b9...)."""
    spec = data.OPTICAL_MATERIALS["pmma_beadie2015"]
    printed = "2.1778 6.1209e-3 2 -1.5004e-3 4 2.3678e-2 -2 -4.2137e-3 -4 7.3417e-4 -6 -4.5042e-5 -8".split()
    assert [spec["terms"][0][0]] + [v for t in spec["terms"][1:] for v in t] == [float(v) for v in printed]
    assert spec["terms"][0][1] == 0 and spec["range_um"] == (0.42, 1.62)
    assert spec["temperature_C"] == pytest.approx(293.25 - 273.15, abs=1e-9)
    i = M.info("pmma_beadie2015")
    assert i["range_nm"] == (420.0, 1620.0) and i["interp_error_n"] == 0.0 and i["nodes"] == (0, 0)
    for lam in (419.9, 1620.1):
        with pytest.raises(ValueError) as e:
            M.index("pmma_beadie2015", lam)
        assert code_of(e.value) == "material.out_of_range"


def test_acrylic_index_against_the_makers_prints():
    """PASCO OS-8515C prints 1.497 (486 nm), 1.491 (589 nm), 1.489 (651 nm), LD 459 45 prints 1.49: this sample lies
    0.0012-0.0015 and 0.0025 higher; the design's values; the critical angles in the air and the group index."""
    n = lambda lam: M.index("pmma_beadie2015", lam).real
    for lam, printed, mine in ((486.0, 1.497, 1.4984), (589.0, 1.491, 1.4925), (651.0, 1.489, 1.4902)):
        assert n(lam) == pytest.approx(mine, abs=6e-5) and 0 < n(lam) - printed < 0.0016
    assert n(589.0) - 1.49 < 0.003 and n(635.0) == pytest.approx(1.4907, abs=6e-5)
    for line, crit in (("g", 41.705), ("d", 42.067), ("C", 42.153)):
        assert math.degrees(math.asin(1 / n(M.LINES_NM[line]))) == pytest.approx(crit, abs=6e-4), line
    assert math.degrees(math.asin(1 / n(635.0))) == pytest.approx(42.129, abs=6e-4)
    assert n(650.0) - 650.0 * M.dindex("pmma_beadie2015", 650.0).real == pytest.approx(1.5106, abs=6e-5)
    assert np.all(np.imag(M.index("pmma_beadie2015", np.linspace(420.0, 1620.0, 50))) == 0.0)  # not given: κ = 0


def test_acrylic_derivative_against_the_complex_step():
    spec = data.OPTICAL_MATERIALS["pmma_beadie2015"]
    for lam in np.linspace(421.0, 1619.0, 41):
        z = (lam + 1e-20j) / 1000.0
        n = np.sqrt(sum(c * z ** p for c, p in spec["terms"]))
        assert M.dindex("pmma_beadie2015", lam).real == pytest.approx(n.imag / 1e-20, rel=1e-11)
    assert M.dindex("pmma_beadie2015", 550.0).real == pytest.approx(-5.18982e-5, rel=1e-5)


def test_the_plastic_fibre_as_its_sheet_prints_it():
    """Mitsubishi CK-40, «Data Sheet Apr,3 2019»: the table's rows (quoted in ``core.data``)."""
    f = data.FIBRE_CK40
    assert f["core_diameter_um"] == (920.0, 980.0, 1040.0) and f["cladding_diameter_um"] == (940.0, 1000.0, 1060.0)
    assert (f["core_index"], f["na"], f["loss_db_per_km"], f["loss_nm"]) == (1.49, 0.5, 200.0, 650.0)
    assert (f["bend_radius_mm"], f["bend_loss_db"], f["bend_angle_deg"], f["temperature_C"]) == (25.0, 0.5, 90.0, 25.0)
    assert is_t(registry.about("core.data:fibre_ck40")["title"])


def test_the_texts_of_the_acrylic_and_of_the_fibre():
    """The Russian texts write every number with a decimal comma (rule 13; a file's name and a licence's version stay as
    they are); the acrylic's says at which wavelengths the other samples' tables were read: four hold 589 nm (1.4851,
    1.4867, 1.4918, 1.4928 by the record), the fifth begins at 600 nm (1.4868)."""
    path = Path(data.__file__).parents[1] / "locales" / "ru.json"
    ru = json.loads(path.read_text(encoding="utf8"))
    number = re.compile(r"\d\.\d")
    texts = [m for key in ("pmma_beadie2015", "fibre_ck40") for m in msgids(data.DATASETS[key])]
    assert sum(bool(number.search(m)) for m in texts) >= 4
    for m in texts:
        assert not number.search(ru[m].replace("CC0 1.0", "")), ru[m]
    v = str(data.DATASETS["pmma_beadie2015"]["validity"])
    assert "four other samples give 1.4851–1.4928 at 589 nm" in v and "begins at 600 nm, 1.4868 there" in v
    v = ru[v]
    assert "четырёх других образцов дают 1,4851–1,4928 при 589 нм" in v and "с 600 нм, — 1,4868" in v


@pytest.mark.parametrize("key", ["soda_lime_rubin", "schott_borofloat33", "pmma_beadie2015"])
def test_new_materials_are_datasets(key):
    e = registry.about(f"core.data:{key}")
    assert e["layer"] == "core" and is_t(e["title"]) and is_t(e["checked"])
    assert key in M.ids()
    assert M.info(key)["wavelength"] == "not stated by the source"


def test_power_form_derivative_against_the_complex_step():
    spec = data.OPTICAL_MATERIALS["soda_lime_rubin"]
    for lam in np.linspace(320.0, 4500.0, 41):
        z = (lam + 1e-20j) / 1000.0
        n = sum(c * z ** p for c, p in spec["terms"])
        assert M.dindex("soda_lime_rubin", lam).real == pytest.approx(n.imag / 1e-20, rel=1e-12)


# --- SCHOTT filter glasses -------------------------------------------------------------------------------------------
FILTERS = D.filter_glasses()


def test_the_four_filters():
    assert FILTERS == ("RG610", "VG9", "BG25", "GG495")
    assert {g: D.filter_glass(g)["d_ref_mm"] for g in FILTERS} == {"RG610": 3.0, "VG9": 1.0, "BG25": 1.0,
                                                                     "GG495": 3.0}


@pytest.mark.parametrize("g", FILTERS)
def test_filter_nodes_and_bouguer(g):
    rows = D._tau_rows(g)
    lam = np.array([r[0] for r in rows])
    tau = np.array([r[2] for r in rows])
    assert np.array_equal(D.filter_internal_transmittance(g, lam), tau)
    assert np.array_equal(D.filter_below_limit(g, lam), np.array([r[1] for r in rows]))
    d0 = D.filter_glass(g)["d_ref_mm"]
    assert np.allclose(D.filter_internal_transmittance(g, lam, 2 * d0), tau ** 2, rtol=1e-12, atol=0)
    assert np.all(D.filter_internal_transmittance(g, lam, 0.0) == 1.0)
    mid = lam[:-1] + 3.0
    v = D.filter_internal_transmittance(g, mid)
    assert np.all((v > 0) & (v < 1))
    assert np.allclose(D.filter_transmittance(g, mid, 2.0),
                       D.filter_glass(g)["Pd"] * D.filter_internal_transmittance(g, mid, 2.0), rtol=1e-15)


def test_filter_tables_start_at_the_sheets_first_row():
    """Every sheet's table starts at 200 nm (review S1: RG610 and GG495 print their rows 200-310 nm as «< 1,0E-05»
    and from 320 nm as «< 1,000E-05»; a parser reading only four-digit mantissas had dropped the first 12 rows)."""
    for g in FILTERS:
        assert D.filter_glass(g)["range_nm"] == (200.0, 1200.0), g
        assert len(D._tau_rows(g)) == 101, g
    for g in ("RG610", "GG495"):
        rows = {r[0]: r for r in D._tau_rows(g)}
        for lam in range(200, 320, 10):
            assert rows[lam][1] and rows[lam][3] == "1.0E-05", (g, lam)
        assert rows[320][3] == "1.000E-05"
        assert D.filter_below_limit(g, 300.0) and D.filter_internal_transmittance(g, 300.0) == 1e-5


#: SCHOTT's tables as printed («Internal transmittance τi at reference thickness», the collection's text layer,
#: decimal commas): RG610 «310 < 1,0E-05», «600 2,019E-01», «610 5,164E-01», «620 7,703E-01», «650 9,655E-01», «700
#: 9,817E-01», «1000 9,630E-01»; GG495 «480 2,765E-03», «490 2,183E-01», «500 7,321E-01», «510 9,185E-01», «520
#: 9,617E-01», «600 9,887E-01»; VG9 «450 1,170E-01», «480 4,290E-01», «500 6,130E-01», «520 6,980E-01», «530
#: 6,980E-01», «600 2,650E-01», «650 8,900E-02», «700 4,985E-02»; BG25 «300 1,400E-02», «350 8,870E-01», «400
#: 9,590E-01», «450 8,090E-01», «500 1,830E-01», «600 9,099E-04», «700 2,190E-01»
FILTER_TAU_PRINTED = {
    "RG610": {310: "< 1,0E-05", 600: "2,019E-01", 610: "5,164E-01", 620: "7,703E-01", 650: "9,655E-01",
              700: "9,817E-01", 1000: "9,630E-01"},
    "GG495": {480: "2,765E-03", 490: "2,183E-01", 500: "7,321E-01", 510: "9,185E-01", 520: "9,617E-01",
              600: "9,887E-01"},
    "VG9": {450: "1,170E-01", 480: "4,290E-01", 500: "6,130E-01", 520: "6,980E-01", 530: "6,980E-01",
            600: "2,650E-01", 650: "8,900E-02", 700: "4,985E-02"},
    "BG25": {300: "1,400E-02", 350: "8,870E-01", 400: "9,590E-01", 450: "8,090E-01", 500: "1,830E-01",
             600: "9,099E-04", 700: "2,190E-01"},
}

#: the Sellmeier coefficients as printed («B 1 = 1,2549», «C 1 = 9,761E-03 µm²», ...; RG610, GG495, VG9, BG25)
FILTER_SELLMEIER_PRINTED = {
    "RG610": (("1,2549", "0,0002", "0,7981"), ("9,761E-03", "2,8886E-01", "98,991")),
    "GG495": (("1,2863", "0,0012", "0,8815"), ("9,397E-03", "1,5104E-01", "106,389")),
    "VG9": (("0,3483", "1,0034", "34,8247"), ("1,326E-02", "1,2265E-02", "5797,735")),
    "BG25": (("0,8738", "0,3772", "1,1188"), ("9,601E-03", "1,1147E-02", "145,493")),
}


def _comma(text):
    return float(text.lstrip("< ").replace(",", "."))


@pytest.mark.parametrize("g", FILTERS)
def test_filter_spot_values_as_printed(g):
    for lam, text in FILTER_TAU_PRINTED[g].items():
        assert D.filter_internal_transmittance(g, float(lam)) == _comma(text), (g, lam, text)
        assert D.filter_below_limit(g, float(lam)) == text.startswith("<"), (g, lam)
    B, C = FILTER_SELLMEIER_PRINTED[g]
    rec = D.filter_glass(g)
    assert rec["B"] == tuple(_comma(v) for v in B) and rec["C"] == tuple(_comma(v) for v in C)


def test_filter_below_limit_between_nodes_and_without_glass():
    """RG610 prints «560 < 1,000E-05» and «570 2,118E-05»: inside 560-570 nm the interpolated value leans on a bound
    (True), inside 570-580 nm it does not (False); with no glass (d = 0) nothing is a bound (review N6)."""
    assert D.filter_below_limit("RG610", 565.0) and not D.filter_below_limit("RG610", 575.0)
    assert D.filter_below_limit("RG610", 565.0, 3.0) and not D.filter_below_limit("RG610", 565.0, 0.0)
    assert D.filter_internal_transmittance("RG610", 565.0, 0.0) == 1.0
    assert np.array_equal(D.filter_below_limit("RG610", np.array([565.0, 575.0]), np.array([0.0, 3.0])),
                          np.array([False, False]))
    with pytest.raises(ValueError):
        D.filter_below_limit("RG610", 565.0, -1.0)


def test_filter_below_limit_reads_both_nodes_of_an_interval(monkeypatch):
    """The four sheets' tables only rise out of their bounds between 200 and 1200 nm (a bound on an interval's left
    node); a falling edge, a bound on the right node only, is the other half of the rule: a synthetic sheet."""
    rec = dict(D.FILTER_GLASSES["VG9"], tau="500 5.000E-01\n510 2.000E-03\n520 <1.000E-05\n530 <1.000E-05\n")
    monkeypatch.setitem(D.FILTER_GLASSES, "TEST", rec)
    monkeypatch.setitem(D._FILTERS, "TEST", D._Filter("TEST"))
    assert list(D.filter_below_limit("TEST", np.array([505.0, 510.0, 515.0, 520.0, 525.0]))) == [False, False, True,
                                                                                              True, True]
    assert D.filter_internal_transmittance("TEST", 520.0) == 1e-5


@pytest.mark.parametrize("g", ["VG9", "BG25"])
def test_filter_guaranteed_values(g):
    """«Spectral values guaranteed» of the bandpass sheets (VG9: «τi (450 nm) ≤ 0,21», «τi (514 nm) ≥ 0,67», ...)."""
    for lam, op, v in D.filter_glass(g)["guaranteed"]:
        t = D.filter_internal_transmittance(g, lam)
        assert (t <= float(v)) if op == "≤" else (t >= float(v)), (g, lam, op, v, t)


@pytest.mark.parametrize("g", ["RG610", "GG495"])
def test_longpass_edges(g):
    """RG610 «λi 0,5 = 610 nm ± 6 nm», «λs (τi,U = 1E-05) = 530 nm», «λp (τi,L = 0,94) = 690 nm» (GG495: 495 ± 6,
    430, 0.92 at 560) at the reference thickness 3 mm: the interpolated τᵢ crosses 0.5 within the tolerance, is at its
    bound at λs and passes at least τi,L at λp."""
    rec = D.filter_glass(g)
    lam0, tol = rec["edge_half"]
    lam = np.linspace(lam0 - 30, lam0 + 30, 6001)
    t = D.filter_internal_transmittance(g, lam)
    cross = lam[np.argmax(t >= 0.5)]
    assert abs(cross - lam0) <= tol
    tu, ls = rec["edge_blocked"]
    assert D.filter_internal_transmittance(g, ls) <= tu and D.filter_below_limit(g, ls)
    tl, lp = rec["edge_passed"]
    assert D.filter_internal_transmittance(g, lp) >= tl


@pytest.mark.parametrize("g", FILTERS)
def test_reflection_factor_and_indices(g):
    """P_d = 2n_d/(n_d² + 1) (SCHOTT's eq. 2) to the printed three decimals with n_d from the Sellmeier coefficients (the
    printed n_d of RG610 and GG495 has two decimals only, 1.51 and 1.52: their bands of P contain the printed P_d); the
    Sellmeier coefficients reproduce every printed index within their range to its printed decimals."""
    rec = D.filter_glass(g)
    printed = {k: (lam, v) for k, lam, v in rec["n_printed"]}
    n = D.filter_index(g, 587.6)
    assert f"{2 * n / (n * n + 1):.3f}" == f"{rec['Pd']:.3f}"
    v = printed["d"][1]
    h = 0.5 * 10.0 ** -len(v.split(".")[1])
    band = [2 * x / (x * x + 1) for x in (float(v) + h, float(v) - h)]
    assert min(band) - 5e-4 <= rec["Pd"] <= max(band) + 5e-4
    lo, hi = rec["sellmeier_nm"]
    checked = 0
    for k, (lam, v) in printed.items():
        if lo <= lam <= hi:
            dec = len(v.split(".")[1])
            assert f"{D.filter_index(g, lam):.{dec}f}" == v, (g, k, lam, v)
            checked += 1
    assert checked >= 2
    assert D.filter_reflection_factor(g) == rec["Pd"]
    assert abs(D.filter_reflection_factor(g, 587.6) - rec["Pd"]) < 0.0015


@pytest.mark.parametrize("g", FILTERS)
def test_filter_colour_under_illuminant_a(g):
    """The printed colour coordinates under illuminant A at 1, 2 and 3 mm recomputed from τ = P_d τᵢ^(d/d_ref): A is
    Planck's radiator at 2856 K (``core.optics.radiation``), the colour-matching functions the engine's fit
    (``tools.colour``, Wyman et al., its stated error up to 0.022 per function): x, y within 0.006, Y within 0.2 +
    0.5 %. With the CIE's own tables the same computation gives every printed x, y under D65 and A within 6·10⁻⁴ (a
    one-off run outside the repository, the CIE's tables being CC BY-SA: the record §4)."""
    rec = D.filter_glass(g)
    lam = np.arange(380.0, 781.0)
    lo, hi = rec["range_nm"]
    m = (lam >= lo) & (lam <= hi)
    S = radiation.planck_lambda(lam * 1e-9, 2856.0)
    cm = colour.cmfs(lam)
    for j, d in enumerate(rec["colour_mm"]):
        tau = np.zeros_like(lam)
        tau[m] = D.filter_transmittance(g, lam[m], d)
        X, Y, Z = (np.sum(S * tau * cm[:, i]) for i in range(3))
        Yn = np.sum(S * cm[:, 1])
        pr = rec["colour"]["A"]
        assert abs(X / (X + Y + Z) - float(pr["x"][j])) < 0.006
        assert abs(Y / (X + Y + Z) - float(pr["y"][j])) < 0.006
        assert abs(100 * Y / Yn - float(pr["Y"][j])) < 0.2 + 0.005 * float(pr["Y"][j])


def test_filter_interpolation_error_against_a_second_interpolant():
    """ln τᵢ by PCHIP against Akima's interpolant through the same nodes at the middle of every interval away from the
    detection limit: within the stated estimate."""
    for g in FILTERS:
        f = D._filter(g)
        aki = Akima1DInterpolator(f.lam, np.log(f.tau))
        mid = f.lam[:-1] + 5.0
        ok = ~D.filter_below_limit(g, mid)
        ours = np.log(D.filter_internal_transmittance(g, mid[ok]))
        assert np.all(np.abs(ours - aki(mid[ok])) <= D.filter_interpolation_error(g, mid[ok]) + 1e-12), g


def test_filter_refusals():
    with pytest.raises(ValueError) as e:
        D.filter_internal_transmittance("RG610", 190.0)  # below the sheet's first row, 200 nm
    assert code_of(e.value) == "material.out_of_range"
    with pytest.raises(ValueError) as e:
        D.filter_index("RG610", 500.0)  # below the Sellmeier range 580-2330 nm
    assert code_of(e.value) == "material.out_of_range"
    with pytest.raises(ValueError):
        D.filter_glass("BG12")
    with pytest.raises(ValueError):
        D.filter_internal_transmittance("VG9", 550.0, -1.0)


# --- the polariser sheet ---------------------------------------------------------------------------------------------
SHEET = "knight_hn38r"


def test_polariser_three_curves_one_pair():
    lam = np.arange(400.0, 759.0)
    t = D.polariser_transmittances(SHEET, lam)
    assert np.max(np.abs(t["single"] ** 2 - (t["parallel"] + t["crossed"]) / 2)) < 1.1e-3
    k1, k2 = D.polariser_principal(SHEET, lam)
    assert np.allclose((k1 + k2) / 2, t["single"], rtol=1e-12) and np.allclose(k1 * k2, t["crossed"], rtol=1e-10)
    assert np.all((k1 > k2) & (k2 > 0) & (k1 < 1))


#: an independent reading of the sheet's vector drawing (review R-AB4b-DATA, ``out/polariser.txt``: the reviewer's own
#: digitiser): single and crossed transmittance of unpolarised light at 400, 450, 550, 633, 700, 758 nm
POLARISER_INDEPENDENT = {400.0: (0.1574, 6.800e-4), 450.0: (0.3803, 1.024e-3), 550.0: (0.3922, 2.106e-5),
                         633.0: (0.3757, 2.016e-5), 700.0: (0.3990, 3.299e-5), 758.0: (0.4320, 1.511e-4)}


def test_polariser_against_an_independent_reading():
    """The single curve within 2·10⁻⁴ (the drawing's line width is 0.2 %: 2·10⁻³) and the crossed one within 1 %
    of a second digitisation by other hands."""
    for lam, (ts, tc) in POLARISER_INDEPENDENT.items():
        t = D.polariser_transmittances(SHEET, lam)
        assert abs(t["single"] - ts) <= 2e-4 and abs(t["crossed"] / tc - 1) <= 0.01, lam


def test_polariser_printed_values_are_the_curves_means():
    """The sheet prints «Transmission single pass: 38%», «double pass, parallel: 30%», «crossed: 0.033%»: the curves'
    means over 400-750 nm, 38.3 %, 29.6 %, 0.0337 %."""
    lam = np.arange(400.0, 751.0)
    t = D.polariser_transmittances(SHEET, lam)
    assert round(100 * t["single"].mean()) == 38 and round(100 * t["parallel"].mean()) == 30
    assert abs(t["crossed"].mean() / 0.00033 - 1) < 0.03


def test_malus_with_real_sheets_against_the_closed_form():
    """Unpolarised light through two sheets at an angle θ: T = ((k₁² + k₂²) cos²θ + 2k₁k₂ sin²θ)/2 in closed form,
    against ``core.optics.polarization`` (density matrices through partial polarisers); and a third sheet at 45°
    between crossed ones."""
    k1, k2 = D.polariser_principal(SHEET, 632.8)
    for th in np.radians([0.0, 15.0, 45.0, 60.0, 90.0]):
        rho = P.unpolarised()
        for alpha in (0.0, th):
            J = P.polariser(alpha, k1, k2)
            rho = J @ rho @ J.conj().T
        closed = ((k1 ** 2 + k2 ** 2) * math.cos(th) ** 2 + 2 * k1 * k2 * math.sin(th) ** 2) / 2
        assert np.trace(rho).real == pytest.approx(closed, rel=1e-12)
    rho = P.unpolarised()
    for alpha in np.radians([0.0, 45.0, 90.0]):
        J = P.polariser(alpha, k1, k2)
        rho = J @ rho @ J.conj().T
    # three sheets at 0°, 45°, 90° in Mueller form (each a diattenuator): T = s³ − d²√(k₁k₂), s = (k₁ + k₂)/2,
    # d = (k₁ − k₂)/2 (1/8 for ideal sheets); and the same by Jones vectors over an unpolarised pair of states
    s, d = (k1 + k2) / 2, (k1 - k2) / 2
    assert np.trace(rho).real == pytest.approx(s ** 3 - d * d * math.sqrt(k1 * k2), rel=1e-12)
    tot = 0.0
    for e in np.eye(2, dtype=complex) / math.sqrt(2):
        v = e
        for alpha in np.radians([0.0, 45.0, 90.0]):
            v = P.polariser(alpha, k1, k2) @ v
        tot += float(np.vdot(v, v).real)
    assert np.trace(rho).real == pytest.approx(tot, rel=1e-12)
    assert 0.04 < np.trace(rho).real < 0.125


def test_polariser_refusals():
    with pytest.raises(ValueError) as e:
        D.polariser_principal(SHEET, 380.0)
    assert code_of(e.value) == "material.out_of_range"
    with pytest.raises(ValueError):
        D.polariser_principal("polaroid_hn22", 550.0)


# --- the colour chart ------------------------------------------------------------------------------------------------
def test_chart_patches_and_nodes():
    names = D.chart_patches()
    assert len(names) == 24 and names[0] == "dark skin" and names[18] == "white 9.5" and names[-1] == "black 2"
    rows = {int(r.split()[0]): [float(v) for v in r.split()[1:]] for r in D.COLORCHECKER_SG_LIU.strip().splitlines()}
    assert sorted(rows) == [19, 20, 21, 22, 23, 24, 33, 34, 35, 36, 37, 38, 47, 48, 49, 50, 51, 52, 61, 62, 63, 64,
                            65, 66]
    lam = np.array(D.CHART_NM)
    for nm in names:
        num = D.chart_patch_number(nm)
        assert np.array_equal(D.chart_reflectance(nm, lam), np.array(rows[num]))
        v = D.chart_reflectance(nm, np.linspace(400, 700, 301))
        assert np.all((v >= 0) & (v <= 1))


def test_chart_neutrals_and_primaries():
    """The neutral patches are flat from 450 to 700 nm (within 15 % of their mean) and ordered by their Munsell value; the red patch reflects the
    red and not the blue, the blue patch the opposite."""
    lam = np.linspace(450, 700, 26)
    means = []
    for nm in ("white 9.5", "neutral 8", "neutral 6.5", "neutral 5", "neutral 3.5", "black 2"):
        r = D.chart_reflectance(nm, lam)
        assert np.ptp(r) / r.mean() < 0.15
        means.append(r.mean())
    assert all(a > b for a, b in zip(means, means[1:]))
    assert D.chart_reflectance("red", 650) > 0.5 > 0.06 > D.chart_reflectance("red", 450)
    assert D.chart_reflectance("blue", 450) > 0.3 > D.chart_reflectance("blue", 650)
    with pytest.raises(ValueError) as e:
        D.chart_reflectance("red", 750.0)
    assert code_of(e.value) == "material.out_of_range"
    with pytest.raises(ValueError):
        D.chart_reflectance("scarlet", 500.0)


#: Liu et al.'s workbook («database for spectral estimation.xlsx», sheet «Spectral_SG140»), each classic patch's SG
#: number and its cells at 450, 550 and 650 nm rounded to the module's four decimals (read from the workbook by the
#: response to review R-AB4b-DATA,
#: ``reviews/archive/2026-12-22_internal_AB4-engine-optics-data/response_checks/chart_spots.py``, not from the module)
CHART_WORKBOOK = {
    "dark skin": (19, "0.0409", "0.0712", "0.1857"), "light skin": (20, "0.189", "0.2447", "0.5754"),
    "blue sky": (21, "0.3103", "0.1577", "0.1419"), "foliage": (22, "0.0401", "0.1513", "0.086"),
    "blue flower": (23, "0.3797", "0.1798", "0.258"), "bluish green": (24, "0.3524", "0.4357", "0.15"),
    "orange": (33, "0.044", "0.1985", "0.5808"), "purplish blue": (34, "0.391", "0.0866", "0.0889"),
    "moderate red": (35, "0.0973", "0.0673", "0.5438"), "purple": (36, "0.1222", "0.034", "0.1243"),
    "yellow green": (37, "0.0605", "0.5186", "0.2865"), "orange yellow": (38, "0.046", "0.4317", "0.5901"),
    "blue": (47, "0.301", "0.0348", "0.0332"), "green": (48, "0.053", "0.3124", "0.0803"),
    "red": (49, "0.0335", "0.0311", "0.6612"), "yellow": (50, "0.0537", "0.6212", "0.7091"),
    "magenta": (51, "0.2707", "0.0795", "0.7174"), "cyan": (52, "0.3379", "0.1527", "0.0582"),
    "white 9.5": (61, "0.8492", "0.8765", "0.8782"), "neutral 8": (62, "0.5424", "0.5432", "0.536"),
    "neutral 6.5": (63, "0.3523", "0.3453", "0.3413"), "neutral 5": (64, "0.19", "0.1906", "0.1842"),
    "neutral 3.5": (65, "0.0986", "0.0984", "0.094"), "black 2": (66, "0.0337", "0.0327", "0.0314"),
}


def test_chart_spot_values_as_in_the_workbook():
    """Each patch's SG number (rows 2-5, columns E-J of the SG: 14 (row - 1) + column) and three of its cells."""
    assert tuple(CHART_WORKBOOK) == D.chart_patches()
    for nm, (num, *vals) in CHART_WORKBOOK.items():
        assert D.chart_patch_number(nm) == num, nm
        assert np.array_equal(D.chart_reflectance(nm, np.array([450.0, 550.0, 650.0])),
                              np.array([float(v) for v in vals])), nm


def _chart_lab():
    """CIELAB (CIE 1976) of the 24 patches under a 6504 K Planck source (``core.optics.radiation``) with the engine's
    colour-matching functions, relative to the perfect diffuser, 400-700 nm (the measurement's range)."""
    lam = np.arange(400.0, 701.0)
    E = radiation.planck_lambda(lam * 1e-9, 6504.0)
    cm = colour.cmfs(lam)
    W = np.array([np.sum(E * cm[:, i]) for i in range(3)])

    def f(t):
        return np.where(t > (6 / 29) ** 3, np.cbrt(t), t / (3 * (6 / 29) ** 2) + 4 / 29)

    out = {}
    for nm in D.chart_patches():
        fx, fy, fz = f(np.array([np.sum(E * D.chart_reflectance(nm, lam) * cm[:, i]) for i in range(3)]) / W)
        a, b = 500 * (fx - fy), 200 * (fy - fz)
        out[nm] = (116 * fy - 16, math.hypot(a, b), math.degrees(math.atan2(b, a)) % 360.0)
    return out


def _between(h, lo, hi):
    """h lies on the hue circle on the way from lo to hi (counter-clockwise)."""
    return 0.0 < (h - lo) % 360.0 < (hi - lo) % 360.0


def test_chart_patches_identified_by_their_names():
    """An identification of the 24 patches that needs no other chart's data (BabelColor's spectra, used for the
    record's identification, may not be reproduced): what each name says, in CIELAB under a 6504 K source. The
    neutrals are achromatic (C* < 3) and carry their Munsell value V in their name: L* = 10 V within 3 (a rough
    approximation of the Munsell value scale, here off by up to 2.5; adjacent neutrals lie 13-17 apart). The six colours of the third row
    run round the hue circle as red, yellow, green, cyan, blue, magenta; each other colour lies between the two its name
    names (orange between red and yellow, orange yellow between orange and yellow, yellow green and foliage between
    yellow and green, bluish green between green and cyan, blue sky between cyan and blue, purple between blue and
    magenta, moderate red between magenta and orange, the skins between red and orange); the moderate red is less
    chromatic than the red, light skin lighter than dark skin, foliage darker than yellow green, and of the three blues
    (blue, purplish blue, blue flower) each next one lighter and less chromatic; blue sky lies nearer cyan than blue
    flower (a violet blue) does. Every swap of two names breaks at least one of these conditions (the response to
    review R-AB4b-DATA: ``reviews/archive/2026-12-22_internal_AB4-engine-optics-data/response_checks/chart_swaps.py``)."""
    assert _name_conditions_broken(_chart_lab()) == []


def _name_conditions_broken(lab):
    """The conditions of ``test_chart_patches_identified_by_their_names`` that the CIELAB values ``lab`` (name -> (L*,
    C*, h)) break."""
    L = {k: v[0] for k, v in lab.items()}
    C = {k: v[1] for k, v in lab.items()}
    h = {k: v[2] for k, v in lab.items()}
    bad = []
    for nm, v in (("white 9.5", 9.5), ("neutral 8", 8.0), ("neutral 6.5", 6.5), ("neutral 5", 5.0),
                  ("neutral 3.5", 3.5), ("black 2", 2.0)):
        if not (C[nm] < 3.0 and abs(L[nm] - 10 * v) < 3.0):
            bad.append(("neutral", nm))
    bad += [("chromatic", nm) for nm in D.chart_patches()[:18] if not C[nm] > 15.0]
    ring = ("red", "yellow", "green", "cyan", "blue", "magenta")
    bad += [("ring", b) for a, b, c in zip(ring, ring[1:] + ring[:1], ring[2:] + ring[:2])
            if not _between(h[b], h[a], h[c])]
    for nm, lo, hi in (("orange", "red", "yellow"), ("orange yellow", "orange", "yellow"),
                       ("yellow green", "yellow", "green"), ("foliage", "yellow", "green"),
                       ("bluish green", "green", "cyan"), ("blue sky", "cyan", "blue"), ("purple", "blue", "magenta"),
                       ("moderate red", "magenta", "orange"), ("dark skin", "red", "orange"),
                       ("light skin", "red", "orange")):
        if not _between(h[nm], h[lo], h[hi]):
            bad.append(("hue", nm))
    for name, ok in (("moderate red", C["moderate red"] < C["red"]),
                     ("skins", L["light skin"] > L["dark skin"] + 15), ("foliage", L["yellow green"] > L["foliage"]),
                     ("blues L", L["blue"] < L["purplish blue"] < L["blue flower"]),
                     ("blue sky", _between(h["blue sky"], h["cyan"], h["blue flower"])),
                     ("blues C", C["blue"] > C["purplish blue"] > C["blue flower"])):
        if not ok:
            bad.append(("order", name))
    return bad


# --- lamp lines ------------------------------------------------------------------------------------------------------
def _nearest(element, lam):
    """The component nearest lam among the element's kept lines (350-800 nm)."""
    return min((c for ln in D.lamp_lines(element, 350.0, 800.0) for c in ln["components"]), key=lambda c: abs(c - lam))


def test_schott_lines_are_nists_lines():
    """TIE-29's spectral lines (``materials.LINES_NM``, in air) against NIST's lines of the same atoms: i, h, g, e
    (Hg), d, r (He), C (H) within 1.6 pm of a printed line or component; D (Na) the mean of the D doublet; F (H) inside
    the span of H-β's three printed components (486.12786-486.13615 nm: TIE-29's F is a reading of its fine
    structure)."""
    L = M.LINES_NM
    for key, el in (("i", "Hg"), ("e", "Hg"), ("g", "Hg"), ("h", "Hg"), ("d", "He"), ("r", "He"), ("C", "H")):
        assert abs(_nearest(el, L[key]) - L[key]) <= 1.6e-3, key
    d1, d2 = _nearest("Na", 589.6), _nearest("Na", 589.0)
    assert (d1, d2) == (589.5924, 588.995)
    assert abs((d1 + d2) / 2 - L["D"]) <= 1.5e-4  # 589.2937 against TIE-29's 589.2938
    hb = D.lamp_lines("H", 486.0, 486.2)
    assert len(hb) == 1 and len(hb[0]["components"]) == 3
    assert min(hb[0]["components"]) < L["F"] < max(hb[0]["components"])


#: the Handbook's «Strong Lines» pages, the wavelengths in Å as printed (air): Hg «4046.563», «4358.328», «5460.735»,
#: «5769.598», «5790.663»; Na «5889.950», «5895.924»; He «5875.6148» (and its components «5875.6404», «5875.9663»),
#: «6678.1517», «7065.1771»; H «6562.8518» (and «6562.7110», «6562.7248»), «4861.3615»; Ne «6328.1646» (the He-Ne line)
LINES_PRINTED = {"Hg": ("4046.563", "4358.328", "5460.735", "5769.598", "5790.663"), "Na": ("5889.950", "5895.924"),
                 "He": ("5875.6148", "6678.1517", "7065.1771"), "H": ("6562.8518", "4861.3615")}


def test_lamp_lines_spot_values_as_printed():
    for el, texts in LINES_PRINTED.items():
        got = {ln["text"]: ln for ln in D.lamp_lines(el, 350.0, 800.0)}
        for t in texts:
            assert t in got and got[t]["lambda_nm"] == float(Decimal(t) / 10), (el, t)
    he_d = [ln for ln in D.lamp_lines("He") if ln["text"] == "5875.6148"][0]
    assert he_d["components"] == (587.56148, 587.56404, 587.59663) and he_d["strength"] == "strong"
    ha = D.lamp_lines("H", 656.0, 656.5)
    assert len(ha) == 1 and ha[0]["components"] == (656.2711, 656.27248, 656.28518)
    assert D.LASERS["he_ne"]["lambda_text"] == "6328.1646 Å (air)" and D.LASERS["he_ne"]["lambda_nm"] == 632.81646


def test_lamp_lines_reproduce_no_nist_intensities_codes_or_references():
    """NIST's Standard Reference Data may not be reproduced without permission (the record §1): each kept row holds
    only wavelengths (Å as printed) and this project's class."""
    for el, text in D.LAMP_LINES.items():
        for row in text.strip().splitlines():
            a, cls, *others = row.split()
            assert cls in D.LINE_CLASSES and Decimal(a) > 3500 and all(abs(Decimal(o) - Decimal(a)) < 1 for o in others)
    for ln in D.lamp_lines("He", 350.0, 800.0):
        assert set(ln) == {"lambda_nm", "text", "strength", "components", "spectrum"}


def test_lamp_lines_api():
    hg = D.lamp_lines("Hg")
    assert [ln["text"] for ln in hg] == ["4046.563", "4339.223", "4347.494", "4358.328", "5460.735", "5769.598",
                                        "5790.663"]
    assert [ln["text"] for ln in D.lamp_lines("Hg", min_class="strong")] == ["4046.563", "4358.328", "5460.735"]
    assert [ln["text"] for ln in D.lamp_lines("Hg", 350.0, 380.0)] == ["3650.153", "3654.836", "3663.279"]
    na = D.lamp_lines("Na")
    assert [(ln["lambda_nm"], ln["strength"]) for ln in na] == [(588.995, "strong"), (589.5924, "strong")]
    for el in D.LAMP_SPECTRA:
        lines = D.lamp_lines(el, 350.0, 800.0)
        assert lines and all(350.0 <= ln["lambda_nm"] <= 800.0 for ln in lines)
        assert [ln["lambda_nm"] for ln in lines] == sorted(ln["lambda_nm"] for ln in lines)
        assert all(ln["spectrum"] == D.LAMP_SPECTRA[el] for ln in lines)
    with pytest.raises(ValueError) as e:
        D.lamp_lines("Hg", 300.0, 500.0)
    assert code_of(e.value) == "material.out_of_range"
    with pytest.raises(ValueError) as e:
        D.lamp_lines("Hg", 600.0, 500.0)  # an empty range: its own message (review N4)
    assert code_of(e.value) is None and "empty" in str(e.value)
    for bad in ("Cd", "Ne"):
        with pytest.raises(ValueError):
            D.lamp_lines(bad)
    with pytest.raises(ValueError):
        D.lamp_lines("Hg", min_class="weak")


def test_lasers():
    assert D.LASERS["ld_471791"]["lambda_nm"] == 635.0 and D.LASERS["ld_471792"]["lambda_nm"] == 635.0
    assert D.LASERS["ld_471791"]["polarisation_ratio"] == 100.0
    assert D.LASERS["he_ne"]["lambda_nm"] == 632.81646


# --- the module's record ---------------------------------------------------------------------------------------------
@pytest.mark.parametrize("part", sorted(D.DATASETS))
def test_datasets_are_parts_of_the_catalogue(part):
    e = registry.about(f"core.data_optics:{part}")
    assert e["layer"] == "core" and e["kind"] == "data" and e["basis"]
    assert all(is_t(e[k]) for k in ("title", "statement", "validity", "checked"))


#: sha256 (first 16 hex digits) of each literal table's text as checked against its source (2026-12-22: SCHOTT's
#: tables, the polariser's curves, the chart's rows and the lamp lines regenerated from the downloads by
#: ``sources/optics_data_2026-12-21/make_literals.py`` identical to these; Rubin's κ by ``rubin_check.py``; BOROFLOAT
#: 33's indices against the page and the brochure, the record §2.2). A change of a table must run those checks again
#: and then update its digest here.
TABLE_DIGESTS = {
    "RG610_TAU": "2f3fda2c489de91b", "VG9_TAU": "845a7b06cff035cc", "BG25_TAU": "5735efb478056d39",
    "GG495_TAU": "b51780ac9c8953ad", "KNIGHT_HN38R_T": "b8ce03eef55fdd90", "COLORCHECKER_SG_LIU": "e1f9d1567947a61a",
    "LAMP_LINES": "144e4eed838da421", "FILTER_GLASSES": "32344dbb9d7fb59e", "SODA_LIME_RUBIN_CLEAR_K": "621ae97335b3c880",
    "BOROFLOAT33_N": "2547f217a4097cf8",
}


def _digest(obj):
    return hashlib.sha256(repr(obj).encode("utf-8")).hexdigest()[:16]


def test_the_tables_are_the_checked_ones():
    got = {k: _digest(getattr(data if hasattr(data, k) else D, k)) for k in TABLE_DIGESTS}
    assert got == TABLE_DIGESTS
