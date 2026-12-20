"""Phase 6 local snapshot and verification."""
import hashlib, json, shutil, sys
from pathlib import Path
from importlib.metadata import version

ROOT = Path("reports/phase6")
MODEL = ROOT / "snapshot"
DATA = Path("data/phase6")
PACKAGES = "scikit-learn numpy scipy joblib onnxruntime tokenizers threadpoolctl".split()


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def environment():
    return dict(python=sys.version, **{k:version(k) for k in PACKAGES})


def freeze():
    MODEL.mkdir(parents=True, exist_ok=False)
    paths = [Path("src",x+".py") for x in "__init__ category_cues conversation language_predict model_comparison predict semantic_encoder text_processing unified_review violet_v3_models".split()]
    paths += list(map(Path, ["models/unified.joblib","models/phase5/encoder64.joblib",
        "models/phase5/blend.json","models/semantic_encoder/tokenizer.json",
        "models/semantic_encoder/model_quantized.onnx","reports/expense_audit/review_policy.json"]))
    for path in paths:
        dest = MODEL/path
        dest.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(path,dest)
    with (ROOT/"model.json").open("x") as f:
        json.dump(dict(environment=environment(),files={p.as_posix():sha(MODEL/p) for p in paths}),f,indent=2)


def verify():
    manifest = json.loads((ROOT/"model.json").read_text())
    if manifest["environment"]!=environment() or any(sha(MODEL/p)!=digest for p,digest in manifest["files"].items()):
        raise ValueError("Snapshot or runtime changed")
    sys.path.insert(0,str(MODEL.resolve()))


if __name__=="__main__":
    freeze()
    verify()
    print(sha(ROOT/"model.json"))
