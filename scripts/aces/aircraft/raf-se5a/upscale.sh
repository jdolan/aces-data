#!/bin/bash
set -euo pipefail
S=${ACES_SOURCES:-$HOME/Coding/aces-sources}
HERE=$(cd "$(dirname "$0")/.." && pwd)
cd "$S/se5a"
for f in "$S"/se5a/out/*.png; do
    n=$(basename "$f" .png)
    case "$n" in
        interior|panel) m=upscayl-standard-4x ;;
        *) m=upscayl-standard-4x ;;
    esac
    ${ACES_PYTHON:-python3} -I "$HERE/../../../tools/aircraftfu/convert/upscale.py" "$f" "$S/se5a/up/$n.png" "$m"
done
echo done
