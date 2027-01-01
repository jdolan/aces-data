#!/bin/bash
# The Sopwith 1 1/2 Strutter, from mgg8's model, at full detail, as it ships: convert.sh [OUT]. OUT defaults to this
# checkout's target/aces/models/aircraft/sopwith-strutter, which it writes into: the steps after the conversion (the
# wheels, the wings and tail, the normal and specular maps, the wear, the gunners' guns and the ambient
# occlusion) work on the data's own directory, and the clean skins go to src/aces/aircraft/sopwith-strutter. See
# ../mgg8.py and spec.py, and target/aces/docs/models-sopwith-strutter.txt.
#
# Needs a Python with numpy, scipy and pillow (ACES_PYTHON). The download is $ACES_SOURCES/sopwith-strutter/.
set -euo pipefail
HERE=$(cd "$(dirname "$0")/.." && pwd)                # scripts/aces/aircraft
Q=$(cd "$HERE/../../.." && pwd)                       # this aces-data checkout
PYTHON=${ACES_PYTHON:-python3}
NAME=sopwith-strutter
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
trap '"$PYTHON" -I -B "$Q/scripts/aces/acsaved.py" sopwith-strutter' EXIT    # the finishes Jay saved
# the frames', stitching's and ribs' dark lines softened, in the clean skins
"$PYTHON" -I "$HERE/$NAME/seams.py"
"$PYTHON" -I "$Q/tools/aircraftfu/convert/acwheels.py" "$WORK/acwheels" $NAME
"$PYTHON" -I "$Q/scripts/aces/acround.py" $NAME
"$PYTHON" -I "$Q/scripts/aces/acbreak.py" "$WORK/acbreak" $NAME
"$PYTHON" -I "$Q/scripts/aces/acsurfaces.py" build "$SURFACES"
"$PYTHON" -I "$Q/scripts/aces/acdetail.py" classes "$DETAIL"
"$PYTHON" -I "$Q/scripts/aces/acdetail.py" build "$DETAIL"
# acsurfaces.py sets each layered material's roughness only once acdetail.py has named its normal map
"$PYTHON" -I "$Q/scripts/aces/acsurfaces.py" mats "$SURFACES"
# the observer's Lewis and its post leave the airframe, to be drawn in their hands
"$PYTHON" -I "$Q/scripts/aces/acweapon.py" $NAME
# the engine, guns, struts, wires, wheels, propeller and woodwork take materials of their own, and the shared ones
"$PYTHON" -I "$HERE/$NAME/metals.py"
# the fuselage's sheets welded along its corners, where the sky showed between them
"$PYTHON" -I "$Q/scripts/aces/acweld.py" $NAME
# what the source leaves hanging in the air (NOTES.md, 29 December): the undercarriage's legs carried up into the
# fuselage and the lower wing, the tail's cables led in and made fast, the wires that came out of the cabane cut back
"$PYTHON" -I "$Q/scripts/aces/acmend.py" $NAME
# the Camel's Vickers in place of its plain one (#1321)
"$PYTHON" -I "$Q/scripts/aces/acborrow.py" $NAME
# the instruments and controls: the Triplane's panel, throttle and trimming wheel, where the board's own dials, 6 cm
# behind its plywood, were never seen (NOTES.md, #1321)
"$PYTHON" -I "$Q/scripts/aces/acfittings.py" $NAME
# the ambient occlusion of what ships: whatever writes an OBJ again drops it
"$PYTHON" -I "$Q/tools/aircraftfu/convert/acocclusion.py" $NAME
# and what nobody can see goes, of every part (NOTES.md): 179,910 triangles to 137,072, about 24 minutes of the GPU
"$PYTHON" -I "$Q/tools/aircraftfu/convert/acthin.py" $NAME --join
# the relief and shine of the wings, the tail and the fuselage, drawn from where the members lie (relief.py): last,
# since it reads the OBJs that ship
"$PYTHON" -I -B "$Q/scripts/aces/aircraft/$NAME/relief.py"
