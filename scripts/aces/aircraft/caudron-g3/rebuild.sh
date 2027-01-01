#!/bin/bash
# rebuild.sh [caudron-g3 | caudron-g4] : everything that the polish adds to a converted Caudron, in order. Each
# step leaves alone what it has already done, so that a second run changes nothing; after a change to the ribs'
# limit (surfaces/common.py's RIB_LIMIT) or to a recipe, this one run is all it takes.
HERE=$(cd "$(dirname "$0")" && pwd); A=$(cd "$HERE/../.." && pwd); N=${1:-caudron-g3}
PY="${PYTHON:-/Users/jdolan/Coding/quetoo/src/tools/.venv/bin/python3} -I -B"
set -e
$PY "$HERE/struts.py" $N        # struts, booms and skids onto the shared spruce
$PY "$HERE/finishes.py" $N      # cowls onto an aluminium sheet of their own, wires onto the blued steel
$PY "$HERE/bulkhead.py" $N      # the bulkhead and its instruments
cd "$A"
# the heavy steps wait for a turn where the polishing sessions' queue is at hand
HEAVY="$A/tools/heavy.sh"
[ -x "$HEAVY" ] || HEAVY=
$HEAVY $PY acsurfaces.py build surfaces/$N.py
$PY acdetail.py classes detail/$N.py
$PY "$HERE/cream.py" $N        # the linen cream, in the clean skin that the build has just written
$PY "$HERE/markings.py" $N     # the cockades sharp, and the script off the rudders, in the same skin
$HEAVY $PY acdetail.py build detail/$N.py
if [ "$N" = caudron-g4 ]; then
    # the observer's Lewis and its post, which are written afresh: so the post goes onto the blued steel again
    $PY acweapon.py $N
    $PY "$HERE/finishes.py" $N
fi
$PY "$HERE/cover.py" $N        # the nacelle's plain linen, cut from the skin that is now built beside it
$PY ../../tools/aircraftfu/convert/acocclusion.py $N          # the occlusion of what ships, last
$PY "$HERE/boss.py" $N         # the wooden boss between each hub's plates, where finishes.py dropped the block
# the engine, after the bake: one rotary in three places, three quarters of each aircraft's triangles. ../../tools/aircraftfu/convert/acthin.py takes
# what nobody sees of it, on the GPU, and acdecimate.py collapses the rest within the 2 mm that its WITHIN names
# The G.4 is thinned whole, its airframe too (72,972 triangles to 65,123): about 50 minutes of the GPU
HUBS="propeller-hub.obj"
[ "$N" = caudron-g4 ] && HUBS="propeller-left-hub.obj propeller-right-hub.obj"
THIN="$HUBS"
[ "$N" = caudron-g4 ] && THIN=
$PY ../../tools/aircraftfu/convert/acthin.py $N $THIN --join
$PY acdecimate.py $N $HUBS
# the rest of the G.3, of what each part hides itself (NOTES.md): 146,151 triangles to 142,007, forty seconds
if [ "$N" = caudron-g3 ]; then
    $PY ../../tools/aircraftfu/convert/acthin.py $N
fi
# the skin's relief and the parts' shine, from where each texel lies on the aircraft (relief.py's head)
$PY "$HERE/relief.py" $N
# the materials that it shares with others, in place of its own copies
python3 -I -B "$(git rev-parse --show-toplevel)/scripts/aces/accommon.py"
