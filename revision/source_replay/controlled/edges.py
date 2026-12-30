"""Directed local replacements. No grade-dependent columns in sensitivity or sample selection."""
from design import *
from r1 import struct
from impact_metrics import sensitivity,score_transitions
def build(z,A,s):
 g=z.g;ids=[next(x for x in g[a] if z.dataset[x]==s) for a in A]
 others=[[x for x in g[a] if z.dataset[x]!=s] for a in A]
 sub=list(z.records);v=dict(zip(sub,z.prep_rows([z.records[x] for x in sub])))
 pairs=list(itertools.product(range(len(A)),repeat=2))
 raw=[z.raw(others[j]+[ids[i]]) for i,j in pairs];rows=dict(zip(pairs,z.prep_rows(raw)))
 base,report=z.fulltest(g);assert all(rows[j,j]==base[a] for j,a in enumerate(A))
 # Differential check at an independent fixed rotation, actual edge-cache composition, full table and strict flags.
 for k in sorted({min(len(A),5),min(len(A),30)}):
  order=rng(z.p,s,len(A),k,'check').sample(range(len(A)),k)
  cycle=[A[j] for j in order];new=move(g,cycle,s,z.d);u,rep=z.fulltest(new);w=base.copy()
  for i,j in zip(order,order[1:]+order[:1]):w[A[j]]=rows[i,j]
  assert u==w and set(u)==set(base)
  b={a:z.correct(a,x) for a,x in base.items()};q={a:z.correct(a,x) for a,x in u.items()}
  assert rep['total_correct']==sum(y.count(1) for y in q.values())
  ctrl=sensitivity(base,u)
  assert ctrl.dci==sum(sum(l!=r for l,r in zip(rows[i,j],rows[j,j])) for i,j in zip(order,order[1:]+order[:1]))
  assert (Counter(u.values())-Counter(base.values()))==(Counter(rows[i,j] for i,j in zip(order,order[1:]+order[:1]))-Counter(rows[i,i] for i in order))
  yield 'parity',dict(pop=z.p,policy=z.policy,source=s,n=len(A),k=k,cycle=' '.join(map(str,order)),DCI=ctrl.dci,Sun=ctrl.sun_multiset_added_records,net=report['total_correct']-rep['total_correct'],**struct(g,new))
 vals={};nid=lambda t:vals.setdefault(t,len(vals))
 for j,a in enumerate(A):
  old=base[a];bb=z.correct(a,old)
  for i in range(len(A)):
   if i==j:continue
   new=rows[i,j];aa=z.correct(a,new)
   cnt=Counter();changes=[];flags=[]
   for t,(attr,x,y,b,c) in enumerate(zip(z.attrs,old,new,bb,aa)):
    donor=v[ids[i]][t];dest=v[ids[j]][t]
    keep=[v[r][t] for r in others[j] if v[r][t] is not None]
    if donor is not None:
     cnt['nonnull']+=1;cnt['disagree']+=any(r!=donor for r in keep)
     cnt['unique']+=all(v[r][t]!=donor for r in others[i])
    cnt['candidate']+=(set(keep+[dest])-{None})!=(set(keep+[donor])-{None})
    if x==y:
     assert b==c;flags.append('.');continue
    event='U' if b<0 else ('L' if b>c else 'G' if c>b else 'K' if b==1 else 'W')
    flags.append(event);cnt[event]+=1
    cnt['entry' if x is None else 'exit' if y is None else 'replace']+=1
    cnt['supported']+=x is not None and keep.count(x)+(dest==x)>=2
    changes.append(t)
   assert len(changes)==sum(cnt[t] for t in 'ULGKW')
   yield 'edge',dict(pop=z.p,policy=z.policy,source=s,n=len(A),i=i,j=j,old=nid(old),new=nid(new),DCI=len(changes),C=len(changes)-cnt['U'],net=cnt['L']-cnt['G'],**{k:cnt[k] for k in ['L','G','K','W','entry','exit','replace','supported','nonnull','disagree','unique','candidate']},flags=''.join(flags))
def main():
 check=[];meta=[];header=True
 with gzip.GzipFile(str(R/'edges.csv.gz'),'wb',mtime=0) as out:
  for p in POPS:
   for alt in [False,True]:
    z=Study(p,alt);z.initgold()
    for arm,A,sources in arms(p):
     for s in sources:
      print('RUN',p,arm,z.policy,s,len(A),flush=True)
      for i,a in enumerate(z.attrs):meta.append(dict(pop=p,arm=arm,policy=z.policy,source=s,n=len(A),position=i,attribute=a,rule=z.labels[i],gradeable=sum(z.mask[e][i] for e in A)))
      data=[]
      for typ,row in build(z,A,s):
       if typ=='parity':check.append(dict(arm=arm,**row))
       else:data.append(dict(arm=arm,**row))
      out.write(pd.DataFrame(data).to_csv(index=False,header=header).encode());header=False
      csvout(R/'edge_parity.csv',check);csvout(R/'attributes.csv',meta)
 print('PASS',len(check),'independent full engine cycles')
if __name__=='__main__':main()
