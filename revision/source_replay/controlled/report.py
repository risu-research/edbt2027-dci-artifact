"""Join panels for readers. Recheck multiset by sorted multiplicities on each sample."""
from aggregate import *
def frame(n):return pd.read_csv(R/(n+'.csv'))
def choose(t,pa):
 return t[(t.panel==pa) | ((pa=='notebook') & ~t['pop'].isin(['products','companies']))].copy()
def run():
 a=frame('cells').rename(columns={'attribute':'attr'});a['hit']=a.hit.fillna(-1).astype(int)
 b=frame('notebook_cells')
 ab=a.merge(b,how='left',on=['pop','policy','anchor','attr'],suffixes=('_export','_notebook'),validate='one_to_one')
 assert ab.hit_notebook.isna().equals(~ab['pop'].isin(['products','companies']))
 for k in ['hit','output_hash']:ab[k+'_notebook']=ab[k+'_notebook'].fillna(ab[k+'_export'])
 ab.hit_notebook=ab.hit_notebook.astype(int)
 ab['same_output']=ab.output_hash_export==ab.output_hash_notebook;ab['same_hit']=ab.hit_export==ab.hit_notebook
 ab=ab.drop(columns=['missing']).rename(columns={'error':'export_diagnosis'})
 assert (ab.graded==(ab.hit_notebook>=0)).all()
 save(ab,'baseline_join.csv.gz')
 m=frame('notebook_baseline');x=ab.groupby(['pop','policy']).hit_notebook.agg(lambda s:sum(s==1))
 assert all(x[r.pop,r.policy]==r.correct for r in m.itertuples())
 assert (~ab.same_output).sum()==len(frame('ids_cells'))+len(frame('alias_cells'))
 print('PASS joined cell ledgers',len(ab),'canonical differences',sum(~ab.same_output))
 # Independent multiplicity identity using integer row classes, including duplicates.
 t=pd.read_csv(R/'cases_scored.csv.gz');cases=pd.read_csv(P/'cases.csv')
 count=0
 for key,e in all_edges():
  n=int(e.n.iloc[0]);a=np.zeros((n,n,2),int);a[e.i,e.j]=e[['old','new']].values
  g=t
  for label,val in zip(COL,key):g=g[g[label]==val]
  orders=g.merge(cases,on=['pop','arm','stream','k','id'],validate='one_to_one')
  assert len(orders)==len(g)
  for k,r in orders.groupby('k'):
   x=np.array([list(map(int,c.split())) for c in r.cycle]);v=a[x,np.roll(x,-1,axis=1)]
   u,w=v[:,:,0],v[:,:,1]
   # Assign each new copy to an old copy if one exists. Count residuals.
   hits=(w[:,:,None]==u[:,None,:]).sum(axis=2)
   ordinal=np.tril(w[:,:,None]==w[:,None,:]).sum(axis=2)
   assert np.array_equal((ordinal>hits).sum(1),r.Sun) and np.array_equal((u!=w).sum(1),r.anchored)
   count+=len(r)
 assert count==len(t);print('PASS independent multiset matching and anchor indicators',count)
 out=[];out2=[]
 for pa in ['export','notebook']:
  a=choose(frame('extremes'),pa)
  for p,g in a.groupby('pop'):
   h=g.pivot(index='k',columns='side',values='acc')
   for k,v in h.iterrows():out.append(dict(panel=pa,pop=p,k=k,gap_pp=100*(v.lo-v.hi)))
  for p,g in choose(frame('pooled'),pa).groupby('pop'):
   q=g[(g.arm=='main')&(g.source==MAIN[p])&(g.policy=='base')&(g.stream=='random')].iloc[0]
   z={m:q[m] for m in ['draws','C0','negative','N','DCI','C','L','G','K','W','mean_damage','L_C_pool','G_C_pool','net_C_pool','L_C_mean','G_C_mean','net_C_mean','Sun_diff']}
   z['C_over_D']=q.C/q.DCI
   c=choose(frame('correlations'),pa);c=c[(c['pop']==p)&(c.arm=='main')&(c.source==MAIN[p])&(c.policy=='base')&(c.stream=='random')]
   assert len(c)==6
   for name in ['Sun','anchored','DCI','C']:
    z[name+'_rho_mean']=c[name].mean();z[name+'_defined']=c[name].count()
   out2.append(dict(panel=pa,pop=p,**z))
 save(out,'extreme_gaps');save(out2,'domain_summary')
 for pa,g in pd.DataFrame(out).query('pop!="music_positive_expanded"').groupby('panel'):
  y=g.gap_pp;print(pa,len(y),sum(y>0),sum(y==0),sum(y<0),y.mean(),y.max())
 for pair in frame('maps_full').groupby(['pop','mode']):
  (p,mode),obs=pair
  if mode!='map':continue
  cells=frame('maps_cells');q=cells[(cells['pop']==p)&(cells['mode']==mode)]
  assert len(q)==2*obs.DCI.iloc[0] and (q.groupby(['anchor','attr']).size()==2).all()
  assert (q.old_hash!=q.new_hash).all()
  assert obs.net.iloc[0]!=obs.net.iloc[1] and obs.C.nunique()==1
 print('PASS full map witnesses')
if __name__=='__main__':run()
