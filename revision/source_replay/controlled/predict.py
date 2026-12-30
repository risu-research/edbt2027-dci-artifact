"""Only disjoint streams are read. Count coefficients and test error on raw signed cells."""
from aggregate import *
proxies=['k','nonnull','disagree','unique','candidate']
record=['Sun','anchored'];direction=['entry','exit','replace','supported']
spec={'structure':['k'],'Sun':['Sun'],'anchored':['anchored'],'records':record,'count_rate':['DCI'],'count':['DCI'],'records_count':record+['DCI'],'content':proxies,'content_records':proxies+record,'full':proxies+record+['DCI'],'direction':['entry','exit','replace'],'support':direction,'full_support':proxies+record+direction}
def fit(train,test,cols,rate):
 x=train[cols].values.astype(float);z=test[cols].values.astype(float);y=train.net.values
 if rate:
  coef=np.array([y.sum()/x.sum() if x.sum() else 0.]);inter=0
 else:
  mu=x.mean(0);sd=x.std(0);sd[sd<1e-12]=1
  coef=np.linalg.lstsq((x-mu)/sd,y-y.mean(),rcond=1e-10)[0]/sd;inter=y.mean()-mu@coef
 return z@coef+inter,dict(zip(['intercept']+cols,[inter,*coef]))
def pieces():
 data=pd.read_csv(R/'cases_scored.csv.gz');data=data[data.stream.isin(['train','test'])].copy()
 for t in ['export','notebook']:
  x=pd.concat([data[data.panel==t],data[(data.panel=='export')&~data['pop'].isin(['products','companies'])]]) if t=='notebook' else data[data.panel==t]
  for p,g in x.groupby('pop'):
   yield t,'within',p,g[g.stream=='train'],g[g.stream=='test']
   if p!='music_positive_expanded':yield t,'transfer',p,x[(x.stream=='train')&~x['pop'].isin([p,'music_positive_expanded'])],g[g.stream=='test']
def main():
 a=pd.read_csv(P/'anchors.csv');a=a[a.arm=='main'];cases=pd.read_csv(P/'cases.csv')
 for (p,mode),g in cases[cases.stream.isin(['train','test'])].groupby(['pop','stream']):
  ids=set(a[(a['pop']==p)&(a.split==mode)]['index'])
  assert all(set(map(int,s.split()))<=ids for s in g.cycle)
  print(p,mode,len(ids),len(g),'disjoint PASS')
 pred=[];err=[];coeff=[];diff=[]
 for panel,split,p,tr,te in pieces():
  ref=dict(panel=panel,split=split,pop=p)
  frame=te[['k','id','net','N']].copy();frame=frame.assign(**ref)
  models=dict(spec)
  if split=='within':
   fields=[f'a{i}' for i in range(24) if te[f'a{i}'].notna().all()]
   models['attributes']=fields;models['attributes_support']=fields+['entry','exit','supported']
  for model,cols in models.items():
   frame[model],coef=fit(tr,te,cols,model=='count_rate')
   coeff.extend(dict(**ref,model=model,feature=k,value=v) for k,v in coef.items())
  pred.append(frame)
  for k,g in [(0,frame),*frame.groupby('k')]:
   y=g.net.to_numpy();den=sum((y-y.mean())**2)
   for m in models:
    v=g[m].to_numpy();e=y-v;se=e**2;abs1=abs(e)
    r=1-se.sum()/den if den else np.nan
    rr=corr(np.round(v,9),y) if k else np.nan
    err.append(dict(**ref,k=k,model=m,n=len(y),MAE=abs1.mean(),MAE_pp=100*abs1.mean()/g.N.iloc[0],RMSE=np.sqrt(se.mean()),R2=r,rho=rr,MAE_MC95_half=ci(abs1) if k else np.nan))
   for m,n in [('records','records_count'),('anchored','records_count'),('Sun','records_count'),('count','records_count'),('content','full'),('content_records','full'),('count','direction'),('count','support'),('full','full_support'),('count','attributes'),('attributes','attributes_support')]:
    if n not in models:continue
    e1=(g[m]-g.net).to_numpy();e2=(g[n]-g.net).to_numpy()
    d=abs(e1)-abs(e2)
    half=ci(d) if k else np.sqrt(sum(ci(v)**2 for v in d.reshape(4,-1)))/4
    diff.append(dict(**ref,k=k,baseline=m,model=n,MAE_improvement=d.mean(),MC95_lo=d.mean()-half,MC95_hi=d.mean()+half,R2_increment=ratio(sum(e1**2-e2**2),den)))
 save(err,'prediction');save(diff,'increment');save(coeff,'coefficients');save(pd.concat(pred),'predictions.csv.gz')
if __name__=='__main__':main()
