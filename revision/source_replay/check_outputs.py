"""Compare regenerated outputs with exact or canonical numerical fingerprints."""
import argparse,csv,hashlib
from pathlib import Path
from numeric_receipts import canonical
HERE=Path(__file__).resolve().parent
def main():
    p=argparse.ArgumentParser();p.add_argument('work',type=Path);p.add_argument('stage',choices=['matcher','frozen','fresh','controlled'])
    a=p.parse_args()
    name='controlled_outputs.csv' if a.stage=='controlled' else 'expected_outputs.csv'
    rows=list(csv.DictReader((HERE/'upstream'/name).open()))
    if a.stage!='controlled':rows=[r for r in rows if not r['path'].startswith('inherited/')]
    if a.stage=='frozen':rows=[r for r in rows if r['path']=='protocols/cases.jsonl' or r['path'].startswith('results/')]
    numeric={r['path']:r for r in csv.DictReader((HERE/'upstream/numeric_receipts.csv').open())}
    counts={'PASS':0,'NUMERIC':0,'DIFF':0}
    for r in rows:
        f=a.work/r['path']
        if not f.is_file():raise ValueError(f'Missing output: {r["path"]}')
        b=f.read_bytes()
        exact=len(b)==int(r['bytes']) and hashlib.sha256(b).hexdigest()==r['sha256']
        if exact:status='PASS'
        elif a.stage=='controlled' and r['path'] in numeric:
            q=numeric[r['path']]
            n,h=canonical(f,q['columns'].split('|'),int(q['decimal_places']))
            if n!=int(q['rows']) or h!=q['canonical_sha256']:
                raise ValueError(f'Numerical fingerprint differs: {r["path"]}')
            status='NUMERIC'
        elif a.stage=='fresh' and r['path'] not in ('protocols/blocks.csv','protocols/normalized.csv'):
            status='DIFF'
        else:raise ValueError(f'Output bytes differ: {r["path"]}. Inspect numeric and environment differences.')
        counts[status]+=1;print(status,r['path'])
    print('SUMMARY',counts)
if __name__=='__main__':main()
