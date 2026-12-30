#!/bin/bash
# The Nieuport 11, without decimation, with the high-detail Le Rhone and the altimeter.
# [OUT [PROPELLER-REGEX]]: OUT defaults to build/aircraft/nieuport-11, the regex to the blades and the
# engine; '^nieuport11/helice$' is the blades alone. The altimeter and the nine cylinder blocks are
# turned copies in OUT.prep, made by acturn.py as panel.xml and engine.xml turn them.
set -euo pipefail
S=${ACES_SOURCES:-$HOME/Coding/aces-sources}   # FlightGear originals and their prepared copies
HERE=$(cd "$(dirname "$0")/.." && pwd)                # scripts/aces/aircraft
Q=$(cd "$HERE/../../.." && pwd)                       # this aces-data checkout
PYTHON=${ACES_PYTHON:-python3}                        # needs pillow and numpy
M=$S/nieuport11/dl/x/Nieuport-11/Models
OUT_DEFAULT="${ACES_OUT:-$Q/build/aircraft}/nieuport-11"
OUT=${1:-$OUT_DEFAULT}
PROP=${2:-'^(nieuport11/helice|rhone9C/(moteur\.001|bol)|bloc[0-8]/bloc)$'}
P="$OUT.prep"
E=-2.659,0,0.087
mkdir -p "$P"
"$PYTHON" -I "$HERE/../../../tools/aircraftfu/convert/acturn.py" "$M/Interior/Panel/Instruments/alt/alt.ac" "$P/alt.ac" --heading -20 > /dev/null
for k in 0 1 2 3 4 5 6 7 8; do
    "$PYTHON" -I "$HERE/../../../tools/aircraftfu/convert/acturn.py" "$M/Engine/blocpiston.ac" "$P/bloc$k.ac" --roll $((k * 40)) > /dev/null
done
cd "$S"
"$PYTHON" -I "$Q/tools/aircraftfu/convert/ac2obj.py" "$M/nieuport11.ac" "$OUT" nieuport11 \
    --add "$M/Interior/interior.ac@0,0,0" \
    --add "$M/Interior/Panel/panel.ac@-1.480,0,0.503" \
    --add "$M/Interior/Panel/Instruments/asi/asi.ac@-1.481,0.180,0.483" \
    --add "$M/Interior/Panel/Instruments/fuel/fuel.ac@-1.480,-0.090,0.513" \
    --add "$M/Interior/Panel/Instruments/turn/turn.ac@-1.480,0,0.503" \
    --add "$P/alt.ac@-1.460,0.240,0.393" \
    --add "$M/Engine/rhone9C.ac@$E" \
    --add "$P/bloc0.ac@$E" --add "$P/bloc1.ac@$E" --add "$P/bloc2.ac@$E" \
    --add "$P/bloc3.ac@$E" --add "$P/bloc4.ac@$E" --add "$P/bloc5.ac@$E" \
    --add "$P/bloc6.ac@$E" --add "$P/bloc7.ac@$E" --add "$P/bloc8.ac@$E" \
    --propeller "$PROP" --hub=-2.845,0,0.087 \
    --drop '^nieuport11/(propblur|propdisc|freins)$' \
    --drop '/HDR[^/]*$' \
    --drop '^rhone9C/moteurlow$'
