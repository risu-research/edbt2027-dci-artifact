"""Extract the minimum key map needed for attribution. No reference values or source fields."""
from pathlib import Path
import csv,json
from collections import Counter
import audit_populations as ap
groups=json.loads(Path('scratch/audit/membership.json').read_text())
rows=[];seen=set()
for p in ('products','companies','music','papers','music_positive_expanded'):
 d=p.split('_')[0];owners={}
 for a,ids in groups[p].items():
  assert a in ids
  for x in sorted(ids):
   assert x not in owners
   owners[x]=a;seen.add((d,x))
   rows.append([p,a,ap.source(d,x),x,int(x==a)])
 print(p,len(groups[p]),len(owners))
assert len(seen)==1153
with open('sources/retained_membership.csv','w',newline='') as f:
 w=csv.writer(f);w.writerow(['pop','anchor','source','record','is_anchor']);w.writerows(rows)
print('PASS',len(seen),'distinct domain-record keys')
