"""Fixed authored diagnostic probes; never an authentic evaluation or a tuning set."""
from pathlib import Path
import json, sys, urllib.request, time
import numpy as np
import pandas as pd
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.violet_v3_models import analyze
from src.text_processing import clean_text
cases=[
("Bills","Paid this month's broadband invoice at the kiosk","سددت اشتراك المي لهالشهر","دفعت فاتورة electricity عن الشهر"),
("Entertainment","Reserved two balcony seats for a comedy show","حجزت تذكرتين لحفلة الجاز","اشتريت tickets لحفلة موسيقى"),
("Food","Grabbed a spinach pastry on my way into work","أخدت فطيرة سبانخ عالفطور","اشتريت yogurt عالفطور"),
("Health","Paid for an eye examination at the clinic","دفعت كشفية فحص العيون","دفعت للعيادة حق eye exam"),
("Other","Paid a deposit on my apartment lease","دفعت عربون إيجار الشقة","دفعت apartment rent للمالك"),
("Shopping","Bought a ceramic bowl for the kitchen shelf","شريت طاسة سيراميك لخزانة المطبخ","اشتريت ceramic bowl لخزانة الصحون"),
("Transport","Paid my minibus fare back from the airport","دفعت أجرة السرفيس من المطار","دفعت minibus fare من المطار")]
def post(text,mode):
    req=urllib.request.Request("http://127.0.0.1:8543/api/analyze",data=json.dumps(dict(description=text,mode=mode)).encode(),headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(req,timeout=30) as response:return json.load(response)["results"]
out=Path(sys.argv[1]).resolve()/"external_checks.json"
if out.exists():raise FileExistsError(out)
dev_keys={clean_text(t) for t in pd.read_csv(ROOT/"data/scaled/v1/training_unified.csv",usecols=["description"]).description}
from src.language_predict import load_language
pipe=load_language("unified")
records=[]
for label,*texts in cases:
    for lang,t in zip(["english","arabic","mixed"],texts):
        item=post(t,"unified")[0]
        direct=pipe.predict_proba([t])[0]
        records.append(dict(language=lang,text=t,expected=label,observed=item["category"],review=item["review"],confidence=item["score"],normalized_text_in_export=clean_text(t) in dev_keys,independent_probability_error=float(max(abs(direct[j]-item["scores"][k]) for j,k in enumerate(pipe.classes_)))))
t="طلبت pizza للبيت"
# Compare the full numerical outputs; exact dictionary identity can fail on roundoff.
live=post(t,"all"); local=analyze(t,"all")["results"]
diffs=[]
for a,b in zip(live,local):
    diffs.append(dict(model=a["name"],category_equal=a["category"]==b["category"],kind_equal=a["score_kind"]==b["score_kind"],word_list_equal=a["words"]==b["words"],max_score_diff=max(abs(a["scores"][c]-b["scores"][c]) for c in a["scores"])))
out.write_text(json.dumps(dict(probes=records,all12_comparison=diffs),ensure_ascii=False,indent=2),encoding="utf8")
print("Correct:",sum(r["observed"]==r["expected"] for r in records),"of",len(records),"max difference:",max(r["max_score_diff"] for r in diffs),"unequal words:",[r for r in diffs if not r["word_list_equal"]])

