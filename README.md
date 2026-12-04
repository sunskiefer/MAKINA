# MAKINA

A 16-track groovebox for the Akai Force and MPC (MPC OS, VST2, ARMv7 and aarch64) by L'Cronx, built from the **Machinedrum USR
machines by Rafael Cruz** ([Machinedrum-USR-byDrelva](https://github.com/Zzzzzpt/Machinedrum-USR-byDrelva), GPL-3.0):
13 synths and 7 effects, each one in its pure state. The pages and the step sequencer follow LXRXXL ZYNTH.
The idea came from Sam Rocco.

**Status: 0.1.4 (the plugin plays as 0.1.2). It now comes for both generations of MPC: a 32-bit ARMv7 build (the Force and the other 32-bit MPCs) and a 64-bit aarch64 build (MPC Live III, XL, One G2, Key 37 G2), plus an SDK zip for MPC OS 3.10.1 and later. 0.1.2 runs on an Akai Force: tested there by its author on 2026-12-03. The aarch64 build has not been run on a device yet.**

**[User guide](docs/USER_GUIDE.md)**: every control, every synth and effect and what shapes its sound, recipes. · [Changelog](CHANGELOG.md)

![FRONT](docs/img/front.png)
![VOICE](docs/img/voice.png)
![MIXER](docs/img/mixer.png)

## What it is

- **16 tracks**, each holding one of the 13 synths, and **the 7 effects, always there**. All sound comes from the machines: Rafael's DSP56300 code,
  translated instruction by instruction to C and checked sample for sample against his own simulator.
- **A step sequencer per track**: 64 patterns (4 banks of 16), up to 64 steps a track, per step a trig, a velocity and
  a gate, per track play mode, transpose, scale and arpeggio. It follows MPC's tempo and transport.
- **Every track reaches every effect**: the mixer has a send knob to each of the seven effects (EC RV SC FG CR CL RN),
  and every send always has its effect behind it.
- **Three pages**: FRONT (the selected track's sound, the effect in the FX window, the sequencer), VOICE (two tracks
  side by side: the machine's knobs and the track effects), MIXER (two banks of eight strips).
- **160 factory sounds** (8 per machine) and **16 kits** in MPC's PRESET menu.

## The machines

| On MAKINA | Tag | Rafael Cruz's machine | Version | Knobs shown |
|---|---|---|---|---|
| SISMO | SI | Sismo Rumble | 0.9 | PTCH TAIL WEIG GRIT BRT PUMP GRV VAR |
| ATLANTIS | AT | Mini Atlantis | 0.8 | PTCH SCAL KEY WAVE CUT RES ENV DEC |
| BLEEPS | BL | Bleeps Fm | 0.5 | PTCH SCAL KEY RATI FM DTUN FDEC DEC |
| ERRANT | ER | Errant Voice | 0.1 | PTCH SUB SHAP GRIT LPF RESO FENV DEC |
| DUB STAB | ST | Dub Stab | 0.6 | PTCH CHRD SHPE DRIV CUT RES ENV DEC |
| SWARM | SW | Swarm | 0.3 | PTCH SPRD INTV WAVE CUT MOVE ATK REL |
| REESE | RS | Reese | 0.4 | PTCH SCAL KEY DTUN CUT RES ENV DEC |
| RISER | NS | Noise Riser | 0.2 | MODE LEN FROM TO RES COLR CURV STUT |
| NOISE | NL | Noise Lite | 0.1 | MODE LEN FROM TO CURV LVL |
| PULSO | PU | Pulso | 0.2 | PTCH SCAL KEY PW SYNC RING PWM DEC |
| PIZZA | PZ | Pizza | 0.2 | PTCH RATI FM FOLD LPF WAVE EMOD DEC |
| BREATH | BR | Breath | 0.2 | PTCH SPRD INTV WAVE CUT MOVE BRTH REL |
| WAVETABLE | WT | Wavetable | 0.8 | PTCH BANK POS DRFT CUT DTUN ATK DEC |
| ECHO | EC | Dirty Echo | 0.7 | TIME FB LOFI DRIV DAMP LOW FEEL |
| REVERB | RV | Dirty Reverb | 0.7 | SIZE DEC TONE DIRT |
| SIDECHAIN | SC | Sidechain | 0.3 | DPTH HOLD REL CURV |
| FILTER | FG | Groove Filter | 0.1 | CUT RES MODE ENV ATK DEC DRIV |
| CRUSHER | CR | Crusher | 0.2 | BITS RATE DRIV TONE MIX ENV DEC |
| CRUSH LT | CL | Crusher Lite | 0.2 | BITS RATE DRIV TONE MIX ENV DEC |
| RESSON | RN | Ressonator | 0.2 | PTCH CHRD DEC DAMP DTUN IN MIX |

The Sample Player (SMP-PL) and the granular machine (SMP-G2) are not included.
An effect's own source pickers (TRK, L1 to L4) are not shown: the mixer's sends take their place.

## Install

Unpack the release zip, copy the folder to the device and run `install.sh` as root (it stops and restarts MPC).
`INSTALL.md` in the zip has the steps. The plugin then appears as **MAKINA** under L'Cronx.

## Build

    pip install ziglang pillow numpy scipy
    ./build.sh            # -> build/package/L'Cronx - VST - MAKINA/  (skin + makina.so, ARMv7, glibc 2.31)
    ARCH=aarch64 ./build.sh   # -> build/package-aarch64/...  (Gen2, 64-bit)
    test/run_tests.sh     # offline tests (USR=<Rafael's repository> also runs the sample-for-sample comparison)

The machines' C (`src/machines/machines_gen.c`) is made by `tools/gen_machines.py` from Rafael's repository.
Where every control sits is in `layout/` (the user's layout; `MAKINA_layout_final.json` lists every object).

## Licence and credits

MAKINA is free software under the **GNU General Public License, version 3** (`GPL-3.0-only`; see `LICENSE` and
`NOTICE.md`). It has to be: the machines are Rafael Cruz's GPL-3.0 code, and a work built from GPL code carries the same
licence. The source is public, anyone may use, study, change and share it under the same terms, and the credits below
must stay with it.

- The 20 machines: **Rafael Cruz**, Machinedrum USR machines by Drelva, GPL-3.0. They were written for the Elektron
  Machinedrum SPS-1 MKII running the MDX X20 firmware by its authors ([jmamma/MDX](https://github.com/jmamma/MDX)).
- Plugin framework: [mpc-vst-plugins](https://github.com/sd88me/mpc-vst-plugins) by sd88me, MIT.
- Fonts: Michroma and DSEG14 Classic, SIL Open Font License.
- Page format and sequencer workflow: LXRXXL ZYNTH by L'Cronx. Panel and knob art: L'Cronx.

Machinedrum and Elektron are trademarks of Elektron Music Machines; MAKINA is not made or endorsed by them.
Free, not for sale. Tips: [ko-fi.com/lcronx](https://ko-fi.com/lcronx)
