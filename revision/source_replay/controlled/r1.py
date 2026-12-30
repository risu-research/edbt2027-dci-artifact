from core import *
hist={'products':[693,708,708],'companies':[393,387,387],'music':[527,524,527],'papers':[842,842,842]}
def struct(g,h):
 def links(t,star):
  return {tuple(sorted((x,y))) for a,v in t.items() for x,y in ([(a,u) for u in v if u!=a] if star else combinations(v,2))}
 out={}
 for star,name in [(True,'AL'),(False,'AP')]:
  b=links(g,star);n=links(h,star);out.update({name+'_edges':len(b),name+'_FP':len(n-b),name+'_FN':len(b-n),name+'_F1':2*len(n&b)/(len(n)+len(b))})
 b={x:set(v) for v in g.values() for x in v};n={x:set(v) for v in h.values() for x in v};assert b.keys()==n.keys()
 prec=sum(len(b[x]&n[x])/len(n[x]) for x in b)/len(b)
 rec=sum(len(b[x]&n[x])/len(b[x]) for x in b)/len(b)
 out['B3_F1']=2*prec*rec/(prec+rec)
 # CEAF_e enumerate every overlap. Identity attains sum of row maxima, a certificate of optimality even with ties.
 score=0
 for a,v in g.items():
  vals={u:2*len(set(v)&set(w))/(len(v)+len(w)) for u,w in h.items()}
  assert vals[a]==max(vals.values());score+=vals[a]
 out['CEAF_e_F1']=2*score/(len(g)+len(h))
 return out
def main():
 sm=[];cells=[];met=[];checks=[]
 for p in POPS:
  d=domain(p);s=ap.MOVED[d];g=G[p];el=eligible(p)
  for k in (2,3,5,10,15,20,25,30):
   res=struct(g,move(g,el[:k],s,d))
   assert res['AL_FN']==res['AL_FP']==k and res['AP_FN']==res['AP_FP']==k*(len(g[el[0]])-1)
   met.append(dict(pop=p,k=k,eligible=len(el),**res))
  for alt in (False,True):
   z=Study(p,alt);z.initgold();print('checking',p,z.policy,flush=True)
   for k in (0,5,30):
    rows,rep=z.fulltest(move(g,el[:k],s,d) if k else g)
    checks.append(dict(pop=p,policy=z.policy,k=k,anchors=len(rows),target_cells=len(rows)*len(z.attrs),strict_correct=rep['total_correct'],test='PASS'))
    if k:continue
    allrows,_=z.full(g,True);assert all(rows[e]==allrows[e] for e in rows)
    histp=hist.get(p,[None]*3);num=rep['total_correct']
    inc=sum(x==1 for e,rr in allrows.items() for x in z.correct(e,rr))
    sm.append(dict(pop=p,policy=z.policy,entities=len(g),records=sum(map(len,g.values())),absent=len(g)-len(rows),correct=num,N=z.N,acc_fixed=num/z.N,include_singletons_correct=inc,upstream_eval=rep['total_evaluations'],upstream_fullN=rep['gold_cells_total'],upstream_all_gold=rep['overall_accuracy_all_gold'],**{f'delta_v{v}':num-x if x and not alt else None for v,x in zip([2,4,5],histp)}))
    print(sm[-1],flush=True)
    for e in g:
     row=rows.get(e,(None,)*len(z.attrs));bits=z.correct(e,row)
     for i,(a,r,x,b) in enumerate(zip(z.attrs,z.labels,row,bits)):
      def short(val):return digest(json.dumps(val,default=str,ensure_ascii=False).encode())
      cells.append(dict(pop=p,policy=z.policy,anchor=e,attribute=a,rule=r,row_present=int(e in rows),graded=int(b!=-1),hit=b if b!=-1 else None,output_hash=short(x),expected_hash=short(canon(z.y[e][a])),error='ungraded' if b==-1 else 'correct' if b else 'absent' if e not in rows else 'missing' if x is None else 'comparator_false',historical_cell='UNAVAILABLE'))
 csvout(R/'baseline.csv',sm);csvout(R/'cells.csv',cells);csvout(R/'structural.csv',met);csvout(R/'parity.csv',checks)
 print('passed',len(checks),'engine / direct resolver comparisons')
if __name__=='__main__':main()
