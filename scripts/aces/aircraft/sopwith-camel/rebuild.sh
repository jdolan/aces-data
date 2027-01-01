#!/bin/bash
# rebuild.sh : everything that follows the Sopwith Camel's conversion, in order: its maps and weathering from the
# recipes, then its own scripts, then its liveries. Each step leaves alone what it has already done, so a second
# run changes nothing. The builds write every .mat from the recipes' defaults; the values that were saved from the
# aircraft viewer are kept: each .mat that was there before is put back as it was.
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd); A=$(cd "$HERE/../.." && pwd)
D=$(cd "$A/../../target/aces/models/aircraft/sopwith-camel" && pwd)
PY="${PYTHON:-/Users/jdolan/Coding/quetoo/src/tools/.venv/bin/python3} -I -B"
HEAVY="$A/tools/heavy.sh"; [ -x "$HEAVY" ] || HEAVY=
KEEP=$(mktemp -d); cp "$D"/*.mat "$KEEP"/
trap 'cp "$KEEP"/*.mat "$D"/; rm -rf "$KEEP"' EXIT        # put back even when a step fails
$PY "$HERE/nose.py"             # the nose's metal faces, a material of their own
$PY "$HERE/fittings.py"         # the chutes and intakes in the paint of the skin they lie on
$PY "$HERE/finishes.py"         # struts and skid to spruce, the airscrew, covers, tyres, the undersides and edges
cd "$A"
$HEAVY $PY acsurfaces.py build surfaces/sopwith-camel.py
$PY "$HERE/pc10.py"             # the linen in PC10's drab olive, on the clean sheets the weathering reads
$PY "$HERE/belly.py"            # the belly's cream, on the clean side sheet
$HEAVY $PY acdetail.py build detail/sopwith-camel.py
$PY "$HERE/windscreen.py"       # the windscreen's frame and glass
$PY "$HERE/engine.py"           # the Clerget's steel
$PY "$HERE/metals.py"           # steel fittings and copper pipes
$PY "$HERE/finishes.py"         # the airscrew's and the covers' textures again, should a build have touched them
# the ambient occlusion of what ships, last: whatever writes an OBJ again drops it
$PY ../../tools/aircraftfu/convert/acocclusion.py sopwith-camel
# and what each part hides of itself goes (NOTES.md): 168,273 triangles to 125,447, two and a quarter minutes of the GPU
$PY ../../tools/aircraftfu/convert/acthin.py sopwith-camel
# the linen's relief and shine, from the model's own measures: the last to paint (NOTES.md, 1 January)
$PY "$HERE/relief.py"
# the materials that it shares with others, in place of its own copies
python3 -I -B "$(git rev-parse --show-toplevel)/scripts/aces/accommon.py"
