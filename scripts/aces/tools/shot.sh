#!/bin/bash
# shot.sh <out dir> <label> <data root> <aircraft> "[/livery] yaw pitch zoom" ...
# Screenshots from the game's own aircraft viewer: <out dir>/<label>-01.jpg and so on, in the order given. macOS only.
# <data root> is a checkout's target/ directory, or - for the installed data.
# A view that starts with "/name " shows that livery. Yaw 0 is head on, 90 the right side; zoom below 1 is closer.
# It refuses while the user plays (a game without -w /private/tmp), waits for a turn (six viewers at a time), and
# gives the game a scratch write directory holding copies of the aircraft's .mat files, so that nothing can be saved to
# real data. An install, or a run that is timed, takes all six turns: /private/tmp/aces-viewer.lock, .lock2 to .lock6.
# It drives the game with drive.c, which it builds into build/tools/ when that is missing or older than the source.
# ACES_BIN names the game, if it is not the aces on PATH.
T=$(cd "$(dirname "$0")" && pwd); REPO=$(cd "$T/../../.." && pwd); O=$1; L=$2; P=$3; AC=$4; shift 4
ACES=${ACES_BIN:-$(command -v aces)}; [ -x "$ACES" ] || { echo "no aces on PATH: set ACES_BIN"; exit 1; }
# a game that is closing has no command line, or "(aces)": that isn't the user
jay() { for g in $(pgrep -x aces) $(pgrep -x quetoo); do case "$(ps -ww -o command= -p $g)" in ""|"("*|*"-w /private/tmp"*) ;; *) return 0;; esac; done; return 1; }
jay && { echo "a game of the user's is running: not launching"; exit 1; }
DRIVE=$REPO/build/tools/drive.dylib
if [ ! -f "$DRIVE" ] || [ "$T/drive.c" -nt "$DRIVE" ]; then
  mkdir -p "$(dirname "$DRIVE")"
  cc -dynamiclib -O2 -o "$DRIVE" "$T/drive.c" $(PKG_CONFIG_PATH=/usr/local/lib/pkgconfig pkg-config --cflags --libs sdl3) || exit 1
fi
LOCK=
for i in $(seq 1 1800); do
  for n in "" 2 3 4 5 6; do
    l=/private/tmp/aces-viewer.lock$n
    [ -n "$(find $l -maxdepth 0 -mmin +5 2>/dev/null)" ] && rmdir $l
    mkdir $l 2>/dev/null && { LOCK=$l; PORT=310${n:-1}7; break 2; }
  done
  sleep 1
done
[ -n "$LOCK" ] || { echo "no viewer free after 30 minutes"; exit 1; }
trap 'rmdir $LOCK 2>/dev/null; rm -rf "$W"' EXIT
mkdir -p "$O"; O=$(cd "$O" && pwd)
W=$(mktemp -d /private/tmp/aces-shot.XXXXXX); mkdir -p "$W/home"
ROOT=$P; [ "$P" = - ] && ROOT=/usr/local/share/quetoo
for d in "$ROOT/aces/models/aircraft/$AC"; do mkdir -p "$W/aces/models/aircraft/$AC"; cp "$d"/*.mat "$W/aces/models/aircraft/$AC/" 2>/dev/null; done
# the pictures take the renderer's settings from the user's own config, but for the window
{ grep -E '^set r_' "$HOME/Library/Application Support/WickedOldGames/Aces/default/aces.cfg" 2>/dev/null | grep -vE 'r_fullscreen|r_window|r_width|r_height|r_swapInterval|r_drawStats|r_display|r_textureCompression'
  echo 'set r_fullscreen "0"'; echo 'set r_windowWidth "1920"'; echo 'set r_windowHeight "1080"'; echo 'set s_volume "0"'; } > "$W/aces.cfg"
{ echo "sleep 7000"
  for v in "$@"; do
    case "$v" in /*) livery=${v%% *}; view=${v#* };; *) livery=; view=$v;; esac
    [ "$livery" = /default ] && livery=
    echo "cmd viewModel aircraft/$AC$livery $view"; echo "sleep 2200"; echo "cmd r_screenshot"; echo "sleep 1300"
  done
  echo "cmd quit"; } > "$W/drive.txt"
LIB=(); [ "$P" != - ] && LIB=(-p "$P")
# the game compresses a material's textures at first load and keeps them in the write directory, which is new for
# every run: without compression nothing is redone or left behind, and the pictures are the same
# a busy machine drops a picture now and then, and every later one would take the wrong name: count them, and try again
for try in 1 2 3; do
rm -rf "$W"/aces/screenshots "$W"/screenshots "$W"/default/screenshots
jay && { echo "a game of the user's is running: not launching"; exit 1; }
HOME=$W/home CFFIXED_USER_HOME=$W/home SDL_MAC_BACKGROUND_APP=1 SDL_WINDOW_ACTIVATE_WHEN_SHOWN=0 ALSOFT_DRIVERS=null SDL_AUDIO_DRIVER=dummy \
  DRIVE_SCRIPT="$W/drive.txt" DYLD_INSERT_LIBRARIES=$DRIVE \
  "$ACES" "${LIB[@]}" -w "$W" +set net_port $PORT +set sv_public 0 +set cl_analyticsUrl 0 +set r_textureCompression 0 > "$W/run.log" 2>&1 &
p=$!
for i in $(seq 1 $((80 + 10 * $#))); do kill -0 $p 2>/dev/null || break; sleep 0.5; done
kill -0 $p 2>/dev/null && { echo "stopping my game $p"; kill $p; }
wait $p 2>/dev/null
n=$(find "$W" -name '*.jpg' -path '*screenshots*' | wc -l | tr -d ' ')
[ "$n" = "$#" ] && break
echo "took $n of $# pictures: trying again" >&2
done
[ "$n" = "$#" ] || { echo "only $n of $# pictures after three tries: kept none, as their numbers would be wrong" >&2; exit 1; }
i=0; for f in $(find "$W" -name '*.jpg' -path '*screenshots*' | sort); do i=$((i+1)); n=$(printf "%02d" $i); cp "$f" "$O/$L-$n.jpg"; echo "$O/$L-$n.jpg"; done
sed -E 's/\x1b\[[0-9;]*m//g; s/\^[0-9]//g' "$W/run.log" | grep -aiE 'warn|failed|not found' | grep -v 'Selector::spec' | head -8
