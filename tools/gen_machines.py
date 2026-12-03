"""MAKINA: write src/machines/machines_gen.c (the 20 machines as C) and machines_tab.h from the Machinedrum USR repository.
    python3 tools/gen_machines.py <path to Machinedrum-USR-byDrelva>"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import m2c
# order = the machine selector's order: the 13 synths, then the 7 effects (SMP-PL and SMP-G2 are left out)
MACHINES = [('SI', 'usr/Synths/SYN-SI_Drelva_Sismo_Rumble/syn_rb'), ('AT', 'usr/Synths/SYN-AT_Drelva_MiniAtlantis/syn_ma'),
            ('BL', 'usr/Synths/SYN-BL_Drelva_Bleep_FM/syn_fm'), ('ER', 'usr/Synths/SYN-ER_Drelva_Errant_Voice/syn_er'),
            ('ST', 'usr/Synths/SYN-ST_DUB_Stab/drv_ch'), ('SW', 'usr/Synths/SYN-SW_Drelva_Swarm/drv_sw'),
            ('RS', 'usr/Synths/SYN-RS_Reese/drv_rs'), ('NS', 'usr/Synths/SYN-NS_Noise_Riser/drv_ns'),
            ('NL', 'usr/Synths/SYN-NL_Noise_Lite/drv_nl'), ('PU', 'usr/Synths/SYN-PU_Pulso/drv_pu'),
            ('PZ', 'usr/Synths/SYN-PZ_Drelva_Pizza/drv_pz'), ('BR', 'usr/Synths/SYN-BR_Drelva_Breath/drv_br'),
            ('WT', 'usr/Synths/SYN-WT_Wavetable/drv_wt'),
            ('EC', 'usr/EFXs/EFX-EC_Dirty_Echo/drv_ec'), ('RV', 'usr/EFXs/EFX-RV_Dirty_Reverb/efx_rv'),
            ('SC', 'usr/EFXs/EFX-SC_Sidechain/efx_sc'), ('FG', 'usr/EFXs/EFX-FG_Groove_Filter/efx_fg'),
            ('CR', 'usr/EFXs/EFX-CR_Crusher/efx_cr'), ('CL', 'usr/EFXs/EFX-CL_Crusher_Lite/efx_cl'),
            ('RN', 'usr/EFXs/EFX-RN_Ressonator/efx_rn')]
TR = {'unipolar_q23': 0, 'bipolar_q23': 1, 'index': 2, 'raw14': 3, 'unipolar_square_q23': 4, 'pitch': 5, 'decay': 6}

def main(repo, out):
    c = ['/* MAKINA machines: C translated by tools/gen_machines.py from Rafael Cruz\'s Machinedrum USR machines', '   (github.com/Zzzzzpt/Machinedrum-USR-byDrelva, GPL-3.0). Do not edit. */', '#include "dsp.h"', '#include "machines.h"', '']
    tab = []
    for tag, stem in MACHINES:
        d, w, L = m2c.load(os.path.join(repo, stem + '.asm56k'), os.path.join(repo, stem + '.json'), os.path.join(repo, 'tools'))
        c.append(m2c.translate(w, L, tag))
        ps = []
        for p in d['params']:
            vt = ', '.join('{%d, %d, "%s"}' % (v.get('min', v.get('value')), v.get('max', v.get('value')), v['text']) for v in p.get('value_text', []))
            ps.append('    {"%s", %d, %d, %d, %d, %d, {%s}}' % (p['name'], p.get('default', 0), TR[p['transform']], len(p.get('value_text', [])), p.get('min', 0), p.get('max', 127), vt))
        tab.append('  {"%s", "%s", %d, %d, mk_%s, {\n%s}}' % (tag, d['display_name'], 1 if d['category'] == 'EFX' else 0, len(d['params']), tag, ',\n'.join(ps)))
        print(tag, d['display_name'], len(w), 'words')
    c.append('const MKDef mk_defs[MK_COUNT] = {\n' + ',\n'.join(tab) + '\n};\n')
    open(os.path.join(out, 'machines_gen.c'), 'w').write('\n'.join(c))
    info = []
    for tag, stem in MACHINES:
        d = json.load(open(os.path.join(repo, stem + '.json')))
        info.append({'tag': tag, 'name': d['display_name'], 'efx': d['category'] == 'EFX', 'version': d.get('machine_version'), 'params': [p['name'] for p in d['params']]})
    json.dump(info, open(os.path.join(out, 'machines.json'), 'w'), indent=1)

if __name__ == '__main__':
    main(sys.argv[1], os.path.join(HERE, '..', 'src', 'machines'))
