#!/bin/bash
# Rebuilds the Bristol Scout's finishes and skins in this checkout, from the shipped OBJs and the sources.
#   rebuild.sh
# The parts that are not fabric take materials of their own (finishes.py), then the skins' relief and clean skins
# are made (acsurfaces.py), their texels classed and the liveries worn (acdetail.py). convert.sh makes the OBJs.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd); A=$(cd "$HERE/.." && cd .. && pwd); ROOT=$(cd "$A/../.." && pwd)
PY=${ACES_PYTHON:-/Users/jdolan/Coding/quetoo/src/tools/.venv/bin/python3}
# the heavy steps wait for a turn, where many aircraft are built at once
HEAVY=$A/tools/heavy.sh; [ -x "$HEAVY" ] || HEAVY=
cd "$ROOT"
# first, so that the skins are made for the faces that still wear them
$PY -I -B "$HERE/finishes.py"
$PY -I -B "$HERE/panels.py"
$HEAVY $PY -I -B "$A/acsurfaces.py" build "$A/surfaces/bristol-scout.py"
$PY -I -B "$A/acdetail.py" classes "$A/detail/bristol-scout.py"
$HEAVY $PY -I -B "$A/acdetail.py" build "$A/detail/bristol-scout.py"
$PY -I -B "$A/acsurfaces.py" mats "$A/surfaces/bristol-scout.py"
# A rebuild resets what Jay saved from the viewer: the skins' specularity (3.25) and the roughness of the dials',
# the glasses', the brass's and the sight's materials (0). Every .mat that was there before is put back as it was.
D=target/aces/models/aircraft/bristol-scout
for f in $(git diff --name-only -- "$D/*.mat"); do [ -e "$f" ] && git checkout -- "$f"; done
# the ambient occlusion of what ships: whatever writes an OBJ again drops it
$PY -I -B tools/aircraftfu/convert/acocclusion.py bristol-scout
# last, what each part hides of itself goes (NOTES.md): 41,696 triangles to 36,777
$PY -I -B tools/aircraftfu/convert/acthin.py bristol-scout
# the cloth as cloth, and the maps for roughness 1: last, over what the recipes above have made (NOTES.md, 1 January)
rm -f "$D/relief.json"
$PY -I -B scripts/aces/aircraft/bristol-scout/relief.py
echo done
# the materials that it shares with others, in place of its own copies
python3 -I -B "$(git rev-parse --show-toplevel)/scripts/aces/accommon.py"
