#!/bin/bash
# rebuild.sh : the Sopwith Triplane's shipped files, from its conversion's OBJs and its recipes, in order.
# Run it from the checkout's root. Run it again and nothing changes: it stops at a model that is thinned.
set -euo pipefail
P="${PYTHON:-/Users/jdolan/Coding/quetoo/src/tools/.venv/bin/python3} -I -B"
S=scripts/aces
A=target/aces/models/aircraft/sopwith-triplane
# A thinned model is the end of the line. The steps below read the model to paint it and to shade its seams, and over
# a thinned one they paint and shade it differently: 31 textures and 60,000 faces changed when it was tried. To build
# it again, bring the models back as they were before acthin.py, which NOTES.md says how, and run this.
if grep -q '^# acthin.py: thinned' $A/sopwith-triplane.obj; then
  echo "sopwith-triplane: thinned already, and left as it is (NOTES.md says how to build it again)"
  exit 0
fi
trap '$P $S/acsaved.py sopwith-triplane' EXIT    # the finishes Jay saved
$P $S/aircraft/sopwith-triplane/finishes.py                 # the parts off the palette, onto their materials
$P $S/acsurfaces.py build $S/surfaces/sopwith-triplane.py
$P $S/acdetail.py classes $S/detail/sopwith-triplane.py
$P $S/acdetail.py build $S/detail/sopwith-triplane.py       # the default and the liveries, worn
$P $S/aircraft/sopwith-triplane/finishes.py                 # the Black Flight's black, into the .skin files it wrote
git checkout -- $A/dash.mat $A/gauges.mat $A/pump.mat $A/sight.mat $A/sightglass_glass.mat $A/windscreen_glass.mat
# the cracks in its skin closed, what shows through them painted, and the occlusion; then, last, the triangles that
# nobody sees or needs taken out, each vertex keeping its grey: acocclusion.py leaves a thinned model as it is
$P $S/acweld.py sopwith-triplane
$P $S/acocclusion.py sopwith-triplane
$P $S/acthin.py sopwith-triplane
