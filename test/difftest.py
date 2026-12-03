"""Every translated machine against Rafael Cruz's simulator, sample for sample.  python3 test/difftest.py <usr repo> [TAG ...]"""
import sys, os, struct, random, math, subprocess, json
REPO = sys.argv[1]; sys.path.insert(0, os.path.join(REPO, 'tools')); sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'tools'))
import dsp56k, usr_sim, gen_machines
M24 = 0xFFFFFF
PT = [int(round(2048 * 2 ** (v / 16))) for v in range(128)]
DT = [min(0x7fffff, int(round(math.exp(-1 / (0.010 * 200 ** (v / 126) * 44100)) * 8388608))) for v in range(127)] + [0x7fffff]
def word(tr, v):
    return {'unipolar_q23': v << 16, 'bipolar_q23': ((v - 64) << 17) & M24, 'index': v, 'raw14': v << 7, 'unipolar_square_q23': v * v << 9,
            'pitch': PT[v], 'decay': DT[v]}[tr]
BLOCKS = int(os.environ.get('BLOCKS', 1200)); bad = 0
for idx, (tag, stem) in enumerate(gen_machines.MACHINES):
    if len(sys.argv) > 2 and tag not in sys.argv[2:]: continue
    asm, js = os.path.join(REPO, stem + '.asm56k'), os.path.join(REPO, stem + '.json')
    d, w, L, rel, imp = usr_sim.load(asm, js); efx = d['category'] == 'EFX'; neigh = d.get('neighbour')
    for seed in range(int(os.environ.get('SEEDS', 2))):
        rnd = random.Random(1000 * idx + seed); track = rnd.randrange(16)
        P = d['params']; knobs = [p.get('default', 0) for p in P]
        ww = list(w)
        for i in rel: ww[i] = (ww[i] + usr_sim.BASE) & M24
        for i, s in imp: ww[i] = (ww[i] + usr_sim.SYM[s]) & M24
        c = dsp56k.DSP()
        for i, x in enumerate(ww): c.p[usr_sim.BASE + i] = x
        for i in range(32768): c.x[usr_sim.TABLE + i] = int(round(math.sin(2 * math.pi * i / 32768) * 0x7FFFFF)) & M24
        c.y[0x7F0] = 0x700; c.y[0x701] = 0x720; c.y[0x702] = 0x740; c.y[0x703] = 0x760
        def call(name):
            c.r[6] = usr_sim.R6; c.r[7] = usr_sim.R7; c.r[1] = track; c.m = [M24] * 8; c.m[7] = 0x1F; c.run(usr_sim.BASE + L[name])
        for k, p in enumerate(P): c.y[usr_sim.R6 + 1 + k] = word(p['transform'], knobs[k])
        call('INIT')
        sc = struct.pack('<4I', idx, track, BLOCKS, 1 if (efx or neigh) else 0); ref = []; ph = [rnd.random() * 6 for _ in range(4)]; fr = [rnd.choice((55, 110, 440, 1500, 6000)) for _ in range(4)]
        for b in range(BLOCKS):
            if b and rnd.random() < 0.03:
                k = rnd.randrange(len(P)); p = P[k]; knobs[k] = rnd.randint(p.get('min', 0), p.get('max', 127))
            if seed == 1 and b % 150 == 149:
                knobs = [rnd.randint(p.get('min', 0), p.get('max', 127)) for p in P]
            trig = (1 if b % 300 == 0 else 0) if seed == 2 else (1 if (b == 0 or rnd.random() < 0.04) else 0)
            words = [word(p['transform'], knobs[k]) for k, p in enumerate(P)] + [0] * (8 - len(P))
            ins = []
            for k in range(4):
                amp = 0.6 if (b // 100 + k) % 3 else 0.0
                ins.append([int(max(-1, min(0.999, amp * math.sin(ph[k] + 2 * math.pi * fr[k] * (32 * b + i) / 44100) + 0.1 * amp * (rnd.random() - 0.5))) * 0x7FFFFF) & M24 for i in range(32)])
            sc += struct.pack('<I8I', trig, *words) + b''.join(struct.pack('<32I', *x) for x in ins)
            for k in range(8): c.y[usr_sim.R6 + 1 + k] = words[k]
            if efx or neigh:
                for i in range(32):
                    c.y[0x720 + i] = ins[0][i]; c.y[0x740 + i] = ins[1][i]; c.y[0x760 + i] = ins[2][i]; c.y[usr_sim.R7 + i] = ins[3][i]
            if trig: call('TRIG')
            call('RENDER')
            ref += [c.y.get(usr_sim.R7 + i, 0) for i in range(32)]
        open('/tmp/sc.bin', 'wb').write(sc)
        subprocess.check_call(['/tmp/mk_test', '/tmp/sc.bin', '/tmp/out.bin'])
        got = list(struct.unpack('<%dI' % (32 * BLOCKS), open('/tmp/out.bin', 'rb').read()))
        diff = [i for i in range(len(ref)) if ref[i] != got[i]]
        nz = sum(1 for v in ref if v)
        print('%s seed %d: %s  (%d of %d samples not silent)' % (tag, seed, 'SAME' if not diff else 'DIFFERENT from sample %d (block %d), %d differ' % (diff[0], diff[0] // 32, len(diff)), nz, len(ref)), flush=True)
        bad += bool(diff)
print('FAIL' if bad else 'ALL THE SAME')
sys.exit(1 if bad else 0)
