#!/bin/bash
# Converts FlightGear's Gotha G.V at full detail, with the instruments panel.xml turns: convert.sh [OUT]
# (build/aircraft/gotha-g5 by default). Three runs of ac2obj.py with the same objects, so the airframe's
# centre is the same in each: OUT writes both propellers apart (its gotha-g5.obj is the airframe), and
# OUT-left and OUT-right each write one whole propeller (blades and spinner) about its hub.
set -euo pipefail
S=${ACES_SOURCES:-$HOME/Coding/aces-sources}   # FlightGear originals and their prepared copies
HERE=$(cd "$(dirname "$0")/.." && pwd)                # scripts/aces/aircraft
Q=$(cd "$HERE/../../.." && pwd)                       # this aces-data checkout
PYTHON=${ACES_PYTHON:-python3}                        # needs pillow and numpy
OUT=${1:-${ACES_OUT:-$Q/build/aircraft}/gotha-g5}
W="$OUT.prep"
M=$S/gotha-g5/dl/x/Gotha-G-V/Models
I=$M/Interior/Panel/Instruments
P=$W/prep
PY="$PYTHON -I"

# Prepared copies. panel.xml turns the airspeed indicator 90 degrees in heading and the fuel pump 70 in
# pitch, about their own origins, which --add does not: acturn.py bakes the turn in. The fuel pump's and
# the magneto switch's textures, fuel-pump.png and magnetos/selector.png, are byte for byte the
# mag-switch instrument's mag-switch.png; they are pointed at it, so all three share its material, and
# the magneto switch's no longer collides with the selectors' selector.png.
rm -rf "$P"
mkdir -p "$P/asi" "$P/fuel-pump" "$P/magnetos"
$PY "$HERE/../../../tools/aircraftfu/convert/acturn.py" "$I/asi/asi.ac" "$P/asi/asi.ac" --heading 90 > /dev/null
$PY "$HERE/../../../tools/aircraftfu/convert/acturn.py" "$I/fuel-pump/fuel-pump.ac" "$P/fuel-pump/fuel-pump.ac" --pitch 70 > /dev/null
$PY "$HERE/../../../tools/aircraftfu/convert/acturn.py" "$I/magnetos/magnetos.ac" "$P/magnetos/magnetos.ac" > /dev/null
sed -i '' "s|^texture \".*/fuel-pump/fuel-pump.png\"|texture \"$I/mag-switch/mag-switch.png\"|" "$P/fuel-pump/fuel-pump.ac"
sed -i '' "s|^texture \".*/magnetos/selector.png\"|texture \"$I/mag-switch/mag-switch.png\"|" "$P/magnetos/magnetos.ac"
if grep -q "fuel-pump.png\|selector.png" "$P/fuel-pump/fuel-pump.ac" "$P/magnetos/magnetos.ac"; then
    echo "texture not repointed" >&2; exit 1
fi

run() {
    local out=$1 prop=$2 hub=$3
    rm -rf "$out"
    $PY "$Q/tools/aircraftfu/convert/ac2obj.py" "$M/GV.ac" "$out" gotha-g5 \
        --add "$M/Engine/mercedes.ac@-2.90,-2.16,0.31978" --add "$M/Engine/mercedes.ac@-2.90,2.16,0.31978" \
        --add "$M/Interior/interior.ac@0,0,0" \
        --add "$M/Interior/Panel/panel.ac@-4.45341,-0.28450,0.38773" \
        --add "$M/Interior/Seats/seat.ac@-3.83147,-0.20659,0.02923" \
        --add "$I/yoke/yoke.ac@-4.25422,-0.20815,-0.31153" \
        --add "$I/compass/compass.ac@-4.16100,-0.54200,0.25600" \
        --add "$I/selector/selector.ac@-4.46111,-0.01533,0.37193" \
        --add "$I/selector/selector.ac@-4.46111,-0.01533,0.26193" \
        --add "$I/selector/selector.ac@-4.46111,-0.12533,0.26193" \
        --add "$I/selector/selector.ac@-4.46111,-0.37533,0.26193" \
        --add "$I/selector/selector.ac@-4.46111,-0.48533,0.26193" \
        --add "$I/air-temp/airtemp.ac@-4.45941,-0.12450,0.37193" \
        --add "$I/mag-switch/mag-switch.ac@-4.45468,-0.49546,0.35420" \
        --add "$I/rpm/rpm.ac@-4.45491,-0.28450,0.41773" \
        --add "$I/man/man.ac@-4.45141,-0.41350,0.43373" --add "$I/man/man.ac@-4.45141,-0.49950,0.43373" \
        --add "$I/bank/bank.ac@-4.45469,-0.40942,0.35577" \
        --add "$P/asi/asi.ac@-4.31926,-0.53033,0.35267" \
        --add "$P/fuel-pump/fuel-pump.ac@-4.31630,0.01768,0.21153" \
        --add "$P/magnetos/magnetos.ac@-4.45468,-0.25233,0.26193" \
        --add "$M/Effects/Weapons/3D/guns.ac@-5.888,0,0.710" --add "$M/Effects/Weapons/3D/guns.ac@-1.288,0,0.710" \
        --propeller "$prop" --hub="$hub" \
        --drop '^GV/(propdisc|propblur)[GD]$' --drop '/HDR[^/]*$'
}

run "$OUT" '^GV/(heliceG|bolG|heliceD|bolD)$' -1.72894,0,0.23544 > "$OUT.log" 2>&1
run "$OUT-left" '^GV/(heliceG|bolG)$' -1.72894,-2.15470,0.23544 > "$OUT-left.log" 2>&1
run "$OUT-right" '^GV/(heliceD|bolD)$' -1.72894,2.15470,0.23544 > "$OUT-right.log" 2>&1
