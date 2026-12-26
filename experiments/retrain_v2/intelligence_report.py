from .intelligence import ROOT,dataset,names,hashes
import json,csv

def report():
    assert hashes()==json.loads((ROOT/"before.json").read_text())
    assert not json.loads((ROOT/"overlap.json").read_text(encoding="utf8"))
    data=dataset()
    assert len(data)==3063
    scores=[]
    correct={}
    for name in names:
        row=json.loads((ROOT/(name+".json")).read_text())
        m=row["metrics"]
        flags=[([p[0] for p in parts]==gold if uid!="priced" else parts==gold)
             for (_,_,gold,uid),parts in zip(data,row["predictions"],strict=True)]
        assert sum(flags[:3000])==m["all"] and sum(flags[3000:])==m["priced"]
        correct[name]=flags
        scores.append(dict(name=name,accuracy_pct=round(m["all"]/30,2),**m))
    scores.sort(key=lambda r:-r["all"])
    with (ROOT/"ranking.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(scores[0]))
        w.writeheader()
        w.writerows(scores)
    with (ROOT/"cases.csv").open("w",encoding="utf-8-sig",newline="") as f:
        w=csv.writer(f)
        w.writerow(["language","text","expected","id",*names])
        for i,row in enumerate(data):
            w.writerow([*row,*[int(correct[n][i]) for n in names]])
    for name in names:
        a,b=correct[name][:3000],correct["PE"][:3000]
        print(name,"gained/lost vs PE",sum(x and not y for x,y in zip(a,b)),sum(y and not x for x,y in zip(a,b)))
    print((ROOT/"ranking.csv").read_text())

if __name__=="__main__":
    report()
