#!/bin/sh
# Assemble the FM1 Launchkey firmware patches.
# Run before tools/build_fm1_fw.py whenever a .S file changes.
set -e
cd "$(dirname "$0")"
CC="arm-none-eabi-gcc -c -mcpu=cortex-m4 -mthumb"
$CC fm1_init.S -o fm1_init.o
arm-none-eabi-ld -T fm1_init.ld fm1_init.o -o fm1_init.elf
for s in press init init2; do arm-none-eabi-objcopy -O binary -j .${s} fm1_init.elf ${s}.bin; done
rm -f bank.bin  # no longer separate

# Hybrid (Neptune NPF + FM-1). btn_press is read from Neptune's linked ELF, never hardcoded.
# the Neptune Groovebox checkout (github.com/chchatham/neptune-groovebox): $NEPTUNE_DIR, or a sibling folder
NEPTUNE="${NEPTUNE_DIR:-}"
for d in ../../NeptuneSoftSynth ../../neptune-groovebox; do
    if [ -z "$NEPTUNE" ] && [ -d "$d/tools" ]; then NEPTUNE="$d"; fi
done
[ -n "$NEPTUNE" ] || { echo "Neptune Groovebox checkout not found: clone it next to this folder or set NEPTUNE_DIR" >&2; exit 1; }
BTN_PRESS=0x$(arm-none-eabi-nm "$NEPTUNE/neptune-patches/ccbtn.elf" | awk '$3 == "btn_press" {print $1}')
[ "$BTN_PRESS" != "0x" ] || { echo "btn_press not found in Neptune ccbtn.elf" >&2; exit 1; }
$CC hybrid.S -o hybrid.o
arm-none-eabi-ld --defsym BTN_PRESS=$BTN_PRESS -T hybrid.ld hybrid.o -o hybrid.elf
arm-none-eabi-objcopy -O binary -j .hyb hybrid.elf hyb.bin
# HY3: the continuous pressure rainbow, in the place of Neptune's pad_value (max 86 bytes).
$CC rainbow.S -o rainbow.o
arm-none-eabi-ld -T rainbow.ld rainbow.o -o rainbow.elf
arm-none-eabi-objcopy -O binary -j .pat2 rainbow.elf rainbow.bin
echo "Section sizes:"
ls -l *.bin 2>/dev/null | awk '{print "  " $5 " bytes: " $9}'
echo "Symbols:"
arm-none-eabi-nm fm1_init.elf | sort
echo "Hybrid symbols:"
arm-none-eabi-nm hybrid.elf | sort
