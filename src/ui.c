/* MAKINA -- the front panel: the keys, the two step knobs and the display (after LXRXXL ZYNTH's).
 *
 * TRACK 1-16 pick the track the sound knobs and the step keys edit. The 16 step keys toggle the steps of the bar shown
 * (BAR < >) and select the step: VELOCITY gives it its velocity, SELECT / GATE walks the steps (VELOCITY stays where
 * it stands while SELECT moves: the two knobs never move each other).
 * SHIFT is a toggle: it stays on until it is pressed again. While it is on, a step key is the function printed under it
 * and SELECT / GATE sets the selected step's gate:
 *   VEL   the step keys accent steps (velocity 127) until SHIFT is pressed (SHIFT stays on)
 *   LAST  the next key is the track's last step             MODE  the next key (1-4) is the play mode FWD REV PNG RND
 *   TRNS  the next key (1-13) transposes 0..12 semitones    SCAL  the next key (1-12) is the scale
 *   ARP   the next key (1-5) is OFF UP DWN U-D RND          (VELOCITY turns each of these values too)
 *   RND, CLR, COPY, PSTE act at once on the selected track; BANK then PATT pick the pattern.
 * After a function's key SHIFT is still on: the step keys are functions again. GPL-3.0. */
#include <stdio.h>
#include <stdarg.h>
#include <string.h>
#include <math.h>
#include "mk.h"
#include "param_map.h"

#define MS(ms) ((uint32_t)((ms) * 44.1))
static const char *const PM_NAMES[PM_COUNT] = {"FWD", "REV", "PNG", "RND"};
static const char *const ARP_NAMES[ARP_COUNT] = {"OFF", "UP", "DWN", "U-D", "RND"};
static const char *const GATE_NAMES[16] = {"1/8", "1/4", "1/2", "3/4", "1", "1.5", "2", "3", "4", "6", "8", "12", "16", "24", "32", "FRE"};

void ui_init(Mk *x)
{
    const uint8_t ra = x->ui.rndAmt, sa = x->ui.srndAmt;
    memset(&x->ui, 0, sizeof x->ui);
    x->ui.mode = MD_NORMAL;
    x->ui.encPos[0] = x->ui.encPos[1] = -1.f;
    x->ui.vtrk[0] = 0;
    x->ui.vtrk[1] = 1;
    x->ui.velPos = 99.f / 126.f;   /* VELOCITY stands at 100 */
    { int i; for (i = 0; i < 8; i++) x->ui.stepAt[i] = x->clock - 44100u; }
    x->ui.rndAmt = ra ? ra : 5;
    x->ui.srndAmt = sa ? sa : 5;
    x->displayRev++;
}

/* ---------------------------------------------------------------- the display */
static void pack(const char *s, char out[4], uint8_t *dots)
{
    char c[8];
    uint8_t d[8];
    int n = 0, i;
    memset(d, 0, sizeof d);
    for (; *s && n < 7; s++) {
        if (*s == '.' && n > 0) { d[n - 1] = 1; continue; }
        if (*s == '.') { c[n] = ' '; d[n] = 1; n++; continue; }
        c[n] = (char)(*s >= 'a' && *s <= 'z' ? *s - 32 : *s);
        if (!strchr(GLYPHS, c[n])) c[n] = '-';
        d[n] = 0;
        n++;
    }
    if (n > 3) n = 3;
    *dots = 0;
    for (i = 0; i < 3; i++) {
        const int k = i - (3 - n);
        out[i] = k >= 0 ? c[k] : ' ';
        if (k >= 0 && d[k]) *dots |= (uint8_t)(1u << i);
    }
    out[3] = 0;
}

void ui_message(Mk *x, const char *text, uint8_t dots, int ms)
{
    uint8_t d;
    pack(text, x->ui.msg, &d);
    x->ui.msgDots = (uint8_t)(d | dots);
    x->ui.msgUntil = x->clock + MS(ms);
    x->displayRev++;
}

void ui_say(Mk *x, const char *fmt, ...)
{
    va_list ap;
    va_start(ap, fmt);
    vsnprintf(x->readout, sizeof x->readout, fmt, ap);
    va_end(ap);
    x->touched = TOUCH_MSG;
    x->displayRev++;
}

void ui_knobText(Mk *x, int t, int k, char *buf, int n)
{
    const Track *tr = &x->p.trk[t];
    const char *s;
    if (tr->type < 0 || k < 0 || k >= mk_defs[tr->type].nparams) { snprintf(buf, (size_t)n, "-"); return; }
    s = mk_text(tr->type, k, tr->p[k]);
    if (s) snprintf(buf, (size_t)n, "%s", s);
    else snprintf(buf, (size_t)n, "%d", tr->p[k]);
}

void ui_touch(Mk *x, int param) { x->touched = (int16_t)param; x->displayRev++; }

static const char *mach_name(Mk *x, int t) { return MACHINE_NAMES[x->p.trk[t].type < 0 ? 0 : x->p.trk[t].type]; }
/* "T3" for a track, "FX" for an effect */
static const char *trk_tag(int t, char b[8]) { if (t >= NUM_TRACKS) snprintf(b, 8, "FX"); else snprintf(b, 8, "T%d", t + 1); return b; }

void ui_readout(Mk *x, char *buf, int n)
{
    const int p = x->touched;
    char v[32];
    if (p == TOUCH_MSG) { snprintf(buf, (size_t)n, "%s", x->readout); return; }
    if (p < 0 || p >= P_COUNT) { snprintf(buf, (size_t)n, "TRACKS %d - %d", x->ui.vtrk[0] + 1, x->ui.vtrk[1] + 1); return; }
    {
        const ParamMap *m = &PARAM_MAP[p];
        switch (m->kind) {
        case PK_SND: case PK_FX: {
            const int t = m->kind == PK_SND ? x->ui.track : NUM_TRACKS + x->p.fxSel, k = trk_vis(x->p.trk[t].type, m->id);
            char tg[8];
            if (k < 0) { snprintf(buf, (size_t)n, "%s   %s   -", trk_tag(t, tg), mach_name(x, t)); return; }
            ui_knobText(x, t, k, v, sizeof v);
            snprintf(buf, (size_t)n, "%s   %s   %s   %s", trk_tag(t, tg), mach_name(x, t), mk_defs[x->p.trk[t].type].p[k].name, v);
            return;
        }
        case PK_VP: {
            const int t = x->ui.vtrk[m->id / 16], j = m->id % 16;
            if (j < 8) {
                const int k = trk_vis(x->p.trk[t].type, j);
                if (k < 0) { snprintf(buf, (size_t)n, "T%d   %s   -", t + 1, mach_name(x, t)); return; }
                ui_knobText(x, t, k, v, sizeof v);
                snprintf(buf, (size_t)n, "T%d   %s   %s   %s", t + 1, mach_name(x, t), mk_defs[x->p.trk[t].type].p[k].name, v);
            } else snprintf(buf, (size_t)n, "T%d   %s   %d", t + 1, TFX_NAMES[j - 8], (int)lroundf(x->p.trk[t].tfx[j - 8] * 127.f));
            return;
        }
        case PK_MIX: {
            const int id = m->id, t = x->ui.mixBank * 8 + id % 8, w = id / 8;
            if (id == 72) { snprintf(buf, (size_t)n, "MASTER   %d", (int)lroundf(x->p.master * 100.f)); return; }
            if (w == 0) snprintf(buf, (size_t)n, "T%d   LEVEL   %d", t + 1, (int)lroundf(x->p.trk[t].level * 100.f));
            else if (w == 1) {
                const int pp = (int)lroundf((x->p.trk[t].pan - 0.5f) * 100.f);
                if (pp == 0) snprintf(buf, (size_t)n, "T%d   PAN   C", t + 1);
                else snprintf(buf, (size_t)n, "T%d   PAN   %c %d", t + 1, pp < 0 ? 'L' : 'R', pp < 0 ? -pp : pp);
            } else snprintf(buf, (size_t)n, "T%d   SEND %s   %d", t + 1, MACHINE_NAMES[MK_SYNTHS + w - 2], (int)lroundf(x->p.trk[t].send[w - 2] * 100.f));
            return;
        }
        case PK_UI: {
            const Step *st = &mk_edit(x)->s[x->ui.sel];
            if (m->id == UI_SEL) {
                if (x->ui.shift) snprintf(buf, (size_t)n, "T%d   STEP %d   GATE %s", x->ui.track + 1, x->ui.sel + 1, GATE_NAMES[st->gate & 15]);
                else snprintf(buf, (size_t)n, "T%d   STEP %d", x->ui.track + 1, x->ui.sel + 1);
            } else if (m->id == UI_VEL) snprintf(buf, (size_t)n, "T%d   STEP %d   VELOCITY %d", x->ui.track + 1, x->ui.sel + 1, st->vel ? st->vel : 100);
            else if (m->id == UI_LVL) snprintf(buf, (size_t)n, "T%d   LEVEL   %d", x->ui.track + 1, (int)lroundf(x->p.trk[x->ui.track].level * 100.f));
            else if (m->id == UI_RND_AMT) snprintf(buf, (size_t)n, "SOUND RANDOM AMOUNT   %d %%", x->ui.rndAmt * 10);
            else if (m->id == UI_SRND_AMT) snprintf(buf, (size_t)n, "STEP RANDOM AMOUNT   %d %%", x->ui.srndAmt * 10);
            else if (m->id == UI_FXSEL) snprintf(buf, (size_t)n, "FX %d   %s", x->p.fxSel + 1, mach_name(x, NUM_TRACKS + x->p.fxSel));
            else if (m->id == UI_MACH) snprintf(buf, (size_t)n, "T%d   MACHINE   %s", x->ui.track + 1, mach_name(x, x->ui.track));
            else if (m->id == UI_VA_TRK || m->id == UI_VB_TRK || m->id == UI_VA_MACH || m->id == UI_VB_MACH) {
                const int t = x->ui.vtrk[(m->id == UI_VB_TRK || m->id == UI_VB_MACH) ? 1 : 0];
                snprintf(buf, (size_t)n, "T%d   MACHINE   %s", t + 1, mach_name(x, t));
            } else snprintf(buf, (size_t)n, "TRACKS %d - %d", x->ui.mixBank * 8 + 1, x->ui.mixBank * 8 + 8);
            return;
        }
        default: snprintf(buf, (size_t)n, "TRACK %d   %s", x->ui.track + 1, mach_name(x, x->ui.track)); return;
        }
    }
}

static void mode_text(Mk *x, char *b)
{
    const TrackPat *tp = mk_edit(x);
    switch (x->ui.mode) {
    case MD_VEL: strcpy(b, "VEL"); break;
    case MD_LAST: snprintf(b, 8, "L%d", tp->len); break;
    case MD_PLAYMODE: strcpy(b, PM_NAMES[tp->playMode % PM_COUNT]); break;
    case MD_TRANSP: snprintf(b, 8, tp->transp > 0 ? "+%d" : "%d", tp->transp); break;
    case MD_SCALE: strcpy(b, seq_scaleName(tp->scale)); break;
    case MD_ARP: strcpy(b, ARP_NAMES[tp->arp % ARP_COUNT]); break;
    case MD_BANK: snprintf(b, 8, "BK%c", 'A' + x->ui.bank); break;
    case MD_PATTERN: snprintf(b, 8, "%c%02d", 'A' + x->ui.bank, (x->patSlot % 16) + 1); break;
    default: b[0] = 0; break;
    }
}

void ui_display(Mk *x, char out[4], uint8_t *dots)
{
    char b[16];
    if (x->ui.msgUntil && (int32_t)(x->ui.msgUntil - x->clock) > 0) {
        memcpy(out, x->ui.msg, 4);
        *dots = x->ui.msgDots;
        return;
    }
    x->ui.msgUntil = 0;
    if (x->ui.mode != MD_NORMAL) { mode_text(x, b); pack(b, out, dots); return; }
    if (x->ui.shift) { pack("SHF", out, dots); return; }
    snprintf(b, sizeof b, "%d", (int)lroundf(mk_tempo(x)));   /* the tempo; the last dot lit: MPC's tempo */
    pack(b, out, dots);
    if (x->p.bpm == 0) *dots |= 4;
}

/* ---------------------------------------------------------------- the keys */
static int track_len(Mk *x) { const TrackPat *tp = mk_edit(x); return tp->len ? tp->len : 16; }
static void flash(Mk *x, int b) { x->ui.flash[b] = x->clock + MS(150); }

static void step_key(Mk *x, int k)
{
    TrackPat *tp = mk_edit(x);
    const int idx = x->ui.bar * 16 + k;
    Step *st = idx < NUM_STEPS ? &tp->s[idx] : NULL;
    char b[16];
    switch (x->ui.mode) {
    case MD_NORMAL:
        if (!st || idx >= track_len(x)) { ui_message(x, "---", 0, 600); return; }
        st->on = (uint8_t)!st->on;
        x->ui.sel = (uint8_t)idx;
        snprintf(b, sizeof b, "S%d", idx + 1);
        ui_message(x, st->on ? b : "OFF", 0, 700);
        break;
    case MD_VEL:     /* stays until SHIFT: each key accents its step (127) or takes the accent off */
        if (!st || idx >= track_len(x)) return;
        st->vel = (uint8_t)((st->vel >= 112) ? 0 : 127);
        x->ui.sel = (uint8_t)idx;
        snprintf(b, sizeof b, "%d", st->vel ? st->vel : 100);
        ui_message(x, b, 0, 700);
        break;
    case MD_LAST:
        tp->len = (uint8_t)(idx + 1);
        x->ui.mode = MD_NORMAL;
        snprintf(b, sizeof b, "L%d", tp->len);
        ui_message(x, b, 0, 1000);
        break;
    case MD_PLAYMODE:
        if (k < PM_COUNT) { tp->playMode = (uint8_t)k; ui_message(x, PM_NAMES[k], 0, 1000); }
        x->ui.mode = MD_NORMAL;
        break;
    case MD_TRANSP:
        if (k <= 12) { tp->transp = (int8_t)k; trk_refresh(x, x->ui.track); snprintf(b, sizeof b, k ? "+%d" : "%d", k); ui_message(x, b, 0, 1000); }
        x->ui.mode = MD_NORMAL;
        break;
    case MD_SCALE:
        if (k < NUM_SCALES) { tp->scale = (uint8_t)k; trk_refresh(x, x->ui.track); ui_message(x, seq_scaleName(tp->scale), 0, 1000); }
        x->ui.mode = MD_NORMAL;
        break;
    case MD_ARP:
        if (k < ARP_COUNT) { tp->arp = (uint8_t)k; ui_message(x, ARP_NAMES[k], 0, 1000); }
        x->ui.mode = MD_NORMAL;
        break;
    case MD_BANK:
        if (k < NUM_BANKS) { x->ui.bank = (uint8_t)k; x->ui.mode = MD_PATTERN; } else x->ui.mode = MD_NORMAL;
        break;
    case MD_PATTERN:
        seq_queuePattern(x, (uint8_t)(x->ui.bank * 16 + k));
        x->ui.mode = MD_NORMAL;
        snprintf(b, sizeof b, "%c%02d", 'A' + x->ui.bank, k + 1);
        ui_message(x, b, 0, 1000);
        break;
    default: break;
    }
    x->displayRev++;
}

/* SHIFT on: the function printed under step key k+1 (SHIFT stays on) */
static void function_key(Mk *x, int k)
{
    TrackPat *tp = mk_edit(x);
    int i;
    switch (k) {
    case 0: x->ui.mode = MD_VEL; ui_say(x, "T%d   VEL: STEP KEYS ACCENT STEPS, SHIFT LEAVES", x->ui.track + 1); break;
    case 4: x->ui.mode = MD_LAST; ui_say(x, "T%d   LAST STEP: PRESS A STEP KEY", x->ui.track + 1); break;
    case 5: x->ui.mode = MD_PLAYMODE; ui_say(x, "T%d   PLAY MODE: KEY 1 FWD  2 REV  3 PNG  4 RND", x->ui.track + 1); break;
    case 6: x->ui.mode = MD_TRANSP; ui_say(x, "T%d   TRANSPOSE: KEY 1 = 0 ... KEY 13 = +12", x->ui.track + 1); break;
    case 7: x->ui.mode = MD_SCALE; ui_say(x, "T%d   SCALE: KEY 1 CHR 2 MAJ 3 MIN 4 DOR 5 PHR 6 LYD 7 MIX 8 LOC 9 HMN ...", x->ui.track + 1); break;
    case 8: x->ui.mode = MD_ARP; ui_say(x, "T%d   ARP: KEY 1 OFF  2 UP  3 DWN  4 U-D  5 RND", x->ui.track + 1); break;
    case 10:
        seq_randomTrack(x, x->ui.track, x->ui.srndAmt ? x->ui.srndAmt * 10 : 50);
        ui_message(x, "RND", 0, 800);
        ui_say(x, "T%d   RND: NEW STEPS", x->ui.track + 1);
        break;
    case 11:
        for (i = 0; i < NUM_STEPS; i++) { tp->s[i].on = 0; tp->s[i].vel = 0; tp->s[i].gate = GATE_FREE; }
        ui_message(x, "CLR", 0, 800);
        ui_say(x, "T%d   CLR: STEPS CLEARED", x->ui.track + 1);
        break;
    case 12:
        x->clip = *tp;
        x->clipValid = 1;
        ui_message(x, "CPY", 0, 800);
        ui_say(x, "T%d   COPY", x->ui.track + 1);
        break;
    case 13:
        if (x->clipValid) { *tp = x->clip; trk_refresh(x, x->ui.track); ui_message(x, "PST", 0, 800); ui_say(x, "T%d   PASTE", x->ui.track + 1); }
        else ui_message(x, "---", 0, 800);
        break;
    case 14: x->ui.mode = MD_BANK; ui_say(x, "BANK: KEY 1 A  2 B  3 C  4 D, THEN THE PATTERN"); break;
    case 15: x->ui.bank = (uint8_t)(x->patSlot / 16); x->ui.mode = MD_PATTERN; ui_say(x, "PATTERN: PRESS A STEP KEY (BANK %c)", 'A' + x->ui.bank); break;
    default: ui_message(x, "---", 0, 500); break;   /* keys 2, 3, 4 and 10 have no function */
    }
    flash(x, B_ST1 + k);
    x->displayRev++;
}

static void tap_tempo(Mk *x)
{
    const double now = x->clock / 44100.0;
    const double dt = now - x->ui.lastTap;
    char b[16];
    if (x->ui.lastTap > 0 && dt > 0.2 && dt < 2.0) {
        float bpm = (float)(60.0 / dt);
        if (x->p.bpm > 0 && x->ui.taps > 1) bpm = 0.5f * (bpm + x->p.bpm);
        x->p.bpm = clampf(bpm, 40.f, 240.f);
        x->ui.taps++;
        snprintf(b, sizeof b, "%d", (int)lroundf(x->p.bpm));
        ui_message(x, b, 0, 1000);
    } else x->ui.taps = 1;
    x->ui.lastTap = now;
}

/* the FX window: effect e (EC RV SC FG CR CL RN); its seven knobs are the FRONT page's lower row */
void ui_fxSelect(Mk *x, int e)
{
    x->p.fxSel = (uint8_t)(e < 0 ? 0 : e >= NUM_FX ? NUM_FX - 1 : e);
    x->displayRev++;
}

/* SOUND RANDOM: the knobs the machine shows move by up to pct % of their range (a value's named choices: any of them) */
void ui_randomSound(Mk *x, int t, int pct)
{
    const int type = x->p.trk[t].type;
    int j;
    for (j = 0; j < trk_nvis(type); j++) {
        const int k = trk_vis(type, j);
        const MKParam *q = &mk_defs[type].p[k];
        int v = x->p.trk[t].p[k];
        if (!strcmp(q->name, "PTCH") || !strcmp(q->name, "KEY") || !strcmp(q->name, "SCAL")) continue;   /* the tuning stays */
        if (q->ntext) { if ((int)(mk_rand(&x->rnd) % 100) < pct) v = q->lo + (int)(mk_rand(&x->rnd) % (uint32_t)(q->hi - q->lo + 1)); }
        else v += (int)((float)((int)(mk_rand(&x->rnd) % 2001) - 1000) / 1000.f * pct / 100.f * (float)(q->hi - q->lo));
        trk_setKnob(x, t, k, v < q->lo ? q->lo : v > q->hi ? q->hi : v);
    }
}

static void voice_key(Mk *x, int side, int what)
{
    const int t = x->ui.vtrk[side];
    Track *tr = &x->p.trk[t];
    if (what < 2) {
        trk_setMachine(x, t, (tr->type + (what ? 1 : MK_SYNTHS - 1)) % MK_SYNTHS);
        ui_say(x, "T%d   MACHINE   %s", t + 1, mach_name(x, t));
    } else {
        trk_sound(x, t, tr->snd[tr->type] + (what == 3 ? 1 : NUM_SOUNDS - 1));
        ui_say(x, "T%d   %s   SOUND %d / %d   %s", t + 1, mach_name(x, t), tr->snd[tr->type] + 1, NUM_SOUNDS, factory_soundName(tr->type, tr->snd[tr->type]));
    }
}

void ui_press(Mk *x, int b)
{
    char t[16];
    const uint16_t bit = (uint16_t)(1u << x->ui.track);
    int i;
    if (b >= B_TRK1 && b <= B_TRK16) {
        x->ui.track = (uint8_t)(b - B_TRK1);
        if (x->ui.sel >= track_len(x)) x->ui.sel = 0;
        if (x->ui.bar * 16 >= track_len(x)) x->ui.bar = 0;
        snprintf(t, sizeof t, "T%d", x->ui.track + 1);
        ui_message(x, t, 0, 800);
        ui_say(x, "TRACK %d   %s", x->ui.track + 1, mach_name(x, x->ui.track));
        return;
    }
    if (b >= B_ST1 && b <= B_ST16) {
        if (x->ui.shift && x->ui.mode == MD_NORMAL) function_key(x, b - B_ST1);
        else step_key(x, b - B_ST1);
        return;
    }
    if (b >= B_MUTE1 && b <= B_MUTE8) {
        const int tk = x->ui.mixBank * 8 + b - B_MUTE1;
        x->p.mutes ^= (uint16_t)(1u << tk);
        ui_say(x, "T%d   %s", tk + 1, x->p.mutes & (1u << tk) ? "MUTED" : "ON");
        x->displayRev++;
        return;
    }
    if (b >= B_SOLO1 && b <= B_SOLO8) {
        const int tk = x->ui.mixBank * 8 + b - B_SOLO1;
        x->p.solos ^= (uint16_t)(1u << tk);
        ui_say(x, "T%d   SOLO %s", tk + 1, x->p.solos & (1u << tk) ? "ON" : "OFF");
        x->displayRev++;
        return;
    }
    switch (b) {
    case B_LINK:
        if (x->ui.track == 0) { ui_message(x, "---", 0, 800); break; }
        x->p.links ^= bit;
        ui_message(x, x->p.links & bit ? "LNK" : "OFF", 0, 800);
        break;
    case B_MUTE:
        x->p.mutes ^= bit;
        ui_message(x, x->p.mutes & bit ? "MUT" : "ON", 0, 800);
        break;
    case B_SHIFT:   /* a toggle; inside a function it leaves the function and stays on */
        if (x->ui.mode != MD_NORMAL) x->ui.mode = MD_NORMAL;
        else x->ui.shift = (uint8_t)!x->ui.shift;
        x->ui.encPos[0] = -1.f;
        break;
    case B_PLAY:
        if (x->seq.running) seq_stop(x); else seq_start(x);
        break;
    case B_STOP:
        seq_stop(x);
        for (i = 0; i < NUM_TRACKS; i++) trk_kill(x, i);
        flash(x, B_STOP);
        break;
    case B_REC:
        x->seq.recording = (uint8_t)!x->seq.recording;
        ui_message(x, x->seq.recording ? "REC" : "OFF", 0, 800);
        break;
    case B_BARL: case B_BARR: {
        const int maxBar = (track_len(x) - 1) / 16;
        int bar = x->ui.bar + (b == B_BARR ? 1 : -1);
        bar = bar < 0 ? 0 : bar > maxBar ? maxBar : bar;
        x->ui.bar = (uint8_t)bar;
        snprintf(t, sizeof t, "BR%d", bar + 1);
        ui_message(x, t, 0, 800);
        flash(x, b);
        break;
    }
    case B_OCTD: case B_OCTU: {   /* the selected track an octave down / up (pitched machines) */
        Track *tr = &x->p.trk[x->ui.track];
        const int o = tr->oct + (b == B_OCTU ? 1 : -1);
        if (o >= -3 && o <= 3) tr->oct = (int8_t)o;
        trk_refresh(x, x->ui.track);
        snprintf(t, sizeof t, tr->oct > 0 ? "+%d" : "%d", tr->oct);
        ui_message(x, t, 0, 1000);
        ui_say(x, "T%d   OCTAVE %s", x->ui.track + 1, t);
        flash(x, b);
        break;
    }
    case B_TAP:
        if (x->ui.shift) { x->p.bpm = 0; ui_message(x, "MPC", 0, 1000); }   /* SHIFT + TAP: MPC's tempo again */
        else tap_tempo(x);
        flash(x, B_TAP);
        break;
    case B_PANIC:
        if (x->ui.shift) {   /* MUTE ALL; again: the mutes as they were */
            if (x->ui.allMuted) { x->p.mutes = x->ui.mutesKept; x->ui.allMuted = 0; }
            else { x->ui.mutesKept = x->p.mutes; x->p.mutes = 0xffff; x->ui.allMuted = 1; }
            ui_message(x, x->ui.allMuted ? "ALL" : "ON", 0, 1000);
            ui_say(x, x->ui.allMuted ? "MUTE ALL" : "ALL TRACKS AS THEY WERE");
        } else {             /* every machine started again: all sound stops, echoes and reverb tails too */
            mk_core_init(x);
            ui_message(x, "OFF", 0, 800);
            ui_say(x, "PANIC: ALL SOUND OFF");
        }
        flash(x, B_PANIC);
        break;
    case B_RND:
        if (x->ui.shift) { for (i = 0; i < NUM_TRACKS; i++) ui_randomSound(x, i, x->ui.rndAmt * 10); ui_say(x, "ALL TRACKS   SOUND RANDOM   %d %%", x->ui.rndAmt * 10); }
        else { ui_randomSound(x, x->ui.track, x->ui.rndAmt * 10); ui_say(x, "T%d   SOUND RANDOM   %d %%", x->ui.track + 1, x->ui.rndAmt * 10); }
        x->ui.rndFlash = x->clock + 13230;
        ui_message(x, "RND", 0, 800);
        break;
    case B_SRND:
        seq_randomTrack(x, x->ui.shift ? -1 : x->ui.track, x->ui.srndAmt * 10);
        if (x->ui.shift) ui_say(x, "ALL TRACKS   STEP RANDOM   %d %%", x->ui.srndAmt * 10);
        else ui_say(x, "T%d   STEP RANDOM   %d %%", x->ui.track + 1, x->ui.srndAmt * 10);
        x->ui.srndFlash = x->clock + 13230;
        ui_message(x, "STP", 0, 800);
        break;
    case B_VA_MPREV: case B_VA_MNEXT: case B_VA_SPREV: case B_VA_SNEXT: voice_key(x, 0, b - B_VA_MPREV); flash(x, b); break;
    case B_VB_MPREV: case B_VB_MNEXT: case B_VB_SPREV: case B_VB_SNEXT: voice_key(x, 1, b - B_VB_MPREV); flash(x, b); break;
    default: break;
    }
    x->displayRev++;
}

int ui_led(Mk *x, int b)
{
    const uint16_t bit = (uint16_t)(1u << x->ui.track);
    const int blink = (x->clock / 11025u) & 1u;
    if (x->ui.flash[b] && (int32_t)(x->ui.flash[b] - x->clock) > 0) return 1;
    if (b >= B_TRK1 && b <= B_TRK16) {
        const int t = b - B_TRK1;
        if (t == x->ui.track) return 1;
        return (x->p.mutes & (1u << t)) ? 0 : (x->ch[t].peak * x->ch[t].gain > 0.05f);   /* a sounding track glows */
    }
    if (b >= B_ST1 && b <= B_ST16) {
        const TrackPat *tp = mk_edit(x);
        const int k = b - B_ST1, idx = x->ui.bar * 16 + k;
        const Step *st = &tp->s[idx];
        const int inLen = idx < (tp->len ? tp->len : 16);
        switch (x->ui.mode) {
        case MD_NORMAL: {
            int on;
            if (x->ui.shift) return 0;
            on = inLen && st->on;
            if (x->seq.running && inLen && mk_trackPat(x, x->ui.track) == tp && x->seq.pos16[x->ui.track] == idx) on = !on;
            return on;
        }
        case MD_VEL: return inLen && st->on && st->vel >= 112;
        case MD_LAST: return inLen;
        case MD_PLAYMODE: return k == tp->playMode;
        case MD_TRANSP: return k == tp->transp;
        case MD_SCALE: return k == tp->scale;
        case MD_ARP: return k == tp->arp;
        case MD_BANK: return k == x->patSlot / 16;
        case MD_PATTERN:
            if (x->nextPat != 0xff && x->nextPat == x->ui.bank * 16 + k) return blink;
            return x->patSlot == x->ui.bank * 16 + k;
        default: return 0;
        }
    }
    if (b >= B_MUTE1 && b <= B_MUTE8) return (x->p.mutes >> (x->ui.mixBank * 8 + b - B_MUTE1)) & 1;
    if (b >= B_SOLO1 && b <= B_SOLO8) return (x->p.solos >> (x->ui.mixBank * 8 + b - B_SOLO1)) & 1;
    switch (b) {
    case B_LINK: return (x->p.links & bit) != 0;
    case B_MUTE: return (x->p.mutes & bit) != 0;
    case B_SHIFT: return x->ui.shift;
    case B_PLAY: return x->seq.running;
    case B_REC: return x->seq.recording;
    case B_TAP: {
        const double beat = x->seq.running ? x->seq.pos / 4.0 : x->clock / 44100.0 * mk_tempo(x) / 60.0;
        return beat - floor(beat) < 0.15;
    }
    case B_PANIC: return x->ui.allMuted;
    case B_RND: return (int32_t)(x->ui.rndFlash - x->clock) > 0;
    case B_SRND: return (int32_t)(x->ui.srndFlash - x->clock) > 0;
    default: return 0;
    }
}

/* ---------------------------------------------------------------- the two step knobs
 * They are endless encoders (ZYNTH's rule): each stands where it was last turned and only its own moves count; any move
 * steps at least one value in its direction. */
static float *enc_pos;
static int enc_index(float norm, int cur, int n)
{
    float pos;
    int t, steps;
    if (n < 2) return 0;
    pos = *enc_pos >= 0.f ? *enc_pos : cur / (float)(n - 1);
    steps = (int)lroundf((norm - pos) * (n - 1));
    if (!steps) {
        if (norm > pos + 1e-4f || (norm >= 0.9999f && pos >= 0.9999f)) steps = 1;
        else if (norm < pos - 1e-4f || (norm <= 1e-4f && pos <= 1e-4f)) steps = -1;
    }
    t = cur + steps;
    t = t < 0 ? 0 : t > n - 1 ? n - 1 : t;
    *enc_pos = t / (float)(n - 1);
    return t;
}

/* what SELECT / GATE is turning now: 0 the step, 1 the gate (SHIFT on) */
static int sel_role(Mk *x) { return x->ui.shift ? 1 : 0; }

void ui_knob(Mk *x, int which, float norm)
{
    TrackPat *tp = mk_edit(x);
    char b[16];
    const uint8_t key = (uint8_t)(x->ui.mode * 2 + (which == 0 ? sel_role(x) : 0));
    norm = clampf(norm, 0, 1);
    if (x->ui.encMode[which] != key) { x->ui.encPos[which] = -1.f; x->ui.encMode[which] = key; }
    enc_pos = &x->ui.encPos[which];
    if (which == 0) {
        Step *st = &tp->s[x->ui.sel];
        if (sel_role(x)) {          /* SHIFT on: the selected step's gate */
            st->gate = (uint8_t)enc_index(norm, st->gate & 15, 16);
            ui_message(x, GATE_NAMES[st->gate], 0, 1200);
        } else {                    /* the step */
            const int len = track_len(x);
            x->ui.sel = (uint8_t)enc_index(norm, x->ui.sel < len ? x->ui.sel : len - 1, len);
            x->ui.bar = (uint8_t)(x->ui.sel / 16);
            snprintf(b, sizeof b, "S%d", x->ui.sel + 1);
            ui_message(x, b, 0, 1200);
        }
        x->displayRev++;
        return;
    }
    switch (x->ui.mode) {   /* VELOCITY: inside a function, its value */
    case MD_PLAYMODE: tp->playMode = (uint8_t)enc_index(norm, tp->playMode, PM_COUNT); mode_text(x, b); ui_message(x, b, 0, 1200); break;
    case MD_TRANSP: tp->transp = (int8_t)(enc_index(norm, tp->transp + 24, 49) - 24); trk_refresh(x, x->ui.track); mode_text(x, b); ui_message(x, b, 0, 1200); break;
    case MD_SCALE: tp->scale = (uint8_t)enc_index(norm, tp->scale, NUM_SCALES); trk_refresh(x, x->ui.track); mode_text(x, b); ui_message(x, b, 0, 1200); break;
    case MD_ARP: tp->arp = (uint8_t)enc_index(norm, tp->arp, ARP_COUNT); mode_text(x, b); ui_message(x, b, 0, 1200); break;
    case MD_LAST: tp->len = (uint8_t)(1 + enc_index(norm, tp->len - 1, 64)); mode_text(x, b); ui_message(x, b, 0, 1200); break;
    case MD_BANK: x->ui.bank = (uint8_t)enc_index(norm, x->ui.bank, NUM_BANKS); mode_text(x, b); ui_message(x, b, 0, 1200); break;
    case MD_PATTERN: {
        const int cur = x->nextPat != 0xff && x->nextPat / 16 == x->ui.bank ? x->nextPat % 16 : x->patSlot % 16;
        seq_queuePattern(x, (uint8_t)(x->ui.bank * 16 + enc_index(norm, cur, 16)));
        mode_text(x, b);
        ui_message(x, b, 0, 1200);
        break;
    }
    default: {              /* the selected step's velocity 1..127: where the knob stands */
        Step *st = &tp->s[x->ui.sel];
        x->ui.velPos = norm;
        st->vel = (uint8_t)(1 + (int)lroundf(norm * 126.f));
        snprintf(b, sizeof b, "%d", st->vel);
        ui_message(x, b, 0, 1200);
        break;
    }
    }
    x->displayRev++;
}

float ui_knobGet(Mk *x, int which)
{
    const TrackPat *tp = mk_edit(x);
    const uint8_t key = (uint8_t)(x->ui.mode * 2 + (which == 0 ? sel_role(x) : 0));
    if (which == 1 && x->ui.mode == MD_NORMAL) return x->ui.velPos;   /* its own position: SELECT never moves it */
    if (x->ui.encMode[which] == key && x->ui.encPos[which] >= 0.f) return x->ui.encPos[which];
    if (which == 0) {
        const int len = track_len(x);
        if (sel_role(x)) return (tp->s[x->ui.sel].gate & 15) / 15.f;
        return len > 1 ? x->ui.sel / (float)(len - 1) : 0.f;
    }
    switch (x->ui.mode) {
    case MD_PLAYMODE: return tp->playMode / (float)(PM_COUNT - 1);
    case MD_TRANSP: return (tp->transp + 24) / 48.f;
    case MD_SCALE: return tp->scale / (float)(NUM_SCALES - 1);
    case MD_ARP: return tp->arp / (float)(ARP_COUNT - 1);
    case MD_LAST: return (tp->len - 1) / 63.f;
    case MD_BANK: return x->ui.bank / (float)(NUM_BANKS - 1);
    case MD_PATTERN: return (x->nextPat != 0xff && x->nextPat / 16 == x->ui.bank ? x->nextPat % 16 : x->patSlot % 16) / 15.f;
    default: return x->ui.velPos;
    }
}

/* ---------------------------------------------------------------- MIDI notes: C1 (36) .. D#2 (51) play tracks 1-16;
 * any other note plays the selected track. The key's velocity is the trig's. */
void ui_midiNote(Mk *x, uint8_t ch, uint8_t note, uint8_t vel)
{
    const int t = (note >= 36 && note < 36 + NUM_TRACKS) ? note - 36 : x->ui.track;
    (void)ch;
    if (!vel) return;
    trk_trig(x, t, vel, GATE_FREE, 0);
    if (x->seq.recording) seq_record(x, (uint8_t)t, vel);
}
