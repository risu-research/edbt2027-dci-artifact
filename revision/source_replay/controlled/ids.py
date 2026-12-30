from edges import *
class Raw(Study):
 def __init__(self,alt):
  super().__init__('products',alt)
  self.rawids={x:x.split('_')[-1] for x in self.records}
  assert len(set(self.rawids.values()))==len(self.records)
  self.restore={v:k for k,v in self.rawids.items()}
 def full(self,g,inc=False):
  pairs=pd.DataFrame([(self.rawids[a],self.rawids[x],1.) for a,v in g.items() for x in v if x!=a],columns=['id1','id2','score'])
  frames=[df.assign(id=df.id.map(self.rawids)) for df in self.frames]
  df=self.engine.run(frames,pairs,id_column='id',include_singletons=inc)
  df['_fusion_sources']=df._fusion_sources.map(lambda seq:[self.restore[x] for x in seq])
  idx={frozenset(v):a for a,v in g.items()}
  keys=[idx[frozenset(m)] for m in df._fusion_sources]
  assert len(set(keys))==len(g)
  df[fg.ANCHOR_ID]=keys
  return dict(zip(keys,self.prep_rows(df[self.attrs].to_dict('records')))),df
 def raw(self,m):
  out=super().raw(m)
  for i,(k,r) in enumerate(zip(self.attrs,self.rules)):
   if not r:out[i]=next((self.records[x][k] for x in sorted(m,key=self.rawids.get) if valid(self.records[x].get(k))),None)
  return out
def main():
 cells=[];sm=[];checks=[];edges=[]
 for alt in [False,True]:
  s=Raw(alt);s.initgold();old,_=Study('products',alt).full(s.g);now,rep=s.fulltest(s.g)
  print(s.policy,rep['total_correct'])
  sm.append(dict(policy=s.policy,correct=rep['total_correct'],N=s.N))
  for e in s.g:
   for a,x,y,m,n in zip(s.attrs,old[e],now[e],s.correct(e,old[e]),s.correct(e,now[e])):
    if x!=y:
     assert s.st.get_attribute_fuser(a)==None
     cells.append(dict(policy=s.policy,anchor=e,attribute=a,before=m,after=n))
  for arm,A,src in arms(s.p):
   for source in src:
    for typ,r in build(s,A,source):
     (checks if typ=='parity' else edges).append(dict(arm=arm,**r))
 csvout(R/'ids_cells.csv',cells);csvout(R/'ids_baseline.csv',sm);csvout(R/'ids_checks.csv',checks)
 pd.DataFrame(edges).to_csv(R/'ids_edges.csv.gz',index=False,compression={'method':'gzip','mtime':0})
if __name__=='__main__':main()
