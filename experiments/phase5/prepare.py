"""Stream verified releases, stratify by source, language and category."""
from pathlib import Path
from collections import Counter,defaultdict
import csv,json,hashlib,random,platform,subprocess,psutil,shutil,re
from src.text_processing import clean_text

out=Path('data/scaled/phase5')
out.mkdir(exist_ok=True,parents=True)
reports=Path('reports/phase5')
reports.mkdir(exist_ok=True,parents=True)
r=random.Random(525)
stats=dict(cpu=platform.processor(),threads=psutil.cpu_count(),ram=psutil.virtual_memory().total,
           available=psutil.virtual_memory().available,disk_free=shutil.disk_usage('.').free)
try:
    stats['gpu']=subprocess.check_output(['nvidia-smi','--query-gpu=name,memory.total,driver_version','--format=csv']).decode()
except OSError:
    stats['gpu']=None
buckets=defaultdict(list)
counts=Counter()
notes=Counter()
concepts={}
for version,folder in [('v2','lebanon_v2'),('v3','conversations_v3')]:
    base=out.parent/folder
    meta=json.loads((base/'manifest.json').read_text())
    for lang in ['english','arabic','mixed']:
        path=base/(lang+('.csv' if version=='v2' else '.jsonl'))
        with path.open('rb') as f:
            assert hashlib.file_digest(f,'sha256').hexdigest()==meta['files'][lang]['sha256']
        with path.open(encoding='utf-8-sig',newline='') as f:
            rows=csv.reader(f) if version=='v2' else f
            if version=='v2':
                next(rows)
            for row in rows:
                if version=='v2':
                    split=row[5]
                    source=row[0]
                    text=row[1]
                    events=json.loads(row[12])
                else:
                    note=json.loads(row)
                    split=note['split']
                    source=note['record_id']
                    text=note['description']
                    events=[(e['concept_id'],e['start'],e['end']) for e in note['expenses']]
                notes[version+'/'+lang+'/'+split]+=1
                for cid,a,b in events:
                    assert 0<=a<b<=len(text) and concepts.setdefault(cid,split)==split
                    if split=='test':
                        continue
                    label=cid.split(':')[0].title()
                    key=(split,version,lang,label)
                    counts[key]+=1
                    cap=330 if split=='train' else 75
                    idx=r.randrange(counts[key])
                    if idx<cap:
                        ex=[text[a:b],label,lang,version,source]
                        if len(buckets[key])<cap:
                            buckets[key].append(ex)
                        else:
                            buckets[key][idx]=ex
        print(version,lang,flush=True)
assert sum(notes.values())==3600000
seen=set()
for split,n in [('train',10000),('validation',2100)]:
    groups=[]
    for k,rows in sorted(buckets.items()):
        if k[0]==split:
            r.shuffle(rows)
            groups.append(rows)
    assert len(groups)==42
    data=[]
    for i in range(n):
        pool=groups[i%len(groups)]
        while True:
            ex=pool.pop()
            norm=clean_text(ex[0])
            if norm not in seen:
                seen.add(norm)
                data.append(ex)
                break
    r.shuffle(data)
    (out/(split+'.json')).write_text(json.dumps(data,ensure_ascii=False),encoding='utf8')
    stats[split]=dict(samples=n,words=len(set(w for x,*_ in data for w in clean_text(x).split())),
                      groups=Counter('/'.join(x[1:4]) for x in data))
stats.update(source_notes=notes,eligible_events={'/'.join(k):v for k,v in counts.items()},concepts=len(concepts))
(reports/'audit.json').write_text(json.dumps(stats,indent=2))
