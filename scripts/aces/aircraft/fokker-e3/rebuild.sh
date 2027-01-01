#!/bin/bash
# Rebuilds the Fokker E.III's finishes, shape, skin and crosses from what is checked in, in the one order that works.
# Run it from anywhere; a second run changes nothing. Commit only after it has ended: between acdetail.py and
# crosses.py the skin is half built.
#
#     rebuild.sh
set -euo pipefail
cd "$(dirname "$0")/../.."
P="${PYTHON:-$HOME/Coding/quetoo/src/tools/.venv/bin/python3}"
H="${HEAVY:-$PWD/tools/heavy.sh}"
[ -x "$H" ] || H=env
"$P" -I -B aircraft/fokker-e3/finishes.py
"$P" -I -B aircraft/fokker-e3/wires.py
"$P" -I -B aircraft/fokker-e3/shape.py
"$P" -I -B aircraft/fokker-e3/skin.py
"$H" "$P" -I -B acsurfaces.py build surfaces/fokker-e3.py
"$H" "$P" -I -B acdetail.py classes detail/fokker-e3.py
"$H" "$P" -I -B acdetail.py build detail/fokker-e3.py
"$P" -I -B aircraft/fokker-e3/crosses.py
# the relief and the shine, from the structure: the skin's normal and specular maps, its colour shaded lightly, and
# the cowl's, the airscrew's, the tubes', the wheel covers' and the floor's maps, over finishes.py's
"$P" -I -B aircraft/fokker-e3/relief.py
# the ambient occlusion of what ships: whatever writes an OBJ again drops it
"$P" -I -B ../../tools/aircraftfu/convert/acocclusion.py fokker-e3
# last, what each part hides of itself goes (NOTES.md): 100,822 triangles to 99,188
"$P" -I -B ../../tools/aircraftfu/convert/acthin.py fokker-e3
# the materials that it shares with others, in place of its own copies
python3 -I -B "$(git rev-parse --show-toplevel)/scripts/aces/accommon.py"
