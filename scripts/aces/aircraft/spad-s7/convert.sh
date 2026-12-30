#!/bin/bash
# SPAD VII, full detail, with its cockpit: $1 = out dir (default build/aircraft/spad-s7), $2 = --propeller regex (default: the
# propeller and spinner, as FlightGear's HeliceComplete spins them).
set -euo pipefail
S=${ACES_SOURCES:-$HOME/Coding/aces-sources}   # FlightGear originals and their prepared copies
HERE=$(cd "$(dirname "$0")/.." && pwd)                # scripts/aces/aircraft
Q=$(cd "$HERE/../../.." && pwd)                       # this aces-data checkout
PYTHON=${ACES_PYTHON:-python3}                        # needs pillow and numpy
M=$S/fg-src/spad7/Models
I=$M/Interior/Panel/Instruments
OUT_DEFAULT="${ACES_OUT:-$Q/build/aircraft}/spad-s7"
OUT=${1:-$OUT_DEFAULT}
"$PYTHON" -I "$Q/tools/aircraftfu/convert/ac2obj.py" "$M/spadvii.ac" "$OUT" spad7 \
    --add "$M/Interior/interior.ac@0,0,0" \
    --add "$M/Interior/Panel/panel.ac@-1.284,0,0.562" \
    --add "$I/alt/alt.ac@-1.611,0.130,0.562" --add "$I/turn/turn.ac@-1.61524,0,0.53673" \
    --add "$I/fuelselector/fuelselector.ac@-1.620,-0.120,0.532" --add "$I/pump/pump.ac@-1.620,-0.172,0.532" \
    --add "$I/divers/divers.ac@-1.620,-0.060,0.555" \
    --add "$M/Interior/Seat/seat.ac@-1.080,0,0.070" \
    --propeller "${2:-^spadvii/(helice|bol)$}" --hub=-2.941,0,0.127 \
    --drop '^spadvii/(propblur|propdisc)$' --drop '/HDR[^/]*$'
