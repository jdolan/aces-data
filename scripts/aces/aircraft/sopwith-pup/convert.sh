#!/bin/bash
# The Sopwith Pup, from mgg8's model, at full detail, as it ships: convert.sh [OUT]. OUT defaults to this
# checkout's target/aces/models/aircraft/sopwith-pup, which it writes into: the steps after the conversion (the
# wheels, the wings and tail, the normal and specular maps, the wear, the gunners' guns and the ambient
# occlusion) work on the data's own directory, and the clean skins go to src/aces/aircraft/sopwith-pup. See
# ../mgg8.py and spec.py, and target/aces/docs/models-sopwith-pup.txt.
#
# Needs a Python with numpy, scipy and pillow (ACES_PYTHON). The download is $ACES_SOURCES/sopwith-pup/.
set -euo pipefail
HERE=$(cd "$(dirname "$0")/.." && pwd)                # scripts/aces/aircraft
Q=$(cd "$HERE/../../.." && pwd)                       # this aces-data checkout
PYTHON=${ACES_PYTHON:-python3}
NAME=sopwith-pup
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
trap '"$PYTHON" -I -B "$Q/scripts/aces/acsaved.py" sopwith-pup' EXIT    # the finishes Jay saved
# the khaki, in the clean skins, as the brown that PC10 is on the Pups that fly
"$PYTHON" -I "$HERE/$NAME/pc10.py"
"$PYTHON" -I "$Q/tools/aircraftfu/convert/acwheels.py" "$WORK/acwheels" $NAME
"$PYTHON" -I "$Q/scripts/aces/acround.py" $NAME
"$PYTHON" -I "$Q/scripts/aces/acbreak.py" "$WORK/acbreak" $NAME
"$PYTHON" -I "$Q/scripts/aces/acsurfaces.py" build "$SURFACES"
"$PYTHON" -I "$Q/scripts/aces/acdetail.py" classes "$DETAIL"
"$PYTHON" -I "$Q/scripts/aces/acdetail.py" build "$DETAIL"
# acsurfaces.py sets each layered material's roughness only once acdetail.py has named its normal map
"$PYTHON" -I "$Q/scripts/aces/acsurfaces.py" mats "$SURFACES"
# the cowling, the Le Rhône, the gun, the struts, the wheels and the propeller take materials of their own
"$PYTHON" -I "$HERE/$NAME/finishes.py"
# the cloth's relief and shine, from where the ribs, spars, uprights and lacing lie, and the wheel covers', the
# decking's and the airscrew's shine: after every step that writes a picture (NOTES.md, 1 January)
"$PYTHON" -I -B "$HERE/$NAME/relief.py"
# the Sopwith Camel's Vickers in place of the model's own guns
"$PYTHON" -I "$Q/scripts/aces/acborrow.py" $NAME
# a ring sight on that gun, and the windscreen's corners rounded
"$PYTHON" -I "$HERE/$NAME/sights.py"
# the Triplane's instruments and controls in place of the model's clock faces
"$PYTHON" -I "$Q/scripts/aces/acfittings.py" $NAME
# the fuselage's sheets welded along its corners, where the sky showed between them
"$PYTHON" -I "$Q/scripts/aces/acweld.py" $NAME
# what the source leaves hanging in the air (NOTES.md, 29 December): the undercarriage's rear legs carried up into the
# lower wing, the wing's wires cut back into it, the tail's cables led into the fuselage
"$PYTHON" -I "$Q/scripts/aces/acmend.py" $NAME
# the cowl's edges, which finishes.py leaves in teeth where a row of faces straddles them (NOTES.md, 29 December)
"$PYTHON" -I "$HERE/$NAME/mend.py"
# the ambient occlusion of what ships, last: whatever writes an OBJ again drops it
"$PYTHON" -I "$Q/tools/aircraftfu/convert/acocclusion.py" $NAME
# and what nobody can see goes, of every part (NOTES.md): 230,927 triangles to 158,344, about 38 minutes of the GPU
"$PYTHON" -I "$Q/tools/aircraftfu/convert/acthin.py" $NAME --join
