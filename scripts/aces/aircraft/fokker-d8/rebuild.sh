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
"$PYTHON" -I "$Q/scripts/aces/acsurfaces.py" build "$SURFACES"
"$PYTHON" -I "$Q/scripts/aces/acdetail.py" classes "$DETAIL"
"$PYTHON" -I "$Q/scripts/aces/acdetail.py" build "$DETAIL"
# acsurfaces.py sets each layered material's roughness only once acdetail.py has named its normal map
"$PYTHON" -I "$Q/scripts/aces/acsurfaces.py" mats "$SURFACES"
# the dials on the instrument board and the Spandaus, others'
"$PYTHON" -I "$Q/scripts/aces/acborrow.py" $NAME
# the Spandaus' bodies in gun steel that takes the light
"$PYTHON" -I "$HERE/$NAME/finishes.py" --guns
# the ambient occlusion of what ships, last: whatever writes an OBJ again drops it
"$PYTHON" -I "$Q/scripts/aces/acocclusion.py" $NAME
