#!/usr/bin/env python3
"""
Probe the FM-1 (JIANT firmware) MIDI implementation.

Sends test messages to verify which CCs, notes, and program changes the FM-1 responds to.
Run with both devices connected to the Mac. Watch the FM-1's display for parameter changes.

Usage:
    python tools/probe_fm1.py                  # run all tests
    python tools/probe_fm1.py --test notes     # just test note playback
    python tools/probe_fm1.py --test cc        # just test CC reception
    python tools/probe_fm1.py --test pc        # just test program change
    python tools/probe_fm1.py --test encoder   # test engine encoder CCs 16-23
    python tools/probe_fm1.py --list           # just list MIDI ports
"""
import argparse
import sys
import time

import mido


from fm1_config import find_midi_port


def wait(seconds=0.3):
    time.sleep(seconds)


def test_notes(port):
    """Send a few notes to verify the FM-1 plays them."""
    print("\n--- Note Test ---")
    print("Sending notes on channel 1. You should hear the FM-1 play.")

    notes = [60, 64, 67, 72]  # C major chord arpeggio
    for note in notes:
        print(f"  Note On: {note} (velocity 100)")
        port.send(mido.Message("note_on", channel=0, note=note, velocity=100))
        wait(0.4)
        port.send(mido.Message("note_off", channel=0, note=note, velocity=0))
        wait(0.1)

    print("  Chord: C E G (simultaneous)")
    for note in [60, 64, 67]:
        port.send(mido.Message("note_on", channel=0, note=note, velocity=80))
    wait(0.8)
    for note in [60, 64, 67]:
        port.send(mido.Message("note_off", channel=0, note=note, velocity=0))

    print("  Done. Did the FM-1 play notes?")


def test_cc(port):
    """Send fixed CCs to verify the FM-1 responds."""
    print("\n--- CC Test ---")
    print("Sending CCs on channel 1. Watch the FM-1 display for parameter changes.")

    test_ccs = [
        (7, "LEVEL (volume)", 64, 100, 64),
        (10, "PAN", 0, 127, 64),
        (73, "ATK (attack)", 0, 80, 0),
        (72, "REL (release)", 0, 80, 0),
        (75, "DEC (decay)", 0, 80, 0),
        (105, "SUS level", 0, 80, 0),
        (102, "FCUT (filter cutoff)", 0, 127, 64),
        (103, "FRES (filter resonance)", 0, 60, 0),
        (91, "REV send", 0, 60, 0),
        (93, "CHORUS send", 0, 60, 0),
        (94, "DLY send", 0, 60, 0),
        (104, "DIST drive", 0, 40, 0),
    ]

    for cc, name, val1, val2, reset_val in test_ccs:
        print(f"  CC {cc:3d} ({name}): {val1} → {val2}")
        port.send(mido.Message("control_change", channel=0, control=cc, value=val1))
        wait(0.3)
        port.send(mido.Message("control_change", channel=0, control=cc, value=val2))
        wait(0.5)
        port.send(mido.Message("control_change", channel=0, control=cc, value=reset_val))
        wait(0.2)

    print("  Done. Did the FM-1 display show parameter changes?")


def test_engine_ccs(port):
    """Send engine CCs 16-23 (E1-E8). These are the ones our encoders will send."""
    print("\n--- Engine Encoder CC Test (CC 16-23) ---")
    print("These are the CCs the Launchkey encoders will send after firmware patching.")
    print("Watch the FM-1's EDIT screen for knob movement.")

    for cc in range(16, 24):
        name = f"E{cc - 15}"
        print(f"  CC {cc} ({name}): sweep 0 → 64 → 127 → 64")
        for val in [0, 32, 64, 96, 127, 64]:
            port.send(mido.Message("control_change", channel=0, control=cc, value=val))
            wait(0.15)
        wait(0.3)

    print("  Done. Did the FM-1 show engine parameter changes on the EDIT screen?")


def test_program_change(port):
    """Send program change messages."""
    print("\n--- Program Change Test ---")
    print("Sending PC on channel 1. The FM-1 should switch presets.")
    print("WARNING: This will change the current preset!")

    current_input = input("  Press Enter to proceed (or 'skip' to skip): ")
    if current_input.strip().lower() == "skip":
        print("  Skipped.")
        return

    print(f"  PC 0 (preset 1)")
    port.send(mido.Message("program_change", channel=0, program=0))
    wait(1.0)

    print(f"  PC 1 (preset 2)")
    port.send(mido.Message("program_change", channel=0, program=1))
    wait(1.0)

    print(f"  PC 0 (back to preset 1)")
    port.send(mido.Message("program_change", channel=0, program=0))

    print("  Done. Did the FM-1 switch presets?")


def test_mod_sources(port):
    """Test MIDI mod sources: mod wheel (CC1), aftertouch, expression (CC11)."""
    print("\n--- MOD Source Test ---")

    up_sweep = list(range(0, 128, 8)) + [127]
    down_sweep = list(range(127, -1, -8)) + [0]

    print("  CC 1 (Mod Wheel / MODW): sweep 0 → 127 → 0")
    for val in up_sweep:
        port.send(mido.Message("control_change", channel=0, control=1, value=val))
        wait(0.03)
    for val in down_sweep:
        port.send(mido.Message("control_change", channel=0, control=1, value=val))
        wait(0.03)
    wait(0.2)

    print("  Channel Aftertouch: sweep 0 → 127 → 0")
    for val in up_sweep:
        port.send(mido.Message("aftertouch", channel=0, value=val))
        wait(0.03)
    for val in down_sweep:
        port.send(mido.Message("aftertouch", channel=0, value=val))
        wait(0.03)
    wait(0.2)

    print("  CC 11 (Expression / EXPR): sweep 0 → 127 → 0")
    for val in up_sweep:
        port.send(mido.Message("control_change", channel=0, control=11, value=val))
        wait(0.03)
    for val in down_sweep:
        port.send(mido.Message("control_change", channel=0, control=11, value=val))
        wait(0.03)

    print("  Done. If a MOD destination is routed, you should have heard modulation.")


def test_pitch_bend(port):
    """Test pitch bend."""
    print("\n--- Pitch Bend Test ---")
    print("  Sweeping pitch bend up then down then center")
    for val in range(0, 16384, 512):
        port.send(mido.Message("pitchwheel", channel=0, pitch=val - 8192))
        wait(0.02)
    for val in range(16383, -1, -512):
        port.send(mido.Message("pitchwheel", channel=0, pitch=val - 8192))
        wait(0.02)
    port.send(mido.Message("pitchwheel", channel=0, pitch=0))
    print("  Done. Did you hear the pitch bend?")


def list_ports():
    """List all MIDI ports."""
    print("=== MIDI Output Ports ===")
    for n in sorted(mido.get_output_names()):
        marker = " <-- FM-1" if ("FM-1" in n or "FM1" in n) else ""
        marker = " <-- Launchkey" if "Launchkey" in n else marker
        print(f"  {n}{marker}")
    print("\n=== MIDI Input Ports ===")
    for n in sorted(mido.get_input_names()):
        marker = " <-- FM-1" if ("FM-1" in n or "FM1" in n) else ""
        marker = " <-- Launchkey" if "Launchkey" in n else marker
        print(f"  {n}{marker}")


def main():
    parser = argparse.ArgumentParser(description="Probe FM-1 JIANT MIDI implementation")
    parser.add_argument("--test", choices=["notes", "cc", "pc", "encoder", "mod", "pitch", "all"],
                        default="all", help="Which test to run")
    parser.add_argument("--list", action="store_true", help="List MIDI ports and exit")
    args = parser.parse_args()

    if args.list:
        list_ports()
        return

    port_name = find_midi_port("FM-1", "output") or find_midi_port("FM1", "output")
    if not port_name:
        print("ERROR: FM-1 not found in MIDI output ports.")
        print("Available ports:")
        for n in sorted(mido.get_output_names()):
            print(f"  {n}")
        sys.exit(1)

    print(f"Found FM-1 at: {port_name}")

    with mido.open_output(port_name) as port:
        if args.test in ("all", "notes"):
            test_notes(port)
        if args.test in ("all", "cc"):
            test_cc(port)
        if args.test in ("all", "encoder"):
            test_engine_ccs(port)
        if args.test in ("all", "mod"):
            test_mod_sources(port)
        if args.test in ("all", "pitch"):
            test_pitch_bend(port)
        if args.test in ("all", "pc"):
            test_program_change(port)

    print("\n=== Probe Complete ===")
    print("If you heard notes and saw parameter changes on the FM-1 display,")
    print("MIDI communication is working. The firmware patches can target these exact CCs.")


if __name__ == "__main__":
    main()
