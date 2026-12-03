/* MAKINA -- the step sequencer (the LXRXXL ZYNTH one, for trigs): 64 patterns in 4 banks of 16, each track with its own
 * length up to 64 steps in 4 bars, per step a trig, a velocity and a gate, per track PLAY MODE, TRNS, SCAL and ARP
 * (those three move the pitch of pitched machines), MPC's grid and transport.
 *
 * Timing: positions are in 16ths. Following MPC (the default) the position is MPC's song position (ppqPos x 4), so the
 * steps sit on MPC's grid; otherwise the instance's own tempo runs the clock. A trig starts on the machine's next
 * 32-sample block (0.7 ms), as on the Machinedrum. GPL-3.0. */
#include <math.h>
#include <string.h>
#include "mk.h"

static const uint16_t SCALES[NUM_SCALES] = {
    0xFFF,
    (1 << 0) | (1 << 2) | (1 << 4) | (1 << 5) | (1 << 7) | (1 << 9) | (1 << 11),   /* MAJ */
    (1 << 0) | (1 << 2) | (1 << 3) | (1 << 5) | (1 << 7) | (1 << 8) | (1 << 10),   /* MIN */
    (1 << 0) | (1 << 2) | (1 << 3) | (1 << 5) | (1 << 7) | (1 << 9) | (1 << 10),   /* DOR */
    (1 << 0) | (1 << 1) | (1 << 3) | (1 << 5) | (1 << 7) | (1 << 8) | (1 << 10),   /* PHR */
    (1 << 0) | (1 << 2) | (1 << 4) | (1 << 6) | (1 << 7) | (1 << 9) | (1 << 11),   /* LYD */
    (1 << 0) | (1 << 2) | (1 << 4) | (1 << 5) | (1 << 7) | (1 << 9) | (1 << 10),   /* MIX */
    (1 << 0) | (1 << 1) | (1 << 3) | (1 << 5) | (1 << 6) | (1 << 8) | (1 << 10),   /* LOC */
    (1 << 0) | (1 << 2) | (1 << 3) | (1 << 5) | (1 << 7) | (1 << 8) | (1 << 11),   /* HMN */
    (1 << 0) | (1 << 2) | (1 << 4) | (1 << 7) | (1 << 9),                          /* PMJ */
    (1 << 0) | (1 << 3) | (1 << 5) | (1 << 7) | (1 << 10),                         /* PMN */
    (1 << 0) | (1 << 3) | (1 << 5) | (1 << 6) | (1 << 7) | (1 << 10),              /* BLU */
};
static const char *const SCALE_NAMES[NUM_SCALES] = {"CHR", "MAJ", "MIN", "DOR", "PHR", "LYD", "MIX", "LOC", "HMN", "PMJ", "PMN", "BLU"};

const char *seq_scaleName(uint8_t s) { return SCALE_NAMES[s < NUM_SCALES ? s : 0]; }

/* the nearest scale note at or below (root C) */
uint8_t seq_quantise(int note, uint8_t scale)
{
    int n = note < 0 ? 0 : note > 127 ? 127 : note, k;
    const uint16_t m = SCALES[scale < NUM_SCALES ? scale : 0];
    for (k = 0; k < 12; k++, n--) {
        if (n < 0) return 0;
        if (m & (1u << (n % 12))) return (uint8_t)n;
    }
    return (uint8_t)(note < 0 ? 0 : note > 127 ? 127 : note);
}

static int scale_up(int note, int degrees, uint8_t scale)
{
    const uint16_t m = SCALES[scale < NUM_SCALES ? scale : 0];
    int n = note;
    if (scale == 0) return note + (degrees == 2 ? 4 : degrees == 4 ? 7 : degrees >= 12 ? 12 : 0);   /* chromatic: a major chord */
    while (degrees > 0) {
        n++;
        if (m & (1u << (((n % 12) + 12) % 12))) degrees--;
    }
    return n;
}

/* this step's arpeggio offset in semitones above `base` (root, 3rd, 5th, octave of the track's scale) */
int seq_arpOffset(Mk *x, int t, const TrackPat *tp, int base)
{
    static const int updown[6] = {0, 1, 2, 3, 2, 1};
    const uint32_t c = x->seq.cnt[t]++;
    int d;
    switch (tp->arp) {
    case ARP_UP: d = (int)(c % 4); break;
    case ARP_DOWN: d = 3 - (int)(c % 4); break;
    case ARP_UPDOWN: d = updown[c % 6]; break;
    case ARP_RND: d = (int)(mk_rand(&x->seq.rng) % 4); break;
    default: return 0;
    }
    if (tp->scale) base = seq_quantise(base, tp->scale);
    return scale_up(base, d == 3 ? (tp->scale ? __builtin_popcount(SCALES[tp->scale < NUM_SCALES ? tp->scale : 0]) : 12) : d * 2, tp->scale) - base;
}

static uint8_t pattern_length(Mk *x)
{
    uint8_t t, m = 1;
    const Pattern *p = mk_pat(x);
    for (t = 0; t < NUM_TRACKS; t++)
        if (p->t[t].len > m) m = p->t[t].len;
    return m;
}

void seq_loadPattern(Mk *x, uint8_t pat)
{
    int t;
    if (pat >= NUM_PATTERNS) return;
    x->patSlot = pat;
    for (t = 0; t < NUM_TRACKS; t++) trk_refresh(x, t);   /* the new pattern's TRNS and SCAL */
    x->displayRev++;
}

void seq_queuePattern(Mk *x, uint8_t pat)
{
    if (pat >= NUM_PATTERNS) return;
    if (!x->seq.running) { seq_loadPattern(x, pat); x->nextPat = 0xff; return; }
    x->nextPat = pat;
}

static double per_frame(Mk *x) { return mk_tempo(x) / 60.0 / SR * 4.0; }   /* 16ths per frame */

static uint8_t step_of(Mk *x, const TrackPat *tp, uint32_t k)
{
    const uint32_t L = tp->len ? tp->len : 16;
    switch (tp->playMode) {
    case PM_REV: return (uint8_t)(L - 1 - k % L);
    case PM_PONG: {
        uint32_t q;
        if (L < 2) return 0;
        q = k % (2 * L - 2);
        return (uint8_t)(q < L ? q : 2 * L - 2 - q);
    }
    case PM_RND: return (uint8_t)(mk_rand(&x->seq.rng) % L);
    default: return (uint8_t)(k % L);
    }
}

static void fire_step(Mk *x, uint32_t n)
{
    int t;
    uint32_t rel;
    const uint8_t patLen = pattern_length(x);
    if (n > x->seq.patStart && (n - x->seq.patStart) % patLen == 0) {
        if (x->nextPat != 0xff) { seq_loadPattern(x, x->nextPat); x->nextPat = 0xff; }
        x->seq.patStart = n;
    }
    rel = n - x->seq.patStart;
    if (rel % 4 == 0) fx_trigAll(x);   /* the effects: a trig on every beat */
    for (t = 0; t < NUM_TRACKS; t++) {
        const TrackPat *tp = mk_trackPat(x, t);
        const uint8_t s = step_of(x, tp, rel);
        const Step *st = &tp->s[s];
        x->seq.pos16[t] = s;
        if (!st->on || (x->p.mutes & (1u << t))) continue;
        trk_trig(x, t, st->vel, st->gate, s);
    }
    x->displayRev++;
}

static void begin_at(Mk *x, double pos)
{
    int t;
    const uint8_t patLen = pattern_length(x);
    x->seq.pos = pos;
    x->seq.n = (uint32_t)ceil(pos - 1e-9);
    x->seq.patStart = x->seq.n - (x->seq.n % patLen);   /* MPC's bar 1 is step 1 */
    for (t = 0; t < NUM_TRACKS; t++) x->seq.cnt[t] = 0;
}

void seq_start(Mk *x)
{
    x->seq.running = 1;
    x->seq.freeRun = (uint8_t)!(x->p.bpm == 0 && x->seq.hostValid && x->seq.hostPlaying);
    begin_at(x, x->seq.freeRun ? 0.0 : x->seq.hostPpq * 4.0 + x->seq.frames * per_frame(x));
    x->displayRev++;
}

void seq_stop(Mk *x)
{
    x->seq.running = 0;
    x->seq.freeRun = 0;
    if (x->nextPat != 0xff) { seq_loadPattern(x, x->nextPat); x->nextPat = 0xff; }
    x->displayRev++;
}

/* MPC's transport and tempo, once per host block (engine.c) */
void seq_hostTime(Mk *x, int playing, double ppq, double tempo)
{
    const int was = x->seq.hostPlaying;
    x->seq.hostValid = 1;
    if (tempo > 0) x->seq.hostTempo = tempo;
    x->seq.hostPpq = ppq;
    x->seq.hostPlaying = (uint8_t)(playing != 0);
    /* what is left of the machines' block plays first: the next block starts that many frames into MPC's block */
    x->seq.frames = (uint32_t)(MK_BLOCK - (x->outPos > MK_BLOCK ? MK_BLOCK : x->outPos));
    if (x->p.bpm != 0) return;   /* its own tempo: MPC's transport doesn't drive it */
    if (playing && !was) {
        if (x->seq.running) seq_stop(x);
        seq_start(x);
    } else if (!playing && was) {
        if (!x->seq.freeRun && x->seq.running) seq_stop(x);
    } else if (playing && x->seq.running && !x->seq.freeRun) {
        const double p = ppq * 4.0;   /* a loop or a locate: back to MPC's position */
        if (p < x->seq.pos - 0.25 || p > x->seq.pos + 4.0) begin_at(x, p);
    }
}

static int following(Mk *x) { return x->p.bpm == 0 && x->seq.hostValid && !x->seq.freeRun && x->seq.hostPlaying; }

/* the clock over one block of the machines: every step due inside it fires */
void seq_advance(Mk *x, int frames)
{
    double p1;
    if (!x->seq.running) { x->seq.frames += (uint32_t)frames; return; }
    if (following(x)) p1 = x->seq.hostPpq * 4.0 + (x->seq.frames + frames) * per_frame(x);
    else p1 = x->seq.pos + frames * per_frame(x);
    x->seq.frames += (uint32_t)frames;
    if (p1 < x->seq.pos) p1 = x->seq.pos;
    /* a step fires on the block it falls in: those up to this block's end */
    while ((double)x->seq.n < p1 - 1e-9 && x->seq.running) {
        fire_step(x, x->seq.n);
        x->seq.n++;
    }
    x->seq.pos = p1;
}

/* ---------------------------------------------------------------- recording: a played trig goes to the nearest step */
void seq_record(Mk *x, uint8_t track, uint8_t vel)
{
    TrackPat *tp = &mk_pat(x)->t[track];
    uint8_t s;
    const uint32_t L = tp->len ? tp->len : 16;
    if (x->seq.running) {
        const uint32_t nq = (uint32_t)floor(x->seq.pos + 0.5);
        s = (uint8_t)((nq >= x->seq.patStart ? nq - x->seq.patStart : 0) % L);
    } else {
        s = x->ui.sel;
        x->ui.sel = (uint8_t)((x->ui.sel + 1) % L);
        x->ui.bar = (uint8_t)(x->ui.sel / 16);
    }
    tp->s[s].on = 1;
    tp->s[s].vel = vel > 127 ? 127 : vel;
    x->displayRev++;
}

/* STEP RANDOM / RND: new trigs for a track (track < 0: every track). pct: how many steps change, 0..100.
 * Strong beats are likelier, velocities move a little, the gate stays the track's. */
void seq_randomTrack(Mk *x, int track, int pct)
{
    int t, i;
    for (t = 0; t < NUM_TRACKS; t++) {
        TrackPat *tp;
        int L;
        if (track >= 0 && t != track) continue;
        tp = &mk_pat(x)->t[t];
        L = tp->len ? tp->len : 16;
        for (i = 0; i < L; i++) {
            const int beat = i % 4 == 0, half = i % 2 == 0;
            const int chance = beat ? 55 : half ? 30 : 14;
            if ((int)(mk_rand(&x->rnd) % 100) >= pct) continue;
            tp->s[i].on = (uint8_t)((int)(mk_rand(&x->rnd) % 100) < chance);
            tp->s[i].vel = (uint8_t)(beat ? 110 + mk_rand(&x->rnd) % 18 : 60 + mk_rand(&x->rnd) % 50);
        }
    }
    x->displayRev++;
}
