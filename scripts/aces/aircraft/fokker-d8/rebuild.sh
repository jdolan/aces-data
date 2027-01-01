#!/bin/bash
# The Fokker D.VIII's finish, over its converted model: rebuild.sh. convert.sh ends with it, and it runs alone
# after a change to a recipe or to finishes.py. Run again it changes nothing.
#
# Needs a Python with numpy, scipy and pillow (ACES_PYTHON).
set -euo pipefail
HERE=$(cd "$(dirname "$0")/.." && pwd)                # scripts/aces/aircraft
Q=$(cd "$HERE/../../.." && pwd)                       # this aces-data checkout
PYTHON=${ACES_PYTHON:-python3}
NAME=fokker-d8
SURFACES=$Q/scripts/aces/surfaces/$NAME.py
DETAIL=$Q/scripts/aces/detail/$NAME.py

# the struts, tyres and fittings off the skin, before the maps are made of what is left on it
"$PYTHON" -I "$HERE/$NAME/finishes.py"
# The dials on the instrument board and the Spandaus, others', and the Spandaus' bodies in gun steel that takes the
# light. Once only, and before the materials are written: acborrow.py knows its Spandaus by the material that
# finishes.py --guns moves them off, and would set a second pair over the first; and it removes the model's own
# gun's material, which acsurfaces.py would otherwise write values for on the first run alone.
if ! grep -q "^usemtl aircraft/$NAME/gunsteel$" "$Q/target/aces/models/aircraft/$NAME/$NAME.obj"; then
	"$PYTHON" -I "$Q/scripts/aces/acborrow.py" $NAME
	"$PYTHON" -I "$HERE/$NAME/finishes.py" --guns
fi
"$PYTHON" -I "$Q/scripts/aces/acsurfaces.py" build "$SURFACES"
"$PYTHON" -I "$Q/scripts/aces/acdetail.py" classes "$DETAIL"
"$PYTHON" -I "$Q/scripts/aces/acdetail.py" build "$DETAIL"
# acsurfaces.py sets each layered material's roughness only once acdetail.py has named its normal map
"$PYTHON" -I "$Q/scripts/aces/acsurfaces.py" mats "$SURFACES"
# the ambient occlusion of what ships, last: whatever writes an OBJ again drops it
"$PYTHON" -I "$Q/scripts/aces/acrelief.py" $NAME
# the ailerons' leading edges, round about their hinges: the model's end square. Before the bake.
"$PYTHON" -I "$Q/scripts/aces/achinge.py" $NAME aileron-left aileron-right
"$PYTHON" -I "$Q/tools/aircraftfu/convert/acocclusion.py" $NAME
# and what each part hides of itself goes (NOTES.md): 118,905 triangles to 114,206, a minute of the GPU
"$PYTHON" -I "$Q/tools/aircraftfu/convert/acthin.py" $NAME
# the relief and the gloss of the wing, the fuselage's cloth and the tail, laid out on the model: last of the maps
"$PYTHON" -I -B "$HERE/$NAME/relief.py"
# the materials that it shares with others, in place of its own copies
python3 -I -B "$(git rev-parse --show-toplevel)/scripts/aces/accommon.py"
