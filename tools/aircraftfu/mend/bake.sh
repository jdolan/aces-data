#!/bin/bash
HERE=$(cd "$(dirname "$0")" && pwd); ROOT=${ACES_DATA:-$(cd "$HERE/../../.." && pwd)}; W=${WORKTREE:-$ROOT}; SCRATCH=${ACES_SCRATCH:-/tmp/aircraftfu}
# bake.sh NAME...: the ambient occlusion of each mended scratch copy (mend/models), by the worktree's acocclusion.py.
# CPU only.
S=$SCRATCH
PY="${PYTHON:-python3} -I -B"
for n in "$@"; do
  date "+%H:%M baking $n"
  nice -n 10 $PY $W/tools/aircraftfu/convert/acocclusion.py $S/mend/models/aircraft/$n > $S/mend/six/$n.bake.txt 2>&1 || { tail -5 $S/mend/six/$n.bake.txt | cut -c1-300; echo "$n: THE BAKE FAILED"; exit 1; }
  tail -1 $S/mend/six/$n.bake.txt | cut -c1-200
  echo "$n: $(grep -l 'acmend.py: mended' $S/mend/models/aircraft/$n/*.obj | wc -l | tr -d ' ') parts marked mended, $(grep -l 'acthin.py: thinned' $S/mend/models/aircraft/$n/*.obj | wc -l | tr -d ' ') thinned"
done
date "+%H:%M baked"
