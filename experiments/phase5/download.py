"""Resume interrupted public model downloads and verify each LFS digest."""
import hashlib,json,sys,time,urllib.request as http
from pathlib import Path

REPOS={'distil':'distilbert/distilbert-base-multilingual-cased','xlm':'FacebookAI/xlm-roberta-base'}

def fetch(key):
    repo=REPOS[key]
    dest=Path('tmp/phase5weights')/key
    dest.mkdir(exist_ok=True,parents=True)
    info=json.load(http.urlopen('https://huggingface.co/api/models/'+repo+'?blobs=true',timeout=45))
    for f in sorted(info['siblings'],key=lambda x:x['rfilename']=='model.safetensors'):
        name=f['rfilename']
        if name not in ['config.json','tokenizer.json','tokenizer_config.json','model.safetensors']:
            continue
        path=dest/name
        temp=path.with_suffix('.part')
        if not path.exists() or path.stat().st_size!=f['size']:
            url='https://huggingface.co/'+repo+'/resolve/'+info['sha']+'/'+name
            for attempt in range(5):
                pos=temp.stat().st_size if temp.exists() else 0
                if pos==f['size']:
                    break
                print(key,name,pos,'of',f['size'],flush=True)
                request=http.Request(url,headers={'Range':f'bytes={pos}-'} if pos else {})
                try:
                    with http.urlopen(request,timeout=80) as src:
                        if pos and (src.status!=206 or not src.headers.get('Content-Range','').startswith(f'bytes {pos}-')):
                            raise ValueError('Server did not honor resume request')
                        with temp.open('ab') as out:
                            while block:=src.read(65536):
                                out.write(block)
                except OSError as exc:
                    print(type(exc).__name__,flush=True)
                    time.sleep(3)
            if not temp.exists() or temp.stat().st_size!=f['size']:
                raise IOError('Incomplete download for '+name)
            temp.replace(path)
        if 'lfs' in f:
            with path.open('rb') as stream:
                if hashlib.file_digest(stream,'sha256').hexdigest()!=f['lfs']['sha256']:
                    raise ValueError('Invalid weights checksum')
    if not (dest/'model.safetensors').is_file():
        raise IOError('Missing weights')
    (dest/'revision.txt').write_text(info['sha'])

if __name__=='__main__':
    for key in sys.argv[1:] or REPOS:
        fetch(key)
