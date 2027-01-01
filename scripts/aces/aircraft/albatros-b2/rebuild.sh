#!/bin/bash
# Rebuilds the Albatros B.II from its scripts, in order (the upscale, once: tools/aircraftfu/convert/upscale.py --size 4096, remacri-4x, into
# $ACES_SOURCES/albatros-b2-up/texture.png). Run it from the aces-data worktree, through heavy.sh.
set -euo pipefail
PY=/Users/jdolan/Coding/quetoo/src/tools/.venv/bin/python3
export ACES_SOURCES=${ACES_SOURCES:-$HOME/Coding/aces-sources}
A=scripts/aces/aircraft/albatros-b2
F=target/aces/models/aircraft/albatros-b2
$PY -I -B $A/finishes.py
$PY -I -B $A/shared.py
$PY -I -B $A/trailing.py
$PY -I -B $A/leading.py
$PY -I -B $A/taut.py
$PY -I -B $A/smooth.py
$PY -I -B $A/smooth.py mat
$PY -I -B $A/nose.py
$PY -I -B $A/propeller.py
$PY -I -B $A/crosses.py $ACES_SOURCES/albatros-b2-up/texture.png $ACES_SOURCES/albatros-b2-up/texture4k.png
$PY -I -B scripts/aces/acsurfaces.py build scripts/aces/surfaces/albatros-b2.py
$PY -I -B scripts/aces/acdetail.py classes scripts/aces/detail/albatros-b2.py
$PY -I -B scripts/aces/acdetail.py build scripts/aces/detail/albatros-b2.py
$PY -I -B $A/shared.py mat
$PY -I -B $A/smooth.py mat
$PY -I -B $A/nose.py
$PY -I -B $A/propeller.py
# the build resets the instruments' and the glass's .mat and the interior's maps: take them back
git checkout HEAD -- $F/interior_glass.mat \
  $F/texture_glass.mat $F/interior.jpg $F/interior_norm.jpg $F/interior_spec.png \
  src/aces/aircraft/albatros-b2/interior_class.png src/aces/aircraft/albatros-b2/interior_norm.jpg
$PY -I -B $A/interior.py
$PY -I -B $A/glass.py
# the ambient occlusion of what ships: whatever writes an OBJ again drops it
$PY -I -B tools/aircraftfu/convert/acocclusion.py albatros-b2
# last, what each part hides of itself goes (NOTES.md): 66,667 triangles to 61,610
$PY -I -B tools/aircraftfu/convert/acthin.py albatros-b2
# the relief and the gloss of the fuselage, the wings and the tail, from where each texel lies on the aircraft
$PY -I -B $A/relief.py
# the materials that it shares with others, in place of its own copies
python3 -I -B "$(git rev-parse --show-toplevel)/scripts/aces/accommon.py"
