"""From the source replay's components.csv.gz to held-out predictions. Use Python without -O."""
from pathlib import Path
import sys
import pandas as pd
import numpy as np
record=['Sun','anchored']
avail=record+['SunDel','lost','gained']
spec=dict(mean=[],rate=None,Sun=['Sun'],aligned=['anchored'],record=record,D=['D'],joint=record+['D'],availability=avail,availability_D=avail+['D'])
keys=['domain','system','context','emit']
def fit(a,b,c):
 y=a.net.values.astype(float)
 if c is None:
  assert a.D.sum()>0
  return b.D.values*(y.sum()/a.D.sum())
 if not c:return np.full(len(b),y.mean())
 x=a[c].to_numpy(float);v=b[c].to_numpy(float)
 sd=x.std(axis=0);sd[sd<1e-12]=1
 u=x.mean(axis=0)
 coef=np.linalg.lstsq((x-u)/sd,y-y.mean(),rcond=1e-10)[0]
 return y.mean()+((v-u)/sd)@coef
def compare(path,dest):
 raw=pd.read_csv(path)
 assert (raw.net==raw.L-raw.G).all() and (raw.net==raw.before-raw.after).all()
 assert (raw.C==raw.L+raw.G+raw.K+raw.W).all() and (raw.D>=raw.C).all()
 raw=raw[(raw.panel=='main')&(raw.alignment=='first')&raw['pop'].isin(['products','papers','companies','music'])&raw.contrast.isin(['RP','RF'])]
 assert raw.groupby(['pop','block']).fold.nunique().max()==1
 models=[];sens=[];rates=[];folds=[]
 for key,t in raw.groupby(['pop','method','contrast','emit']):
  g=t[(t.changed==1)|((t.contrast=='RF')&(t.outside>0))].copy()
  assert g.component.is_unique and set(g.fold)<=set(range(5))
  d,c,l,r=g[['D','C','L','G']].sum()
  rates.append([*key,len(g),d,c,l,r,sum(g.D==0),sum(g.C==0),(l-r)/d if d else np.nan,(l-r)/c if c else np.nan])
  errors=[]
  for j,test in g.groupby('fold'):
   train=g[g.fold!=j]
   assert set(test.block).isdisjoint(train.block)
   if len(train)<5 or train.block.nunique()<2:continue
   err=test[['fold','block']].copy()
   for m,cols in spec.items():
    err[m]=fit(train,test,cols)-test.net.values
    folds.append([*key,m,j,len(test),err[m].abs().mean()])
   errors.append(err)
  if not errors:
   print('No fit',key,len(g));continue
  z=pd.concat(errors);assert len(z)==len(g)
  for m in spec:models.append([*key,m,len(z),z[m].abs().mean(),z[m].mean()])
  for a,b in [('Sun','D'),('record','joint'),('availability','availability_D')]:
   u=z[a].abs()-z[b].abs()
   f=u.groupby(z.fold).mean()
   v=u.groupby(z.block);w=(u.sum()-v.sum())/(len(u)-v.size())
   sens.append([*key,a,b,len(u),g.block.nunique(),u.mean(),f.min(),f.max(),w.min(),w.max()])
 dest=Path(dest);dest.mkdir(parents=True,exist_ok=True)
 for name,rows,head in [('models',models,'model n MAE bias'),('folds',folds,'model fold n MAE'),('rates',rates,'cases D C L G D0 C0 net_D net_C'),('sensitivity',sens,'base plus n blocks improvement fold_min fold_max drop_min drop_max')]:
  a=pd.DataFrame(rows,columns=keys+head.split())
  a.to_csv(dest/(name+'.csv'),index=False)
 print(len(raw),'eligible ledger rows,',len(models),'models')
 q=a[(a.context=='RP')&(a.emit==0)]
 print(q.groupby('base').improvement.agg(['size',lambda x:sum(x>1e-10),'min','max']).to_string())
if __name__=='__main__':compare(*sys.argv[1:])
