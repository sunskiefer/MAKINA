/* MAKINA -- one instance: the project in RAM, sixteen tracks each holding one Machinedrum USR machine (Rafael Cruz's,
 * translated to C: src/machines), the step sequencer, the track effects, the mixer with its sends and the front panel.
 *
 * The page format (FRONT, VOICE, MIXER), the step sequencer's workflow and the Force integration follow LXRXXL ZYNTH;
 * every sound comes from the machines in their pure state. GPL-3.0. */
#pragma once
#include <stdint.h>
#include <stddef.h>
#include "ids.h"
#include "machines/machines.h"

#define NUM_TRACKS    16
#define NUM_STEPS     64
#define NUM_BANKS     4
#define NUM_PATTERNS  (NUM_BANKS * 16)
#define NUM_SENDS     7
#define NUM_FX        NUM_SENDS  /* the seven effect machines: always there, one each, after the 16 tracks */
#define NUM_CH        (NUM_TRACKS + NUM_FX)
#define NUM_SOUNDS    8          /* factory sounds per machine (factory.c) */
#define SR            44100.0f
#define GATE_FREE     15         /* a step's gate: 0..14 a length, 15 the machine's own length (nothing closes it) */

/* ---------------------------------------------------------------- the project (what MPC's project keeps) */
typedef struct {
    uint8_t on;         /* the step plays */
    uint8_t vel;        /* 1..127, 0 = the default (100) */
    uint8_t gate;       /* 0..15 (GATE_LEN[] in 16ths; 15: free) */
    uint8_t pad;
} Step;

enum { PM_FWD, PM_REV, PM_PONG, PM_RND, PM_COUNT };
enum { ARP_OFF, ARP_UP, ARP_DOWN, ARP_UPDOWN, ARP_RND, ARP_COUNT };
#define NUM_SCALES 12

typedef struct {
    Step s[NUM_STEPS];
    uint8_t len;        /* 1..64 */
    uint8_t playMode;   /* PM_* */
    int8_t transp;      /* -24..+24 semitones (pitched machines) */
    uint8_t scale;      /* 0 = chromatic (no quantising) */
    uint8_t arp;        /* ARP_* */
    uint8_t pad[3];
} TrackPat;

typedef struct { TrackPat t[NUM_TRACKS]; } Pattern;

typedef struct {
    int8_t type;                         /* the machine: a track holds a synth 0..MK_SYNTHS-1, effect unit e holds MK_SYNTHS+e */
    int8_t oct;                          /* -1 OCT / +1 OCT: -3..+3 */
    uint8_t pad[2];
    uint8_t p[8];                        /* the machine's eight knobs 0..127, in the machine's own order */
    uint8_t mem[MK_COUNT][8];            /* each machine's knobs as last left on this track */
    uint8_t snd[MK_COUNT];               /* each machine's factory sound picked on this track */
    float tfx[8];                        /* the track effects: AMD AMF EQF EQG FLTF FLTW FLTQ SRR, 0..1 */
    float level, pan;                    /* 0..1 (level 0.8 = unity, pan 0.5 = centre) */
    float send[NUM_SENDS];               /* to each effect machine: EC RV SC FG CR CL RN */
} Track;

typedef struct {
    Track trk[NUM_CH];  /* the 16 tracks, then the seven effects EC RV SC FG CR CL RN (each fed by every track's send) */
    Pattern pats[NUM_PATTERNS];
    float bpm;          /* 0 = follow MPC's tempo and transport, else the instance's own tempo */
    float master;       /* 0..1, 0.8 = unity */
    uint16_t links;     /* bit t: track t plays the steps of the track before it */
    uint16_t mutes, solos;
    uint8_t fxSel;      /* the effect the FX window shows 0..6 */
    uint8_t pad;
} Project;

/* ---------------------------------------------------------------- one track's sound path (core.c) */
typedef struct {
    MKInst m;
    uint8_t dirty;                       /* knobs changed: written to the machine before the next block */
    uint8_t trig;                        /* a trig for the next block */
    uint8_t awake;                       /* rendered (a synth sleeps after long silence until its next trig) */
    uint32_t silent;                     /* blocks of silence */
    float velGain, gain, gainTo;         /* the step's velocity; the gate's gain now and where it goes */
    float gainStep;
    int32_t gateLeft;                    /* frames until the gate closes, < 0: free */
    int8_t arpSemi;                      /* this step's arpeggio offset */
    float out[MK_BLOCK];                 /* this block, after the gate and the track effects (before level) */
    float prev[MK_BLOCK];                /* the block before (sends from tracks after an effect) */
    /* the track effects */
    double amPh;
    float eqZ1, eqZ2, hpZ, lp1, lp2, srHold, srPh;
    float peak;                          /* for the track key's glow */
} Chan;

/* ---------------------------------------------------------------- the front panel modes (ui.c) */
enum Mode { MD_NORMAL, MD_VEL, MD_LAST, MD_PLAYMODE, MD_TRANSP, MD_SCALE, MD_ARP, MD_BANK, MD_PATTERN };

typedef struct Mk {
    Project p;
    uint8_t patSlot;                 /* the pattern that plays and that the keys edit (0..63) */
    uint8_t nextPat;                 /* queued for the pattern's end (0xff none) */
    uint8_t kit;                     /* the factory kit picked last (MPC's PRESET menu) */
    TrackPat clip;                   /* COPY / PASTE: one track's steps */
    uint8_t clipValid;

    Chan ch[NUM_CH];
    double fxBeat;                   /* the effects' clock while the sequencer is stopped, in beats (they take a trig on every beat) */
    float outL[MK_BLOCK], outR[MK_BLOCK];
    int outPos;                      /* frames of the block already given to MPC (MK_BLOCK: render the next) */

    struct {                         /* the sequencer (seq.c) */
        uint8_t running, recording;
        uint8_t freeRun;             /* started by the panel's PLAY while following MPC's tempo */
        double pos;                  /* position in 16ths since the start */
        uint32_t n;                  /* the absolute 16th that fires next */
        uint32_t patStart;
        uint8_t pos16[NUM_TRACKS];   /* the step each track played last */
        uint32_t cnt[NUM_TRACKS];    /* steps played since start (arp) */
        float bpm;
        uint8_t hostPlaying;
        int hostValid;
        double hostPpq, hostTempo;
        uint32_t frames;             /* frames since the last host time */
        uint32_t rng;
    } seq;

    struct {                         /* the front panel (ui.c) */
        uint8_t track;               /* the selected track 0..15 */
        uint8_t mode;                /* MD_* */
        uint8_t shift;               /* SHIFT: a toggle, on until pressed again */
        uint8_t bar;                 /* the bar the step keys show 0..3 */
        uint8_t sel;                 /* the selected step 0..63 */
        uint8_t bank;                /* the bank the PATTERN keys pick from */
        uint8_t vtrk[2];             /* VOICE page: the two tracks shown */
        uint8_t mixBank;             /* MIXER: 0 tracks 1-8, 1 tracks 9-16 */
        char msg[4];
        uint8_t msgDots;
        uint32_t msgUntil;
        uint32_t flash[NUM_BUTTONS];
        uint32_t pressFlip[NUM_BUTTONS];
        float encPos[2];             /* SELECT/GATE, VELOCITY: where each knob stands (< 0: at its value) */
        float velPos;                /* VELOCITY outside a function: the knob's own position (it does not follow the step) */
        uint32_t stepAt[8];          /* the selectors (machine, track, FX): when each last moved one step (they step slowly) */
        uint8_t encMode[2];
        double lastTap;
        int taps;
        uint8_t rndAmt, srndAmt;     /* 0..10 (tens of %) */
        uint32_t rndFlash, srndFlash;
        uint8_t allMuted;
        uint16_t mutesKept;
    } ui;

    uint32_t clock;                  /* frames since the instance started */
    uint32_t displayRev;
    uint32_t rnd;
    int16_t touched;                 /* the plugin parameter last edited (the readout), -1 none, TOUCH_MSG */
    char readout[96];
    char dataDir[512];
} Mk;
#define TOUCH_MSG (-2)

/* core.c */
int  mk_core_open(Mk *x);                     /* the machines' memory; 0 on failure */
void mk_core_close(Mk *x);
void mk_core_init(Mk *x);
void mk_render(Mk *x, float *L, float *R, int n);
float mk_tempo(Mk *x);
int  mk_trackSrc(Mk *x, int t);
const TrackPat *mk_trackPat(Mk *x, int t);
void trk_setMachine(Mk *x, int t, int type);  /* another synth on a track (its knobs come back from the track's memory); the same one: nothing */
void fx_trigAll(Mk *x);                       /* the effects' trig (every beat) */
void trk_setKnob(Mk *x, int t, int k, int v); /* knob k (machine order) 0..127 */
void trk_sound(Mk *x, int t, int idx);        /* a factory sound of the track's machine */
void trk_refresh(Mk *x, int t);               /* the knobs written to the machine again (pitch offsets changed) */
void trk_trig(Mk *x, int t, int vel, int gate, int step);
void trk_kill(Mk *x, int t);
int  trk_vis(int type, int k);                /* visible knob k of a machine -> its parameter index, -1 none */
int  trk_nvis(int type);
static inline Pattern *mk_pat(Mk *x) { return &x->p.pats[x->patSlot]; }
static inline TrackPat *mk_edit(Mk *x) { return &x->p.pats[x->patSlot].t[x->ui.track]; }
extern const float GATE_LEN[16];

/* factory.c */
void mk_initProject(Project *p);
void mk_factory(Mk *x);
const uint8_t *factory_sound(int type, int idx);       /* eight knob values */
const char *factory_soundName(int type, int idx);
int factory_kits(void);
const char *factory_kitName(int k);
void factory_kit(Mk *x, int k);

/* seq.c */
void seq_start(Mk *x);
void seq_stop(Mk *x);
void seq_hostTime(Mk *x, int playing, double ppq, double tempo);
void seq_advance(Mk *x, int frames);
void seq_loadPattern(Mk *x, uint8_t pat);
void seq_queuePattern(Mk *x, uint8_t pat);
void seq_record(Mk *x, uint8_t track, uint8_t vel);
void seq_randomTrack(Mk *x, int track, int pct);
uint8_t seq_quantise(int note, uint8_t scale);
int seq_arpOffset(Mk *x, int t, const TrackPat *tp, int base);
const char *seq_scaleName(uint8_t s);

/* ui.c */
void ui_init(Mk *x);
void ui_press(Mk *x, int b);
int  ui_led(Mk *x, int b);
void ui_knob(Mk *x, int which, float norm);   /* SELECT/GATE (0) and VELOCITY (1) */
float ui_knobGet(Mk *x, int which);
void ui_message(Mk *x, const char *text, uint8_t dots, int ms);
void ui_display(Mk *x, char out[4], uint8_t *dots);
void ui_midiNote(Mk *x, uint8_t ch, uint8_t note, uint8_t vel);
void ui_readout(Mk *x, char *buf, int n);
void ui_touch(Mk *x, int param);
void ui_knobText(Mk *x, int t, int k, char *buf, int n);   /* knob k (machine order) of track t as text */
void ui_say(Mk *x, const char *fmt, ...);
void ui_fxSelect(Mk *x, int e);               /* the FX window: effect e (0..6) */
void ui_randomSound(Mk *x, int t, int pct);

/* store.c */
char *store_serialize(Mk *x, int *len);
int store_deserialize(Mk *x, const char *text);

static inline float clampf(float v, float lo, float hi) { return v < lo ? lo : v > hi ? hi : v; }
static inline uint32_t mk_rand(uint32_t *s) { *s = *s * 1664525u + 1013904223u; return *s >> 8; }
