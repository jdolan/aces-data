#!/bin/bash
# Rebuilds the Airco D.H.2's materials from the shipped OBJs: the clean skin at 4096 (skin.py), its relief and shine
# (acsurfaces.py), its wear (acdetail.py), the parts that are not fabric (finishes.py), the wall that carries
# the instruments (board.py) and the skin's relief and shine as a built thing (relief.py). Run again, it changes nothing.
set -euo pipefail
A=$(cd "$(dirname "$0")/../.." && pwd)                  # scripts/aces
PY="${ACES_PYTHON:-/Users/jdolan/Coding/quetoo/src/tools/.venv/bin/python3} -I -B"
HEAVY=${ACES_HEAVY-$A/tools/heavy.sh}
$PY "$A/aircraft/airco-dh2/finishes.py"
$PY "$A/aircraft/airco-dh2/skin.py"
$PY "$A/aircraft/airco-dh2/cockpit.py"
$HEAVY $PY "$A/acsurfaces.py" build "$A/surfaces/airco-dh2.py"
$PY "$A/acdetail.py" classes "$A/detail/airco-dh2.py"
$HEAVY $PY "$A/acdetail.py" build "$A/detail/airco-dh2.py"
$PY "$A/aircraft/airco-dh2/finishes.py"
$PY "$A/aircraft/airco-dh2/board.py"
# this repository's own Lewis in place of the model's, and the occlusion of what ships, last
$PY "$A/aclewis.py" airco-dh2
$PY "$A/../../tools/aircraftfu/convert/acocclusion.py" airco-dh2
# last, what each part hides of itself goes (NOTES.md): 111,731 triangles to 110,384
$PY "$A/../../tools/aircraftfu/convert/acthin.py" airco-dh2
# the materials that it shares with others, in place of its own copies
python3 -I -B "$(git rev-parse --show-toplevel)/scripts/aces/accommon.py"
# last of all, the skin as a built thing: its ribs, tapes and spars, the nacelle's metal and its laced linen (relief.py)
$PY "$A/aircraft/airco-dh2/relief.py"
