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
# the builds overwrite what these painted
$PY $A/engine_bay.py
$PY $A/cockpit.py
$PY $A/parts.py
$PY scripts/aces/acsurfaces.py mats scripts/aces/surfaces/raf-se5a.py
