"""Self-contained audit, no author or upstream files needed. Run from ZIP root."""
import pandas as pd,numpy as np,hashlib,sys,os,math
from pathlib import Path
from aggregate import MAIN,R,P,BASIC,all_edges
from moments import test
def read(file):return pd.read_csv(R/(file+'.csv'))
for lock in P.glob('*.lock'):
 for line in lock.read_text().splitlines():
  h,f=line.split('  ',1);assert hashlib.sha256(Path(f).read_bytes()).hexdigest()==h,f
if list(P.glob('*.lock')):print('PASS legacy locks')
a=read('cells');b=read('baseline')
for row in b.itertuples():
 v=a[(a['pop']==row.pop)&(a.policy==row.policy)]
 assert v.hit.sum()==row.correct and v.graded.sum()==row.N and not v.duplicated(['anchor','attribute']).any()
c=read('notebook_cells');d=read('notebook_baseline')
for row in d.itertuples():
 if row.pop not in ('products','companies'):continue
 v=c[(c['pop']==row.pop)&(c.policy==row.policy)]
 assert (v.hit==1).sum()==row.correct and (v.hit>=0).sum()==row.N
assert len(read('parity'))==30 and len(read('edge_parity'))==48 and len(read('alias_checks'))+len(read('ids_checks'))==16
assert read('P1_native').difference.abs().max()<1e-12
print('PASS baseline cells, receipt comparisons and differential row counts')
cases=pd.read_csv(P/'cases.csv')
assert not cases.duplicated(['pop','arm','stream','k','id']).any()
for row in cases.itertuples():
 ids=list(map(int,row.cycle.split()));assert len(set(ids))==len(ids)==row.k
for r in pd.read_csv(P/'screen.csv').itertuples():
 x=np.fromfile(P/r.file,np.uint8).reshape(20000,r.k)
 assert (np.diff(np.sort(x,axis=1),axis=1)>0).all()
target=pd.read_csv(R/'cases_scored.csv.gz')
assert len(target)==139320
assert (target.net==target.L-target.G).all() and (target.after==target.before-target.net).all()
assert (target.DCI>=target.C).all() and (target.C==target.L+target.G+target.K+target.W).all()
assert (target.DCI==target.filter(regex='^a[0-9]+$').sum(axis=1)).all()
assert (target.Sun<=target.anchored).all() and (target.anchored<=target.DCI).all()
assert (target.C==0).equals(target.net_C.isna()) and np.allclose(target.damage,target.net/target.N)
assert not target.duplicated(['panel','pop','arm','source','policy','stream','k','id']).any()
print('PASS',len(target),'scored rows, ratios and identities')
# independent direct checks on every sampled order using packed integer codes and all binary extrema
counts=0;ext=read('extremes');checks=0
for (panel,p,arm,pol,src),e in all_edges():
 n=int(e.n.iloc[0]);assert len(e)==n*(n-1) and (e.i!=e.j).all() and not e.duplicated(['i','j']).any()
 counts+=len(e)
 vals=np.zeros((n,n,len(BASIC)),int);vals[e.i,e.j]=e[BASIC].values
 g=target[(target['pop']==p)&(target.panel==panel)&(target.policy==pol)&(target.source==src)&(target.arm==arm)]
 for (k,st),v in g.groupby(['k','stream']):
  o=cases[(cases['pop']==p)&(cases.arm==arm)&(cases.k==k)&(cases.stream==st)]
  assert list(o.id)==list(v.id)
  x=np.array([list(map(int,c.split())) for c in o.cycle])
  assert np.array_equal(sum(vals[x[:,j-1],x[:,j]] for j in range(k)),v[BASIC].values)
  checks+=len(x)
 for row in ext[(ext.panel==panel)&(ext['pop']==p)&(ext.source==src)&(ext.policy==pol)&(ext.arm==arm)].itertuples():
  x=np.fromfile(P/f'{p}_{row.k}.bin',np.uint8).reshape(20000,row.k)
  q=sum(vals[x[:,j-1],x[:,j],0] for j in range(row.k));assert q[row.id]==row.DCI and (q.argmax() if row.side=='hi' else q.argmin())==row.id
assert checks==len(target)
print('PASS',counts,'directed edge rows and all scored additive sums, every selected extreme')
w=read('witness_full')
for p in ('products','companies'):
 h=w[(w['pop']==p)&w.example.isin(['min','max'])]
 assert len(h)==2 and h.net.min()<0<h.net.max() and len({frozenset(s.split()) for s in h.cycle})==1
 for t in ['dci','anchored_changed_records','sun_multiset_added_records','changed_graded_cells','AL_F1','AP_F1','B3_F1','CEAF_e_F1']:assert h[t].nunique()==1
print('PASS sign-reversing matched witnesses')
for r in read('census').itertuples():assert abs(r.wiring_component+r.participant_component-r.total_difference)<1e-10
assert len(read('support').query('times>0'))==12
a=read('exact');assert np.allclose(a.Y_within+a.Y_between,a.Y_var)
test()
p=pd.read_csv(R/'predictions.csv.gz');scores=read('prediction')
for (s,split,pop),g in p.groupby(['panel','split','pop']):
 v=scores[(scores.panel==s)&(scores.split==split)&(scores['pop']==pop)&(scores.k==0)]
 for r in v.itertuples():
  diff=g.net-g[r.model];assert np.isclose(diff.abs().mean(),r.MAE) and np.isclose(np.sqrt((diff**2).mean()),r.RMSE) and np.isclose(1-(diff**2).sum()/((g.net-g.net.mean())**2).sum(),r.R2)
print('PASS held-out error metrics and exact moment checks')
