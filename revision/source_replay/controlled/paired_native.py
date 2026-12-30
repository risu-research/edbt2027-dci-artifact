"""Exact membership controls for normalization and export diagnostics, no fitting."""
from ids import *
def main():
 rows=[];diff=[]
 for p in POPS:
  d=domain(p);fd=task(d)/'output/data_fusion';tab=fs.load_table(next(fd.glob('fused.csv*')))
  if d=='products':tab=fs._products_base_fused_sources(tab)
  lookup={frozenset(fg.parse_id_list(g)):i for i,g in enumerate(tab._fusion_sources)}
  ix={a:lookup[frozenset(g)] for a,g in G[p].items() if frozenset(g) in lookup}
  for version in (['export','notebook'] if d in ('products','companies') else ['export']):
   z=Raw(False) if version=='notebook' and d=='products' else Study(p);z.initgold()
   if version=='notebook' and d=='companies':
    import zipfile
    path=next(Path(sys.argv[1]).glob('MaDI-Bench-6b2b43d8116b2dd36fc9a83c249d295941af069e.zip'))
    raw=zipfile.ZipFile(path).read(path.stem+'/use cases/companies/base/input/data/dbpedia.csv')
    names={r['entity_uri']:r['keypeople_name'] or None for r in csv.DictReader(raw.decode().splitlines())}
    df=z.frames[1];df['keypeople']=df.id.map(names)
   pred,_=z.full(z.g);sub=tab.loc[list(ix.values()),z.attrs].copy()
   if d=='music':sub['tracks']=sub.tracks.map(mh['parse_track_list'])
   actual=z.prep_rows(sub.to_dict('records'));changes=wrong=graded=0
   for a,y in zip(ix,actual):
    x=pred[a];b=z.correct(a,x);c=z.correct(a,y)
    for k,left,right,h,j in zip(z.attrs,x,y,b,c):
     graded+=h>=0
     if left!=right or h!=j:
      changes+=left!=right;wrong+=h!=j
      diff.append(dict(pop=p,panel=version,anchor=a,attr=k,replay=h,release=j,value_changed=int(left!=right),same_as_text=int(str(left)==str(right))))
   rows.append(dict(pop=p,panel=version,exact_groups=len(ix),all_cells=len(ix)*len(z.attrs),canonical_differences=changes,graded=graded,hit_disagreements=wrong))
 savefile=R/'native_exact_groups.csv';csvout(savefile,rows)
 if diff:csvout(R/'native_exact_diff.csv',diff)
 print(*rows,sep='\n')
if __name__=='__main__':main()
