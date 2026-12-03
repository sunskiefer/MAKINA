"""MAKINA: translate a Machinedrum USR machine (DSP56300 words) into a C function.

The decoder follows Rafael Cruz's simulator (Machinedrum-USR-byDrelva/tools/dsp56k.py) case by case; where that file
builds a Python closure, this one writes the same steps as C (helpers in src/machines/dsp.h). GPL-3.0.
    m2c.translate(asm, json, name) -> C source text of  void mk_<name>(MK *c, int entry)   entry 0 INIT, 1 TRIG, 2 RENDER
"""
import json, os, sys

M24 = 0xFFFFFF
BASE, TABLE, EXT, TMPX, TMPY = 0x2000, 0x8000, 0x10000, 0x600, 0x640
SYM = {1: TABLE, 6: EXT, 7: TMPX, 8: TMPY}
REG6 = {4: 'x0', 5: 'x1', 6: 'y0', 7: 'y1', 8: 'a0', 9: 'b0', 10: 'a2', 11: 'b2', 12: 'a1', 13: 'b1', 14: 'a', 15: 'b',
        42: 'ep', 48: 'vba', 49: 'sc', 56: 'sz', 57: 'sr', 58: 'omr', 59: 'sp', 60: 'ssh', 61: 'ssl', 62: 'la', 63: 'lc'}
for _i in range(8):
    REG6[16 + _i] = 'r%d' % _i; REG6[24 + _i] = 'n%d' % _i; REG6[32 + _i] = 'm%d' % _i
LNAME = ['a10', 'b10', 'x', 'y', 'a', 'b', 'ab', 'ba']
QQQ = [('x0', 'x0'), ('y0', 'y0'), ('x1', 'x0'), ('y1', 'y0'), ('x0', 'y1'), ('y0', 'x0'), ('x1', 'y0'), ('y1', 'x1')]
QQQQ = QQQ + [('x1', 'x1'), ('y1', 'y1'), ('x0', 'x1'), ('y0', 'y1'), ('y1', 'x0'), ('x0', 'y0'), ('y0', 'x1'), ('x1', 'y1')]
QQ = ['x0', 'y0', 'x1', 'y1']


class Unsupported(Exception):
    pass


def s24(v):
    return v - (1 << 24) if v & 0x800000 else v


def U(n):
    return n.upper()


class Gen:
    def __init__(self, words):
        self.p = dict((BASE + i, w) for i, w in enumerate(words)); self.t = 0; self.uses_sr = False

    def tmp(self):
        self.t += 1; return 't%d' % self.t

    # ---- registers
    def get(self, n):
        if n in ('x0', 'x1', 'y0', 'y1'):
            return U(n)
        if n in ('a', 'b'):
            return 'LIM(%s)' % U(n)
        k = n[0]
        if k in 'ab':
            i = n[1]
            if i == '0':
                return '((u32)%s & M24)' % U(k)
            if i == '1':
                return '((u32)(%s >> 24) & M24)' % U(k)
            return 'A2(%s)' % U(k)
        if k in 'rnm' and n[1:].isdigit():
            return U(n)
        if n == 'sr':
            self.uses_sr = True; return 'SRGET()'
        if n == 'la':
            return 'LA'
        if n == 'lc':
            return 'LC'
        if n == 'sp':
            return '(u32)(sp + lsp)'
        raise Unsupported('read ' + n)

    def set(self, n, v):
        if n in ('x0', 'x1', 'y0', 'y1'):
            return '%s = (%s) & M24;' % (U(n), v)
        if n in ('a', 'b'):
            return '%s = EX24(%s);' % (U(n), v)
        if n[0] in 'ab' and len(n) == 2 and n[1] in '012':
            k = U(n[0])
            if n[1] == '0':
                return '%s = (%s & ~(u64)M24) | ((%s) & M24);' % (k, k, v)
            if n[1] == '1':
                return '%s = (%s & ~((u64)M24 << 24)) | (u64)((%s) & M24) << 24;' % (k, k, v)
            return '%s = (%s & M48) | (u64)((%s) & 255) << 48;' % (k, k, v)
        if n[0] in 'rnm' and n[1:].isdigit():
            return '%s = (%s) & M24;' % (U(n), v)
        if n == 'sr':
            self.uses_sr = True
            return '{ u32 s_ = (%s); fC = s_ & 1; fV = s_ >> 1 & 1; fZ = s_ >> 2 & 1; fN = s_ >> 3 & 1; fU = s_ >> 4 & 1; fE = s_ >> 5 & 1; SUPV = s_ >> 11 & 1; }' % v
        if n == 'la':
            return 'LA = (%s) & M24;' % v
        if n == 'lc':
            return 'LC = (%s) & M24;' % v
        raise Unsupported('write ' + n)

    def lget(self, k):
        """Long read: C lines that define hi and lo temporaries; returns (lines, hi, lo)."""
        h, l = self.tmp(), self.tmp()
        if k in ('a10', 'b10'):
            a = U(k[0]); return ['u32 %s = (u32)(%s >> 24) & M24, %s = (u32)%s & M24;' % (h, a, l, a)], h, l
        if k == 'x':
            return ['u32 %s = X1, %s = X0;' % (h, l)], h, l
        if k == 'y':
            return ['u32 %s = Y1, %s = Y0;' % (h, l)], h, l
        if k in ('a', 'b'):
            v = self.tmp()
            return ['u64 %s = LIM48(%s); u32 %s = (u32)(%s >> 24) & M24, %s = (u32)%s & M24;' % (v, U(k), h, v, l, v)], h, l
        return ['u32 %s = LIM(%s), %s = LIM(%s);' % (h, U(k[0]), l, U(k[1]))], h, l

    def lset(self, k, hi, lo):
        if k in ('a10', 'b10'):
            a = U(k[0]); return '%s = (%s & ~M48) | (u64)(%s) << 24 | (%s);' % (a, a, hi, lo)
        if k == 'x':
            return 'X1 = %s; X0 = %s;' % (hi, lo)
        if k == 'y':
            return 'Y1 = %s; Y0 = %s;' % (hi, lo)
        if k in ('a', 'b'):
            return '%s = (EX24(%s) | (%s)) & M56;' % (U(k), hi, lo)
        return self.set(k[0], hi) + ' ' + self.set(k[1], lo)

    # ---- address generation: (lines to run, address expression, text)
    def step(self, i, d):
        return 'R%d = STEP_(R%d, M%d, %s);' % (i, i, i, d)

    def ea(self, mode, i):
        a = self.tmp()
        if mode == 0:
            return ['u32 %s = R%d; %s' % (a, i, self.step(i, '-S24(N%d)' % i))], a
        if mode == 1:
            return ['u32 %s = R%d; %s' % (a, i, self.step(i, 'S24(N%d)' % i))], a
        if mode == 2:
            return ['u32 %s = R%d; %s' % (a, i, self.step(i, '-1'))], a
        if mode == 3:
            return ['u32 %s = R%d; %s' % (a, i, self.step(i, '1'))], a
        if mode == 4:
            return ['u32 %s = R%d;' % (a, i)], a
        if mode == 5:
            return ['u32 %s = STEP_(R%d, M%d, S24(N%d));' % (a, i, i, i)], a
        if mode == 7:
            return ['%s u32 %s = R%d;' % (self.step(i, '-1'), a, i)], a
        raise Unsupported('ea mode %d' % mode)

    def src(self, n):
        return 'EX24(%s)' % U(n)

    # ---- ALU byte: C statement, or None
    def alu(self, o):
        D = 'AB'[o >> 3 & 1]; S = 'BA'[o >> 3 & 1]
        if o & 0x80:
            q = QQQ[o >> 4 & 7]
            return 'MUL(%s, %s, %d, %s, %d, %d);' % (U(q[0]), U(q[1]), 1 if o & 4 else 0, D, 1 if o & 2 else 0, o & 1)
        if o == 0:
            return None
        j, k = o >> 4 & 7, o & 7
        if o in (0x15, 0x1d):
            mag = o == 0x15
            if mag:
                return '{ s64 a_ = S56(A), b_ = S56(B); s64 t_ = (b_ < 0 ? -b_ : b_) - (a_ < 0 ? -a_ : a_); if (t_ <= 0) { B = A; fC = 0; } else fC = 1; }'
            return '{ s64 t_ = S56(B) - S56(A); if (t_ <= 0) { B = A; fC = 0; } else fC = 1; }'
        if j == 0:
            if k == 1:
                return '%s = %s;' % (D, S)
            if k == 3:
                return 'TST(%s);' % D
            if k == 5:
                return 'CMP(%s, %s);' % (D, S)
            if k == 7:
                return 'CMPM(%s, %s);' % (D, S)
            if k == 2:
                return '%s = (u64)(S56(%s) >> 1) & M56; ADD(%s, %s, 0);' % (D, D, D, S)
            if k == 6:
                return '%s = (u64)(S56(%s) >> 1) & M56; SUB(%s, %s, 0);' % (D, D, D, S)
            raise Unsupported('alu %02x' % o)
        if j == 1:
            if k == 0:
                return 'ADD(%s, %s, 0);' % (D, S)
            if k == 1:
                return '{ u64 r_ = RND_(%s); %s = r_; FLAGS(r_); fV = 0; }' % (D, D)
            if k == 2:
                return '%s = %s << 1 & M56; ADD(%s, %s, 0);' % (D, D, D, S)
            if k == 3:
                return '%s = 0; fC = fV = fN = fE = 0; fZ = fU = 1;' % D
            if k == 4:
                return 'SUB(%s, %s, 0);' % (D, S)
            if k == 6:
                return '%s = %s << 1 & M56; SUB(%s, %s, 0);' % (D, D, D, S)
            if k == 7:
                return '{ u32 h_ = (u32)(~%s >> 24) & M24; SETH(%s, h_); LFLAGS(h_); }' % (D, D)
            raise Unsupported('alu %02x' % o)
        if j in (2, 3):
            hi, lo = ('X1', 'X0') if j == 2 else ('Y1', 'Y0')
            val = '((EX24(%s) | %s) & M56)' % (hi, lo)
            if k == 0:
                return 'ADD(%s, %s, 0);' % (D, val)
            if k == 1:
                return 'ADD(%s, %s, fC);' % (D, val)
            if k == 4:
                return 'SUB(%s, %s, 0);' % (D, val)
            if k == 5:
                return 'SUB(%s, %s, fC);' % (D, val)
            return self.unary(j, k, D)
        r = ['x0', 'y0', 'x1', 'y1'][j - 4]
        if k == 0:
            return 'ADD(%s, %s, 0);' % (D, self.src(r))
        if k == 1:
            return '%s = %s;' % (D, self.src(r))
        if k == 4:
            return 'SUB(%s, %s, 0);' % (D, self.src(r))
        if k == 5:
            return 'CMP(%s, %s);' % (D, self.src(r))
        if k == 7:
            return 'CMPM(%s, %s);' % (D, self.src(r))
        return 'LOGIC(%s, %s, %s);' % (D, {2: '|', 3: '^', 6: '&'}[k], U(r))

    def unary(self, j, k, D):
        if k == 2:
            if j == 2:
                return '{ u64 v_ = %s; fC = (u32)v_ & 1; u64 r_ = (u64)(S56(v_) >> 1) & M56; %s = r_; FLAGS(r_); fV = 0; }' % (D, D)
            return '{ u64 v_ = %s; fC = (u32)(v_ >> 55) & 1; u64 r_ = v_ << 1 & M56; %s = r_; FLAGS(r_); fV = ((u32)(v_ >> 55) & 1) != ((u32)(v_ >> 54) & 1); }' % (D, D)
        if k == 3:
            if j == 2:
                return '{ u32 h_ = (u32)(%s >> 24) & M24; fC = h_ & 1; h_ >>= 1; SETH(%s, h_); LFLAGS(h_); }' % (D, D)
            return '{ u32 h_ = (u32)(%s >> 24) & M24; fC = h_ >> 23 & 1; h_ = h_ << 1 & M24; SETH(%s, h_); LFLAGS(h_); }' % (D, D)
        if k == 6:
            if j == 2:
                return '{ s64 s_ = S56(%s); u64 v_ = (u64)(s_ < 0 ? -s_ : s_) & M56; %s = v_; FLAGS(v_); }' % (D, D)
            return '{ u64 v_ = (u64)(-S56(%s)) & M56; %s = v_; FLAGS(v_); }' % (D, D)
        if k == 7:
            if j == 2:
                return '{ u32 h_ = (u32)(%s >> 24) & M24, c_ = fC; fC = h_ & 1; h_ = h_ >> 1 | c_ << 23; SETH(%s, h_); LFLAGS(h_); }' % (D, D)
            return '{ u32 h_ = (u32)(%s >> 24) & M24, c_ = fC; fC = h_ >> 23 & 1; h_ = (h_ << 1 | c_) & M24; SETH(%s, h_); LFLAGS(h_); }' % (D, D)
        raise Unsupported('unary')

    # ---- parallel moves: (lines before the ALU, lines after it, extra words), or (None, None, 0)
    def pmove(self, w, nxt):
        hi = w >> 16; mid = w >> 8 & 255
        mem = lambda sp, a: '%sR(%s)' % (sp, a)

        def mem_ea(mode, r):
            """(lines, address expression or None, extra words, immediate or None)"""
            if mode == 6:
                if r == 0:
                    return [], '0x%06xu' % nxt, 1, None
                if r == 4:
                    return [], None, 1, nxt
                raise Unsupported('ea 6/%d' % r)
            l, a = self.ea(mode, r)
            return l, a, 0, None

        def cap(expr, typ='u32'):
            t = self.tmp(); return '%s %s = %s;' % (typ, t, expr), t

        if hi == 0x20 and mid == 0:
            return None, None, 0
        if hi <= 0x09:  # class II
            d = 'ab'[hi & 1]
            l, a, ex, _ = mem_ea(mid >> 3 & 7, mid & 7)
            c1, v = cap('LIM(%s)' % U(d))
            if mid & 0x80:
                c2, s = cap('Y0')
                return l + [c1, c2], ['YW(%s, %s);' % (a, v), self.set(d, s)], ex
            c2, s = cap('X0')
            return l + [c1, c2], ['XW(%s, %s);' % (a, v), self.set(d, s)], ex
        if hi & 0xFC == 0x20:
            if hi == 0x20 and mid & 0xE0 == 0x40:  # address update
                l, a = self.ea(mid >> 3 & 3, mid & 7)
                return l, [], 0
            if hi == 0x20 and mid & 0xE0 == 0x20:
                raise Unsupported('ifcc handled elsewhere')
            v = w >> 8 & 0x3FF
            s, t = REG6.get(v >> 5), REG6.get(v & 31)
            if not s or not t:
                raise Unsupported('reg move %06x' % w)
            c1, x = cap(self.get(s))
            return [c1], [self.set(t, x)], 0
        if 0x24 <= hi <= 0x3F:  # short immediate
            dn = REG6.get(hi & 31); imm = mid
            if not dn:
                raise Unsupported('imm %06x' % w)
            val = imm << 16 if dn in ('x0', 'x1', 'y0', 'y1', 'a', 'b') else imm
            return [], [self.set(dn, '0x%06xu' % val)], 0
        if 0x40 <= hi <= 0x7F:
            if hi & 0xF4 == 0x40 and hi <= 0x4B:  # long
                ln = LNAME[(hi >> 1 & 4) | hi & 3]
                read = bool(mid & 0x80)
                if mid & 0x40:
                    l, a, ex, _ = mem_ea(mid >> 3 & 7, mid & 7)
                else:
                    l, a, ex = [], '0x%02xu' % (mid & 0x3F), 0
                if read:
                    c1, h = cap('XR(%s)' % a); c2, lo = cap('YR(%s)' % a)
                    return l + [c1, c2], [self.lset(ln, h, lo)], ex
                gl, h, lo = self.lget(ln)
                return l + gl, ['XW(%s, %s);' % (a, h), 'YW(%s, %s);' % (a, lo)], ex
            sp = 'Y' if hi & 8 else 'X'
            rn = REG6.get((hi >> 4 & 3) << 3 | hi & 7)
            if not rn:
                raise Unsupported('move %06x' % w)
            read = bool(mid & 0x80)
            if mid & 0x40:
                l, a, ex, imm = mem_ea(mid >> 3 & 7, mid & 7)
            else:
                l, a, ex, imm = [], '0x%02xu' % (mid & 0x3F), 0, None
            if imm is not None:
                return [], [self.set(rn, '0x%06xu' % imm)], ex
            if read:
                c1, v = cap(mem(sp, a))
                return l + [c1], [self.set(rn, v)], ex
            c1, v = cap(self.get(rn))
            return l + [c1], ['%sW(%s, %s);' % (sp, a, v)], ex
        if 0x10 <= hi <= 0x1F:
            read = bool(mid & 0x80)
            l, a, ex, imm = mem_ea(mid >> 3 & 7, mid & 7)
            if mid & 0x40:  # R:Y class I
                s1 = 'ab'[hi >> 3 & 1]; d1 = 'x0x1'[(hi >> 2 & 1) * 2:][:2]; rr = ['y0', 'y1', 'a', 'b'][hi & 3]
                if read:
                    if imm is not None:
                        c1, v = cap('LIM(%s)' % U(s1))
                        return [c1], [self.set(d1, v), self.set(rr, '0x%06xu' % imm)], ex
                    c1, v = cap('LIM(%s)' % U(s1)); c2, m = cap('YR(%s)' % a)
                    return l + [c1, c2], [self.set(d1, v), self.set(rr, m)], ex
                c1, v = cap('LIM(%s)' % U(s1)); c2, m = cap(self.get(rr))
                return l + [c1, c2], [self.set(d1, v), 'YW(%s, %s);' % (a, m)], ex
            rr = ['x0', 'x1', 'a', 'b'][hi >> 2 & 3]; s2 = 'ab'[hi >> 1 & 1]; d2 = 'y0y1'[(hi & 1) * 2:][:2]
            if read:
                if imm is not None:
                    c1, v = cap('LIM(%s)' % U(s2))
                    return [c1], [self.set(rr, '0x%06xu' % imm), self.set(d2, v)], ex
                c1, m = cap('XR(%s)' % a); c2, v = cap('LIM(%s)' % U(s2))
                return l + [c1, c2], [self.set(rr, m), self.set(d2, v)], ex
            c1, m = cap(self.get(rr)); c2, v = cap('LIM(%s)' % U(s2))
            return l + [c1, c2], ['XW(%s, %s);' % (a, m), self.set(d2, v)], ex
        if hi >= 0x80:  # X:Y
            rx = w >> 8 & 7; xm = {0: 4, 1: 1, 2: 2, 3: 3}[w >> 11 & 3]
            ym = {0: 4, 1: 1, 2: 2, 3: 3}[w >> 20 & 3]
            ry = (w >> 13 & 3) + (0 if rx >= 4 else 4)
            lx, ax = self.ea(xm, rx); ly, ay = self.ea(ym, ry)
            xr = ['x0', 'x1', 'a', 'b'][w >> 18 & 3]; yr = ['y0', 'y1', 'a', 'b'][w >> 16 & 3]
            xw = bool(w >> 15 & 1); yw = bool(w >> 22 & 1)
            pre = lx + ly; post = []
            if xw:
                c1, v = cap('XR(%s)' % ax); pre.append(c1); post.append(self.set(xr, v))
            else:
                c1, v = cap(self.get(xr)); pre.append(c1); post.append('XW(%s, %s);' % (ax, v))
            if yw:
                c1, v = cap('YR(%s)' % ay); pre.append(c1); post.append(self.set(yr, v))
            else:
                c1, v = cap(self.get(yr)); pre.append(c1); post.append('YW(%s, %s);' % (ay, v))
            return pre, post, 0
        raise Unsupported('move field %06x' % w)

    # ---- one instruction: dict(code=[lines], size, flow)
    #   flow: None | ('jump', t) | ('cjump', cond, t) | ('call', t, ret) | ('ccall', cond, t, ret) | ('rts',) | ('do', la) | ('rep',)
    def compile(self, pc):
        p = self.p
        w = p.get(pc, 0); n = p.get(pc + 1, 0)
        top = w >> 16
        if top in (8, 9) and w >> 8 & 0x40:
            raise Unsupported('peripheral access at P:%06x' % pc)
        if top >= 0x10 or top in (8, 9):
            return self.c_par(pc, w, n)
        return self.c_np(pc, w, n)

    def ins(self, code, size, flow=None):
        return dict(code=code if isinstance(code, list) else [code], size=size, flow=flow)

    def c_par(self, pc, w, n):
        lo = w & 255
        if w >> 12 in (0x202, 0x203):  # IFcc
            cc = w >> 8 & 15; af = self.alu(lo); upd = w >> 12 == 0x203
            if upd:
                return self.ins('if (COND%d) { %s }' % (cc, af), 1)
            return self.ins('if (COND%d) { u32 k_ = fC, kv_ = fV, kz_ = fZ, kn_ = fN, ku_ = fU, ke_ = fE; %s fC = k_; fV = kv_; fZ = kz_; fN = kn_; fU = ku_; fE = ke_; }' % (cc, af), 1)
        pre, post, ex = self.pmove(w, n)
        af = self.alu(lo)
        size = 1 + ex
        if pre is None and af is None:
            return self.ins([], size)
        if pre is None:
            return self.ins(af, size)
        return self.ins(pre + ([af] if af else []) + post, size)

    def c_np(self, pc, w, n):
        top = w >> 16; mid = w >> 8 & 255; lo = w & 255
        if w == 0:
            return self.ins([], 1)
        if w == 0x00000C:
            return self.ins([], 1, ('rts',))
        if w == 0x00008C:
            return self.ins('LPOP();', 1)
        if top == 0 and lo & 0xFC in (0xB8, 0xF8):
            ee = lo & 3; isor = lo & 0x40
            if ee == 1:
                self.uses_sr = True
                v = 'SRGET() | 0x%02xu' % mid if isor else 'SRGET() & 0x%04xu' % (mid | 0xFF00)
                return self.ins(self.set('sr', v), 1)
            return self.ins([], 1)
        if w & 0xFFFFFE == 0x000008 or w & 0xFFFFFE == 0x00000A:
            D = 'AB'[w & 1]
            return self.ins(('SUB' if w & 2 else 'ADD') + '(%s, 1, 0);' % D, 1)
        if top == 1 and mid & 0xC0 == 0x40:
            ii = mid & 0x3F; D = 'AB'[lo >> 3 & 1]; k = lo & 7
            if mid == 0x41 and lo & 0xC0 == 0xC0:
                q = QQ[lo >> 4 & 3]
                return self.ins('MULI(%s, 0x%06xu, %d, %s, %d);' % (U(q), n, 1 if lo & 4 else 0, D, lo & 3), 2)
            if lo & 0xC0 == 0xC0 and ii == 0:
                imm = n; size = 2
            elif lo & 0xC0 == 0x80:
                imm = ii; size = 1
            else:
                raise Unsupported('imm alu %06x' % w)
            if k not in (0, 2, 3, 4, 5, 6):
                raise Unsupported('imm alu %06x' % w)
            aligned = ((imm | 0xFFFF000000 if imm & 0x800000 else imm) << 24) & ((1 << 56) - 1) if size == 2 else imm << 24
            al = '0x%xull' % aligned
            if k == 0:
                return self.ins('ADD(%s, %s, 0);' % (D, al), size)
            if k == 4:
                return self.ins('SUB(%s, %s, 0);' % (D, al), size)
            if k == 5:
                return self.ins('CMP(%s, %s);' % (D, al), size)
            return self.ins('LOGIC(%s, %s, 0x%06xu);' % (D, {2: '|', 3: '^', 6: '&'}[k], imm), size)
        if w & 0xFFFFC7 == 0x018040:
            return self.ins('DIV(%s, %s);' % ('AB'[lo >> 3 & 1], U(QQ[lo >> 4 & 3])), 1)
        if top == 1 and w & 0xFFFF80 in (0x012680, 0x012780):
            q = QQQQ[lo & 15]; neg = bool(lo & 0x10); D = 'AB'[lo >> 5 & 1]; uu = bool(lo & 0x40); acc = w & 0xFFFF80 == 0x012680
            a = '(s64)%s' % U(q[0]) if uu else '(s64)S24(%s)' % U(q[0])
            return self.ins('{ s64 p_ = (%s * (s64)%s) * 2; %s u64 r_ = (u64)(%s + p_) & M56; %s = r_; FLAGS(r_); }'
                            % (a, U(q[1]), 'p_ = -p_;' if neg else '', 'S56(%s)' % D if acc else '0', D), 1)
        if top == 1 and w & 0xFFFC80 == 0x012480:
            q = QQQQ[lo & 15]; neg = bool(lo & 0x10); D = 'AB'[lo >> 5 & 1]; kind = (w >> 8 & 3, w >> 6 & 1)
            nm = {(0, 0): 'ss', (1, 0): 'su', (1, 1): 'uu'}.get(kind)
            if nm is None:
                raise Unsupported('dmac %06x' % w)
            a = '(s64)%s' % U(q[0]) if nm == 'uu' else '(s64)S24(%s)' % U(q[0])
            c = '(s64)S24(%s)' % U(q[1]) if nm == 'ss' else '(s64)%s' % U(q[1])
            return self.ins('{ s64 p_ = (%s * %s) * 2; %s u64 r_ = (u64)((S56(%s) >> 24) + p_) & M56; %s = r_; FLAGS(r_); }'
                            % (a, c, 'p_ = -p_;' if neg else '', D, D), 1)
        if top == 1 and mid & 0xE0 == 0 and lo & 0xC3 in (0xC0, 0xC1, 0xC2, 0xC3):
            raise Unsupported('mpy #n %06x' % w)
        if top in (2, 3) and lo & 0x80:  # MOVE X/Y:(Rn+aa)
            r = mid & 7; aa = (w >> 11 & 63) << 1 | lo >> 6 & 1
            if aa & 0x40:
                aa -= 128
            rg = REG6.get(lo & 15); sp = 'Y' if lo & 0x20 else 'X'
            if not rg:
                raise Unsupported('move disp %06x' % w)
            addr = '((R%d + (u32)(%d)) & M24)' % (r, aa)
            if lo & 0x10:
                return self.ins(self.set(rg, '%sR(%s)' % (sp, addr)), 1)
            return self.ins('{ u32 v_ = %s; %sW(%s, v_); }' % (self.get(rg), sp, addr), 1)
        if top in (2, 3):  # Tcc
            cc = mid >> 4
            if top == 2 and mid & 8:
                return self.ins('if (COND%d) R%d = R%d;' % (cc, lo & 7, mid & 7), 1)
            j = lo >> 4 & 7; D = 'AB'[lo >> 3 & 1]; S = 'BA'[lo >> 3 & 1]
            if j == 0:
                get = S
            elif j >= 4:
                get = self.src(['x0', 'y0', 'x1', 'y1'][j - 4])
            else:
                raise Unsupported('tcc %06x' % w)
            if top == 3:
                return self.ins('if (COND%d) { %s = %s; R%d = R%d; }' % (cc, D, get, lo & 7, mid & 7), 1)
            return self.ins('if (COND%d) %s = %s;' % (cc, D, get), 1)
        if top == 4:
            if mid & 0xC0 == 0:  # LUA (Rn+aa)
                r = mid & 7; aa = (mid >> 3 & 7) << 4 | lo >> 4 & 15
                if aa & 0x40:
                    aa -= 128
                d = lo & 15; nm = ('r%d' if d < 8 else 'n%d') % (d & 7)
                return self.ins(self.set(nm, 'STEP_(R%d, M%d, %d)' % (r, r, aa)), 1)
            if mid & 0xE0 == 0x40 and lo & 0xE0 == 0:  # LUA ea
                mode = mid >> 3 & 3; r = mid & 7; nm = REG6[16 + (lo & 31) if (lo & 31) < 8 else 24 + (lo & 7)]
                nm = REG6.get(lo & 31) or nm
                dd = ['-S24(N%d)' % r, 'S24(N%d)' % r, '-1', '1'][mode]
                return self.ins(self.set(nm, 'STEP_(R%d, M%d, %s)' % (r, r, dd)), 1)
            if lo & 0xE0 == 0xA0:
                rg = REG6.get(mid & 0x3F); c = REG6.get(32 + (lo & 31))
                if not rg or not c:
                    raise Unsupported('movec %06x' % w)
                if mid & 0x80:
                    return self.ins(self.set(c, self.get(rg)), 1)
                return self.ins(self.set(rg, self.get(c)), 1)
        if top == 5:
            if lo & 0x20:
                c = REG6.get(32 + (lo & 31))
                if not c:
                    raise Unsupported('movec %06x' % w)
                if lo & 0xE0 == 0xA0:
                    return self.ins(self.set(c, '0x%02xu' % mid), 1)
                sp = 'Y' if lo & 0x40 else 'X'
                read = bool(mid & 0x80)
                if mid & 0x40:
                    mode, r = mid >> 3 & 7, mid & 7
                    if mode == 6 and r == 4:
                        return self.ins(self.set(c, '0x%06xu' % n), 2)
                    if mode == 6:
                        a = '0x%06xu' % n
                        return self.ins(self.set(c, '%sR(%s)' % (sp, a)) if read else '%sW(%s, %s);' % (sp, a, self.get(c)), 2)
                    l, a = self.ea(mode, r)
                    return self.ins(l + [self.set(c, '%sR(%s)' % (sp, a)) if read else '%sW(%s, %s);' % (sp, a, self.get(c))], 1)
                a = '0x%02xu' % (mid & 0x3F)
                return self.ins(self.set(c, '%sR(%s)' % (sp, a)) if read else '%sW(%s, %s);' % (sp, a, self.get(c)), 1)
            d = (w >> 6 & 15) << 5 | lo & 31
            if d & 0x100:
                d -= 512
            kind = mid & 0x0C; cc = mid >> 4; tgt = (pc + d) & M24
            if kind == 0x04:
                return self.ins([], 1, ('cjump', cc, tgt))
            if kind == 0x0C and mid >> 4 == 0:
                return self.ins([], 1, ('jump', tgt))
            if kind == 0x08 and mid >> 4 == 0:
                return self.ins([], 1, ('call', tgt, pc + 1))
            if kind == 0x00:
                return self.ins([], 1, ('ccall', cc, tgt, pc + 1))
            raise Unsupported('branch %06x' % w)
        if top == 7:  # MOVEM
            rg = REG6.get(lo & 0x3F); read = bool(mid & 0x80)
            if not rg or lo & 0x40:
                raise Unsupported('movem %06x' % w)
            if not read:
                raise Unsupported('write to P')
            if mid & 0x40:
                mode, r = mid >> 3 & 7, mid & 7
                if mode == 6:
                    return self.ins(self.set(rg, 'PR(0x%06xu)' % n), 2)
                l, a = self.ea(mode, r)
                return self.ins(l + [self.set(rg, 'PR(%s)' % a)], 1)
            return self.ins(self.set(rg, 'PR(0x%02xu)' % (mid & 0x3F)), 1)
        if top == 6:
            return self.c_loop(pc, w, n)
        if top in (0x0A, 0x0B):
            return self.c_ab(pc, w, n)
        if top == 0x0C:
            if w >> 12 == 0x0C0:
                return self.ins([], 1, ('jump', w & 0xFFF))
            if w & 0xFFFF00 in (0x0C1C00, 0x0C1D00):
                sh = lo >> 1 & 63; S = 'AB'[lo >> 7 & 1]; D = 'AB'[lo & 1]; left = 1 if w & 0x100 else 0
                return self.ins('SHIFT(%s, %s, %d, %d);' % (S, D, sh, left), 1)
            if w & 0xFFFFC0 in (0x0C1E80, 0x0C1EC0):
                sh = lo >> 1 & 31; D = 'AB'[lo & 1]; left = 1 if lo & 0x40 == 0 else 0
                return self.ins('LSHIFT(%s, %d, %d);' % (D, sh, left), 1)
            if w & 0xFFFFE0 in (0x0C1E40, 0x0C1E60):
                sr = ['?', '?', 'a1', 'b1', 'x0', 'y0', 'x1', 'y1'][lo >> 1 & 7]; S = 'AB'[lo >> 4 & 1]; D = 'AB'[lo & 1]; left = 1 if lo & 0x20 == 0 else 0
                if sr == '?':
                    raise Unsupported('shift reg')
                return self.ins('SHIFT(%s, %s, %s & 63, %d);' % (S, D, self.get(sr), left), 1)
            if w & 0xFFFFF0 in (0x0C1E10, 0x0C1E30):
                sr = ['?', '?', 'a1', 'b1', 'x0', 'y0', 'x1', 'y1'][lo >> 1 & 7]; D = 'AB'[lo & 1]; left = 1 if lo & 0x20 == 0 else 0
                if sr == '?':
                    raise Unsupported('shift reg')
                return self.ins('LSHIFT(%s, %s & 31, %d);' % (D, self.get(sr), left), 1)
            if w & 0xFFFFFC == 0x0C1E00:     # CLB
                S = 'AB'[lo >> 1 & 1]; D = 'AB'[lo & 1]
                return self.ins('{ u64 v_ = %s; int k_ = 0; if (v_) { u32 tb_ = (u32)(v_ >> 55) & 1; while (k_ < 56 && ((u32)(v_ >> (55 - k_)) & 1) == tb_) k_++; } '
                                'u64 r_ = ((u64)(s64)(v_ ? 9 - k_ : 0) << 24) & M56; %s = r_; FLAGS(r_); }' % (S, D), 1)
            if w & 0xFFFFF0 == 0x0C1E20:     # NORMF
                sr = ['?', '?', 'a1', 'b1', 'x0', 'y0', 'x1', 'y1'][lo >> 1 & 7]; D = 'AB'[lo & 1]
                if sr == '?':
                    raise Unsupported('normf')
                return self.ins('{ s32 k_ = S24(%s); if (k_ < 0) { SHIFT(%s, %s, (u32)(-k_), 1); } else { SHIFT(%s, %s, (u32)k_, 0); } }' % (self.get(sr), D, D, D, D), 1)
            if w & 0xFF8000 == 0x0C8000:
                return self.c_brbit(pc, w, n)
            raise Unsupported('%06x' % w)
        if top == 0x0D:
            if w >> 12 == 0x0D0:
                return self.ins([], 1, ('call', w & 0xFFF, pc + 1))
            if w == 0x0D10C0:
                return self.ins([], 2, ('jump', (pc + n) & M24))
            if w == 0x0D1080:
                return self.ins([], 2, ('call', (pc + n) & M24, pc + 2))
            if w & 0xFFFFF0 == 0x0D1040:
                return self.ins([], 2, ('cjump', lo & 15, (pc + n) & M24))
            if w & 0xFFFFF0 == 0x0D1000:
                return self.ins([], 2, ('ccall', lo & 15, (pc + n) & M24, pc + 2))
            if w & 0xFF8000 == 0x0D8000:
                return self.c_brbit(pc, w, n)
            raise Unsupported('%06x' % w)
        if top == 0x0E:
            return self.ins([], 1, ('cjump', mid >> 4, w & 0xFFF))
        if top == 0x0F:
            return self.ins([], 1, ('ccall', mid >> 4, w & 0xFFF, pc + 1))
        raise Unsupported('%06x' % w)

    def c_brbit(self, pc, w, n):
        mid = w >> 8 & 255; lo = w & 255; b = lo & 31; sub = w >> 16 == 0x0D
        sets = 1 if lo & 0x20 else 0; t = (pc + n) & M24
        pre = []
        if mid & 0xC0 == 0xC0 and lo & 0x80:
            get = self.get(REG6.get(mid & 0x3F))
        elif mid & 0xC0 == 0xC0:
            raise Unsupported('brbit pp')
        else:
            sp = 'Y' if lo & 0x40 else 'X'
            if lo & 0x80:
                get = '%sR(0x%02xu)' % (sp, mid & 0x3F)
            else:
                pre, a = self.ea(mid >> 3 & 7, mid & 7); get = '%sR(%s)' % (sp, a)
        code = pre + ['fC = (%s) >> %d & 1;' % (get, b)]
        cond = 'fC == %d' % sets
        return self.ins(code, 2, ('ccall', cond, t, pc + 2) if sub else ('cjump', cond, t))

    def c_loop(self, pc, w, n):
        mid = w >> 8 & 255; lo = w & 255; pre = []
        if lo & 0x80:
            cnt = mid | (lo & 15) << 8; kind = lo >> 4 & 7
            src = '%du' % cnt
        else:
            kind = lo >> 4 & 3
            hi2 = mid >> 6
            sp = 'Y' if lo & 0x40 else 'X'
            if hi2 == 3:
                src = self.get(REG6.get(mid & 0x3F))
            elif hi2 == 1:
                pre, a = self.ea(mid >> 3 & 7, mid & 7); src = '%sR(%s)' % (sp, a)
            elif hi2 == 0:
                src = '%sR(0x%02xu)' % (sp, mid & 0x3F)
            else:
                raise Unsupported('loop %06x' % w)
        cnt = '{ u32 c_ = (%s) & 0xFFFF; if (!c_) c_ = 65536;' % src
        if kind == 2:
            inner = self.compile(pc + 1)
            if inner['flow'] is not None:
                raise Unsupported('rep of a flow instruction')
            return self.ins(pre + [cnt + ' for (u32 i_ = 0; i_ < c_; i_++) { ' + ' '.join(inner['code']) + ' } }'], 1 + inner['size'])
        la = n if kind == 0 else (pc + n) & M24
        return self.ins(pre + [cnt + ' LPUSH(); LA = 0x%06xu; LC = c_; }' % la], 2, ('do', la))

    def c_ab(self, pc, w, n):
        top = w >> 16; mid = w >> 8 & 255; lo = w & 255
        if w & 0xFEF880 == 0x0A7080:
            r = mid & 7; rg = REG6.get(lo & 0x3F); sp = 'Y' if top == 0x0B else 'X'; read = bool(lo & 0x40)
            if not rg:
                raise Unsupported('move disp %06x' % w)
            addr = '((R%d + 0x%06xu) & M24)' % (r, n)
            if read:
                return self.ins(self.set(rg, '%sR(%s)' % (sp, addr)), 2)
            return self.ins('{ u32 v_ = %s; %sW(%s, v_); }' % (self.get(rg), sp, addr), 2)
        if mid & 0xC0 == 0xC0 and lo & 0xD0 == 0x80 and lo & 0xE0 in (0x80, 0xA0):
            mode, r = mid >> 3 & 7, mid & 7; sub = top == 0x0B; cc = lo & 15 if lo & 0x20 else None
            if not (mode == 6 and r == 0):
                raise Unsupported('jump through a register')
            if cc is None:
                return self.ins([], 2, ('call', n, pc + 2) if sub else ('jump', n))
            return self.ins([], 2, ('ccall', cc, n, pc + 2) if sub else ('cjump', cc, n))
        k = lo >> 5 & 7; b = lo & 31; pre = []
        if mid & 0xC0 == 0xC0:
            rg = REG6.get(mid & 0x3F)
            if not rg:
                raise Unsupported('bit reg %06x' % w)
            get = self.get(rg); put = lambda v: self.set(rg, v)
            code = {(0x0A, 2): 'bclr', (0x0A, 3): 'bset', (0x0B, 2): 'bchg', (0x0B, 3): 'btst', (0x0A, 0): 'jclr', (0x0A, 1): 'jset', (0x0B, 0): 'jsclr', (0x0B, 1): 'jsset'}.get((top, k))
        elif mid & 0xC0 == 0x80:
            raise Unsupported('bit pp %06x' % w)
        else:
            sp = 'Y' if lo & 0x40 else 'X'
            if mid & 0x40:
                pre, a = self.ea(mid >> 3 & 7, mid & 7)
            else:
                a = '0x%02xu' % (mid & 0x3F)
            get = '%sR(%s)' % (sp, a); put = lambda v: '%sW(%s, %s);' % (sp, a, v)
            bit5 = lo >> 5 & 1; jump = bool(lo & 0x80)
            code = {(0x0A, 0): 'bclr', (0x0A, 1): 'bset', (0x0B, 0): 'bchg', (0x0B, 1): 'btst'}[(top, bit5)] if not jump else {(0x0A, 0): 'jclr', (0x0A, 1): 'jset', (0x0B, 0): 'jsclr', (0x0B, 1): 'jsset'}[(top, bit5)]
        if code is None:
            raise Unsupported('bit %06x' % w)
        if code[0] == 'j':
            sub = code.startswith('js'); want = 1 if code.endswith('set') else 0
            c = pre + ['fC = (%s) >> %d & 1;' % (get, b)]
            cond = 'fC == %d' % want
            return self.ins(c, 2, ('ccall', cond, n, pc + 2) if sub else ('cjump', cond, n))
        c = pre + ['{ u32 v_ = %s; fC = v_ >> %d & 1;' % (get, b)]
        if code == 'bclr':
            c.append(put('v_ & ~(1u << %d)' % b))
        elif code == 'bset':
            c.append(put('v_ | 1u << %d' % b))
        elif code == 'bchg':
            c.append(put('v_ ^ 1u << %d' % b))
        c.append('}')
        return self.ins(c, 1)


def cond_text(c):
    return 'COND%d' % c if isinstance(c, int) else c


def translate(words, labels, name):
    """words: relocated program (origin BASE). labels: {name: word offset}. Returns C text."""
    g = Gen(words); end = BASE + len(words)
    entries = [BASE + labels[k] for k in ('INIT', 'TRIG', 'RENDER')]
    code = {}; todo = list(entries); targets = set(entries); rets = set(); dos = {}
    while todo:
        pc = todo.pop()
        while pc not in code:
            if not BASE <= pc < end:
                raise Unsupported('flow leaves the program at %06x' % pc)
            i = code[pc] = g.compile(pc); f = i['flow']; nxt = pc + i['size']
            if f is None:
                pc = nxt; continue
            k = f[0]
            if k == 'jump':
                targets.add(f[1]); pc = f[1]; continue
            if k == 'rts':
                break
            if k == 'cjump':
                targets.add(f[2]); todo.append(f[2])
            elif k == 'call':
                targets.add(f[1]); todo.append(f[1]); rets.add(f[2]); targets.add(f[2])
            elif k == 'ccall':
                targets.add(f[2]); todo.append(f[2]); rets.add(f[3]); targets.add(f[3])
            elif k == 'do':
                if f[1] in dos and dos[f[1]] != pc + 2:
                    raise Unsupported('two loops end at %06x' % f[1])
                dos[f[1]] = pc + 2; targets.add(pc + 2)
            pc = nxt
    L = lambda a: 'L%06x' % a
    out = []
    out.append('/* %s: translated by tools/m2c.py from the machine source. Do not edit. */' % name)
    out.append('static const u32 P_%s[%d] = {' % (name, len(words)))
    for i in range(0, len(words), 12):
        out.append('  ' + ' '.join('0x%06x,' % w for w in words[i:i + 12]))
    out.append('};')
    sup = g.uses_sr
    out.append('void mk_%s(MK *c, int entry) {' % name)
    out.append('  u32 *x = c->x, *y = c->y; u64 A = c->a, B = c->b; u32 X0 = c->x0, X1 = c->x1, Y0 = c->y0, Y1 = c->y1;')
    out.append('  u32 ' + ', '.join('R%d = c->r[%d]' % (i, i) for i in range(8)) + ';')
    out.append('  u32 ' + ', '.join('N%d = c->n[%d]' % (i, i) for i in range(8)) + ';')
    out.append('  u32 M0 = M24, M1 = M24, M2 = M24, M3 = M24, M4 = M24, M5 = M24, M6 = M24, M7 = 0x1F;')
    out.append('  u32 fC = c->fl & 1, fV = c->fl >> 1 & 1, fZ = c->fl >> 2 & 1, fN = c->fl >> 3 & 1, fU = c->fl >> 4 & 1, fE = c->fl >> 5 & 1, SUPV = c->fl >> 11 & 1;')
    out.append('  u32 LA = M24, LC = 0, lsa[8], lsc[8], stk[24]; int lsp = 0, sp = 1; stk[0] = 0;')
    out.append('#define SUP %s' % ('SUPV' if sup else '0'))
    out.append('#define PR(a) ((u32)((a) - MK_BASE) < %du ? P_%s[(a) - MK_BASE] : 0)' % (len(words), name))
    out.append('#define LPUSH() { lsa[lsp & 7] = LA; lsc[lsp & 7] = LC; lsp++; }')
    out.append('#define LPOP() { lsp--; LA = lsa[lsp & 7]; LC = lsc[lsp & 7]; }')
    out.append('  (void)X1; (void)Y1; (void)SUPV; (void)fU; (void)fE; (void)lsa; (void)lsc; (void)LC;')
    out.append('  switch (entry) { case 0: goto %s; case 1: goto %s; default: goto %s; }' % tuple(L(e) for e in entries))
    order = sorted(code)
    for idx, pc in enumerate(order):
        i = code[pc]; f = i['flow']; nxt = pc + i['size']; lines = []
        if pc in targets:
            lines.append('%s: ;' % L(pc))
        body = list(i['code']); jumped_always = False
        if f is not None:
            k = f[0]
            if k == 'jump':
                body.append('goto %s;' % L(f[1])); jumped_always = True
            elif k == 'cjump':
                body.append('if (%s) goto %s;' % (cond_text(f[1]), L(f[2])))
            elif k == 'call':
                body.append('stk[sp++ & 15] = 0x%06xu; goto %s;' % (f[2], L(f[1]))); jumped_always = True
            elif k == 'ccall':
                body.append('if (%s) { stk[sp++ & 15] = 0x%06xu; goto %s; }' % (cond_text(f[1]), f[3], L(f[2])))
            elif k == 'rts':
                body.append('goto ret;'); jumped_always = True
        if body:
            lines.append('  { ' + ' '.join(body) + ' }')
        la = nxt - 1
        if la in dos and not jumped_always:
            lines.append('  if (LA == 0x%06xu) { if (LC > 1) { LC--; goto %s; } LPOP(); }' % (la, L(dos[la])))
        if not jumped_always:
            if nxt not in code:
                raise Unsupported('falls off decoded code at %06x' % nxt)
            if idx + 1 >= len(order) or order[idx + 1] != nxt:
                lines.append('  goto %s;' % L(nxt)); targets.add(nxt)
        out.extend(lines)
    # labels used by late gotos must exist: second pass adds any that were missing
    text = '\n'.join(out)
    for pc in order:
        if pc in targets and (L(pc) + ': ;') not in text:
            raise Unsupported('label order problem at %06x' % pc)
    out.append('ret: switch (stk[--sp & 15]) {')
    for r in sorted(rets):
        out.append('    case 0x%06xu: goto %s;' % (r, L(r)))
    out.append('    default: break; }')
    out.append('  c->a = A; c->b = B; c->x0 = X0; c->x1 = X1; c->y0 = Y0; c->y1 = Y1;')
    out.append('  ' + ' '.join('c->r[%d] = R%d;' % (i, i) for i in range(8)))
    out.append('  ' + ' '.join('c->n[%d] = N%d;' % (i, i) for i in range(8)))
    out.append('  c->fl = fC | fV << 1 | fZ << 2 | fN << 3 | fU << 4 | fE << 5 | SUPV << 11;')
    out.append('#undef SUP\n#undef PR\n#undef LPUSH\n#undef LPOP')
    out.append('}')
    return '\n'.join(out) + '\n'


def load(asm, js, tools):
    sys.path.insert(0, tools)
    import asm56k
    r = asm56k.assemble(asm); d = json.load(open(js)); L = r['labels']; w = list(r['words'])

    def word(e):
        return (L[e], 1) if isinstance(e, str) else (L[e['symbol']], e.get('word_delta', 1))
    for e in d['program'].get('relocations', []):
        i = sum(word(e)); w[i] = (w[i] + BASE) & M24
    for e in d['program'].get('imports', []):
        i = sum(word(e)); w[i] = (w[i] + SYM[e['abi_symbol']]) & M24
    return d, w, L
