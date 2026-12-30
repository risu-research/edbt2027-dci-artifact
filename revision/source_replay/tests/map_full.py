"""Verify stronger exploratory pairs independently using full PyDI and MaDI scoring."""
from ids import *
import zipfile
def main():
 cases=pd.read_csv(R/'maps.csv');recs=[];cells=[]
 for p in ['companies','products']:
  s=Raw(False) if p=='products' else Study(p);s.initgold()
  if p=='companies':
   path=next(Path(sys.argv[1]).glob('MaDI-Bench-6b2b43d8116b2dd36fc9a83c249d295941af069e.zip'))
   raw=zipfile.ZipFile(path).read(path.stem+'/use cases/companies/base/input/data/dbpedia.csv')
   assert digest(raw)=='c3e154fdd068d939b1724b57b4b2cd84b157a977a532646004a206cd2b418a37'
   names={r['entity_uri']:r['keypeople_name'] or None for r in csv.DictReader(raw.decode().splitlines())}
   df=s.frames[1];df['keypeople']=df.id.map(names)
   for x in df.id:s.records[x]['keypeople']=names[x]
  anchors=eligible(p);source=ap.MOVED[p];base,rep=s.fulltest(s.g)
  for row in cases[(cases['pop']==p)&(cases.panel=='notebook')].itertuples():
   masks=[];participants=[]
   for tag,ids,net in [('min',row.cycle_min,row.min_net),('max',row.cycle_max,row.max_net)]:
    order=[anchors[int(x)] for x in ids.split()];g=move(s.g,order,source,p);changed,new=s.fulltest(g);participants.append(set(order))
    compare=sensitivity(base,changed)
    assert (compare.dci,compare.anchored_changed_records,compare.sun_multiset_added_records)==(row.DCI,row.anchored,row.Sun)
    mask=set();L=G=C=0
    for e in s.g:
     u=base[e];v=changed[e]
     for k,b,h,x,y in zip(s.attrs,u,v,s.correct(e,u),s.correct(e,v)):
      if b==h:continue
      mask.add((e,k));L+=int(x>y);G+=int(x<y);C+=int(x>=0)
      cells.append(dict(pop=p,mode=row.mode,example=tag,anchor=e,attr=k,before=x,after=y,old_hash=digest(repr(b).encode()),new_hash=digest(repr(h).encode())))
    assert net==L-G==rep['total_correct']-new['total_correct'] and C==row.C
    masks.append(mask)
    recs.append(dict(pop=p,mode=row.mode,example=tag,cycle=ids,DCI=len(mask),C=C,Sun=row.Sun,anchored=row.anchored,L=L,G=G,net=net,after=new['total_correct'],**struct(s.g,g)))
   assert participants[0]==participants[1]
   assert Counter(k for e,k in masks[0])==Counter(k for e,k in masks[1])
   assert row.mode!='map' or masks[0]==masks[1]
   print('PASS full engine and strict scorer',p,row.mode,'matched participants and exposure',row.min_net,row.max_net)
 csvout(R/'maps_full.csv',recs);csvout(R/'maps_cells.csv',cells)
if __name__=='__main__':main()
