#!/bin/bash
# The Caproni Ca.3 at full detail, with the parts restored that were left out for a triangle budget:
# the coolant pipes, the bomb racks, the bracing wires, and the engines' spark plugs, ignition
# circuits, valve gear, camshafts, connectors and pistons. Three runs, one per propeller, for the
# airframe and the combined propellers (helice and bol, as ca3.xml spins them): convert.sh [OUT], which
# writes OUT/run-C (the centre propeller and the airframe), OUT/run-G and OUT/run-D, and defaults to
# build/aircraft/caproni-ca3. The blades alone, for the hub split, are the same with --propeller
# '^ca3/helice<C|G|D>$'.
set -euo pipefail
S=${ACES_SOURCES:-$HOME/Coding/aces-sources}   # FlightGear originals and their prepared copies
HERE=$(cd "$(dirname "$0")/.." && pwd)                # scripts/aces/aircraft
Q=$(cd "$HERE/../../.." && pwd)                       # this aces-data checkout
PYTHON=${ACES_PYTHON:-python3}                        # needs pillow and numpy
M=$S/dl-Caproni-Ca3/x/Caproni-Ca3/Models
W=$S/ca3
OUT=${1:-${ACES_OUT:-$Q/build/aircraft}/caproni-ca3}
P="$OUT.prep"
cd "$W"

# ac2obj.py only translates, so the turned copies are made by acturn.py: the pusher engine and the
# tail gun and rail turned 180 degrees as the tail turret stands, and the rev counter pitched onto the panel.
mkdir -p "$P"
A="$PYTHON -I $HERE/../../../tools/aircraftfu/convert/acturn.py"
$A "$M/Engine/Isotta-Fraschini-V4-B-C.ac" "$P/engine-pusher.ac" --heading 180 > /dev/null
$A "$M/Effects/Weapons/3D/gun.ac" "$P/gun-aft.ac" --heading 180 > /dev/null
$A "$M/Interior/interior.ac" "$P/tailrail-aft.ac" --only 'tailgardefou2' --heading 180 --about -0.42478,0,0 > /dev/null
$A "$M/Interior/Panel/Instruments/rpm/rpm.ac" "$P/rpm-tilted.ac" --pitch -15 > /dev/null

convert() {   # convert OUTDIR PROPELLER-REGEX HUB OTHER-PROPELLERS-REGEX
    rm -rf "$1"
    "$PYTHON" -I "$Q/tools/aircraftfu/convert/ac2obj.py" "$M/ca3.ac" "$1" ca3 \
        --add "$M/Interior/interior.ac@0,0,0" --add "$P/tailrail-aft.ac@0,0,0" \
        --add "$M/Interior/Panel/panel.ac@-4.21047,0,-0.29975" \
        --add "$P/rpm-tilted.ac@-4.42796,0,0.39511" \
        --add "$P/rpm-tilted.ac@-4.41157,-0.04,0.33709" --add "$P/rpm-tilted.ac@-4.41157,0.04,0.33709" \
        --add "$M/Interior/Seats/seat.ac@-3.75093,-0.30588,-0.09466" \
        --add "$M/Interior/Seats/seat.ac@-3.75093,0.30588,-0.09466" \
        --add "$M/Interior/Seats/seat.ac@-4.71093,0,-0.09466" \
        --add "$M/Engine/Isotta-Fraschini-V4-B.ac@-2.31413,-2.09045,0.07643" \
        --add "$M/Engine/Isotta-Fraschini-V4-B.ac@-2.31413,2.09045,0.07643" \
        --add "$P/engine-pusher.ac@-0.79716,0,0.08568" \
        --add "$M/Effects/Weapons/3D/gun.ac@-5.39117,0,0.85383" --add "$P/gun-aft.ac@-0.02883,0,1.91083" \
        --propeller "$2" --hub="$3" --drop "$4" \
        --drop '^ca3/(propdisc|propblur)[GCD]$' \
        --drop '^interior/tailgardefou2$' --drop '/HDR[^/]*$'
}

mkdir -p "$OUT"
convert "$OUT/run-C" '^ca3/(heliceC|bolC)$' -0.07633,0,0 '^ca3/(helice|bol)[GD]$' > "$OUT/run-C.log" 2>&1
convert "$OUT/run-G" '^ca3/(heliceG|bolG)$' -3.25399,-2.09044,-0.00766 '^ca3/(helice|bol)[CD]$' > "$OUT/run-G.log" 2>&1
convert "$OUT/run-D" '^ca3/(heliceD|bolD)$' -3.25399,2.09044,-0.00766 '^ca3/(helice|bol)[CG]$' > "$OUT/run-D.log" 2>&1

