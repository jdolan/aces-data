#!/bin/bash
# rebuild.sh : the Sopwith Triplane's shipped files, from its conversion's OBJs and its recipes, in order.
# Run it from the checkout's root. Run it again and nothing changes.
set -euo pipefail
P="${PYTHON:-/Users/jdolan/Coding/quetoo/src/tools/.venv/bin/python3} -I -B"
S=scripts/aces
A=target/aces/models/aircraft/sopwith-triplane
trap '$P $S/acsaved.py sopwith-triplane' EXIT    # the finishes Jay saved
$P $S/aircraft/sopwith-triplane/finishes.py                 # the parts off the palette, onto their materials
$P $S/acsurfaces.py build $S/surfaces/sopwith-triplane.py
$P $S/acdetail.py classes $S/detail/sopwith-triplane.py
$P $S/acdetail.py build $S/detail/sopwith-triplane.py       # the default and the liveries, worn
$P $S/aircraft/sopwith-triplane/finishes.py                 # the Black Flight's black, into the .skin files it wrote
git checkout -- $A/dash.mat $A/gauges.mat $A/pump.mat $A/sight.mat $A/sightglass_glass.mat $A/windscreen_glass.mat
# the cracks in its skin closed, what shows through them painted, and then the occlusion
$P $S/acweld.py sopwith-triplane
$P $S/acocclusion.py sopwith-triplane
