from pathlib import Path
import csv, hashlib, json, itertools, shutil
from collections import Counter

BASE=Path("data/scaled/lebanon_v2")
OUT=Path("reports/retrain_v2")
TEMP=Path("tmp/retrain_v2")
BACK=Path("models/archive/before_lebanon_v2")
NEW=Path("models/retrain_v2")
LANG=("english","arabic","mixed")
CLASSES=json.loads(Path("reports/scaled_v1_comparison/comparison_metrics.json").read_text(encoding="utf8"))["classes"]


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def prepare():
    OUT.mkdir(parents=True,exist_ok=True)
    TEMP.mkdir(parents=True,exist_ok=True)
    NEW.mkdir(parents=True,exist_ok=True)
    src=Path("models/scaled_v1_candidates")
    if not BACK.exists():
        shutil.copytree(src,BACK)
    hashes={p.name:sha(p) for p in src.iterdir() if p.is_file()}
    assert len(list(BACK.glob("*.joblib")))==13
    assert all(sha(BACK/name)==digest for name,digest in hashes.items())
    (OUT/"backup.json").write_text(json.dumps(hashes,indent=2))
    print("Verified backup",flush=True)
    counts={}
    groups={"train":set(),"validation":set()}
    for lang in LANG:
        with (BASE/(lang+".csv")).open(encoding="utf-8-sig",newline="") as f:
            rows=csv.reader(f)
            next(rows)
            for split,n in [("train",800000),("validation",100000)]:
                c=Counter()
                with (TEMP/(split+"_"+lang+".csv")).open("w",encoding="utf8",newline="") as dest:
                    writer=csv.writer(dest)
                    for r in itertools.islice(rows,n):
                        if r[5]!=split or r[7]!=lang:
                            raise ValueError("Unexpected split or language")
                        events=json.loads(r[12])
                        assert len(events)==int(r[8])>0
                        c["rows"]+=1
                        for concept,a,b in events:
                            cat=concept.split(":")[0].title()
                            groups[split].add(concept)
                            assert 0<=a<b<=len(r[1]) and (len(events)>1 or r[2]==cat)
                            writer.writerow([CLASSES.index(cat),len(events),r[1][a:b]])
                            c["purchases"]+=1
                            c["singles"]+=len(events)==1
                assert c["rows"]==n
                counts[split+"_"+lang]=c
                print(split,lang,c,flush=True)
    assert not groups["train"] & groups["validation"]
    (OUT/"counts.json").write_text(json.dumps(counts,indent=2))


if __name__=="__main__":
    prepare()
