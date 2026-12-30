"""Supplemental baseline cell ledger plus projected P1 under the same notebook conventions."""
from ids import *
import zipfile
def main():
 cells=[];p1=[];audit=[];B=pd.read_csv(R/'baseline.csv')
 for p in POPS:
  for alt in [False,True]:
   d=domain(p)
   z=Raw(alt) if d=='products' else Study(p,alt);z.initgold()
   if d=='companies':
    path=next(Path(sys.argv[1]).glob('MaDI-Bench-6b2b43d8116b2dd36fc9a83c249d295941af069e.zip'))
    raw=zipfile.ZipFile(path).read(path.stem+'/use cases/companies/base/input/data/dbpedia.csv')
    assert digest(raw)=='c3e154fdd068d939b1724b57b4b2cd84b157a977a532646004a206cd2b418a37'
    names={r['entity_uri']:r['keypeople_name'] or None for r in csv.DictReader(raw.decode().splitlines())}
    df=z.frames[1];df['keypeople']=df.id.map(names)
    for x in df.id:z.records[x]['keypeople']=names[x]
   rows,rep=z.fulltest(z.g);zero=(None,)*len(z.attrs)
   audit.append(dict(pop=p,policy=z.policy,correct=rep['total_correct'],N=z.N,accuracy=rep['total_correct']/z.N,delta_v2=(rep['total_correct']-{'products':693,'companies':393,'music':527,'papers':842}.get(p,0)) if not alt and p in POPS[:4] else None))
   if d not in ('companies','products'):continue
   for e in z.g:
    row=rows[e]
    for k,x,j in zip(z.attrs,row,z.correct(e,row)):
     cells.append(dict(pop=p,policy=z.policy,anchor=e,attr=k,output_hash=digest(json.dumps(x,default=str,ensure_ascii=False).encode()),hit=j,missing=int(x is None)))
   if alt:continue
   m=pd.read_csv(R/'P1_membership.csv');m=m[(m['pop']==p)&(m.anchors==1)]
   proj={};orphan=[]
   for r in m.itertuples():
    v=r.kept.split('|')
    if len(v)>1:proj[next(x for x in v if x in z.g)]=v
   # These two populations have no multi-anchor collisions. Only anchored outputs in this table.
   aligned,_=z.full(proj);c=Counter()
   for a,x in rows.items():
    y=aligned.get(a,zero);c['anchored']+=a not in aligned or x!=y
    for u,v,b,h in zip(x,y,z.correct(a,x),z.correct(a,y)):
     c['DCI']+=u!=v;c['C']+=u!=v and b>=0;c['L']+=b>h;c['G']+=b<h
   c['Sun']=sum((Counter(aligned.values())-Counter(rows.values())).values())
   p1.append(dict(pop=p,N=z.N,before=rep['total_correct'],after=rep['total_correct']-c['L']+c['G'],**c))
 csvout(R/'notebook_cells.csv',cells);csvout(R/'notebook_baseline.csv',audit);csvout(R/'notebook_P1.csv',p1)
 print(*audit,sep='\n')
if __name__=='__main__':main()
