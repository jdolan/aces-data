#!/bin/bash
# Builds the Zeppelin L 30 whole: its model and skins, the maps of what has none, and its baked occlusion.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd); S=$HERE/../..
PY="/Users/jdolan/Coding/quetoo/src/tools/.venv/bin/python3 -I -B"
$PY "$HERE/convert.py"
$PY "$S/acmaps.py"
$PY "$S/../../tools/aircraftfu/convert/acocclusion.py" zeppelin-l30
