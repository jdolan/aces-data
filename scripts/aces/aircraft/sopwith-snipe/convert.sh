#!/bin/bash
# The Sopwith 7F.1 Snipe, from mgg8's model, at full detail, as it ships: convert.sh [OUT]. OUT defaults to this
# checkout's target/aces/models/aircraft/sopwith-snipe, which it writes into: the steps after the conversion (the
# wheels, the wings and tail, the normal and specular maps, the wear, the gunners' guns and the ambient
# occlusion) work on the data's own directory, and the clean skins go to src/aces/aircraft/sopwith-snipe. See
# ../mgg8.py and spec.py, and target/aces/docs/models-sopwith-snipe.txt.
#
# Needs a Python with numpy, scipy and pillow (ACES_PYTHON). The download is $ACES_SOURCES/sopwith-snipe/.
set -euo pipefail
HERE=$(cd "$(dirname "$0")/.." && pwd)                # scripts/aces/aircraft
Q=$(cd "$HERE/../../.." && pwd)                       # this aces-data checkout
PYTHON=${ACES_PYTHON:-python3}
NAME=sopwith-snipe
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
"$PYTHON" -I "$HERE/$NAME/cowl.py"
# the maker's silver dope to PC10 and clear-doped linen, on the clean sheets the weathering reads
"$PYTHON" -I "$HERE/$NAME/livery.py"
"$PYTHON" -I "$Q/tools/aircraftfu/convert/acwheels.py" "$WORK/acwheels" $NAME
"$PYTHON" -I "$Q/scripts/aces/acround.py" $NAME
"$PYTHON" -I "$Q/scripts/aces/acbreak.py" "$WORK/acbreak" $NAME
"$PYTHON" -I "$Q/scripts/aces/acsurfaces.py" build "$SURFACES"
"$PYTHON" -I "$Q/scripts/aces/acdetail.py" classes "$DETAIL"
"$PYTHON" -I "$Q/scripts/aces/acdetail.py" build "$DETAIL"
# acsurfaces.py sets each layered material's roughness only once acdetail.py has named its normal map
"$PYTHON" -I "$Q/scripts/aces/acsurfaces.py" mats "$SURFACES"
# the struts, wires, wheels, engine, guns and airscrew on materials of their own
"$PYTHON" -I "$HERE/$NAME/finishes.py"
# the Aldis sight out of the pilot's view, and the ring sight and windscreen rounded
"$PYTHON" -I "$HERE/$NAME/sights.py"
# the Sopwith Camel's Vickers in place of the model's own guns
"$PYTHON" -I "$Q/scripts/aces/acborrow.py" $NAME
# the nose's sheet metal on a material of its own, to be tuned apart from the canvas
"$PYTHON" -I "$Q/scripts/aces/acnose.py" $NAME
# the fuselage's sheets welded along its corners, where the sky showed between them
"$PYTHON" -I "$Q/scripts/aces/acweld.py" $NAME
# what the source leaves hanging in the air (NOTES.md, 29 December): the tail's cables made fast to their horns
# and led into the fuselage, the tail's and the wings' wires carried on to the skin they stopped short of
"$PYTHON" -I "$Q/scripts/aces/acmend.py" $NAME
# the rims of the hub's plates, which finishes.py leaves in teeth, and the nose's metal against the canvas, which
# the source leaves in steps (NOTES.md, 29 December)
"$PYTHON" -I "$HERE/$NAME/mend.py"
# the ambient occlusion of what ships, last: whatever writes an OBJ again drops it
"$PYTHON" -I "$Q/tools/aircraftfu/convert/acocclusion.py" $NAME
# and what nobody can see goes, of every part (NOTES.md): 220,685 triangles to 143,897, about 30 minutes of the GPU
"$PYTHON" -I "$Q/tools/aircraftfu/convert/acthin.py" $NAME --join
# the cloth's relief and shine, from where the ribs, spars, stringers and lacing lie, and the black legs' paint:
# last, on the materials and maps that the steps above leave (relief.py's docstring)
"$PYTHON" -I -B "$HERE/$NAME/relief.py"
