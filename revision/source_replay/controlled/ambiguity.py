"""Exploratory, exact conditional risks on a specified finite mixture."""
from aggregate import *
def run():
 ids=pd.read_csv(P/'cases.csv');raw=[];summary=[]
 for key,ed in all_edges():
  pa,p,arm,pol,s=key
  if (arm,pol,s)!=('main','base',MAIN[p]):continue
  n=int(ed.n.iloc[0]);w=np.zeros((n,n,5),int);w[ed.i,ed.j]=ed[['DCI','C','net','old','new']].values
  bits=np.zeros((n,n,len(ed['flags'].iloc[0])),int)
  bits[ed.i,ed.j]=(np.array([list(s) for s in ed['flags']])!='.')
  sub=ids[(ids['pop']==p)&(ids.arm=='main')&(ids.stream=='random')&(ids.k==5)]
  assert len(sub)==500
  for row in sub.itertuples():
   a=sorted(map(int,row.cycle.split()));x=np.array([(a[0],)+q for q in itertools.permutations(a[1:])])
   j=np.roll(x,-1,axis=1);v=w[x,j];attrs=bits[x,j].sum(1)
   data={k:{} for k in ['set','records','records_D','records_D_C','records_D_C_fields']}
   for r,t in enumerate(v):
    D,C,y=t[:,:3].sum(0);assert D==sum(attrs[r])
    sun=sum((Counter(t[:,4])-Counter(t[:,3])).values());anc=sum(t[:,3]!=t[:,4])
    obs=(anc,sun,D,C,*attrs[r])
    for k,m in zip(data,[0,2,3,4,len(obs)]):data[k].setdefault(obs[:m],[]).append(y)
   last=np.inf
   for name,g in data.items():
    amb=flip=ae=se=0
    for y in g.values():
     amb+=len(y)*(min(y)!=max(y));flip+=len(y)*int(min(y)<0<max(y))
     ae+=sum(abs(y-np.median(y)));se+=sum((y-np.mean(y))**2)
    assert se<=last+1e-8;last=se
    raw.append(dict(panel=pa,pop=p,id=row.id,features=name,bins=len(g),ambiguous=amb/24,opposite=flip/24,MAE=ae/24,MSE=se/24))
 t=pd.DataFrame(raw);save(t,'oracle_sets.csv.gz')
 for (pa,p),q in t.groupby(['panel','pop']):
  denom=q[q.features=='set'].MSE.mean()
  for feat,g in q.groupby('features',sort=False):
   b=g[['bins','ambiguous','opposite','MAE','MSE']].mean().to_dict()
   summary.append(dict(panel=pa,pop=p,features=feat,**b,remaining=b['MSE']/denom,ambiguity_MC95_half=ci(g.ambiguous),MAE_MC95_half=ci(g.MAE)))
   if feat=='records_D_C':
    orig=pd.read_csv(R/'same_set_witness.csv')
    h=orig[(orig.panel==pa)&(orig['pop']==p)].iloc[0]
    assert sum(g.ambiguous>0)==h.varying and sum(g.opposite>0)==h.sign_flip
 save(summary,'oracle')
 print('PASS',len(t),'set-feature results, exact conditional risks monotone and witness counts checked')
if __name__=='__main__':run()
