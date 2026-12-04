#!/bin/bash
# Flash the hybrid firmware (Neptune NPF + FM-1) to the Launchkey. Hands-free, about 30 seconds.
# Do not touch any Launchkey control while it runs. Usage: ./tools/flash_hybrid.sh [TAG]
set -e
cd "$(dirname "$0")/.."
TAG="${1:-HY6}"
# the Neptune Groovebox checkout (github.com/chchatham/neptune-groovebox): $NEPTUNE_DIR, or a sibling folder
NEPTUNE="${NEPTUNE_DIR:-}"
for d in ../NeptuneSoftSynth ../neptune-groovebox; do
    if [ -z "$NEPTUNE" ] && [ -d "$d/tools" ]; then NEPTUNE="$d"; fi
done
[ -n "$NEPTUNE" ] || { echo "Neptune Groovebox checkout not found: clone it next to this folder or set NEPTUNE_DIR" >&2; exit 1; }
if pgrep -f "Neptune Groovebox.app" >/dev/null; then
    echo "ERROR: Neptune Groovebox is running and using the Launchkey. Quit it first." >&2
    exit 1
fi
# the tunnel service uses the Launchkey: it stands aside for the flash, and comes back whatever happens
tools/tunnel/tunnel.sh pause >/dev/null 2>&1 || true
trap 'tools/tunnel/tunnel.sh resume >/dev/null 2>&1 || true' EXIT
.venv/bin/python -u -I "$NEPTUNE/tools/flash_confirmed.py" "firmware/hybrid-fw-${TAG}.syx" --wait 16 --retries 3
echo "Waiting 12 seconds for the Launchkey to install and restart..."
sleep 12
ioreg -l -w0 | grep -o 'Launchkey Mini MK4 25 [A-Z0-9]\{3\}"' | sort -u
