#!/bin/bash
# Hybrid firmware (Neptune NPF + FM-1) deployment pipeline.
# 1. Assemble patches
# 2. Build firmware .syx
# 3. Flash to Launchkey
# 4. Verify patches via debug SysEx
# 5. Test with FM-1 (forward mode)
#
# Usage: ./tools/deploy.sh [TAG]
set -e
cd "$(dirname "$0")/.."

TAG="${1:-HY2}"
VENV=".venv/bin/activate"
# the Neptune Groovebox checkout (github.com/chchatham/neptune-groovebox): $NEPTUNE_DIR, or a sibling folder
NEPTUNE="${NEPTUNE_DIR:-}"
for d in ../NeptuneSoftSynth ../neptune-groovebox; do
    if [ -z "$NEPTUNE" ] && [ -d "$d/tools" ]; then NEPTUNE="$d"; fi
done
[ -n "$NEPTUNE" ] || { echo "Neptune Groovebox checkout not found: clone it next to this folder or set NEPTUNE_DIR" >&2; exit 1; }

echo "=== Step 1: Assemble patches ==="
cd patches && ./build.sh && cd ..

echo ""
echo "=== Step 2: Build firmware ==="
source "$VENV"
python tools/build_hybrid_fw.py "$TAG"

echo ""
echo "=== Step 3: Flash firmware ==="
# The Neptune app drives the same Launchkey; flashing under it takes its controller away.
if pgrep -f "Neptune Groovebox.app" >/dev/null; then
    echo "ERROR: Neptune Groovebox is running and using the Launchkey. Quit it first." >&2
    exit 1
fi
echo "Flashing firmware/hybrid-fw-${TAG}.syx..."
python "$NEPTUNE/tools/flash_confirmed.py" "firmware/hybrid-fw-${TAG}.syx" --wait 16 --retries 3

echo ""
echo "=== Step 4: Verify patches ==="
# MIDI tools opened within ~10 s of a flash can hang (firmware rules): wait, then prove
# the new build is running by its USB tag before calling into it.
echo "Waiting 12 seconds for the Launchkey to install and boot..."
sleep 12
if ! ioreg -l -w0 | grep -q "Launchkey Mini MK4 25 ${TAG}\""; then
    echo "ERROR: USB tag ${TAG} not found; the new build is not running. Not verifying." >&2
    exit 1
fi
echo "Calling fm1_init + remap_encoders via debug SysEx (--trigger)..."
python tools/verify_patches.py --trigger

echo ""
echo "=== Step 5: Closed-loop test (simulated Up/Down and encoder turns) ==="
python -u tools/test_hybrid.py
