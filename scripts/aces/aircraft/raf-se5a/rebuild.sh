#!/bin/bash
# Rebuilds the S.E.5a's finishes and maps from its scripts, in order, on the converted OBJs. Run it from the aces-data
# checkout, through heavy.sh. Run again it changes nothing.
set -euo pipefail
PY="/Users/jdolan/Coding/quetoo/src/tools/.venv/bin/python3 -I -B"
export ACES_SOURCES=${ACES_SOURCES:-$HOME/Coding/aces-sources}
A=scripts/aces/aircraft/raf-se5a
F=target/aces/models/aircraft/raf-se5a
$PY $A/finishes.py
$PY $A/engine_bay.py
$PY $A/cockpit.py
$PY $A/parts.py
$PY scripts/aces/acsurfaces.py build scripts/aces/surfaces/raf-se5a.py
$PY scripts/aces/acdetail.py classes scripts/aces/detail/raf-se5a.py
$PY scripts/aces/acdetail.py build scripts/aces/detail/raf-se5a.py
# the paint carried past the faces' edges: the decking's spine lies along the edge of its chart, and the sheet's
# mustard beyond it drew on it as teeth
$PY scripts/aces/acbleed.py raf-se5a texture
$PY $A/spine.py
# the builds overwrite what these painted
$PY $A/engine_bay.py
$PY $A/cockpit.py
$PY $A/parts.py
$PY scripts/aces/acsurfaces.py mats scripts/aces/surfaces/raf-se5a.py
# this repository's own Lewis in place of the model's, and the occlusion of what ships, last
$PY scripts/aces/aclewis.py raf-se5a
$PY tools/aircraftfu/convert/acocclusion.py raf-se5a
# the decking, the cut-out's edge and the front legs' tops, laid out afresh
$PY $A/charts.py
# the skin's normal and specular maps, drawn from where each texel lies on the aircraft, and its materials
$PY $A/relief.py
# last, what each part hides of itself goes (NOTES.md): 47,316 triangles to 34,920
$PY tools/aircraftfu/convert/acthin.py raf-se5a
# the materials that it shares with others, in place of its own copies
python3 -I -B "$(git rev-parse --show-toplevel)/scripts/aces/accommon.py"
