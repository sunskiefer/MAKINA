/* MAKINA -- the factory bank (tools/gen_factory.py): eight sounds per machine, sixteen kits. GPL-3.0. */
#include <string.h>
#include "mk.h"
#include "factory_gen.h"

const uint8_t *factory_sound(int type, int idx) { return FACTORY_SOUNDS[type < 0 || type >= MK_COUNT ? 0 : type][(unsigned)idx % NUM_SOUNDS].v; }
const char *factory_soundName(int type, int idx) { return FACTORY_SOUNDS[type < 0 || type >= MK_COUNT ? 0 : type][(unsigned)idx % NUM_SOUNDS].name; }
int factory_kits(void) { return FACTORY_KITS; }
const char *factory_kitName(int k) { return FACTORY_KIT[(unsigned)k % FACTORY_KITS].name; }

/* an empty project: every track a synth at its defaults (track t: synth t, round), the seven effects, no steps */
void mk_initProject(Project *p)
{
    int t, m, i, k;
    memset(p, 0, sizeof *p);
    for (t = 0; t < NUM_CH; t++) {
        Track *tr = &p->trk[t];
        tr->type = (int8_t)(t >= NUM_TRACKS ? MK_SYNTHS + t - NUM_TRACKS : t % MK_SYNTHS);
        for (m = 0; m < MK_COUNT; m++)
            for (k = 0; k < 8; k++) tr->mem[m][k] = k < mk_defs[m].nparams ? mk_defs[m].p[k].def : 0;
        memcpy(tr->p, tr->mem[tr->type], 8);
        for (k = 0; k < 8; k++) tr->tfx[k] = TFX_DEFS[k];
        tr->level = 0.8f;
        tr->pan = 0.5f;
    }
    for (i = 0; i < NUM_PATTERNS; i++)
        for (t = 0; t < NUM_TRACKS; t++) {
            TrackPat *tp = &p->pats[i].t[t];
            tp->len = 16;
            for (k = 0; k < NUM_STEPS; k++) tp->s[k].gate = GATE_FREE;
        }
    p->bpm = 0;
    p->master = 0.8f;
    p->fxSel = 0;
}

/* a factory kit: its synths and sounds on the 16 tracks, its effects' sounds, its sends and its groove in pattern A1 (the other
 * patterns are kept); the knobs each machine had on a track come back when the machine is picked again */
void factory_kit(Mk *x, int kn)
{
    int t, k, i;
    Project *p = &x->p;
    kn = ((kn % FACTORY_KITS) + FACTORY_KITS) % FACTORY_KITS;
    for (t = 0; t < NUM_CH; t++) {
        Track *tr = &p->trk[t];
        const int fx = t >= NUM_TRACKS;
        const int type = fx ? MK_SYNTHS + t - NUM_TRACKS : FACTORY_KIT[kn].type[t], si = fx ? FACTORY_KIT[kn].fxsnd[t - NUM_TRACKS] : FACTORY_KIT[kn].snd[t];
        const char *st = fx ? "" : FACTORY_KIT[kn].steps[t];
        TrackPat *tp = fx ? NULL : &p->pats[0].t[t];
        tr->type = (int8_t)type;
        tr->oct = 0;
        tr->snd[type] = (uint8_t)si;
        for (k = 0; k < 8; k++) {
            int shown = 0, j;
            for (j = 0; j < 8; j++) if (trk_vis(type, j) == k) shown = 1;
            tr->p[k] = tr->mem[type][k] = k < mk_defs[type].nparams ? (shown ? factory_sound(type, si)[k] : mk_defs[type].p[k].def) : 0;
        }
        for (k = 0; k < 8; k++) tr->tfx[k] = TFX_DEFS[k];
        tr->level = 0.8f;
        tr->pan = 0.5f;
        for (k = 0; k < NUM_SENDS; k++) tr->send[k] = fx ? 0.f : FACTORY_KIT[kn].send[t][k] / 100.f;
        if (fx) continue;
        memset(tp, 0, sizeof *tp);
        tp->len = 16;
        for (i = 0; i < NUM_STEPS; i++) tp->s[i].gate = GATE_FREE;
        for (i = 0; st[i] && i < 16; i++) if (st[i] != '.') { tp->s[i].on = 1; tp->s[i].vel = (uint8_t)(st[i] == 'X' ? 127 : 0); }
    }
    p->links = p->mutes = p->solos = 0;
    x->patSlot = 0;
    x->nextPat = 0xff;
    mk_core_init(x);
    x->displayRev++;
}

void mk_factory(Mk *x)
{
    mk_initProject(&x->p);
    factory_kit(x, 0);
}
