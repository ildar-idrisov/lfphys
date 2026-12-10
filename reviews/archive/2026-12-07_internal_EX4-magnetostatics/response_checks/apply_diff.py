# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Apply a unified diff of one file (``diff -u after before``) to that file in place: rebuilds the module as review
R-E4b read it, for ``run.sh before`` (the image has no ``patch``). Every context and removed line is checked."""
import argparse
import re

ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument("target")
ap.add_argument("diff")
a = ap.parse_args()
src = open(a.target, encoding="utf-8").read().split("\n")
hunks = open(a.diff, encoding="utf-8").read().split("\n")
out, pos, i = [], 0, 0
while i < len(hunks):
    m = re.match(r"@@ -(\d+)(?:,(\d+))? \+\d+(?:,\d+)? @@", hunks[i])
    i += 1
    if not m:
        continue
    start = int(m.group(1)) - (0 if m.group(2) == "0" else 1)
    out += src[pos:start]
    pos = start
    while i < len(hunks) and not hunks[i].startswith("@@"):
        line = hunks[i]
        i += 1
        if line.startswith(" ") or line.startswith("-"):
            assert src[pos] == line[1:], (pos, src[pos], line)
            if line.startswith(" "):
                out.append(src[pos])
            pos += 1
        elif line.startswith("+"):
            out.append(line[1:])
out += src[pos:]
open(a.target, "w", encoding="utf-8").write("\n".join(out))
print("applied", a.diff, "to", a.target)
