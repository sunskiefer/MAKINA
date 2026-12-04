# Changelog

## 0.1.4 (2026-12-04)

For the new MPC OS and the next generation of MPC. The plugin plays exactly as 0.1.2.

- New 64-bit aarch64 build for the Gen2 MPCs (MPC Live III, XL, One G2, Key 37 G2), next to the 32-bit ARMv7 one
  (`MAKINA-0.1.4-mpc-armv7.zip`, `MAKINA-0.1.4-mpc-aarch64.zip`). Not run on a Gen2 device yet.
- New `MAKINA-0.1.4-mpc-sdk.zip` for MPC OS 3.10.1 and later: one folder for every MPC, with both builds in it.
- `ARCH=aarch64 ./build.sh` builds the Gen2 one.

## 0.1.3 (2026-12-04)

Packaging only: the plugin plays exactly as 0.1.2.

- The zip is made with the catalog's current release tool: it carries `plugin.json` (so MPC OS 3.10.1 and later list it
  from a VST2 Plugins folder) and the current install scripts.
- The GPL-3.0 licence text and the notice travel inside the zip, next to the plugin.
- New front page screenshot.

## 0.1.2 (2026-12-03)

Fixes for what the first runs on a Force showed (0.1.1).

- **The seven effects are always there.** 0.1.1 had effects as machines on tracks, four per kit (tracks 13 to 16): three
  of the mixer's seven sends had nothing behind them, an effect put on a track made no sound by itself, and the FX
  window only stepped over the tracks that held one (16, 15, 14, 13). Now each effect runs once beside the 16 tracks,
  every send always reaches its effect, the FX window steps through the seven by name (FX 1 ECHO to FX 7 RESSON), and a
  track holds only synths (13). The effects take a trig on every beat, playing or stopped. A test now plays a track
  into each send in every kit and fails if any is silent.
- **SELECT / GATE and VELOCITY no longer move each other.** VELOCITY followed the selected step's stored velocity, so
  it jumped while SELECT turned. It now stands where it was turned and gives the selected step that velocity.
- **The machine, VOICE track and FX selectors step slowly**: one option every quarter second on a drag, a Q-Link or the
  wheel (they raced through the list). Picking the machine a track already has no longer restarts it.
- All 16 tracks are synth tracks in every kit (13 to 16 come ready, without steps).
- Projects saved with 0.1.0 or 0.1.1 load: an effect that sat on a track gives its knobs to that effect, and the track
  becomes a synth without steps.

## 0.1.1 (2026-12-03)

- Fixed: a knob whose parameter has a short range only worked in the first part of its travel and then stuck at the top
  (the echo's LOFI, 0 to 16, and BLEEPS' RATI, 0 to 15). Every knob's whole travel now covers its parameter's own range.
  The test that checks the knobs now checks five positions of every knob of every machine, and that each reads back.

## 0.1.0 (2026-12-03)

First build. Offline only: not yet tested on a device.

- 16 tracks, each with one of Rafael Cruz's 20 Machinedrum USR machines (13 synths, 7 effects) translated to C and
  checked sample for sample against his simulator.
- Step sequencer per track: trig, velocity and gate per step; SHIFT is a toggle; VEL, LAST, MODE, TRNS, SCAL, ARP, RND,
  CLR, COPY, PSTE, BANK, PATT under the step keys; SELECT / GATE with SHIFT on sets the gate per step.
- Pages FRONT, VOICE (two tracks, machine and track effects) and MIXER (two banks, seven sends per track).
- 160 factory sounds and 16 kits (MPC's PRESET menu).
