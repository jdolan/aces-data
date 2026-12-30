#!/bin/bash
set -euo pipefail
S=${ACES_SOURCES:-$HOME/Coding/aces-sources}
HERE=$(cd "$(dirname "$0")/.." && pwd)
for f in "$S"/sva5/out/*.png; do
    ${ACES_PYTHON:-python3} -I "$HERE/../../../tools/aircraftfu/convert/upscale.py" "$f" "$S/sva5/up/$(basename "$f")" upscayl-standard-4x
done
