#!/bin/bash
# Converts FlightGear's Caudron G.3 at full detail, with its high-detail Le Rhone: convert.sh [MODE [OUT]]
#   MODE combined: the propeller is all that HeliceComplete spins (helice, bol and the engine);
#   MODE blades:   the propeller is the blades alone (helice), for the blade/hub split.
# The engine's nine cylinder blocks (Engine/blocpiston.ac, which engine.xml places by rolling it 0, 40
# ... 320 degrees about x) are rolled copies in OUT.prep/bloc, added at the engine's offset; the far
# twin, rhone/moteurlow, is left out.
set -euo pipefail
S=${ACES_SOURCES:-$HOME/Coding/aces-sources}   # FlightGear originals and their prepared copies
HERE=$(cd "$(dirname "$0")/.." && pwd)                # scripts/aces/aircraft
Q=$(cd "$HERE/../../.." && pwd)                       # this aces-data checkout
PYTHON=${ACES_PYTHON:-python3}                        # needs pillow and numpy
C=$S/caudron-g3
OUT_DEFAULT="${ACES_OUT:-$Q/build/aircraft}/caudron-g3"
OUT=${2:-$OUT_DEFAULT}
M=$C/dl/x/Caudron-G3/Models
W="$OUT.prep/Models"
B="$OUT.prep/bloc"
case "${1:-combined}" in
    combined) PROP='^(g3/(helice|bol)|rhone/bloc|bloc[1-9](/.*)?)$' ;;
    blades) PROP='^g3/helice$' ;;
    *) echo "usage: convert.sh combined|blades OUT" >&2; exit 1 ;;
esac
E=-3.02391,0,0.23041
mkdir -p "$B"
for k in 1 2 3 4 5 6 7 8 9; do
    "$PYTHON" -I "$HERE/../../../tools/aircraftfu/convert/acturn.py" "$M/Engine/blocpiston.ac" "$B/bloc$k.ac" --roll $(((k - 1) * 40)) > /dev/null
done
"$PYTHON" -I "$HERE/caudron-g3/prep.py" "$M" "$W"
"$PYTHON" -I "$Q/tools/aircraftfu/convert/ac2obj.py" "$W/g3.ac" "$OUT" caudron-g3 \
    --add "$M/Interior/interior.ac@0,0,0" \
    --add "$M/Interior/Panel/panel.ac@-2.04772,0,0.52889" \
    --add "$W/Interior/Panel/Instruments/alt/alt.ac@-1.93965,-0.31127,0.50889" \
    --add "$W/Interior/Panel/Instruments/asi/asi.ac@-1.93965,0.31127,0.50889" \
    --add "$W/Interior/Panel/Instruments/tach/tach.ac@-1.82572,0.368,0.38889" \
    --add "$M/Interior/Seat/seat.ac@-0.839,0,0.119" --add "$M/Interior/Seat/seat.ac@-1.639,0,0.119" \
    --add "$M/Engine/rhone.ac@$E" \
    --add "$B/bloc1.ac@$E" --add "$B/bloc2.ac@$E" --add "$B/bloc3.ac@$E" \
    --add "$B/bloc4.ac@$E" --add "$B/bloc5.ac@$E" --add "$B/bloc6.ac@$E" \
    --add "$B/bloc7.ac@$E" --add "$B/bloc8.ac@$E" --add "$B/bloc9.ac@$E" \
    --propeller "$PROP" --hub=-3.281,0,0.231 \
    --drop '^g3/(propblur|propdisc|freins|aileH|aileB)$' --drop '^rhone/moteurlow$' --drop '/HDR[^/]*$' --drop '^interior/intvitres$'
