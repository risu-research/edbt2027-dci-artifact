"""No fusion calls. Use complete inputs to build candidate graphs before restricting evaluation."""
from core import *
import types,importlib
OUT=Path(os.getenv('STUDY','..'))
R=OUT/'results';T=OUT/'protocols'
def h(x):return digest(json.dumps(x,separators=(',',':'),sort_keys=True).encode())
def greedy():
 # use upstream matching and post-clustering modules without optional LLM re-exports
 d=Path('scratch/pydi/PyDI/entitymatching').resolve()
 for name,path in [('_isolated_match',d),('_isolated_match.post_clustering',d/'post_clustering')]:
  module=types.ModuleType(name);module.__path__=[str(path)];sys.modules[name]=module
 return importlib.import_module('_isolated_match.post_clustering.greedy_one_to_one').GreedyOneToOneMatchingAlgorithm
class DS:
 def __init__(self,ids):self.par={x:x for x in ids}
 def root(self,i):
  while self.par[i]!=i:
   self.par[i]=self.par[self.par[i]];i=self.par[i]
  return i
 def add(self,g):
  a=self.root(g[0])
  for j in g[1:]:
   b=self.root(j)
   if a!=b:self.par[b]=a
 def groups(self):
  g=collections.defaultdict(list)
  for i in self.par:g[self.root(i)].append(i)
  return sorted(sorted(v) for v in g.values())
FIELDS={'products':[('title',65),('brand',15),('model_number',20)],'companies':[('name',100)],'music':[('name',55),('artist',45)],'papers':[('title',80),('authors',20)]}
def pack(d,s):
 seq={}
 with open(task(d)/'output/normalization'/(s+'.csv'),newline='') as f:
  for r in csv.DictReader(f):
   k=(s+'_' if d=='products' else '')+r['id']
   assert k not in seq
   seq[k]=[set(re.findall(r'[^\W_]+',(r[m] or '').casefold())) for m,_ in FIELDS[d]]
 return seq
def pairs(A,B,weights):
 inv=collections.defaultdict(list);keys=list(B)
 for j,r in enumerate(B.values()):
  for token in r[0]:inv[token].append(j)
 for x,a in A.items():
  rare=sorted((len(inv[t]),t) for t in a[0] if 0<len(inv[t])<=250)[:3]
  for j in sorted(set().union(*(inv[t] for n,t in rare))):
   y=keys[j]
   score=sum(2*w*len(u&v)/(len(u)+len(v)) for u,v,w in zip(a,B[y],weights) if u and v)/100
   yield x,y,round(score,12)
def grouped(truth,obs):
 owner={r:a for a,g in truth.items() for r in g}
 z=DS(truth);touch=[]
 for v in obs:
  aa=sorted({owner[r] for r in v if r in owner})
  if aa:z.add(aa);touch.append((aa[0],v))
 parts=collections.defaultdict(list)
 for a,g in touch:parts[z.root(a)].append(g)
 return [(aa,sorted(parts[z.root(aa[0])])) for aa in z.groups()]
def main():
 gc=greedy();results=[];cases=[];blocks=[];poplist=[];sources=[]
 for d in POPS[:4]:
  names=ap.SOURCE_NAMES[d];src={s:pack(d,s) for s in names}
  ids=[k for a in src.values() for k in a];assert len(ids)==len(set(ids))
  if d=='products':assert len(set(x.split('_')[-1] for x in ids))==len(ids)
  for s in names:
   f1=task(d)/'output/normalization'/(s+'.csv')
   sources.append(dict(domain=d,source=s,n=len(src[s]),sha256=digest(f1.read_bytes())))
  table=fs.load_table(next((task(d)/'output/data_fusion').glob('fused.csv*')))
  if d=='products':table=fs._products_base_fused_sources(table)
  trace=[sorted(fg.parse_id_list(x)) for x in table._fusion_sources]
  flat=[x for a in trace for x in a]
  assert len(set(flat))==len(flat)
  missing=set(flat)-set(ids)
  assert not missing,(d,len(missing),sorted(missing)[:3])
  union=DS(ids);p1=DS(ids)
  for g in trace:p1.add(g);union.add(g)
  graphs={'P1':p1,'G65':DS(ids),'G85':DS(ids)}
  for s in names[1:]:
   A=src[names[0]];B=src[s];valids=[];n=0;hh=hashlib.sha256()
   for x,y,v in pairs(A,B,[w for _,w in FIELDS[d]]):
    hh.update(f'{x}\t{y}\t{v:.12f}\n'.encode());n+=1
    if v>=.65:valids.append((x,y,v,''));union.add([x,y])
   tab=pd.DataFrame(valids,columns=['id1','id2','score','notes'])
   for point,threshold in [('G65',.65),('G85',.85)]:
    # Pass all viable edges at both cutoffs. The module filters before descending sort.
    v=gc(threshold=threshold).cluster(tab)
    links=v[['id1','id2']].values.tolist()
    assert v.id1.is_unique and v.id2.is_unique
    for e in links:graphs[point].add(e)
    results.append(dict(domain=d,leaf=s,point=point,left=len(A),right=len(B),cartesian=len(A)*len(B),blocked=n,eligible=sum(tab.score>=threshold),selected=len(v),candidates_hash=hh.hexdigest(),links_hash=h(links)))
   print(d,s,n,len(valids),flush=True)
  for p in ([d,'music_positive_expanded'] if d=='music' else [d]):
   truth=G[p];ret={x for g in truth.values() for x in g}
   for a,v in truth.items():union.add(v)
   if p=='music':
    for v in G['music_positive_expanded'].values():union.add(v)
   block=collections.defaultdict(list)
   for a in truth:block[union.root(a)].append(a)
   order=sorted(block,key=lambda u:digest(('281-R3-fold/'+min(block[u])).encode()))
   by={a:(min(block[u]),i%5) for i,u in enumerate(order) for a in sorted(block[u])}
   for a,(key,fold) in by.items():blocks.append(dict(pop=p,anchor=a,block=key,fold=fold))
   for method,z in graphs.items():
    if p!=d and method!='P1':continue
    obs=z.groups()
    poplist.append(dict(pop=p,method=method,universe=len(ids),clusters=len(obs),non_singletons=sum(len(g)>1 for g in obs),group_hash=h(obs),blocks=len(block)))
    for aa,oo in grouped(truth,obs):
     assert len({by[a] for a in aa})==1
     core=sorted(sorted(ret.intersection(v)) for v in oo)
     changed=core!=sorted(sorted(truth[a]) for a in aa)
     outside=sum(len(g) for g in oo)-sum(len(g) for g in core)
     b,f=by[aa[0]]
     cases.append(dict(pop=p,method=method,component=aa[0],anchors=aa,observed=oo,block=b,fold=f,changed=int(changed),outside=outside))
  del src,graphs
 T.mkdir(exist_ok=True,parents=True);R.mkdir(exist_ok=True,parents=True)
 (T/'cases.jsonl').write_text(''.join(json.dumps(c,sort_keys=True)+'\n' for c in cases))
 for file,rows in [('blocks',blocks),('candidates',results),('universe',poplist),('normalized',sources)]:csvout(T/(file+'.csv'),rows)
 print('PASS locked',len(cases),'union components')
if __name__=='__main__':main()
