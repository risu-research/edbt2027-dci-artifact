"""Exact upstream modules. Reconstructed glue, membership, policies, and fixed-mask estimand."""
from pathlib import Path
import json,ast,csv,re,hashlib,sys,runpy,random,os,collections,itertools,warnings
import numpy as np
import pandas as pd
from PyDI import fusion as f
from PyDI.fusion.base import _is_valid_value as valid
from PyDI.fusion.provenance import extract_source_trust_scores
from madi_bench.evaluation import fusion_gold as fg, fusion_score as fs, fusion_rules as fr
import audit_populations as ap
from collections import Counter
from itertools import combinations
ROOT=Path('scratch/madi/use cases')
R=Path('results');P=Path('protocols')
G=json.loads(Path('scratch/audit/membership.json').read_text())
POPS=['products','companies','music','papers','music_positive_expanded']
TRUST={'products':[3,2,1,2],'music':[3,1,2],'companies':[1,3,2],'papers':[1,3,1]}
def digest(b):return hashlib.sha256(b).hexdigest()
def csvout(file,rows):
 rows=iter(rows);first=next(rows)
 with open(file,'w',newline='') as fp:
  w=csv.DictWriter(fp,fieldnames=list(first));w.writeheader();w.writerow(first);w.writerows(rows)
def domain(pop):return pop.split('_')[0]
def task(d):return ROOT/d/'base'
def nb(d):return json.load(open(next(task(d).glob('*.ipynb'))))['cells']
def helper(d,names):
 # Only the individually inspected, hash-checked top-level notebook functions.
 path=next(task(d).glob('*.ipynb'))
 assert digest(path.read_bytes())==next(x['sha256'] for x in csv.DictReader(open('sources/upstream.csv')) if x['path']==str(path.relative_to('scratch')))
 gl={'pd':pd,'ast':ast,'re':re}
 for c in nb(d):
  s=''.join(c['source'])
  if c['cell_type']=='code' and any('def '+n+'(' in s for n in names):
   for node in ast.parse(s).body:
    if isinstance(node,ast.FunctionDef) and node.name in names:exec(compile(ast.Module([node],[]),str(path),'exec'),gl)
 assert set(names)<=set(gl)
 return gl
mh=helper('music',['parse_track_list','prefer_track_list_by_source'])
pn=['_normalize_pages','normalize_authors_field','normalize_title_field','normalize_journal_field','normalize_count_fields']
ph=helper('papers',pn)
def prep(df,d):
 if d=='papers':
  for name in pn:df=ph[name](df)
 if d=='music':df['tracks']=df.tracks.map(mh['parse_track_list'])
 return df
def strategy(d,alt):
 st=f.DataFusionStrategy(d);add=st.add_attribute_fuser;tr=f.prefer_higher_trust
 def setrule(names,func,**kw):
  for a in names.split():add(a,func,**kw)
 if d=='products':
  setrule('brand product_type model_number',f.voting)
  setrule('vram_gb storage_gb read_speed_mb_s write_speed_mb_s',f.median if alt else f.minimum)
  setrule('chipset_name bus_type interface_type storage_connection_type memory_type form_factor width_mm length_mm height_mm weight_g',tr,trust_key='trust_score')
 if d=='companies':
  setrule('name country',tr if alt else f.voting);setrule('assets revenue founded',tr)
  add('founders',f.union);add('city',f.shortest_string)
 if d=='music':
  add('name',tr if alt else f.shortest_string);add('artist',tr if alt else f.longest_string)
  setrule('release-date release-country',tr);add('duration',f.maximum);add('tracks',mh['prefer_track_list_by_source']);add('label',f.longest_string)
 if d=='papers':
  setrule('type journal volume issue first_page',f.voting);add('title',tr if alt else f.longest_string)
  add('authors',tr);add('publication_year',f.most_recent)
  setrule('last_page referenced_works_count',tr,trust_map={'crossref':3,'open_alex':1,'dblp':1})
  add('cited_by_count',tr,trust_map={'crossref':1,'open_alex':3,'dblp':1})
 return st
def canon(x):
 if isinstance(x,(list,tuple,set)):return tuple(sorted(set(x))) or None
 if x is None or pd.isna(x):return None
 if isinstance(x,np.generic):return x.item()
 return x
def evaluate(compare,x,y):
 if fr.is_missing(x):return False
 try:return bool(compare(x,y))
 except Exception:return False
def move(groups,cycle,s,d):
 g=groups.copy()
 for a,b in zip(cycle,cycle[1:]+cycle[:1]):
  donor=next(x for x in groups[a] if ap.source(d,x)==s)
  g[b]=[x for x in groups[b] if ap.source(d,x)!=s]+[donor]
 return g
def eligible(p,s=None,triples=False):
 d=domain(p);s=s or ap.MOVED[d];c=collections.defaultdict(list)
 for a,m in G[p].items():
  key=tuple(sorted(ap.source(d,x) for x in m))
  if key.count(s)==1 and len(key)>1 and (not triples or len(key)==3):c[key].append(a)
 return sorted(max(c.values(),key=len))
class Study:
 def __init__(self,p,alt=False,groups=None):
  self.p=p;d=self.d=domain(p);self.alt=alt;self.g=G[p] if groups is None else groups
  self.policy='alternative' if alt else 'base'
  self.attrs=fg.target_schema_attributes(task(d));self.names=ap.SOURCE_NAMES[d]
  self.st=strategy(d,alt);self.engine=f.DataFusionEngine(self.st)
  self.rules=[self.st.get_attribute_fuser(a) for a in self.attrs]
  self.labels=[r.resolver.__name__ if r else 'first_non_null' for r in self.rules]
  self.frames=[];self.records={};self.dataset={};self.pos={}
  need={x for v in self.g.values() for x in v}
  for i,s in enumerate(self.names):
   file=task(d)/'output/normalization'/(s+'.csv')
   df=pd.read_csv(file,dtype=str,keep_default_na=False,na_values=[''])
   if d=='products':df.id=s+'_'+df.id
   df=df[df.id.isin(need)].copy()
   df=prep(df,d)
   df.attrs={'dataset_name':s, ('trust' if d=='papers' else 'trust_score'):TRUST[d][i]}
   self.frames.append(df)
   for row in df.to_dict('records'):
    key=row['id'];assert key not in self.records
    self.pos[key]=len(self.records);self.records[key]=row;self.dataset[key]=s
  assert need==set(self.records), sorted(need-set(self.records))[:4]
  self.trust=extract_source_trust_scores(self.frames);assert self.trust==dict(zip(self.names,TRUST[d]))
 def initgold(self):
  gold=fg.load_gold(task(self.d));a=fg.ANCHOR_ID
  self.gold=gold.set_index(a).reindex(index=list(self.g),columns=self.attrs)
  self.y=self.gold.to_dict('index');self.cmp=[fr.comparator_for(self.d,k) for k in self.attrs]
  self.mask={e:tuple(fg.is_present(row[k]) for k in self.attrs) for e,row in self.y.items()}
  self.N=sum(map(sum,self.mask.values()))
  assert all(v==tuple(not fr.is_missing(self.y[e][k]) for k in self.attrs) for e,v in self.mask.items())
 def correct(self,e,row):
  return tuple(int(evaluate(c,x,self.y[e][k])) if b else -1 for k,c,x,b in zip(self.attrs,self.cmp,row,self.mask[e]))
 def prep_rows(self,raw):
  df=fg.symmetric_prep(pd.DataFrame(raw,columns=self.attrs,dtype=object),self.d)
  return [tuple(map(canon,r)) for r in df.itertuples(index=False,name=None)]
 def full(self,groups,inc=False):
  pairs=pd.DataFrame([(a,x,1.) for a,v in groups.items() for x in v if x!=a],columns=['id1','id2','score'])
  df=self.engine.run(self.frames,pairs,id_column='id',include_singletons=inc)
  idx={frozenset(v):a for a,v in groups.items()};assert len(idx)==len(groups)
  anchors=[idx[frozenset(m)] for m in df._fusion_sources]
  assert len(set(anchors))==len(df)==sum(inc or len(v)>1 for v in groups.values())
  df[fg.ANCHOR_ID]=anchors
  for a in self.attrs:
   if a not in df:df[a]=None
  rows=dict(zip(anchors,self.prep_rows(df[self.attrs].to_dict('records'))))
  return rows,df
 def raw(self,m):
  ids=sorted(m,key=self.pos.get)
  out=[]
  for k,r in zip(self.attrs,self.rules):
   src=[x for x in ids if valid(self.records[x].get(k))]
   if not src:out.append(None);continue
   if not r:out.append(self.records[min(src)][k]);continue
   opts={'trust_map':self.trust,**r.resolver_kwargs}
   v=r.resolver([self.records[x][k] for x in src],sources=src,source_datasets=self.dataset,attribute=k,group_id='edge',**opts)[0]
   out.append(v)
  return out
 def fulltest(self,g):
  rows,df=self.full(g)
  keys=list(rows)
  fast=dict(zip(keys,self.prep_rows([self.raw(g[e]) for e in keys])))
  assert fast==rows,[(e,k,x,y) for e in rows for k,x,y in zip(self.attrs,rows[e],fast[e]) if x!=y][:3]
  bits={e:self.correct(e,x) for e,x in rows.items()}
  report=fs.score_fusion(task(self.d),df)
  assert sum(x==1 for v in bits.values() for x in v)==report['total_correct'],(self.p,report['total_correct'],sum(x==1 for v in bits.values() for x in v))
  assert sum(sum(self.mask[e]) for e in rows)==report['total_evaluations']
  for i,k in enumerate(self.attrs):
   cnt=sum(v[i]>=0 for v in bits.values());hit=sum(v[i]==1 for v in bits.values())
   assert cnt==report['per_attribute_count'].get(k,0)
   assert abs(hit-cnt*report['per_attribute_accuracy_evaluated'].get(k,0))<1e-8
  return rows,report
