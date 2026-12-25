#!/bin/bash
# views.sh <data root> <aircraft> : the fixed set of pictures that a review looks at, from the game's viewer.
# <data root> is a checkout's target/ directory, or - for the installed data. They go to
# $ACES_SOURCES/pictures/<aircraft>-<commit>/ ($ACES_SOURCES is ~/Coding/aces-sources unless set), a + after the commit
# if the checkout has uncommitted work:
#   01 right side   02 left side   03 above        04 below          05 nose
#   06 tail         07 guns        08 struts, cockpit 09 under the nose 10 rear quarter
# and after them one side view of each other livery, in the order of their names.
# <aircraft>-cockpit.png is the pilot's own view, drawn by aircraftfu (from the quetoo checkout beside this one, or
# QUETOO) and not by the game: it shows what is in the way and what pokes through, not light or finish, and its dial
# glasses come out as white discs.
T=$(cd "$(dirname "$0")" && pwd); P=$1; AC=$2
[ -n "$AC" ] || { sed -n '2,12p' "$0"; exit 1; }
ROOT=$P; [ "$P" = - ] && ROOT=/usr/local/share/quetoo
ACES_DIR=$(cd "$ROOT/aces" && pwd -P) || exit 1
REPO=$(cd "$ACES_DIR/../.." && pwd)
C=$(git -C "$REPO" rev-parse --short HEAD); [ -n "$(git -C "$REPO" status --porcelain -uno)" ] && C="$C+"
O=${ACES_SOURCES:-$HOME/Coding/aces-sources}/pictures/$AC-$C
A=$ACES_DIR/models/aircraft
MODEL=$(sed -n 's/^ *"model": *"\([^"]*\)".*/\1/p' "$A/$AC/aircraft.json" | head -1); MODEL=${MODEL:-$AC}
views=("90 4 0.62" "-90 4 0.62" "0 85 0.72" "0 -80 0.72" "14 8 0.3" "180 14 0.45" "18 30 0.34" "48 10 0.3" "40 -14 0.35" "135 22 0.42")
for f in "$A/$MODEL"/*.skin; do [ -e "$f" ] && views+=("/$(basename "$f" .skin) 90 4 0.62"); done
"$T/shot.sh" "$O" "$AC" "$P" "$AC" "${views[@]}"
F=${QUETOO:-$REPO/../quetoo}/src/tools
$F/.venv/bin/python3 $F/aircraftfu.py -p "$ACES_DIR" --cockpit --screenshot "$O/$AC-cockpit.png" "$AC" >/dev/null 2>&1 && echo "$O/$AC-cockpit.png"
