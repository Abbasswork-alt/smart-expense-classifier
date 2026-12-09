"""Focused regression evidence for policy binding, Unicode and historical reports."""
import json
from pathlib import Path
import subprocess
import sys
from unittest.mock import patch
import joblib
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from diagnose import save,digest
from experiments.train_unified import read_dataset,evaluate
from src import unified_review as review
from src import predict as english


def main():
    result={}
    fixture=OUT/'wrong_model_policy.json'
    fixture.write_text(json.dumps(dict(threshold=.6,sha256='0'*64,model='missing.joblib')),encoding='utf-8')
    with patch.object(review,'POLICY',fixture):
        result['policy_with_wrong_hash_and_path']=dict(returned_threshold=review.serving_threshold())
    result['nan_review_decision']=review.review(float('nan'),.6)
    rows=read_dataset();unified=joblib.load(ROOT/'models/unified.joblib')
    historic=json.loads((ROOT/'reports/unified_metrics.json').read_text())
    result['unified_legacy_reproduction']={}
    for split in ['validation','test']:
        part=rows.loc[rows.split.eq(split)]
        metrics=evaluate(part,unified.predict(part.description))
        result['unified_legacy_reproduction'][split]=dict(exact_match=metrics==historic[split],metrics=metrics)
    english._model=joblib.load(english.MODEL_PATH)
    notes=pd.read_csv(ROOT/'data/everyday_expenses.csv')
    val=notes.loc[notes.split.eq('validation')]
    encoder,head=english._notes_model()
    base=english._model.predict_proba(val.description)
    actual=english._scores(val.description.tolist())
    result['english_serving']=dict(class_orders_equal=list(head.classes_)==list(english._model.classes_),validation_notes=len(val),base_correct=int(np.sum(english._model.classes_[base.argmax(axis=1)]==val.target_category)),served_blend_correct=int(np.sum(english._model.classes_[actual.argmax(axis=1)]==val.target_category)),prediction_changes=int(np.sum(base.argmax(axis=1)!=actual.argmax(axis=1))),score_delta=float(abs(base-actual).max()))
    # Execute only the benchmark input validation, replacing expensive screening with a recorder.
    import experiments.authentic_benchmark as bench
    fields=pd.read_csv(ROOT/'data/benchmark/import_template.csv').columns.tolist()
    note=dict.fromkeys(fields,'audit-fixture')
    note.update(note_id='auditone',description='A synthetic fixture describing an amber linen table runner',language='english',expected_category='Shopping',author_group='authorone',event_group='eventone',reviewer_a='reviewera',reviewer_b='reviewerb',reviewer_a_label='Bills',reviewer_b_label='Health',redaction_checked='yes',overlap_search_translation='مثال اصطناعي يصف قطعة قماش للطاولة')
    f=OUT/'conflicting_reviewer_fixture.csv';pd.DataFrame([note]).to_csv(f,index=False)
    captured=[]
    with patch.object(sys,'argv',['authentic_benchmark',str(f),'--output',str(OUT/'benchmark_validation_fixture')]),patch.object(bench,'screen',lambda data,folder:captured.append(data.to_dict('records'))):
        try:
            bench.main();result['conflicting_reviewer_validation']=dict(reached_screening=bool(captured),labels=[note['reviewer_a_label'],note['reviewer_b_label'],note['expected_category']],exception=None)
        except Exception as e:result['conflicting_reviewer_validation']=dict(reached_screening=bool(captured),exception=repr(e))
    save('focused_checks.json',result)
    print(json.dumps({k:v for k,v in result.items() if k!='unified_legacy_reproduction'},ensure_ascii=False,indent=2),flush=True)


if __name__=='__main__':main()
