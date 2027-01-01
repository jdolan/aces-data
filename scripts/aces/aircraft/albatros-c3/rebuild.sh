#!/bin/bash
# Rebuilds the Albatros C.III's materials and skins in this checkout, from the converted OBJs and the sources:
#   rebuild.sh
# The parts that are neither plywood nor fabric take materials of their own (finishes.py), the skins' relief and clean
# pictures are made (acsurfaces.py), their texels classed, worn and the livery painted (acdetail.py), and then the
# steps whose maps a build overwrites run again: finishes.py's own textures, the radiator's (radiator.py) and the
# fuselage's varnish (varnish.py). The guns' maps are kept as they are: acgunmetal.py, acborrow.py and stock.py made
# them, over a build's, and a build would write its own over theirs.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd); A=$(cd "$HERE/.." && cd .. && pwd); ROOT=$(cd "$A/../.." && pwd)
PY=${ACES_PYTHON:-python3}
# the heavy steps wait for a turn, where many aircraft are built at once
HEAVY=$A/tools/heavy.sh; [ -x "$HEAVY" ] || HEAVY=
cd "$ROOT"
D=target/aces/models/aircraft/albatros-c3
KEEP=$(mktemp -d)
cp "$D"/parabellum* "$D"/spandau* "$KEEP"/
# first, so that the skins are made for the faces that still wear them
$PY -I -B "$HERE/finishes.py"
$PY -I -B "$HERE/engine.py"
# the nose's smeared paint made plain, then the linen, the plywood and the markings cleaned: the skins' pictures
$PY -I -B "$HERE/nose.py"
$PY -I -B "$HERE/clean.py"
$HEAVY $PY -I -B "$A/acsurfaces.py" build "$A/surfaces/albatros-c3.py"
$PY -I -B "$A/acdetail.py" classes "$A/detail/albatros-c3.py"
$HEAVY $PY -I -B "$A/acdetail.py" build "$A/detail/albatros-c3.py"
$PY -I -B "$A/acsurfaces.py" mats "$A/surfaces/albatros-c3.py"
$PY -I -B "$HERE/finishes.py"
$PY -I -B "$HERE/radiator.py"
cp "$KEEP"/* "$D"/ && rm -r "$KEEP"
$PY -I -B "$HERE/varnish.py"
# the ambient occlusion of what ships: whatever writes an OBJ again drops it
$PY -I -B "$A/../../tools/aircraftfu/convert/acocclusion.py" albatros-c3
# last, what each part hides of itself goes (NOTES.md): 17,274 triangles to 14,928
$PY -I -B "$A/../../tools/aircraftfu/convert/acthin.py" albatros-c3
# the relief and the gloss of the fuselage, the wings and the engine, from where each texel lies on the aircraft
$PY -I -B "$HERE/relief.py"
echo done
# the materials that it shares with others, in place of its own copies
python3 -I -B "$(git rev-parse --show-toplevel)/scripts/aces/accommon.py"
