"""Synthetic validation-only multiple-purchase and item-ablation diagnostics."""
import json
from pathlib import Path
import random
import re
import sys
from collections import Counter,defaultdict
import numpy as np
import pandas as pd
import joblib

ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from diagnose import save
from src.text_processing import clean_text
from src.violet_v3_models import purchase_segments
from src.unified_review import decisions,serving_threshold
from src.model_comparison import load_bundle


def main():
    rng=random.Random(73921)
    multi=defaultdict(list);seen=Counter();singles=defaultdict(list);gaps=Counter()
    with (ROOT/'data/scaled/v1/expenses.jsonl').open(encoding='utf-8') as f:
        for line in f:
            r=json.loads(line)
            if r['split']=='train':
                for a,b in zip(r['events'],r['events'][1:]):gaps[r['description'][a['end']:b['start']]]+=1
            if r['split']!='validation':continue
            lang=r['language']
            if r['event_count']>1:
                seen[lang]+=1
                if len(multi[lang])<60:multi[lang].append(r)
                else:
                    i=rng.randrange(seen[lang])
                    if i<60:multi[lang][i]=r
            elif not r['noise_tags']:
                key=(lang,r['target_category'])
                if len(singles[key])<5:singles[key].append(r)
    result=dict(validation_multi_population=dict(seen),connector_inventory_reproduces=set(json.loads((ROOT/'data/multiple_unified_connectors.json').read_text(encoding='utf-8')))=={g for g,n in gaps.items() if n>=10})
    report={};failures=[]
    for lang,rows in sorted(multi.items()):
        segments=[purchase_segments(r['description']) for r in rows]
        seq=iter(decisions([s for parts in segments for s in parts],serving_threshold()))
        count=ordered=exact=0;oracle_text=[];oracle_labels=[]
        for r,parts in zip(rows,segments):
            got=[next(seq)[0] for p in parts]
            truth=[e['category'] for e in r['events']]
            count+=len(parts)==len(truth);ordered+=got==truth;exact+=parts==[e['text'] for e in r['events']] and got==truth
            oracle_text.extend(e['text'] for e in r['events']);oracle_labels.extend(truth)
            if got!=truth and len(failures)<25:failures.append(dict(id=r['record_id'],language=lang,description=r['description'],expected=truth,segments=parts,predicted=got))
        oracle=[g[0] for g in decisions(oracle_text,serving_threshold())]
        report[lang]=dict(messages=len(rows),correct_purchase_count=count,ordered_categories_correct=ordered,exact_event_text_and_labels=exact,gold_event_count=len(oracle),gold_event_labels_correct=sum(a==b for a,b in zip(oracle,oracle_labels)))
    result['multiple_validation']=report
    result['multiple_errors']=failures
    catalog={c['concept_id']:c for c in json.loads((ROOT/'data/scaled/v1/catalog_snapshot.json').read_text(encoding='utf-8'))}
    pairs=[]
    for items in singles.values():
        for r in items:
            e=r['events'][0];c=catalog[e['concept_id']]
            variants=sorted(c['en_items']+c['ar_items'],key=len,reverse=True)
            match=next((v for v in variants if v.lower() in e['text'].lower()),None)
            if not match:continue
            erased=re.sub(re.escape(match),'',r['description'],flags=re.IGNORECASE)
            pairs.append(dict(id=r['record_id'],language=r['language'],label=r['target_category'],description=r['description'],item=match,item_erased=erased))
    models={'Standalone Unified':joblib.load(ROOT/'models/unified.joblib')}
    bundle=load_bundle()
    ablations={}
    for name,model in [('Standalone Unified',models['Standalone Unified']),*bundle['models'].items()]:
        rec={}
        for variant in ['description','item','item_erased']:
            texts=[p[variant] for p in pairs]
            pred=model.predict(texts) if name=='Standalone Unified' else np.asarray(bundle['classes'])[np.asarray(model.predict(bundle['features'].transform(texts))).astype(int).reshape(-1)]
            rec[variant]=dict(rows=len(pairs),correct=sum(p['label']==guess for p,guess in zip(pairs,pred)))
        ablations[name]=rec
    result['synthetic_item_ablation']=dict(results=ablations,scope='105 non-noisy validation examples, 5 per language/category; deleting the known item leaves concept-specific place/reason context. This is a diagnostic, not causal proof of every error.',examples=pairs[:5])
    # Source-linked paraphrase checks for Arabic specialist partitions and calibration groups.
    ar=pd.read_csv(ROOT/'data/arabic_expenses.csv')
    sources=pd.read_csv(ROOT/'data/arabic_expense_sources.csv',keep_default_na=False)
    parents=sources.loc[sources.origin.eq('arabic-paraphrase')].set_index('description').reference
    ar['group']=ar.description.map(parents).fillna(ar.description).map(clean_text)
    result['arabic_provenance']=dict(rows=len(ar),missing_source_records=int((~ar.description.isin(sources.description)).sum()),parent_group_split_crossings=int(ar.groupby('group').split.nunique().gt(1).sum()),source_origins=sources.origin.value_counts().to_dict())
    # Demonstrate the calibration-fold vocabulary visibility without fitting the SVM.
    from sklearn.model_selection import StratifiedGroupKFold
    combined=pd.read_csv(ROOT/'data/scaled/v1/training_unified.csv',keep_default_na=False)
    train=combined.loc[combined.split.eq('train')].reset_index(drop=True)
    train['family']=train.family.map(clean_text)
    y=np.searchsorted(bundle['classes'],train.target_category)
    fit_idx,cal_idx=next(StratifiedGroupKFold(3,shuffle=True,random_state=42).split(train,y,groups=train.family))
    vocab=bundle['features'].transformer_list[0][1]
    analyzer=vocab.build_analyzer()
    fit_terms=set(t for s in train.description.iloc[fit_idx] for t in analyzer(s))
    candidates=[]
    for i in cal_idx:
        for term in analyzer(train.description.iloc[i]):
            if term in vocab.vocabulary_ and term not in fit_terms:
                candidates.append(dict(term=term,calibration_row=int(i),description=train.description.iloc[i],family=train.family.iloc[i]));break
        if len(candidates)>=5:break
    result['within_calibration_preprocessing']=dict(fit_rows=len(fit_idx),calibration_rows=len(cal_idx),shared_family_count=len(set(train.family.iloc[fit_idx])&set(train.family.iloc[cal_idx])),globally_fitted_terms_exclusive_to_calibration_examples=candidates)
    save('semantic_diagnostics.json',result)
    print(json.dumps({k:v for k,v in result.items() if k not in ['multiple_errors','synthetic_item_ablation']},ensure_ascii=False,indent=2),flush=True)
    print(json.dumps(ablations,ensure_ascii=False),flush=True)


if __name__=='__main__':main()
