# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Optical constants of real, dispersive materials: the complex refractive index n + i kappa (kappa >= 0, the engine's
time factor e^{-i omega t}) at a wavelength, in each source's own reference (below: in air for the SCHOTT glasses),
computed from the measured data of ``lfphys.core.data`` (each material is a ``DATASETS`` entry there, with its source
and how it was checked; the record of the checks is ``lfphys/sources/materials_2026-11-18.md``).

The forms, each as its source writes it (lambda in micrometres inside the formulas, in nanometres at the interface):

* SCHOTT's Sellmeier formula (the glass data sheets): n^2 - 1 = sum_i B_i lambda^2 / (lambda^2 - C_i);
  kappa from the sheet's internal transmittance tau_i of a sample of thickness d (25 or 10 mm, whichever printed value
  gives kappa more precisely, ``_schott_kappa``): tau_i = exp(-4 pi kappa d / lambda), so kappa = -lambda ln(tau_i) /
  (4 pi d), interpolated between the sheet's wavelengths;
* the Sellmeier formula of Dodge (MgF2) and Malitson (fused silica): n^2 - 1 = sum_i A_i lambda^2 / (lambda^2 -
  lambda_i^2), kappa = 0 in their ranges;
* a formula in powers of lambda, n = sum c_i lambda^p_i (``power``: Rubin's simplified Herzberger form for soda-lime
  window glass, 1985), kappa from a table of the source (PCHIP in ln kappa, as below); a table of n alone as a maker
  prints it (``table_n``: SCHOTT's BOROFLOAT 33, five decimals in the visible and three outside it; each node's
  precision its own printed digit), kappa = 0 (AB4-b step E-DATA, ``lfphys/sources/optics_data_2026-12-21.md``);
* a formula in powers of lambda for the square, n^2 = sum c_i lambda^p_i (``power_n2``: acrylic after Beadie et al.
  2015, the database's «formula 3»), kappa = 0: not known to be zero but not given by the source, so what passes
  through it is an upper bound (AB3 step E-OPT, ``lfphys/sources/materials_acrylic_2026-12-26.md``);
* tabulated n and kappa (films and metals): a shape-preserving piecewise cubic Hermite interpolant (PCHIP: the
  weighted harmonic mean of the neighbouring slopes at interior nodes and the one-sided three-point formula at the
  ends, as described by Moler, Numerical Computing with MATLAB, §3.4, after Fritsch and Carlson) in lambda, applied to
  ln kappa (to kappa itself where a table has kappa = 0). Each node is reproduced exactly; between nodes the
  interpolant is monotone where the data are, so kappa stays >= 0. Its error between two nodes is estimated as the
  largest of the leave-one-out errors (each node interpolated from all the others: the spacing there doubles) of the
  six nodes around the interval, and not below half a unit of the last digit the source prints for the two nodes (for
  SCHOTT's kappa: of the printed tau_i, d kappa = lambda d tau / (4 pi d tau)); ``interpolation_error`` gives it at a
  wavelength, ``info`` its largest value over the range. Tested against a second shape-aware interpolant (Akima's)
  between the nodes from 0.2 to 2.5 um; the largest excess elsewhere is aluminium's L edge near 17 nm (1.8 times the
  estimate).

``dispersion`` gives n_d, n_F - n_C, the Abbe number nu_d = (n_d - 1)/(n_F - n_C), the relative partial dispersion
P_g,F = (n_g - n_F)/(n_F - n_C) and its deviation Delta P_g,F from SCHOTT's normal line P_g,F = 0.6438 - 0.001682 nu_d
(TIE-29, eq. (9)) at the lines of TIE-29's Tab. 1 (``LINES_NM``, in air); ``lens_glasses`` lists the glasses of the
school lens bench (EX3 step E-L4, the owner's decision of 2026-12-04): fused silica and thirteen SCHOTT glasses with
n_d from 1.4866 to 1.9229 (``LENS_GLASSES``). A glass that is not in the data (a "model glass" of a chosen n_d and
nu_d) is a declared medium, ``core.optics.rays.ModelGlass``, not a material of this module.

``internal_transmittance`` is tau_i = exp(-4 pi kappa d / lambda) of a path of length d through the material (the
data sheets' quantity, reflections at the faces excluded). ``dindex`` is the derivative d(n + i kappa)/d lambda (per nm, in the same wavelength), exact for the formulas and for the interpolant (the
derivative of the cubic, kappa' = kappa (ln kappa)'), as ``interfaces.group_delay`` needs it. Outside a material's
range a coded refusal ``material.out_of_range``.

The wavelength and the reference medium are each source's own. The SCHOTT glasses' indices are relative to air at
room temperature and normal pressure and lambda is the wavelength in air (SCHOTT, TIE-29: "The refractive index data
given in the data sheets are measured relative to the refractive index measured in air"; the printed indices are
reproduced at the air wavelengths of TIE-29's Tab. 1 and missed by up to 7e-5 at the vacuum ones, tests): what a
boundary between glass and air in air needs, with air n = 1. For the other materials lambda and the reference are as
the refractiveindex.info database gives them, not checked in their papers (Rubin's report and SCHOTT's BOROFLOAT 33
pages do not say either); air against vacuum changes n and lambda by about (n_air - 1) = 2.7e-4 of their values
(``info``: ``wavelength``).
"""

from __future__ import annotations

import math
import re
from decimal import Decimal

import numpy as np

from lfphys.codes import coded
from lfphys.core import data
from lfphys.i18n import T

ABOUT = {
    "layer": "core", "kind": "data",
    "title": T("Optical constants of real materials (glasses, crystals, films, metals)"),
    "statement": T("The complex refractive index n + iκ of real, dispersive materials at a wavelength: thirteen "
                   "SCHOTT glasses from fluorine crown to lanthanum dense flint, N-FK51A, N-BK7, N-BAK4, N-F2, "
                   "N-SK16, N-BAF10, N-LAK9, N-SF10, N-SF11, N-LASF44, N-LASF9, N-LASF31A and N-SF66 (SCHOTT's "
                   "Sellmeier formula, relative to air at the wavelength in air; κ from the internal transmittance), "
                   "MgF₂ and fused silica (Dodge's and Malitson's Sellmeier formulas), MgF₂, SiO₂ and Ta₂O₅ films, "
                   "gold, silver and aluminium (measured tables, interpolated by a shape-preserving cubic), soda-lime "
                   "window glass (Rubin's formula in powers of λ, κ of his clear glass), SCHOTT's borosilicate glass "
                   "BOROFLOAT 33 (its printed indices, interpolated) and acrylic (Beadie's formula, no κ); the "
                   "derivative dn/dλ for group delays; the internal transmittance τᵢ = exp(−4πκd/λ) of a path through "
                   "the material; the dispersion at SCHOTT's spectral lines (n_d, the Abbe number ν_d, the relative "
                   "partial dispersion P_g,F and its deviation from SCHOTT's normal line); each material's range, "
                   "temperature, source and the check made."),
    "validity": T("each material within its stated range and at its stated temperature, as the source measured it (a "
                  "film's constants depend on its preparation); between the nodes of a table within the interpolation "
                  "error the module states"),
    "basis": [T("the datasets of lfphys.core.data (one entry per material, with its source)"),
              "Moler, Numerical Computing with MATLAB (SIAM, 2004), §3.4 (pchip, after Fritsch & Carlson, SIAM J. "
              "Numer. Anal. 17, 238 (1980))"],
    "conflicts": [],
}


# --- the forms -----------------------------------------------------------------------------------------------------
def sellmeier_schott(lam_um, B, C):
    """SCHOTT's form: n = sqrt(1 + sum B_i lambda^2 / (lambda^2 - C_i)), lambda in um, C_i in um^2."""
    l2 = np.asarray(lam_um, float) ** 2
    return np.sqrt(1.0 + sum(b * l2 / (l2 - c) for b, c in zip(B, C)))


def sellmeier_lambda(lam_um, A, L):
    """Dodge's and Malitson's form: n = sqrt(1 + sum A_i lambda^2 / (lambda^2 - lambda_i^2)), lambda, lambda_i in um."""
    l2 = np.asarray(lam_um, float) ** 2
    return np.sqrt(1.0 + sum(a * l2 / (l2 - li * li) for a, li in zip(A, L)))


def power_series(lam_um, terms):
    """A dispersion formula in powers of lambda (um): n = sum c_i lambda^p_i over the (c_i, p_i) of ``terms``; Rubin's
    simplified Herzberger form for window glass is ((1.5130, 0), (-0.003169, 2), (0.003962, -2))."""
    u = np.asarray(lam_um, float)
    return sum(c * u ** p for c, p in terms)


def power_series_n2(lam_um, terms):
    """n = sqrt(sum c_i lambda^p_i) over the (c_i, p_i) of ``terms`` (lambda in um): acrylic after Beadie et al."""
    return np.sqrt(power_series(lam_um, terms))


def _dsellmeier(lam_um, coef, poles):
    """dn/dlambda (per um) of n^2 - 1 = sum a_i lambda^2/(lambda^2 - p_i): dn/dlambda = -(1/n) sum a_i p_i lambda /
    (lambda^2 - p_i)^2."""
    lam = np.asarray(lam_um, float)
    l2 = lam * lam
    n = np.sqrt(1.0 + sum(a * l2 / (l2 - p) for a, p in zip(coef, poles)))
    return -sum(a * p * lam / (l2 - p) ** 2 for a, p in zip(coef, poles)) / n


class Pchip:
    """Shape-preserving piecewise cubic Hermite interpolant through (x, y), x strictly increasing (the slopes as Moler
    describes them, §3.4): ``__call__`` and ``derivative`` for x within [x0, xN]."""

    def __init__(self, x, y):
        x = np.asarray(x, float)
        y = np.asarray(y, float)
        if x.ndim != 1 or len(x) < 2 or len(x) != len(y) or not np.all(np.diff(x) > 0):
            raise ValueError("Pchip: x must be strictly increasing, with as many y")
        self.x, self.y = x, y
        h = np.diff(x)
        delta = np.diff(y) / h
        n = len(x)
        d = np.zeros(n)
        if n == 2:
            d[:] = delta[0]
        else:
            k = np.flatnonzero(np.sign(delta[:-1]) * np.sign(delta[1:]) > 0) + 1
            w1 = 2 * h[k] + h[k - 1]
            w2 = h[k] + 2 * h[k - 1]
            d[k] = (w1 + w2) / (w1 / delta[k - 1] + w2 / delta[k])
            d[0] = self._end(h[0], h[1], delta[0], delta[1])
            d[-1] = self._end(h[-1], h[-2], delta[-1], delta[-2])
        self.d = d
        self.c = (3 * delta - 2 * d[:-1] - d[1:]) / h
        self.b = (d[:-1] - 2 * delta + d[1:]) / h ** 2

    @staticmethod
    def _end(h1, h2, del1, del2):
        """The non-centred, shape-preserving three-point formula at an end."""
        d = ((2 * h1 + h2) * del1 - h1 * del2) / (h1 + h2)
        if np.sign(d) != np.sign(del1):
            return 0.0
        if np.sign(del1) != np.sign(del2) and abs(d) > abs(3 * del1):
            return 3 * del1
        return d

    def _locate(self, u):
        u = np.asarray(u, float)
        k = np.clip(np.searchsorted(self.x, u, side="right") - 1, 0, len(self.x) - 2)
        return u, k, u - self.x[k]

    def __call__(self, u):
        u, k, s = self._locate(u)
        out = self.y[k] + s * (self.d[k] + s * (self.c[k] + s * self.b[k]))
        at = np.searchsorted(self.x, u)  # a node is reproduced exactly (not through the cubic's rounding)
        hit = (at < len(self.x)) & (self.x[np.minimum(at, len(self.x) - 1)] == u)
        return np.where(hit, self.y[np.minimum(at, len(self.x) - 1)], out)

    def derivative(self, u):
        u, k, s = self._locate(u)
        return self.d[k] + s * (2 * self.c[k] + 3 * s * self.b[k])


def _leave_one_out(x, y):
    """|y_i - P_{-i}(x_i)| at every interior node (P_{-i} the interpolant without node i); the ends get their
    neighbours' values."""
    e = np.zeros(len(x))
    for i in range(1, len(x) - 1):
        keep = np.r_[0:i, i + 1:len(x)]
        e[i] = abs(y[i] - Pchip(x[keep], y[keep])(x[i]))
    if len(x) > 2:
        e[0], e[-1] = e[1], e[-2]
    return e


def _half_unit(text: str) -> float:
    """Half a unit of the last digit of a printed number ("1.523846" -> 5e-7, "1.2399E-04" -> 5e-9)."""
    mant, _, exp = text.strip().lower().partition("e")
    dec = len(mant.partition(".")[2])
    return 0.5 * 10.0 ** (int(exp or 0) - dec)


def _column_precision(column) -> np.ndarray:
    """Half a unit of the last printed digit of each entry of a table's column; an exact zero printed as "0" (no
    decimals: Gao's Ta2O5 kappa) gets the finest precision printed in the column."""
    q = np.array([_half_unit(v) for v in column])
    plain = np.array(["." not in v and "e" not in v.lower() for v in column])
    if plain.any() and (~plain).any():
        q[plain] = q[~plain].min()
    return q


def _um_to_nm(v) -> float:
    """A wavelength printed in micrometres (a source's text, or a float of ``core.data`` written as a decimal literal)
    in nanometres, rounded once from the exact decimal: 1000 * float("2.00146") is 2001.4599999999998, so a material's
    documented end, 2001.46 nm, would lie outside its range (review EX2, R2-E F3)."""
    return float(Decimal(v if isinstance(v, str) else repr(float(v))) * 1000)


WINDOW = 3  # the error estimate of an interval takes the leave-one-out errors of WINDOW nodes on each side


# --- the materials -------------------------------------------------------------------------------------------------
class _Material:
    """One material: n and kappa as functions of lambda (nm), their derivatives, the range and the record."""

    def __init__(self, key, spec):
        self.key, self.spec = key, spec
        form = spec["form"]
        self.form = form
        self.n_tab = self.k_tab = None
        self.k_log = False
        self.q_n = self.q_k = None  # half a unit of the printed last digit at each node
        if form == "schott":
            self.range_nm = tuple(_um_to_nm(v) for v in spec["range_um"])
            lam, kap, _, qk = _schott_kappa(spec)
            self._set_kappa(lam, kap)
            self.q_k = qk
        elif form in ("sellmeier", "power_n2"):
            self.range_nm = tuple(_um_to_nm(v) for v in spec["range_um"])
        elif form == "power":
            self.range_nm = tuple(_um_to_nm(v) for v in spec["range_um"])
            if spec.get("k_table"):
                text = [line.split() for line in spec["k_table"].strip().splitlines()]
                lam = np.array([_um_to_nm(r[0]) for r in text])
                if (lam[0], lam[-1]) != self.range_nm:
                    raise ValueError(f"{key}: the kappa table must span the formula's range")
                self._set_kappa(lam, [float(r[1]) for r in text])
                self.q_k = _column_precision([r[1] for r in text])
        elif form == "table_n":
            text = [line.split() for line in spec["n_table"].strip().splitlines()]
            lam = np.array([float(r[0]) for r in text])
            self.range_nm = (float(lam[0]), float(lam[-1]))
            self.n_tab = Pchip(lam, [float(r[1]) for r in text])
            self.q_n = np.array([_half_unit(r[1]) for r in text])
        elif form == "table":
            text = [line.split() for line in spec["table"].strip().splitlines()]
            rows = np.array([[float(v) for v in r] for r in text])
            lam = np.array([_um_to_nm(r[0]) for r in text])
            self.range_nm = (float(lam[0]), float(lam[-1]))
            self.n_tab = Pchip(lam, rows[:, 1])
            self._set_kappa(lam, rows[:, 2])
            self.q_n, self.q_k = (_column_precision([r[c] for r in text]) for c in (1, 2))
        else:
            raise ValueError(f"unknown form {form!r}")

    def _set_kappa(self, lam, kap):
        kap = np.asarray(kap, float)
        if np.any(kap < 0):
            raise ValueError(f"{self.key}: a negative kappa in the table")
        self.k_log = bool(np.all(kap > 0))
        self.k_tab = Pchip(lam, np.log(kap) if self.k_log else kap)
        self.k_nodes = (np.asarray(lam, float), kap)

    def check(self, lam_nm):
        lam = np.asarray(lam_nm, float)
        lo, hi = self.range_nm
        bad = ~((lam >= lo) & (lam <= hi))
        if np.any(bad):
            x = float(lam[bad].flat[0])
            raise coded(ValueError(T("{material}: λ = {lam} nm lies outside its data, {lo}–{hi} nm",
                                     material=self.key, lam=x, lo=lo, hi=hi)), "material.out_of_range")
        return lam

    def n(self, lam):
        if self.form == "schott":
            return sellmeier_schott(lam / 1000.0, self.spec["B"], self.spec["C"])
        if self.form == "sellmeier":
            return sellmeier_lambda(lam / 1000.0, self.spec["A"], self.spec["L"])
        if self.form == "power":
            return power_series(lam / 1000.0, self.spec["terms"])
        if self.form == "power_n2":
            return power_series_n2(lam / 1000.0, self.spec["terms"])
        return self.n_tab(lam)

    def dn(self, lam):
        if self.form == "schott":
            return _dsellmeier(lam / 1000.0, self.spec["B"], self.spec["C"]) / 1000.0
        if self.form == "sellmeier":
            return _dsellmeier(lam / 1000.0, self.spec["A"], [li * li for li in self.spec["L"]]) / 1000.0
        if self.form == "power":
            u = np.asarray(lam, float) / 1000.0
            return sum(c * p * u ** (p - 1) for c, p in self.spec["terms"] if p != 0) / 1000.0
        if self.form == "power_n2":
            u = np.asarray(lam, float) / 1000.0
            return sum(c * p * u ** (p - 1) for c, p in self.spec["terms"] if p != 0) / (2.0 * self.n(lam)) / 1000.0
        return self.n_tab.derivative(lam)

    def kappa(self, lam):
        if self.k_tab is None:
            return np.zeros_like(lam)
        v = self.k_tab(lam)
        out = np.exp(v) if self.k_log else np.maximum(v, 0.0)
        x, kap = self.k_nodes  # a node gives its tabulated kappa exactly (not exp(ln kappa) with its rounding)
        at = np.minimum(np.searchsorted(x, lam), len(x) - 1)
        return np.where(x[at] == lam, kap[at], out)

    def dkappa(self, lam):
        if self.k_tab is None:
            return np.zeros_like(lam)
        if self.k_log:
            return np.exp(self.k_tab(lam)) * self.k_tab.derivative(lam)
        return self.k_tab.derivative(lam)

    def loo(self):
        """Leave-one-out errors (n, kappa) at the nodes of the tables (None for a formula)."""
        if not hasattr(self, "_loo"):
            en = _leave_one_out(self.n_tab.x, self.n_tab.y) if self.n_tab is not None else None
            if self.k_tab is not None:
                lam, kap = self.k_nodes
                if self.k_log:
                    ek = np.zeros(len(lam))
                    for i in range(1, len(lam) - 1):
                        keep = np.r_[0:i, i + 1:len(lam)]
                        ek[i] = abs(kap[i] - math.exp(Pchip(lam[keep], np.log(kap[keep]))(lam[i])))
                    if len(lam) > 2:
                        ek[0], ek[-1] = ek[1], ek[-2]
                else:
                    ek = _leave_one_out(lam, kap)
            else:
                ek = None
            self._loo = (en, ek)
        return self._loo

    def interval_errors(self):
        """The error estimate of every interval between nodes, (n, kappa): the largest leave-one-out error of the
        WINDOW nodes on each side and half a unit of the printed last digit of its two nodes (None for a formula)."""
        if not hasattr(self, "_ivl"):
            out = []
            for e, q in zip(self.loo(), (self.q_n, self.q_k)):
                if e is None:
                    out.append(None)
                    continue
                m = len(e) - 1
                iv = np.array([e[max(0, i - WINDOW + 1):i + WINDOW + 1].max() for i in range(m)])
                if q is not None:
                    iv = np.maximum(iv, np.maximum(q[:-1], q[1:]))
                out.append(iv)
            self._ivl = tuple(out)
        return self._ivl


def _schott_kappa(spec):
    """(lambda nm, kappa, thickness mm, half a unit of kappa's precision) at the sheet's wavelengths: kappa = -lambda
    ln(tau_i)/(4 pi d) from the printed tau_i (strictly between 0 and 1) of the thickness, 10 or 25 mm, that gives kappa
    more precisely: the precision is half a unit of tau_i's last printed digit, d kappa = lambda d tau / (4 pi d tau),
    so a thick sample's small, coarsely printed tau_i (N-BK7 at 300 nm: tau_i(25 mm) = 0.05, 3.3 % in kappa) gives way
    to the thin one's (0.29, 1.4 %; review EX2, R2-E F9); at equal precision 25 mm. Where both are printed the node's
    precision is not taken below the difference of the two kappas: the sheets' two values disagree beyond their
    rounding at some wavelengths (N-SF11 at 380 nm: tau_i 0.430 (10 mm) and 0.120 (25 mm), kappa 0.49 % apart against
    roundings of 0.14 % and 0.35 %). Where SCHOTT's catalogue (``spec["tau25_catalogue"]``: the AGF's tau_i(25 mm) to
    three decimals, EX3 E-L4) gives a value strictly between 0 and 1 at a node, the node's precision is not taken below
    the difference of its kappa and the sheet's: the sheets round some values to two decimals (N-SF11 at 1970 nm:
    0.920 on the sheet, 0.915 in the catalogue; at 370 nm 0.000 and 0.002)."""
    cat = {}
    for line in spec.get("tau25_catalogue", "").strip().splitlines():
        lnm, t = line.split()
        if 0.0 < float(t) < 1.0:
            cat[float(lnm)] = -float(lnm) * 1e-9 * math.log(float(t)) / (4 * math.pi * 25e-3)
    lam, kap, dmm, q = [], [], [], []
    for line in spec["tau"].strip().splitlines():
        lnm, t10, t25 = line.split()
        cand = []
        for t, d in ((t25, 25.0), (t10, 10.0)):
            if t != "-" and 0.0 < float(t) < 1.0:
                cand.append((float(lnm) * 1e-9 * _half_unit(t) / (4 * math.pi * d * 1e-3 * float(t)), d,
                             -float(lnm) * 1e-9 * math.log(float(t)) / (4 * math.pi * d * 1e-3)))
        if not cand:
            continue
        qk, d, k = min(cand, key=lambda c: c[0])  # the first (25 mm) at equal precision
        if len(cand) == 2:
            qk = max(qk, abs(cand[0][2] - cand[1][2]))
        if float(lnm) in cat:
            qk = max(qk, abs(k - cat[float(lnm)]))
        lam.append(float(lnm))
        kap.append(k)
        dmm.append(d)
        q.append(qk)
    order = np.argsort(lam)
    return tuple(np.array(v)[order] for v in (lam, kap, dmm, q))


_CACHE: dict[str, _Material] = {}


def ids() -> tuple[str, ...]:
    """The materials' ids (their ``core.data`` DATASETS keys)."""
    return tuple(data.OPTICAL_MATERIALS)


def _get(material: str) -> _Material:
    if material not in data.OPTICAL_MATERIALS:
        raise ValueError(T("unknown material {material}; the known ones: {known}", material=repr(material),
                           known=list(data.OPTICAL_MATERIALS)))
    m = _CACHE.get(material)
    if m is None:
        m = _CACHE[material] = _Material(material, data.OPTICAL_MATERIALS[material])
    return m


def _out(v):
    return complex(v) if np.ndim(v) == 0 else v


def index(material: str, lam_nm):
    """The complex refractive index n + i kappa (kappa >= 0) at the wavelength lam_nm (nm; a number or an array) in the
    material's own reference (review EX2, R2-E F6): for the SCHOTT glasses lam_nm is the wavelength in air and n is
    relative to air (``info(...)["wavelength"] == "air"``); for the others as the database gives them (module
    docstring). A group delay from these indices takes air's group index (``interfaces.group_delay``, ng_ref).
    Outside the material's range a coded ValueError ``material.out_of_range``."""
    m = _get(material)
    lam = m.check(lam_nm)
    return _out(m.n(lam) + 1j * m.kappa(lam))


def dindex(material: str, lam_nm):
    """d(n + i kappa)/d lambda per nm at lam_nm (exact for the formulas and for the interpolant)."""
    m = _get(material)
    lam = m.check(lam_nm)
    return _out(m.dn(lam) + 1j * m.dkappa(lam))


def internal_transmittance(material: str, lam_nm, d_mm):
    """The internal transmittance tau_i = exp(-4 pi kappa d / lambda) of a path of length d_mm (mm; a number or an
    array, >= 0) through the material at the wavelength lam_nm (nm, in the material's own reference as ``index``):
    the fraction of the power that survives the absorption, reflections at the faces excluded (SCHOTT's definition
    of the data sheets' tau_i, which ``index``'s kappa reproduces at the sheets' wavelengths for the thickness it was
    taken from; tests). Outside the material's range a coded ValueError ``material.out_of_range``."""
    d = np.asarray(d_mm, float)
    if np.any(~np.isfinite(d)) or np.any(d < 0):
        raise ValueError(T("a path length d ≥ 0 (mm) is needed"))
    lam = np.asarray(lam_nm, float)
    kap = np.asarray(index(material, lam_nm)).imag
    out = np.exp(-4 * math.pi * kap * (d * 1e6) / lam)
    return float(out) if np.ndim(out) == 0 else out


def interpolation_error(material: str, lam_nm) -> tuple:
    """The estimate (dn, dkappa) of the interpolation error at lam_nm: that of the interval between nodes it lies in
    (``_Material.interval_errors``; at a node the larger of its two intervals'); 0 for a quantity given by a
    formula."""
    m = _get(material)
    lam = m.check(lam_nm)
    out = []
    for tab, iv in zip((m.n_tab, m.k_tab), m.interval_errors()):
        if tab is None:
            out.append(np.zeros_like(lam) if np.ndim(lam) else 0.0)
            continue
        x = tab.x
        k = np.clip(np.searchsorted(x, lam, side="right") - 1, 0, len(x) - 2)
        v = iv[k]
        node = (x[k] == lam) & (k > 0)  # at a node: the larger of its two intervals
        v = np.where(node, np.maximum(iv[k], iv[np.maximum(k - 1, 0)]), v)
        out.append(float(v) if np.ndim(v) == 0 else v)
    return tuple(out)


def info(material: str) -> dict:
    """The record of a material: dict(id, title, statement, validity, basis, checked (translatable texts and
    citations from ``core.data.DATASETS``), form, range_nm, temperature_C, wavelength ("air": lambda in air and n
    relative to air; else as the database gives it), nodes (of the n and the kappa tables),
    interp_error_n, interp_error_k (the largest interval error estimates over the range; 0 for a formula), and for the
    SCHOTT glasses kappa_nodes_from (the sample thickness in mm behind each kappa node) and indices_nm (the first and
    the last wavelength at which the data sheet prints an index: TIE-29 limits the formula to them))."""
    m = _get(material)
    d = dict(data.DATASETS[material])
    en, ek = m.interval_errors()
    d.update(id=material, form=m.form, range_nm=m.range_nm, temperature_C=m.spec.get("temperature_C"),
             wavelength=m.spec.get("wavelength", "as the database gives it"),
             nodes=(0 if m.n_tab is None else len(m.n_tab.x), 0 if m.k_tab is None else len(m.k_tab.x)),
             interp_error_n=0.0 if en is None else float(np.max(en)),
             interp_error_k=0.0 if ek is None else float(np.max(ek)))
    if m.form == "schott":
        d["kappa_nodes_from"] = tuple(float(x) for x in _schott_kappa(m.spec)[2])
        d["indices_nm"] = tuple(m.spec["indices_nm"])
    return d


# --- the glasses of the lens bench (EX3 step E-L4) ------------------------------------------------------------------
#: SCHOTT, TIE-29 (version August 2023), Tab. 1: the spectral lines' wavelengths in air (nm), at which the data sheets
#: print their indices ("The wavelengths used in the equation have to be inserted in µm with the same number of digits
#: as listed in Table 1")
LINES_NM = {"t": 1013.98, "s": 852.11, "r": 706.5188, "C": 656.2725, "C'": 643.8469, "D": 589.2938, "d": 587.5618,
            "e": 546.074, "F": 486.1327, "F'": 479.9914, "g": 435.8343, "h": 404.6561, "i": 365.0146}

#: SCHOTT's normal line of the relative partial dispersion P_g,F (TIE-29, eq. (9): «Δ Pg,F = (ng – nF)/(nF – nC ) –
#: (0.6438 – 0.001682 · νd)», the line through the glass types K7 and F2): P_g,F = a + b ν_d of a "normal glass"
PGF_NORMAL_LINE = (0.6438, -0.001682)

#: the families of SCHOTT's designations, as SCHOTT's online shop names its glass categories (www.schott.com/shop/
#: advanced-optics/en, read 2026-12-04: «/c/glass-FK» «Fluorine Crown», «glass-BK» «Boron Crown», «glass-BAK» «Barium
#: Crown», «glass-SK» «Dense Crown», «glass-F» «Flint», «glass-BAF» «Barium Flint», «glass-LAK» «Lanthanum Crown»,
#: «glass-SF» «Dense Flint», «glass-LASF» «Lanthanum Dense Flint»), and fused silica
FAMILIES = {"FK": T("fluorine crown"), "BK": T("boron crown"), "BAK": T("barium crown"), "SK": T("dense crown"),
            "F": T("flint"), "BAF": T("barium flint"), "LAK": T("lanthanum crown"), "SF": T("dense flint"),
            "LASF": T("lanthanum dense flint"), "SiO2": T("fused silica")}

#: the glasses offered on the school lens bench (the owner's decision of 2026-12-04), in the order of their n_d: fused
#: silica and thirteen SCHOTT glasses from fluorine crown to lanthanum dense flint
LENS_GLASSES = ("sio2_malitson", "schott_n_fk51a", "schott_n_bk7", "schott_n_bak4", "schott_n_f2", "schott_n_sk16",
                "schott_n_baf10", "schott_n_lak9", "schott_n_sf10", "schott_n_sf11", "schott_n_lasf44",
                "schott_n_lasf9", "schott_n_lasf31a", "schott_n_sf66")


def dispersion(material: str) -> dict:
    """The dispersion of a material at TIE-29's lines (``LINES_NM``; in the material's own reference, ``index``): n_d,
    n_F − n_C, the Abbe number ν_d = (n_d − 1)/(n_F − n_C), the relative partial dispersion P_g,F = (n_g − n_F)/(n_F −
    n_C) and its deviation ΔP_g,F from SCHOTT's normal line (TIE-29, eq. (9)); ``kind`` "crown" for ν_d > 50, else
    "flint" (TIE-29: «Traditionally optical glasses in the range of νd > 50 are called crown glasses, the other ones as
    flint glasses»). For the SCHOTT glasses these reproduce the sheets' printed n_d, ν_d, P_g,F and ΔP_g,F (tests)."""
    nd, nF, nC, ng = (float(index(material, LINES_NM[k]).real) for k in ("d", "F", "C", "g"))
    vd = (nd - 1.0) / (nF - nC)
    pgf = (ng - nF) / (nF - nC)
    a, b = PGF_NORMAL_LINE
    return {"nd": nd, "nF_nC": nF - nC, "vd": vd, "PgF": pgf, "dPgF": pgf - (a + b * vd),
            "kind": "crown" if vd > 50 else "flint"}


def lens_glasses() -> list:
    """The bench's glasses (``LENS_GLASSES``), each a dict: ``id``, ``name`` (SCHOTT's designation, or "fused silica"),
    ``maker`` ("SCHOTT"; fused silica: "Malitson 1965", a measurement, not a maker's sheet), ``family`` (the
    designation's letters without the prefix N-: FK, BK, BAK, F, SK, BAF, LAK, SF, LASF; fused silica "SiO2"),
    ``family_name`` (``FAMILIES``: SCHOTT's name of the family, a translatable text),
    ``dispersion`` (``dispersion``), ``range_nm`` and ``absorbs`` (False where the data give κ = 0: fused silica, whose
    absorption is not in the engine)."""
    out = []
    for key in LENS_GLASSES:
        spec = data.OPTICAL_MATERIALS[key]
        if spec["form"] == "schott":
            name, maker = spec["glass"], "SCHOTT"
            family = re.match(r"[A-Z]+", name.removeprefix("N-")).group(0)
        else:
            name, maker, family = "fused silica", "Malitson 1965", "SiO2"
        out.append({"id": key, "name": name, "maker": maker, "family": family, "family_name": FAMILIES[family],
                    "dispersion": dispersion(key),
                    "range_nm": _get(key).range_nm, "absorbs": _get(key).k_tab is not None})
    return out
