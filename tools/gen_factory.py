#!/usr/bin/env python3
"""MAKINA's factory bank: eight sounds for each of the 20 machines (160) and sixteen kits, written to src/factory_gen.h.
A sound lists only the knobs that differ from the machine's defaults; a named value (GRV 'ROLL') is that name's middle.
    python3 tools/gen_factory.py <path to Machinedrum-USR-byDrelva>"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import gen_machines

S = {
 'SI': [('DEEP ROLL', dict(PTCH=36, TAIL=80, WEIG=50, GRIT=30, BRT=40, PUMP=100, GRV='ROLL')), ('OFFBEAT', dict(GRV='OFFB', TAIL=50, PUMP=110)),
        ('GALLOP', dict(GRV='GALL', GRIT=70, BRT=60)), ('TRIPLET', dict(GRV='TRIP', TAIL=60)), ('WAREHOUSE', dict(GRV='WARE', GRIT=90, BRT=70, WEIG=80)),
        ('EVOLVE 8', dict(GRV='EV8', VAR=20)), ('RANDOM', dict(GRV='RND', VAR=64, TAIL=70))],
 'AT': [('ACID LINE', dict(WAVE=20, CUT=40, RES=100, ENV=100, DEC=50)), ('SUB BASS', dict(PTCH=24, WAVE=100, CUT=30, RES=20, ENV=70, DEC=80)),
        ('SQUARE LEAD', dict(PTCH=72, WAVE=90, CUT=80, RES=40, ENV=90, DEC=90)), ('PLUCK', dict(PTCH=56, WAVE=40, CUT=50, RES=70, ENV=110, DEC=30)),
        ('HOLD DRONE', dict(CUT=60, RES=80, ENV=64, DEC=127)), ('MINOR LINE', dict(SCAL='MIN', CUT=55, RES=85, ENV=95, DEC=45)),
        ('RUBBER', dict(PTCH=32, WAVE=64, CUT=35, RES=110, ENV=120, DEC=40))],
 'BL': [('FM KICK', dict(PTCH=12, FM=100, FDEC=18, DEC=45)), ('BELL', dict(PTCH=88, RATI=7, FM=80, FDEC=90, DEC=100)),
        ('BLIP', dict(PTCH=96, RATI=2, FM=50, FDEC=10, DEC=15)), ('WOOD', dict(PTCH=60, RATI=5, FM=40, FDEC=25, DEC=30)),
        ('FM BASS', dict(PTCH=28, RATI=1, FM=70, FDEC=50, DEC=60)), ('METAL', dict(PTCH=76, RATI=11, FM=110, DTUN=80, FDEC=70, DEC=70)),
        ('PENT BLEEP', dict(SCAL='PENT', PTCH=84, FM=60, FDEC=30, DEC=35))],
 'ER': [('SUB VOICE', dict(PTCH=30, SUB=100, SHAP=100, LPF=20, RESO=60, FENV=80, DEC=80)), ('GRIT LEAD', dict(PTCH=64, SUB=20, GRIT=90, LPF=50, RESO=90, FENV=100, DEC=70)),
        ('SOFT', dict(SHAP=40, LPF=40, RESO=40, FENV=60, DEC=90)), ('ZAP', dict(PTCH=80, FENV=127, RESO=110, DEC=25, LPF=10)),
        ('DARK', dict(PTCH=36, LPF=8, RESO=70, FENV=50, DEC=100, SUB=60)), ('HOLLOW', dict(SHAP=0, LPF=60, RESO=100, FENV=70)),
        ('LONG', dict(DEC=120, LPF=30, FENV=110))],
 'ST': [('DUB MIN7', dict(CHRD='MIN7', CUT=45, ENV=100, DEC=50)), ('MIN9 WIDE', dict(CHRD='MIN9', SHPE=70, CUT=55, DEC=60)),
        ('SUS STAB', dict(CHRD='SUS9', DRIV=70, CUT=50, RES=70, DEC=35)), ('FIFTH HIT', dict(CHRD='5TH', DRIV=90, CUT=60, DEC=25)),
        ('MAJ9 PAD', dict(CHRD='MAJ9', CUT=50, ENV=60, DEC=110)), ('DIM DARK', dict(CHRD='DIM', CUT=30, RES=80, DEC=70)),
        ('MI11 LONG', dict(CHRD='MI11', CUT=48, ENV=80, DEC=100))],
 'SW': [('OCT PAD', dict(INTV='OCT', SPRD=60, ATK=100, REL=115)), ('FIFTHS', dict(INTV='5TH', WAVE='PULS', CUT=80)),
        ('FOLD CLOUD', dict(WAVE='FOLD', SPRD=80, MOVE=90, CUT=60)), ('XOR GRIT', dict(WAVE='XOR', CUT=90, SPRD=30, ATK=20, REL=60)),
        ('CLUSTER', dict(INTV='CLST', SPRD=100, MOVE=100)), ('TIGHT', dict(SPRD=15, ATK=10, REL=50, CUT=100)),
        ('SLOW RISE', dict(ATK=120, REL=120, CUT=55, MOVE=40))],
 'RS': [('SUB REESE', dict(PTCH=36, DTUN=40, CUT=30, RES=30, ENV=30, DEC=115)), ('WIDE', dict(DTUN=90, CUT=55, RES=50)),
        ('GROWL', dict(DTUN=70, CUT=45, RES=90, ENV=80, DEC=90)), ('SHORT', dict(DEC=40, ENV=90, CUT=50)), ('HOLD', dict(DEC=127, CUT=35)),
        ('MIN SNAP', dict(SCAL='MIN', DTUN=60, CUT=50, ENV=60)), ('BRIGHT', dict(CUT=90, RES=30, DTUN=55))],
 'NS': [('RISE 8', dict(MODE='RISE', LEN='8')), ('FALL 4', dict(MODE='FALL', LEN='4')), ('SWELL', dict(MODE='SWEL', LEN='8', RES=70)),
        ('HIT', dict(MODE='HIT', LEN='2', COLR=60)), ('LONG RISE 16', dict(LEN='16', RES=60, CURV=90)), ('STUTTER', dict(STUT=90, LEN='4')),
        ('RESO SWEEP', dict(RES=110, LEN='8', COLR=30))],
 'NL': [('RISE 8', dict(MODE='RISE', LEN='8')), ('FALL 4', dict(MODE='FALL', LEN='4')), ('SHORT RISE 2', dict(LEN='2')), ('LONG 16', dict(LEN='16')),
        ('HIGH', dict(FROM=80, TO=127)), ('LOW', dict(FROM=5, TO=60)), ('CURVED', dict(CURV=110))],
 'PU': [('THIN', dict(PW=100)), ('SYNC LEAD', dict(SYNC=90, DEC=80)), ('RING BELL', dict(RING=100, PTCH=84, DEC=80)), ('PWM PAD', dict(PWM=100, DEC=110)),
        ('PULSE BASS', dict(PTCH=36, PW=20, DEC=50)), ('BLIP', dict(PTCH=96, DEC=15)), ('MINOR SYNC', dict(SCAL='MIN', SYNC=60, DEC=50))],
 'PZ': [('FM PLUCK', dict(RATI='2', FM=70, DEC=40)), ('FOLD BASS', dict(PTCH=36, RATI='1', FOLD=90, LPF=70, DEC=60)),
        ('BELL', dict(PTCH=84, RATI='7', FM=60, DEC=90, LPF=110)), ('CLANG', dict(RATI='5.14', FM=100, FOLD=40, DEC=50)),
        ('SOFT', dict(FM=20, FOLD=0, LPF=60, DEC=80)), ('PIZZA KICK', dict(PTCH=16, RATI='.5', FM=90, EMOD=110, DEC=35)),
        ('HARSH', dict(RATI='7.23', FM=110, FOLD=110, LPF=127, DEC=45))],
 'BR': [('BREATH PAD', dict(BRTH=80)), ('SINE CHOIR', dict(WAVE='SINE', SPRD=60, BRTH=40)), ('OCT AIR', dict(INTV='OCT', BRTH=100, CUT=90)),
        ('FOLD', dict(WAVE='FOLD', BRTH=30)), ('FIFTH', dict(INTV='5TH', WAVE='PULS')), ('CLUSTER', dict(INTV='CLST', SPRD=100)),
        ('XOR', dict(WAVE='XOR', CUT=80, REL=60))],
 'WT': [('VOX', dict(BANK='VOX', POS=50)), ('METAL', dict(BANK='METL', POS=30, DEC=60)), ('ADDITIVE PAD', dict(BANK='ADDT', ATK=80, DEC=110, DRFT=40)),
        ('LFSR NOISE', dict(BANK='LFSR', POS=70, DEC=40)), ('CHIP LEAD', dict(BANK='CHIP', PTCH=64, DEC=60)), ('ODD SAW', dict(BANK='ODSA', CUT=90, DTUN=60)),
        ('VERBS', dict(BANK='VRBS', DRFT=80, DEC=100))],
 'EC': [('SLAP 1/16', dict(TIME='1/16', FB=30)), ('QUARTER', dict(TIME='1/4', FB=80, DAMP=60)), ('DOTTED 1/8', dict(TIME='1/8', FEEL='DOT', FB=70)),
        ('TRIPLET 1/8', dict(TIME='1/8', FEEL='TRI')), ('LOFI DUB', dict(LOFI=90, DRIV=60, DAMP=84, LOW=50, FB=90)), ('INFINITE', dict(FB=120, DAMP=42, LOW=40)),
        ('BRIGHT 1/8', dict(TIME='1/8', FB=55))],
 'RV': [('SMALL', dict(SIZE='XS', DEC=40)), ('HALL', dict(SIZE='XL', DEC=110)), ('DARK', dict(TONE=20, SIZE='L')), ('THIN DUB', dict(TONE=110, DEC=100)),
        ('DIRTY', dict(DIRT=110, DEC=90)), ('LONG', dict(SIZE='L', DEC=127)), ('TIGHT S', dict(SIZE='S', DEC=60, DIRT=10))],
 'SC': [('HARD PUMP', dict(DPTH=127, CURV=127, REL=110)), ('SOFT', dict(DPTH=60, CURV=0)), ('LONG', dict(HOLD=60, REL=120)), ('SHORT', dict(HOLD=0, REL=60)),
        ('HALF', dict(DPTH=80, REL=90, CURV=64)), ('GATE', dict(DPTH=127, HOLD=100, REL=20, CURV=127)), ('SLOW BREATH', dict(DPTH=110, HOLD=30, REL=127, CURV=20))],
 'FG': [('BP WAH', dict(MODE='BP', RES=90, ENV=110)), ('HP OPEN', dict(MODE='HP', CUT=30, ENV=100)), ('ACID', dict(RES=110, ENV=120, DEC=35, DRIV=60)),
        ('CLOSE', dict(ENV=30, CUT=80)), ('SLOW', dict(ATK=100, DEC=100)), ('DRIVEN', dict(DRIV=110, CUT=50)), ('OPEN LP', dict(CUT=110, ENV=64, RES=20))],
 'CR': [('8 BIT', dict(BITS=90, RATE=20)), ('LOW RATE', dict(RATE=100, BITS=40)), ('FOLD', dict(DRIV=110)), ('HALF MIX', dict(MIX=64)),
        ('ENV CRUSH', dict(ENV=110, DEC=40)), ('DARK', dict(TONE=50, BITS=80, RATE=60)), ('CLEAN UP', dict(ENV=20, DEC=60, BITS=100))],
 'CL': [('8 BIT', dict(BITS=90, RATE=20)), ('LOW RATE', dict(RATE=100, BITS=40)), ('HOT', dict(DRIV=110)), ('HALF MIX', dict(MIX=64)),
        ('ENV CRUSH', dict(ENV=110, DEC=40)), ('DARK', dict(TONE=50, BITS=80, RATE=60)), ('CLEAN UP', dict(ENV=20, DEC=60, BITS=100))],
 'RN': [('MINOR', dict(CHRD='MIN')), ('MAJOR', dict(CHRD='MAJ', DEC=100)), ('UNISON DRONE', dict(CHRD='UNIS', DEC=120)), ('OCTAVE', dict(CHRD='OCT', DAMP=60)),
        ('DETUNED', dict(DTUN=100)), ('SHORT', dict(DEC=40, DAMP=80, MIX=90)), ('FOURTH', dict(CHRD='4TH', DEC=95, IN=80))],
}

# ---- the kits: 16 tracks (machine, sound index), a groove (16 steps per track: X accent, x trig) and sends
TAGS = [m[0] for m in gen_machines.MACHINES]
FX4 = [('EC', 0), ('RV', 0), ('SC', 0), ('FG', 0)]   # the effects' sounds a kit picks (the others: INIT)
GROOVES = {
 'FLOOR': {0: 'X...X...X...X...', 1: 'x...x...x...x...', 2: '..x...x...x...x.', 3: '....X.......X...', 4: 'x..x..x.x..x..x.', 6: '..X.....x..X....'},
 'BROKEN': {0: 'X..x..X...x.X...', 1: 'x...x...x...x...', 2: 'x.x.x.x.x.x.x.x.', 3: '....X..x....X...', 5: 'x.......x.......', 7: '..x..x....x..x..'},
 'DUB': {0: 'X.....x...X.....', 1: 'x...x...x...x...', 2: '....x.......x...', 4: 'x.....x..x......', 6: '......X.......X.', 9: '..x.......x.....'},
 'DRIVE': {0: 'X...X...X...X...', 1: 'x...x...x...x...', 2: 'x.xxx.xxx.xxx.xx', 3: '....X.......X..x', 4: 'xxxxxxxxxxxxxxxx', 8: 'x..x..x..x..x..x'},
 'SPARSE': {0: 'X.......x.......', 1: 'x...x...x...x...', 5: 'x...............', 10: '....x.....x.....', 11: 'x...............'},
 'HALF': {0: 'X.........x.....', 1: 'x...x...x...x...', 2: '..x...x...x...x.', 3: '........X.......', 4: 'x..x....x.x.....', 6: '....x.......x...'},
}
BASE = [('BL', 1), ('SI', 0), ('NL', 5), ('PZ', 4), ('AT', 1), ('RS', 1), ('ST', 1), ('PU', 0), ('ER', 0), ('SW', 0), ('BR', 0), ('WT', 0),
        ('NS', 0), ('NL', 0), ('BL', 3), ('PU', 2)]   # tracks 13-16: ready, without steps
def kit(name, groove, swaps=None, fx=None, sends=None):
    tr = list(BASE)
    for i, v in (swaps or {}).items(): tr[i] = v
    return name, groove, tr, dict(fx or FX4), sends or {6: {'EC': 50, 'RV': 30}, 4: {'RV': 15}, 9: {'RV': 45}, 10: {'RV': 45}}
KITS = [
 kit('MAKINA', 'FLOOR'),
 kit('DUB ROOM', 'DUB', {4: ('AT', 2), 6: ('ST', 7), 5: ('RS', 5)}, [('EC', 5), ('RV', 4), ('SC', 0), ('FG', 0)], {6: {'EC': 70, 'RV': 40}, 9: {'RV': 50, 'EC': 20}, 4: {'RV': 10}}),
 kit('ACID FLOOR', 'DRIVE', {4: ('AT', 1), 8: ('ER', 4), 3: ('PZ', 1)}, None, {4: {'EC': 35}, 8: {'EC': 30, 'RV': 20}}),
 kit('BROKEN', 'BROKEN', {7: ('PU', 6), 5: ('RS', 3), 2: ('NL', 3)}),
 kit('RUMBLE', 'FLOOR', {1: ('SI', 5), 5: ('RS', 1), 6: ('ST', 6)}, [('EC', 2), ('RV', 2), ('SC', 1), ('CR', 0)]),
 kit('WAREHOUSE', 'DRIVE', {1: ('SI', 5), 3: ('PZ', 7), 8: ('ER', 2)}, [('EC', 1), ('RV', 5), ('SC', 0), ('CL', 1)]),
 kit('SPARSE', 'SPARSE', {10: ('BR', 1), 11: ('WT', 3), 5: ('RS', 5)}, [('EC', 6), ('RV', 6), ('SC', 0), ('RN', 0)], {10: {'RV': 60}, 11: {'RV': 50, 'EC': 30}, 5: {'RV': 20}, 0: {'RN': 40}}),
 kit('HALF STEP', 'HALF', {4: ('AT', 7), 6: ('ST', 3), 3: ('PZ', 6)}),
 kit('BLEEPS', 'BROKEN', {4: ('BL', 3), 7: ('BL', 7), 8: ('BL', 2), 5: ('PU', 3)}, None, {7: {'EC': 55, 'RV': 25}, 8: {'EC': 40}, 4: {'RV': 20}}),
 kit('SWARMS', 'SPARSE', {5: ('SW', 2), 10: ('SW', 5), 11: ('BR', 3)}, [('EC', 0), ('RV', 2), ('SC', 7), ('FG', 5)], {5: {'RV': 50}, 10: {'RV': 60}, 11: {'RV': 60}}),
 kit('WAVETABLES', 'FLOOR', {4: ('WT', 5), 7: ('WT', 2), 8: ('WT', 6), 9: ('WT', 7)}, None, {7: {'EC': 40}, 8: {'RV': 35}, 9: {'RV': 55}}),
 kit('PIZZERIA', 'DRIVE', {0: ('PZ', 6), 4: ('PZ', 2), 7: ('PZ', 1), 8: ('PZ', 3)}, None, {7: {'EC': 45}, 8: {'RV': 40}}),
 kit('STABS', 'DUB', {6: ('ST', 2), 7: ('ST', 4), 8: ('ST', 5)}, [('EC', 3), ('RV', 3), ('SC', 0), ('FG', 1)], {6: {'EC': 60, 'RV': 30}, 7: {'EC': 40}, 8: {'RV': 60}}),
 kit('NOISE FLOOR', 'FLOOR', {2: ('NL', 2), 3: ('NS', 4), 7: ('NS', 6), 11: ('NS', 3)}, None, {3: {'RV': 30}, 7: {'EC': 40}, 11: {'RV': 50}}),
 kit('CRUSHED', 'BROKEN', None, [('EC', 0), ('RV', 0), ('CR', 3), ('CL', 2)], {4: {'CR': 60}, 6: {'EC': 50, 'CL': 40}, 2: {'CR': 30}}),
 kit('RESONANT', 'HALF', None, [('EC', 0), ('RV', 0), ('RN', 2), ('FG', 3)], {0: {'RN': 50}, 2: {'RN': 30}, 6: {'EC': 50, 'RV': 30}, 4: {'FG': 60}}),
]


def main(repo, out):
    defs = {}
    for tag, stem in gen_machines.MACHINES:
        defs[tag] = json.load(open(os.path.join(repo, stem + '.json')))['params']

    def knobs(tag, d):
        v = [p.get('default', 0) for p in defs[tag]] + [0] * (8 - len(defs[tag]))
        names = [p['name'] for p in defs[tag]]
        for k, val in d.items():
            p = defs[tag][names.index(k)]
            if isinstance(val, str):
                vt = [t for t in p['value_text'] if t['text'] == val]
                if not vt: raise SystemExit('%s %s: no value named %s' % (tag, k, val))
                val = (vt[0].get('min', vt[0].get('value')) + vt[0].get('max', vt[0].get('value'))) // 2
            v[names.index(k)] = max(p.get('min', 0), min(p.get('max', 127), int(val)))
        return v

    L = ['/* GENERATED by tools/gen_factory.py: do not edit. MAKINA\'s factory sounds and kits. */', '#define FACTORY_KITS %d' % len(KITS),
         'static const struct { const char *name; unsigned char v[8]; } FACTORY_SOUNDS[MK_COUNT][NUM_SOUNDS] = {']
    for tag in TAGS:
        rows = [('INIT', {})] + S[tag]
        assert len(rows) == 8, tag
        L.append('  { /* %s */ ' % tag + ', '.join('{"%s", {%s}}' % (n, ', '.join(map(str, knobs(tag, d)))) for n, d in rows) + ' },')
    L.append('};')
    L.append('static const struct { const char *name; signed char type[16]; unsigned char snd[16]; const char *steps[16]; unsigned char send[16][7]; unsigned char fxsnd[7]; } FACTORY_KIT[FACTORY_KITS] = {')
    for name, groove, tr, fx, sends in KITS:
        g = GROOVES[groove]
        sd = [[0] * 7 for _ in range(16)]
        for t, m in sends.items():
            for tag, val in m.items(): sd[t][TAGS.index(tag) - 13] = val
        assert len(tr) == 16 and all(TAGS.index(t[0]) < 13 for t in tr), name
        L.append('  {"%s", {%s}, {%s},\n   {%s},\n   {%s}, {%s}},' % (name, ', '.join(str(TAGS.index(t[0])) for t in tr), ', '.join(str(t[1]) for t in tr),
                 ', '.join('"%s"' % g.get(i, '') for i in range(16)), ', '.join('{' + ','.join(map(str, r)) + '}' for r in sd),
                 ', '.join(str(fx.get(tag, 0)) for tag in TAGS[13:])))
    L.append('};')
    open(os.path.join(out, 'factory_gen.h'), 'w').write('\n'.join(L) + '\n')
    print('factory: %d sounds, %d kits' % (sum(len(v) + 1 for v in S.values()), len(KITS)))


if __name__ == '__main__':
    main(sys.argv[1], os.path.join(HERE, '..', 'src'))
