#!/bin/bash
# Rebuilds the Nieuport 11's maps, skins and liveries from the shipped OBJs, in the order that the steps need:
# acsurfaces.py remakes the clean skin from the source, mend_skin.py mends it, acdetail.py weathers it and paints
# the liveries over it, acbleed.py carries the paint past the faces' edges, and finishes.py writes its own
# materials' pictures (and moves the parts that wear them, the first time it runs on a conversion's OBJs).
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
A=$(cd "$HERE/../.." && pwd)                          # scripts/aces
PYTHON=${ACES_PYTHON:-/Users/jdolan/Coding/quetoo/src/tools/.venv/bin/python3}
HEAVY=${ACES_HEAVY:-$HOME/Coding/aces-sources/tools/pictures/heavy.sh}
cd "$A"
"$PYTHON" -I -B "$HERE/finishes.py"
"$PYTHON" -I -B "$HERE/deck_uvs.py"
"$PYTHON" -I -B "$HERE/smooth_cowl.py"
"$HEAVY" "$PYTHON" -I -B acsurfaces.py build surfaces/nieuport-11.py
"$PYTHON" -I -B "$HERE/mend_skin.py"
"$PYTHON" -I -B acdetail.py classes detail/nieuport-11.py
"$HEAVY" "$PYTHON" -I -B acdetail.py build detail/nieuport-11.py
"$PYTHON" -I -B acbleed.py nieuport-11 texture
