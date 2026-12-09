"""Run from repository root using python -m experiments.expense_audit."""
import hashlib
import json
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import classification_report, confusion_matrix, ConfusionMatrixDisplay

from src.unified_review import decisions
from src.model_comparison import load_bundle

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports/expense_audit"
OUT.mkdir(exist_ok=True)
MODEL = ROOT / "models/unified.joblib"


def score(frame):
    results = pd.DataFrame(decisions(frame.description.tolist(), 0), columns=["label","confidence","status","reason"])
    return frame.reset_index(drop=True).join(results)


def rates(scored, thresholds):
    records = []
    for group, rows in (("all", scored), ("everyday notes", scored[scored.source != "bank"]), ("bank", scored[scored.source == "bank"])):
        wrong = rows.label != rows.target_category
        for threshold in thresholds:
            flag = rows.confidence.isna() | (rows.confidence < threshold)
            records.append(dict(group=group, threshold=threshold, rows=len(rows), errors=int(wrong.sum()),
                                flagged=int(flag.sum()), caught=int((flag & wrong).sum()),
                                error_capture=(flag & wrong).sum()/wrong.sum() if wrong.any() else None,
                                accepted_accuracy=(~wrong[~flag]).mean()))
    return pd.DataFrame(records)


def analyze(rows, tag=None, output=OUT):
    bundle = load_bundle()
    labels = bundle["classes"]
    rows = score(rows).rename(columns={"label":"Standalone Unified"})
    names = ["Standalone Unified", *bundle["models"]]
    for name, model in bundle["models"].items():
        guesses = []
        for start in range(0,len(rows),512):
            x = bundle["features"].transform(rows.description.iloc[start:start+512])
            ids = np.asarray(model.predict(x)).astype(int).reshape(-1)
            guesses.extend(label if nnz else "" for label,nnz in zip(np.asarray(labels)[ids],x.getnnz(axis=1)))
        rows[name] = guesses
    rows["cohort"] = tag or "legacy everyday"
    if not tag:
        rows.loc[rows.source.eq("bank"),"cohort"] = "legacy bank"
        rows.loc[rows.record_id.str.startswith("scv1-"),"cohort"] = "generated everyday"
    directory = output if not tag else output / "authentic"
    directory.mkdir(parents=True,exist_ok=True)
    stats, cells, summary = [], [], []
    for group, subset in rows.groupby("cohort"):
        fig, axes = plt.subplots(2,2,figsize=(15,12),layout="constrained")
        for name, ax in zip(names,axes.flat):
            truth = subset.target_category
            predictions = subset[name].replace("", "Unrecognized")
            classes = labels + (["Unrecognized"] if predictions.eq("Unrecognized").any() else [])
            matrix = confusion_matrix(truth,predictions,labels=classes)
            ConfusionMatrixDisplay(matrix,display_labels=classes).plot(ax=ax,colorbar=False,xticks_rotation=40,values_format="d")
            ax.set_title(name)
            report = classification_report(truth,predictions,labels=labels,output_dict=True,zero_division=0)
            for c in labels:
                stats.append(dict(cohort=group,model=name,category=c,**report[c]))
            for i,c in enumerate(classes):
                for j,p in enumerate(classes):
                    cells.append(dict(cohort=group,model=name,expected=c,predicted=p,count=matrix[i,j]))
            mistakes = [(int(matrix[i,j]),a,b) for i,a in enumerate(classes) for j,b in enumerate(classes) if i!=j]
            n,a,b=max(mistakes)
            summary.append(f"| {group} | {name} | {(truth==predictions).mean():.2%} | {a} → {b} ({n}) |")
        fig.suptitle(f"{group} · {len(subset):,} labeled notes")
        fig.savefig(directory/(group.replace(" ","_")+".png"),dpi=110)
        plt.close(fig)
    pd.DataFrame(stats).to_csv(directory/"per_category.csv",index=False)
    pd.DataFrame(cells).to_csv(directory/"confusions.csv",index=False)
    rows["disagreement"] = rows[names].nunique(axis=1)>1
    errors = rows[rows[names].ne(rows.target_category,axis=0).any(axis=1)]
    errors[["cohort","source","description","target_category",*names,"disagreement"]].to_csv(directory/"errors.csv",index=False,encoding="utf-8-sig")
    (directory/"analysis.md").write_text("# Held-out errors\n\nCounts in parentheses are the most frequent off-diagonal cell. The denominator for accuracy is every row in that cohort.\n\n| Cohort | Saved classifier | Accuracy | Most frequent confusion |\n|---|---|---:|---|\n"+"\n".join(summary)+f"\n\nThe four models disagree on {rows.disagreement.sum():,} rows. See errors.csv for the exact text and each prediction.\n",encoding="utf-8")
    if not tag:
        with (directory/"analysis.md").open("a",encoding="utf-8") as handle:
            handle.write("\nRead [error interpretation and focused data recommendations](interpretation.md) alongside these measured counts. That maintained report is preserved across reruns.\n")


if __name__=="__main__":
    legacy = pd.read_csv(ROOT/"data/unified_expenses.csv",keep_default_na=False)
    selection = rates(score(legacy[legacy.split=="validation"]),[0,.4,.5,.6,.7,.8,.9])
    selection.to_csv(OUT/"review_validation.csv",index=False)
    notes = selection[selection.group=="everyday notes"]
    eligible = notes[(notes.accepted_accuracy>=.95)&(notes.flagged<=notes.rows/2)]
    choice = (eligible.iloc[0] if len(eligible) else notes[notes.flagged<=notes.rows/2].sort_values(["error_capture","threshold"],ascending=[False,True]).iloc[0])
    threshold = float(choice.threshold)
    (OUT/"review_policy.json").write_text(json.dumps(dict(threshold=threshold,model="models/unified.joblib",sha256=hashlib.sha256(MODEL.read_bytes()).hexdigest(),criterion="Lowest candidate with at least 95% accepted validation everyday accuracy and at most half flagged; fallback maximizes error capture within that workload."),indent=2))
    rates(score(legacy[legacy.split=="test"]),[threshold]).to_csv(OUT/"review_test.csv",index=False)
    expanded = pd.read_csv(ROOT/"data/scaled/v1/training_unified.csv",keep_default_na=False)
    test = expanded[expanded.split=="test"]
    rates(score(test[test.record_id.str.startswith("scv1-")]),[threshold]).dropna(subset=["accepted_accuracy"]).to_csv(OUT/"review_generated_test.csv",index=False)
    analyze(test)

