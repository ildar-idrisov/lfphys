# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""EX4 (review R-E4a T1): the engine's transcribed tables of the iron core, the heated wire and the 87V checked against
the downloaded documents themselves (not against values typed in the module or its tests). The documents are not in
the repository; download each into one folder under the name given, and for each PDF its text as
``pdftotext -layout <name>.pdf <name>.txt`` (poppler) beside it. Each file's sha256 is checked against the copy read
(a different copy is reported, and its values are still compared).

  ahtt.pdf      Lienhard & Lienhard, A Heat Transfer Textbook, v6.00,
                https://ahtt.mit.edu/wp-content/uploads/2024/04/AHTTv600.pdf (sha256 d318176a9cac997d…):
                Table A.6, air at 1 atm, 250–1000 K, against ``core.data_alloys.AIR_1ATM`` (every column);
  fluke_um.pdf  Fluke 80 Series V Users Manual, May 2004 Rev. 1 8/04 (sha256 e85a96fd4f299767…; e.g. a copy at a
                university's teaching lab): the AC volts and AC current footnotes against
                ``instruments_electric._AC_VALID`` (the valid fractions of range);
  ISOTAN.pdf    Isabellenhütte, ISOTAN data sheet, issue 04-October-2022,
                https://www.isabellenhuette.com/hubfs/Files/Data-sheets/LE/Resistor/ISOTAN.pdf (sha256 cd514615eb9817b8…):
                the wire table (0.35, 0.5, 0.7, 1.0 mm), the physical properties' line and the reference resistivities
                against ``core.data_alloys.ISOTAN``;
  nofp.pdf      Cogent Power, «Electrical Steel Non Oriented Fully Processed» (sha256 fbb6deddf75136f6…): the typical
                coercivities of M530-50A and M600-50A that ``iron_core.LAMINATION`` cites (70, 85 A/m);
  56213.html, 56214.html, 56215.html, 56218.html  LD Didactic's shop pages https://www.leybold-shop.com/en/<number>
                (sha256 5b62991610913fc0…, 672a74d4f633d69b…, 970ffa911e9cba49…, df5be5b561499939…): «Technical data»
                against ``iron_core.LD_COILS``.

LD's loop itself (``iron_core.LD_LOOP``) is re-read from the vector drawing by ``ek_core_loop_dense.py``; review R-E4a
re-digitised it independently from a 1200 dpi raster (``reviews/archive/2026-12-07_internal_EX4-devices/c02``).

Usage (Docker, the engine on PYTHONPATH, the folder read-only): python ex4_transcriptions_check.py <folder>
Output ``ex4_transcriptions_check.txt``; the exit status is 1 when any value differs."""
import argparse
import hashlib
import html
import os
import re
import sys

SHA = {"ahtt.pdf": "d318176a9cac997d", "fluke_um.pdf": "e85a96fd4f299767", "ISOTAN.pdf": "cd514615eb9817b8",
       "nofp.pdf": "fbb6deddf75136f6", "56213.html": "5b62991610913fc0", "56214.html": "672a74d4f633d69b",
       "56215.html": "970ffa911e9cba49", "56218.html": "df5be5b561499939"}


def text_of(folder, name):
    path = os.path.join(folder, name)
    digest = hashlib.sha256(open(path, "rb").read()).hexdigest()
    same = digest.startswith(SHA[name])
    print(f"{name}: sha256 {digest[:16]}… {'(the copy read)' if same else '(A DIFFERENT COPY: values still compared)'}")
    if name.endswith(".pdf"):
        return open(path[:-4] + ".txt", encoding="utf-8").read()
    raw = open(path, encoding="utf-8", errors="replace").read()
    return html.unescape(re.sub(r"<[^>]+>", "\n", raw))


def num(s):
    return float(s.replace(",", "").replace("−", "-"))


def check(label, got, want, tol=0.0):
    ok = abs(got - want) <= tol * max(1.0, abs(want)) if isinstance(want, float) else got == want
    if not ok:
        print(f"  MISMATCH {label}: module {got!r}, document {want!r}")
    return ok


def air(folder, A):
    txt = text_of(folder, "ahtt.pdf").splitlines()
    start = next(i for i, ln in enumerate(txt) if "Table A.6 Thermophysical properties of gases" in ln)
    rows = {}
    for ln in txt[start:start + 400]:
        m = re.match(r"^\s*(\d{3,4})\s+([\d.]+)\s+(\d+)\s+([\d.]+)(?:×10−5)?\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)"
                     r"(?: × 10−5)?\s+([\d.]+)", ln)
        if m and 250 <= int(m.group(1)) <= 1000 and int(m.group(1)) not in rows:
            rows[int(m.group(1))] = [float(m.group(k)) for k in range(2, 9)]
        if len(rows) >= 24 and "Table" in ln:
            break
    n = bad = 0
    for T_, rho, cp, mu, k, Pr in A.AIR_1ATM:
        r = rows.get(int(T_))
        if r is None:
            print(f"  row {T_} K not found in the text")
            bad += 1
            continue
        # printed columns: ρ, c_p, µ (×10⁻⁵), ν, k, α, Pr
        for lab, got, want in (("rho", rho, r[0]), ("cp", cp, r[1]), ("mu", mu, r[2]), ("k", k, r[4]),
                               ("Pr", Pr, r[6])):
            n += 1
            bad += not check(f"air {T_} K {lab}", got, want, 1e-12)
    print(f"Table A.6: {len(rows)} printed rows found, {len(A.AIR_1ATM)} module rows, {n} values compared, "
          f"{bad} mismatches")
    return bad


def fluke(folder, IE):
    t = re.sub(r"\s+", " ", text_of(folder, "fluke_um.pdf"))
    q = re.search(r"AC conversions for Model 87 are ac coupled, true rms responding, and valid from (\d+) % to 100 % "
                  r"of range, except 400 mA range \((\d+) % to 100 % of range\) and 10 A range \((\d+) % to 100 % or "
                  r"range\)", t)
    v = re.search(r"coupled and valid from (\d+) % to 100 % of range\. Model 87 is true rms responding", t)
    bad = 0
    if q is None or v is None:
        print("  a footnote was not found in the text")
        return 1
    tab = IE._AC_VALID["fluke_87v"]
    bad += not check("AC current, other ranges", tab["A"], num(q.group(1)) / 100.0, 1e-15)
    bad += not check("AC current, 400 mA", tab[("A", 0.4)], num(q.group(2)) / 100.0, 1e-15)
    bad += not check("AC current, 10 A", tab[("A", 10.0)], num(q.group(3)) / 100.0, 1e-15)
    bad += not check("AC volts", tab["V"], num(v.group(1)) / 100.0, 1e-15)
    print(f"Fluke 87V valid fractions: footnotes «{q.group(0)[:60]}…», «{v.group(0)[:40]}…»; 4 values compared, "
          f"{bad} mismatches")
    return bad


def isotan(folder, A):
    t = text_of(folder, "ISOTAN.pdf")
    bad = n = 0
    for d, (nom, lo, hi) in A.ISOTAN["wire_table"].items():
        m = re.search(rf"^\s*{d * 1e3:.3f}\s+[\d.]+\s+[\d,.]+\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s*$", t, re.M)
        if m is None:
            print(f"  wire {d * 1e3} mm not found")
            bad += 1
            continue
        for lab, got, want in (("nominal", nom, num(m.group(1))), ("min", lo, num(m.group(2))),
                               ("max", hi, num(m.group(3)))):
            n += 1
            bad += not check(f"wire {d * 1e3} mm {lab}", got, want, 1e-12)
    m = re.search(r"^\s*([\d.]+)\s+[\d.]+\s+[+\-][\d,]+\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+[\d.]+\s+-[\d.]+\s*$", t, re.M)
    if m is None:
        print("  the physical properties' line was not found")
        bad += 1
    else:
        for lab, got, want in (("density g/cm³", A.ISOTAN["density"] / 1000.0, num(m.group(1))),
                               ("specific heat J/(g K)", A.ISOTAN["cp20"] / 1000.0, num(m.group(2))),
                               ("conductivity W/(m K)", A.ISOTAN["k20"], num(m.group(3))),
                               ("expansion 1e-6/K", A.ISOTAN["expansion"] * 1e6, num(m.group(4)))):
            n += 1
            bad += not check(f"ISOTAN {lab}", got, want, 1e-12)
    m = re.search(r"^\s*-80 to \+40\s+((?:49\s+){5}49)\s*$", t, re.M)
    n += 1
    if m is None or set(m.group(1).split()) != {"49"}:
        print("  the reference resistivities' row was not found")
        bad += 1
    else:
        bad += not check("ISOTAN ρ20 µΩ cm", A.ISOTAN["rho20"] * 1e8, 49.0, 1e-12)
        bad += not check("ISOTAN DIN band", A.ISOTAN["tcr_din"], (-80e-6, 40e-6))
    print(f"ISOTAN: {n} values compared, {bad} mismatches")
    return bad


def cogent(folder):
    t = text_of(folder, "nofp.pdf")
    bad = 0
    for grade, hc in (("M530-50A", 70.0), ("M600-50A", 85.0)):
        rows = [ln.split() for ln in t.splitlines() if ln.strip().startswith(grade)]
        cand = [r for r in rows if len(r) >= 9]
        got = num(cand[0][-2]) if cand else None
        if got is None:
            print(f"  {grade}: the typical properties' row was not found")
            bad += 1
            continue
        bad += not check(f"{grade} typical coercivity (A/m)", hc, got, 1e-12)
    print(f"Cogent NOFP: 2 coercivities compared (iron_core.LAMINATION's reading), {bad} mismatches")
    return bad


def ld(folder, ic):
    bad = n = 0
    for code in ("56213", "56214", "56215", "56218"):
        t = re.sub(r"[ \t]+", " ", text_of(folder, f"{code}.html"))
        c = ic.LD_COILS[f"{code[:3]}_{code[3:]}"]
        pats = (("turns", r"Number of turns: (\d+)", 1.0, c["turns"]),
                ("I_max A", r"Max\. continuous current: ([\d.]+) A", 1.0, c["I_max"]),
                ("R Ω", r"DC resistance: ([\d.]+) Ω", 1.0, c["R"]),
                ("L_air", r"Inductance without iron core: ([\d.]+) (m?H)", None, c["L_air"]),
                ("wire mm", r"Wire diameter: ([\d.]+) mm", 1e-3, c["wire"]))
        for lab, pat, scale, got in pats:
            m = re.search(pat, t)
            n += 1
            if m is None:
                print(f"  {code}: «{pat}» not found")
                bad += 1
                continue
            if scale is None:                       # the pages print «0.1 mH» or «0.0022 H»
                scale = 1e-3 if m.group(2) == "mH" else 1.0
            bad += not check(f"{code} {lab}", float(got), num(m.group(1)) * scale, 1e-12)
    print(f"LD coils: {n} values compared, {bad} mismatches")
    return bad


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("folder", help="the downloaded documents (names above), each PDF with its pdftotext -layout text")
    a = ap.parse_args()
    from lfphys.core import data_alloys as A
    from lfphys.theories.models import instruments_electric as IE
    from lfphys.theories.models import iron_core as ic
    bad = air(a.folder, A) + fluke(a.folder, IE) + isotan(a.folder, A) + cogent(a.folder) + ld(a.folder, ic)
    print(f"total mismatches: {bad}")
    sys.exit(1 if bad else 0)
