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
# step LABEL: under aircraftfu (AIRCRAFTFU set) the check after a step, and a stop after the step in ACES_UNTIL; otherwise nothing
step() {
    now=$(date +%s); echo "aircraftfu: $1 took $(( now - ${AF_LAST:-$now} )) s"; export AF_LAST=$now
    if [ -n "${AIRCRAFTFU:-}" ]; then
        $PY -I "$ROOT/tools/aircraftfu/checks.py" albatros-d3 "$1" "$ROOT/target/aces/models/aircraft/albatros-d3" || { echo "aircraftfu: the check after $1 failed" >&2; exit 1; }
        if [ "${ACES_UNTIL:-}" = "$1" ]; then echo "aircraftfu: stopped after $1, as asked"; exit 0; fi
    fi
}
$PY -I -B "$HERE/paint.py"
step paint
# before acsurfaces.py, so that the skins are made for the faces that still wear them
$PY -I -B "$HERE/finishes.py"
step finishes
$PY -I -B "$HERE/shape.py"
step shape
$HEAVY $PY -I -B "$A/acsurfaces.py" build "$A/surfaces/albatros-d3.py"
step surfaces
$PY -I -B "$A/acdetail.py" classes "$A/detail/albatros-d3.py"
step classes
$HEAVY $PY -I -B "$A/acdetail.py" build "$A/detail/albatros-d3.py"
step detail
# acsurfaces.py sets each layered material's roughness only once acdetail.py has named its normal map
$PY -I -B "$A/acsurfaces.py" mats "$A/surfaces/albatros-d3.py"
step mats
$PY -I -B "$HERE/varnish.py" "$ROOT/target/aces"
# the ring sight's card black, as the fleet's (a pass over every aircraft that was run once, at 12-24 17:43, a4ba388c)
$PY -I -B "$A/acringsight.py" albatros-d3
step materials
$PY -I -B "$A/../../tools/aircraftfu/convert/acocclusion.py" albatros-d3
step occlusion
# last, what each part hides of itself goes (NOTES.md): 11,013 triangles to 9,776
$PY -I -B "$A/../../tools/aircraftfu/convert/acthin.py" albatros-d3
step thin
# after all, from the model as it is drawn: the shell's joints as painted, the varnish, the wings' ribs and tapes
# (relief.py, NOTES.md); it shades the skins that the steps above paint, once (relief.json)
rm -f "$ROOT/target/aces/models/aircraft/albatros-d3/relief.json"
$PY -I -B "$HERE/relief.py"
step relief
# and last of all Richthofen's red, deepened on the shaded skins (red.py; red.json says which are done)
$PY -I -B "$HERE/red.py"
step red
echo done
# the materials that it shares with others, in place of its own copies
python3 -I -B "$(git rev-parse --show-toplevel)/scripts/aces/accommon.py"
