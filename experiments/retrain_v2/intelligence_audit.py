"""Check the sampled raw texts against the source splits, including the stack development pool."""
import csv,json
from .intelligence_data import ROOT,BASE,LANG
def key(s):
    return " ".join(s.casefold().split())

def audit():
    data=json.loads((ROOT/"test.json").read_text(encoding="utf8"))
    ids={r[3] for r in data}
    assert len(ids)==3000
    priced={key(t) for line in (ROOT/"priced.psv").read_text(encoding="utf-8-sig").splitlines() for t in line.split("|")[1:]}
    notes={key(r[1]) for r in data}
    assert len(priced)==63 and not priced & notes
    collisions=set()
    for lang in LANG:
        with (BASE/(lang+".csv")).open(encoding="utf-8-sig",newline="") as f:
            for r in csv.reader(f):
                if r[5] in ("train","validation"):
                    t=key(r[1])
                    if t in notes or t in priced: collisions.add(t)
    print(len(notes),len(collisions),len(collisions & priced))
    (ROOT/"overlap.json").write_text(json.dumps(sorted(collisions),ensure_ascii=False),encoding="utf8")
if __name__=="__main__":
    audit()
