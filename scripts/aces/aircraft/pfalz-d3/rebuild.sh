#!/bin/bash
# Rebuilds the Pfalz D.III from the source model, as every hand-over of polish-pfalz was built.
# Run from the repository's root:  scripts/aces/aircraft/pfalz-d3/rebuild.sh
# It starts from the files of the commit before the first polish (6b726550^), because main holds the polished files,
# and finishes.py does not classify again a part that it has already moved: a changed rule shows only from the source.
# The second pass of each script must say "the parts have their materials" and "the skins wear their own".
# Saved at the close from the session's scratch copy with only the first lines changed; not run again in this form.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
PY="${PY:-$HOME/Coding/quetoo/src/tools/.venv/bin/python3 -I -B}"
export ACES_DATA=$PWD/target/aces
D=scripts/aces/aircraft/pfalz-d3; F=target/aces/models/aircraft/pfalz-d3; BASE=6b726550^
git checkout $BASE -- $F/*.obj $F/propeller.png $F/propeller.mat $F/panel.jpg
rm -f $F/radiator* $F/relief.json $F/hull_norm.png $F/*.skin $F/*-berthold* $F/{hull,wings,wings-silver,cowl,iron,exhaust,jacket}{.jpg,.mat,_norm.jpg,_spec.png}
$PY $D/finishes.py | tail -1 | cut -c1-40
$PY $D/skin.py | tail -1 | cut -c1-40
$PY $D/finishes.py | tail -1
$PY $D/skin.py | tail -1
$PY scripts/aces/acrelief.py pfalz-d3
$PY scripts/aces/acsaved.py pfalz-d3    # the finishes Jay saved
# the shell, the wings and the tail as built things: their maps, made for roughness 1, in place of the saved finishes
# of hull and wings (relief.py, and NOTES.md, 1 January)
$PY $D/relief.py
# then the ailerons' rounds and the bake (see NOTES.md, 28 December), and last the thinning of every part, which
# takes what nobody sees: 353,265 triangles to 211,414, about 26 minutes of the GPU
$PY scripts/aces/achinge.py pfalz-d3 aileron-left aileron-right
$PY tools/aircraftfu/convert/acocclusion.py pfalz-d3
# the elevator only of what it hides itself: --join, which every other part has, lit a long triangle of it 7 degrees off
$PY tools/aircraftfu/convert/acthin.py pfalz-d3 elevator.obj
$PY tools/aircraftfu/convert/acthin.py pfalz-d3 --join
# the two radiators in the top wing, out of `exhaust` into a material of their own (radiator.py; NOTES.md, 1 January)
$PY $D/radiator.py
git add -A scripts target
git status --short
# the materials that it shares with others, in place of its own copies
python3 -I -B "$(git rev-parse --show-toplevel)/scripts/aces/accommon.py"
