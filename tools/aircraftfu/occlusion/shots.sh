#!/bin/bash
HERE=$(cd "$(dirname "$0")" && pwd); ROOT=${ACES_DATA:-$(cd "$HERE/../../.." && pwd)}; W=${WORKTREE:-$ROOT}; SCRATCH=${ACES_SCRATCH:-/tmp/aircraftfu}
# shots.sh <label> <data target dir> <aircraft> <team> <spawn> <shot list file>
# The shot list: "name|cfg commands" a line. Refuses if a game is running.
set -u
P=$SCRATCH/pics
Q=$HOME/Coding/quetoo-be12-guns
LABEL=$1 DATA=$2 AIRCRAFT=$3 TEAM=$4 SPAWN=$5 LIST=$6

if pgrep -x quetoo > /dev/null || pgrep -x aces > /dev/null || pgrep -x aces-dedicated > /dev/null; then
  echo "A game is running: not launching"
  exit 2
fi

waits() { for i in $(seq 1 $1); do printf '+wait '; done; }
w() { for i in $(seq 1 $1); do echo wait; done; }

H=$P/home; WD=$P/write-$LABEL; OUT=$P/out-$LABEL
rm -rf "$WD" "$OUT"
mkdir -p "$H" "$WD" "$OUT"
cp "$HOME/Library/Application Support/WickedOldGames/Aces/default/aces.cfg" "$WD/aces.cfg"
cat >> "$WD/aces.cfg" <<CFG
set r_fullscreen "0"
set r_windowWidth "1600"
set r_windowHeight "1000"
set r_framebufferScale "1"
set s_volume "0"
set aircraft "$AIRCRAFT"
set spawn "$SPAWN"
set team "$TEAM"
set cl_headTracking "0"
set cg_drawHud "0"
set cg_thirdPerson "0"
set cg_fov "75"
set r_screenshotFormat "png"
set r_ambientOcclusion "1"
set sv_public "0"
set sv_maxClients "1"
set g_cheats "1"
set g_time "12:00"
set g_season "summer"
set g_rain "0"
set g_clouds "0"
set g_wind "0"
set con_notifyTime "0"
CFG
: > "$OUT/names"
{
  w 200
  while IFS='|' read -r name commands; do
    [ -n "$name" ] || continue
    echo "$commands" | tr ';' '\n'
    w 40; echo r_screenshot; w 8
    echo "$name" >> "$OUT/names"
  done < "$LIST"
  echo quit
} > "$WD/shots.cfg"

HOME=$H CFFIXED_USER_HOME=$H SDL_MAC_BACKGROUND_APP=1 SDL_WINDOW_ACTIVATE_WHEN_SHOWN=0 \
ALSOFT_DRIVERS=null SDL_AUDIO_DRIVER=dummy \
  "$Q/src/main/aces" -p "$DATA" ${OVERRIDE:+-p "$OVERRIDE"} -p "$P/lib" -w "$WD" +set net_port 31007 +set sv_public 0 +set cl_analyticsUrl 0 \
  +game aces +map cappy sortie $(waits 400) +join $(waits 600) +respawn $(waits 300) +respawn $(waits 300) \
  +exec shots.cfg > "$OUT/client.log" 2>&1 &
PID=$!
echo "started $PID"
for t in $(seq 1 240); do kill -0 $PID 2> /dev/null || break; sleep 1; done
if kill -0 $PID 2> /dev/null; then echo "timed out: stopping $PID"; kill $PID; fi
wait $PID 2> /dev/null
echo "exit $?"
n=0
for f in $(find "$WD" -path "*screenshots*" -name "*.png" | sort); do
  n=$((n + 1))
  name=$(sed -n "${n}p" "$OUT/names")
  cp "$f" "$OUT/$name.png"
done
echo "$n shots, $(/usr/bin/grep -a -i -c 'tag not found\|failed to load\|couldn.t load' $OUT/client.log) load warnings"
