"""Independent provenance check of both deployed TF-IDF vocabularies and IDF weights."""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd, joblib
from sklearn.base import clone
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.text_processing import clean_text
from src.model_comparison import MAX_DESCRIPTION_LENGTH
out=Path(sys.argv[1]).resolve()/"provenance.json"
if out.exists():raise FileExistsError(out)
f=pd.read_csv(ROOT/"data/unified_expenses.csv",keep_default_na=False)
model=joblib.load(ROOT/"models/unified.joblib")
old=model.named_steps["features"]
new=clone(old).fit(f.loc[f.split.eq("train"),"description"])
vocab={}
for (name,a),(_,b) in zip(old.transformer_list,new.transformer_list):
    same=a.vocabulary_==b.vocabulary_
    vocab[name]=dict(exact_indices=same,features=len(a.vocabulary_),max_idf_delta=float(np.max(abs(a.idf_-b.idf_))) if same else None)
expanded=pd.read_csv(ROOT/"data/scaled/v1/training_unified.csv")
expanded["key"]=expanded.description.map(clean_text)
dup={k:int(g.key.duplicated().sum()) for k,g in expanded.groupby("source")}
from collections import Counter
gaps=Counter()
sizes=Counter()
with (ROOT/"data/scaled/v1/expenses.jsonl").open(encoding="utf8") as handle:
    for line in handle:
        r=json.loads(line)
        if r["split"]=="train":
            for a,b in zip(r["events"],r["events"][1:]):gaps[r["description"][a["end"]:b["start"]]]+=1
        if r["split"]=="validation" and r["event_count"]>1:
            sizes["multi_validation"]+=1
            sizes["too_long_for_http"]+=len(r["description"])>MAX_DESCRIPTION_LENGTH
recorded=json.loads((ROOT/"data/multiple_unified_connectors.json").read_text(encoding="utf8"))
out.write_text(json.dumps(dict(vocabulary=vocab,normalized_duplicates_by_source=dup,connector_train_only_reconstruction=set(recorded)=={k for k,v in gaps.items() if v>=10},length_check=sizes),indent=2),encoding="utf8")
print(out.read_text())

