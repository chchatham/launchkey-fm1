#!/bin/sh
# Tunnel mode as a background service on this Mac (see lk_tunneld.py).
#   tools/tunnel/tunnel.sh install     copy it to ~/Library/Application Support/LaunchkeyFM1 and start it at login
#   tools/tunnel/tunnel.sh uninstall   stop it and remove it
#   tools/tunnel/tunnel.sh pause       stand aside (before a firmware install or a test); resume: back on
#   tools/tunnel/tunnel.sh status | log
# Installed outside Documents on purpose: a background service is not allowed to read Documents without asking.
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
APP="$HOME/Library/Application Support/LaunchkeyFM1"
PLIST="$HOME/Library/LaunchAgents/com.launchkeyfm1.tunnel.plist"
LABEL=com.launchkeyfm1.tunnel
LOG="$HOME/Library/Logs/launchkeyfm1-tunnel.log"
case "$1" in
install)
    mkdir -p "$APP"
    cp "$HERE/lk_tunneld.py" "$HERE/../closedloop/lk_tunnel.py" "$HERE/../test_hybrid.py" "$HERE/../fm1_config.py" "$APP/"
    [ -x "$HERE/fm1audio" ] || (cd "$HERE" && swiftc -O -o fm1audio fm1audio.swift)
    cp "$HERE/fm1audio" "$APP/"
    [ -x "$APP/venv/bin/python" ] || python3 -m venv "$APP/venv"
    "$APP/venv/bin/python" -c "import mido, rtmidi" 2>/dev/null || "$APP/venv/bin/pip" install -q mido python-rtmidi
    SOX=$(command -v sox)
    cat > "$PLIST" <<P
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key><array><string>$APP/venv/bin/python</string><string>-u</string><string>$APP/lk_tunneld.py</string></array>
  <key>EnvironmentVariables</key><dict><key>PATH</key><string>$(dirname "$SOX"):/usr/bin:/bin:/usr/sbin</string></dict>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><true/>
  <key>StandardOutPath</key><string>$LOG</string>
  <key>StandardErrorPath</key><string>$LOG</string>
</dict></plist>
P
    launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
    n=0; while launchctl print "gui/$(id -u)/$LABEL" >/dev/null 2>&1 && [ $n -lt 20 ]; do sleep 0.5; n=$((n+1)); done
    launchctl bootstrap "gui/$(id -u)" "$PLIST" || { sleep 2; launchctl bootstrap "gui/$(id -u)" "$PLIST"; }
    echo "installed; log: $LOG" ;;
uninstall)
    launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
    rm -f "$PLIST"; rm -rf "$APP"; echo "removed" ;;
pause)  mkdir -p "$APP"; touch "$APP/PAUSE"; touch "$HERE/PAUSE"; sleep 3; echo "paused" ;;
resume) rm -f "$APP/PAUSE" "$HERE/PAUSE"; echo "resumed" ;;
status) launchctl print "gui/$(id -u)/$LABEL" 2>/dev/null | grep -E "state|pid" | head -3 || echo "not installed"; tail -3 "$LOG" 2>/dev/null ;;
log)    tail -30 "$LOG" ;;
*)      sed -n 2,8p "$0" ;;
esac
