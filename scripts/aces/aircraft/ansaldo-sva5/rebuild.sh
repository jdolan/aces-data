#!/bin/bash
# Rebuilds the Ansaldo SVA.5's materials and skins, in this checkout, from the sources.
#   rebuild.sh
# Its parts are given their materials (finishes.py), the plain machine's skin is painted (plywood.py), its relief and
# clean skin made (acsurfaces.py), its texels classed and worn (acdetail.py), and its board and glass set (cockpit.py).
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd); A=$(cd "$HERE/../.." && pwd); ROOT=$(cd "$A/../.." && pwd)
PY=${ACES_PYTHON:-/Users/jdolan/Coding/quetoo/src/tools/.venv/bin/python3}
# the heavy steps wait for a turn, where many aircraft are built at once
HEAVY=$HOME/Coding/aces-sources/tools/pictures/heavy.sh; [ -x "$HEAVY" ] || HEAVY=
cd "$ROOT"
# first, so that the skins are made for the faces that still wear them
$PY -I -B "$HERE/finishes.py"
$PY -I -B "$HERE/plywood.py"
$PY -I -B "$HERE/cockpit.py" board
$HEAVY $PY -I -B "$A/acsurfaces.py" build "$A/surfaces/ansaldo-sva5.py"
$PY -I -B "$A/acdetail.py" classes "$A/detail/ansaldo-sva5.py"
$HEAVY $PY -I -B "$A/acdetail.py" build "$A/detail/ansaldo-sva5.py"
$PY -I -B "$HERE/cockpit.py" glass
echo done
