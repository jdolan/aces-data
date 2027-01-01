#!/bin/bash
# rebuild.sh : the SPAD VII's finishes, skin and maps, from its scripts. Run it twice: the second run changes nothing.
# acsurfaces.py and acdetail.py reset what Jay saved in the flat materials (the glass, the instruments, the seat): those
# .mat files are put back from git.
set -euo pipefail
cd "$(dirname "$0")/../../../.."
P="${PYTHON:-/Users/jdolan/Coding/quetoo/src/tools/.venv/bin/python3} -I -B"
A=scripts/aces
H=${HEAVY-$A/tools/heavy.sh}      # takes a turn among the heavy jobs
D=target/aces/models/aircraft/spad-s7
$P $A/aircraft/spad-s7/plain.py
$P $A/aircraft/spad-s7/finishes.py
$P $A/aircraft/spad-s7/cowl.py
$H $P $A/acsurfaces.py build $A/surfaces/spad-s7.py
$P $A/acdetail.py classes $A/detail/spad-s7.py
$H $P $A/acdetail.py build $A/detail/spad-s7.py
$P $A/aircraft/spad-s7/timber.py
for f in $(git status --short $D | awk '$1 == "M" {print $2}' | grep '\.mat$' | grep -v '/texture[^/]*\.mat$'); do git checkout -- "$f"; done
$P $A/acsaved.py spad-s7          # the finishes Jay saved
# the ambient occlusion of what ships: whatever writes an OBJ again drops it
$P $A/../../tools/aircraftfu/convert/acocclusion.py spad-s7
# last, what each part hides of itself goes (NOTES.md): 78,317 triangles to 74,881
$P $A/../../tools/aircraftfu/convert/acthin.py spad-s7
# the skin's relief and shine, and the light shading of its colour that goes with them: the last painter (relief.py)
rm -f $D/relief.json
$P $A/aircraft/spad-s7/relief.py
git status --short
# the materials that it shares with others, in place of its own copies
python3 -I -B "$(git rev-parse --show-toplevel)/scripts/aces/accommon.py"
