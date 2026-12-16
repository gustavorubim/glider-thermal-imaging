import numpy as np,csv,json
from pathlib import Path
def read(tab):
    with open('results/'+tab+'.csv') as f:return list(csv.DictReader(f))
def lookup(table,**kwargs):
    return next(r for r in read(table) if all(r[k]==v for k,v in kwargs.items()))
assert len(read('flow'))==8*35
assert max(float(r['max_CFL']) for r in read('flow'))<.9
for name,n in [('thermal',37),('sweep',78)]:
    rows=read(name);assert len(rows)==n
    for r in rows:
        assert .025<float(r['false_alarm'])<.075
        assert 0<=float(r['detected_and_within75'])<=float(r['detection'])<=1
        assert abs(float(r['detected_and_within75'])-np.mean([float(r[k]) for k in ['flow5','flow6','flow7']]))<1.e-6
v=lookup('native',sensor='Lepton');m=lookup('native',sensor='MLX')
print('Ideal d-prime ratio',float(v['burst_dprime'])/float(m['burst_dprime']))
assert 20<float(v['burst_dprime'])/float(m['burst_dprime'])<35
def sc(mode):
    return float(lookup('thermal',sensor='Lepton',down='45',extinction_km='0.13',mode=mode,visible='none')['detected_and_within75'])
assert sc('known')>.80 and sc('known')>sc('fixed')>sc('5mK')
assert len(read('motion'))==60 and len(read('path'))==6 and len(read('center'))==6
assert float(lookup('controls',mode='dual',scale='30')['detected'])>.90
assert len(json.load(open('rig/checks.json')))==4
for f in ['BenchFixture.png','LeptonStudy.png']:assert (Path('results')/f).stat().st_size>10000
print('All study checks passed')
