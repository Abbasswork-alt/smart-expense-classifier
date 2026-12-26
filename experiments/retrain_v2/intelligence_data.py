from pathlib import Path
import hashlib, json, random, csv
from collections import Counter
from .data import BASE, LANG, NEW
ROOT=Path("reports/intelligence_v1")

def hashes():
    files=[NEW/"purchases.joblib",*sorted((NEW/"plus").glob("*.joblib")),
           *map(Path,["src/violet_v3_models.py","src/violet_plus.py","src/plus_parser.py"])]
    return {str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}

def sample():
    # Reproduce the three historical selection streams in plus_raw.py.
    a,b,c,d=[random.Random(s) for s in (1252026,250012,202612257,812991)]
    for lang in LANG:
        wanted={}
        for k,n in enumerate((80000,12000,6000,2000),1):
            old=set(a.sample(range(n),n//100))
            for rng in (b,c):
                old.update(rng.sample([i for i in range(n) if i not in old],n//100))
            wanted[k]=set(d.sample([i for i in range(n) if i not in old],n//100))
        seen=Counter()
        with (BASE/(lang+".csv")).open(encoding="utf-8-sig",newline="") as f:
            for row in csv.reader(f):
                if row[5]!="test": continue
                k=int(row[8])
                pos=seen[k]
                seen[k]+=1
                if pos in wanted[k]:
                    yield [lang,row[1],[e[0].split(":")[0].title() for e in json.loads(row[12])],row[0]]
        print(lang,seen,flush=True)

if __name__=="__main__":
    (ROOT/"before.json").write_text(json.dumps(hashes(),indent=2))
    rows=list(sample())
    assert len(rows)==3000
    (ROOT/"test.json").write_text(json.dumps(rows,ensure_ascii=False),encoding="utf8")
