# Hands-on test list (written 2026-11-29)

Everything here has been built and checked as far as the Mac alone can check it. These steps need hands, ears or eyes.
Setup for parts A to F: FM-1 and Launchkey both plugged into the Mac. The tunnel starts by itself; the Launchkey's
screen should light up with the FM-1's track within a few seconds. FM-1 master can stay down: sound comes from the Mac.

If nothing happens: run `tools/tunnel/tunnel.sh status` in the project folder. "tunnel off: the Neptune app is running"
means quit Neptune. If the Mac is silent, check for a macOS prompt asking whether Python may use the microphone.

## A. Sound through the Mac (the crackling fix)
1. Play keys and pads hard for three minutes. Listen for ANY crackle or tick. Expected: none.
2. Note whether the sound feels late after your finger. Expected: no noticeable delay.
3. Plug in headphones (or pick another output in macOS). Expected: the sound moves there within about two seconds.
4. Turn the FM-1's master up and down. Expected: the Mac's volume does not change; only the FM-1's own speaker does.

## B. Pad pressure colours (the new Launchkey firmware, HY4)
1. On any track, press one pad and slowly lean into it. Expected: the colour glides smoothly from red through
   yellow, green, blue and magenta to white at full pressure, with no visible steps. Before, it jumped between seven colours.
2. Let go. Expected: the pad returns to its normal colour.
3. Open the Neptune Groovebox app briefly and check its pads still light and play (same Launchkey firmware).

## C. Tracks, views, buttons
1. Up / Down (left of the pads): tracks step T1 to T4 and wrap round. Screen and pads follow.
2. Bank buttons (right of the knobs): step through the views. Shift + bank: first / last view.
3. `>` (right of the top pads): jumps to the PADS view; again returns. Settings: same for EXPAND.
4. Play: starts and stops the FM-1. Shift + Play: restarts from the top. (Never yet tried on hardware.)
5. Record: arms recording on the selected track, like the FM-1's REC. (Never yet tried on hardware.)
6. Arp: the track's arpeggiator on and off; the screen says ARP ON / ARP OFF. (Never yet tried.)
7. Scale: the next scale, name shown top right; chord pads change. Shift + Scale: the next root.
8. Shift + Up / Down: next / previous preset. Careful: it replaces the track's sound.
9. Hold Shift and turn a knob: fine (one step per four clicks). Hold Func and turn: jumps in quarters.

## D. Drum track (T1)
1. Bottom row: kick, snare, clap, closed hat, open hat, tom, rim, bell. Top row: their variants.
2. Lean into each pad after hitting it and judge the response:
   kick = distortion; snare and clap = a roll that follows your pressure; closed hat = hold and press, the open hat
   sounds, ease off chokes it; open hat = shortens, firm press chokes; tom = pitch dives; rim = brighter; bell = morphs.
3. The important judgement: does an ordinary firm tap trigger any of these by accident? If so the dead zone and
   hold times need raising (they were tuned to simulated presses). Note which pads misfire.
4. Shift + a pad: mutes that sound (PADS view shows MU). Again: back.
5. Func + a pad: steps what pressing does for that sound; the PADS view shows the two-letter code under it.

## E. Synth track (T2): chords
1. Hit a pad hard: notes together. Softly: strummed. Bottom row strums upward, top row downward.
2. Hold two or more keys, then hold a pad for a second: screen says HOLD: STORING, then STORED. That pad now plays
   those keys and changes colour. Shift + that pad clears it.
3. Hold a pad for several seconds with no keys down, and with one key down. Expected: nothing is stored.
4. PADS view, knob 1: pressure mode. Try RESTRUM (ease off, press in: struck again) and RHYTHM (bass and chord
   alternating in 8th notes while pressed). Knob 8, eight clicks right: scale chords back.

## F. New sounds (EXPAND view) and waking
1. T1, Settings: FMRAT, SWEEP, DRIVE, NOISQ on knobs 1 to 4. Turn each while hitting drums. At 0 they are stock.
2. An FM track (T4): MODDT on knob 1. An ANALOG track (T2): DRIVE on knob 1.
3. Leave both devices untouched until the FM-1's screen sleeps or shows its saver. Expected: the Launchkey's pads
   run green squares one after another. Touch any Launchkey control: the FM-1 wakes and the pads return.
   If the Launchkey shows some OTHER light show, that is its own Vegas mode: tell Claude.

## G. Direct connection (needs the AuviPal power-injecting OTG adapter; the Mac not involved)
1. AuviPal micro-USB plug, through the micro-USB-to-USB-C adapter, into the FM-1; Launchkey into its USB-A socket;
   5 V charger into its micro-USB socket. FM-1: MENU > SYSTEM > USB > HOST. (A USB-C hub does NOT work.)
2. Expected: "USB MIDI KEYBOARD READY" on the FM-1 and the Launchkey's screen lights up as in the tunnel.
   The link itself worked on 2026-12-03; the details below are not yet reported.
3. Listen on the FM-1's own output for crackle (this is the test of the moved audio code on the FM-1 itself).
4. Switch the FM-1 off and on: it should come back in HOST mode by itself. Holding OCT- at power-on should instead
   start it as a normal USB device.
5. To get the Mac back afterwards: HOST off in the menu, or OCT- at power-on.

## H. Paper
1. Print `docs/overlay/overlay-fm1-letter.pdf` at 100 %, check the ruler on the sheet, then check the fit and wording
   before cutting.
2. Read `docs/manual/Launchkey-FM1-Manual.pdf` against what you found above; note anything wrong.

## If something goes badly wrong
- FM-1 will not start: it enters update mode by itself after two failed starts; then run
  `tools/tunnel/tunnel.sh pause` and
  `.venv/bin/python external/JIANT-v10.8.73/tools/fm1_install.py external/published/felucca-V10.8.73-dfe77f4.fwsc --yes`
  for plain JIANT. OCT- + OCT+ held 5 s forces update mode.
- To stop the Mac service entirely: `tools/tunnel/tunnel.sh uninstall`.
