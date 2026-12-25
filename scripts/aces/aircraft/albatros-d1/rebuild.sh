#!/bin/bash
# Rebuilds the Albatros D.I's skins, maps and liveries in this checkout, from the shipped OBJs and the clean skins:
#   rebuild.sh
# finishes.py first, so that the skins are made for the faces that still wear them; then the relief and the clean
# skins (acsurfaces.py), the classes, the wear and the liveries (acdetail.py), and the materials' roughness.
# convert.sh makes the OBJs afresh from FlightGear's model, and runs this after.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd); A=$(cd "$HERE/../.." && pwd); ROOT=$(cd "$A/../.." && pwd)
PY=${ACES_PYTHON:-python3}
HEAVY=$HOME/Coding/aces-sources/tools/pictures/heavy.sh; [ -x "$HEAVY" ] || HEAVY=
cd "$ROOT"
$PY -I -B "$HERE/finishes.py"
$HEAVY $PY -I -B "$A/acsurfaces.py" build "$A/surfaces/albatros-d1.py"
$PY -I -B "$A/acdetail.py" classes "$A/detail/albatros-d1.py"
$HEAVY $PY -I -B "$A/acdetail.py" build "$A/detail/albatros-d1.py"
$PY -I -B "$A/acsurfaces.py" mats "$A/surfaces/albatros-d1.py"
echo done
