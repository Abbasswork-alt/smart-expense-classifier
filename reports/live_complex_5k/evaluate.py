import csv, hashlib, http.client, json, os, time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

root = Path(__file__).resolve().parent
modes = ("plus","purchases","multiple","phase5","bilingual","learned","semantic")
ports = (8543,8544)
keys = ("category","amount","currency")

def sample():
    notes = []
    for lang, count in zip(("english","arabic","mixed"), (1667,1667,1666)):
        candidates = []
        with Path(f"data/scaled/conversations_v3/{lang}.jsonl").open("rb") as source:
            for line in source:
                if b'"split":"test"' in line:
                    row = json.loads(line)
                    candidates.append(row)
        candidates.sort(key=lambda r: hashlib.sha256(("complex5000v1"+r["record_id"]).encode()).digest())
        notes.extend(candidates[:count])
    assert len({r["description"] for r in notes}) == 5000
    return notes

def run(pair):
    port, mode = pair
    path = root/f"{port}_{mode}.csv"
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=90)
    completed = []
    if path.exists():
        with path.open(encoding="utf8", newline="") as existing:
            completed = [r["id"] for r in csv.DictReader(existing)]
    assert completed == [r["record_id"] for r in notes[:len(completed)]]
    with path.open("a", newline="", encoding="utf8",buffering=1) as f:
        writer = csv.writer(f)
        if f.tell() == 0:
            writer.writerow(("id","language","scenario","count","categories","complete","status","prediction"))
        for row in notes[len(completed):]:
            body = json.dumps({"mode":mode,"description":row["description"]}).encode()
            for attempt in range(15):
                try:
                    conn.request("POST","/api/analyze",body,{"Content-Type":"application/json"})
                    resp = conn.getresponse()
                    result = json.loads(resp.read())
                    status = resp.status
                    if status >= 500 and attempt < 2:
                        continue
                    break
                except (OSError,http.client.HTTPException):
                    conn.close()
                    if attempt == 14: raise
                    time.sleep(3)
            pred = [[r.get(k) for k in keys] for r in result.get("results",[])]
            gold = [[r[k] for k in keys] for r in row["expenses"]]
            ok = status == 200 and result.get("mode")==mode and all(not r.get("error") for r in result["results"])
            writer.writerow((row["record_id"],row["language"],row["scenario"],len(gold),int(ok and [x[0] for x in pred]==[x[0] for x in gold]),int(ok and pred==gold),status,json.dumps(pred)))
            if not ok and status in (400,422,503) and row is notes[0]:
                print(port,mode,result,flush=True)
                break
    conn.close()

if __name__ == "__main__":
    notes = sample()
    with ThreadPoolExecutor(max_workers=14) as pool:
        import sys
        selected = tuple(map(int,sys.argv[1:])) or ports
        list(pool.map(run, ((p,m) for m in modes for p in selected)))
