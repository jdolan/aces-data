#!/bin/bash
# rebuild.sh : the SPAD VII's finishes, skin and maps, from its scripts. Run it twice: the second run changes nothing.
# acsurfaces.py and acdetail.py reset what Jay saved in the flat materials (the glass, the instruments, the seat): those
# .mat files are put back from git.
set -euo pipefail
cd "$(dirname "$0")/../../../.."
P="${PYTHON:-/Users/jdolan/Coding/quetoo/src/tools/.venv/bin/python3} -I -B"
A=scripts/aces
H=${HEAVY-$A/tools/heavy.sh}      # takes a turn among the heavy jobs
D=target/aces/models/aircraft/spad-s7
$P $A/aircraft/spad-s7/plain.py
$P $A/aircraft/spad-s7/finishes.py
$P $A/aircraft/spad-s7/cowl.py
$H $P $A/acsurfaces.py build $A/surfaces/spad-s7.py
$P $A/acdetail.py classes $A/detail/spad-s7.py
$H $P $A/acdetail.py build $A/detail/spad-s7.py
$P $A/aircraft/spad-s7/timber.py
for f in $(git status --short $D | awk '$1 == "M" {print $2}' | grep '\.mat$' | grep -v '/texture[^/]*\.mat$'); do git checkout -- "$f"; done
$P $A/acsaved.py spad-s7          # the finishes Jay saved
git status --short
