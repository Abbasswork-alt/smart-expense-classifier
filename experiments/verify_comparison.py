"""Verify saved winners against the real comparison HTTP service."""
import json
import sys
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
import numpy as np
import nbformat

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.model_comparison import compare_expense, load_bundle, category_scores
from src.text_processing import clean_text

def request(path, description=None):
    data = None if description is None else json.dumps({'description': description}).encode('utf-8')
    with urlopen(Request('http://127.0.0.1:8520'+path, data=data,
                         headers={'Content-Type':'application/json'})) as response:
        return json.load(response)

report = json.loads((ROOT/'reports/comparison_metrics.json').read_text(encoding='utf-8'))
assert len(report['validation_leaderboard']) == 12
bundle = load_bundle()
assert list(bundle['models']) == report['winners'] == request('/models')['models']
notebook_name = ('05_scaled_unified_model_comparison.ipynb' if report.get('dataset')
                 else '04_unified_model_comparison.ipynb')
notebook = nbformat.read(ROOT/'notebooks'/notebook_name, as_version=4)
for cell in notebook.cells:
    if cell.cell_type == 'code':
        assert cell.execution_count is not None
        assert not any(output.output_type == 'error' for output in cell.outputs)
samples = ['Paid for pizza delivery', 'دفعت فاتورة الإنترنت', 'طلبت pizza للبيت']
checks = []
for sample in samples:
    local = compare_expense(sample)
    remote = request('/compare', sample)['results']
    assert local == remote
    for result in remote:
        assert len(result['scores']) == 7
        assert np.isclose(sum(result['scores'].values()), 1, atol=1e-5)
        assert result['confidence'] == max(result['scores'].values())
        assert len(result['words']) <= 3
        tokens = clean_text(sample).split()
        words = list(dict.fromkeys(tokens))
        variants = [sample, *(' '.join(t for t in tokens if t != w) for w in words)]
        model = bundle['models'][result['model']]
        scores, _ = category_scores(model, bundle['features'].transform(variants))
        winner = int(scores[0].argmax())
        effects = scores[0, winner] - scores[1:, winner]
        expected_words = [w for w, change in sorted(zip(words, effects), key=lambda pair: -pair[1]) if change > 1e-7][:3]
        assert result['words'] == expected_words
    checks.append(dict(description=sample, results=remote))
try:
    request('/compare', '!!!')
    raise AssertionError('Punctuation must fail validation')
except HTTPError as error:
    assert error.code == 422
assert len(request('/compare', 'Coffee before work')['results']) == 3
(ROOT/'reports/comparison_verification.json').write_text(json.dumps(checks, indent=2, ensure_ascii=False), encoding='utf-8')
print('PASS: fresh-process reload, executed notebook, 12 candidates, winner order, English/Arabic/mixed HTTP parity, seven scores, invalid-input recovery.')
