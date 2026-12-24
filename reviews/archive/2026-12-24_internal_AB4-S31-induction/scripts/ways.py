# SPDX-FileCopyrightText: 2026 Ildar Idrisov <idrisov.sci@gmail.com>
# SPDX-License-Identifier: LicenseRef-lfphys-Research-1.0
"""R-W31: the Lab ways' numbers from the built atlases, as the README quotes them. Run with visualizations/site on PYTHONPATH:
ways.py --rec DIR (the folder that holds s31_induction/)."""
import argparse, gzip, json, math
from pathlib import Path
from lfviz import headless
ap=argparse.ArgumentParser(description=__doc__); ap.add_argument('--rec',required=True)
root=Path(ap.parse_args().rec)/'s31_induction'; idx=json.loads((root/'index.json').read_text())
def pts(aid):
    at={x['id']:x for x in idx['atlases']}[aid]; mf=root/at['file']; man=json.loads(mf.read_text()); pool=headless.read_pool_file((mf.parent/man['pool']['file']).read_bytes()) if man.get('pool') else None
    cs=[c['values'] for c in man['controls']]
    for k,p in enumerate(man['points']):
        v=[]; q=k
        for c in reversed(cs): v.insert(0,c[q%len(c)]); q//=len(c)
        if not p or not p[0]: yield v,None; continue
        yield v,[m for m,_ in headless.read_stream(gzip.decompress((mf.parent/p[0]).read_bytes()),pool=pool) if m.get('type')=='frame'][-1]['meas']
for aid,keys in (('lab.direction',('N','v_set','Dmax','Dmin','Pmax','Pmin','Vmax','Vmin')),('lab.rate',('Vmax','Vmin','Spos','Sneg','Dmax')),('lab.drop',('h_rel','Vmax','Vmin','Spos','Sneg')),('rings',('a_stop','alpha','amax','omega','i','t_s')),('generator',('D','D_err','tq_mean','P'))):
    print(aid)
    for v,m in pts(aid): print('  ',v,{k:m.get(k) for k in keys} if m else 'refused', '' if aid!='lab.drop' else ' ratio %.4f area %.4f'%(-m['Vmin']/m['Vmax'],-m['Sneg']/m['Spos']))
