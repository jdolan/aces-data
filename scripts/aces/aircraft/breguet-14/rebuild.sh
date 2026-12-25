#!/bin/bash
# Rebuilds the Breguet 14's materials and maps from its scripts, in order, on the OBJs as convert.sh leaves them (or
# as they are: every step run again changes nothing). Run it from the aces-data checkout, through heavy.sh.
set -euo pipefail
PY=${ACES_PYTHON:-/Users/jdolan/Coding/quetoo/src/tools/.venv/bin/python3}
export ACES_SOURCES=${ACES_SOURCES:-$HOME/Coding/aces-sources}
A=scripts/aces/aircraft/breguet-14
"$PY" -I -B $A/skin.py
"$PY" -I -B $A/parts.py
"$PY" -I -B $A/fittings.py
"$PY" -I -B scripts/aces/acsurfaces.py build scripts/aces/surfaces/breguet-14.py
"$PY" -I -B scripts/aces/acdetail.py classes scripts/aces/detail/breguet-14.py
"$PY" -I -B scripts/aces/acdetail.py build scripts/aces/detail/breguet-14.py
"$PY" -I -B scripts/aces/acocclusion.py breguet-14 > /dev/null
"$PY" -I -B scripts/aces/acmaps.py --list
# the build writes the cockpit's maps again, a little differently each time: they have not changed, so take them back
F=target/aces/models/aircraft/breguet-14
git checkout HEAD -- $F/interior.jpg $F/interior_norm.jpg $F/interior_spec.png src/aces/aircraft/breguet-14/interior_norm.jpg \
  src/aces/aircraft/breguet-14/interior_class.png
