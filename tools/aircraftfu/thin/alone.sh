#!/bin/bash
HERE=$(cd "$(dirname "$0")" && pwd); ROOT=${ACES_DATA:-$(cd "$HERE/../../.." && pwd)}; W=${WORKTREE:-$ROOT}; SCRATCH=${ACES_SCRATCH:-/tmp/aircraftfu}
# alone.sh OUT REV NAME...: thins aircraft by acthin.py as it runs now (each part alone, triangles only taken out),
# one at a time, in the worktree, whose folders hold the unthinned models committed at REV; then looks for what shows:
# check.py's pictures and seat.py's against the models of REV in scratch old/REV. Says how long each step took.
# Waits before each aircraft while a game is up. STEPS="thin check seat" names the steps to run (all by default).
W=$W
OLD=$SCRATCH/old
PY="${PYTHON:-python3} -I -B"
T=$ROOT/tools/aircraftfu/thin
O=$1; REV=$2; shift 2
STEPS=${STEPS:-thin check seat}
mkdir -p $O
for n in "$@"; do
  while bash $ROOT/tools/aircraftfu/thin/jay.sh > /dev/null; do sleep 30; done
  B=$OLD/$REV/target/aces/models
  t0=$(date +%s)
  case " $STEPS " in *" thin "*)
    ( cd $W && $PY tools/aircraftfu/convert/acthin.py $n ) > $O/$n.thin.log 2>&1; echo "exit $?" >> $O/$n.thin.log;; esac
  t1=$(date +%s)
  case " $STEPS " in *" check "*)
    ACES_SCRIPTS=$W/tools/aircraftfu/convert $PY $T/check.py $n $B $W/target/aces/models $O/check > $O/$n.check.log 2>&1;; esac
  t2=$(date +%s)
  case " $STEPS " in *" seat "*)
    ACES_SCRIPTS=$W/tools/aircraftfu/convert $PY $T/seat.py $n $B $W/target/aces/models $O/seat > $O/$n.seat.log 2>&1;; esac
  t3=$(date +%s)
  echo "$(date +%H:%M) $n: thinned in $((t1 - t0)) s, checked in $((t2 - t1)) s, from the seat in $((t3 - t2)) s"
  tail -2 $O/$n.thin.log | cut -c1-120
  grep "^  |" $O/$n.check.log $O/$n.seat.log 2> /dev/null | cut -d: -f2- | cut -c1-200
done
echo "$(date +%H:%M) all done"
