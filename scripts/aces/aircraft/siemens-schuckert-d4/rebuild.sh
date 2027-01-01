#!/bin/bash
# The last steps of the Siemens-Schuckert D.IV, on the models as converted, painted and baked (NOTES.md and
# target/aces/docs/models-siemens-schuckert-d4.txt tell the steps before): the two slits in its horizontal tail are
# closed, and what nobody can see goes, of every part: 279,997 triangles to 182,780, about 35 minutes of the GPU.
# A thinned OBJ is marked and is not thinned again: to change anything earlier, bring back the OBJs from the commit
# before it was thinned, which NOTES.md names.
set -e
cd "$(dirname "$0")/../../../.."
PY="${ACES_PYTHON:-python3} -I"
$PY scripts/aces/aircraft/siemens-schuckert-d4/slits.py
$PY tools/aircraftfu/convert/acthin.py siemens-schuckert-d4 --join
# the relief and shine of the hull, the wings and the tail, drawn from where the members lie (relief.py): after
# finishes.py, whose maps for these it replaces, and last of the painters, since it reads the OBJs that ship
$PY -B scripts/aces/aircraft/siemens-schuckert-d4/relief.py
git status --short
# the materials that it shares with others, in place of its own copies
python3 -I -B "$(git rev-parse --show-toplevel)/scripts/aces/accommon.py"
