# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""The msgids of u45's and u46's code without a Russian translation in the merged catalogue, and the catalogue
entries of those worlds that no code uses any more (to remove). Prints JSON lines."""
import json, sys
from pathlib import Path
sys.path.insert(0, "/lf/visualizations/tests")
import i18n_tools as tools
from lfviz import i18n
cat = i18n.catalogue("ru")
used = {}
for w in ("u45_power_electronics", "u46_electrons_in_wire"):
    root = Path("/lf/visualizations") / w
    ids = set()
    for f in sorted(list(root.rglob("*.py")) + list(root.rglob("*.js"))):
        if "/tests/" in str(f):
            continue
        ids |= {m for m, _ in (tools.msgids_py(f) if f.suffix == ".py" else tools.msgids_js(f))}
    used[w] = ids
    for m in sorted(ids):
        if m not in cat:
            print(json.dumps({"world": w, "missing": m}, ensure_ascii=False))
    own = json.loads((root / "locales" / "ru.json").read_text())
    for k in sorted(own):
        if k not in ids:
            print(json.dumps({"world": w, "unused": k}, ensure_ascii=False))
