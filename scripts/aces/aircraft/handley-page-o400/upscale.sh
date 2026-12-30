#!/bin/bash
set -euo pipefail
S=${ACES_SOURCES:-$HOME/Coding/aces-sources}
HERE=$(cd "$(dirname "$0")/.." && pwd)
for f in "$S"/hp-o400/out-both/*.png; do
    n=$(basename "$f" .png)
    case "$n" in
        texture|alt|asi|turn|interior) m=upscayl-standard-4x ;;
        *) m=ultramix-balanced-4x ;;
    esac
    ${ACES_PYTHON:-python3} -I "$HERE/../../../tools/aircraftfu/convert/upscale.py" "$f" "$S/hp-o400/up/$n.png" "$m"
done
