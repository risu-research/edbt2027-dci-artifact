from aggregate import *
def run():
 x=pd.read_csv(R/'cases_scored.csv.gz')
 main=x[(x.policy=='base')&(x.arm=='main')&(x.source==x['pop'].map(MAIN))]
 out=[];ex=[];controls=[]
 for (panel,p,k),g in main.groupby(['panel','pop','k']):
  a=g[g.stream=='similar'].set_index('id')
  if len(a):
   for other in ['unrestricted','rewire']:
    b=g[g.stream==other].set_index('id')
    if len(b)==0:continue
    assert a.index.equals(b.index)
    diff=a.net-b.net
    row=dict(panel=panel,pop=p,k=k,control=other,n=len(a),less=sum(diff<0),tie=sum(diff==0),more=sum(diff>0))
    for m in ['meansim','DCI','Sun','anchored','C','L','G','net','damage']:
     row[m+'_similar']=a[m].mean();row[m+'_control']=b[m].mean();row[m+'_delta']=(a[m]-b[m]).mean()
    controls.append(row)
  if panel=='export' and p in ('products','companies'):
   b=main[(main.panel=='notebook')&(main['pop']==p)&(main.k==k)&(main.stream=='random')].set_index('id')
   a=g[g.stream=='random'].set_index('id')
   if not len(b):continue
   assert a.index.equals(b.index)
   row=dict(pop=p,k=k,n=len(b),different_count=(a.DCI!=b.DCI).sum(),different_net=(a.net!=b.net).sum(),dci_rank=corr(a.DCI,b.DCI),damage_rank=corr(a.net,b.net))
   for m in ['DCI','C','net','damage']:
    d=b[m]-a[m];row[m+'_delta']=d.mean();row[m+'_MC95_half']=ci(d)
   out.append(row)
 save(out,'representation');save(controls,'realism')
 stream=pd.read_csv(P/'cases.csv');rows=[]
 for (p,k,mode),g in stream[stream.stream.isin(['similar','rewire','unrestricted'])].groupby(['pop','k','stream']):
  m=pd.read_csv(P/'graph.csv');m=m[(m['pop']==p)&(m.arm=='main')].pivot(index='donor',columns='dest',values='sim').values
  a=np.array([list(map(int,c.split())) for c in g.cycle]);s=m[a,np.roll(a,-1,axis=1)]
  assert np.allclose(s.mean(1),g.meansim) and (mode!='similar' or s.min()>=.5)
  rows.append(dict(pop=p,k=k,stream=mode,cycles=len(a),anchors=len(np.unique(a)),mean=s.mean(),minimum=s.min(),q10=np.quantile(s,.1),median=np.median(s),q90=np.quantile(s,.9),maximum=s.max(),fraction_passing=(s>=.5).mean()))
 save(rows,'similarity')
 t=pd.read_csv(R/'transitions.csv');t=t[t.stream=='random'];d=t.groupby(COL+['attr','rule'])[['opportunities','DCI','C','L','G','K','W']].sum().reset_index()
 d['net']=d.L-d.G;d['yield']=d.net/d.C.replace(0,np.nan);d['mask_fraction']=d.C/d.DCI.replace(0,np.nan);save(d,'attr_total')
 z=t.groupby(COL+['rule'])[['opportunities','DCI','C','L','G','K','W']].sum().reset_index()
 z['net']=z.L-z.G;z['yield']=z.net/z.C.replace(0,np.nan);save(z,'rule_total')
 # Exact event attribution on uniform random directed assignments, not a sample of independent edges.
 typ=[]
 for key,edges in all_edges():
  if key[2]!='main' or key[3]!='base' or key[4]!=MAIN[key[1]]:continue
  for m in ['DCI','C','net','entry','exit','replace','supported']:
   typ.append(dict(**dict(zip(COL,key)),quantity=m,per_move=edges[m].mean(),zero_fraction=(edges[m]==0).mean()))
 save(typ,'edge_means')
if __name__=='__main__':run()
