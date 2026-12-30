from ids import *
import zipfile
def main():
 records=[];cells=[]
 cases=pd.read_csv(P/'cases.csv');same=pd.read_csv(R/'same_set_witness.csv')
 for p in ['companies','products']:
  s=Raw(False) if p=='products' else Study(p);s.initgold()
  if p=='companies':
   path=next(Path(sys.argv[1]).glob('MaDI-Bench-6b2b43d8116b2dd36fc9a83c249d295941af069e.zip'))
   raw=zipfile.ZipFile(path).read(path.stem+'/use cases/companies/base/input/data/dbpedia.csv')
   names={r['entity_uri']:r['keypeople_name'] or None for r in csv.DictReader(raw.decode().splitlines())}
   df=s.frames[1];df['keypeople']=df.id.map(names)
   for x in df.id:s.records[x]['keypeople']=names[x]
  anchors=eligible(p);source=ap.MOVED[p];base,rep=s.fulltest(s.g)
  rec=same[(same['pop']==p)&(same.panel=='notebook')].iloc[0];orders={s1:rec['cycle_'+s1] for s1 in ('min','max')}
  if p=='companies':
   for i in [184,102]:orders[str(i)]=cases.query("pop=='companies' & arm=='main' & k==10 & stream=='random' & id==@i").cycle.iloc[0]
  for tag,ids in orders.items():
   order=[anchors[int(x)] for x in ids.split()];g=move(s.g,order,source,p);changed,new=s.fulltest(g)
   compare=sensitivity(base,changed);B={};H={};bb={};aa={};grades=set()
   for e in s.g:
    u=base[e];v=changed[e]
    for k,b,h,x,y in zip(s.attrs,u,v,s.correct(e,u),s.correct(e,v)):
     B[e,k]=b;H[e,k]=h
     if x>=0:grades.add((e,k));bb[e,k]=bool(x);aa[e,k]=bool(y)
     if b!=h:cells.append(dict(pop=p,example=tag,anchor=e,attr=k,before=x,after=y))
   t=score_transitions(B,H,grades,bb,aa);net=rep['total_correct']-new['total_correct']
   assert abs(net/s.N-t['signed_damage'])<1e-12
   if tag in ['min','max']:assert net==rec[tag+'_net'] and compare.dci==rec.DCI and t['changed_graded_cells']==rec.C and compare.anchored_changed_records==rec.anchored and compare.sun_multiset_added_records==rec.Sun
   else:assert net==(-3 if tag=='184' else 5)
   records.append(dict(pop=p,example=tag,cycle=ids,**vars(compare),**t,net=net,**struct(s.g,g)))
 csvout(R/'witness_full.csv',records);csvout(R/'witness_cells.csv',cells)
 print('PASS pinned engine and MaDI strict scorer, original impact tests on',len(records),'witnesses')
if __name__=='__main__':main()
