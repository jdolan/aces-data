#!/bin/bash
# Rebuilds the Albatros C.III's materials and skins in this checkout, from the converted OBJs and the sources:
#   rebuild.sh
# The parts that are neither plywood nor fabric take materials of their own (finishes.py), the skins' relief and clean
# pictures are made (acsurfaces.py), their texels classed, worn and the livery painted (acdetail.py), and then the
# steps whose maps a build overwrites run again: finishes.py's own textures, the radiator's (radiator.py), the
# Parabellum's stock (stock.py), and the fuselage's varnish (varnish.py).
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd); A=$(cd "$HERE/.." && cd .. && pwd); ROOT=$(cd "$A/../.." && pwd)
PY=${ACES_PYTHON:-python3}
# the heavy steps wait for a turn, where many aircraft are built at once
HEAVY=$HOME/Coding/aces-sources/tools/pictures/heavy.sh; [ -x "$HEAVY" ] || HEAVY=
cd "$ROOT"
# first, so that the skins are made for the faces that still wear them
$PY -I -B "$HERE/finishes.py"
$HEAVY $PY -I -B "$A/acsurfaces.py" build "$A/surfaces/albatros-c3.py"
$PY -I -B "$A/acdetail.py" classes "$A/detail/albatros-c3.py"
$HEAVY $PY -I -B "$A/acdetail.py" build "$A/detail/albatros-c3.py"
$PY -I -B "$A/acsurfaces.py" mats "$A/surfaces/albatros-c3.py"
$PY -I -B "$HERE/finishes.py"
$PY -I -B "$HERE/radiator.py"
$PY -I -B "$HERE/stock.py"
$PY -I -B "$HERE/varnish.py"
echo done
