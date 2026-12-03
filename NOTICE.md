# NOTICE

MAKINA -- Copyright 2026 L'Cronx. Licensed under the GNU General Public License, version 3 (LICENSE).

MAKINA contains and is derived from:

1. **Machinedrum USR machines by Rafael Cruz** (https://github.com/Zzzzzpt/Machinedrum-USR-byDrelva, commit 52624de), GPL-3.0.
   The 13 synths and 7 effects in `src/machines/machines_gen.c` are his DSP56300 programs translated to C by
   `tools/gen_machines.py` / `tools/m2c.py`; `src/machines/dsp.h` and `tools/m2c.py` follow his simulator
   (`tools/dsp56k.py`) case by case. The machines' names, parameter names and value names are his.
   Changes made here: the code is translated to C; the effects' source pickers (TRK, L1 to L4) are held at their
   defaults and fed from MAKINA's mixer sends; each effect runs once, beside the 16 tracks, and takes a trig on every beat; DRV-ER DEC and DRV-SI TAIL use his own decay law (10 ms x 200^(v/126))
   because the Machinedrum's decay transform is not documented. SMP-PL and SMP-G2 are not included.
2. **mpc-vst-plugins** by sd88me (https://github.com/sd88me/mpc-vst-plugins), MIT: `third_party/mpc-vst-plugins`,
   and `src/wrapper/vst2_wrap.c` (its wrapper with host time and a growing state chunk, as in LXRXXL ZYNTH).
3. **Fonts**: Michroma (Vernon Adams) and DSEG14 Classic (Keshikan), SIL Open Font License 1.1 (`art/fonts`).
4. The page format, the sequencer's workflow and the fader slots come from **LXRXXL ZYNTH** by L'Cronx
   (`art/src/zynth_*.png`, `tools/zynth_panel.py`); used here by its author under GPL-3.0. No LXR-02 firmware code is used.

The machines were written for the Elektron Machinedrum SPS-1 MKII running the MDX X20 firmware
(https://github.com/jmamma/MDX). Machinedrum and Elektron are trademarks of Elektron Music Machines.
