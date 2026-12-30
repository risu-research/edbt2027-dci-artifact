"""Canonical numeric fingerprints with exact nonnumeric cells and row order."""
import csv,gzip,hashlib,json
from decimal import Decimal,ROUND_HALF_EVEN
from pathlib import Path
def canonical(path,columns,digits):
    h=hashlib.sha256();n=0
    op=gzip.open if path.suffix=='.gz' else open
    scale=Decimal(1).scaleb(-digits)
    with op(path,'rt',newline='') as f:
        reader=csv.reader(f);head=next(reader)
        if len(head)!=len(set(head)):raise ValueError('Duplicate columns')
        idx=[head.index(k) for k in columns]
        h.update((json.dumps(head,separators=(',',':'),ensure_ascii=False)+'\n').encode())
        for row in reader:
            if len(row)!=len(head):raise ValueError('Bad row width')
            for i in idx:
                if row[i]:
                    v=Decimal(row[i])
                    if not v.is_finite():raise ValueError('Nonfinite numeric text')
                    v=v.quantize(scale,rounding=ROUND_HALF_EVEN)
                    row[i]=format(v.copy_abs() if v==0 else v,'f')
            h.update((json.dumps(row,separators=(',',':'),ensure_ascii=False)+'\n').encode())
            n+=1
    return n,h.hexdigest()
