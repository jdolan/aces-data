#!/bin/bash
# The Nieuport 28, without decimation, from its FBX: convert.sh. It writes into this checkout's
# target/aces/models/aircraft/nieuport-28, not build/, because acwheels.py and acbreak.py, which lift
# its wheels, wings and tail after the conversion, lift them only in the data. Its aircraft.json is
# written by hand: the conversion writes only its "parts". ACES_WORK is a scratch directory.
set -euo pipefail
S=${ACES_SOURCES:-$HOME/Coding/aces-sources}          # the download, in nieuport-n28/
HERE=$(cd "$(dirname "$0")/.." && pwd)                # scripts/aces/aircraft
Q=$(cd "$HERE/../../.." && pwd)                       # this aces-data checkout
PYTHON=${ACES_PYTHON:-python3}                        # needs pillow, numpy and scipy, and assimp
F=$S/nieuport-n28
OUT=$Q/target/aces/models/aircraft/nieuport-28
WORK=${ACES_WORK:-${TMPDIR:-/tmp}/nieuport-28}
"$PYTHON" -I "$HERE/nieuport-28/convert.py" "$F/Nieuport_28_FBX2017.FBX" "$F/tex" "$OUT" --work "$WORK/fbx"
"$PYTHON" -I "$Q/tools/aircraftfu/convert/acwheels.py" "$WORK/wheels" nieuport-28
"$PYTHON" -I "$Q/scripts/aces/acround.py" nieuport-28
"$PYTHON" -I "$Q/scripts/aces/acbreak.py" "$WORK/break" nieuport-28
"$PYTHON" -I "$Q/scripts/aces/acmaterials.py" --authored "$OUT"
# the ambient occlusion of what ships, last: whatever writes an OBJ again drops it
"$PYTHON" -I "$Q/tools/aircraftfu/convert/acocclusion.py" nieuport-28
# and what nobody can see goes, of every part (NOTES.md): 260,547 triangles to 180,563, about 15 minutes of the GPU
"$PYTHON" -I "$Q/tools/aircraftfu/convert/acthin.py" nieuport-28 --join
