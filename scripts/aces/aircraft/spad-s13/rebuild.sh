#!/bin/bash
# Rebuilds the SPAD S.XIII's materials and maps from the shipped OBJs, in order. Run it twice: the second run changes
# nothing. ACES_PYTHON needs numpy, scipy and Pillow; the sources are in ACES_SOURCES.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
A=$(cd "$HERE/../.." && pwd)                    # scripts/aces
PY=${ACES_PYTHON:-/Users/jdolan/Coding/quetoo/src/tools/.venv/bin/python3}
HEAVY=${ACES_HEAVY:-$A/tools/heavy.sh}
cd "$A"
trap '"$PY" -I -B "$A/acsaved.py" spad-s13' EXIT    # the finishes Jay saved
"$PY" -I -B "$HERE/plain.py"
"$PY" -I -B "$HERE/cockpit.py"
"$PY" -I -B "$HERE/finishes.py"
"$PY" -I -B "$HERE/exhaust_normals.py"
"$PY" -I -B "$HERE/hinge.py"
"$PY" -I -B acnose.py spad-s13    # before the surfaces, whose recipe names it
"$HEAVY" "$PY" -I -B acsurfaces.py build surfaces/spad-s13.py
"$HEAVY" "$PY" -I -B acdetail.py build detail/spad-s13.py
"$PY" -I -B acmaps.py --list
"$PY" -I -B ../../tools/aircraftfu/convert/acocclusion.py spad-s13    # last: a bake follows whatever writes an OBJ
# last, what each part hides of itself goes (NOTES.md): 112,105 triangles to 90,472
"$PY" -I -B ../../tools/aircraftfu/convert/acthin.py spad-s13
# the materials that it shares with others, in place of its own copies
python3 -I -B "$(git rev-parse --show-toplevel)/scripts/aces/accommon.py"
# last of all: the wings', the tail's, the fuselage's and the cowl's maps, drawn from the model; it writes their
# materials, all five schemes', with `roughness 1`
"$HEAVY" "$PY" -I -B "$HERE/relief.py"
