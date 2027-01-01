#!/bin/bash
# Rebuilds the Ansaldo SVA.5's materials and skins, in this checkout, from the sources.
#   rebuild.sh
# Its parts are given their materials (finishes.py), the plain machine's skin is painted (plywood.py), its relief and
# clean skin made (acsurfaces.py), its texels classed and worn (acdetail.py), its board and glass set (cockpit.py),
# and last its normal and specular maps drawn from the model (relief.py).
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd); A=$(cd "$HERE/../.." && pwd); ROOT=$(cd "$A/../.." && pwd)
PY=${ACES_PYTHON:-/Users/jdolan/Coding/quetoo/src/tools/.venv/bin/python3}
# finishes.py moves faces in the conversion's OBJs (aces-data 08c40344's): run on OBJs that it has already moved, a
# rule added since finds nothing. To add one, check those out first: git checkout 08c40344 -- '<folder>/*.obj'
# the heavy steps wait for a turn, where many aircraft are built at once
HEAVY=$A/tools/heavy.sh; [ -x "$HEAVY" ] || HEAVY=
cd "$ROOT"
trap '"$PY" -I -B "$A/acsaved.py" ansaldo-sva5' EXIT    # the finishes Jay saved
# first, so that the skins are made for the faces that still wear them
$PY -I -B "$HERE/finishes.py"
S=${ACES_SOURCES:-$HOME/Coding/aces-sources}/sva5
[ -e "$S/up/texture_4096.png" ] || $HEAVY $PY -I "$A/../../tools/aircraftfu/convert/upscale.py" --size 4096 "$S/dl/x/Ansaldo-SVA5/Models/texture.png" "$S/up/texture_4096.png" upscayl-standard-4x
$PY -I -B "$HERE/plywood.py"
$PY -I -B "$HERE/cockpit.py" board
$HEAVY $PY -I -B "$A/acsurfaces.py" build "$A/surfaces/ansaldo-sva5.py"
$PY -I -B "$A/acdetail.py" classes "$A/detail/ansaldo-sva5.py"
$HEAVY $PY -I -B "$A/acdetail.py" build "$A/detail/ansaldo-sva5.py"
$PY -I -B "$HERE/cockpit.py" glass
# the ambient occlusion of what ships: whatever writes an OBJ again drops it
$PY -I -B "$A/../../tools/aircraftfu/convert/acocclusion.py" ansaldo-sva5
# last, what each part hides of itself goes (NOTES.md): 41,004 triangles to 39,225
$PY -I -B "$A/../../tools/aircraftfu/convert/acthin.py" ansaldo-sva5
# the skin as a built thing, both liveries, and the parts' shine: last, on the model that ships
$PY -I -B "$HERE/relief.py"
echo done
# the materials that it shares with others, in place of its own copies
python3 -I -B "$(git rev-parse --show-toplevel)/scripts/aces/accommon.py"
