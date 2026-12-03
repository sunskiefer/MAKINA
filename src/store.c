/* MAKINA -- the state chunk MPC's project keeps: the whole project (16 tracks' synths, knobs, track effects and mixer,
 * the seven effects, 64 patterns, tempo) as text: a header line, then the project's bytes in hex.
 * Format 2 (0.1.2). Format 1 (0.1.0, 0.1.1: effects sat on tracks) still loads: an effect found on a track gives its
 * knobs to that effect's unit, and the track becomes a synth without steps. GPL-3.0. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "mk.h"

#define MAGIC "MAKINA"

char *store_serialize(Mk *x, int *len)
{
    const size_t n = sizeof(Project);
    const uint8_t *b = (const uint8_t *)&x->p;
    static const char hex[] = "0123456789abcdef";
    char *s = malloc(n * 2 + 128);
    size_t i;
    int h;
    if (!s) return NULL;
    h = snprintf(s, 128, "%s 2 %u %u %u %u %u %u %u\n", MAGIC, (unsigned)n, (unsigned)x->patSlot, (unsigned)x->ui.track,
                 (unsigned)x->ui.vtrk[0], (unsigned)x->ui.vtrk[1], (unsigned)x->ui.mixBank, (unsigned)x->kit);
    for (i = 0; i < n; i++) { s[h + 2 * i] = hex[b[i] >> 4]; s[h + 2 * i + 1] = hex[b[i] & 15]; }
    s[h + 2 * n] = 0;
    *len = (int)(h + 2 * n);
    return s;
}

static int nib(char c)
{
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
    if (c >= 'A' && c <= 'F') return c - 'A' + 10;
    return -1;
}

static int ok01(float v) { return v >= 0.f && v <= 1.f; }

typedef struct {   /* format 1 */
    Track trk[NUM_TRACKS];
    Pattern pats[NUM_PATTERNS];
    float bpm, master;
    uint16_t links, mutes, solos;
    uint8_t fxTrack, pad;
} ProjectV1;

static void from_v1(Project *np, const ProjectV1 *o)
{
    int t, i, k;
    mk_initProject(np);
    memcpy(np->trk, o->trk, sizeof o->trk);
    memcpy(np->pats, o->pats, sizeof o->pats);
    np->bpm = o->bpm; np->master = o->master;
    np->links = o->links; np->mutes = o->mutes; np->solos = o->solos;
    for (t = 0; t < NUM_TRACKS; t++) {
        Track *tr = &np->trk[t];
        if (tr->type >= MK_SYNTHS && tr->type < MK_COUNT) {
            Track *fx = &np->trk[NUM_TRACKS + tr->type - MK_SYNTHS];
            memcpy(fx->p, tr->p, 8);
            memcpy(fx->mem[tr->type], tr->p, 8);
            fx->snd[tr->type] = tr->snd[tr->type];
            tr->type = (int8_t)(t % MK_SYNTHS);
            memcpy(tr->p, tr->mem[tr->type], 8);
            for (i = 0; i < NUM_PATTERNS; i++) for (k = 0; k < NUM_STEPS; k++) np->pats[i].t[t].s[k].on = 0;
            np->mutes &= (uint16_t)~(1u << t); np->solos &= (uint16_t)~(1u << t); np->links &= (uint16_t)~(1u << t);
        }
    }
}

int store_deserialize(Mk *x, const char *text)
{
    unsigned ver = 0, size = 0, pat = 0, track = 0, va = 0, vb = 1, bank = 0, kit = 0;
    const char *p;
    Project *np;
    uint8_t *raw;
    size_t i;
    int t, k, m;
    if (!text || strncmp(text, MAGIC " ", strlen(MAGIC) + 1)) return 0;
    if (sscanf(text + strlen(MAGIC) + 1, "%u %u %u %u %u %u %u %u", &ver, &size, &pat, &track, &va, &vb, &bank, &kit) < 7) return 0;
    if (!((ver == 2 && size == sizeof(Project)) || (ver == 1 && size == sizeof(ProjectV1)))) return 0;
    p = strchr(text, '\n');
    if (!p) return 0;
    p++;
    if (strlen(p) < 2 * (size_t)size) return 0;
    np = malloc(sizeof *np);
    raw = malloc(size);
    if (!np || !raw) { free(np); free(raw); return 0; }
    for (i = 0; i < size; i++) {
        const int a = nib(p[2 * i]), b = nib(p[2 * i + 1]);
        if (a < 0 || b < 0) { free(np); free(raw); return 0; }
        raw[i] = (uint8_t)(a << 4 | b);
    }
    if (ver == 1) from_v1(np, (const ProjectV1 *)raw); else memcpy(np, raw, sizeof *np);
    free(raw);
    /* sanity: every value in range */
    for (t = 0; t < NUM_CH; t++) {
        Track *tr = &np->trk[t];
        if (t >= NUM_TRACKS) tr->type = (int8_t)(MK_SYNTHS + t - NUM_TRACKS);
        else if (tr->type < 0 || tr->type >= MK_SYNTHS) tr->type = 0;
        if (tr->oct < -3 || tr->oct > 3) tr->oct = 0;
        for (m = 0; m < MK_COUNT; m++) {
            if (tr->snd[m] >= NUM_SOUNDS) tr->snd[m] = 0;
            for (k = 0; k < 8; k++) {
                const int lo = k < mk_defs[m].nparams ? mk_defs[m].p[k].lo : 0, hi = k < mk_defs[m].nparams ? mk_defs[m].p[k].hi : 0;
                if (tr->mem[m][k] < lo || tr->mem[m][k] > hi) tr->mem[m][k] = k < mk_defs[m].nparams ? mk_defs[m].p[k].def : 0;
            }
        }
        for (k = 0; k < 8; k++) {
            const int np_ = mk_defs[tr->type].nparams;
            if (k >= np_) tr->p[k] = 0;
            else if (tr->p[k] < mk_defs[tr->type].p[k].lo || tr->p[k] > mk_defs[tr->type].p[k].hi) tr->p[k] = mk_defs[tr->type].p[k].def;
            if (!ok01(tr->tfx[k])) tr->tfx[k] = TFX_DEFS[k];
        }
        if (!ok01(tr->level)) tr->level = 0.8f;
        if (!ok01(tr->pan)) tr->pan = 0.5f;
        for (k = 0; k < NUM_SENDS; k++) if (!ok01(tr->send[k])) tr->send[k] = 0;
    }
    for (i = 0; i < NUM_PATTERNS; i++)
        for (t = 0; t < NUM_TRACKS; t++) {
            TrackPat *tp = &np->pats[i].t[t];
            if (tp->len < 1 || tp->len > NUM_STEPS) tp->len = 16;
            if (tp->playMode >= PM_COUNT) tp->playMode = 0;
            if (tp->scale >= NUM_SCALES) tp->scale = 0;
            if (tp->arp >= ARP_COUNT) tp->arp = 0;
            if (tp->transp < -24 || tp->transp > 24) tp->transp = 0;
            for (k = 0; k < NUM_STEPS; k++) {
                if (tp->s[k].on > 1) tp->s[k].on = 1;
                if (tp->s[k].vel > 127) tp->s[k].vel = 127;
                if (tp->s[k].gate > 15) tp->s[k].gate = GATE_FREE;
            }
        }
    if (!(np->bpm >= 0.f && np->bpm <= 300.f)) np->bpm = 0;
    if (!ok01(np->master)) np->master = 0.8f;
    if (np->fxSel >= NUM_FX) np->fxSel = 0;
    seq_stop(x);
    x->p = *np;
    free(np);
    x->patSlot = (uint8_t)(pat < NUM_PATTERNS ? pat : 0);
    x->nextPat = 0xff;
    ui_init(x);
    x->ui.track = (uint8_t)(track < NUM_TRACKS ? track : 0);
    x->ui.vtrk[0] = (uint8_t)(va < NUM_TRACKS ? va : 0);
    x->ui.vtrk[1] = (uint8_t)(vb < NUM_TRACKS ? vb : 1);
    x->ui.mixBank = (uint8_t)(bank ? 1 : 0);
    x->kit = (uint8_t)(kit < (unsigned)factory_kits() ? kit : 0);   /* the kit last picked (the project's sounds are its own now) */
    mk_core_init(x);
    x->displayRev++;
    return 1;
}
