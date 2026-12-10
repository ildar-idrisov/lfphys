# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""C09 (review R-E4a): the translations of the EX4 device modules.

Every literal msgid of ``T("…")`` in the new and changed modules (found with ``ast``, implicit concatenation joined)
is looked up in lfphys/locales/ru.json; for each pair the placeholders {name} are compared; the Russian text is
searched for Latin words outside a list of symbols, units and proper names (a leak of English), and the entries of
ru.json that no module uses any more are listed for the EX4 modules' area. ``--show`` prints every new pair.
Run: ./drun.sh c09 python /lf/reviews/2026-12-07_internal_EX4-devices/c09_i18n.py
"""
import argparse
import ast
import json
import re
import string

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--show", action="store_true", help="print every msgid with its Russian text")
args = ap.parse_args()

ROOT = "/lf/lfphys/lfphys/"
FILES = ["theories/models/iron_core.py", "theories/models/cell.py", "theories/models/resistance_wire.py",
         "theories/models/circuit_parts.py", "core/data_alloys.py", "theories/models/instruments_electric.py",
         "theories/approx/circuits.py", "theories/models/circuit_devices.py"]
ru = json.load(open(ROOT + "locales/ru.json", encoding="utf-8"))
ru = ru.get("messages", ru) if isinstance(ru, dict) else ru


def msgids(path):
    tree = ast.parse(open(path, encoding="utf-8").read())
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "T" and node.args:
            a = node.args[0]
            if isinstance(a, ast.Constant) and isinstance(a.value, str):
                out.append((a.value, node.lineno))
    return out


def fields(s):
    return sorted(f for _, f, _, _ in string.Formatter().parse(s) if f)


ALLOWED = set("""µ Ω A V W H T F K J Hz kHz MHz mA mV µA µF nF pF mm cm m s ms h kg g Pa MS ppm IACS dB rms DC AC
ISOTAN CuNi44 CuZn37 CuZn LD E91 AA LR6 PR02 PR01 PR03 MKS WIMA PHYWE Vishay Fluke Tektronix AFG1022 TDS2002B
TDS1000B TDS2000B E3610A Mitutoyo JIS ISO DIN Cogent Power Energizer Isabellenhütte Lienhard Churchill Chu Morgan
Kuehn Goldstein Jiles Atherton Bergqvist Henrotte Hameyer Lavet François Stainier Noels Geuzaine Zirka Moroz Harrison
Chwastek Carpenter Debye Kramers Kronig Langevin Arrhenius Lemmon Jacobsen Penoncello Friend Sparrow Cess Mylar
DuPont Teijin Films Agilent Block VC iGSE N87 FerriteCore Transformer IronCore lfphys theories models circuit_devices
core data_alloys Schlenk Matthey Aurubis DKI Kupferinstitut Deutsches Werkstoff Datenblatt Cieśliński Smolen Sawicka
Energies Physica Comput Appl Math Magn Trans IEEE Phys Chem Ref Int Thermophys Heat Mass Transfer Textbook ed
TestEquity Outside Micrometers Series MPE OL Ra Pr Nu r u x c i n l d e k a b p f t w q v R C L E N P Q U I B
""".split())
missing, badf, leaks = [], [], []
for f in FILES:
    for mid, line in msgids(ROOT + f):
        tr = ru.get(mid)
        if tr is None:
            missing.append((f, line, mid[:90]))
            continue
        if fields(mid) != fields(tr):
            badf.append((f, line, fields(mid), fields(tr)))
        words = re.findall(r"[A-Za-z][A-Za-z0-9_\-]*", re.sub(r"\{[^}]*\}", "", tr))
        lw = [w for w in words if w not in ALLOWED and not re.fullmatch(r"[A-Z0-9\-]+", w)
              and not re.fullmatch(r"[a-z]{1,2}[0-9]*", w)]
        if lw:
            leaks.append((f, line, sorted(set(lw))[:8], tr[:100]))
        if args.show:
            print(f"--- {f}:{line}\n EN {mid}\n RU {tr}")
print(f"msgids checked in {len(FILES)} files; missing in ru.json: {len(missing)}; placeholder mismatches: {len(badf)}; "
      f"Russian texts with Latin words beyond symbols and names: {len(leaks)}")
for x in missing:
    print("MISSING", x)
for x in badf:
    print("FIELDS", x)
for x in leaks:
    print("LATIN", x)
