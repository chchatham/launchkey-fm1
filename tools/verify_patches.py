#!/usr/bin/env python3
"""
Verify the FM-1 side of the hybrid firmware after flashing (Neptune app must be closed:
the FM-1 functions only act while the Launchkey is NOT in DAW mode).

Uses the debug SysEx (nepdbg protocol) to peek at RAM and verify:
1. The running build is the hybrid (USB tag) - refuses to call into any other build
2. Encoder mapping words contain the right CC numbers, for all three banks
3. Feature settings are correct (keys channel, pad aftertouch, MIDI clock)

Run this after flashing and before disconnecting from the Mac.

Usage:
    python tools/verify_patches.py
    python tools/verify_patches.py --trigger  # call fm1_init + remap_encoders before verifying
"""
import argparse
import sys
import time

import mido

from fm1_config import (
    BANK_CCS, BANK_NAMES, BUILD_TAG, ENCODER_BASE_ADDR, FEATURE_DEFAULTS, FEATURE_NV_VALUES,
    FM1_STATE_ADDR, PEEK32_ADDR, find_midi_port, fm1_symbol, running_build_tag,
)


def _enc(v):
    return [(v >> s) & 0x7F for s in (28, 21, 14, 7, 0)]


def _dec(data):
    v = 0
    for x in data:
        v = (v << 7) | x
    return v & 0xFFFFFFFF


def debug_call(midi_out, midi_in, addr, a0=0, a1=0, timeout=2.0):
    while midi_in.poll() is not None:
        pass
    midi_out.send(mido.Message('sysex',
                               data=[0x00, 0x20, 0x29, 0x00, 0x7D]
                                    + _enc(addr | 1) + _enc(a0) + _enc(a1)))
    end = time.time() + timeout
    while time.time() < end:
        for m in midi_in.iter_pending():
            if (m.type == 'sysex' and len(m.data) == 10
                    and list(m.data[:5]) == [0, 0x20, 0x29, 0, 0x7D]):
                return _dec(m.data[5:10])
        time.sleep(0.01)
    return None


def peek32(midi_out, midi_in, addr):
    return debug_call(midi_out, midi_in, PEEK32_ADDR, addr)


def verify_bank(midi_out, midi_in, bank, expected_ccs):
    """Verify all 8 encoder mapping words match expected CCs for a bank."""
    all_ok = True
    for i in range(8):
        addr = ENCODER_BASE_ADDR + i * 4
        val = peek32(midi_out, midi_in, addr)
        if val is None:
            print(f"  Encoder {i}: TIMEOUT")
            all_ok = False
            continue
        cc = val & 0xFFFF
        if cc != expected_ccs[i]:
            print(f"  Encoder {i}: CC {cc} WRONG (expected {expected_ccs[i]})")
            all_ok = False
    return all_ok


def main():
    parser = argparse.ArgumentParser(description="Verify FM1 firmware patches via debug SysEx")
    parser.add_argument("--trigger", action="store_true",
                        help="Call fm1_init directly via debug SysEx before verifying")
    args = parser.parse_args()

    # The debug command calls raw addresses. On any other build (stock, Neptune) the FM1
    # addresses hold different code, and calling them would crash the device.
    tag = running_build_tag()
    if tag != BUILD_TAG:
        print(f"ERROR: running build tag is {tag!r}, expected {BUILD_TAG!r}. Not calling into it.")
        sys.exit(1)
    fm1_init, fm1_bank, remap = (fm1_symbol(n) for n in ("fm1_init", "fm1_bank", "remap_encoders"))

    midi_out_name = find_midi_port("Launchkey", "output", kind="MIDI")
    midi_in_name = find_midi_port("Launchkey", "input", kind="MIDI")
    if not midi_out_name or not midi_in_name:
        print("ERROR: Launchkey MIDI port not found")
        sys.exit(1)

    print(f"MIDI Out: {midi_out_name}")
    print(f"MIDI In:  {midi_in_name}")

    errors = 0
    with mido.open_output(midi_out_name) as midi_out, \
         mido.open_input(midi_in_name) as midi_in:

        print("\n--- Testing debug SysEx ---")
        result = peek32(midi_out, midi_in, ENCODER_BASE_ADDR)
        if result is None:
            print("ERROR: Debug SysEx not responding.")
            print("       (Try pressing a key/pad on the Launchkey first)")
            sys.exit(1)
        print(f"  Debug SysEx working. Encoder 1 mapping word: {result:#010x}")
        if (result >> 16) & 0xFF != 0x10:
            print("ERROR: encoder mapping class is not 0x10: the Launchkey is in DAW mode")
            print("       (Neptune app connected?). The FM-1 functions are inactive by design.")
            sys.exit(1)

        if args.trigger:
            print("\n--- Triggering fm1_init via debug SysEx ---")
            for name, addr in (("fm1_init", fm1_init), ("remap_encoders", remap)):
                if debug_call(midi_out, midi_in, addr) is None:
                    print(f"  ERROR: {name} call timed out")
                    errors += 1
                else:
                    print(f"  {name} called")
            time.sleep(0.5)

        print("\n--- Checking encoder mapping words (bank 0) ---")
        if not verify_bank(midi_out, midi_in, 0, BANK_CCS[0]):
            errors += 1
        else:
            cls = (peek32(midi_out, midi_in, ENCODER_BASE_ADDR) >> 16) & 0xFF
            valid = (peek32(midi_out, midi_in, ENCODER_BASE_ADDR) >> 29) & 0x7
            print(f"  Bank 0 ({BANK_NAMES[0]}) mapping words: OK (class=0x{cls:02X}, valid={valid})")

        print("\n--- Checking feature settings ---")
        for cc, want in FEATURE_DEFAULTS.items():
            word = peek32(midi_out, midi_in, (FEATURE_NV_VALUES + cc) & ~3)
            got = None if word is None else (word >> (8 * ((FEATURE_NV_VALUES + cc) & 3))) & 0x7F
            if got == want:
                print(f"  feature {cc:#04x} = {got}  OK")
            else:
                print(f"  feature {cc:#04x} = {got}, expected {want} (init runs on the first press; use --trigger)")
                errors += 1

        state = peek32(midi_out, midi_in, FM1_STATE_ADDR)
        if state is None or (state >> 8) & 0xFF != 0:
            print(f"  state word {state}: bank is not 0; bank checks below start from the wrong bank")
            errors += 1

        print("\n--- Checking bank switching ---")
        for bank in range(1, len(BANK_CCS)):
            print(f"  Advancing to bank {bank} ({BANK_NAMES[bank]})...")
            debug_call(midi_out, midi_in, fm1_bank, 0x22)
            time.sleep(0.3)
            if verify_bank(midi_out, midi_in, bank, BANK_CCS[bank]):
                print(f"  Bank {bank} ({BANK_NAMES[bank]}) mapping words: OK")
            else:
                errors += 1

        print("  Resetting to bank 0...")
        debug_call(midi_out, midi_in, fm1_bank, 0x22)
        time.sleep(0.3)
        val = peek32(midi_out, midi_in, ENCODER_BASE_ADDR)
        if val is not None and (val & 0xFFFF) == BANK_CCS[0][0]:
            print(f"  Bank 0 ({BANK_NAMES[0]}) restored: OK")
        else:
            print(f"  Bank 0 restore FAILED (got {val:#010x})" if val else "  TIMEOUT")
            errors += 1

    print(f"\n{'='*50}")
    if errors == 0:
        print("ALL CHECKS PASSED.")
        print("The firmware is verified and ready for standalone connection.")
        print("\nNext steps:")
        print("  1. Run: python tools/verify_fw.py --forward")
        print("     (turn encoders → confirm FM-1 receives CC 16-23)")
        print("  2. Only then: connect Launchkey USB-C → FM-1 USB HOST with power splitter")
    else:
        print(f"{errors} CHECK(S) FAILED.")
        print("Fix the issues before attempting standalone connection.")
    return errors


if __name__ == "__main__":
    sys.exit(main())
