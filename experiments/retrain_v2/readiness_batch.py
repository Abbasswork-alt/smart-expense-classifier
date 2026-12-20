"""Compare a CSV export to the audited single-note Unified responses."""
import csv
import io
import json
from pathlib import Path
from starlette.testclient import TestClient
from threadpoolctl import threadpool_limits
from app.violet_v3 import app
from .readiness import DEST, sha

def run():
    rows = json.loads((DEST/"unified.json").read_text(encoding="utf8"))[:560]
    data = io.StringIO(newline="")
    writer = csv.writer(data)
    writer.writerow(["id","note","predicted_category"])
    for i,row in enumerate(rows):
        writer.writerow([i,row["note"],"original"])
    with TestClient(app) as client, threadpool_limits(1):
        response = client.post("/api/batch?column=1&mode=unified",content=data.getvalue().encode("utf-8-sig"))
        response.raise_for_status()
        exported = list(csv.DictReader(io.StringIO(response.json()["csv"].lstrip("\ufeff"))))
    assert len(exported)==len(rows)==560
    assert all(r["id"]==str(i) and r["note"]==rows[i]["note"] and r["predicted_category"]=="original"
               for i,r in enumerate(exported))
    policy = json.loads(Path("reports/expense_audit/review_policy.json").read_text())
    assert policy["sha256"]==sha(Path(policy["model"]))
    accepted = [i for i,r in enumerate(exported) if r["review_status"]=="Accepted"]
    summary = dict(rows=len(rows),policy=policy,accepted=len(accepted),
                   accepted_wrong=sum(exported[i]["predicted_category_2"]!=rows[i]["expected"] for i in accepted),
                   correct=sum(r["predicted_category_2"]==v["expected"] for r,v in zip(exported,rows)),
                   matches_single=sum(r["predicted_category_2"]==(v["actual"][0][0] or "") for r,v in zip(exported,rows)))
    (DEST/"batch.json").write_text(json.dumps(summary,indent=2))
    print(summary)


if __name__=="__main__":
    run()
