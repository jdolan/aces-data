#!/bin/bash
# rebuild.sh : the Gotha G.V's struts, deck, metal parts, edges, skin and maps, from its scripts. Run it twice: the second run changes
# nothing. acsurfaces.py and acdetail.py remake the engine's and the guns' maps too (engine.py paints the engine's again), and reset the roughness of the
# flat materials (the glass, the instruments), all of which are as Jay left them: those are put back from git.
cd "$(dirname "$0")/../../../.." || exit 1
set -o pipefail
P="${PYTHON:-/Users/jdolan/Coding/quetoo/src/tools/.venv/bin/python3} -I -B"
A=scripts/aces
H=${HEAVY-$A/tools/heavy.sh}      # takes a turn among the heavy jobs
D=target/aces/models/aircraft/gotha-g5
$P $A/aircraft/gotha-g5/struts.py &&
$P $A/aircraft/gotha-g5/deck.py &&
$P $A/aircraft/gotha-g5/metals.py &&
$P $A/aircraft/gotha-g5/edges.py &&
$P $A/aircraft/gotha-g5/repaint.py | tail -1 &&
$H $P $A/acsurfaces.py build $A/surfaces/gotha-g5.py | grep -i "texture\|ribbed" &&
$P $A/acdetail.py classes $A/detail/gotha-g5.py | tail -2 &&
$H $P $A/acdetail.py build $A/detail/gotha-g5.py texture | tail -1 || exit 1
$P $A/aircraft/gotha-g5/engine.py
[ -f $A/aircraft/gotha-g5/cockpit.py ] && $P $A/aircraft/gotha-g5/cockpit.py
git checkout -- $D/guns.jpg $D/guns_norm.jpg $D/guns_spec.png
for f in $(git status --short $D | awk '{print $2}' | grep '\.mat$' | grep -v '/texture\.mat$'); do git checkout -- "$f"; done
# the ambient occlusion of what ships, and then what each part hides of itself goes (NOTES.md): 115,445 triangles to
# 107,126. A thinned OBJ is neither baked nor thinned again.
$P $A/../../tools/aircraftfu/convert/acocclusion.py gotha-g5
$P $A/../../tools/aircraftfu/convert/acthin.py gotha-g5
# the skin as a built thing, its normal and specular maps drawn from the model: last, on the model that ships
$P $A/aircraft/gotha-g5/relief.py | tail -1
# and the engines' bare crankcases to a material of their own, which mirrors the sky (metal.py)
$P $A/aircraft/gotha-g5/metal.py
git status --short
# the materials that it shares with others, in place of its own copies
python3 -I -B "$(git rev-parse --show-toplevel)/scripts/aces/accommon.py"
