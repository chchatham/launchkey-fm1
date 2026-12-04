# Guardrails — Learned Constraints
# Append-only. Mistakes evaporate. Lessons accumulate.
# Read this FIRST every iteration before doing anything.

## Project-Specific Constraints

### Sign: the Launchkey firmware docs are shared with Neptune Groovebox
- trigger: modifying firmware docs or making firmware changes
- instruction: the firmware map, rules, and control map were copied from the sibling
  Neptune Groovebox project. If the firmware is modified for this project, consider
  whether a bootloader or mode-select is needed so both projects can coexist.
- added after: iteration 0 (project scaffolding)

### Sign: never publish Novation's proprietary material
- trigger: committing or sharing files
- instruction: firmware images (*.syx, *.bin), the Programmer's Reference PDF, and
  any Novation proprietary content must stay out of public repositories.
- added after: iteration 0 (inherited from Neptune project)

### Sign: standalone operation is non-negotiable
- trigger: any architecture or implementation decision
- instruction: the Launchkey must control the FM-1 directly via USB HOST without an
  intermediating Mac. The Mac is ONLY for development (flashing firmware, monitoring MIDI).
  Never put the Mac in the signal path during performance.
- added after: iteration 2 (user rejected Mac-host-app plan)

### Sign: verify everything on Mac before asking user to disconnect
- trigger: preparing for standalone test
- instruction: both devices are connected to the Mac during development. Build and flash
  the Launchkey firmware, verify it sends the correct MIDI messages (monitor on Mac),
  verify the FM-1 responds to those exact messages (send from Mac), and only THEN ask
  the user to connect Launchkey → FM-1 directly. The first disconnect must be the last.
  Guarantee it works before asking.
- added after: iteration 2 (user instruction)

### Sign: debug SysEx uses the MIDI port, not DAW
- trigger: writing tools that communicate with the Launchkey via debug SysEx (nepdbg protocol)
- instruction: Neptune's debug SysEx handler listens on the MIDI port, not the DAW port.
  The protocol requires: (1) send/receive on MIDI port, (2) Thumb bit (addr | 1) on all
  function addresses, (3) 5-byte 7-bit encoding for addr/a0/a1. PEEK32 gadget is at
  0x08012191 (file 0xA190). Response is exactly 10 bytes.
- added after: iteration 3 (discovered by comparing verify_patches.py with nepdbg.py)

### Sign: code caves must not overlap
- trigger: adding new firmware patches to code caves
- instruction: check that patch blobs don't overlap. Current layout:
  0x29020 (44B) = fm1_press, 0x29052 (40B) = debug handler, 0x29866 (88B) = debug body,
  0x1A794 (180B) = fm1_init+bank+data. All data (bank_ccs, fm1_state) lives in .init section,
  NOT in .press, to avoid overlapping the debug handler that starts at 0x29052.
- added after: iteration 3 (press handler was 96B, overlapped debug handler at 0x29052)

### Sign: bank CCs and addresses live in fm1_config.py for Python tools
- trigger: adding or modifying Python tools that reference bank CCs, encoder addresses, or MIDI port names
- instruction: `tools/fm1_config.py` is the single source of truth for Python tooling.
  It defines BANK_CCS, BANK_NAMES, ENCODER_BASE_ADDR, PEEK32_ADDR, FM1_INIT_ADDR, FM1_BANK_ADDR,
  find_midi_port(), and format_midi_msg(). Import from it rather than redefining constants.
  The assembly `patches/fm1_init.S:bank_ccs` remains the firmware source of truth — if CCs change
  in assembly, update fm1_config.py to match.
- added after: iteration 4 (bank CCs were duplicated in 3 files; port finder in 4 files)

## Code Quality Constraints

### Sign: update state files before exiting
- trigger: end of any Claude Code session or iteration
- instruction: before exiting, update .ralph/progress.md (what was done, what's next),
  check off completed items in .ralph/ralph_task.md, and append a summary to
  .ralph/activity.log. If you discovered a new constraint, add it here.
- added after: iteration 0 (foundational rule)

### Sign: don't modify interfaces without updating all consumers
- trigger: changing function signatures, class fields, or JSON schemas
- instruction: if you change an interface, grep for all call sites and update them.
  Check CLAUDE.md for schema definitions that may also need updating.
- added after: iteration 0 (foundational rule)

### Sign: the map's function addresses are FILE offsets
- trigger: linking patch code against a stock function, or calling one through debug SysEx
- instruction: VMA = file offset + 0x08008000. `set_feature` is file 0xEC88 = VMA 0x08016C88.
  Disassemble the target in the stock image and confirm it starts with a `push` before using it.
- added after: iteration 5 (fm1_init.ld linked set_feature at 0x0800EC88, which is data)

### Sign: a cave is only dead if every entry into it is stubbed
- trigger: placing code in the `43 01` prompt region (file 0x1A794-0x1A9A0) or any new cave
- instruction: stock registers the prompt callbacks at boot. Keep the four Neptune stubs
  (0x1A808, 0x1A862, 0x1A8CC, 0x1A974 -> bx lr) and stay inside .init 0x1A794-0x1A807 (116 B) and
  .init2 0x1A80C-0x1A861 (86 B). Before flashing, check that every byte the build changes lies in a
  region the proven NPF image also changes or reuses.
- added after: iteration 5 (a 180-byte blob at 0x1A794 overwrote the live callback at 0x1A808)

### Sign: patch state goes in RAM, never in a patch section
- trigger: adding variables to patch assembly
- instruction: sections in the image are flash. Use RAM that is proven free and zero at boot:
  0x2000F3B0 (word, dead prompt reply context) holds fm1 state; bytes 2-3 are still free.
- added after: iteration 5 (fm1_state was placed in .init; the boot flag could never be set)

### Sign: measure on the device before designing a patch around an assumption
- trigger: any patch that depends on what the stock firmware sends, where, or on a RAM layout
- instruction: the running debug build can peek/poke RAM and simulate input. Stand-alone (no DAW
  mode) the encoders are ids 0x38-0x3F, words at 0x20008250 = 0x201000cc, absolute CC on channel 1,
  MIDI port. DAW mode is different (class 0xE5, relative, ch 16, DAW port). Poke the change and
  watch the MIDI before writing assembly.
- added after: iteration 5 (wrong address, wrong word format and an unneeded port patch, all from inference)

### Sign: one Launchkey, two projects — check who is using it
- trigger: flashing, poking RAM, or switching on input simulation
- instruction: first run `pgrep -fl "Neptune Groovebox"` and read the USB tag
  (`ioreg -l -w0 | grep kUSBString`). If the Neptune app is running, do not flash, poke or simulate:
  simulated turns reach the live app. Flashing FM1 removes NPF, which the Neptune app needs; get the
  user's go-ahead. Never call FM1 addresses on a build whose tag is not FM1.
- added after: iteration 5 (the Neptune app started mid-session; one simulation run reached it)

### Sign: scripts with mido callback inputs must print unbuffered and end with os._exit
- trigger: writing capture or test scripts
- instruction: run with `python -u`, catch exceptions and print them, end with `os._exit(0)`.
  A script that raises with callback inputs open hangs at exit and loses its buffered output.
- added after: iteration 5 (a hung test hid its own error)

### Sign: the no-touch regions are off-limits ALWAYS (user, 2026-11-29)
- trigger: looking for code space, designing any patch, planning the hybrid FM1+Neptune build
- instruction: never place new code or changes in, or plan around, anything that cannot be
  recovered remotely if it goes wrong: USB, the SysEx handler chain (file 0x28300-0x29900), the
  update code (file 0xC5F4-0xC730, 0x13890-0x13AE2), boot code, the update/install path (so no
  appending to the image). Not "only when someone is at the device": never. Bytes there that the
  proven NPF build already changes stay byte-identical to NPF.
- added after: iteration 5 (user instruction, after appending and the 70 xx handlers were offered as fallbacks)

### Sign: prove a freed region dead by re-running reachability on the PATCHED image
- trigger: reusing any stock data or code region for patch code
- instruction: run `tools/fwspace/reach.py` on the base and the patched image and compare: the old
  readers must be unreached, and the only references into the region must be the patch's own. Function
  boundaries guessed from call targets are not proof (the chord table had a third reader, the pad
  pressure callback 0x1CA9C, that a caller listing missed).
- added after: iteration 5 (hybrid build)

### Sign: Claude cannot flash; the user runs `./tools/flash_hybrid.sh`
- trigger: any firmware flash
- instruction: the permission classifier blocks the flash command from Claude. Give the user a short
  script name to type in Terminal (no `!`, no sudo, nothing long enough to wrap). Never work around it.
  Exception so far: on 2026-11-29 the user, away from the computer, told Claude to run the script for HY2 and
  it ran. That was for that flash; ask again for the next one.
- added after: iteration 5

### Sign: listen to the FM-1 through its USB audio, and record before the note starts
- trigger: any audible check of the FM-1
- instruction: `sox -t coreaudio "FM-1" ...` gives exact digital audio; the Mac microphone does not hear
  the FM-1. Start the recording before the note-on. When forwarding Launchkey CCs to the FM-1 in a test,
  forward only the CC under test: absolute encoders send their own stored value and overwrite the patch.
- added after: iteration 5 (first sweep measured silence because the chord had decayed)

### Sign: a stubbed callback must return what the original returns when it declines
- trigger: replacing any stock callback with a stub
- instruction: read the original's return paths first. `bx lr` returns the first argument, not 0. Callbacks
  in dispatch chains return 0 for "not handled"; a non-zero return swallows the event. Also check what the
  original does unconditionally (the chord release callback did general pad work). After flashing, test
  several ids per control type (first, middle, last pad; a transport button; a key), never only id 0.
- added after: iteration 5 (HY1: every press except pad 1 was swallowed; found only because a sound test stayed silent)

### Sign: in the JIANT fork, new globals get their own section and new code goes in the segment
- trigger: adding variables or functions to `external/JIANT-v10.8.73`
- instruction: plain new statics join the compiler's merged globals and shift offsets inside unrelated pinned
  functions, which fails the layout check by a few bytes. Put state in `__attribute__((section(".bss.<name>")))`,
  buffers in `.pool.<name>`, code in `UH_SEG`, constants in `BTAPP_RO`. Use `FELUCCA_REPIN=keep` only when code the
  interrupt reaches really changed, and check how far the pinned code moved. Docker mounts only paths under /Users.
- added after: iteration 5 (first two builds of the Launchkey driver failed the layout check)

### Sign: JIANT's layout check is a performance guard, not a correctness rule (user, 2026-11-29: "who cares? Let's not trip over ourselves")
- trigger: the fork's build fails with "layout gap" or "the sound's code or tables moved"
- instruction: nothing in JIANT refers to code by fixed address. The check exists because a 6 KB move of the audio
  code once raised CPU load (flash cache). When it trips, re-record (`FELUCCA_REPIN=keep`, or `=1` if keep does not
  converge), note how far the audio code moved, and carry on. Do not bisect or restructure code to keep byte-identical
  sizes. Check audio CPU load on the FM-1 at the next hardware test.
- added after: iteration 5 (an hour went into keeping 53 functions byte-identical)

### Sign: never pipe audio between two devices with a small buffer; measure overruns before calling it done
- trigger: any audio pass-through, monitoring path or resampling pipe on the Mac
- instruction: two devices have two clocks. Use one clock (an aggregate device with drift compensation, copy inside
  its IOProc) or a buffer proven not to overrun (`sox -V3` prints "buffer overrun. Data discarded"). Verify with the
  digital capture AND a microphone at the output, over minutes, not seconds, and say what a microphone could
  be hearing (the FM-1 has its own speaker).
- added after: iteration 5 (sox --buffer 256 crackled: 29 overruns in 20 s; the user suspected the firmware)

### Sign: pause the tunnel service before touching either device from a script
- trigger: firmware installs, closed-loop tests, anything that opens the Launchkey's or FM-1's MIDI ports
- instruction: `tools/tunnel/tunnel.sh pause` first, `resume` after (flash_hybrid.sh does it itself). While paused the
  tunnel is off, so the FM-1's USB level follows MASTER again: a silent capture then means MASTER is down, not a fault.
  The service yields to the real Neptune app only (`pgrep -x "Neptune Groovebox"`); never match command lines.
- added after: iteration 5 (a test ran against a relay that was already in DAW mode; a pgrep -f matched my own command)

### Sign: the Launchkey's simulated input has three traps
- trigger: tests that use SIM_ENABLE / SIM_SET
- instruction: (1) SIM_ENABLE sends one tick on EVERY encoder: it moved the pressure mode and parameters; set values
  with injected CCs through the tunnel instead. (2) A simulated KEY never releases until SIM is switched off: send
  notes from the Mac for audio measurements. (3) A simulated pad reports full pressure the instant it is down:
  thresholds tuned this way are not tuned for fingers.
- added after: iteration 5 (an FM measurement was of one stuck note; RESTRUM / RHYTHM ran in the wrong mode)

### Sign: before claiming something is unreachable or unused in JIANT, read the code that would disprove it
- trigger: statements like "nothing produces X", "this region is free", "this constant cannot be changed"
- instruction: this session's wrong claims: "nothing on the FM-1 produces aftertouch" (its keys do), "flash
  0xDA000 is free" (OBJ_JAM uses it; the comment was stale), "AF_X is a 1-bit face" (it is not any more). Grep for
  users of the thing, not for comments about it.
- added after: iteration 5

### Sign: JIANT build facts for the fork (space, layout, sections)
- trigger: any change in `external/JIANT-v10.8.73`
- instruction: new code -> the segment (UH_SEG / BTAPP_FN), new constants -> BTAPP_RO (string literals inside segment
  functions still land in the app image), new state -> `.bss.lk`, buffers -> `.pool.lk`. The app image is nearly
  full (~500 B after comp_knob moved out); to make room move a screen-only, main-loop-only function to the segment,
  never one that can run before bt_boot or from an interrupt. Layout check trips: `FELUCCA_REPIN=keep`, then report
  how far the audio code moved; NEVER `=1` (it scattered the audio code by hundreds of KB). lk_host.c must be included
  after storage.c. A changed store struct needs a new magic and must still read the old one (new fields at the end).
- added after: iteration 5

### Sign: flashing permissions are per device and per session
- trigger: any flash
- instruction: the user authorised remote FM-1 flashes and the HY3 Launchkey flash in the 2026-11-29 session. In a
  new session ask again for either device. The FM-1 self-recovers into update mode after two failed starts; the
  Launchkey has no such net, and its no-touch regions stay no-touch.
- added after: iteration 5

### Sign: no setting may take away the Mac's way in to either device (user, 2026-11-29)
- trigger: any mode, flag or default that changes what a device is on USB (FM-1 USB > HOST, remembered settings)
- instruction: before making such a state persistent, name how the Mac gets back in WITHOUT hands, and test it on the
  device. The remembered HOST flag shipped with hand-only escapes and left the FM-1 unreachable in the middle of a
  session. The fork's uh_role (automatic fall-back to a device) is the answer for HOST; keep it working.
- added after: iteration 6 (FM-1 stuck in HOST, off the Mac, with fixes waiting to be installed)

### Sign: a change whose failure locks a device out is simulated before it is installed, and tested with a way back
- trigger: anything touching USB role, boot path or remembered modes on the FM-1
- instruction: find every writer of the state you change (`grep` the variable, not the function you are editing),
  model the loop around it in a host test (tests/uh_role_test.c is the pattern), and only then install. Do not run a
  hardware test whose failure needs the user's hands unless the user knows that beforehand.
- added after: iteration 6 (uh_role's first version was undone every frame by usb_serial_apply; the test left the FM-1 in HOST)

### Sign: the direct link needs a power-injecting OTG adapter, not a hub
- trigger: any advice or doc about connecting the Launchkey to the FM-1 without the Mac
- instruction: the FM-1 gives no VBUS and does no USB-C negotiation. Proven working: AuviPal 2-in-1 micro-USB OTG +
  power adapter (UOC2) + micro-USB-to-USB-C adapter + 5 V charger. Proven NOT working: UGREEN 5-in-1 USB-C hub
  ("HOST L0 S00 H0"). Do not recommend USB-C docks or generic "powered hubs".
- added after: iteration 6 (user confirmed 2026-12-03)

### Sign: the MacBook is the only flasher (user, 2026-12-03)
- trigger: ideas for phone, web or artifact flashing of either device
- instruction: do not build one. iOS has no Web MIDI, and the user decided to keep the Mac for flashing both devices.
  Stand-alone means playing without the Mac, not flashing without it.
- added after: iteration 6

### Sign: two public repositories; check what a commit carries before every push
- trigger: `git add`, `git push`, opening a release, attaching files to an issue
- instruction: this folder is github.com/chchatham/launchkey-fm1; the JIANT fork is github.com/chchatham/JIANT-launchkey
  (remote `fork`, branch `launchkey-host-out`; never push to `origin`, which is Juan Jiant's). Before pushing run
  `git ls-files | grep -iE '\.(syx|bin|elf|fwsc)$'` (must be empty) and `git grep -nI '/Users/'` (must be empty).
  Keep the fork notice at the top of the fork's README / LICENSING.md / CONTRIBUTING.md, a copyright line in new fork
  files, and GitHub Actions off on the fork. Release no firmware for either device without the user's say.
- added after: iteration 7 (publication, 2026-12-03)
