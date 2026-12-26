# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""Strip a downloaded HTML page to plain text beside it (a helper of the notes folder, not for the repository)."""
import argparse, html, re
p = argparse.ArgumentParser(description=__doc__); p.add_argument("files", nargs="+"); a = p.parse_args()
for f in a.files:
    t = open(f, encoding="utf8", errors="ignore").read()
    t = re.sub(r"(?s)<(script|style).*?</\1>", " ", t); t = re.sub(r"<[^>]+>", " ", t); t = html.unescape(t)
    open(re.sub(r"\.html$", ".txt", f), "w").write(re.sub(r"[ \t\r\f\v\u00a0]+", " ", re.sub(r"\n\s*\n+", "\n", t)))
