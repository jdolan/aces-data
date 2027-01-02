#!/bin/bash
# The Caproni Ca.3's last steps, on the OBJs as convert.sh, acsurfaces.py and acdetail.py leave them: rebuild.sh.
# Its materials by polish.sh, then the ambient occlusion of what ships, which whatever writes an OBJ again drops, and
# last what each part hides of itself goes (NOTES.md): 159,144 triangles to 150,120, five minutes of the GPU.
# A thinned OBJ is marked, and is neither baked nor thinned again.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
PYTHON=${ACES_PYTHON:-/Users/jdolan/Coding/quetoo/src/tools/.venv/bin/python3}
"$HERE/polish.sh"
"$PYTHON" -I -B "$HERE/../../../../tools/aircraftfu/convert/acocclusion.py" caproni-ca3
"$PYTHON" -I -B "$HERE/../../../../tools/aircraftfu/convert/acthin.py" caproni-ca3
# the materials that it shares with others, in place of its own copies
python3 -I -B "$(git rev-parse --show-toplevel)/scripts/aces/accommon.py"
# last, the skins' relief and gloss, from where each texel lies on the aircraft (relief.py)
"$PYTHON" -I -B "$HERE/relief.py"
# and the engines' bare metal to a material of its own, which mirrors the sky (metal.py)
"$PYTHON" -I -B "$HERE/metal.py"
