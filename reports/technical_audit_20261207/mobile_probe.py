"""Read-only Dart vector and actual TFLite score parity using current assets."""
import json
from pathlib import Path
import subprocess
import sys
import time
import zipfile
import joblib
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from diagnose import save,digest


def main():
    rows=pd.read_csv(ROOT/'data/unified_expenses.csv')
    texts=rows.loc[rows.split.eq('validation')].groupby(['source','target_category'],group_keys=False).sample(n=3,random_state=192).description.tolist()
    texts += ['','!!!','12345','دَفَعْتُ فَاتُورَةَ الإِنْتَرْنِتِ','الا\u0655نترنت','İSTANBUL coffee','KELVIN taxi','Café food','𝔄 𐐀 taxi','ب ب ب','🙂\tموقف/سيارة','paid for pizza and a cab','qxzvqzxv']
    from ai_edge_litert.interpreter import Interpreter
    result={}
    dart=Path('C:/Flutter/src/flutter/bin/cache/dart-sdk/bin/dart.exe')
    config=ROOT/'mobile/.dart_tool/package_config.json'
    for language in ['arabic','unified']:
        model=joblib.load(ROOT/f'models/{language}.joblib')
        features=model.calibrated_classifiers_[0].estimator[0] if language=='arabic' else model['features']
        matrix=features.transform(texts).tocsr()
        r=subprocess.run([str(dart),'--disable-dart-dev','--packages='+str(config),str(OUT/'mobile_vectors.dart'),str(ROOT/f'mobile/assets/{language}_features.json')],input='\n'.join(json.dumps(t) for t in texts)+'\n',cwd=OUT,capture_output=True,text=True,encoding='utf-8',timeout=90)
        vector_check=dict(exit_code=r.returncode,stderr=r.stderr)
        actuals=[]
        if r.returncode==0:
            lines=r.stdout.splitlines()
            mismatch=[];worst=0
            for i,line in enumerate(lines):
                row=json.loads(line)
                ref=matrix[i]
                if set(map(int,row))!=set(ref.indices):mismatch.append(dict(index=i,text=texts[i],expected_nonzero=len(ref.indices),actual_nonzero=len(row)))
                for j in set(map(int,row))|set(ref.indices):
                    worst=max(worst,abs(float(row.get(str(j),0))-float(ref[0,j])))
                actuals.append(row)
            vector_check.update(rows=len(lines),expected_rows=len(texts),index_mismatches=mismatch,max_absolute_difference=worst)
        runtime=Interpreter(model_path=str(ROOT/f'mobile/assets/{language}.tflite'))
        runtime.allocate_tensors()
        inp=runtime.get_input_details()[0];dest=runtime.get_output_details()[0]
        expected=model.predict_proba(texts)
        worst=0;dart_worst=0;label_mismatches=[];dart_label_mismatches=[]
        t=time.perf_counter()
        for i,ref in enumerate(expected):
            runtime.set_tensor(inp['index'],matrix[i].toarray().astype(np.float32));runtime.invoke()
            actual=runtime.get_tensor(dest['index'])[0]
            worst=max(worst,float(abs(actual-ref).max()))
            if actual.argmax()!=ref.argmax():label_mismatches.append(i)
            if actuals:
                vec=np.zeros(inp['shape'],dtype=np.float32)
                for j,v in actuals[i].items():vec[0,int(j)]=v
                runtime.set_tensor(inp['index'],vec);runtime.invoke()
                got=runtime.get_tensor(dest['index'])[0]
                dart_worst=max(dart_worst,float(abs(got-ref).max()))
                if got.argmax()!=ref.argmax():dart_label_mismatches.append(i)
        result[language]=dict(dart_vectors=vector_check,tflite=dict(input_shape=inp['shape'].tolist(),output_shape=dest['shape'].tolist(),rows=len(texts),max_probability_delta=worst,label_mismatches=label_mismatches,with_dart_vector_delta=dart_worst,dart_label_mismatches=dart_label_mismatches,elapsed_seconds=time.perf_counter()-t))
    apk=ROOT/'mobile/build/app/outputs/flutter-apk/app-release.apk'
    if apk.exists():
        with zipfile.ZipFile(apk) as z:
            result['apk']=dict(bytes=apk.stat().st_size,sha256=digest(apk),asset_parity={n:z.read('assets/flutter_assets/assets/'+n)==(ROOT/'mobile/assets'/n).read_bytes() for n in ['unified.tflite','unified_features.json']})
    result['scope']='CPU Dart feature encoding and Python LiteRT runtime; no Android device run or rebuild in this audit.'
    save('mobile_parity.json',result)
    print(json.dumps(result,ensure_ascii=False,indent=2),flush=True)


if __name__=='__main__':main()
