#!/bin/bash
# Rebuilds the Albatros D.Va's skins and its liveries, in this checkout, from the sources.
#   rebuild.sh
# The plain plywood is painted and upscaled (runup.sh, which skips what exists), its relief and clean skin made
# (acsurfaces.py), its texels classed and its liveries painted and worn (acdetail.py), and the default's varnish set
# (varnish.py), and its struts, wheel covers, tyres and exhaust given their materials (finishes.py), its wheels levelled
# (level_wheels.py) and its wings' lozenge drawn (lozenge.py), and the upper wing's centre line cleared (centreline.py).
set -e
HERE=$(cd "$(dirname "$0")" && pwd); A=$(cd "$HERE/.." && cd .. && pwd); ROOT=$(cd "$A/../.." && pwd)
PY=${ACES_PYTHON:-python3}
# the heavy steps wait for a turn, where many aircraft are built at once
HEAVY=$A/tools/heavy.sh; [ -x "$HEAVY" ] || HEAVY=
ACES_PYTHON=$PY bash "$HERE/runup.sh"
D=target/aces/models/aircraft/albatros-d5; SRC=src/aces/aircraft/albatros-d5
cd "$ROOT"
# first, so that the skins are made for the faces that still wear them
$PY -I -B "$HERE/finishes.py"
$PY -I -B "$HERE/level_wheels.py"
$PY -I -B "$HERE/tailplane.py"
$PY -I -B "$HERE/rudder_seam.py"
$HEAVY $PY -I -B "$HERE/lozenge.py"
$HEAVY $PY -I -B "$A/acsurfaces.py" build "$A/surfaces/albatros-d5.py"
$PY -I -B "$A/acdetail.py" classes "$A/detail/albatros-d5.py"
$HEAVY $PY -I -B "$A/acdetail.py" build "$A/detail/albatros-d5.py"
$PY -I -B "$HERE/varnish.py" "$ROOT/target/aces"
$PY -I -B "$HERE/centreline.py"
# last, for tailplane.py and rudder_seam.py change the tail's and the rudder's points
$PY -I -B "$A/../../tools/aircraftfu/convert/acocclusion.py" albatros-d5
# last, what each part hides of itself goes (NOTES.md): 107,480 triangles to 91,868
$PY -I -B "$A/../../tools/aircraftfu/convert/acthin.py" albatros-d5
# after all, from the model as it is drawn: the plywood's panels, pins and varnish, the wings' ribs and tapes, and the
# parts sheet's metal (relief.py, NOTES.md); it shades the skins that the steps above paint, once (relief.json)
rm -f "$D/relief.json"
$PY -I -B "$HERE/relief.py"
# and last of all Richthofen's red, deepened on the shaded skin (the D.III's red.py; red.json says which are done)
$PY -I -B "$HERE/../albatros-d3/red.py"
# and the bare metal of the fittings and the cockpit to materials of its own, which mirror the sky (metal.py)
$PY -I -B "$HERE/metal.py"
echo done
# the materials that it shares with others, in place of its own copies
python3 -I -B "$(git rev-parse --show-toplevel)/scripts/aces/accommon.py"
