#!/bin/bash
HERE=$(cd "$(dirname "$0")" && pwd); ROOT=${ACES_DATA:-$(cd "$HERE/../../.." && pwd)}; W=${WORKTREE:-$ROOT}; SCRATCH=${ACES_SCRATCH:-/tmp/aircraftfu}
# again.sh OUT REV NAME...: thins aircraft anew from their unthinned models of scratch old/REV, in the worktree, by
# acthin.py as it is now, and says what that gives beside what is committed. Waits before each while a game is up;
# run yield.sh on its pid beside it. REV must be the last commit of the aircraft's models before their thinning, any
# later bake included: superset.py says if it was not.
W=$W
OLD=$SCRATCH/old
PY="${PYTHON:-python3} -I -B"
O=$1; REV=$2; shift 2
mkdir -p $O
count() { awk '/^f /{n+=NF-3} END{print n+0}' "$@"; }
for n in "$@"; do
  while bash $ROOT/tools/aircraftfu/thin/jay.sh > /dev/null; do sleep 30; done
  D=$W/target/aces/models/aircraft/$n
  B=$OLD/$REV/target/aces/models/aircraft/$n
  marked=$(grep -l "acthin.py: thinned" $B/*.obj | wc -l | tr -d ' ')
  [ $marked = 0 ] || echo "$n: $marked of its parts are thinned already in $REV, and stay as they are"
  now=$(count $D/*.obj)
  for f in $D/*.obj; do [ -e $B/$(basename $f) ] || echo "$n: $(basename $f) is not in $REV"; done
  cp $B/*.obj $D/
  t=$(date +%s)
  ( cd $W && $PY tools/aircraftfu/convert/acthin.py $n ) > $O/$n.thin.log 2>&1 || echo "$n: THIN FAILED"
  echo "$(date +%H:%M) $n: $(count $B/*.obj) unthinned, $now as committed, $(count $D/*.obj) now, $(( $(date +%s) - t )) s; beside it: $(grep -oE 'from [0-9]+ places beside it, which found [0-9, ]+' $O/$n.thin.log | sed -E 's/from ([0-9]+) places beside it, which found/\1 places:/' | tr '\n' ';')"
  # KEEP=DIR: what was made goes there, and the committed models come back: the older thirteen, for putback.py
  if [ -n "${KEEP:-}" ]; then mkdir -p $KEEP/$n && cp $D/*.obj $KEEP/$n/ && git -C $W checkout HEAD -- target/aces/models/aircraft/$n; fi
done
echo "$(date +%H:%M) all done"
