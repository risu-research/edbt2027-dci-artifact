"""Outcome calculations from derived transition tables only. No MaDI records required."""
import pandas as pd,numpy as np,itertools,math,sys
from pathlib import Path
from collections import Counter
R=Path('results');P=Path('protocols')
MAIN={'products':'products_3','companies':'fullcontact','music':'discogs','music_positive_expanded':'discogs','papers':'crossref'}
COL=['panel','pop','arm','policy','source']
BASIC=['DCI','C','net','L','G','K','W','entry','exit','replace','supported','nonnull','disagree','unique','candidate']
def save(df,name):
 if isinstance(df,list):df=pd.DataFrame(df)
 if name.endswith('.gz'):df.to_csv(R/name,index=False,compression={'method':'gzip','mtime':0})
 else:df.to_csv(R/(name+'.csv'),index=False)
def all_edges():
 for variant,pref in [('export',''),('notebook','ids_'),('notebook','alias_')]:
  df=pd.read_csv(R/(pref+'edges.csv.gz'))
  for key,x in df.groupby(COL[1:],sort=False):
   yield (variant,*key),x
def tables():
 cases=pd.read_csv(P/'cases.csv');meta=pd.read_csv(R/'attributes.csv');base=pd.read_csv(R/'baseline.csv')
 results=[];attr=[];ext=[];screens=[]
 for key,df in all_edges():
  panel,p,arm,policy,source=key;col=dict(zip(COL,key));n=int(df.n.iloc[0])
  info=meta[(meta['pop']==p)&(meta.arm==arm)&(meta.source==source)&(meta.policy==policy)]
  b=base[(base['pop']==p)&(base.policy==policy)].iloc[0]
  if panel=='notebook':b=pd.read_csv(R/('ids_baseline.csv' if p=='products' else 'alias_baseline.csv')).set_index('policy').loc[policy]
  a=np.zeros((n,n,len(BASIC)+2),dtype=np.int32);a[df.i,df.j]=df[BASIC+['old','new']].to_numpy()
  flags=np.zeros((n,n,len(info)),dtype='S1');flags[df.i,df.j]=np.array([list(s) for s in df['flags']],dtype='S1')
  assert (df.L+df.G+df.K+df.W==df.C).all() and (df.DCI==df.entry+df.exit+df['replace']).all()
  def get(X):
   Y=np.roll(X,-1,axis=1);v=a[X,Y];sums=v[:,:,:-2].sum(1)
   old=v[:,:,-2];new=v[:,:,-1]
   anchors=(old!=new).sum(1)
   # Only changed rows can contribute to multiset residuals.
   suns=np.array([sum((Counter(b1)-Counter(a1)).values()) for a1,b1 in zip(old.tolist(),new.tolist())])
   assert (suns<=anchors).all() and (anchors<=sums[:,0]).all()
   return np.column_stack([sums,anchors,suns]),flags[X,Y]
  names=BASIC+['anchored','Sun']
  streams=cases[(cases['pop']==p)&(cases.arm==arm)]
  if source!=MAIN[p] or policy!='base':streams=streams[streams.stream=='random']
  for (stream,k),g in streams.groupby(['stream','k'],sort=False):
   x=np.array([list(map(int,c.split())) for c in g.cycle]);vals,ev=get(x)
   r=pd.DataFrame(vals,columns=names)
   for name,val in col.items():r[name]=val
   r['k']=k;r['stream']=stream;r['id']=g.id.to_numpy();r['N']=b.N;r['before']=b.correct;r['after']=b.correct-r.net
   r['damage']=r.net/b.N
   for m in ('L','G','net'):r[m+'_C']=r[m]/r.C.replace(0,np.nan)
   r['meansim']=g.meansim.to_numpy() if source==MAIN[p] else np.nan
   for j in range(len(info)):r['a'+str(j)]=(ev[:,:,j]!=b'.').sum(1)
   results.append(r)
   if stream in ['random','similar','unrestricted','rewire']:
    for j,h in enumerate(info.itertuples()):
     e=ev[:,:,j]
     D=(e!=b'.').sum(1);u=(e==b'U').sum(1);L=(e==b'L').sum(1);G=(e==b'G').sum(1)
     attr.append(dict(**col,k=k,stream=stream,attr=h.attribute,rule=h.rule,eligible=n,graded_eligible=h.gradeable,draws=len(e),opportunities=e.size,DCI=D.sum(),C=(D-u).sum(),L=L.sum(),G=G.sum(),K=(e==b'K').sum(),W=(e==b'W').sum(),net_mean=(L-G).mean(),MC95_half=1.96*(L-G).std(ddof=1)/np.sqrt(len(e)) if stream=='random' else None))
  if arm=='main' and policy=='base' and source==MAIN[p]:
   for k in range(5,31,5):
    x=np.fromfile(P/f'{p}_{k}.bin',np.uint8).reshape(20000,k)
    D=a[x,np.roll(x,-1,axis=1),0].sum(1)
    screens.append(dict(**col,k=k,distinct_counts=len(set(D)),lo=D.min(),hi=D.max(),nlo=sum(D==D.min()),nhi=sum(D==D.max())))
    for label,i in [('lo',D.argmin()),('hi',D.argmax())]:
     v=get(x[[i]])[0][0];ext.append(dict(**col,k=k,side=label,id=i,cycle=' '.join(map(str,x[i])),**dict(zip(names,v)),before=b.correct,after=b.correct-v[2],N=b.N,acc=(b.correct-v[2])/b.N))
 save(pd.concat(results,ignore_index=True),'cases_scored.csv.gz');save(attr,'transitions');save(ext,'extremes');save(screens,'screen_counts')
def corr(x,y):
 a=pd.Series(np.asarray(x)).rank();b=pd.Series(np.asarray(y)).rank()
 return a.corr(b) if a.nunique()>1 and b.nunique()>1 else np.nan
def ci(x):
 x=np.asarray(x,dtype=float);return 1.96*x.std(ddof=1)/np.sqrt(len(x)) if len(x)>1 else np.nan
def ratio(x,y):
 return x/y if y else np.nan
def summarize(x):
 n=len(x);c=x.C.sum();r=dict(draws=n,N=x.N.iloc[0],C0=(x.C==0).sum(),negative=(x.net<0).sum(),zero=(x.net==0).sum(),Sun_diff=(x.Sun!=x.anchored).sum(),mean_damage=x.damage.mean(),mean_similarity=x.meansim.mean())
 for m in ['DCI','C','L','G','K','W','net','Sun','anchored','entry','exit','replace']:
  r[m]=x[m].sum();r[m+'_avg']=x[m].mean()
 for m in ['L','G','net']:
  r[m+'_C_pool']=ratio(x[m].sum(),c)
  s=x[m+'_C'].dropna();r[m+'_C_mean']=s.mean()
  for j,q in zip([10,50,90],[.1,.5,.9]):r[m+'_C_p'+str(j)]=s.quantile(q)
 return r
def summaries():
 t=pd.read_csv(R/'cases_scored.csv.gz');t=t[t.stream.isin(['random','similar','unrestricted','rewire'])]
 results=[];rho=[];pooled=[];contr=[];witness=[]
 for key,x in t.groupby(COL+['stream'],sort=False):
  col=dict(zip(COL+['stream'],key))
  pooled.append({**col,**summarize(x)})
  for k,g in x.groupby('k'):
   h={**col,'k':k}
   rec=summarize(g)
   if key[-1]=='random':
    rec['damage_MC95_half']=ci(g.damage);rec['DCI_MC95_half']=ci(g.DCI)
    if g.C.sum():rec['rate_MC95_half']=ci(g.net-g.C*rec['net_C_pool'])/g.C.mean()
   results.append({**h,**rec})
   rho.append({**h,**{m:corr(g[m],g.net) for m in ['Sun','anchored','DCI','C','nonnull','disagree','unique','candidate','meansim']}})
   if col['stream']=='random' and col['arm']=='main' and col['policy']=='base' and col['source']==MAIN[col['pop']]:
    u=g.groupby(['Sun','anchored','DCI','C']).net.agg(['min','max']);diff=u['max']-u['min'];id_=diff.idxmax()
    sub=g[(g[['Sun','anchored','DCI','C']].values==id_).all(axis=1)]
    for side,j in [('min',sub.net.idxmin()),('max',sub.net.idxmax())]:
     witness.append({**h,'side':side,**{a:g.loc[j,a] for a in ['id','Sun','anchored','DCI','C','L','G','net','damage']}})
 for key,x in t[t.stream=='random'].groupby(['panel','pop','arm','k']):
  pa,p,ar,k=key
  for (pol,src),v in x.groupby(['policy','source']):
   for mode,u in [('policy',x[(x.source==src)&(x.policy=='base')]),('source',x[(x.source==MAIN[p])&(x.policy==pol)])]:
    if (mode=='policy' and pol=='base') or (mode=='source' and src==MAIN[p]):continue
    assert list(v.id)==list(u.id)
    dct=dict(panel=pa,pop=p,arm=ar,k=k,policy=pol,source=src,change=mode)
    for m in ['DCI','C','net','damage','after']:
     delta=v[m].values-u[m].values;dct[m+'_delta']=delta.mean();dct[m+'_MC95_half']=ci(delta)
    contr.append(dct)
 for name,df in [('strata',results),('pooled',pooled),('correlations',rho),('paired',contr),('witness',witness)]:save(df,name)
if __name__=='__main__':tables();print('aggregate tables complete')
