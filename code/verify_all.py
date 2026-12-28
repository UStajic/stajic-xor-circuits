#!/usr/bin/env python3
"""Verify all publication-claimed benchmark assertions (37 checks:
24 gate-count circuits, 11 Table 1 area values, 2 headline 32x32
area claims), then traverse the full supplied corpus: every .sel
selection under circuits/ (101 files, one deterministic reconstruction
each) and every explicit gate-level export (24 files, deterministic
symbolic check). No dependencies.
Run from the package root:  python3 code/verify_all.py
Exits non-zero if any circuit fails or disagrees with the claimed table."""
import json
import subprocess
import sys

CLAIMS = {  # circuit -> (matrix, gates, depth)
    'JOLTIK': ('JOLTIK', 46, 3), 'SmallAES': ('SmallAES', 45, 3),
    'SKOP15_16_Hadamard': ('SKOP15_16_Hadamard', 46, 3),
    'SKOP15_16_Involutory': ('SKOP15_16_Involutory', 46, 3),
    'LiWang16_16_Involutory': ('LiWang16_16_Involutory', 46, 3),
    'LiuSim16_16_Circulant': ('LiuSim16_16_Circulant', 43, 3),
    'LiWang16_16_Circulant': ('LiWang16_16_Circulant', 43, 3),
    'SarSye16_16_Toeplitz': ('SarSye16_16_Toeplitz', 42, 3),
    'SarSye16_16_Involutory': ('SarSye16_16_Involutory', 40, 3),
    'JeaPeySim_16': ('JeaPeySim_16', 43, 3),
    'JeaPeySim_16_Involutory': ('JeaPeySim_16_Involutory', 46, 3),
    'AES': ('AES', 97, 3), 'C_BeiKraLea16_32_Circulant': ('C_BeiKraLea16_32_Circulant', 104, 3),
    'FSE_LiWang16_32': ('FSE_LiWang16_32', 98, 3),
    'FSE_LiWang16_32_Involutory': ('FSE_LiWang16_32_Involutory', 87, 3),
    'FSE_LiWang16_32_Involutory_area': ('FSE_LiWang16_32_Involutory', 89, 3),
    'ToSC_SarSye16_32_Toeplitz': ('ToSC_SarSye16_32_Toeplitz', 101, 3),
    'FSE_LiuSim16_32_Circulant': ('FSE_LiuSim16_32_Circulant', 107, 3),
    'FSE_LiuSim16_32_Circulant_SFX': ('FSE_LiuSim16_32_Circulant_SFX', 107, 3),
    'Hadamard32_92': ('FSE_SKOP15_32_Hadamard', 92, 3),
    'SKOPinv32_92': ('FSE_SKOP15_32_Involutory', 92, 3),
    'KLSW_80': ('KLSW', 80, 3), 'JPSTsub_86': ('ePrint_JeaPeySim_32_Subfield', 86, 3),
    '168_130_82': ('168_130', 82, 3),
}

def main():
    ok = True
    for circ, (mat, gates, depth) in sorted(CLAIMS.items()):
        p = subprocess.run(['python3', 'code/verify.py', f'matrices/{mat}.mat.txt',
                            f'circuits/{circ}.sel', '500'],
                           capture_output=True, text=True)
        try:
            v = json.loads(p.stdout)
        except Exception:
            print(f'FAIL {circ}: {p.stdout} {p.stderr}'); ok = False; continue
        good = v['gates'] == gates and v['depth'] <= depth
        ok &= good
        print(f"{'OK  ' if good else 'FAIL'} {circ:38s} gates={v['gates']} "
              f"merges={v['merges']} GE={v['ge']} depth={v['depth']}")
    # Assert every Table 1 merged-area value against its area witness.
    import json as _json
    area = _json.load(open('results/area16_summary.json'))
    for name, rec in sorted(area.items()):
        wit = (f'circuits/area/{name}.sel' if rec.get('witness') != 'gate-count'
               else f'circuits/{name}.sel')
        p = subprocess.run(['python3', 'code/verify.py', f'matrices/{name}.mat.txt',
                            wit, '2000'],
                           capture_output=True, text=True)
        try:
            v = _json.loads(p.stdout)
        except Exception:
            print(f'FAIL area {name}: {p.stdout} {p.stderr}'); ok = False; continue
        good = abs(v['ge'] - rec['ge']) < 0.005 and v['depth'] <= 3
        ok &= good
        print(f"{'OK  ' if good else 'FAIL'} area:{name:33s} GE={v['ge']} (claimed {rec['ge']})")
    # Assert headline 32x32 area claims.
    for circ, mat, claimed in [('KLSW_80', 'KLSW', 218.72),
                               ('FSE_LiWang16_32_Involutory_area',
                                'FSE_LiWang16_32_Involutory', 243.06)]:
        p = subprocess.run(['python3', 'code/verify.py', f'matrices/{mat}.mat.txt',
                            f'circuits/{circ}.sel', '2000'],
                           capture_output=True, text=True)
        v = _json.loads(p.stdout)
        good = abs(v['ge'] - claimed) < 0.005 and v['depth'] <= 3
        ok &= good
        print(f"{'OK  ' if good else 'FAIL'} area32:{circ:29s} GE={v['ge']} (claimed {claimed})")
    # Full-corpus traversal: every supplied selection + gate-level export.
    sys.path.insert(0, 'code')
    from verify import evaluate as _ev, evaluate_gate_level as _egl
    from pathlib import Path as _P
    _area_map = {'AES32': 'AES', 'LiuSimSFX32': 'FSE_LiuSim16_32_Circulant_SFX'}
    _sel = sorted(_P('circuits').rglob('*.sel'))
    _sel_ok = 0
    for _f in _sel:
        if _f.parent.name == 'unseen':
            _mat = f"matrices/unseen/{_f.stem.rsplit('-', 1)[0]}.mat.txt"
        elif _f.parent.name == 'area':
            _mat = f"matrices/{_area_map.get(_f.stem, _f.stem)}.mat.txt"
        else:
            _mat = f"matrices/{CLAIMS.get(_f.stem, (_f.stem,))[0]}.mat.txt"
        try:
            _v = _ev(_mat, str(_f), 1)
            _good = _v['depth'] <= 3
        except Exception as _e:
            print(f'FAIL corpus {_f}: {_e}'); _good = False
        _sel_ok += _good; ok &= _good
    print(f'corpus selections: {_sel_ok}/{len(_sel)} verified (depth<=3)')
    _gl = sorted(_P('circuits/gate_level').glob('*.circ.txt'))
    _gl_ok = 0
    for _f in _gl:
        _stem = _f.name[:-len('.circ.txt')]
        _mat, _gates, _depth = CLAIMS[_stem]
        try:
            _v = _egl(f'matrices/{_mat}.mat.txt', str(_f))
            _good = _v['gates'] == _gates and _v['depth'] <= _depth
        except Exception as _e:
            print(f'FAIL gate-level {_f}: {_e}'); _good = False
        _gl_ok += _good; ok &= _good
    print(f'gate-level exports: {_gl_ok}/{len(_gl)} verified')
    print('ALL CIRCUITS VERIFIED' if ok else 'VERIFICATION FAILED')
    sys.exit(0 if ok else 1)

if __name__ == '__main__':
    main()
