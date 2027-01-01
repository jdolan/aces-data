#!/bin/bash
# The Rumpler C.IV, from mgg8's model, at full detail, as it ships: convert.sh [OUT]. OUT defaults to this
# checkout's target/aces/models/aircraft/rumpler-c4, which it writes into: the steps after the conversion (the
# wheels, the wings and tail, the normal and specular maps, the wear, the observer's gun and the ambient
# occlusion) work on the data's own directory, and the clean skins go to src/aces/aircraft/rumpler-c4. See
# ../mgg8.py and spec.py, and target/aces/docs/models-rumpler-c4.txt.
#
# Needs a Python with numpy, scipy and pillow (ACES_PYTHON). The download is $ACES_SOURCES/rumper-c4/.
set -euo pipefail
HERE=$(cd "$(dirname "$0")/.." && pwd)                # scripts/aces/aircraft
Q=$(cd "$HERE/../../.." && pwd)                       # this aces-data checkout
PYTHON=${ACES_PYTHON:-python3}
NAME=rumpler-c4
DATA=$Q/target/aces/models/aircraft/$NAME
OUT=${1:-$DATA}
WORK=${ACES_OUT:-$Q/build/aircraft}/$NAME.work
SURFACES=$Q/scripts/aces/surfaces/$NAME.py
DETAIL=$Q/scripts/aces/detail/$NAME.py

mkdir -p "$WORK"
if [ "$OUT" = "$DATA" ]; then
    # the parts are lifted from the airframe afresh
    rm -f "$OUT"/*.obj
    "$PYTHON" -I -c 'import sys; sys.path.insert(0, sys.argv[1]); import acjson; acjson.write_parts(sys.argv[2], [])' \
        "$Q/scripts/aces" "$OUT/aircraft.json"
fi
"$PYTHON" -I "$HERE/mgg8.py" $NAME "$OUT" --src "$Q/src/aces/aircraft/$NAME"
if [ "$OUT" != "$DATA" ]; then
    echo "converted into $OUT; the steps after it work on the data's own directory, so they are not run"
    exit 0
fi
# the struts, wires and the observer's ring in dull olive-grey paint, in the clean skin
"$PYTHON" -I "$HERE/$NAME/struts.py"
# printed lozenge on the wings, the tail and the fuselage aft, and an olive-grey nose, in the clean skins
"$PYTHON" -I "$HERE/$NAME/lozenge.py"
"$PYTHON" -I "$Q/tools/aircraftfu/convert/acwheels.py" "$WORK/acwheels" $NAME
"$PYTHON" -I "$Q/scripts/aces/acround.py" $NAME
"$PYTHON" -I "$Q/scripts/aces/acbreak.py" "$WORK/acbreak" $NAME
"$PYTHON" -I "$Q/scripts/aces/acsurfaces.py" build "$SURFACES"
"$PYTHON" -I "$Q/scripts/aces/acdetail.py" classes "$DETAIL"
"$PYTHON" -I "$Q/scripts/aces/acdetail.py" build "$DETAIL"
# acsurfaces.py sets each layered material's roughness only once acdetail.py has named its normal map
"$PYTHON" -I "$Q/scripts/aces/acsurfaces.py" mats "$SURFACES"
# the observer's Parabellum and its post leave the airframe, to be drawn in his hands
# the pilot's Spandau, the Albatros D.III's
"$PYTHON" -I "$Q/scripts/aces/acborrow.py" $NAME
"$PYTHON" -I "$Q/scripts/aces/acweapon.py" $NAME
# the engine, cowl, propeller, observer's gun and tyres take materials of their own, and the shared metals
"$PYTHON" -I "$HERE/$NAME/finishes.py"
# the fuselage's sheets welded along its corners, where the sky showed between them
"$PYTHON" -I "$Q/scripts/aces/acweld.py" $NAME
# what the source leaves hanging in the air (NOTES.md, 29 December): the wings' wires carried on to the wings they
# stopped short of, the elevator's cables led into the fuselage
"$PYTHON" -I "$Q/scripts/aces/acmend.py" $NAME
# the ambient occlusion of what ships, last: whatever writes an OBJ again drops it
"$PYTHON" -I "$Q/tools/aircraftfu/convert/acocclusion.py" $NAME
# and what nobody can see goes, of every part (NOTES.md): 207,216 triangles to 148,693, about 29 minutes of the GPU
# the wings only of what they hide themselves: --join, which every other part has, pushed their stacked sheets of
# paint through one another, a white streak in the black of the lower cross
"$PYTHON" -I "$Q/tools/aircraftfu/convert/acthin.py" $NAME wing-left.obj wing-right.obj
"$PYTHON" -I "$Q/tools/aircraftfu/convert/acthin.py" $NAME --join
# the relief and the gloss of the wings, the tail and the fuselage, from where each texel lies on the aircraft
rm -f "$Q/target/aces/models/aircraft/$NAME/relief.json"
"$PYTHON" -I -B "$HERE/$NAME/relief.py"
