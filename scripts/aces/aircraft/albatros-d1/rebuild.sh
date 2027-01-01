#!/bin/bash
# Rebuilds the Albatros D.I's skins, maps and liveries in this checkout, from the shipped OBJs and the upscales:
#   rebuild.sh
# The fuselage sheets varnished (plywood.py); then finishes.py, so that the skins are made for the faces that still
# wear them, and edges.py for the tail's edges; then the relief and the clean skins (acsurfaces.py), the classes, the wear and the liveries (acdetail.py),
# the materials' roughness, and the varnish's sheen (varnish.py).
# convert.sh makes the OBJs afresh from FlightGear's model; run this after it.
# It is one heavy job: where many aircraft are built at once, it waits for a single turn, and holds it throughout.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd); A=$(cd "$HERE/../.." && pwd); ROOT=$(cd "$A/../.." && pwd)
PY=${ACES_PYTHON:-python3}
HEAVY=$A/tools/heavy.sh
if [ -x "$HEAVY" ] && [ -z "${ACES_HEAVY_HELD:-}" ]; then
    ACES_HEAVY_HELD=1 exec "$HEAVY" bash "$0" "$@"
fi
cd "$ROOT"
$PY -I -B "$HERE/plywood.py"
$PY -I -B "$HERE/cloth.py"
$PY -I -B "$HERE/finishes.py"
$PY -I -B "$HERE/engine.py"
$PY -I -B "$HERE/edges.py"
$PY -I -B "$HERE/shells.py"
$PY -I -B "$A/acsurfaces.py" build "$A/surfaces/albatros-d1.py"
$PY -I -B "$A/acdetail.py" classes "$A/detail/albatros-d1.py"
$PY -I -B "$A/acdetail.py" build "$A/detail/albatros-d1.py"
$PY -I -B "$A/acsurfaces.py" mats "$A/surfaces/albatros-d1.py"
$PY -I -B "$HERE/varnish.py"
$PY -I -B "$A/../../tools/aircraftfu/convert/acocclusion.py" albatros-d1
# last, what each part hides of itself goes (NOTES.md): 20,392 triangles to 17,151
$PY -I -B "$A/../../tools/aircraftfu/convert/acthin.py" albatros-d1
# after all, from the model as it is drawn: the shell's joints ruled where the paint has them, the pins, the varnish,
# the wings' ribs and tapes (relief.py, NOTES.md); it shades the skins that the steps above paint, once (relief.json)
rm -f "$ROOT/target/aces/models/aircraft/albatros-d1/relief.json"
$PY -I -B "$HERE/relief.py"
echo done
# the materials that it shares with others, in place of its own copies
python3 -I -B "$(git rev-parse --show-toplevel)/scripts/aces/accommon.py"
