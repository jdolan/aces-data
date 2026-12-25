#!/bin/bash
# photo.sh <url> <file>: downloads one photograph, in a queue for each site that every session shares: one at a time, some
# seconds apart. When a site asks us to wait, nobody asks it again until then: this says until when, and returns 2 at once,
# so go on with another site, or with the work, and try again later. Other sites have queues of their own.
# For Commons: https://commons.wikimedia.org/wiki/Special:FilePath/<file name, URL-quoted>?width=1280
[ $# -eq 2 ] || { sed -n '2,5p' "$0" | sed 's/^# //'; exit 1; }
mkdir -p "$(dirname "$2")"
h=$(echo "$1" | sed -E 's,^[a-z]+://([^/:]+).*,\1,'); gap=2
case "$h" in *wikimedia.org|*wikipedia.org) l=/private/tmp/aces-photo.lock; u=/private/tmp/aces-photo.until; gap=6;;
  *) l=/private/tmp/aces-photo.$h.lock; u=/private/tmp/aces-photo.$h.until;; esac
cool() { t=$(cat $u 2>/dev/null); [ -n "$t" ] && [ "$t" -gt "$(date +%s)" ] && { echo "$h asks us to wait until $(date -r $t +%H:%M). Use another site meanwhile, and try this again after that: $1" >&2; exit 2; }; }
cool "$1"
while ! mkdir $l 2>/dev/null; do cool "$1"; o=$(cat $l/pid 2>/dev/null); [ -n "$o" ] && ! kill -0 $o 2>/dev/null && { rm -f $l/pid; rmdir $l 2>/dev/null; }; sleep 1; done
echo $$ > $l/pid; hd=$(mktemp /private/tmp/aces-photo-h.XXXXXX)
trap 'rm -f $l/pid $hd; rmdir $l 2>/dev/null' EXIT; trap 'exit 130' INT TERM
cool "$1"
c=$(curl -sL -A "photo-viewer/1.0" --max-time 60 -D $hd -o "$2" -w '%{http_code}' "$1"); sleep $gap
if [ "$c" = 200 ]; then
  file -b --mime-type "$2" | grep -q '^image/' && { echo "$2"; exit 0; }
  echo "not a picture: $1" >&2; rm -f "$2"; exit 1
fi
rm -f "$2"
if [ "$c" = 429 ] || [ "$c" = 503 ]; then
  w=$(tr -d '\r' < $hd | sed -n 's/^[Rr]etry-[Aa]fter: *\([0-9][0-9]*\)$/\1/p' | tail -1); echo $(($(date +%s) + ${w:-120} + 5)) > $u; cool "$1"
fi
echo "HTTP $c: $1" >&2; exit 1
