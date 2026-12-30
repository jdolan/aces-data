#!/bin/bash
# Rebuilds the Albatros D.III's skins, materials and liveries in this checkout, from the sources and the
# conversion's OBJs (convert.sh runs it last):
#   rebuild.sh
# The sheets are painted again (paint.py), the parts that are neither plywood nor linen given materials of their
# own (finishes.py), the coarse outlines rounded (shape.py), the relief and clean skins made (acsurfaces.py), the texels classed and the liveries painted
# and worn (acdetail.py), the default's varnish set (varnish.py) and the occlusion baked again, as finishes.py
# writes the OBJs. Run again, it changes nothing.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd); A=$(cd "$HERE/../.." && pwd); ROOT=$(cd "$A/../.." && pwd)
PY=${ACES_PYTHON:-python3}
# the heavy steps wait for a turn, where many aircraft are built at once
HEAVY=$A/tools/heavy.sh; [ -x "$HEAVY" ] || HEAVY=
cd "$ROOT"
$PY -I -B "$HERE/paint.py"
# before acsurfaces.py, so that the skins are made for the faces that still wear them
$PY -I -B "$HERE/finishes.py"
$PY -I -B "$HERE/shape.py"
$HEAVY $PY -I -B "$A/acsurfaces.py" build "$A/surfaces/albatros-d3.py"
$PY -I -B "$A/acdetail.py" classes "$A/detail/albatros-d3.py"
$HEAVY $PY -I -B "$A/acdetail.py" build "$A/detail/albatros-d3.py"
# acsurfaces.py sets each layered material's roughness only once acdetail.py has named its normal map
$PY -I -B "$A/acsurfaces.py" mats "$A/surfaces/albatros-d3.py"
$PY -I -B "$HERE/varnish.py" "$ROOT/target/aces"
$PY -I -B "$A/acocclusion.py" albatros-d3
# last, what each part hides of itself goes (NOTES.md): 11,013 triangles to 9,551
$PY -I -B "$A/acthin.py" albatros-d3
echo done
