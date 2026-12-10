# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""C04 (review R-S4a): a pytest plugin (``-p c04_built_key``) that lets a world's screen tests read the implementers'
built atlases. The build was made with a patched ``site/atlas.py``, so the recorder's hash in its keys is not the clean
repository's; this plugin makes ``sitelib.planned_world`` compute the keys with the build's recorder hash (read from
``$LFVIZ_RECORDINGS/<world>/index.json``) and the world's code hash of the files as they are now. A key then matches
only where the world's code and the atlas's grid are this working tree's, so the tests that skip or sample without a
build («every grid point …») run on every built point, and the ways read their outcomes off the atlases.

Run through ``c04_ways_on_atlas.sh``; ``python c04_built_key.py --help`` only prints this text."""
import json
import os
import sys
from pathlib import Path

if __name__ == "__main__":
    import argparse
    argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter).parse_args()
    sys.exit(0)

sys.path.insert(0, "/lf/visualizations/site")
import sitelib  # noqa: E402

_ORIG = sitelib.planned_world


def planned_world(vid, code=None, recorder=None):
    idx = Path(os.environ["LFVIZ_RECORDINGS"]) / vid / "index.json"
    rh = json.loads(idx.read_text(encoding="utf-8"))["recorder_hash"] if recorder is None else recorder
    return _ORIG(vid, code, rh)


sitelib.planned_world = planned_world
