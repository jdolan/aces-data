#!/bin/bash
# Rebuilds the Bristol Scout's finishes and skins in this checkout, from the shipped OBJs and the sources.
#   rebuild.sh
# The parts that are not fabric take materials of their own (finishes.py), then the skins' relief and clean skins
# are made (acsurfaces.py), their texels classed and the liveries worn (acdetail.py). convert.sh makes the OBJs.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd); A=$(cd "$HERE/.." && cd .. && pwd); ROOT=$(cd "$A/../.." && pwd)
PY=${ACES_PYTHON:-/Users/jdolan/Coding/quetoo/src/tools/.venv/bin/python3}
# the heavy steps wait for a turn, where many aircraft are built at once
HEAVY=$HOME/Coding/aces-sources/tools/pictures/heavy.sh; [ -x "$HEAVY" ] || HEAVY=
cd "$ROOT"
# first, so that the skins are made for the faces that still wear them
$PY -I -B "$HERE/finishes.py"
$PY -I -B "$HERE/panels.py"
$HEAVY $PY -I -B "$A/acsurfaces.py" build "$A/surfaces/bristol-scout.py"
$PY -I -B "$A/acdetail.py" classes "$A/detail/bristol-scout.py"
$HEAVY $PY -I -B "$A/acdetail.py" build "$A/detail/bristol-scout.py"
$PY -I -B "$A/acsurfaces.py" mats "$A/surfaces/bristol-scout.py"
# a rebuild raises the roughness of the dials' and the glasses' materials from what Jay saved: as they were
git checkout -- $(git diff --name-only -- 'target/aces/models/aircraft/bristol-scout/*glass*.mat' \
    target/aces/models/aircraft/bristol-scout/{alt,asi,tach,compass,compassdisc,instruments}.mat) 2>/dev/null || true
echo done
