# MAKINA user guide (0.1.2)

MAKINA is a 16-track groovebox for the Akai Force and MPC. Each track holds one of 13 synths from Rafael Cruz's
Machinedrum USR machines. His 7 effects are always there beside the tracks, and every track has a send to each of them.

Contents: [Quick start](#quick-start) · [How it is laid out](#how-it-is-laid-out) · [FRONT](#front) ·
[SHIFT functions](#shift-functions) · [Velocity and gate](#velocity-and-gate) · [VOICE](#voice) · [MIXER](#mixer) ·
[The 13 synths](#the-13-synths) · [The 7 effects](#the-7-effects) · [Recipes](#recipes) ·
[Kits, sounds and saving](#kits-sounds-and-saving) · [Q-Links](#q-links) · [MIDI and tempo](#midi-and-tempo) ·
[If something seems wrong](#if-something-seems-wrong)

## Quick start

1. Load **MAKINA** (under L'Cronx) on a plugin track.
2. Open MPC's PRESET menu and pick a kit. Kit 1 is MAKINA.
3. Press MPC's PLAY, or the PLAY key on the FRONT page. The kit's groove is in pattern A1.
4. Press a TRACK key (1 to 16). The eight sound knobs and the 16 step keys now belong to that track.
5. Press step keys to switch steps on and off. Turn the sound knobs: the name box by each knob says what it is for the
   machine on that track.
6. Go to MIXER and turn up a track's RV or EC knob to hear the reverb or the echo on it.

## How it is laid out

- **16 tracks.** Each holds one synth. A track has its own steps, level, pan, seven sends and eight track effects.
- **7 effects**, always running, one of each: ECHO, REVERB, SIDECHAIN, FILTER, CRUSHER, CRUSH LT, RESSON. They are not
  on tracks. A track reaches an effect through its send knob on the MIXER page.
- **Three pages**: FRONT (play and edit the selected track, the effect in the FX window, the sequencer), VOICE (two
  tracks side by side with all their faders), MIXER (levels, pans, sends, mutes and solos).
- **64 patterns** in four banks (A to D) of 16. A pattern holds the steps of all 16 tracks.

## FRONT

| Control | What it does |
|---|---|
| TRACK 1-16 | Selects the track. The eight sound knobs and the step keys then belong to it. A sounding track glows. |
| The 8 sound knobs | The selected track's synth. Each name box shows the knob's name for that synth. |
| The 7 effect knobs | The effect the FX window shows. Their name boxes follow the effect. |
| FX window | Shows `FX 1 ECHO` to `FX 7 RESSON`. Drag it, or turn its Q-Link, to step through the seven effects, one at a time. |
| LVL | The selected track's level. |
| Step keys 1-16 | Switch the steps of the bar shown on and off, and select the step. |
| BAR < > | Which bar the step keys show (a track can be up to 4 bars, 64 steps). |
| SELECT / GATE | Walks the selected step. With SHIFT on: sets the selected step's gate. |
| VELOCITY | Gives the selected step the velocity the knob stands at, 1 to 127. It stays where it is when SELECT moves. |
| PLAY, STOP, REC | The sequencer. It follows MPC's transport and tempo. REC records played notes into the steps. |
| -1 OCT, +1 OCT | The selected track an octave down or up, three octaves each way (synths with a PTCH knob). |
| LINK | The track plays the steps of the track before it (two synths on one rhythm). Not on track 1. |
| MUTE | Mutes the selected track. |
| TAP | Tap a tempo of MAKINA's own. SHIFT on + TAP: back to MPC's tempo. |
| ? key and the knob above it | STEP RANDOM: new random steps for the track, by the amount on the knob. SHIFT on: every track. |
| ! key and the knob above it | SOUND RANDOM: moves the track's sound knobs at random by the amount on the knob. The tuning (PTCH, SCAL, KEY) is left alone. SHIFT on: every track. |
| The large key between them | PANIC: all sound off, echo and reverb tails too. SHIFT on: mute all tracks; again: the mutes as they were. |
| Display | The tempo (last dot lit: MPC's tempo), a value while you change it, or the function in use. |

## SHIFT functions

SHIFT is a toggle: press it once and it stays on (lit) until you press it again. While it is on, each step key is the
function printed under it, and SELECT / GATE sets the gate. After a function's key SHIFT is still on.

| Key | Function |
|---|---|
| 1 VEL | The step keys accent steps (velocity 127; again: back to normal) until you press SHIFT, which stays on. |
| 5 LAST | The next step key is the track's last step. Tracks can have different lengths. |
| 6 MODE | The next key picks the play mode: 1 FWD, 2 REV, 3 PNG (ping-pong), 4 RND. |
| 7 TRNS | The next key transposes: key 1 = 0 to key 13 = +12 semitones. VELOCITY also turns it, -24 to +24. |
| 8 SCAL | The next key picks the scale: 1 CHR 2 MAJ 3 MIN 4 DOR 5 PHR 6 LYD 7 MIX 8 LOC 9 HMN 10 PMJ 11 PMN 12 BLU. |
| 9 ARP | The next key: 1 OFF, 2 UP, 3 DWN, 4 U-D, 5 RND. Each trig then plays the next chord note. |
| 11 RND | New random steps for the track. |
| 12 CLR | Clears the track's steps. |
| 13 COPY, 14 PSTE | Copies the track's steps and pastes them on the selected track. |
| 15 BANK | The next key picks bank A to D, the one after it the pattern. |
| 16 PATT | The next key picks the pattern in the current bank. A playing pattern changes at its end. |

Keys 2, 3, 4 and 10 have no function. TRNS, SCAL and ARP move the pitch of synths that have a PTCH knob.
Inside a function the VELOCITY knob turns that function's value too.

## Velocity and gate

- **Velocity** is how loud a step plays. Select the step (press it, or walk to it with SELECT / GATE) and turn
  VELOCITY. SHIFT + key 1 (VEL) turns the step keys into accent keys.
- **Gate** is how long a step is allowed to sound. A synth plays its own length (its DEC or REL knob); the gate can
  cut it shorter. With SHIFT on, SELECT / GATE sets it: 1/8 of a step up to 32 steps. At the top (FRE) nothing cuts it.
  Short gates on a long DEC give tight, clipped notes; FRE lets every note ring out.

## VOICE

Two tracks side by side, so two sounds can be shaped against each other. On each side:

- **TRACK**: which track that side shows. Drag it to change.
- **Machine name** and its **< >** keys: step through the 13 synths. Dragging the name does the same, one synth every
  quarter second. A track remembers the knobs of every synth it has held.
- **Sound name** and its **< >** keys: the synth's 8 factory sounds.
- **Top row of faders**: the synth's eight knobs (the same as the FRONT page's sound knobs).
- **Bottom row of faders**: the track's eight track effects. These work on any synth:

| Fader | What it does to the sound |
|---|---|
| AMD, AMF | Amplitude modulation: depth and speed. Low AMF is a tremolo; high AMF turns into a rough, ringing edge. |
| EQF, EQG | One band of EQ: where (EQF) and how much (EQG; centre = flat, up boosts, down cuts by up to 12 dB). |
| FLTF | Cuts the lows from the bottom up. Use it to thin a sound out of the kick's way. |
| FLTW | How far above FLTF the highs are let through. At the top it is open; lower it to darken the sound. |
| FLTQ | Resonance at the top edge of that filter. |
| SRR | Sample-rate reduction: grit and aliasing, more as it goes up. |

FLTF down and FLTW up is fully open. The line at the bottom names the control last touched and its value.

## MIXER

Two banks of eight strips (keys 1-8 and 9-16). Each strip:

- the track's number and its synth's tag,
- **PAN**,
- seven **send** knobs: EC echo, RV reverb, SC sidechain, FG groove filter, CR crusher, CL crusher lite, RN ressonator,
- the **LVL** fader, **M** (mute) and **S** (solo).

MASTER is on the right. Every send has its effect behind it: turn a send up and that effect is heard. A send is taken
after the track's own sound and track effects but before its level fader, so with the fader down and a send up you
hear only the effect. That is how SIDECHAIN, FILTER and the crushers are meant to be used.

## The 13 synths

Every synth has eight knobs. **PTCH** is the pitch. **DEC** (or **REL**) is the length; at the top it holds the note.
Below, the knobs that change the character most are listed first under "Character".

### SISMO (SI): rumble bass

A techno rumble. Give it a trig on every beat (steps 1, 5, 9, 13): it plays the 16ths in between by itself and ducks
when the track before it plays. Put it on the track right after the kick.

| Knob | Does |
|---|---|
| PTCH | Pitch, low only (about 24 Hz to 153 Hz), four values a semitone. |
| TAIL | How long each hit lasts. |
| WEIG | How far its low-passes open; strong steps open them more. |
| GRIT | Saturation. |
| BRT | Brightness left after the saturation. |
| PUMP | How much the track before pushes it down. |
| GRV | The groove of the in-between hits: TRIG (only your trigs), ROLL, OFFB, GALL, TRIP, WARE, EV4 to EV32, RND. |
| VAR | A variation of the groove, or the seed on EV and RND. |

Character: **GRV** decides the rhythm. **GRIT** with **BRT** takes it from a soft sub to a growl. **TAIL** short is
tight and percussive, long is a wash. **PUMP** up makes it breathe around the kick.

### ATLANTIS (AT): mono bass and lead

A classic single-oscillator voice: saw to pulse with a sub, a resonant low-pass and one envelope for level and filter.

| Knob | Does |
|---|---|
| PTCH, SCAL, KEY | Pitch; SCAL holds it to a scale counted from KEY. |
| WAVE | From saw to pulse; the sub comes in over the first half. |
| CUT, RES | Filter cutoff and resonance. |
| ENV | How much the envelope opens the filter. |
| DEC | Note length, 10 ms to 2 s; top holds. |

Character: low **CUT**, high **RES** and high **ENV** with a short **DEC** is the acid line. **WAVE** towards pulse is
hollow, towards saw is bright. Low PTCH with **WAVE** in the middle gives a sub bass.

### BLEEPS (BL): two-operator FM

Each note starts bright and metallic and ends as a plain sine.

| Knob | Does |
|---|---|
| PTCH, SCAL, KEY | Pitch and scale. |
| RATI | The modulator's ratio to the note, 16 settings. |
| FM | How much modulation: the amount of metal. |
| DTUN | Detunes the modulator a few Hz either way (centre = none): beating. |
| FDEC | How long the metallic part lasts. |
| DEC | Note length. |

Character: **RATI** picks the timbre family (low ratios are round, odd high ones are bells and clangs). **FM** with a
short **FDEC** is a click or a kick-like thump at low PTCH; a long FDEC keeps the note metallic. **DTUN** off centre
adds movement.

### ERRANT (ER): saturated sine voice

A driven sine with a sub an octave below, through a deep low-pass that only the envelope opens.

| Knob | Does |
|---|---|
| PTCH | Pitch. |
| SUB | Level of the octave below. |
| SHAP | Saturation of the main oscillator. |
| GRIT | A 50 Hz wobble on the pitch. |
| LPF, RESO | Filter cutoff and resonance. The filter sits low on purpose. |
| FENV | How much the envelope opens the filter on the attack. |
| DEC | Length; the filter closes twice as fast as the level. |

Character: **FENV** and **RESO** make the zap at the start of each note. **SHAP** goes from clean to thick.
Higher notes disappear when the filter shuts: raise **LPF** for anything above the bass register. **GRIT** roughens.

### DUB STAB (ST): four-voice chord

A chord with a sub, drive, a key click and a 24 dB low-pass. The upper voices retune a little on every hit, so no two
stabs are the same.

| Knob | Does |
|---|---|
| PTCH | The chord's root, always on a semitone. |
| CHRD | The voicing: MIN7, MIN9, MI11, SUS9, 5TH, MIN, MAJ9, DIM. |
| SHPE | Voice shape from warm and organ-like to saw; the sub comes in with the saw. |
| DRIV | Saturation before the filter, and the click at the attack. |
| CUT, RES | Filter cutoff and resonance. |
| ENV | How much the envelope opens the filter. |
| DEC | Stab length. |

Character: **CHRD** sets the mood. Low **CUT** with high **ENV** and a short **DEC** is the classic dub stab. **SHPE**
low is soft, high is sharp. It is made to go into ECHO and REVERB.

### SWARM (SW): drone and pad

Six oscillators that drift apart and line up again.

| Knob | Does |
|---|---|
| PTCH | Pitch of the centre oscillator. |
| SPRD | How far apart they drift. |
| INTV | The interval between them: UNIS, OCT, 5TH, 4TH, CLST (a tight cluster). |
| WAVE | SAW, PULS, FOLD (metallic), XOR (like a ring modulator). |
| CUT | A gentle low-pass. |
| MOVE | How much a slow drift pulls them together and apart. |
| ATK, REL | Rise and fall. REL at the top never falls: one trig leaves a drone. |

Character: **INTV** and **WAVE** decide what kind of drone it is. **SPRD** from a single thick note to a wide chorus.
**MOVE** makes it evolve by itself.

### REESE (RS): detuned bass

Two saws detuned against each other with a sine underneath, through the ATLANTIS filter and envelope.

| Knob | Does |
|---|---|
| PTCH, SCAL, KEY | Pitch (low range, four values a semitone) and scale. |
| DTUN | Distance between the two saws; also brings in the sine under them. |
| CUT, RES | Filter cutoff and resonance. |
| ENV | How much the envelope opens the filter. |
| DEC | Length; top holds. |

Character: **DTUN** is the sound: low is a slow swirl, high is a fast, wide beat. **CUT** low with a long **DEC** is a
sub reese; **RES** and **ENV** up make it growl.

### RISER (NS): noise riser, fall and hit

For transitions. It has no idea of the tempo: it measures the gap between its trigs. Give it one trig per bar (or per
beat) and nothing else. With LEN 8 it reaches the top on the 9th trig.

| Knob | Does |
|---|---|
| MODE | RISE (up in pitch and level), FALL (the same, backwards), SWEL (only the level grows, then cuts), HIT (a noise hit on every trig). |
| LEN | How many gaps to the top, 1 to 16. In HIT: the length. |
| FROM, TO | Where the filter starts and ends. |
| RES | Resonance: high values whistle. |
| COLR | Blends the noise with a tone that follows the filter. Top = tone only. |
| CURV | Shape of the rise: below centre starts fast, above centre speeds up at the end. |
| STUT | Gates the sound faster and faster towards the top, like a roll. |

Character: **MODE** first. **COLR** turns hiss into a pitched sweep. **STUT** adds the snare-roll build. FALL with
COLR at the top and FROM at the bottom is a sub drop.

### NOISE (NL): the simple riser

RISER with noise only: MODE (RISE or FALL), LEN, FROM, TO, CURV and LVL. Used the same way and lighter on the CPU.

### PULSO (PU): pulse with sync and ring

A pulse wave in the style of old sound chips. Notes start bright and round off as they fade.

| Knob | Does |
|---|---|
| PTCH, SCAL, KEY | Pitch and scale. |
| PW | Pulse width: bottom is a hollow square, top is a thin nasal pulse (quieter). |
| SYNC | Hard sync: the torn, vocal sweep. It also brightens the note. |
| RING | Ring modulation in three zones: a dark fifth, a bell, high metal. More inside each zone. |
| PWM | Moves the pulse width by itself in three zones: slow, medium, fast. |
| DEC | Note length; top holds. |

Character: **SYNC** is the main tone control. **RING** adds inharmonic metal. **PWM** keeps a held note alive.

### PIZZA (PZ): FM into a wavefolder

A sine whose phase is pushed by a modulator, then folded back on itself, then low-passed. The envelope adds to the FM
and the fold, so notes start bright and settle.

| Knob | Does |
|---|---|
| PTCH | Pitch. |
| RATI | Modulator ratio: harmonic ones first, then four metallic ones. |
| FM | How much the modulator pushes. |
| FOLD | How many times the wave folds. Near the top it is ring-modulated as well. |
| LPF | Low-pass; top is open. |
| WAVE | Modulator shape: sine, saw, square. |
| EMOD | How much the envelope adds to FM and FOLD. Bottom = a fixed timbre. |
| DEC | Note length; top holds. |

Character: **FOLD** is the brightness and bite. **RATI** chooses between musical and clangy. **EMOD** is the pluck:
high gives a sharp bright attack.

### BREATH (BR): dark breathing drone

Six oscillators an octave below SWARM, with a pulse between them and a slow breath on level and filter. With REL at
the top one trig leaves it sounding and later trigs do not restart it.

| Knob | Does |
|---|---|
| PTCH | Pitch of the centre oscillator (very low). |
| SPRD | How far they drift apart; in BEAT, how fast the sum pulses. |
| INTV | BEAT (a pulsing unison), OCT, 5TH, 4TH, CLST. |
| WAVE | SAW, PULS, SINE, FOLD, XOR. The exact value inside each zone gives a different drone. |
| CUT | A gentle low-pass. |
| MOVE | Slow drift. |
| BRTH | The breath: off, slow, medium or fast; deeper towards the top of each zone. |
| REL | Release; top never falls. |

Character: **INTV** on BEAT with **SPRD** sets a throb. **BRTH** makes it swell and fade by itself. **WAVE** on FOLD
or XOR is harsh and metallic, SINE is the softest.

### WAVETABLE (WT): wavetable voice

Two oscillators reading the same wave from one of eight banks of 11 waves. Changing BANK takes a moment of silence.

| Knob | Does |
|---|---|
| PTCH | Pitch, always on a semitone. |
| BANK | VOX (vowels), METL (metallic), ADDT (additive), LFSR (noise-register patterns), CHIP (console waves), ODSA, VRBS, LQ-P. |
| POS | Position in the bank, morphing from wave to wave. |
| DRFT | Lets POS wander by itself, so a held note keeps changing. |
| CUT | A gentle low-pass; top is open. |
| DTUN | Detunes the second oscillator; bottom is one voice. |
| ATK, DEC | Attack and length; DEC at the top holds. |

Character: **BANK** and **POS** are the timbre. **DRFT** animates it. **DTUN** thickens. A long **ATK** with DEC held
makes a pad; ATK at zero and a short DEC makes a pluck.

### Scales on the synths

ATLANTIS, BLEEPS, REESE and PULSO have their own SCAL and KEY knobs: OFF, CHRO, MIN, PHRY, HARM, PHRD, DOR, LOC, PENT,
R5 (root and fifth) and DARK. These are separate from the sequencer's SCAL function (SHIFT + key 8), which works on
every synth with a PTCH knob. Use one or the other on a track.

## The 7 effects

The effects are always there. Each takes a trig on every beat, playing or stopped, at the tempo. Pick one in the FX
window and its knobs appear on the seven effect knobs. An effect nothing is sent to rests, and wakes with the first send.

### ECHO (EC)

A lo-fi echo that gives only the repeats. Longer times are darker.

| Knob | Does |
|---|---|
| TIME | 1/16, 1/8, 3/16 or 1/4 of a bar. |
| FB | How many repeats. Near the top they stop dying and keep circling. |
| LOFI | Darker and dirtier. |
| DRIV | How hard the sound hits the echo's clip. |
| DAMP | Each repeat darker than the last. |
| LOW | Each repeat loses more lows, so the echo stays out of the kick's way. |
| FEEL | STR straight, TRI triplet, DOT dotted; the H settings next to each freeze what is in the echo. |

Character: **TIME** and **FEEL** set the rhythm. **FB** high with **DAMP** is the dub echo that fades into the dark.
**LOFI** and **DRIV** make it dirty.

### REVERB (RV)

A small, dark reverb.

| Knob | Does |
|---|---|
| SIZE | XS, S, M, L, XL. Bigger is a larger and darker room. |
| DEC | Tail length, half a second to several seconds. |
| TONE | Centre is open. Below centre the tail darkens; above centre it loses its lows and gets thin. |
| DIRT | Saturates what goes in. |

Character: **SIZE** and **DEC** are the room. **TONE** above centre suits stabs and hats; below centre suits pads.
DEC and DIRT both at the top with a lot of signal hold the tail at full level for a couple of seconds.

### SIDECHAIN (SC)

Ducks what is sent to it on every beat. Turn the track's level down and its SC send up, so only the ducked copy is heard.

| Knob | Does |
|---|---|
| DPTH | How far it ducks, from nothing to silence. |
| HOLD | How long it stays down. |
| REL | How long it takes to come back. |
| CURV | The shape of the return: bottom is gentle, top is a hard pump. |

### FILTER (FG)

The groove filter: a resonant filter that an envelope opens on every beat. Level down, FG send up.

| Knob | Does |
|---|---|
| CUT, RES | Cutoff and resonance. |
| MODE | LP, BP or HP. |
| ENV | Above centre the envelope opens the filter, below it closes it. |
| ATK, DEC | The envelope's rise and fall. |
| DRIV | Input drive. |

### CRUSHER (CR) and CRUSH LT (CL)

Bit and sample-rate reduction. CRUSHER's drive folds the wave at high settings; CRUSH LT's drive is a plain hard clip.
Level down, send up to hear only the crushed sound.

| Knob | Does |
|---|---|
| BITS | Fewer bits as it goes up: noise and steps. |
| RATE | Lower sample rate as it goes up: aliasing and ring. |
| DRIV | Drive. On CRUSHER, above the first quarter the wave folds and gets brighter. |
| TONE | A low-pass after the crush; top is open. |
| MIX | From the clean sound to the crushed one. |
| ENV | On each beat pushes BITS and RATE: above centre crushes on the hit and cleans up, below does the opposite. |
| DEC | How long that takes. |

### RESSON (RN)

A resonator: it rings at a pitch with whatever is sent to it, turning drums and noise into notes and chords.

| Knob | Does |
|---|---|
| PTCH | The pitch it rings at. |
| CHRD | What it rings as: UNIS, OCT, 5TH, 4TH, MIN, MAJ. |
| DEC | How long it rings. |
| DAMP | How fast the ring loses its highs. |
| DTUN | Detune between its voices. |
| IN | How hard the sound goes in. |
| MIX | From the clean sound to the ring. |

It is loud: start with a low send.

## Recipes

- **Dub chord**: DUB STAB with EC send at about half and RV at a third. ECHO: TIME 3/16, FB high, DAMP in the middle.
- **Kick and rumble**: a kick-like BLEEPS on track 1 (low PTCH, short FDEC), SISMO on track 2 with a trig on every
  beat and PUMP up.
- **Pumping pad**: SWARM or BREATH with REL at the top, its level down and its SC send at the top. SIDECHAIN: DPTH high,
  REL to taste.
- **Acid line**: ATLANTIS with CUT low, RES and ENV high, DEC short; steps on 16ths; accents with SHIFT + VEL;
  SHIFT + SCAL to MIN.
- **Build and drop**: RISER with one trig on step 1 of each bar and LEN 8; on the drop bar change MODE to FALL.
- **Metal percussion from anything**: send a hat or a noise track to RESSON, CHRD on 5TH, DEC short.

## Kits, sounds and saving

- MPC's **PRESET** menu lists 16 kits. A kit sets the 16 tracks' synths and sounds, the effects' sounds and the sends,
  and writes its groove into pattern A1. The other patterns are kept.
- Each synth has **8 factory sounds** (160 in all), picked with the sound < > keys on the VOICE page.
- Everything you change is saved with the **MPC project**. There are no separate user sound slots yet.

## Q-Links

Each page has Q-Link pages; press the page's tab again to step through them.

| Page | Q-Link pages |
|---|---|
| FRONT | SOUND (the 8 sound knobs) · EFFECT (the 7 effect knobs and LVL) · STEP (SELECT, VELOCITY, the two random amounts, the FX window) |
| VOICE | A MACHINE · A TRACK FX · B MACHINE · B TRACK FX · SELECT (each side's track and machine) |
| MIXER | LEVEL · PAN · SEND EC · SEND RV · SEND SC · SEND FG · SEND CR · SEND CL · SEND RN · MASTER |

The little screens show the knob's real name for the track or effect in use, for example `T3 CUT` or `EC TIME`.

## MIDI and tempo

- Notes C1 to D#2 (36 to 51) play tracks 1 to 16. Any other note plays the selected track. The key's velocity is the
  trig's. With REC on, played notes are written into the steps.
- MAKINA follows MPC's tempo and transport. TAP gives it a tempo of its own; SHIFT on + TAP returns to MPC's.

## If something seems wrong

- **No effect is heard**: the track's send for that effect is down (MIXER page), or the track is muted.
- **SIDECHAIN, FILTER or a crusher seems to do nothing**: the clean track is covering it. Turn the track's level down.
- **SISMO or the RISER behave oddly**: SISMO wants a trig on every beat; the RISER wants one trig per bar or beat and
  no others.
- **A synth is silent**: its filter may be shut (raise CUT or LPF), its DEC may be at the bottom, or the step's gate
  may be very short (SHIFT on, SELECT / GATE to FRE).
- **A selector moves slowly**: that is on purpose. Machine, VOICE track and FX selectors move one step every quarter
  second so they cannot race through the list.

## Not in 0.1.2

- Saving your own sounds to slots (the panel has no SAVE key yet); your sounds are kept in the MPC project.
- An effect's own step pattern: the effects take a trig on every beat.
- CRUSHER's dither settings and the effects' own source pickers: the mixer's sends take their place.
- This version has been tested offline only; 0.1.0 and 0.1.1 were run on a Force.
