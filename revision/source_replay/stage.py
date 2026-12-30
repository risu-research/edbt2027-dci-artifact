"""Stage pinned upstream member bytes from locally downloaded public archives."""
from pathlib import Path
import argparse,csv,hashlib,zipfile,shutil
ROOT=Path(__file__).resolve().parent
EXTRA='use cases/companies/base/input/data/dbpedia.csv'
EXTRA_SHA='c3e154fdd068d939b1724b57b4b2cd84b157a977a532646004a206cd2b418a37'
def sha(b):return hashlib.sha256(b).hexdigest()
def require(ok,msg):
    if not ok:raise ValueError(msg)
def stage(public,work):
    require(not work.exists(),'Choose a fresh work directory.')
    receipts=list(csv.DictReader((ROOT/'upstream/members.csv').open()))
    sources=list(csv.DictReader((ROOT/'upstream/archives.csv').open()))
    keys={'MaDI-Bench':'madi','PyDI':'pydi'}
    # The extra DBpedia field source is pinned in the original full-engine witness.
    extra=EXTRA
    extra_sha=EXTRA_SHA
    for s in sources:
        require((public/s['archive']).is_file(),f"Download {s['source']} to {public/s['archive']}")
    for s in sources:
        archive=public/s['archive'];key=keys[s['repository']]
        with archive.open('rb') as f:outer=hashlib.file_digest(f,'sha256').hexdigest()
        require(outer==s['sha256'],f"Archive SHA-256 mismatch: {archive.name}")
        with zipfile.ZipFile(archive) as z:
            require(z.comment.decode()==s['commit'] and z.testzip() is None,archive.name)
            names=z.namelist()
            require(len(names)==len(set(names)),archive.name+' duplicate names')
            subset=[r for r in receipts if r['path'].startswith(key+'/')]
            for r in subset:
                rel=r['path'].split('/',1)[1]
                require('..' not in Path(rel).parts and not Path(rel).is_absolute(),rel)
                b=z.read(archive.stem+'/'+rel)
                require(len(b)==int(r['bytes']) and sha(b)==r['sha256'],rel)
                require(hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==r['git_blob'],rel+' blob')
            if key=='madi':require(sha(z.read(archive.stem+'/'+extra))==extra_sha,extra)
            print('PASS',archive.name,len(subset),'members')
    # Write only after both sources pass validation.
    core=work/'inherited'
    for d in ['results','protocols','sources','scratch']: (core/d).mkdir(parents=True)
    for d in ['results','protocols','src']: (work/d).mkdir()
    for group,dest in [('controlled',core/'src'),('helpers',core/'helpers'),('tests',core/'tests'),('matcher',work/'src')]:
        shutil.copytree(ROOT/group,dest,dirs_exist_ok=True)
    shutil.copyfile(ROOT/'upstream/members.csv',core/'sources/upstream.csv')
    for s in sources:
        key=keys[s['repository']];archive=public/s['archive']
        with zipfile.ZipFile(archive) as z:
            for r in receipts:
                if not r['path'].startswith(key+'/'):continue
                rel=r['path'].split('/',1)[1];p=core/'scratch'/r['path']
                p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(z.read(archive.stem+'/'+rel))
    print('Source staging complete:',len(receipts),'pinned members')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('public',type=Path);p.add_argument('work',type=Path)
    a=p.parse_args();stage(a.public.resolve(),a.work.resolve())
