#!/bin/bash
# Rebuilds the Breguet 14's materials and maps from its scripts, in order, on the OBJs as convert.sh leaves them (or
# as they are: every step run again changes nothing). Run it from the aces-data checkout, through heavy.sh.
set -euo pipefail
cd "$(dirname "$0")/../../../.."        # the repository's root, wherever this is started from
PY=${ACES_PYTHON:-/Users/jdolan/Coding/quetoo/src/tools/.venv/bin/python3}
export ACES_SOURCES=${ACES_SOURCES:-$HOME/Coding/aces-sources}
A=scripts/aces/aircraft/breguet-14
"$PY" -I -B $A/skin.py
"$PY" -I -B $A/parts.py
"$PY" -I -B $A/fittings.py
"$PY" -I -B scripts/aces/acsurfaces.py build scripts/aces/surfaces/breguet-14.py
"$PY" -I -B scripts/aces/acdetail.py classes scripts/aces/detail/breguet-14.py
"$PY" -I -B scripts/aces/acdetail.py build scripts/aces/detail/breguet-14.py
"$PY" -I -B tools/aircraftfu/convert/acocclusion.py breguet-14 > /dev/null
"$PY" -I -B scripts/aces/acmaps.py --list
# last, what each part hides of itself goes (NOTES.md): 73,867 triangles to 72,062
"$PY" -I -B tools/aircraftfu/convert/acthin.py breguet-14
# the skin's relief and each paint's shine, from where each texel lies on the aircraft (relief.py's head)
"$PY" -I -B $A/relief.py
# the materials that it shares with others, in place of its own copies
python3 -I -B "$(git rev-parse --show-toplevel)/scripts/aces/accommon.py"
