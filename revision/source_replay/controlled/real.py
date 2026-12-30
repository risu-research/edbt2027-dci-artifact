"""Separate P1 projection. Released scores include the entire official test, with official coverage."""
from core import *
import gzip
def main():
 audits=[];project=[];evidence=[];native=[];members=[];bits=[]
 for d in ['products','companies','music','papers']:
  fd=task(d)/'output/data_fusion';p1=next(fd.glob('fused.csv*'))
  if d=='papers':
   with gzip.open(p1) as fp:assert hashlib.file_digest(fp,'sha256').hexdigest()=='0d0454b76a482274b116e03cfd4efafde9a1c2a6d7a1de5dc25fade2b273adf9'
  table=fs.load_table(p1)
  scores=fs.score_fusion(task(d),table);ref=json.load(open(fd/'fusion_scores_v2.json'))['test']
  for m in ['total_correct','total_evaluations','gold_coverage','overall_accuracy_all_gold']:
   native.append(dict(domain=d,metric=m,receipt=ref[m],replay=scores[m],difference=scores[m]-ref[m]))
  print(d,native[-4:],flush=True)
  if d=='products':table=fs._products_base_fused_sources(table)
  groups=[fg.parse_id_list(row) for row in table._fusion_sources];flat=[i for group in groups for i in group]
  print('unique P1 IDs',len(set(flat)),len(flat));assert len(flat)==len(set(flat))
  for p in ([d,'music_positive_expanded'] if d=='music' else [d]):
   z=Study(p);z.initgold();base,_=z.full(z.g);before=sum(z.correct(a,x).count(1) for a,x in base.items());empty=(None,)*len(z.attrs)
   back={x:a for a,v in z.g.items() for x in v}
   sel={i:sorted(set(g)&back.keys()) for i,g in enumerate(groups) if set(g)&back.keys()}
   refby={x:i for i,v in sel.items() for x in v}
   # An absent P1 record has no observed link and is a distinct implicit singleton.
   parts={a:{refby.get(x,'unlinked:'+x) for x in v} for a,v in z.g.items()}
   predlinks={link for g in sel.values() for link in combinations(sorted(g),2)}
   truelinks={link for g in z.g.values() for link in combinations(sorted(g),2)}
   merge=collision=orphan=0;touch=set()
   for i,v in sel.items():
    parents=sorted(set(back[x] for x in v));an=sorted(set(v)&z.g.keys());outside=len(groups[i])-len(v)
    merge+=len(parents)>1;collision+=len(an)>1;orphan+=int(not an and len(v)>1)
    if outside:touch.update(parents)
    members.append(dict(pop=p,row_zero_based=i,kept='|'.join(v),n_outside=outside,n_parents=len(parents),anchors=len(an)))
   audits.append(dict(pop=p,n_records=len(back),no_link=len(set(back)-set(refby)),missing_anchor=len(set(z.g)-set(refby)),split_ref=sum(len(v)>1 for v in parts.values()),merged_pred=merge,multi_anchor=collision,unanchored_multi=orphan,outside_exposure=len(touch),exact_projected=sum(set(sel.get(refby.get(a),[a]))==set(v) for a,v in z.g.items()),TP=len(predlinks&truelinks),FP=len(predlinks-truelinks),FN=len(truelinks-predlinks)))
   for align in ['first','last'] if collision else ['first']:
    projected={};aligned={};orows=[];unanch=[]
    for i,v in sel.items():
     an=sorted(set(v)&z.g.keys())
     if len(v)>1:
      if an:projected[an[0 if align=='first' else -1]]=v
      else:unanch.append(v)
    if projected:aligned,_=z.full(projected)
    # Full engine emits any unassigned records as suppressed singletons.
    if unanch:orows=list(z.full({v[0]:v for v in unanch})[0].values())
    L=G1=C=DCI=anch=K=W=0
    for a in z.g:
     x=base.get(a,empty);y=aligned.get(a,empty)
     ch=sum(l!=r for l,r in zip(x,y));DCI+=ch;anch+=int(x!=y or (a in base)!=(a in aligned))
     bb=z.correct(a,x);aa=z.correct(a,y);l=sum(b>c for b,c in zip(bb,aa));g=sum(b<c for b,c in zip(bb,aa))
     L+=l;G1+=g
     for attr,u,v,b,c in zip(z.attrs,x,y,bb,aa):
      if u==v:assert b==c;continue
      C+=b>=0;K+=b==c==1;W+=b==c==0
      bits.append(dict(pop=p,alignment=align,anchor=a,attribute=attr,before=b,after=c))
     evidence.append(dict(pop=p,alignment=align,anchor=a,p1_index=refby.get(a),parts=len(parts[a]),outside=int(a in touch),retained_count=len(projected.get(a,[])),DCI=ch,L=l,G=g))
    assert C==L+G1+K+W
    bag=Counter(base.values());new=Counter(aligned.values());entire=new+Counter(orows)
    project.append(dict(pop=p,alignment=align,N=z.N,before=before,after=before-L+G1,absent=len(z.g)-len(aligned),DCI=DCI,anchored=anch,Sun_anchored=sum((new-bag).values()),Sun_with_orphans=sum((entire-bag).values()),deleted_with_orphans=sum((bag-entire).values()),C=C,L=L,G=G1,K=K,W=W,damage=(L-G1)/z.N,L_C=L/C if C else None,G_C=G1/C if C else None,net_C=(L-G1)/C if C else None))
 for name,seq in [('native',native),('membership',members),('audit',audits),('impact',project),('anchors',evidence),('cell_changes',bits)]:csvout(R/('P1_'+name+'.csv'),seq)
if __name__=='__main__':main()
