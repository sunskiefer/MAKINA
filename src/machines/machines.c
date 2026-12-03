/* MAKINA: loading and calling the translated machines. GPL-3.0. */
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include "machines.h"

/* PTCH, the Machinedrum tuning: f = 43.066 Hz x 2^(v/16), as a phase step f x 2^21 / 44100 = 2^(11 + v/16). */
static const u32 pitch_tab[128] = {2048, 2139, 2233, 2332, 2435, 2543, 2656, 2774, 2896, 3025, 3158, 3298, 3444, 3597, 3756, 3922, 4096, 4277, 4467, 4664, 4871, 5087, 5312, 5547, 5793, 6049, 6317, 6597, 6889, 7194, 7512, 7845, 8192, 8555, 8933, 9329, 9742, 10173, 10624, 11094, 11585, 12098, 12634, 13193, 13777, 14387, 15024, 15689, 16384, 17109, 17867, 18658, 19484, 20347, 21247, 22188, 23170, 24196, 25268, 26386, 27554, 28774, 30048, 31379, 32768, 34219, 35734, 37316, 38968, 40693, 42495, 44376, 46341, 48393, 50535, 52773, 55109, 57549, 60097, 62757, 65536, 68438, 71468, 74632, 77936, 81386, 84990, 88752, 92682, 96785, 101070, 105545, 110218, 115098, 120194, 125515, 131072, 136875, 142935, 149263, 155872, 162773, 169979, 177505, 185364, 193571, 202141, 211090, 220436, 230195, 240387, 251030, 262144, 273750, 285870, 298527, 311744, 325546, 339959, 355010, 370728, 387141, 404281, 422180, 440872, 460391, 480774, 502060};
/* The Machinedrum's own DEC law is not documented (Rafael's notes say so); MAKINA uses his law for the two parameters that
   still ask for it (DRV-ER DEC, DRV-SI TAIL): a time constant of 10 ms x 200^(v/126) as a multiplier per sample, 127 holds. */
static const u32 decay_tab[128] = {8369608, 8370389, 8371139, 8371857, 8372546, 8373207, 8373841, 8374448, 8375031, 8375590, 8376125, 8376639, 8377132, 8377604, 8378057, 8378491, 8378907, 8379306, 8379689, 8380056, 8380408, 8380746, 8381069, 8381380, 8381677, 8381963, 8382236, 8382498, 8382750, 8382991, 8383222, 8383444, 8383657, 8383860, 8384056, 8384243, 8384423, 8384595, 8384760, 8384919, 8385071, 8385216, 8385356, 8385490, 8385618, 8385741, 8385859, 8385973, 8386081, 8386185, 8386285, 8386380, 8386472, 8386560, 8386644, 8386725, 8386803, 8386877, 8386948, 8387017, 8387082, 8387145, 8387205, 8387263, 8387318, 8387372, 8387422, 8387471, 8387518, 8387563, 8387606, 8387647, 8387687, 8387725, 8387761, 8387796, 8387829, 8387861, 8387892, 8387922, 8387950, 8387977, 8388003, 8388028, 8388052, 8388075, 8388097, 8388118, 8388138, 8388157, 8388176, 8388194, 8388211, 8388227, 8388243, 8388258, 8388272, 8388286, 8388299, 8388312, 8388324, 8388336, 8388347, 8388358, 8388368, 8388378, 8388387, 8388397, 8388405, 8388414, 8388422, 8388429, 8388437, 8388444, 8388450, 8388457, 8388463, 8388469, 8388475, 8388480, 8388486, 8388491, 8388495, 8388500, 8388505, 8388509, 8388513, 8388607};
static u32 sine_tab[32768]; static int sine_ok;

u32 mk_word(int tr, int v) {
  if (v < 0) v = 0; if (v > 127) v = 127;
  switch (tr) {
    case 0: return (u32)v << 16;
    case 1: return ((u32)(v - 64) << 17) & M24;
    case 2: return (u32)v;
    case 3: return (u32)v << 7;
    case 4: return (u32)(v * v) << 9;
    case 5: return pitch_tab[v];
    default: return decay_tab[v];
  }
}
int mk_open(MKInst *m) {
  memset(m, 0, sizeof *m); m->type = -1;
  m->c.x = calloc(MK_WORDS, sizeof(u32)); m->c.y = calloc(MK_WORDS, sizeof(u32));
  if (!m->c.x || !m->c.y) return 0;
  if (!sine_ok) { for (int i = 0; i < 32768; i++) sine_tab[i] = (u32)(s32)lrint(sin(2 * M_PI * i / 32768) * 0x7FFFFF) & M24; sine_ok = 1; }
  return 1;
}
void mk_close(MKInst *m) { free(m->c.x); free(m->c.y); m->c.x = m->c.y = 0; }
void mk_call(MKInst *m, int entry) {
  if (m->type < 0) return;
  m->c.r[6] = MK_R6; m->c.r[7] = MK_R7; m->c.r[1] = (u32)m->track;
  mk_defs[m->type].run(&m->c, entry);
}
void mk_set(MKInst *m, int p, int v) {
  if (m->type < 0 || p < 0 || p >= mk_defs[m->type].nparams) return;
  m->c.y[MK_R6 + 1 + p] = mk_word(mk_defs[m->type].p[p].transform, v);
}
void mk_load(MKInst *m, int type, int track) {
  u32 *x = m->c.x, *y = m->c.y;
  memset(x, 0, MK_WORDS * sizeof(u32)); memset(y, 0, MK_WORDS * sizeof(u32)); memset(&m->c, 0, sizeof m->c); m->c.x = x; m->c.y = y;
  memcpy(x + MK_TABLE, sine_tab, sizeof sine_tab);
  y[0x7F0] = MK_DESC; y[MK_DESC + 1] = MK_IN1; y[MK_DESC + 2] = MK_IN2; y[MK_DESC + 3] = MK_IN3;
  m->type = type; m->track = track;
  if (type < 0) return;
  for (int p = 0; p < mk_defs[type].nparams; p++) mk_set(m, p, mk_defs[type].p[p].def);
  mk_call(m, MK_INIT);
}
const char *mk_text(int type, int p, int v) {
  if (type < 0 || p < 0 || p >= mk_defs[type].nparams) return 0;
  const MKParam *q = &mk_defs[type].p[p];
  for (int i = 0; i < q->ntext; i++) if (v >= q->text[i].lo && v <= q->text[i].hi) return q->text[i].text;
  return 0;
}
