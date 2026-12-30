#!/bin/bash
# jay.sh: succeeds, and prints it, if a game runs that is not one of the agents', which all have a scratch -w under /private/tmp
for p in $(pgrep -x aces) $(pgrep -x quetoo); do
  c=$(ps -ww -o command= -p $p 2> /dev/null) || continue
  case "$c" in *"-w /private/tmp"*) ;; *) echo "$p $(ps -o ppid= -p $p) $c" | cut -c1-120; found=1;; esac
done
[ -n "$found" ]
