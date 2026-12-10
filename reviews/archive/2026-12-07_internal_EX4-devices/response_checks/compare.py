# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""R-E4a processing: compare two outputs of run_points.py point by point (the sha256 of every point's messages); lists
the points that differ and, for each, the measured fields (meas.*, meas_note.*) whose values differ."""
import argparse
import collections
import json

ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument("a")
ap.add_argument("b")
x = ap.parse_args()
A, B = json.load(open(x.a)), json.load(open(x.b))
keys = sorted(set(A) | set(B))
same = [k for k in keys if k in A and k in B and A[k]["sha256"] == B[k]["sha256"]]
diff = [k for k in keys if k not in same]
st = collections.Counter(A[k]["status"] for k in A)
print(f"{x.a.split('/')[-1]} vs {x.b.split('/')[-1]}: {len(keys)} points, {len(same)} identical, {len(diff)} differ; "
      f"statuses {dict(st)}")
for k in diff:
    a, b = A.get(k, {}), B.get(k, {})
    fields = sorted(f for f in set(a.get("fields", {})) | set(b.get("fields", {}))
                    if a.get("fields", {}).get(f) != b.get("fields", {}).get(f))
    print("  differs:", k, a.get("status"), b.get("status"), "fields:", fields[:12])
