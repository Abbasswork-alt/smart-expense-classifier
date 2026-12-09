"""Read-only project diagnostics. All new outputs stay beside this script."""
from __future__ import annotations

import ast
from collections import Counter, defaultdict
import hashlib
import importlib.metadata as md
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import warnings

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
os.environ.setdefault("OMP_NUM_THREADS", "2")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "2")
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"


def save(name, data):
    (OUT / name).write_text(json.dumps(data, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(2**20), b""):
            h.update(block)
    return h.hexdigest()


def capture(name, command, timeout=180):
    start = time.perf_counter()
    p = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
    (OUT / (name + ".log")).write_text(p.stdout + p.stderr, encoding="utf-8")
    return dict(exit_code=p.returncode, seconds=time.perf_counter()-start, log=name+".log")


def snapshot():
    paths = []
    for folder in ["src", "app", "experiments", "tests", "mobile", "models", "data", "notebooks", "model_health"]:
        for p in (ROOT / folder).rglob("*"):
            if p.is_file() and not any(x in {"__pycache__", ".dart_tool", "build", ".gradle", ".ipynb_checkpoints"} for x in p.parts) and p.suffix not in {".zip", ".png", ".jpg", ".pyc"}:
                paths.append(p)
    paths += [ROOT / name for name in ["01_data_inspection.ipynb", "requirements.txt", "requirements-dataset.txt", "requirements-comparison.txt", "README.md", "labeling_rules.md"]]
    before = {str(p.relative_to(ROOT)).replace("\\", "/"): dict(bytes=p.stat().st_size, sha256=digest(p)) for p in paths}
    save("original_snapshot.json", before)
    (OUT / "git_status_before.txt").write_text(subprocess.check_output(["git", "status", "--short"], cwd=ROOT, text=True, encoding="utf-8"), encoding="utf-8")
    packages = {d.metadata["Name"]: d.version for d in md.distributions()}
    save("environment.json", dict(python=sys.version, executable=sys.executable, platform=sys.platform, packages=packages))
    inventory = []
    failures = []
    for p in paths:
        if p.suffix == ".py":
            text = p.read_text(encoding="utf-8-sig")
            try:
                tree = ast.parse(text, filename=str(p))
                funcs = [dict(name=n.name, line=n.lineno, end=n.end_lineno) for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]
                inventory.append(dict(file=str(p.relative_to(ROOT)), lines=len(text.splitlines()), functions=funcs))
            except SyntaxError as e:
                failures.append(dict(file=str(p.relative_to(ROOT)), error=str(e)))
        elif p.suffix == ".ipynb":
            nb = json.loads(p.read_text(encoding="utf-8"))
            cell_list = []
            for i, c in enumerate(nb["cells"]):
                if c["cell_type"] == "code":
                    code = "".join(c["source"])
                    cell_list.append(dict(cell=i, execution_count=c.get("execution_count"), errors=[o.get("evalue") for o in c.get("outputs", []) if o.get("output_type") == "error"]))
                    try:
                        ast.parse(code)
                    except SyntaxError as e:
                        failures.append(dict(file=str(p.relative_to(ROOT)), cell=i, error=str(e)))
            inventory.append(dict(file=str(p.relative_to(ROOT)), cells=cell_list))
    save("static_inventory.json", dict(files=inventory, syntax_errors=failures))
    checks = dict(pip_check=capture("pip_check", [sys.executable, "-B", "-m", "pip", "check"]), unit_tests=capture("unit_tests", [sys.executable, "-B", "-X", "utf8", "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py", "-v"]))
    save("existing_checks.json", checks)
    print(json.dumps(dict(snapshot_files=len(before), static_files=len(inventory), syntax_errors=failures, checks=checks), indent=2), flush=True)


def integrity():
    import pandas as pd
    from src.text_processing import clean_text
    from experiments.train_unified import read_dataset
    from experiments.validate_scaled_dataset import audit
    result = {}
    for name in ["data/raw/transactions-synthetic.csv", "data/raw/processed/expenses_labeled_v1.csv", "data/everyday_expenses.csv", "data/arabic_expenses.csv", "data/arabic_expense_sources.csv", "data/mixed_expenses.csv", "data/unified_expenses.csv", "data/scaled/v1/training_unified.csv"]:
        df = pd.read_csv(ROOT / name, keep_default_na=False)
        r = dict(rows=len(df), columns=list(df.columns), exact_duplicate_rows=int(df.duplicated().sum()), blanks={k:int(df[k].eq("").sum()) for k in df if df[k].eq("").any()})
        if "description" in df:
            df["audit_key"] = df.description.map(clean_text)
            r.update(empty_normalized=int(df.audit_key.eq("").sum()), unique_normalized=int(df.audit_key.nunique()), repeated_normalized_rows=int(df.audit_key.duplicated().sum()), char_lengths=df.description.str.len().describe(percentiles=[.01,.5,.95,.99]).to_dict())
            if "target_category" in df:
                r["labels"] = df.target_category.value_counts().to_dict()
                r["normalized_label_conflicts"] = int(df.groupby("audit_key").target_category.nunique().gt(1).sum())
            if "split" in df:
                r["splits"] = df.split.value_counts().to_dict()
                r["normalized_split_crossings"] = int(df.groupby("audit_key").split.nunique().gt(1).sum())
                r["split_classes"] = pd.crosstab(df.split, df.target_category).to_dict()
                if "family" in df:
                    df["family_key"] = df.family.map(clean_text)
                    r["family_split_crossings"] = int(df.groupby("family_key").split.nunique().gt(1).sum())
                    r["family_counts"] = df.groupby("split").family_key.nunique().to_dict()
                if "source" in df:
                    r["split_source"] = pd.crosstab(df.split, df.source).to_dict()
                    r["source_classes"] = pd.crosstab(df.source, df.target_category).to_dict()
        result[name] = r
    for name in ["data/unified_expenses.csv", "data/scaled/v1/training_unified.csv"]:
        try:
            result[name]["training_reader"] = dict(valid=True, rows=len(read_dataset(ROOT / name)))
        except Exception as e:
            result[name]["training_reader"] = dict(valid=False, error=repr(e))
    save("integrity_csv.json", result)
    print("CSV integrity saved", flush=True)
    # Pure read-only audit function; do not call its CLI, which overwrites quality_report.json.
    start = time.perf_counter()
    canonical = audit(ROOT / "data/scaled/v1", similarity=True)
    canonical["audit_seconds"] = time.perf_counter()-start
    save("integrity_canonical.json", canonical)
    print(json.dumps({k:canonical.get(k) for k in ["passed","generated_records","single_category_records","multi_category_records","issues","audit_seconds"]}), flush=True)


def finish():
    before = json.loads((OUT / "original_snapshot.json").read_text(encoding="utf-8"))
    changed = []
    for name, old in before.items():
        p = ROOT / name
        if not p.exists() or p.stat().st_size != old["bytes"] or digest(p) != old["sha256"]:
            changed.append(name)
    save("preservation.json", dict(checked_files=len(before), changed_original_files=changed))
    print(json.dumps(dict(checked_files=len(before), changed_original_files=changed)), flush=True)


if __name__ == "__main__":
    {"snapshot": snapshot, "integrity": integrity, "finish": finish}[sys.argv[1]]()
