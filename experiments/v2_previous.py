"""Reproduce v1 in memory for overlap checks, even on metadata-only checkouts."""
import io, json, csv, subprocess, hashlib, random
from pathlib import Path
from src.scenario_generation import load_catalog, build_plans, SEED, digest, LANGUAGES, render
from src.text_processing import clean_text

def previous():
    manifest = json.loads(Path('data/scaled/v1/manifest.json').read_text())
    p = Path('data/unified_expenses.csv')
    b = p.read_bytes() if p.exists() else subprocess.check_output(['git','show','HEAD:'+p.as_posix()])
    b = b.replace(b'\r\n',b'\n').replace(b'\n',b'\r\n')
    if hashlib.sha256(b).hexdigest() != manifest['lineage']['legacy_dataset_sha256']:
        raise ValueError('legacy hash mismatch')
    seen = {digest(clean_text(r['description']),32) for r in csv.DictReader(io.StringIO(b.decode('utf-8-sig')))}
    plans = build_plans(load_catalog(Path('data/scenario_catalog.tsv')),100000,SEED)
    h = hashlib.sha256()
    for language in LANGUAGES:
        rng = random.Random(SEED + int(digest(language,8),16))
        for plan in plans:
            while True:
                row = render(plan,language,rng)
                key = digest(clean_text(row['description']),32)
                if key not in seen:
                    seen.add(key)
                    break
            h.update((json.dumps(row,ensure_ascii=False,separators=(',',':'))+'\n').encode())
    if h.hexdigest() != manifest['files']['expenses.jsonl']['sha256']:
        raise ValueError(h.hexdigest())
    return seen

if __name__ == '__main__':
    print(len(previous()))
