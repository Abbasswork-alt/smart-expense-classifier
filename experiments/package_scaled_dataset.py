"""Package a verified release with the inputs needed to rebuild and audit it."""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", type=Path, default=ROOT / "data/scaled/v1")
    parser.add_argument("--output", type=Path, default=ROOT / "data/scaled/expense_scenarios_v1_300k.zip")
    args = parser.parse_args()
    dataset = args.dataset.resolve()
    report = json.loads((dataset / "quality_report.json").read_text(encoding="utf-8"))
    if not report["passed"]:
        raise SystemExit("The release must pass its audit before packaging.")
    source_files = [
        "requirements-dataset.txt", "data/scenario_catalog.tsv", "data/scenario_schema.json",
        "data/scenario_sources.json", "data/unified_expenses.csv", "src/__init__.py", "src/dataset.py",
        "src/text_processing.py", "src/scenario_generation.py", "experiments/build_scaled_dataset.py",
        "experiments/validate_scaled_dataset.py", "experiments/train_unified.py",
        "experiments/package_scaled_dataset.py", "tests/test_text_processing.py",
        "tests/test_scenario_generation.py", "tests/test_scenario_audit.py",
    ]
    manifest = json.loads((dataset / "manifest.json").read_text(encoding="utf-8"))
    legacy = ROOT / "data/unified_expenses.csv"
    if hashlib.sha256(legacy.read_bytes()).hexdigest() != manifest["lineage"]["legacy_dataset_sha256"]:
        raise SystemExit("Legacy input changed since the build; preserve the original before packaging.")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(args.output, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for path in sorted(dataset.iterdir()):
            if path.is_file():
                archive.write(path, "data/scaled/v1/" + path.name)
        for name in source_files:
            archive.write(ROOT / name, name)
        archive.writestr("START_HERE.txt", """Expense scenarios v1 — 300,000 generated records

Read data/scaled/v1/README.md first.
Arabic, English and mixed CSVs each contain 100,000 records.
expenses.jsonl contains the same 300,000 records with event-span annotations.
240,000 records have one category; 60,000 have two, three or four categories.
Every generated description is synthetic, not a copied social-media post.

The training_unified.csv export contains 280,924 rows: the 240,000 generated
single-category rows plus 40,924 legacy project rows. It excludes multi-category
rows. This archive includes the legacy input to make rebuilding reproducible.

No trained model is included or replaced.

From this extracted directory, using Python 3.13 and a virtual environment:
  python -m pip install -r requirements-dataset.txt
  python -X utf8 experiments/validate_scaled_dataset.py --dataset data/scaled/v1 --similarity
  python -X utf8 -m unittest tests.test_scenario_generation tests.test_scenario_audit tests.test_text_processing -v
  python -X utf8 experiments/build_scaled_dataset.py --output data/scaled/v1_rebuild

An existing output directory is never overwritten. The catalog, generator,
schema, source registry, validator and tests are included for later updates.
""")
    with zipfile.ZipFile(args.output) as archive:
        damaged = archive.testzip()
        if damaged:
            raise RuntimeError(f"Archive CRC failed: {damaged}")
        files = len(archive.namelist())
    checksum = hashlib.sha256(args.output.read_bytes()).hexdigest()
    print(json.dumps({"archive": str(args.output.resolve()), "files": files,
                      "bytes": args.output.stat().st_size, "sha256": checksum, "crc_verified": True}, indent=2))


if __name__ == "__main__":
    main()
