"""Standalone replay of the key same-intervention comparisons. Requires NumPy and pandas."""
from pathlib import Path
import pandas as pd,numpy as np
root=Path(__file__).resolve().parent
def load(k):return pd.read_csv(root/(k+'.csv.gz'))
def metrics(x):
 assert ((x.L+x.G<=x.C)&(x.C<=x.D)).all()
 return [len(x),x.D.sum(),x.C.sum(),x.L.sum(),x.G.sum(),(x.D==0).sum(),(x.C==0).sum(),*[(x.L.sum()-x.G.sum())/s if s else np.nan for s in (x.D.sum(),x.C.sum())]]
def predict(a,b,spec):
 X=a[spec].to_numpy(float);Z=b[spec].to_numpy(float);y=a.net.to_numpy()
 if not spec:return np.full(len(b),y.mean())
 mu=X.mean(0);sd=X.std(0);sd[sd<1e-12]=1
 return y.mean()+((Z-mu)/sd)@np.linalg.pinv((X-mu)/sd,rcond=1e-10)@(y-y.mean())
def scores(a,b,spec):
 if spec==['rate']:return b.D.to_numpy()*a.net.sum()/a.D.sum()
 return predict(a,b,spec)
base=dict(mean=[],rate=['rate'],Sun=['Sun'],aligned=['anchored'],record=['Sun','anchored'],D=['D'],joint=['Sun','anchored','D'])
av=['Sun','SunDel','anchored','lost','gained']
ys=[]
def fit(a,b,spec):
 for model,cols in spec.items():
  pred=scores(a,b,cols);err=pred-b.net.to_numpy()
  for row,x,e in zip(b.itertuples(),pred,err):
   ys.append([row[0],model,x,e,abs(e)])
def calculate():
 cyc=load('cycles').rename(columns={'DCI':'D'});cyc['net']=cyc.L-cyc.G
 native=load('matcher');native['net']=native.L-native.G
 assert (native.before-native.after==native.net).all()
 assert native.groupby(['pop','block']).fold.nunique().max()==1
 obs=[];modelrows=[]
 def summary(key,n):
  data=pd.DataFrame(ys,columns=['i','model','prediction','error','ae'])
  for model,f in data.groupby('model'):
   assert len(f)==n and f.i.nunique()==n
   modelrows.append([*key,model,n,f.ae.mean(),f.error.mean()])
  ys.clear()
 for p,z in cyc.groupby('pop'):
  a,b=z[z.stream=='train'],z[z.stream=='test']
  def people(df):return set(' '.join(df.cycle).split())
  assert people(a).isdisjoint(people(b)) and len(a)==len(b)==2000
  obs.append([p,'cycle','random',0,*metrics(z[z.stream=='random'])])
  fit(a,b,{**{k:v for k,v in base.items() if k!='mean'},'size':['k']});summary([p,'cycle','test',0],len(b))
 for key,z in native.groupby(['pop','method','contrast','emit']):
  t=z[(z.changed==1)|((z.contrast=='RF')&(z.outside>0))]
  obs.append([*key,*metrics(t)])
  for j in range(5):
   a,b=t[t.fold!=j],t[t.fold==j]
   assert set(a.block).isdisjoint(b.block)
   if len(a)<5 or a.block.nunique()<2 or b.empty:continue
   fit(a,b,{**base,'availability':av,'availability_D':av+['D']})
  if not ys:
   assert key[:2]==('papers','P1') and len(t)==2
   continue
  summary(key,len(t))
 head=['domain','system','context','emit']
 for name,d in [('rates',pd.DataFrame(obs,columns=head+'cases D C L G D0 C0 net_D net_C'.split())),('models',pd.DataFrame(modelrows,columns=head+'model n MAE bias'.split()))]:
  f=root/(name+'.csv')
  if f.exists():
   old=pd.read_csv(f);assert list(d)==list(old)
   for k in d:
    if d[k].dtype.kind=='f':np.testing.assert_allclose(d[k],old[k],atol=1e-10,rtol=1e-10)
    else:assert d[k].equals(old[k])
   print('PASS',name,len(d))
  else:d.to_csv(f,index=False)
if __name__=='__main__':calculate()

