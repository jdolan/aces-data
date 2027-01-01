#!/bin/bash
# Rebuilds the Nieuport 17's skins, materials and liveries, in this checkout, from the sources and the shipped OBJs.
#   rebuild.sh
# Its parts that are not fabric leave the skins (finishes.py), the skins are painted plain (clean.py), their relief
# and clean pictures made (acsurfaces.py), their texels classed and the liveries painted and worn (acdetail.py).
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd); A=$(cd "$HERE/.." && cd .. && pwd); ROOT=$(cd "$A/../.." && pwd)
PY=${ACES_PYTHON:-/Users/jdolan/Coding/quetoo/src/tools/.venv/bin/python3}
# the heavy steps wait for a turn, where many aircraft are built at once
HEAVY=$A/tools/heavy.sh; [ -x "$HEAVY" ] || HEAVY=
D=target/aces/models/aircraft/nieuport-17
cd "$ROOT"
$PY -I -B "$HERE/mend.py"
# first, so that the skins are made for the faces that still wear them
$PY -I -B "$HERE/finishes.py"
$PY -I -B "$HERE/clean.py"
$HEAVY $PY -I -B "$A/acsurfaces.py" build "$A/surfaces/nieuport-17.py"
$PY -I -B "$A/acdetail.py" classes "$A/detail/nieuport-17.py"
$HEAVY $PY -I -B "$A/acdetail.py" build "$A/detail/nieuport-17.py"
# a build raises the roughness of the glass and the dials, which Jay's files hold at their own
git checkout -- $D/screen_glass.mat $D/shade.mat
# and what nobody can see goes, of every part, after `achinge.py` and `acocclusion.py` (NOTES.md): 198,347 triangles to
# 126,655, about 44 minutes of the GPU
$PY -I -B "$A/../../tools/aircraftfu/convert/acthin.py" nieuport-17 --join
# the skin's relief and shine, from its members, over what acsurfaces.py drew (NOTES.md): last of what draws
$PY -I -B "$HERE/relief.py"
echo done
# the materials that it shares with others, in place of its own copies
python3 -I -B "$(git rev-parse --show-toplevel)/scripts/aces/accommon.py"
