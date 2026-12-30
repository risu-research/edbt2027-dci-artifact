from edges import *
import zipfile
def main():
 path=next(Path(sys.argv[1]).glob('MaDI-Bench-6b2b43d8116b2dd36fc9a83c249d295941af069e.zip'))
 z=zipfile.ZipFile(path);name=path.stem+'/use cases/companies/base/input/data/dbpedia.csv'
 raw=z.read(name);print(name,len(raw),digest(raw))
 names={row['entity_uri']:row['keypeople_name'] or None for row in csv.DictReader(raw.decode().splitlines())}
 tab=pd.read_csv(task('companies')/'output/data_fusion/fused.csv',dtype=str,keep_default_na=False)
 total=diff=0
 for _,row in tab.iterrows():
  xs=[x for x in fg.parse_id_list(row._fusion_sources) if x in names]
  if len(xs)==1:
   total+=1;diff+=names[xs[0]]!=(row.keypeople or None)
 print('P1 one dbpedia record, raw vs exported disagreement',total,diff)
 cells=[];arms1=[];edges=[];checks=[]
 for alt in [False,True]:
  s=Study('companies',alt);s.initgold()
  old,_=s.full(s.g)
  df=s.frames[1];df['keypeople']=df.id.map(names)
  for x in df.id:s.records[x]['keypeople']=names[x]
  now,rep=s.fulltest(s.g)
  print(s.policy,'DBpedia aligned',len(df),'restored correct',rep['total_correct'])
  arms1.append(dict(policy=s.policy,correct=rep['total_correct'],N=s.N))
  for e in s.g:
   for a,x,y,m,n in zip(s.attrs,old[e],now[e],s.correct(e,old[e]),s.correct(e,now[e])):
    if x!=y:
     assert a=='keypeople'
     cells.append(dict(policy=s.policy,anchor=e,attribute=a,before=m,after=n))
  for arm,A,src in arms(s.p):
   for source in src:
    for typ,r in build(s,A,source):
     (checks if typ=='parity' else edges).append(dict(arm=arm,**r))
 csvout(R/'alias_cells.csv',cells);csvout(R/'alias_baseline.csv',arms1);csvout(R/'alias_checks.csv',checks)
 pd.DataFrame(edges).to_csv(R/'alias_edges.csv.gz',index=False,compression={'method':'gzip','mtime':0})
if __name__=='__main__':main()
