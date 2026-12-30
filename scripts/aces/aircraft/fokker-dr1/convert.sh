#!/bin/bash
# The Fokker Dr.I, without decimation: convert.sh [OUT] (default build/aircraft/fokker-dr1).
set -euo pipefail
S=${ACES_SOURCES:-$HOME/Coding/aces-sources}   # FlightGear originals
HERE=$(cd "$(dirname "$0")/.." && pwd)                # scripts/aces/aircraft
Q=$(cd "$HERE/../../.." && pwd)                       # this aces-data checkout
PYTHON=${ACES_PYTHON:-python3}                        # needs pillow and numpy
M=$S/fg-src/dr1/Models
OUT=${1:-${ACES_OUT:-$Q/build/aircraft}/fokker-dr1}
"$PYTHON" -I "$Q/tools/aircraftfu/convert/ac2obj.py" "$M/dr1.ac" "$OUT" dr1 \
    --add "$M/propulsion.ac@0,0,0" \
    --add "$M/MG-ver6.ac@0.535,-0.15,0.149" --add "$M/MG-ver6.ac@0.535,0.15,0.149" \
    --add "$M/Cockpit/cockpit.ac@0,0,0" \
    --propeller '^propulsion/propeller$' --hub=-0.88,0,-0.40 \
    --drop '^propulsion/(engine|propeller_disk|engine_disk)$' \
    --drop '^MG-ver6[^/]*/machinegun/metal/(rivets|mechanism|cover-spring|cylinder#[3567]|object#[23]|box)$' \
    --drop '^cockpit/(?!(object#[234]|seat)$)' \
    --one-sided '^MG-ver6'
