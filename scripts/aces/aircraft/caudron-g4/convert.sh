#!/bin/bash
# Converts FlightGear's Caudron G.4 at full detail, with both high-detail Le Rhones: each engine's
# crankcase (rhone/bloc) and its nine cylinder blocks (Engine/blocpiston.ac, which engine.xml places
# by roll: here rolled copies in OUT.prep/blocs, by acturn.py), in place of its far twin, moteurlow.
# $1 = airframe (both propellers out of caudron-g4.obj) | left | right (that side's whole spinning
# group in propeller.obj: helice, bol and engine, as g4.xml spins HeliceCompleteGauche/Droite) |
# blades-left | blades-right (that side's blades only), $2 = out dir.
set -euo pipefail
S=${ACES_SOURCES:-$HOME/Coding/aces-sources}   # FlightGear originals and their prepared copies
HERE=$(cd "$(dirname "$0")/.." && pwd)                # scripts/aces/aircraft
Q=$(cd "$HERE/../../.." && pwd)                       # this aces-data checkout
PYTHON=${ACES_PYTHON:-python3}                        # needs pillow and numpy
W=$S/caudron-g4
M=$W/dl/x/Caudron-G4/Models
OUT_DEFAULT="${ACES_OUT:-$Q/build/aircraft}/caudron-g4"
OUT=${2:-$OUT_DEFAULT}
B="$OUT.prep/blocs"
LEFT='g4/(heliceG|bolG)|rhone/bloc|bloc[0-9]{3}'
RIGHT='g4/(heliceD|bolD)|rhone#2/bloc|bloc[0-9]{3}#2'
case "${1:-airframe}" in
    airframe) PROP="^($LEFT|$RIGHT)(/|\$)"; HUB=-3.550,0,0.231 ;;
    left) PROP="^($LEFT)(/|\$)"; HUB=-3.550,-1.562,0.231 ;;
    right) PROP="^($RIGHT)(/|\$)"; HUB=-3.550,1.562,0.231 ;;
    blades-left) PROP='^g4/heliceG$'; HUB=-3.550,-1.562,0.231 ;;
    blades-right) PROP='^g4/heliceD$'; HUB=-3.550,1.562,0.231 ;;
    *) echo "usage: convert.sh airframe|left|right|blades-left|blades-right OUT" >&2; exit 1 ;;
esac
ENG_L=-3.30156,-1.562,0.231
ENG_R=-3.30156,1.562,0.231
BLOCS_L=() BLOCS_R=()
for a in 000 040 080 120 160 200 240 280 320; do
    BLOCS_L+=(--add "$B/bloc$a.ac@$ENG_L")
    BLOCS_R+=(--add "$B/bloc$a.ac@$ENG_R")
done
mkdir -p "$B"
for a in 000 040 080 120 160 200 240 280 320; do
    "$PYTHON" -I "$HERE/../../../tools/aircraftfu/convert/acturn.py" "$M/Engine/blocpiston.ac" "$B/bloc$a.ac" --roll $((10#$a)) > /dev/null
done
cd "$W"
# src/g4.ac is Models/g4.ac with its "Tissus" material's trans 0.01 set to 0, beside a copy of its
# texture.png: ac2obj.py leaves out transparent materials, and the fabric is opaque in effect.
"$PYTHON" -I "$Q/tools/aircraftfu/convert/ac2obj.py" "$W/src/g4.ac" "$OUT" caudron-g4 \
    --add "$M/Interior/interior.ac@0,0,0" \
    --add "$M/Interior/Seat/seat.ac@-1.390,0,0.130" --add "$M/Interior/Seat/seat.ac@-2.290,0,0.130" \
    --add "$M/Engine/rhone.ac@$ENG_L" --add "$M/Engine/rhone.ac@$ENG_R" \
    "${BLOCS_L[@]}" "${BLOCS_R[@]}" \
    --propeller "$PROP" --hub=$HUB \
    --drop '^g4/(freins|aileH|aileB|propblur[DG]|propdisc[DG])$' --drop '^rhone[^/]*/moteurlow$' --drop '/HDR[^/]*$' --drop '^interior/intvitres$'
