#!/usr/bin/env python3
"""
Monitor MIDI output from the Launchkey Mini MK4.

Listens to both the DAW and MIDI ports and prints every message received.
Used to verify firmware patches send the right CCs before disconnecting from the Mac.

Usage:
    python tools/monitor_lk.py              # monitor both ports
    python tools/monitor_lk.py --port daw   # DAW port only
    python tools/monitor_lk.py --port midi  # MIDI port only
    python tools/monitor_lk.py --forward    # also forward to FM-1 (live test)
"""
import argparse
import sys
import time
import threading

import mido

from fm1_config import find_midi_port, format_midi_msg


def monitor_port(port_name, label, forward_port=None, stop_event=None):
    try:
        with mido.open_input(port_name) as inp:
            print(f"[{label}] Listening on: {port_name}")
            while not (stop_event and stop_event.is_set()):
                msg = inp.poll()
                if msg is not None:
                    line = format_midi_msg(msg, label)
                    if line is not None:
                        print(line)
                    if forward_port:
                        try:
                            forward_port.send(msg)
                        except Exception:
                            pass
                else:
                    time.sleep(0.005)
    except Exception as e:
        print(f"[{label}] Error: {e}")


def main():
    parser = argparse.ArgumentParser(description="Monitor Launchkey MIDI output")
    parser.add_argument("--port", choices=["daw", "midi", "both"], default="both")
    parser.add_argument("--forward", action="store_true",
                        help="Forward messages to FM-1 (live passthrough test)")
    args = parser.parse_args()

    daw_port = find_midi_port("Launchkey", "input", kind="DAW")
    midi_port = find_midi_port("Launchkey", "input", kind="MIDI")

    if not daw_port and not midi_port:
        print("ERROR: No Launchkey ports found.")
        for n in sorted(mido.get_input_names()):
            print(f"  {n}")
        sys.exit(1)

    forward_port = None
    if args.forward:
        fm1_name = find_midi_port("FM-1", "output")
        if fm1_name:
            forward_port = mido.open_output(fm1_name)
            print(f"Forwarding to: {fm1_name}")
        else:
            print("WARNING: FM-1 not found, forwarding disabled")

    stop = threading.Event()
    threads = []

    print("Monitoring Launchkey output. Press Ctrl+C to stop.\n")

    if args.port in ("both", "daw") and daw_port:
        t = threading.Thread(target=monitor_port, args=(daw_port, "DAW", forward_port, stop), daemon=True)
        t.start()
        threads.append(t)

    if args.port in ("both", "midi") and midi_port:
        t = threading.Thread(target=monitor_port, args=(midi_port, "MIDI", forward_port, stop), daemon=True)
        t.start()
        threads.append(t)

    try:
        while True:
            time.sleep(0.1)
    except KeyboardInterrupt:
        print("\nStopping...")
    finally:
        stop.set()
        if forward_port:
            forward_port.close()


if __name__ == "__main__":
    main()
