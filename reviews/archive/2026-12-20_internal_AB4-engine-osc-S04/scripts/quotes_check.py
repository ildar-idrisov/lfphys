# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Review R-AB4a (E-OSC): the quotations of ``drag_cylinder`` and ``oscillators`` (and of
``lfphys/sources/oscillators_2026-12-19.md``) searched in the reviewer's own downloads (kept outside the repository).

Each quotation is searched as fragments in the text layer, whitespace collapsed (a PDF's layout splits lines and loses
superscripts; the djvu text of the Lamb scan garbles symbols, so its fragments are the words around them). White's
Tables 7.2 and 7.3 are scanned images in the course notes: read on the page images (pages 975-976), not here.

The downloads (generic user agent, no e-mail or personal identifier in any request):
  martin.txt   pdftotext -layout of H. Martin (2002), KIT repository 1000034868 (file 2579222), PDF sha256 dd57984454c003a4...
  lamb.txt     the Internet Archive's djvu text of hydrodynamics02lambgoog (Lamb, Hydrodynamics, 4th ed., 1916)

Usage:  python quotes_check.py --martin DIR/martin.txt --lamb DIR/lamb.txt [--out FILE]
"""
import argparse
import json
import re

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--martin", required=True, help="pdftotext -layout of Martin (2002)")
ap.add_argument("--lamb", required=True, help="the djvu text of Lamb (1916)")
ap.add_argument("--out", default="", help="write the results as JSON here too")
args = ap.parse_args()


def norm(s):
    return re.sub(r"\s+", " ", s)


texts = {"martin": norm(open(args.martin, encoding="utf-8", errors="replace").read()),
         "lamb": norm(open(args.lamb, encoding="utf-8", errors="replace").read())}
Q = [
    ("martin", "Fig. 7 legend «cD =6.8/Re^0.89 +1.96/Re^0.5 + +(1.18-1/(2500/Re+Re/1100))»",
     ["cD =6.8/Re +1.96/Re +", "+(1.18-1/(2500/Re+Re/1100))", "cD-Sucker&Brauer"]),
    ("martin", "«The original drag coefficient (Sucker and Brauer [19]) is cD=cF (from eqn. (18), with xS=1, xN=1)»",
     ["original drag coefficient (Sucker and Brauer [19]) is", "cD=cF(from eqn. (18), with xS=1, xN=1)"]),
    ("martin", "eq. (18) «cF=xS(6.8/Re^0.89)+1.96/Re^0.5+ +xN (1.18-1/(2500/Re+Re/1100))»",
     ["cF=xS(6.8/Re 0.89)+1.96/Re 0.5+", "+xN (1.18-1/(2500/Re+Re/1100)) (18)"]),
    ("martin", "«the „constant\" term for the Newton range (10^3 <Re< 10^5)» (superscripts lost in the text layer)",
     ["term for the Newton range (103 <Re< 105)"]),
    ("martin", "ref. [19] Sucker and Brauer, Fluiddynamik bei querangeströmten Zylindern",
     ["D. Sucker and H. Brauer, Fluiddynamik bei"]),
    ("martin", "Fig. 7's Re axis from 10^-1 to 10^7", ["1e-1 1e0 1e1 1e2 1e3 1e4 1e5 1e6 1e7 Re"]),
    ("lamb", "Art. 343: «subject ... to the condition that ka, or Ua/2ν, is to be small»",
     ["subject, as in the case of Art. 340, to the condition that", "or Ua/2v, is to be small"]),
    ("lamb", "Art. 343: «Thus for ka = 1/10 we find 4·31μU, and, for ka = 1/20, 3·48μU»",
     ["does not vary rapidly with a. Thus f or", "we find 4'31", "3'48"]),
    ("lamb", "Art. 102: «The effective addition to the inertia of the disk is therefore 2/π (= ·6366) times the mass of a "
             "spherical portion of the fluid, of the same radius»",
     ["The effective addition to the inertia of the disk is therefore", "(= '6366)"]),
    ("lamb", "Art. 68: «the whole effect of the presence of the fluid may be represented by an addition M' to the inertia "
             "per unit length of the cylinder»",
     ["whole effect of the presence of the fluid may be represented by an addition"]),
    ("lamb", "Art. 356: «The first term gives the correction to the inertia of the sphere ... instead of ½ as in the case "
             "of a frictionless liquid (Art. 92)»",
     ["The first term gives the correction to the inertia of the sphere",
      "as in the case of a frictionless liquid (Art. 92)"]),
    ("lamb", "the edition: FOURTH EDITION (1916)", ["FOURTH EDITION"]),
]
res = []
for src, label, frags in Q:
    found = {f: (texts[src].find(f) >= 0) for f in frags}
    res.append({"source": src, "quotation": label, "fragments": found, "all_found": all(found.values())})
for r in res:
    print(("FOUND   " if r["all_found"] else "MISSING ") + r["source"] + ": " + r["quotation"])
    for f, ok in r["fragments"].items():
        if not ok:
            print("        not found: " + f)
if args.out:
    with open(args.out, "w") as fh:
        json.dump(res, fh, indent=1, ensure_ascii=False)
