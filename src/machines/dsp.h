/* MAKINA: run-time for the Machinedrum USR machines translated from DSP56300 code to C (tools/m2c.py).
   Every helper mirrors Rafael Cruz's simulator (Machinedrum-USR-byDrelva/tools/dsp56k.py, GPL-3.0) line for line,
   so a translated machine gives the same samples as that simulator. GPL-3.0. */
#ifndef MAKINA_DSP_H
#define MAKINA_DSP_H
#include <stdint.h>
typedef uint64_t u64; typedef uint32_t u32; typedef int64_t s64; typedef int32_t s32;

/* Memory map of one machine (word addresses). The low area is laid out as in the simulator (tools/usr_sim.py). */
#define MK_BASE  0x2000u      /* program origin (only its relocated addresses and P reads see it) */
#define MK_TABLE 0x8000u      /* X: the 32768-word sine table */
#define MK_EXT   0x10000u     /* X and Y: the track memory */
#define MK_R6    0x300u       /* Y: parameters 1...8 and the machine's own words */
#define MK_R7    0x500u       /* Y: the 32 samples of the block */
#define MK_TMPX  0x600u
#define MK_TMPY  0x640u
#define MK_DESC  0x700u       /* Y: this track's descriptor; +1...+3 point at the blocks of the tracks before */
#define MK_IN1   0x720u
#define MK_IN2   0x740u
#define MK_IN3   0x760u
#define MK_WORDS 0x20000u
#define MK_MASK  (MK_WORDS - 1)

typedef struct MK {
  u32 *x, *y;                 /* MK_WORDS words each */
  u64 a, b; u32 x0, x1, y0, y1; u32 r[8], n[8];
  u32 fl;                     /* c v z n u e packed as in SR, bit 11 = scale-up */
} MK;

#define M24 0xFFFFFFu
#define M48 0xFFFFFFFFFFFFull
#define M56 0xFFFFFFFFFFFFFFull
#define S55 (1ull << 55)
static inline s64 S56(u64 v) { return (s64)(v << 8) >> 8; }
static inline s32 S24(u32 v) { return (s32)(v << 8) >> 8; }
static inline u64 EX24(u32 v) { return ((u64)(s64)S24(v) << 24) & M56; }          /* 24-bit word into an accumulator */
static inline u32 A2(u64 v) { u32 t = (u32)(v >> 48) & 255; return t & 0x80 ? t | 0xFFFF00 : t; }
static inline u32 LIM_(u64 acc, u32 sup) {
  if (sup) { u32 t = (u32)(acc >> 46); if (t == 0 || t == 0x3FF) return (u32)(acc >> 23) & M24; return acc & S55 ? 0x800000 : 0x7FFFFF; }
  u32 t = (u32)(acc >> 47); if (t == 0 || t == 0x1FF) return (u32)(acc >> 24) & M24; return acc & S55 ? 0x800000 : 0x7FFFFF;
}
static inline u64 LIM48_(u64 acc, u32 sup) {
  if (sup) { u32 t = (u32)(acc >> 46); if (t == 0 || t == 0x3FF) return acc << 1 & M48; return acc & S55 ? 0x800000000000ull : 0x7FFFFFFFFFFFull; }
  u32 t = (u32)(acc >> 47); if (t == 0 || t == 0x1FF) return acc & M48; return acc & S55 ? 0x800000000000ull : 0x7FFFFFFFFFFFull;
}
static inline u64 RND_(u64 v) {
  u32 low = (u32)v & M24; u64 r = (v + 0x800000) & M56; r &= ~(u64)M24; if (low == 0x800000) r &= ~(1ull << 24); return r;
}
static inline u32 STEP_(u32 r, u32 m, s32 d) {
  if (m == M24 || m > 0x7FFF) return (r + (u32)d) & M24;
  u32 size = m + 1, mask = 1; while (mask <= m) mask <<= 1; mask -= 1;          /* m == 0 (bit reverse) is never used */
  u32 base = r & ~mask; s32 v = (s32)r + d; s32 ad = d < 0 ? -d : d;
  if ((u32)ad > size && ((u32)d & mask) == 0) v = (s32)r + d;
  else if (v >= (s32)(base + size)) v -= size;
  else if (v < (s32)base) v += size;
  return (u32)v & M24;
}
static inline int IN56(s64 v) { return v >= -(1ll << 55) && v < (1ll << 55); }

#define LIM(acc) LIM_(acc, SUP)
#define LIM48(acc) LIM48_(acc, SUP)
#define XR(a) (x[(a) & MK_MASK])
#define YR(a) (y[(a) & MK_MASK])
#define XW(a, v) (x[(a) & MK_MASK] = (v) & M24)
#define YW(a, v) (y[(a) & MK_MASK] = (v) & M24)
#define FLAGS(v) { u64 f_ = (v); fN = (u32)(f_ >> 55) & 1; fZ = f_ == 0; u32 t_ = (u32)(f_ >> 47); fE = !(t_ == 0 || t_ == 0x1FF); \
                   fU = ((u32)(f_ >> 47) & 1) == ((u32)(f_ >> 46) & 1); }
#define LFLAGS(h) { fN = (h) >> 23 & 1; fZ = (h) ? 0 : 1; fV = 0; }
#define ADD(D, VAL, CARRY) { u64 o_ = D, v_ = (VAL) & M56; u32 c_ = (CARRY); u64 r_ = o_ + v_ + c_; fC = r_ > M56; \
                   fV = !IN56(S56(o_) + S56(v_) + c_); r_ &= M56; D = r_; FLAGS(r_); }
#define SUB(D, VAL, CARRY) { u64 o_ = D, v_ = (VAL) & M56; u32 c_ = (CARRY); s64 r_ = (s64)o_ - (s64)v_ - c_; fC = r_ < 0; \
                   fV = !IN56(S56(o_) - S56(v_) - c_); u64 q_ = (u64)r_ & M56; D = q_; FLAGS(q_); }
#define CMP(D, VAL) { u64 o_ = D, v_ = (VAL); s64 r_ = (s64)o_ - (s64)v_; fC = r_ < 0; fV = !IN56(S56(o_) - S56(v_)); FLAGS((u64)r_ & M56); }
#define CMPM(D, VAL) { s64 o_ = S56(D), w_ = S56(VAL); if (o_ < 0) o_ = -o_; if (w_ < 0) w_ = -w_; fC = o_ < w_; fV = 0; FLAGS((u64)(o_ - w_) & M56); }
#define TST(D) { FLAGS(D); fV = 0; fC = 0; }
#define MUL(S1, S2, NEG, D, ACC, RN) { s64 p_ = ((s64)S24(S1) * S24(S2)) * 2; if (NEG) p_ = -p_; s64 sv_ = ((ACC) ? S56(D) : 0) + p_; \
                   fV = !IN56(sv_); u64 r_ = (u64)sv_ & M56; if (RN) r_ = RND_(r_); D = r_; FLAGS(r_); }
#define MULI(S1, IMM, NEG, D, KIND) { s64 p_ = ((s64)S24(S1) * S24(IMM)) * 2; if (NEG) p_ = -p_; u64 r_ = (u64)((((KIND) & 2) ? S56(D) : 0) + p_) & M56; \
                   if ((KIND) & 1) r_ = RND_(r_); D = r_; FLAGS(r_); }
#define LOGIC(D, OP, V) { u64 o_ = D; u32 h_ = ((u32)(o_ >> 24 & M24) OP (V)) & M24; D = (o_ & ~((u64)M24 << 24)) | (u64)h_ << 24; LFLAGS(h_); }
#define SETH(D, h) D = (D & ~((u64)M24 << 24)) | (u64)(h) << 24
#define SHIFT(S, D, SH, LEFT) { u64 v_ = S, r_; u32 sh_ = (SH); if (sh_ == 0) { r_ = v_; fC = 0; fV = 0; } \
                   else if (LEFT) { fC = sh_ <= 56 ? (u32)(v_ >> (56 - sh_)) & 1 : 0; r_ = sh_ < 64 ? v_ << sh_ & M56 : 0; \
                                    fV = !((sh_ < 64 ? S56(r_) >> sh_ : (S56(r_) < 0 ? -1 : 0)) == S56(v_)); } \
                   else { fC = sh_ <= 64 ? (u32)(v_ >> (sh_ - 1)) & 1 : 0; r_ = (u64)(S56(v_) >> (sh_ < 63 ? sh_ : 63)) & M56; fV = 0; } \
                   D = r_; FLAGS(r_); }
#define LSHIFT(D, SH, LEFT) { u64 v_ = D; u32 h_ = (u32)(v_ >> 24) & M24, sh_ = (SH); if (sh_) { if (LEFT) { fC = h_ >> (24 - sh_) & 1; h_ = h_ << sh_ & M24; } \
                   else { fC = h_ >> (sh_ - 1) & 1; h_ >>= sh_; } } else fC = 0; D = (v_ & ~((u64)M24 << 24)) | (u64)h_ << 24; LFLAGS(h_); }
#define DIV(D, S) { u64 v_ = D; u32 s_ = (S); int df_ = ((u32)(v_ >> 55) & 1) != (s_ >> 23 & 1); u64 sh_ = (v_ << 1 | fC) & M56, al_ = EX24(s_); \
                   u64 r_ = (df_ ? sh_ + al_ : sh_ - al_) & M56; fC = 1 - ((u32)(r_ >> 55) & 1); D = r_; }
#define SRGET() (fC | fV << 1 | fZ << 2 | fN << 3 | fU << 4 | fE << 5 | SUPV << 11)
#define COND0 (!fC)
#define COND1 (fN == fV)
#define COND2 (!fZ)
#define COND3 (!fN)
#define COND4 (!(fZ || (!fU && !fE)))
#define COND5 (!fE)
#define COND6 1
#define COND7 (!fZ && fN == fV)
#define COND8 (fC)
#define COND9 (fN != fV)
#define COND10 (fZ)
#define COND11 (fN)
#define COND12 (fZ || (!fU && !fE))
#define COND13 (fE)
#define COND14 0
#define COND15 (fZ || fN != fV)
#endif
