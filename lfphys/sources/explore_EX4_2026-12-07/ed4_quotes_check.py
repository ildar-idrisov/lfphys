# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""EX4 step E-D4 (review R-E4a T1, C3): every quotation of ``lfphys/theories/models/circuit_parts.py`` and every
source line typed into ``lfphys/tests/test_circuit_parts.py`` (``SHEET``) searched in the text of the downloaded
documents, whose sha256 are checked first.

The documents (not in the repository; download them into one folder and give it as --dir):

  file                 URL                                                                          sha256 (prefix)
  pr010203.pdf         https://www.vishay.com/docs/28729/pr010203.pdf                               1b65216400497850
  dectable.pdf         https://www.vishay.com/docs/31001/dectable.pdf                               4f95b883b667801c
  e_WIMA_MKS_4.pdf     https://www.wima.de/wp-content/uploads/media/e_WIMA_MKS_4.pdf                26b7a4345799fcc0
  mylar.pdf            https://converting-tasm.pl/wp-content/uploads/2024/01/
                       info-mylar-a-electrical-properties_ekotech_2023.pdf                          92790f6f7a459f3f
  0611003e.pdf         https://phywe-itemservice.s3.eu-central-1.amazonaws.com/sites/DMS-Phywe/PROD/de-DE/item/
                       phy_operatingmanuals/06/06110-03/0611003e.pdf                                e363911818ef16a6
  3b_1003066.html      3B Scientific's product page «Sliding Rheostat, 100 Ohm, 320 W», 1003066     f0807bd448631630
  ISOTAN.pdf           Isabellenhütte's ISOTAN data sheet (isabellenhuette.de)                      cd514615eb9817b8
  pet.html             https://www.wima.de/en/?p=6776                                               aaef05cb9ab99826
  kb_basic.html        https://www.wima.de/en/service/knowledge-base/basic-technical-data-of-capacitors/

and beside each PDF its text as ``pdftotext -layout <f>.pdf <f>.layout.txt`` and ``pdftotext -raw <f>.pdf
<f>.raw.txt`` (poppler; nothing in the folder is executed). Matching: whitespace collapsed; the glyphs µ δ ϑ ® and the
fonts' private-use characters that the extraction loses removed on both sides, ≤ matched as itself, 'T' or nothing
(the WIMA font), ⁴ as 4, dashes unified; a «…» inside a quotation is a gap of other table cells (at most 400
characters). Mylar's Table 1 is an image: its two quotations are listed as read from the page.

Run: ``python ed4_quotes_check.py --dir <folder> > ed4_quotes_check.txt`` (from the repository root).
"""
import argparse
import ast
import glob
import hashlib
import html
import os
import re
import sys

SHA = {"pr010203.pdf": "1b65216400497850", "dectable.pdf": "4f95b883b667801c", "e_WIMA_MKS_4.pdf": "26b7a4345799fcc0",
       "mylar.pdf": "92790f6f7a459f3f", "0611003e.pdf": "e363911818ef16a6", "3b_1003066.html": "f0807bd448631630",
       "ISOTAN.pdf": "cd514615eb9817b8", "pet.html": "aaef05cb9ab99826"}
IMAGE = {"Dissipation Factor 25°C - 50Hz 0.0025", "25°C - 1KHz 0.005"}


def norm(s):
    s = s.replace("–", "-").replace("−", "-").replace("⁴", "4").replace(" ", " ")
    s = re.sub("[µδϑ® -]", "", s)
    return re.sub(r"\s+", "", s)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", required=True)
    ap.add_argument("--repo", default=".", help="the repository's root (default: the current folder)")
    a = ap.parse_args()
    for name, pre in SHA.items():
        p = os.path.join(a.dir, name)
        if not os.path.exists(p):
            print(f"{name}: not found")
            continue
        h = hashlib.sha256(open(p, "rb").read()).hexdigest()
        print(f"{name}: sha256 {h[:16]}…" + ("" if h.startswith(pre) else f" [MISMATCH: expected {pre}]"))
    texts = {}
    for p in sorted(glob.glob(os.path.join(a.dir, "*.txt"))):
        t = open(p, encoding="utf-8", errors="replace").read()
        texts[os.path.basename(p)] = re.sub(r"(?<=[a-z])-\n(?=[a-z])", "", t)
    for p in sorted(glob.glob(os.path.join(a.dir, "*.html"))):
        t = open(p, encoding="utf-8", errors="replace").read()
        t = re.sub(r"<script.*?</script>|<style.*?</style>", "", t, flags=re.S)
        texts[os.path.basename(p)] = html.unescape(re.sub(r"<[^>]+>", " ", t))
    N = {p: norm(t) for p, t in texts.items()}

    def find(q):
        parts = [norm(x) for x in q.split("…") if x.strip()]
        pat = ".{0,400}?".join(re.escape(x).replace("≤", "(?:≤|T)?") for x in parts)
        return [p for p, t in N.items() if re.search(pat, t)]

    src = open(os.path.join(a.repo, "lfphys/lfphys/theories/models/circuit_parts.py"), encoding="utf-8").read()
    body = re.sub(r"\n\s*#:?\s*", " ", src)
    quotes = [q for q in re.findall(r"«([^»]+)»", body) if q.strip() != "…"]
    test = open(os.path.join(a.repo, "lfphys/tests/test_circuit_parts.py"), encoding="utf-8").read()
    sheet = None
    for node in ast.parse(test).body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", None) == "SHEET":
            sheet = ast.literal_eval(node.value)
    lines = [ln for v in sheet.values() for ln in v]
    bad = 0
    for title, items in (("the module's quotations", quotes), ("the test's typed source lines (SHEET)", lines)):
        found = image = missing = 0
        print(f"\n== {title}")
        for q in dict.fromkeys(items):
            if q in IMAGE:
                print("IMAGE   ", q)
                image += 1
                continue
            hits = find(q)
            print(("FOUND   " if hits else "MISSING ") + q[:110] + ("  -> " + ",".join(hits) if hits else ""))
            found += bool(hits)
            missing += not hits
        print(f"{found} found, {missing} missing, {image} read from page images")
        bad += missing
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
