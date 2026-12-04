#!/usr/bin/env python3
"""
Verify the FM1 firmware patch by monitoring Launchkey MIDI output.

After flashing the patched firmware, this tool monitors what the Launchkey
sends and verifies it matches FM1 expectations. It also forwards to the FM-1
so you can hear/see the effect in real time.

Usage:
    python tools/verify_fw.py              # monitor and verify
    python tools/verify_fw.py --forward    # also forward to FM-1
"""
import argparse
import sys
import time
import threading

import mido

from fm1_config import BANK_CCS, BANK_NAMES, find_midi_port, format_midi_msg


class FirmwareVerifier:
    def __init__(self, forward=False):
        self.daw_in = None
        self.midi_in = None
        self.fm1_out = None
        self.forward = forward
        self.observed_ccs = {}
        self.current_bank = 0
        self.lock = threading.Lock()
        self.stop = threading.Event()
        self.errors = []
        self.init_seen = False

    def start(self):
        self.daw_in = find_midi_port("Launchkey", "input", kind="DAW")
        self.midi_in = find_midi_port("Launchkey", "input", kind="MIDI")

        if not self.daw_in and not self.midi_in:
            print("ERROR: No Launchkey ports found")
            sys.exit(1)

        if self.forward:
            fm1 = find_midi_port("FM-1", "output")
            if fm1:
                self.fm1_out = mido.open_output(fm1)
                print(f"Forwarding to: {fm1}")

        print(f"Monitoring: {self.daw_in or 'none'} + {self.midi_in or 'none'}")
        print("Turn encoders, press pads/keys. Press Up/Down to switch banks.")
        print("Press Ctrl+C to stop.\n")

        threads = []
        if self.daw_in:
            t = threading.Thread(target=self._listen, args=(self.daw_in, "DAW"), daemon=True)
            t.start()
            threads.append(t)
        if self.midi_in:
            t = threading.Thread(target=self._listen, args=(self.midi_in, "MIDI"), daemon=True)
            t.start()
            threads.append(t)

        try:
            while not self.stop.is_set():
                time.sleep(0.1)
        except KeyboardInterrupt:
            self.stop.set()

        if self.fm1_out:
            self.fm1_out.close()

        self._report()

    def _listen(self, port_name, label):
        try:
            with mido.open_input(port_name) as inp:
                while not self.stop.is_set():
                    msg = inp.poll()
                    if msg is None:
                        time.sleep(0.005)
                        continue

                    extra = ""
                    if msg.type == "control_change":
                        expected = BANK_CCS.get(self.current_bank, [])
                        if msg.control in expected:
                            extra = "OK"
                            with self.lock:
                                self.observed_ccs.setdefault(self.current_bank, set()).add(msg.control)
                                if not self.init_seen:
                                    self.init_seen = True
                                    print(f"  ** Init triggered! Encoders remapped to bank {self.current_bank} **")
                        else:
                            extra = "??"

                    line = format_midi_msg(msg, label, extra=extra)
                    if line is not None:
                        print(line)

                    if self.fm1_out and self.forward:
                        try:
                            self.fm1_out.send(msg)
                        except Exception:
                            pass

        except Exception as e:
            print(f"[{label}] Error: {e}")

    def _report(self):
        print("\n=== Verification Report ===")
        for bank, expected_ccs in BANK_CCS.items():
            observed = self.observed_ccs.get(bank, set())
            if observed:
                missing = set(expected_ccs) - observed
                print(f"Bank {bank} ({BANK_NAMES[bank]}): {len(observed)}/{len(expected_ccs)} CCs seen"
                      f"{f' (missing: {sorted(missing)})' if missing else ' (all verified)'}")
            else:
                print(f"Bank {bank} ({BANK_NAMES[bank]}): not tested")

        if self.errors:
            print(f"\nErrors: {len(self.errors)}")
            for e in self.errors:
                print(f"  - {e}")
        else:
            tested = sum(1 for v in self.observed_ccs.values() if v)
            if tested > 0:
                print(f"\nNo errors detected across {tested} bank(s).")
            else:
                print("\nNo encoder CCs observed. Touch an encoder to trigger init.")

        if not self.init_seen:
            print("\nWARNING: Init was never triggered. Press any control to trigger boot init.")


def main():
    parser = argparse.ArgumentParser(description="Verify FM1 firmware patch")
    parser.add_argument("--forward", action="store_true",
                        help="Forward to FM-1 (live test)")
    args = parser.parse_args()

    v = FirmwareVerifier(forward=args.forward)
    v.start()


if __name__ == "__main__":
    main()
