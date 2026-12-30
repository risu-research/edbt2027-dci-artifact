from aggregate import *
from predict import fit,spec
from itertools import permutations
import random,hashlib
def cycles(M):
 out=[]
 for i in range(len(M)):
  def extend(v):
   if len(v)==5:
    if M[v[-1],i]>=.5:out.append(v)
    return
   for b in np.flatnonzero(M[v[-1]]>=.5):
    if b>i and b not in v:extend(v+[int(b)])
  extend([i])
 return np.array(out)
def census():
 df=pd.read_csv(P/'graph.csv');m=df[(df['pop']=='products')&(df.arm=='main')].pivot(index='donor',columns='dest',values='sim').values
 x=cycles(m);assert len(x)==4310
 lookup=pd.read_csv(P/'cases.csv');c=[];a=[];w=[];rew=[];case=[];splits=[]
 for key,ed in all_edges():
  panel,p,arm,policy,source=key
  if arm!='main' or policy!='base' or source!=MAIN[p]:continue
  n=int(ed.n.iloc[0]);A=np.zeros((n,n,len(BASIC)+2),int)
  A[ed.i,ed.j]=ed[BASIC+['old','new']].values
  if p=='products':
   y=np.roll(x,-1,axis=1);b=A[x,y].sum(1);r=A[x[:,:,None],x[:,None,:]].sum((1,2))/4
   for attr in ['DCI','C','net','L','G']:
    j=BASIC.index(attr);all_=A[:,:,j].sum()*5/(n*(n-1));same=r[:,j].mean();observed=b[:,j].mean()
    c.append(dict(panel=panel,metric=attr,feasible=observed,same_participants=same,unrestricted=all_,participant_component=same-all_,wiring_component=observed-same,total_difference=observed-all_))
   a.extend(dict(panel=panel,cycle=' '.join(map(str,v)),DCI=t[0],C=t[1],net=t[2],DCI_cond=h[0],C_cond=h[1],net_cond=h[2]) for v,t,h in zip(x,b,r))
  g=lookup[(lookup['pop']==p)&(lookup.arm=='main')&(lookup.k==5)&(lookup.stream=='random')]
  seen=set();best=-1;match=opposite=0
  for row in g.itertuples():
   s=tuple(sorted(map(int,row.cycle.split())))
   if s in seen:continue
   seen.add(s);u=np.array([(s[0],)+q for q in permutations(s[1:])]);v=A[u,np.roll(u,-1,axis=1)]
   counts={};op=mx=0
   for cycle,t in zip(u,v):
    sums=t.sum(0);key2=(int(sums[0]),int(sums[1]),int(sum(t[:,-2]!=t[:,-1])),int(sum((Counter(t[:,-1])-Counter(t[:,-2])).values())))
    counts.setdefault(key2,[]).append((int(sums[2]),' '.join(map(str,cycle))))
   for h,obs in counts.items():
    low,high=min(obs),max(obs);span=high[0]-low[0];flip=low[0]<0<high[0];op=max(op,int(flip));mx=max(mx,span)
    if span+1000*flip>best:
     best=span+1000*flip;chosen=dict(panel=panel,pop=p,random_id=row.id,DCI=h[0],C=h[1],anchored=h[2],Sun=h[3],min_net=low[0],max_net=high[0],cycle_min=low[1],cycle_max=high[1])
   match+=int(mx>0);opposite+=op
  w.append(dict(**chosen,unique_sets=len(seen),varying=match,sign_flip=opposite))
  # independent check of selected partition stability, fixed calibration models
  for seed in range(30):
   gen=random.Random(f'281-repartition-{p}-{seed}');ids=list(range(n));gen.shuffle(ids);parts=[]
   for subset in [ids[:n//2],ids[n//2:]]:
    sets=[]
    for k in (5,10,15,20):
     u=np.array([gen.sample(subset,k) for i in range(150)]);v=A[u,np.roll(u,-1,axis=1)]
     tab=pd.DataFrame(v[:,:,:-2].sum(1),columns=BASIC)
     tab['anchored']=(v[:,:,-2]!=v[:,:,-1]).sum(1)
     tab['Sun']=[sum((Counter(new)-Counter(old)).values()) for old,new in zip(v[:,:,-2].tolist(),v[:,:,-1].tolist())]
     tab['k']=k;sets.append(tab)
    parts.append(pd.concat(sets))
   tr,te=parts;mae={m:abs(fit(tr,te,spec[m],False)[0]-te.net.values).mean() for m in ('records','records_count','content_records','full','count','direction','full_support')}
   splits.append(dict(panel=panel,pop=p,seed=seed,**mae,record_increment=mae['records']-mae['records_count'],full_increment=mae['content_records']-mae['full'],direction_increment=mae['count']-mae['direction'],support_increment=mae['full']-mae['full_support']))
 save(w,'same_set_witness');save(a,'census_cases.csv.gz');save(c,'census');save(splits,'partition_stress')
 print('PASS 4310 cycles, 24 rewirings per distinct 5-set, 30 sensitivity partitions per specification')
if __name__=='__main__':census()
