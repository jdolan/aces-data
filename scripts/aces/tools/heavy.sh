#!/bin/bash
# heavy.sh <command> [arguments ...]
# Runs a heavy job (acsurfaces.py build, acdetail.py build, an upscale) when one of twelve turns is free, so that many
# aircraft polished at once don't run the machine out of memory. First come, first served. It waits as long as it takes,
# says so, and returns the command's own status. A turn, or a place in the queue, whose owner has died is given up.
# HEAVY_TURNS sets how many run at once (12).
[ $# -gt 0 ] || { sed -n '2,6p' "$0" | sed 's/^# //'; exit 1; }
TURNS=${HEAVY_TURNS:-12}; LOCK=; said=; Q=/private/tmp/aces-heavy.queue
mkdir -p "$Q"; TICKET=$Q/$(date +%s).$$; : > "$TICKET"
trap 'rm -f "$TICKET"; [ -n "$LOCK" ] && { rm -f "$LOCK/pid"; rmdir "$LOCK" 2>/dev/null; }' EXIT
trap 'exit 130' INT TERM
while [ -z "$LOCK" ]; do
  first=
  for t in $(ls "$Q" | sort -t. -k1,1n -k2,2n); do
    if kill -0 "${t##*.}" 2>/dev/null; then first=$t; break; fi
    rm -f "$Q/$t"
  done
  if [ "$first" = "${TICKET##*/}" ]; then
    for n in $(seq 1 "$TURNS"); do
      l=/private/tmp/aces-heavy.lock$n
      if mkdir "$l" 2>/dev/null; then echo $$ > "$l/pid"; LOCK=$l; break; fi
      owner=$(cat "$l/pid" 2>/dev/null)
      if [ -n "$owner" ] && ! kill -0 "$owner" 2>/dev/null; then rm -f "$l/pid"; rmdir "$l" 2>/dev/null; fi
    done
  fi
  [ -n "$LOCK" ] && break
  [ -z "$said" ] && { echo "heavy.sh: waiting for one of $TURNS turns, after $(ls "$Q" | awk -v me="${TICKET##*/}" '$0 != me' | wc -l | tr -d ' ') others" >&2; said=1; }
  sleep 2
done
rm -f "$TICKET"
"$@"
