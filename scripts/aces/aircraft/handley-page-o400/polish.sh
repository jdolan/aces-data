#!/bin/bash
# Makes the Handley Page O/400 the bomber of 1918 and gives its parts their materials, from the converted model:
# polish.sh. Run it on the OBJs as convert.sh and acsurfaces.py leave them; run again, it changes nothing.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
PYTHON=${ACES_PYTHON:-python3}
"$PYTHON" -I -B "$HERE/wartime.py"
"$PYTHON" -I -B "$HERE/finishes.py"
"$PYTHON" -I -B "$HERE/wings.py"
"$PYTHON" -I -B "$HERE/fittings.py"
"$PYTHON" -I -B "$HERE/../../../../tools/aircraftfu/convert/acocclusion.py" handley-page-o400 > /dev/null
# last, what each part hides of itself goes (NOTES.md): 48,065 triangles to 46,081
"$PYTHON" -I -B "$HERE/../../../../tools/aircraftfu/convert/acthin.py" handley-page-o400
# the skins as built things, last: ribs, tapes, hinges and the nose's joints in the normal and specular maps
"$PYTHON" -I -B "$HERE/relief.py"
