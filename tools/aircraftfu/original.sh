#!/bin/sh
# original.sh NAME [PATH]: where an aircraft's original (or its prepared files) is: PATH under src/aces/models/aircraft/NAME in this
# checkout, then under aircraft/NAME in the private repository (ACES_PRIVATE, default ../aces-data-private). Prints the path
# of the first that exists, or says what is missing and fails. PATH may be empty (the aircraft's folder), 'prepared' (the upscaled
# and prepared copies the recipe reads) or a file or folder inside the original.
HERE=$(cd "$(dirname "$0")" && pwd)
ROOT=${ACES_DATA:-$(cd "$HERE/../.." && pwd)}
PRIVATE=${ACES_PRIVATE:-$ROOT/../aces-data-private}
NAME=$1; REL=${2:-}
for base in "$ROOT/src/aces/models/aircraft/$NAME" "$PRIVATE/aircraft/$NAME"; do
    if [ -e "$base/$REL" ]; then echo "$base${REL:+/$REL}"; exit 0; fi
done
echo "aircraftfu: the original of $NAME has no ${REL:-folder}: looked in $ROOT/src/aces/models/aircraft/$NAME and $PRIVATE/aircraft/$NAME" >&2
exit 1
