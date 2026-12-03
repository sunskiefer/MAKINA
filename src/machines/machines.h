/* MAKINA: the 20 Machinedrum USR machines by Rafael Cruz as C. GPL-3.0. */
#ifndef MAKINA_MACHINES_H
#define MAKINA_MACHINES_H
#include "dsp.h"
#define MK_COUNT 20
#define MK_SYNTHS 13
#define MK_BLOCK 32
typedef struct { unsigned char lo, hi; const char *text; } MKText;
typedef struct { const char *name; unsigned char def, transform, ntext, lo, hi; MKText text[21]; } MKParam;
typedef struct { const char *tag, *name; unsigned char efx, nparams; void (*run)(MK *, int); MKParam p[8]; } MKDef;
extern const MKDef mk_defs[MK_COUNT];
enum { MK_INIT, MK_TRIG, MK_RENDER };

/* One loaded machine on one track. */
typedef struct { MK c; int type, track; } MKInst;
int  mk_open(MKInst *m);                              /* allocates the memory; 0 on failure */
void mk_close(MKInst *m);
void mk_load(MKInst *m, int type, int track);         /* clears the memory, sets the defaults, runs INIT */
u32  mk_word(int transform, int v);                   /* knob 0...127 -> the word the machine reads */
void mk_set(MKInst *m, int param, int v);             /* param 0...7 */
void mk_call(MKInst *m, int entry);
/* The block of the track: 32 words at Y:MK_R7 after MK_RENDER; inputs of an effect at Y:MK_IN1 (and MK_IN2, MK_IN3). */
static inline u32 *mk_out(MKInst *m) { return m->c.y + MK_R7; }
static inline u32 *mk_in(MKInst *m, int k) { return m->c.y + MK_IN1 + 32 * k; }
const char *mk_text(int type, int param, int v);      /* the value's name (LP, 1/16, ...) or NULL when it is a plain number */
#endif
