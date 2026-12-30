from aggregate import *
def run():
 ids=pd.read_csv(P/'cases.csv');reports=[]
 for key,ed in all_edges():
  pa,p,arm,pol,s=key
  if (arm,pol,s)!=('main','base',MAIN[p]):continue
  n=int(ed.n.iloc[0]);w=np.zeros((n,n,5),int);w[ed.i,ed.j]=ed[['DCI','C','net','old','new']].values
  bits=np.zeros((n,n,len(ed['flags'].iloc[0])),int)
  bits[ed.i,ed.j]=(np.array([list(s) for s in ed['flags']])!='.')
  sub=ids[(ids['pop']==p)&(ids.arm=='main')&(ids.stream=='random')&(ids.k==5)]
  for mode in ['fields','map']:
   best=(-1,-1);vary=flip=0;amb=opp=0
   for row in sub.itertuples():
    a=sorted(map(int,row.cycle.split()));x=np.array([(a[0],)+q for q in itertools.permutations(a[1:])])
    j=np.roll(x,-1,axis=1);v=w[x,j];attrs=bits[x,j]
    data={};vary_here=flip_here=0
    for r,t in enumerate(v):
     D,C,y=t[:,:3].sum(0);assert D==attrs[r].sum()
     sun=sum((Counter(t[:,4])-Counter(t[:,3])).values());anc=sum(t[:,3]!=t[:,4])
     changes=attrs[r][np.argsort(j[r])] if mode=='map' else attrs[r].sum(0)
     obs=(anc,sun,D,C,changes.tobytes())
     data.setdefault(obs,[]).append((int(y),' '.join(map(str,x[r]))))
    for h,vs in data.items():
     lo,hi=min(vs),max(vs);sign=int(lo[0]<0<hi[0]);span=hi[0]-lo[0]
     vary_here=max(vary_here,int(span>0));flip_here=max(flip_here,sign)
     amb+=len(vs)*int(span>0);opp+=len(vs)*sign
     if (sign,span)>best:
      best=(sign,span);chosen=dict(panel=pa,pop=p,mode=mode,random_id=row.id,anchored=h[0],Sun=h[1],DCI=h[2],C=h[3],min_net=lo[0],max_net=hi[0],cycle_min=lo[1],cycle_max=hi[1])
    vary+=vary_here;flip+=flip_here
   reports.append(dict(**chosen,sets=len(sub),vary=vary,flip=flip,ambiguous=amb,opposite=opp,wirings=24*len(sub)))
 save(reports,'maps')
 print('PASS full map comparison',len(reports),'population-panel-mode combinations')
if __name__=='__main__':run()
