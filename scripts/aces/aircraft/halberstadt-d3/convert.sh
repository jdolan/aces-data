#!/bin/bash
# The Halberstadt D.III, from its FBX, at full detail, as it ships: convert.sh [OUT]. OUT defaults to
# this checkout's target/aces/models/aircraft/halberstadt-d3, which it writes into as fbx2obj.py writes
# the Fokker D.VII's: the steps after the conversion (the wheels, the wings and tail, the cockpit's
# leather, the normal and specular maps and the detail layers) work on the data's own directory, and
# the clean skins go to src/aces/aircraft/halberstadt-d3. See convert.py, and the aircraft's
# target/aces/docs/models-halberstadt-d3.txt.
#
# Needs assimp, and a Python with numpy, scipy and pillow (ACES_PYTHON). The download is
# $ACES_SOURCES/halberstadt/: Halberstad+D.fbx and txt.zip.
set -euo pipefail
S=${ACES_SOURCES:-$HOME/Coding/aces-sources}
HERE=$(cd "$(dirname "$0")/.." && pwd)                # scripts/aces/aircraft
Q=$(cd "$HERE/../../.." && pwd)                       # this aces-data checkout
PYTHON=${ACES_PYTHON:-/Users/jdolan/Coding/quetoo/src/tools/.venv/bin/python3}
NAME=halberstadt-d3
OUT=${1:-$Q/target/aces/models/aircraft/$NAME}
WORK=${ACES_OUT:-$Q/build/aircraft}/$NAME.work
SURFACES=$Q/scripts/aces/surfaces/$NAME.py
DETAIL=$Q/scripts/aces/detail/$NAME.py

mkdir -p "$WORK"
unzip -o -q "$(sh "$Q/tools/aircraftfu/original.sh" $NAME txt.zip)" -d "$WORK"
"$PYTHON" -I "$HERE/$NAME/convert.py" "$(sh "$Q/tools/aircraftfu/original.sh" $NAME Halberstad+D.fbx)" "$WORK" "$OUT" --work "$WORK" \
    --src "$Q/src/aces/aircraft/$NAME"
if [ "$OUT" != "$Q/target/aces/models/aircraft/$NAME" ]; then
    echo "converted into $OUT; the steps after it work on the data's own directory, so they are not run"
    exit 0
fi
"$PYTHON" -I "$Q/tools/aircraftfu/convert/acwheels.py" "$WORK/acwheels" $NAME
"$PYTHON" -I "$Q/scripts/aces/acround.py" $NAME
"$PYTHON" -I "$Q/scripts/aces/acbreak.py" "$WORK/acbreak" $NAME
"$PYTHON" -I "$Q/scripts/aces/acleather.py" "$SURFACES"
"$PYTHON" -I "$Q/scripts/aces/acsurfaces.py" build "$SURFACES"
"$PYTHON" -I "$Q/scripts/aces/acdetail.py" classes "$DETAIL"
"$PYTHON" -I "$Q/scripts/aces/acdetail.py" build "$DETAIL"
# acsurfaces.py sets each layered material's roughness only once acdetail.py has named its normal map
"$PYTHON" -I "$Q/scripts/aces/acsurfaces.py" mats "$SURFACES"
# the materials a livery swaps whole, which acdetail.py leaves out of its .skin
"$PYTHON" -I "$Q/scripts/aces/aircraft/$NAME/skins.py" "$Q/target/aces/models/aircraft/$NAME" "$Q/scripts/aces/liveries/$NAME.py"
# the seams along the top corners of the fuselage closed
"$PYTHON" -I "$HERE/$NAME/seam.py"
# the ambient occlusion of what ships, last: whatever writes an OBJ again drops it
"$PYTHON" -I "$Q/tools/aircraftfu/convert/acocclusion.py" halberstadt-d3
# last, what each part hides of itself goes (NOTES.md): 94,856 triangles to 82,560
"$PYTHON" -I "$Q/tools/aircraftfu/convert/acthin.py" halberstadt-d3
# the cloth as cloth, and the maps for roughness 1: last, over what the recipes above have made (NOTES.md, 1 January)
rm -f "$Q/target/aces/models/aircraft/halberstadt-d3/relief.json"
"$PYTHON" -I -B "$HERE/$NAME/relief.py"
