#!/bin/bash
# The Bristol Scout's propeller hub: hub.sh MODEL.ac OUT WORK HUB, run by convert.sh after its
# conversion. Converts the blades alone, about convert.sh's hub (HUB, as ac2obj.py's --hub), into
# WORK/blades, and splits OUT/propeller.obj, the blades with the Le Rhone, its hub and its spinner,
# into the blades and propeller-hub.obj, the rest, which the client game draws solid while the blades
# blur (hubsplit.py). It is a script of its own so that convert.sh holds one ac2obj.py command, which
# pilots.py adds the pilot to.
set -euo pipefail
S=${ACES_SOURCES:-$HOME/Coding/aces-sources}
HERE=$(cd "$(dirname "$0")/.." && pwd)                # scripts/aces/aircraft
Q=$(cd "$HERE/../../.." && pwd)                       # this aces-data checkout
PYTHON=${ACES_PYTHON:-python3}
AC=$1; OUT=$2; WORK=$3; HUB=$4
rm -rf "$WORK/blades"
cd "$S"
"$PYTHON" -I "$Q/tools/aircraftfu/convert/ac2obj.py" "$AC" "$WORK/blades" bristol-scout --propeller '^bristol-scout/propeller$' \
    --drop '^bristol-scout/propdisk$' --hub="$HUB" > "$WORK/blades.log"
"$PYTHON" -I "$HERE/../../../tools/aircraftfu/convert/hubsplit.py" "$OUT/propeller.obj" "$WORK/blades/propeller.obj" "$OUT/propeller.obj" \
    "$OUT/propeller-hub.obj"
