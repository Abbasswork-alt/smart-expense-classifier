"""Reproduce the lineage fail-open using a new 1,500-record synthetic fixture."""
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from diagnose import capture,save
from experiments.validate_scaled_dataset import audit

fixture=OUT/'lineage_fixture'
run=capture('lineage_fixture_build',[sys.executable,'-B','-X','utf8',str(ROOT/'experiments/build_scaled_dataset.py'),'--per-language','500','--output',str(fixture)],timeout=120)
if run['exit_code']:
    save('lineage_probe.json',dict(build=run,error='fixture build failed'));raise SystemExit(1)
manifest_path=fixture/'manifest.json'
manifest=json.loads(manifest_path.read_text(encoding='utf-8'))
original=manifest['lineage']['legacy_dataset_sha256']
manifest['lineage']['legacy_dataset_sha256']='0'*64
manifest_path.write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
checked=audit(fixture)
result=dict(build=run,fixture_generated_records=checked['generated_records'],original_declared_legacy_hash=original,tampered_legacy_hash=manifest['lineage']['legacy_dataset_sha256'],passed_after_false_lineage=checked['passed'],issues=checked['issues'],scope='Only a new diagnostic release was modified; original data and manifests are unchanged.')
save('lineage_probe.json',result)
print(json.dumps(result,indent=2))
