#!/bin/bash
HERE=$(cd "$(dirname "$0")" && pwd); ROOT=${ACES_DATA:-$(cd "$HERE/../../.." && pwd)}; W=${WORKTREE:-$ROOT}; SCRATCH=${ACES_SCRATCH:-/tmp/aircraftfu}
# controlbake.sh OUT REV NAME...: says whether each aircraft's shipped occlusion bake is current. Copies its unthinned
# models of REV (scratch old/REV) to OUT/NAME, bakes the copy afresh by the worktree's acocclusion.py, and lists by
# greys.py what differs from the bake that it ships with. CPU only, niced; waits before each while a game is up. Run
# tools/thin/yield.sh on this script's pid beside it, so that a bake stands still while a game is up.
OLD=$SCRATCH/old
PY="${PYTHON:-python3} -I -B"
HERE=$(cd "$(dirname "$0")" && pwd)
O=$1; REV=$2; shift 2
mkdir -p $O
for n in "$@"; do
  while bash $ROOT/tools/aircraftfu/thin/jay.sh > /dev/null; do sleep 30; done
  date "+%H:%M baking $n of $REV"
  [ -e $O/$n ] && { echo "$O/$n is there already: left"; continue; }
  cp -RL $OLD/$REV/target/aces/models/aircraft/$n $O/$n
  nice -n 10 $PY $W/tools/aircraftfu/convert/acocclusion.py $O/$n > $O/$n.bake.log 2>&1 || { tail -5 $O/$n.bake.log | cut -c1-300; echo "$n: THE BAKE FAILED"; continue; }
  $PY $HERE/greys.py $OLD/$REV/target/aces/models/aircraft/$n $O/$n > $O/$n.greys.txt 2>&1
  tail -1 $O/$n.greys.txt
done
date "+%H:%M all baked"
