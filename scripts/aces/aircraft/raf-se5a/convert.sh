#!/bin/bash
# Converts FlightGear's RAF S.E.5 to aces' OBJ, into $1 (default: build/aircraft/raf-se5a in this checkout).
set -euo pipefail
S=${ACES_SOURCES:-$HOME/Coding/aces-sources}   # FlightGear originals and their prepared copies
HERE=$(cd "$(dirname "$0")/.." && pwd)                # scripts/aces/aircraft
Q=$(cd "$HERE/../../.." && pwd)                       # this aces-data checkout
PYTHON=${ACES_PYTHON:-python3}                        # needs pillow and numpy
M=$S/se5a/dl/x/RAF-S-E-5/Models
OUT_DEFAULT="${ACES_OUT:-$Q/build/aircraft}/raf-se5a"
OUT=${1:-$OUT_DEFAULT}
cd "$S/se5a"
"$PYTHON" -I "$Q/tools/aircraftfu/convert/ac2obj.py" "$M/se5.ac" "$OUT" se5a \
    --add "$M/Interior/interior.ac@0,0,0" \
    --add "$M/Interior/Panel/panel.ac@-0.412,0,0.558" \
    --add "$M/Interior/Panel/Instruments/ai/ai.ac@-0.522,0,0.588" \
    --add "$M/Interior/Panel/Instruments/tach/tach.ac@-0.520,-0.090,0.568" \
    --add "$M/Interior/Panel/Instruments/asi/asi.ac@-0.522,0.073,0.583" \
    --add "$M/Interior/Panel/Instruments/alt/alt.ac@-0.520,0.120,0.528" \
    --add "$M/Interior/Panel/Instruments/vsi/vsi.ac@-0.520,0.034,0.523" \
    --add "$M/Effects/Weapons/3D/gun.ac@-1.08,0,1.38455" \
    --propeller '^se5/(helice|bol)$' --hub=-3.089,0,0.079 \
    --drop '^se5/(propblur|propdisc)$' --drop '/HDR[^/]*$' \
 \
 \
 \
 \
 \
 \
 \

