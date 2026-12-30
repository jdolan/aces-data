#!/bin/bash
# The Albatros B.II with its restored detail: convert.sh [OUT [PROPELLER-REGEX]]
# OUT defaults to build/aircraft/albatros-b2 (or $ACES_OUT/albatros-b2) in this checkout.
# Restored over the committed conversion: the tachometer's screws (visses), the turn indicator's
# ball (at its rest pose), and the compass, from a copy turned 30 degrees in pitch as panel.xml
# places it (written to OUT.prep/compass/compass.ac by acturn.py --pitch 30).
set -euo pipefail
S=${ACES_SOURCES:-$HOME/Coding/aces-sources}   # FlightGear originals and their prepared copies
HERE=$(cd "$(dirname "$0")/.." && pwd)                # scripts/aces/aircraft
Q=$(cd "$HERE/../../.." && pwd)                       # this aces-data checkout
PYTHON=${ACES_PYTHON:-python3}                        # needs pillow and numpy
M=$S/albatros-dl/x/Albatros-BII/Models
I=$M/Interior/Panel/Instruments
OUT_DEFAULT="${ACES_OUT:-$Q/build/aircraft}/albatros-b2"
OUT=${1:-$OUT_DEFAULT}
PROP=${2:-'^albatrosbII/(helice|bol)$'}
P="$OUT.prep"
mkdir -p "$P/compass"
"$PYTHON" -I "$HERE/../../../tools/aircraftfu/convert/acturn.py" "$I/compass/compass.ac" "$P/compass/compass.ac" --pitch 30 > /dev/null
cd "$S"
"$PYTHON" -I "$Q/tools/aircraftfu/convert/ac2obj.py" "$M/albatrosbII.ac" "$OUT" albatros \
    --add "$M/Interior/interior.ac@0,0,0" \
    --add "$M/Interior/Panel/panel.ac@-2.30201,0,0.37970" \
    --add "$I/alt/alt.ac@-2.29301,-0.200,0.39970" --add "$I/asi/asi.ac@-2.27851,0.100,0.40070" \
    --add "$I/rpm/tach.ac@-2.29401,0.230,0.40070" --add "$I/turn/turn.ac@-2.29701,0,0.60970" \
    --add "$I/divers/divers.ac@-2.30201,0.312,0.38370" \
    --add "$I/fuelselector/fuelselector.ac@-2.30201,0.330,0.31970" \
    --add "$I/pump/pump.ac@-2.30201,0.370,0.41970" \
    --add "$M/Interior/Seat/seat.ac@-1.830,0,0.053" --add "$M/Interior/Seat/seat.ac@-0.630,0,0.053" \
    --add "$P/compass/compass.ac@-2.24201,-0.275,0.14970" \
    --propeller "$PROP" --hub=-3.75892,0,0.20461 \
    --drop '^albatrosbII/(propblur|propdisc)$' \
    --drop '/HDR[^/]*$'
