from aggregate import *
import random
def main():
 data=[];spec=['nonnull','disagree','unique','candidate','DCI','net'];pops=['products','companies','music','papers']
 for key,df in all_edges():
  panel,p,arm,pol,s=key
  if arm!='main' or pol!='base' or s!=MAIN[p] or p not in pops:continue
  n=df.n.iloc[0];a=np.zeros((n,n,len(spec)),int);a[df.i,df.j]=df[spec].values
  for k in range(5,31,5):
   gen=random.Random(f'bridge281/{p}/{k}');x=np.array([gen.sample(range(n),k) for _ in range(500)])
   r=pd.DataFrame(a[x,np.roll(x,-1,axis=1)].sum(1),columns=spec)
   r['cycle']=[' '.join(map(str,c)) for c in x];r['k']=k;r['pop']=p;r['panel']=panel;r['id']=range(500);data.append(r)
 raw=pd.concat(data,ignore_index=True);save(raw,'bridge_draws.csv.gz');out=[]
 for panel in ['export','notebook']:
  d=raw[(raw.panel==panel)|((panel=='notebook')&raw['pop'].isin(['music','papers']))]
  assert len(d)==12000
  z=d.groupby(['pop','k'])[spec].rank(method='average')-250.5
  stats=[]
  for p in pops:
   v=z[d['pop']==p].values;stats.append(v.T@v)
  stats=np.array(stats)
  def fit(ids,test=None):
   q=stats[list(ids)].sum(0);v=q if test is None else stats[test]
   def sse(n):
    b=np.linalg.lstsq(q[:n,:n],q[:n,-1],rcond=1e-12)[0]
    return v[-1,-1]-2*b@v[:n,-1]+b@v[:n,:n]@b
   return np.array([sse(4),sse(5),v[-1,-1]])
  def add(label,val):
   a,b,t=val;out.append(dict(panel=panel,design=label,content_R2=1-a/t,plus_DCI_R2=1-b/t,delta=(a-b)/t))
  add('pooled',fit(range(4)));loo=[]
  for i,p in enumerate(pops):
   j=[g for g in range(4) if i!=g];add(p,fit([i]));add('delete_'+p,fit(j));loo.append(fit(j,i));add('held_rank_'+p,loo[-1])
  add('held_rank_pooled',sum(loo))
  for t in itertools.product(range(4),repeat=4):add('bootstrap_'+''.join(map(str,t)),fit(t))
 save(out,'bridge');print('PASS 12000 per panel, fresh draws, ranked association only')
if __name__=='__main__':main()
