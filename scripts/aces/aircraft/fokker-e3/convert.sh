#!/bin/bash
# The Fokker E.III without decimation, its dropped detail restored. [combined|blades [OUT]]; OUT defaults to build/aircraft/fokker-e3.
# combined: the propeller and everything FlightGear spins with it (the Oberursel's crankcase, its
#           nose cap and its nine cylinder blocks); blades: the propeller alone.
set -euo pipefail
S=${ACES_SOURCES:-$HOME/Coding/aces-sources}   # FlightGear originals and their prepared copies
HERE=$(cd "$(dirname "$0")/.." && pwd)                # scripts/aces/aircraft
Q=$(cd "$HERE/../../.." && pwd)                       # this aces-data checkout
PYTHON=${ACES_PYTHON:-python3}                        # needs pillow and numpy
M=$S/fokker-e3/dl/x/Fokker-Eindecker-EIII/Models
I=$M/Interior/Panel/Instruments
OUT_DEFAULT="${ACES_OUT:-$Q/build/aircraft}/fokker-e3"
OUT=${2:-$OUT_DEFAULT}
P="$OUT.prep"
case "${1:-combined}" in
    combined) PROP='^(eiii/helice|Oberursel-UI/(moteur|bol)|bloc[0-9]+/piston)$' ;;
    blades) PROP='^eiii/helice$' ;;
    *) echo "usage: convert.sh combined|blades OUT" >&2; exit 1 ;;
esac
E=-3.218,0,0.281
# acturn.py bakes in the turns that --add cannot make: engine.xml rolls the nine cylinder blocks
# (Engine/blocpiston.ac) 0, 40 ... 320 degrees about x, and panel.xml turns the compass.
mkdir -p "$P"
for a in 0 40 80 120 160 200 240 280 320; do
    "$PYTHON" -I "$HERE/../../../tools/aircraftfu/convert/acturn.py" "$M/Engine/blocpiston.ac" "$P/bloc$a.ac" --roll $a > /dev/null
done
"$PYTHON" -I "$HERE/../../../tools/aircraftfu/convert/acturn.py" "$I/compass/compass.ac" "$P/compass.ac" --pitch 30 --heading -50 > /dev/null
"$PYTHON" -I "$Q/tools/aircraftfu/convert/ac2obj.py" "$M/eiii.ac" "$OUT" fokker-e3 \
    --add "$M/Interior/interior.ac@0,0,0" \
    --add "$M/Interior/Panel/panel.ac@-2.073,0.060,0.673" \
    --add "$I/turn/turn.ac@-2.132,0.000,0.743" --add "$I/alt/alt.ac@-2.128,-0.103,0.708" \
    --add "$I/asi/asi.ac@-2.118,0.107,0.708" --add "$I/rpm/tach.ac@-2.138,0.000,0.609" \
    --add "$P/compass.ac@-2.025,0.179,0.643" \
    --add "$M/Engine/Oberursel-UI.ac@$E" \
    --add "$P/bloc0.ac@$E" --add "$P/bloc40.ac@$E" --add "$P/bloc80.ac@$E" \
    --add "$P/bloc120.ac@$E" --add "$P/bloc160.ac@$E" --add "$P/bloc200.ac@$E" \
    --add "$P/bloc240.ac@$E" --add "$P/bloc280.ac@$E" --add "$P/bloc320.ac@$E" \
    --propeller "$PROP" --hub=-3.506,0,0.281 \
    --drop '^eiii/(propblur|propdisc)$' \
    --drop '/HDR[^/]*$' \
    --drop '^Oberursel-UI/moteurlow$'
