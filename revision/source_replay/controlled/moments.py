from aggregate import *
def falling(n,k):
 return math.prod(n-i for i in range(k))
def moments(w,k):
 n=len(w);assert n>=4 and 2<=k<=n and not np.any(np.diag(w))
 # Directed pairs of arcs. Opposite, path (either order) or four distinct vertices.
 w=w.astype(float);r=w.sum(1);c=w.sum(0);tot=w.sum();sq=(w*w).sum();opp=(w*w.T).sum()
 chain=2*(r@c-opp)
 distinct=tot**2-r@r-c@c+sq-opp-chain
 p=k/falling(n,2);mu=tot*p
 v=(sq+(opp if k==2 else 0))*p+(chain*k/falling(n,3) if k>=3 else 0)+distinct*(k*max(k-3,0))/falling(n,4)-mu**2
 # Conditional expectation is 1/(k-1) times total unordered within-subset weight.
 u=w+w.T;pair=(u*u).sum()/2;shared=(u.sum(1)**2).sum()-pair*2
 between=sum(t*falling(k,j)/falling(n,j) for j,t in [(2,pair),(3,shared),(4,tot**2-pair-shared)])/(k-1)**2-mu**2
 assert -1e-7<=between<=v+1e-7,(between,v)
 return np.array([mu,v,between,v-between])
def exhaustive(w,k):
 g=[]
 for s in itertools.combinations(range(len(w)),k):
  g.append([sum(w[i,j] for i,j in zip(c,c[1:]+c[:1])) for c in itertools.permutations(s) if c[0]==s[0]])
 x=np.array(g)
 return np.array([x.mean(),x.var(),x.mean(axis=1).var(),x.var(axis=1).mean()])
def test():
 gen=np.random.default_rng(821)
 count=0
 for n in range(4,9):
  for k in range(2,n+1):
   for x in [gen.integers(-5,7,(n,n)),np.arange(n)[:,None]+np.arange(n)[None,:],np.ones((n,n))]:
    np.fill_diagonal(x,0);assert np.allclose(moments(x,k),exhaustive(x,k),atol=1e-8)
    count+=1
 print('EXHAUSTIVE PASS',count,'signed, additive, constant matrices, n=4..8 all k')
def main():
 test();res=[]
 for key,df in all_edges():
  n=df.n.iloc[0];w=np.zeros((3,n,n))
  w[:,df.i,df.j]=df[['DCI','C','net']].values.T
  for k in [2,3,5,10,15,20,25,30]:
   if k>n:continue
   for name,x in zip(['DCI','C'],w[:2]):
    a=moments(x,k);b=moments(w[2],k);cov=(moments(x+w[2],k)-a-b)/2
    vals={}
    for i,m in enumerate(['mean','var','between','within']):
     vals['X_'+m]=a[i];vals['Y_'+m]=b[i]
     if i:
      vals['cov_'+m]=cov[i];vals['r_'+m]=cov[i]/np.sqrt(a[i]*b[i]) if min(a[i],b[i])>1e-9 else None
    res.append(dict(**dict(zip(COL,key)),k=k,exposure=name,**vals,Y_within_fraction=ratio(b[3],b[1]) if b[1]>1e-9 else None,X_within_fraction=ratio(a[3],a[1]) if a[1]>1e-9 else None))
 save(res,'exact')
 data=pd.read_csv(R/'cases_scored.csv.gz');res=[]
 for key,x in data[(data.stream.isin(['random','reverse']))&(data.arm=='main')&(data.policy=='base')].groupby(COL+['k']):
  if key[4]!=MAIN[key[1]]:continue
  a=x[x.stream=='random'].set_index('id');b=x[x.stream=='reverse'].set_index('id');d=a.net-b.net;v=a.DCI-b.DCI
  res.append(dict(**dict(zip(COL+['k'],key)),n=len(d),different=(d!=0).mean(),abs_mean=abs(d).mean(),abs_MC95_half=ci(abs(d)),max_abs=abs(d).max(),max_case=abs(d).idxmax(),direction_agree=((d*v)>0).mean(),opposite=((d*v)<0).mean(),ties=((d*v)==0).mean(),delta_rho=corr(d,v)))
 save(res,'reversal')
if __name__=='__main__':main()
