"""Screen a proposed authentic holdout and evaluate a reviewed snapshot."""
import argparse
import csv
import difflib
import hashlib
import json
import re
from pathlib import Path
import sqlite3

import pandas as pd
from src.text_processing import clean_text
from src.dataset import CATEGORIES
from experiments.expense_audit import ROOT, OUT, analyze
from src.unified_review import serving_threshold
from experiments.expense_audit import score, rates


def development():
    for path in ["data/unified_expenses.csv","data/everyday_expenses.csv","data/arabic_expenses.csv","data/mixed_expenses.csv","experiments/training_supplement.csv"]:
        with (ROOT/path).open(encoding="utf-8-sig",newline="") as handle:
            for row in csv.DictReader(handle):
                for key,value in row.items():
                    if key in ("description","english","arabic") and value:
                        yield path,value
    with (ROOT/"data/scaled/v1/expenses.jsonl").open(encoding="utf8") as f:
        for line in f:
            row=json.loads(line)
            yield row["record_id"],row["description"]


def screen(rows, folder):
    db=sqlite3.connect(":memory:")
    db.execute("CREATE VIRTUAL TABLE notes USING fts5(ref UNINDEXED, text)")
    db.executemany("INSERT INTO notes VALUES (?,?)",((ref,clean_text(s)) for ref,s in development()))
    hits=[]
    for row in rows.to_dict("records"):
        for key in ["description","overlap_search_translation"]:
            query=clean_text(row[key])
            words=list(dict.fromkeys(query.split()))
            if not words:raise ValueError("Empty overlap query")
            search=" OR ".join('"'+word+'"' for word in words)
            candidates=db.execute("SELECT ref,text FROM notes WHERE notes MATCH ? ORDER BY rank LIMIT 12",(search,)).fetchall()
            # Exact match is checked independently of the retrieval cutoff.
            exact=db.execute("SELECT ref FROM notes WHERE notes MATCH ? AND text=? LIMIT 1",('"'+query+'"',query)).fetchone()
            if exact: raise ValueError(f"Exclude exact duplicate {row['note_id']} from {exact[0]}")
            for ref,text in candidates:
                hits.append(dict(note_id=row["note_id"],query=key,reference=ref,candidate=text,similarity=round(difflib.SequenceMatcher(None,query,text).ratio(),3)))
        db.execute("INSERT INTO notes VALUES (?,?)",("benchmark:"+row["note_id"],clean_text(row["description"])))
    pd.DataFrame(hits).to_csv(folder/"overlap_candidates.csv",index=False)
    db.close()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file",type=Path)
    parser.add_argument("--evaluate-reviewed-sha256")
    parser.add_argument("--output",type=Path,default=OUT,help="Report root; use a temporary directory for synthetic workflow checks.")
    args=parser.parse_args()
    rows=pd.read_csv(args.file,dtype=str,keep_default_na=False)
    required=pd.read_csv(ROOT/"data/benchmark/import_template.csv").columns
    if not len(rows) or not set(required)<=set(rows.columns) or rows[required].apply(lambda s:s.str.strip().eq("").any()).any():
        raise ValueError("Supply completed, redacted benchmark records using the import template.")
    for key in ["note_id","event_group"]:
        if rows[key].duplicated().any(): raise ValueError(f"Repeated {key}: keep one note per event")
    if not set(rows.language)<={"lebanese_arabic","mixed","english"} or not set(rows.expected_category)<=CATEGORIES:
        raise ValueError("Invalid language or project label")
    if (rows.reviewer_a==rows.reviewer_b).any() or not rows.redaction_checked.eq("yes").all():
        raise ValueError("Two distinct reviewers and confirmed redaction required")
    if not (set(rows.reviewer_a_label) | set(rows.reviewer_b_label)) <= CATEGORIES:
        raise ValueError("Invalid reviewer label")
    for text in [*rows.description, *rows.overlap_search_translation]:
        if re.search(r"[\w.+-]+@[\w.-]+\.\w+|https?://|(?<!\w)@\w+|(?:\d[\s().-]*){8,}",text):
            raise ValueError("Remove possible contact details, URLs or long identifiers before screening.")
    if rows.description.map(clean_text).duplicated().any():
        raise ValueError("Exclude duplicates within the benchmark.")
    digest=hashlib.sha256(args.file.read_bytes()).hexdigest()
    folder=args.output/"benchmark_screen"/digest
    folder.mkdir(parents=True,exist_ok=True)
    if args.evaluate_reviewed_sha256 is None:
        screen(rows,folder)
        print("Review overlap_candidates.csv and every note against source/split history. After exclusions rerun screening. Frozen input SHA256:",digest)
        return
    if args.evaluate_reviewed_sha256!=digest or not (folder/"overlap_candidates.csv").is_file():raise ValueError("Screen this exact snapshot and review the overlap report first.")
    rows["source"]=rows.language.map({"lebanese_arabic":"arabic","mixed":"mixed","english":"everyday"})
    rows["target_category"]=rows.expected_category
    analyze(rows,"authentic",output=args.output)
    rates(score(rows),[serving_threshold()]).query("group == 'everyday notes'").to_csv(args.output/"authentic/review.csv",index=False)
    (args.output/"authentic/benchmark_sha256.txt").write_text(digest)


if __name__=="__main__": main()

