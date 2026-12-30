#!/bin/bash
# The Fokker D.VIII, from its download, at full detail, as it ships: convert.sh [OUT]. OUT defaults to
# this checkout's target/aces/models/aircraft/fokker-d8, which it writes into: the steps after the
# conversion (the wheels, the wings and tail, the normal and specular maps, the wear and the liveries)
# work on the data's own directory, and the clean skins go to src/aces/aircraft/fokker-d8. The cockpit
# is taken from the shipped Fokker Dr.I. See convert.py, and target/aces/docs/models-fokker-d8.txt.
#
# Needs a Python with numpy, scipy and pillow (ACES_PYTHON). The download is
# $ACES_SOURCES/fokker-d8/fokker-d8.zip.
set -euo pipefail
S=${ACES_SOURCES:-$HOME/Coding/aces-sources}
HERE=$(cd "$(dirname "$0")/.." && pwd)                # scripts/aces/aircraft
Q=$(cd "$HERE/../../.." && pwd)                       # this aces-data checkout
PYTHON=${ACES_PYTHON:-python3}
NAME=fokker-d8
OUT=${1:-$Q/target/aces/models/aircraft/$NAME}
WORK=${ACES_OUT:-$Q/build/aircraft}/$NAME.work
SURFACES=$Q/scripts/aces/surfaces/$NAME.py
DETAIL=$Q/scripts/aces/detail/$NAME.py

mkdir -p "$WORK"
"$PYTHON" -I "$HERE/$NAME/convert.py" "$S/fokker-d8/fokker-d8.zip" "$OUT" --src "$Q/src/aces/aircraft/$NAME"
if [ "$OUT" != "$Q/target/aces/models/aircraft/$NAME" ]; then
    echo "converted into $OUT; the steps after it work on the data's own directory, so they are not run"
    exit 0
fi
"$PYTHON" -I "$Q/tools/aircraftfu/convert/acwheels.py" "$WORK/acwheels" $NAME
"$PYTHON" -I "$Q/scripts/aces/acround.py" $NAME
"$PYTHON" -I "$Q/scripts/aces/acbreak.py" "$WORK/acbreak" $NAME
# its finish: the parts off the skin, the maps, the wear and the liveries
ACES_PYTHON="$PYTHON" "$HERE/$NAME/rebuild.sh"
