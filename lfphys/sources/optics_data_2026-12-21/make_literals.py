# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""AB4 step E-DATA: write the literal tables of ``lfphys.core.data_optics`` from the parsed sources (SCHOTT's filter
glass data sheets, the digitised polariser sheet, Liu et al.'s ColorChecker SG spectra, the lamp lines' wavelengths
from NIST's strong lines), every number's text as printed (SCHOTT's decimal commas as points), so that the module's
literals are the sources' own.

The lamp lines (changed by the response to review R-AB4b-DATA, S2): NIST's Standard Reference Data may not be reproduced
without NIST's permission, so the module keeps only what the benches use: the wavelengths of the lines of Hg I, Na I,
He I and H I between 350 and 800 nm in the air section (a strong-lines page's rows closer than 1 Å, a resolved fine
structure or a weak neighbouring line, are one line of the lamp; their wavelengths are kept, the main one first) whose class is «strong» or
«medium», with a coarse class of this project's own instead of NIST's intensities: a line's printed intensities summed
over its components, divided by the largest such sum of the same spectrum in 350-800 nm: «strong» from 0.25, «medium»
from 0.05 (below: «weak», not kept). NIST's intensities, codes and reference keys are not written. Neon: none (the
He-Ne laser's line is in ``LASERS``).

Usage: python -I make_literals.py <notes dl dir> <out.py>
"""
import argparse
import json
import os
import re
import subprocess
import sys

FILTERS = ("RG610", "VG9", "BG25", "GG495")
KIND = {"RG610": "longpass", "GG495": "longpass", "VG9": "bandpass", "BG25": "bandpass"}
CHART = [["dark skin", "light skin", "blue sky", "foliage", "blue flower", "bluish green"],
         ["orange", "purplish blue", "moderate red", "purple", "yellow green", "orange yellow"],
         ["blue", "green", "red", "yellow", "magenta", "cyan"],
         ["white 9.5", "neutral 8", "neutral 6.5", "neutral 5", "neutral 3.5", "black 2"]]
ELEMENTS = {"Hg": ("mercury", "Hg I"), "Na": ("sodium", "Na I"), "He": ("helium", "He I"), "H": ("hydrogen", "H I")}
#: the classes' lower bounds (a line's summed printed intensity over the spectrum's largest in 350-800 nm)
CLASSES = (("strong", 0.25), ("medium", 0.05))


def dot(v):
    return v.replace(",", ".")


def _colour(col):
    """The colorimetric table as a literal, one illuminant and three quantities per line."""
    parts = []
    for ill in ("D65", "A"):
        c = col[ill]
        a = ", ".join(f'"{k}": {tuple(c[k])!r}' for k in ("x", "y", "Y"))
        b = ", ".join(f'"{k}": {tuple(c[k])!r}' for k in ("ld", "Pe"))
        parts.append(f'"{ill}": {{{a},\n                                 {b}}}')
    return '              "colour": {' + ",\n                         ".join(parts) + "},\n"


def filters(dl, out):
    r = json.load(open(os.path.join(dl, "schott_filters", "filters.json")))
    for g in FILTERS:
        x = r[g]
        rows = []
        for lam, flag, tau in x["tau"]:
            if lam <= 1200:
                rows.append(f"{lam} {flag}{dot(tau)}")
        out.append(f'{g}_TAU = """\n' + "\n".join(rows) + '\n"""\n')
    out.append("FILTER_GLASSES = {")
    for g in FILTERS:
        x = r[g]
        col = {}
        rows = x["colour_rows"]
        for ill, part in (("D65", rows[:5]), ("A", rows[5:10])):
            col[ill] = {k: tuple(dot(v).replace(" nm", "") for v in vals) for k, *vals in part}
        n = tuple((k, float(dot(lam)), dot(v)) for k, lam, v in x["n"])
        B = tuple(float(dot(v)) for _, v in sorted(x["B"]))
        C = tuple(float(dot(v)) for _, v in sorted(x["C"]))
        sv = tuple(float(v) for v in x["sellmeier_valid_nm"])
        gar = tuple((float(lam), op, dot(v)) for lam, op, v in x["guaranteed"])
        edge = tuple(float(v) for v in x["edge"][0]) if x["edge"] else None
        es = (float(dot(x["edge_s"][0][0])), float(x["edge_s"][0][1])) if x["edge_s"] else None
        ep = (float(dot(x["edge_p"][0][0])), float(x["edge_p"][0][1])) if x["edge_p"] else None
        status = x["status"][0]
        out.append(f'    "{g}": {{"kind": "{KIND[g]}", "status": "{status}", "Pd": {dot(x["Pd"])}, '
                   f'"d_ref_mm": {float(dot(x["d_ref_mm"]))}, "page": {x["page"]},\n'
                   f'              "n_printed": {n!r},\n'
                   f'              "sellmeier_nm": {sv!r}, "B": {B!r}, "C": {C!r},\n'
                   f'              "guaranteed": {gar!r},\n'
                   f'              "edge_half": {edge!r}, "edge_blocked": {es!r}, "edge_passed": {ep!r},\n'
                   f'              "colour_mm": (1.0, 2.0, 3.0),\n'
                   + _colour(col) +
                   f'              "tau": {g}_TAU}},')
    out.append("}\n")


def polariser(dl, out):
    lines = [ln for ln in open(os.path.join(dl, "polariser", "knight_literal_1nm.txt")) if not ln.startswith("#")]
    out.append('KNIGHT_HN38R_T = """\n' + "".join(lines) + '"""\n')


def chart(dl, out):
    rows = [ln.rstrip("\n").split("\t") for ln in open(os.path.join(dl, "chart", "zenodo5730472", "sg140.tsv"))]
    sg = {int(float(r[0])): r[1:32] for r in rows[1:141]}
    body = []
    for r in range(4):
        for c in range(6):
            num = 14 * (r + 1) + 5 + c
            vals = " ".join(repr(float(v)) for v in sg[num])
            body.append(f"{num} {vals}")
    out.append('COLORCHECKER_SG_LIU = """\n' + "\n".join(body) + '\n"""\n')
    out.append("#: the classic chart's 24 colours (rows of its layout) and their places in the SG data (rows 2-5, "
               "columns E-J)\nCOLORCHECKER_CLASSIC = " + repr(tuple(tuple(r) for r in CHART)) + "\n")


def line_groups(page, spec):
    """The air-section lines of ``spec`` from 3500 to 8000 Å on a Handbook page, grouped (rows closer than 1 Å), each
    with its summed printed intensity, its components (main first: the largest printed intensity) and its class."""
    res = subprocess.run([sys.executable, "-I", os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                                              "nist_handbook_parse.py"), page, "--from", "3500",
                          "--to", "8000"], capture_output=True, text=True, check=True).stdout
    rows = []
    for ln in res.splitlines():
        sec, inten, flags, lam, sp, ref = ln.split("\t")
        if sp == spec and sec == "air":
            rows.append((float(lam), lam, int(inten)))
    rows.sort()
    groups = []
    for r in rows:
        if groups and r[0] - groups[-1][-1][0] < 1.0:
            groups[-1].append(r)
        else:
            groups.append([r])
    top = max(sum(c[2] for c in g) for g in groups)
    out = []
    for g in groups:
        tot = sum(c[2] for c in g)
        cls = next((name for name, lo in CLASSES if tot >= lo * top), "weak")
        main = max(g, key=lambda c: c[2])
        others = [c[1] for c in g if c is not main]
        out.append((cls, main[1], others, round(tot / top, 4)))
    return out


def lines(dl, out, scripts=None):
    out.append("LAMP_LINES = {")
    for sym, (page, spec) in ELEMENTS.items():
        body = [" ".join([text, cls] + others)
                for cls, text, others, _ in line_groups(os.path.join(dl, "nist", f"hb_{page}table2.htm"), spec)
                if cls != "weak"]
        out.append(f'    "{sym}": """\n' + "\n".join(body) + '\n""",')
    out.append("}\n")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("dl")
    ap.add_argument("out")
    a = ap.parse_args(argv)
    out = []
    filters(a.dl, out)
    polariser(a.dl, out)
    chart(a.dl, out)
    lines(a.dl, out)
    open(a.out, "w").write("\n".join(out))


if __name__ == "__main__":
    sys.exit(main())
