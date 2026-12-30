#!/bin/bash
HERE=$(cd "$(dirname "$0")" && pwd); ROOT=${ACES_DATA:-$(cd "$HERE/../../.." && pwd)}; W=${WORKTREE:-$ROOT}; SCRATCH=${ACES_SCRATCH:-/tmp/aircraftfu}
# yield.sh PID: while the chain whose loop is PID lives, its Python jobs (acthin, check.py, seat.py, the crack survey)
# stand still whenever a game of Jay's is up (jay.sh), and go on when none is; never for another agent's.
# Signals only the descendants of PID.
kids() { for c in $(pgrep -P $1); do echo $c; kids $c; done; }
while kill -0 $1 2> /dev/null; do
  if bash $ROOT/tools/aircraftfu/thin/jay.sh > /dev/null; then sig=STOP; else sig=CONT; fi
  for p in $(kids $1); do
    case "$(ps -o comm= -p $p 2> /dev/null)" in
      *ython*) kill -$sig $p 2> /dev/null ;;
    esac
  done
  sleep 10
done
date "+%H:%M the chain is gone"
