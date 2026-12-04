#!/usr/bin/env python3
"""Tunnel mode by itself: whenever the FM-1 and the Launchkey are both plugged into this Mac, run the relay between
them (lk_tunnel.py) and play the FM-1's USB audio through the Mac's current output device; stop both when either is
unplugged. The audio follows the output device chosen in macOS (speakers, headphones, Bluetooth).

    python -u lk_tunneld.py            (normally started by the LaunchAgent: see tunnel.sh)

Stands aside (no relay, no audio) while the Neptune Groovebox app runs, which needs the Launchkey itself, and while
the file PAUSE exists beside this script (tunnel.sh pause / resume: for firmware installs and tests).
"""
import ctypes
import os
import signal
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
RELAY = os.environ.get("LK_RELAY") or os.path.join(HERE, "..", "closedloop", "lk_tunnel.py")
if not os.path.exists(RELAY):
    RELAY = os.path.join(HERE, "lk_tunnel.py")           # (installed copy: everything in one folder)
PAUSE = os.path.join(HERE, "PAUSE")
AUDIO = os.path.join(HERE, "fm1audio")
CA = ctypes.CDLL("/System/Library/Frameworks/CoreAudio.framework/CoreAudio")


class Addr(ctypes.Structure):
    _fields_ = [("sel", ctypes.c_uint32), ("scope", ctypes.c_uint32), ("el", ctypes.c_uint32)]


def default_output():
    """the id of macOS's default output device (it changes when another is chosen or plugged in)"""
    a = Addr(int.from_bytes(b"dOut", "big"), int.from_bytes(b"glob", "big"), 0)
    dev, size = ctypes.c_uint32(0), ctypes.c_uint32(4)
    CA.AudioObjectGetPropertyData(1, ctypes.byref(a), 0, None, ctypes.byref(size), ctypes.byref(dev))
    return dev.value


def usb_names():
    try:
        return subprocess.run(["ioreg", "-p", "IOUSB", "-w0"], capture_output=True, text=True, timeout=5).stdout
    except Exception:                                   # noqa: BLE001
        return ""


def neptune_running():
    # (the app itself, by its process name: not any command line that merely mentions it)
    return subprocess.run(["pgrep", "-x", "Neptune Groovebox"], capture_output=True).returncode == 0


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def stop(p, sig=signal.SIGTERM):
    if p and p.poll() is None:
        p.send_signal(sig)
        try:
            p.wait(timeout=3)
        except subprocess.TimeoutExpired:
            p.kill()


def main():
    relay = audio = None
    out_dev = 0
    why = "start"
    signal.signal(signal.SIGTERM, lambda *_: (_ for _ in ()).throw(KeyboardInterrupt()))
    try:
        while True:
            names = usb_names()
            both = "FM-1" in names and "Launchkey Mini MK4" in names
            reason = ("the Neptune app is running" if neptune_running() else "paused" if os.path.exists(PAUSE)
                      else None if both else "waiting for the FM-1 and the Launchkey")
            if reason != why:
                log("tunnel on" if reason is None else "tunnel off: " + reason)
                why = reason
            if reason is None:
                if relay is None or relay.poll() is not None:
                    relay = subprocess.Popen([sys.executable, "-u", RELAY], stdout=subprocess.DEVNULL)
                    time.sleep(1.0)
                if audio is None or audio.poll() is not None:
                    # fm1audio puts the FM-1 and the Mac's output on one clock (no overruns: sox with a small buffer
                    # discarded data and crackled) and follows the output device itself. Without it: sox, with a
                    # buffer large enough not to overrun (more delay), started again when the output changes.
                    if os.path.exists(AUDIO):
                        audio = subprocess.Popen([AUDIO])
                        log("audio: fm1audio started")
                    else:
                        out_dev = default_output()
                        audio = subprocess.Popen(["sox", "-q", "--buffer", "8192", "-t", "coreaudio", "FM-1", "-d"],
                                                 stderr=subprocess.DEVNULL)
                        log("audio: sox (no fm1audio beside this script): FM-1 -> the Mac's output")
                elif not os.path.exists(AUDIO) and default_output() != out_dev:
                    stop(audio)
                    audio = None
            else:
                stop(relay, signal.SIGINT)
                stop(audio)
                relay = audio = None
            time.sleep(1.5)
    except KeyboardInterrupt:
        pass
    finally:
        stop(relay, signal.SIGINT)
        stop(audio)
        log("stopped")


main()
