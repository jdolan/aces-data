#!/bin/bash
# Converts FlightGear's Ansaldo SVA.5 to aces' OBJ, into $1 (default: build/aircraft/ansaldo-sva5 in this checkout).
set -euo pipefail
S=${ACES_SOURCES:-$HOME/Coding/aces-sources}   # FlightGear originals and their prepared copies
HERE=$(cd "$(dirname "$0")/.." && pwd)                # scripts/aces/aircraft
Q=$(cd "$HERE/../../.." && pwd)                       # this aces-data checkout
PYTHON=${ACES_PYTHON:-python3}                        # needs pillow and numpy
M=$S/sva5/dl/x/Ansaldo-SVA5/Models
I=$M/Interior
OUT_DEFAULT="${ACES_OUT:-$Q/build/aircraft}/ansaldo-sva5"
OUT=${1:-$OUT_DEFAULT}
cd "$S"
"$PYTHON" -I "$Q/tools/aircraftfu/convert/ac2obj.py" "$M/sva5.ac" "$OUT" sva5 \
    --add "$I/interior.ac@0,0,0" \
    --add "$I/Panel/panel.ac@-1.2589,0,0.80517" \
    --add "$I/Panel/Instruments/alt/alt.ac@-1.2589,0,0.87517" \
    --add "$I/Panel/Instruments/oilpress/oilpress.ac@-1.2609,0.065,0.78017" \
    --add "$I/Panel/Instruments/rpm/tach.ac@-1.2609,-0.065,0.78017" \
    --add "$I/Seat/seat.ac@-0.63,0,0.34" \
    --add "$I/Panel/Instruments/yoke/yoke.ac@-0.99,0,0.06" \
    --propeller '^sva5/(helice|bol)$' --hub=-3.95206,0,0.32441 \
    --drop '^sva5/(propblur|propdisc)$' --drop '/HDR[^/]*$' \
 \
 \
 \
 \
 \
 \
 \
 \
 \

