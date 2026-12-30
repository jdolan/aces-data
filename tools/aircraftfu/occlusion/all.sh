#!/bin/bash
HERE=$(cd "$(dirname "$0")" && pwd); ROOT=${ACES_DATA:-$(cd "$HERE/../../.." && pwd)}; W=${WORKTREE:-$ROOT}; SCRATCH=${ACES_SCRATCH:-/tmp/aircraftfu}
# Every pair, before (the main data, unbaked) and after (mine), one launch at a time.
P=$SCRATCH/pics
for k in before after; do
  D=$HOME/Coding/aces-data/target
  [ $k = after ] && D=$HOME/Coding/aces-data-pilot-tint/target
  bash $P/shots.sh camel-$k $D sopwith-camel Entente Bertangles $P/cockpit.shots
  bash $P/shots.sh d3-$k $D albatros-d3 "Central Powers" Cappy $P/cockpit.shots
  bash $P/shots.sh se5a-$k $D raf-se5a Entente Bertangles $P/cockpit.shots
  bash $P/shots.sh below-$k $D sopwith-camel Entente "Air start near Chuignes" $P/below.shots
  bash $P/shots.sh build-$k $D sopwith-camel Entente Bertangles $P/build.shots
  OVERRIDE=$P/meshtree bash $P/shots.sh flora-$k $D sopwith-camel Entente Bertangles $P/flora.shots
done
