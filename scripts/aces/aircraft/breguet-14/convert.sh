#!/bin/bash
# Converts FlightGear's Breguet 14 to aces' OBJ, into $1 (default: build/aircraft/breguet-14 in this checkout).
set -euo pipefail
S=${ACES_SOURCES:-$HOME/Coding/aces-sources}   # FlightGear originals and their prepared copies
HERE=$(cd "$(dirname "$0")/.." && pwd)                # scripts/aces/aircraft
Q=$(cd "$HERE/../../.." && pwd)                       # this aces-data checkout
PYTHON=${ACES_PYTHON:-python3}                        # needs pillow and numpy
B=$S/breguet14
M=$S/dl-Breguet-14/x/Breguet-14/Models
I=$B/src/instruments
OUT_DEFAULT="${ACES_OUT:-$Q/build/aircraft}/breguet-14"
OUT=${1:-$OUT_DEFAULT}
cd "$B"
# The panel is at -1.8417 0 0.67996; each instrument at the panel plus its own offset.
"$PYTHON" -I "$Q/tools/aircraftfu/convert/ac2obj.py" "$M/breguet14.ac" "$OUT" breguet14 \
    --add "$M/Interior/interior.ac@0,0,0" \
    --add "$M/Interior/Panel/panel.ac@-1.8417,0,0.67996" \
    --add "$I/alt/alt.ac@-1.8417,-0.122,0.68196" --add "$I/compass/compass.ac@-1.8367,0.122,0.68196" \
    --add "$I/controleur/controleur.ac@-1.8377,0,0.69996" --add "$I/fuel/fuel.ac@-1.8417,-0.24,0.56996" \
    --add "$I/oilpress/oilpress.ac@-1.8417,-0.08,0.56996" --add "$I/oiltemp/oiltemp.ac@-1.8417,0,0.56996" \
    --add "$I/press/press.ac@-1.8417,0.08,0.56996" --add "$I/tach/tach.ac@-1.8407,-0.16,0.56996" \
    --add "$I/temp/temp.ac@-1.8417,0.16,0.56996" \
    --add "$M/Interior/Seat/seat.ac@-1.050,0,0.300" --add "$M/Interior/Seat/seat.ac@0.080,0,0.300" \
    --add "$M/Interior/Panel/Instruments/pedals-yoke/pedals-yoke.ac@-1.54966,0,-0.03681" \
    --propeller '^breguet14/(helice|bol)$' --hub=-4.28632,0,0.127 \
    --drop '^breguet14/(propblur|propdisc|cachesfenetres)$' \
    --drop '^interior/(intparbrise\.001|intcachefentres)$' \
    --drop '/HDR[^/]*$' \
 \
 \
 \
 \
 \
 \
 \
 \
 \

