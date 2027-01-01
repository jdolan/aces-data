#!/bin/bash
# The Sopwith Triplane, from mgg8's model, at full detail, as it ships: convert.sh [OUT]. OUT defaults to this
# checkout's target/aces/models/aircraft/sopwith-triplane, which it writes into: the steps after the conversion
# (the wheels, the normal and specular maps, the wear and the liveries, the finishes, the wings and tail, the gun,
# the sights, the instruments and the ambient occlusion) work on the data's own directory, and the clean skins go
# to src/aces/aircraft/sopwith-triplane. See ../mgg8.py and spec.py, and
# target/aces/docs/models-sopwith-triplane.txt.
#
# Needs a Python with numpy, scipy and pillow (ACES_PYTHON). The download is $ACES_SOURCES/sopwith-triplane/.
set -euo pipefail
HERE=$(cd "$(dirname "$0")/.." && pwd)                # scripts/aces/aircraft
Q=$(cd "$HERE/../../.." && pwd)                       # this aces-data checkout
PYTHON=${ACES_PYTHON:-python3}
NAME=sopwith-triplane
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
"$PYTHON" -I "$Q/tools/aircraftfu/convert/acwheels.py" "$WORK/acwheels" $NAME
"$PYTHON" -I "$Q/scripts/aces/acround.py" $NAME
"$PYTHON" -I "$Q/scripts/aces/acsurfaces.py" build "$SURFACES"
"$PYTHON" -I "$Q/scripts/aces/acdetail.py" classes "$DETAIL"
"$PYTHON" -I "$Q/scripts/aces/acdetail.py" build "$DETAIL"
# acsurfaces.py sets each layered material's roughness only once acdetail.py has named its normal map
"$PYTHON" -I "$Q/scripts/aces/acsurfaces.py" mats "$SURFACES"
# the cowling, the Clerget, the gun, the struts, the wheels and the propeller take materials of their own, and
# each livery's .skin its black: before the wings are lifted out, so that a strut or a wire is laid as one piece
"$PYTHON" -I "$HERE/$NAME/finishes.py"
"$PYTHON" -I "$Q/scripts/aces/acbreak.py" "$WORK/acbreak" $NAME
# the Sopwith Camel's Vickers in place of the model's own gun
"$PYTHON" -I "$Q/scripts/aces/acborrow.py" $NAME
# a ring sight on that gun, and the windscreen's corners rounded
"$PYTHON" -I "$HERE/$NAME/sights.py"
# the X-Plane Triplane's instruments and controls in place of the model's clock faces
"$PYTHON" -I "$Q/scripts/aces/acfittings.py" $NAME
# the fuselage's sheets welded along its corners, where the sky showed between them
"$PYTHON" -I "$Q/scripts/aces/acweld.py" $NAME
# what the source leaves hanging in the air (NOTES.md, 29 December): the undercarriage's front legs carried up into
# the fuselage, the tail's cables led into it and made fast to their horns, the tail's wires carried on to the tailplane
"$PYTHON" -I "$Q/scripts/aces/acmend.py" $NAME
# the ambient occlusion of what ships: whatever writes an OBJ again drops it
"$PYTHON" -I "$Q/tools/aircraftfu/convert/acocclusion.py" $NAME
# and what nobody can see goes, of every part (NOTES.md): 245,941 triangles to 171,635, about 27 minutes of the GPU
"$PYTHON" -I "$Q/tools/aircraftfu/convert/acthin.py" $NAME --join
# the cloth's relief and shine, from where the ribs, spars, uprights, stringers and lacing lie, and the wheel covers'
# and the airscrew's shine: last, on the models as they ship, which is what it was made and looked at with, and
# after every step that writes a picture or a .mat (NOTES.md, 1 January)
"$PYTHON" -I -B "$HERE/$NAME/relief.py"
