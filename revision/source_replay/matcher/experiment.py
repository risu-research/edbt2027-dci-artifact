"""Run from inherited root. No change to the pinned engine or comparator code."""
from plan import *
import zipfile,gzip,time
from functools import lru_cache
from itertools import chain
from contextlib import contextmanager
OUT.mkdir(exist_ok=True);R.mkdir(exist_ok=True)
CASES=[json.loads(l) for l in Path('../protocols/cases.jsonl').read_text().splitlines()]
def join(groups):return sorted(tuple(sorted(g)) for g in groups if g)
def partitions(p,c):
 obs=c['observed'];aa=c['anchors']
 core=[G[p][a] for a in aa];owner={x:a for a in aa for x in G[p][a]}
 inside=[];out=[];split=[]
 for g in obs:
  sub=collections.defaultdict(list)
  for x in g:sub[owner.get(x)].append(x)
  out.append(sub.pop(None,[]));inside.append(list(chain(*sub.values())));split.extend(sub.values())
 q=dict(R=join(core+out),S=join(split+out),P=join(inside+out),F=join(obs))
 for v in q.values():assert sorted(chain(*v))==sorted(chain(*obs))
 return q
def priority(values,*,sources,source_datasets,**kw):
 r=min(range(len(values)),key=lambda i:(source_datasets[sources[i]],json.dumps(values[i],sort_keys=True,default=str)))
 return values[r],1.,{'rule':'first_source_then_content'}
def study(p,cs,panel,code):
 pool=sorted({i for c in cs for g in c['observed'] for i in g})
 s=Study(p,groups={'pool':pool});s.g=G[p];s.initgold();s.panel=panel;s.code=code
 if s.d=='companies' and panel!='export':
  f=next(Path(sys.argv[1]).glob('MaDI-Bench-6b2b43d8116b2dd36fc9a83c249d295941af069e.zip'))
  with zipfile.ZipFile(f) as z:raw=z.read(f.stem+'/use cases/companies/base/input/data/dbpedia.csv')
  assert digest(raw)=='c3e154fdd068d939b1724b57b4b2cd84b157a977a532646004a206cd2b418a37'
  names={r['entity_uri']:r['keypeople_name'] or None for r in csv.DictReader(raw.decode().splitlines())}
  df=s.frames[1];df['keypeople']=df.id.map(names)
 if panel=='priority':
  assert p=='products'
  for a in s.attrs:
   if not s.st.get_attribute_fuser(a):s.st.add_attribute_fuser(a,priority)
 raw={k:k.split('_')[-1] for k in pool}
 rev=dict(zip(sorted(pool),reversed(sorted(pool))))
 s.encode=raw if code=='raw' else rev if code=='reversed' else {k:k for k in pool}
 s.decode={v:k for k,v in s.encode.items()};assert len(s.decode)==len(pool)
 s.frames=[df.assign(id=df.id.map(s.encode)) for df in s.frames]
 s.byindex=[{rid:i for i,rid in enumerate(t.id)} for t in s.frames]
 return s
def fused(s,groups,emit=True):
 ids=[s.encode[i] for g in groups for i in g]
 frames=[]
 for v,lookup in zip(s.frames,s.byindex):
  sub=v.iloc[sorted(lookup[k] for k in ids if k in lookup)].copy()
  sub.attrs=v.attrs.copy()
  frames.append(sub)
 pairs=pd.DataFrame([(s.encode[g[0]],s.encode[x],1.) for g in groups for x in g[1:]],columns=['id1','id2','score'])
 df=s.engine.run(frames,pairs,id_column='id',include_singletons=emit)
 keys=[tuple(sorted(s.decode[k] for k in g)) for g in df.get('_fusion_sources',[])]
 assert sorted(keys)==[g for g in groups if emit or len(g)>1],(s.p,len(keys),len(groups))
 if not keys:return {}
 raw=df.reindex(columns=s.attrs).to_dict('records')
 return dict(zip(keys,zip(s.prep_rows(raw),raw)))
def select(q,aa,emit,align):
 bag={};land={}
 for group,(v,_) in q.items():
  if not emit and len(group)==1:continue
  bag[group]=v;targets=sorted(set(aa).intersection(group))
  if targets:land[targets[0 if align=='first' else -1]]=group
 return bag,land
def score(s,q,aa,emit,align,verify=False):
 bag,land=select(q,aa,emit,align);empty=(None,)*len(s.attrs)
 rows={a:bag[g] for a,g in land.items()}
 bits={a:s.correct(a,rows.get(a,empty)) for a in aa}
 if verify:
  # Explicit retained anchors only. Synthetic empty rows give fixed grades for absent outputs.
  raw=[q[land[a]][1] if a in land else dict.fromkeys(s.attrs) for a in aa]
  tab=pd.DataFrame(raw,columns=s.attrs,dtype=object);tab[fg.ANCHOR_ID]=list(aa)
  rep=fs.score_fusion(task(s.d),tab)
  assert rep['total_correct']==sum(v.count(1) for v in bits.values()),(s.p,rep['total_correct'],sum(v.count(1) for v in bits.values()))
  assert rep['total_evaluations']==sum(sum(s.mask[a]) for a in aa)
 return bag,rows,bits
def links(gs):return set(chain.from_iterable(combinations(g,2) for g in gs))
def structure(ref,obs,ret):
 def restrict(gs):return join([x for x in g if x in ret] for g in gs)
 a,b=restrict(ref),restrict(obs)
 r,w=links(a),links(b)
 x={k:set(g) for g in a for k in g};y={k:set(g) for g in b for k in g}
 prec=sum(len(x[i]&y[i])/len(y[i]) for i in sorted(ret))/len(ret)
 rec=sum(len(x[i]&y[i])/len(x[i]) for i in sorted(ret))/len(ret)
 return dict(TP=len(w&r),FP=len(w-r),FN=len(r-w),pairF1=(2*len(w&r)/(len(r)+len(w)) if r or w else None),
   B3=2*prec*rec/(prec+rec),split=sum(len({tuple(sorted(y[i])) for i in g})>1 for g in a),
   merge=sum(len({tuple(sorted(x[i])) for i in g})>1 for g in b))
def delta(s,u,v):
 bg,rows,bits=u;ag,q,b2=v
 m=Counter(dict.fromkeys('D C L G K W lost gained absent_before absent_after rowLoss rowGain stayedL stayedG anchored entry exit replace'.split(),0))
 m['before']=sum(t.count(1) for t in bits.values());m['after']=sum(t.count(1) for t in b2.values())
 m['N']=sum(sum(s.mask[a]) for a in bits)
 empty=(None,)*len(s.attrs)
 for a in bits:
  x,y=rows.get(a,empty),q.get(a,empty)
  old,new=a in rows,a in q
  m['absent_before']+=not old;m['absent_after']+=not new;m['lost']+=old and not new;m['gained']+=new and not old
  m['anchored']+=old!=new or x!=y
  for k,l,r,i,j in zip(s.attrs,x,y,bits[a],b2[a]):
   if l==r:assert i==j;continue
   m['D']+=1;m['entry' if l is None else 'exit' if r is None else 'replace']+=1
   if i<0:continue
   m['C']+=1
   if i>j:m['L']+=1;m['rowLoss' if not new else 'stayedL']+=1
   elif i<j:m['G']+=1;m['rowGain' if not old else 'stayedG']+=1
   else:m['K' if i else 'W']+=1
 m['net']=m['L']-m['G']
 assert m['net']==m['before']-m['after'] and m['C']==sum(m[t] for t in 'LGKW')
 m['damage']=m['net']/m['N'] if m['N'] else None
 for num in ('L','G','net','C'):
  for den in ('D','C'):
   if num!=den:m[num+'_'+den]=m[num]/m[den] if m[den] else None
 for name,x,y in [('Sun',bg,ag),('alignedSun',rows,q)]:
  old,new=Counter(x.values()),Counter(y.values())
  m[name]=sum((new-old).values());m[name+'Del']=sum((old-new).values())
 m['orphan_before']=len(bg)-len(rows);m['orphan_after']=len(ag)-len(q)
 return dict(m)
def sig(row):
 return digest(json.dumps(row,ensure_ascii=False,default=str,separators=(',',':')).encode())
def snapshot(a):return {g:r[0] for g,r in a.items()}
def union(ds):
 o={}
 for q in ds:
  assert not set(q)&set(o);o.update(q)
 return o
def checked(s,groups,expected,emit):
 full=fused(s,groups,emit)
 exp={g:x for g,x in expected.items() if emit or len(g)>1}
 if snapshot(exp)!=snapshot(full):
  raise ValueError((s.p,[(g,exp[g][0],v[0]) for g,v in full.items() if v[0]!=exp[g][0]][:1]))
 return full
def runone(s,cs,method):
 p=s.p;key=dict(pop=p,method=method,panel=s.panel,code=s.code)
 print('START',key,flush=True)
 base=[];ledger=[];globalrows=[];checks=[];values=[];hashes=[];cells=[]
 parts=[partitions(p,c) for c in cs]
 multi=any(len(set(c['anchors']).intersection(g))>1 for c in cs for g in c['observed'])
 alignments=['first','last'] if multi else ['first']
 for c,part in zip(cs,parts):
  aa=c['anchors'];local={};cache={}
  for stage,groups in part.items():
   k=tuple(groups)
   if k not in cache:cache[k]=fused(s,groups)
   local[stage]=cache[k]
   for g,(v,_) in local[stage].items():
    hashes.append(dict(**key,component=c['component'],stage=stage,group=h(g),n=len(g),row=sig(v),cells=' '.join(sig(x) for x in v)))
  base.append(local)
  ret=set(chain.from_iterable(G[p][a] for a in aa))
  ident=dict(**key,component=c['component'],block=c['block'],fold=c['fold'],nanchors=len(aa),nretained=len(ret),outside=c['outside'],changed=c['changed'])
  for align in alignments:
   # Only one scorer call per distinct isolated emitted partition and alignment.
   by={};known=set()
   for emit in [0,1]:
    for stage,q in local.items():
     t=(id(q),emit)
     val=score(s,q,aa,emit,align,t not in known)
     known.add(t);by[stage]=val
     for a in aa:
      v=val[1].get(a)
      cells.append(dict(**key,component=c['component'],emit=emit,alignment=align,stage=stage,anchor=a,present=int(v is not None),row=sig(v),hits=''.join('u' if b<0 else str(b) for b in val[2][a])))
    for u,v in ['RS','SP','PF','RP','RF']:
     stats=delta(s,by[u],by[v])
     ledger.append(dict(**ident,emit=emit,alignment=align,contrast=u+v,**structure(part[u],part[v],ret),**stats))
 for stage in 'RSPF':
  stitch=union([a[stage] for a in base])
  groups=sorted(stitch)
  for emit in [0,1]:
   whole=checked(s,groups,stitch,emit)
   for al in alignments:
    q=score(s,whole,sorted(s.g),emit,al,True)
    assert q==score(s,stitch,sorted(s.g),emit,al)
    values.append((stage,emit,al,q))
   checks.append(dict(**key,stage=stage,emit=emit,test='global',groups=len(whole),exact=1))
  if stage=='R':continue
  for parity in [0,1]:
   mixed=union([a[stage if i%2==parity else 'R'] for i,a in enumerate(base)])
   whole=checked(s,sorted(mixed),mixed,True)
   for emit in [0,1]:
    b=score(s,whole,sorted(s.g),emit,'first',True)
    ref=next(v for t,e,l,v in values if (t,e,l)==('R',emit,'first'))
    v=delta(s,ref,b)
    checks.append(dict(**key,stage=stage,emit=emit,test='parity'+str(parity),groups=len(b[0]),exact=1,net=v['net'],D=v['D'],Sun=v['Sun']))
 vals={(t,e,l):v for t,e,l,v in values};ret=set(chain(*s.g.values()))
 for emit in [0,1]:
  for al in alignments:
   for u,v in ['RS','SP','PF','RP','RF']:
    val=delta(s,vals[u,emit,al],vals[v,emit,al])
    summ=[l for l in ledger if (l['emit'],l['alignment'],l['contrast'])==(emit,al,u+v)]
    st=structure(list(chain(*(a[u] for a in parts))),list(chain(*(a[v] for a in parts))),ret)
    for m in ['net','C','L','G','N','D','K','W','before','after','anchored','lost','gained','rowLoss','rowGain','TP','FP','FN']:
     assert sum(l[m] for l in summ)==(st[m] if m in st else val[m]),(p,m)
    cancel=sum(l['Sun'] for l in summ)-val['Sun'];assert cancel>=0
    globalrows.append(dict(**key,emit=emit,alignment=al,contrast=u+v,**st,**val,components=len(cs),cancellation=cancel))
 print('PASS',key,'component rows',len(ledger),flush=True)
 return dict(components=ledger,global_effects=globalrows,checks=checks,emitted=hashes,aligned=cells)
def save(data):
 for k,v in data.items():
  if k in ('emitted','aligned','components'):
   pd.DataFrame(v).to_csv(R/(k+'.csv.gz'),index=False,compression={'method':'gzip','mtime':0})
  else:pd.DataFrame(v).to_csv(R/(k+'.csv'),index=False)
def main():
 data=collections.defaultdict(list)
 for p in POPS:
  cs=[c for c in CASES if c['pop']==p]
  for panel,code in [('main','raw' if p=='products' else 'namespace')]+([('export','namespace')] if p in ('companies','products') else []):
   s=study(p,cs,panel,code)
   for method in (['P1'] if panel=='export' or p!=s.d else ['P1','G65','G85']):
    sub=[c for c in cs if c['method']==method]
    res=runone(s,sub,method)
    for k,v in res.items():data[k].extend(v)
    save(data)
if __name__=='__main__':main()
