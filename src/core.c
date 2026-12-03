/* MAKINA -- the sound path: each track's machine (32-sample blocks, as on the Machinedrum: TRIG then RENDER), the gate and
 * velocity, the track effects, the sends into the effect machines and the mixer. GPL-3.0. */
#include <math.h>
#include <string.h>
#include "mk.h"

const float GATE_LEN[16] = {0.125f, 0.25f, 0.5f, 0.75f, 1, 1.5f, 2, 3, 4, 6, 8, 12, 16, 24, 32, 0};

float mk_tempo(Mk *x)
{
    if (x->p.bpm > 0.f) return x->p.bpm;
    return x->seq.hostTempo > 0 ? (float)x->seq.hostTempo : 120.f;
}

int mk_trackSrc(Mk *x, int t)
{
    while (t > 0 && (x->p.links & (1u << t))) t--;   /* linked: the steps of the track before it */
    return t;
}

/* an effect has no steps of its own (it takes a trig on every beat): a plain pattern, no TRNS, SCAL or ARP */
static const TrackPat FX_PAT = {.len = 16};
const TrackPat *mk_trackPat(Mk *x, int t) { return t >= NUM_TRACKS ? &FX_PAT : &mk_pat(x)->t[mk_trackSrc(x, t)]; }

/* ---------------------------------------------------------------- which knobs a machine shows
 * The mixer's sends replace the effects' own source pickers: TRK (which track before) and L1..L4 (the four tracks
 * before) stay at their defaults and are not shown. */
static signed char VIS[MK_COUNT][8];
static unsigned char NVIS[MK_COUNT], visReady;

static void vis_build(void)
{
    int m, k;
    for (m = 0; m < MK_COUNT; m++) {
        int n = 0;
        for (k = 0; k < 8; k++) VIS[m][k] = -1;
        for (k = 0; k < mk_defs[m].nparams; k++) {
            const char *nm = mk_defs[m].p[k].name;
            if (mk_defs[m].efx && (!strcmp(nm, "TRK") || (nm[0] == 'L' && nm[1] >= '1' && nm[1] <= '4' && !nm[2]))) continue;
            VIS[m][n++] = (signed char)k;
        }
        NVIS[m] = (unsigned char)n;
    }
    visReady = 1;
}

int trk_vis(int type, int k)
{
    if (!visReady) vis_build();
    return (type < 0 || type >= MK_COUNT || k < 0 || k > 7) ? -1 : VIS[type][k];
}

int trk_nvis(int type)
{
    if (!visReady) vis_build();
    return (type < 0 || type >= MK_COUNT) ? 0 : NVIS[type];
}

/* ---------------------------------------------------------------- the knobs into the machine
 * PTCH takes the track's TRNS, the -1 / +1 OCT keys, the arpeggio and SCAL (pitched machines only):
 *   the Machinedrum tuning (transform "pitch"): 16 settings an octave from 43.07 Hz (MIDI note 28.77);
 *   DRV-SI and DRV-RS: their own curve, 4 settings a semitone from G0 (MIDI note 19). */
static void write_knobs(Mk *x, int t)
{
    const Track *tr = &x->p.trk[t];
    Chan *c = &x->ch[t];
    const TrackPat *tp = mk_trackPat(x, t);
    const int type = tr->type;
    int k;
    if (type < 0) return;
    for (k = 0; k < mk_defs[type].nparams; k++) mk_set(&c->m, k, tr->p[k]);
    {
        const int semi = tp->transp + 12 * tr->oct + c->arpSemi;
        if (semi || tp->scale) {
            if (mk_defs[type].p[0].transform == 5) {
                double note = 28.7705 + 0.75 * tr->p[0] + semi;
                if (tp->scale) note = seq_quantise((int)floor(note + 0.5), tp->scale);
                {
                    double w = 2048.0 * pow(2.0, (note - 28.7705) / 12.0);
                    c->m.c.y[MK_R6 + 1] = (u32)(w < 1 ? 1 : w > 4194303.0 ? 4194303.0 : w + 0.5);
                }
            } else if (!strcmp(mk_defs[type].p[0].name, "PTCH")) {   /* SI, RS */
                int v = tr->p[0] + 4 * semi;
                if (tp->scale) v = (seq_quantise(19 + (v + 2) / 4, tp->scale) - 19) * 4;
                mk_set(&c->m, 0, v < 0 ? 0 : v > 127 ? 127 : v);
            }
        }
    }
    c->dirty = 0;
}

void trk_refresh(Mk *x, int t) { x->ch[t].dirty = 1; }

static void wake(Chan *c) { c->awake = 1; c->silent = 0; }

void trk_setKnob(Mk *x, int t, int k, int v)
{
    Track *tr = &x->p.trk[t];
    if (tr->type < 0 || k < 0 || k >= mk_defs[tr->type].nparams) return;
    {
        const MKParam *q = &mk_defs[tr->type].p[k];
        v = v < q->lo ? q->lo : v > q->hi ? q->hi : v;
    }
    tr->p[k] = (uint8_t)v;
    tr->mem[tr->type][k] = (uint8_t)v;
    x->ch[t].dirty = 1;
    wake(&x->ch[t]);
}

static void chan_reset(Chan *c)
{
    c->velGain = c->gain = c->gainTo = 100.f / 127.f;
    c->gainStep = 0;
    c->gateLeft = -1;
    c->arpSemi = 0;
    c->trig = 0;
    c->silent = 0;
    c->amPh = 0;
    c->eqZ1 = c->eqZ2 = c->hpZ = c->lp1 = c->lp2 = c->srHold = c->srPh = 0;
    memset(c->out, 0, sizeof c->out);
    memset(c->prev, 0, sizeof c->prev);
}

void trk_setMachine(Mk *x, int t, int type)
{
    Track *tr = &x->p.trk[t];
    Chan *c = &x->ch[t];
    if (t < 0 || t >= NUM_TRACKS) return;       /* the effects keep their machines */
    if (type < 0) type = 0;
    if (type >= MK_SYNTHS) type = MK_SYNTHS - 1;
    if (type == tr->type) return;               /* the machine it already has: it keeps playing */
    if (tr->type >= 0 && tr->type < MK_COUNT) memcpy(tr->mem[tr->type], tr->p, 8);
    tr->type = (int8_t)type;
    memcpy(tr->p, tr->mem[type], 8);
    mk_load(&c->m, type, t);
    chan_reset(c);
    c->awake = (uint8_t)mk_defs[type].efx;      /* an effect always runs; a synth from its first trig */
    write_knobs(x, t);
    x->displayRev++;
}

void trk_sound(Mk *x, int t, int idx)
{
    Track *tr = &x->p.trk[t];
    int k;
    if (tr->type < 0) return;
    idx = ((idx % NUM_SOUNDS) + NUM_SOUNDS) % NUM_SOUNDS;
    tr->snd[tr->type] = (uint8_t)idx;
    for (k = 0; k < mk_defs[tr->type].nparams; k++) {
        /* the knobs the mixer's sends replace keep their defaults */
        int shown = 0, j;
        for (j = 0; j < 8; j++) if (trk_vis(tr->type, j) == k) shown = 1;
        trk_setKnob(x, t, k, shown ? factory_sound(tr->type, idx)[k] : mk_defs[tr->type].p[k].def);
    }
    x->displayRev++;
}

void trk_trig(Mk *x, int t, int vel, int gate, int step)
{
    Chan *c = &x->ch[t];
    const Track *tr = &x->p.trk[t];
    const TrackPat *tp = mk_trackPat(x, t);
    if (tr->type < 0) return;
    (void)step;
    if (tp->arp != ARP_OFF) {
        const int base = mk_defs[tr->type].p[0].transform == 5 ? (int)floor(28.7705 + 0.75 * tr->p[0] + tp->transp + 12 * tr->oct + 0.5)
                                                                : 19 + tr->p[0] / 4 + tp->transp + 12 * tr->oct;
        const int a = seq_arpOffset(x, t, tp, base);
        if (a != c->arpSemi) { c->arpSemi = (int8_t)a; c->dirty = 1; }
    } else if (c->arpSemi) { c->arpSemi = 0; c->dirty = 1; }
    c->trig = 1;
    wake(c);
    if (!mk_defs[tr->type].efx) {
        c->velGain = (vel ? vel : 100) / 127.f;
        c->gainTo = c->velGain;
        c->gainStep = (c->gainTo - c->gain) / MK_BLOCK;
        if (gate >= GATE_FREE || gate < 0) c->gateLeft = -1;
        else c->gateLeft = (int32_t)(GATE_LEN[gate] * 60.0 / mk_tempo(x) / 4.0 * SR);
    }
}

void fx_trigAll(Mk *x)
{
    int e;
    for (e = 0; e < NUM_FX; e++) if (x->ch[NUM_TRACKS + e].awake) x->ch[NUM_TRACKS + e].trig = 1;   /* a resting effect: on its waking */
}

void trk_kill(Mk *x, int t)
{
    Chan *c = &x->ch[t];
    if (x->p.trk[t].type >= 0 && !mk_defs[x->p.trk[t].type].efx) { c->gainTo = 0; c->gainStep = -c->gain / 220.f; c->gateLeft = -1; }
}

/* ---------------------------------------------------------------- setup */
int mk_core_open(Mk *x)
{
    int t, ok = 1;
    for (t = 0; t < NUM_CH; t++) ok &= mk_open(&x->ch[t].m);
    if (!ok) mk_core_close(x);
    return ok;
}

void mk_core_close(Mk *x)
{
    int t;
    for (t = 0; t < NUM_CH; t++) mk_close(&x->ch[t].m);
}

/* the project's machines loaded into the tracks (after a new project is put in x->p) */
void mk_core_init(Mk *x)
{
    int t;
    for (t = 0; t < NUM_CH; t++) {
        Track *tr = &x->p.trk[t];
        Chan *c = &x->ch[t];
        const int type = t >= NUM_TRACKS ? MK_SYNTHS + t - NUM_TRACKS : tr->type < 0 || tr->type >= MK_SYNTHS ? 0 : tr->type;
        if (type != tr->type) memcpy(tr->p, tr->mem[type], 8);
        tr->type = (int8_t)type;
        mk_load(&c->m, type, t);
        chan_reset(c);
        c->awake = (uint8_t)mk_defs[type].efx;
        write_knobs(x, t);
    }
    for (t = NUM_TRACKS; t < NUM_CH; t++) x->ch[t].trig = 1;
    /* (the effects start: the reverb needs one trig, the echo measures the beat from them) */
    x->fxBeat = 0;
    x->outPos = MK_BLOCK;
}

/* ---------------------------------------------------------------- the track effects (MAKINA's own code, after the
 * Machinedrum's track page: AMD AMF amplitude modulation, EQF EQG one band of EQ, FLTF FLTW FLTQ a band-pass made of a
 * high-pass at FLTF and a low-pass FLTW above it, SRR sample-rate reduction). Each one is skipped at its neutral setting. */
static void track_fx(Chan *c, const float *f, float *b)
{
    int i;
    if (f[0] > 0.004f) {
        const double inc = 0.5 * pow(2.0, 11.0 * f[1]) / SR;
        const float d = f[0];
        for (i = 0; i < MK_BLOCK; i++) {
            b[i] *= 1.f - d * (0.5f - 0.5f * (float)cos(6.283185307179586 * c->amPh));
            c->amPh += inc;
            if (c->amPh >= 1.0) c->amPh -= 1.0;
        }
    }
    if (fabsf(f[3] - 0.5f) > 0.01f) {   /* a peak or a dip of up to 12 dB, Q 1 (a state-variable band-pass added) */
        const float g = tanf(3.14159265f * clampf(60.f * powf(2.f, 8.f * f[2]), 40.f, 16000.f) / SR);
        const float k = 1.f, a1 = 1.f / (1.f + g * (g + k)), a2 = g * a1, a3 = g * a2;
        const float amt = powf(10.f, (f[3] - 0.5f) * 24.f / 20.f) - 1.f;
        for (i = 0; i < MK_BLOCK; i++) {
            const float v3 = b[i] - c->eqZ2, v1 = a1 * c->eqZ1 + a2 * v3, v2 = c->eqZ2 + a2 * c->eqZ1 + a3 * v3;
            c->eqZ1 = 2.f * v1 - c->eqZ1;
            c->eqZ2 = 2.f * v2 - c->eqZ2;
            b[i] += amt * k * v1;
        }
    }
    {
        const float base = 20.f * powf(2.f, 10.f * f[4]);
        const float top = base * powf(2.f, 10.f * f[5]);
        const float q = 0.5f + 7.5f * f[6] * f[6];
        if (f[4] > 0.004f) {   /* high-pass (one pole below 0.3 of Q, resonance from the low-pass side) */
            const float a = 1.f - expf(-6.2831853f * clampf(base, 20.f, 18000.f) / SR);
            for (i = 0; i < MK_BLOCK; i++) { c->hpZ += a * (b[i] - c->hpZ); b[i] -= c->hpZ; }
        }
        if (top < 19000.f || f[6] > 0.004f) {
            const float g = tanf(3.14159265f * clampf(top, 30.f, 19000.f) / SR), k = 1.f / q;
            const float a1 = 1.f / (1.f + g * (g + k)), a2 = g * a1, a3 = g * a2;
            for (i = 0; i < MK_BLOCK; i++) {
                const float v3 = b[i] - c->lp2, v1 = a1 * c->lp1 + a2 * v3, v2 = c->lp2 + a2 * c->lp1 + a3 * v3;
                c->lp1 = 2.f * v1 - c->lp1;
                c->lp2 = 2.f * v2 - c->lp2;
                b[i] = v2;
            }
        }
    }
    if (f[7] > 0.004f) {
        const float inc = powf(2.f, -7.f * f[7]);
        for (i = 0; i < MK_BLOCK; i++) {
            c->srPh += inc;
            if (c->srPh >= 1.f) { c->srPh -= 1.f; c->srHold = b[i]; }
            b[i] = c->srHold;
        }
    }
}

static int audible(Mk *x, int t)
{
    if (t >= NUM_TRACKS) return 1;   /* an effect: it carries only what audible tracks send it */
    if (x->p.mutes & (1u << t)) return 0;
    return !x->p.solos || (x->p.solos & (1u << t));
}

static inline u32 to_word(float v)
{
    if (v > 0.999999f) v = 0.999999f;
    if (v < -1.f) v = -1.f;
    return (u32)(s32)(v * 8388607.f) & M24;
}

static inline float soft(float v)
{
    if (v > 3.f) return 1.f;
    if (v < -3.f) return -1.f;
    return v * (27.f + v * v) / (27.f + 9.f * v * v);
}

/* one block of 32 frames: the sequencer first (its trigs fall on this block), then every track in order */
static void block(Mk *x)
{
    int t, u, i;
    seq_advance(x, MK_BLOCK);
    if (!x->seq.running) {   /* stopped: the effects still take their trig on every beat, at the tempo */
        x->fxBeat += MK_BLOCK * (double)mk_tempo(x) / 60.0 / SR;
        if (x->fxBeat >= 1.0) { x->fxBeat -= floor(x->fxBeat); fx_trigAll(x); }
    }
    memset(x->outL, 0, sizeof x->outL);
    memset(x->outR, 0, sizeof x->outR);
    for (t = 0; t < NUM_CH; t++) {
        Chan *c = &x->ch[t];
        const Track *tr = &x->p.trk[t];
        const MKDef *d = &mk_defs[tr->type];
        float b[MK_BLOCK];
        memcpy(c->prev, c->out, sizeof c->prev);
        float fed = 0;
        if (c->dirty) write_knobs(x, t);
        if (d->efx) {   /* an effect nothing is sent to rests once its tail is over, and starts again with the first send */
            for (u = 0; u < NUM_TRACKS; u++) if (audible(x, u)) fed += x->p.trk[u].send[tr->type - MK_SYNTHS];
            if (fed >= 0.0005f && !c->awake) { c->awake = 1; c->silent = 0; c->trig = 1; }
        }
        if (!c->awake) { c->trig = 0; memset(c->out, 0, sizeof c->out); continue; }
        if (d->efx) {
            /* its input: every track's send to this effect (the tracks come first: this block's sound) */
            const int e = tr->type - MK_SYNTHS;
            u32 *in = mk_in(&c->m, 0), *o = mk_out(&c->m);
            memset(b, 0, sizeof b);
            for (u = 0; u < NUM_TRACKS; u++) {
                const float s = x->p.trk[u].send[e];
                const float *src = x->ch[u].out;
                if (s < 0.0005f || !audible(x, u)) continue;
                for (i = 0; i < MK_BLOCK; i++) b[i] += s * src[i];
            }
            for (i = 0; i < MK_BLOCK; i++) { in[i] = to_word(b[i]); in[32 + i] = 0; in[64 + i] = 0; o[i] = 0; }
        } else if (t > 0 && !strcmp(d->tag, "SI")) {
            /* DRV-SI listens to the track before it (the pump), as on the Machinedrum */
            u32 *in = mk_in(&c->m, 0);
            for (i = 0; i < MK_BLOCK; i++) in[i] = to_word(x->ch[t - 1].out[i]);
        }
        if (c->trig) { c->trig = 0; mk_call(&c->m, MK_TRIG); }
        mk_call(&c->m, MK_RENDER);
        {
            const u32 *o = mk_out(&c->m);
            float pk = 0;
            for (i = 0; i < MK_BLOCK; i++) { b[i] = (float)S24(o[i]) * (1.f / 8388608.f); if (fabsf(b[i]) > pk) pk = fabsf(b[i]); }
            c->peak = pk;
            if (d->efx) {   /* (the echo stays up: it measures the beat from its trigs) */
                if (fed < 0.0005f && pk < 1e-6f && t != NUM_TRACKS) { if (++c->silent > 2756) c->awake = 0; } else c->silent = 0;
            } else {
                /* a synth with nothing coming out for two seconds sleeps until its next trig or knob move */
                if (pk < 1e-6f) { if (++c->silent > 2756) c->awake = 0; } else c->silent = 0;
                if (c->gateLeft >= 0 && (c->gateLeft -= MK_BLOCK) <= 0) { c->gateLeft = -1; c->gainTo = 0; c->gainStep = -c->gain / 220.f; }
                for (i = 0; i < MK_BLOCK; i++) {
                    if (c->gain != c->gainTo) {
                        c->gain += c->gainStep;
                        if ((c->gainStep > 0 && c->gain > c->gainTo) || (c->gainStep < 0 && c->gain < c->gainTo) || c->gainStep == 0) c->gain = c->gainTo;
                    }
                    b[i] *= c->gain;
                }
            }
        }
        track_fx(c, tr->tfx, b);
        memcpy(c->out, b, sizeof b);
        if (audible(x, t)) {
            const float lv = tr->level / 0.8f, g = lv * lv * 0.5f;
            const float gl = g * (tr->pan < 0.5f ? 1.f : 2.f * (1.f - tr->pan)), gr = g * (tr->pan > 0.5f ? 1.f : 2.f * tr->pan);
            for (i = 0; i < MK_BLOCK; i++) { x->outL[i] += gl * b[i]; x->outR[i] += gr * b[i]; }
        }
    }
    {
        const float mv = x->p.master / 0.8f, m = mv * mv;
        for (i = 0; i < MK_BLOCK; i++) { x->outL[i] = soft(x->outL[i] * m); x->outR[i] = soft(x->outR[i] * m); }
    }
}

void mk_render(Mk *x, float *L, float *R, int n)
{
    int done = 0;
    while (done < n) {
        int k;
        if (x->outPos >= MK_BLOCK) { block(x); x->outPos = 0; }
        k = MK_BLOCK - x->outPos;
        if (k > n - done) k = n - done;
        memcpy(L + done, x->outL + x->outPos, sizeof(float) * (size_t)k);
        memcpy(R + done, x->outR + x->outPos, sizeof(float) * (size_t)k);
        x->outPos += k;
        done += k;
    }
    x->clock += (uint32_t)n;
}
