"""Run at the companion root after verify.py, or pass the output directory of compare.py."""
from pathlib import Path
import sys
import pandas as pd
d=Path(sys.argv[1]) if len(sys.argv)>1 else Path(__file__).resolve().parent/'data'
x=pd.read_csv(d/'models.csv')
x=x[x.system!='cycle']
k=['domain','system','context','emit']
assert x.groupby(k).n.nunique().max()==1
z=x.pivot(index=k,columns='model',values='MAE').reset_index()
for (scope,emit),g in z.groupby(['context','emit']):
 print(scope,'emit',emit,'fits',len(g))
 for u,v in [('Sun','D'),('record','joint'),('availability','availability_D')]:
  diff=g[u]-g[v]
  print(v,'vs',u,'lower',sum(diff>1e-10),'higher',sum(diff< -1e-10),'ties',sum(abs(diff)<=1e-10))
  if len(sys.argv)==1 and scope=='RP' and u=='Sun':
   assert len(g)==11 and sum(diff>1e-10)==[11,5][int(emit)]
 print(g[['domain','system','Sun','D','record','joint','availability','availability_D']].to_string(index=False))
