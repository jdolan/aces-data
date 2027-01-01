#!/bin/bash
# The Sopwith 5F.1 Dolphin, from mgg8's model, at full detail, as it ships: convert.sh [OUT]. OUT defaults to this
# checkout's target/aces/models/aircraft/sopwith-dolphin, which it writes into: the steps after the conversion (the
# wheels, the wings and tail, the normal and specular maps, the wear, the gunners' guns and the ambient
# occlusion) work on the data's own directory, and the clean skins go to src/aces/aircraft/sopwith-dolphin. See
# ../mgg8.py and spec.py, and target/aces/docs/models-sopwith-dolphin.txt.
#
# Needs a Python with numpy, scipy and pillow (ACES_PYTHON). The download is $ACES_SOURCES/sopwith-dolphin/.
set -euo pipefail
HERE=$(cd "$(dirname "$0")/.." && pwd)                # scripts/aces/aircraft
Q=$(cd "$HERE/../../.." && pwd)                       # this aces-data checkout
PYTHON=${ACES_PYTHON:-python3}
NAME=sopwith-dolphin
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
# the nose's panels in grey paint and the forward fuselage in khaki, in the clean skin
"$PYTHON" -I "$HERE/$NAME/paint.py"
"$PYTHON" -I "$Q/tools/aircraftfu/convert/acwheels.py" "$WORK/acwheels" $NAME
"$PYTHON" -I "$Q/scripts/aces/acround.py" $NAME
"$PYTHON" -I "$Q/scripts/aces/acbreak.py" "$WORK/acbreak" $NAME
"$PYTHON" -I "$Q/scripts/aces/acsurfaces.py" build "$SURFACES"
"$PYTHON" -I "$Q/scripts/aces/acdetail.py" classes "$DETAIL"
"$PYTHON" -I "$Q/scripts/aces/acdetail.py" build "$DETAIL"
# acsurfaces.py sets each layered material's roughness only once acdetail.py has named its normal map
"$PYTHON" -I "$Q/scripts/aces/acsurfaces.py" mats "$SURFACES"
# the guns' black paint was flat black from the cockpit: they take the shared gun steel, and its own picture goes
"$PYTHON" -I "$Q/scripts/aces/materials.py" --assign $NAME aircraft/$NAME/gun gunsteel
rm -f "$OUT"/gun.jpg "$OUT"/gun.mat "$OUT"/gun_norm.jpg "$OUT"/gun_spec.png
# the nose's cover, the tubes, the exhausts, the struts, the wires, the wheels and the airscrew take materials of
# their own, and the shared metals and wood
"$PYTHON" -I "$HERE/$NAME/finishes.py"
# the Sopwith Camel's Vickers, in place of the model's own
"$PYTHON" -I "$Q/scripts/aces/acborrow.py" $NAME
# this repository's own Lewis in place of the model's, and the Triplane's instruments and controls on a firewall
"$PYTHON" -I "$Q/scripts/aces/aclewis.py" $NAME
"$PYTHON" -I "$Q/scripts/aces/acfittings.py" $NAME
# the nose's sheet metal on a material of its own, to be tuned apart from the canvas
"$PYTHON" -I "$Q/scripts/aces/acnose.py" $NAME
"$PYTHON" -I "$Q/scripts/aces/aircraft/sopwith-dolphin/sights.py"          # the ring sight between the guns
# the fuselage's sheets welded along its corners, where the sky showed between them
"$PYTHON" -I "$Q/scripts/aces/acweld.py" $NAME
# what the source leaves open (NOTES.md, 29 December): the lower wings' roots carried in under the belly, the
# radiators' frames walled in, the fin's slots at the rudder's horn narrowed; then the undercarriage's legs and the
# wires made fast where they hung in the air, and the nose's faces cut along the edge of its paint
"$PYTHON" -I "$Q/scripts/aces/aircraft/sopwith-dolphin/mend.py"
"$PYTHON" -I "$Q/scripts/aces/acmend.py" $NAME
"$PYTHON" -I "$Q/scripts/aces/acnose.py" $NAME --line
# the ambient occlusion of what ships, last: whatever writes an OBJ again drops it
"$PYTHON" -I "$Q/tools/aircraftfu/convert/acocclusion.py" $NAME
# and what nobody can see goes, of every part (NOTES.md): 232,691 triangles to 148,193, about 15 minutes of the GPU
"$PYTHON" -I "$Q/tools/aircraftfu/convert/acthin.py" $NAME --join
# the cloth's relief and shine, from where the ribs, spars and stringers lie, and the painted tubes and cover without
# bare metal's flag: last, on the materials and maps that the steps above leave (relief.py's docstring)
"$PYTHON" -I -B "$HERE/$NAME/relief.py"
