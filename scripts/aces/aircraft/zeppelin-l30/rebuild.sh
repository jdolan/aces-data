#!/bin/bash
# Builds the Zeppelin L 30 whole: its model and skins, the maps of what has none, its baked occlusion, and its relief.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd); S=$HERE/../..
PY="/Users/jdolan/Coding/quetoo/src/tools/.venv/bin/python3 -I -B"
$PY "$HERE/convert.py"
$PY "$S/acmaps.py"
$PY "$S/../../tools/aircraftfu/convert/acocclusion.py" zeppelin-l30
# the relief and the gloss of the cloth, the fins and the cars, in place of the maps that convert.py writes
$PY "$HERE/relief.py"
# the materials that it shares with others, in place of its own copies
python3 -I -B "$(git rev-parse --show-toplevel)/scripts/aces/accommon.py"
