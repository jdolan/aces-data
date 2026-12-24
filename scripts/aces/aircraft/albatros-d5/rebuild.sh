#!/bin/bash
# Rebuilds the Albatros D.Va's fuselage skin and its liveries, in this checkout, from the sources.
#   rebuild.sh
# The plain plywood is painted and upscaled (runup.sh, which skips what exists), its relief and clean skin made
# (acsurfaces.py), its texels classed and its liveries painted and worn (acdetail.py), and the default's varnish set
# (varnish.py). acsurfaces.py build remakes every skin of the aircraft: this script keeps the fuselage's alone.
set -e
HERE=$(cd "$(dirname "$0")" && pwd); A=$(cd "$HERE/.." && cd .. && pwd); ROOT=$(cd "$A/../.." && pwd)
PY=${ACES_PYTHON:-python3}
ACES_PYTHON=$PY bash "$HERE/runup.sh"
D=target/aces/models/aircraft/albatros-d5; SRC=src/aces/aircraft/albatros-d5
cd "$ROOT"
$PY -I -B "$A/acsurfaces.py" build "$A/surfaces/albatros-d5.py"
git checkout -- $(git status --porcelain -- $D $SRC | awk '$1=="M"{print $2}' | grep -vE 'fuselage|acsurfaces.json|acdetail.json')
$PY -I -B "$A/acdetail.py" classes "$A/detail/albatros-d5.py"
git checkout -- $(git status --porcelain -- $SRC | awk '$1=="M"{print $2}' | grep -v fuselage) 2>/dev/null || true
$PY -I -B "$A/acdetail.py" build "$A/detail/albatros-d5.py" fuselage
$PY -I -B "$HERE/varnish.py" "$ROOT/target/aces"
echo done
