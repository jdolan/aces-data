#!/bin/bash
# The Zeppelin-Staaken R.VI, from mgg8's model, at full detail, as it ships: convert.sh [OUT]. OUT defaults to this
# checkout's target/aces/models/aircraft/staaken-r6, which it writes into: the steps after the conversion (the
# wheels, the wings and tail, the normal and specular maps, the wear, the gunners' guns and the ambient
# occlusion) work on the data's own directory, and the clean skins go to src/aces/aircraft/staaken-r6. See
# ../mgg8.py and spec.py, and target/aces/docs/models-staaken-r6.txt.
#
# Needs a Python with numpy, scipy and pillow (ACES_PYTHON). The download is $ACES_SOURCES/zeppelin-staaken/.
set -euo pipefail
HERE=$(cd "$(dirname "$0")/.." && pwd)                # scripts/aces/aircraft
Q=$(cd "$HERE/../../.." && pwd)                       # this aces-data checkout
PYTHON=${ACES_PYTHON:-python3}
NAME=staaken-r6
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
# mgg8.py, with the fabric painted afresh as the night bombers' hexagons (night.py)
"$PYTHON" -I "$HERE/$NAME/night.py" $NAME "$OUT" --src "$Q/src/aces/aircraft/$NAME"
if [ "$OUT" != "$DATA" ]; then
    echo "converted into $OUT; the steps after it work on the data's own directory, so they are not run"
    exit 0
fi
"$PYTHON" -I "$Q/scripts/aces/acwheels.py" "$WORK/acwheels" $NAME
"$PYTHON" -I "$Q/scripts/aces/acround.py" $NAME
"$PYTHON" -I "$Q/scripts/aces/acbreak.py" "$WORK/acbreak" $NAME
"$PYTHON" -I "$Q/scripts/aces/acsurfaces.py" build "$SURFACES"
"$PYTHON" -I "$Q/scripts/aces/acdetail.py" classes "$DETAIL"
"$PYTHON" -I "$Q/scripts/aces/acdetail.py" build "$DETAIL"
# acsurfaces.py sets each layered material's roughness only once acdetail.py has named its normal map
"$PYTHON" -I "$Q/scripts/aces/acsurfaces.py" mats "$SURFACES"
# the nose and dorsal gunners' Parabellums and their posts leave the airframe, to be drawn in their hands
"$PYTHON" -I "$Q/scripts/aces/acweapon.py" $NAME
# the engines, exhausts, propellers, wheels and guns take materials of their own, and the shared metals
"$PYTHON" -I "$HERE/$NAME/metals.py"
# the three dials grow, and are copied along the source's bare instrument board
"$PYTHON" -I "$HERE/$NAME/board.py"
# the cabin lined in plywood of its own, and its windows opened through the skin and the lining
"$PYTHON" -I "$HERE/$NAME/cabin.py"
"$PYTHON" -I "$HERE/$NAME/windows.py"
# the ambient occlusion of what ships, last: whatever writes an OBJ again drops it
"$PYTHON" -I "$Q/scripts/aces/acocclusion.py" $NAME
# the wings' and the fittings' .mat are as Jay saved them in the viewer, which the recipe's defaults would change
git -C "$Q" checkout -- "target/aces/models/aircraft/$NAME/wings.mat" "target/aces/models/aircraft/$NAME/fittings.mat"
