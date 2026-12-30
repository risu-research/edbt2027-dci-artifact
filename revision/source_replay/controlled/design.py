from core import *
import gzip
SEED='281/2026/12/r2'
K=[5,10,15,20,25,30]
def rng(*args):return random.Random(digest(('/'.join([SEED,*map(str,args)])).encode()))
def arms(p):
 d=domain(p);s=ap.MOVED[d]
 yield 'main',eligible(p),[s]+({'products':['products_2'],'companies':['dbpedia'],'papers':['open_alex']}.get(d,[]))
 if d=='music':yield 'triple',eligible(p,s,True),['discogs','lastfm']
def grams(x):
 if not valid(x):return set()
 s=' '.join(re.findall(r'[^\W_]+',str(x).casefold()))
 if not s:return set()
 s=' '+s+' ';return {s[i:i+3] for i in range(len(s)-2)}
def dice(x,y):return 2*len(x&y)/(len(x)+len(y)) if x and y else 0.
def sims(z,A,s):
 spec={'products':{'title':.65,'brand':.15,'model_number':.2},'companies':{'name':1},'music':{'name':.55,'artist':.45},'papers':{'title':.8,'authors':.2}}[z.d]
 F={x:{k:grams(r.get(k)) for k in spec} for x,r in z.records.items()}
 def sim(x,y):return sum(v*dice(F[x][k],F[y][k]) for k,v in spec.items())
 return np.array([[max(sim(next(x for x in z.g[a] if z.dataset[x]==s),y) for y in z.g[b] if z.dataset[y]!=s) for b in A] for a in A])
def constrained(mat,k):
 neigh=[list(map(int,np.flatnonzero(a>=.5))) for a in mat]
 def path(x):
  if len(x)==k:
   if x[0] in neigh[x[-1]]:yield x
   return
  for j in neigh[x[-1]]:
   if j>x[0] and j not in x:yield from path(x+[j])
 for j in range(len(mat)):yield from path([j])
def plan():
 rows=[];cov=[];mapping=[];graphs=[];screen=[]
 for p in POPS:
  z=Study(p);s=ap.MOVED[z.d]
  for arm,A,src in arms(p):
   n=len(A);idx=list(range(n));perm=idx.copy();rng(p,arm,'split').shuffle(perm)
   halves={'train':perm[:n//2],'test':perm[n//2:]}
   for j,a in enumerate(A):mapping.append(dict(pop=p,arm=arm,index=j,anchor=a,split=('train' if j in halves['train'] else 'test') if arm=='main' else ''))
   M=sims(z,A,s)
   for i in idx:
    for j in idx:graphs.append(dict(pop=p,arm=arm,donor=i,dest=j,sim=M[i,j]))
   def emit(stream,k,id_,c):
    sim=[M[x,y] for x,y in zip(c,c[1:]+c[:1])]
    rows.append(dict(pop=p,arm=arm,stream=stream,k=k,id=id_,cycle=' '.join(map(str,c)),minsim=min(sim),meansim=np.mean(sim)))
   for k in K:
    if k>n:continue
    for label,pool in [('random',idx)]+(list(halves.items()) if arm=='main' and k<=20 else []):
     gen=rng(p,arm,k,label)
     for i in range(500):
      c=gen.sample(pool,k);emit(label,k,i,c)
      if label=='random' and arm=='main':emit('reverse',k,i,c[::-1])
    if arm=='main':
     gen=rng(p,arm,k,'screen');b=bytes(j for _ in range(20000) for j in gen.sample(idx,k));file=f'{p}_{k}.bin'
     (P/file).write_bytes(b);screen.append(dict(pop=p,k=k,file=file,sha256=digest(b)))
   if arm!='main':continue
   for k in (2,3,5):
    samples=[];support=set();num=0;g=rng(p,k,'reservoir')
    for c in constrained(M,k):
     support.update(c);num+=1
     if num<=500:samples.append(c)
     else:
      i=g.randrange(num)
      if i<500:samples[i]=c
    ctrl=rng(p,k,'control')
    for i,c in enumerate(samples):
     emit('similar',k,i,c);emit('unrestricted',k,i,ctrl.sample(idx,k))
     if k>2:
      r=c
      while r==c:r=c[:1]+ctrl.sample(c[1:],k-1)
      emit('rewire',k,i,r)
    off=M[~np.eye(n,dtype=bool)]
    cov.append(dict(pop=p,k=k,n=n,possible_arcs=n*(n-1),qualified=int(sum(off>=.5)),out_support=int(((M>=.5)&~np.eye(n,dtype=bool)).any(axis=1).sum()),feasible=num,covered=len(support),sample=len(samples),off_median=np.median(off),off_p95=np.quantile(off,.95),off_max=max(off),own_median=np.median(M.diagonal())))
 csvout(P/'anchors.csv',mapping);csvout(P/'graph.csv',graphs);csvout(P/'screen.csv',screen);csvout(P/'cases.csv',rows);csvout(P/'feasibility.csv',cov)
 print(len(rows),'nonscreen cases',len(screen)*20000,'screen IDs')
if __name__=='__main__':plan()
