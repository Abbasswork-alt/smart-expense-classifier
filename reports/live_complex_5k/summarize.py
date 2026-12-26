"""Summarize paired live runs only after all 70,000 responses are present."""
import csv
from collections import Counter
from pathlib import Path

from evaluate import modes, ports

root = Path(__file__).resolve().parent
totals = []
by_port = {}
ids = None
breakdown = []
for port in ports:
    for mode in modes:
        with (root/f"{port}_{mode}.csv").open(encoding="utf8", newline="") as f:
            rows = list(csv.DictReader(f))
        current_ids = [r["id"] for r in rows]
        assert len(set(current_ids)) == len(rows) == 5000
        if ids is None:
            ids = current_ids
        assert ids == current_ids
        by_port[port,mode] = [r["prediction"] for r in rows]
        complete = sum(int(r["complete"]) for r in rows)
        categories = sum(int(r["categories"]) for r in rows)
        errors = sum(r["status"] != "200" for r in rows)
        totals.append((port,mode,complete,categories,errors))
        for field in ("language","scenario"):
            for group in sorted({r[field] for r in rows}):
                selected = [r for r in rows if r[field] == group]
                breakdown.append((port,mode,field,group,len(selected),sum(int(r["complete"]) for r in selected),sum(int(r["categories"]) for r in selected)))
for name,header,values in (
    ("ranking",["port","mode","complete_of_5000","categories_of_5000","http_errors"],sorted(totals,key=lambda r:(r[0],-r[2],-r[3]))),
    ("breakdown",["port","mode","group_type","group","notes","complete","categories"],breakdown),
    ("port_agreement",["mode","equal_predictions_of_5000"],[(m,sum(a==b for a,b in zip(by_port[ports[0],m],by_port[ports[1],m]))) for m in modes])
):
    with (root/f"{name}.csv").open("w",newline="",encoding="utf8") as f:
        writer = csv.writer(f)
        writer.writerow(header)
        writer.writerows(values)
