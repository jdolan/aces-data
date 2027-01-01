#!/bin/bash
# The AEG G.IV, from mgg8's model, at full detail, as it ships: convert.sh [OUT]. OUT defaults to this
# checkout's target/aces/models/aircraft/aeg-g4, which it writes into: the steps after the conversion (the
# wheels, the wings and tail, the normal and specular maps, the wear, the gunners' guns and the ambient
# occlusion) work on the data's own directory, and the clean skins go to src/aces/aircraft/aeg-g4. See
# ../mgg8.py and spec.py, and target/aces/docs/models-aeg-g4.txt.
#
# Needs a Python with numpy, scipy and pillow (ACES_PYTHON). The download is $ACES_SOURCES/aeg-g4/.
set -euo pipefail
HERE=$(cd "$(dirname "$0")/.." && pwd)                # scripts/aces/aircraft
Q=$(cd "$HERE/../../.." && pwd)                       # this aces-data checkout
PYTHON=${ACES_PYTHON:-python3}
NAME=aeg-g4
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
# the struts, bearers, legs and bomb racks in dark grey paint, in the clean skin
"$PYTHON" -I "$HERE/$NAME/struts.py"
"$PYTHON" -I "$HERE/$NAME/nose.py"
"$PYTHON" -I "$HERE/$NAME/night.py"
# the crosses' white open at their arms' ends, as the survivor's are
"$PYTHON" -I "$HERE/$NAME/crosses.py"
"$PYTHON" -I "$Q/tools/aircraftfu/convert/acwheels.py" "$WORK/acwheels" $NAME
"$PYTHON" -I "$Q/scripts/aces/acround.py" $NAME
"$PYTHON" -I "$Q/scripts/aces/acbreak.py" "$WORK/acbreak" $NAME
# the cockpits' rims take leather of their own
"$PYTHON" -I "$Q/scripts/aces/acleather.py" "$SURFACES"
"$PYTHON" -I "$Q/scripts/aces/acsurfaces.py" build "$SURFACES"
"$PYTHON" -I "$Q/scripts/aces/acdetail.py" classes "$DETAIL"
"$PYTHON" -I "$Q/scripts/aces/acdetail.py" build "$DETAIL"
# acsurfaces.py sets each layered material's roughness only once acdetail.py has named its normal map
"$PYTHON" -I "$Q/scripts/aces/acsurfaces.py" mats "$SURFACES"
# the gunners' Parabellums and their posts leave the airframe, to be drawn in their hands
"$PYTHON" -I "$Q/scripts/aces/acweapon.py" $NAME
# the engines, propellers and guns take materials of their own, and the shared metals
"$PYTHON" -I "$HERE/$NAME/metals.py"
# the nose cap's two small charts, which acdetail.py paints as flat diamonds
"$PYTHON" -I "$HERE/$NAME/darn.py"
# the fuselage's sheets welded along its corners, where the sky showed between them
"$PYTHON" -I "$Q/scripts/aces/acweld.py" $NAME
# what the source leaves hanging in the air (NOTES.md, 29 December): the engines' stay tubes carried on to the
# fuselage, and the wires that ended beside it led in
"$PYTHON" -I "$Q/scripts/aces/acmend.py" $NAME
# the ambient occlusion of what ships: whatever writes an OBJ again drops it
"$PYTHON" -I "$Q/tools/aircraftfu/convert/acocclusion.py" $NAME
# and what nobody can see goes, of every part (NOTES.md): 134,218 triangles to 106,692, about 37 minutes of the GPU
"$PYTHON" -I "$Q/tools/aircraftfu/convert/acthin.py" $NAME --join
# the skins as built things, last: ribs, tapes and the nose's joints in the normal and specular maps (relief.py)
"$PYTHON" -I -B "$HERE/$NAME/relief.py"
# the note on the gunners' pillars, which no step above writes, at the listing's end
DOC="$Q/target/aces/docs/models-$NAME.txt"
grep -qF "$(head -1 "$HERE/$NAME/notes.txt")" "$DOC" || { echo >> "$DOC"; cat "$HERE/$NAME/notes.txt" >> "$DOC"; }
