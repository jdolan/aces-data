#!/bin/bash
# The Camel at full detail, with the detail the decimation era dropped restored. $1 = out dir (default build/aircraft/sopwith-camel),
# $2 = --propeller regex (default: the whole complete_engine, which FlightGear spins).
set -euo pipefail
S=${ACES_SOURCES:-$HOME/Coding/aces-sources}   # FlightGear originals and their prepared copies
HERE=$(cd "$(dirname "$0")/.." && pwd)                # scripts/aces/aircraft
Q=$(cd "$HERE/../../.." && pwd)                       # this aces-data checkout
PYTHON=${ACES_PYTHON:-python3}                        # needs pillow and numpy
M=$S/camel-dl/x/sopwithCamel/Models
OUT_DEFAULT="${ACES_OUT:-$Q/build/aircraft}/sopwith-camel"
OUT=${1:-$OUT_DEFAULT}
PROP=${2:-'^clerget/complete_engine(/|$)'}
cd "$S"
"$PYTHON" -I "$Q/tools/aircraftfu/convert/ac2obj.py" "$M/camel.ac" "$OUT" camel \
    --add "$M/clerget.ac@-0.70,0,-0.05" \
    --add "$M/stick.ac@0.09,0,-0.44" --add "$M/fuel_controls.ac@0.1374,0,-0.2069" \
    --add "$M/fakepanel.ac@-0.0775,0,0.04" \
    --add "$M/tacho.ac@-0.0782,-0.1386,0.3611" --add "$M/asi.ac@-0.0782,0.1386,0.3611" \
    --add "$M/type259compass.ac@-0.0782,0,0.425" --add "$M/elliot_clinometer.ac@-0.0782,0,0.3325" \
    --add "$M/markVAaltimeter.ac@-0.0782,0,0.2648" --add "$M/MkV30hrWatch.ac@-0.0782,0.1168,0.2437" \
    --add "$M/pulsometer.ac@-0.0782,-0.2462,0.2440" --add "$M/fuel_pressure.ac@-0.0782,0.2331,0.2868" \
    --add "$M/mag_switch.ac@-0.0782,-0.1797,0.2423" --add "$M/mag_switch.ac@-0.0782,-0.1066,0.2423" \
    --add "$M/vickersMG-ver6.ac@-0.2896,-0.1426,0.5130" --add "$M/vickersMG-ver6.ac@-0.2896,0.1426,0.5130" \
    --propeller "$PROP" --hub=-1.085,0,-0.05 \
    --drop '^camel/(nose-textured|pilot|pennants-flight-commander|chocks|fuselage|perspex-panel)$' \
    --drop '/HDR[^/]*$' --drop '^camel/strut-cross-bracing/box$' \
    --drop '^clerget/(Propeller-Disk|construction)$' \
    --drop '^vickersMG-ver6[^/]*/(cooling-jacket-low|construction)$'
