"""Exercise staging with tiny generated ZIP fixtures."""
import csv, hashlib, tempfile, zipfile
from pathlib import Path
import stage
def writecsv(p,fields,rows):
    with p.open('w',newline='') as f:
        w=csv.writer(f);w.writerow(fields);w.writerows(rows)
def main():
    with tempfile.TemporaryDirectory() as t:
        root=Path(t);pub=root/'public';pub.mkdir()
        stage.ROOT=root
        for k in ['upstream','controlled','helpers','tests','matcher']:(root/k).mkdir()
        rows=[];members=[];stage.EXTRA_SHA=stage.sha(b'fixture extra')
        for repo,key in [('PyDI','pydi'),('MaDI-Bench','madi')]:
            rev='a'*40 if key=='pydi' else 'b'*40
            p=pub/f'{repo}-{rev}.zip';raw=(key+' fixture').encode()
            with zipfile.ZipFile(p,'w') as z:
                z.comment=rev.encode();z.writestr(p.stem+'/file.txt',raw)
                if key=='madi':z.writestr(p.stem+'/'+stage.EXTRA,b'fixture extra')
            rows.append([repo,rev,p.name,stage.sha(p.read_bytes()),'fixture'])
            members.append([key+'/file.txt',len(raw),stage.sha(raw),hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()])
        writecsv(root/'upstream/archives.csv',['repository','commit','archive','sha256','source'],rows)
        writecsv(root/'upstream/members.csv',['path','bytes','sha256','git_blob'],members)
        work=root/'work'
        stage.stage(pub,work)
        for key in ['pydi','madi']:
            assert (work/'inherited/scratch'/key/'file.txt').read_bytes()==(key+' fixture').encode()
        target=pub/rows[-1][2];target.write_bytes(b'corrupted')
        try:stage.stage(pub,root/'bad')
        except ValueError as e:assert 'SHA-256 mismatch' in str(e)
        else:raise AssertionError('Corrupt input accepted')
        assert not (root/'bad').exists()
        target.unlink()
        try:stage.stage(pub,root/'missing')
        except ValueError as e:assert 'Download' in str(e)
        else:raise AssertionError('Missing input accepted')
        assert not (root/'missing').exists()
        print('PASS staged fixture, corruption rejection, missing-input rejection')
if __name__=='__main__':main()
