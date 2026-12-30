#!/bin/bash
# Converts FlightGear's Airco DH.2 to aces' OBJ at full detail: [OUT [PROPELLER-REGEX]]; OUT defaults to build/aircraft/airco-dh2.
# Combined (everything FlightGear spins with the propeller):
#   '^(dh2/helice|gnome/(bol|moteur)|blocpiston(#[0-9])?/blocpiston)$'
# Blades only: '^dh2/helice$'  (the default is the combined)
set -euo pipefail
S=${ACES_SOURCES:-$HOME/Coding/aces-sources}   # FlightGear originals and their prepared copies
HERE=$(cd "$(dirname "$0")/.." && pwd)                # scripts/aces/aircraft
Q=$(cd "$HERE/../../.." && pwd)                       # this aces-data checkout
PYTHON=${ACES_PYTHON:-python3}                        # needs pillow and numpy
M=$S/dh2/dl/x/Airco-DH2/Models
OUT_DEFAULT="${ACES_OUT:-$Q/build/aircraft}/airco-dh2"
OUT=${1:-$OUT_DEFAULT}
PROP=${2:-'^(dh2/helice|gnome/(bol|moteur)|blocpiston(#[0-9])?/blocpiston)$'}
P="$OUT.prep"
PY="$PYTHON -I"

# panel.xml turns the rev counter by -90 degrees of heading, which --add cannot do: a turned copy.
mkdir -p "$P/rpm"
$PY "$HERE/../../../tools/aircraftfu/convert/acturn.py" "$M/Interior/Panel/Instruments/rpm/rpm.ac" "$P/rpm/rpm.ac" --heading -90 > /dev/null
# engine.xml rolls its nine cylinder blocks, Engine/blocpiston.ac, 40 degrees apart about x.
BLOCS=()
for k in 1 2 3 4 5 6 7 8 9; do
    mkdir -p "$P/bloc$k"
    $PY "$HERE/../../../tools/aircraftfu/convert/acturn.py" "$M/Engine/blocpiston.ac" "$P/bloc$k/blocpiston.ac" --roll $(( (k - 1) * 40 )) > /dev/null
    BLOCS+=(--add "$P/bloc$k/blocpiston.ac@-1.000,0,0.232")
done

# Sub-models as dh2.xml, interior.xml, all-panels.xml, panel.xml, all-seats.xml and all-engines.xml
# place them: the panel at -3.4 0 0.308, its instruments at their offsets added to it; the engine at
# -1.000 0 0.232, its high-detail crankcase (moteur) and blocks, with its low-detail twin (lowpoly) out.
$PY "$Q/tools/aircraftfu/convert/ac2obj.py" "$M/dh2.ac" "$OUT" dh2 \
    --add "$M/Engine/gnome.ac@-1.000,0,0.232" "${BLOCS[@]}" \
    --add "$M/Interior/interior.ac@0,0,0" \
    --add "$M/Interior/Panel/panel.ac@-3.4,0,0.308" \
    --add "$M/Interior/Panel/Instruments/alt/alt.ac@-3.196,-0.100,0.238" \
    --add "$M/Interior/Panel/Instruments/asi/asi.ac@-3.199,-0.174,0.335" \
    --add "$P/rpm/rpm.ac@-3.127,0.263,0.298" \
    --add "$M/Interior/Seat/seat.ac@-2.492,0,0.002" \
    --propeller "$PROP" --hub=-0.763,0,0.232 \
    --drop '^dh2/(propdisc|propblur|freins)$' --drop '^gnome/lowpoly$' \
    --drop '/HDR[^/]*$'
