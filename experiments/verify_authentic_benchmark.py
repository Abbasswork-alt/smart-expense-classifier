"""Exercise the import workflow with synthetic notes in a disposable report root."""
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def main():
    fields = next(csv.reader((ROOT/"data/benchmark/import_template.csv").open(encoding="utf-8")))
    samples = [
        ("Synthetic workflow fixture: bought a tiny lavender kitchen sieve", "english", "Shopping", "مثال اصطناعي لفحص الاستيراد اشتريت مصفاة بنفسجية صغيرة للمطبخ"),
        ("مثال اصطناعي لفحص الاستيراد دفعت حق منقوشة زعتر وكاسة لبن", "lebanese_arabic", "Food", "Synthetic workflow fixture: paid for thyme flatbread and a glass of yogurt"),
        ("Synthetic workflow fixture دفعت taxi لزيارة معرض الأدوات", "mixed", "Transport", "Synthetic workflow fixture: paid a taxi fare to a tool exhibition"),
    ]
    checks = []
    (ROOT/"tmp").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="synthetic-benchmark-",dir=ROOT/"tmp") as work:
        work = Path(work)
        report = work/"reports"
        source = work/"SYNTHETIC_ONLY.csv"
        rows = []
        for i,(description,language,label,translation) in enumerate(samples):
            row = dict.fromkeys(fields, "synthetic-workflow-only")
            row.update(note_id=f"synthetic-{i}",description=description,language=language,expected_category=label,
                       author_group=f"synthetic-author-{i}",event_group=f"synthetic-event-{i}",reviewer_a="synthetic-a",
                       reviewer_b="synthetic-b",reviewer_a_label=label,reviewer_b_label=label,
                       redaction_checked="yes",overlap_search_translation=translation)
            rows.append(row)

        def write(path, records):
            with path.open("w",encoding="utf-8",newline="") as handle:
                writer = csv.DictWriter(handle,fieldnames=fields)
                writer.writeheader()
                writer.writerows(records)

        def run(path,*args,success=True):
            result = subprocess.run([sys.executable,"-X","utf8","-m","experiments.authentic_benchmark",str(path),
                                     "--output",str(report),*args],cwd=ROOT,capture_output=True,text=True,encoding="utf-8")
            if (result.returncode==0)!=success:
                raise AssertionError(result.stdout+result.stderr)
            return result.stdout+result.stderr

        write(source,rows)
        digest = hashlib.sha256(source.read_bytes()).hexdigest()
        run(source)
        assert (report/"benchmark_screen"/digest/"overlap_candidates.csv").is_file()
        checks.append("three-language synthetic import and overlap retrieval")
        rejected = run(source,"--evaluate-reviewed-sha256","wrong-digest",success=False)
        assert "Screen this exact snapshot" in rejected
        checks.append("unreviewed snapshot digest rejected")
        # The fixture carries a synthetic marker; no authentic data is claimed here.
        run(source,"--evaluate-reviewed-sha256",digest)
        expected = ["analysis.md","authentic.png","confusions.csv","per_category.csv","errors.csv","review.csv","benchmark_sha256.txt"]
        assert all((report/"authentic"/name).is_file() for name in expected)
        assert (report/"authentic/benchmark_sha256.txt").read_text()==digest
        checks.append("reviewed snapshot evaluation produces all expected artifacts")
        with (ROOT/"data/everyday_expenses.csv").open(encoding="utf-8-sig",newline="") as handle:
            duplicate = next(csv.DictReader(handle))["description"]
        bad = [dict(rows[0],description=duplicate)]
        duplicate_file = work/"SYNTHETIC_DUPLICATE.csv"
        write(duplicate_file,bad)
        rejected = run(duplicate_file,success=False)
        assert "Exclude exact duplicate" in rejected,rejected
        checks.append("normalized development duplicate rejected")
    evidence = dict(status="passed",fixture="Synthetic workflow checks only; no authentic accuracy measured",
                    checks=checks,temporary_fixture_and_evaluation_outputs_removed=True)
    target = ROOT/"reports/expense_audit/benchmark_workflow_check.json"
    target.write_text(json.dumps(evidence,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(evidence,indent=2))


if __name__=="__main__":
    main()
