#!/bin/bash
# Rebuilds the Fokker Dr.I as it ships from what convert.sh made, in order. Run it from the aces-data checkout,
# through heavy.sh. pad_islands.py, which mends the upscaled skin in aces-sources, runs once and is not part of it.
set -euo pipefail
PY=${ACES_PYTHON:-/Users/jdolan/Coding/quetoo/src/tools/.venv/bin/python3}
A=scripts/aces/aircraft/fokker-dr1
$PY -I -B $A/finishes.py
$PY -I -B $A/board.py
$PY -I -B $A/crosses.py
$PY -I -B scripts/aces/acleather.py scripts/aces/surfaces/fokker-dr1.py
$PY -I -B scripts/aces/acsurfaces.py build scripts/aces/surfaces/fokker-dr1.py
$PY -I -B scripts/aces/acdetail.py classes scripts/aces/detail/fokker-dr1.py
$PY -I -B scripts/aces/acdetail.py build scripts/aces/detail/fokker-dr1.py
# the liveries, painted over the skin that the build made (aclivery.py), then the skin's normal and specular maps, drawn
# from where each texel lies on the aircraft, with the wing crosses' and their materials (relief.py): after every
# painter, as it shades the diffuse maps and stamps them
$PY -I -B $A/relief.py
# Richthofen's red, deepened
$PY -I -B $A/red.py
# the fuselage and rudder crosses, drawn anew (smooth edges, no outline), last of the painters
$PY -I -B $A/fuselage_crosses.py
# the ambient occlusion of what ships: whatever writes an OBJ again drops it
$PY -I -B tools/aircraftfu/convert/acocclusion.py fokker-dr1
# last, what each part hides of itself goes (NOTES.md): 27,576 triangles to 23,889
$PY -I -B tools/aircraftfu/convert/acthin.py fokker-dr1
# the materials that it shares with others, in place of its own copies
python3 -I -B "$(git rev-parse --show-toplevel)/scripts/aces/accommon.py"
