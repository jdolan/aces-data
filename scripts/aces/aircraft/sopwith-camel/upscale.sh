#!/bin/bash
set -euo pipefail
S=${ACES_SOURCES:-$HOME/Coding/aces-sources}
HERE=$(cd "$(dirname "$0")/.." && pwd)
cd "$S"
for f in "$S"/camel-out/*.png; do
    n=$(basename "$f" .png)
    case "$n" in
        palette) continue ;;
        camel_*|asi*|camel-psi|camel-tacho*|comp*|markvaaltimeter|mkv_face|panel-shot|quadrant) m=upscayl-standard-4x ;;
        *) m=ultramix-balanced-4x ;;
    esac
    ${ACES_PYTHON:-python3} -I "$HERE/../../../tools/aircraftfu/convert/upscale.py" "$f" "$S/camel/up/$n.png" "$m"
done
"${ACES_PYTHON:-python3}" -I "$HERE/sopwith-camel/aluminium_nose.py"    # the cowl and nose, brushed aluminium
