"""Independently re-read every CSV and check release invariants."""
from experiments.build_lebanon import OUT,catalog,LANGUAGES,SPLITS,CATEGORIES,SOURCE
from src.text_processing import clean_text
from src.scenario_generation import digest
from collections import Counter
import argparse,csv,hashlib,json,re,sys,subprocess
from pathlib import Path

def check(ok,detail):
    if not ok:
        raise ValueError(detail)

def audit(root,lang,m):
    by_id = {c['concept_id']:c for c in catalog()}
    path = root/(lang+'.csv')
    with path.open('rb') as f:
        check(hashlib.file_digest(f,'sha256').hexdigest()==m['files'][lang]['sha256'],path)
    keys = set((root/'prior.txt').read_text().splitlines())
    check(len(keys)==326168,'prior index')
    styles,labels,counts,concepts,lengths = (Counter() for _ in range(5))
    vocab = set()
    noise = 0
    ar = re.compile('[ء-ي]')
    en = re.compile('[a-zA-Z]')
    with path.open(encoding='utf-8-sig',newline='') as f:
        for row in csv.DictReader(f):
            text = row['description']
            norm = clean_text(text)
            key = digest(norm,32)
            check(key not in keys and row['record_id']=='lb2-'+key,row)
            keys.add(key)
            check((bool(ar.search(norm)),bool(en.search(norm)))==(lang!='english',lang!='arabic'),row)
            check(row['origin']=='synthetic' and row['language']==lang and row['source']==SOURCE[lang],row)
            split = row['split']
            events = json.loads(row['events'])
            n = len(events)
            check(n==int(row['event_count']) and 1<=n<=4,row)
            cats = []
            end = -1
            for cid,a,b in events:
                c = by_id[cid]
                check(c['split']==split and end<a<b<=len(text) and text[a:b].strip(),row)
                end=b
                cats.append(c['category'])
                concepts[cid]+=1
            check(events[0][1]==0 and end==len(text),row)
            check(sorted(set(cats))==json.loads(row['categories']) and len(set(cats))==n,row)
            check(row['target_category']==(cats[0] if n==1 else ''),row)
            if n==1:
                labels[split+'/'+cats[0]]+=1
            counts[split+':'+str(n)]+=1
            styles[row['style']]+=1
            noise+=bool(row['noise'])
            words = text.split()
            lengths['1-5' if len(words)<=5 else '6-15' if len(words)<=15 else '16+']+=1
            vocab.update(norm.split())
    for s,pct in zip(SPLITS,(80,10,10)):
        for n,w in enumerate((80,12,6,2),1):
            check(counts[s+':'+str(n)]==m['per_language']*pct*w//10000,counts)
        totals = [labels[s+'/'+k] for k in CATEGORIES]
        check(max(totals)-min(totals)<=1,labels)
    check(set(concepts)==set(by_id),lang)
    return dict(rows=sum(counts.values()),styles=styles,single_labels=labels,counts=counts,
                concepts=len(concepts),lengths=lengths,spelling_changes=noise,
                normalized_tokens_including_typos=len(vocab))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--output',type=Path,default=OUT)
    p.add_argument('--worker',choices=LANGUAGES)
    args=p.parse_args()
    root=args.output
    m=json.loads((root/'manifest.json').read_text())
    if args.worker:
        result=audit(root,args.worker,m)
        (root/(args.worker+'_audit.json')).write_text(json.dumps(result,indent=2))
    else:
        jobs=[subprocess.Popen([sys.executable,'-m','experiments.audit_lebanon','--output',str(root),'--worker',l]) for l in LANGUAGES]
        check(not any([j.wait() for j in jobs]),'audit failed')
        print('Passed',3*m['per_language'])
