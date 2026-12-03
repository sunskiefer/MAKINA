/* MAKINA -- the plugin engine (mpc-vst-plugins wrapper/engine.h): parameters, MIDI and audio for one instance.
 *
 * The FRONT page's sound knobs are the selected track's synth, its effect knobs the effect the FX window shows (the
 * seven effects are always there, each fed by every track's send); the
 * VOICE page shows two tracks, the MIXER the eight strips of its bank. The keys are text parameters whose "<key>_on" is
 * their LED (the wrapper polls those every 10 ms). The display is six read-only pictures the engine moves; the wrapper
 * reports them with the display_rev poll (HAS_DISPLAY_REV). GPL-3.0. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <sys/stat.h>
#include "engine.h"
#include "plugin_dir.h"
#include "mk.h"
#include "param_ids.h"
#include "param_map.h"

typedef struct {
    Mk x;
    char shown[4];
    uint8_t shownDots;
} Inst;

static void *create(const char *dataDir)
{
    Inst *in = calloc(1, sizeof *in);
    Mk *x;
    if (!in) return NULL;
    x = &in->x;
    (void)dataDir;
    if (!mk_core_open(x)) { free(in); return NULL; }
    x->nextPat = 0xff;
    x->seq.rng = 0x51ED270Bu;
    x->rnd = 0x7F4A7C15u;
    x->seq.hostTempo = 120;
    x->touched = -1;
    ui_init(x);
    mk_factory(x);
    return in;
}

static void destroy(void *p)
{
    Inst *in = p;
    mk_core_close(&in->x);
    free(in);
}

static void midi(void *p, const uint8_t *m, int len)
{
    Inst *in = p;
    const uint8_t st = m[0] & 0xF0, ch = m[0] & 0x0F;
    int t;
    if (len < 3) return;
    if (st == 0x90) ui_midiNote(&in->x, ch, m[1] & 127, m[2] & 127);
    else if (st == 0xB0 && (m[1] == 120 || m[1] == 123)) for (t = 0; t < NUM_TRACKS; t++) trk_kill(&in->x, t);
}

/* the parameter a key names; *sfx: 1 "<key>_on", 2 "<key>_name", 3 "<key>_display".
 * The wrapper asks for every key's "<key>_on" every 10 ms: the keys sit in a hash table (built once). */
#define KH 1024
static short KEYTAB[KH];
static int keytab_ready;
static unsigned key_hash(const char *k, size_t n) { unsigned h = 2166136261u; size_t i; for (i = 0; i < n; i++) h = (h ^ (unsigned char)k[i]) * 16777619u; return h; }
static int key_find(const char *k, size_t n)
{
    unsigned h;
    if (!keytab_ready) {
        int i;
        for (i = 0; i < KH; i++) KEYTAB[i] = -1;
        for (i = 0; i < P_COUNT; i++) { h = key_hash(PARAM_KEYS[i], strlen(PARAM_KEYS[i])) & (KH - 1); while (KEYTAB[h] >= 0) h = (h + 1) & (KH - 1); KEYTAB[h] = (short)i; }
        keytab_ready = 1;
    }
    for (h = key_hash(k, n) & (KH - 1); KEYTAB[h] >= 0; h = (h + 1) & (KH - 1))
        if (!strncmp(PARAM_KEYS[KEYTAB[h]], k, n) && !PARAM_KEYS[KEYTAB[h]][n]) return KEYTAB[h];
    return -1;
}
static int key_index(const char *k, int *sfx)
{
    static const char *const S[3] = {"_on", "_name", "_display"};
    const size_t n = strlen(k);
    int i = key_find(k, n), s;
    *sfx = 0;
    if (i >= 0) return i;
    for (s = 0; s < 3; s++) {
        const size_t L = strlen(S[s]);
        if (n > L && !strcmp(k + n - L, S[s]) && (i = key_find(k, n - L)) >= 0) { *sfx = s + 1; return i; }
    }
    return -1;
}

static float read_value(const ParamMap *m, const char *v)
{
    const float f = (float)atof(v);
    if (m->nopts) {
        const int i = atoi(v);
        return (float)(i < 0 ? 0 : i >= m->nopts ? m->nopts - 1 : i);
    }
    return clampf(f, 0, 1);
}

static int k127(float v) { return (int)lroundf(clampf(v, 0, 1) * 127.f); }
/* a machine knob's whole travel covers the parameter's own range (most are 0..127; the echo's LOFI is 0..16) */
static int knob_val(int type, int k, float v) { const MKParam *q = &mk_defs[type].p[k]; return q->lo + (int)lroundf(clampf(v, 0, 1) * (float)(q->hi - q->lo)); }
static float knob_pos(int type, int k, int val) { const MKParam *q = &mk_defs[type].p[k]; return q->hi > q->lo ? clampf((float)(val - q->lo) / (float)(q->hi - q->lo), 0, 1) : 0.f; }

/* the track and machine knob behind a SND / FX / VP parameter (-1: none there) */
static int knob_of(Mk *x, const ParamMap *m, int *t)
{
    if (m->kind == PK_SND) *t = x->ui.track;
    else if (m->kind == PK_FX) *t = NUM_TRACKS + x->p.fxSel;
    else { *t = x->ui.vtrk[m->id / 16]; return trk_vis(x->p.trk[*t].type, m->id % 16); }
    return trk_vis(x->p.trk[*t].type, m->id);
}

/* The selectors (a machine, a VOICE track, the FX window) step slowly: a drag, a Q-Link turn or the data wheel moves them
 * one option at a time, and MPC sends such steps many times a second (the machines raced by). One step is taken every
 * quarter of a second; the host reads the option back and goes on from it. A jump (a tap, a preset) lands at once. */
static int slow_step(Mk *x, int slot, int cur, int want)
{
    const int d = want - cur;
    if (!d) return cur;
    if (d >= -3 && d <= 3) {   /* a nudge (a fast one covers two or three options): one step its way */
        if ((uint32_t)(x->clock - x->ui.stepAt[slot]) < 11025u) return cur;
        x->ui.stepAt[slot] = x->clock;
        return cur + (d > 0 ? 1 : -1);
    }
    return want;
}

static void show_knob(Mk *x, int t, int k)
{
    char b[24];
    ui_knobText(x, t, k, b, sizeof b);
    ui_message(x, b, 0, 1500);
}

static float *mix_ptr(Mk *x, int id)
{
    const int t = x->ui.mixBank * 8 + id % 8, w = id / 8;
    if (id == 72) return &x->p.master;
    return w == 0 ? &x->p.trk[t].level : w == 1 ? &x->p.trk[t].pan : &x->p.trk[t].send[w - 2];
}

static void set_param(void *p, const char *k, const char *v)
{
    Inst *in = p;
    Mk *x = &in->x;
    int i, sfx, t = 0, kk;
    char b[16];
    if (!strcmp(k, "state")) { store_deserialize(x, v); return; }
    if (!strcmp(k, "host_time")) {
        int playing = 0;
        double ppq = 0, tempo = 0;
        if (sscanf(v, "%d %lf %lf", &playing, &ppq, &tempo) == 3) seq_hostTime(x, playing, ppq, tempo);
        return;
    }
    i = key_index(k, &sfx);
    if (i < 0 || sfx) return;
    {
        const ParamMap *m = &PARAM_MAP[i];
        const float f = read_value(m, v);
        switch (m->kind) {
        case PK_SND: case PK_FX:
            kk = knob_of(x, m, &t);
            if (kk >= 0) { trk_setKnob(x, t, kk, knob_val(x->p.trk[t].type, kk, f)); show_knob(x, t, kk); }
            break;
        case PK_VP:
            kk = knob_of(x, m, &t);
            if (m->id % 16 >= 8) { x->p.trk[t].tfx[m->id % 16 - 8] = f; snprintf(b, sizeof b, "%d", k127(f)); ui_message(x, b, 0, 1500); }
            else if (kk >= 0) { trk_setKnob(x, t, kk, knob_val(x->p.trk[t].type, kk, f)); show_knob(x, t, kk); }
            break;
        case PK_MIX:
            *mix_ptr(x, m->id) = f;
            break;
        case PK_UI:
            switch (m->id) {
            case UI_SEL: ui_knob(x, 0, (float)atof(v)); break;
            case UI_VEL: ui_knob(x, 1, (float)atof(v)); break;
            case UI_LVL: x->p.trk[x->ui.track].level = f; snprintf(b, sizeof b, "%d", (int)lroundf(f * 100.f)); ui_message(x, b, 0, 1500); break;
            case UI_RND_AMT: case UI_SRND_AMT:
                if (m->id == UI_RND_AMT) x->ui.rndAmt = (uint8_t)f; else x->ui.srndAmt = (uint8_t)f;
                snprintf(b, sizeof b, "%d", (int)f * 10);
                ui_message(x, b, 0, 800);
                break;
            case UI_FXSEL: ui_fxSelect(x, slow_step(x, 5, x->p.fxSel, (int)f)); break;
            case UI_MACH: trk_setMachine(x, x->ui.track, slow_step(x, 0, x->p.trk[x->ui.track].type, (int)f)); break;
            case UI_VA_TRK: case UI_VB_TRK: {
                const int s = m->id == UI_VB_TRK;
                x->ui.vtrk[s] = (uint8_t)slow_step(x, 3 + s, x->ui.vtrk[s], (int)f);
                break;
            }
            case UI_VA_MACH: case UI_VB_MACH: {
                const int s = m->id == UI_VB_MACH, tk = x->ui.vtrk[s];
                trk_setMachine(x, tk, slow_step(x, 1 + s, x->p.trk[tk].type, (int)f));
                break;
            }
            case UI_BANK: x->ui.mixBank = (uint8_t)(f >= 0.5f); break;
            case UI_KIT:   /* a kit replaces the tracks' machines, sounds and sends and pattern A1; the kit already picked is left alone
                              (MPC sends the current program again when a project loads: the project's own state stays) */
                if ((int)f != x->kit) { x->kit = (uint8_t)f; seq_stop(x); factory_kit(x, x->kit); ui_say(x, "KIT   %s", factory_kitName(x->kit)); }
                break;
            default: break;
            }
            break;
        case PK_BUTTON:
            /* a tap: whatever value the host sends is a press (the key's picture is its LED, which the host toggled on
             * its own: report the real LED again a moment after the tap so the picture follows it) */
            ui_press(x, m->id);
            x->ui.pressFlip[m->id] = x->clock + 600;
            break;
        default: break;   /* read-only pictures and texts */
        }
        if (m->kind != PK_BUTTON && m->kind != PK_SHOW && !(m->kind == PK_UI && m->id == UI_KIT)) ui_touch(x, i);
    }
    x->displayRev++;
}

static int put(char *buf, int n, const char *s)
{
    if (n <= 0) return 0;
    snprintf(buf, (size_t)n, "%s", s);
    return (int)strlen(s);
}

/* a knob's live name (the Q-Link's little screen and MPC's own labels): "T3 CUT", "T13 TIME", "T9 SEND ECHO" */
static int dyn_name(Mk *x, const ParamMap *m, int i, char *t, int n)
{
    int tr = 0, kk;
    switch (m->kind) {
    case PK_SND: case PK_FX: case PK_VP:
        if (m->kind == PK_VP && m->id % 16 >= 8) { snprintf(t, (size_t)n, "T%d %s", x->ui.vtrk[m->id / 16] + 1, TFX_NAMES[m->id % 16 - 8]); return 1; }
        kk = knob_of(x, m, &tr);
        if (tr >= NUM_TRACKS) snprintf(t, (size_t)n, "%s %s", mk_defs[x->p.trk[tr].type].tag, kk < 0 ? "-" : mk_defs[x->p.trk[tr].type].p[kk].name);   /* "EC TIME" */
        else if (kk < 0) snprintf(t, (size_t)n, "T%d -", tr + 1);
        else snprintf(t, (size_t)n, "T%d %s", tr + 1, mk_defs[x->p.trk[tr].type].p[kk].name);
        return 1;
    case PK_MIX: {
        const int id = m->id, w = id / 8;
        tr = x->ui.mixBank * 8 + id % 8;
        if (id == 72) return 0;
        if (w == 0) snprintf(t, (size_t)n, "T%d LEVEL", tr + 1);
        else if (w == 1) snprintf(t, (size_t)n, "T%d PAN", tr + 1);
        else snprintf(t, (size_t)n, "T%d %s", tr + 1, SEND_TAGS[w - 2]);
        return 1;
    }
    case PK_UI:
        if (m->id == UI_LVL) { snprintf(t, (size_t)n, "T%d LEVEL", x->ui.track + 1); return 1; }
        if (m->id == UI_SEL) { snprintf(t, (size_t)n, "%s", x->ui.shift ? "GATE" : "SELECT"); return 1; }
        return 0;
    default: (void)i; return 0;
    }
}

static int get_param(void *p, const char *k, char *buf, int n)
{
    Inst *in = p;
    Mk *x = &in->x;
    char t[96];
    int i, sfx, tr = 0, kk;
    if (!strcmp(k, "state")) {
        int len = 0, r = 0;
        char *s = store_serialize(x, &len);
        if (s) {
            if (len < n) memcpy(buf, s, (size_t)len + 1);
            r = len + 1;   /* the wrapper grows its buffer when this is larger than what it gave */
            free(s);
        }
        return r;
    }
    if (!strcmp(k, "display_rev")) { snprintf(t, sizeof t, "%u", (unsigned)x->displayRev); return put(buf, n, t); }
    i = key_index(k, &sfx);
    if (i < 0) return 0;
    {
        const ParamMap *m = &PARAM_MAP[i];
        if (sfx == 2) return dyn_name(x, m, i, t, sizeof t) ? put(buf, n, t) : 0;
        if (sfx == 3) {   /* the value as text */
            if (m->kind == PK_SND || m->kind == PK_FX || (m->kind == PK_VP && m->id % 16 < 8)) {
                kk = knob_of(x, m, &tr);
                if (kk < 0) return put(buf, n, "-");
                ui_knobText(x, tr, kk, t, sizeof t);
                return put(buf, n, t);
            }
            if (m->kind == PK_VP) { snprintf(t, sizeof t, "%d", k127(x->p.trk[x->ui.vtrk[m->id / 16]].tfx[m->id % 16 - 8])); return put(buf, n, t); }
            return 0;
        }
        if (sfx == 1 && m->kind != PK_BUTTON) return 0;
        switch (m->kind) {
        case PK_SND: case PK_FX: case PK_VP:
            if (m->kind == PK_VP && m->id % 16 >= 8) { snprintf(t, sizeof t, "%.5f", x->p.trk[x->ui.vtrk[m->id / 16]].tfx[m->id % 16 - 8]); return put(buf, n, t); }
            kk = knob_of(x, m, &tr);
            snprintf(t, sizeof t, "%.5f", kk < 0 ? 0.f : knob_pos(x->p.trk[tr].type, kk, x->p.trk[tr].p[kk]));
            return put(buf, n, t);
        case PK_MIX:
            snprintf(t, sizeof t, "%.5f", *mix_ptr(x, m->id));
            return put(buf, n, t);
        case PK_UI:
            switch (m->id) {
            case UI_SEL: snprintf(t, sizeof t, "%.5f", ui_knobGet(x, 0)); break;
            case UI_VEL: snprintf(t, sizeof t, "%.5f", ui_knobGet(x, 1)); break;
            case UI_LVL: snprintf(t, sizeof t, "%.5f", x->p.trk[x->ui.track].level); break;
            case UI_RND_AMT: snprintf(t, sizeof t, "%d", x->ui.rndAmt); break;
            case UI_SRND_AMT: snprintf(t, sizeof t, "%d", x->ui.srndAmt); break;
            case UI_FXSEL: snprintf(t, sizeof t, "%d", x->p.fxSel); break;
            case UI_MACH: snprintf(t, sizeof t, "%d", x->p.trk[x->ui.track].type); break;
            case UI_VA_TRK: case UI_VB_TRK: snprintf(t, sizeof t, "%d", x->ui.vtrk[m->id == UI_VB_TRK]); break;
            case UI_VA_MACH: case UI_VB_MACH: snprintf(t, sizeof t, "%d", x->p.trk[x->ui.vtrk[m->id == UI_VB_MACH]].type); break;
            case UI_BANK: snprintf(t, sizeof t, "%d", x->ui.mixBank); break;
            case UI_KIT: snprintf(t, sizeof t, "%d", x->kit); break;
            default: return 0;
            }
            return put(buf, n, t);
        case PK_SHOW: {
            char d[4];
            uint8_t dots;
            if (m->id == SH_READOUT) { char ro[96]; ui_readout(x, ro, sizeof ro); return put(buf, n, ro); }
            if (m->id == SH_VA_SND || m->id == SH_VB_SND) {
                const Track *q = &x->p.trk[x->ui.vtrk[m->id == SH_VB_SND]];
                return put(buf, n, factory_soundName(q->type, q->snd[q->type]));
            }
            if (m->id == SH_FXMACH) { snprintf(t, sizeof t, "%d", MK_SYNTHS + x->p.fxSel); return put(buf, n, t); }
            if (m->id == SH_FXTRK) { snprintf(t, sizeof t, "%d", x->p.fxSel); return put(buf, n, t); }   /* "FX 1" .. "FX 7" */
            if (m->id >= SH_MXMACH1 && m->id < SH_MXMACH1 + 8) {
                snprintf(t, sizeof t, "%d", x->p.trk[x->ui.mixBank * 8 + m->id - SH_MXMACH1].type);
                return put(buf, n, t);
            }
            ui_display(x, d, &dots);
            if (m->id <= SH_DISP3) {
                const char *g = strchr(GLYPHS, d[m->id - SH_DISP1]);
                snprintf(t, sizeof t, "%d", g && d[m->id - SH_DISP1] ? (int)(g - GLYPHS) : 0);
            } else snprintf(t, sizeof t, "%d", (dots >> (m->id - SH_DOT1)) & 1);
            return put(buf, n, t);
        }
        case PK_BUTTON:
            if (sfx == 1) {
                int led = ui_led(x, m->id);
                if (x->ui.pressFlip[m->id] && (int32_t)(x->ui.pressFlip[m->id] - x->clock) > 0) led = !led;
                else x->ui.pressFlip[m->id] = 0;
                return put(buf, n, led ? "1" : "0");
            }
            return put(buf, n, " ");
        default: return 0;
        }
    }
}

/* Denormal numbers (the track effects' filter tails) are many times slower to compute: the audio runs with
 * flush-to-zero on, and the host's setting is put back afterwards. */
#if defined(__arm__)
static inline unsigned fz_on(void)
{
    unsigned old;
    __asm__ volatile("vmrs %0, fpscr" : "=r"(old));
    __asm__ volatile("vmsr fpscr, %0" : : "r"(old | (1u << 24)));
    return old;
}
static inline void fz_off(unsigned old) { __asm__ volatile("vmsr fpscr, %0" : : "r"(old)); }
#else
static inline unsigned fz_on(void) { return 0; }
static inline void fz_off(unsigned old) { (void)old; }
#endif

static void render(void *p, int16_t *out, int frames)
{
    const unsigned fpu = fz_on();
    Inst *in = p;
    float L[128], R[128];
    int i;
    char d[4];
    uint8_t dots;
    if (frames > 128) frames = 128;
    mk_render(&in->x, L, R, frames);
    ui_display(&in->x, d, &dots);   /* the display changed by itself (a message ran out, the tempo moved): report it */
    if (memcmp(d, in->shown, 3) || dots != in->shownDots) {
        memcpy(in->shown, d, 4);
        in->shownDots = dots;
        in->x.displayRev++;
    }
    for (i = 0; i < frames; i++) {
        const float l = L[i] * 32767.f, r = R[i] * 32767.f;
        out[2 * i] = (int16_t)(l > 32767.f ? 32767 : l < -32768.f ? -32768 : (int)l);
        out[2 * i + 1] = (int16_t)(r > 32767.f ? 32767 : r < -32768.f ? -32768 : (int)r);
    }
    fz_off(fpu);
}

static const mpc_engine_t ENGINE = {create, destroy, midi, set_param, get_param, render, NULL};
const mpc_engine_t *mpc_engine(void) { return &ENGINE; }
