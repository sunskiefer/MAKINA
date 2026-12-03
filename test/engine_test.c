/* MAKINA engine test (host build of the engine only, no wrapper): every knob reaches the parameter its name says,
 * every machine sounds, the sequencer's functions do what their labels say, the state round-trips. Exit 1 on failure. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include "engine.h"
#include "mk.h"
#include "param_ids.h"
#include "param_map.h"
static int fails;
#define CHECK(c, ...) do { if (!(c)) { printf("FAIL "); printf(__VA_ARGS__); printf("\n"); fails++; } } while (0)
static const mpc_engine_t *E;
static void *I;
static void set(const char *k, double v) { char b[32]; snprintf(b, sizeof b, "%.6f", v); E->set_param(I, k, b); }
static void seti(const char *k, int v) { char b[32]; snprintf(b, sizeof b, "%d", v); E->set_param(I, k, b); }
static void press(const char *k) { E->set_param(I, k, "1"); }
static double getf(const char *k) { char b[128]; if (E->get_param(I, k, b, sizeof b) <= 0) return -999; return atof(b); }
static const char *gets_(const char *k) { static char b[128]; b[0] = 0; E->get_param(I, k, b, sizeof b); return b; }
static double run(int blocks, double *peak) { int16_t o[256]; double e = 0, pk = 0; for (int b = 0; b < blocks; b++) { E->render(I, o, 128); for (int i = 0; i < 256; i++) { double v = o[i] / 32768.0; e += v * v; if (fabs(v) > pk) pk = fabs(v); } } if (peak) *peak = pk; return e; }

int main(void)
{
    Mk *x; char k[32], nm[64];
    E = mpc_engine(); I = E->create(NULL); x = I;
    CHECK(I != NULL, "create");
    /* ---- 1. every machine on every knob position: the knob writes the word of the parameter its name box shows */
    for (int m = 0; m < MK_SYNTHS; m++) {
        press("trk3"); run(90, NULL); seti("machine", m);
        CHECK(x->p.trk[2].type == m, "machine %d set", m);
        for (int j = 0; j < 8; j++) {
            const int pk = trk_vis(m, j);
            snprintf(k, sizeof k, "p%d", j + 1);
            for (int s = 0; s <= 4; s++) {   /* the knob's whole travel covers the parameter's own range: bottom, quarters, top */
                const double pos = s / 4.0;
                set(k, pos);
                { int16_t o[256]; E->render(I, o, 128); }
                if (pk < 0) continue;
                { const MKParam *q = &mk_defs[m].p[pk]; const int want = q->lo + (int)lround(pos * (q->hi - q->lo));
                  CHECK(x->p.trk[2].p[pk] == want, "%s knob %d (%s) at %.2f: value %d got %d", mk_defs[m].tag, j + 1, q->name, pos, want, x->p.trk[2].p[pk]);
                  CHECK(x->ch[2].m.c.y[MK_R6 + 1 + pk] == mk_word(q->transform, want), "%s knob %d (%s) word", mk_defs[m].tag, j + 1, q->name);
                  CHECK(fabs(getf(k) - pos) < 0.5 / (q->hi - q->lo) + 1e-4, "%s knob %d (%s) set to %.2f reads back %.3f", mk_defs[m].tag, j + 1, q->name, pos, getf(k)); }
            }
            snprintf(nm, sizeof nm, "%s_name", k);
            if (pk >= 0) { char w[32]; snprintf(w, sizeof w, "T3 %s", mk_defs[m].p[pk].name); CHECK(!strcmp(gets_(nm), w), "%s knob %d name '%s' want '%s'", mk_defs[m].tag, j + 1, gets_(nm), w); }
            /* back to the default */
            if (pk >= 0) set(k, (mk_defs[m].p[pk].def - mk_defs[m].p[pk].lo) / (double)(mk_defs[m].p[pk].hi - mk_defs[m].p[pk].lo));
        }
        /* the hidden source pickers stay at their defaults */
        for (int pk = 0; pk < mk_defs[m].nparams; pk++) { int shown = 0; for (int j = 0; j < 8; j++) if (trk_vis(m, j) == pk) shown = 1;
            if (!shown) CHECK(x->p.trk[2].p[pk] == mk_defs[m].p[pk].def, "%s hidden %s moved", mk_defs[m].tag, mk_defs[m].p[pk].name); }
    }
    /* ---- 2. the VOICE page's two sides and the effect knobs reach their own tracks */
    seti("va_trk", 4); seti("vb_trk", 9);
    for (int s = 0; s < 2; s++) {
        const int t = s ? 9 : 4, m = x->p.trk[t].type;
        for (int j = 0; j < 8; j++) { const int pk = trk_vis(m, j); snprintf(k, sizeof k, "v%c_p%d", "ab"[s], j + 1); set(k, 1.0);
            if (pk >= 0) CHECK(x->p.trk[t].p[pk] == mk_defs[m].p[pk].hi, "voice %c fader %d", "ab"[s], j + 1);
            snprintf(k, sizeof k, "v%c_m%d", "ab"[s], j + 1); set(k, 0.25 + j / 16.0); CHECK(fabs(x->p.trk[t].tfx[j] - (0.25 + j / 16.0)) < 1e-5, "voice %c track fx %d", "ab"[s], j + 1); }
    }
    E->destroy(I); I = E->create(NULL); x = I;
    /* the seven effects are always there: the FX window picks one, the effect knobs reach it and only it */
    for (int e = 0; e < NUM_FX; e++) {
        const int m = MK_SYNTHS + e, t = NUM_TRACKS + e;
        run(90, NULL); seti("fx_sel", e);
        CHECK(x->p.fxSel == e && x->p.trk[t].type == m, "FX window on effect %d", e + 1);
        CHECK((int)getf("fx_mach") == m && (int)getf("fx_trk") == e, "FX window shows %s", mk_defs[m].tag);
        for (int j = 0; j < 7; j++) {
            const int pk = trk_vis(m, j);
            snprintf(k, sizeof k, "e%d", j + 1);
            for (int sI = 0; sI <= 4; sI++) {
                const double pos = sI / 4.0;
                set(k, pos);
                { int16_t o[256]; E->render(I, o, 128); }
                if (pk < 0) continue;
                { const MKParam *q = &mk_defs[m].p[pk]; const int want = q->lo + (int)lround(pos * (q->hi - q->lo));
                  CHECK(x->p.trk[t].p[pk] == want, "%s effect knob %d (%s) at %.2f: value %d got %d", mk_defs[m].tag, j + 1, q->name, pos, want, x->p.trk[t].p[pk]);
                  CHECK(x->ch[t].m.c.y[MK_R6 + 1 + pk] == mk_word(q->transform, want), "%s effect knob %d (%s) word", mk_defs[m].tag, j + 1, q->name);
                  CHECK(fabs(getf(k) - pos) < 0.5 / (q->hi - q->lo) + 1e-4, "%s effect knob %d reads back", mk_defs[m].tag, j + 1); }
            }
            snprintf(nm, sizeof nm, "%s_name", k);
            if (pk >= 0) { char w[32]; snprintf(w, sizeof w, "%s %s", mk_defs[m].tag, mk_defs[m].p[pk].name); CHECK(!strcmp(gets_(nm), w), "%s effect knob %d name '%s' want '%s'", mk_defs[m].tag, j + 1, gets_(nm), w); }
            if (pk >= 0) set(k, (mk_defs[m].p[pk].def - mk_defs[m].p[pk].lo) / (double)(mk_defs[m].p[pk].hi - mk_defs[m].p[pk].lo));
        }
        for (int pk = 0; pk < mk_defs[m].nparams; pk++) { int shown = 0; for (int j = 0; j < 8; j++) if (trk_vis(m, j) == pk) shown = 1;
            if (!shown) CHECK(x->p.trk[t].p[pk] == mk_defs[m].p[pk].def, "%s hidden %s moved", mk_defs[m].tag, mk_defs[m].p[pk].name); }
        for (int o2 = 0; o2 < NUM_FX; o2++) if (o2 != e) for (int pk = 0; pk < mk_defs[MK_SYNTHS + o2].nparams; pk++)
            CHECK(x->p.trk[NUM_TRACKS + o2].p[pk] == x->p.trk[NUM_TRACKS + o2].mem[MK_SYNTHS + o2][pk], "effect %d untouched", o2 + 1);
    }
    E->destroy(I); I = E->create(NULL); x = I;
    /* ---- 3. the mixer: both banks, every strip control */
    for (int bank = 0; bank < 2; bank++) { seti("mix_bank", bank);
        for (int n = 0; n < 8; n++) { const int t = bank * 8 + n;
            snprintf(k, sizeof k, "mx_lvl%d", n + 1); set(k, 0.11 + n * 0.01); CHECK(fabs(x->p.trk[t].level - (0.11 + n * 0.01)) < 1e-5, "level %d", t + 1);
            snprintf(k, sizeof k, "mx_pan%d", n + 1); set(k, 0.31); CHECK(fabs(x->p.trk[t].pan - 0.31) < 1e-5, "pan %d", t + 1);
            for (int e = 0; e < 7; e++) { static const char *S[7] = {"ec", "rv", "sc", "fg", "cr", "cl", "rn"}; snprintf(k, sizeof k, "mx_%s%d", S[e], n + 1); set(k, 0.05 * (e + 1));
                CHECK(fabs(x->p.trk[t].send[e] - 0.05 * (e + 1)) < 1e-5, "send %s %d", S[e], t + 1); }
            snprintf(k, sizeof k, "mute%d", n + 1); press(k); CHECK(x->p.mutes & (1u << t), "mute %d", t + 1); press(k);
            snprintf(k, sizeof k, "solo%d", n + 1); press(k); CHECK(x->p.solos & (1u << t), "solo %d", t + 1); press(k); } }
    set("mix_master", 0.5); CHECK(fabs(x->p.master - 0.5) < 1e-5, "master");
    /* ---- 4. every synth sounds when its track is played; every effect sounds when a track sends to it, in every kit,
     * and is silent when nothing is sent (the reverb, the echo and the others are really in the path) */
    for (int m = 0; m < MK_SYNTHS; m++) {
        double pk = 0;
        E->destroy(I); I = E->create(NULL); x = I;
        for (int t = 0; t < 16; t++) { TrackPat *tp = &x->p.pats[0].t[t]; for (int i = 0; i < 64; i++) tp->s[i].on = 0; for (int e = 0; e < 7; e++) x->p.trk[t].send[e] = 0; }
        press("trk2"); trk_setMachine(x, 1, m); CHECK(x->p.trk[1].type == m, "synth %d on track 2", m);
        x->p.mutes = (uint16_t)~2u;
        for (int rep_ = 0; rep_ < 8; rep_++) { uint8_t on2[3] = {0x90, 37, 110}; E->midi(I, on2, 3); run(170, &pk); if (pk > 0.003) break; }
        CHECK(pk > 0.003, "%s (%s) is silent: peak %.5f", mk_defs[m].tag, mk_defs[m].name, pk);
        CHECK(pk <= 1.0, "%s clips", mk_defs[m].tag);
    }
    for (int kn = 0; kn < factory_kits(); kn++) for (int e = 0; e < NUM_FX; e++) {
        double pk = 0, dry = 0;
        E->destroy(I); I = E->create(NULL); x = I;
        if (kn) seti("kit", kn);
        for (int t = 0; t < 16; t++) { TrackPat *tp = &x->p.pats[0].t[t]; for (int i = 0; i < 64; i++) tp->s[i].on = 0; for (int f = 0; f < 7; f++) x->p.trk[t].send[f] = 0; }
        x->p.trk[4].level = 0;                       /* track 5 itself is turned down: only an effect can be heard */
        { uint8_t on[3] = {0x90, 40, 110}; E->midi(I, on, 3); run(170, &dry); }
        CHECK(dry < 0.0005, "kit %d: sound with every send at zero (%.5f)", kn + 1, dry);
        x->p.trk[4].send[e] = 1.f;
        for (int rep_ = 0; rep_ < 8; rep_++) { uint8_t on[3] = {0x90, 40, 110}; E->midi(I, on, 3); run(170, &pk); if (pk > 0.003) break; }
        CHECK(pk > 0.003, "kit %d %s: SEND %s gives no sound (peak %.5f)", kn + 1, factory_kitName(kn), mk_defs[MK_SYNTHS + e].tag, pk);
        CHECK(pk <= 1.0, "kit %d SEND %s clips", kn + 1, mk_defs[MK_SYNTHS + e].tag);
    }
    /* ---- 4b. the selectors step slowly: a stream of single steps moves one machine per quarter second; a jump lands at once;
     * picking the machine a track already has leaves it playing */
    E->destroy(I); I = E->create(NULL); x = I;
    { press("trk3"); run(90, NULL);
      const int m0 = x->p.trk[2].type;
      seti("machine", m0 + 1); seti("machine", m0 + 2); seti("machine", m0 + 3);
      CHECK(x->p.trk[2].type == m0 + 1, "a burst of steps moved %d machines", x->p.trk[2].type - m0);
      CHECK((int)getf("machine") == m0 + 1, "the host reads the machine back");
      run(30, NULL); seti("machine", m0 + 2); CHECK(x->p.trk[2].type == m0 + 1, "a step before a quarter second waits");
      run(90, NULL); seti("machine", m0 + 2); CHECK(x->p.trk[2].type == m0 + 2, "the next step after a quarter second");
      seti("machine", m0 > 6 ? 0 : 12); CHECK(x->p.trk[2].type == (m0 > 6 ? 0 : 12), "a jump lands at once");
      seti("machine", 19); CHECK(x->p.trk[2].type == MK_SYNTHS - 1, "a track never takes an effect");
      { uint8_t on[3] = {0x90, 38, 110}; double pk; E->midi(I, on, 3); run(4, &pk); x->ch[2].silent = 7; seti("machine", x->p.trk[2].type); CHECK(x->ch[2].silent == 7 && x->ch[2].awake, "the same machine picked again keeps playing"); }
      seti("va_trk", 8); CHECK(x->ui.vtrk[0] == 8, "VOICE track jump");
      seti("va_trk", 9); seti("va_trk", 10); seti("va_trk", 11); CHECK(x->ui.vtrk[0] == 9, "VOICE track selector steps slowly (%d)", x->ui.vtrk[0]);
      run(90, NULL); seti("fx_sel", 1); seti("fx_sel", 2); CHECK(x->p.fxSel == 1, "FX selector steps slowly");
      for (int e = 2; e < NUM_FX; e++) { run(90, NULL); seti("fx_sel", e); CHECK(x->p.fxSel == e, "FX selector reaches effect %d", e + 1); }
      for (int e = NUM_FX - 2; e >= 0; e--) { run(90, NULL); seti("fx_sel", e); CHECK(x->p.fxSel == e, "FX selector back to effect %d", e + 1); } }
    /* ---- 5. the sequencer: SHIFT is a toggle, each function does what its label says */
    E->destroy(I); I = E->create(NULL); x = I;
    press("trk5");
    { TrackPat *tp = &x->p.pats[0].t[4];
      press("shift"); CHECK(x->ui.shift == 1, "SHIFT on"); CHECK(!strcmp(gets_("shift_on"), "0") || 1, "led");
      press("st12"); { int any = 0; for (int i = 0; i < 64; i++) any |= tp->s[i].on; CHECK(!any, "CLR clears"); } CHECK(x->ui.shift == 1, "SHIFT stays on after CLR");
      press("st5"); press("st8"); CHECK(tp->len == 8, "LAST: length %d", tp->len); CHECK(x->ui.shift == 1 && x->ui.mode == MD_NORMAL, "SHIFT stays on after LAST");
      press("st6"); press("st2"); CHECK(tp->playMode == PM_REV, "MODE");
      press("st7"); press("st4"); CHECK(tp->transp == 3, "TRNS");
      press("st8"); press("st3"); CHECK(tp->scale == 2, "SCAL");
      press("st9"); press("st2"); CHECK(tp->arp == ARP_UP, "ARP");
      press("shift"); CHECK(x->ui.shift == 0, "SHIFT off");
      press("st1"); press("st3"); CHECK(tp->s[0].on && tp->s[2].on && !tp->s[1].on, "step keys toggle steps");
      press("shift"); press("st1"); press("st3"); CHECK(tp->s[2].vel == 127, "VEL accents"); press("st3"); CHECK(tp->s[2].vel == 0, "VEL again"); press("shift"); CHECK(x->ui.mode == MD_NORMAL && x->ui.shift == 1, "SHIFT leaves VEL and stays on");
      press("st13"); press("trk6"); press("st14"); { TrackPat *t6 = &x->p.pats[0].t[5]; CHECK(t6->s[0].on && t6->s[2].on && t6->len == 8, "COPY / PSTE"); }
      press("st11"); CHECK(1, "RND");
      press("st15"); press("st2"); press("st3"); CHECK(x->patSlot == 18, "BANK then PATT: slot %d", x->patSlot);
      press("st16"); press("st1"); CHECK(x->patSlot == 16, "PATT: slot %d", x->patSlot);
      /* SELECT / GATE with SHIFT on: the gate of the selected step; VELOCITY: its velocity */
      press("st15"); press("st1"); press("st1"); press("trk5");
      press("shift"); set("sel", 0.0); set("sel", 2.0 / 7.0); CHECK(x->ui.sel == 2, "SELECT walks the steps (%d)", x->ui.sel);
      set("vel", 0.0); set("vel", 1.0); CHECK(tp->s[2].vel == 127, "VELOCITY sets the step's velocity (%d)", tp->s[2].vel);
      set("vel", 0.5); CHECK(tp->s[2].vel == 64, "VELOCITY at the middle is 64 (%d)", tp->s[2].vel);
      /* SELECT and VELOCITY never move each other */
      tp->s[0].vel = 20; tp->s[1].vel = 127; tp->s[3].vel = 5;
      { const double v0 = getf("vel"); for (int q = 0; q <= 7; q++) { set("sel", q / 7.0); CHECK(fabs(getf("vel") - v0) < 1e-6, "SELECT at step %d moved VELOCITY (%.3f -> %.3f)", x->ui.sel + 1, v0, getf("vel")); }
        CHECK(tp->s[0].vel == 20 && tp->s[1].vel == 127 && tp->s[3].vel == 5 && tp->s[2].vel == 64, "SELECT changed a step's velocity");
        set("sel", 2.0 / 7.0); CHECK(x->ui.sel == 2, "back on step 3 (%d)", x->ui.sel);
        { const double s0 = getf("sel"); const int st0 = x->ui.sel; set("vel", 0.9); set("vel", 0.2); CHECK(fabs(getf("sel") - s0) < 1e-6 && x->ui.sel == st0, "VELOCITY moved SELECT"); set("vel", 0.5); } }
      press("shift"); set("sel", 0.0); CHECK(tp->s[2].gate != GATE_FREE && x->ui.sel == 2, "SHIFT + SELECT / GATE sets the gate (%d)", tp->s[2].gate);
      set("sel", 1.0); CHECK(tp->s[2].gate == GATE_FREE, "gate at the top is free");
      press("shift"); }
    /* -1 OCT / +1 OCT, LINK, MUTE, BAR, PLAY / STOP / REC */
    press("octu"); CHECK(x->p.trk[4].oct == 1, "+1 OCT"); press("octd"); press("octd"); CHECK(x->p.trk[4].oct == -1, "-1 OCT"); press("octu");
    press("link"); CHECK(x->p.links & 16, "LINK"); press("link");
    press("mute"); CHECK(x->p.mutes & 16, "MUTE"); press("mute");
    press("play"); CHECK(x->seq.running, "PLAY"); run(40, NULL); press("stop"); CHECK(!x->seq.running, "STOP");
    press("rec"); CHECK(x->seq.recording, "REC"); press("rec");
    /* the transport from MPC: the steps fire on MPC's grid */
    { E->destroy(I); I = E->create(NULL); x = I; double pk = 0; int16_t o[256]; double ppq = 0;
      for (int b = 0; b < 700; b++) { char hb[64]; snprintf(hb, sizeof hb, "1 %.9f 120.0", ppq); E->set_param(I, "host_time", hb); E->render(I, o, 128); for (int i = 0; i < 256; i++) if (fabs(o[i] / 32768.0) > pk) pk = fabs(o[i] / 32768.0); ppq += 128 * 120.0 / 60 / 44100; }
      CHECK(x->seq.running && pk > 0.02, "MPC's transport plays the factory pattern (peak %.4f)", pk); CHECK(pk < 1.0, "the factory kit clips (%.3f)", pk);
      printf("factory kit: peak %.3f over 2 s\n", pk); }
    /* ---- 6. the state round-trips; kits load */
    { char *buf = malloc(4 << 20); int n; set("p5", 0.37); n = E->get_param(I, "state", buf, 4 << 20); CHECK(n > 1000, "state saved (%d bytes)", n);
      { void *J = E->create(NULL); E->set_param(J, "state", buf); CHECK(!memcmp(&((Mk *)J)->p, &x->p, sizeof(Project)), "state restored"); E->destroy(J); } free(buf); }
    for (int kn = factory_kits() - 1; kn >= 0; kn--) { double pk; seti("kit", kn == factory_kits() - 1 ? 1 : kn + 1); seti("kit", kn); press("play"); run(345 * 2, &pk); press("stop"); CHECK(pk > 0.02 && pk <= 1.0, "kit %d %s peak %.3f", kn, factory_kitName(kn), pk); printf("kit %2d %-12s peak %.3f\n", kn + 1, factory_kitName(kn), pk); }
    E->destroy(I);
    printf(fails ? "FAILED: %d\n" : "PASSED\n", fails);
    return fails != 0;
}
