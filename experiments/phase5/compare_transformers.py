"""Build Phase 5 comparison from completed validation runs only."""
import json
from pathlib import Path

ROOT = Path('reports/phase5')
MODELS = {'Unified': ('unified',), 'Pilot blend': ('blend25',),
          'DistilBERT': ('distil1', 'distil2'), 'XLM-RoBERTa': ('xlm1', 'xlm2')}
KEYS = ('macro_f1', 'arabic', 'mixed', 'english', 'v3')

def main():
    lines = ['# Phase 5 transformer comparison', '',
             'All figures use the same 2,100 synthetic purchase spans, including 700 per language. '
             'The Arabic slice includes generated Lebanese and other Arabic phrasing. '
             'Epoch selection uses validation macro-F1. These scores describe validation performance.', '',
             '| Model | Checkpoint | Overall F1 | Arabic F1 | Mixed F1 | English F1 | Conversational F1 |',
             '|---|---|---:|---:|---:|---:|---:|']
    for model, variants in MODELS.items():
        completed = {}
        for name in variants:
            report = ROOT / (name + '.json')
            checkpoint = Path('models/phase5', name + '.safetensors')
            if report.is_file() and (not name.startswith(('distil', 'xlm')) or checkpoint.is_file()):
                stats = json.loads(report.read_text(encoding='utf8'))
                if int(stats['class_report']['macro avg']['support']) != 2100:
                    raise ValueError(f'Mismatched validation size in {report}')
                completed[name] = stats
        if completed:
            name = max(completed, key=lambda item: completed[item]['macro_f1'])
            cells = [model, name] + [f'{completed[name][key]:.2%}' for key in KEYS]
        else:
            cells = [model, 'Pending'] + ['—'] * len(KEYS)
        lines.append('| ' + ' | '.join(cells) + ' |')
    (ROOT / 'transformer_comparison.md').write_text('\n'.join(lines) + '\n', encoding='utf8')

if __name__ == '__main__':
    main()
