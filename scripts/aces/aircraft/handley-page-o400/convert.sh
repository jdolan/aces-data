#!/bin/bash
# Converts FlightGear's Handley Page O/400 to aces' OBJ: convert.sh [OUT [both|left|right]]
# ac2obj.py writes one propeller.obj, so it runs three times with the same options: with both
# propellers as --propeller for the airframe, which then has neither, and with each alone for its
# propeller.obj. Every part counts toward the bounds, so the airframe's centre is the same each time.
set -euo pipefail
S=${ACES_SOURCES:-$HOME/Coding/aces-sources}   # FlightGear originals and their prepared copies
HERE=$(cd "$(dirname "$0")/.." && pwd)                # scripts/aces/aircraft
Q=$(cd "$HERE/../../.." && pwd)                       # this aces-data checkout
PYTHON=${ACES_PYTHON:-python3}                        # needs pillow and numpy
M=$S/hp-o400/dl/x/Handley-Page-O-400/Models
OUT_DEFAULT="${ACES_OUT:-$Q/build/aircraft}/handley-page-o400"
OUT=${1:-$OUT_DEFAULT}
case "${2:-both}" in
    both) PROP='^hpO400/(helice|bol)[GD]$'; HUB=-6.9511,0,-0.252028 ;;
    left) PROP='^hpO400/(heliceG|bolG)$'; HUB=-6.9511,-2.37966,-0.252028 ;;
    right) PROP='^hpO400/(heliceD|bolD)$'; HUB=-6.9511,2.37966,-0.252028 ;;
    *) echo "usage: convert.sh [OUT [both|left|right]]" >&2; exit 1 ;;
esac
cd "$S"
"$PYTHON" -I "$Q/tools/aircraftfu/convert/ac2obj.py" "$M/hpO400.ac" "$OUT" hp-o400 \
    --add "$M/Interior/interior.ac@0,0,0" \
    --add "$M/Interior/Panel/panel.ac@-8.34718,0,-0.32498" \
    --add "$M/Interior/Panel/Instruments/asi/asi.ac@-8.32718,0.2,-0.23498" \
    --add "$M/Interior/Panel/Instruments/alt/alt.ac@-8.34618,-0.21,-0.24498" \
    --add "$M/Interior/Panel/Instruments/turn/turn.ac@-8.34818,0,-0.31498" \
    --add "$M/Interior/Panel/Instruments/Pedals/pedals.ac@-8.45887,0.2292,-1.0425" \
    --add "$M/Interior/Panel/Instruments/Yoke/yoke.ac@-8.13768,0.24457,-1.08949" \
    --propeller "$PROP" --hub=$HUB \
    --drop '^hpO400/(propdisc|propblur)[GD]$' --drop '/HDR[^/]*$' \
 \
 \
 \
 \
 \
 \
 \
 \
 \

