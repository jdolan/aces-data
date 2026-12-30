#!/bin/bash
# The Caproni Ca.3's last steps, on the OBJs as convert.sh, acsurfaces.py and acdetail.py leave them: rebuild.sh.
# Its materials by polish.sh, then the ambient occlusion of what ships, which whatever writes an OBJ again drops, and
# last what each part hides of itself goes (NOTES.md): 159,144 triangles to 149,255, three minutes of the GPU.
# A thinned OBJ is marked, and is neither baked nor thinned again.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
PYTHON=${ACES_PYTHON:-/Users/jdolan/Coding/quetoo/src/tools/.venv/bin/python3}
"$HERE/polish.sh"
"$PYTHON" -I -B "$HERE/../../acocclusion.py" caproni-ca3
"$PYTHON" -I -B "$HERE/../../acthin.py" caproni-ca3
