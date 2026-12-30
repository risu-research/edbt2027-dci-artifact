from core import *
from r1 import struct
from impact_metrics import sensitivity,score_transitions
def check(name,v):
 assert v,name
 print('PASS',name)
for name,func in runpy.run_path('scratch/pydi/tests/test_fusion_alignment.py').items():
 if name.startswith('test_'):func();check('pinned '+name,True)
check('list literal and case duplicate',mh['parse_track_list']("['A','a',' B ']")==['A','B'])
check('delimited fallback',mh['parse_track_list']("Alpha|Beta")==['Alpha','Beta'])
check('author collapse',fg.canon_author_set("['Y','X','x']")=='x|y')
check('canonical distinct despite tolerance chain',fr.relative_tolerance_match(100,109) and fr.relative_tolerance_match(109,119) and not fr.relative_tolerance_match(100,119) and canon(100)!=canon(109))
check('scalar empty string is valid but [] nan None invalid',valid('') and not any(map(valid,[[],float('nan'),None])))
check('set canonical',canon(['a','b','a'])==canon(['b','a']))
check('unordered record swap',sensitivity({1:['X'],2:['Y']},{1:['Y'],2:['X']}).sun_multiset_added_records==0)
df=pd.DataFrame([dict(id='z',v='first',other='z',t='A')]);q=pd.DataFrame([dict(id='a',v='second',other='a',t='B'),dict(id='b',v='orphan',other=None,t='C')])
df.attrs=dict(dataset_name='A',trust=1,trust_score=2);q.attrs=dict(dataset_name='B',trust=4)
st=f.DataFusionStrategy();st.add_attribute_fuser('v',f.voting);st.add_attribute_fuser('t',f.prefer_higher_trust,trust_key='trust_score')
eng=f.DataFusionEngine(st);pairs=pd.DataFrame([dict(id1='z',id2='a',score=1.)])
res=eng.run([df,q],pairs,id_column='id');v=res.iloc[0]
check('registered ties dataset order but defaults ID order',v.v=='first' and v.other=='a' and eng.run([q,df],pairs,id_column='id').iloc[0].v=='second')
check('trust precedence',v.t=='B' and extract_source_trust_scores([df,q])=={'A':2,'B':4})
st.add_attribute_fuser('t',f.prefer_higher_trust,trust_map={'A':9,'B':1})
check('attribute overrides',eng.run([df,q],pairs,id_column='id').iloc[0].t=='A')
check('singleton flag',len(res)==1 and len(eng.run([df,q],pairs,id_column='id',include_singletons=True))==2)
check('namespace collisions',fs._prefix_record_id('products_1','7')!=fs._prefix_record_id('products_2','7'))
check('absent has no row, not all-null',sum((Counter([(None,)])-Counter()).values())==1)
# Diagnostic only. Same operators and data with order reversed, ID-only input order approximated via sorting.
tests=[];counts=[]
for p in POPS[:4]:
 z=Study(p);z.initgold();base,_=z.full(z.g)
 for variant in ['reversed_dataset_order','lexical_id_registered_ties','equal_global_trust']:
  original=z.pos,z.trust
  if variant.startswith('reversed'):z.pos={x:-i for x,i in z.pos.items()}
  elif variant.startswith('lexical'):z.pos={x:x for x in z.pos}
  else:z.trust={}
  keys=list(base);changed=z.prep_rows([z.raw(z.g[e]) for e in keys]);hits=changes=loss=gain=0
  for e,y in zip(keys,changed):
   b=base[e];u=z.correct(e,b);v=z.correct(e,y);hits+=v.count(1)
   for a,j,k,l,m in zip(z.attrs,b,y,u,v):
    if j==k:continue
    changes+=1;loss+=l>m;gain+=m>l
    tests.append(dict(pop=p,variant=variant,anchor=e,attribute=a,before=l,after=m))
  counts.append(dict(pop=p,variant=variant,correct=hits,DCI=changes,L=loss,G=gain))
  z.pos,z.trust=original
csvout(R/'ordering_cells.csv',tests);csvout(R/'ordering.csv',counts)
